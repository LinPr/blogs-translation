# Java Operator SDK 加入 Operator Framework

> 原文标题：Java Operator SDK is joining Operator Framework!
> 原文链接：https://www.cncf.io/blog/2023/04/18/java-operator-sdk-is-joining-operator-framework/
> 发布日期：2023-04-18
> 原文作者：Jonathan Berkhahn，Operator Framework 指导委员会

---

## 核心要点

- [Java Operator SDK](https://javaoperatorsdk.io/)（JOSDK）正式成为 **Operator Framework 的官方子项目**。
- JOSDK 提供用 Java 编写 operator 的**高层框架**，定位对标 Golang 的 `controller-runtime`；此外还包含 Operator SDK 的 Java 插件，以及测试框架与配套工具。
- JOSDK 已包含在最新发布的 [Operator SDK](https://github.com/operator-framework/operator-sdk/releases) 中，无需额外准备即可试用。
- 加入后的预期收益是**更紧密的协作**：JOSDK 与 Operator SDK 的集成，以及即将发布的 **OLM 1.0**。

## 导读

这是一则很短的治理公告：一个用 Java 写 Kubernetes operator 的框架，从一个独立项目变成 Operator Framework 的官方子项目。信息量不大，但方向明确——Operator Framework 此前在语言层面的叙事基本围绕 Go（`controller-runtime`）展开，JOSDK 的加入意味着 Java 被纳入同一套工具链（Operator SDK 插件、测试框架、OLM 打包与分发）。对 Java 技术栈的团队，实际影响是安装路径与后续的 OLM 1.0 兼容性。

---

我们很高兴地宣布，[Java Operator SDK](https://javaoperatorsdk.io/)（JOSDK）作为官方子项目加入 Operator Framework。

## Java Operator SDK

JOSDK 包含一个用 Java 实现 operator 的高层框架，类似 Golang 的 `controller-runtime` 库。它还包含一个 Operator SDK 插件，用于基于该框架生成 Java 编写的 operator，以及测试框架与配套工具。

> 💡 **译注**：`controller-runtime` 之于 Go，就是 JOSDK 之于 Java——它把「监听资源变更 → 取到对象 → 算出期望状态 → 写回 status / 发事件」这套循环封装成框架，开发者只写 Reconcile 逻辑，不必自己处理 informer 缓存、workqueue 去重、leader election 这些细节。让两种语言有对应物，意义在于 operator 的开发范式可以跨语言复用，而不必为 Java 另造一套心智模型。

我们很高兴欢迎他们加入本项目。我们希望这能让 JOSDK 与 Operator SDK 的集成、以及我们即将发布的 OLM 1.0 获得更紧密的协作。

## 试用

无论你是想尝试新东西的资深 operator 开发者，还是只想先下水试试，JOSDK 都已经包含在最新发布的 [Operator SDK](https://github.com/operator-framework/operator-sdk/releases) 中。我们很想听听你对 JOSDK 本身、或对 Operator Framework 整体的看法。联系我们的最好方式是在 [GitHub](https://github.com/operator-framework) 上相关仓库中开一个 issue。

---

## 总结

- 这是一次**归属变更而非版本发布**：JOSDK 的能力集合没有变化，变的是它现在由 Operator Framework 社区共同治理。
- JOSDK 与 `controller-runtime` 的对应关系是理解它的最短路径：同样的 reconcile 模型，换一种语言实现。
- 真正的看点在于后续的两条线——JOSDK 与 Operator SDK 的集成深度，以及 OLM 1.0 是否会成为跨语言 operator 的统一分发层。
- 对 Java 团队的可操作结论：现在就可以通过最新版 Operator SDK 试用 JOSDK，反馈走 GitHub issue。

