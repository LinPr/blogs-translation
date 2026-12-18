# 用 Grafana、Grafana k6 与 Prometheus 降低 MTTR：走进 DHL 的可观测性技术栈

> 原文标题：Reduce MTTR with Grafana, Grafana k6, and Prometheus: Inside DHL’s observability stack
> 原文链接：https://grafana.com/blog/reduce-mttr-with-grafana-grafana-k6-and-prometheus-inside-dhls-observability-stack/
> 发布日期：2023-08-17

---


## 核心要点

- 每年有超过 2.96 亿个包裹通过 DHL 及其优质服务 Time Definite International 运往世界各地
- 截至 2023 年，团队已把 Grafana 的实施扩展到 80 条告警、40 个仪表盘与 60 名活跃用户
- 2021 年，团队准备把 Grafana 仪表盘与 Grafana Alerting推进到更健壮的实现
- 用 Grafana k6 做性能测试，让 DHL Express Switzerland 从本地服务器迁往公有云这件事不再靠猜
- 2020 年初，团队意识到需要一个更现代、更可扩展的 SRE 方案

## 导读

每年有超过 2.96 亿个包裹通过 [DHL](https://www.dhl.com/us-en/home.html?locale=true) 及其优质服务 Time Definite International 运往世界各地。在国际物流与航运公司 DHL 的本地单位 DHL Express Switzerland，IT 团队为每一个途经瑞士的包裹提供清关进度跟踪、分析、移动与光学字符识别（OCR）扫描、以及仓储管理等解决方案。（全文分 4 个小节展开。）

---

这是一套复杂的运营体系，需要多层次的业务与 IT 框架，每一分钟、每一票货都算数。翻译一下就是：留给停机、误报、错误与失败请求的空间非常小。

在近期的 GrafanaCON 2023 演讲[《Transforming IT and business flows at DHL Express with Grafana, k6, and Prometheus》](https://grafana.com/about/events/grafanacon/2023/session/grafana-k6-prometheus-at-dhl-express/?pg=reduce-mttr-with-grafana-grafana-k6-and-prometheus-inside-dhls-observability-stack&plcmt=in-text)（现已提供点播）中，IT 负责人 Djamel Djedid 与首席架构师 Michael Lerch 分享了他们以 Grafana 为核心、分阶段实施可观测性方案的做法，如何帮助 DHL Express Switzerland 更快地解决问题、节省人力，并把可观测性扩展到传统 IT 监控之外。

## 第一阶段：用 Prometheus + Grafana 做 POC

2020 年初，团队意识到需要一个更现代、更可扩展的 SRE 方案。他们原有的监控系统是孤岛式的，这意味着问题出现时，各团队往往只能被动反应。

他们用 [Grafana](https://grafana.com/grafana/?pg=reduce-mttr-with-grafana-grafana-k6-and-prometheus-inside-dhls-observability-stack&plcmt=in-text) 与 [Prometheus](https://prometheus.io/) 做了一个概念验证，最终决定把关键的旧有 watcher 迁移到 Prometheus。在 [Grafana 培训](https://grafana.com/workshops/?pg=reduce-mttr-with-grafana-grafana-k6-and-prometheus-inside-dhls-observability-stack&plcmt=in-text)与自学的支持下，团队大规模落地了这套新栈，时机恰好赶上业务的繁忙期——而且非常成功。

他们开发了[多种 Grafana 仪表盘](https://grafana.com/grafana/dashboards/?pg=reduce-mttr-with-grafana-grafana-k6-and-prometheus-inside-dhls-observability-stack&plcmt=in-text)，如下面这个监控全球清关数据的仪表盘。这些仪表盘让团队能快速看清并共享瓶颈发生在哪里，并确定该如何解决。

## 第二阶段：用 Grafana Alerting 全速前进

2021 年，团队准备把 Grafana 仪表盘与 [Grafana Alerting](https://grafana.com/products/cloud/alerting/?pg=reduce-mttr-with-grafana-grafana-k6-and-prometheus-inside-dhls-observability-stack&plcmt=in-text)推进到更健壮的实现。他们构建了更多仪表盘，并把告警与 Microsoft Teams 及内部 Wiki 做了集成。

"我们的告警包含应用名称、问题描述、指向 Grafana 仪表盘的链接，以及一个指向 Microsoft Teams 中含处置说明的 wiki 的链接，"Lerch 说。结果如何？无论谁值班，都能快速响应出现的问题，并比以往任何时候都更快地解决它们。

当时团队还做了一个重大转变。"我们决定把 SRE 与可观测性作为每个新应用的默认属性，"Djedid 说。从那时起，每个新应用都必须自带 Grafana 仪表盘与监控。这一做法在 DHL Express 随后的业务激增期间带来了巨大改善。大多数问题被主动发现并解决，推动了更高的客户满意度。

## 第三阶段：用 Grafana k6 做负载测试，让上云平稳顺滑

实施 Grafana 之后，团队在 2022 年启动了一个基础设施现代化项目，把部分服务器从本地数据中心迁往公有云。"我们需要监控性能，并确保迁移没有对终端用户的体验造成负面影响，"Djedid 说。"我们想要一个工具，能测量用户到本地服务器、以及用户到云服务器之间的延迟。"于是 [Grafana k6](https://k6.io/) 登场了。

用 Grafana k6 做性能测试，让 DHL Express Switzerland 从本地服务器迁往公有云这件事不再靠猜。

团队编写 k6 脚本测量关键业务应用的主要趋势，从而在本地环境与云环境中分别测试不同用户场景下的性能。负载测试显示，在较大用户量下云服务器要稳定得多。"[Grafana k6](https://k6.io/) 确实帮我们建立了信心，相信正在实施的方案是可靠且可扩展的，"Lerch 说。

## 第四阶段：引入 Grafana Loki、Grafana OnCall 及更多

截至 2023 年，团队已把 Grafana 的实施扩展到 80 条告警、40 个仪表盘与 60 名活跃用户。他们还计划引入 [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=reduce-mttr-with-grafana-grafana-k6-and-prometheus-inside-dhls-observability-stack&plcmt=in-text) 做事故管理，并正在探索用 [Grafana Loki](https://grafana.com/oss/loki/?pg=reduce-mttr-with-grafana-grafana-k6-and-prometheus-inside-dhls-observability-stack&plcmt=in-text) 处理日志。

"这套可观测性技术栈带来了太多好处，"Djedid 说。但他最喜欢的部分，是每天早上坐到桌前就能获得对所有 DHL Express 系统的清晰、全面的视图。

"我很喜欢每天早上到来，看着 Grafana 仪表盘显示一切正常，"他说。"你不用翻邮件，也不用祈祷没人来敲门或 ping 你——你已经知道了。"

> 💡 **译注**：这篇文章的主角表面是工具，实质是 **MTTR（Mean Time To Repair，平均修复时间）的拆解**。DHL 的四个阶段恰好对应 MTTR 的四个可独立优化的区间：
>
> ```
>   事件发生
>      │
>      │  ① 检测（Detection）
>      │     └─ 阶段一：仪表盘让"哪里出问题"一眼可见
>      ▼
>   有人知道出事了
>      │
>      │  ② 分派与上下文获取（Triage）
>      │     └─ 阶段二：告警里直接带应用名、描述、仪表盘链接、处置 wiki
>      ▼
>   值班的人开始动手
>      │
>      │  ③ 定位与修复（Diagnose & Fix）
>      │     └─ 阶段四：Loki 日志、OnCall 值班编排
>      ▼
>   恢复
>
>   （阶段三 k6 不属于 MTTR 链路，它优化的是"变更引入故障的概率"
>     ——把问题挡在发生之前，也就是降低 MTTR 的分子事件数）
> ```
>
> 其中第二阶段的做法最值得借鉴：那种告警不是「CPU > 90%」，而是**把定位所需的信息直接塞进告警本身**——应用名、问题描述、仪表盘深链、处置手册链接。这消除的是值班人员「先找到是谁的系统，再翻文档，再打开仪表盘」这一串上下文切换。很多团队的 MTTR 长，不是因为修得慢，而是因为从「收到告警」到「知道该看什么」之间空转太久。
>
> 另一个值得记住的决策是「**SRE 与可观测性作为每个新应用的默认属性**」。这是一条组织级约束，而不是某个工具的配置：它把「要不要做监控」这个每次都要争论的问题，变成了「不做就发布不了」的前置条件。文中提到这一转变在随后的业务激增期生效——这正是它的价值所在：**监控的价值不在平时，而在负载翻倍的那一刻**。等到业务量涨上来再补监控，你补的是事故复盘，不是预防。
>
> 第三阶段用 k6 做上云前的对比测试，也体现了一个常被忽略的用途：k6 在这里不是为了「压出极限」，而是为了**在两个环境之间做同条件对比**。同一份脚本跑本地与云端，得到的是可比的延迟基线，这才让「云上更稳」这句话有数据支撑，而不是迁移后的主观感受。

*想看更多来自 DHL Express 团队的仪表盘、进一步了解他们的上云负载测试，* *[请观看完整的 GrafanaCON 演讲](https://grafana.com/about/events/grafanacon/2023/session/grafana-k6-prometheus-at-dhl-express/?pg=reduce-mttr-with-grafana-grafana-k6-and-prometheus-inside-dhls-observability-stack&plcmt=in-text)**。* *[GrafanaCON 2023 的所有场次现已提供点播](https://grafana.com/about/events/grafanacon/2023/?pg=reduce-mttr-with-grafana-grafana-k6-and-prometheus-inside-dhls-observability-stack&plcmt=in-text)**。*

---

## 总结

**关键结论**

- 每年有超过 2.96 亿个包裹通过 DHL 及其优质服务 Time Definite International 运往世界各地
- 截至 2023 年，团队已把 Grafana 的实施扩展到 80 条告警、40 个仪表盘与 60 名活跃用户
- 2021 年，团队准备把 Grafana 仪表盘与 Grafana Alerting推进到更健壮的实现

**行文脉络**

- 第一阶段：用 Prometheus + Grafana 做 POC
- 第二阶段：用 Grafana Alerting 全速前进
- 第三阶段：用 Grafana k6 做负载测试，让上云平稳顺滑
- 第四阶段：引入 Grafana Loki、Grafana OnCall 及更多

*（本段由正文结构与核心要点自动整理。）*
