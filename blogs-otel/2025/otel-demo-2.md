# OpenTelemetry Demo 2.0 发布

> 原文标题：Announcing the OpenTelemetry Demo 2.0
> 原文链接：<https://opentelemetry.io/blog/2025/otel-demo-2/>
> 发布日期：2025-02-11

---

## 核心要点

- Demo 可伸缩性：在扩展 Demo 场景的同时保持 Demo 易于在本地运行，是我们最大的挑战之一。有 19 个不同服务，且每周都有新想法涌现，我们持续在维持这种平衡
- 多架构构建：为确保更多用户能在本地运行 Demo，我们引入了新的 make target 以支持多平台镜像构建（同时支持 arm64 和 amd64 架构）
- Demo 容器被拉取超过 1200 万次（从 ghcr.io 拉取 1180 万次，从 hub.docker 拉取 43.3 万次）
- 引入 Flagd-ui：自 1.9.0 版本以来最被怀念的功能回归了！你可以再次直接在 Demo 中管理 feature flag。详情见 Feature Flags 页面
- 用 Valkey 替换 Redis：自 1.11.0 版本起，我们用 Valkey 替换了 Redis 服务，把又一个 CNCF 项目引入 OTel Demo

## 导读

Demo 可伸缩性：在扩展 Demo 场景的同时保持 Demo 易于在本地运行，是我们最大的挑战之一。有 19 个不同服务，且每周都有新想法涌现，我们持续在维持这种平衡；多架构构建：为确保更多用户能在本地运行 Demo，我们引入了新的 make target 以支持多平台镜像构建（同时支持 arm64 和 amd64 架构）；Demo 容器被拉取超过 1200 万次（从 ghcr.io 拉取 1180 万次，从 hub.docker 拉取 43.3 万次）。全文分 5 个小节展开。

---

