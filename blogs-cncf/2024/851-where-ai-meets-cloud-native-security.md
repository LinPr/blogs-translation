# 当 AI 遇上云原生安全

> 原文标题：Where AI meets cloud native security
> 原文链接：https://www.cncf.io/blog/2024/06/18/where-ai-meets-cloud-native-security/
> 发布日期：2024-06-18

---

## 核心要点

- CloudNativeSecurityCon North America 2024 于 **2024 年 6 月 26–27 日**在西雅图举办，前一天（**6 月 25 日**）是同期联合举办的 Secure AI Summit。
- Secure AI Summit 设三条主题线：**AI 驱动的安全方案**、**集成与挑战**、**ML 与异常检测**，另有 Solutions Showcase、闪电演讲与开场/闭幕致辞。
- 主会设「Leveraging and preparing for AI in cloud security」专题，共 4 场演讲，覆盖 AI 身份、AI/ML 数据栈的暗影漏洞、以攻击为代码的威胁建模、以及用策略即代码落地 AI RMF。
- 至少两场演讲把工具落到可运行的开源实现上：一场用 **eBPF** + 开源工具演示运行时数据，一场用 **SecOps-Chaos** 框架把 TTP 编码成安全实验。
- IBM/Red Hat 等厂商的议题把 Linux Foundation 的 **Principles for Trusted AI** 与 **NIST AI RMF** 做映射，目标是产出可复用的控制项设计框架。

## 导读

这是一篇会议导览：如果你在琢磨「云原生安全」和「AI」到底在哪里交汇，作者给出的答案是看西雅图这三天的议程。文章先拆第一天 Secure AI Summit 的三条主题线和具体演讲，再展开主会里「为云安全用好 AI、并为 AI 做准备」这个专题的四场 talk，逐场说明讲者会讲什么、会演示什么。读完之后你能判断哪几场值得排进日程，也能看出 2024 年这一波议题的重心：不是讲 AI 有多强，而是讲 AI 供应链、AI 身份、AI 数据栈这些新攻击面怎么防。

---

