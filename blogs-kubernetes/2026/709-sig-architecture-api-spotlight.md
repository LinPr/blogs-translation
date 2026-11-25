# 聚焦 SIG Architecture：API 治理

> 原文标题：Spotlight on SIG Architecture: API Governance
> 原文链接：https://kubernetes.io/blog/2026/02/12/sig-architecture-api-spotlight/
> 发布日期：2026-02-12
> 原文作者：Frederico Muñoz（SAS Institute）

---

## 核心要点

- API 治理的范围远不止 REST API：命令行参数、配置文件、二进制启动方式、与容器运行时的通信、数据持久化格式都算 API，只是受众更窄。
- 核心矛盾是「保持稳定」与「允许演进」：稳定性的代价是不变，而项目的目标包含成长，治理就是在这两者之间划线。
- CRD 是分水岭：它让任何人可以定义任何 API（最初连 schema 都不要求），把治理重心从「审查每一个字段」变成「给 CRD 作者提供与内置类型相当的校验能力」。
- 内置的 CRD 校验规则（validation rules）最近几个版本才 GA，加上 ratcheting validation，才做到「引导写法收敛而不破坏存量对象」。
- 参与方式：从一个小 API 改动入手，全程跟完设计、实现、评审，用视频会议的高带宽评审代替啃完那份冗长的 conventions 文档。
- 关注兼容性的理由是用户：即便代价是更慢、更多重复劳动，也要兑现「不会破坏你的集成」这个承诺。

## 导读

SIG Architecture Spotlight 系列的第五篇，访谈对象是 API Governance 子项目的负责人 Jordan Liggitt。这篇对话没有讲具体特性，而是解释了 Kubernetes 里「API 治理」这件事的组织逻辑：为什么它既要在 KEP 设计阶段介入、又要在实现阶段兜底；为什么 Custom Resource 的出现让治理从「控制每一个字段」转向「给外部作者一套可验证的规则」；以及 API Machinery、SIG Architecture、各领域 SIG 三者之间怎么分工。如果你曾困惑于 Kubernetes 为什么对字段命名字段类型如此固执，或者想知道一份 API 提案要经过哪些关口，这篇是最好的入口。

---

