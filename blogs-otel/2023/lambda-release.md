# OpenTelemetry 更新 Lambda 支持

> 原文标题：OpenTelemetry Updates Lambda Support
> 原文链接：https://opentelemetry.io/blog/2023/lambda-release/
> 发布日期：2023-05-24

---

## 核心要点

- 虽然 OTel 早已有 Lambda 层支持，但之前存在发布依赖 AWS ADOT、Collector 和埋点层耦合、缺乏官方文档等问题
- 此次更新解决了这些痛点：社区可自主控制发布节奏、Collector 和埋点层分离、提供官方 FaaS 文档
- Collector Layer：独立的 OpenTelemetry Collector，用于接收和转发遥测数据
- 短暂的生命周期（毫秒级到分钟级）
- 无服务器计算模型，开发者只需编写函数代码，由云平台负责执行环境、扩缩容和运维
- Lambda 是 AWS 的 FaaS 产品

## 导读

[Functions-as-a-Service (FaaS) SIG](https://docs.google.com/document/d/187XYoQcXQ9JxS_5v2wvZ0NEysaJ02xoOYNXj08pT0zc)非常高兴地宣布 OpenTelemetry Lambda layers 的发布，以及关于如何监控 Amazon Web Services (AWS) Lambda 的配套[文档](https://opentelemetry.io/docs/platforms/faas/)。（全文分 3 个小节展开。）

---

## OTel FaaS 的重新打包

如果你已经用 OTel 监控 Lambda 一段时间了，看到这条公告可能会有点困惑。你可能会想：OTel 早就有了一个 [Lambda layers 仓库](https://github.com/open-telemetry/opentelemetry-lambda)，并且在 AWS 上已经可用好几年了。

你完全正确。请放心，我们并没有重造轮子。不过，之前确实存在一些可能影响用户的问题：

- OTel Lambda layers 此前仅作为 [AWS Distribution for OTel (ADOT)](https://aws-otel.github.io/) 的一部分发布，社区对发布节奏的控制有限，这意味着新特性和修复的交付存在延迟。
- AWS 上可用的 layers 把 Collector 和自动插桩能力合并在一个包里，这导致了性能下降，也限制了用户的选择。
- 缺少关于如何监控 Lambda 的官方 OTel 指南，OTel 用户也没有一个单一的权威参考来源。

> 💡 **译注**：把两者打在一个 layer 里的代价不只是体积：Collector 本身是要常驻的进程，而 Lambda 的冷启动预算通常只有几百毫秒，每次调用都要重新拉起一个 Collector 意味着这部分启动开销被算进了函数延迟。拆开之后，只想拿遥测数据的人可以只挂插桩层、直接把数据发到后端，由自己的基础设施去跑 Collector——分层不是为了灵活，是为了把冷启动成本从函数关键路径上移走。

FaaS SIG 已针对上述不足做出改进：

- 我们编写了新的 GitHub Actions，由我们自己来发布 Lambda layers，从而让社区有能力自行决定发布。
- 把 Collector 层和插桩层分离开，给用户在插桩 Lambda 时提供更多选择。我们目前提供独立的 Collector Lambda layer，以及 JavaScript、Java 和 Python 的自动插桩 layer。
- 在 OTel 网站上新增了官方的社区 Lambda 文档，位于新的 [FaaS 板块](https://opentelemetry.io/docs/platforms/faas/)。

## 下一步

接下来，FaaS SIG 计划：完善文档；为 Azure 和 GCP 等其他云厂商添加自动插桩（暂定）；增强现有 Lambda 资产；以及针对函数特定场景改进 OpenTelemetry 性能。

## 参与其中

想了解更多，或愿意帮忙：欢迎加入我们的 [SIG 会议](https://github.com/open-telemetry/community#implementation-sigs)（每周二 12 pm PST），或在 Slack 上加入 [#otel-faas](https://cloud-native.slack.com/archives/C04HVBETC9Z)。

---

## 总结

**关键结论**

- 虽然 OTel 早已有 Lambda 层支持，但之前存在发布依赖 AWS ADOT、Collector 和埋点层耦合、缺乏官方文档等问题
- 此次更新解决了这些痛点：社区可自主控制发布节奏、Collector 和埋点层分离、提供官方 FaaS 文档
- Collector Layer：独立的 OpenTelemetry Collector，用于接收和转发遥测数据

**行文脉络**

- OTel FaaS 的重新打包
- 下一步
- 参与其中

*（本段由正文结构与核心要点自动整理。）*
