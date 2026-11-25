# 如何拿下 Certified GitOps Associate（CGOA）认证考试

> 原文标题：How to ace the Certified GitOps Associate (CGOA) exam
> 原文链接：https://www.cncf.io/blog/2024/10/30/how-to-ace-the-certified-gitops-associate-cgoa-exam/
> 发布日期：2024-10-30
> 原文作者：Giorgi Keratishvili

---

## 核心要点

- CGOA 是**入门级**认证：**90 分钟**纯多选题、在线监考，难度与 KCNA/KCSA 同级，远低于 CKAD/CKA/CKS。
- 五大考纲域权重为 GitOps Terminology **20%**、Principles **30%**、Related Practices **16%**、Patterns **20%**、Tooling **14%**——概念类（术语 + 原则 + 模式）合计 **70%**，工具只占 14%。
- 出题刻意保持**厂商中立**：考纲把 ArgoCD 与 Flux 并列在「Reconciliation Engines」下，而不是考某个工具的操作细节。
- 备考主线是官方文档而非题库：Open GitOps 的四条原则是地基，FluxCD、ArgoCD、Jenkins X 的文档是主要参考，Killercoda 提供动手环境。
- 考务上的关键动作是**提前 30 分钟进入 PSI 流程**；桌上只能有笔记本电脑（或键鼠），不能有笔、纸、白板或海报，可以放一杯水。
- 交卷后 **24 小时**出成绩，及格线 **>75%**，通过后拿到 Credly 数字证书。

## 导读

这是一篇非常具体的考试经验帖：作者 Giorgi Keratishvili 是 CGOA 的 beta 测试者，也参与了考题建设，所以他既能从考生视角说「哪里容易丢分」，也能从出题视角说「这门考试到底想验证什么」。文章把他对考纲五个域的权重拆解、推荐的学习资料顺序、以及 PSI 监考当天的流程细节全部摊开讲了。读完你能得到的是一份可执行的备考路径：先花时间吃透 Open GitOps 的四条原则（占 30% 的那一块），再按「概念 → 模式 → 工具」的顺序补，最后用免费实验环境把手感练出来。

---

## 引言

所以你想通过 CGOA 考试，但不确定从哪里开始？别担心，我会告诉你该注意什么，并分享我的经验。我是 CGOA 的 beta 测试者之一，也参与了这门考试的题目建设，所以我可以从出题方和考生方两个角度，讲清楚该关注什么、以及一名能通过考试的考生总体上被期待具备什么。不过，先从考试形式和难度讲起。

## 谁应该考这门认证？

**Certified GitOps Associate** 与 CKAD/CKA/CKS 相比是一门入门级认证：它是 90 分钟的多选题考试，同样是在线监考。请记住它比那几门容易得多，我会说它和 KCNA/KCSA 处于同一水平。这门考试的主线是强调开放的 GitOps 标准，让考生理解概念、如何组织仓库、以及通用模式该看哪些点，并且全程保持厂商中立——这部分很难做，因为讨论中一旦提到「哪个工具最好，ArgoCD 还是 FluxCD」，就可能引发激烈争论……

我们来聊聊认证的**领域与能力要求**：

```
**GitOps Terminology 20%**
    Continuous
    Declarative Description
    Desired State
    State Drift
    State Reconciliation
    GitOps Managed Software System
    State Store
    Feedback Loop
    Rollback

**GitOps Principles 30%**
    Declarative
    Versioned and Immutable
    Pulled Automatically
    Continuously Reconciled

**Related Practices 16%**
    Configuration as Code (CaC)
    Infrastructure as Code (IaC)
    DevOps and DevSecOps
    CI and CD

**GitOps Patterns 20%**
    Deployment and Release Patterns
    Progressive Delivery Patterns
    Pull vs. Event-driven
    Architecture Patterns (in-cluster and external reconciler, state store management, etc.)

**Tooling 14%**
    Manifest Format and Packaging
    State Store Systems (Git and alternatives)
    Reconciliation Engines (ArgoCD, Flux, and alternatives)
    Interoperability with Notifications, Observability, and Continuous Integration Tools
```

可以看到，很大比重给了通用原则与模式/术语，因为关键在于理解 GitOps 帮我们解决的是哪个问题、它在我们持续交付链条里处于什么位置、以及它和传统应用部署与 CI/CD 有什么不同。

