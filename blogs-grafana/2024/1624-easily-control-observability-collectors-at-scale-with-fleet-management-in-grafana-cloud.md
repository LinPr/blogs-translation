# 用 Grafana Cloud 的 Fleet Management 轻松管理大规模可观测性采集器

> 原文标题：Easily control observability collectors at scale with Fleet Management in Grafana Cloud
> 原文链接：https://grafana.com/blog/easily-control-observability-collectors-at-scale-with-fleet-management-in-grafana-cloud/
> 发布日期：2024-11-21

---

## 核心要点

- 简化的配置管理。 有了中心化的控制枢纽，你可以轻松管理所有采集器上的配置。定向部署 pipeline、微调单个配置，并减少额外开销
- 优化数据采集与成本。 按具体用例裁剪数据采集 pipeline。按需打开或关闭数据流，以优化成本、减少数据过载
- 无论规模如何——几十、几百还是几千——管理可观测性采集器从未像现在用 Fleet Management 这样容易，且首先支持 Grafana Alloy 采集器
- 全面的采集器洞察。 完整掌握你的采集器舰队。监控每个采集器的指标、日志和已应用的配置，从而更快定位并解决问题

## 导读

](https://forms.gle/NmLa9dEKCVmWzSDp7)；简化的配置管理。 有了中心化的控制枢纽，你可以轻松管理所有采集器上的配置。定向部署 pipeline、微调单个配置，并减少额外开销；优化数据采集与成本。 按具体用例裁剪数据采集 pipeline。按需打开或关闭数据流，以优化成本、减少数据过载。全文分 4 个小节展开。

---

管理可观测性工作负载，很快就能把最有经验的管理员压垮。

也许你要面对多个部门，每个部门都需要自己的采集器配置和 pipeline。每次要跑测试或推行变更，流程都很繁琐，还带来风险。

又或者你负责跟踪跨不同环境和区域的数百个采集器。在这种场景下，排查单个问题几乎不可能。

不管你面对的是复杂配置、上升的成本，还是只想盯住每一个采集器，你都需要把一切放在一处，才能理清全局。这就是我们激动地宣布 Grafana Cloud 中 Fleet Management 进入公开预览的原因——一种强大的新方式，无论规模多大都能高效监控和管理可观测性采集器。

[Fleet Management](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/intro-fleet-mgmt/?pg=blog&plcmt=body-txt) 面向需要高效管理数百甚至数千采集器的团队，让他们能按需远程配置、启用或停用遥测 pipeline。有了 Fleet Management，你可以远程推行配置、监控所有部署中采集器的健康状况，并通过按需启用或停用 pipeline 来直接控制成本。

## 为什么需要 Fleet Management？

Fleet Management 的构建目标就是解决采集器管理规模化的复杂性：

- **简化的配置管理。** 有了中心化的控制枢纽，你可以轻松管理所有采集器上的配置。定向部署 pipeline、微调单个配置，并减少额外开销。
- **全面的采集器洞察。** 完整掌握你的采集器舰队。监控每个采集器的指标、日志和已应用的配置，从而更快定位并解决问题。
- **优化数据采集与成本。** 按具体用例裁剪数据采集 pipeline。按需打开或关闭数据流，以优化成本、减少数据过载。

无论规模如何——几十、几百还是几千——管理可观测性采集器从未像现在用 Fleet Management 这样容易，且首先支持 Grafana Alloy 采集器。

## Fleet Management 如何解决你的数据采集痛点

Fleet Management 在设计上既灵活又强大，其功能让管理采集器更容易、更高效：

- **为 as-code 自动化提供 API 支持：** 把 Fleet Management 无缝集成进你的自动化工作流。用 [Collector API](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/api-reference/collector-api/?pg=blog&plcmt=body-txt) 做采集器的 CRUD 操作与批量管理，用 [Pipeline API](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/api-reference/pipeline-api/?pg=blog&plcmt=body-txt) 对配置创建与部署做细粒度控制。
- **动态变量与安全凭据：** 在配置中引用系统环境变量，让采集模板保持灵活。为增强安全性，Fleet Management 还通过 [Alloy Collector 模块](https://grafana.com/docs/alloy/latest/reference/components/remote/remote.vault/?pg=blog&plcmt=body-txt)与 HashiCorp Vault 集成，让你能安全地获取和管理敏感凭据。
- **不再有单体式配置：** 传统配置往往依赖又大又复杂的文件。Fleet Management 用小而模块化的 pipeline 取代它们，让配置可复用、更易管理。这种方式对「启用哪些 pipeline」提供了细粒度控制，从而支持按需采集——比如持续 profiling 或收集 debug 日志这类专门用例。
- **批量编辑与属性管理：** 借助批量编辑选项，你可以随时为采集器分配和更新自定义属性，甚至在安装完成后也可以。

## 开始使用

Grafana Cloud 管理员可以在 Grafana UI 中 **Connections** 下的 **Collector** 区域使用 Fleet Management。开始之前，你需要安装一个启用 Fleet Management 的新 Grafana Alloy 实例。一旦运行起来，你就会在 Fleet Management 的清单里看到这个新采集器，可以在其中监控并远程配置它。

按照[这些步骤](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/get-started/?pg=blog&plcmt=body-txt)为远程配置设置一个新采集器，或参考[这份指南](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/onboard-collectors/?pg=blog&plcmt=body-txt)接入已有的采集器。

> **注意：** 目前 Fleet Management 支持 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)——我们开源的 OpenTelemetry Collector 发行版，完全兼容 OTLP 协议，并原生支持 OTel 与 Prometheus 的 pipeline。作为 Open Agent Management Protocol（OpAMP）项目的核心贡献者，我们希望未来把支持扩展到传统 OTel Collector。

## 今天就来试试 Fleet Management

我们很高兴以公开预览形式带来 Fleet Management，在所有 Grafana Cloud 套餐中可用。今天就为你的 Alloy 采集器启用 Fleet Management，体验无缝远程配置的好处。我们团队很想听到你的声音——[有任何问题、反馈或协助需求，请在这里联系我们。](https://forms.gle/NmLa9dEKCVmWzSDp7)

下图示意 Fleet Management 的远程配置下发与健康上报路径：

```
          Grafana Cloud
  ┌───────────────────────────────────────────┐
  │  Fleet Management（中心控制面）            │
  │   ┌────────────────┐  ┌─────────────────┐ │
  │   │ Collector API  │  │ Pipeline API    │ │
  │   │ CRUD / 批量    │  │ 配置创建/部署   │ │
  │   └───────┬────────┘  └────────┬────────┘ │
  │           │  模块化 pipeline     │          │
  │           ▼                     ▼          │
  │   ┌──────────────────────────────────────┐│
  │   │  采集器清单（inventory）              ││
  │   │   健康指标 / 日志 / 已应用配置        ││
  │   └──────────────────────────────────────┘│
  └───────────┬──────────────────────▲────────┘
              │ 下发配置              │ 上报健康
              │ + 属性/变量           │ + 采集状态
  ┌───────────▼──────────────────────┴────────┐
  │  Alloy 实例（区域 A / B / 环境 1..N）       │
  │    └─ remote.vault ──▶ HashiCorp Vault     │
  └───────────────────────────────────────────┘
```

> 💡 **译注**：「不再有单体式配置」是这里最实质的架构变化。传统做法是每个 Alloy 一份完整配置文件，改一行就要重推整个文件，回滚也得整份回滚；Fleet Management 把配置拆成多个可独立启停的 pipeline 单元，于是「按需开关某条数据流」成了运行时操作而不是重部署动作。这也是它能被当作成本控制手段的原因——关掉一条高基数的 pipeline 就立刻减少摄取量。另外注意 OpAMP 这条线索：它是 agent 远程管理的标准协议，这也是将来能纳管非 Alloy 采集器的前提。

---

## 总结

**关键结论**

- 简化的配置管理。 有了中心化的控制枢纽，你可以轻松管理所有采集器上的配置。定向部署 pipeline、微调单个配置，并减少额外开销
- 优化数据采集与成本。 按具体用例裁剪数据采集 pipeline。按需打开或关闭数据流，以优化成本、减少数据过载

**行文脉络**

- 为什么需要 Fleet Management？
- Fleet Management 如何解决你的数据采集痛点
- 开始使用
- 今天就来试试 Fleet Management

*（本段由正文结构与核心要点自动整理。）*
