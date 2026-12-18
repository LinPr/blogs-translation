# ObservabilityCON 来了，你打算讲点什么？

> 原文标题：ObservabilityCON is coming. What will you talk about?
> 原文链接：https://grafana.com/blog/observabilitycon-is-coming-what-will-you-talk-about/
> 发布日期：2020-09-15

---

## 核心要点

- Grafana 首届 ObservabilityCON 定在 2020 年 10 月 26–29 日，官方为社区预留了演讲席位，议题征集（CFP）截止 9 月 22 日 23:59 PT。
- 官方明确鼓励首次演讲者与来自弱势群体的讲者投稿，这是征稿里唯一带倾向性的表述。
- 除 Grafana 本身，官方希望看到围绕 Prometheus、Loki、Graphite 的实践，也接受与可观测性相关的「非技术」议题。
- 官方点名了七类选题：落地推行、规模化与架构、告警、分布式追踪、迁移故事、Loki 生产实践、可观测性职业路径。
- 分布式追踪方向的门槛被特意降低：Grafana 7+ 已内置 Zipkin 和 Jaeger 数据源，不需要自己搭一套环境再讲。

## 导读

这篇是征稿启事，回答的是「我没有惊人成果，能不能上台讲」。官方的态度是可以：他们要的不是 milestone，而是团队真实踩过的路——怎么推动落地、疫情期怎么扛住扩容、告警体系怎么演进、从旧日志/指标栈怎么迁出来。读完你能拿到一份官方认同的选题清单，以及一个明确信号：首次演讲者是被主动邀请的，而不是凑数的。投稿窗口只有一周，时间点是 9 月 22 日。

---

我们期待在 [Grafana ObservabilityCON](https://grafana.com/about/events/observabilitycon/2020/?pg=observabilitycon-is-coming-what-will-you-talk-about&plcmt=in-text)（10 月 26–29 日）期间，把可观测性从业者聚到一起，安排一系列技术演讲，并发布令人兴奋的新产品。为了办好这场首次专门聚焦可观测性的活动，幕后工作量不小（也很有趣！）。但日程里还缺一样东西：你。

没错，我们为社区成员预留了一些特别的演讲机会，用来分享你们的可观测性策略、项目，以及最爱的开源工具。我们的 [CFP 现已开放](https://grafana-labs.typeform.com/to/TstB3AOo#src=blog-post)，截止 9 月 22 日；我们的目标是凑出一组无论听众处在可观测性旅程哪个阶段都能受益的演讲。

**我们尤其鼓励首次演讲者和来自弱势群体的讲者投稿。期待看到你的提案！**

除了 Grafana 本身，我们也想展示社区最爱的开源可观测性技术有哪些创新用法，比如 Prometheus、Loki 和 Graphite。当然，我们也为与可观测性相关的「非技术」演讲留了空间。

需要一点灵感？以下是几个我们希望看到社区成员分享的主题方向：

### 落地推行

每个人都有自己的可观测性起点，每个团队的做法也各不相同。有的公司设了专职的可观测性小组，有的组织则把职责分散在不同团队里。在较小的组织中，这可能只是全栈工程师众多职责之一。如果你最近在公司推行了一套专门的可观测性策略与工具栈，你是怎么推动变更管理的？过程中做过哪些艰难取舍？最终哪种策略对你最有效？

### 规模化与架构

对很多云上软件公司来说，COVID-19 封锁给系统带来了严重压力。确保可观测性栈能扛住增长的活动量，对它们的业务至关重要。如果你的团队在疫情期间遇到扩容挑战，你是怎么解决的？你如何为复杂的可观测性世界（工具/指标/日志/追踪等）做架构设计，以支撑组织的业务？

### 告警

告警常被称为可观测性的「第四支柱」，在事故响应中对缩短 MTTR 至关重要。无论你是在用某种巧妙的方式使用 Grafana Alerts，还是想分享团队告警方式演进过程中的试错经历，我们都想听！

### 分布式追踪

自从我们的内部追踪专家 Joe Elliot 持续产出精彩的追踪[博客](https://grafana.com/author/joe/?pg=observabilitycon-is-coming-what-will-you-talk-about&plcmt=in-text)和[网络研讨会](https://grafana.com/go/webinar/introduction-to-distributed-tracing/?pg=observabilitycon-is-coming-what-will-you-talk-about&plcmt=in-text)以来，分布式追踪引起了大量关注，也收到了很多问题！但凭什么让 Joe 独占风头？如果你最近上线了 Zipkin 或 Jaeger，想分享一路上的经验，Grafana ObservabilityCON 是绝佳的舞台——特别是 [Grafana 7+ 现在已内置把这两个工具作为数据源的支持](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=observabilitycon-is-coming-what-will-you-talk-about&plcmt=in-text#tracing)。

### 迁移故事

没人爱听技术债，但人人都爱听你怎么爬出来的。你最近换掉了日志和指标栈吗？你会怎么帮别人为他们的场景挑到合适的工具？演进系统带来了哪些业务影响？

### Loki 生产实践

我们的开源日志聚合系统 Loki 已经 GA 快一年了。我们很想听听社区里 Loki 在生产中怎么用、落在你们工作流的哪个位置！

### 可观测性的职业路径

对可观测性的兴趣可以打开一扇通往全新职业机会的门。你会给刚想入门的人什么建议？你认为一名可观测性从业者需要具备哪些技能？

> 💡 **译注**：「首次演讲者」被写进征稿正文，不是客套。技术会议的 CFP 通常偏向已经有成熟案例、有演讲履历的人，结果是同一个圈子反复讲同一批故事；主办方主动降低门槛，换回来的是还没被讲过的现场细节——比如迁移时哪一步最痛、告警噪音怎么降下来的。对投稿者的实际含义是：不要等「做出成绩」再投，一场失败后的复盘同样符合这几类选题。

## 有演讲想法？

务必在 9 月 22 日 23:59 PT 前[在此提交申请](https://grafana-labs.typeform.com/to/TstB3AOo#src=blog-post)。如果还没做，[现在就注册参会](https://grafana.com/about/events/observabilitycon/2020/?pg=blog&plcmt=body-txt)！

*特别感谢我们的社区成员、来自 Redis Labs 的 Mikhail Volkov 启发了这篇文章！*

---

## 总结

- **这是一个有截止日的事件通知**：CFP 9 月 22 日 23:59 PT 关闭，会议 10 月 26–29 日举行，错过就没有补投窗口。
- **选题的门槛比想象中低**：官方列的七类方向里，多半是「过程」而非「成果」——迁移、扩容、告警演进都属于踩坑复盘，不需要亮眼数据。
- **首次演讲者是被明确鼓励的**：如果你在犹豫「我够格吗」，这篇的答案就是够；官方正是在解决 CFP 里老面孔过多的问题。
- **追踪方向最容易上手**：Grafana 7+ 内置 Zipkin/Jaeger 数据源，演示环境不必从零搭建，这降低了这类议题的准备成本。
- **别把它当产品发布来看**：文中没有版本号或功能细节，唯一提到的产品事实是 Grafana 7 的追踪数据源支持。
