# 我们如何把 Grafana Agent 的实验成果毕业进 Prometheus 官方项目

> 原文标题：How we’re graduating Grafana Agent experiments into the official Prometheus project
> 原文链接：https://grafana.com/blog/how-were-graduating-grafana-agent-experiments-into-the-official-prometheus-project/
> 发布日期：2021-03-30

---

## 核心要点

- Grafana Agent 一开始只是「去掉 TSDB 存储的 Prometheus」，2020 年 3 月发布；到 9 月 v0.6.0 支持 Loki 日志、10 月 v0.7.0 支持 Tempo 链路，才补齐「一个 Agent 覆盖 metrics/logs/traces」的目标。
- 第一个实验「host filtering mode」让每个 Agent 只采本机 target，但每个 Agent 都要做全量服务发现，在大规模 Kubernetes 集群里会把 API server 打爆。
- 第二个实验「scraping service mode」（2020 年 5 月 v0.3.0）改为从 config store 读配置、按配置文件分片，解决了服务发现问题，却因静态分片导致负载严重不均：一个 config 发现 100 万 target 就全压在一台机器上。
- 2020 年 12 月 17 日 Prometheus 团队同意在官方项目中覆盖 Agent 类功能；一个月后 Grafana 提出把 Agent 代码贡献上游，已获共识，计划在几个月内落地。
- SigV4 支持（2021 年 1 月 v0.10.0）是先落地的小实验，其上游 PR（prometheus/prometheus#8509）当时正在 review。
- 作者的策略是「下游做实验、上游只收割验证过的」：Grafana Agent 用户基数小、迭代快，适合当沙盒；Prometheus 被大量项目当库依赖，因此对内部实现更保守。

## 导读

这篇文章回答的是「Grafana Agent 这些年的实验，最后怎么变成了 Prometheus 官方能力」。结论是：Agent 作为「只做 remote-write 的 Prometheus」这个判断被市场验证了，于是 Prometheus 社区在 2020 年 12 月决定官方支持 Agent 模式，Grafana 的代码将逐步捐给上游。读完你会看到一条「下游试验田 → 上游标准化」的清晰路径，也会明白为什么 host filtering 和 scraping service 两种分片思路都不够好——以及为什么「按 target 而不是按配置文件分片」才是正解。

---

