# 如何把 Prometheus 风格的告警与 recording rule 导入为 Grafana 托管的告警与 recording rule

> 原文标题：How to import Prometheus-style alerts and recording rules to Grafana-managed alerts and recording rules
> 原文链接：https://grafana.com/blog/how-to-import-prometheus-style-alerts-and-recording-rules-to-grafana-managed-alerts-and-recording-rules/
> 发布日期：2025-05-28

---


## 核心要点

- 从 Grafana 12 开始，你可以直接通过 UI 把现有的 Prometheus、Loki 或 Mimir 规则文件导入为 Grafana 托管规则
- 但几个月前的一次内部黑客松上，我们几个人在想："如果能轻松把 Prometheus 风格的告警迁移到 Grafana 而不必重写，会怎样？
- 这些 header 受 mimirtool 与 cortextool 支持，让你在不改 YAML 的前提下指定新规则的目标文件夹、选择数据源，或以暂停状态导入规则
- 选择要从中导入告警的数据源
- 为导入的新规则选择或创建目标文件夹

## 导读

自 legacy dashboard alert 时代以来，Grafana Alerting 已经发生了巨大演进。今天，Grafana 托管的告警支撑着 Grafana Cloud 与本地部署中企业规模的监控。过去两年里，我们加入了 RBAC、状态历史、版本化以及更多能力。（全文分 3 个小节展开。）

---

与此同时，Grafana Labs 自己的监控也重度依赖 Prometheus 风格的告警——这种情况对我们的用户来说并不罕见。兼容 Prometheus 的系统让你能用简单的 YAML 格式把告警逻辑表达在数据附近，并用 `mimirtool` 或 `cortextool` 之类的工具管理这些告警。

