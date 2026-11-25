# Cilium 发布 2024 年度报告

> 原文标题：Cilium releases 2024 annual report
> 原文链接：https://www.cncf.io/blog/2024/12/30/cilium-releases-2024-annual-report/
> 发布日期：2024-12-30

---

## 核心要点

- 2024 年对 Cilium 是转折性的一年：组织开始用它管理**整条 Kubernetes 网络栈**，而不再只是 pod-to-pod 连通性。
- 项目定位已从单一连接方案扩展为在同一个 eBPF 底座上统一**网络、可观测性、安全**三大领域。
- 完整年度报告以 PDF 形式发布在 `cilium/cilium.io` 仓库的 `Annual-Reports/` 目录下，涵盖过去 12 个月的成果。
- 进入 2025 年时，Cilium 社区规模处于历史最强状态，贡献者与终端用户仍在跨行业增长。
- 反馈与参与渠道为 `contribute@cilium.io`。

## 导读

这是一篇简短的年度报告发布公告，本身不展开技术细节，重点只有一句：Cilium 在 2024 年完成了从「pod 网络方案」到「统一网络、可观测性、安全的一体化平台」的身份转变。真正值得读的内容在链接出去的 PDF 里。如果你关心的是项目走向而不是数字，这条公告给出的信号是——采用方的用法变了，项目边界也随之改变。

---

在[2023](https://www.cncf.io/blog/2023/12/21/ciliums-2023-annual-report/)年经历了一系列重要里程碑之后，2024 年对 Cilium 而言是具决定性的一年：各类组织如今已经在用这个项目管理它们**整条 Kubernetes 网络栈**。我们很高兴分享 [2024 年 Cilium 年度报告](https://github.com/cilium/cilium.io/blob/main/Annual-Reports/Cilium_Annual_Report_2024.pdf)，其中重点呈现了项目在过去 12 个月里取得的诸多成果。

Cilium 最初只是解决 pod-to-pod 连通性的方案，如今已成长为一个把网络、可观测性和安全这三个关键领域统一在同一个 eBPF 驱动底座之上的项目。

> 💡 **译注**：这句话里的「统一」是理解 Cilium 演进路线关键。传统 Kubernetes 网络栈里，连接性由 CNI 插件负责、可观测性靠旁路抓包或 eBPF agent、安全策略另有一套（NetworkPolicy、服务网格 mTLS）。三者各自有独立的数据面，意味着同一份流量被处理多遍、配置要对齐三套模型。把这三件事收进同一个 eBPF 数据面之后，策略判定、流量观测和转发共享同一份上下文，这是「管理整条网络栈」在技术上的实际含义。

随着我们迈入 2025 年，Cilium 社区从未如此强大。项目持续在各个行业新增贡献者与终端用户。我们邀请你去看一看[2024 年度报告](https://github.com/cilium/cilium.io/blob/main/Annual-Reports/Cilium_Annual_Report_2024.pdf)，一起分享这一年取得的成就。如有任何问题或反馈，欢迎随时联系 [contribute@cilium.io](mailto:contribute@cilium.io)。

---

## 总结

- **公告本身信息量很小，信号量不小。** 它确认了 Cilium 的采用方式发生了变化：从「装一个 CNI」变成「用它承载网络、可观测性、安全三条主线」。
- **eBPF 是这条演进路线的前提。** 三个领域能收进同一数据面，靠的是在内核层共享流量上下文，而不是把三套独立组件打包在一起。
- **想看具体数字要读 PDF。** 本文没有列出贡献者数、用户数、版本节奏等指标，这些都在外部报告里，引用时不要凭本文推断。
- **参与路径只有一条。** 项目把反馈口收在 `contribute@cilium.io`，社区渠道也在报告内。
