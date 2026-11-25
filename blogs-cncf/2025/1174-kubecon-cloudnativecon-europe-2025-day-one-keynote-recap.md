# KubeCon + CloudNativeCon Europe 2025：第一天主旨演讲回顾

> 原文标题：KubeCon + CloudNativeCon Europe 2025: Day One Keynote Recap
> 原文链接：https://www.cncf.io/blog/2025/04/02/kubecon-cloudnativecon-europe-2025-day-one-keynote-recap/
> 发布日期：2025-04-02

---

## 核心要点

- 本届伦敦场开幕正值「云原生计算」十周年，CNCF CTO 兼创始人 Chris Aniszczyk 用十年回顾串起 Golden Kubestronauts、非洲培训计划（与 Andela 合作）与 GitJobs.dev 的 beta 发布。
- Honeycomb CEO Christine Yen 的主旨是「LLM 时代的观测性」：LLM 像 API，但难以测试、mock 和调试，解法是把观测性与 eval 打包在一起。
- eBay 首席架构师 Vijay Samuel 给出规模数字：**4600 个微服务**、**每天 15PB 日志**，他的团队把 LLM 当作「观测性积木」，用来总结和解释关键路径。
- Greg Kroah-Hartman 介绍 Linux 内核里的 Rust，给出内核社区的规模：**4992 名开发者**、**355+ 家雇主**。
- Rob Koch 展示用 Kubernetes 与 Kubeflow 做实时手语翻译，并指出全球目前只有两三家公司在做机器手语识别。
- Dash0 的 Kasper Borg Nissen 直接批评现状：没有「指标问题」也没有「链路问题」，只有「系统问题」，人肉在多个标签页之间关联信号是错的。

## 导读

这份回顾记录的是 KubeCon 第一天六场主旨演讲的要点，主线意外地集中：观测性被讲了三场（Honeycomb、eBay、Dash0），而且三场指向同一个矛盾——信号本身不缺，缺的是把信号变成可理解结论的那一层。eBay 的 4600 个微服务与 15PB 日增日志给出了这个矛盾的规模上限，Honeycomb 的答案是「观测性 + eval」，Dash0 的答案是「把平台工程原则套到观测性上」。另外两场分别是十年回顾与两个具体工程领域（内核 Rust、无障碍手语翻译）。

---

在伦敦一个晴朗的日子，来自世界各地的参会者涌入 ExCel 会展中心，参加 KubeCon + CloudNativeCon 2025 的第一天。以下是主旨演讲的简要回顾。

Cloud Native Computing Foundation 的 CTO 兼创始人 Chris Aniszczyk 欢迎大家，他谈到云原生计算的十周年，带大家重温了一段历史。Chris 向观众介绍了若干工作进展——从 Golden Kubestronauts 到非洲的培训计划（与 Andela 的合作）——并谈到 GitJobs.dev 的 beta 发布，这是一个寻找开源工作的渠道。随后 SAP 的 Vasu Chandrasekhara 与他同台，介绍了 NeoNephos——一个面向欧洲的主权云边连续体（sovereign cloud-edge continuum）。

Honeycomb 的 CEO 兼联合创始人 Christine Yen 带来了题为 **Observability in the age of LLMs** 的主旨演讲。Christine 解释说，今天写软件比以往任何时候都更像变魔术；而 LLM 虽然「像 API」，却让传统的做法变复杂了，因为它们难以测试、难以 mock、也难以调试。她认为答案是观测性，因为观测性帮助人们接受 LLM 带来的不可预测性。诀窍在于把观测性与 eval 捆绑在一起，这样团队能在好事和坏事发生的当下就捕获它们，并构建出随代码一同演进的系统。好消息是？这不算一项新技能，很多转变其实已经在发生。

> 💡 **译注**：为什么观测性要和 eval 捆在一起？传统软件的行为由代码唯一确定，所以「正确性」可以在 CI 里用单元测试断言；LLM 的输出是概率性的，同一个输入可能给出不同结果，单元测试的通过/失败二元判断就失效了。eval 提供的是「质量评分」而非「断言」——它给每次输出打分，判断好坏。但只打分不够：分数掉了要能查出是哪次调用、哪个 prompt、哪份上下文导致的，这正是 trace 擅长的事。把 eval 的分数挂到 span 上，坏样本才留得下来、可复现、可回溯，否则线上出了问题只能靠猜。

