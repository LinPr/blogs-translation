# Istio 新认证发布：Istio Certified Associate（ICA）

> 原文标题：NEW Certification: Istio Certified Associate (ICA)
> 原文链接：https://www.cncf.io/blog/2023/09/21/new-certification-istio-certified-associate-ica/
> 发布日期：2023-09-21

---

## 核心要点

- Linux Foundation 推出 **Istio Certified Associate（ICA）** 认证考试，2023 年 9 月 21 日起可购买，但**预约考试要等到 2023 年 11 月**才开放。
- 考题最初由 Tetrate 开发并维护，覆盖 5 个域：Traffic Management 占 40% 是绝对重点，Resiliency & Fault Injection 与 Securing Workloads 各 20%，Advanced Scenarios 13%，Installation/Upgrades/Configuration 仅 7%。
- 考试时长 2 小时，属于实操型考核，通过后获得数字证书与徽章。
- 认证推出的背景是 Istio 刚刚从 CNCF 毕业（graduated），服务网格的市场需求与人才缺口同步扩大。
- Tetrate 方面给出的数据是：Tetrate Academy 已交付 16,000+ 门课程、服务 13,000+ 人，这套课程体系是 ICA 考题的现实来源。

## 导读

这是一则认证发布公告，而非技术教程。文章交代了 ICA 的来龙去脉：Istio 从 CNCF 毕业、服务网格进入生产成熟期，随之出现的是「如何证明你会用 Istio」的问题。文中给出了考试的五域权重、时长与上线时间表，并附上 Linux Foundation 与 Tetrate 双方负责人的表态。想评估「值不值得考」的读者，可以直接看权重表——40% 压在流量管理上，说明这门考试考的是生产里最常出问题的那一层。

---

*本文转载自 [Linux Foundation 博客](https://training.linuxfoundation.org/blog/istio-certified-associate-ica/)。*

***你了解 Istio 的能力——现在把它展示出来***

在现代 IT 快速演进的格局中，保持领先至关重要。随着企业越来越多地采用微服务架构与云原生技术，能够有效管理并加固这些复杂系统的专业人士需求旺盛。Istio 正是在这一背景下登场的关键角色。

为了帮助你向现在与未来的雇主证明自己的 Istio 能力，[Linux Foundation Training and Certification](https://training.linuxfoundation.org/) 正式发布 [Istio Certified Associate（ICA）](https://training.linuxfoundation.org/certification/istio-certified-associate-ica/) 认证考试。

ICA 最初由 Tetrate 开发并维护，面向所有参与提升应用性能、可靠性与安全性的从业者；对于希望推进职业发展的 IT 专业人士与软件工程师尤其重要。

> "对任何 IT 专业人士来说，投资于证明自己掌握 Istio 都是一步战略性的棋。"——Linux Foundation Training & Certification 高级副总裁兼总经理 Clyde Seepersad 表示，"ICA 认证会让雇主把你视为一项宝贵资产，尤其是在他们希望保持领先的时候。"

> "Istio 正在推动服务网格的采用与成熟，尤其是它最近从 CNCF 毕业之后。"——CNCF CTO Chris Aniszczyk 表示，"组织不仅应该投资于服务网格技术，用它来加固、连接和监控云原生应用中的服务，还应该确保自己的团队对这项技术有扎实的理解。"

> "我们在 Tetrate 最早的工作之一，就是通过 [Tetrate Academy](https://academy.tetrate.io/) 向市场普及服务网格技术。"——Tetrate 联合创始人 Varun Talwar 表示，"Tetrate Academy 已交付 16,000 多门课程、服务 13,000 多人，如今看到 Linux Foundation 与 CNCF 接手这项认证考试并向整个社区开放，我们感到非常自豪。"

考试考察以下领域与能力：

1. Installation, Upgrades & Configuration（安装、升级与配置）：7%
2. Traffic Management（流量管理）：40%
3. Resiliency & Fault Injection（韧性与故障注入）：20%
4. Securing Workloads（工作负载安全）：20%
5. Advanced Scenarios（高级场景）：13%

考生有 2 小时完成考试任务，通过者将获得数字证书与徽章。

> 💡 **译注**：ICA 的权重分布很值得注意——Installation 只占 7%，而 Traffic Management 独占 40%。这说明考试假设你已经在用 Istio，真正要考的是「流量怎么切、怎么回滚、怎么注入故障、怎么配 mTLS 和授权策略」这类日常操作，而不是装一遍就完事。也正因如此，纯靠背文档很难通过，必须在集群里实际动过 VirtualService、DestinationRule、AuthorizationPolicy 这些对象。至于为什么认证要等到 Istio 从 CNCF 毕业之后才推出，逻辑是：只有项目跨过「生产可用」的门槛，厂商才有动力围绕它建标准化的能力评价体系。

ICA（Istio Certified Associate）认证考试自 2023 年 9 月 21 日起即可购买，但预约并参加考试的功能要到 2023 年 11 月才开放。一旦可以预约，注册者会立即收到通知。

**你已经拥抱了 Istio，现在打开 IT 职业生涯的下一扇门——[报名成为 ICA 认证持有者](https://training.linuxfoundation.org/certification/istio-certified-associate-ica/)。**

## 总结

- **这是一个时间点明确的公告**：9 月 21 日可买，11 月才能考。如果你在 9 月底看到这篇文章，购买只是锁价/占位，真正的备考窗口比想象中长。
- **考试重心在流量管理**：40% 的权重意味着 VirtualService / DestinationRule / Gateway 这套路由与流量切分机制是必修，安装配置只是入场券。
- **与 CKA/CKAD 的定位差异**：CKA 考 Kubernetes 本身，ICA 考的是跑在 Kubernetes 之上那一层服务网格的控制面能力，两者不重叠但互补；Istio 的 CRD 数量多、语义细，光靠 K8s 经验迁移不过来。
- **认证的价值取决于你的使用场景**：如果所在团队已经在生产跑 Istio，ICA 是一份可验证的能力凭证；如果只是观望服务网格，先动手把 sidecar 注入、mTLS、金丝雀发布跑通，比先买考试更有意义。
- **备考资源不用另找**：官方点名 Tetrate Academy 是考题的来源，其免费课程基本覆盖了五个域的内容范围。

一句话概括：Istio 从 CNCF 毕业带来了 ICA 认证，考题的重心（40% 流量管理）恰好也是它在生产里最容易出事的地方。
