# 数据库可观测性：OpenTelemetry 语义约定如何提升跨信号的一致性

> 原文标题：Database observability: How OpenTelemetry semantic conventions improve consistency across signals
> 原文链接：https://grafana.com/blog/database-observability-how-opentelemetry-semantic-conventions-improve-consistency-across-signals/
> 发布日期：2025-06-07

---


## 核心要点

- 如果并非所有数据库都支持某个属性，这个属性是否应该存在？
- 它意味着你用于数据库可观测性的 span 名、指标与属性不再是移动靶
- 默认情况下，任何敏感数据都不会被发送
- 你必须显式选择加入，才会包含原始查询数据——而该特性仍在最终定稿中
- 哪些操作（select、insert、delete）最慢

## 导读

数据库是现代系统的关键组成部分，这意味着数据库可观测性也极其重要。然而，收集数据库相关信息可能很复杂、多变，且难以用一致的方式插桩。（全文分 6 个小节展开。）

---

OpenTelemetry 正在帮助改变这一点，而让它奏效的最重要方面之一，是一套称为**语义约定（semantic conventions）**的共享规则。这些约定听起来很抽象，但它们实际上是跨可观测性信号保持清晰与一致的基石。它们告诉我们如何命名事物、该期望什么类型的数据，以及如何确保这些信号放在一起能说得通——无论你用什么语言或工具。

