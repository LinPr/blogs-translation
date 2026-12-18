# Grafana Enterprise Metrics 为扩展 Prometheus 带来的新能力：增强的访问控制，以及支持 6.5 亿活跃序列的 compactor

> 原文标题：What’s new in Grafana Enterprise Metrics for scaling Prometheus: enhanced access control and a compactor that supports 650 million active series and beyond
> 原文链接：https://grafana.com/blog/whats-new-in-grafana-enterprise-metrics-for-scaling-prometheus-enhanced-access-control-and-a-compactor-that-supports-650-million-active-series-and-beyond/
> 发布日期：2021-03-16

---

## 核心要点

- GEM（Grafana Enterprise Metrics）1.1 与 1.2 补上了三件事：基于标签的访问控制（LBAC）、跨实例查询（instance federation），以及可扩展 compactor。
- LBAC 用 label selector 描述「谁能读哪些指标」，例如给外包工程师的角色加上 `visibility="all_engineers"` 选择器，就把他们隔离在限定集合内。
- 跨实例查询让一个数据源同时读多个 GEM 实例并聚合结果；这个能力被回馈给了 GEM 所基于的 Cortex 开源项目。
- Cortex 默认 compactor 在处理单个实例时是**串行**的，活跃序列超过约 2000–3000 万就开始落后；GEM 的新 compactor 用多核并行处理同一实例的数据。
- 官方给出的容量预估是**单实例 6.5 亿活跃序列**，约为原先上限的 20 倍——注意这是性能测试尚未跑完时的估计值，不是实测承诺。

## 导读

这篇讲的是「Prometheus 单机顶不住之后怎么办」的托管侧答案：GEM 1.1/1.2 在权限、查询、压缩三个环节分别做了什么。结论是三条：权限从「按实例」细到「按 label」，查询从「按实例」扩到「跨实例聚合」，压缩从「单实例串行」改成「单实例多核并行」，后者把单实例容量天花板抬到 6.5 亿活跃序列的量级。读完你会知道 LBAC 的策略怎么写、instance federation 为什么对多租户组织是刚需，以及为什么 compactor 的并发模型会成为这条扩展路线上最先撞墙的一环。

---

