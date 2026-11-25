# 从参会胸牌到讲师胸牌：我在 KubeCon + CloudNativeCon India 2026 的第一次 KubeCon

> 原文标题：From attendee badge to speaker badge: My first KubeCon at KubeCon + CloudNativeCon India 2026
> 原文链接：https://www.cncf.io/blog/2026/09/22/from-attendee-badge-to-speaker-badge-my-first-kubecon-at-kubecon-cloudnativecon-india-2026/
> 发布日期：2026-09-22
> 原文作者：Shreyas Mocherla（CNCF Kubestronaut、Nirmata 软件工程师）

---

## 核心要点

- 作者的第一场 KubeCon + CloudNativeCon 就是上台演讲：在孟买举办的 India 2026 上，他与父亲 Janakiram MSV 合讲了「在 DGX Spark 上跑你自己的 AI 集群」。
- 演讲主题是把 NVIDIA DGX Spark 变成自托管 AI 集群：在其上建 Kubernetes、向工作负载暴露 GPU、并用 DRA（Dynamic Resource Allocation）做调度。
- 他拿到了蓝色与金色两枚 Kubestronaut 胸牌，金色意味着通过 CNCF 全部认证，且他是印度完成该目标的最年轻的人。
- 他的判断是：这件事的价值不在纪录，而在于整条路径都跑在社区免费提供的东西上——开放文档、社区学习小组、KodeKloud 这类平台。
- 对第一次参会者，他给出三条观察：场地规模大但可导航；讲师胸牌本身就是话题引子；印度云原生社区体量巨大且求知欲强。
- 他带回家的三样东西是 Confidence、Relationships、Momentum，并明确鼓励还在犹豫的人：写提案、提交、到场。

## 导读

这是一篇第一人称的社区参会记，回答的是「第一次去 KubeCon，而且是第一次就以讲师身份去，是什么体验」。作者把叙事分成四段：讲什么（DGX Spark 上的 Kubernetes + GPU + DRA）、带回了什么（两枚 Kubestronaut 胸牌背后的长期准备）、遇到了谁（Saiyam Pathak、Mumshad Mannambeth、Yongkang He 与 Nirmata 团队）、以及作为「新人」最意外的三点观察。文章没有技术论证，价值在于给还在犹豫要不要投 CFP 的早期工程师一个具体的参照：讲师身份会改变整场大会的打开方式。

---

第一次 KubeCon 就是自己走上台当讲师，这件事多少有点超现实。大多数人进入这个社区的方式是：先参加几场大会，在走廊里旁听，攒够勇气再投一次 CFP。我的顺序是反的。2026 年在孟买举办的 KubeCon + CloudNativeCon India 是我参加的第一场 KubeCon + CloudNativeCon，而我从讲台的两侧都体验了一遍。

下面是它怎么发生的。

## 演讲：在 DGX Spark 上跑 AI 集群

