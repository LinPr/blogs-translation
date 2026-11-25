# Linkerd 2.9 发布：全量 mTLS、ARM 支持，以及更多

> 原文标题：Announcing Linkerd 2.9: mTLS for all, ARM support, and more!
> 原文链接：https://www.cncf.io/blog/2020/11/09/announcing-linkerd-2-9-mtls-for-all-arm-support-and-more/
> 发布日期：2020-11-09
> 原文作者：William Morgan

---

## 核心要点

- Linkerd 2.9 把零配置 mTLS 从「仅 HTTP」扩展到**所有 TCP 连接**，安装完成的那一刻起，网格内所有端点间的 TCP 流量都会被透明加密并认证。
- 证书每 24 小时自动轮换一次，TLS 身份自动绑定到 Pod 的 Kubernetes ServiceAccount，应用侧无需改代码、甚至不需要知道。
- 代理从单核运行时升级为**多核运行时**，单个 Pod 的吞吐与并发能力随之提升；ARM 架构（如 AWS Graviton、树莓派集群）也在本版本获得支持。
- 支持 Kubernetes 新的 service topology 特性，可以表达「请求尽量留在本节点」「请求尽量留在本区域」这类路由偏好，大应用能省下可观的跨区流量成本。
- 其他改进包括自带 Prometheus（bring-your-own-Prometheus）、支持 Kubernetes 1.19、支持认证式 Docker 仓库、Ingress 级负载均衡（如会话粘连）、fish shell 补全，以及仪表盘的西班牙语翻译。

## 导读

这是一篇发布公告，回答「Linkerd 2.9 到底带来了什么、值不值得升级」。最实质的变化是 mTLS 的覆盖面：从 HTTP 扩展到全部 TCP，并且默认开启、零配置、证书 24 小时轮换、身份绑定 ServiceAccount——这让 Linkerd 成为 Kubernetes 上落地零信任的一个现成底座。第二层次的变化是性能与平台适配：多核代理运行时提升单 Pod 吞吐，ARM 支持让低成本算力可用，service topology 支持则直接对应跨可用区流量的账单。读完你能判断这一版对安全、成本、多架构三个方向分别意味着什么，也知道接下来 Linkerd 会把重心放在授权策略与精简控制面。

---

我们非常高兴地宣布 Linkerd 2.9 发布——这是迄今为止最好的 Linkerd 版本！这个版本把 Linkerd 的零配置双向 TLS（mutual TLS，mTLS）支持扩展到**所有 TCP 连接**，使 Linkerd 在安装那一刻就能透明地加密并认证集群内的全部 TCP 连接。2.9 还增加了 ARM 支持，引入面向更高吞吐的新多核代理运行时，新增对 Kubernetes service topology 的支持，以及更多更多。