对一个已经用了一段时间 GitOps 的人来说，这些可能是直觉性的，大部分题目应该与他们的日常工作相关。但如果我们对这套东西完全是新手呢？这种情况下我们就得补齐缺口、深入云原生生态与 GitOps 的世界，最好的起点是 [Open GitOps](https://opengitops.dev/) 的文档。

这四条支柱是基础，类似「十诫」。整套哲学都建立在这些原则之上，并被所有 GitOps 工具共享——听起来像个邪教，不是吗？玩笑归玩笑，正是这种方法和一致性，塑造了当下我们在大规模场景中以最简单、最容易的方式交付部署与管理组件的方法，而这恰好很契合 Kubernetes 生态。

{{< figure src="/images/posts/cncf/997-how-to-ace-the-certified-gitops-associate-cgoa-exam/01-domains.svg"
    caption="CGOA 五大考纲域：术语、原则与模式合计 70%，工具只占 14%——复习重心应该放在概念而不是某个工具的按钮上。" >}}

好，到这里我们已经很兴奋，想直接冲进考场，但该从哪里开始准备，尤其是在完全没有经验的时候？

文档是我们最好的朋友。先从开启整场 GitOps 与渐进式交付运动的那些工具入手，我说的是 [**FluxCD**](https://fluxcd.io/flux/concepts/)。我会说它对 GitOps 交付如何组织的通用概念与模式有一份很好的入门材料；可以说，一个从 Flux V1 用到 V2 的人，会看到这份文档在此期间有非常大的进步，它也是我最主要的参考来源之一。第二份优秀的文档当然是 ArgoCD，第三份我会推荐 Jenkins X 的文档。除了文档，Linux Foundation 还提供**免费培训**材料，如果你想找付费的，Kodekloud 的目录里有一套不错的 ArgoCD 课程。考试前想练手，我推荐去看看 [**Codefresh 的练习题**](https://learning.codefresh.io/)以及 ArgoCD 相关资料。GitHub 也是找仓库的好地方，比如[这个](https://github.com/otkd/CGOA-Study-Guide)。

如果你更喜欢视频，我会推荐我最喜欢的 [**CNCF YouTube 频道**](https://www.youtube.com/@cncf/playlists)之一。他们一直在上传 KubeCon 或 GitOpsCon 的会议视频，非常值得一看——但别陷进 YouTube 的信息漩涡里。记住，练习才是一切，而且不是看别人练。那这种情况下我们能在哪里练？我会强烈推荐去看看 [**Killercoda playground**](https://killercoda.com/)，上面和考试材料相关的场景应该够用了。还有一条建议：在开始这整段旅程之前，给自己定一个考试目标日并把它预约掉。有了时间线和紧迫感，你才会认真学——以我的经验，这确实帮到了我。

> 💡 **译注**：为什么强调「先预约考试日」？CGOA 这类多选题认证的失败模式通常不是「知识不够」，而是「复习无限期延后」——没有硬截止日期时，备考永远排在当前 sprint 之后。把日期钉死，等于把一个软目标变成一个带交付期限的硬约束，这是作者作为 beta 测试者给出的最实用的一条建议，也与本文其余部分「按考纲权重分配时间」的思路互补。

## 考试当天

那么考试当天会是什么样？所有 Linux Foundation 与 CNCF 认证都是在线且有监考的。考试前请检查所有前置条件，确保 PSI 浏览器插件已经装好。开考前 30 分钟你会看到加入按钮。我建议**提早**进入考试流程，因为总会出些问题（这话出自一个考过 15 场以上 PSI 监考考试的人）。房间里不能有海报或白板，桌面要干净、不能有多余的东西：如果你用笔记本电脑，那就只能有笔记本；如果用台式机，那就只有键盘和鼠标，不能有笔、笔记本或任何别的物品。监考官对这点非常严格。你可以放一杯水，因为考试很长（90 分钟），但**最重要**的是有一把好椅子。24 小时后你会知道分数，及格线是 **>75%**，你会收到一张 Credly 证书。

走到这一步，恭喜你通过了考试并拿到了认证。希望这篇文章对你有帮助，也希望它能鼓励你学更多、接更大的挑战——Linux Foundation、CNCF 和 CD Foundation 还有很多认证可考。记得保持好奇，并把知识分享给别人 🚀

---

## 总结

- **按权重分配复习时间。**Principles（30%）+ Terminology（20%）+ Patterns（20%）就是 70% 的分数，Tooling 只有 14%——先把「什么是 state drift、什么是 reconciliation、四条原则分别是什么意思」讲清楚，比记 ArgoCD 的某个参数值更划算。
- **厂商中立是出题原则，也是答题原则。**凡是题目逼你在 ArgoCD 和 Flux 之间选一个「更好的」，多半属于理解偏差；考纲里的表述是「ArgoCD、Flux 及替代品」并列。
- **参考资料有明确的优先级。**Open GitOps 的四条原则是地基，Flux 的 concepts 文档是理解模式的最佳入口，ArgoCD 与 Jenkins X 文档补齐实现视角，免费课程与练习平台负责手感。
- **动手比看视频重要。**作者明确提醒不要陷进 YouTube 推荐流；Killercoda 上的场景足以覆盖考试所需的操作层面认知。
- **考务细节能决定成败。**提前 30 分钟进 PSI、提前装好插件、清空桌面与墙面，这些都与知识水平无关，但每年都有人在这里出问题。
- 一句话：CGOA 考的是「你对 GitOps 这套方法论的表述是否准确」，而不是「你会不会用某个工具」。

