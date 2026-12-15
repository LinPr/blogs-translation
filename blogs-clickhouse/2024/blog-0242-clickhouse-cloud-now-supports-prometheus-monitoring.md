# 用 Prometheus 强化 ClickHouse Cloud 监控

> 原文标题：Enhanced ClickHouse Cloud Monitoring with Prometheus
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-now-supports-prometheus-monitoring
> 发布日期：2024-05-09

---

## 核心要点

- ClickHouse Cloud 正式（GA）支持 Prometheus 端点，暴露 **1000 多个**指标，与自建 ClickHouse 原生 Prometheus 端点暴露的是同一套。
- 端点不走实例自身，而是挂到 **Cloud API** 上：`GET /v1/organizations/{ORG_ID}/services/{INSTANCE_ID}/prometheus`，用组织级 API Key 做 Basic Auth，**不需要懂 SQL、也不用给实例建用户**。
- 关键设计是**不唤醒空闲实例**：实例 idle 时只返回一条 `ClickHouse_ServiceInfo`，`clickhouse_cluster_status="idle"`，其余指标不返回。
- 指标查询走 **Refreshable Materialized View**（默认 `REFRESH EVERY 1 MINUTE`），结果落到 `system.custom_metrics`（Memory 引擎），便宜到能被高频抓取；抓取端再密也压不垮实例。
- 这个端点发出的请求在判断是否该休眠时**被数据面忽略**，所以「有人监控」和「实例能休眠省钱」不再互斥。
- 配置要点：Prometheus 侧必须设 `honor_labels: true`，否则 `instance` 标签不会被正确覆盖；API Key 用 **Developer** 权限即可。

## 导读

自建 ClickHouse 的用户习惯从 `system` 表里捞指标，但到了 Cloud 上这条路有三重摩擦：要写 SQL、要开权限、更要命的是——持续 SELECT 轮询会让实例永远闲不下来，休眠（省钱）就没了。这篇是 ClickHouse 对这个老需求的正式答复：把 Prometheus 端点放到 Cloud API 层，由控制面判断实例状态，再用 Refreshable Materialized View 把昂贵查询压到每分钟一次。读完你会明白为什么「把端点做进数据库」是错的，以及为什么一个每分钟刷新的物化视图反而比实时查询更可靠。

---

今天我们很高兴宣布，ClickHouse Cloud 现已支持通过 Prometheus 进行增强监控。该功能已正式 GA，让 Cloud 实例的监控比以往任何时候都简单——在用户所在的地方满足他们，并允许他们使用自己偏好的可观测性工具。

这个呼声很高的功能需求，解决的正是许多组织在采用云服务时的一项硬性要求——**独立于 ClickHouse 本身**去监控它的可用性与性能。

