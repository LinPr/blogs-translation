# Kubernetes 在演进，CKA 考试也是！

> 原文标题：Kubernetes is evolving, the CKA exam too!
> 原文链接：https://www.cncf.io/blog/2024/09/05/kubernetes-is-evolving-the-cka-exam-too/
> 发布日期：2024-09-05

---

## 核心要点

- CKA 考试将于 2024 年 11 月 25 日之后更新考纲，具体日期尚未确认，但不会早于这一天。
- 域名（domain）不变——Storage、Troubleshooting 等仍是既有那几块——改动发生在 competencies（能力项）层面。
- 删除「Provision underlying infrastructure to deploy a Kubernetes cluster」：现实里大家用的多是托管平台，从零搭底层基础设施已不是 Kubernetes 管理员的日常。
- 新增 Gateway API 相关能力：「Use the Gateway API to manage Ingress traffic」，呼应 Ingress 生态的迁移。
- 对比三年前：Dockershim 还在，Gateway API 连 Beta 都没到，毕业项目只有 16 个（现在是 27 个）。
- CKS 的更新已在计划中，CKA 之后跟进；官方建议近期要考的人据此调整计划。

## 导读

这是一则短公告：CNCF 与 Linux Foundation Education 宣布 CKA 认证考试将在 2024 年 11 月 25 日之后调整考纲。改动只发生在能力项（competencies）而非考试域名，最值得注意的两处是删除「搭建集群底层基础设施」、新增「用 Gateway API 管理 Ingress 流量」。文章用三年前的对比说明为什么要改：生态变了，管理员每天真正要做的事也变了。如果你正准备考 CKA，这篇文章的价值是给你一个时间窗口的提醒。

---

### *CKA 考试将在 2024 年 11 月 25 日之后迎来更新*

Kubernetes 以及整个云原生生态都在快速演进。CNCF 每年发布的 [velocity 报告](https://www.cncf.io/blog/2023/10/27/october-2023-where-we-are-with-velocity-of-cncf-lf-and-top-30-open-source-projects/) 很好地展示了这些变化。

还没被说服？只要回看三年前：Kubernetes 还跑在 Dockershim 之上，Gateway API 连 Beta 都还没到，而 CNCF 毕业项目只有 16 个（现在是 27 个）。

为了跟上这样的演进，平台工程师和管理员在定期更新他们的 Kubernetes 平台与应用；而在 CNCF 和 Linux Foundation Education，我们也会持续更新考试。[CKS 的更新已经在计划中](https://training.linuxfoundation.org/cks-program-changes)，接下来就是[我们钟爱的 CKA 考试的更新](https://training.linuxfoundation.org/certified-kubernetes-administrator-cka-program-changes/)——但不会早于 11 月 25 日！

正如 [Linux Foundation Education 的公告](https://training.linuxfoundation.org/certified-kubernetes-administrator-cka-program-changes/)所说，「CKA 的域名（即 Storage、Troubleshooting 等）保持不变」，但「能力项有变化」。

以下是两个变化示例：

- 删除「Provision underlying infrastructure to deploy a Kubernetes cluster」（为部署 Kubernetes 集群准备底层基础设施）这一能力项，因为自几年前上一次更新以来，Kubernetes 的使用现实已经变成跑在托管平台上。
- 引入与 Gateway API 相关的能力项：「Use the Gateway API to manage Ingress traffic」（用 Gateway API 管理 Ingress 流量）。

公告中列出了如果你想顺利通过 Certified Kubernetes Administrator 考试，需要具备的全部新增能力项。

> 💡 **译注**：为什么删掉的是「搭集群」、加进来的是「Gateway API」？这两处改动指向同一个判断：CKA 要考的是管理员真实的工作面。多数组织的集群来自 EKS/GKE/AKS 这类托管服务，把 kubeadm 从零搭控制平面已经是一项偶发技能，而 Ingress 从 `Ingress` 资源迁到 Gateway API 是正在发生的日常迁移——考题跟着真实工作面走，证书才有区分度。

请注意，CKA 考试落实这些变更的确切日期尚未确认，但我们知道它不会早于 11 月 25 日。我们希望尽早把这处变化说出来，以便你如果打算近期考试，可以调整自己的计划。

我们相信你会感到它依然与 Kubernetes 管理员所需的知识保持一致。也请相信我们会持续调整认证，以反映生态的不断演进！欢迎你把意见发到培训与认证专用邮箱：[training@cncf.io](mailto:training@cncf.io)！

---

## 总结

- **时间点**：2024-11-25 之后生效，具体日期待定；在此之前按现行考纲准备即可，不必提前焦虑。
- **改动粒度**：只动 competencies，不动 domain，所以考试整体结构（Storage、Troubleshooting 等板块）不会重排。
- **两个信号**：删掉「从零搭建集群」承认了托管 Kubernetes 的主流地位；加入 Gateway API 承认了 Ingress 的迁移方向。
- **备考动作**：如果计划在 11 月底之后考试，把 Gateway API 的 Gateway/HTTPRoute 基本用法补上；kubeadm 那套底层搭建的复习权重可以降低。
- 一句话概括：考纲的变化本身就是一份生态现状报告——迁移到托管平台、迁移到 Gateway API。
