# 用 ClickHouse UDF 对接 OpenAI 模型

> 原文标题：Using ClickHouse UDFs to integrate with OpenAI models
> 原文链接：https://clickhouse.com/blog/clickhouse-open-ai-user-defined-functions-udfs
> 发布日期：2023-09-13
> 原文作者：Dale McDiarmid

---

## 核心要点

- ClickHouse 的可执行 UDF（Executable UDF）可以把任何外部程序挂成 SQL 函数，于是用 Bash 或 Python 包一层 OpenAI 的 REST API，就能在 SQL 里直接调用 `sentiment(text)` 这样的「AI 即服务」函数。
- 查询期调用（`SELECT sentiment_p(text) ... LIMIT 2`）只发 2 次 API 请求，耗时 2.7 秒；一旦要对 1677 行做聚合，就要 1600 多次调用，耗时飙到 **203.7 秒**。
- 真正推荐的姿势是**写入时富化**：用 `INSERT INTO ... SELECT * , sentiment_p(text)` 预先算好 sentiment 列（185 秒），之后聚合只需 **0.003 秒**，完全不再触碰 API。
- 性能天花板由两件事决定：单次请求延迟实测 **0.65 秒**，以及 OpenAI 的限流——`gpt-3.5-turbo` 是 90k TPM / 3500 RPM，而 1600 条 ClickHouse 相关评论连同 prompt 约 **329k token**，是每分钟额度的 3.6 倍，所以实测 203 秒几乎就是理论下限。
- `executable_pool` 类型加 `pool_size=10` 才能让 ClickHouse 的并行执行管道同时发出多个请求，`send_chunk_header=true` 则让脚本知道一批要处理多少行。
- 结构抽取同理：把同一套机制换一份 prompt 就得到 `extract_techs`，跑一次就能统计出 Hacker News 上与 ClickHouse 一同被提及的技术（Postgres 78、PostgreSQL 65、SQL 63、TimescaleDB 54、MySQL 51）。

## 导读

这篇讲的是一个很实用的工程套路：当你不想（或没能力）自己训练领域模型时，怎么把现成的托管模型接进 ClickHouse 的 SQL 工作流。文章用 Hacker News 的 3700 万行数据做实验对象，先演示如何用 curl 调通 OpenAI 的 chat completion，再分别用 Bash 和 Python 把它包成 UDF，最后用真实的计时数据说明「查询期调用」和「写入期富化」的差别有多大。如果你关心的是「什么时候该在 SQL 里调外部 API」，文末关于延迟与限流的推导尤其值得看——它把 203 秒这个数字拆成了可以算出来的量。

---

