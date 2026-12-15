# 一个驱动、一种格式、所有语言：ADBC

> 原文标题：One Driver, One Format, Every Language: ADBC
> 原文链接：https://clickhouse.com/blog/introducing-the-clickhouse-adbc-driver
> 发布日期：2026-07-10
> 原文作者：Luke Gannon

---

## 核心要点

- ClickHouse 有了官方 ADBC 驱动，它是面向分析与 AI 应用的、Arrow 原生的 ODBC/JDBC 现代替代品。
- 端到端零转换：结果以 Apache Arrow 离开 ClickHouse，也以 Apache Arrow 到达你的应用，中间没有行式往返。
- 用一个 Rust 构建的驱动把 ClickHouse 带到了没有官方客户端的语言（Ruby、R、C），而不是每种语言各写一套实现。
- 通过 ADBC 驱动包管理器 `dbc` 一条命令安装，二进制由 ClickHouse 与 Columnar 合作的 ADBC Driver Foundry 分发、预编译并签名。
- 首个 0.1.0 版本提供列式查询执行、流式插入和 `clickhouse://` URI；表自动创建、schema 探测、JSON 列支持都还在路线图上。
- 适用边界清晰：复杂的 ClickHouse 类型映射、async API、逐行对象操作仍应使用官方语言客户端。

## 导读

数据库按列存、按列算，但 ODBC 和 JDBC 这些老标准把结果强行拉成行，到了客户端再被重新拼回列——对分析负载来说这是白付两次转换。ADBC 是 Apache Arrow 项目给出的现代答案：API 规范与驱动标准都以 Apache Arrow 列式格式交付数据，而 ClickHouse 从 2020 年起就支持 Arrow 作为输入输出格式。这篇公告介绍官方 ClickHouse ADBC 驱动：为什么用 Rust 写、为什么第一个动机是 dbt Fusion、三种该用它的场景、三种该改用语言客户端的场景，以及一段完整的 Ruby 建表、批量写入、聚合查询示例。

## 什么是 ADBC？ {#what-is-adbc}

ADBC（Arrow Database Connectivity）是面向分析与 AI 应用的、对 ODBC 和 JDBC 的现代替代品。它是一套多语言 API 规范与驱动标准，以 Apache Arrow 列式格式交付数据。ODBC 和 JDBC 这类更早的标准，在一个行式世界里为软件行业提供了访问数据库的通用方式；ADBC 把这种标准化带到了现代分析所依赖的列式世界。

DataFrame、分析型数据库以及许多其他现代数据工具在列式数据上表现最好。像 ClickHouse 这样的数据库可以原生产出列式的查询结果，但更老的连接标准会在结果到达客户端之前把它们扭成行式格式，客户端往往又得把它们重建成列式。ADBC 完全去掉了这些转换：结果以 Apache Arrow 格式返回，那是现代数据基础设施中广泛使用的通用内存列式表示。

ADBC 在设计上还是跨语言的。数据库厂商可以只做一个驱动，任何有 ADBC 绑定的语言都能用它。对 Python、Go、Java、JavaScript 这些 ClickHouse 已有官方客户端的主流生态，ADBC 为 Arrow 原生工具提供了标准的列式接口；对 Ruby、R、C 这些目前还没有官方 ClickHouse 客户端的语言，它也提供了一等的数据库访问能力，而不必为每种语言单独写驱动。

2026 年，ADBC 已经成为主流。dbt 基于 Rust 的新引擎（dbt Fusion）独占地使用 ADBC 做数据库连接。Microsoft Power BI 现在把新连接默认设为 ADBC，并将在 2027 年初完成从旧 ODBC 驱动的全面迁移。Polars、pandas、dlt 等工具都原生支持 ADBC。

驱动是一个共享库，它为某个特定数据库实现 ADBC 标准，在通用的 ADBC API 与该数据库自己的协议之间做翻译。因为所有支持 ADBC 的工具都以同样方式加载驱动，所以一个驱动就足以让数据库在任何支持 ADBC 的语言或工具里可用。

今天我们宣布 ClickHouse 的新 ADBC 驱动。ClickHouse 是 Apache Arrow 的早期采用者，早在 2020 年就把 Arrow 加为受支持的输入输出格式。这个驱动把那份支持走完了最后一公里：从数据库一路到你构建在其上的应用，端到端、零转换的 Arrow 连接。

