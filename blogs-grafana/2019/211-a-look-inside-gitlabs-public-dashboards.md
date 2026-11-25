# 走进 GitLab 的公开 dashboard

> 原文标题：A Look Inside GitLab’s Public Dashboards
> 原文链接：https://grafana.com/blog/a-look-inside-gitlabs-public-dashboards/
> 发布日期：2019-06-25

---

## 核心要点

- GitLab 把全部 Prometheus 指标挂到公开 Grafana（`dashboards.gitlab.com`），最初靠一段「很丑但很简单」的 Ruby 脚本调用内部 Grafana API，在无鉴权的公开实例与有鉴权的内部实例之间同步 dashboard。
- 公网查询链路最终收敛为 public Grafana → Trickster 缓存 → Thanos query → 内网 Prometheus 分片，取代了最初「用 federation endpoint 把数据抓到外部 Prometheus」的方案。
- 查询成本靠三道闸门压住：Grafana 侧 30 秒超时、Thanos 侧 5 秒超时、Prometheus 2.5 起每个查询最多 10 个 sample（默认可到约 5000 万）。
- Trickster 把查询时间对齐到 1 / 5 / 30 分钟，因此「再查一次最近一小时」实际只回源最近 5 分钟，其余 55 分钟直接命中缓存。
- 一次 per-project feature flag 被误开，导致 cardinality 爆炸并可能把仓库私有信息泄漏进公开指标，团队在一小时内用 delete endpoint 清空数据，没让任何人查到。
- 下一步计划引入 Thanos 存储引擎与降采样（downsampling），目标是让 Hacker News 级别的突发流量打公开 dashboard 时不至于压垮后端。

## 导读

这篇是 GitLab 监控团队 Staff Backend Engineer Ben Kochie 在 GrafanaCon 2019 的分享实录，讲的是「把内部监控指标全量公开」这件事在工程上到底有多难。它给出的不是一条设计原则，而是一条被问题一步步推着走的演进路径：Ruby 脚本同步 dashboard、federation 抓数据、加第三个 Prometheus 副本、水平分片、上 Thanos、加 Trickster 缓存。读完你能看清每一层为什么出现——同步脚本解决了「公网没有 dashboard」，缓存和 sample 上限解决了「一条烂查询就能 OOM 内网 Prometheus」，而 cardinality 那段事故说明了公开指标特有的风险：label 里的私有信息会跟着指标一起出门。

---

有些公司很透明，然后还有 GitLab。

"GitLab 是一家透明到离谱的公司，"GitLab 监控方向的 Staff Backend Engineer Ben Kochie 说。"GitLab 出现数据库故障时，我们会在 [YouTube](https://www.youtube.com/channel/UCnMGQ8QHMAnVIsI3xJrihhg/featured) 上直播恢复过程。"