![Open AI.png](https://clickhouse.com/uploads/Open_AI_1b9b4742c7.png)

## 引言

在 ClickHouse 里，用户有能力直接在 SQL 工作负载中使用 AI 模型。这可以表现为在数据插入时做富化，或者在查询时补充特定结果。虽然很多用户乐于训练自己的领域专用模型，但对较小的团队或用例而言，这往往并不现实。在这些情况下，一个预先构建好的「即插即用」模型或服务通常就足够了，并且能以极小的投入带来不错的结果。

本文演示：

* ClickHouse 如何通过 ClickHouse 用户定义函数（UDF）轻松与第三方 API 集成，从而提供「AI 即服务」
* 这些「即插即用」模型如何在 ClickHouse 中直接用于情感分析之类的任务，以及如何对这些结果做聚合，计算出诸如某个主题下正面与负面帖子数量这样的指标

考虑到 OpenAI 近期的热度及其高调的 ChatGPT 产品，我们以 OpenAI 为例。不过这套方法的简单性意味着它可以轻松适配到竞争产品上。

## 用户定义函数（UDF）

ClickHouse 里的 UDF 有几种形态。在最近一篇文章中，我们分享了[如何使用 ClickHouse 的 SQL 定义函数](https://clickhouse.com/blog/query-analyze-hugging-face-datasets-with-clickhouse)来查询托管在 Hugging Face 上的外部数据集。这类 SQL 定义函数对于把常见 SQL 任务通用化极为有用，但有时用户需要用到自己所熟悉的编程语言的完整能力。对此，ClickHouse 支持[可执行用户定义函数（Executable UDF）](https://clickhouse.com/docs/en/sql-reference/functions/udf)。它让开发者可以灵活地调用任意外部可执行程序或脚本来处理数据。在下面这些简单的例子里，我们会用这项能力来调用查询 OpenAI API 的简短 Bash 与 Python 脚本，并展示 API 响应如何自动富化 ClickHouse 正在插入或查询的数据。

![open_ai_udfs.png](https://clickhouse.com/uploads/open_ai_udfs_53eefe62df.png)

## 使用 OpenAI

大多数用户是通过广受欢迎的 ChatGPT 服务认识 OpenAI 的，它已经改变了工作方式与日常任务。OpenAI 提供 REST API，让企业可以在既有服务和自动化流程中访问驱动 ChatGPT 的模型。这些服务从聊天补全、[embedding 生成](https://clickhouse.com/blog/vector-search-clickhouse-p1)到图像生成与语音转文字，一应俱全。在我们的例子里，我们聚焦于聊天补全（chat completion），它可以被改用于更通用的任务，比如实体抽取和情感标注。

_注：所有对 OpenAI 服务的请求都需要一个 token——在下面的例子里通过环境变量 `OPENAI_API_KEY` 传入。用户可以注册试用，获得的免费额度足以跑完本文的例子。_

除了充当聊天机器人，OpenAI 的补全服务也支持情感分析和结构抽取这类任务。对于这些任务，开发者必须通过 [system role](https://platform.openai.com/docs/guides/gpt/chat-completions-api) 给 OpenAI 服务提供相关指令来描述期望行为。一个用于对某段文本做情感分析的 REST API 请求示例如下。这里我们要求服务对一条论坛帖子做分类。注意我们需要给出明确指令，要求只返回一个表示情感的 token：

```bash
curl https://api.openai.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -d '{
  "model": "gpt-3.5-turbo",
  "messages": [
	{
  	"role": "system",
  	"content": "You are an AI language model trained to analyze and detect the sentiment of forum comments."
	},
	{
  	"role": "user",
  	"content": "Analyze the following hackernews comment and determine if the sentiment is: positive, negative or neutral. Return only a single word, either POSITIVE, NEGATIVE or NEUTRAL: I can say for BigQuery and Databricks from personal experience.<p>BigQuery is much slower and is much more expensive for both storage and query.<p>Databricks (Spark) is even slower than that (both io and compute), although you can write custom code&#x2F;use libs.<p>You seem to underestimate how heavily ClickHouse is optimized (e.g. compressed storage)."
	}
  ],
  "temperature": 0,
  "max_tokens": 256
}'

{
  "id": "chatcmpl-7vOWWkKWGN7McODMXJzQB6zzDcx0r",
  "object": "chat.completion",
  "created": 1693913320,
  "model": "gpt-3.5-turbo-0613",
  "choices": [
	{
  	"index": 0,
  	"message": {
    	"role": "assistant",
    	"content": "NEGATIVE"
  	},
  	"finish_reason": "stop"
	}
  ],
  "usage": {
	"prompt_tokens": 147,
	"completion_tokens": 2,
	"total_tokens": 149
  }
}
```

_注意这里我们用性价比更高的 `gpt-3.5-turbo` 模型，而不是最新的 `gpt-4` 模型。前者已足以支撑示例目的。它的性能水平留给读者自行判断。_

同一个服务也可以用来抽取结构。假设我们希望从上面那段文本中抽取提到的技术，以字符串列表的形式返回。我们需要稍微改一下指令：

```bash
curl https://api.openai.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -d '{
  "model": "gpt-3.5-turbo",
  "messages": [
	{
  	"role": "system",
  	"content": "You are an AI language model trained to extract entities from forum comments"
	},
	{
  	"role": "user",
  	"content": "From the following text extract the many technologies mentioned as a comma seperated list: I can say for BigQuery and Databricks from personal experience.<p>BigQuery is much slower and is much more expensive for both storage and query.<p>Databricks (Spark) is even slower than that (both io and compute), although you can write custom code&#x2F;use libs.<p>You seem to underestimate how heavily ClickHouse is optimized (e.g. compressed storage)."
	}
  ],
  "temperature": 0,
  "max_tokens": 20
}'

{
  "id": "chatcmpl-7vOdLnrZWeax3RxjeUNelCTdGvr8q",
  "object": "chat.completion",
  "created": 1693913743,
  "model": "gpt-3.5-turbo-0613",
  "choices": [
	{
  	"index": 0,
  	"message": {
    	"role": "assistant",
    	"content": "BigQuery, Databricks, Spark, ClickHouse"
  	},
  	"finish_reason": "stop"
	}
  ],
  "usage": {
	"prompt_tokens": 122,
	"completion_tokens": 11,
	"total_tokens": 133
  }
}
```

关于上面的请求参数，有几点说明：

* 我们把 [`temperature`](https://platform.openai.com/docs/api-reference/chat/create#temperature) 设为 0，以去除响应中的随机性。这些用例不需要有创造力的文本——只需要确定性的文本分析。
* 两处我们都设置了 [`max_tokens`](https://platform.openai.com/docs/api-reference/chat/create#max_tokens) 来决定响应的长度。[一个 token 大约相当于 ¾ 个单词](https://help.openai.com/en/articles/4936856-what-are-tokens-and-how-to-count-them)。因此我们相应调整了请求。

## 数据集

作为示例数据集，我们使用 Hacker News 的帖子。该数据集在我们的公开 play 环境中可用，包含这个热门论坛从 2006 年到 2023 年 8 月的所有帖子和评论：约 3700 万行。表结构如下。

出于本文目的，我们只关心 `title` 和 `text` 两列。探索这个数据集的工作留作读者的练习——如有需要，可按[这里的说明](https://github.com/ClickHouse/ClickHouse/issues/29693)把该数据集的最新版本加载进自己的 ClickHouse 实例。或者，我们在 S3 上提供了一个 [Parquet 文件](https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/2023-08-18.parquet)，可以用 [s3 函数](https://clickhouse.com/docs/en/sql-reference/table-functions/s3)加载，如下所示：

```sql
CREATE TABLE hackernews
(
	`id` UInt32,
	`deleted` UInt8,
	`type` Enum8('story' = 1, 'comment' = 2, 'poll' = 3, 'pollopt' = 4, 'job' = 5),
	`by` LowCardinality(String),
	`time` DateTime,
	`text` String,
	`dead` UInt8,
	`parent` UInt32,
	`poll` UInt32,
	`kids` Array(UInt32),
	`url` String,
	`score` Int32,
	`title` String,
	`parts` Array(UInt32),
	`descendants` Int32
)
ENGINE = MergeTree
ORDER BY id

INSERT INTO hackernews SELECT * FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/2023-08-18.parquet')
```

## 加入情感标签

就本例而言，假设我们想给 ClickHouse 中存储的 Hacker News 数据加上情感分析。为此，需要通过一个 ClickHouse UDF 调用前面那个 OpenAI REST API。这个请求足够简单，以至于一个直白的 bash 脚本可能就够用了，如下所示（需要安装 [jq](https://jqlang.github.io/jq/)）。稍后我们还会演示如何直接用 Python 做这件事。

```bash
#!/bin/bash

while read read_data; do
  sentiment=$(curl -s https://api.openai.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <insert>" \
  -d "{
  \"model\": \"gpt-3.5-turbo\",
  \"messages\": [
    	{
    	\"role\": \"system\",
    	\"content\": \"You are an AI language model trained to analyze and detect the sentiment of forum comments.\"
    	},
    	{
    	\"role\": \"user\",
    	\"content\": \"Analyze the following Hacker News comment and determine if the sentiment is: positive, negative or neutral. Return only a single word, either POSITIVE, NEGATIVE or NEUTRAL: ${read_data}\"
    	}
  ],
  \"temperature\": 0,
  \"max_tokens\": 2,
  \"temperature\": 0
}" | jq -r '.choices[0].message.content')
  printf "$sentiment";
done
```

这个脚本应保存为 ClickHouse 的 `user_scripts` 目录下的 `sentiment.sh`，并赋予可执行权限。同时还应往 `openai_functions.xml` 文件里加入下面的条目，并把该文件保存到 ClickHouse 配置目录（通常是 `/etc/clickhouse-server/`）。

```xml
<functions>
       <function>
           <name>sentiment</name>
           <type>executable</type>
           <format>TabSeparated</format>
           <return_type>String</return_type>
           <argument>
             <type>String</type>
           </argument>
           <command>sentiment.sh</command>
           <command_read_timeout>10000</command_read_timeout>
           <command_write_timeout>10000</command_write_timeout>
           <max_command_execution_time>10000</max_command_execution_time>
       </function>
</functions>
```

这份配置让 ClickHouse 可以使用该 UDF。除了修改这里的超时时间以容纳 OpenAI 请求的延迟，我们只是提供了一个函数名 `sentiment`，并指定了输入与返回类型。

有了上面的配置，用户就能通过一次简单的函数调用来请求一段文本的情感：

```sql
SELECT sentiment('Learn about the key differences between ClickHouse Cloud and Snowflake and how ClickHouse Cloud outperforms Snowflake across the critical dimensions for real-time analytics: query latency and and cost.') AS sentiment

┌─sentiment─┐
│ POSITIVE  │
└───────────┘

1 row in set. Elapsed: 0.433 sec.
```

上面的做法能让我们起步，但多半还需要一个带错误处理的更健壮方案。为此，我们可能想把它改写成 Python。下面的 Python 脚本加了基本的错误处理和带退避的重试。退避这一项专门用来应对 OpenAI 的限流——详见[处理延迟与限流](#handling-latency--rate-limits)。

注意这里需要 [openai](https://github.com/openai/openai-python) 与 tenacity 两个库，分别用于处理 API 请求和限流。

```python
#!/usr/bin/python3
import sys
import openai
from tenacity import (
   retry,
   stop_after_attempt,
   wait_random_exponential,
)

openai.api_key = "<INSERT>"
request_timeout = 3

@retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(20))
def completion_with_backoff(**kwargs):
   return openai.ChatCompletion.create(**kwargs)

def extract_sentiment(text):
   if text == "":
       return "NEUTRAL"
   messages = [{"role": "system",
                "content": "You are an AI language model trained to analyze and detect the sentiment of hackernews forum comments."},
               {
                   "role": "user",
                   "content": f"Analyze the following hackernews comment and determine if the sentiment is: positive, negative or neutral. "
                              f"Return only a single word, either POSITIVE, NEGATIVE or NEUTRAL: {text}"
               }]
   try:
       response = completion_with_backoff(model="gpt-3.5-turbo", messages=messages, max_tokens=30, temperature=0, request_timeout=request_timeout)
       return response.choices[0].message.content
   except:
       return "ERROR"

for size in sys.stdin:
   # collect a batch for performance
   for row in range(0, int(size)):
       print(extract_sentiment(sys.stdin.readline().strip()))
   sys.stdout.flush()
```

_该服务基于聊天的特性，使得在单个请求里评估多段文本的情感比较困难。为了保持这些例子的简单性，我们对每一行发一次请求。更优化的方案可以把请求批量化，让端点一次评估一组文本。_

上面的脚本假设从 ClickHouse 传入的输入前面带着行数前缀。这个前缀用来确定后续输入要迭代多少次。这样可以让 Python 脚本内部的操作为更高性能而做批处理。

针对上面这个函数，我们的配置除了定义唯一的名字 `setiment_p`（原文如此）之外，还多了几项设置。我们把 `type` 设为可执行池（executable pool）以提升吞吐性能——它会启动该命令 N 次（下面为 10），从而允许同时进行多次调用。设置 `send_chunk_header` 可确保在任何输入之前先有一个表示待处理行数的数字头。我们放大了超时设置，以防大块行被一次性传入。

```xml
<functions>
    <function>
    <name>sentiment_p</name>
   	 <type>executable_pool</type>
   	 <pool_size>10</pool_size>
   	 <send_chunk_header>true</send_chunk_header>
   	 <format>TabSeparated</format>
   	 <return_type>String</return_type>
   	 <argument>
   	   <type>String</type>
   	 </argument>
   	 <command>sentiment.py</command>
   	 <command_read_timeout>10000000</command_read_timeout>
         <command_write_timeout>10000000</command_write_timeout>
         <max_command_execution_time>1000000</max_command_execution_time>
    </function>
</functions>
```

上面两个函数中的任意一个，我们都可以应用到某一列的一组行上。在下面的例子里，我们为包含 ClickHouse 一词的 10 行数据的标题和正文请求情感。

```sql
SELECT text, sentiment_p(text) AS sentiment
FROM hackernews WHERE text LIKE '%ClickHouse%' OR title LIKE '%ClickHouse%'
ORDER BY time DESC
LIMIT 2
FORMAT Vertical
Row 1:
──────
text:  	Yeah ClickHouse is definitely the way to go here. Its ability to serve queries with low latency and high concurrency is in an entirely different league from Snowflake, Redshift, BigQuery, etc.
sentiment: POSITIVE

Row 2:
──────
text:  	There are other databases today that do real time analytics (ClickHouse, Apache Druid, StarRocks along with Apache Pinot).  I&#x27;d look at the ClickHouse Benchmark to see who are the competitors in that space and their relative performance.
sentiment: POSITIVE

2 rows in set. Elapsed: 2.763 sec. Processed 37.17 million rows, 13.30 GB (13.46 million rows/s., 4.82 GB/s.)
```

这里的 UDF 只在最终结果归拢之后才执行——也就是说只需要发两次请求。这种方式很理想，因为一次 OpenAI 请求的延迟通常远高于 ClickHouse 执行查询的时间。

{{< figure src="/images/posts/clickhouse/blog-0297-clickhouse-open-ai-user-defined-functions-udfs/01-flow.svg" caption="可执行 UDF 的调用链路：ClickHouse 在执行管道末端（或插入时）把列值通过 stdin 交给常驻命令池，命令池再逐条请求 OpenAI API，结果经 stdout 回填成函数返回值。" >}}

进一步延伸，我们可以用一次简单聚合算出 ClickHouse 相关帖子中正面与负面的数量。这会带来更多开销，因为我们需要对 OpenAI API 发起超过 1600 次调用。这反映在最终耗时上。

```sql
SELECT
	count(),
	sentiment
FROM hackernews
WHERE (text LIKE '%ClickHouse%') OR (title LIKE '%ClickHouse%')
GROUP BY sentiment_p(text) AS sentiment
FORMAT PrettyCompactMonoBlock

┌─count()─┬─sentiment─┐
│ 	192 │ NEGATIVE  │
│ 	628 │ NEUTRAL   │
│ 	857 │ POSITIVE  │
└─────────┴───────────┘

3 rows in set. Elapsed: 203.695 sec. Processed 37.17 million rows, 13.28 GB (182.48 thousand rows/s., 65.21 MB/s.)
```

### 处理延迟与限流

OpenAI API 的实用性受两个因素制约：它的延迟，以及它施加的限流。注意这些变量会随所选的「即插即用」模型而变化。在我们的例子里用的是 OpenAI。还有很多其他选择，各有取舍。

延迟会影响一条查询的最小响应时间。虽然 OpenAI 允许多个并发查询以保证这不至于影响吞吐，但限流会更具约束力。因此我们建议用户要么只在「函数作用于很小一部分结果」的即席分析中使用这些 API（比如前面那个 2 行的例子），要么在插入时对数据做富化。在展示后者的例子之前，让我们先探究一下延迟与限流的限制。

我们可以通过修改情感 curl 请求、让它使用一个[简单的格式文件](https://pastila.nl/?1385630d/57a537ca8c6249111eb201f59f72616a#n7YL5DBm6zQBeBOW57i3rw==)来评估响应延迟：

```bash
curl -w "@curl-format.txt" -o /dev/null -s  https://api.openai.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -d '{
  "model": "gpt-3.5-turbo",
  "messages": [
    	{
    	"role": "system",
    	"content": "You are an AI language model trained to analyze and detect the sentiment of forum comments."
    	},
    	{
    	"role": "user",
    	"content": "Analyze the following hackernews comment and determine if the sentiment is: positive, negative or neutral. Return only a single word, either POSITIVE, NEGATIVE or NEUTRAL: I can say for BigQuery and Databricks from personal experience.<p>BigQuery is much slower and is much more expensive for both storage and query.<p>Databricks (Spark) is even slower than that (both io and compute), although you can write custom code&#x2F;use libs.<p>You seem to underestimate how heavily ClickHouse is optimized (e.g. compressed storage)."
    	}
  ],
  "temperature": 0,
  "max_tokens": 256,
  "temperature": 0
}'

time_namelookup:  0.081196s
time_connect:  0.084907s
time_appconnect:  0.095853s
time_pretransfer:  0.095937s
time_redirect:  0.000000s
time_starttransfer:  0.095942s
----------
time_total:  0.650401s

```

这里 0.65 秒的总延迟限制了我们查询的响应时间，但这一点被「我们有一个命令池（上面是 10）」所缓解——ClickHouse 的并行执行管道可以利用它。不过这种并行又反过来被 OpenAI 的限流所约束。

OpenAI 同时限制每分钟请求数（RPM）和每分钟 token 数（TPM）。对我们的 `gpt-3.5-turbo` 模型来说，是每分钟 90k token（TPM）和每分钟 3500 次请求（RPM）。限流值因模型与账户类型而异——更多细节见[此处](https://platform.openai.com/docs/guides/rate-limits/what-are-the-rate-limits-for-our-api)。

为应对这一点，我们给 UDF 加了基本的限流处理。API 会在响应头中[返回限流信息](https://platform.openai.com/docs/guides/rate-limits/rate-limits-in-headers)（即下一分钟还剩多少 token 和请求）。虽然我们可以开发一个限流函数来利用这些信息，但 OpenAI 建议使用若干基于[指数退避](https://platform.openai.com/docs/guides/rate-limits/retrying-with-exponential-backoff)的库来处理这个问题。这样做的好处是我们不必跨多个线程跟踪请求与 token 用量。

上面聚合查询的耗时（203.695 秒）说明，我们要么没有充分用满 10 个 UDF 命令组成的池，要么正在被限流。假设平均延迟 0.65 秒*、完全并行，我们预期总执行时间应接近 100 秒（1600/10 * 0.65 = 104 秒）。

_*我们假设 OpenAI API 能维持这一延迟，而不受内容长度变化等因素影响（有些评论会比其他的更长）。_

100 秒这个成绩没有达到，是因为查询受到 OpenAI API 限流的限制——具体来说是 token 限额。如下所示，每条 Hacker News 评论平均约 330 个单词，大约[相当于 80 个 token](https://help.openai.com/en/articles/4936856-what-are-tokens-and-how-to-count-them)（约 4 个字符一个 token）。不过这还不包括我们的 prompt 与 system 文本，那要额外加 60 个 token。我们与 ClickHouse 相关的子集平均 token 长度更高，为 136。

```sql
SELECT
	round(avg(length(text))) AS num_chars,
	round(num_chars * 0.25) AS num_tokens
FROM hackernews

┌─num_chars─┬─num_tokens─┐
│   	333 │     	83 │
└───────────┴────────────┘

1 row in set. Elapsed: 1.656 sec. Processed 37.17 million rows, 12.72 GB (22.44 million rows/s., 7.68 GB/s.)

SELECT
	round(avg(length(text))) AS num_chars,
	round(num_chars * 0.25) AS num_tokens
FROM hackernews
WHERE (title LIKE '%ClickHouse%') OR (text LIKE '%ClickHouse%')

┌─num_chars─┬─num_tokens─┐
│   	546 │    	136 │
└───────────┴────────────┘

1 row in set. Elapsed: 1.933 sec. Processed 37.17 million rows, 13.28 GB (19.23 million rows/s., 6.87 GB/s.)
Peak memory usage: 73.49 MiB.
```

虽然每条评论需要一次请求、总计 1600 次请求（低于每分钟 3500 的上限），但我们的总量是 [900k 字符或 229k token](https://pastila.nl/?00e8b05d/192338b365fd6bbf7654d0457e05cc55#N2cUeyk0TLRXe++EwxyAWg==)。把 prompt 文本算进去之后，这个数字增加到 [329k token](https://pastila.nl/?0539f3bd/ac17ecf5cded417d2706c678bd8ec230#R1nC2mlEmU38XbOLJNtMrw==)（每次请求额外 60 个）。这远高于每分钟 90k 的上限。尽管如此，如果这些工作被完美调度，我们预期这次请求会在我们实际经历的约 200 秒内完成（329/90 ≈ 3.65 分钟 ≈ 200 秒）。

**_虽然更好的限流实现（例如基于[通用信元速率算法](https://en.wikipedia.org/wiki/Generic_cell_rate_algorithm)）可能更充分地利用 OpenAI API 资源，但请求延迟最终仍会被我们的 token 限额所限制。我们只能截取前 N 个 token，N 的取值要基于一个能确保用满 3500 次/分钟这个请求上限的限额，即 90000/3500 ≈ 25 个 token。然而在本文的例子中，这点长度很可能不足以判定所提及技术的情感。_**

### 在插入时抽取

考虑到限流与延迟，把 API 用于查询的一种更可取方式是在数据插入时就赋予 sentiment 列。凭借其命令池，Python 函数更适合这类批处理。下面我们在通过 `INSERT INTO` 加载行时抽取 sentiment。在这个例子里，我们把所有与 ClickHouse 相关的行插入一张专用表，并为每一行计算 sentiment 列。这种处理方式在插入新行时非常理想——Hacker News 数据集每分钟大约新增 8 到 10 行。一旦该列被赋予，我们就能在 sentiment 列上享受 ClickHouse 的查询速度，而无需再发 API 请求。

```sql
INSERT INTO hackernews_v2 SELECT
	*,
	sentiment_p(text) AS sentiment
FROM hackernews
WHERE (text LIKE '%ClickHouse%') OR (title LIKE '%ClickHouse%')

0 rows in set. Elapsed: 185.452 sec. Processed 37.17 million rows, 13.54 GB (200.44 thousand rows/s., 73.00 MB/s.)

SELECT count(), sentiment
FROM hackernews_v2
GROUP BY sentiment

┌─count()─┬─sentiment─┐
│ 	193 │ NEGATIVE  │
│ 	850 │ POSITIVE  │
│ 	634 │ NEUTRAL   │
└─────────┴───────────┘

3 rows in set. Elapsed: 0.003 sec. Processed 1.68 thousand rows, 1.68 KB (531.10 thousand rows/s., 531.10 KB/s.)
Peak memory usage: 72.90 KiB.
```

> 💡 **译注**：为什么「插入时富化」在工程上更优，不只是因为单次延迟更低。查询期调用 UDF 有一个隐藏成本：ClickHouse 的并行管道会按块把行喂给命令池，而每行的返回又必须按顺序配对回它的输入行，于是**慢的那次 API 请求会卡住整条流水线**——池再大也只能等最慢的那个。更关键的是可重复性：查询期调用的成本随扫描行数线性增长，而 LLM 输出本身不确定，同一查询跑两次可能得到不同聚合结果。把 sentiment 物化成一列之后，成本和结果都固定下来了，查询退化成一次普通的列扫描。代价是这张表现在与模型版本绑定——换模型意味着重跑一遍 insert。

## 抽取结构

为完整起见，我们再来把之前那个从帖子中抽取技术的 OpenAI 请求也转换一下。bash 版 Python 脚本如下。

```python
#!/usr/bin/python3
import sys
import openai
from tenacity import (
   retry,
   stop_after_attempt,
   wait_random_exponential,
)

openai.api_key = "<INSERT>"
request_timeout = 3

@retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(20))
def completion_with_backoff(**kwargs):
   return openai.ChatCompletion.create(**kwargs)

def extract_topics(text):
   if text == "":
       return ""
   messages = [{
                   "role": "system",
                   "content": "You are an AI language model trained to extract entities from Hacker News forum comments."},
               {
                   "role": "user",
                   "content": f"From the following text extract the technologies mentioned as a comma separated list with no spaces. Return an empty string if there are no technologies: {text}"
               }]
   try:
       response = completion_with_backoff(model="gpt-3.5-turbo", messages=messages, max_tokens=30, temperature=0,
                                           request_timeout=request_timeout)
       return response.choices[0].message.content.strip()
   except Exception as e:
       return f"ERROR - {e}"

for size in sys.stdin:
   # collect a batch for performance
   for row in range(0, int(size)):
       print(",".join([tech.strip() for tech in extract_topics(sys.stdin.readline().strip()).split(",")]))
   sys.stdout.flush()
```

用与情感 UDF 相同的参数配置这个函数（名字换成 `extract_techs`）之后，我们就可以找出 Hacker News 上与 ClickHouse 一同被提及最多的技术。

```sql
WITH results AS (
   	 SELECT extract_techs(text) as techs
   	 FROM hackernews
   	 WHERE (text LIKE '%ClickHouse%') OR (title LIKE '%ClickHouse%')
)
SELECT
    arrayJoin(splitByChar(',', techs)) AS tech,
    count() AS c
FROM results
GROUP BY tech
HAVING tech NOT ILIKE '%ClickHouse%' AND tech != ''
ORDER BY c DESC
LIMIT 5

┌─tech────────┬───c─┐
│ Postgres	│  78 │
│ PostgreSQL  │  65 │
│ SQL     	│  63 │
│ TimescaleDB │  54 │
│ MySQL   	│  51 │
└─────────────┴─────┘

5 rows in set. Elapsed: 211.358 sec. Processed 37.17 million rows, 13.28 GB (175.87 thousand rows/s., 62.85 MB/s.)
Peak memory usage: 931.95 MiB.
```

## 结论

这篇博客展示了 ClickHouse 如何通过 UDF 直接与模型提供方集成，从而富化既有数据并为其添加结构。虽然我们的例子用的是 OpenAI，但类似的「即插即用」模型服务应当同样易于集成。

## 总结

- 可执行 UDF 的本质是「把外部进程当成标量函数」：ClickHouse 通过 stdin 喂行、从 stdout 读结果，所以任何能读写管道的语言都能当 UDF 用，Bash 起步、Python 处理重试与错误。
- 两个 XML 细节决定性能上限：`type=executable_pool` 配 `pool_size=10` 才能并发，`send_chunk_header=true` 让脚本知道这一批有多少行、从而做内部批处理。
- 查询期调用适合「结果集很小」的即席分析（2 行 → 2 次请求 → 2.7 秒），不适合对上千行做全量标注（1600 次请求 → 203.7 秒）。
- 203.7 秒不是实现得不好，而是被 token 限额算出来的下限：329k token ÷ 90k TPM ≈ 3.65 分钟，与实测吻合。要更快只能减少每次请求的 token 数，而那会牺牲判断准确度。
- 生产环境优先选写入期富化：一次性付出 185 秒，之后聚合 0.003 秒，且结果确定、可重复、不受模型限流波动影响。
- 同一套封装换个 prompt 就是另一个能力（情感 → 技术实体抽取），这也是 UDF 方案最省事的地方——不用引入新的检索层或消息队列。
