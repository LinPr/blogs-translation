# CNCF 项目 Cortex v0.1 发布

> 原文标题：CNCF Project Cortex v0.1 Released
> 原文链接：https://grafana.com/blog/cncf-project-cortex-v0-1-released/
> 发布日期：2019-08-09

---

## 核心要点

- [Cortex](https://github.com/cortexproject/cortex)（开源、可水平扩展、高可用、集群化的 Prometheus 实现，也是 Grafana Cloud Hosted Prometheus 的底座）在 2019 年 8 月 7 日发布了[首个版本 v0.1.0](https://github.com/cortexproject/cortex/releases/tag/v0.1.0)，整个发布流程由 Splunk 的 Chris Marchbanks 主导。
- 此后计划每 4–6 周发一次版本；维护者 Bryan Boreham 的说法很直接：「这次没有什么特别的新特性值得庆祝，只是很多人要求我们给出带版本号的构建，于是就给了。」
- Cortex 此前三年一直跑在「持续部署 master」的节奏上：不停把最新 master 构建推到 staging 测试，满意了再晋升到生产，从未按固定发布周期走——这套流程适合天天改代码的人，但绝大多数用户想要的是带版本号的 release。
- 当时的生产用户包括 EA、Aspen Mesh、Mayadata、Gojek；Cortex 已在 Grafana Labs 内部处理每秒数百万级的 samples。
- Cortex 于 2018 年 9 月进入 CNCF Sandbox，贡献者已超过 50 人。
- 后续方向：在 Cortex 中用上 Prometheus 的 TSDB 以便更易自建部署、改进集群的加入/离开流程以支持按需动态扩缩、以及把 [Cortex 的 PromQL 加速技术](https://github.com/cortexproject/cortex/pull/1441)回馈给原生 Prometheus 与 Thanos。

## 导读

这是一篇发布公告，但真正值得读的不是「v0.1 有什么功能」——它没有任何新功能。值得读的是它解释了一个常被误解的问题：一个已经在生产环境跑了三年、支撑着商业产品的开源项目，为什么到 2019 年才发第一个版本号？答案是「持续部署」和「可被外部用户采用」是两种不同的工程契约：前者对内部团队高效，后者要求你给出可复现、可回滚、可写进依赖清单的构建。读完你能理解版本号对开源项目意味着什么，也能看清 Cortex（以及后来的 Mimir）在 Grafana 的可观测性栈里扮演的角色——把单机 Prometheus 变成多租户、可水平扩展的服务。

---

[Cortex](https://github.com/cortexproject/cortex) 是一个开源、可水平扩展、高可用、集群化的 [Prometheus](https://grafana.com/oss/prometheus/?pg=cncf-project-cortex-v0-1-released&plcmt=in-text) 实现，也是 [Grafana Cloud 的 Hosted Prometheus](https://grafana.com/products/cloud?pg=cncf-project-cortex-v0-1-released&plcmt=in-text) 的底座。它[昨天发布了第一个版本](https://github.com/cortexproject/cortex/releases/tag/v0.1.0)！这次发布由 Splunk 的 Chris Marchbanks 主导，他组织了整个发布流程，并一路护航这第一个版本：

> 刚刚发布了 #cortexproject 的首个正式版本！感谢参与这个项目的每一位！
> <https://t.co/pjGXXqUY6v>
>
> —— Chris Marchbanks (@csmarchbanks)，2019 年 8 月 7 日

我们希望从今往后每 4–6 周发一次版本。正如 Cortex 维护者之一 Bryan Boreham 所说：「这次没有什么特别的新特性值得庆祝，只是很多人要求我们给出带版本号的构建，所以……就给你们了！」

> #cortexproject 的第一个版本发布了！<https://t.co/Hhsq4zuQcr>
>
> （这次没有什么特别的新特性值得庆祝，只是很多人要求我们给出带版本号的构建，所以……就给你们了！）
>
> —— Bryan Boreham (@bboreham)，2019 年 8 月 7 日

我[三年多以前](https://github.com/cortexproject/cortex/commit/1482486bb347690af94c6777554438b697d37207)启动了这个项目。Cortex 进入生产环境的时间也差不多有这么长；我们从来没有遵循某个固定的发布周期，而是偏好持续把 master 分支的最新构建部署到 staging 环境测试，觉得满意了再把这个构建晋升到生产。这套机制对天天在 Cortex 上工作的人很合适，但很快就可以看清楚：绝大多数用户更想要的，是带版本号的发布。

如今 Cortex 已经在很多公司用于生产，包括 [EA](https://www.cncf.io/blog/2018/12/18/cortex-a-multi-tenant-horizontally-scalable-prometheus-as-a-service/)、[Aspen Mesh](https://aspenmesh.io/2018/06/tracing-and-metrics-getting-the-most-out-of-istio/)、[Mayadata](https://blog.mayadata.io/state-of-stateful-applications-kubecon-2018-na-recap) 和 [Gojek](https://github.com/cortexproject/cortex/pull/1519)。更进一步，支撑 Cortex 的分布式系统数据结构与算法，也在帮助我们加速开发 [Loki——Grafana 的日志聚合系统](https://grafana.com/oss/loki?pg=cncf-project-cortex-v0-1-released&plcmt=in-text)。

![Cortex 不是另一个 Prometheus，而是把「一台机器上的 TSDB」拆成 distributor / ingester / querier 等一组服务，从而拿到水平扩展与多租户这两件单机 Prometheus 给不了的能力。](/images/posts/grafana/238-cncf-project-cortex-v0-1-released/01-flow.svg)

我从来没想象过 Cortex 能有这样的增长。Cortex [被 CNCF Sandbox 接纳](https://www.cncf.io/blog/2018/09/20/cncf-to-host-cortex-in-the-sandbox/)是在将近一年前，而它已经收到了[超过 50 人](https://github.com/cortexproject/cortex/graphs/contributors)的贡献！我想借这个机会，向每一位为 Cortex 做过贡献、帮助建设 Cortex 社区的人致以最诚挚的感谢。

![项目三年多没有版本号，v0.1.0 的实质意义是「补上对外承诺」：从持续部署 master 转为固定节奏的带版本发布。](/images/posts/grafana/238-cncf-project-cortex-v0-1-released/02-timeline.svg)

> 💡 **译注**：「持续部署最新 master」和「发布带版本号的 release」是两种不同的契约，差别不在代码质量，而在可复现性。前者的用户拿到的是「某个时刻的某次构建」，出问题无法回滚到同一份二进制，也无法在 issue 里说清自己跑的是哪一版；后者给了外部用户一个可写进依赖清单、可对照 changelog、可回滚的坐标。对于一个已经有多家外部生产用户的项目来说，没有版本号本身就是一种采用门槛——这解释了为什么 v0.1.0 的「新特性」是空的，但发布这件事仍然重要。顺带一提，Cortex 后来演化出了 Grafana Mimir，而「持续部署 + 版本化发布」的这套做法也沿用了下来。

Cortex 的未来会是什么样？在 Grafana Labs，我们继续推高 Cortex 集群的规模，目前已经在处理每秒数百万级的 samples。我们正在做的一件事是在 Cortex 中使用 Prometheus 的 TSDB，好让它更容易在自有环境中部署。我们也在改进集群的加入与离开流程，以便按需动态扩缩 Cortex 集群。此外，我们正在把 [Cortex 的一些 PromQL 加速技术带给原生 Prometheus 和 Thanos](https://github.com/cortexproject/cortex/pull/1441)。

近来大家对构建分布式时序数据库的兴趣明显上升，现在正是做 Cortex 最让人兴奋的时候。

## 总结

- v0.1.0 没有新功能，它的意义是给外部用户一个可复现、可回滚的版本坐标；此前三年项目完全靠「持续部署 master」运转。
- 版本节奏从「随时晋升生产」改为「每 4–6 周一次」，这是项目从「内部基础设施」转向「可被他人依赖的开源项目」的标志。
- Cortex 的定位不是替代 Prometheus，而是在其上补齐水平扩展与多租户；它的分布式数据结构后来又复用到 Loki，这是理解 Grafana 可观测性栈的关键线索。
- 公告里的三个方向（用上 Prometheus TSDB、动态扩缩集群、PromQL 加速回馈上游）说明这个项目的长期策略是「尽量与上游共享，而不是无限分叉」。
- 读这类公告要留意它没说的部分：没有兼容性承诺，也没有 LTS 说明——v0.x 阶段意味着 API 与配置仍可能变化，把它用进生产需要自担跟进成本。
