# CNCF 社区 2023 年最值得看的 10 份可观测性资源

> 原文标题：Top 10 observability resources by CNCF community in 2023
> 原文链接：https://www.cncf.io/blog/2024/01/05/top-10-observability-resources-by-cncf-community-in-2023/
> 发布日期：2024-01-05

---

## 核心要点

- 这是一份由 Lightrun 解决方案架构师挑选的 CNCF 社区 2023 年度可观测性资源清单，共分三类：4 篇博客、3 场录播网络研讨会、3 个开源项目（合计 10 项）。
- 博客方向集中在四件事：用「雷达 vs 黑匣子」类比讲清可观测性的层级、7 个 API 可观测性反模式、Fluentd 如何成为日志聚合的事实标准、以及 Kubernetes 上低成本排障实践。
- 研讨会覆盖三个具体场景：5G 网络的可观测性（Prometheus / Thanos / Grafana Loki）、用 Kuma + OpenTelemetry 做服务网格可观测性、以及用 OpenCost 做 FinOps 成本可视化的 Kubernetes 成本监控。
- 项目推荐三个：Cilium（配合 eBPF 做网络与可观测性）、Argo（2022 年 12 月晋升 CNCF 毕业项目，覆盖 workflow / 集群管理 / GitOps）、Jaeger（分布式追踪）。
- 作者对 2024 的判断是：重心会从这批基线项目，转向以「开发者可观测性」为中心、叠加 GenAI 能力的方案，以支撑持续多年的 shift-left 趋势。

## 导读

年末盘点类文章的用处不在于「读过」，而在于「索引」——它把散落在 CNCF 博客、研讨会页面和项目站点里的资源按用途归了类。这份清单的取向很明确：偏向实践而非规范，偏向排障而非指标体系设计。如果你正在给团队建立可观测性的学习路径，这 10 项可以直接作为起点；其中「7 个 API 可观测性反模式」和「Kubernetes 低成本排障」两篇尤其值得先看，因为它们讨论的是日常最常踩的坑。

---

## 引言

在告别成果丰硕的 2023 年之际，Cloud Native Computing Foundation（CNCF）社区里那些投入的成员，一直在不倦地打造创新方案、整理社区驱动的内容。这些资源旨在赋能各个技能水平的从业者，提供有价值的洞见来简化他们的日常工作。

在本文中，我们重温并盘点其中最精华的部分——CNCF 慷慨分享给全球社区的 9 份顶级资源，涵盖博客文章、项目、网络研讨会等。以我的视角看，这些资源格外有价值，能够在 2024 年及以后提升行业实践水平。

虽然下面的清单收录了一些最值得注意的贡献，但必须承认：CNCF 网站本身就是一座宝库，里面还有大量其它资源与在线项目。请把本文当作一瞥——瞥见 CNCF 社区培育出的那片广袤的知识与创新之海，也映照出该组织在持续演进的云原生图景中推动成长与卓越的承诺。跟我们一起浏览这份精选清单，同时请记住：在 CNCF 那片广阔的数字疆域上，还有多得多的东西等着被发现。🙂

> 💡 **译注**：原文标题写「Top 10」、引言写「top 9」，正文实际列出 4 篇博客 + 3 场研讨会 + 3 个项目，正好 10 项——所以引言里的「9」应属笔误。这类盘点文在 CNCF 博客上通常由社区成员投稿，数字口径不统一是常态，引用时以正文条目为准更稳妥。

## 4 篇顶级博客

1. 这篇文章吸引我，是因为它简短且切中要害。它用一种非常清晰的方式解释了可观测性不同层级之间的差别，用的类比是「雷达 vs 黑匣子」：<https://www.cncf.io/blog/2023/12/11/software-observability-from-the-lens-of-radar-and-a-black-box/>
2. Sonja Chevre 发在 CNCF 博客上的这篇文章非常精彩。它列出了开发者和可观测性从业者都应当知道、并牢记的 **7** 个关键反模式，尤其集中在 API 可观测性与调试方面。全文在此：<https://www.cncf.io/blog/2023/09/27/bad-api-observability/>
3. 2023 年早些时候，CNCF 推荐了这篇最初发布于 Datanami 网站的文章。它讲述了 Fluentd 如何在各类可观测性平台（开源与商业）上，成长为日志数据聚合与处理的事实标准。对任何从事可观测性实践的人来说，这都是一篇好读物。<https://www.datanami.com/2023/01/18/fluentd-rides-wave-of-roll-your-own-observability/>
4. 2023 年发布的另一篇很重要的博客，讲的是在 Kubernetes 上构建低成本排障实践的最佳实践。调试应用——尤其是在 K8S 部署上做运行时调试——非常复杂，原因有很多，既包括如何从开发者环境获得远程访问，也包括远程部署中可用的工具链。在这篇文章里，你可以理解动态日志的威力，以及它们如何帮助应对这类挑战。全文在此：

