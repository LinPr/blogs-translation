# Amgen 如何用 Grafana 管理 on-call 排班（以及值班倦怠）

> 原文标题：How Amgen Manages On Calls (and Burnout) with Grafana
> 原文链接：https://grafana.com/blog/how-amgen-manages-on-calls-and-burnout-with-grafana/
> 发布日期：2019-07-02

---

## 核心要点

- 把「人」当成系统的一部分来度量：除了画指标、画日志，还可以用 Grafana 画 on-call 排班，让值班负担变成可观测量化的数据。
- 第一个收益是**运维侧**：用 SLO dashboard 底部一个默认收起的 row，把当前值班人、联系方式、轮班起止时间、告警升级层级都塞进去，外部客户或团队出问题时能快速找到对的人。
- 关键技巧是 Grafana 的 row 折叠特性：**面板不展开就不会发起查询**，所以这些「找人」信息几乎零成本地挂在 dashboard 上。
- 第二个收益是**管理侧**：按人统计值班天数与实际响应的事件数，暴露「时长均等但体验不均等」的问题——发布计划、应用变更、突发故障都会让某些轮班更苦。
- 度量值班不是为了考核，而是给工程师一个和 manager 对话的事实依据：半夜被叫醒的人终于有数据说「我一直在被叫」。

## 导读

这篇回答的是一个常被忽略的问题：可观测性除了度量系统，能不能也度量「值班的人」？Amgen 的设计工程师 Jordan J. Hamel 在 GrafanaCon 的分享给出的答案是能，并且已经落地成两个具体做法。结论很直接：用 Grafana 的 row 把值班联络信息做成随手可查的一层，再用按人聚合的 dashboard 把值班负担显性化。读完你能拿到两个可以直接抄的做法——一个解决「出事了找谁」，一个解决「谁被叫得最多」，以及为什么后者能实际降低倦怠。

## 正文

> 原文作者：Jordan J. Hamel（Amgen 设计工程师），本文由 Grafana Labs 整理

关于「把所有东西都画成图」的说法已经很多了，但你是否想过把「所有人」也画出来——尤其是他们的 on-call 排班？

