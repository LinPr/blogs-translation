# Karmada 安全审计结果公布

> 原文标题：Announcing the results of the Karmada security audit
> 原文链接：https://www.cncf.io/blog/2025/01/16/announcing-the-results-of-the-karmada-security-audit/
> 发布日期：2025-01-16

---

## 核心要点

- OSTIF 联合安全公司 Shielder 在 CNCF 资助下完成对 Karmada 的安全审计，共发现 **6 个**有安全影响的问题：**1 个高危、1 个中危、2 个低危、2 个信息级**。
- 审计范围**不是**通用的 Kubernetes 安全基线，而是 Karmada 的**自定义实现与第三方依赖**——因为 Karmada 由多个组件、CLI 工具和 add-on 组合而成，且随部署方式不同而不同。
- 由于攻击面随部署形态变化，团队先做了**限定范围的威胁建模（scoped threat modelling）**，再用人工审查、工具扫描与动态分析三种手段交叉验证。
- 6 个问题已由维护者与 Shielder 并行修复，并发布了相应的安全公告，告知用户影响范围与解决方式。
- 审计除问题清单外还产出两类交付物：**后续工作建议**，以及**整体安全性的长期改进提案**。
- 审计报告由 OSTIF（Open Source Technology Improvement Fund）发布，Karmada 正处在 CNCF 的毕业（graduated）推进路径上。

## 导读

这是一篇审计结果公告，而不是技术方案文章：它回答的是「Karmada 现在到底安不安全、查出了什么、修没修完」。可读的价值在于两点——一是它给出的 6 个发现及其分级，能让使用 Karmada 做多集群编排的团队判断自己该关注哪一类风险；二是它解释了为什么云原生项目的审计不能套用一份通用基线，而必须先按项目自身的组件组合做威胁建模。公告同时列出了参与方与致谢名单，便于需要追溯审计来源的人查证。

---

[OSTIF](https://ostif.org/) 很荣幸分享我们对 [Karmada](https://karmada.io/) 的安全审计结果。Karmada 是一个开源的 Kubernetes 编排系统，用于跨不同云与不同集群无缝运行云原生应用。在 [Shielder](https://www.shielder.com/) 与[云原生计算基金会（CNCF）](https://www.cncf.io/)的帮助下，该项目为用户提供了更好的开放、多云、多集群 Kubernetes 管理能力。

## 审计过程

Karmada 属于 Kubernetes 生态，因此会复用 Kubernetes 的库与实现；但本次工作的重点不在这些复用部分，而在 **Karmada 自身定制实现及其第三方依赖的整体安全健康状况**。

Karmada 的功能依赖多个组件、CLI 工具和 add-on 来扩展标准 Kubernetes 能力，而这些组合会随部署方式不同而变化。这让 Karmada 的攻击场景变得复杂，因此有必要先做**限定范围的威胁建模**，以便评估潜在攻击面。基于这份定制威胁模型，并结合人工审查、工具扫描与动态分析三种手段，Shielder 识别出了六个对本项目有安全影响的发现。

> 💡 **译注**：这里强调「scoped threat modelling」而不是直接跑一份通用基线（如 CIS Kubernetes Benchmark），原因是审计对象决定了方法论。Karmada 复用 Kubernetes 的库，那些库的安全性由上游负责；真正属于 Karmada 的风险集中在它自己写的控制面（如 karmada-controller-manager、karmada-scheduler、karmada-agent）、CLI 与 add-on 上。而「哪些组件被部署」取决于使用者怎么装——例如 pull 模式与 push 模式的集群接入方式就完全不同。所以必须先按部署形态画清信任边界与数据流，才知道该往哪里使劲，否则扫描结果里会塞满上游 Kubernetes 的已知项，把真正属于本项目的漏洞淹没掉。

## 审计结果

- 6 个发现
  - 1 个高危、1 个中危、2 个低危、2 个信息级（Informational）
- 面向后续工作的建议
- 针对整体安全性的长期改进提案

Karmada 维护者团队反应迅速，与 Shielder 并行推进所报告问题的确认与修复。他们代表项目所做的工作细致周密，既顾及用户，也顾及相关的第三方依赖与项目。他们发布了必要的安全公告，并就本次审计的影响与解决方式提醒了用户。OSTIF 祝他们在 CNCF 的毕业之路上一切顺利。

**感谢**让本次合作得以实现的个人与团队：

- Karmada 维护者与社区：尤其是 Hongcai Ren、Kevin Wang 和 Zhuang Zhang
- Shielder：Abdel Adim "Smaury" Oisfi、Pietro Tirenna、Davide Silvetti
- 云原生计算基金会（CNCF）

世界各地的人都在依赖开源软件。如果你有兴趣为这项关键工作提供资金支持，请联系 amir@ostif.org。

---

## 总结

- **6 个发现这个数字本身不说明严重程度，分级才说明。** 1 个高危 + 1 个中危意味着确有需要立即处置的路径，而 2 个信息级通常不构成可利用漏洞，更接近加固建议。评估自己集群风险时，应按分级而不是按总数排序。
- **审计范围是可复用的判断依据。** 这次查的是 Karmada 自定义实现与第三方依赖，不含上游 Kubernetes 本身。如果你的环境同时用了自研 add-on 或改过的 Karmada 分支，那么这些代码不在本次审计覆盖范围内。
- **「限定范围威胁建模」是这类多组件项目审计的前置条件。** 部署形态不同 → 组件组合不同 → 攻击面不同。这也解释了为什么公告里没有一份「照着做就安全」的检查单：配置基线必须由使用者按自己的部署拓扑推导。
- **修复闭环比问题清单更重要。** 公告明确说明问题已修复、公告已发布、用户已被提醒——这三点齐全，才构成一次完整的安全响应，否则就只是把漏洞公开了。
- 一句话：这是一次范围清晰、闭环完整的多集群编排项目审计，读它是为了知道自己该看哪一级风险、以及自己的部署是否落在审计覆盖的边界内。
