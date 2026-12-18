# Pyroscope 与 Grafana Phlare 合并，加速持续剖析这一可观测性新支柱的落地

> 原文标题：Pyroscope and Grafana Phlare join together to accelerate adoption of continuous profiling, the next pillar of observability
> 原文链接：https://grafana.com/blog/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/
> 发布日期：2023-03-16

---

## 核心要点

- Pyroscope 背后的公司整体加入 Grafana Labs，Pyroscope 项目与 2022 年发布的 Grafana Phlare 合并，统一命名为 **Grafana Pyroscope**。
- 官方把持续剖析定位为「可观测性的第四大支柱」，排在 metrics、logs、traces 之后。
- Pyroscope 此前已支撑四条产品线：持续剖析、临时剖析（ad hoc profiling）、profiling exemplars（trace span 与 profile 关联）、CI/CD 剖析。
- 合并后的首要目标是把自己托管进 Grafana Cloud，让 profile 能与 metrics、logs、traces 直接关联查询。
- 双方共识是「开发者体验」——谁把 profiling 做得像看仪表盘一样顺手，谁就赢得采用率。

## 导读

这是一篇收购公告，但信息量不只是一句「我们合并了」。Grafana Labs 把持续剖析看作继指标、日志、链路之后的第四条腿：前三条回答「出没出问题、哪条链路慢」，剖析回答「哪几行代码在烧 CPU 和内存」。文章交代了合并的动机（两个项目已经高度重合，用户不需要再二选一）、Pyroscope 团队已有的技术积累，以及下一步要把它接进 Grafana Cloud 的信号关联体系。读完你能理解为什么 2023 年之后「Pyroscope」这个项目名会被「Grafana Pyroscope」取代。

---

我们很高兴地宣布，[Pyroscope](https://pyroscope.io/)——同名开源持续剖析项目背后的公司——现已加入 Grafana Labs。通过此次收购，我们将把 Pyroscope 项目与 Grafana Phlare 合并，也就是[我们去年发布的那套方案](https://grafana.com/blog/2022/11/02/announcing-grafana-phlare-oss-continuous-profiling-database/)，统一启用新名字 **Grafana Pyroscope**。

我们第一次见到 Pyroscope 团队，是在他们从 Y Combinator 毕业的时候。这个团队由联合创始人 Ryan Perry 和 Dmitry Filimonov 带领。和 Grafana Labs 一样，开源是他们的 DNA。Ryan 最早是在一家移动应用分析公司做软件工程师时接触到 Grafana dashboard 的，而 Dmitry 从 2014 年就开始用 Grafana，那还是这个开源项目的早期。

从那时起，我们就一直很欣赏 Pyroscope 团队在开源项目以及 [Pyroscope Cloud](https://pyroscope.io/pricing/) 产品上所做的工作。他们构建了一套高可用、可扩展的解决方案，支撑起多条产品线：持续剖析、临时剖析、profiling exemplars（把 trace span 与 profile 关联起来），以及 CI/CD 剖析。

这笔投入反映了我们的一个判断：持续剖析是可观测性的第四大支柱（在 metrics、logs、traces 之后）。持续剖析让开发者能更深入地看到代码对资源的使用情况，帮助他们理解应用性能、优化基础设施开销。在 Grafana Labs，我们相信开发者体验对于帮助工程团队构建、维护和运营优秀软件至关重要。Pyroscope 团队也认同这一点。正因为把开发者体验放在中心，他们聚集起了一个由剖析爱好者组成的社区，我们期待与这个团队和社区一起，把剖析技术水平再往前推一步。

> 💡 **译注**：为什么要专门强调「第四支柱」？因为前三类信号都是**采样式、外部视角**的：metrics 告诉你 CPU 用了多少，traces 告诉你哪个调用慢，但都回答不了「这段代码里的哪个函数、哪一行在消耗它」。剖析是唯一能按函数/行号归因 CPU、内存、锁竞争的信号，代价是采样本身有开销，所以必须做成「持续、低开销、可随时回溯」——这正是 Pyroscope 与 Phlare 想解决的核心工程问题。

「在构建 Pyroscope 的过程中，我们一直很清楚：我们的 Grafana 插件以及和 Grafana 生态的集成，会在加速开源采用、服务 Pyroscope Cloud 用户方面起到关键作用。」Pyroscope 的 CEO Ryan 说，「随着我们与 Grafana 团队、Phlare 团队合作得越来越紧密，我们开始看到两个项目正在日益趋同，而把它们合并，才是服务用户的最好方式。」

我们很高兴能把 Pyroscope 和 Phlare 两个团队合到一起，并加速我们在 [Grafana Cloud](https://grafana.com/products/cloud/) 中推出 profiling 的计划——这将让 profile 与 metrics、logs、traces 的关联变得非常简单。做到这一点，我们就能帮助工程团队更深入地理解自己的系统，快速定位并解决问题，最终更快地交付更好的软件。

---

## 总结

- **这不是「二选一」，而是「二合一」**：Pyroscope 与 Grafana Phlare 功能高度重合，各自维护只会分散社区力量，合并成 Grafana Pyroscope 才符合用户利益。
- **并列关系要记牢**：metrics / logs / traces / profiles 是四类信号，profiles 不是 traces 的子集；它按函数和代码行归因，前三者给不出这个粒度。
- **落点在信号关联**：真正的价值不在单独看火焰图，而在于从一条慢 trace 的 span 跳到当时那段代码的 profile，或在 CPU 指标异常时直接下钻到函数级。
- **对被收购方用户的影响**：Pyroscope Cloud 用户的诉求被明确写进公告；后续开源自托管用户则应关注 Grafana Pyroscope 的迁移说明，而不是继续跟随旧仓库。
- 一句话概括：一次收购公告，宣告了持续剖析从「独立小众工具」进入「云原生可观测性标配」的阶段。
