# Grafana 12.1 发布：Grafana 实例的自动健康检查、Grafana Alerting 中更精简的视图、可视化更新等

> 原文标题：Grafana 12.1 release: automated health checks for your Grafana instance, streamlined views in Grafana Alerting, visualization updates, and more
> 原文链接：https://grafana.com/blog/grafana-12-1-release-all-the-latest-features/
> 发布日期：2025-07-29

---

## 核心要点

- Advisor 在 Grafana 12 中以实验特性形式引入，它会自动对你的 Grafana 服务器执行定期健康检查，提供可执行的洞察与建议，以维持最佳系统性能
- 正式宣布：Grafana 12.1 来了！
- [Grafana 12.1：立即下载！
- 所以在 Grafana 12.1 中，我们很高兴分享：Grafana Advisor——一个帮管理员让 Grafana 实例平稳、安全运行的监控工具——现已进入公开预览

## 导读

Advisor 在 Grafana 12 中以实验特性形式引入，它会自动对你的 Grafana 服务器执行定期健康检查，提供可执行的洞察与建议，以维持最佳系统性能；正式宣布：Grafana 12.1 来了！；[Grafana 12.1：立即下载！。全文分 9 个小节展开。

---

正式宣布：Grafana 12.1 来了！

本次发布带来了一系列新特性：简化 Grafana 实例管理、精简告警规则的管理方式（让你在需要时找到需要的告警），以及更多。

[Grafana 12.1：立即下载！](https://grafana.com/grafana/download/12.1.0/?pg=blog&plcmt=body-txt)

下面只是本次 Grafana 发布的部分亮点。如果你想了解本次发布所有变更的更多细节，请参考 [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md) 或[新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v12-1/?pg=blog&plcmt=body-txt)。

## Grafana 实例的自动健康检查：Grafana Advisor

*在所有 Grafana 版本中公开预览*

我们一直在探索减少运维开销、帮你简化维护与排障的新方式。所以在 Grafana 12.1 中，我们很高兴分享：[Grafana Advisor](https://grafana.com/whats-new/2025-07-22-keep-instances-running-smoothly-with-grafana-advisor/?pg=blog&plcmt=body-txt)——一个帮管理员让 Grafana 实例平稳、安全运行的监控工具——现已进入公开预览。

Advisor 在 Grafana 12 中以实验特性形式引入，它会自动对你的 Grafana 服务器执行定期健康检查，提供可执行的洞察与建议，以维持最佳系统性能。

目前 Grafana Advisor 会定期检查数据源连接、插件与 SSO 设置，但我们计划在未来版本中扩展它的能力。

Advisor 在 Grafana Cloud 中默认开启。要在 Grafana OSS 与 Enterprise 中启用该特性，你可以使用 `grafanaAdvisor` 开关。想进一步了解，请访问我们的[技术文档](https://grafana.com/docs/grafana/latest/administration/grafana-advisor/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)。

## 精简的告警视图，穿透噪音

告警是任何可观测性战略的关键一环。在 Grafana 12.1 中，我们有几个新的告警特性要分享，包括一个重新设计的告警规则列表页，帮你以更具可扩展性、更直觉的方式管理告警。

### 重新设计的告警规则列表页

*在所有 Grafana 版本中正式可用*

在 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text) 中，[告警规则](https://grafana.com/docs/grafana/latest/alerting/fundamentals/alert-rules/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)是一组评估条件，用来决定何时触发告警。你可能有成百上千条这样的规则，而在最新的 Grafana 发布中，我们通过一个完全[重新设计的告警规则列表页](https://grafana.com/whats-new/2025-07-15-alert-rule-list-page-updates/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)，让你浏览它们更容易。

总体而言，新页面提供了更顺滑、更快速、更灵活的用户体验。它有两种视图，各自支持不同的使用场景：

- **分组视图（Grouped view）** 按 namespace 组织，让你能下钻到要找的具体分组。
- **列表视图（List view）** 是所有告警规则的完整列表，为快速搜索与简易过滤而设计，而且得益于近期性能优化，它已高效得多。

我们还清理了界面，让人专注于管理告警规则这个核心任务。我们创建了更干净、更精简的视图，只呈现最关键的细节，包括**规则名**、**位置**、**类型**与**状态**。

此外，告警规则列表页新的分页 API 设计目标是让告警规则管理快速、简单。所以，无论你是想看到呈现告警设置的层级结构，还是有成千上万条告警规则需要快速搜索过滤，你都会感受到更简单、更精简的体验。

对 Grafana Cloud 用户，我们正在所有 Grafana Cloud 实例上逐步推出新页面。对 Grafana OSS 用户，该页面目前通过特性开关（feature toggle）访问。要启用它，在 Grafana 配置文件中找到 `feature_toggles` 段并加上 `alertingListViewV2` 开关：

```ini
[feature_toggles]
alertingListViewV2 = true
```

重启 Grafana 后，你就会看到新的规则列表页。

### 从 Prometheus 向 Grafana 导入告警规则

我们最近[增加了支持](https://grafana.com/docs/grafana-cloud/alerting-and-irm/alerting/alerting-rules/alerting-migration/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)，把由数据源管理的规则导入 Grafana 成为 Grafana 管理的告警规则。但在此之前，当没有可用的 ruler 时，用户无法导入已有的 Prometheus 规则。

现在，借助 Grafana 12.1，你可以用同一个 Alerting UI [直接从 Prometheus YAML 文件导入规则](https://grafana.com/whats-new/2025-06-02-add-ability-to-import-rules-to-gma-from-prometheus-yaml/?pg=blog&plcmt=body-txt)。

### 引入 active time intervals

最后一项告警更新：我们把[静默时间区间（mute time intervals）](https://grafana.com/docs/grafana/latest/alerting/configure-notifications/mute-timings/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)——在指定时段内静默告警——重命名为[活跃时间区间（active time intervals）](https://grafana.com/whats-new/2025-07-09-active-time-intervals-in-grafana-alerting/?pg=blog&plcmt=body-txt)，以更好地贴合它的实际用法。

想进一步了解这些以及 Grafana Alerting 的其它特性，请查看我们的[文档](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)。

## 以更大灵活性与控制力查询和可视化数据

无论你是在深挖具体指标，还是在构建复杂 dashboard，这些新特性都能让你更容易按自己想要的方式探索数据。

### 趋势线（trendlines）transformation

*在所有 Grafana 版本中正式可用*

在 Grafana 中，[transformation](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text) 是在系统应用可视化之前对查询返回数据进行操作的强大方式。在 Grafana 12.1 中，我们新增了一个 transformation：[趋势线（也就是回归分析）](https://grafana.com/whats-new/2025-07-22-spot-patterns-in-your-data-with-the-trendline-transformation/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)。

这个新 transformation 会把一个数学函数——线性回归或多项式回归——拟合到任意数据集上，以预测在某个时间点上、原始数据集中可能没有体现的取值。

换句话说，你在创建一个新的序列，其中包含由统计模型预测出的值，这在试图从混乱数据中找出趋势时特别有用。

你可以在 Grafana Play 上[看示例](https://play.grafana.org/goto/9o1-SMyNg?orgId=1)，并在我们的[文档](https://grafana.com/docs/grafana-cloud/visualizations/panels-visualizations/query-transform-data/transform-data/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text#regression-analysis)中了解更多。

### 可视化动作中支持自定义变量

*在所有 Grafana 版本中正式可用*

我们很高兴宣布，你现在可以在可视化动作中[定义自定义变量](https://grafana.com/whats-new/2025-07-14-custom-variable-support-in-visualization-actions/?pg=blog&plcmt=body-txt)。

当你触发一个[动作](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-data-links/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text#actions)（例如一次创建支持工单的 API 请求）时，系统会提示你为这些变量提供输入。这让动作更具动态性和交互性，让你能实时定制请求，而无需修改 dashboard 配置。

这个特性在你触发告警、过滤 API 调用或向外部系统发送用户自定义参数时特别有用。

### 可由服务端配置的 dashboard 快捷时间范围

*在 Grafana OSS 与 Grafana Enterprise 中正式可用*

Grafana 服务器管理员现在可以为 dashboard 上的[时间选择器](https://grafana.com/grafana/plugins/williamvenner-timepickerbuttons-panel/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)定义自定义时间范围预设——这个特性对经常分析特定、由上下文驱动的时间窗口的团队非常合适。

通过在你的[服务端配置](https://grafana.com/docs/grafana/next/setup-grafana/configure-grafana?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)中配置 `[time_picker] quick_ranges`，你可以设置为你所监控数据量身定制的服务端级默认值：

```ini
[time_picker]
quick_ranges = """[
{"from":"now-6s","to":"now","display":"Last 6 seconds"},
{"from":"now-10m","to":"now","display":"Last 10 minutes"},
{"from":"now-25h","to":"now","display":"Last 24 hours"},
{"from":"now/w","to":"now/w","display":"This week"},
{"from":"now-1w/w","to":"now-1w/w","display":"Last week"}
]"""
```

非常感谢社区成员 Chris Hodges [贡献了这个特性](https://github.com/grafana/grafana/pull/102254)！

### 增强的自定义货币格式

*在所有 Grafana 版本中正式可用*

现在可以[显示精确的财务数值](https://grafana.com/whats-new/2025-06-12-enhanced-custom-currency-format--display-exact-financial-values/?pg=blog&plcmt=body-txt)（或对其做缩写），让你对 dashboard 中显示什么有更多控制。

此前，Grafana 会自动缩写较大的货币值——例如 `$1,235,667` 会被缩写为 `$1.24M`，`$555,558` 会变成 `$555.6K`。虽然这对大多数可视化都挺好，但财务数据往往要求数值精确到分。

所以我们增强了自定义货币格式来解决这个问题。现在你可以用 `currency:financial:<unit>` 来显示精确、完整的数值，而不用标准格式。例如，`currency:financial:$` 会把 `1235667` 这样的大数值格式化为 `$1,235,667` 而不是 `$1.24M`。

财务格式还支持灵活设置符号位置，包括：

**前缀**（默认）：`currency:financial:$` 显示为 `$1,235,667`

**后缀**：`currency:financial:€:suffix` 显示为 `1,235,667€`

## 为 Microsoft Azure 用户提供更健壮的认证

*在所有 Grafana 版本中正式可用*

Grafana 现在[支持 Microsoft 的 Entra Workload Identity](https://grafana.com/whats-new/2025-07-15-entra-workload-identity-support/?pg=blog&plcmt=body-txt)，通过联邦凭证（federated credentials）显著增强认证能力。这次更新简化了 OAuth 流程，并提升了利用 Microsoft Azure 的 Grafana 实例的安全性。

想了解更多关于配置 Entra ID（原 Azure AD）认证的细节，请参考我们的[文档](https://grafana.com/docs/grafana/next/setup-grafana/configure-security/configure-authentication/azuread/?pg=blog&plcmt=body-txt)。也感谢 Grafana 社区成员 [mehiglow](https://github.com/mehighlow) 的这份宝贵贡献！

## 扩展 Grafana：数据源中的新东西

在 Grafana Labs，我们相信无论数据在哪里，你都应该能查询并可视化它。因此我们一直在扩充和增强 Grafana 数据源阵容。

下面是最近的更新。

### 可视化 LogicMonitor 数据

[LogicMonitor](https://www.logicmonitor.com/) 是一个可观测性平台，提供基础设施监控、AIOps 与 IT 运维洞察。目前处于公开预览的新 [LogicMonitor Devices Enterprise 数据源](https://grafana.com/grafana/plugins/grafana-logicmonitor-datasource/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)，让你能直接在 Grafana Cloud 或 Grafana Enterprise 中查询并可视化 `Device Instance Data`，以及列出 `Devices`、`Datasources` 与 `Instances`。

想了解更多关于使用与安装 LogicMonitor Devices Enterprise 数据源的内容，请见我们的[文档](https://grafana.com/docs/plugins/grafana-logicmonitor-datasource/latest/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)。想了解我们的 Enterprise 数据源总体上是什么，请参考[这份指南](https://grafana.com/blog/2024/05/13/grafana-enterprise-data-source-plugins-a-brief-guide-to-what-they-are-and-how-to-get-started/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)。

### BigQuery 数据源支持服务账号模拟

为了更好的安全性，Google 建议使用带[服务账号模拟（Service Account Impersonation）](https://cloud.google.com/iam/docs/service-account-impersonation)的服务账号 token。如果服务账号 token 一旦泄漏，在没有关联的可被模拟服务账号的情况下，它无法用来访问 Google Cloud API——这让未授权访问难得多。

这层额外安全防护现在也在我们的 [BigQuery 数据源](https://grafana.com/grafana/plugins/grafana-bigquery-datasource/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)配置中得到[支持](https://grafana.com/whats-new/2025-06-18-support-for-service-account-impersonation-in-bigquery/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)，从而在 token 泄漏时防止未授权访问。该特性现已正式可用。

你可以在我们的[插件目录](https://grafana.com/grafana/plugins/grafana-bigquery-datasource/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)与[近期这篇博客](https://grafana.com/blog/2025/06/18/visualize-google-cloud-bigquery-data-in-grafana-the-latest-updates-key-features-and-more/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)中了解更多关于 Grafana 的 BigQuery 数据源。

## 进一步了解 Grafana

想获得 Grafana 所有新特性的详尽清单，请查看我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或者我们的[新特性文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v12-1/?pg=blog&plcmt=body-txt)。

## 加入 Grafana Labs 社区

我们邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)。分享你使用新特性的体验、讨论最佳实践、探索把这些更新融入你工作流的创造性方式。你的洞察与用例对丰富 Grafana 生态非常有价值。

## 升级到 Grafana 12.1

今天就下载 [Grafana 12.1](https://grafana.com/grafana/download/12.1.0?pg=blog&plcmt=body-txt)，或者注册 Grafana Cloud 体验所有最新特性——它提供真正有用的永久免费额度，以及适用于各种场景的套餐。今天就来注册一个[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也为希望从早期版本升级的人提供了分步说明，以确保平滑过渡。

## 特别感谢我们的社区

我们向 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-12-1-release-all-the-latest-features&plcmt=in-text)致以衷心感谢！

你的贡献——从 pull request 到有价值的反馈——对持续改进 Grafana 至关重要。你的热情与投入激励着 Grafana Labs 不断创新、提升 Grafana 平台。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等最简单的方式。我们提供慷慨的永久免费额度，以及适用于各种场景的套餐。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

下图汇总 12.1 的主要更新分组：

```
 ┌── 实例运维 ────────────────────────────────────────────────────────────────┐
 │ Grafana Advisor（公开预览）                                                  │
 │   定期自检：数据源连接 · 插件 · SSO 设置                                       │
 │   Cloud 默认开启；OSS/Enterprise 用 grafanaAdvisor 开关                        │
 └───────────────────────────────────────────────────────────────────────────┘
 ┌── 告警 ───────────────────────────────────────────────────────────────────┐
 │ · 告警规则列表页重设计（GA）：分组视图 / 列表视图，只显示名·位置·类型·状态       │
 │   Cloud 逐步推出；OSS 用 alertingListViewV2 开关                              │
 │ · 可直接从 Prometheus YAML 导入规则（无需 ruler 可用）                         │
 │ · mute time intervals → 改名 active time intervals                           │
 └───────────────────────────────────────────────────────────────────────────┘
 ┌── 查询与可视化 ────────────────────────────────────────────────────────────┐
 │ · trendlines / 回归分析 transformation（GA）：线性或多项式拟合                  │
 │ · 可视化动作自定义变量（GA）：点击时提示输入                                    │
 │ · 服务端可配 quick_ranges 时间预设（OSS / Enterprise）                        │
 │ · currency:financial:$ 精确金额（不再缩写为 $1.24M）                           │
 └───────────────────────────────────────────────────────────────────────────┘
 ┌── 认证与数据源 ────────────────────────────────────────────────────────────┐
 │ · Microsoft Entra Workload Identity（联邦凭证）                               │
 │ · LogicMonitor Devices Enterprise 数据源（公开预览）                          │
 │ · BigQuery 服务账号模拟支持（GA）                                             │
 └───────────────────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：**Grafana Advisor 的本质是"把运维经验编码成规则"**。它检查的三件事——数据源连通性、插件状态、SSO 配置——恰好是自建 Grafana 最常见的三个"悄悄坏掉"的地方：数据源证书过期了、插件版本不兼容、IdP 的 metadata 变了。这些故障不会让 Grafana 起不来，只会让某些 panel 或某些人登不上，往往要等到有人抱怨才发现。Advisor 把这些检查变成自动的定期任务，价值不在"给人看报告"，而在**缩短"坏了"到"知道坏了"的时间**。

> 💡 **译注**：**告警规则列表页的"分组视图 / 列表视图"双视图是规模化的必然结果**。规则少的时候，平铺一个列表最好用；规则到几千条时，你需要按 namespace 组织才能定位。但要注意——**这两个视图不是为了让人"选一个喜欢的"，而是对应两个不同的任务**：分组视图用于"我负责的这块有没有配错"，列表视图用于"那条叫 xxx 的规则在哪"。新的分页 API 也是同一个逻辑：几千条规则不可能一次性加载到浏览器里。

> 💡 **译注**：**`mute time intervals` 改名为 `active time intervals` 是一次语义纠偏，值得留意**。原名"静默时间区间"描述的是"效果"（这期间不告警），新名描述的是"意图"（这期间活跃/生效）。区别看似微小，但在配置时很关键：如果一条规则的生效窗口是"工作日 9-18"，那么它**在窗口之外就是不活跃的**——用"active"命名能让人直接想到"我要定义的是它什么时候该工作"，而不是"我要静默什么"。这类改名常常伴随语义澄清，升级时应该读一遍新的文档而不是沿用旧理解。

> 💡 **译注**：**`[time_picker] quick_ranges` 这个特性看似小，实际解决的是一个真实的组织问题**。默认的快捷时间范围（5m/15m/1h/6h/24h/7d…）是按"通用场景"设计的；但如果你监控的是批处理任务，可能只关心"最近 6 秒"和"这一周"；如果是零售，可能只关心"本周 vs 上周"。以前每个用户在每块 dashboard 上都要手动调，现在管理员可以按"你所监控的数据"统一下发预设。注意它是**服务端级配置**（不是 dashboard 级），所以是一次性全网生效——这既是优点（统一）也是限制（不能按团队差异化，除非配多实例）。

> 💡 **译注**：**BigQuery 服务账号模拟（impersonation）的价值要点在于"两层"这个词**。以前：Grafana 持有一个服务账号 token，token 泄漏 = 直接能用它调 GCP API。现在：Grafana 持有的是"有权模拟某服务账号"的凭证，真正的 API 调用需要**先完成一次模拟交换**——攻击者光有 token 还不够，必须同时具备"被允许模拟"的关系。这是**凭证拆分**的经典手法：把"能做什么"和"能代表谁做"分开放，单点泄漏不足以造成损害。同类设计在 AWS 的 STS AssumeRole、GCP 的 Workload Identity Federation 里都能看到。

> 💡 **译注**：这篇发布文里 **trendlines transformation 和上个月 Grafana Cloud 更新里的 "regression analysis transformation" 是同一个东西**，只是名字从技术味更重的"回归分析"改成了更贴近用户心智的"趋势线"。读发布说明时经常遇到这种情况：**同一个功能在不同渠道、不同时间用不同名字出现**，比对时容易以为发现了两个功能。判断方法很简单——看它背后的文档锚点（这里都是 `#regression-analysis`），锚点相同就是同一个。

---

## 总结

**关键结论**

- Advisor 在 Grafana 12 中以实验特性形式引入，它会自动对你的 Grafana 服务器执行定期健康检查，提供可执行的洞察与建议，以维持最佳系统性能
- 正式宣布：Grafana 12.1 来了！
- [Grafana 12.1：立即下载！

**行文脉络**

- Grafana 实例的自动健康检查：Grafana Advisor
- 精简的告警视图，穿透噪音
- 以更大灵活性与控制力查询和可视化数据
- 为 Microsoft Azure 用户提供更健壮的认证
- 扩展 Grafana：数据源中的新东西
- 进一步了解 Grafana
- 加入 Grafana Labs 社区
- 升级到 Grafana 12.1

*（本段由正文结构与核心要点自动整理。）*
