# 作为 Linux Foundation 的 CNCF mentee：我和 Kyverno 的这段经历

> 原文标题：Being a Linux Foundation’s CNCF mentee — My journey with Kyverno
> 原文链接：https://www.cncf.io/blog/2021/06/15/being-a-linux-foundations-cncf-mentee-my-journey-with-kyverno/
> 发布日期：2021-06-15
> 原文作者：Yashvardhan Kukreja

---

## 核心要点

- LFX CNCF Mentorship 与 GSoC 类似：每季度一轮，组织方在 `cncf/mentoring` 仓库提项目，约 2 周提想法、约 2 周收申请，入选后在维护者个人指导下做 3 个月。
- 作者的项目是给 Kyverno 加一套 Prometheus 兼容的 metrics 导出：从零写一个自定义 exporter，挂到 Kyverno 常规部署里作为独立 server 提供指标。
- 第一个月几乎不写代码——全花在指标设计、跟社区讨论、按反馈反复改设计上；之后两个月才做开发、用 Helm 引导部署、并交付一份可直接用的 Grafana dashboard。
- 不需要任何「提前起跑」：作者是在项目想法提出几天后才开始给 Kyverno 提交 PR，从 `good-first-issue` 入门。
- 不需要 Go 专家水平：作者只靠翻 1–2 小时《A Tour of Go》的基础，就给 Kyverno、Starboard、Linkerd、Trivy、Kuberhealthy 提交过代码。
- 作者认为最大的误解是把 stipend（津贴）当唯一动机；真正长期有价值的是指导、技能与社区网络。

## 导读

这是一篇 LFX Mentorship 的参与者复盘，回答的是「一个普通学生怎么从零进入 CNCF 项目、四个月里到底做了什么、以及需要什么前置能力」。作者把流程讲得很具体：订阅 `cncf/mentoring` 仓库、从 good-first-issue 起步、写 cover letter、和导师对齐设计。结论也直白——门槛比想象中低，真正难的是熬过设计阶段的反复和保持耐心。读完你能拿走一份可执行的申报路径，以及一个判断：这类项目里最值钱的不是津贴。

---

