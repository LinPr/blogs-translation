# 如何进入 Kubestronaut 轨道，以及更远的地方 🚀

> 原文标题：How to enter the Kubestronaut orbit and beyond 🚀
> 原文链接：https://www.cncf.io/blog/2024/11/25/how-to-enter-the-kubestronaut-orbit-and-beyond-%f0%9f%9a%80/
> 发布日期：2024-11-25
> 原文作者：Giorgi Keratishvili

---

## 核心要点

- Kubestronaut 的门槛是**同时持有 5 张有效证书**：KCNA、KCSA、CKAD、CKA、CKS，少一张或有一张过期都不算——PCA 等其他 CNCF 证书不能替代。
- 完成第 5 张认证后会收到 CNCF 的邮件，填写表单后获得**蓝色夹克（Blue Jacket）**、Credly 徽章、私有 Slack 频道与邮件列表访问权，并被标注在官方全球地图上。
- 权益包含**每年 5 张 50% 折扣券**（自用或分享）、**每年 3 场 CNCF 活动 25% 折扣**；折扣券只适用于单场考试，不能用于「培训 + 认证」或多考试捆绑包。
- 有效期规则：**只要 5 张里有 1 张过期，头衔保留到当年年底**；每年 10 月 CNCF 会发提醒，年底前未续期则失去头衔与全部权益，且夹克一生只能领一次。
- 认证的实际价值随职级变化：对初级/实习是建立基础与路径，对中高级主要是换赛道时有意义，对咨询顾问则是投标资质与厂商合作伙伴身份。
- 作者反复强调：**证书不等于专家**，它证明的是「有基础」，专长来自经验；有实践经历的人在面试里一眼可辨。

## 导读

这篇文章回答的是一个具体问题：LinkedIn 上那些自称 Kubestronaut 的人到底在说什么，值不值得跟。作者 Giorgi Keratishvili 是第比利斯的 CNCF Ambassador，自己集齐了 5 张认证，还参与过 CGOA、KCA 的题目编写。他没有把文章写成「快来考」，而是先花一节拆解「认证能不能让人变成 10x 工程师」这个伪命题——分初级、中高级、顾问三种处境给不同答案，然后才讲 Kubestronaut 的硬性条件、权益清单和过期规则。文末 FAQ 覆盖了最常见的七个疑问，包括「能不能用 PCA 凑数」「夹克丢了能补吗」。读完你能得到一份可执行的判断：你现在该不该投入这 5 张证书，以及拿到之后可以往哪走。

## 引言

你 LinkedIn 的信息流里大概满是谈论 Kubestronaut 项目、甚至自己成了其中一员的人，而你还在想「**Kubestronaut**」到底是什么。那么亲爱的朋友，系好安全带。我们要深入看看这个项目做什么、它如何帮助你的职业、怎么参与社区活动，以及 Kubestronaut 能带来什么样的机会。我们会走得稍微远一点……

在开始之前，请允许我自我介绍：我叫 Giorgi Keratishvili，来自格鲁吉亚（Georgia），在 IT 领域已经十多年，这期间接触过开发与运维的绝大部分方向，从裸金属基础设施到更高层次的自动化、敏捷转型、容器编排、平台工程、SRE、事件管理，以及云原生成熟度。除了本职工作，我也非常积极地参与社区：我是第比利斯的 AWS Community Leader、CD Foundation 的 Ambassador、CNCF Kubestronaut、CNCF chapter lead、IEEE Senior Member，以及 Institute of DevOps 的 Ambassador。我在格鲁吉亚社区组织 meetup，提升 DevOps/SRE/平台工程的认知度；过去 5 年一直在用 Kubernetes，从那时起就热衷于云原生……

## 起飞前检查

在开始讲这个项目之前，我们先破除关于认证的神话与传说。在我的职业生涯中，经常有人问我：**「拿到 XXX 认证能让我变成 10x 工程师吗？」**这个问题把人群分成两类：相信认证的人，以及认为它浪费时间、金钱和精力的人。答案很大程度上取决于多个因素，首先我们要理解这张证书的**目的**是什么、我们能从中期待什么。

GDG DevFest Yerevan 2024

我们需要从不同视角看认证，也要看自己在职业阶梯上的位置。分成三类：

1. 初级/实习层级
2. 中级/高级层级
3. 顾问

