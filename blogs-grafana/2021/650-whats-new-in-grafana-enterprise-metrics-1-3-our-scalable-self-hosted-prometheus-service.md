# Grafana Enterprise Metrics 1.3 新特性：更易运维的自托管 Prometheus 服务

> 原文标题：What’s new in Grafana Enterprise Metrics 1.3, our scalable, self-hosted Prometheus service
> 原文链接：https://grafana.com/blog/whats-new-in-grafana-enterprise-metrics-1-3-our-scalable-self-hosted-prometheus-service/
> 发布日期：2021-04-30

---

## 核心要点

- GEM 1.3 的 Grafana 插件新增 hash ring 健康页：ingester、store-gateway、compactor、ruler、alertmanager 五个微服务的 ring 状态收进一个页面，可用 “Forget” 按钮摘除不健康成员。
- 同一页面还能区分「哪些 ring 处于启用状态」「哪些健康」「哪些不健康」，取代了此前要逐个打散在不同 API 端点的排查方式。
- 插件现在支持直接创建与编辑 tenant 级自定义限额，例如给团队 B 设 10,000 samples/s、团队 A 设 30,000 samples/s，全局限额无法做到的差异化配置落地了。
- 限额编辑底层调用 GEM 的 Admin-API，所以不想用插件的团队仍可用 API 或自建门户完成同样的变更。
- 这次改动消掉的是「改配置文件 → 全节点重新部署 → 等 CI/CD」的链路，对非 Kubernetes 客户尤其明显。

## 导读

GEM 1.3 是一个纯运维体验向的版本，没有动存储引擎，动的是「谁来配置、在哪里配置」。文章回答两个具体问题：一是 hash ring 出问题时怎么最快定位，二是 tenant 限额为什么必须能按租户差异化设置。前者把散落在多个 API 的 ring 状态做成插件里的一页视图，后者把原本只能改配置文件的操作搬进了 UI 与 Admin-API。读完你会理解 hash ring 在 GEM 里承担的分工职责、为什么「一套全局限额」在真实组织里注定要妥协，以及插件与 Admin-API 之间是同一套能力的两层皮。

---

