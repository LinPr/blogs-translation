# Kubernetes 漏洞赏金计划正式启动

> 原文标题：Introducing the Kubernetes bug bounty program
> 原文链接：https://www.cncf.io/blog/2020/01/14/introducing-the-kubernetes-bug-bounty-program/
> 发布日期：2020-01-14

---

## 核心要点

- CNCF 出资设立 Kubernetes 漏洞赏金计划，由 Kubernetes Product Security Committee 与 HackerOne 共同运营，覆盖 Kubernetes 代码库以及构建、发布流程。
- 奖励对象是发现安全漏洞的安全研究员，不再是过去「私下报告、社区感谢」的模式，而是有正式的资金激励。
- 该计划并非临时起意：2018 年初社区就开始讨论，2019 年 8 月 CNCF 成立 Security Audit Working Group 并完成 Kubernetes 首次安全审计，之后经过数月封闭测试才对外开放。
- HackerOne 在社区主导的 RFP 中胜出，其团队为完成引导流程全员通过了 CKA（Certified Kubernetes Administrator）考试。
- 计划的完整范围与参与方式发布在 kubernetes.io 博客，赏金计划入口为 hackerone.com/kubernetes。

## 导读

这是一篇不足三百词的公告，回答的问题是「Kubernetes 的安全问题以后该往哪报、有没有报酬」。结论很直接：CNCF 出钱、Kubernetes Product Security Committee 出流程、HackerOne 出平台，把漏洞报告从社区善意变成了一个有合同、有范围界定、有奖励的正式项目。读完你会知道这个计划为什么在 2020 年初才落地——它前面站着一次完整的安全审计和数月的封闭测试——以及想参与的话该去哪个入口。

---

我们很高兴地宣布，云原生计算基金会（CNCF）正在资助一项新的 [Kubernetes 漏洞赏金计划](https://hackerone.com/kubernetes)，用于奖励在 Kubernetes 代码库以及构建与发布流程中发现安全漏洞的研究人员。该计划由 Kubernetes Product Security Committee（一个由专注安全的维护者组成、负责接收并响应 Kubernetes 安全问题报告的小组）与漏洞赏金平台供应商 [HackerOne](https://www.hackerone.com/) 共同发起。在赢得社区主导的 RFP 之后，HackerOne 的团队为完成引导流程，全员通过了 Certified Kubernetes Administrator（CKA）考试。

作为 CNCF 的毕业项目，Kubernetes 必须遵循最高级别的安全最佳实践。早在 2019 年 8 月，CNCF 就成立了[安全审计工作组](https://github.com/kubernetes/community/tree/master/wg-security-audit)，并开展了 [Kubernetes 的首次安全审计](https://www.cncf.io/blog/2019/08/06/open-sourcing-the-kubernetes-security-audit/)，帮助社区识别从一般性弱点到严重漏洞的各类问题，使社区得以修复这些漏洞并补充文档来帮助用户。

为了持续提升大家对 Kubernetes 安全模型的认知，并奖励社区中为保障 Kubernetes 安全所做的持续努力，[相关讨论在 2018 年初就已开始](https://docs.google.com/document/d/1dvlQsOGODhY3blKpjTg6UXzRdPzv5y8V55RD_Pbo7ag/edit#heading=h.7t1efwpev42p)，目标是推出一个官方的漏洞赏金计划。经过数月的非公开测试，Kubernetes 漏洞赏金计划现已面向所有安全研究员开放。

> 💡 **译注**：为什么漏洞赏金计划要由基金会出资、而不是项目自己掏钱？赏金本质上是把「发现漏洞」这件事的外部性内部化：漏洞被发现但未上报，成本由所有用户承担；给了赏金，上报的期望收益才可能超过在黑市出售或直接利用。由中立的基金会（CNCF）而不是某家厂商付费，还能保证奖励判定不被单一 vendor 的商业利益左右，这正是 Kubernetes 这类多厂商共建项目必须把赏金放在基金会层级的原因。

关于该计划的范围以及如何参与，请查看 [Kubernetes.io 博客](https://kubernetes.io/blog/2020/01/14/kubernetes-bug-bounty-announcement/)。

## 总结

- 赏金范围不止运行时代码，还包含构建与发布流程——供应链环节同样在射程内。
- 从首次安全审计（2019-08）到计划公开（2020-01），中间隔了数月封闭测试，说明赏金计划的难点在流程与分级，不在发布公告。
- 报告入口是 HackerOne 的 `kubernetes` 项目页，而不是 GitHub issue；安全问题不要走公开渠道。
