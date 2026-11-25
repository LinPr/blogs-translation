# 免费的 Katacoda Kubernetes 教程将停止服务

> 原文标题：Free Katacoda Kubernetes Tutorials Are Shutting Down
> 原文链接：https://kubernetes.io/blog/2023/02/14/kubernetes-katacoda-tutorials-stop-from-2023-03-31/
> 发布日期：2023-02-14
> 原文作者：Natali Vlatko (SIG Docs Co-Chair for Kubernetes)

---

## 核心要点

- Katacoda 背后的 O'Reilly 已于 2022 年 6 月关闭该平台的公开访问；Kubernetes 站点上残留的教程入口撑到 **2023 年 3 月 31 日**后彻底失效。
- 受影响的规模是 **25 个教程页面**，加上它们的各语言本地化版本，以及 Katacoda Scenario 仓库 `kubernetes-bootcamp-scenarios`。
- 项目当前动作是「移除链接」，而不是「立刻换新平台」：替换方案需要 SIG Contributor Experience、SIG Docs 与 Kubernetes Steering Committee 共同背书。
- 官方建议外部文档作者立即更新所有指向 Katacoda 的链接，替代资源指向 <https://k8s.io/docs/tutorials/>。
- 相关讨论集中在 issue [#33936](https://github.com/kubernetes/website/issues/33936) 与 [GitHub discussion](https://github.com/kubernetes/website/discussions/38878)，招募志愿者做平台调研。

## 导读

这是一则纯公告，但它暴露了一个常被忽略的依赖：文档站上的「交互式教程」并不是文档本身，而是**第三方托管的沙箱服务**。Katacoda 曾经是 Kubernetes 新人上手的第一站——点一下就有一个装好 `kubectl` 的终端。O'Reilly 关停平台后，Kubernetes 站点上的这些入口还在，如今也到了终点。这篇文章值得关注的地方不在于「又一个服务下线」，而在于开源项目如何处置这类外部依赖：先止血（移除死链），再找替代，且替代方案必须经过治理流程批准，而不是随手换个链接。

---

[Katacoda](https://katacoda.com/kubernetes) 是 O'Reilly 旗下广受欢迎的学习平台，一直帮助人们学习 Java、Docker、Kubernetes、Python、Go、C++ 等内容，它已于 [2022 年 6 月关停公开访问](https://www.oreilly.com/online-learning/leveraging-katacoda-technology.html)。不过，在那次变更之后，从 Kubernetes 网站链接出去、面向项目用户与贡献者的 Kubernetes 专属教程仍然可用。遗憾的是，这种情况不会继续下去：用于学习 Kubernetes 的 Katacoda 教程将在 2023 年 3 月 31 日之后停止工作。

Kubernetes 项目感谢 O'Reilly Media 多年来通过 Katacoda 学习平台对社区的支持。你可以在 O'Reilly 自己的网站上了解更多关于[关闭 katacoda.com 的决定](https://www.oreilly.com/online-learning/leveraging-katacoda-technology.html)。随着这次变更，我们将把精力集中在移除指向其各类教程的链接上。我们有一个跟踪此事的总体 issue：[#33936](https://github.com/kubernetes/website/issues/33936)，以及 [GitHub discussion](https://github.com/kubernetes/website/discussions/38878)。我们也有兴趣调研还有哪些学习平台可能对 Kubernetes 社区有益，用链接到某个用户体验相近的平台或服务来替代 Katacoda。不过，这项调研需要时间，因此我们正在积极寻找志愿者来协助这项工作。如果找到了替代方案，它需要得到 Kubernetes 领导层的支持，具体来说，是 SIG Contributor Experience、SIG Docs 和 Kubernetes Steering Committee。

Katacoda 关停影响 25 个教程页面及其本地化版本，也影响 Katacoda Scenario 仓库：[github.com/katacoda-scenarios/kubernetes-bootcamp-scenarios](https://github.com/katacoda-scenarios/kubernetes-bootcamp-scenarios)。我们建议你手上任何指向 Katacoda 学习平台的链接、指南或文档都立即更新，以反映这次变更。虽然我们尚未找到替代的学习方案，但 Kubernetes 网站包含大量有帮助的文档，可以支持你持续学习和成长。你可以在 <https://k8s.io/docs/tutorials/> 找到我们所有可用的 Kubernetes 文档教程。

> 💡 **译注**：为什么「换一个学习平台」这么慢？因为 Katacoda 这类服务不是普通外链，而是要在页面里嵌入一个可交互的沙箱终端，这意味着涉及第三方资源的加载、用户数据（哪怕只有会话）的流向、以及站点可用性的连带责任。对 Kubernetes 这样的项目，引入这类依赖要过安全与治理评审，所以官方选择「先移除，再调研」，宁可短期内只留纯文档，也不仓促挂上一个未经评审的替代品。这也解释了为什么公告里反复强调「需要 SIG ContribEx、SIG Docs 与 Steering Committee 支持」。

如果你对 Katacoda 关停、或随后从 Kubernetes 教程页面移除链接有任何疑问，欢迎在[跟踪此事的总体 issue](https://github.com/kubernetes/website/issues/33936) 下留言，或访问 Kubernetes Slack 上的 `#sig-docs` 频道。

---

## 总结

- **死的是入口，不是文档**：Kubernetes 的正式文档与 <https://k8s.io/docs/tutorials/> 上的教程不受影响，受影响的是「在浏览器里直接起一个沙箱环境」这种交互式体验。
- **影响面比页面上看到的大**：25 个英文教程页只是起点，各语言本地化版本与 Scenario 仓库同样失效，做镜像站或翻译引用的项目需要一并排查。
- **第三方教学平台的长期风险**：把上手体验托管在商业平台上，平台一关停，项目侧只能被动移除；这是所有依赖外部沙箱的文档项目共有的结构性风险。
- **替代方案的门槛在治理不在技术**：官方明确要求替代平台经 SIG ContribEx、SIG Docs 与 Steering Committee 背书，说明这类决策走的是项目治理流程。
- **对读者最实际的一条**：任何保存了 Katacoda 教程链接的书签、笔记、内部 onboarding 文档，都需要在 2023 年 3 月 31 日之前改指向官方文档。