在云原生安全与人工智能这件事上不知道从哪里入手？看看西雅图的 [CloudNativeSecurityCon North America 2024](https://events.linuxfoundation.org/cloudnativesecuritycon-north-america/register/) 就够了：它先以 **6 月 25 日**同期联合举办的 [Secure AI Summit](https://secureaisummit2024.sched.com) 开场，随后在 **6 月 26 日和 27 日**正式揭幕，带来更多关于人工智能的专家指导。下面快速看一下这三天都有什么。

## Secure AI Summit

在这场沉浸式的同期活动里，你大概会用一整天泡在三条引人思考的主题线上：AI 驱动的安全方案、集成与挑战、以及 ML 与异常检测。这一天还包括参观 Solutions Showcase 的时间，以及开场与闭幕致辞、闪电演讲，以及下列演讲：

- [AI 供应链的隐形渗透](https://secureaisummit2024.sched.com/event/1dBWC/invisible-infiltration-of-ai-supply-chains-protective-measures-from-adversarial-actors-torin-van-den-bulk-controlplane)（Invisible infiltration of AI supply chains）
- [升级云威胁狩猎](https://secureaisummit2024.sched.com/event/1dBWF/elevate-cloud-threat-hunting-with-ai-kenneth-peeples-maya-costantini-red-hat)（Elevate cloud threat hunting）
- [未来的开源 LLM Kill chain](https://secureaisummit2024.sched.com/event/1dBWL/future-open-source-llm-kill-chains-vicente-herrera-control-plane)（Future open source LLM Kill chain）
- [用 AI 走向零信任](https://secureaisummit2024.sched.com/event/1dBWO/toward-zero-trust-with-ai-boris-kurktchiev-nirmata-ronald-petty-rx-m)（Toward Zero Trust with AI）
- [面向安全的混沌工程——驯服 AI 安全威胁的套索](https://secureaisummit2024.sched.com/event/1dBWQ/security-focused-chaos-engineering-the-lasso-for-ai-security-threats-priyanka-tembey-glenn-mcdonald-operant-ai)（Security-focused Chaos engineering）
- [Secure by design：在云原生环境采纳 LLM 的策略](https://secureaisummit2024.sched.com/event/1dBWR/secure-by-design-strategies-for-llm-adoption-in-cloud-native-environments-patryk-bak-marcin-wojtas-bluesoft)（Secure by design: strategies for LLM adoption in cloud native environments）
- [用 LLM 改善组织内的数据防泄漏](https://secureaisummit2024.sched.com/event/1dBWZ/using-large-language-models-to-improve-data-loss-prevention-in-organizations-asaf-fried-cato-networks)（Using LLMs to improve data loss prevention in organizations）
- [ShellTorch：\*4Shell 类执行的下一次演进](https://secureaisummit2024.sched.com/event/1dBWa/shelltorch-the-next-evolution-in-4shell-executions-gal-elbaz-avi-lumelsky-oligo-security)（ShellTorch the next evolution in \*4Shell Executions）

## 用好 AI、并为云安全中的 AI 做好准备

在 CloudNativeSecurityCon North America 2024 期间，「Leveraging and preparing for AI in cloud security」这条主题线将带来若干场富有启发的演讲。

### 美丽新世界：迎接 AI 身份带来的挑战

Permit.io 工程总监 Gabriel L. Manor 将剖析「可编程的 AI 身份」与真实人类身份之间的差异，随后演示一套完全基于开源软件构建、面向 AI 身份时代的可用鉴权系统。

> 💡 **译注**：这里说的「AI 身份」（AI identity）不是指给模型发账号，而是指 agent、自动化工作负载这类非人类主体在鉴权系统里怎么被识别、授权与审计。人可以用 MFA、密码、会话来证明「我是我」，agent 只有凭据，一旦凭据被复制或被提示注入劫持，传统以人为中心的授权模型就失效了——所以这类议题的重点通常落在短生命周期凭据、最小权限与可追溯性上。

### AI/ML 数据栈中的暗影漏洞——你不知道的东西确实会伤到你

Oligo Security 的威胁与数据研究员 Nitzan Mousseri 打算先梳理 AI 工程中普遍存在的安全反模式，再探讨安全卫生方面可能更好的选择。Mousseri 计划在运行时上下文中演示真实代码示例，并展示如何借助 eBPF 与开源工具达成这一点。

### 以「攻击即代码」为 AI 应用做威胁建模

Operant 联合创始人兼 CTO Priyanka Tembey 与同属 Operant 的软件工程师 Glenn McDonald 希望探讨：今天的 AI 应用做威胁建模是什么样子。与会者将学到如何用 SecOps-Chaos 自动化 AI 应用的威胁建模——这是一个开源框架，把 TTP（战术、技术与流程）编码成面向安全的实验。

### 用策略即代码的自动化落地 AI RMF

IBM / Red Hat 的杰出工程师 Anca Sailer、SunStone Secure 的 CTO Robert Ficcaglia，以及 IBM 的高级研究科学家 Vikas Agarwal——三位都是经验丰富的 AI 与合规实践者——将讨论 AI 风险评估、合规保障，以及针对部署在 Kubernetes 云原生平台上的 AI 模型与 AI 流水线开展红队演练。这个小组计划把 Linux Foundation 的 [Principles for Trusted AI](https://lfaidata.foundation/projects/trusted-ai/#:~:text=The%20(R)REPEATS%20acronym%20captures,they%20are%20of%20equal%20importance.) 映射到 [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework)，从而定义一个可复用的框架，用来设计落地这些原则与要求的控制项。

## 现在就注册 CloudNativeSecurityCon North America 2024

[获取全部详情](https://events.linuxfoundation.org/cloudnativesecuritycon-north-america/)！

进一步了解[议程与附加活动的更多内容](https://www.cncf.io/blog/2024/05/09/get-the-first-look-at-cloudnativesecuritycon-north-america-2024s-schedule-add-on-events-and-more/)

---

## 总结

- **时间地点**：6 月 25 日为 Secure AI Summit，6 月 26–27 日为主会，均在西雅图；想只关注 AI 安全可以只买前一天的同期票。
- **重心在攻击面而非能力**：八场 Summit 演讲里至少一半在讲 AI 引入的新风险——供应链渗透、LLM kill chain、数据栈暗影漏洞、模型层面的 \*4Shell 类执行。
- **落地抓手是开源工具**：eBPF、SecOps-Chaos、策略即代码是反复出现的三个关键词，说明议题已从「应该关注」进入「怎么自动化检测与控制」。
- **合规正在被工程化**：把 Principles for Trusted AI 映射到 NIST AI RMF，再转成策略即代码，是「合规可执行」这条主线的典型做法。
- 一句话：这是一次议程导览，真正值得带走的是它列出的四类问题——AI 供应链、AI 身份、AI 数据栈、AI 合规——也就是 2024 年云原生安全新增的战线。
