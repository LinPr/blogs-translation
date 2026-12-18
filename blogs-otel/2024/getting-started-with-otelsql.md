# otelsql 入门：Go SQL 的 OpenTelemetry 插桩

> 原文标题：Getting started with otelsql, the OpenTelemetry instrumentation for Go SQL
> 原文链接：https://opentelemetry.io/blog/2024/getting-started-with-otelsql/
> 发布日期：文中未注明

---

## 核心要点

- otelsql 采用包装器模式，拦截所有 database/sql 操作并生成遥测数据，对应用代码透明
- 支持多种初始化方式（Open/OpenDB/Register/WrapDriver）以适配不同数据库驱动和 ORM 框架
- 只要数据库驱动基于 database/sql 且支持 context，otelsql 就能正常工作

## 导读

[otelsql](https://github.com/XSAM/otelsql) 是 Go 编程语言 [`database/sql`](https://pkg.go.dev/database/sql) 库的一个插桩库（Instrumentation Library）。它在应用与数据库交互时生成 traces 和 metrics。通过这种方式，该库让你能够识别 SQL 查询中可能影响应用性能的错误或变慢。（全文分 6 个小节展开。）

---

[otelsql](https://github.com/XSAM/otelsql) 是 Go 编程语言
[`database/sql`](https://pkg.go.dev/database/sql) 库的一个插桩库（Instrumentation Library）。它在应用与数据库交互时生成 traces 和 metrics。通过这种方式，该库让你能够识别 SQL 查询中可能影响应用性能的错误或变慢。

让我们深入了解如何使用这个库吧！

## 入门

otelsql 是 `database/sql` 接口的一个包装层。当用户使用被包装的数据库接口时，otelsql 生成遥测数据，并把操作传递给底层数据库。

> 💡 **译注**：`database/sql` 在 Go 里是一层抽象，具体数据库驱动以 `driver.Driver` 的形式注册进来，所以插桩只需替换「返回 `*sql.DB` 的那一步」，就能拦到应用的每一次查询而不用改业务代码。这也解释了 otelsql 为何能同时适配 MySQL、Postgres 和 ent 这类 ORM：它拦的不是某个驱动的私有 API，而是所有驱动都必须经过的公共入口。

在以下示例中，你将使用
[Docker Compose](https://docs.docker.com/compose/)
运行 otelsql 仓库中的 otel-collector 示例。该示例使用一个带 otelsql 插桩的 MySQL 客户端。它生成的遥测数据将被推送到 OpenTelemetry Collector，然后在 Jaeger 上展示 trace 数据，在 Prometheus 服务器上展示 metrics 数据。

数据流如下：

```mermaid
flowchart LR;
    A[MySQL client]-->B[OpenTelemetry Collector];
    B-->C["Jaeger (trace)"];
    B-->D["Prometheus (metrics)"];
```

用 ASCII 示意如下：

```
        MySQL 客户端            OpenTelemetry Collector              后端
        ┌──────────┐    OTLP    ┌──────────────────────┐   OTLP HTTP ┌────────────┐
        │ 应用 +   │───────────▶│ otlp receiver        │────────────▶│ Jaeger     │
        │ otelsql  │            │ → batch processor    │             │ (traces)   │
        │ 插桩     │            │ → prometheus exporter│             └────────────┘
        └──────────┘            │ → otlp exporter      │   HTTP scrape ┌────────────┐
                                └──────────────────────┘─────────────▶│ Prometheus │
                                                                     │ (metrics)  │
                                                                     └────────────┘
```

让我们在这里克隆 otelsql 仓库，运行示例，并查看最重要的几行代码。

```sh
git clone https://github.com/XSAM/otelsql.git
```

在 otelsql 目录中，你还可以将 git tag 切换到 `v0.29.0`（撰写本文时的最新 tag），以确保示例可运行，因为未来运行示例的步骤可能会变化。

```sh
git checkout tags/v0.29.0
```

进入 otel-collector 示例目录并启动所有服务。

```sh
cd example/otel-collector
docker compose up -d
```

构建镜像并运行服务后，让我们查看服务日志以确保 SQL 客户端已完成。

```sh
docker compose logs client
```

然后，我们可以在 [localhost:16686](http://localhost:16686) 访问 Jaeger UI，在 [localhost:9090](http://localhost:9090) 访问 Prometheus UI 查看结果。

这里我们在 Jaeger 上查看 trace 图。我们可以看到每个与数据库操作的耗时和参数。

![Jaeger UI 示例](https://opentelemetry.io/blog/2024/getting-started-with-otelsql/jaeger-example.png)

这里我们在 Prometheus 上查看 `db_sql_latency_milliseconds_sum` 指标。

![Prometheus UI 示例](https://opentelemetry.io/blog/2024/getting-started-with-otelsql/prometheus-example.png)

更多 otelsql 生成的 metrics 选项可在
[otelsql 文档](https://github.com/XSAM/otelsql/blob/60175c288b74731b8f4b70d909c295efe7c2cc98/README.md?from_branch=main#metric-instruments)
中找到。

## 理解示例

让我们先看看 `docker-compose.yaml` 文件。

```yaml
version: '3.9'
services:
  mysql:
    image: mysql:8.3
    environment:
      - MYSQL_ROOT_PASSWORD=otel_password
      - MYSQL_DATABASE=db
    healthcheck:
      test:
        mysqladmin ping -h 127.0.0.1 -u root --password=$$MYSQL_ROOT_PASSWORD
      start_period: 5s
      interval: 5s
      timeout: 5s
      retries: 10

  otel-collector:
    image: otel/opentelemetry-collector-contrib:0.91.0
    command: ['--config=/etc/otel-collector.yaml']
    volumes:
      - ./otel-collector.yaml:/etc/otel-collector.yaml
    depends_on:
      - jaeger

  prometheus:
    image: prom/prometheus:v2.45.2
    volumes:
      - ./prometheus.yaml:/etc/prometheus/prometheus.yml
    ports:
      - 9090:9090
    depends_on:
      - otel-collector

  jaeger:
    image: jaegertracing/all-in-one:1.52
    ports:
      - 16686:16686

  client:
    build:
      dockerfile: $PWD/Dockerfile
      context: ../..
    depends_on:
      mysql:
        condition: service_healthy
```

这个 Docker compose 文件包含五个服务。`client` 服务是从 Dockerfile 构建的 MySQL 客户端，源代码是示例目录中的 main.go。`client` 服务在 `mysql` 服务启动后运行。然后它初始化 OpenTelemetry 客户端和 otelsql 插桩，向 `mysql` 服务发起 SQL 查询，并通过
[OpenTelemetry Protocol (OTLP)](https://opentelemetry.io/docs/specs/otel/protocol/)
把 metrics 和 trace 数据发送到 `otel-collector` 服务。

收到数据后，`otel-collector` 服务转换数据格式，把 metrics 数据发送到 `prometheus` 服务，把 trace 数据发送到 `jaeger` 服务。

让我们查看 `main.go`，看看 `client` 服务中发生了什么。这是 main 函数。

```go
func main() {
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt)
	defer cancel()

	conn, err := initConn(ctx)
	if err != nil {
		log.Fatal(err)
	}

	shutdownTracerProvider, err := initTracerProvider(ctx, conn)
	if err != nil {
		log.Fatal(err)
	}
	defer func() {
		if err := shutdownTracerProvider(ctx); err != nil {
			log.Fatalf("failed to shutdown TracerProvider: %s", err)
		}
	}()

	shutdownMeterProvider, err := initMeterProvider(ctx, conn)
	if err != nil {
		log.Fatal(err)
	}
	defer func() {
		if err := shutdownMeterProvider(ctx); err != nil {
			log.Fatalf("failed to shutdown MeterProvider: %s", err)
		}
	}()

	db := connectDB()
	defer db.Close()

	err = runSQLQuery(ctx, db)
	if err != nil {
		log.Fatal(err)
	}

	fmt.Println("Example finished")
}
```

这个 `main` 函数非常直观。它初始化与 `otel-collector` 服务的连接，该连接被 tracer provider 和 meter provider 使用。然后它用该 `connection` 和一个 shutdown 方法配置 tracer provider 和 meter provider，确保遥测数据能在应用退出前正确推送到 `otel-collector` 服务。设置完 OpenTelemetry 客户端后，它调用 `connectDB` 方法使用 otelsql 库与 MySQL 数据库交互。让我们看看这里的细节。

```go
func connectDB() *sql.DB {
	// Connect to database
	db, err := otelsql.Open("mysql", mysqlDSN, otelsql.WithAttributes(
		semconv.DBSystemMySQL,
	))
	if err != nil {
		log.Fatal(err)
	}

	// Register DB stats to meter
	err = otelsql.RegisterDBStatsMetrics(db, otelsql.WithAttributes(
		semconv.DBSystemMySQL,
	))
	if err != nil {
		log.Fatal(err)
	}
	return db
}
```

我们没有使用 Go 提供的
[`sql.Open`](https://pkg.go.dev/database/sql#Open) 方法，而是使用
[`otelsql.Open`](https://pkg.go.dev/github.com/XSAM/otelsql#Open) 创建一个
[`sql.DB`](https://pkg.go.dev/database/sql#DB) 实例。`otelsql.Open` 返回的 `sql.DB` 实例是一个包装器，它把所有 DB 操作转移并插桩到底层的 `sql.DB` 实例（由 `sql.Open` 创建）。当用户用这个包装器发送 SQL 查询时，`otelsql` 可以看到查询并使用 OpenTelemetry 客户端生成遥测数据。

除了 `otelsql.Open`，`otelsql` 还提供三种初始化插桩的方式：`otelsql.OpenDB`、`otelsql.Register` 和 `otelsql.WrapDriver`。这些额外方法覆盖不同用例，因为某些数据库驱动或框架不提供直接创建 `sql.DB` 的方式。有时你可能需要用这些额外方法手动创建 `sql.DB` 并把它推给那些数据库驱动。你可以查看
[otelsql 文档中的示例](https://pkg.go.dev/github.com/XSAM/otelsql#pkg-examples)
了解如何使用这些方法。

继续，我们使用 `otelsql.RegisterDBStatsMetrics` 注册来自 `sql.DBStats` 的 metrics 数据。metrics 记录过程在后台运行，注册后按需更新 metric 值，所以我们无需为它单独创建线程。

有了被 `otelsql` 包装的 `sql.DB` 后，我们就可以用它来执行查询了。

```go
func runSQLQuery(ctx context.Context, db *sql.DB) error {
	// Create a parent span (Optional)
	tracer := otel.GetTracerProvider()
	ctx, span := tracer.Tracer(instrumentationName).Start(ctx, "example")
	defer span.End()

	err := query(ctx, db)
	if err != nil {
		span.RecordError(err)
		return err
	}
	return nil
}

func query(ctx context.Context, db *sql.DB) error {
	// Make a query
	rows, err := db.QueryContext(ctx, `SELECT CURRENT_TIMESTAMP`)
	if err != nil {
		return err
	}
	defer rows.Close()

	var currentTime time.Time
	for rows.Next() {
		err = rows.Scan(&currentTime)
		if err != nil {
			return err
		}
	}
	fmt.Println(currentTime)
	return nil
}
```

这个 `runSQLQuery` 方法先创建一个父 span（这是一个可选步骤，它让查询 span 有一个父 span，在 trace 图上看起来更美观），然后从 MySQL 数据库查询当前时间戳。

此方法结束后，`client` 应用完成并退出。它们是理解示例最重要的几行代码。

## 把示例当作试验场

理解示例后，我们可以把它当作试验场，让它稍微复杂一点，看看在真实场景中会如何使用。

用以下代码替换示例中的 `runSQLQuery` 方法。

```go
func runSQLQuery(ctx context.Context, db *sql.DB) error {
    // Create a parent span (Optional)
    tracer := otel.GetTracerProvider()
    ctx, span := tracer.Tracer(instrumentationName).Start(ctx, "example")
    defer span.End()

    runSlowSQLQuery(ctx, db)

    err := query(ctx, db)
    if err != nil {
        span.RecordError(err)
        return err
    }
    return nil
}

func runSlowSQLQuery(ctx context.Context, db *sql.DB) {
    db.QueryContext(ctx, `SELECT SLEEP(1)`)
}
```

这次我们向示例添加了一个新查询，它是一个需要 1 秒才能返回的慢查询。让我们看看会发生什么以及如何识别这个慢查询。

要让这个更改生效，我们需要重建 `client` 服务。

```sh
docker compose build client
docker compose up client
```

客户端完成后，我们可以在 Jaeger 上查看刚才生成的 trace 的 trace 图。

![类真实场景的 Jaeger UI 示例](https://opentelemetry.io/blog/2024/getting-started-with-otelsql/real-world-like-jaeger-example.png)

从图中我们可知整个示例耗时 1 秒完成。这种变慢的根因与数据库的网络延迟和时间戳查询无关。是 `SELECT SLEEP(1)` 查询导致了变慢。

你还可以通过 metrics 从数据库的聚合统计中了解变慢情况。这就是 otelsql 可以提供的可观测性，让你了解你的应用在与数据库做什么。

## 兼容性

你可能会担心与其他数据库和其他第三方数据库框架（如 ORM）的兼容性问题，想知道这种插桩能多广泛地使用。

从实现角度看，只要数据库驱动或数据库框架通过带 context 的 `database/sql` 与数据库（任何数据库，不只是 SQL 数据库）交互，`otelsql` 应该就能正常工作。

这是一个展示 otelsql 如何与 Facebook 的 Go 实体框架配合使用的
[示例](https://github.com/ent/ent/issues/1232#issuecomment-1200405070)。

## 其他酷功能

既然你已经体验了主要功能，让我们花点时间探索 `otelsql` 提供的其他酷功能。

### Sqlcommenter 支持

otelsql 集成了
[Sqlcommenter](https://google.github.io/sqlcommenter)，这是一个开源的 ORM 自动插桩库，它通过向 SQL 语句注入注释来启用数据库的 context propagation，从而与 OpenTelemetry 合并。

使用 `WithSQLCommenter` 选项时，otelsql 会为它插桩的每条 SQL 语句注入一个注释。

例如，发送给数据库的一条 SQL 查询

```sql
SELECT * from FOO
```

会变成

```sql
SELECT * from FOO /*traceparent='00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01',tracestate='congo%3Dt61rcWkgMzE%2Crojo%3D00f067aa0ba902b7'*/
```

然后支持 `Sqlcommenter` 的数据库可以用指定的 trace 记录该查询的操作，并把其 trace span 发布到 trace 存储中，这样你就能在一个地方看到应用 trace span 与数据库查询 trace span 的关联。

![来自 Google Cloud 文档的 Sqlcommenter 示例](https://opentelemetry.io/blog/2024/getting-started-with-otelsql/sqlcommenter-example.png)

> 图片来自
> [Google Cloud 文档](https://cloud.google.com/blog/products/databases/sqlcommenter-merges-with-opentelemetry)。

### 自定义 span 名称

如果你不喜欢默认的 span 名称，可以使用 `otelsql.WithSpanNameFormatter` 自定义 span 名称。

示例用法：

```go
otelsql.WithSpanNameFormatter(func(ctx context.Context, method otelsql.Method, query string) string {
    return string(method) + ": " + query
})
```

这样 span 名称会变成 `{method}: {query}`。span 名称示例如下：

```text
sql.conn.query: select current_timestamp
```

### 过滤 span

你可以使用 `otelsql.SpanOptions` 中的 `otelsql.SpanFilter` 过滤掉你不想生成的 span。当你想丢弃某些 span 时很有用。

## 下一步？

你现在应该能够把从这篇博客文章中学到的知识应用到你自己的 otelsql 安装中。

我很想听听你的使用体验！如果觉得有帮助，请给 `otelsql` 点 Star！如果遇到任何问题，不要犹豫，
[联系我们](https://github.com/XSAM/otelsql?tab=readme-ov-file#communication)
或
[创建 issue](https://github.com/XSAM/otelsql/issues)。

---

## 总结

**关键结论**

- otelsql 采用包装器模式，拦截所有 database/sql 操作并生成遥测数据，对应用代码透明
- 支持多种初始化方式（Open/OpenDB/Register/WrapDriver）以适配不同数据库驱动和 ORM 框架
- 只要数据库驱动基于 database/sql 且支持 context，otelsql 就能正常工作

**行文脉络**

- 入门
- 理解示例
- 把示例当作试验场
- 兼容性
- 其他酷功能
- 下一步？

*（本段由正文结构与核心要点自动整理。）*