「不让大家在 on-call 里被烧干，这是业界一直在讨论的话题，」生物技术公司 Amgen 的设计工程师 Jordan J. Hamel 说。事实上，今年早些时候，Grafana Labs 的 UX 总监 David Kaltschimdt 就分享过[万无一失的 Kubernetes dashboard](https://grafana.com/blog/2019/05/29/grafana-labs-at-kubecon-foolproof-kubernetes-dashboards-for-sleep-deprived-on-calls/?pg=how-amgen-manages-on-calls-and-burnout-with-grafana&plcmt=in-text)，用来改善工程师值班时的体验质量。

但总体而言，「从度量的角度看，on-call 这件事得到的关注远远不够，」Hamel 说。

在 [Amgen](https://www.amgen.com/)——一家以价值观为驱动、把新想法与新发现转化为重症患者药物的公司——Hamel 用 Grafana 追踪自己团队的值班情况，并在 [GrafanaCon](https://www.grafanacon.org/) 洛杉矶站的[演讲](https://www.youtube.com/watch?v=WQsyMguI8xQ&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=30)中鼓励其他组织也这么做。

「不管你的团队多大、组织多大，收集这些数据都很有价值，」Hamel 说。「设想一下：如果我们知道一年之内每个人的值班时长是均等的，但值班的体验并不均等，那会怎样？」

下面 Hamel 列出了用 Grafana 管理 on-call 轮班带来的两项主要改进。

### 改进运维

「从运维的角度看，你要做的是把有问题的人，快速连到能给答案的人，」Hamel 说。

组织里经常有外部客户或兄弟团队，他们并没有日常访问 on-call 排班的权限。于是问题发生时——尤其是在非工作时间——他们不知道该找谁帮忙处理某个应用。

举例来说，如果一位重要客户发现某个应用报错正在引起用户不满，他们需要一条能在组织内找到人的途径。又或者，在很多组织里存在独立的 7×24 NOC 团队，或者正在值班的 SRE 团队，用户需要能紧急联系上他们。

用 Grafana，Hamel 搭了 SLO dashboard，只要展开底部的一个 row 就能轻松解决这个问题。

*（原文此处配图：Slide 6）*

「如果你们还没用过 Grafana 的 row，那真的很好用，因为在你点开折叠面板之前，里面的查询根本不会执行，」Hamel 说。

在这个 row 里，你可以提供当前值班联系人、备用联系方式、值班轮班的起止时间等信息。某条告警的升级层级（escalation level）这类数据也可以被追踪并传达给用户。

「我们有几十个团队，但我们只用一个 tag 标识符，然后把这一切都做成模板化的，这样你就能找到对的应用程序对应的那位值班人，」Hamel 说。

Hamel 说，现在出了问题，这些 dashboard 能帮忙「更快地把人连起来，并降低理解上下文的摩擦」。

### 更好的 manager，更好的团队士气

不管 manager 多努力，on-call 的班次往往并不是生来平等的。工程师的值班总时长也许和同事一样，但由于发布计划、应用更新或突发故障，轮班常常并不均衡。

工程师会自己判断自己是不是已经到了工作上的临界点，但 Hamel 说，manager 只要在 Grafana 里追踪 on-call 过程，就能帮着降低团队的倦怠。

「人是你的系统的一部分，所以你应该度量这些指标来支持他们，」他说。「而 Grafana 正是做这件事的合适地方，而且不会把它搞得太复杂。」

*（原文此处配图：Slide 7）*

Hamel 演示了一块 dashboard 如何追踪每位工程师的值班天数，以及他们在班次中响应的事件数量。现在 manager 更清楚团队的工作负载有多均衡（或者多不均衡），而这些信息也让工程师有了底气。

「对那些半夜觉得手机在枕边震动（phantom buzz，幻震）过的人，这给了你一个和 manager 谈话的机会，」Hamel 说。「不用再只是觉得自己总在半夜被叫，现在你有数据可以拿出来。」

Hamel 说，最终每个人都会「得到更愉快的值班体验」。

想看 Hamel 完整讲解他为 Grafana 收集 on-call 数据的最佳实践，点[这里](https://youtu.be/WQsyMguI8xQ?t=148)。

**想了解更多 [GrafanaCon 2019](https://www.grafanacon.org/) 的内容，请在 [YouTube](https://www.youtube.com/watch?v=EsU8558QQIw&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=1) 上查看全部演讲。**

> 💡 **译注**：这个案例的价值不在「多画一块 dashboard」，而在于它对可观测性边界的一次扩展——把「值班负担」当成一个可以被采样的指标。注意 Hamel 用到的 row 折叠技巧：Grafana 的 row 在折叠状态下不会向后端发查询，所以把「当前值班联系人」这类静态或低频信息放进去，等于零查询开销地挂在现有 SLO dashboard 上。这让「出事了找谁」这件事不再依赖一张会过期的 wiki 页面，而是和 SLO 数据放在同一个上下文里。第二块 dashboard 则用了典型的「按人聚合」视角：值班天数和响应事件数都是人对人的比较量，它的作用不是考核，而是把不可见的疲劳变成可以摆到桌上的事实。

## 总结

- 可观测性的对象可以不止是系统：on-call 排班、值班天数、响应事件数同样是可以被度量、被可视化的数据，而且度量成本极低。
- 「出事了找谁」是真实的运维痛点，尤其是外部客户和没有排班权限的兄弟团队；把值班联络信息做进 SLO dashboard 的折叠 row，是一个几乎零成本的解法。
- 折叠 row 的性能特性（不展开不查询）是这个做法能成立的前提，值得在设计 dashboard 时当成常规手法使用。
- 「值班时长均等」不等于「值班体验均等」，只统计时长会掩盖发布期、故障期的不均衡，所以必须同时看天数与事件数。
- 度量值班负担的正确用途是给工程师提供对话依据，而不是做成考核指标——一旦变成考核，数据就会被优化，反而失去意义。
