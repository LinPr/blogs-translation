# CNCF 毕业项目最近很忙！这里是各项最新进展

> 原文标题：CNCF Graduated projects have been busy! Here are the latest updates
> 原文链接：https://www.cncf.io/blog/2024/03/13/cncf-graduated-projects-have-been-busy-here-are-the-latest-updates/
> 发布日期：2024-03-13

---

## 核心要点

- Cilium 1.15 带来 Gateway API 路由、BGP 的会话认证、Hubble 网络排障改进，以及基于 Terraform / OpenTofu 的安装 provider，并做了大量可扩展性优化。
- Istio 的 ambient 模式进入 beta：用**共享的节点级轻量代理**替代 sidecar，提供 mTLS 指标与四层授权策略，从而把 Istio 的生命周期与应用的部署解耦。
- Flux 通过第二次安全审计且**零 CVE**，并发布首个 GA 版本 Flux 2.2.0，当前版本 2.2.3。
- Linkerd 2.15 支持 **mesh expansion**，可把跑在传统 VM 或集群外的应用接进网格；2.16 已在筹备中。
- OPA 计划在 2024 年发布 **OPA 1.0**，主要变更是 Rego 语法；`opa fmt` 新增 Rego v1 开关，可批量升级已有策略文件。
- Kubernetes SIG Storage 的 ReadWriteOncePod PV 访问模式已 GA，保证同一时刻只有一个 Pod 能写该卷。

## 导读

这是 CNCF 在 KubeCon + CloudNativeCon Europe 2024 前夜放出的「毕业项目快讯」合集：13 个项目各自用一段话交代自己最近干了什么、下一步要做什么。它没有技术深度，但信息密度在于**横切面**——把 Cilium、Istio、Linkerd 放在一起看，会发现 2024 年初服务网格与网络层的主旋律都是「去掉 sidecar 与节点级共享」；把 Flux、OPA、Harbor 放在一起看，则是供应链与策略层的语法／分发格式大版本切换。读者可以用它做一次生态盘点，也可以当成选型时的版本雷达。

---

