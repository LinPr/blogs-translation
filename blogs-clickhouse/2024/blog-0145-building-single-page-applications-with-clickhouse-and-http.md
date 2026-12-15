# 用 ClickHouse 构建单页应用

> 原文标题：Building single page applications with ClickHouse
> 原文链接：https://clickhouse.com/blog/building-single-page-applications-with-clickhouse-and-http
> 发布日期：2024-10-09

---

## 核心要点

- 「纯客户端」（client-only）架构省掉中间那层 API 服务器，让浏览器直接查 ClickHouse，适合单页应用、Demo 与 POC；ClickPy、CryptoHouse、adsb.exposed 三个公开 demo 就跑在这套模式上。
- ClickHouse 侧需要六项能力配合：HTTP 接口（8123 或 SSL 的 8443）、70 多种输出格式（含 20 种 JSON 子格式）、查询参数、基于角色的访问控制、查询复杂度限制、配额。
- 安全基线是「只走 HTTPS + 配好 CORS + 只读用户 + 单查询复杂度上限 + 按 IP 计价的配额」；设置只对单条查询生效，限总量必须靠 quota。
- `readonly=1` 的用户不能在查询时改设置；需要放开的设置用 `CHANGEABLE_IN_READONLY min=... max=...` 约束，而不是直接把 `readonly` 调到 2。
- 高频查询应走物化视图：把聚合从查询时挪到写入时，既躲开复杂度上限，也让 UI 更跟手。
- ClickHouse Cloud 的 Query Endpoints 把上面这些配置抽象成带 token 的 REST 端点，改查询不用重新部署应用。

## 导读

要在浏览器里做实时分析，传统做法是在数据库前架一层 Web 服务器来藏住凭证，代价是开发与扩容都要多养一套后端。这篇讲的是另一条路：把 ClickHouse 的 HTTP 接口直接暴露给单页应用，用 HTTPS、CORS、只读角色、查询复杂度限制和配额这几层配置把攻击面收住。文中给出了可直接照抄的 SQL、XML 与 JavaScript 片段，以及 ClickPy、CryptoHouse 这些线上 demo 的真实参数。读完你能判断自己的场景适不适合「纯客户端」架构，知道每一层该配什么，以及什么时候该改用 Query Endpoints。

---

## 引言

构建 UI 丰富的实时应用时，我们常常需要向数据库发起大量并发请求，用来填充页面上的各个部分。为了不在浏览器里暴露数据库凭证，惯例是在数据库和客户端之间放一台 Web 服务器。

对某些应用来说，这份额外的复杂度是必要的；但在构建单页应用、概念验证和 demo 时——此时用户需要快速迭代——它就太重了。开发者可以改而采用「纯客户端」架构，让浏览器直接查询数据库。本文梳理采用这种架构时、数据库侧几个关键的考量点。

> 单页应用在单个网页内动态更新内容，靠把所有渲染和逻辑都放在客户端处理来避免整页刷新，这类应用特别适合本文的做法，目标是交付无缝的用户体验。

我们会展示如何用 ClickHouse 实现这一点，同时确保数据库依然安全、不会被请求压垮。这需要利用几个简单却强大的特性，并复用几份配置配方——只要一点点 JavaScript，就能在几分钟内给已有应用安全地加上分析能力。