我们与 Columnar 合作，通过 ADBC Driver Foundry 分发这个驱动，它提供预编译、已签名的驱动二进制。用户可以用一条命令安装 ClickHouse 驱动，并直接在任意支持 ADBC 的工具里加载它。

> “AI 编码工具与 agentic 应用正在改变数据库连接需要优化的目标。仅仅快速执行一条查询是不够的；结果还必须以现代工具真正使用的格式快速地回到应用里。
>
> Apache Arrow 给了我们那种共享的列式格式，ADBC 给了我们它的标准连接层。
>
> ClickHouse 在采用 Arrow 和 ADBC 上一直是领先者，这个驱动是让列式连接成为分析系统默认选择的重要一步。”——Ian Cook，Columnar 联合创始人兼 CEO

## ClickHouse ADBC 驱动 {#clickhouse-adbc-driver}

对 ClickHouse 来说这个组合很自然：我们按列存储数据、按列执行，并且已经支持 Apache Arrow 作为输出格式。ADBC 补完了这条链，让数据从数据库一直到你的应用始终保持列式。

大多数数据库在内部仍然按行处理数据，只在客户端边界处转换成 Arrow。其他驱动还会增加一个中间暂存步骤来从行变到列。ClickHouse 不一样。数据以 Arrow 离开数据库，也以 Arrow 到达你的应用，没有转换、没有暂存。无论你是把结果装进 Polars 或 pandas、跑 dbt Fusion 模型，还是流式读大结果集，端到端列式都意味着更少的开销和查询一完成就更快到手的数据。

{{< figure src="/images/posts/clickhouse/blog-0584-introducing-the-clickhouse-adbc-driver/01-flow.svg" caption="ADBC 把 ClickHouse 的列式结果原样以 Arrow 交给客户端：服务端不再拆成行，客户端也不必把行重新拼回列，两条转换路径都被省掉。" >}}

驱动用 Rust 编写，通过 ClickHouse 的 HTTP 接口连接，开箱支持 TLS。连接时，你向 ADBC 驱动管理器传入一个 `clickhouse://` URI，它会自动检测并加载正确的驱动，无论你用的是 ClickHouse Cloud 还是自建部署。

我们用 Rust 写这个驱动是有充分理由的。最主要的动机场景是 dbt Fusion——dbt Labs 新的查询执行引擎，它用 ADBC 作为数据库连接层。Rust 让我们得到一个单一的高性能实现，编译成原生二进制。Ruby 和 R 这类解释型语言因此在连接层获得编译级别的性能，而不用支付解释器的开销。这也意味着一套代码服务所有 ADBC 支持的语言，而不必为每种语言各维护一个驱动。

dbt Fusion 是这个驱动存在的原因，但不是使用它的唯一原因。任何说 ADBC 的工具或语言都能通过这个驱动连到 ClickHouse，无论是 R 里的数据科学笔记本、查询分析数据的 Ruby Web 应用，还是需要快速获取列式结果的 AI agent。

## ClickHouse <- ADBC -> dbt Fusion {#clickhouse-adbc-dbt-fusion}