我们很高兴地宣布一批毕业项目（graduated project）的进展。下面是各项目团队最新消息的一部分（并非全部），完整的细节可以看[这段视频](https://youtu.be/sHSEmDgXrVI)——它将在 [KubeCon + CloudNativeCon Europe 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/?utm_source=www&utm_medium=homepage&utm_campaign=kubeconeu24&utm_content=hero&__hstc=60185074.297be9e3027cb492e63d5e1b25832345.1706647740584.1710192482016.1710274675790.35&__hssc=60185074.24.1710274675790&__hsfp=3350002217) 上首播。

> 💡 **译注**：CNCF 的「毕业（graduated）」是成熟度阶梯的最高一级，意味着项目已被证明可在生产环境大规模使用、有独立治理与多家厂商投入。所以这篇合集的性质不是「新项目推荐」，而是对**已经在跑关键负载的那些组件**做版本盘点——它们任何一次默认行为的变更，都可能影响你的升级窗口。

## [Cilium 项目](https://www.cncf.io/projects/cilium/)

我们刚刚发布了 1.15，带来了大量新特性，比如用 Gateway API 支持把流量路由进集群、为 BGP 提供会话认证。Hubble 也有许多改进，帮你排查网络问题；我们新增了一个用 Terraform 或 OpenTofu 安装的 provider，还做了大量可扩展性方面的优化。

## [CloudEvents](https://www.cncf.io/projects/cloudevents/)

与其他项目不同，我们会采取非常克制的节奏，因为 CloudEvents 是一套用于互操作的约定，作为项目，我们现在的职责是让这个基础对每一个在它之上构建的人都保持稳定。有一个领域我们迭代得很快，那就是 X Registry。

## [Envoy](https://www.cncf.io/projects/envoy/)

Envoy 代理项目有令人兴奋的更新。我们以扩展的形式加入了 HTTP basic 认证，并为 H2 连接切换到了新的并发类型（conduit type），大幅提升了安全性。Envoy Mobile 项目也有更新：移动端二进制体积现在显著变小，我们还为 Envoy Mobile 加上了 XDS 支持。

## [Falco](https://www.cncf.io/projects/falco/)

那么 Falco 的未来是什么？我们在寻找与各种开发者触点更深度的集成。我们想要更多检测能力、更丰富的信号，以及与版本控制系统、云日志之类的东西更深度的整合。如果你想帮忙，欢迎在 KubeCon + CloudNativeCon Europe 2024 的 [Project Pavilion](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/project-engagement/#project-pavilion) 来找我们。

## [Fluentd](https://www.cncf.io/projects/fluentd/)

我们宣布 Fluentd Version 3，它带来了令人兴奋的新特性：更高的性能、对 HTTP Version 2 的新支持、gRPC remote、一个面向 logs、metal 和 traces 的 right extended processor，以及面向 Mac 和 Windows 的新 metal collectors（此段为演讲转写稿，其中 "metal"、"right extended processor" 等词明显是语音识别错误，原文如此；准确特性请以 Fluentd v1.17 的 release notes 为准）。

## [Flux](https://www.cncf.io/projects/flux/)

最近我们完成了第二次安全审计，好消息是**没有发现任何 CVE**——感谢 CNCF、Open Source Technology Improvement Fund 和 Trail of Bits 让 Flux 保持安全。12 月我们切出了第一个正式可用版本 Flux 2.2.0，现在我们已经在 2.2.3 版本上。

## [Harbor](https://www.cncf.io/projects/harbor/)

2023 年 12 月我们发布了 Harbor 2.10。我们开始做 SBO 集成，还加了一个新接口来创建 robot account 并赋予其完整访问权限，这样你就能实现所有基础设施需求。这里最重要的更新是即将发布的 distribution 第 3 版。

## [Istio](https://www.cncf.io/projects/istio/)

有了 ambient 模式，Istio 现在更好了，它将在我们下一个版本中进入 beta。Ambient 使用一个轻量级的共享节点代理作为安全覆盖层，来提供双向 TLS 指标和四层授权策略。通过从数据平面移除 sidecar，我们把 Istio 的生命周期与应用程序的部署解耦了。

> 💡 **译注**：这里的「解耦生命周期」是 ambient 模式真正的价值所在。sidecar 模式下，每个 Pod 里都塞了一个 Envoy，升级 Istio 版本 = 重启所有业务 Pod，网格团队和业务团队的发布节奏被迫绑定；而 ambient 把 L4 能力下沉到每个节点一个 ztunnel，L7 能力再用按需的 waypoint proxy 提供。代价是排查问题时「跳数」变多——从「一个 Pod 里两个容器」变成「Pod → ztunnel → waypoint」。

## [Keda](https://www.cncf.io/projects/keda/)

过去几个月我们花时间改进了认证体系，现在我们对所有主流云厂商都有扎实的支持。我们也扩展了监控栈。目前我们支持 parameters、metrics、OpenTelemetry 和 ING cloud events。

## [Linkerd](https://www.cncf.io/projects/linkerd/)

来自 Linkerd 世界的有两个激动人心的公告。第一是 Linkerd 2.15 的发布，它增加了 mesh expansion。也就是说，Linkerd 能够把你跑在集群外的应用（运行在传统虚拟机或其他地方）接入网格。第二个公告是即将到来的 Linkerd 2.16 版本。

## [Open Policy Agent](https://www.cncf.io/projects/open-policy-agent-opa/)

今年我们计划发布 OPA 版本 1，其中值得注意的是包含了一些 Rego 语法的变更。新语法在今天的 pre version 1 发布中已经可用，你可以使用 OPA format 命令搭配一个新的 Rego version 1 开关，把现有策略文件更新为 V1 就绪。

## [Rook](https://www.cncf.io/projects/rook/)

我们有一系列更新，包括多网络（multi-networking）改进、面向 FRBD 和 FFS 的容灾方案，以及许多其他工程改进。Rook 1.14 很快就会发布。

## [Vitess](https://www.cncf.io/projects/vitess/)

自上次更新以来，Vitess 团队投入了大量精力集成外键支持。现在可以为尚未分片的 keyspace 启用外键管理模式，让用户能够在享受其他特性的同时使用外键。此外，我们引入了对时间点恢复（point in time recovery）的原生支持，并对查询兼容性和自动恢复做了全面改进。

## [Kubernetes SIG Storage](https://www.youtube.com/watch?v=dsEeQqRSg74)

我们有一些令人兴奋的更新。ReadWriteOncePod 的 PV 访问模式现在已正式可用（general availability），它保证同一时刻只有一个 Pod 能写入该卷。此外，节点扩容（node expansion）现在也已正式可用。在扩容之外，我们还带来了一个全新的特性——存储类警告属性（warning attributes）。

> 💡 **译注**：这一段的原文是主题演讲的语音转写稿，最后两句（"node expense"、"feature warning attributes class"）明显是 ASR 识别错误，含义无法从文本本身确定。此处按上下文（SIG Storage 在 2024 年推进的 ReadWriteOncePod GA 与 volume expansion GA）做了保守还原；如果你要引用这一条，请以 [SIG Storage 的官方更新](https://www.youtube.com/watch?v=dsEeQqRSg74)为准，而不要以本文为准。

---

***如果你正准备前往 [KubeCon + CloudNativeCon Europe 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)，请在 3 月 22 日的主题演讲中观看[完整视频](https://youtu.be/sHSEmDgXrVI)。同时也不要错过 [Project Pavilion](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/project-engagement/#project-pavilion)，在那里你可以更深入地探索这些突破，如果不知道从哪开始，还能参加导览。***

---

## 总结

- **网络与网格层的共同方向是「减少每 Pod 开销」**：Cilium 1.15 在路由与可观测性上补课，Istio ambient 进 beta、Linkerd 2.15 做 mesh expansion，本质都在把数据平面从「每个 Pod 一份」变成「每个节点/每个边界一份」。
- **大版本语法迁移要提前排期**：OPA 1.0 改 Rego 语法（可用 `opa fmt` + Rego v1 开关批量升级），Harbor 等 distribution 3 的发布也在路上——这类变更通常有兼容期，但不会无限长。
- **安全审计是毕业项目的常规动作，不是新闻**：Flux 第二次审计零 CVE，说明「审计 → 修复 → 再审计」已经形成闭环；对使用方来说，值得关注的是审计范围而非结论本身。
- **存储层的 GA 信号**：ReadWriteOncePod 解决了「同一卷被多个 Pod 同时写」这个长期靠约定规避的问题，对有状态负载的 StatefulSet 是实质性的约束强化。
- **这份合集是版本雷达而非技术文档**：13 段话里几乎没有实现细节，要判断是否影响自己，需要顺着正文链接回到各项目自己的 release notes。

一句话总结：2024 年春季的毕业项目更新，主线是「去 sidecar 化 + 语法/格式大版本切换」，升级前请逐个确认默认行为变更。