想试用该功能的用户请访问[我们的文档](https://clickhouse.com/docs/en/integrations/prometheus)。文档里给出了简单示例，方便用户学习如何与 Datadog 和 Grafana 集成。

如果你有兴趣进一步了解相比现有方案、使用 Prometheus API 的好处，以及在高效实现它时遇到的一些挑战，请继续往下读。

## 背景与挑战

对于一个组织来说，能够集中监控它所依赖的云服务至关重要。过去，想监控 ClickHouse Cloud 的用户只能靠查询 system 表来拿到所需指标。对许多基础设施工程师来说这就是摩擦：他们得用 SQL 去探索并从 system 表里抽取指标。即便 SQL 熟练，在 ClickHouse 里构造正确的查询、找到合适的 system 表，很多时候也相当耗时。这还没算上要为 agent 配置恰当的访问控制与权限。

虽然可以用 [Datadog 这类 agent](https://docs.datadoghq.com/integrations/clickhouse/?_gl=1*iimrav*_gcl_au*MTIyOTE0NTEyOC4xNzE0NTU5MTU0*_ga*MzEzNTA0MTk0LjE3MTQ1NTkxNTU.*_ga_KN80RDFSQK*MTcxNDU2MTYxNS4yLjAuMTcxNDU2MTYxNS4wLjAuMTkyNjc5Nzc1NQ..*_fplc*NUNqVVFSN2hEQU02YUEyJTJGS2VDV0l0MzFYQmZ5emNJem5BdWx2OHlKT2NvYiUyQnVnbiUyRno3S0lpWTkwU1dzdUNtWW5pOWtNWHlKbzJxZjNRVGh5R0JxUlZZMjBGTHV3JTJGWG93cmF2SlpycnR1JTJGeEE4WUY3V0pWY1M3RnhJTkl2dyUzRCUzRA..&_ga=2.15437109.220939076.1714559156-313504194.1714559155&tab=host) 来监控 ClickHouse Cloud，但这类方案通常带着局限——具体到 Datadog，请求会经过我们的 Cloud 代理层做路由，意味着多次调用并不会落在同一个实例上，后续指标就很难解读。这个可以用细致的配置加上 `clusterAllReplicas` 函数绕过，但这些集成还有一个通病：它们通过 SELECT 查询不断轮询指标，意味着实例永远不会进入空闲状态。

考虑到我们的用户很依赖 ClickHouse Cloud 实例「不用即空闲」的能力来把计算成本压到最低，这种与监控用法绑定的行为非常不可取，对很多用户来说是拦路虎。

最后，Prometheus 格式如今几乎已成为这类数据的标准，并且被 Grafana、Datadog 等流行工具开箱即用地支持。

一个简单端点——能提供实例的 Prometheus 指标，同时既不阻止未使用的实例空闲、也不会把它唤醒——显然才是更优解。

## 简单而优雅的设计

因此这样一个端点有几条很朴素的要求：

* **以 Prometheus 格式交付指标** —— 兼容现有常用的监控 agent。
* **不唤醒空闲实例** —— 对这类实例只返回一条说明其状态的简单消息。
* **不阻止实例进入空闲** —— 发往该端点的请求不应参与「实例是否该空闲」的判定。

我们本可以通过为每个 ClickHouse 实例做配置来交付这个能力，比如利用现有的[在 ClickHouse 内配置 Prometheus 端点](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#prometheus)的能力，但这对用户来说是个不完美的方案。在实例空闲时确保这些请求不被转发，技术上实现得并不优雅；更何况这意味着用户要为每个实例创建一个具备恰当角色与权限的用户，再把这些凭据分发到他们的 agent 上。对许多组织而言，这既是安全风险，也显得没必要地复杂。

这个端点合乎逻辑的落点是我们[已有的 Cloud API](https://clickhouse.com/docs/en/cloud/manage/api/api-overview)。这个 API 已经允许用户创建和配置实例；此外它提供组织级访问控制，用户点几下就能创建（以及吊销！）API Key。通过 Cloud API 暴露该端点，我们可以把安全攻击面降到最小，并提供一个使用极简、完全不需要 ClickHouse 或 SQL 知识的端点！

因此，我们提供了一个单一的简单 Cloud API 端点，用户可以安全地请求某个特定组织、特定实例的 Prometheus 指标。

![prometheus_01.png](https://clickhouse.com/uploads/prometheus_01_a5a8008aad.png)

> API Key 是组织级的，可以定为 "Developer" 或 "Admin"。Developer 权限就足以使用 Prometheus 端点，这样即便凭据泄露，也无法创建或破坏服务。

## 实现

把端点实现在 Cloud API 上，意味着实现依然简单。Cloud API 本来就掌握每个实例的状态，因此可以对空闲实例不发出请求。假设实例正在运行，请求会以一个权限范围受限的特定用户发出。在判断实例是否该空闲时，来自该用户的请求随后会被数据面忽略。

### 高效的指标采集

剩下的就是把合适的 system 表查询构造出来。鉴于我们预期用户关注的指标分散在许多 system 表里，最终的查询相当复杂，开销也相当可观。为了避免每次请求都触发这条查询，我们利用了最近发布的一个 [ClickHouse 特性：可刷新物化视图（Refreshable Materialized Views）](https://clickhouse.com/blog/clickhouse-release-23-12#refreshable-materialized-views)。

该视图会周期性地（目前是每分钟一次）执行查询，把结果写入目标表 `system.custom_metrics`，并原子地替换其当前行。这张目标表只保存结果集，使用 Memory 引擎，能被 Cloud API 高效查询。给好奇的读者，下面给出这张表和该视图的一个示例：

```sql
CREATE TABLE system.custom_metrics
(
	`name` String,
	`value` Float64,
	`help` String,
	`labels` Map(String, String),
	`type` String
)
ENGINE = Memory
```

```sql
CREATE MATERIALIZED VIEW system.custom_metrics_refresher
REFRESH EVERY 1 MINUTE TO system.custom_metrics
(
	`name` String,
	`value` Nullable(Float64),
	`help` String,
	`labels` Map(String, String),
	`type` String
)
AS SELECT
	concat('ClickHouse_', event) AS name,
	toFloat64(value) AS value,
	description AS help,
	map('hostname', hostName(), 'table', 'system.events') AS labels,
	'counter' AS type
FROM system.events
UNION ALL
//other metrics
```

有了这个方案，物化视图的刷新频率就决定了查询被执行得有多频繁，默认保证它最多每 60 秒跑一次。这同时还能防止某个行为异常或配置错误的 agent 给服务施加查询压力、白白占用计算资源。

{{< figure src="/images/posts/clickhouse/blog-0242-clickhouse-cloud-now-supports-prometheus-monitoring/01-flow.svg" caption="指标采集链路：分散在 system 表里的指标由 Refreshable Materialized View 每分钟聚合一次写入 Memory 表，Cloud API 端点只读这张小表，因此抓取频率再高也不会压到实例。" >}}

## 使用该端点

要使用该端点，你需要先在 ClickHouse Cloud 中创建一个 API Key。过程如下所示：

![prometheus_02.gif](https://clickhouse.com/uploads/prometheus_02_161cd4ae79.gif)

端点就绪后，查询它需要先拿到 organization 和 instance id。

![prometheus_03.gif](https://cms.clickhouse-dev.com:1337/uploads/prometheus_03_1630d99c09.gif)

拿到这些，你就可以发一个简单的 HTTP 请求：

```bash
export KEY_SECRET=<key_secret>
export KEY_ID=<key_id>
export ORG_ID=<org id>
export INSTANCE_ID=<instance id>
curl --silent --user $KEY_ID:$KEY_SECRET https://api.control-plane.clickhouse-staging.com/v1/organizations/$ORG_ID/services/$INSTANCE_ID/prometheus

…
# HELP ClickHouse_ServiceInfo Information about service, including cluster status and ClickHouse version
# TYPE ClickHouse_ServiceInfo untyped
ClickHouse_ServiceInfo{clickhouse_org="c2ba4799-a76e-456f-a71a-b021b1fafe60",clickhouse_service="12f4a114-9746-4a75-9ce5-161ec3a73c4c",clickhouse_service_name="test service",clickhouse_cluster_status="running",clickhouse_version="24.5",scrape="full"} 1

# HELP ClickHouseProfileEvents_Query Number of queries to be interpreted and potentially executed. Does not include queries that failed to parse or were rejected due to AST size limits, quota limits or limits on the number of simultaneously running queries. May include internal queries initiated by ClickHouse itself. Does not count subqueries.
# TYPE ClickHouseProfileEvents_Query counter
ClickHouseProfileEvents_Query{clickhouse_org="c2ba4799-a76e-456f-a71a-b021b1fafe60",clickhouse_service="12f4a114-9746-4a75-9ce5-161ec3a73c4c",clickhouse_service_name="test service",hostname="c-cream-ma-20-server-3vd2ehh-0",instance="c-cream-ma-20-server-3vd2ehh-0",table="system.events"} 6

# HELP ClickHouseProfileEvents_QueriesWithSubqueries Count queries with all subqueries
# TYPE ClickHouseProfileEvents_QueriesWithSubqueries counter
ClickHouseProfileEvents_QueriesWithSubqueries{clickhouse_org="c2ba4799-a76e-456f-a71a-b021b1fafe60",clickhouse_service="12f4a114-9746-4a75-9ce5-161ec3a73c4c",clickhouse_service_name="test service",hostname="c-cream-ma-20-server-3vd2ehh-0",instance="c-cream-ma-20-server-3vd2ehh-0",table="system.events"} 230

# HELP ClickHouseProfileEvents_SelectQueriesWithSubqueries Count SELECT queries with all subqueries
# TYPE ClickHouseProfileEvents_SelectQueriesWithSubqueries counter
ClickHouseProfileEvents_SelectQueriesWithSubqueries{clickhouse_org="c2ba4799-a76e-456f-a71a-b021b1fafe60",clickhouse_service="12f4a114-9746-4a75-9ce5-161ec3a73c4c",clickhouse_service_name="test service",hostname="c-cream-ma-20-server-3vd2ehh-0",instance="c-cream-ma-20-server-3vd2ehh-0",table="system.events"} 224

# HELP ClickHouseProfileEvents_FileOpen Number of files opened.
# TYPE ClickHouseProfileEvents_FileOpen counter
ClickHouseProfileEvents_FileOpen{clickhouse_org="c2ba4799-a76e-456f-a71a-b021b1fafe60",clickhouse_service="12f4a114-9746-4a75-9ce5-161ec3a73c4c",clickhouse_service_name="test service",hostname="c-cream-ma-20-server-3vd2ehh-0",instance="c-cream-ma-20-server-3vd2ehh-0",table="system.events"} 4157

# HELP ClickHouseProfileEvents_Seek Number of times the 'lseek' function was called.
# TYPE ClickHouseProfileEvents_Seek counter
ClickHouseProfileEvents_Seek{clickhouse_org="c2ba4799-a76e-456f-a71a-b021b1fafe60",clickhouse_service="12f4a114-9746-4a75-9ce5-161ec3a73c4c",clickhouse_service_name="test service",hostname="c-cream-ma-20-server-3vd2ehh-0",instance="c-cream-ma-20-server-3vd2ehh-0",table="system.events"} 1840
…
```

ClickHouse Cloud 的 Prometheus 端点暴露的指标集合，与[原生的 ClickHouse Prometheus 端点](https://clickhouse.com/docs/en/operations/server-configuration-parameters/settings#prometheus)相同。上面只是所采集指标的一小部分样本——我们目前暴露了 1000 多个我们认为对监控 ClickHouse 有用的指标。你可以到 ClickHouse 文档里查看具体暴露了哪些指标。

如果有你需要监控 ClickHouse Cloud、而我们尚未提供的指标，请告诉我们！

如果实例处于空闲状态，响应会这样表明：

```bash
# HELP ClickHouse_ServiceInfo Information about service, including cluster status and ClickHouse version
# TYPE ClickHouse_ServiceInfo untyped
ClickHouse_ServiceInfo{clickhouse_org="c2ba4799-a76e-456f-a71a-b021b1fafe60",clickhouse_service="12f4a114-9746-4a75-9ce5-161ec3a73c4c",clickhouse_service_name="test service",clickhouse_cluster_status="idle",clickhouse_version="24.5",scrape="full"}
```

## Prometheus 示例

要安装 Prometheus，可以按照官方的 Prometheus [指南](https://prometheus.io/docs/prometheus/latest/installation/)操作。

下面是一个为 ClickHouse Cloud 配置 Prometheus 抓取任务的简单示例。你需要从前面的步骤里拿到 `<ORG_ID>`、`<INSTANCE_ID>`、`<KEY_ID>` 和 `<KEY_SECRET>`。注意 `honor_labels` 这个配置参数——必须把它设为 `true`，`instance` 标签才会被正确填充。

```yaml
global:
  scrape_interval: 15s
scrape_configs:
  - job_name: "prometheus"
    static_configs:
    - targets: ["localhost:9090"]
  - job_name: "clickhouse"
    static_configs:
      - targets: ["api.clickhouse.cloud"]
    scheme: https
    metrics_path: "/v1/organizations/<ORG_ID>/services/<INSTANCE_ID>/prometheus"
    basic_auth:
      username: <KEY_ID>
      password: <KEY_SECRET>
    honor_labels: true
```

## Datadog 示例

你可以使用 Datadog Agent 和 [OpenMetrics 集成来采集指标](https://docs.datadoghq.com/integrations/guide/prometheus-host-collection/)，数据源就是 ClickHouse Cloud 端点。下面是为该 agent 准备的一个简单配置示例。

```yaml
init_config:

instances:
   - openmetrics_endpoint: 'https://api.control-plane.clickhouse.com/v1/organizations/97a33bdb-4db3-4067-b14f-ce40f621aae1/services/f7fefb6e-41a5-48fa-9f5f-deaaa442d5d8/prometheus'
     namespace: 'clickhouse'
     metrics:
         - '^ClickHouse_.*'
     username: username
     password: password
```

下面展示的是用该 agent 采集的指标监控 ClickHouse 上一个大写入负载的情况：

![prometheus_04.png](https://clickhouse.com/uploads/prometheus_04_f635fe5b64.png)

关于与 Datadog、Grafana 集成的完整指南，可以查阅[我们的文档](https://clickhouse.com/docs/en/integrations/prometheus)。

## 结论

Prometheus 集成的发布，让用户可以用自己最爱的可观测性工具监控 ClickHouse Cloud。指标集合代表的是我们认为对监控 ClickHouse 有用的那些；我们预期这个集合还会扩充，也欢迎用户指出他们认为缺失的指标，或提出其他集成需求，以便扩展和定制这些指标！

> 💡 **译注**：这里的关键取舍是「谁来承担查询成本」。把 Prometheus 端点实现在数据库里，最直觉但最糟：每次抓取都要跑一遍跨多张 system 表的聚合，还必然让实例脱离空闲。把端点提到控制面、把昂贵的聚合交给每分钟刷新一次的 Refreshable Materialized View，等价于把「抓取频率」和「查询频率」解耦——抓取得再密，实例上的查询永远只有每分钟一次，而且空闲实例根本不会被这个请求唤醒。代价是指标最多有一分钟延迟，对于监控大盘这类场景完全可以接受。

## 总结

- **能力**：ClickHouse Cloud 已 GA 一个 Prometheus 兼容端点，暴露 1000 多个指标，与自建版原生端点同源，可直接接 Grafana、Datadog、Prometheus 等工具。
- **位置很重要**：端点挂在 **Cloud API** 而非实例上，用组织级 API Key（Developer 权限足够）做 Basic Auth，不需要在实例内建用户、也不需要写 SQL。
- **休眠不被打断**：实例 idle 时只返回一条 `ClickHouse_ServiceInfo` 并把 `clickhouse_cluster_status` 标为 `idle`；该端点发的请求不计入空闲判定，因此监控与省钱不再冲突。
- **性能靠物化视图**：`system.custom_metrics_refresher` 以 `REFRESH EVERY 1 MINUTE` 把结果写进 Memory 引擎的 `system.custom_metrics`，把重查询限制在每分钟一次，同时防住失控 agent 的查询压力。
- **落地两个坑**：Prometheus 抓取配置必须写 `honor_labels: true`，否则 `instance` 标签不对；别忘了 API Key 要发给 agent，而不是让 agent 直连数据库。