*这是 SIG Architecture Spotlight 系列的第五篇访谈，该系列覆盖不同的子项目，本次我们讨论的是 [SIG Architecture: API Governance](https://github.com/kubernetes/community/blob/master/sig-architecture/README.md#architecture-and-api-governance-1)。*

在这次 SIG Architecture 聚焦中，我们与 API Governance 子项目的负责人 [Jordan Liggitt](https://github.com/liggitt) 进行了对话。

## 介绍

**FM：Jordan 你好，感谢你抽出时间。先谈谈你自己、你的角色，以及你是怎么参与 Kubernetes 的吧。**

**JL**：我叫 Jordan Liggitt。我是一个基督徒、丈夫、四个孩子的父亲，白天是 [Google](https://about.google/) 的软件工程师，业余时间偷偷当[业余音乐人](https://www.youtube.com/watch?v=UDdr-VIWQwo)。我出生在得克萨斯（现在仍然喜欢把那里当作自己的原点），但人生大部分时间住在北卡罗来纳。

我从 2014 年开始做 Kubernetes。当时我在 Red Hat 做认证和授权，我提交给 Kubernetes 的第一个 pull request 是尝试给 Kubernetes API server [加一个 OAuth server](https://github.com/kubernetes/kubernetes/pull/2328)。它一直没走出 work-in-progress 状态。我最终换了另一种方式，在另一个项目里叠加在核心 Kubernetes API server 之上（剧透：这是伏笔），六个月后我把它关掉、没有合并。

没有被这个开头吓退，我继续参与，帮助构建 Kubernetes 的认证与授权能力，并参与到核心 Kubernetes API 的定义与演进中，从早期的 beta API（例如 `v1beta3`）一直到 `v1`。基于这些贡献，我在 2016 年被标记为 API reviewer，2017 年被加为 API approver。

今天，我帮助领导 SIG Architecture 下的 API Governance 和代码组织子项目，同时也是 SIG Auth 的 tech lead。

**FM：那你是什么时候开始专门参与 API Governance 项目的？**

**JL**：大概 2019 年。

## API 治理的目标与范围

**FM：你会如何描述这个子项目的主要目标和介入范围？**

面很广，包含 Kubernetes 拥有的各种 API。有些东西人们并不总是意识到它们也是 API：命令行参数、配置文件、二进制的运行方式、它们如何与容器运行时之类的后端组件通信，以及它们如何持久化数据。人们通常把「API」只理解为 [REST API](https://kubernetes.io/docs/reference/using-api/)……那是最大、最明显、受众最广的一个，但所有这些其他表面同样是 API。它们的受众更窄，因此那里的灵活性更大，但仍然需要考虑。

目标是既保持稳定，又允许创新。如果什么都不改，稳定是容易的，但这与演进和成长的目标相冲突。所以我们在「保持稳定」与「允许变化」之间权衡。

> 💡 **译注**：为什么要把命令行参数、配置文件也叫「API」？因为兼容性承诺的边界不是由「是不是 REST」决定的，而是由「有没有人在依赖它」决定的。一个被大量 Helm chart 和 CI 脚本引用的 `--feature-gates` flag，其破坏性变更造成的故障量级与删掉一个 API 字段没有区别。把它们纳入 API 治理，本质上是把「兼容性」从接口层扩展到**运维契约层**——这也解释了为什么 kubelet 的 flag 退役要走漫长的弃用流程，而不是直接删掉。

**FM：说到变化，在保证一致性与质量方面（这显然也是这个项目存在的原因之一），Kubernetes 变更的生命周期里有哪些具体的质量关口？API 治理是在发布周期中介入，还是通过指南提前介入，或者介于两者之间？你在哪些点上确保预期角色被履行？**

**JL**：我们既有面向 API 本身的[指南与约定](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-architecture/api-conventions.md)，也有关于如何变更 API 的约定。这些是活文档，我们遇到新场景就会更新。它们又长又密，所以我们还会在设计阶段或实现阶段介入，作为它们的补充。

有时受人力所限，团队会在没有 [API Review](https://github.com/kubernetes/community/blob/master/sig-architecture/api-review-process.md) 反馈的情况下推进设计工作。这没问题，但意味着实现开始时才会进行 API review，而且可能收到大量反馈。所以，当有新 API 被创建或既有 API 被修改时，我们会在设计阶段或实现阶段介入。

**FM：这是发生在 Kubernetes Enhancement Proposal（KEP）流程中吗？既然 KEP 对增强是强制的，我猜其中一部分工作与 API 治理有交集？**

**JL**：有可能。[KEP](https://github.com/kubernetes/enhancements/blob/master/keps/README.md) 的详细程度各不相同。有些包含字面的 API 定义。这种情况下，我们可以在设计阶段完成 API review，之后实现就变成检查它与设计的一致程度。

尽早介入是最理想的。但有些 KEP 是概念性的，把细节留给实现。这并没有错，只是意味着实现过程会更具探索性，API Review 之后才会介入，可能建议做结构性调整。

无论哪种方式都有取舍：前期做详细设计，还是在实现过程中迭代发现。人和团队的工作方式不同，我们很灵活，乐意在设计早期或实现阶段提供咨询。

**FM：这让我想起 Fred Brooks 在《人月神话》里写的，概念完整性是产品质量的核心……无论流程怎么设计，总得有个环节有人审视正在发生的事、确保概念完整性。Kubernetes 到处都是 API——对外和对内——所以 API 治理对维持这种完整性至关重要。这一点是如何被落实的？**

**JL**：是的，conventions 文档记录了我们在长期实践中总结的模式：在各类场景下该怎么做。我们还有自动化的 linter 和检查，用来保证 spec/status 语义这类模式的正确性。这些自动化工具能在人漏掉问题的时候兜住。

随着新场景不断出现（它们确实一直在出现），我们会思考如何处理，并把结论回填到文档和工具里。有时要试几次才能定下一个好的做法。

**FM：正是如此。每一次新的互动都在改进这些指南。**

**JL**：对。而且有时第一个方案最后被证明是错的。可能要迭代两三次才能落到一个稳健的做法上。

## Custom Resource Definition 的影响

**FM：在你的经历中，有没有某个变更、事件或领域特别值得注意、特别复杂或有趣？**

**JL**：分水岭是 [Custom Resource](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)。在那之前，每个 API 都是我们手工打造、完整评审过的。虽然有不一致的地方，但我们理解并控制着每一个类型和字段。

Custom Resource 出现后，任何人都可以定义任何东西。最初的版本甚至不要求 schema。这极其强大——它让变化立刻成为可能——但也让我们在稳定性和一致性上处于追赶状态。

当 Custom Resource 晋升为 General Availability（GA）时，schema 变成必需项，但为了向后兼容仍然保留了一些逃生通道。从那时起，我们一直在努力让 CRD 作者拥有可与内置类型相比的校验能力。CRD 的内置校验规则也只是在最近几个版本才达到 GA。

所以 CRD 开启了「一切皆有可能」的时代，而内置校验规则是第二个重大里程碑：把一致性带回来。

三个主要主题一直是定义 schema、校验数据、处理已存在的非法数据。有了 ratcheting validation（允许数据被逐步修正，而不破坏存量对象），我们现在可以引导 CRD 作者遵循约定，同时不把世界弄崩。

> 💡 **译注**：为什么「ratcheting validation」是让 CRD 治理真正可落地的关键？因为校验规则一旦收紧，集群里那些按旧 schema 写入、至今仍合法的存量对象就会在下一次写入时被拒绝——运维不敢升级，治理也就推不动。ratcheting 的思路是只对**新写入的变更**做严格校验，存量对象即使不合规也允许继续被更新（只要变更本身没让它更糟）。这让「引入更严格的规则」从一次破坏性迁移，变成一次渐进收敛。

## 放在上下文中理解 API 治理

**FM：API 治理与 SIG Architecture、API Machinery 的关系是怎样的？**

**JL**：[API Machinery](https://github.com/kubernetes/apimachinery) 提供人们构建 API 时实际使用的代码和工具。他们不负责评审存储、网络、调度等领域的 API。

SIG Architecture 设定整体系统方向，并与 API Machinery 协作，确保系统支持这个方向。API 治理则与在该基础上构建的其他 SIG 合作，定义约定与模式，确保 API Machinery 提供的能力被一致地使用。

**FM：谢谢，这把流程讲清楚了。回到[发布周期](https://kubernetes.io/releases/release/)：发布阶段——enhancements freeze、code freeze——会改变你们的工作量吗？还是 API 治理基本上是持续进行的？**

**JL**：我们介入两个地方：设计和实现。设计参与在 enhancements freeze 之前增加；实现参与在 code freeze 之前增加。不过，很多工作跨越多个发布周期，所以总有一些设计和实现在进行，即使目标是未来的版本。在这些高强度时期之间，我们通常有时间做长期的设计工作。

我们看到的一种反模式是：团队花几个月思考一个大特性，然后在 enhancements freeze 前三周才拿出来说「这是设计，请评审」。对于有 API 影响的大改动，早点让 API 治理参与进来要好得多。

而且周期里确实有适合做这件事的好时段——两个 freeze 之间，人们有余力的时候。长期评审工作最适合放在那时。

## 参与进来

**FM：明白了。那么关于团队协作和新贡献者：一个人怎样才能参与 API 治理？应该聚焦在什么上？**

**JL**：通常最好的方式是跟着一个具体的变更走，而不是试图一次学完所有东西。挑一个小 API 变更——也许是别人正在做的，也许是你想做的——然后观察完整流程：设计、实现、评审。

高带宽的评审——通过视频做实时讨论——往往非常有效。如果你正在做或跟进一个变更，可以问问有没有时间一起过一遍设计或 PR。旁观这些讨论极具启发。

从小变更开始，然后转向更大的，再之后也许是一个新 API。这样能在实践中建立对约定的理解。

**FM：非常好。最后还有什么想说的，或者我们漏掉的？**

**JL**：有的……我们如此在意兼容性和稳定性，是为了用户。对贡献者来说，很容易把这些要求看成阻碍清理工作的痛苦障碍，或者意味着要做乏味的工作……但用户已经与我们的系统集成，我们向他们做了承诺：我们希望他们相信我们不会破坏这个契约。所以即使需要更多工作、速度更慢、包含重复，我们也选择稳定。

我们不是想阻挠什么，我们只是想让用户的日子好过。

我们的很多问题都聚焦在未来：你现在想做一件事……以后你将如何在不破坏它的前提下演进它？我们假设未来会知道得更多，因此希望设计为那留出空间。

我们也假设自己会犯错。那么问题就是：我们如何给自己留下改进的通道，同时守住兼容性承诺？

**FM：完全同意。Jordan，谢谢你，我想我们已经覆盖了所有内容。这是一次很有洞见的访谈，让人看清 API 治理项目及其在整个 Kubernetes 项目中的角色。**

**JL**：谢谢。

本文是[原文](https://www.kubernetes.dev/blog/2026/02/12/sig-architecture-api)的镜像。

---

## 总结

- **治理对象是全套「表面契约」**：REST API 只是受众最广的那一层，flag、配置文件、与 runtime 的通信协议、持久化格式同样在范围内，判断标准是「有没有人在依赖」。
- **稳定性是一种主动选择**：Jordan 反复强调，慢、重复、多写代码都是为此付出的成本；把稳定性当负担的团队，往往会在用户侧付出更大代价。
- **质量关口有两道**：设计阶段（KEP 里带具体 API 定义时）与实现阶段（KEP 只有概念时）。晚介入不等于被拒绝，但可能收到结构性返工意见。
- **CRD 改变了治理模式**：从「我们自己控制每个字段」变成「给外部作者足够的校验工具」，内置校验规则 GA + ratcheting validation 是这条路上的两个里程碑。
- **想入门就跟着一个变更走**：小改动 → 大改动 → 新 API，配合视频会议式的高带宽评审，比通读 conventions 文档有效得多。

一句话：API 治理不是一份流程清单，而是一套「假设未来会知道更多、也假设自己会犯错」的设计纪律。