> [如何为 Kubernetes 构建低成本的排障实践](https://www.cncf.io/blog/2023/01/31/how-to-build-a-cost-efficient-troubleshooting-practice-for-kubernetes/)

## 3 场顶级录播研讨会

1. 这场研讨会讨论 5G 网络中的可观测性实践。由 Software Mind 的专家主讲，逐步演示如何用可观测性方案来分析问题与数据（Prometheus、Thanos、Grafana Loki 等）<https://www.cncf.io/online-programs/cncf-on-demand-webinar-observability-in-5g-networks/>
2. 在这场研讨会中，CNCF 分享了如何用 Kuma 的 OpenTelemetry 支持，为云原生应用做服务网格可观测性。观看地址：<https://www.cncf.io/online-programs/cloud-native-live-streamline-service-mesh-observability-with-kuma-opentelemetry/>
3. 下面这场研讨会同样出现在 CNCF 的节目里，主题是可观测性与 FinOps。缺乏成本可见性、以及缺乏能跨厂商通用的标准化 FinOps 实践，会成为显著的经营障碍。看完这场研讨会，理解云成本优化的机会在哪里：<https://www.cncf.io/online-programs/cncf-on-demand-webinar-finops-observability-monitoring-kubernetes-cost-with-opencost/>

## 3 个顶级可观测性项目

1. [Cilium](https://cilium.io) 是一个新兴的开源项目，它与 [eBPF](https://thenewstack.io/performant-and-programmable-telco-networking-with-ebpf/) 结合，可以为电信领域扩展可观测性、性能分析与监控能力。关于这套组合方案的更多内容：<https://thenewstack.io/cilium-cncf-graduation-could-mean-better-observability-security-with-ebpf/>
2. Argo 是另一个广受欢迎、被广泛采用的项目，同样被 CNCF 接纳。自 2022 年 12 月起，它已成为 CNCF 的毕业项目，目标是简化、理顺并增强 workflow 执行、K8S 集群管理与 GitOps。更多内容见项目主页：<https://www.cncf.io/projects/argo/>
3. Jaeger 是 CNCF 中专注于分布式追踪能力的项目。<https://www.cncf.io/projects/jaeger/>

## 结语

感谢 CNCF 一直以来的出色工作、贡献与社区投入。在 2023 年收尾、望向 2024 年之际，我相信未来的重心会从这批扎实的基线项目与资源，转向更以[开发者可观测性](https://lightrun.com)为中心的方案，并叠加先进的 GenAI 能力，让开发者把可观测性的技能与能力提升到下一个层级。把标准 APM 工具与既有开源遥测项目、以及更高阶的可观测性结合起来，有可能重塑整个可观测性版图，并支撑过去几年我们看到不断壮大的 shift-left 趋势。

---

## 总结

- **清单的隐含筛选标准是「能立刻用」**：4 篇博客都在讲具体做法（层级划分、反模式、日志标准、排障流程），没有一篇在讲规范或指标设计；研讨会则各自绑定一个可复现的场景（5G、Kuma + OTel、OpenCost）。
- **三类资源回答不同问题**：博客解决「概念怎么想」，研讨会解决「工具怎么串」，项目解决「用哪个实现」。按这个顺序读，比按年份读更有效。
- **对 2024 的判断值得单独记下**：作者认为增量会出现在「开发者可观测性 + GenAI」这一侧，而不是再增加一层的 APM。这个判断本质上是 shift-left 的延伸——把可观测性从运维的看板挪到开发者的本地循环里。
- **注意清单的时效性**：文中引用的 Argo 毕业时间（2022-12）、Cilium 的状态、Fluentd 的生态位都是 2023 年底的快照，引用前建议先核对项目当前状态。
- 一句话：把它当索引，不要当结论——真正有价值的仍是每一篇原始材料里的细节。