> 我们自己的许多公开 demo 都成功采用了同样的「纯客户端」做法，包括 [ClickPy](https://clickpy.clickhouse.com/)、[CryptoHouse](http://crypto.clickhouse.com) 和 [adsb.exposed](https://adsb.exposed/)，它们也都是单页应用。不过我们也理解，有些用户需要更高一层的安全性，希望通过增加 API 层来缩小攻击面。为此，ClickHouse Cloud 提供了 Query Endpoints。

## 背景

传统上，Web 应用遵循经典的客户端—服务器架构。在这个模型里，前端通过 API 与后端服务器通信，由服务器负责数据库交互。

![server-only.png](https://cms.clickhouse-dev.com:1337/uploads/server_only_4b59ce9d30.png)

这种部署要求开发者构建并维护复杂的后端基础设施，给开发流程加上层层复杂度，拖慢迭代周期。这种架构之所以长期占据主流，主要是因为人们担心从前端直接访问数据库、把数据库暴露到公网会带来安全问题，因此必须有安全的 API 通信。但该架构本身也有内在的复杂度，还带来额外的扩容难题——后端服务器需要精心管理和手工调优才能有效应对增长。总的来说，这让 Web 应用的开发与维护既费资源又不高效。

![client-only.png](https://clickhouse.com/uploads/client_only_9ed567ede1.png)

近几年，允许在浏览器端的客户端代码里直接访问数据库的做法越来越流行。Firebase 让这种构建 Web 应用的方式广为人知，尤其是它的 Firebase Realtime Database：它引入了「浏览器端访问 + 安全规则」的概念，规则可以通过 token 管理，包括匿名认证 token。

Firebase 在前端驱动开发社区中的流行把这一实践固定了下来，Supabase 等其它服务随后采纳并改造，用于 PostgreSQL 系数据库。它简化了开发、加快了迭代——不再需要复杂的后端基础设施；扩容也被下放给数据库，因而更简单。

不过，这类数据库服务通常针对事务型负载优化：用来存应用状态很合适，但不太适合在超大数据集上做分析与丰富可视化。好在只要一点配置，ClickHouse 就能部署进这套架构。

> 以下建议面向希望用 ClickHouse 搭建纯客户端架构的用户。如果你想要更省心的体验，我们推荐 ClickHouse Cloud 的 Query Endpoints——它把大量复杂度抽象掉了，让你通过可配置的 REST 端点消费 ClickHouse 的快速分析查询能力。

## 用 ClickHouse 支撑单页应用

ClickHouse 有几项关键特性，使它能够用于纯客户端架构：

* **[HTTP 接口与 REST API](https://clickhouse.com/docs/en/interfaces/http)** —— 让「用 JavaScript 发 SQL 查 ClickHouse」变得非常简单。默认情况下 ClickHouse 监听 8123 端口，SSL 则是 8443 端口，ClickHouse Cloud 暴露的正是后者。该接口支持 HTTP 压缩和会话。
* **[输出格式](https://clickhouse.com/docs/en/interfaces/formats)** —— 支持 70 多种输出数据格式，其中 JSON 有 20 种子格式，方便 JavaScript 解析。
* **[查询参数](https://clickhouse.com/docs/en/interfaces/http#cli-queries-with-parameters)** —— 让查询可以模板化，并且对 SQL 注入保持健壮。
* **[基于角色的访问控制](https://clickhouse.com/docs/en/operations/access-rights)** —— 让管理员能限制对特定表和特定行的访问。
* **[查询复杂度限制](https://clickhouse.com/docs/en/operations/settings/query-complexity)** —— 把用户限制为只读，同时限制查询复杂度和可用的资源。
* **[配额](https://clickhouse.com/docs/en/operations/quotas)** —— 限制来自任一特定客户端的查询数量，避免失控或恶意的客户端压垮数据库。

例如下面这段，我们查询 ClickPy 实例，找出最近 30 天下载量最高的 Python 包。注意这里用了 `play` 用户和 `FORMAT JSONEachRow`（默认是 [`TabSeparated`](https://clickhouse.com/docs/en/interfaces/formats#tabseparated)），要求数据以美化后的 JSON 返回。

```bash
echo 'SELECT project, sum(count) as c FROM pypi.pypi_downloads GROUP BY project ORDER BY c DESC LIMIT 3 FORMAT JSONEachRow' | curl -u play: 'https://clickpy-clickhouse.clickhouse.com' --data-binary @-

{"project":"boto3","c":"27234697969"}
{"project":"urllib3","c":"17015345004"}
{"project":"botocore","c":"15812406924"}
```

这些特性提供了必要的积木，让 ClickHouse 可以从浏览器查询；但它们必须被仔细配置和落位——尤其是把实例暴露到公网的时候。下面这几层配置就是全部的安全边界，从传输一直收到负载形态：

{{< figure src="/images/posts/clickhouse/blog-0145-building-single-page-applications-with-clickhouse-and-http/01-flow.svg" caption="纯客户端架构的六道闸门：HTTPS 只管传输、CORS 只管来源、角色与行列策略管可见数据、复杂度设置管单条查询、配额管总量、物化视图管「别让查询跑到那么重」。" >}}

下面描述这些最佳实践时，我们只聚焦读请求。在开发面向公网的纯客户端应用时，这通常也是唯一适合放行的请求类型。我们还假设所有客户端（真实用户）都用同一个用户名发查询。不过这些原则很容易扩展到多个 ClickHouse 用户。

### 只走 HTTPS

对面向公网的应用来说，大多数查询用的用户凭证会出现在浏览器里，任何打开网络面板的开发者都能看到。虽然这些凭证不该被视为敏感，但应用有可能允许用户修改请求所用的用户名和密码。这些凭证应当被保护，因此只能通过安全连接传输。关于如何为开源版 ClickHouse 配置 TLS 并暴露 HTTPS 接口，见[这里](https://clickhouse.com/docs/en/guides/sre/configuring-ssl)。

举个例子：想象一个类似 ClickHouse play 环境的应用，用户注册账号后就可以修改用户名和密码。这个用户可能拥有更高的权限或更高的配额。

> ClickHouse Cloud 只在 8443 端口上暴露安全的 HTTP 接口。

### 允许跨域请求

为了让浏览器能从托管在其它域名下的应用对 ClickHouse 发起查询，应当在 ClickHouse 中启用[跨域请求](https://ieftimov.com/posts/deep-dive-cors-history-how-it-works-best-practices/)。在 ClickHouse Cloud 中这是默认开启的：

```bash
curl -X OPTIONS -I https://clickpy-clickhouse.clickhouse.com -H "Origin: localhost:3000"

HTTP/1.1 204 No Content
Date: Fri, 27 Sep 2024 13:30:36 GMT
Connection: Close
Access-Control-Allow-Origin: *
Access-Control-Allow-Headers: origin, x-requested-with, x-clickhouse-format, x-clickhouse-user, x-clickhouse-key, Authorization
Access-Control-Allow-Methods: POST, GET, OPTIONS
Access-Control-Max-Age: 86400
```

开源版用户可以通过修改 config.xml 中的相应设置来启用。请按[常规最佳实践](https://ieftimov.com/posts/deep-dive-cors-history-how-it-works-best-practices/)来配置，并想清楚你是只想把自己应用的域名放进白名单，还是允许别人在更宽泛的场景里使用你的 ClickHouse 数据。

```xml
<!-- It is off by default. Next headers are obligate for CORS.-->
<http_options_response>
   <header>
       <name>Access-Control-Allow-Origin</name>
       <value>*</value>
   </header>
   <header>
       <name>Access-Control-Allow-Headers</name>
       <value>origin, x-requested-with</value>
   </header>
   <header>
       <name>Access-Control-Allow-Methods</name>
       <value>POST, GET, OPTIONS</value>
   </header>
   <header>
       <name>Access-Control-Max-Age</name>
       <value>86400</value>
   </header>
</http_options_response>
```

> 💡 **译注**：CORS 的预检（OPTIONS）请求走的是 `http_options_response` 这一段独立配置，而不是常规的查询响应头。原因是预检请求不带 SQL、也不该被当成一次查询，ClickHouse 只是直接回一组固定 header。把 `Access-Control-Allow-Origin` 写成 `*` 意味着任何站点都能从浏览器直连你的实例——在只读 + 配额的场景下可以接受，但只要实例里有不该被外部读到的东西，就该收窄成具体域名。

### 通常用 JSON 格式

JavaScript 原生支持 JSON，所以它是 Web 开发里首选的数据交换格式。ClickHouse 支持 20 多种 JSON 格式，每种都有细微差别。总的来说，[JSON 格式](https://clickhouse.com/docs/en/interfaces/formats#json)给出最结构化、最完整的响应：包含列及其类型的信息、数据本身，以及查询统计。我们可以用 [fetch API](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API) 来试一下：

```javascript
const credentials = btoa('play:');
const response = await fetch('https://clickpy-clickhouse.clickhouse.com', {
	method: 'POST',
	body: 'SELECT project, sum(count) as c FROM pypi.pypi_downloads GROUP BY project ORDER BY c DESC LIMIT 3 FORMAT JSON',
	headers: {
  	'Authorization': `Basic ${credentials}`,
  	'Content-Type': 'application/x-www-form-urlencoded'
	}
  });

const data = await response.json();
console.log(JSON.stringify(data, null, 2));
```

```json
{
  "meta": [
    {
      "name": "project",
      "type": "String"
    },
    {
      "name": "c",
      "type": "Int64"
    }
  ],
  "data": [
    {
      "project": "boto3",
      "c": "27234697969"
    },
    {
      "project": "urllib3",
      "c": "17015345004"
    },
    {
      "project": "botocore",
      "c": "15812406924"
    }
  ],
  "rows": 3,
  "rows_before_limit_at_least": 695858,
  "statistics": {
    "elapsed": 0.057031395,
    "rows_read": 1046002,
    "bytes_read": 32165070
  }
}
```

这个格式还有若干变体，例如 [JSONObjectEachRow](https://clickhouse.com/docs/en/interfaces/formats#jsonobjecteachrow) 和 [JSONColumnsWithMetadata](https://clickhouse.com/docs/en/interfaces/formats#jsoncolumnsmonoblock)，用户发现它们在某些场景下更好解析。这些格式都把响应包在一个外层 JSON 对象里，因此需要把整个 payload 解析并加载进内存。响应较小时这基本不用担心；响应较大时，用户可以考虑 `EachRow` 家族里的格式，它们更容易用 [Streams API](https://developer.mozilla.org/en-US/docs/Web/API/Streams_API) 解析，[这个简单示例](https://gist.github.com/gingerwizard/7ed6ffd76fb568ee8e24bce38ca9ce8a)演示了做法。这些格式——例如 [JSONEachRow](https://clickhouse.com/docs/en/interfaces/formats#jsoneachrow)、[JSONCompactEachRow](https://clickhouse.com/docs/en/interfaces/formats#jsoncompacteachrow) 和 [JSONEachRowWithProgress](https://clickhouse.com/docs/en/interfaces/formats#jsoneachrowwithprogress)——严格来说并不是格式良好的 JSON，更接近 NDJSON，因此可以边读边解析。

其它格式则是 TSV 和 CSV 的变体，方便把数据直接下载下来。对于需要在超大数据量上追求高性能的用户，例如要用 [Perspective](https://perspective.finos.org/) 这类 WebAssembly 库来渲染，ClickHouse 还支持 Arrow 和 ArrowStream 格式。例子见[这里](https://clickhouse.com/blog/streaming-real-time-visualizations-clickhouse-apache-arrow-perpsective)。

### 查询统计、会话与错误处理

ClickHouse 的 HTTP 接口允许把查询统计作为响应头返回，用来描述查询的进度。这些头不好读，一般来说，我们推荐用 [`JSONEachRowWithProgress`](https://clickhouse.com/docs/en/interfaces/formats#jsoneachrowwithprogress) 格式来获取运行中查询的统计信息。

用户也可以读 `X-ClickHouse-Summary` 头，它汇总了读取的行数、字节数和执行时间。

```bash
echo 'SELECT project, sum(count) as c FROM pypi.pypi_downloads GROUP BY project ORDER BY c DESC LIMIT 3 FORMAT JSONEachRow' | curl -i -u play: 'https://clickpy-clickhouse.clickhouse.com' --data-binary @-

HTTP/1.1 200 OK
Date: Fri, 27 Sep 2024 15:02:22 GMT
Connection: Keep-Alive
Content-Type: application/x-ndjson; charset=UTF-8
X-ClickHouse-Server-Display-Name: clickhouse-cloud
Transfer-Encoding: chunked
X-ClickHouse-Query-Id: f05b0e25-8b9d-4d28-ad79-fe31e34acfbf
X-ClickHouse-Format: JSONEachRow
X-ClickHouse-Timezone: UTC
Keep-Alive: timeout=10
X-ClickHouse-Summary: {"read_rows":"1046002","read_bytes":"32165070","written_rows":"0","written_bytes":"0","total_rows_to_read":"1046002","result_rows":"0","result_bytes":"0","elapsed_ns":"45896728"}

{"project":"boto3","c":"27234697969"}
{"project":"urllib3","c":"17015345004"}
{"project":"botocore","c":"15812406924"}
```

注意，除非请求里带上查询参数 [`wait_end_of_query=1`](https://clickhouse.com/docs/en/interfaces/http#response-buffering)，否则这份汇总统计可能不代表整个查询的执行结果。不加这个设置时，响应是流式返回的，头里的数值在查询完成之前就已经发出去了。加上这个设置后，响应只会在查询完成后返回，统计是准确的。但要清楚，这会让响应在服务端缓冲（可能消耗大量内存），并推迟响应开始返回的时间，因此读取行数很多时并不合适。

> 💡 **译注**：这是 HTTP 接口的一个本质约束——响应头必须先于响应体发出，所以「整条查询花了多少」这件事在流式模式下无从得知。`wait_end_of_query=1` 是用「先攒完再发」换取统计准确，代价是内存驻留和首字节延迟。前端做进度条时正确的选择是 `JSONEachRowWithProgress`，让进度作为数据行流式推到浏览器，而不是盯着 header。

用户还应当熟悉错误处理。收到语法正确的查询后，ClickHouse 会尽可能发送结果（除非设置了 [`wait_end_of_query=1`](https://clickhouse.com/docs/en/interfaces/http#response-buffering)），响应码为 200。如果查询执行到后面（可能是几小时之后）才出错，流可能被终止，payload 里带着错误信息——参见[这个例子](https://pastila.nl/?0326f8a4/d1d68e3002b4a710bef9ef0a8ac903ef#Mg/lU+udbyoDt+pe4VCASw==)。这需要用户自己处理。

借助 [`wait_end_of_query=1`](https://clickhouse.com/docs/en/interfaces/http#response-buffering) 也[只能部分缓解](https://clickhouse.com/docs/en/interfaces/http#http_response_codes_caveats)。因此，如果你要自己处理响应，我们始终建议检查处理结果，确认它是正确的。

### 直接用客户端库就好

除了最简单的用例之外，**我们建议用户直接用官方 Web 客户端**。这个客户端支持大多数常见请求格式，并且正确处理会话、压缩、错误以及[长查询策略](https://github.com/ClickHouse/clickhouse-js/blob/5c08c5e977c55a7af5ca4cfefa3654c3878efbfe/examples/long_running_queries_timeouts.ts#L11)。流式 SELECT 通过一个[经过优化](https://github.com/ClickHouse/clickhouse-js/blob/main/packages/client-web/src/result_set.ts#L68)的简单接口暴露，额外好处是提供类型化接口。

```javascript
import { createClient } from '@clickhouse/client-web';

void (async () => {
 const client = createClient( {
     url: 'https://clickpy-clickhouse.clickhouse.com',
     username: 'play'
   }
 );
 const rows = await client.query({
   query:
     'SELECT project, sum(count) as c FROM pypi.pypi_downloads GROUP BY project ORDER BY c DESC LIMIT 3',
   format: 'JSONEachRow',
 });
 const result = await rows.json();
 result.map(row => console.log(row));
 await client.close();
})();
```

### 使用查询参数

[查询参数](https://clickhouse.com/docs/en/interfaces/http#cli-queries-with-parameters)让查询可以模板化，避免把 SQL 语句当字符串拼接，比如界面上的筛选值变化时。**用户应始终优先使用查询参数而不是字符串拼接**，ClickHouse 保证前者对 SQL 注入攻击是健壮的。Web 客户端提供了干净的接口来利用这个能力。

```javascript
import { createClient } from '@clickhouse/client-web';

void (async () => {
 const client = createClient({
   url: 'https://clickpy-clickhouse.clickhouse.com',
   username: 'play',
 });
 const rows = await client.query({
   query:
     'SELECT sum(count) as c FROM pypi.pypi_downloads WHERE project = {project:String}',
   format: 'JSONEachRow',
   query_params: {
     project: 'clickhouse-connect',
   }
 });
 const result = await rows.json();
 result.map(row => console.log(row));
 await client.close();
})();
```

### 最小权限原则

在授予用户访问表的权限时，始终采用最小权限原则——ClickHouse 遵守这一原则，新建用户默认没有任何权限（除非被分配了默认角色）。

提示：如果要创建的用户只用于纯客户端请求，设置密码通常没有意义，因为凭证对应用的使用者可见。要创建一个无密码用户：

```sql
-- oss
CREATE USER play IDENTIFIED WITH no_password;
-- clickhouse cloud
CREATE USER play IDENTIFIED WITH double_sha1_hash BY 'BE1BDEC0AA74B4DCB079943E70528096CCA985F8';
```

一般来说我们建议创建一个角色，以备将来需要更多用户（目前假设所有客户端都用同一个用户），并给它授予下面这些权限。

首先要确定这个 Web 用户应该能访问哪些表、哪些列——相应地授予 `SELECT`。例如下面这样，允许任何拥有 `play_role` 的用户读取 `pypi` 库里的所有表（和列）；而对这个角色来说，`github` 库里 `events` 表只限于读取 `event_type` 和 `actor_login` 两列（必须显式列出，不允许写 `*`）。

注意我们还把这个角色授予了前面创建的 `play` 用户。

```sql
-- create the role
CREATE ROLE play_role;
-- limit read on the columns event_type, actor_login for the github.events table
GRANT SELECT(event_type, actor_login ) ON github.events TO play_role;
-- allow select on all tables in the pypi database
GRANT SELECT ON pypi.* TO play_role;
-- grant the role to the user
GRANT play_role TO play;
```

> 还可以施加基于行的策略，让用户只能看到某张表中特定的行。详情见[这里](https://clickhouse.com/docs/en/sql-reference/statements/create/row-policy)。

#### 只读与常用限制

以上创建了一个只有 `SELECT` 权限的受限用户。我们可以通过创建[设置配置文件](https://clickhouse.com/docs/en/operations/settings/settings-profiles)（settings profile）并把它应用到角色上，来施加更多约束。

这个配置文件应进一步把用户限制为只读操作，即为该用户的角色设置 `read_only=1`。这会把用户限制在只读查询上，同时阻止那些会修改会话上下文或更改设置的查询。虽然这给用户加上了只读限制，但并没有限制他们执行复杂查询的能力。为此，我们可以往配置文件里加[查询复杂度限制](https://clickhouse.com/docs/en/operations/settings/query-complexity)。

这些限制可以精细控制执行的各个方面。相关设置数量庞大，但至少我们建议下面这些：

- [`max_execution_time`](https://clickhouse.com/docs/en/operations/settings/query-complexity#max-execution-time) —— 单条查询的最长执行时间。
- [`max_rows_to_read`](https://clickhouse.com/docs/en/operations/settings/query-complexity#max-rows-to-read) 与 [`max_bytes_to_read`](https://clickhouse.com/docs/en/operations/settings/query-complexity#max-bytes-to-read) —— 单条查询最多读取的行数和字节数。
- [`max_result_rows`](https://clickhouse.com/docs/en/operations/settings/query-complexity#setting-max_result_rows) 与 [`max_result_bytes`](https://clickhouse.com/docs/en/operations/settings/query-complexity#max-result-bytes) —— 响应里最多返回的行数和字节数。
- [`max_memory_usage`](https://clickhouse.com/docs/en/operations/settings/query-complexity#settings_max_memory_usage) —— 单条查询允许使用的最大内存。
- [`max_bytes_before_external_group_by`](https://clickhouse.com/docs/en/operations/settings/query-complexity#settings-max_bytes_before_external_group_by) —— GROUP BY 在溢写到磁盘之前允许占用的内存。

举个例子，下面是 [play.clickhouse.com](https://play.clickhouse.com) 上给 play 用户使用的设置配置文件，取值都经过了斟酌。

```sql
CREATE SETTINGS PROFILE `play` SETTINGS readonly = 1, max_execution_time = 60, max_rows_to_read = 10000000000, max_result_rows = 1000, max_bytes_to_read = 1000000000000, max_result_bytes = 10000000, max_network_bandwidth = 25000000, max_memory_usage = 20000000000, max_bytes_before_external_group_by = 10000000000, enable_http_compression = true
--assign settings profile to the role
ALTER USER play SETTINGS PROFILE play_role
```

**重要的一点：这些设置都是「每查询」生效的**。要限制查询的**数量**，我们需要配额（见下文）。

默认情况下，查询超出这些限制就会抛错。如果应用只有一组固定的查询，这种行为是可以接受的，其主要意图是拦住滥用者。但在某些场景下，你可能希望用户在触达限制（比如读取行数）时拿到部分结果。例如 CryptoHouse 就是这种情况：用户可以跑任意 SELECT，我们把当前已有的结果返回给他。

要做到这一点，把配置里受限制的设置项的溢出模式设为 `break`。例如设置 [`result_overflow_mode = 'break'`](https://clickhouse.com/docs/en/operations/settings/query-complexity#result-overflow-mode) 会在达到 [`max_result_rows`](https://clickhouse.com/docs/en/operations/settings/query-complexity#setting-max_result_rows) 设定的上限时中断执行。

> 注意返回的行数会多于 `max_result_rows`，且是 [`max_block_size`](https://clickhouse.com/docs/en/operations/settings/settings#setting-max_block_size) 与 [`max_threads`](https://clickhouse.com/docs/en/operations/settings/settings#max_threads) 的倍数，因为执行是在 block 这一层被中断的。

我们通常还发现 [`read_overflow_mode=break`](https://clickhouse.com/docs/en/operations/settings/query-complexity#read-overflow-mode) 这个设置同样有用：读取行数过多时它会中断执行，并返回当前已有的结果。用户可以通过比较汇总统计里的 read_rows 和已知上限来发现这种中断（并给出提示）。

#### 必要时放开设置

被配置为只读（通过 `readonly=1`）的用户不能在查询时更改设置。这通常正是我们想要的，但有些场景下放开也有道理。例如 `max_execution_time` 需要[允许 Grafana 为只读用户修改](https://clickhouse.com/docs/en/integrations/grafana#2-making-a-read-only-user)。此外，你可能希望用户能根据预期结果集大小自选是否启用响应压缩（这需要 `enable_http_compression=1`）。

比起用 `readonly=2`（允许用户修改所有设置），我们建议对设置施加[约束](https://clickhouse.com/docs/en/operations/settings/constraints-on-settings)。约束允许用户在指定范围内修改被点名的设置项。

这些约束通过 `min` 和 `max` 为数值型设置指定可接受区间。接受枚举值的设置可以通过 [`changeable_in_readonly`](https://clickhouse.com/docs/en/operations/settings/constraints-on-settings) 约束声明为可修改——即使 `readonly` 为 1，被指定的设置项也能在定义的 min/max 范围内调整。否则在 `readonly=1` 时设置项无法更改。

只有在 clickhouse.xml 配置里启用了 `settings_constraints_replace_previous`，[`changeable_in_readonly`](https://clickhouse.com/docs/en/operations/settings/constraints-on-settings) 才可用。

```xml
<access_control_improvements>
 <settings_constraints_replace_previous>true</settings_constraints_replace_previous>
</access_control_improvements>
```

举例来说，考虑下面这个配置文件：

```sql
CREATE SETTINGS PROFILE `play` SETTINGS readonly = 1,  max_execution_time = 2, enable_http_compression = false
```

它禁止使用该设置配置文件的用户启用 HTTP 压缩，并把执行时间限制在 2 秒。因此下面这些查询全部失败：

```bash
echo "SELECT sleep(3)" | curl -s -u play: 'https://clickpy-clickhouse.clickhouse.com
' --data-binary @-
Code: 159. DB::Exception: Timeout exceeded: elapsed 2.002346261 seconds, maximum: 2. (TIMEOUT_EXCEEDED) (version 24.6.1.4501 (official build))

echo "SELECT sleep(1) SETTINGS enable_http_compression=1" | curl -u play: 'https://clickpy-clickhouse.clickhouse.com?compress=true' --data-binary @- -H 'Accept-Encoding: gzip' --output -
Code: 164. DB::Exception: Cannot modify 'enable_http_compression' setting in readonly mode. (READONLY) (version 24.6.1.4501 (official build))
```

我们可以用约束修改设置配置文件，允许这两个设置被改动。

```sql
ALTER SETTINGS PROFILE `play` SETTINGS readonly = 1, max_execution_time = 10 CHANGEABLE_IN_READONLY min=1 max=60, enable_http_compression = false CHANGEABLE_IN_READONLY
```

前面那两个查询现在就可以执行了：

```bash
echo "SELECT sleep(3) SETTINGS max_execution_time=4" | curl -s -u play_v2: 'https://k5u1q15mc4.us-central1.gcp.clickhouse.cloud' --data-binary @-
0

echo "SELECT sleep(1) SETTINGS enable_http_compression=1" | curl -u play_v2: 'https://k5u1q15mc4.us-central1.gcp.clickhouse.cloud?compress=true' --data-binary @- -H 'Accept-Encoding: gzip' --output -
（gzip 压缩后的二进制输出，此处不可读）
```

### 施加配额

前面所有设置都只约束单条查询，对整体的查询吞吐没有任何限制。一个恶意用户即使单条查询被限住了，仍然可以并发跑上千条查询，把可用资源吃光。

要限制某个特定用户名的查询数量，我们可以创建配额并应用到已分配的角色上。配额限制的是单位时间内的查询次数。重要的一点是：很多真实用户或客户端是用同一个用户名发查询的。我们希望配额作用在每一个这样的客户端上，而不只是作用在用户名上——否则单个恶意客户端就能把所有人的额度耗尽。

为此，我们按 IP 地址来给配额计价。这样限制就是按 IP 分别跟踪的。举例来说，下面创建一个名为 `play` 的配额，允许每分钟最多 2 条查询，并把它分配给 play_role。

```sql
CREATE QUOTA play KEYED BY ip_address FOR INTERVAL 1 minute MAX queries = 2 TO play_role
```

用 play 之外的用户查询，很容易就超出这个配额限制：

```bash
echo "SELECT sum(number) FROM numbers(1000)" | curl -u play_v2: 'https://k5u1q15mc4.us-central1.gcp.clickhouse.cloud' --data-binary @-
Code: 201. DB::Exception: Quota for user `play_v2` for 60s has been exceeded: queries = 2/1. Interval will end at 2024-09-27 16:52:00. Name of quota template: `play_v2`. (QUOTA_EXCEEDED) (version 24.6.1.4501 (official build))
```

> 在 ClickHouse Cloud 中，配额是按副本计算的。设定数值时务必考虑这一点。

> 💡 **译注**：`KEYED BY ip_address` 这个细节决定了配额到底是「限人」还是「限连接」。因为纯客户端架构里所有访客共用同一个 `play` 用户，如果按用户名计价，一个人刷完额度全站就都查不了了；按 IP 计价至少能把不同访客的额度隔离开。但要清楚它并非可靠的滥用防护——同一出口 NAT 后面的所有用户会共享一个额度，而对端换个 IP 就能重置。

### 不同角色用不同用户

开发功能时，我们常常希望应用的不同功能部分有不同限制。例如，执行查询的用户名可能被限制为每小时能跑多少条查询；反过来，你可能有个组件需要定期刷新来展示某个统计数字。这份数据可能来自物化视图，需要每秒更新一次——比普通用户快得多。

![clickpy-users.png](https://cms.clickhouse-dev.com:1337/uploads/clickpy_users_0fae2004b7.png)

要做到这一点，我们通常建议按需创建不同的用户，配不同的角色和配额。CryptoHouse 就是这个路子：执行查询的 `crypto` 用户被限制为每小时 120 条查询；而用来在查询执行过程中拉取进度的用户则是 `monitor`，它的配额上限高得多，但反过来被限制在特定的表上。

### 用物化视图

我们建议开发者确保高频执行的查询打在物化视图上。最简单地说，ClickHouse 里的物化视图就是一条查询，它在一张表收到插入时触发。关键点在于：物化视图本身不持有任何数据，它只是对插入的行执行一次查询，再把结果送到另一个「目标表」存储起来。

（原文此处嵌入了一段关于物化视图的 YouTube 视频：<https://www.youtube.com/watch?v=QUigKP7iy7Y>）

重要的是，这条查询可以把行聚合成更小的结果集，让针对目标表的查询跑得更快。这种做法实际上把计算从查询时挪到了写入时，既避免查询撞上复杂度限制，又把单条查询所需的资源压到最低，从而让 UI 尽可能跟手。

在我们[广受欢迎的 ClickPy demo](https://clickpy.clickhouse.com/) 里就用了这个技巧，它让用户能对 Python 包做分析。示例视图和实现细节见[这里](https://github.com/ClickHouse/Clickpy?tab=readme-ov-file#a-real-example)。

### 利用压缩

ClickHouse 的 HTTP 端点同时支持请求压缩和响应压缩。对上面提到的这些文本格式，我们建议使用 HTTP 响应压缩。由于读请求通常很小，开发纯客户端应用时一般只需要响应压缩。我们建议只在流式返回大响应、且网络成为瓶颈时才启用压缩——压缩会带来服务端的 CPU 开销，可能拖慢响应时间。和往常一样，压测、度量，再决定。

只要为用户设置了 `enable_http_compression=1`（或在请求里设置），就可以在 `Accept-Encoding: compression_method` 头里指定期望的压缩方法，[支持多种选项](https://clickhouse.com/docs/en/interfaces/http#compression)。

```javascript
const client = createClient( {
    url: 'https://clickpy-clickhouse.clickhouse.com',
    username: 'play',
     compression: {
       response: true
   }
  }
);
```

如果需要压缩，我们推荐 ClickHouse JS Web 客户端，它支持[用 gzip 做响应压缩](https://clickhouse.com/docs/en/integrations/javascript#compression)（如上所示），并会自动设置所需的 header 和 settings。

### 预定义 HTTP 接口

开源版用户可以用预定义 HTTP 接口把 SQL 从客户端抽象出去。这个特性让 ClickHouse 暴露一个端点，调用方把参数传进来，参数被注入到一条预定义的 SQL 查询里，再把响应返回给用户。对于简单的业务应用，这可以简化客户端代码——客户端只需对接一个有限的 REST API。前面讲的那些原则同样可以施加到调用这个接口的用户上，以落实访问限制和配额。

### ClickHouse Cloud 的 Query Endpoints

预定义 HTTP 接口有其局限，尤其是要实施变更或新增端点都得改 clickhouse.xml 配置。

> 有些用户也可能不太愿意直接暴露自己的 ClickHouse HTTP 接口。Query Endpoints 通过限定可执行的查询来缓解这些顾虑，从而缩小攻击面。

ClickHouse Cloud 通过 [Query Endpoints](https://clickhouse.com/docs/en/get-started/query-endpoints) 提供了一个类似但更先进的能力，采用基于 token 的认证机制。除了模板化查询之外，用户还能给端点分配角色（通过角色施加设置约束和配额），并按端点配置 CORS。这些端点随时可以在 ClickHouse Cloud 的统一控制台里添加或修改。

（原文此处嵌入了一段关于 Query Endpoints 的 YouTube 视频：<https://www.youtube.com/watch?v=uIh7V3Wnsb4>）

API 端点不只是简化了接口——它还带来了关注点分离。除了让更新应用查询变得更简单（不必改代码或重新部署），它还让团队能轻松地把分析能力开放出去，而不需要写 SQL，也不需要直接操作另一个团队拥有的 ClickHouse 数据库。我们上面列出的所有最佳实践都被抽象在这些端点后面，开发者只需对接简单的 REST API 端点。

想看一个实例，我们推荐[这篇博客](https://clickhouse.com/blog/adding-analytics-to-an-application-with-clickhouse-query-endpoints)。

## 结语

纯客户端架构对小应用、demo 和单页应用来说可能非常理想：它简化开发、加快迭代，并把扩容的顾虑下放给数据库。但这要求目标数据库既提供 HTTP 接口，也具备让数据库可以被安全地暴露给客户端所需的那些特性。Firebase 和 Supabase 已把这种架构在 OLTP 负载上普及开来，而 ClickHouse 拥有的特性足以让它在实时分析场景里被采纳。我们给出了在这样一种架构里使用 ClickHouse 的完整配置建议。如果你想要更省心的体验，ClickHouse 的 Query Endpoints 把大量复杂度抽象掉了，让你通过简单的 REST 端点消费 ClickHouse 的快速分析查询能力。

## 总结

- **纯客户端架构解决的是「省掉一层后端」，不是「省掉安全」。** 省下的是 API 服务器的开发与扩容成本，换回来的是把数据库直接暴露在公网，安全性必须靠 ClickHouse 自身配置层层兜住。
- **六道闸门缺一不可：**HTTPS（8443）→ CORS 白名单 → 用户/角色/行列策略 → `readonly` 与查询复杂度限制 → 按 IP 计价的 quota → 物化视图降负载。漏掉任何一层，其余层的作用都会被打折扣。
- **单查询限制和总量限制是两件事。** `max_execution_time`、`max_result_rows` 这些设置只作用于一条查询；要防住「一个人并发几千条查询」，必须另建 `CREATE QUOTA ... KEYED BY ip_address`。
- **放权要用约束，不要用 `readonly=2`。** `CHANGEABLE_IN_READONLY min=... max=...` 只在指定区间内放开被点名的设置项（例如 Grafana 需要改的 `max_execution_time`），比整体放开安全得多，前提是配置里启用了 `settings_constraints_replace_previous`。
- **要部分结果就把 overflow mode 设成 `break`。** 达到 `max_result_rows` 时中断而不是抛错，用户拿到当前结果；注意实际行数会是 `max_block_size`/`max_threads` 的倍数，略多于上限。
- **不想自己维护这套配置，就用 Query Endpoints。** 它把 token 认证、角色、设置约束、配额和 CORS 都收进一个可随时修改的 REST 端点，改查询不用重新部署，也顺带做了关注点分离。
