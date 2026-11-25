# Kubernetes v1.31「Elli」：一位内部参与者视角

> 原文标题：Kubernetes v1.31, Elli: an insider view!
> 原文链接：https://www.cncf.io/blog/2024/08/29/kubernetes-v1-31-elli-an-insider-view/
> 发布日期：2024-08-29
> 原文作者：Matteo Bianchi

---

## 核心要点

- Kubernetes 每个版本都由一支 **35–40 人的 Release Team** 志愿团队驱动，全程约 **14 周**，与各开发子团队并行工作。
- 作者以 **v1.31 的 Comms Shadow（沟通组影子成员）**身份参与，职责是协调该版本的博客与 PR，并与 `sig-docs`、`sig-docs-blogs` 对接。
- v1.31 的重点不是某个颠覆性特性，而是延续 v1.30 的收尾工作、同时引入大量**藏在 feature gate 之后的 alpha 变更**——项目对稳定性的优先级高于新功能数量。
- 作者最看重的四项变化：DRA 与 GPU 管理相关增强，cgroups v1 进入维护模式（仅保留安全更新），网络层改进（Pod/Service 动态 CIDR、kube-proxy 对接云端负载均衡），以及围绕持久卷的存储层改动与新增指标。
- 他认为 v1.32 之后的主线是让 Kubernetes 更「中立」——`kubectl` 迁往独立仓库、减少云厂商绑定；同时更偏向 AI 与 Stateful 工作负载。

## 导读

这不是一篇 release notes，而是一份志愿者复盘：Kubernetes 的发版流程长什么样、Comms 角色具体在协调什么、一个新人如何被塞进这台 35–40 人的机器里运转 14 周。作者 Matteo Bianchi 以 v1.31 沟通组影子成员的身份，把 Release Team 与 SIG 的分工讲清楚了，也顺手给出了他对该版本最在意的几项变更，以及对 v1.32 之后方向的判断。读完之后，你会对「Kubernetes 版本号背后的组织成本」有一个具体得多的印象，也能明白想参与贡献为什么不一定非得从写代码开始。

---

Kubernetes 的发布流程由社区驱动，这一点已经持续很久了。我以 v1.31 Comms Shadow 的身份参与其中，下面说说过程如何、我又学到了什么。

*（原文此处为配图：Elli，本次发布的「领头犬」，非常可爱！）*

## 到目前为止的故事

我本来就了解 Kubernetes 的发布生命周期。做 SRE 的时候我一直关注它，因为我的职责之一就是执行集群升级、落实 release notes 里的建议等等。

一切始于一个社区，就像所有好故事一样。我的朋友兼同事 Alessandro Vozza 把申请 release shadow 的 Google 表单链接发给我，我填了。对着那张表单我盯着看了好几分钟，不确定要不要提交，最后还是点了提交，然后飞快地把页面关掉了。

几天过去。我收到一封邮件，上面写着……
我被选上了？！

于是我的旅程可以说始于一场巧合。
不过我很高兴它开始了！

## 做不做 Shadow？

这段影子经历在很多方面都让我收获颇丰。

首先，我认识了很多新朋友，他们和我处在同一个领域，共同点是都热爱开源。其次，我把自己放到一个从未见过的流程里去检验；虽然我在工作经历中积累了相当多的软件交付经验，但要在这样一个庞大的开源社区项目里完成自我 onboarding，仍然是个不小的挑战。

