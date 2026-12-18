# Grafana Cloud 更新：Kubernetes Monitoring 更深入的洞察、Adaptive Metrics 更新等

> 原文标题：Grafana Cloud updates: deeper insights in Kubernetes Monitoring, Adaptive Metrics updates, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-deeper-insights-in-kubernetes-monitoring-adaptive-metrics-updates-and-more/
> 发布日期：2025-07-24

---


## 核心要点

- 不活跃满 30 天的 collector 会从你的清单中被删除
- 此前，Grafana 会自动缩写较大的货币值——例如 $1,235,667 会被缩写为 $1.24M，$555,558 会变成 $555.6K
- 例如，currency:financial:$ 会把 1235667 这样的大数值格式化为 $1,235,667 而不是 $1.24M
- 降低 AWS 出网（egress）成本
- 把数据保留在 Amazon 网络内，从而提升安全性

## 导读

我们持续在 Grafana Cloud 中推出有用的更新与有趣的功能——它是我们由开源 Grafana LGTM Stack 驱动的全托管可观测性平台：[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责任务追踪（traces）、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标。（全文分 4 个小节展开。）

---

万一你错过了，这里是本月 Grafana Cloud 最新、最棒更新的月度汇总。你也可以查看我们的 [Grafana Cloud 新特性文档](https://grafana.com/whats-new/?pg=blog&plcmt=body-txt) 来探索*所有*最新功能。

还不是 Grafana Cloud 用户？[今天注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)一个账号吧！用我们慷慨的 Cloud Free 套餐，你可以免费试用这些功能（以及更多）。

## Kubernetes Monitoring 中对 EC2 实例与 GPU 的更深入洞察

本月，[Grafana Cloud Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 有两个新特性，可以帮你更快排查问题，并更深入地了解你的 Kubernetes 环境。

首先，当某个 Amazon EC2 实例正在影响性能或稳定性时，你现在可以轻松从 Kubernetes Monitoring 跳转到 [Cloud Provider Observability](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/?pg=blog&plcmt=body-txt) 中的该实例。无论是节点故障、资源耗尽，还是实例不可达，这种无缝的跨层可见性都免去了手工猜测，也免去了上下文切换。

此外，你现在可以在 Kubernetes Monitoring 的 **Cluster** 和 **Node detail** 页面的 [**GPU** 标签页](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=blog&plcmt=body-txt/#gpu-tabs)上查看 GPU 使用率 panel。这能帮你发现集群内的 Nvidia GPU 是否被恰当利用，以及工作负载是否拿到了并正在使用已分配的 GPU 资源。

想进一步了解，请查看我们的[技术文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/navigate-k8s-monitoring/?pg=blog&plcmt=body-txt/#access-nodes-in-cloud-provider-accounts)。

## Fleet Management 中更安全、更易清理

本月我们分享两个与 [Grafana Fleet Management](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/?pg=blog&plcmt=body-txt) 有关的令人兴奋的更新：支持 AWS PrivateLink，以及一个自动清理 collector 清单的新流程。

### 支持 AWS PrivateLink

Fleet Management 现在[支持 Amazon Web Service（AWS）PrivateLink](https://grafana.com/whats-new/2025-06-30-grafana-fleet-management-support-for-aws-privatelink/?pg=blog&plcmt=body-txt)，让你可以在不使用公网的情况下，把虚拟私有云（VPC）安全地连到 Fleet Management API。

借助 AWS PrivateLink，你可以：

- 降低 AWS 出网（egress）成本
- 把数据保留在 Amazon 网络内，从而提升安全性

你现在就可以[查看我们的文档](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/set-up/connectivity-options/aws-privatelink/?pg=blog&plcmt=body-txt)来配置安全连接。

### Collector 清单清理

从清单中手动删除[不活跃 collector](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/manage-fleet/collectors/collector-status/?pg=blog&plcmt=body-txt/#inactive-collectors) 的日子结束了。

Fleet Management 现在会[自动把 collector 标记为不活跃](https://grafana.com/whats-new/2025-06-25-collector-inventory-cleanup-in-fleet-management/?pg=blog&plcmt=body-txt)——如果它们在过去三小时内没有拉取过远程配置。不活跃满 30 天的 collector 会从你的清单中被删除。

默认情况下，不活跃的 collector 在 Fleet Management 应用中被隐藏。你可以把过滤器切到 **Inactive** 来查看它们。

想进一步了解，请访问我们的 [Fleet Management 文档](https://grafana.com/docs/grafana-cloud/send-data/fleet-management/manage-fleet/collectors/collector-status/?pg=blog&plcmt=body-txt#inactive-collectors)。

## 更快地享受 Adaptive Metrics 的好处

[Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt) 是一个指标管理与基数（cardinality）优化工具，通过聚合消除未被使用或只被部分使用的指标。现在，借助[新的自动应用（auto-apply）特性](https://grafana.com/whats-new/2025-07-03-auto-apply-for-adaptive-metrics/?pg=blog&plcmt=body-txt)，你能更快地获得 Adaptive Metrics 的所有好处——它是 Grafana Cloud 中 [Adaptive Telemetry](https://grafana.com/blog/2025/01/14/what-is-adaptive-telemetry-and-how-can-it-reduce-mttr-noise-and-cost/?pg=grafana-cloud-updates-deeper-insights-in-kubernetes-monitoring-adaptive-metrics-updates-and-more&plcmt=in-text) 解决方案套件的一部分。

使用 auto-apply，建议会被自动应用，无需人工介入。它通过让你少花时间审阅建议，帮你最大化成本节省与可观测性成果。

你可以通过 Adaptive Metrics 的 GUI、API 或 Terraform provider 启用 auto-apply。auto-apply 还可以选择性地与分段（segmentation）配合；把你的建议再细分，以便按团队管理，并选择在分段级别自动应用。

该特性目前处于公开预览阶段。我们建议你在开启 auto-apply 之前先使用[豁免（Exemptions）特性](https://grafana.com/blog/2024/08/22/how-to-aggregate-metrics-but-retain-critical-data-introducing-exemptions-in-adaptive-metrics/?pg=grafana-cloud-updates-deeper-insights-in-kubernetes-monitoring-adaptive-metrics-updates-and-more&plcmt=in-text)，以确保任何关键指标不会被无意中聚合掉。

你可以在我们的 [Adaptive Metrics 文档](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-metrics/auto-apply/?pg=blog&plcmt=body-txt)中了解更多关于配置 auto-apply 的内容。

## Dashboard 与可视化更新

无论你是在深挖具体指标，还是在构建复杂 dashboard，这些新特性都能帮你以更大灵活性和更细粒度控制来探索数据。

### 回归分析 transformation

在 Grafana 中，[transformation](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=grafana-cloud-updates-deeper-insights-in-kubernetes-monitoring-adaptive-metrics-updates-and-more&plcmt=in-text) 是在系统应用可视化之前对查询返回数据进行操作的强大方式。本月我们分享：[**回归分析（regression analysis）**](https://grafana.com/whats-new/2025-07-21-transformations--regression-analysis/?pg=blog&plcmt=body-txt) transformation 现已正式可用（generally available）。

这个新 transformation 会把一个数学函数——线性回归（如下图）或多项式回归——拟合到任意数据集上，以预测在某个时间点上、原始数据集中可能没有体现的取值。

换句话说，你在创建一个新的 data frame，其中包含由统计模型预测出的值，这在试图从混乱数据中找出趋势时特别有用。

你可以在 Grafana Play 上[看一个示例](https://play.grafana.org/goto/9o1-SMyNg?orgId=1)，并在我们的[文档](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/query-transform-data/transform-data/?pg=grafana-cloud-updates-deeper-insights-in-kubernetes-monitoring-adaptive-metrics-updates-and-more&plcmt=in-text#regression-analysis)中了解更多。

### 可视化动作中支持自定义变量

在可视化动作中[定义自定义变量](https://grafana.com/whats-new/2025-07-14-custom-variable-support-in-visualization-actions/?pg=blog&plcmt=body-txt)的能力现在也已正式可用。

当你触发一个[动作](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-data-links/?pg=grafana-cloud-updates-deeper-insights-in-kubernetes-monitoring-adaptive-metrics-updates-and-more&plcmt=in-text#actions)（例如一次 API 请求）时，系统会提示你为这些变量提供输入。这让动作更具动态性和交互性，让你能实时定制请求，而无需修改 dashboard 配置。

这个特性在你触发告警、过滤 API 调用或向外部系统发送用户自定义参数时特别有用。

### 增强的自定义货币格式

现在可以[显示精确的财务数值](https://grafana.com/whats-new/2025-06-12-enhanced-custom-currency-format--display-exact-financial-values/?pg=blog&plcmt=body-txt)（或对其做缩写），让你对 dashboard 中显示什么有更多控制。

此前，Grafana 会自动缩写较大的货币值——例如 `$1,235,667` 会被缩写为 `$1.24M`，`$555,558` 会变成 `$555.6K`。虽然这对大多数可视化都挺好，但财务数据往往要求数值精确到分。

所以我们增强了自定义货币格式来解决这个问题。现在你可以用 `currency:financial:<unit>` 来显示精确、完整的数值，而不用标准格式。例如，`currency:financial:$` 会把 `1235667` 这样的大数值格式化为 `$1,235,667` 而不是 `$1.24M`。

财务格式还支持灵活设置符号位置，包括：

**前缀**（默认）：`currency:financial:$` 显示为 `$1,235,667`

**后缀**：`currency:financial:€:suffix` 显示为 `1,235,667€`

### 查询变量的静态选项

现在可以为查询变量[定义额外的静态选项](https://grafana.com/whats-new/2025-07-14-static-options-for-query-variables/?pg=grafana-cloud-updates-deeper-insights-in-kubernetes-monitoring-adaptive-metrics-updates-and-more&plcmt=in-text)，使其与通过查询数据源取回的选项一起出现。这给你更多灵活性，允许你创建诸如"值未设置"或"亚洲所有集群"这样的选项。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手事件响应与管理最简单的方式。我们提供慷慨的永久免费额度，以及适用于各种场景的套餐。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&redirectPath=irm&plcmt=in-text)**！*

---

下图汇总本月更新的六项能力及其落点：

```
 ┌── 基础设施层 ──────────────────────────────────────────────────────────────┐
 │ Kubernetes Monitoring                                                      │
 │   · 从 K8s 视图一键跳到 Cloud Provider Observability 中的具体 EC2 实例        │
 │   · Cluster / Node detail 新增 GPU 标签页（Nvidia GPU 利用率）                │
 └───────────────────────────────────────────────────────────────────────────┘
 ┌── 数据采集层 ──────────────────────────────────────────────────────────────┐
 │ Fleet Management                                                           │
 │   · AWS PrivateLink：VPC ──私网──▶ Fleet Management API（省 egress / 不出公网）│
 │   · 3 小时未拉配置 → 自动标记 inactive；30 天 → 自动删除                       │
 └───────────────────────────────────────────────────────────────────────────┘
 ┌── 成本治理层 ──────────────────────────────────────────────────────────────┐
 │ Adaptive Metrics                                                           │
 │   · auto-apply（公开预览）：建议自动落地，无需人工确认                          │
 │   · 与 segmentation 组合 → 可按团队分别自动应用                                │
 │   · 前置条件：先用 Exemptions 圈住关键指标，防止被聚合掉                        │
 └───────────────────────────────────────────────────────────────────────────┘
 ┌── 可视化层 ────────────────────────────────────────────────────────────────┐
 │ · 回归分析 transformation（GA）：线性 / 多项式拟合，预测未采集时点的值           │
 │ · 可视化动作支持自定义变量（GA）：点击时提示输入，实时定制 API 请求              │
 │ · 财务货币格式：currency:financial:$ → $1,235,667（不再缩写为 $1.24M）         │
 │ · 查询变量静态选项：可追加"未设置""亚洲所有集群"等自定义项                      │
 └───────────────────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：**auto-apply 的真正风险不是"推荐不准"，而是"没人再去看"**。Adaptive Metrics 的推荐本质是"这条指标只用了其中 3 个 label，其余可以聚合掉"——单条判断通常没错，但**推荐的组合效应**可能把某个你偶尔才用一次的排查维度聚合掉，而你在平时根本发现不了。所以文中那句"先用 Exemptions 圈住关键指标"不是客套，是上线前的必要动作。更稳的做法是：先只对明显安全的 segment 开 auto-apply，观察一个计费周期，再扩大范围。

> 💡 **译注**：**跨产品跳转（K8s Monitoring → Cloud Provider Observability）解决的是"排障时的心智断裂"**。以前看到某个 Node NotReady，你得自己去 AWS 控制台翻实例状态、看是不是宿主机层面的问题——这个过程中你的注意力从 Grafana 移走了，回来还得重新建立上下文。一键跳转的价值不在于省了几次点击，而在于**保持了同一个时间范围、同一个实体标识**。这也是可观测性平台"内聚"的核心价值：不是数据都在一处，而是**查询上下文不丢**。

> 💡 **译注**：**`currency:financial:<unit>` 这个格式设计暴露了 Grafana 单位系统的一般规则**：冒号分段，第一段是类别（`currency`），第二段是变体（`financial`），之后是参数（符号、位置）。理解这个结构后，你可以推测其它单位也支持类似变体，而不必逐个背。`suffix` 的存在也不是细节洁癖——欧洲多国、以及法语区写法的习惯就是"数字在前、符号在后"，硬编码前缀会让这些用户误读数值。

> 💡 **译注**：**regression analysis transformation 的定位要看清**：它是在**可视化之前**对查询结果做变换，也就是纯粹的"展示层拟合"，预测值**不会写回存储**、也不会参与告警评估。这决定了它的适用边界——用来看趋势、看"按当前速度什么时候会撞到阈值"很好用；但**不要**拿它当作容量预测的唯一依据，因为线性/多项式拟合对周期性、拐点完全无感，外推几步之后就偏离现实了。

> 💡 **译注**：**Fleet Management 的"3 小时未拉配置即视为 inactive、30 天删除"这套机制值得留意其副作用**。collector 主动拉取远程配置的模型下，"不活跃"通常确实意味着实例已下线；但如果某个环境出网受限、或 collector 被临时停掉做维护超过 3 小时，它就会被打上 inactive 标记——而 30 天后**自动删除**是不可逆的。所以对长周期维护的场景，应该主动把 collector 从 Fleet Management 中摘除，而不是放任它变成一条过期记录。

---

## 总结

**关键结论**

- 不活跃满 30 天的 collector 会从你的清单中被删除
- 此前，Grafana 会自动缩写较大的货币值——例如 $1,235,667 会被缩写为 $1.24M，$555,558 会变成 $555.6K
- 例如，currency:financial:$ 会把 1235667 这样的大数值格式化为 $1,235,667 而不是 $1.24M

**行文脉络**

- Kubernetes Monitoring 中对 EC2 实例与 GPU 的更深入洞察
- Fleet Management 中更安全、更易清理
- 更快地享受 Adaptive Metrics 的好处
- Dashboard 与可视化更新

*（本段由正文结构与核心要点自动整理。）*