GitLab 对自己的指标也是同样毫无保留。"我们所有的 [Prometheus](/oss/prometheus/?pg=a-look-inside-gitlabs-public-dashboards&plcmt=in-text) 指标都放在一个[公开的 Grafana dashboard](https://dashboards.gitlab.com/d/RZmbBr7mk/gitlab-triage?refresh=30s&orgId=1) 上，"Kochie 对聚集在 [GrafanaCon](https://www.grafanacon.org/2019/) 的听众说。"这简直疯狂。"

*（原文此处配图：GitLab Dashboard）*

GitLab 与 Grafana 的合作远早于 Kochie 加入公司。"我们内部一直在用它——但「透明」的一部分含义就是，我们希望能把所有内部性能指标展示给用户和客户。"

Kochie 在[他的 GrafanaCon 演讲](https://www.youtube.com/watch?v=3ZbSw1oeUhI&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=18&t=1s)里，梳理了 GitLab 如何跟上[公开 dashboard](/blog/2019/05/16/worth-a-look-public-grafana-dashboards/?pg=a-look-inside-gitlabs-public-dashboards&plcmt=in-text) 这股潮流。

## 从 Ruby 开始

最开始，GitLab 用一个简单的 Ruby 同步脚本调用内部 Grafana API，搭出了 dashboard 的公开版本。"我们把所有 dashboard dump 出来，再加载到面向公众的那一套上，"Kochie 说。

靠这套「很丑、但很简单」的 Ruby 代码，团队跑起了两台互相独立的 Grafana 服务器——一台带内部鉴权，一台完全不鉴权。起步阶段"效果相当不错"，Kochie 说，"它让我们有了同步 dashboard 的能力"。

> 💡 **译注**：这里说的「两台 Grafana」是隔离思路的起点——公开实例本身不存数据，只是一个渲染器，数据源指向内网。真正危险的是把「查询能力」也公开出去，因为一条查询就能消耗后端的内存和 CPU。GitLab 后面所有动作（federation、第三副本、Thanos、Trickster、sample 上限）都是在处理这一件事：公开的是视图，不是查询自由。

## 再加点 Prometheus！

为了把公开 dashboard 隔离出来，GitLab 准备了内部 Prometheus 和外部 Prometheus，后者通过 federation endpoint 把所有数据抓过去。

"但凡谁这么干过，就知道它跑不太好。它不 scale，而且挺烂的，"Kochie 承认。"我们最后判定这样太慢。"

他们的解法是再起第三个 Prometheus 副本，让它抓取同样的 target，与已有的 HA 双副本互补。

"这一招效果不错，直到那台 Prometheus 变得太大，"Kochie 说。"然后我们做了给 Prometheus 扩容时的标准动作：开始水平分片。于是我们有了内部主 Prometheus 和内部应用 Prometheus。事情开始变复杂，也越来越烦人。"

## Thanos 登场

Kochie 团队接下来引入的是 Thanos 查询层，它为全公司所有 Prometheus 服务器提供了单一入口的查询视图。

"我们同时开始限制查询，因为这时候大家已经在直连我们的内部 Prometheus 了，"Kochie 说。"为了避免滥用，我们把查询超时设置得明显更短"——Grafana 侧限制 30 秒，Thanos 侧限制 5 秒。

"这仍然不够好，因为别人还是可以用又长又复杂的查询 DDoS 我们的 Prometheus，把内存吃光，让内部 Prometheus OOM，"Kochie 说。

不过随着 Prometheus 2.5 发布，每个查询的 sample 数量可以被限制了。默认大约是每个查询 5000 万 sample，GitLab 把它压到 10，一条烂查询能对内网 Prometheus 造成的破坏因此大幅下降。

下图是这条公网查询链路上各段的职责划分：

{{< figure src="/images/posts/grafana/211-a-look-inside-gitlabs-public-dashboards/01-flow.svg" caption="公网请求不直连内网 Prometheus：Trickster 先按时间对齐做缓存命中，未命中的部分才穿透到 Thanos，由 Thanos 从各个内网 Prometheus 分片里 select 并合并结果，最后回填缓存。" >}}

最初那套「用 federation 把数据搬到外部 Prometheus」的思路，与最终采用的「第三副本 + Thanos 统一查询」在隔离方式上完全不同：

{{< figure src="/images/posts/grafana/211-a-look-inside-gitlabs-public-dashboards/02-compare.svg" caption="左边是复制数据（多一份存储、多一条链路，且 federation 本身不 scale）；右边是复制采集、共享查询（数据仍只在内网，公网只拿到查询结果的切片），后者也是 GitLab 后来能继续水平分片的前提。" >}}

## 加一点 Trickster

GitLab 的监控栈里还有 Trickster——一个 Prometheus 专用的反向代理缓存服务器，它会把查询时间对齐到最近的 1 分钟、5 分钟或 30 分钟，让查询更容易命中缓存。

所以如果你先查过去一小时的数据，五分钟后再查过去一小时，Trickster 知道缓存里已经有 55 分钟的数据，只把最近五分钟的查询发出去，再用返回结果填满缓存。

"随着时间推移，它确实明显提升了 dashboard 的性能，"Kochie 说。最初"代码不太稳定。但它是[开源的](https://github.com/Comcast/trickster)——谢谢 Comcast！——他们非常友好，我们向上游提交了一堆 bug fix，让它更稳定、更快"。

## Cardinality：一个警示故事

Kochie 提醒大家不要忽略 cardinality，因为"有些地方是真会出问题的"。

GitLab 内部有一个 feature flag，允许用户按 project 维度取指标——每个用户、每个 group、每个 project 各一个。"作为 label 它很有用——但放在我们托管别人私有数据的公开服务器上就不行，" Kochie 说。"你可能把这些数据泄漏进指标，最后私有信息就出现在 label 里。"

这个 feature 默认关闭，但"我们有位过于热心的开发者把它打开了，结果是一次巨大的 cardinality 爆炸，"Kochie 承认。"[GitLab.com](http://GitLab.com) 上有几百万个 repo，我们只能把它关掉。它炸了我们的 Prometheus 服务器，还可能通过公开指标泄漏了私有信息。"

所幸这个错误在 feature 打开后一小时内就被发现，团队用 delete endpoint 把数据全部删掉了。"公开侧没有人知道这个功能存在过，我在任何查询发生之前就把所有数据删掉了，"Kochie 说。

## 面向所有人的 dashboard

"现在有些用户特别爱猛刷我们的 dashboard，尤其是数据库故障的时候，有人在 Hacker News 上贴了一个 dashboard 链接，"Kochie 说。"更有意思的是，某家非常大的公司收购了我们最大的竞争对手，而我们的 dashboard 上正好有个图在显示从竞争对手那边迁入的 import 数量。那个 dashboard 直接被刷爆。"

那么 GitLab 团队打算怎么提升公开 dashboard 的性能？

"为了提效，我想加上 Thanos 存储引擎并引入降采样。这会让所有人的体验都更快，"Kochie 说。"然后你就能在我们的公开 dashboard 上跑超大查询，而不会压垮后端。"

Kochie 并不介意这种关注。"能把我们所有公开 dashboard 分享出去，真的很好玩，"他说。"太棒了。"

GitLab 的公开 dashboard 在[这里](https://dashboards.gitlab.com)。

## 总结

- 公开 dashboard 的核心矛盾不是「能不能公开」，而是「公开之后谁来承担查询成本」：GitLab 的答案是缓存前置（Trickster）、统一查询层（Thanos）、硬性资源上限（30s / 5s 超时、10 sample/查询）三件套。
- 隔离方式决定了演进空间：复制数据（federation 到外部 Prometheus）会随规模线性变贵且不 scale，复制采集（第三副本抓同一批 target）才让后续水平分片成为可能。
- cardinality 在公开场景下是安全议题而不只是性能议题——per-project 这类高基数 label 一旦进入公开指标，泄漏的是业务数据。
- 高基数事故的止损手段是 delete endpoint 加快速发现；GitLab 能在一小时内清干净，靠的是有人盯着和「默认关闭」这个前提。
- 缓存的有效性来自查询时间对齐，而不是缓存容量；把「最近一小时」切成对齐窗口后，重复查询的增量只有最后几分钟。