本文基于[我最近在 KubeCon 的演讲](https://www.youtube.com/watch?v=Rf9NceXXRuw)，将深入探讨语义约定在提升数据库可观测性中的作用，并重点介绍我们近期把 OpenTelemetry 数据库语义约定推进到 **stable** 的工作——其中也包括我自己创建原型、协助定义的工作。这类工作未必总能获得关注，但对任何在规模化环境构建或监控系统的人来说都是大事。

## 什么是 OpenTelemetry 语义约定，为什么重要？

在 OpenTelemetry 中，语义约定定义了如何命名 span、指标与属性。可以把它们想成一种共享语言。没有它，两个团队可能测量同样的东西——比如数据库查询时长——却用完全不同的名字（例如 `statement.duration` 与 `query.time`）。这让用户困惑、难以处理，更难跨系统可视化或聚合。

当我们对语义约定达成一致，就消除了这种混乱。所有人都在同一页上，无论语言、库还是数据库。这也正是我们一直努力把 OpenTelemetry 中的数据库语义约定推进到 stable 状态的原因。

## 标准化数据库可观测性的挑战

创建这些约定不是一件快速的事。我们试图以一种能跨所有数据库——从 Postgres、MySQL 到 NoSQL——以及所有语言都能工作的方式来定义东西。例如，该叫 `table` 还是 `collection`？如果并非所有数据库都支持某个属性，这个属性是否应该存在？

即便是 `rows_returned` 这样简单的字段也不那么直接。我们返回的是缓冲区中的行数，还是理论上可获取的总数？如果查询是惰性加载的、或者分页的呢？我们甚至有为这种情况定义事件吗？

这是在**足够具体**与**足够灵活以支撑所有后端**之间的微妙平衡。而且没错，有时要花上几个月才能把所有边界情况理清。

但我们已经取得了巨大进展。

## 让 OpenTelemetry 数据库约定稳定下来

我们最近把数据库语义约定标记为 [stable](https://github.com/open-telemetry/semantic-conventions/pull/2199)。

这意义重大。它意味着你用于数据库可观测性的 span 名、指标与属性不再是移动靶。它给了开发者、厂商与用户信心，愿意围绕它们投入构建工具与插桩。

包含哪些内容？

- Client span
- 指标
- 厂商特定属性

这些约定甚至包含关于脱敏（sanitization）与查询摘要（query summarization）的指引，因为隐私很重要。默认情况下，任何敏感数据都不会被发送。你必须显式选择加入，才会包含原始查询数据——而该特性仍在最终定稿中。

## 如何用 OpenTelemetry 给一个简单应用插桩，并在 Grafana 中可视化

为了展示在实践中使用 OpenTelemetry 语义约定是什么样子，我们来看一个例子：React（前端）、[Node.js](http://node.js)（后端，也是我们要插桩的部分）与一个 Postgres 数据库。目标是自动生成丰富、有意义的遥测数据，而无需为每条查询手工插桩。

> 注意：本文聚焦后端，但前端以及所有其它内容都可以在[这里](https://github.com/maryliag/blog-examples/tree/main/otel-database)找到。

后端设置方式如下：

**1. 建立数据库调用**

创建一个名为 `database.js` 的文件，其中包含连接数据库的函数，以及前端会用到的其它函数（`get`、`add` 与 `remove user`）：

```javascript
const { Pool: PGPool } = require("pg");
const { v4: uuidv4 } = require("uuid");

function startPsql() {
	const pool = new PGPool({
		user: "username",
		password: "admin",
		host: "localhost",
		port: 5432, // default Postgres port
		database: "db_name",
	});
	return pool;
}

const getUsers = async (pgPool) => {
	const queryText = "SELECT user_id, first_name, last_name, email FROM users";
	return pgPool.query(queryText);
};

const addUser = (pgPool, firstName, lastName, email) => {
	const userID = uuidv4();
	const queryText =
		"INSERT INTO users (user_id, first_name, last_name, email) VALUES ($1, $2, $3, $4)";
	return pgPool.query(queryText, [userID, firstName, lastName, email]);
};

const removeUser = (pgPool, userID) => {
	const queryText = `DELETE FROM users where user_id=\'${userID}\'`;
	return pgPool.query(queryText);
};

exports.startPsql = startPsql;
exports.getUsers = getUsers;
exports.addUser = addUser;
exports.removeUser = removeUser;
```

**2. 为数据库调用创建路由**

在 `index.js` 文件中，为数据库文件里的函数添加路由：

```javascript
const express = require("express");
const db = require("./database");

const app = express();
const PORT = 3030;
const pgPool = db.startPsql();

app.get("/users", async (req, res) => {
	res.header("Access-Control-Allow-Origin", "*");
	try {
		const dbRes = await db.getUsers(pgPool);
		res.send(dbRes.rows);
	} catch (e) {
		console.error(e);
		res.status(500);
		res.send({ error: e });
	}
});

app.post("/add", (req, res) => {
	res.header("Access-Control-Allow-Origin", "*");
	var users = db.addUser(
		pgPool,
		req.query["first_name"],
		req.query["last_name"],
		req.query["email"]
	);
	res.send(users);
});

app.post("/remove", (req, res) => {
	res.header("Access-Control-Allow-Origin", "*");
	var users = db.removeUser(pgPool, req.query["userID"]);
	res.send(users);
});

app.listen(PORT, () =>
	console.log(`Server running on port: http://localhost:${PORT}`)
);
```

**3. 安装 OpenTelemetry 依赖**

安装 SDK 相关依赖，以及 `instrumentation-pg`（因为我们用的是 Postgres）：

```bash
npm install @opentelemetry/api \
            @opentelemetry/auto-instrumentations-node \
            @opentelemetry/sdk-node \
 @opentelemetry/sdk-metrics \
            @opentelemetry/exporter-metrics-otlp-http \
            @opentelemetry/exporter-trace-otlp-http \
            @opentelemetry/instrumentation-pg
```

**4. 配置 OpenTelemetry**

在一个新文件（例如 `instrumentation.js`）中，用 OTLP exporter 与自动插桩配置 OpenTelemetry SDK：

```javascript
const { NodeSDK } = require("@opentelemetry/sdk-node");
const { PeriodicExportingMetricReader } = require("@opentelemetry/sdk-metrics");
const {
	OTLPMetricExporter,
} = require("@opentelemetry/exporter-metrics-otlp-http");
const {
	OTLPTraceExporter,
} = require("@opentelemetry/exporter-trace-otlp-http");
const { PgInstrumentation } = require("@opentelemetry/instrumentation-pg");
const {
	getNodeAutoInstrumentations,
} = require("@opentelemetry/auto-instrumentations-node");

const sdk = new NodeSDK({
	traceExporter: new OTLPTraceExporter(),
	metricReader: new PeriodicExportingMetricReader({
		exporter: new OTLPMetricExporter(),
	}),
	instrumentations: [new PgInstrumentation(), getNodeAutoInstrumentations()],
});

sdk.start();
```

> 注意：本例使用自动插桩，它已经包含 `PgInstrumentation`，所以不必额外初始化。我加上它是为了明确初始化发生在哪里，也作为不使用自动插桩时该怎么做的示例。

**5. 添加环境变量**

添加连接 Grafana 实例所需的环境变量：

```bash
export OTEL_EXPORTER_OTLP_PROTOCOL="http/protobuf"
export OTEL_EXPORTER_OTLP_ENDPOINT="https://otlp-gateway-prod-us-east-0.grafana.net/otlp"
export OTEL_EXPORTER_OTLP_HEADERS="Authorization=Basic O...="
export OTEL_SERVICE_NAME="user-crud-backend"
```

**6. 重启应用**

启动应用之前，确保通过 require `instrumentation.js` 文件来完成初始化，例如：

```bash
node --require ./instrumentation.js index.js
```

**7. 产生数据**

应用运行后，回到 UI 刷新几次、添加或删除几个用户，以产生遥测数据。

**8. 可视化数据**

进入我们的 Grafana 实例查看数据。

### Trace 与 span

要查看数据，登录 Grafana Cloud（如果你还没有账号，可以[今天注册一个永久免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)），选择 [Application Observability](https://grafana.com/products/cloud/application-observability?pg=blog&plcmt=body-txt/)，然后用第 5 步中选择的 service name 进入你的应用；它会打开你服务的 Overview 页面。你可以切到 Traces 标签，其中会显示所有 Trace 的列表。

选中任意一条，你可以看到组成它的各个 span。

请特别注意上图中最后两个 span。它们是与数据库交互产生的 span：连接与 SELECT 查询。

你也可以点击 span，它会打开详情，包括其属性，如下图所示。

### 指标

现在切到 "Explore Metrics" 页面，选择指标 `db_client_operation_duration_seconds`，它会显示对应的图表。由于该指标带有属性，我们还可以按属性做拆解，例如按 operation type 属性的每个值各画一条。

借助 OpenTelemetry 与 Postgres 插桩，我们以极少的配置就加上了追踪与指标。随后可以直接在 Grafana 中看到：

- 每条查询花了多长时间
- 哪些操作（`select`、`insert`、`delete`）最慢
- 每个数据库动作的 span 与指标属性

这类可见性对性能调优、成本分析，甚至评估不同数据库、ORM 或查询改动都极有价值。仅仅对比 schema 变更前后的时长，你就能验证索引是否真的起了作用。

而最棒的部分是？多亏了语义约定，这一切都是一致的。所以如果我从 Postgres 换到 MySQL，或从 Node 换到 Java，数据的核心结构保持不变。

## OpenTelemetry 与数据库插桩的下一步

目前完成 stable 的是 span、 "duration" 指标及它们各自的属性，覆盖这些数据库：MariaDB、Microsoft SQL Server、MySQL 与 PostgreSQL。这意味着其它数据库与指标仍标记为开发中。

要把剩余条目标记为 stable，我们需要社区与数据库厂商的帮助，以便为它们做出正确的原型，遵循既有语义约定以确保一切可用、或确定是否需要调整。

在稳定化阶段，已经为不同 SDK 做了一些原型，现在我们需要为所有剩余 SDK 语言完成实现。

如果你在用 OpenTelemetry——太好了！试试数据库插桩并告诉我们哪些有用、哪些没用。边界情况、古怪的 DB 行为、令人意外的表现——我们全都想听。你可以通过 [OpenTelemetry Slack 频道](https://opentelemetry.io/community/end-user/slack-channel/)联系我们，或向你所用组件的 [OpenTelemetry 仓库](https://github.com/orgs/open-telemetry/repositories)提交 issue。

如果你有兴趣贡献，那就更好了！作为负责贡献者体验的 maintainer，我总是乐于帮助新人上手。

我们在构建一些真正强大的东西，但无法独自完成。

## Grafana Labs 如何为 OpenTelemetry 与数据库可观测性做贡献

在 Grafana Labs，我们深度投入到让可观测性更易得、更一致、更可行动这件事上——而 OpenTelemetry 在这一使命中扮演关键角色。我们的工程师积极参与 OpenTelemetry 社区，为语义约定的规范与实现做贡献，包括帮助定义与精炼稳定、厂商中立的标准，让用户能一次插桩（其中包括数据库工作负载）并在任何地方可视化数据。

我们也在自己的产品中应用这些标准。例如我们的分布式追踪后端 Grafana Tempo 完全兼容 OpenTelemetry，开箱即支持数据库相关属性。支持指标的 Grafana Mimir 也是如此。

通过让我们的可观测性栈与 OpenTelemetry 语义约定对齐——并帮助塑造这些约定——我们致力于降低插桩的复杂度，并改善开发者、SRE 与平台团队的端到端体验。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

下图示意语义约定在"应用 → OTel SDK → 后端"链路中如何保证命名一致：

```
 应用代码（Node.js）                  OTel SDK / 插桩                后端 + 视图
 ┌────────────────────┐          ┌───────────────────────┐      ┌──────────────────┐
 │ pgPool.query(...)  │          │ instrumentation-pg    │      │ Grafana Tempo    │
 │   SELECT / INSERT  │─────────▶│  自动生成 span        │─────▶│  span 属性       │
 │   DELETE           │          │                       │      │  db.system       │
 └────────────────────┘          │ 按 SemConv 命名：      │      │  db.operation    │
                                 │  · db.system.name     │      │  db.namespace    │
                                 │  · db.operation.name  │      ├──────────────────┤
                                 │  · db.namespace       │      │ Grafana Mimir    │
                                 │  · server.address     │─────▶│  db_client_      │
                                 │                       │      │  operation_      │
                                 │ 指标：                │      │  duration_seconds│
                                 │  db_client_operation_ │      │                  │
                                 │   duration_seconds    │      │ 按 operation 拆解│
                                 └───────────────────────┘      └──────────────────┘
                                            │
                                            ▼
                              ┌──────────────────────────────┐
                              │ 换语言/换库时：              │
                              │  Node → Java、PG → MySQL      │
                              │  → 属性名不变，查询与        │
                              │    dashboard 无需重写        │
                              └──────────────────────────────┘
```

> 💡 **译注**：语义约定的价值在这里体现得很具体：`db_client_operation_duration_seconds` 这类名字是**规范固定**的，所以 dashboard、告警、聚合查询都不必随语言或数据库变化而重写。这正是"一次插桩、处处可用"的实际含义——不是不用改代码，而是**不用改查询与可视化**。

> 💡 **译注**：`rows_returned` 的争议很能说明标准化的难点：同一个字段名，不同数据库、不同驱动、惰性加载与分页场景下语义可能完全不同。语义约定必须选择**一个能被普遍定义的语义**（比如"已实际取回的行数"），并明确排除掉无法统一的部分，否则"标准"反而会成为误导。

> 💡 **译注**：注意"默认不发送敏感数据"这条。数据库 span 天然会碰到 SQL 语句，而 SQL 里可能含有用户数据。所以规范把"原始查询文本"设计成**必须显式 opt-in** 才采集，并给脱敏与查询摘要（把字面量替换为占位符）提供指引。这是安全默认值（secure by default）在遥测领域的典型应用。

> 💡 **译注**：stable 的覆盖面需要看清：文中明确只稳定了 **client span + duration 指标 + 部分厂商特定属性**，且数据库仅限 MariaDB、SQL Server、MySQL、PostgreSQL。其它数据库、其它指标（如连接池指标）仍在开发中。落地时若发现某属性"没按预期出现"，很可能是它还没进入 stable 范围，而不是插桩写错了。

---

## 总结

**关键结论**

- 如果并非所有数据库都支持某个属性，这个属性是否应该存在？
- 它意味着你用于数据库可观测性的 span 名、指标与属性不再是移动靶
- 默认情况下，任何敏感数据都不会被发送

**行文脉络**

- 什么是 OpenTelemetry 语义约定，为什么重要？
- 标准化数据库可观测性的挑战
- 让 OpenTelemetry 数据库约定稳定下来
- 如何用 OpenTelemetry 给一个简单应用插桩，并在 Grafana 中可视化
- OpenTelemetry 与数据库插桩的下一步
- Grafana Labs 如何为 OpenTelemetry 与数据库可观测性做贡献

*（本段由正文结构与核心要点自动整理。）*
