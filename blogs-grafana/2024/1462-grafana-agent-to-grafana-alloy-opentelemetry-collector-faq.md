# 从 Agent 到 Alloy：我们为什么迁到 Alloy collector，你也该这么做

> 原文标题：From Agent to Alloy: Why we transitioned to the Alloy collector and why you should, too
> 原文链接：https://grafana.com/blog/grafana-agent-to-grafana-alloy-opentelemetry-collector-faq/
> 发布日期：2024-04-10

---


## 核心要点

- 商业支持将持续到 LTS 阶段结束 —— 我们预计这一阶段大约历时 18 个月，于 2025 年 10 月 31 日结束
- 当我们在 2020 年首次推出 Grafana Agent时，它是一个宽泛的 OSS 方案，用来解决 Prometheus 日益流行、用例日益复杂之后出现的常见问题
- %3Aquality(90)%2F&w=3840&q=75)
- 一旦到达 EOL，两个项目都不再接收 bug 修复或安全修复
- 建议所有用户在此日期之前迁移到新的 Grafana Alloy collector，停止使用 Grafana Agent

## 导读

当我们在 2020 年首次[推出 Grafana Agent](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote_write-focused-prometheus-agent-that-can-save-40-on-memory-usage/?pg=grafana-agent-to-grafana-alloy-opentelemetry-collector-faq&plcmt=in-text)时，它是一个宽泛的 OSS 方案，用来解决 Prometheus 日益流行、用例日益复杂之后出现的常见问题。Grafana Agent 的设计目标是灵活、高性能、兼容多个生态 —— 无论最终目的是 Grafana Cloud、自建的 Grafana LGTM Stack（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 存日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 做可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 存链路、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 存指标），还是传统的 Prometheus server。（全文分 7 个小节展开。）

---

Grafana Agent 也被证明是与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 完美的一对 —— 后者是为了解决规模化之后 Prometheus 数据的集中化与长期存储问题而生的。Grafana Agent 成了那套方案的关键部分，主要充当转发器，只需要很小的本地对象存储用于备份与恢复。

这些年里，我们开发了更多 agent。我们为 Loki 日志推出了 Promtail，为 Kubernetes 特定场景推出了 Grafana Agent Operator。虽然我们喜欢在用户所在的地方去满足他们，但提供太多选项常常让人更难判断该用哪个 agent、哪种部署方式。而且当你整体架构里同时存在两种需求（例如 VM 与 Kubernetes 集群）时，多个独立的二进制意味着你要管理和安装不同的服务。

于是有了 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt) —— Grafana Agent 的精神继任者。Alloy 是我们新的开源 OpenTelemetry Collector 发行版，100% 兼容 OTLP，并为 OpenTelemetry 与 Prometheus 两种遥测格式提供原生 pipeline，支持 metric、log、trace 与 profile。它做到了你对 Grafana Agent 项目及其他 agent 所期待的一切 —— 而且远不止于此。如果你现在的可观测性栈里正在用 Grafana Agent，我们鼓励你迁移到 Alloy。去读我们的 [Grafana Alloy 发布博客](https://grafana.com/blog/2024/04/09/grafana-alloy-opentelemetry-collector-with-prometheus-pipelines/?pg=grafana-agent-to-grafana-alloy-opentelemetry-collector-faq&plcmt=in-text)了解更多。

%3Aquality(90)%2F&w=3840&q=75)

但我们知道你一定有疑问。本文试着回答其中一些，不过我们始终乐意听到更多。请在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-agent-to-grafana-alloy-opentelemetry-collector-faq&plcmt=in-text) 的 #alloy 频道找我们，或者看看 [GitHub 上的 Grafana Alloy](https://github.com/grafana/alloy/)。

## 1. Grafana Agent 会怎样？

