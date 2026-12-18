# OpenTelemetry 人物志 —— KubeCon Japan 2026

> 原文标题：The Humans of OpenTelemetry - KubeCon Japan 2026
> 原文链接：<https://opentelemetry.io/blog/2026/humans-of-otel-japan/>
> 发布日期：2026-10-21

---

## 核心要点

- 这是「Humans of OTel」系列的第 5 期，在 KubeCon Japan 2026（横滨）现场采访了 5 位来自日本企业的可观测性实践者
- 降低参与门槛的心理距离——看到和自己背景相似的人在贡献
- 这提示推广 OTel 时，技术优势不是唯一说服点
- 发现真实痛点——比 issue tracker 更早暴露可用性问题
- 这五条路径基本覆盖了 OTel 在不同组织中的「入口」

## 导读

我们带着第五期 [Humans of OpenTelemetry](https://opentelemetry.io/blog/2025/humans-of-otel-eu/) 回来了，而且第一次来到日本！在横滨举办的 KubeCon + CloudNativeCon Japan 2026 上，我采访了日本云原生社区的 OpenTelemetry 最终用户和实践者，听他们讲述自己是如何与 OTel 结缘的：（全文分 3 个小节展开。）

---

- [Yuzuru Ohira](https://github.com/yuzujoe)（LayerX）
- [Chikahisa Mikata](https://github.com/chmikata)（Loglass）
- [Yoshiki Fujikane](https://github.com/ffjlabo)（CyberAgent）
- [Takashi Okamoto](https://github.com/okamototk)（NTT DATA）
- [Kohei Sugimoto](https://github.com/kohbis)（MIXI）

采访以日语进行，下面的实录是英文译本。视频录像发布后，我们会补充到本文中。

感谢迄今为止所有为 OpenTelemetry 做出贡献的人。期待在 2026 年及以后继续看到大家的贡献！🎉

> 💡 **译注**：Humans of OpenTelemetry 是 OTel 博客的系列栏目，此前已在欧洲、北美等地的 KubeCon 现场做过，用访谈形式记录终端用户如何在生产中使用 OTel。它与技术文档的视角不同：重点不在 API 怎么调，而在「人」——他们从哪条路径接触到这套标准、如何理解可观测性、偏爱哪种信号。这类内容对判断生态落地情况往往比 changelog 更有参考价值。

## 访谈实录

以下是他们的分享。

### 1- 认识 OTel 人物志的各位

**YUZURU OHIRA：** 我是 Yuzuru Ohira，在 LayerX 担任工程经理。

**MIKATA CHIKAHISA：** 我叫 Mikata，是 Loglass 的 SRE。

**YOSHIKI FUJIKANE：** 我叫 Yoshiki Fujikane，是一名平台工程师。

**TAKASHI OKAMOTO：** 我是 Takashi Okamoto，NTT DATA 的 AI 战略师。

**KOHEI SUGIMOTO：** 我叫 Kohei Sugimoto，是 MIXI 的 SRE。

### 2- 你是如何接触到 OpenTelemetry 的？

**YUZURU OHIRA：** 我以前在一家可观测性公司工作，那段时间就在做 OpenTelemetry 相关的事情；到了现在的公司，我继续在实际项目中使用 OpenTelemetry，所以一直没有离开这个领域。

**MIKATA CHIKAHISA：** 我们当时有一个引入 Grafana 技术栈的项目，那是我第一次接触 OpenTelemetry。

**YOSHIKI FUJIKANE：** 为了提升我们内部运行平台的可观测性，我们使用了 Datadog 这类 SaaS 工具，现在到了想正式引入 OpenTelemetry Collector 的阶段。我们目前正处于评估期，而正是为了这次评估开始使用它，我才接触到 OpenTelemetry。（译注：OpenTelemetry Collector 是 OTel 提供的厂商中立的数据管道组件，负责接收、处理并导出 traces / metrics / logs。）

**TAKASHI OKAMOTO：** 我们刚开始做可观测性的时候，每家厂商的做法都不一样，后来 OpenTelemetry 把它标准化了。我觉得这非常了不起，也是我接触它的契机。

**KOHEI SUGIMOTO：** 在使用可观测性 SaaS 产品的过程中，我一直在寻找更适合我们的方案，那时我遇到了 OpenTelemetry。

### 3- 可观测性意味着什么？

**YUZURU OHIRA：** 对我来说，它是系统架构的一部分——是你在写代码时就要作为架构来设计的东西。

**MIKATA CHIKAHISA：** 我认为它是用来展示系统健康状态的关键信息。

**YOSHIKI FUJIKANE：** 可观测性是运维系统的关键要素之一。随着你开发各种规模的服务，时间一年年过去，关于这些服务的知识会逐渐流失。即便如此，你仍然可以持续采集系统的信号，把系统当作黑盒来理解，我认为这在运维上非常有价值。从这个意义上说，我觉得可观测性是我们真正需要的东西。

**TAKASHI OKAMOTO：** 可观测性就像一个小孔，让你能看到系统里的一切——坏的部分和好的部分。

**KOHEI SUGIMOTO：** 我认为它是一种正确理解系统、并朝着正确方向改进系统的手段。

### 4- OpenTelemetry 对你来说是什么？

**YUZURU OHIRA：** OpenTelemetry 是设计可观测性时最基础的思维方式，所以对我来说它就像一本教科书——我在做自己的实现时，会参考 OpenTelemetry 是怎么实现的。

**MIKATA CHIKAHISA：** 我认为它是表达系统健康状态的标准规则与规范。

**YOSHIKI FUJIKANE：** OpenTelemetry 对我来说是什么？这个问题真的很难。就目前而言，它是一个让我觉得非常有意思、值得不断试验的东西。

**TAKASHI OKAMOTO：** OpenTelemetry 是为那个小孔提供输入的东西——它承载各种各样的数据：metrics、logs 和 traces。所以它是一根管道。嗯，说它是「孔」有点失礼——它是一根管道。

**KOHEI SUGIMOTO：** 可观测性伴随着很多困难，而我认为 OpenTelemetry 就是在这一切之中给我们提供指导原则的东西。

### 5- 你最喜欢哪种遥测信号？

**YUZURU OHIRA：** 我喜欢 tracing。

**MIKATA CHIKAHISA：** Traces。我相信 trace 是一切的基础——是最先、最重要的核心部分——所以我真的很喜欢 traces。

**YOSHIKI FUJIKANE：** 我最喜欢的信号是 traces。就我个人而言，我非常享受了解系统如何运作，所以一个能告诉我系统内部发生了什么行为、又导致了什么结果的信号最契合我。这就是我选 traces 的原因。

**TAKASHI OKAMOTO：** 与其说是一种信号本身——我最近在做 AI agent 的可观测性，所以我喜欢[生成式 AI 语义约定](https://opentelemetry.io/docs/specs/semconv/gen-ai/)。

**KOHEI SUGIMOTO：** Metrics。在众多遥测数据中，metrics 能很好地吸收其他数据，并对成本优化、汇总这类工作有帮助。

## 收尾

这是 KubeCon + CloudNativeCon Japan 上的第一期 Humans of OpenTelemetry。每个人都沿着不同的路径来到 OpenTelemetry：在可观测性厂商工作、引入 Grafana 技术栈、评估 Collector、欢迎跨厂商的统一标准，以及寻找比 SaaS 工具更合适的方案。五位受访者中有三位最喜欢的信号是 traces，metrics 和生成式 AI 语义约定也各有人青睐。

下图把这五条入场路径并排放在一起：

```
  ┌────────────────────────────┐
  │ 在可观测性厂商工作         │──┐
  ├────────────────────────────┤  │
  │ 引入 Grafana 技术栈        │──┤
  ├────────────────────────────┤  │      ┌────────────────────────┐
  │ 为内部平台评估 Collector   │──┼─────▶│  OpenTelemetry         │
  ├────────────────────────────┤  │      │  统一的信号与语义约定  │
  │ 厌倦各厂商各行其是         │──┤      └────────────────────────┘
  ├────────────────────────────┤  │
  │ 寻找比 SaaS 更合适的方案   │──┘
  └────────────────────────────┘

  共同的结果：同一套 API / SDK / 语义约定，而不是五套私有 agent
```

非常感谢 Yuzuru、Mikata、Yoshiki、Takashi 和 Kohei 分享他们的故事。我们希望未来能在日本再次举办 Humans of OpenTelemetry！

## 加入我们！

如果你有关于在组织中如何使用 OpenTelemetry 的故事想分享，我们非常期待听到！分享方式：

- 加入 [CNCF Community Slack](https://communityinviter.com/apps/cloud-native/cncf) 上的 [#otel-sig-end-user 频道](https://cloud-native.slack.com/archives/C01RT3MSWGZ)
- 参加我们的 [OTel in Practice](https://opentelemetry.io/community/end-user/otel-in-practice/) 线上分享
- 在 [OpenTelemetry 博客](https://opentelemetry.io/docs/contributing/blog/) 上分享你的故事
- 基于你的经验提出[蓝图或参考实现](https://opentelemetry.io/docs/guidance/#how-to-contribute)
- 通过 [CNCF Community Slack](https://communityinviter.com/apps/cloud-native/cncf) 联系我们，告诉我们你还想看到哪些类型的活动！

别忘了在 [Bluesky](https://bsky.app/profile/opentelemetry.io)、[Mastodon](https://fosstodon.org/@opentelemetry) 和 [LinkedIn](https://www.linkedin.com/company/opentelemetry/) 上关注 OpenTelemetry，并使用 **#OpenTelemetry** 标签分享你的故事！

也别忘了订阅我们的 [YouTube 频道](https://youtube.com/@otel-official)，获取更多精彩的 OpenTelemetry 内容！

---

## 总结

**关键结论**

- 这是「Humans of OTel」系列的第 5 期，在 KubeCon Japan 2026（横滨）现场采访了 5 位来自日本企业的可观测性实践者
- 降低参与门槛的心理距离——看到和自己背景相似的人在贡献
- 这提示推广 OTel 时，技术优势不是唯一说服点

**行文脉络**

- 访谈实录
- 收尾
- 加入我们！

*（本段由正文结构与核心要点自动整理。）*