过去一年，我们一直在试验[使用和运营 Prometheus 的新方式](https://prometheus.io/docs/visualization/grafana/)。每一个成功的 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/) 实验，最终都会变成对上游的贡献，让整个 [Prometheus](https://grafana.com/oss/prometheus/) 社区受益。

在这篇文章里，我梳理一下 Agent 那些成功——以及不那么成功——的实验历史。

## Grafana Agent 简史

我们 2020 年 3 月[宣布](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote_write-focused-prometheus-agent-that-can-save-40-on-memory-usage/)的 [Grafana Agent](https://grafana.com/blog/2020/07/02/getting-started-with-the-grafana-cloud-agent-a-remote_write-focused-prometheus-agent/) 最初版本相当简陋：基本上就是拿 Prometheus 把 TSDB 存储删掉——如果你主要通过 remote write endpoint 消费指标，那部分你可能本来也不想用。但这只是我们最终想造的东西的三分之一：一个 Agent 覆盖 Grafana Labs 整套有主张的可观测性栈。

我们在 2020 年剩下的时间里完成了这个目标。9 月，我们发布 [v0.6.0](https://github.com/grafana/agent/releases/tag/v0.6.0)，支持 [Grafana Loki](https://grafana.com/oss/loki/) 日志；一个月后又发布 [v0.7.0](https://github.com/grafana/agent/releases/tag/v0.7.0)，支持 [Grafana Tempo](https://grafana.com/oss/tempo/) 链路。

随着时间推移，Grafana Agent 变成了一大堆把不同项目粘在一起的胶水代码。尽管如此，我们还是想看看能在这层胶水之上造出什么，于是就在上面叠加了实验性功能。

> 💡 **译注**：把 Agent 说成「胶水」并不算自谦。它复用了 Prometheus 的 scrape、service discovery、relabel 代码，又接了 Loki 的 promtail 采集逻辑和 Tempo 的 OTLP 接收，本身没有自己的存储引擎。这个定位决定了后面所有实验的方向：不改变数据模型，只改变「谁来抓、抓什么、怎么分片」——也正因为如此，这些实验才可能被上游接受。

## 在 Prometheus 上做实验

我一直对一个想法很感兴趣：在我的环境里每台机器上都跑一个 Agent，让它无缝地采集日志、指标和链路，而我完全不用考虑分片或扩容。

我们的第一个实验功能就是为了实现这个愿景，它从最初版本就有，叫「host filtering mode」。host filtering mode 让 Agent 过滤掉所有不在本机运行的目标。这样你就能每台机器跑一个 Agent，只要它们共用同一份配置文件。不幸的是，这要求每个 Agent 都执行相同的服务发现。在大型 Kubernetes 集群里这很快就崩了——Agent 们开始用大量 watch 资源的请求把 API server 打爆。

两个月后，我们把分片的钟摆甩向另一个方向，在[5 月的 v0.3.0 版本](https://github.com/grafana/agent/releases/tag/v0.3.0)中探索「scraping service mode」。scraping service mode 允许你把 Agent 组成集群，让它们从配置存储中读取配置文件，从而分摊服务发现与抓取负载。

由于 Agent 只为自己拥有的配置文件做服务发现，这解决了服务发现问题。但它带来了新问题：如果某份配置文件发现了一百万个 target，而另一份只发现一个 target，那么这一百万个 target 会被分配给一台机器。原因在于它依赖的是对**配置文件**的静态分片，而不是对**已发现的 target** 做运行时分片。

![两种分片粒度的差别：按配置文件静态切分时，单个配置文件的规模直接决定单机负载；只有把分片单位下沉到 target、并在运行时再平衡，才能避免「一个文件压垮一台机器」。](/images/posts/grafana/627-how-were-graduating-grafana-agent-experiments-into-the-official-prometheus-project/01-sharding-compare.svg)

我们还在继续做这个实验，也会持续改进它。我们最近发布了两份设计文档，一份关于[在集群化 Agent 之间分发抓取负载](https://docs.google.com/document/d/1JI804iaut6bKvZprOydes3Gb5Awo_J0sX-3ORlyc5l0/edit)，另一份关于[让配置存储变成可选的](https://docs.google.com/document/d/1fiLXOMzX-ljOYeBIf-bN4FMPnDT2db807lf6k41daVQ/edit)。我相信这两份提案一旦结合，会让分发抓取负载变得显著更简单，你不需要再操心跑多少个 Agent、也不需要再想怎么切分你的 Prometheus 服务器。

我们也探索了其它一些功能。在[6 月的 v0.4.0](https://github.com/grafana/agent/releases/tag/v0.4.0) 中，我们引入了「integrations」的概念，把最常用的 Prometheus exporter 打包进来，让你更快上手可观测性。在[1 月的 v0.10.0](https://github.com/grafana/agent/releases/tag/v0.10.0) 中，我们引入了对 [Amazon Signature Version 4](https://docs.aws.amazon.com/general/latest/gr/signature-version-4.html)（SigV4）的支持，这让 Grafana Agent 无需代理即可写入 [Amazon Managed Service for Prometheus](https://aws.amazon.com/prometheus/)。

## 把成功的实验上游化

可以说，「只做 remote write 的 Prometheus」整个概念本身就是最初的实验。我们相当确定 [Grafana Cloud](https://grafana.com/products/cloud/)（我们集成 metrics、logs、traces 并以服务形式托管的可观测性平台）的用户如果只是把所有数据发给我们，就不想再跑 Prometheus 了，但我们完全没料到这个概念在 Grafana Cloud 之外会这么受欢迎。Agent 的概念被证明是成功的，使用 Cortex 等开源项目的用户也为它找到了合理的用例。需求增长如此之大，以至于 2020 年 12 月 17 日，[Prometheus 团队同意在官方项目中覆盖 Agent 类功能](https://docs.google.com/document/d/1iO1QHRyABaIpc6xXB1oqu91jYL1QQibEpvQqXfQF-WA/edit)。

这是我们第一次有机会把实验变成官方能力。一个月后，我[提议通过把我们的代码贡献上游来启动 Prometheus Agent](https://docs.google.com/document/d/1cCcoFgjDFwU2n823tKuMvrIhzHty4UDyn0IcfUHiyyI/edit#heading=h.k685q93408c1)，我们已经获得共识，计划在未来几个月内实施。

SigV4 是我们另一个较小的实验，很快就证明是可靠的；1 月，Prometheus 团队也[同意把 SigV4 作为官方项目的一部分来实验](https://docs.google.com/document/d/10o4gkjgK46MdUHTowpUG_pyeON3Z5k0CbPBqQ211KOE/edit)。由于这块代码较小，我们先贡献了它，[对应的 PR 当时正在 review](https://github.com/prometheus/prometheus/pull/8509)。

> 💡 **译注**：把 SigV4 先于 Agent 主干贡献，是一个典型的「先送小件、建立信任」策略。SigV4 只涉及 HTTP 请求签名，改动局部、易 review；而 Agent 模式要动的是 Prometheus 启动流程与存储假设（没有本地 TSDB、wAL 行为变化），评审成本高得多。先合并被反复验证过的小改动，能让维护者对贡献者的代码质量与测试习惯建立预期，大改动的评审阻力会小很多。

## Grafana Agent 与 Prometheus Agent 的未来

随着时间推移，我越来越喜欢「在下游做极度实验性的事情」这个模式。Grafana Agent 的用户基数永远会远小于 Prometheus 用户基数，这给了我们一个人更少的沙盒去尝试新东西。要考虑的用例更少，我们就可以把功能意面往墙上扔，只把最黏墙的那几根贡献到上游。我们有能力快速迭代、从错误中学习，并为更广泛社区可能受益的功能积累论据。

Prometheus 的很多部分正在被越来越多的项目和厂商当作库来使用，所以 Prometheus 在代码库内部实现上倾向于更保守。与此相对，Grafana Agent 专注于尽快交付满足客户需求的稳定方案。这种分工对所有人都有好处：Grafana Agent 的用户立刻拿到稳定功能，Prometheus Agent 的用户只拿到那些能被当作库 vendor 进来的功能。

举个例子：Grafana Agent 从 2020 年 6 月起就把若干 exporter 及其配置作为稳定功能提供了，而 Prometheus 直到今年 3 月才为功能对齐发布设计文档。

我很兴奋能继续折腾新东西，让用户轻松采集指标，并把所有有效的部分贡献给 Prometheus。如果你想帮我们做这些实验，[我们正在招人](https://grafana.com/about/careers)！

感谢阅读！

## 总结

- **Agent 的产品判断被验证了**：很多用户只想要 remote-write、不想维护本地 TSDB，这个需求在 Grafana Cloud 之外同样成立，最终促成 Prometheus 官方接受 Agent 模式。
- **两种分片实验各解决一半问题**：host filtering 解决了「配置统一」，但让每个 Agent 做全量服务发现；scraping service 解决了服务发现，却把分片粒度停在配置文件上。
- **分片粒度决定均衡性**：只要分片单位是配置文件，单份配置的规模就会成为单机负载的上限；按 target 运行时分片才是正确方向，这也是两份设计文档的核心。
- **下游当沙盒、上游做标准**：Grafana Agent 用户少、迭代快，适合试错；Prometheus 被广泛当库依赖，必须保守。这种分工让「稳定功能」和「验证过的功能」各自找到归宿。
- **贡献顺序有讲究**：先送 SigV4 这种局部小改动建立信任，再推 Agent 主干这种触及启动流程与存储假设的大改动，是务实的开源协作策略。
