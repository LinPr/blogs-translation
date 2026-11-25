# Grafana 入门：设计第一个仪表盘的最佳实践

> 原文标题：Getting started with Grafana: best practices to design your first dashboard
> 原文链接：https://grafana.com/blog/getting-started-with-grafana-best-practices-to-design-your-first-dashboard/
> 发布日期：2024-07-04

---


## 核心要点

- Errors（错误）：失败请求的比率（例如返回 HTTP 500 状态码）
- 1. 对齐（Alignment）：这是你呈现或组织内容的顺序，对参与度有显著影响
- 1. 颜色（Color）：我们的眼睛会被明亮、饱和的颜色吸引
- 1. 形状（Shape）：从周围环境中突显出来的复杂形状同样有助于吸引注意力
- 十多年来，Grafana 仪表盘通过把数据统一并以漂亮的图表、曲线等形式呈现，使组织能够达成这些（以及更多）可观测性目标

## 导读

就其核心而言，可观测性的目的是帮助人类理解并优化复杂系统。它让工程团队能够随时提问，并不仅知道「哪里出错了」，还能知道*为什么*出错。可观测性还让组织能够主动发现并解决性能问题——在最终用户有机会察觉之前。（全文分 4 个小节展开。）

---

[十多年来](https://grafana.com/blog/2023/07/14/celebrating-grafana-10-top-10-grafana-features-you-need-to-know-about/?pg=getting-started-with-grafana-best-practices-to-design-your-first-dashboard&plcmt=in-text)，Grafana 仪表盘通过把数据统一并以漂亮的图表、曲线等形式呈现，使组织能够达成这些（以及更多）可观测性目标。尽管 Grafana 以易用著称，我们也意识到在你准备构建第一个仪表盘时，一点点指引就能带来很大帮助。

这篇面向 Grafana 新手的博文，梳理了高效仪表盘设计背后的一些关键原则。从了解你的受众，到选择要包含哪些指标，以下这些有用的准则能帮你即刻开始创建出色且信息量充足的 Grafana 仪表盘——把你的数据变成可操作的洞察。

*注：想进一步了解 Grafana 仪表盘设计并观看演示，请查看我们的[「Grafana 仪表盘设计入门」网络研讨会](https://grafana.com/go/webinar/getting-started-with-grafana-dashboard-design/?pg=blog&plcmt=body-txt)。*

## 了解你的受众（以及*他们*想知道什么）

设计 Grafana 仪表盘的一条黄金法则，是围绕特定目的或用例来设计。你的仪表盘应当要么通过数据的逻辑递进讲述一个故事（例如从大到小，或从概览到细节），要么回答一个问题，或者两者兼有。要有效做到这一点，你需要理解仪表盘的目标用户或受众。

举例来说，工程师使用 Grafana 仪表盘的目标与产品经理截然不同。工程师大概率希望可视化能快速传达其服务或系统是否按预期运行，并在出现性能劣化时帮助定位问题原因。而产品经理可能会用 Grafana 仪表盘来了解客户如何访问并与他们的应用交互。结论是什么？Grafana 仪表盘的[用例范围极其广泛](https://grafana.com/blog/2023/12/27/grafana-dashboards-in-2023-memorable-use-cases-of-the-year/?pg=getting-started-with-grafana-best-practices-to-design-your-first-dashboard&plcmt=in-text)，无论是工作还是个人场景。

这意味着，在开始设计之前，你应当站在目标用户的角度，梳理他们在数据可视化方面的具体目标与需求。作为这项练习的一部分，也要考虑交付方式与所需交互程度——例如，放在 PDF 报告里呈现的仪表盘不会是交互式的，但它可能是把月度绩效报告发给管理层的最佳方式。

## 善用视觉层级

明确受众及其目标之后，就该思考如何在仪表盘中最高效地呈现信息。这就是*视觉层级（visual hierarchy）*概念的用武之地。

视觉层级是一种模式：某些元素比其他元素更突出、更能吸引注意力，从而暗示出重要性的层级。通过使用视觉层级，你可以引导观看者关注你最希望他们关注的信息。

有若干类视觉层级值得考虑：

1. **对齐（Alignment）**：这是你呈现或组织内容的顺序，对参与度有显著影响。例如在英语国家，用户倾向于以「Z」字形从左到右、从上到下扫视页面内容——无论是书本、网页还是 Grafana 仪表盘。了解这一点，你大概会想把关键内容放在仪表盘的左上角。
2. **大小（Size）**：这一点相当直白：组件尺寸越大，感知到的重要性越高。例如，你可以用一个大的 [stat 面板](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/stat/?pg=blog&plcmt=body-txt)强调关键指标，然后把支撑数据与其他细节放在其下方更小的[面板](https://grafana.com/docs/grafana/latest/panels-visualizations/?pg=blog&plcmt=body-txt)中。

展示「大小」重要性的示意图

1. **颜色（Color）**：我们的眼睛会被明亮、饱和的颜色吸引。如果某个对象的颜色与背景在视觉上明显不同，观看者通常会先注意到它。所以，如果你不得不在仪表盘中部使用较大面板——例如放一个 [geomap](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/geomap/?pg=blog&plcmt=body-txt)——但又想强调顶部面板中的信息，你可以用颜色把用户的注意力引回顶部。

展示「颜色」重要性的示意图

1. **形状（Shape）**：从周围环境中突显出来的复杂形状同样有助于吸引注意力。

记住，仪表盘里的所有内容都应当重要，但并非所有内容都*同等*重要。再说一次，视觉层级的力量在于它能引导用户关注仪表盘中最重要的信息。

最后，在考虑这些视觉线索时，可访问性始终重要。例如，为了照顾色盲用户，应避免红绿配色组合，因为这对他们来说可能难以分辨。

## 选对指标

指标是仪表盘设计中的另一个重要考量。为了选出要突出展示的正确指标，你同样应当考虑目标用户，以及他们为得出结论、采取行动所需的信息。

例如，运维与工程团队往往优先关注那些能帮他们维持 SLO 一致性、提升可用性并降低 MTTR 的指标。对这类仪表盘用户来说，用 **[RED 方法](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/?pg=getting-started-with-grafana-best-practices-to-design-your-first-dashboard&plcmt=in-text#red-method)**来定义指标会很有帮助。RED 代表：

- **Rate（速率）**：每秒请求数
- **Errors（错误）**：失败的请求数
- **Duration（耗时）**：这些请求花费的时间，以及延迟测量的分布

RED 方法能帮你衡量客户在使用你的服务时的满意度。在下面的仪表盘中，我们的服务包含三层：负载均衡层、Web 应用层与后端数据库，我们为每一层跟踪 RED 指标。

展示 RED 指标的 Grafana 仪表盘

RED 方法用于观察服务层，而 **[USE 方法](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/best-practices/?pg=blog&plcmt=body-txt#use-method)** 用于观察基础设施层。该方法帮助跟踪支撑服务或应用的底层基础设施资源，例如 CPU、内存、磁盘与网络组件。USE 代表：

- **Utilization（使用率）**：资源（例如 CPU）处于忙碌状态的时间百分比
- **Saturation（饱和度）**：资源需要处理的工作量，通常用队列长度或节点负载来表示
- **Errors（错误）**：错误事件的数量

例如，网络管理员或工程师可能会用 USE 方法来确保资源不会过度饱和进而引发性能问题。

展示 USE 指标的 Grafana 仪表盘

另一组值得考虑的指标是监控的四大黄金信号（Four Golden Signals）。它定义在[Google SRE 手册](https://sre.google/sre-book/monitoring-distributed-systems/#xref_monitoring_golden-signals)中，包括：

- **Latency（延迟）**：处理一个请求所花的时间
- **Traffic（流量）**：衡量系统承受多少需求的指标。对 Web 服务而言，这通常体现为每秒 HTTP 请求数。
- **Errors（错误）**：失败请求的比率（例如返回 HTTP 500 状态码）
- **Saturation（饱和度）**：你的系统有多「满」，例如就内存与 I/O 而言。这一点很重要，因为许多系统在达到 100% 使用率之前就会出现性能劣化。

这些是监控系统性能的核心基线指标。正如 Google 所说，如果你只能测量面向用户的系统中的四个指标，那就专注这四个。

下图把上述三类方法论对应到它们所观察的层次：

```
  ┌──────────────────────────────────────────────────────────┐
  │  服务层 / Service layer                                  │
  │  ┌────────────────────────────────────────────────────┐  │
  │  │  RED：Rate · Errors · Duration                     │  │
  │  │  关心「用户请求是否被好好服务」                    │  │
  │  └────────────────────────────────────────────────────┘  │
  ├──────────────────────────────────────────────────────────┤
  │  基础设施层 / Infrastructure layer                       │
  │  ┌────────────────────────────────────────────────────┐  │
  │  │  USE：Utilization · Saturation · Errors            │  │
  │  │  关心「资源是否被打满」                            │  │
  │  └────────────────────────────────────────────────────┘  │
  ├──────────────────────────────────────────────────────────┤
  │  面向用户的系统 / User-facing system（跨层）             │
  │  ┌────────────────────────────────────────────────────┐  │
  │  │  Golden Signals:Latency · Traffic · Errors · Sat.  │  │
  │  └────────────────────────────────────────────────────┘  │
  └──────────────────────────────────────────────────────────┘
```

## 迭代、迭代、再迭代

可观测性是一段旅程，而非终点。它需要周密的规划、有效的反馈回路与持续改进。仪表盘设计也是如此：你会（也应该）始终处于迭代之中。

「坏」指标与「好」指标的定义，甚至正向状态与负向状态的界定，都可能随时间对你和你的用户发生变化。即便你觉得已经做出了那个完美仪表盘，也要记住总有演进或改进的空间。

想了解更多并观看仪表盘设计相关的演示，请观看我们的点播网络研讨会[「Grafana 仪表盘设计入门」](https://grafana.com/go/webinar/getting-started-with-grafana-dashboard-design/?pg=blog&plcmt=body-txt)。你也可以参考我们的[仪表盘模板库](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt)与[技术文档](https://grafana.com/docs/grafana/latest/getting-started/build-first-dashboard/?pg=blog&plcmt=body-txt)。

祝设计愉快！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace 与仪表盘最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)***

> 💡 **译注**：RED、USE 与四大黄金信号经常被混用，关键区别是**观察对象不同**：RED 只看「请求」维度，适合面向用户的服务；USE 只看「资源」维度，适合 CPU、磁盘、网卡等基础设施；黄金信号横跨两者，额外强调 Saturation 是「在 100% 之前就开始劣化」的预警信号。文中「Z 字形扫视」的说法仅适用于从左到右阅读的语言环境，中文、阿拉伯语等界面布局需要反过来考虑。

---

## 总结

**关键结论**

- Errors（错误）：失败请求的比率（例如返回 HTTP 500 状态码）
- 1. 对齐（Alignment）：这是你呈现或组织内容的顺序，对参与度有显著影响
- 1. 颜色（Color）：我们的眼睛会被明亮、饱和的颜色吸引

**行文脉络**

- 了解你的受众（以及*他们*想知道什么）
- 善用视觉层级
- 选对指标
- 迭代、迭代、再迭代

*（本段由正文结构与核心要点自动整理。）*