但几个月前的一次内部黑客松上，我们几个人在想："如果能轻松把 Prometheus 风格的告警迁移到 Grafana 而不必重写，会怎样？"这个问题最终催生了 [Grafana 12](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=how-to-import-prometheus-style-alerts-and-recording-rules-to-grafana-managed-alerts-and-recording-rules&plcmt=in-text) 中的新功能：你可以直接通过 UI，把现有的 Prometheus、[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 或 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 规则文件批量导入为 Grafana 托管的告警与 recording rule。

## 底层机制：Prometheus 规则如何变成原生 Grafana 告警

项目开始时，我们的核心想法很简单：**现有工具与 CI/CD 流水线应该照常工作**。为此我们在 Grafana 中加入了一套与 Mimir、Loki 兼容的 [API](https://grafana.com/docs/grafana-cloud/alerting-and-irm/alerting/alerting-rules/alerting-migration/migration-api/?pg=blog&plcmt=body-txt)，所以如果你的工作流已经在用 `mimirtool` 或 `cortextool`，只要把目标指向你的 Grafana 实例，一切就继续工作。在后台，Grafana 会接收你 YAML 里的规则定义，并把它转换成 Grafana 告警规则。

不过，从 Prometheus 到 Grafana 的告警转换并不总像看上去那么简单。Prometheus 与 Grafana 在**如何评估告警规则**上存在差异，这意味着一条直接从 Prometheus 复制过来的规则，在 Grafana 里可能意外开始触发。例如，Prometheus 把空查询结果视为健康：

```
vector(0)     -> value 0 -> alert fires
vector(0) > 0  -> empty   -> alert does not fire
```

而 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt) 有更多告警状态，包括查询无结果时的 `No Data`，或规则评估失败时的 `Error` 等。若不调整并增加阈值条件，上面第一个查询在 Grafana 中会显示正常，而第二个查询则开始触发。

为了保留类 Prometheus 的行为，导入器会在规则流水线中 Prometheus 查询之后追加一个小型数学表达式。查询本身保持不变，但 Grafana Alerting 会以与 Prometheus 相同的方式解释其结果。

这些只是差异的一部分例子，但保证评估兼容性只是故事的一面。我们还希望用户即便通过现有工具导入，也能用上 Grafana 的额外告警能力。为了让这些能力通过 API 可用、同时保持兼容，导入 API 接受自定义 HTTP header。这些 header 受 `mimirtool` 与 `cortextool` 支持，让你在不改 YAML 的前提下指定新规则的目标文件夹、选择数据源，或以暂停状态导入规则。关于这些 header 的细节请查看我们的[文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/alerting/alerting-rules/alerting-migration/migration-api/?pg=blog&plcmt=body-txt)。

## 认识导入 UI 与 API

现代可观测性栈往往积累着多年来资源监控产生的数千条告警规则。手工把数据源告警规则重建为 Grafana 托管规则是一项艰苦繁琐、错误率极高的任务。

从 Grafana 12 开始，你可以直接通过 UI 把现有的 Prometheus、Loki 或 Mimir 规则文件导入为 Grafana 托管规则。像 Mimir 或 Loki 这样的数据源有 ruler API，可以直接在 UI 里把它们的规则导入 Grafana。如果你用的是 Prometheus，则可以使用[导入 API](https://grafana.com/docs/grafana-cloud/alerting-and-irm/alerting/alerting-rules/alerting-migration/migration-api/?pg=blog&plcmt=body-txt)。

要开始使用，前往 "Alerting"，再进入 "Alert rules" 菜单，在 "Data source-managed" 告警规则区块下，你会发现一个新的 **Import to Grafana-managed rules** 选项。它会打开一个页面，你可以在其中：

- 选择要从中导入告警的数据源。
- 为导入的新规则选择或创建目标文件夹。
- 定义 namespace、group，并暂停导入规则的评估。这个可选步骤让你能筛选要导入哪些规则，并控制它们立即开始评估，还是保持暂停直到你准备好启用。
- 预览导入，检查冲突或覆盖情况。

设置满意后，点击 **Import**，规则就会被导入。之后你就可以开始利用 Grafana 托管规则的所有强大特性了。

## 准备迁移了吗？

在 Grafana Labs，我们已经内部采用了它：我们的 CI/CD 流水线会持续把数千条自己的数据源托管告警上传到 Grafana。这让我们的工程团队能够：

- 在告警上获得可视化
- 简化路由策略，把告警直接路由到 Grafana Cloud IRM 联系点
- 在团队站会上于 Service Center 页面查看告警
- 为规则添加细粒度 RBAC 以增强访问控制
- 用 no data 与 error 状态管理规则中的异常

自己试试吧。查看[我们的文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/alerting/alerting-rules/alerting-migration/?pg=blog&plcmt=body-txt)即刻上手！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

下图对比了同一条规则在 Prometheus 与 Grafana 中的评估路径差异，以及导入器插入的补偿环节：

```
 原始 Prometheus 规则                       导入后的 Grafana 规则流水线
 ┌────────────────────────┐               ┌──────────────────────────────────┐
 │ expr: vector(0) > 0    │               │ ① Prometheus 查询（原样保留）     │
 │ （无结果 = 健康）      │  ──导入──▶    │    vector(0) > 0                 │
 └────────────────────────┘               │            │                     │
                                          │            ▼                     │
                                          │ ② 数学表达式（导入器插入）        │
                                          │    把空结果改写为 0              │
                                          │            │                     │
                                          │            ▼                     │
                                          │ ③ 阈值条件 / 告警状态判定         │
                                          │    No Data / Error / Alerting    │
                                          └──────────────────────────────────┘
                                                       │
                              ┌────────────────────────┴────────────────────────┐
                              ▼                                                 ▼
                    ┌──────────────────┐                            ┌──────────────────┐
                    │ 评估兼容         │                            │ Grafana 新增能力 │
                    │ 与 Prometheus    │                            │ RBAC / 状态历史  │
                    │ 行为一致         │                            │ 版本化 / 可视化  │
                    └──────────────────┘                            └──────────────────┘
```

> 💡 **译注**：这里有个非常典型也极易被忽略的语义陷阱：**Prometheus 里"查不到数据"等于"没在出事"**，因为 `absent()` 之外的表达式在无序列时返回空集，告警条件不满足；而 Grafana 明确区分 `No Data`、`Error`、`Alerting` 等状态。所以一条在 Prometheus 里安安静静的规则，搬到 Grafana 后可能因为 `No Data` 而报警。导入器插入的数学表达式，正是为了**在流水线层面复现 Prometheus 的"空=健康"语义**，而不是去改你的查询。

> 💡 **译注**：`vector(0) > 0` 这个例子值得细看——它的查询结果永远是空集，所以在 Prometheus 里永远不触发。这种写法在真实规则里很常见（写"正常时结果恒为空"的条件），一旦语义解释不同，噪音就来了。

> 💡 **译注**：API 兼容 `mimirtool` / `cortextool` 是本方案最实用的设计点。它意味着**迁移不需要改 CI/CD**：只把工具的目标地址从 Mimir/Loki 换到 Grafana，附加需求（目标文件夹、数据源、暂停导入）通过 HTTP header 传递，YAML 一个字都不用动。评估迁移成本时，这一条通常比 UI 功能更重要。

> 💡 **译注**：注意"暂停评估"这个选项的作用。批量导入几千条规则时，最危险的是**导完立刻开跑**——可能出现告警风暴。先暂停导入、逐批检查、再灰度开启，是安全的迁移节奏。这也是文中把它列为可选但强烈推荐步骤的原因。

---

## 总结

**关键结论**

- 从 Grafana 12 开始，你可以直接通过 UI 把现有的 Prometheus、Loki 或 Mimir 规则文件导入为 Grafana 托管规则
- 但几个月前的一次内部黑客松上，我们几个人在想："如果能轻松把 Prometheus 风格的告警迁移到 Grafana 而不必重写，会怎样？
- 这些 header 受 mimirtool 与 cortextool 支持，让你在不改 YAML 的前提下指定新规则的目标文件夹、选择数据源，或以暂停状态导入规则

**行文脉络**

- 底层机制：Prometheus 规则如何变成原生 Grafana 告警
- 认识导入 UI 与 API
- 准备迁移了吗？

*（本段由正文结构与核心要点自动整理。）*