当初级/实习生需要关于如何学习新技能或获得经验时，他们常常在信息的迷宫里迷失。首先我们要弄清他们需要学哪个领域，因为在软件工程里，像系统工程或 DevOps 那样被广泛认可的认证并不多。也许做一个项目比通过某个认证更好，因为面试中面试官经常讨论候选人的项目——如果他们在 GitHub 上有公开项目的话——但对于 Cloud、Kubernetes、Linux 这类 DevOps 相关主题，情况有所不同。

我倾向于推荐认证，因为没有任何基础知识的情况下，靠自己做项目真的很难。比如你不能指望一个完全没有系统管理背景的人理解什么是高可用（HA）、什么是容错（FA）系统——这类知识需要时间消化，甚至有些资深工程师在面试里也解释不清……

> 我坚信学习、训练和认证的价值，因为它们提供了清晰的路径、目标和靶心。认证给出结构化的路线图，帮你在特定领域获得深入的知识。认证也许不会让你成为某个主题的完全大师，但它提供了扎实的基础和清晰的方向，支撑持续学习与成长。
>
> Ramesh Kumar — Kubestronaut 项目发起人

走认证路径，我们有一个**明确的靶心/目标**和**方向**，而不是对着天空乱射。此外认证通常配有不错的培训材料，候选人可以沿着结构化的路径备考。我有时把考认证比作看指南针：如果你知道要去哪、那边有什么，它能把你引向正确方向；如果你不知道确切的目的地——或者在我们这个语境里，没有目标——它也能让你迷路。

对招聘方来说，认证让区分候选人稍微容易一些，但同样，认证的类型也是重要因素。考试形式有很多种：基于实操的认证，或者多选题认证。考试很多，但在难度和可信度上并不等价。

来源 <https://cloudowski.com/articles/how-to-get-certified-in-kubernetes-and-is-it-really-worth-it/>

对中级或高级的人来说，我会说认证可能影响不大——除非你在换赛道。大多数时候，公司里的实际经验远比一堆证书重要。不过在某些公司，晋升确实会看认证，这种情况下我能理解，但这通常发生在较低的职级上。