dbt Fusion 是 dbt Labs 新的执行引擎，也是我们开始投入 ClickHouse ADBC 驱动的首要原因。Fusion 构建在 dbt Core v2 之上，那是 dbt Core 用 Rust 重写的开源实现。Core v2 保留了你已经熟悉的 dbt 工作流，但用 Rust 重建。Fusion 还在这基础上扩展出 SQL language server、VS Code 集成以及额外的工具。[dbt-clickhouse](https://github.com/ClickHouse/dbt-clickhouse) 适配器支持 Fusion，你现有的模型与 profile 可以直接沿用。

因为 Fusion 的引擎用 Rust 写，ClickHouse ADBC 驱动也是，所以整个集成链条都是原生的。连接层没有解释器开销，数据以 Arrow record batch 返回，Fusion 的引擎可以直接处理。

如果你已经在 ClickHouse 上跑 dbt 模型并想试 Fusion，ClickHouse ADBC 驱动就是你需要的那块连接件。Fusion 直接分发这个驱动，所以不需要单独执行 `dbc` 安装步骤。只要用 `clickhouse://` URI 把你的项目指向 ClickHouse，模型就能在 Fusion 上运行、由 Fusion 负责执行。

## 什么时候该用 ADBC {#when-to-use-adbc}

在三种情况下，ADBC 驱动是正确的选择。

第一，如果你已经在 Arrow 生态里工作。Polars 和 pandas 都原生支持 ADBC，这意味着查询结果以 record batch 到达，直接落进你的 DataFrame，中间不需要转换步骤。

第二，如果你的语言没有官方 ClickHouse 客户端。ADBC 为那些我们目前没有官方客户端的语言打开了支持。Ruby、R、C 用户现在可以通过一个符合标准的驱动把 ClickHouse 接入自己的技术栈。因为这个驱动用 Rust 写，解释型语言在连接层也能享受编译后的原生性能。

第三，如果你在构建 AI agent 或自动化数据流水线。agent 通常会做一系列工具调用，每一步取数据、处理数据，再把结果传给下一步。当这些工具是 Arrow 原生的时候，列式取数去掉了每一步的转换开销，让数据在流水线里高效流动。

### 什么时候该改用语言客户端 {#when-to-use-a-language-client-instead}

并非所有 Arrow 类型都能与 ClickHouse 类型互相映射，所以如果你需要完整访问 ClickHouse 的类型系统，可能会遇到边缘情况。ADBC 目前也不支持 async API。如果你想把行映射到对象、使用 ORM，或者针对单条记录写应用逻辑，请用官方客户端。ADBC 是为批量数据搬运与互操作设计的，不是为逐行操作设计的。

## Ruby 快速开始 {#quick-start}

要跟着本指南操作，你需要一个 ClickHouse Cloud service。如果还没有，[注册免费试用](https://clickhouse.cloud/signUp)，大约两分钟。

service 跑起来后，从 ClickHouse Cloud 控制台复制主机名和凭据。下面的连接步骤会用到它们。

---

## 立即开始

想看看 ClickHouse 在你的数据上如何工作？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1266-get-started-today-sign-up&utm_blogctaid=1266)

---

![ClickHouse Cloud Connect](https://clickhouse.com/uploads/0_awsglue_4f41f0b02a.png)

拿到凭据后，下一步是安装驱动。ClickHouse ADBC 驱动以预编译二进制形式通过 [ADBC Driver Foundry](https://adbc-drivers.org) 分发。要安装它，你首先需要 `dbc`——一个由 Columnar 构建的 ADBC 驱动包管理器，它负责为你的平台下载、校验并配置正确的驱动二进制。

安装 `dbc`：

```bash
# macOS / Linux
curl -LsSf https://dbc.columnar.tech/install.sh | sh

# Homebrew
brew install columnar-tech/tap/dbc

# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c irm https://dbc.columnar.tech/install.ps1 | iex
```

然后安装 ClickHouse 驱动：

```bash
dbc install clickhouse
```

```shell
[✓] searching
[✓] downloading
[✓] installing
[✓] verifying signature

Installed clickhouse 0.1.0 to /Users/<you>/Library/Application Support/ADBC/Drivers
```

对 Ruby，先确认装好了合适的 Ruby 版本，然后添加 `red-adbc` gem，它为 ADBC 驱动管理器提供 Ruby 绑定：

```bash
gem install red-adbc
```

要验证一切正常，连接并跑一条测试查询：

```ruby
require "adbc"

database = ADBC::Database.new

begin
  database.set_option("driver", "clickhouse")
  database.set_option("uri", "clickhouse://your-host.clickhouse.cloud:8443")
  database.set_option("username", "your_username")
  database.set_option("password", "your_password")
  database.set_load_flags(ADBC::LoadFlags::DEFAULT)
  database.init

  database.connect do |connection|
    table, = connection.query("SELECT 1")
    puts table
  end
ensure
  database.release
end
```

`set_option("driver", "clickhouse")` 告诉 ADBC 驱动管理器去找并加载 `dbc` 安装的 ClickHouse 驱动。

`set_load_flags(ADBC::LoadFlags::DEFAULT)` 启用驱动发现。结果以 `Arrow::Table` 返回。

## 用 ADBC 在 Ruby 里读写 {#reading-and-writing-with-adbc}

为了展示 ADBC 在 Ruby 里的威力，我们来搭一条快速的 Web 分析流水线：跟踪用户页面浏览，并实时呈现最活跃的用户。这是 Rails 应用里常见的模式——Sidekiq 之类的后台任务把活动数据攒批，然后按固定节奏刷进 ClickHouse。

示例用到三个对象。`page_view_events` 存放每一个到达的原始事件。`user_activity` 是一张 `SummingMergeTree` 表，在存储时就把每用户的页面浏览总量预合并，因此即使事件量增长，表也保持紧凑。物化视图把两者连起来，在每次插入时触发聚合。

我们把 `user_activity` 定义成独立的表，而不是让物化视图管理它自己的内部存储。

> 这在生产环境很重要：如果你以后需要删除或重建视图，`user_activity` 里已聚合的数据仍然完好。视图定义里的 `TO` 子句正是造就这种分离的东西。在写入任何数据之前先运行这些 DDL。ClickHouse 的物化视图只会接收它们创建之后发生的插入。

### 建表 {#setting-up-the-tables}

```sql
CREATE TABLE page_view_events
(
    user_id    String,
    page_views UInt32,
    event_time DateTime
)
ENGINE = MergeTree()
ORDER BY (user_id, event_time);

CREATE TABLE user_activity
(
    user_id    String,
    page_views UInt64
)
ENGINE = SummingMergeTree()
ORDER BY user_id;

CREATE MATERIALIZED VIEW user_activity_mv
TO user_activity
AS
SELECT
    user_id,
    sum(page_views) AS page_views
FROM page_view_events
GROUP BY user_id;
```

### 写入数据 {#writing-data}

页面浏览事件由后台任务成批送来。每一批变成一个 Arrow `RecordBatch`——是带类型的数组组成的列，而不是行。`RecordBatchReader` 把它们包成一个流，ADBC 的批量摄取 API 直接消费，中间没有额外拷贝。

```ruby
require 'adbc'
require 'arrow'

# Schema mirrors the page_view_events table columns
schema = Arrow::Schema.new([
  Arrow::Field.new("user_id",    Arrow::StringDataType.new),
  Arrow::Field.new("page_views", Arrow::UInt32DataType.new),
  Arrow::Field.new("event_time", Arrow::TimestampDataType.new(:second))
])

database = ADBC::Database.new

begin
  database.set_option("driver", "clickhouse")
  database.set_option("uri", "clickhouse://your-host.clickhouse.cloud:8443")
  database.set_option("username", "your_username")
  database.set_option("password", "your_password")
  database.set_load_flags(ADBC::LoadFlags::DEFAULT)
  database.init

  database.connect do |conn|
    # Three batches of page view events arriving from the background job
    incoming = [
      { users: ["Mark",  "Luke",  "Jim"],  page_views: [12, 45, 8]  },
      { users: ["Ian",   "Peter"],         page_views: [33, 7]       },
      { users: ["Mark",  "Eva"],           page_views: [19, 62]      }
    ]

    # Build a RecordBatch per batch. Data stays columnar throughout.
    batches = incoming.map do |data|
      Arrow::RecordBatch.new(schema, data[:users].size, [
        Arrow::StringArray.new(data[:users]),
        Arrow::UInt32Array.new(data[:page_views]),
        Arrow::TimestampArray.new(:second, Array.new(data[:users].size, Time.now.to_i))
      ])
    end

    # Wrap all batches in a reader. ADBC streams them as one operation.
    reader = Arrow::RecordBatchReader.new(batches, schema)

    conn.open_statement do |statement|
      statement.ingest("page_view_events", reader, mode: :append)
    end
  end
ensure
  database.release
end
```

### 读取数据 {#reading-data}

用 GROUP BY 查询 `page_view_events`，返回一张每用户总量的 Arrow 表。

```ruby
require 'adbc'

database = ADBC::Database.new

begin
  database.set_option("driver", "clickhouse")
  database.set_option("uri", "clickhouse://your-host.clickhouse.cloud:8443")
  database.set_option("username", "your_username")
  database.set_option("password", "your_password")
  database.set_load_flags(ADBC::LoadFlags::DEFAULT)
  database.init

  database.connect do |connection|
    # In production, query user_activity (SummingMergeTree) for pre-merged totals.
    # sum() handles recently inserted rows not yet merged by ClickHouse.
    activity, = connection.query(<<~SQL)
      SELECT
          user_id,
          sum(page_views) AS total_page_views
      FROM page_view_events
      GROUP BY user_id
      ORDER BY total_page_views DESC
      LIMIT 10
    SQL

    puts activity
  end
ensure
  database.release
end
```

> 生产环境里你应该改为查询 `user_activity`。
> `SummingMergeTree` 在存储时预合并总量，因此无论事件量多大，读取都很快。两种情况下 `sum()` 都会处理 ClickHouse 尚未合并的行。

> 💡 **译注**：这里两个细节之所以值得强调，是因为它们对应 ClickHouse 里最常见的两类性能事故。一是用 `TO` 子句把聚合结果落到独立的 `SummingMergeTree` 表，而不是让物化视图自带内部存储——前者视图只是「写入触发器」，删视图不动数据；后者数据藏在 `.inner` 表里，视图一删就一起没了。二是查询仍保留 `sum()` 聚合：`SummingMergeTree` 的合并是异步后台过程，同一用户的行在合并前会有多条，直接 `SELECT page_views` 会漏掉未合并的部分。

## 本次发布的内容 {#whats-released}

ClickHouse ADBC 驱动 0.1.0 版本包含以下内容：

**列式查询执行**

查询 ClickHouse 时，结果以 Arrow record batch 到达。如果你在 pandas 或 Polars 里工作，查询结果直接以 Arrow record batch 返回，不需要任何转换步骤。

**流式插入**

如果你有 Arrow 数据，可以不用 SQL 就写进 ClickHouse。边产生边传批次，用于实时或持续写入。这样无论数据量多大，内存占用都保持平稳。对一次性加载，把驱动指向目标表、绑定你的 Arrow 表、执行即可。目标表必须在摄取前存在。自动创建在后续版本的路线图上。如果你的工作流需要这个功能，请去 [GitHub 上的 issue](https://github.com/ClickHouse/adbc_clickhouse/issues/59) 投票。

**`clickhouse://` URI 方案**

用 `clickhouse://` URI 连接，驱动管理器会为你找到并加载正确的驱动。该方案默认使用 HTTPS。如果需要明文 HTTP，追加 `?protocol=http`。

## 下一步 {#whats-next}

ClickHouse ADBC 驱动正在活跃开发中。我们想听听你是怎么用它的。加入 [ClickHouse 社区 Slack](https://clickhouse.com/slack) 的 #adbc 频道参与讨论，或在 [GitHub](https://github.com/ClickHouse/adbc_clickhouse) 上开 issue。

路线图上：

- **Schema 与 catalog 探测。** 通过你查询时用的同一个连接浏览 ClickHouse 的表与列，不必另用工具或查询。
- **批量摄取改进。** 无需准备开销就能加载数据。你将能在一次调用里创建并填充一张表。把驱动指向你的数据，它替你处理 schema，不需要 `CREATE TABLE` 语句。
- **使用示例。** 我们正在为 Ruby、R、C、Polars 和 pandas 构建 ClickHouse 专属示例。它们会覆盖真实的查询模式、ClickHouse 类型如何经 Arrow 映射、大规模批量插入，以及 ClickHouse Cloud 的连接配置。如果你想看 ADBC 在你的技术栈里实际能做什么，这些会是起点。
- **JSON 支持。** ClickHouse 的 JSON 类型目前还没有标准化的 Arrow 序列化格式。在这个映射在服务端层面被定义之前，驱动无法以可靠的跨语言格式返回 JSON 列。我们在跟踪上游工作，基础就绪后会加上支持。

## 总结

- **本质区别**：ADBC 不是又一个 ODBC 包装，而是把「查询结果长什么样」这件事标准化成 Apache Arrow。省掉的不是网络带宽，而是「列→行→列」这条往返路径。
- **驱动实现**：用 Rust 写、通过 HTTP 接口连接、支持 TLS，用 `clickhouse://` URI 让驱动管理器自动发现加载。一套代码覆盖所有 ADBC 语言，解释型语言也能拿到编译级性能。
- **首个版本能力**：列式查询执行、流式插入、`clickhouse://` URI 方案。流式插入能保持内存平稳，但目标表必须预先存在。
- **什么时候不该用**：需要完整 ClickHouse 类型系统、需要 async API、需要 ORM 或逐行对象映射时，回到官方语言客户端。ADBC 面向的是批量搬运与互操作。
- **容易踩的坑**：`SummingMergeTree` 上的读取别丢掉 `sum()`；物化视图要用 `TO` 指向独立表，否则删视图会连数据一起走；写数据前先建表并建好视图，物化视图只接收创建之后的插入。
- **一句话**：如果你的技术栈已经（或想要）以 Arrow 为中心，ADBC 是让 ClickHouse 变成其中一个原生数据源的最短路径。