我和我的联合讲者——同时也是我父亲——[Janakiram MSV](http://janakiram.com/) 一起做了「Run Your Own AI Cluster on a DGX Spark: Kubernetes, GPUs, and DRA」这场分享。和他同台这件事，其意义已经超出了大会本身。我是看着他在各种技术活动上演讲长大的。和他站在同一个讲台上、面对 KubeCon 的观众，像一个闭环时刻。

演讲本身讲的是我们如何把 NVIDIA 的 DGX Spark 变成一套自托管 AI 集群。我们完整走了一遍：在这套硬件上搭 Kubernetes 集群、把 GPU 暴露给工作负载、用 Dynamic Resource Allocation（DRA）把它们正确地调度起来，最后落到「在你自己完全拥有和掌控的基础设施上服务模型」。

如果你错过了，录像已经发在 YouTube 上：[Run Your Own AI Cluster on a DGX Spark](https://youtu.be/H2CRNXYujbg)

第一次在这种规模的大会上演讲，让我很快学到了几件事。排练很重要。AV 检查很重要。而无论准备多少，都无法让你真正准备好面对那么大一个会场。但一旦开始讲，紧张就退去了，它就变成了一场关于我们真心喜欢摆弄的技术的对话。

> 💡 **译注**：DRA（Dynamic Resource Allocation）是 Kubernetes 里替代 device plugin 静态分配的新机制，通过 `ResourceClaim` 与 `DeviceClass` 让工作负载按需申请 GPU 这类设备，并支持更细的调度约束与共享。它之所以在这类「自建 AI 集群」场景里关键，是因为 GPU 是被多个推理/训练负载争抢的稀缺资源，静态分配的粒度往往浪费严重。

{{< figure src="/images/posts/cncf/1609-from-attendee-badge-to-speaker-badge-my-first-kubecon-at-kubecon-cloudnativecon-india-2026/01-stack.svg"
    caption="演讲的分层结构：DGX Spark 硬件之上自建 Kubernetes，用 DRA 把 GPU 作为可分配资源暴露给工作负载，最上层是自托管的模型服务。" >}}

## 我带回家的两枚胸牌

在议程和走廊闲聊之间的某个时刻，我拿到了两枚小胸牌：蓝色的 Kubestronaut 胸牌，以及它的金色版本。

Golden Kubestronaut 这个头衔意味着通过 CNCF 现有的全部认证。对我来说，这更像一场漫长而不光鲜的苦功——一堆实验环境、练习环境，还有大量周末。我开始做这件事，是因为我希望自己的基本功是真的，而不是只写在简历上。

顺带一提，我是印度完成这件事的最年轻的人。这一点我自己没怎么想过，直到活动上人们开始对它有反应，而那些反应说实话比里程碑本身更有意义。如果说我的经历里有什么值得拿走的，那不是这个纪录，而是整段旅程都跑在这个社区构建并免费给出的东西上：开放的文档、社区办的学习小组，以及像 KodeKloud 这样的平台。胸牌只是那件事的一个小小的实体纪念。

## 人：为什么 KubeCon 真正的价值在走廊

每个人都会告诉你，KubeCon 真正的价值在人身上。现在我可以亲身确认这一点。

**Saiyam Pathak** 是整场活动里对我而言的高光之一。在会期里和他真正相处了一段时间之后，我在这座社区里交到了一个新朋友。他本人在现场和他在内容里呈现的一样慷慨、一样有能量。

**Mumshad Mannambeth**，KodeKloud 的创始人，是另一次我不会忘记的会面。KodeKloud 的实验环境是我认证之路的核心部分，所以能当面感谢这个平台背后的人、聊聊云原生学习正在往哪儿走，对我意义很大。

在大会同期举办的一场 CXO meet 上，我还遇到了 Kubestrong 的创始人 **Yongkang He**。当 Golden Kubestronaut 这个里程碑被提起时，他坚持要一起合张影记录这个时刻。这样的瞬间提醒你，这个社区有多愿意为自己的成员庆祝。

当然，还有和 Nirmata 团队一起度过整场活动、在我们的展位上见到社区成员、把过去一年多里只在 GitHub handle 上打过交道的人对上脸——这些让整件事感觉不太像一场大会，更像一场我不知怎么一直没参加过的聚会。

## 作为第一次参会者，什么让我意外

来自一个此前从未去过 KubeCon + CloudNativeCon 的人，几点诚实的观察：

**活动规模巨大，但可导航。** 几千名参会者和一个巨大的场馆听起来可能压倒人，但这个社区异常地平易近人。讲师、维护者和创始人走在同一条走廊里，几乎每个人都乐意聊两句。

**讲师身份会改变体验。** 讲师胸牌是一个话题引子。人们会在你讲完之后走过来，带着问题、想法，有时还有工作机会。如果你一直在犹豫要不要投 CFP，单是这一点就值了。

**印度的云原生社区庞大且饥渴。** 会场里的能量、提问的深度，以及到场学生和早期职业工程师的数量，都清楚表明这个区域将塑造这个生态接下来的十年。

## 我真正带走的东西

除了胸牌、徽章和照片，我带回家的是三样东西：

1. **自信。** 我现在知道自己能站在 KubeCon 的讲台上讲完一场技术分享。下一次 CFP 会更好写。
2. **关系。** 这一周建立的友谊与连接，是那种会在这个社区里按年复利的东西。
3. **势头。** 整整一周和人聊 GPU、DRA 和 Kubernetes 上的 AI，确认了这个交叉点正是我想投入建设的地方。

如果你是一位早期职业工程师，正在犹豫 KubeCon + CloudNativeCon 值不值得去，或者你的 CFP 想法够不够好——把这篇文章当成你的信号。把演讲写出来，提交，然后到场。这段经历改变了我对自己在这个社区里位置的看法。

下一场见。

---

*Shreyas Mocherla 是 Nirmata 的软件工程师，从事 Kubernetes policy-as-code 与 AI agent 工具方面的工作。他在 KubeCon + CloudNativeCon India 2026 上与 Janakiram MSV 联合演讲。*

---

## 总结

- **顺序可以反过来。** 第一次参会就以讲师身份上台，虽然少见，但并非不可行；讲师身份反而会显著改变你在大会上被搭话、被记住的方式。
- **准备工作的确定性收益。** 排练与 AV 检查这类「不酷」的环节，是在大场馆面前唯一能控制的东西；作者把它们列为第一课不是客套。
- **认证是长期投入，不是奖杯。** Golden Kubestronaut 背后是大量实验环境与周末，作者刻意把「纪录」降权，把「社区免费给出的学习资源」升权。
- **走廊议程（hallway track）的价值可复现。** 他点名的几次关键会面都发生在议程之外——展位、CXO meet、以及讲完之后的对话，而不是分会场里。
- **给犹豫者的建议是行动性的。** 如果你的目标是进入这个社区，写 CFP、提交、到场这三步的边际收益，远高于继续观望。