我刚刚加入 Grafana Labs，负责领导一个做 [Grafana Enterprise Stack](https://grafana.com/products/enterprise/) 的团队。作为 Grafana 的长期用户，我迫不及待地想看看 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/)（GEM）1.1 和 1.2 版本有什么新东西——GEM 是我们可扩展、自托管的 [Prometheus](https://grafana.com/oss/prometheus/) 服务。我试用了这些闪亮的新功能，想分享一些我觉得很酷的发现。

## 标签的威力再次显现：GEM 内部的基于标签的访问控制

过去几年里，我逐渐意识到标签的威力，尤其是在进入 Kubernetes 世界、看到它们真正发挥作用之后。

当我看到我们现在允许用户根据 Prometheus 指标关联的标签来创建不同的访问策略时，我确实很惊喜。

我决定试一试，并且从一个我在过去真实遇到过的问题出发：当时我所在的团队里既有内部工程师，也有外部工程师，由于合同约定，外部工程师不能访问某些特定的指标。

于是我就创建了一条新的 LBAC 策略：

（原文此处为 GEM 的 LBAC 策略配置界面截图，抓取时丢失。）

正如你在上方截图中看到的，我为外包人员创建了一条新的访问策略，使用了一个 label selector，大意是：*外包工程师可以读取那些标记为对所有工程师可见的指标*，靠的就是 `visibility="all_engineers"` 这个选择器。

内部工程师则还可以访问标记了 `visibility="internal_engineers_only"` 的指标。

用 label selector 你几乎可以做任何类型的操作。[你可以在 GEM 文档中进一步了解基于标签的访问控制](https://grafana.com/docs/metrics-enterprise/latest/instance-management/lbac/)。

> 💡 **译注**：LBAC（label-based access control）之所以在指标场景里比 RBAC 好用，是因为指标的权限边界天然是「数据维度」而不是「操作类型」：同一条 `/api/v1/query` 请求，内外工程师的差别只在于能扫到哪些 series。把它做成 label selector，策略就跟着数据自描述——写入端打 `visibility` 标签，读取端按同一标签切分，不需要给每个 metric name 维护一张白名单，新增指标也不会漏配权限。代价是这套机制完全依赖写入侧的标签纪律，标签打错等于权限失效。

## Instance federation：在 GEM 集群内做跨实例查询

这个功能让查看多个实例的数据变得极其简单。想象你有两个团队：`engineering-team` 和 `finance-team`。每个团队都需要访问自己的指标，但不能看对方的。

然而管理层希望把这两个团队的指标放在一起可视化。

跨实例查询正好能做到这一点。你可以为 Engineering 和 Finance 分别配置独立的数据源，各自指向自己的实例，只显示它们写入集群的指标。管理层则拿到第三个数据源，它被配置为同时查询两个实例，并返回跨两者的聚合结果。[你可以在 GEM 文档中进一步了解 instance federation](https://grafana.com/docs/metrics-enterprise/latest/instance-management/instance-federation/)。

![Instance federation：每个团队的数据源只落在自己的实例上，管理层的数据源一次展开到两个实例并把结果合并，隔离与全局视图同时成立。](/images/posts/grafana/617-whats-new-in-grafana-enterprise-metrics-for-scaling-prometheus-enhanced-access-control-and-a-compactor-that-supports-650-million-active-series-and-beyond/01-instance-federation.svg)

虽然我们最初只打算为付费的 Enterprise 产品构建跨实例查询，但后来认为它对整个开源社区都有价值，于是把它贡献给了 [Cortex](https://grafana.com/oss/cortex/) 项目（GEM 正是基于该项目）。

在 Enterprise 这一侧，我们确保它与我们的访问控制功能无缝集成，只有拥有正确权限的用户才能发起跨实例查询。这使得创建通配符访问策略成为可能——可以让特定用户查询所有实例，而不必逐个点名。

我们还将跨实例查询与基于标签的权限控制集成，因此 Enterprise 客户可以创建混合的访问策略，比如允许 Team A 同时查询 Instance1 中的所有指标，加上 Instance2 中 `job="infra"` 的所有指标。

> 💡 **译注**：为什么「跨实例查询」必须和权限系统耦合，而不是简单地开一个能读所有实例的账号？因为 GEM 的实例本身就是租户隔离边界，federation 把这个边界从「一个实例」上升到了「一组由策略描述的子集」。如果权限只能按实例授权，那么「Team A 读 Instance1 全部 + Instance2 的 `job="infra"`」这种需求就无法表达，只能退化成「给 Team A 开 Instance2 的读权限」——而这恰好泄漏了 Instance2 的其余指标。混合策略的本质是把「实例名」也当成一个可被 label selector 约束的维度。

## 并发的艺术：我们新的可扩展 compactor

你可能了解 Cortex 的 blocks storage compactor——它是 Cortex 架构中的一个组件，负责对小的指标数据块做去重和压缩，合并成更大、更高效的数据块。（[可以读文档回顾一下](https://cortexmetrics.io/docs/blocks-storage/compactor/)。）

然而，根据我们在 Grafana Labs 的经验，一旦单实例的活跃序列超过约 2000–3000 万，Cortex compactor 就开始落后。对于想承载更多指标的团队来说这会成为问题，原因是默认 compactor 在处理单个实例的数据时无法并行化工作。全都是串行的！

（原文此处为一张 Cortex compactor 工作示意图，抓取时丢失。）

GEM 的可扩展 compactor 能够利用单台机器上的多个 CPU 核，并行地压缩单个大实例的数据。我问过团队它现在能处理多少，虽然我们还没有性能测试的最终结果，但我得到了一个估计值：**6.5 亿活跃序列**，比之前的能力提升了 20 倍！

![两种 compactor 的差别只在并发模型：默认实现把一个实例的数据当串行队列处理，GEM 的实现把它拆成可并行的分片，于是同一台机器的多核才真正用得上。](/images/posts/grafana/617-whats-new-in-grafana-enterprise-metrics-for-scaling-prometheus-enhanced-access-control-and-a-compactor-that-supports-650-million-active-series-and-beyond/02-compactor-parallel.svg)

希望你们会像我一样喜欢 Grafana Enterprise Metrics 1.1 和 1.2 中的新功能。下次见！

## 了解更多

如果想深入了解 Grafana Enterprise Metrics，可以点播观看 [「Running Prometheus-as-a-service with Grafana Enterprise Metrics」](https://grafana.com/go/webinar/adopting-prometheus-enterprise/?pg=blog&plcmt=in-text) 网络研讨会。你也可以[在文档中进一步了解 GEM](https://grafana.com/docs/metrics-enterprise/latest/)，如果想试用，欢迎[联系我们](https://grafana.com/contact?about=grafana-enterprise-metrics)。

---

## 总结

- **三个新能力对应三个不同的瓶颈**：LBAC 解决「谁能看」，instance federation 解决「能不能一起看」，可扩展 compactor 解决「存不下、压不动」——它们不是同一层的改进，评估时不要混着算。
- **LBAC 的边界是标签纪律**：策略表达能力很强（任意 label selector），但权限正确性取决于写入端有没有老实打标签；上线前要先确认 `visibility` 这类标签在 scrape 配置或 relabel 规则里被强制注入。
- **federation 不是「开个超级账号」**：它把租户边界从实例级下移到「实例 + label selector」的组合，Enterprise 侧还支持通配符策略；开源 Cortex 也拿到了这个能力，所以非 GEM 用户不是完全没得选。
- **compactor 的并发度就是单实例容量**：串行处理让默认实现在 2000–3000 万活跃序列附近见顶，改成多核并行后官方给出的估计是 6.5 亿（约 20 倍），但原文明确说性能测试尚未完成，这个数字应当当作量级参考而非 SLA。
- **选型提醒**：如果你的单实例远没到千万级序列，默认 compactor 完全够用；真正需要关注的是「一个实例吃到几千万序列之后压缩开始滞后」这条曲线，以及滞后会如何沿着 block 上传与 retention 传导出去。