我们打造 [Grafana Enterprise Metrics（GEM）](https://grafana.com/products/enterprise/metrics) 的目标，是让集中式的可观测性团队能够为终端用户提供多租户、可水平扩展的 Prometheus-as-a-Service 体验。

GEM 的 Grafana 插件是实现这一愿景的关键一环。它为运营 GEM 的团队提供了一种点选式（point-and-click）的方式来了解集群状态，并管理集群内每个 tenant 的设置。在 GEM 1.3 中，我们增强了这个插件，让 GEM 运维人员可以直接在插件里完成更多管理工作——除了配置文件或命令行参数之外，用户又多了一种选择。

## GEM 插件现在会报告 hash ring 的健康状况

GEM 内部有五个微服务（ingester、store-gateway、compactor、ruler、alertmanager）依赖 hash ring 在各自的多个副本之间划分工作。举例来说，在一个有 12 个 tenant、2 个 compactor 的系统里，ring 会确保 compactor1 负责 tenant 1–6、compactor2 负责 tenant 7–12；再加一个 compactor，ring 就会把 12 个 tenant 均匀分给 3 个 compactor。

ring 正常工作是整个指标集群正常工作的前提。此前，要弄清哪些 ring 在按预期运行，需要去访问大量彼此独立的 API 端点。为了让这个状态的监控更省事，我们决定把它集成进插件。

下图展示了这五个微服务与 hash ring 的关系：

![GEM 的五个微服务各自依赖 hash ring 划分工作；当某个服务的 ring 被禁用（例如集群里只跑一个 alertmanager），插件里对应的 ring 会显示为灰色。](/images/posts/grafana/650-whats-new-in-grafana-enterprise-metrics-1-3-our-scalable-self-hosted-prometheus-service/01-hash-rings.svg)

*原文配图（ring health 页）：ingester、compactor、store-gateway 和 ruler 都在用 hash ring 分配工作，alertmanager 显示为灰色，因为它的 hash ring 被禁用了——这个集群只运行一个 alertmanager。*

> 💡 **译注**：hash ring 不只是「分片」，它同时承担了扩容时的再平衡与故障时的接管。ring 里每个成员都持有一份 membership 视图（GEM 用 memberlist/gossip 传播），按 token 区间瓜分键空间；成员数变化时只有相邻区间的归属发生迁移，所以加一个 compactor 并不会让所有 tenant 重新洗牌。代价是这份视图是最终一致的——某个成员刚挂掉、ring 还没收敛的那段时间里，被它负责的 tenant 会出现短暂的写入或查询失败，这正是「ring 不健康」需要被单独盯住的原因。

*原文配图（ring 异常）：两个 ring（ingester 与 store-gateway）存在不健康成员，GEM 运维人员由此能发现问题的存在及其来源。*

用户可以在每个微服务的 ring 健康视图之间切换，并用 “Forget” 按钮移除不健康的 ring 成员。在同一个页面上，他们能立刻看出哪些 ring 是活跃的、哪些健康、哪些不健康。

## GEM 插件现在允许设置自定义 tenant 限额

GEM 多租户能力的一大好处，是它可以为每个 tenant 设置自定义限额。在实际场景中我们通常看到的情形是：一个集中式可观测性团队为组织内的每个团队各建一个 tenant。设想这样一个例子：可观测性团队同时支持应用团队 A 和应用团队 B。

两个团队都在向 GEM 发送 Prometheus 指标，也都想构建 dashboard、创建告警、查询自己的指标。

作为集中式可观测性团队，你清楚自己的计算预算不是无限的。你希望在不让任何一方独占集群资源的前提下，给 A 和 B 都提供尽可能好的体验。做法之一是用全局限额：为任何单个 tenant 能读多少、能写多少设置统一的上限。

但实际情况是，应用团队 A 的规模是团队 B 的三倍。你既不想把全局限额压得太低导致 A 发不出它需要的全部指标，也不想把限额设成 A 的需求量，因为那样的话规模小得多的 B 就可以随心所欲地占用资源。

这里的解法就是 tenant 级自定义限额。比如你可以把应用团队 B 的最大写入速率设为每秒 10,000 个样本，把团队 A 的最大写入速率设为每秒 30,000 个样本。又或者你预计团队 B 虽然规模更小，但因为负责长期容量规划，需要执行时间跨度更长的查询，那么你可能想把 B 的 `max_samples_per_query` 限额设得比 A 更高。

过去，更新这些限额的办法是修改配置文件，然后把它部署到各个节点上。对非 Kubernetes 客户来说这并不轻松——他们得管理一个被复制到几十甚至上百台机器上的文本文件。即便是基于 Kubernetes 的用户（其中大多数靠 ConfigMap 来做这件事），限额变更也可能推广得很慢，因为它需要触发一次 CI/CD 流程。

为了缓解这个痛点，我们让用户可以直接在 GEM 插件里创建和编辑自定义 tenant 限额。

下图对比了这两种改法：

![tenant 限额的两种改法：一边是改配置文件再全节点部署（要过 CI/CD），一边是在插件里改、底层走 Admin-API。](/images/posts/grafana/650-whats-new-in-grafana-enterprise-metrics-1-3-our-scalable-self-hosted-prometheus-service/02-tenant-limits.svg)

*原文配图（创建 instance）：创建时即可设置自定义 instance 限额。（Grafana Enterprise Metrics 用 “instance” 一词来指代 “tenant”。）*

*原文配图（编辑限额）：已存在 instance 的限额编辑侧边栏。*

底层上，GEM 插件依赖 GEM 的 [Admin-API](https://grafana.com/docs/metrics-enterprise/latest/admin-api/) 来实现这些限额编辑。这意味着不想用插件的团队，随时可以自己直接调 Admin-API 做同样的变更。例如，这对那些想通过自建内部门户来自动化初始配置的可观测性团队会很有用。

## 小结

我们对 GEM 插件还有更多大计划，包括帮助用户更好地理解每个 tenant 随时间变化的使用情况的可视化，以及 ring 状态之外的其他集群健康指标。新功能的最新进展我们还会继续在这个博客上发布。

如果你想进一步了解 Grafana Enterprise Metrics，可以点播观看[「Running Prometheus-as-a-service with Grafana Enterprise Metrics」](https://grafana.com/go/webinar/adopting-prometheus-enterprise/)网络研讨会。也可以[在文档里了解更多 GEM 的内容](https://grafana.com/docs/metrics-enterprise/latest/)，如果你想试用，[联系我们](https://grafana.com/contact?about=grafana-enterprise-metrics)。

---

## 总结

- **1.3 的改动集中在运维面，不在存储面**：ring 可见性与限额自助编辑，降低的是「发现问题和改配置」的成本，吞吐与压缩能力没有变化。
- **ring 健康值得当成一级信号**：五个微服务各自一个 ring，任何一个 ring 出现不健康成员都会直接影响对应 tenant 的写入或查询，插件把这层可见性前置了。
- **全局限额注定要妥协，租户级限额才是真实需求的形状**：团队规模差异越大，一刀切的限额越容易同时造成「大团队发不全」和「小团队放开来占」。
- **插件与 Admin-API 是同一能力的两层皮**：UI 只是 Admin-API 的调用方，所以自动化路径没有被堵死，可以继续用内部门户或流水线驱动。
- 一句话：这个版本回答的是「集群规模上去以后，谁有权改限额、改完多久生效」这个运维问题。
