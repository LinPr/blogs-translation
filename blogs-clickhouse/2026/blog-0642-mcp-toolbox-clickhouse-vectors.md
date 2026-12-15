# MCP Toolbox 如何把 agent 的文本变成 ClickHouse 向量

> 原文标题：How MCP Toolbox turns agent text into ClickHouse vectors
> 原文链接：https://clickhouse.com/blog/mcp-toolbox-clickhouse-vectors
> 发布日期：2026-09-07

---

## 核心要点

- Google 的 MCP Toolbox for Databases（Apache 2.0、单个 Go 二进制）原生支持 ClickHouse：只要在 YAML 里把某个工具参数标成 `embeddedBy: <模型名>`，`text → vector → search` 整条链路由 Toolbox 代劳，agent 从头到尾看不到向量。
- 用法是声明式的：先用 `kind: embeddingModel` 定义一个 Gemini 嵌入模型，再在工具参数上挂 `embeddedBy`；Toolbox 在调用时拦截原始文本、批量调用嵌入 API，把结果绑定到 SQL 的 `?` 占位符。
- ClickHouse 侧用 `Array(Float32)` 存向量，配 `vector_similarity('hnsw', 'cosineDistance', 768)` 跳数索引；索引第三个参数（768）必须与嵌入模型的 `dimension` 一致，不一致只会在插入或查询时报错，配置解析阶段不拦。
- 它**不是** prepared statement：实测 `system.query_log` 里向量是内联字面量（`query_len` 为 10626），也没有任何 `param_*` 设置；安全性来自 `clickhouse-go` 对类型化值的序列化与转义，而不是服务端参数绑定。
- 1.9 把嵌入的 `taskType` 硬编码为 `SEMANTIC_SIMILARITY`，Google 推荐的检索非对称组合 `RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY` 无法使用——这是检索质量的天花板，要改只能把嵌入搬到 Toolbox 之外。
- 57 篇文档实测：嵌入列压缩比只有 **1.1x**（178.36 KiB → 162.34 KiB），HNSW 索引占整个 part 的 **29.8%**，这个规模下纯暴力 `cosineDistance` 更划算；而 top-k 永远返回 k 行，生产环境必须补距离阈值。

## 导读

如果你写过一个需要语义检索的 agent，大概都撞过同一个缺口：LLM 只会说文本，数据库只认 SQL 和向量，中间那层翻译逻辑只能自己写、自己维护。这篇按「是什么 → 怎么装 → 预置工具 → 自定义嵌入工具 → 灌语料 → 实测检索」的顺序，把 Google 的 MCP Toolbox 在 ClickHouse 上的完整用法走了一遍，包括压测数据、向量列的存储开销，以及一次真实查询里失败的那条。读完你会知道 `embeddedBy` 到底替你做了什么、它在 `query_log` 里留下什么、以及哪些坑（维度、`taskType`、热加载变量）必须在生产前处理掉。

---

如果你构建过一个需要语义检索的 AI agent，大概都撞上过同一个尴尬的缺口：你的 LLM 说的是文本，你的数据库说的是 SQL 和向量，中间必须有个东西来做翻译。通常这个**东西**最后变成了定制的应用代码，或者你自己写、自己维护的工具——接受一个查询字符串、调用嵌入 API、格式化向量、把它拼进 SQL、祈祷每处转义都写对了。

