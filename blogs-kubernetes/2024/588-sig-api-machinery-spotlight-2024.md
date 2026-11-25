# 聚焦 SIG API Machinery

> 原文标题：Spotlight on SIG API Machinery
> 原文链接：https://kubernetes.io/blog/2024/08/07/sig-api-machinery-spotlight-2024/
> 发布日期：2024-08-07
> 原文作者：Frederico Muñoz (SAS Institute)

---

## 核心要点

- SIG API Machinery 负责 `kube-apiserver` 本身，以及「如何高效使用它」——对上管 schema、序列化、客户端与控制器模式，对下管与后端存储的契约。
- 两者的分工可以用一句话概括：**API Machinery 管 how（怎么做），SIG Architecture 下的 API Governance 管 what（做什么）**，具体 API 的最终决定权在 Governance。
- 该 SIG 自 2014 年起经历了四个阶段：寻找定位（pre-1.0 到 v1.3）、解决规模问题（v1.3–1.9）、培育生态（v1.8–1.21）、简化部署（v1.22+）。
- 当前三大优先级依次是**可靠性、效率、能力**；具体抓手包括 webhook match conditions、ValidatingAdmissionPolicy、CBOR 序列化、从缓存做一致性读、streaming list，以及 CRD 字段选择器。
- 规模问题靠共享 informer / workqueue / lister 缓解：它大幅降低了控制器的内存占用并消除大量昂贵的 list 调用，代价是 API Machinery 从 sig-apps 手里接过了这块能力的所有权。
- 参与门槛高但入口明确：每两周一次的 SIG 会议对所有人开放；每周二、周四各有一场公开 Bug Triage，已坚持 7 年以上。

## 导读

这是 Kubernetes 社区「SIG 聚焦」系列对 API Machinery 两位主席的访谈，受访者是 Google 的 Federico Bongiovanni 与 Red Hat 的 David Eads。访谈没有逐项介绍特性，而是回答一个更根本的问题：一个掌控整个控制面的 SIG，如何界定自己的边界、如何随 Kubernetes 一起演化、又如何在爆炸式增长的用量下保持不犯错。读下来最有价值的两个判断是：控制面的爆炸半径决定了这里的开发节奏必须比别处慢；以及「API Machinery 管 how、API Governance 管 what」这条分工线，解释了为什么很多 API 设计讨论最终不在这里结束。文末还给出了具体的参与方式与时间。

---