最后，也是最重要的一点（开玩笑）：我可以向朋友们炫耀，Kubernetes 官方博客上有我的名字——[**这里**](https://kubernetes.io/blog/2024/07/19/kubernetes-1-31-upcoming-changes/)和[**这里**](https://kubernetes.io/blog/2024/08/13/kubernetes-v1-31-release/)都有。

*我该不该也去做 shadow？*
该，去做吧！

## Comms 这个角色

*我到底签了什么？*

我被分配到 Comms shadow，这是我的第一志愿，原因是我最近（差不多一年前了）才[**转到了 DevRel 方向**](https://blog.mb-consulting.dev/wtf-is-devrel-18cc6c82abf9)。

Comms 角色负责协调该版本的博客与 PR，包括最后那场涉及 CNCF 和各位 release lead 的线上研讨会。
我们要跟踪 PR 进展，并与 `sig-docs`、`sig-docs-blogs` 沟通，确保我们准确地传达给每一位 Kubernetes 用户：这个版本会为他们带来什么价值。

Comms 只是「Release Team」这台复杂机器上的一个零件——这台机器由 **35–40 名志愿者**组成，运转约 **14 周**，与多个开发子团队并行，把下一个 Kubernetes 版本交到用户手上。

## Release Team

我试着用几句话解释它。

为了建立整体认识，我们先退一步，看看组成 Kubernetes 的（部分）部件。
先想象一个极度简化的架构：

- Cloud provider controller
- Nodes 与计算
- kube-api-server
- kubectl
- 存储层
- kube-proxy 与网络层

过度简化地说：Kubernetes 的每个主要组件通常都「挂」着一个垂直方向的 SIG。

Special Interest Group（特别兴趣小组）是由对该组件及其演进特别感兴趣的开发者组成的子社区——*是的，也存在横向的、按项目划分的 SIG，但本文没法把整个结构讲全*。
这些 SIG 既负责开发，也负责技术评审：代码 PR、文档与博客。

Release Team 作为一个整体，通过监督并执行版本成功所必需的操作来辅助和支持各 SIG，包括但不限于：

- 分诊并跟踪 GitHub 上的 KEP（[**Kubernetes Enhancement Proposal**](https://github.com/kubernetes/enhancements/tree/master/keps)）issue；
- 跟踪 CI/CD 与 TestGrid 的结果；
- 确保文档存在且对用户有用；
- 支持博客撰稿；
- 编写带升级建议的 release notes；
- 切出 git 分支并在 GitHub 上打 release tag；
- 产出并发布版本产物；
- 对外传达版本内容。

> 💡 **译注**：为什么这些「杂事」需要一个独立团队而不是由 SIG 顺手做？因为发版是一条**跨 SIG 的横向流水线**，任何一个 SIG 都可能阻塞它，但没有任何一个 SIG 对「整条流水线按时走完」负责。Release Team 的价值就在于它只对时间线和交付物负责，把各 SIG 从协调成本里解放出来——这也是为什么作者说它「辅助」而非「领导」SIG。

还想了解更多角色，可以查阅它们的[**handbook**](https://github.com/kubernetes/sig-release/tree/master/release-team/role-handbooks)。

## v1.31 有什么特别之处？

这个版本里，Kubernetes 团队继续推进前几个版本遗留的若干事项，包括 v1.30「Uwubernetes」——*没错，release lead 在决定版本主题与代号时非常有创意*——但也新增了相当多的「alpha」变更，它们不一定达到生产可用，而且藏在 feature gate 之后。对这样一个巨型项目来说，稳定性非常重要。

这个版本里我最喜欢的变更如下：

- 一批与 DRA 以及 Kubernetes 上 GPU 管理相关的增强——AI 优先！
- 把 cgroups v1 支持移入维护模式（仍包含安全更新），所有新特性只面向 cgroups v2。
- 网络改进：Pod 与 Service 的动态 CIDR，kube-proxy 连通性增强并可对接云厂商负载均衡……
- 一批围绕持久卷的存储层改动，同时补上了更多有用的指标！

## v1.32 及之后会有什么特别之处？

这个版本已经给了我们一些关于 Kubernetes 未来的暗示。

在我看来，主要目标之一是把 Kubernetes 变成一个真正中立的工具：不再被云厂商绑定，不依赖外部组件——`kubectl` 迁往它自己的仓库，还有更多改动用来确保最大程度的互操作性！

一个不受欢迎的观点：把 Kustomize 从 `kubectl` 里移除——抛开它会破坏大量遗留流水线这件事不谈，这主意一点都不坏。

我读过[**这份提案**](https://github.com/kubernetes/enhancements/issues/4706)，它没有在 v1.31 通过，大概率也不会很快通过，但话还是这么说。
技术债对公司是风险，对开源不是；别误会，我不是说应该马上推行，但……再过 2–3 个版本呢？

在把它正式宣布并妥善弃用之后？当然可以！

总之，回到后续版本会有什么特别之处：我认为 Kubernetes 正在、也将越来越偏向 AI，同时继续改进对 Stateful 工作负载的支持。我觉得这是个好方向，前提是我们不因此放弃其他用例。

越来越多的人在 Kubernetes 上跑 ML/AI 和数据存储，能亲眼看到这个变化让我很兴奋。

## 趣味事实

*（原文此处为配图：我炫耀一下 Falco 毕业项目的 T 恤！）*

- 因为我在 Release Team 的参与，荷兰 Kubernetes Podcast 的可爱主持人们采访了我——你可以在[**这里**](https://www.k8spodcast.nl/afleveringen/aflevering-63-kubernetes-v1-31-elli)收听那一期。再次感谢 Ronald 和 Jan 邀请我。
- 我被邀请担任 v1.32 的 Comms Lead，我会尽力履行好职责，尤其会专注于指导我的影子成员，并找到下一任 Comms Lead。
  想申请吗？这是申请成为 v1.32 Release Shadow 的表单——你可以在[**这个链接**](https://docs.google.com/forms/d/e/1FAIpQLSdb60FW9aYIepSdXIWexQIKNJ8m3JSqHZ6kkH3Q_I7XP9OVYA/viewform)**找到它。**
- 九月中下旬你会在[**伦敦 SREDay**](https://sreday.com/2024-london/)看到我演讲，十一月还会在盐湖城的 Cloud Native Rejekts 和 KubeCon NA 出没。见到我记得打个招呼！
- **我正在找工作。** 如果你的公司需要一位（远程）Cloud Engineer、Platform Engineer、DevRel 或 Software Engineer——60% 是基础设施与 Kubernetes，40% 是软件，外加一点领导力、100% 团队协作，那就[**在 LinkedIn 上找我**](https://www.linkedin.com/in/mbianchidev/)吧——B2B 合同与全职岗位都可以。

## 结语

收尾之前说几句。

对所有共事过的人，我感谢不尽——完整名单[**在这里**](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.31/release-team.md)。
与 Release Team 一起把 v1.31 带到这个世界上，是我的荣幸。❤️

v1.32 见！

以上就是全部内容，来自你新晋最喜欢的 Cloud Native Avocado🥑
我的所有链接都在 👉 [**这里**](https://mb-consulting.dev/all-links)。

回头见，ciao！

## 总结

- **发版是组织工程，不是代码工程。** 35–40 人、14 周、横跨数十个 SIG，Release Team 的存在本身就是 Kubernetes 治理模式的样本：它对时间线负责，而技术正确性仍归 SIG。
- **参与贡献不必从写代码开始。** Comms、文档、CI/TestGrid 跟踪、release notes 撰写都是正式角色，且有 handbook 可循；对想进入社区但暂无深度内核经验的人，这是最低摩擦的入口。
- **读懂 release blog 的分量分级。** 作者特意指出 v1.31 有大量 alpha 变更藏在 feature gate 之后——看到「新增特性」时先确认阶段（alpha/beta/stable），否则容易把试验性 API 当生产可用。
- **两个方向性判断值得记下**：一是 cgroups v1 进入维护模式，意味着新特性只在 v2 上出现，老节点该规划迁移了；二是 `kubectl` 与 Kustomize 的解耦讨论，反映的是「减少云厂商与工具绑定」这条主线。
- 一句话概括：这篇文章最有用的部分不是它推荐的特性，而是它对「一个 K8s 版本如何被组织生产出来」的第一手描述。