LLMS 索引：[llms.txt](https://opentelemetry.io/llms.txt)

---

我们很高兴地宣布 OpenTelemetry Demo 2.0 来了！我们在幕后忙活了一阵，打磨这个 Demo，让它更完整、更健壮、更易用。我们相信这些令人兴奋的特性和改进值得一版主版本号升级！

在进入正题前，先看看项目的一些数据。

## 统计数据

OpenTelemetry Demo 共有 140 位贡献者，被 star 了 **2048** 次。2022 年 10 月 26 日——正式发布两天后——我们创下单日 40 star 的纪录。如果你在使用 Demo，欢迎给我们留个 star 帮助推广项目。

Demo 共有 1.8K 个 fork。其中 [Abhishek Veeramalla 的 fork][1] 格外突出，有 142 star 并被 fork 425 次。

Demo 容器被拉取超过 **1200 万次**（从 `ghcr.io` 拉取 1180 万次，从 `hub.docker` 拉取 43.3 万次）。

OpenTelemetry Demo 包含以下 CNCF 项目：

- 当然有 [OpenTelemetry](/)
- [Envoy][2]
- [OpenFeature/Flagd][3]
- [Jaeger][4]
- [Prometheus][5]
- [Valkey][6]

## 2.0 有哪些新内容？

本版本包含大量令人振奋的升级和变更。以下是亮点速览：

- **引入 Flagd-ui**：自 1.9.0 版本以来最被怀念的功能回归了！你可以再次直接在 Demo 中管理 feature flag。详情见 [Feature Flags](https://opentelemetry.io/docs/demo/feature-flags/) 页面。
- **引入 Image-provider**：自 1.10.0 版本起，我们引入了名为 Image Provider 的新服务，提供静态产品图片。该服务基于 NGINX，为每个产品返回图片，并演示如何使用 NGINX 原生 OpenTelemetry 模块对 NGINX 代理进行 OpenTelemetry 插桩。
- **用 Valkey 替换 Redis**：自 1.11.0 版本起，我们用 Valkey 替换了 Redis 服务，把又一个 CNCF 项目引入 OTel Demo。
- **构建参数移到 `.env` 文件**：如果你 fork 了 Demo 并使用自定义镜像，让 fork 与上游保持同步一直是件麻烦事。为简化操作，我们把大多数配置移到了 `.env` 文件。我们还添加了 `_DOCKERFILE` 环境变量，让你可以指定构建指令的位置。
- **服务重命名**：如果你从 Demo 诞生起就在使用，大概已经习惯每个服务的冗长命名。在 2.0 中，我们精简了命名，从所有服务名中去掉了 `-service` 后缀。现在你看到的不再是 `ad-service`、`cart-service`、`checkout-service`，而是简单的 `Ad`、`Cart`、`Checkout`。
- **用 .NET 重写 Accounting**：我们想在 Demo 中展示 OTel 的 .NET 自动插桩，又不想新增服务。由于 Accounting 服务原本用 Go 编写，而我们已有另一个 Go 服务，于是决定用 .NET 重写它。现在 Demo 中的 `Accounting` 和 `Cart` 服务分别演示了 .NET 应用的不同插桩方式。
- **加入 exemplars**：`Cart` 服务现在为 `GetCart` 和 `AddItem` 操作记录 exemplars，支持 metrics 与 span 的关联。详见 [Cart 文档的 Exemplars 章节](https://opentelemetry.io/docs/demo/services/cart/#exemplars)。
- **React Native 示例应用**：本版本最重大的新增之一是全新的 React Native 应用示例。它可构建为 Android 或 iOS 版本（目前仅支持本地运行）。运行和测试说明见 [React Native App 文档页](https://opentelemetry.io/docs/demo/services/react-native-app/)。
- **消息 span 的 Span links**：遵循 OTel 关于始终关联生产者和消费者 span 的建议（[Messaging spans - Trace structure](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/#trace-structure)），Demo 现在演示了这一最佳实践。`Accounting` 和 `Fraud-Detection` 的消费者 span 与生产者 span（`Checkout/orders publish`）进行了关联。
- **多架构构建**：为确保更多用户能在本地运行 Demo，我们引入了新的 `make` target 以支持多平台镜像构建（同时支持 `arm64` 和 `amd64` 架构）。
- **配置 Dependabot**：我们之前在某些依赖上落后了，现在 Dependabot 已配置好，可自动保持 Demo 最新。

> 💡 **译注**：Exemplars（范例）是把 metrics 数据点与产生它的 trace span 关联起来的机制——例如某个慢请求的直方图桶可附带一条指向具体 trace 的引用，便于从指标下钻到链路。Span links（Span 链接）则用于表达两个 span 之间的因果关系（如消息生产/消费），区别于父子关系。

## 当前挑战

当然，伴随重大更新而来的还有一些成长的烦恼。我们目前正在应对：

- **Grafana 仪表盘**：随着语义约定和工具不断演进，确保我们的 Grafana 仪表盘保持完全可用是一大挑战。如果你对 Grafana 有经验，我们很欢迎你的帮助！
- **Dependabot PR 测试**：Dependabot 帮助保持所有服务依赖最新，但我们尚未实现自动化测试来确保更新不会导致崩溃。这项测试仍是手动过程。
- **Demo 可伸缩性**：在扩展 Demo 场景的同时保持 Demo 易于在本地运行，是我们最大的挑战之一。有 19 个不同服务，且每周都有新想法涌现，我们持续在维持这种平衡。

## 下一步？

我们不会止步于此！以下是接下来我们期待推进的事项，也很欢迎你的帮助：

- **让 Erlang/Elixir 回归**：2024 年 3 月，我们移除了最初用 Elixir 编写的 Feature Flag 服务，改用 OpenFeature 和 Flagd。此后 Demo 不再包含该语言的服务，但我们计划重新引入 Erlang/Elixir。这方面任何帮助都将不胜感激！
- **React Native 应用的远程访问**：我们计划让 React Native 应用能访问远程运行的 Demo，扩展其可用性。
- **更好的自动化与测试**：我们正在改进自动化和测试流程——尤其是针对 Dependabot PR——以简化开发工作流。

## 参与进来！

你的反馈和贡献是让这个项目茁壮成长的动力。如果你有兴趣帮忙——无论是打磨仪表盘、自动化测试，还是让 Erlang/Elixir 回归——欢迎加入我们在 [GitHub 仓库][7] / SIG 会议（[calendar-demo][8]）的讨论，或到 [#otel-community-demo slack 频道][9]。

感谢你一直以来的支持，祝 demo 愉快！

[1]: https://github.com/iam-veeramalla/ultimate-devops-project-demo
[2]: https://www.envoyproxy.io/
[3]: https://flagd.dev/
[4]: https://www.jaegertracing.io/
[5]: https://prometheus.io/
[6]: https://valkey.io/
[7]: https://github.com/open-telemetry/opentelemetry-demo
[8]: https://groups.google.com/a/opentelemetry.io/g/calendar-demo-app
[9]: https://cloud-native.slack.com/archives/C03B4CWV4DA

---

## 总结

**关键结论**

- Demo 可伸缩性：在扩展 Demo 场景的同时保持 Demo 易于在本地运行，是我们最大的挑战之一。有 19 个不同服务，且每周都有新想法涌现，我们持续在维持这种平衡
- 多架构构建：为确保更多用户能在本地运行 Demo，我们引入了新的 make target 以支持多平台镜像构建（同时支持 arm64 和 amd64 架构）
- Demo 容器被拉取超过 1200 万次（从 ghcr.io 拉取 1180 万次，从 hub.docker 拉取 43.3 万次）

**行文脉络**

- 统计数据
- 2.0 有哪些新内容？
- 当前挑战
- 下一步？
- 参与进来！

*（本段由正文结构与核心要点自动整理。）*
