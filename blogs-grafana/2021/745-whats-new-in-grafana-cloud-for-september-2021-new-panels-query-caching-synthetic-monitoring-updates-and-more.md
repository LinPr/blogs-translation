# Grafana Cloud 2021 年 9 月新功能：新面板、查询缓存、合成监控更新等

> 原文标题：What’s new in Grafana Cloud for September 2021: New panels, query caching, synthetic monitoring updates, and more
> 原文链接：https://grafana.com/blog/whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more/
> 发布日期：2021-09-15

---

## 核心要点

- Grafana 8.1 进入 Grafana Cloud，带来 Geomap 地理信息面板、Annotations 面板，以及 Time series 面板按阈值/渐变色着色的能力。
- Explore 新增「prettify JSON」选项，把一行压扁的 JSON 日志展开成可读结构，便于在 Loki 日志里找字段。
- Trace to logs 的默认行为改了：不再固定查 trace span 起止时间前后 1 小时的 Loki 日志，只按 span 实际持续时间查询，起止时间还可整体偏移。
- 查询缓存（query caching）面向 Cloud Pro/Advanced 开放，缓存后端数据源的查询结果，减少重复查询、降低看板加载时间与成本。
- Reporting 支持自定义周期（如每 4 小时、每 2 周）、限定起止日期，以及只在工作日或每月最后一天发送；Grafana Cloud 同时新增 EU 区域，创建 stack 时可选择数据存储所在地。
- 新增 Kafka、Jenkins、GitHub 等 Cloud 集成（自带预配置看板）；合成监控支持按检查自定义阈值、按 probe 位置过滤；cortex-tools 新增按 cardinality 排序的未使用指标分析命令。

## 导读

这是 Grafana Cloud 2021 年 9 月的月度功能汇总，覆盖三条线：Grafana 8.1 带来的可视化与日志/链路探索改进、让数据接入更省事的集成、以及面向大团队和大量数据的企业级能力。最值得注意的其实是两个「默认行为」的变化——Explore 里 JSON 日志可以美化展开，以及从 trace 跳日志时的查询时间窗从固定 1 小时改成跟随 span 时长，这两处都会直接改变日常排障的手感。企业级部分则以查询缓存为核心，用空间换时间，压低看板加载和回源开销。读完你能知道这个月哪些改动会影响自己现有的看板与工作流。

---