现在从顾问的视角看，他们与全职员工略有不同：多数时候他们是被请来解决公司自身缺乏经验的特定问题。另外在制定招标要求时，公司经常把认证当作筛选标准，所以对采购方的业务代表来说，认证更有价值。而且当这家承包商公司或个人积累了一定数量的认证后，他们可以申请成为该厂商的官方合作伙伴或认证专家，类似 [**AWS Services Partner**](https://aws.amazon.com/partners/services-tiers/) 或 [**Red Hat Certified Architect**](https://www.redhat.com/en/services/certification/rhca)。

Kubecon China 2024

## 进入 Kubestronaut 轨道

现在来讲这个项目、它的要求，以及拿到 Kubestronaut 身份后可以期待什么。本文不覆盖考试备考，但你可以在文末找到我作为 Kubestronaut 旅程一部分写下的备考指南。

你可能已经知道，要获得 Kubestronaut 身份，候选人需要持有 5 张有效的 Kubernetes 认证：Kubernetes and Cloud Native Associate [**(KCNA)**](https://faun.pub/how-to-ace-kcna-kubernetes-and-cloud-native-associate-exam-ac7bceace1eb)、Kubernetes and Cloud Native Security Associate [**(KCSA)**](https://itnext.io/how-to-ace-kcsa-kubernetes-and-cloud-native-security-associate-exam-c9fae3f5c6a1)、Certified Kubernetes Application Developer [**(CKAD)**](https://itnext.io/how-to-ace-ckad-certified-kubernetes-application-developer-exam-ff5eb34ed7bf)、Certified Kubernetes Administrator [**(CKA)**](https://itnext.io/how-to-ace-cka-2-0-certified-kubernetes-administrator-exam-438dfd7523b1)、以及 Certified Kubernetes Security Specialist [**(CKS)**](https://itnext.io/how-to-ace-cks-2-0-certified-kubernetes-security-specialist-exam-26d484e60c31)。是的，这五张全部需要处于有效/未过期状态。以下是更详细的要求与常见问题：

### 我怎样才能获得成为 Kubestronaut 的资格？

要成为 Kubestronaut，你需要通过所有与 Kubernetes 相关的认证：CKA、CKAD、CKS、KCNA 和 KCSA。所有认证必须是当前有效/活跃的（即状态良好、未过期）。

### 完成第 5 张 Kubernetes 认证之后会发生什么？

完成第 5 张 Kubernetes 认证后，请留意来自 CNCF 工作人员的邮件，里面会说明后续步骤。你会被要求填写一份 Google 表单，提供所需信息，以便 CNCF 寄送你的蓝色夹克，并在 Kubestronaut 地图上展示你的档案。

### 成为 Kubestronaut 有什么好处？

Kubestronaut 会获得「Kubestronaut」头衔，以及这些额外权益：

- 一件专属 Kubestronaut 夹克，用来展示你的精英身份
- 一个 Credly 徽章，展示你的专业能力
- 访问专属/私有的 Kubestronaut Slack 频道和邮件列表
- 每年 5 张五折认证券——可自用或分享
- 每年 3 场 CNCF 活动享受 25% 折扣
- 此外，所有 Kubestronaut 都会被列在页面上展示的全球地图中：<https://www.cncf.io/training/kubestronaut/>

### 如果我没有全部 5 张考试证书，但有别的（比如 KCNA、KCSA、PCA、CKA……或其他 CNCF 考试组合）——我有资格成为 Kubestronaut 吗？

答案：不能。要成为 Kubestronaut 并拿到夹克，你必须拥有全部 5 张与 Kubernetes 相关的认证，而且都必须处于有效状态。你需要通过缺失的考试才能成为 Kubestronaut。

### 作为 Kubestronaut，如果我的某张认证过期了会怎样？

在当年年底之前，你仍然是 Kubestronaut。CNCF 对过期是这样处理的：

- Kubestronaut 头衔有效期到「5 张中最早过期的那张」过期当年的年底。
- 每年 10 月，CNCF 会向当年早些时候状态已过期、以及年底前将要过期的所有 Kubestronaut 发送过期提醒。
- 未能在年底前完成过期认证续期的 Kubestronaut，将失去头衔及所有相关权益。
- 对于维持住身份的现有 Kubestronaut，会在每年 1 月收到新的认证券。

### 如果我失去 Kubestronaut 身份，之后又重新获得，会再拿到一件夹克、券和其他权益吗？

作为重新达标的「前 Kubestronaut」，你会再次享有与其他 Kubestronaut 相同的权益，唯独夹克除外——因为一位 Kubestronaut 一生只能收到一件 Kubestronaut 夹克。

### 我可以用收到的五折券报名任何 CNCF 考试吗？

可以，这张券可用于任何可用的 CNCF 考试，即使它在你拿到券时还没发布。但要注意，这些券只针对单场考试，不适用于捆绑包（培训课程 + 认证，或多考试包）。

### 我怎么拿到参加 CNCF 活动的折扣券？

作为 Kubestronaut，要获得每年 CNCF 活动（KubeCon 或 KubeDay）20% 折扣的券，只需联系 [**training@cncf.io**](mailto:training@cncf.io)，我们会把所需信息都发给你。

Kubecon China 2024

## 探索轨道

到这里，我们已经理解了要求是什么、需要走怎样的旅程。说到底，为考试做准备并成功通过而获得认可是很有成就感的。就我个人而言，当年考这些试的时候还没有 Kubestronaut 这样的东西，我纯粹出于兴趣去做，其中几门我还被选为 **beta 测试者**，从而更深入地理解 Kubernetes 生态。但我们来看看 Kubestronaut 项目能怎样帮助我们。

首先是，这个项目提供 5 张**五折**认证券。另外一个小提示：Linux Foundation 有 [**tux reward program**](https://training.linuxfoundation.org/tux-rewards/)，你在他们平台上每花 1 美元购买课程、认证考试、捆绑包或 Bootcamp 就积 1 分（500 分可换一张五折券）。如果你有些证书要过期了，这是拿到折扣、维持身份的好办法。同时作为 Kubestronaut 项目的一部分，他们还提供 CNCF 与 LF 活动（如 KubeCon 或 Open Source Summit）的折扣。除此之外还能拿到一件很酷的夹克，说实话挺不错的。但**更大的问题是：然后呢？**

我会说这完全取决于个人是否想继续贡献或成长。因为 Kubestronaut 是 Kubernetes「领域专家（Subject Matter Expert）」的身份，而 CNCF 一直在努力扩展其社区影响力，所以 Kubestronaut 可以参与许多计划，比如成为未来 CNCF 认证出题的 SME。就我个人而言，我为 [**Certified GitOps Associate（CGOA）**](https://training.linuxfoundation.org/certification/certified-gitops-associate-cgoa/)、[**Kyverno Certified Associate（KCA）**](https://training.linuxfoundation.org/certification/kyverno-certified-associate-kca/) 编写过若干考题，另有一门 Kubernetes 生态的考试尚未公布。

我作为贡献者加入了 [**Infrastructure Lifecycle Working Group**](https://tag-app-delivery.cncf.io/wgs/infra-lifecycle/)，并有机会在 [**KubeCon China 2024**](https://www.youtube.com/watch?v=DZoiWqjTCbM) 上分享 Kubestronaut 项目，同时活跃于本地社区 [**CNCF Chapter Tbilisi**](https://community.cncf.io/cloud-native-tbilisi/)，组织 meetup 并与 [**AWS User Group Tbilisi**](https://www.meetup.com/aws-tbilisi/) 合作。

我个人坚信「付出什么就得到什么」，我一直喜欢与志同道合的人连接，而这个项目的整个核心正是如此——把志同道合的人连起来，对云原生与开源社区的成长产生更好的影响。另外一个小提示：关于**比 Kubestronaut 更大**的项目正在讨论中，我们可能很快会听到消息。

Kubecon China 2023

## 结论

最后我想说，我很高兴成为 Kubestronaut 社区的一员，那里有很多有趣的人，某种程度上它为我打开了与一些非常有意思的同行建立人脉的大门。总体来说，我感谢 CNCF 提供这样好的机会。

说到这里，我想强调一件非常重要的事，前面也提到过：认证是拥有一个可实现的目标或靶心的好方法，但拥有认证并不让人成为专家或 SME。我会说，持证者对相关技术有基础知识和基本工作能力，而专长来自经验。

作为一个在工作中做晋升评估和技术面试的人，我总能看出谁有理论知识、谁有实践经验，以及谁用过 exam dumps（题库泄漏版）……

以下是成为 Kubestronaut 所需的备考指南清单：

- [**How to Ace (KCNA) Kubernetes and Cloud Native Associate Exam**](https://faun.pub/how-to-ace-kcna-kubernetes-and-cloud-native-associate-exam-ac7bceace1eb)
- [**How to Ace (KCSA) Kubernetes and Cloud Native Security Associate Exam**](https://itnext.io/how-to-ace-kcsa-kubernetes-and-cloud-native-security-associate-exam-c9fae3f5c6a1)
- [**How to Ace (CKAD) Certified Kubernetes Application Developer Exam**](https://itnext.io/how-to-ace-ckad-certified-kubernetes-application-developer-exam-ff5eb34ed7bf)
- [**How to Ace (CKA 2.0) Certified Kubernetes Administrator Exam**](https://itnext.io/how-to-ace-cka-2-0-certified-kubernetes-administrator-exam-438dfd7523b1)
- [**How to Ace (CKS 2.0) Certified Kubernetes Security Specialist Exam**](https://itnext.io/how-to-ace-cks-2-0-certified-kubernetes-security-specialist-exam-26d484e60c31)

> 💡 **译注**：为什么证书有效期规则要设计成「保留到年底」而不是「立即失效」？因为 5 张证书的到期日各不相同，如果逐张失效，Kubestronaut 身份会在一年里反复闪烁，既难以统计也无法运营（地图、Slack 频道、活动折扣都要跟着变）。按年对齐到期边界，把「是否仍是 Kubestronaut」变成一个每年只需结算一次的状态，同时给了 10 月提醒 → 年底续期这个明确的补救窗口。代价是持有人在过期到年底之间处于「宽限期」，实际有效期比证书本身多出最多一年——这也是为什么 CNCF 强调每年 1 月才发新券。

---

## 总结

- **5 张证书必须同时在有效期内**，这是硬门槛；PCA 或其他 CNCF 组合不能替代，缺一张就去补考。
- **权益里最实用的是折扣券**：每年 5 张五折券 + 3 场活动 25% 折扣，对还要持续续证的人相当于降低了维护成本；注意五折券不能用于捆绑包。
- **夹克只发一次**，但头衔可以失而复得——失效后重新集齐仍能恢复 Slack、地图、折扣券等权益。
- **认证的作用随职级变化**：初级用来建立结构化基础和方向，中高级主要是换赛道时的凭证，顾问则把它当投标资质和厂商伙伴门槛。
- **不要用认证替代经验，拿到之后要延伸**：作者作为面试官明确说，理论、实践、背题库三种人在面试里分得很清；身份的真正价值在后续参与 CNCF 认证出题（SME）、加入 Working Group、在 KubeCon 分享、组织本地 Chapter 这些动作里。
- 一句话概括：Kubestronaut 是一张「系统性补齐 Kubernetes 知识面」的路线图加一张社区入场券，它的价值取决于你之后拿它做了什么。