我们最近与 SIG API Machinery 的两位主席 [Federico Bongiovanni](https://github.com/fedebongio)（Google）和 [David Eads](https://github.com/deads2k)（Red Hat）聊了聊，以进一步了解这个 Kubernetes 特别兴趣小组。

## 自我介绍

**Frederico（FSM）：你们好，感谢抽出时间。首先，能否介绍一下自己，以及你们是如何参与到 Kubernetes 中的？**

**David**：2014 年秋天我开始做 [OpenShift](https://www.redhat.com/en/technologies/cloud-computing/openshift)（Red Hat 的 Kubernetes 发行版），很快就介入了 API Machinery。我最初的 PR 是在修 kube-apiserver 的错误信息，从那之后逐渐扩展到 `kubectl`（*kubeconfig* 是我的锅！）、`auth`（[RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) 和各类 `*Review` API 都是从 OpenShift 移植过来的）、`apps`（比如 *workqueue* 和 *sharedinformer*）。别告诉其他人，不过 API Machinery 至今仍是我的最爱 :)

**Federico**：我不像 David 那么早，但现在也超过六年了。在上一家公司，我们开始用 Kubernetes 做自己的产品，当遇到能直接参与 Kubernetes 工作的机会时，我放下一切上了船（不是双关）。我在 2018 年初加入 Google 和 Kubernetes，此后一直参与其中。

## SIG API Machinery 的范围

**FSM：只要瞄一眼 SIG API Machinery 的章程就会发现它的范围相当大——简直就是 Kubernetes 控制面本身。你能否用自己的话描述一下这个范围？**

**David**：我们拥有 `kube-apiserver`，以及「如何高效地使用它」。在后端，这包括它与后端存储的契约，以及它如何让 API schema 随时间演进。在前端，这包括 schema 的最佳实践、序列化、客户端模式，以及建立在这一切之上的控制器模式。

**Federico**：Kubernetes 有很多不同的组件，但控制面承担着一项真正关键的使命：它是你与集群之间的通信层，同时也拥有那些让 Kubernetes 如此强大的全部扩展机制。我们不能犯回归、不兼容变更这类错误，因为爆炸半径太大了。

**FSM：考虑到范围如此之广，你们如何管理其中的不同方面？**

**Federico**：我们尝试把大量工作拆成更小的领域，工作组和子项目是其中一部分。SIG 里不同的人有各自的专长领域；如果一切都失灵了，我们很幸运还有 David、Joe 和 Stefan 这样的人——他们真正是「全地形」选手，这么多年过去依然让我惊叹。但另一方面，这也正是为什么我们需要更多人来帮我们把 Kubernetes 的质量与卓越从一个版本延续到下一个版本。

## 不断演化的协作模型

**FSM：现有的模型一直是这样，还是随时间演化出来的？如果是后者，你认为主要变化有哪些，背后的原因是什么？**

**David**：API Machinery 一直在演化，范围时增时减。在试图满足客户端访问模式时，无论从特性角度还是从落地应用角度，都很容易扩张范围。

范围扩张的一个好例子是：我们意识到有需要降低编写控制器的客户端的内存占用，于是开发了共享 informer。在实现共享 informer 以及使用它们的控制器模式（workqueue、错误处理、lister）的过程中，我们大幅降低了内存占用，并消除了许多昂贵的 list 调用。代价是：我们长出了一套需要维护的新能力，并事实上从 sig-apps 手中接管了这块领域。

更偏向共享所有权的例子是协作式资源管理（server-side apply 的目标）：`kubectl` 扩张到接管对 server-side apply 能力的利用。这个过渡还没完成，但由 [SIG CLI](https://github.com/kubernetes/community/tree/master/sig-cli) 管理这块用法并拥有它。

**FSM：那么在两种做法之间的边界上，你们有指导原则吗？**

**David**：我认为很大程度上取决于影响面。如果影响是局部且立即的，我们会向其他 SIG 提出建议，让他们按自己的节奏推进。如果影响是全球性、立即生效却又缺乏自然激励，我们发现就需要直接推动采纳。

**FSM：还是这个话题，SIG Architecture 有一个 API Governance 子项目，它基本上独立于 SIG API Machinery 吗，还是两者有重要的连接点？**

**David**：这两个项目名字听起来相似，也确实互相有影响，但使命和范围不同。API Machinery 拥有 how，API Governance 拥有 what。API 约定、API 审批流程，以及关于单个 k8s.io API 的最终决定权，都归 API Governance。API Machinery 拥有 REST 语义以及非 API 特有的行为。

**Federico**：我很喜欢 David 的说法：*「API Machinery 管 how，API Governance 管 what」*——我们并不拥有实际的 API，但实际的 API 是通过我们活着的。

> 💡 **译注**：这条分工线不是官僚绕口令，而是有实际后果的。一个新增字段要不要加、字段该叫什么名字、默认值语义如何，属于「what」，在 API Governance 与 API 评审流程里讨论；而「这个字段如何被序列化、watch 时如何被缓存、准入链如何被调用」属于「how」，在 API Machinery。之所以要拆开，是因为前者要对整个生态的兼容性负责、需要跨 SIG 共识，后者要对控制面的正确性与性能负责、需要深厚的实现知识——同一个人同时背两种责任，容易在「实现方便」和「生态可接受」之间失衡。

## Kubernetes 流行带来的挑战

**FSM：随着 Kubernetes 采用度增长，控制面承受的需求显然也在增加：这一点如何被感知，又如何影响这个 SIG 的工作？**

**David**：对 API Machinery 的影响是巨大的。这些年来，我们经常回应、也多次促成了 Kubernetes 的各个演化阶段。作为几乎全部集群能力的中心编排枢纽，我们既引领社区，也跟随社区。粗略来说，我看到 API Machinery 这些年有几个演化阶段，并且活动量始终很高。

1. **寻找定位**：`pre-1.0` 一直到 `v1.3` 左右（到我们第一次支持 1000+ 节点/命名空间）。这段时期的特征是快速变化。我们经历了五种不同版本的 schema，并迎头满足需求。我们为快速的 in-tree API 演化做了优化（有时牺牲了更长期的目标），并第一次定义了各种模式。
2. **扩容以满足需求**：`v1.3`–`1.9` 左右（到控制器里的共享 informer 为止）。当我们开始随着采用度提升去满足客户需求时，发现 CPU 与内存层面存在严重的规模限制。正是在这里，我们把 API machinery 扩展到包含访问模式，但仍然重度聚焦于 in-tree 类型。我们构建了 watch cache、protobuf 序列化和共享缓存。
3. **培育生态**：`v1.8`–`1.21` 左右（到 CRD v1 为止）。这是我们设计并写出 CRD（当时被视为第三方资源的正式替代方案）、提前实现我们预判会到来的需求（准入 webhook），以及演进到我们知道必需的最佳实践（API schema）的时期。这让一批早期采用者涌入，他们愿意非常谨慎地在约束内工作，以实现自己的 Pod 服务用例。采用速度极快，有时超过我们的能力，并带来新的问题。
4. **简化部署**：`v1.22+`。在相对近的过去，我们一直在回应来自「大规模运行 kube 集群、使用我们扩展机制、数量众多且有时互相冲突的生态项目」的压力。现在大量精力投入到让平台扩展更容易编写、更容易被那些没有 Kubernetes 博士学位的人安全管理。这从 server-side-apply 之类的东西开始，并延续到今天的 webhook match conditions 和 validating admission policies。

API Machinery 的工作对整个项目和生态有广泛影响。对于那些能在长周期上投入大量时间的人来说，这是一个令人兴奋的领域。

## 前路

**FSM：把这些演化阶段放在心里，你认为当前这个 SIG 的首要优先级是什么？**

**David：** **可靠性、效率、能力**，大致是这个顺序。

随着 `kube-apiserver` 与扩展机制使用量的增加，我们发现第一代扩展机制虽然在能力上相当完整，但在被误用时存在爆炸半径很大的风险。为了缓解这些风险，我们正在投入那些能缩小事故爆炸半径的特性（webhook match conditions），以及为大多数操作提供风险更低的替代机制（validating admission policy）。

同时，使用量的增长也让我们更清楚认识到可以在服务端与客户端两侧改善的规模限制。这方面的工作包括更高效的序列化（CBOR）、降低 etcd 负载（从缓存做一致性读），以及降低峰值内存占用（streaming list）。

最后，使用量的增长还凸显了一些长期存在的缺口，我们正在补上。比如 CRD 的字段选择器——[Batch 工作组](https://github.com/kubernetes/community/blob/master/wg-batch/README.md)急于利用它，而它最终会构成一种新方式的基础，用来阻止来自被攻破节点的 trampoline pod 攻击。

> 💡 **译注**：这几项看起来分散，其实都在解决同一个约束——`kube-apiserver` 是集群里唯一无法水平「随便加机器」的组件。list 请求会一次性把对象装进内存，所以有 streaming list；每次 watch 都回源 etcd 会把它压垮，所以有 watch cache 与从缓存做一致性读；JSON 编码的 CPU 与带宽开销在十万级对象时非常可观，所以有 CBOR。理解这条主线，就能理解为什么 API Machinery 的多数性能工作都围绕「序列化格式 + 缓存 + 内存峰值」展开。

## 加入进来

**FSM：对于想开始贡献的人，你有什么建议？**

**Federico**：SIG API Machinery 并不例外于 Kubernetes 的座右铭：**砍柴挑水**。每周有多个对所有人开放的会议，而且永远是活比人多。

我承认 API Machinery 并不容易，上手曲线很陡。门槛很高，原因正是我们一直在讨论的：我们背负着巨大的责任。但当然，凭着热情与坚持，这些年来很多人成功上手了，我们希望会有更多人来。

就具体机会而言，每两周有一次 SIG 会议。欢迎所有人参加旁听，看看这个小组在谈什么、这个发布周期里在发生什么，等等。

另外，每周二和周四各有一次公开的 Bug Triage，我们会过一遍上次会议以来的所有新事项。这个做法我们已经坚持了 7 年以上。这是志愿参与代码评审、修 bug、改文档等工作的绝佳机会。周二是太平洋时间下午 1 点，周四则是适合 EMEA 时区的时间（太平洋时间上午 9:30）。我们一直在寻求改进，也希望未来能提供更多具体的参与机会。

**FSM：太好了，谢谢！最后有什么想对读者说的吗？**

**Federico**：正如我提到的，第一步可能很难，但回报也更大。在 API Machinery 工作，就是在一个影响巨大的领域工作（数百万用户？），你的贡献会直接体现在 Kubernetes 如何运作、如何被使用上。对我来说，这已经足够成为回报与动力了！

*本文是 [Kubernetes 贡献者站点原文](https://www.kubernetes.dev/blog/2024/08/07/sig-api-machinery-spotlight-2024)的镜像。*

---

## 总结

- **范围决定风险**：API Machinery 拥有 `kube-apiserver` 与全部扩展机制，任何回归的爆炸半径都是整个集群，因此这里的开发天然比其他 SIG 保守，评审也更严格。
- **how 与 what 的分工是可操作的**：REST 语义、序列化、watch 缓存属于 API Machinery；API 约定、审批与单个 API 的最终决定权属于 API Governance。遇到「这个字段该不该加」的问题，先判断它属于哪一侧，能省掉很多无效讨论。
- **范围随需求漂移，代价是所有权也要跟着转移**：共享 informer 降低了所有控制器的内存占用，却让 API Machinery 从 sig-apps 接管了这块领域；server-side apply 的能力落在 `kubectl`，则由 SIG CLI 承担用法。扩张总是有账要付的。
- **当前投入集中在「缩小爆炸半径」与「降低规模成本」**：webhook match conditions、ValidatingAdmissionPolicy 属于前者；CBOR、缓存一致性读、streaming list 属于后者。
- **参与方式很具体**：双周 SIG 会议适合先旁听建立上下文；每周二（太平洋时间 13:00）与周四（太平洋时间 9:30）的 Bug Triage 是真正能上手的地方，从代码评审、修 bug 到改文档都欢迎。
- 一句话概括：这是一个门槛高、影响面大、但路径清晰的 SIG——先听懂它在守护什么，再动手改它。