Grafana Agent 与 Grafana Agent Operator 已被弃用，并将从今天（2024 年 4 月 9 日）起进入长期支持（Long-Term Support，LTS）阶段。这意味着 Grafana Agent 与 Grafana Agent Operator 都不再获得任何新功能更新，因为未来所有创新都会投向 Alloy。因此，Grafana Agent 与 Grafana Agent Operator 只会收到关键 bug 修复与安全修复。我们建议你开始规划向新的 Grafana Alloy collector 的过渡。商业支持将持续到 LTS 阶段结束 —— 我们预计这一阶段大约历时 18 个月，于 **2025 年 10 月 31 日**结束。

Grafana Agent 与 Grafana Agent Operator 的生命周期终止（End-of-Life，EOL）阶段将在 LTS 结束后开始。Grafana Agent 与 Grafana Agent Operator 预计在 **2025 年 11 月 1 日**到达 EOL。一旦到达 EOL，两个项目都不再接收 bug 修复或安全修复。建议所有用户在此日期之前迁移到新的 Grafana Alloy collector，停止使用 Grafana Agent。一般来说，除非按个案特别说明，商业支持将在到达 EOL 时结束。

## 2. Grafana Agent 的 Flow mode 会怎样？

随着 Alloy 的发布，Grafana Agent 的 [Flow mode](https://grafana.com/docs/agent/latest/flow/?pg=blog&plcmt=body-txt) 也将被弃用。它是这个如今已弃用的 Grafana Agent 的实验性模式，为 Grafana Alloy 打下了基础。它对我们推出新 collector 起了关键作用，我们感谢每一位早期试用、提供反馈、从而帮助塑造 Alloy 发布的人。向 Alloy 的过渡同时也是我们把构成新 collector 的组件进一步简化的机会。在 Grafana Alloy 里，不再是 Flow mode 与 River 概念，你只需与 `.alloy` 文件打交道，使用 Alloy 语法。

对于当前的 Flow 用户，我们鼓励你把工作负载迁到 Alloy，过渡之后体验几乎完全一致。你需要下载新的二进制，并把配置搬到新 collector 上，然后就能用上 Grafana Alloy 里最新最好的功能。

## 3. 上手 Alloy 最好的方式是什么？

注册一个[免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)，然后用我们易用的集成或方案之一完成接入，例如 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 或 [Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt)。我们为配置这些产品提供了清晰的分步指引，以便利用 Alloy。

## 4. 我怎么从 Agent 及其他 Grafana 工具迁到 Alloy？

如果你目前在用 Grafana 的工具，例如 Grafana Agent 或 Grafana Agent Operator，我们提供了按用例分类的转换器与工具，帮你迁到 Grafana Alloy。

- [从 Operator 迁移](https://grafana.com/docs/alloy/latest/tasks/migrate/from-operator/?pg=blog&plcmt=body-txt)
- [从 Prometheus 迁移](https://grafana.com/docs/alloy/latest/tasks/migrate/from-prometheus/?pg=blog&plcmt=body-txt)
- [从 Promtail 迁移](https://grafana.com/docs/alloy/latest/tasks/migrate/from-promtail/?pg=blog&plcmt=body-txt)
- [从 Grafana Agent Static 迁移](https://grafana.com/docs/alloy/latest/tasks/migrate/from-static/?pg=blog&plcmt=body-txt)
- [从 Grafana Agent Flow 迁移](https://grafana.com/docs/alloy/latest/tasks/migrate/from-flow/?pg=blog&plcmt=body-txt)

## 5. 我怎么从已有的工具（比如原版 OpenTelemetry Collector）迁移？

这个也有转换器和指南！

- [从 OpenTelemetry Collector 迁移](https://grafana.com/docs/alloy/latest/tasks/migrate/from-otelcol/?pg=blog&plcmt=body-txt)

## 6. 我还能用 OpenTelemetry Collector 向 Grafana Cloud 发送数据吗？

可以。虽然 Alloy 是 OpenTelemetry Collector 的一个带品牌的发行版、附带自己的一套增强，但你仍然可以用 OTel Collector 向 Grafana Cloud 发送数据。

下图梳理了 Grafana 各类采集工具的归宿：

```
  ┌───────────────────── 已有工具 ─────────────────────┐
  │                                                    │
  │  Grafana Agent（static）──┐                         │
  │  Grafana Agent（flow）  ──┤                         │
  │  Grafana Agent Operator ─┤  均已弃用                 │
  │  Promtail               ──┤  2024-04-09 起进 LTS      │
  │  （原版 OTel Collector）──┘  2025-11-01 EOL         │
  │                                                    │
  └────────────────────────┬───────────────────────────┘
                           │ 转换器 / 迁移指南
                           ▼
       ┌──────────────────────────────────────────────┐
       │            Grafana Alloy                     │
       │  OTel Collector 的开源发行版                   │
       │  100% OTLP 兼容                              │
       │  原生 pipeline：OTel + Prometheus             │
       │  metric / log / trace / profile              │
       │  配置：.alloy 文件（Alloy 语法）                │
       └───────────────────┬──────────────────────────┘
                           │
              ┌────────────┴────────────┐
              ▼                         ▼
     ┌────────────────┐        ┌──────────────────┐
     │ Grafana Cloud  │        │ 自建 LGTM Stack   │
     └────────────────┘        │ Loki/Tempo/Mimir │
                               │ + Grafana        │
                               └──────────────────┘

  注意：原版 OTel Collector 仍然可以直接向 Grafana Cloud 发数据，
        Alloy 是「带增强的发行版」，不是唯一入口。
```

所有箭头都指向同一个终点：**采集层收敛成一个二进制、一套语法**，同时不封死原有的 OTel Collector 路径。

> 💡 **译注**：几个要点。第一，**LTS 与 EOL 是两种不同的支持状态**：LTS 期间还有安全修复与关键 bug 修复（所以不升级也不至于立刻出事），EOL 之后连安全补丁都没有了 —— 对跑在生产上的采集器来说，这才是真正的截止线。第二，**Flow mode 与 River 是 Alloy 的前身**：Agent 的 Flow mode 用 River 配置语言，Alloy 直接沿用了这套思路，只是改名 —— River 变成「Alloy 语法」，配置文件扩展名变成 `.alloy`，组件模型几乎不变，所以官方说「过渡后体验几乎一致」。第三，**Alloy 是「distribution」（发行版）而不是 fork**：它基于上游 OpenTelemetry Collector 构建，因此 OTLP 兼容性有保证，同时补上了 Prometheus 生态需要的组件（比如 `prometheus.scrape`、`prometheus.remote_write`）—— 这也是它敢说「原生 pipeline 同时支持 OTel 与 Prometheus 两种格式」的原因。第四，第 6 问很重要：迁移不是强制的，原版 OTel Collector 照样能往 Grafana Cloud 送数据；Alloy 的价值在于**统一**（一个二进制覆盖原来 Agent + Promtail + Operator 三种角色），而不是制造新的锁定。

## 关于 Grafana Alloy 还有问题？

我们很乐意听到社区更多的声音！如果你对 Grafana Alloy 有疑问或反馈，请在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-agent-to-grafana-alloy-opentelemetry-collector-faq&plcmt=in-text) 的 #alloy 频道找团队，或者看看 [GitHub 上的 Grafana Alloy](https://github.com/grafana/alloy/)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 商业支持将持续到 LTS 阶段结束 —— 我们预计这一阶段大约历时 18 个月，于 2025 年 10 月 31 日结束
- 当我们在 2020 年首次推出 Grafana Agent时，它是一个宽泛的 OSS 方案，用来解决 Prometheus 日益流行、用例日益复杂之后出现的常见问题
- %3Aquality(90)%2F&w=3840&q=75)

**行文脉络**

- 1. Grafana Agent 会怎样？
- 2. Grafana Agent 的 Flow mode 会怎样？
- 3. 上手 Alloy 最好的方式是什么？
- 4. 我怎么从 Agent 及其他 Grafana 工具迁到 Alloy？
- 5. 我怎么从已有的工具（比如原版 OpenTelemetry Collector）迁移？
- 6. 我还能用 OpenTelemetry Collector 向 Grafana Cloud 发送数据吗？
- 关于 Grafana Alloy 还有问题？

*（本段由正文结构与核心要点自动整理。）*