在 Grafana，我们一直在发布新功能，帮用户把 [Grafana Cloud](https://grafana.com/products/cloud/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text) 用得更好。过去几个月里，我们让开箱即用的看板和 Grafana Cloud 里的新可视化更容易上手，也引入了查询缓存、「prettify JSON」选项以及 [cortex-tools](https://github.com/grafana/cortex-tools#analyse) 的一些命令，让你的数据、看板和查询更高效。最后，我们还加了新的方式来自定义你的 Grafana Cloud 体验，包括改进的报表（reporting）、合成监控（synthetic monitoring）等。

**开始使用 Grafana Cloud：** 如果你还不熟悉，[Grafana Cloud](https://grafana.com/products/cloud/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text) 是开始做可观测性最省事的方式——指标（[Prometheus](https://grafana.com/oss/prometheus/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text) 与 Graphite）、日志（[Grafana Loki](https://grafana.com/oss/loki/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)）、链路（[Grafana Tempo](https://grafana.com/oss/tempo/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)）和看板。我们提供[免费与付费的 Grafana Cloud 套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)，覆盖各种使用场景——你现在就可以[免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

## Grafana 8.1：更多可视化，以及在 Grafana Cloud 里探索日志与链路的新方式

我们很高兴地宣布 [Grafana 8.1](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v8-1/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text) 已在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text) 中可用，其中包含一些相当独特的可视化，例如：

### Geomap 面板

借助 [Geomap 面板](https://grafana.com/blog/2021/08/17/whats-new-in-grafana-8.1-geomap-panel/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)，你可以用地理空间数据（geospatial data）查看并自定义世界地图。你还可以方便地配置各种叠加样式（overlay）和地图视图设置，聚焦到数据中那些重要的、与位置相关的特征上。

**了解更多：**

- [查看文档](https://grafana.com/docs/grafana/latest/visualizations/geomap/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)，开始使用 Geomap 面板
- [阅读博客](https://grafana.com/blog/2021/08/17/whats-new-in-grafana-8.1-geomap-panel/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)

### Annotations 面板

这个新面板可以列出注解（annotation），也可以按标签查询注解。你甚至能直接在面板里按标签做实时过滤。

**了解更多：**

- [查看文档](https://grafana.com/docs/grafana/latest/visualizations/annotations/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)，开始使用 Annotations 面板

### Time series 面板的改进

Time series 面板现在支持按阈值或渐变色阶（gradient color scale）给一条序列或一条线着色，让你一眼就能看出数据跨越阈值的变化。

**了解更多：**

- [查看文档](https://grafana.com/docs/grafana/latest/visualizations/time-series/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)，开始使用改进后的 Time series 面板
- [阅读博客](https://grafana.com/blog/2021/09/10/new-in-grafana-8.1-gradient-mode-for-time-series-visualizations-and-dynamic-panel-configuration/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)

### Explore 里为日志「prettify JSON」

Grafana 8.1 的变化不止于可视化。新的[「prettify JSON」选项](https://grafana.com/docs/grafana/next/whatsnew/whats-new-in-v8-1/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text#prettify-json-for-logs-in-explore)让你在探索数据时，更容易查看、审阅和查找 JSON 格式日志里的相关内容。

这是一条普通的 JSON 日志。

下面是美化（prettify）之后的 JSON 日志。

### 探索日志与链路的新方式

我们还改了一处默认行为：过去从 trace 跳日志时会固定创建一个时间跨度 1 小时的 Loki 查询，现在只查询 trace span 实际开始后的那段时间，持续时间与 span 一致。如果你想要更精细的控制，可以在 tracing 数据源设置里平移这个时间。此外，现在还可以按设定的偏移量整体平移 Loki 查询的起始时间与结束时间。

**了解更多：**

- 见 Grafana 文档中的 [trace to logs 章节](https://grafana.com/docs/grafana/next/datasources/tempo/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text#trace-to-logs)

## 接入全部数据从未如此简单

更多的集成意味着 Kafka、Nomad、Jenkins 等开箱即用的看板。配置、安装、连接并维护这些组件通常需要大量领域知识，而且既繁琐又耗时。集成把这些工作全都抽象掉了。

- [集成列表](https://grafana.com/docs/grafana-cloud/integrations/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)
- [了解如何安装和管理集成](https://grafana.com/docs/grafana-cloud/integrations/install-and-manage-integrations/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)

用下面这些新的 Cloud 集成，为你的服务拿到预配置的看板：

### Kafka

为你的 Kafka Broker 集群、Zookeeper 集群、Kafka Connect 集群、Schema Registry 集群和 ksqldb 集群提供看板，另外还有一个专门展示 topic 信息与消费延迟（consumption lag）的看板。

- [查看文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-kafka/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)
- [阅读博客](https://grafana.com/blog/2021/07/26/get-comprehensive-monitoring-for-your-apache-kafka-ecosystem-instances-quickly-with-grafana-cloud/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)

### Jenkins

这个集成关注构建基础设施的状态，以及已定义 job 的耗时与健康度。

- [查看文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-jenkins/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)

### GitHub

GitHub 集成让 agent 可以把指标发到 Grafana Cloud，并附带一块好用的默认可视化看板。

- [查看文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-github/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)

## 面向大团队与海量数据的新企业级能力

以下功能面向 Grafana Cloud Pro 与 Advanced 套餐的用户。如果你还没在用 Grafana Cloud Pro 或 Advanced，可以[立即注册 14 天免费的 Pro 试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，或在 [cloud portal](https://grafana.com/docs/grafana-cloud/fundamentals/cloud-portal/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text#your-grafana-cloud-stack) 的 Billing/Manage Subscriptions 里升级订阅。

### 在 Grafana Cloud 中获取查询缓存

Grafana Cloud 现在会缓存后端数据源的查询结果，消除不必要的重复查询，缩短看板加载时间——同时也降低成本。

查询缓存会把结果保存一段时间，于是下一个加载看板或执行查询的用户就不必再跑一趟数据源。这意味着更跟手的看板、更低的成本，以及用户更不容易撞到限流（rate limit）、也不会为不必要的查询付费。

**了解更多：**

- 见 [Grafana Enterprise 文档中的查询缓存章节](https://grafana.com/docs/grafana/latest/enterprise/query-caching/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)
- 阅读这篇博客：[用 Grafana Cloud 的查询缓存降低成本、提升性能](https://grafana.com/blog/2021/09/02/reduce-costs-and-increase-performance-with-query-caching-in-grafana-cloud/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)

> 💡 **译注**：为什么查询缓存值得单独放在「企业级」里？因为它的收益取决于团队规模，而不是单次查询的耗时。单人用 Grafana 时，同一块看板一天可能只被打开几次，缓存省不下多少；但当一个团队里几十号人反复刷新同样几块看板时，每次刷新都是一次对数据源的完整回源查询——缓存把 N 次回源变成 1 次，省下的是数据源的 API 配额与账单。这也解释了另一个设计细节：缓存是开在**数据源**上而不是面板上的，因为「同一条查询」的判定发生在数据源层。

### 为你和团队发送更好的报表

借助全新的改进版 reporting，你现在可以选择按自定义间隔发送报表，比如每 4 小时、每 2 周。你也可以通过提供起止日期，让报表只在一段限定时间内发送；或者设置更具体的节奏，比如只在工作日发送，或者只在每月最后一天发送。这次变化伴随着 Reporting 近期的一些其它改进，比如可以为报表选择模板变量（template variable），以及创作报表时更好的交互体验。

**了解更多：**

- 见 [Grafana Enterprise 文档中的 reporting 章节](https://grafana.com/docs/grafana/latest/enterprise/reporting/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text#create-or-update-a-report)

### 在 Cloud Portal 里为 Google、GitHub 或 Azure AD 账号配置 OAuth

你现在可以配置 Open Authorization（OAuth2），让用户用他们的 Google、GitHub 或 Azure AD 账号登录——全部直接在 Grafana Cloud Portal 里完成！

**了解更多：**

- [查看文档](https://grafana.com/docs/grafana-cloud/authentication-and-permissions/authorization/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)，在 Grafana Cloud 中配置 OAuth

## 合成监控：可为检查自定义阈值，可过滤 probe 位置

合成监控最新加入的功能，让你能为特定的合成检查（synthetic check）自定义阈值，也能方便地按特定的 probe 位置做过滤。

**了解更多：**

- [查看文档](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)，开始使用合成监控

### cortex-tools 的一组新命令

用 cortex-tools 的一组新命令搞清楚哪些指标才是真正重要的——cortex-tools 是我们用来与 Grafana Cloud 交互的命令行工具，这组命令会生成一份按 cardinality 排序、且实际未被使用的指标清单。

**了解更多：**

- 看这份指南，了解如何[用 cortextool 分析并减少指标用量](https://grafana.com/docs/grafana-cloud/metrics-control-usage/control-prometheus-metrics-usage/usage-analysis-cortextool/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)

## 现已支持 EU 区域

Grafana Cloud 现在已在 EU 可用。创建新的 stack 时，只需选择你希望数据存储的区域。

## 错过的内容（ICYMI）：帮你用好 Grafana Cloud 的最新资源

最后，看看最近的一些技巧、诀窍和有趣的用例，帮你上手 Grafana Cloud：

**技巧与诀窍：**

- [把 Kube-Prometheus Helm stack 迁移到 Grafana Cloud 的指南](https://grafana.com/docs/grafana-cloud/quickstart/helm-operator-migration/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)
- [如何用 Grafana Cloud 规模化地搭建合成监控](https://grafana.com/blog/2021/07/15/how-to-set-up-synthetic-monitoring-at-scale-with-grafana-cloud/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)
- [了解如何在多个监控数据源之间管理 SLO](https://grafana.com/blog/2021/07/23/how-grafana-helps-organizations-manage-slos-across-multiple-monitoring-data-sources/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)

**有趣的用例：**

- [在家里、办公室或数据中心用 Prometheus 指标和 Grafana Cloud 做 IoT](https://grafana.com/blog/2021/07/19/iot-at-your-home-work-or-data-center-with-prometheus-metrics-and-grafana-cloud/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)
- [一家可观测性咨询公司如何用 Grafana Cloud 解决客户的监控问题](https://grafana.com/blog/2021/08/20/how-an-observability-consulting-company-solved-a-clients-monitoring-issues-with-grafana-cloud/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)
- [Agrology 的 IoT 监控实践](https://grafana.com/blog/2021/08/18/grafana-meetup-recap-slo-tips-agrologys-iot-monitoring-setup-and-wide-time-series-format/?pg=whats-new-in-grafana-cloud-for-september-2021-new-panels-query-caching-synthetic-monitoring-updates-and-more&plcmt=in-text)

---

## 总结

- 这次更新真正影响日常操作的，是两处默认行为：Explore 的「prettify JSON」，以及 trace to logs 的查询窗口从固定 1 小时改为跟随 span 时长；后者意味着以前能捞到的「span 之外但仍相关的日志」可能不再出现在默认结果里，需要手动平移时间。
- 查询缓存的收益与团队人数正相关，它省的是数据源的重复回源与 API 配额，而不是单机查询耗时；缓存开在数据源层，TTL 与面板的 Max Data Points 共同决定命中率。
- 集成（Kafka、Jenkins、GitHub 等）的价值不在「多」，而在它把「配置 exporter + 写 recording rule + 搭看板」这一整套领域知识封装掉了，接入成本从小时级降到分钟级。
- 企业级能力（查询缓存、自定义周期报表、Cloud Portal 里的 OAuth2）整体指向同一件事：多租户、大团队场景下的成本与权限治理。
- 合成监控的粒度从「全局默认阈值」细化到了「单个检查的阈值 + 按 probe 位置过滤」，这在大规模多地域探测时几乎是必需的。
- 一句话：这个月的改动偏向「让默认行为更合理」，而不是引入全新品类。