eBay 的首席 MTS 兼架构师 Vijay Samuel 讲述了 **AI 驱动的观测性解释器——我们真的用 AI 做了点事！** eBay 站点由 4600 个微服务驱动、每天产生 15PB 日志，Vijay 解释了故障如何影响团队提供最高质量客户体验的能力，而纯靠人力处理这么多数据非常笨重。于是他的团队从小实验开始，把 LLM 当作观测性的积木，用来总结和解释关键路径。他们找到了可以自动化的简单流程，最终走向发挥 LLM 的长处，同时清楚认识到有些事情仍然更适合用代码做。

Linux 内核维护者、The Linux Foundation 研究员 Greg Kroah-Hartman 讲了 **Linux 内核中的 Rust：云原生性能与安全的新时代**。Greg 带观众梳理了 Rust 与 Linux 之间的紧密关系，并分享了一些统计数据，包括 Linux 拥有 4992 名开发者和 355 家以上的雇主。

Slalom Build 的负责人、美国手语使用者 Rob Koch 分享了他从事手语机器识别的经历，演讲题为 **通过 Kubernetes 赋能无障碍：实时手语翻译的未来**。Rob 解释说，目前全球只有两三家公司在做这件事，他的公司正用 Kubeflow 和 Kubernetes 迎接这个挑战。Kubeflow 简化了机器学习模型的部署，确保从训练到生产的平滑过渡。未来，公司希望为识别其他手语以及从其他视角观察事物做好准备。

Dash0 的开发者关系工程师 Kasper Borg Nissen 讲了 **观测性的平台工程优势：从零代码到 monitoring as code**。他的核心观点是，当前系统在观测性方面效率非常低。「我们并没有*指标问题*，也没有*链路问题*。我们有系统问题。但很多人还是把这些当成彼此独立的实体。我们开一个浏览器标签页看日志，另一个看指标，第三个看链路。我们依赖人来在它们之间做信号关联。这很低效、容易出错，而且说实话，这不是现代观测性该有的样子。」

他以一个行动号召收尾，主张把平台工程原则应用到观测性上：「应用平台工程原则，可以把观测性从一个事后补丁，转变为无缝、可扩展、对开发者友好的体验。」

想看更多第一天的内容，[看这个视频](https://www.linkedin.com/posts/cloud-native-computing-foundation_kubecon-activity-7313294603816689664-VZJR?utm_source=share&utm_medium=member_android&rcm=ACoAAAZ5jugBqGBtxyEC7vpreMCIH8DipnVChMs)。

---

## 总结

- **三场观测性演讲其实在讲同一个断层**。Honeycomb 说的是「LLM 让系统行为不可预测，所以要靠观测性 + eval 捕获现场」，eBay 说的是「数据量已超出人力处理极限，所以用 LLM 做总结」，Dash0 说的是「信号分家、靠人关联，架构上就是错的」。三种表述，指向的都是「从原始信号到可理解结论」这一层缺位。
- **eBay 的数字标出了规模上限**：4600 个微服务、15PB/天。在这个量级上，任何依赖人工翻看日志的排障方式都不成立，这不是效率问题而是可行性问题。
- **「LLM 当作积木」这个措辞值得注意**。Vijay 强调的是从简单、可自动化的流程起步，并且明确承认有些事情仍旧更适合写代码——这是对「用 LLM 替换一切」叙事的克制修正。
- **Dash0 的批评里有一句可操作的判断**：「monitoring as code」的真正含义不是把告警配置写进 Git，而是把「关联」这件事从人的习惯变成平台的默认行为。
- **十周年的两条注脚**：Golden Kubestronauts 与非洲培训计划说明 CNCF 的重心正在从「项目托管」扩到「人才供给」；NeoNephos 则反映欧洲对数据主权的诉求已经落到云边连续体这类具体架构上。
- **Rust in Linux 的统计数字（4992 名开发者 / 355+ 雇主）比技术细节更值得记**：它解释了为什么内核里引入一门新语言是治理问题而非纯技术问题。