这个版本凝聚了 50 多位贡献者的辛勤工作。特别感谢 [Abereham G Wodajie](https://github.com/Abrishges)、[Alexander Berger](https://github.com/alex-berger)、[Ali Ariff](https://github.com/aliariff)、[Arthur Silva Sens](https://github.com/ArthurSens)、[Chris Campbell](https://github.com/campbel)、[Daniel Lang](https://github.com/mavrick)、[David Tyler](https://github.com/DaveTCode)、[Desmond Ho](https://github.com/DesmondH0)、[Dominik Münch](https://github.com/muenchdo)、[George Garces](https://github.com/jgarces21)、[Herrmann Hinz](https://github.com/HerrmannHinz)、[Hu Shuai](https://github.com/hs0210)、[Jeffrey N. Davis](https://github.com/penland365)、[Joakim Roubert](https://github.com/joakimr-axis)、[Josh Soref](https://github.com/jsoref)、[Lutz Behnke](https://github.com/cypherfox)、[MaT1g3R](https://github.com/MaT1g3R)、[Marcus Vaal](https://github.com/mvaal)、[Markus](https://github.com/mbettsteller)、[Matei David](https://github.com/mateiidavid)、[Matt Miller](https://github.com/mmiller1)、[Mayank Shah](https://github.com/mayankshah1607)、[Naseem](https://github.com/naseemkullah)、[Nil](https://github.com/c-n-c)、[OlivierB](https://github.com/olivierboudet)、[Olukayode Bankole](https://github.com/rbankole)、[Paul Balogh](https://github.com/javaducky)、[Rajat Jindal](https://github.com/rajatjindal)、[Raphael Taylor-Davies](https://github.com/tustvold)、[Simon Weald](https://github.com/glitchcrab)、[Steve Gray](https://github.com/steve-gray)、[Suraj Deshmukh](https://github.com/surajssd)、[Tharun Rajendran](https://github.com/tharun208)、[Wei Lun](https://github.com/WLun001)、[Zhou Hao](https://github.com/zhouhao3)、[ZouYu](https://github.com/Hellcatlk)、[aimbot31](https://github.com/aimbot31)、[iohenkies](https://github.com/iohenkies)、[memory](https://github.com/memory) 和 [tbsoares](https://github.com/tbsoares) 的付出！

## 零信任，零配置，默认开启的双向 TLS

Linkerd 已经在好几个版本中提供透明的、默认开启的双向 TLS——但仅限于 HTTP 流量。本版本中我们去掉了这个前提。现在，Linkerd 会自动加密并校验网格内端点之间的**所有** TCP 连接，包括每 24 小时自动轮换一次 Pod 证书，以及自动把 TLS 身份绑定到 Pod 的 Kubernetes ServiceAccount。一如既往，这对应用是 100% 透明的，不需要改代码，甚至不需要开发者了解这件事。

> 💡 **译注**：mTLS 里「双向」的关键在于**双方都要出示证书**，因此它同时提供了加密（防窃听）和身份认证（防冒充）两种能力。Linkerd 之所以能做到零配置，是因为它在每个 Pod 旁注入一个 sidecar 代理，由代理持有与该 Pod ServiceAccount 绑定的证书并终止/发起 TLS——应用进程看到的仍是明文连接，加密在代理之间完成。也正因为身份来自 ServiceAccount，后续的授权策略才有「谁在调用谁」这个可靠的判据。

这种自动 mTLS 对 Kubernetes 用户迈向零信任安全是巨大的一步。通过把加密与认证做到 Pod 边界（Kubernetes 中最小的执行单元），Linkerd 以现代的零信任形态提供了「传输中加密」。在接下来的版本中，我们会把这一安全优先的特性集扩展到策略与执行（policy and enforcement），基础正是 mTLS 所提供的强密码学身份与机密性保证。

## 新的多核代理运行时

与其他服务网格（如 Istio）相比，Linkerd 的极速与极低内存占用主要归功于它底层的 Rust「微代理」——Linkerd2-proxy（详见 Eliza Weisman 的[深入剖析文章](https://linkerd.io/2020/07/23/under-the-hood-of-linkerds-state-of-the-art-rust-proxy-linkerd2-proxy/)）。这种速度让单核运行时足以应付过去的需求——但单核终究有上限。在 Linkerd 2.9 中，我们把代理升级为多核运行时，单个 Pod 因此可以获得更高的吞吐与并发。

这一改动在 Linkerd 本已极低的延迟基础上又带来了进一步的性能提升。接下来几周我们会发布基准测试，说明你能从 Linkerd 2.9 中期望多少收益。

## ARM 支持

Linkerd 2.9 还引入了被反复要求的 ARM 支持！无论你是想用 [AWS Graviton](https://aws.amazon.com/ec2/graviton/) 这类 ARM 算力来降本，还是只想在自己的树莓派集群上跑 Linkerd，现在都可以了。特别感谢 GSoC 学生 [Ali Ariff](https://github.com/aliariff) 贡献了这个特性。

## 支持 Kubernetes service topology

Linkerd 2.9 引入了对 Kubernetes 新 service topology 特性的支持！这意味着你现在可以表达诸如「请求应留在本节点」「请求应留在本区域」这样的路由偏好。这能带来显著的性能提升与成本节省，对较大的应用尤其如此。特别感谢 CommunityBridge 参与者 [Matei David](https://github.com/mateiidavid) 贡献了这个特性。

## 以及更多！

Linkerd 2.9 还有大量其他改进、性能增强与 bug 修复，包括：

- 新增 bring-your-own-Prometheus 选项，供希望跳过 Linkerd 自带 Prometheus 集群、直接使用自己那套的用户
- 新增对 Kubernetes 1.19 的支持
- 新增对认证式 Docker 仓库的支持
- 新增 Ingress 级负载均衡决策支持，例如会话粘连（session stickiness）
- CLI 新增 fish shell 补全
- 仪表盘新增西班牙语翻译（也欢迎帮我们翻译成你的语言！）
- 以及更多更多。

详见[完整发布说明](https://github.com/linkerd/linkerd2/releases/tag/stable-2.9.0)。

## Linkerd 的下一步

Linkerd 背后的势头持续让我们惊讶。**HP**、**H-E-B**、**Microsoft**、**Clover Health**、**Mercedes Benz**、**Purdue University Global**、**PriceKinetics** 等公司最近都采用 Linkerd 来支撑其关键业务基础设施。而这才刚刚开始。在接下来的几个版本中，我们会继续加倍投入许多工程师告诉我们的 Linkerd 两大价值主张：**安全**与**简洁**。

- **安全**：许多有安全意识的用户告诉我们，Linkerd 零配置、默认开启的 mTLS 是他们在 Kubernetes 工具箱里实现零信任最有力的工具。未来几个版本我们会继续扩展这方面的能力，尤其是授权与策略领域。
- **简洁**：我们一再听到用户说，他们是在经历过一片令人眼花缭乱、充满过度复杂与清单式项目的服务网格版图之后才来到 Linkerd 的。未来几个版本，我们会通过改进控制面模块化、缩减必需组件集合，努力让 Linkerd 更小、更简单。

一句话：服务网格不必复杂，安全也不必艰难。Linkerd 的未来建立在这些信念之上，我们希望它们也能与你共鸣。

## 今天就试一试

准备好试用 Linkerd 了吗？一直通过[每周 edge 发布](https://linkerd.io/2/edge)跟踪 2.x 分支的用户已经见过这些特性了。无论哪种情况，你都可以运行下面的命令下载稳定的 2.9 版本：

```
curl https://run.linkerd.io/install | sh
```

在用 Helm？参见我们的[用 Helm 安装 Linkerd 指南](https://linkerd.io/2/tasks/install-helm/)。要从旧版本升级？也没问题：参见[Linkerd 升级指南](https://linkerd.io/2/tasks/upgrade/)，了解如何使用 `linkerd upgrade` 命令。

## Linkerd 属于所有人

Linkerd 是一个社区项目，由[云原生计算基金会](https://www.cncf.io/)托管。Linkerd [承诺开放治理](https://linkerd.io/2019/10/03/linkerds-commitment-to-open-governance/)。如果你有特性需求、问题或意见，我们非常欢迎你加入这个快速成长的社区！Linkerd 托管在 [GitHub](https://github.com/linkerd/)，我们在 [Slack](https://slack.linkerd.io/)、[Twitter](https://twitter.com/linkerd) 和[邮件列表](https://linkerd.io/2/get-involved/)上都有活跃的社区。来一起玩吧！

---

## 总结

- 2.9 的核心变化是 mTLS 覆盖面从 HTTP 扩到全部 TCP：默认开启、零配置、证书 24 小时轮换、身份绑定 ServiceAccount，对应用完全透明。
- 安全收益要与「做到了 Pod 边界」一起理解：加密到最小执行单元才谈得上零信任，也因此为后续的策略与强制（policy / enforcement）打好了身份基础。
- 性能与成本两条线同时推进：多核代理运行时提升单 Pod 吞吐，service topology 让流量尽量留在本节点/本区域，直接对应跨区流量账单。
- ARM 支持让 Graviton 这类低成本算力以及树莓派等边缘场景可用，这是此前被反复要求的能力。
- 适用边界要清醒：mTLS 解决的是传输加密与身份认证，不覆盖应用层授权（2.9 尚未提供 policy），也拿不到应用自定义指标。