Google 的 [MCP Toolbox for Databases](https://github.com/googleapis/mcp-toolbox) 原生填上了这个缺口，而且开箱就支持 ClickHouse。你在 YAML 里声明一个 Gemini 嵌入模型，把某个工具参数标记为 `embeddedBy` 那个模型，Toolbox 就透明地接管整条 `text → vector → search` 流水线。agent 从头到尾看不到向量。它发出「how do I configure TTL on a table?」，拿回的是排好序的行。

这篇我会讲 MCP Toolbox 是什么、怎么安装和配置、怎么用它的预置 ClickHouse 工具，然后是重头戏：构建一个在插入时做嵌入的写入工具，和一个把查询嵌入后按余弦距离排序的检索工具——不需要你自己写或维护任何嵌入服务。最后我们会用它灌入一批合成语料，看看实际返回什么。

> 想动手试试？把这篇交给你的编码 agent，让它照着步骤替你把环境搭好。

下面所有内容都是端到端跑在 **Toolbox 1.9.0** 和 **ClickHouse Cloud 26.4.1** 服务上的，这是截稿时的稳定版本。

## 什么是 MCP Toolbox？

MCP Toolbox for Databases 是 Google 开源的（Apache 2.0）Model Context Protocol 服务器，最早在 MCP 出现之前叫 `genai-toolbox`，后来改名。它是一个单独的 Go 二进制，坐在 AI agent 和你的数据库之间，有两个不同用途：

1. **一个开箱即用的 MCP 服务器。** 加 `--prebuilt` 标志并指向 ClickHouse、Postgres 之类的数据库，任何 MCP 客户端——Claude Code、Gemini CLI、Codex、你的 IDE——立刻就能拿到 `execute_sql`、`list_tables` 这类通用工具。适合探索和开发。
2. **一个自定义工具框架。** 在 YAML 里定义精选的、参数化的 SQL 语句，把**这些**暴露成工具，而不是给 agent 裸的 SQL 访问权。这是很适合生产的模式：agent 只能调用你写好的查询，传入类型化参数，由 driver 在发往数据库的路上转义。

除 ClickHouse 之外，它还支持 PostgreSQL、MySQL、SQL Server、Oracle、MongoDB、Redis、Valkey、Elasticsearch、Neo4j、Cassandra、Snowflake、Trino、CockroachDB、TiDB，以及 Google Cloud 全家桶（AlloyDB、BigQuery、Cloud SQL、Spanner、Firestore）。一个 `tools.yaml` 可以定义跨多个数据源的 source，于是一个 MCP 端点就能同时暴露 ClickHouse 分析库和 Postgres 应用库的工具。不过这不是联邦查询——每个工具只绑定一个 source，agent 要关联两边，只能发两次调用、在自己的上下文里合并结果，而不是在 SQL 里 join。

底层你还顺带得到连接池、可选的工具调用鉴权，以及免费的 OpenTelemetry metrics 和 traces。

## 安装

挑一个适合你的方式：

```shell
# Homebrew (macOS / Linux)
brew install mcp-toolbox

# Or grab the binary directly (see the releases page for versions/platforms)
export VERSION=1.9.0
curl -L -o toolbox https://storage.googleapis.com/mcp-toolbox-for-databases/v$VERSION/darwin/arm64/toolbox
chmod +x toolbox

# Or Docker
docker pull us-central1-docker.pkg.dev/database-toolbox/toolbox/toolbox:$VERSION

# Or zero-install via npx (convenient, but not the fastest startup)
npx @toolbox-sdk/server --config tools.yaml
```

用 `toolbox --version` 验证。服务器默认监听 `127.0.0.1:5000`——只绑回环，不是所有网卡，对一个持有数据库凭据的进程来说这是正确的默认值。下面是一个 `tools.yaml` 示例：

```text
kind: source
name: my-clickhouse
type: clickhouse
host: ${CLICKHOUSE_HOST}
port: ${CLICKHOUSE_PORT}
database: ${CLICKHOUSE_DATABASE}
user: ${CLICKHOUSE_USER}
password: ${CLICKHOUSE_PASSWORD}
protocol: ${CLICKHOUSE_PROTOCOL}
secure: true

---
kind: tool
name: execute_sql
type: clickhouse-execute-sql
source: my-clickhouse
description: Execute a SQL query against ClickHouse and return the rows.

---
kind: tool
name: list_databases
type: clickhouse-list-databases
source: my-clickhouse
description: List all databases in ClickHouse.

---
kind: tool
name: list_tables
type: clickhouse-list-tables
source: my-clickhouse
description: List the tables in a ClickHouse database.

---
kind: embeddingModel
name: gemini-embedder
type: gemini
model: gemini-embedding-001
project: ${GOOGLE_CLOUD_PROJECT}
location: ${GOOGLE_CLOUD_LOCATION}
dimension: 768

---
kind: tool
name: insert_doc
type: clickhouse-sql
source: my-clickhouse
description: Indexes a new document and its vector embedding.
statement: |
  INSERT INTO vectors.documents (content, embedding) VALUES (?, ?)
parameters:
  - name: content
    type: string
    description: The text content to store.
  - name: text_to_embed
    type: string
    description: Hidden copy of content, embedded as a vector.
    valueFromParam: content
    embeddedBy: gemini-embedder

---
kind: tool
name: search_docs
type: clickhouse-sql
source: my-clickhouse
description: Finds the most semantically similar documents to a query.
statement: |
  SELECT content, cosineDistance(embedding, ?) AS distance
  FROM vectors.documents
  ORDER BY distance ASC
  LIMIT 5
parameters:
  - name: query
    type: string
    description: The natural-language search query.
    embeddedBy: gemini-embedder

---
kind: toolset
name: semantic_search
tools:
  - insert_doc
  - search_docs

---
kind: toolset
name: clickhouse_explore
tools:
  - execute_sql
  - list_databases
  - list_tables
```

在你动手写 YAML 之前先提醒一句：**1.9 更偏好扁平配置格式**。每个资源是一个独立的 YAML 文档，带 `kind`、`name`、`type` 三个键，文档之间用 `---` 分隔。网上较早的示例用嵌套格式（`sources:` → `my-clickhouse:` → …），由 `kind` 承载类型。那种旧结构在 1.9 里仍然能解析、能跑（我留了一份嵌套配置，运行得好好的），所以已有的配置不会坏。等你想换成新格式时，用 `toolbox migrate` 转换，下面所有示例都采用新格式。

## 快速上手：预置 ClickHouse 工具

你可以把 Toolbox 当成一个通用的 ClickHouse MCP 服务器用，效果类似接 [mcp-clickhouse](https://github.com/clickhouse/mcp-clickhouse) 或 [ClickHouse Cloud MCP server](https://clickhouse.com/docs/products/cloud/features/ai-ml/mcp/remote-mcp)。把下面这段加进 MCP 客户端配置（比如 Claude Code 的 `.mcp.json`，或 Claude Desktop 的 `claude_desktop_config.json`）：

```json
{
  "mcpServers": {
    "clickhouse": {
      "command": "npx",
      "args": ["-y", "@toolbox-sdk/server", "--prebuilt=clickhouse", "--stdio"],
      "env": {
        "CLICKHOUSE_HOST": "your-instance.clickhouse.cloud",
        "CLICKHOUSE_PORT": "8443",
        "CLICKHOUSE_USER": "default",
        "CLICKHOUSE_PASSWORD": "…",
        "CLICKHOUSE_DATABASE": "default",
        "CLICKHOUSE_PROTOCOL": "https"
      }
    }
  }
}
```

这六个变量全部必需，预置配置会快速失败并明确告诉你缺哪一个，比连接超时友好得多。注意 `CLICKHOUSE_HOST` 是裸主机名：协议和端口分别住在 `CLICKHOUSE_PROTOCOL` 与 `CLICKHOUSE_PORT`，所以在 host 字段里写 `https://host:8443` 是不行的。

这样你的 agent 立刻有了三个工具：`execute_sql`、`list_databases`、`list_tables`。现在你可以问「我的 events 表结构是什么？」，agent 会自己想办法查出来。

Toolbox 对这个模式的定位坦率得可爱，每次启动都会打一条警告：

> These prebuilt configs are intended for 'build-time' use cases, where agents are helping trusted developers build things. They are not secure enough for 'run time' use cases, where the agent will be talking to potentially untrusted developers.

（这些预置配置面向「构建期」场景，即 agent 协助可信开发者搭建东西；它们对「运行期」场景不够安全，那种场景里 agent 面对的是可能不可信的开发者。）

这就是下面要讲的精选自定义工具的入口。

## 原生 text → vector → search

ClickHouse 本身有很强的[向量检索](https://clickhouse.com/blog/vector-search-clickhouse-p1)支持，带 cosine 之类的距离函数，也支持 HNSW 索引。Toolbox 的自定义工具框架把**嵌入模型**作为一等资源类型。当某个工具参数带 `embeddedBy: <模型名>` 提示时，Toolbox 在调用时刻拦截原始文本，把它批量送到嵌入模型的 API，再把得到的向量绑定到语句里的 `?` 占位符。

针对 ClickHouse，向量是作为裸 `[]float32` 交给 `clickhouse-go` driver 的，而不是你自己拼出来的字符串：

```go
// internal/embeddingmodels/embeddingmodels.go
// FormatVectorForClickHouse returns the raw []float32 slice, which the
// clickhouse-go driver binds natively to Array(Float32) parameters.
func FormatVectorForClickHouse(vectorFloats []float32) any {
    if len(vectorFloats) == 0 {
        return []float32{}
    }
    return vectorFloats
}
```

这意味着你的 SQL 可以直接在参数占位符上套用 ClickHouse 的向量函数。整个代码库里只有两个这样的格式化器——一个给 pgvector，一个给 ClickHouse。

{{< figure src="/images/posts/clickhouse/blog-0642-mcp-toolbox-clickhouse-vectors/01-flow.svg" caption="一次工具调用里，Toolbox 把参数里的自然语言拦下来送去嵌入，再把 768 维向量当作驱动层原生类型绑定进 SQL，agent 与向量之间始终隔着一层。" >}}

别被 `?` 迷惑，它跟「prepared statement」不是一回事。我从 `system.query_log` 里把实际执行的语句捞了出来，向量是**以字面量形式内联**的：

```text
query_head: SELECT content, cosineDistance(embedding, [-0.002279004, 0.012003845, 0.0052243723, …
query_len:  10626
param_1 present in Settings: 0
```

这里没有服务端参数绑定，没有 `param_*` 设置，只有一条十 KB 的 SQL 字符串，由 `clickhouse-go` 在客户端插值而成。我测了一下基本的注入，看这会不会影响安全：把 `x') AS a FROM system.one WHERE 1=1 UNION ALL SELECT version(--` 塞进一个 `string` 参数，结果是它作为文本原样出现在结果列里，没有被当作 SQL 执行。所以这里的保证是**driver 替你序列化类型化值并转义**，这消除了你手工拼字面量会引入的那一类注入。它只是不等于 prepared statement。

这也有代价。每条带嵌入的查询都会把完整文本（含向量）写进 `query_log`。一个繁忙的检索工具会显著撑大这张表，而向量恰恰是你能放进去的最不可压缩的东西。

> 💡 **译注**：这里值得停一下想「为什么」。`?` 占位符在多数驱动里意味着服务端 prepared statement——SQL 文本与参数分两次传输，参数走二进制协议，天然不参与 SQL 解析。但 `clickhouse-go` 的 HTTP 路径没有这条通道，它把值转义后拼成一条完整 SQL 再发出去。所以安全性完全取决于转义器的正确性，而非协议隔离；同时 `query_log` 会记录整条语句，这也是为什么这类查询的日志体积会比普通查询大一个量级。如果你的检索 QPS 很高，记得对 `system.query_log` 设定 TTL 或采样。

### 第 1 步：ClickHouse 表

我们需要一张表存文档和它们的嵌入。这里有几个刻意的选择：

```sql
CREATE DATABASE vectors;

CREATE TABLE vectors.documents
(
    id        UUID DEFAULT generateUUIDv4(),
    content   String,
    embedding Array(Float32),
    INDEX idx_embedding embedding TYPE vector_similarity('hnsw', 'cosineDistance', 768)
)
ENGINE = MergeTree
ORDER BY (id);
```

关于这个 schema 的几点说明：

- **`Array(Float32)`** 是 ClickHouse 里嵌入列的规范类型，也正是 Toolbox 绑定的类型。
- **`vector_similarity` 跳数索引**提供近似最近邻（HNSW）检索。第三个参数（`768`）是向量维度，**必须与你配置嵌入模型时的 `dimension` 一致**。在 26.4 上 `allow_experimental_vector_similarity_index` 和 `enable_vector_similarity_index` 都已经是 `1`，不需要改设置；更早的版本可能要自己打开。小语料（几百万行以内）可以完全不加索引——在列式 `Array(Float32)` 上暴力算 `cosineDistance` 已经很快，而且以后随时可以用 `ALTER TABLE ... ADD INDEX` 补上。
- **选定 cosine 就一路用到底。** `gemini-embedding-001` 在 768 维下的输出**不是**单位归一化的——在我的语料上 L2 范数从 0.5788 到 0.5928，均值 0.5862。`cosineDistance` 内部会归一化，所以它不在乎；但 `L2Distance` 的排序会不同，并随向量模长偏移，而且上面的索引声明的是 `'cosineDistance'`，用 `L2Distance` 查询完全吃不到索引。选一个度量、在索引里声明它、然后一致地使用。
- **`ORDER BY` 不会加速向量检索本身**——ANN 检索走的是跳数索引。`ORDER BY` 应该按你以后要和向量检索组合的元数据过滤条件来定（租户、类别、日期）。它基本是不可变的，`ALTER TABLE … MODIFY ORDER BY` 只能追加列，不能重排或删除，所以要在灌数据之前想清楚。如果你的检索工具总是按 `category` 过滤，就把它放前面：`ORDER BY (category, id)`。

在 ClickHouse Cloud 上，你会自动得到共享存储引擎的替换版本，索引原样保留：

```sql
CREATE TABLE vectors.documents
(
    `id` UUID DEFAULT generateUUIDv4(),
    `content` String,
    `embedding` Array(Float32),
    INDEX idx_embedding embedding TYPE vector_similarity('hnsw', 'cosineDistance', 768) GRANULARITY 100000000
)
ENGINE = SharedMergeTree('/clickhouse/tables/{uuid}/{shard}', '{replica}')
ORDER BY id
SETTINGS index_granularity = 8192
```

### 第 2 步：Toolbox 配置

所有东西都在一个 `tools.yaml` 里。三类资源：一个 source、一个嵌入模型、若干工具。

**source**
ClickHouse Cloud 走 HTTPS 的 8443；本地实例用 HTTP 的 8123：

```text
kind: source
name: my-clickhouse
type: clickhouse
host: ${CLICKHOUSE_HOST}
port: ${CLICKHOUSE_PORT}
database: ${CLICKHOUSE_DATABASE}
user: ${CLICKHOUSE_USER}
password: ${CLICKHOUSE_PASSWORD}
protocol: ${CLICKHOUSE_PROTOCOL}
secure: true
```

**嵌入模型**
到 1.9 为止，`gemini` 是**唯一**支持的 provider——`internal/embeddingmodels` 下只有一个 `gemini` 包，`openai`、`ollama`、`bedrock` 之类全部在配置解析阶段就被拒。如果你今天需要别的 provider，只能在 Toolbox 之外做嵌入。

鉴权有两种方式，选哪种由你填的字段隐含决定。一种是 Google AI Studio 的 API key：

```text
kind: embeddingModel
name: gemini-embedder
type: gemini
model: gemini-embedding-001
apiKey: ${GOOGLE_API_KEY}
dimension: 768
```

另一种是填 `project` 和 `location` 而不是 `apiKey`，这会切到 Vertex AI 后端，并使用你的 Application Default Credentials：

```text
kind: embeddingModel
name: gemini-embedder
type: gemini
model: gemini-embedding-001
project: ${GOOGLE_CLOUD_PROJECT}
location: ${GOOGLE_CLOUD_LOCATION}   # e.g. us-central1
dimension: 768
```

如果已经做过 `gcloud auth application-default login`，第二种形式开箱即用，服务器会在启动时确认它走了哪条路：

```text
INFO "Using Vertex AI backend for Gemini embedding" "my-project" "us-central1"
INFO "Initialized 1 embeddingModels: gemini-embedder"
```

字段列表短而严格：`model`、`dimension`，然后是 `apiKey` 或 `project` + `location` 二选一。看起来合理的额外字段（`useVertex`、`taskType`、`outputDimensionality`）统统以 unknown field 被拒。从源码里能看到拒掉这些字段的原因：

```go
// internal/embeddingmodels/gemini/gemini.go
embedConfig := &genai.EmbedContentConfig{
    TaskType: "SEMANTIC_SIMILARITY",
}

if m.Dimension > 0 {
    embedConfig.OutputDimensionality = genai.Ptr(m.Dimension)
}
```

第一，`dimension` 直接映射到 `OutputDimensionality`，这说明该字段是在**指示**模型，而不是**描述**模型。对同一个 `gemini-embedding-001` 设 `dimension: 512`，你拿回来的就是 512 维向量。所以没有什么「模型输出维度」需要你去查；`dimension` 唯一必须对齐的，是列的 `vector_similarity` 索引里声明的宽度。而 Toolbox 根本不知道那个宽度，所以两边不一致时，表现为插入或检索时的 ClickHouse 报错，而不是配置解析失败。一开始就设对。

第二点对一篇讲语义检索的文章更要紧：**`taskType` 被硬编码成 `SEMANTIC_SIMILARITY`**，这也是为什么不让你在配置里填。Google 自己对检索的建议是非对称的——文档用 `RETRIEVAL_DOCUMENT` 嵌入，查询用 `RETRIEVAL_QUERY` 嵌入，这样两边才落在模型被调优过的空间里。Toolbox 两个都不给，也没有覆盖手段。`SEMANTIC_SIMILARITY` 优化的是「这两段文本像不像」，这和「这篇文档是否回答了这个问题」是微妙不同的问题，而且灌入路径与检索路径用的是同一个任务类型。

实践中它依然工作得不错，下面的结果可以证明。但它很可能是那里看到的距离分布被压缩的成因之一——所有结果都落在 0.15 到 0.30 之间，而不是散开来——如果你要挤检索质量，这是你第一个会去拧的旋钮，也是目前拧不动的那个。今天想设置它，只能在 Toolbox 之外做嵌入。

**写入工具**
这里是巧妙的地方。插入时你需要同一段文本两次——一次存成 `String`，一次嵌成向量列。让 LLM 把同一段字符串在两个参数里重复一遍既浪费又容易出错，所以 Toolbox 提供了 `valueFromParam`：一个镜像另一个参数取值的隐藏参数。它从不出现在工具清单里——agent 不知道它存在：

```text
kind: tool
name: insert_doc
type: clickhouse-sql
source: my-clickhouse
description: Indexes a new document and its vector embedding.
statement: |
  INSERT INTO vectors.documents (content, embedding) VALUES (?, ?)
parameters:
  - name: content
    type: string
    description: The text content to store.
  - name: text_to_embed
    type: string
    description: Hidden copy of content, embedded as a vector.
    valueFromParam: content
    embeddedBy: gemini-embedder
```

通过 MCP 向服务器要工具清单，`insert_doc` 只会返回一个属性：

```text
- execute_sql    | params: sql
- insert_doc     | params: content
- list_databases | params: none
- list_tables    | params: database
- search_docs    | params: query
```

**检索工具**
agent 给普通文本；Toolbox 负责嵌入并把向量绑到 `?`：

```text
kind: tool
name: search_docs
type: clickhouse-sql
source: my-clickhouse
description: Finds the most semantically similar documents to a query.
statement: |
  SELECT content, cosineDistance(embedding, ?) AS distance
  FROM vectors.documents
  ORDER BY distance ASC
  LIMIT 5
parameters:
  - name: query
    type: string
    description: The natural-language search query.
    embeddedBy: gemini-embedder
```

可选地，把它们归进一个 toolset，客户端就能只加载这两个：

```text
kind: toolset
name: semantic_search
tools:
  - insert_doc
  - search_docs
```

两条约束要记住。只有 `string` 类型的参数能声明 `embeddedBy`，配置解析器会在服务器启动前就拦住：

```text
ERROR "unable to parse config file at \"tools.yaml\": document 3: error unmarshaling
tool \"dim_probe\": … parameter type \"integer\" cannot specify 'embeddedBy'"
```

被引用的嵌入模型也必须在同一份配置里定义——但这一条**不**在解析时检查。指向不存在模型的工具能正常加载，第一次使用才失败，而这是糟糕得多的发现地点：

```text
ERROR "error embedding parameters: embedding model does not exist: does-not-exist"
```

### 第 3 步：跑起来

```shell
./toolbox --config tools.yaml   # listens on 127.0.0.1:5000
```

我一般直接打开自带的 UI `http://127.0.0.1:5000/ui`（启动服务器时加 `--ui`），亲眼看看加载了什么。但在接任何客户端之前，你可以直接从 shell 里试一个工具：

```shell
toolbox invoke search_docs '{"query":"making queries faster"}' \
  --config tools.yaml --log-level ERROR
```

如果你要往 `jq` 里管道，`--log-level ERROR` 很关键：Toolbox 会把启动日志和 JSON 结果一起写到 stdout，默认日志级别的输出不是合法 JSON。这个一行命令是验证嵌入凭据是否可用的最快方式，能让你在调试客户端集成之前就排除掉一类问题。

## 灌入语料

两行的 demo 说明不了语义检索是否真的在工作，所以我们灌一点有足够主题跨度、能被证伪的数据：57 篇短文档，分布在五个簇里——ClickHouse 内部实现、运维与 Kubernetes、通用编程、烹饪、山野徒步。真正语义化的检索应该在措辞要求时跨簇命中，在不需要时留在簇内。

灌入走的就是 `insert_doc` 工具本身，所以嵌入全由 Toolbox 完成。注意**在 1.9 里 `/api/tool/<name>/invoke` 这些 REST 端点是默认关闭的**，不带标志去访问会返回 `410 Gone`：

```json
{"status":"Gone","error":"/api native endpoints are disabled by default. Please use the standard /mcp JSON-RPC endpoint"}
```

用 `--enable-api` 启动服务器，同样的请求就返回 `200` 和正确排序的结果，所以想要更简单的客户端，REST 路径是可行的。我最终选了 MCP JSON-RPC，理由有两个：它不需要额外标志；而且它本来就是你的 agent 会用的传输方式，所以灌数据这条路径跑的是和生产流量相同的代码。

整个客户端大概二十行：

```py
def invoke(url: str, tool: str, arguments: dict) -> dict:
    """Call a tool over Toolbox's MCP JSON-RPC endpoint."""
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool, "arguments": arguments},
    }
    request = urllib.request.Request(
        f"{url}/mcp",
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        },
    )
    with urllib.request.urlopen(request) as response:
        body = json.load(response)
    if "error" in body:
        raise RuntimeError(body["error"]["message"])
    return body["result"]
```

`Accept: application/json, text/event-stream` 这个头是 streamable-HTTP MCP 传输规范要求的。Toolbox 1.9 恰好不带它也能应答，但还是带上——不花什么代价，而且这才是符合规范的客户端行为。

然后用一个小线程池把语料并发铺开：

```py
with ThreadPoolExecutor(max_workers=8) as pool:
    failures = [failure for failure in pool.map(insert, documents) if failure]
```

```text
$ python3 seed_documents.py --url http://127.0.0.1:5000
inserted 57/57 in 4.1s
```

57 篇文档 4 秒，并发 8，而且每一次里面都套了一次到 Vertex AI 的嵌入往返。确认落库结果：

```sql
SELECT count() AS docs, any(length(embedding)) AS dims
FROM vectors.documents
```

```text
   ┌─docs─┬─dims─┐
1. │   57 │  768 │
   └──────┴──────┘
```

再看存储开销，这比听起来有意思。但要小心你查的是哪些列：`data_uncompressed_bytes` 只覆盖列数据，而 `bytes_on_disk` 包含二级索引，直接比这两个数什么也说明不了。把索引单独拆出来：

```sql
SELECT sum(rows) AS docs,
       formatReadableSize(sum(data_uncompressed_bytes))              AS col_uncompressed,
       formatReadableSize(sum(data_compressed_bytes))                AS col_compressed,
       formatReadableSize(sum(secondary_indices_uncompressed_bytes)) AS idx_uncompressed,
       formatReadableSize(sum(secondary_indices_compressed_bytes))   AS idx_compressed,
       formatReadableSize(sum(bytes_on_disk))                        AS on_disk
FROM system.parts
WHERE database = 'vectors' AND table = 'documents' AND active
```

```text
   ┌─docs─┬─col_uncompressed─┬─col_compressed─┬─idx_uncompressed─┬─idx_compressed─┬─on_disk────┐
1. │   57 │ 178.36 KiB       │ 162.34 KiB     │ 100.77 KiB       │ 69.05 KiB      │ 231.85 KiB │
   └──────┴──────────────────┴────────────────┴──────────────────┴────────────────┴────────────┘
```

嵌入确实接近不可压缩——178.36 KiB 压到 162.34 KiB，压缩比 **1.1x**，而日志列、指标列常常能做到 10x 以上，因为高熵浮点没给编解码器留下任何可用的模式。（这个数字覆盖全部三列，但其中绝大部分是 `embedding`；`content` 只占几个 KiB。）而且这个规模下 HNSW 索引占了整个 part 的 **29.8%**，232 KiB 里占 69 KiB，而它相对 57 行的暴力扫描什么也没换来。所以如果你在问「小语料要不要加索引」：先别加。

## 检索

现在到了要么能用、要么不能用的环节。四个查询，它们与应被检索到的文档几乎没有共享关键词，每个取前三名及余弦距离：

**"making queries faster"**

```text
0.1653  Distributed tables fan a query out to shards and merge the partial results…
0.1708  Dictionaries hold reference data in memory so joins become key lookups…
0.1715  Reading fewer columns is the single biggest lever on scan performance…
```

**"why did my container get killed"**

```text
0.1833  The OOMKilled reason on a terminated container means it exceeded its memory limit…
0.2313  Liveness probes restart a container; readiness probes only remove it from…
0.2345  A pod stuck in CrashLoopBackOff is usually failing its own startup…
```

**"staying safe in bad weather on a hill"**

```text
0.1565  Pitching a tent on a slight rise keeps you dry when overnight rain pools…
0.1667  Mountain weather can turn within an hour, so carry a shell even on a clear morning.
0.2069  Navigating with a map and compass still works when the phone battery dies…
```

第二个是我最喜欢的：「why did my container get killed」把 OOMKilled 那条排到了第一，而除了 *killed* 和 *container* 两个词，这个查询与它毫无共享——没有「memory」，没有「limit」。三条结果全部留在那个十二篇的运维簇里，其他 45 篇一条没混进来。

然后是那个不太亮眼的：

**"what should I make for dinner"**

```text
0.2853  Sourdough starter needs feeding with equal parts flour and water roughly…
0.2943  Baking is closer to chemistry than cooking, so weigh your flour rather than…
0.3030  Distributed traces show where a request spent its time; metrics tell you…
```

前两条在正确的簇里，但一条分布式追踪笔记闯进了第三名，搅了这顿晚饭。整个结果集落在 0.28 到 0.30 之间，比好查询那组的 0.16–0.23 明显更平、更远。我的语料里压根没有一篇能回答「晚饭该做什么」的文档——它有的是烹饪**技法**，不是菜谱——而纯粹 top-k 检索无论如何都会返回 k 行，不管其中有没有一条配得上。生产里你会加一个距离阈值（`WHERE distance < 0.25`，用自己的数据调），让工具可以返回空，而不是返回噪声。一个拿到三条不相关结果的 agent，通常会想办法把它们用上。

## 用起来：MCP 客户端与应用 SDK

### 从 MCP 客户端（Claude Code、Gemini CLI……）

让客户端通过 HTTP 连到运行中的服务器：

```json
{
  "mcpServers": {
    "clickhouse-semantic-search": {
      "type": "http",
      "url": "http://127.0.0.1:5000/mcp/semantic_search"
    }
  }
}
```

`http://127.0.0.1:5000/mcp` 暴露文件里的每一个工具；在后面追加 toolset 名字就把范围限定到那个 toolset。

如果你不想维护一个长期运行的服务器，可以让客户端通过 stdio 自己拉起进程。这种形式同时解决了凭据加载问题，因为 MCP 客户端不会去 source 你的 shell profile：

```json
{
  "mcpServers": {
    "clickhouse-toolbox": {
      "command": "sh",
      "args": [
        "-c",
        "set -a; . \"$HOME/.config/clickhouse.env\"; set +a; exec toolbox --config /path/to/tools.yaml --stdio"
      ]
    }
  }
}
```

有个坑花掉了我比该花的多得多的时间，而它的真正原因并不显然。我把嵌入模型和向量工具加进了 `tools.yaml`，而一个已经在跑的 Toolbox 进程继续提供旧的三工具清单。`tools/list` 里没有 `insert_doc`，硬去调用则返回 `invalid tool name: tool with name "insert_doc" does not exist`——这会把你去追一个根本不存在的 YAML bug。

我的第一反应是热加载失效了。并没有：热加载工作正常，无论是就地追加还是原子替换，一两秒内就生效。真正的元凶是 **`${VAR}` 插值是对运行中进程的环境求值的**。那台服务器是在我把 `GOOGLE_CLOUD_PROJECT` 和 `GOOGLE_CLOUD_LOCATION` 加进 env 文件**之前**启动的，所以每次重载都撞上一个解析不了的变量，Toolbox——很合理地——保留最后一份能用的配置。让它难以察觉的是日志级别：

```text
WARN "error loading configs unable to parse config file at \"tools.yaml\":
error parsing environment variables: environment variable not found: \"GOOGLE_CLOUD_PROJECT\""
```

那是 `WARN`，不是 `ERROR`，埋在一堆请求日志里，而服务器大概是你一小时前在另一个终端启动的。所以：热加载是真的，语句和参数的改动可以依赖它；但任何引入**新环境变量**的改动都需要重启，因为运行中的进程看不到它 fork 时还不存在的变量。

现在从 agent 的视角看，交互是这样：

> **User:** 记一下这条：「ClickHouse skipping indexes store metadata about granules so queries can skip blocks that definitely don't match.」
>
> **Agent:** *调用 `insert_doc(content="ClickHouse skipping indexes store…")`* —— Toolbox 把内容复制到隐藏参数，嵌成 768 维向量，把两者绑进 INSERT。
>
> **User:** 关于「让查询更快」我存了什么？
>
> **Agent:** *调用 `search_docs(query="making queries faster")`* —— Toolbox 嵌入查询，ClickHouse 按余弦距离排序。

agent 的工具调用和数据库查询都是普通文本和普通 SQL。向量层是不可见的。

### 从应用代码

对自定义 agent，Toolbox 提供 Python、JavaScript/TypeScript、Go、Java 的客户端 SDK，以及 LangChain/LangGraph、LlamaIndex 和 Google ADK 的框架适配器。核心 Python SDK：

```shell
pip install toolbox-core
```

```py
import asyncio
from toolbox_core import ToolboxClient

async def main():
    async with ToolboxClient("http://127.0.0.1:5000") as client:
        # Load the toolset and hand the tools to your agent framework…
        tools = await client.load_toolset("semantic_search")

        # …or invoke a tool directly. The string is embedded server-side;
        # your application never touches a vector.
        search = await client.load_tool("search_docs")
        results = await search(query="how do I make queries faster?")
        print(results)

asyncio.run(main())
```

或者直接把工具塞进 LangGraph agent：

```py
from toolbox_langchain import ToolboxClient
from langgraph.prebuilt import create_react_agent

async with ToolboxClient("http://127.0.0.1:5000") as client:
    tools = client.load_toolset("semantic_search")
    agent = create_react_agent(model, tools)
```

两种方式下，嵌入这一步都留在服务端的 Toolbox 里——把 `gemini-embedding-001` 换成别的模型，或改一下维度，应用代码一行都不用动。

## 生产环境注意事项

在把它带出 demo 之前，有几件事值得知道：

- **批处理。** 如果一次调用里有多个嵌入参数用同一个模型，Toolbox 会把它们合并成一次嵌入 API 调用。但每一次**工具调用**仍然内联做嵌入——我的 57 篇文档就是 57 次到 Vertex AI 的独立往返，4.1 秒下没问题，一百万行时就非常有问。批量灌数据要在离线做嵌入，用正经的批处理管道加载（每次 `INSERT` 几万行，或者如果你必须细水长流就用 `async_insert=1`）。把 `insert_doc` 留给 agent 驱动的单条写入。
- **宁可返回空，不要返回噪声。** 正如晚饭那个查询所示，top-k 永远返回 k 行。给 agent 会据以行动的检索工具加上距离阈值。
- **是 driver 转义参数，不是 prepared statement。** 普通 `parameters` 由 `clickhouse-go` 从类型化值序列化并转义，这消除了注入类问题——但语句是以一条插值字符串到达服务器的，向量字面量也在里面，所以别把这描述成服务端绑定，并且要预期 `query_log` 里出现很肥的记录。Toolbox 还支持 `templateParameters`，用于表名之类的东西，而那是纯字符串替换、完全不转义，所以任何用户可控的内容都要留在普通参数里。
- **精确 vs. 近似。** 不带索引的 `cosineDistance` 是精确的、O(n)；`vector_similarity` 的 HNSW 索引让它近似且快。57 行的规模下，索引占 part 的 29.8% 却什么也没换来，所以这个量级暴力扫描就是全部故事。在切到 ANN 之前，先在自己的数据上测召回率。
- **你设不了嵌入任务类型。** `SEMANTIC_SIMILARITY` 是硬编码的，所以 Google 为检索推荐的非对称 `RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY` 组合用不上。如果你优化的正是检索质量，就在 Toolbox 之外做嵌入。
- **可观测性与鉴权。** Toolbox 开箱就发 OpenTelemetry traces（包含嵌入调用）和 metrics，工具也可以要求鉴权调用——在暴露 `insert_doc` 这类写工具之前值得先接上。
- **绑定地址与 origin。** 默认监听只绑回环，但 `--allowed-origins` 和 `--allowed-hosts` 都默认是 `*`，而且 Toolbox 每次启动都会警告 DNS rebinding 风险。要显式设置。

## 收尾

这个模式的价值远不止一张玩具文档表：任何带 `Array(Float32)` 列的 ClickHouse 表，都能用大约四十行 YAML 变成 agent 可检索的——你只需声明式地说明**哪些参数代表文本**、**哪个模型把它们变成向量**。同一套 `embeddedBy` 机制也驱动 Postgres 上的 pgvector，那是代码库里唯一另一个带向量格式化器的引擎。

粗糙的地方主要在管道而不是想法上——Gemini 是唯一的嵌入 provider，REST 端点要额外开关，新增环境变量的配置需要重启而不是重载。唯一不属于管道问题的，是硬编码的 `SEMANTIC_SIMILARITY` 任务类型，它给检索质量设了上限。考虑到 ClickHouse 在列式数据上的暴力向量性能，以及它日渐成熟的 HNSW 索引，这个组合——MCP Toolbox 负责 agent 边界、ClickHouse 负责存储与排序——仍然是我见过的从「表里有文本」到「我们的 agent 能语义检索它」最快的路径之一。

---

*MCP Toolbox 在 [github.com/googleapis/mcp-toolbox](https://github.com/googleapis/mcp-toolbox) 开源（Apache 2.0）。完整文档见 [mcp-toolbox.dev](https://mcp-toolbox.dev/documentation/introduction/)，包括 [ClickHouse 集成](https://mcp-toolbox.dev/integrations/clickhouse/source)与[嵌入模型参考](https://mcp-toolbox.dev/documentation/configuration/embedding-models/)。测试基于 Toolbox 1.9.0 与 ClickHouse Cloud 26.4.1。*

---

## 总结

- **`embeddedBy` 是整篇文章的核心机制**：它把「参数是文本、需要先转成向量」这件事从应用代码里搬进了 YAML 声明，agent 只需传字符串，向量在 Toolbox 内部生成并绑定。`valueFromParam` 则解决了「同一段文本既要存原文又要嵌向量」的重复传参问题。
- **安全模型要理解清楚**：参数不是 prepared statement，而是由 `clickhouse-go` 转义后内联成一条 SQL。这消除了手工拼字面量的注入，但语句全文（含向量）会进 `query_log`，高频检索要配 TTL 或采样。
- **维度必须三处对齐**：嵌入模型 `dimension`、列类型 `Array(Float32)` 的实际宽度、`vector_similarity` 索引的第三个参数。Toolbox 不知道索引宽度，不一致只会在插入/查询时报错。
- **小语料不要急着上 HNSW**：57 行时索引占 part 的 29.8% 却零收益，向量列的压缩比也只有 1.1x。等到几百万行、且实测召回可接受时再加索引。
- **top-k 必须配距离阈值**：否则「no answer」会变成三条无关噪声，而 agent 通常会硬用它们。
- 当前的硬约束有两个：嵌入 provider 只有 Gemini，`taskType` 固定为 `SEMANTIC_SIMILARITY`。要突破就去 Toolbox 之外做嵌入，把 Toolbox 只当作 agent 边界与 SQL 执行层。