大家好！最近我完成了 LFX CNCF Mentorship Programme。这是一个开源项目计划，我在其中参与了一个很酷的项目，名字叫 [Kyverno](https://github.com/kyverno/kyverno)。于是我决定写一篇博客，把从申请到项目结束的整段经历记录下来，讲讲我从中获得的经验，以及你怎样才能也成为这样一个优秀计划的一部分——重点不是它给的钱，而主要是它能带来的那种极好的指导和社交机会。

# 那么，LFX CNCF Mentorship Programme 是什么

这个计划由 [The Linux Foundation](https://linuxfoundation.org/) 发起，旨在推动全球各地的人参与开源开发。它和其他开源计划（比如 Google Summer of Code）类似：你有机会在项目维护者的个人指导下，用 3 个月时间参与一个开源项目。

# 这个计划怎么运作

这个计划的流程相当直接，和市面上其他开源计划很像。

每个季度，计划都以各家组织提出希望 mentee 去做的项目想法开始。在大约 2 周的时间里，他们在[这个仓库](https://github.com/cncf/mentoring)上公布自己的想法。

https://github.com/cncf/mentoring

这段时间之后，接下来约 2 周是申请阶段，感兴趣的人在 Linux Foundation 官网上提交申请（一份 cover letter）。

再过几天结果公布，然后就到了好玩的部分：入选的 mentee 和自己的导师建立联系，开始做自己被选中的项目。

# 我是怎么被选上的

其实很直接。我订阅了[这个仓库](https://github.com/cncf/mentoring)，这样只要有组织提出想法，我就能收到通知，然后去看。

最早被提出的项目之一来自 Kyverno，内容是关于开发一套机制让它对外暴露 Prometheus 兼容的指标。这对我来说很耳熟，因为我之前在最基础的层面上做过类似的事。于是我去看了 Kyverno，也很喜欢这个项目——无论是它提供的功能、展现出的特性迭代速度，还是体现出来的社区参与度。所以我决定瞄准这个项目，并立刻开始给它做贡献。

我从一个 [*good-first-issue*](https://github.com/kyverno/kyverno/issues/1468) 入手，这让我对代码库熟悉到了足以开始处理一些功能类 issue 的程度。很快我就进入了状态，对 Kyverno 的源码足够熟悉，可以顺畅地干活而不出岔子。

我给 Kyverno 提的第一个 PR 🙂

与此同时我也很积极地参与社区，比如参加 Kyverno 的社区 meetup，还会在社区的 Slack 频道里帮人解答使用 Kyverno 时的疑问。

申请阶段一开始，我就起草了一份不错的 cover letter，讲清楚我为什么想成为这个项目的 mentee、为什么我配得上等等。

申请结束几天后，我收到了确认入选的邮件（在你已经在 Goa 度假的时候收到这种消息，感觉相当不错 xD）

到现在为止我最喜欢的邮件之一 😛

之后我和导师 [Shuting Zhao](https://github.com/) 愉快地聊了一次，讨论这个项目从设计到开发再到上线会怎么推进，听起来都很轻松而且有规划。

# 关于 Kyverno

**Kubernetes 原生术语预警！**

[Kyverno](https://github.com/kyverno/kyverno) 是一个 Kubernetes 原生的策略管理引擎，你可以用它围绕校验、变更和生成行为，在整个 Kubernetes 集群里定义逻辑策略。

*想要更好的解释，看看*[*这个*](https://kyverno.io/docs/introduction/#quick-start)*🙂*

# 我具体做了什么

说说我在这个计划里的具体项目：我需要让 Kyverno 对外暴露一批（Prometheus 兼容的）指标，这组指标能提供大量关于 Kyverno 在终端用户集群上如何运作、以及新进与既有资源如何与 Kyverno 策略交互的洞察。

为实现这一点，计划是从零开发一个自定义 Prometheus exporter 并通过它暴露相关指标，再把这些指标作为 Kyverno 常规部署之上的一个专用 server 对外提供。

*想了解我项目的更多细节，比如介绍、动机以及怎么用，看看这个，很直接 🙂*

第一个月基本上没怎么写代码，它包含多轮循环：我设计指标、和社区讨论、再根据反馈重新设计。

设计阶段结束后我开始开发，在接下来的两个月里，我开发了这个 exporter，用 Helm 引导了它的部署，还给用户提供了一份即开即用的 Grafana dashboard，能直接呈现关于他们 Kyverno 部署现成的洞察。

# 为什么你绝对应该参加这个计划

从这个计划（或任何其他付费／非付费开源计划）中能获得的最好东西之一，是有机会被一组维护着一个很棒项目的优秀工程师亲自指导。除此之外，你还会获得更多与社区对话、建立联系并从他们那里获得反馈的机会和途径。

最后，津贴是额外的好处，因为何乐而不为呢 😉 但话虽如此，我强烈建议你不要把津贴当作参加这个计划或任何其他开源计划的唯一动机，因为那会遮蔽你的视野，让你看不到这个计划真正能提供的、真实而长久的收益——即技能、指导和社交机会。

## 它真的很难吗？

简单回答——不！

让我拿自己举例：

- 我是在 Kyverno 提出项目想法几天之后才开始给它做贡献的，所以我没有任何提前起跑的优势，也不需要。
- 你不需要成为 Go（或几乎任何其他语言）的专业人士才能为这类项目做贡献。我给 [Kyverno](https://github.com/kyverno/kyverno)、[Starboard](https://github.com/aquasecurity/starboard)、[Linkerd](https://github.com/linkerd/linkerd2)、[Trivy](https://github.com/aquasecurity/trivy)、[Kuberhealthy](https://github.com/kuberhealthy/kuberhealthy) 提交的代码，基本只用了翻 [“A tour of Go”](https://tour.golang.org/) 1–2 小时就能获得的知识。相信我！

说到底，做开源开发最重要的技能是***耐心***。

别担心，如果你还是觉得一头雾水，我很快会再写一篇文章，讲我究竟怎么对待任何一个开源仓库，并在第一次偶然发现它之后短短几小时内就开始给它做贡献。

# 再见

谢谢你读到这里！希望这篇博客足够有信息量（也有点意思？），让你对 LFX Mentorship Programme 的具体情况有所了解。

如果你对这个计划、开源开发、{cloud/kubernetes} 原生相关的东西或一般技术还有任何问题，或者只是想看看我做的东西，欢迎通过下面给出的社交媒体联系我：

***Twitter****：*[*https://twitter.com/yashkukreja98*](https://twitter.com/yashkukreja98)

***LinkedIn****：*[*https://linkedin.com/in/yashvardhan-kukreja*](https://linkedin.com/in/yashvardhan-kukreja)

***Github****：*[*https://github.com/yashvardhan-kukreja*](https://github.com/yashvardhan-kukreja)

在那之前，继续贡献 🙂

> 💡 **译注**：作者说「第一个月几乎不写代码」并非个例，而是这个项目里最容易被低估的部分。给策略引擎加指标，难点不在写 exporter，而在于确定哪些标签维度有意义、哪些指标一旦加上就无法撤销（指标名和标签组合一旦发布，下游 dashboard 和告警就会固化下来）。社区反复评审设计，本质是在为一个几乎不可回滚的对外契约做评审。

---

## 总结

- **可复制的申报路径**：订阅 `cncf/mentoring` 仓库拿项目通知 → 从 `good-first-issue` 入手熟悉代码库 → 参与社区 meetup / Slack → 写 cover letter → 和导师对齐设计与时间线。
- **前置能力被作者明确否掉了**：「Go 专家」不是门槛，1–2 小时的语言入门加上耐心就够了。真正的门槛是持续参与，以及在设计反复时保持投入。
- **这个项目最值钱的是设计阶段的反馈**：指标设计的来回讨论占了整个周期的四分之一，且发生在写代码之前——这也是为什么作者强调津贴不是重点。
- **适用边界**：这是一个单点经验，项目规模小（给一个引擎加导出器）、导师响应快、作者已有相关基础，这三点共同降低了难度；换成跨多个子项目的复杂题目，节奏会完全不同。
- **容易踩的坑**：把津贴当唯一动机，会在设计阶段拖长、代码迟迟不能落地的时期失去动力；反过来，先贡献再申请的顺序比先申请再熟悉项目更有效。
