# 用 ClickHouse 与 Amazon Bedrock 为 Google Analytics 搭一条 RAG 管道

> 原文标题：Building a RAG pipeline for Google Analytics with ClickHouse and Amazon Bedrock
> 原文链接：https://clickhouse.com/blog/retrieval-augmented-generation-rag-with-clickhouse-bedrock
> 发布日期：2023-11-21

---

## 核心要点

- 目标是「自然语言提问 → 自动生成 SQL → 直接回答 GA4 数据问题」，作者用 Amazon Bedrock 上的 `anthropic.claude-v2` 加 `amazon.titan-embed-text-v1` 实现。
- 关键结论是**把 RAG 拆成多步**：先用 Claude 判断问题里有没有「概念」（如「关于 dictionaries 的文章」），再抽取 GA 指标（如「returning users」），分两路检索示例后拼进 prompt，比一次性丢 schema 效果好得多。
- ClickHouse 在这里同时扮演两个角色：向量库（`Array(Float32)` + `cosineDistance`）与分析库（`ga_daily` 表），省掉为 RAG 单独引入一套向量数据库。
- 一个 `embed.py` Python UDF（`executable_pool` + `send_chunk_header`）就能在 `INSERT ... SELECT` 里给每行文本生成 embedding；由于 Bedrock 吞吐约 10–20 行/秒，需要把 `min_insert_block_size_rows` 调到 10。
- 14 个问题的样本测试里，能落到单个 GA 指标 + GROUP BY 的问题基本全对；失败的两例分别是「多指标组合（人均浏览量的平均值）」与「缺少示例（博客发布数）」——后者暴露了没有示例的上下文是硬缺口。
- 作者认为当前准确率尚不足以让应用直接渲染图表，因此决定把生成的 SQL 一并展示给用户，让结果可验证、让「概念对应的词」可被人工修正。

## 导读

这篇的价值在于它记录了「用 LLM 把自然语言变成 SQL」这件事真实的样子：不是给模型一段 schema 就完事，而是要把问题先拆成「概念」和「指标」两条检索路径，各自找到对应的示例查询，再用 XML 标签拼成一段结构化的 prompt。作者把中间每一步的 prompt、UDF 代码、ClickHouse 配置、以及 14 个问题的成功率全部摊开，包括那些失败的案例和原因——比如模型会把「人均浏览量的平均值」算成「人均浏览量」。读完你能看清 RAG 在数据分析场景里到底卡在哪里：检索到的示例质量、prompt 的结构顺序、以及「概念」这种模糊输入如何变成可过滤的具体词。

---

## 引言

在[最近一篇博客](https://clickhouse.com/blog/enhancing-google-analytics-data-with-clickhouse)里，我们探讨了用户如何用 ClickHouse 加 Superset 来增强网站分析能力——以极低的成本、快速灵活地查询 Google Analytics 的原始数据。

Superset 平缓的学习曲线促使我去思考：对于技术水平不高的用户，LLM 能不能提供一条更简单的探索 GA 数据的路径？技术博客里 RAG、ML、LLM 这些缩写早已满天飞，我借这个机会闯进计算机科学中一个我承认经验有限的领域。这篇文章既是我使用 LLM 与 RAG 简化应用界面的过程记录，也是一份实验报告。

手上一组相当宽松的 AWS 账号权限让我能访问 Amazon Bedrock，于是我着手为原始 GA 数据搭一个自然语言界面。目标很简单：让用户用自然语言提一个问题，系统生成合适的 SQL，最终用底层数据回答这个问题。如果成功，这可以成为某种简单界面的基础——用户提个问题，就渲染出一张合理的图表。

![](https://clickhouse.com/uploads/proposed_app_bc63d14983.png)

## 带「概念」的 Google Analytics

回顾一下[上一篇博客](https://clickhouse.com/blog/enhancing-google-analytics-data-with-clickhouse)，我们提出了下面这个 schema 来在 ClickHouse 中存放 Google Analytics 数据：

```sql
CREATE TABLE default.ga_daily
(
	`event_date` Date,
	`event_timestamp` DateTime64(3),
	`event_name` String,
	`event_params` Map(String, String),
	`ga_session_number` MATERIALIZED CAST(event_params['ga_session_number'], 'Int64'),
	`ga_session_id` MATERIALIZED CAST(event_params['ga_session_id'], 'String'),
	`page_location` MATERIALIZED CAST(event_params['page_location'], 'String'),
	`page_title` MATERIALIZED CAST(event_params['page_title'], 'String'),
	`page_referrer`  MATERIALIZED CAST(event_params['page_referrer'], 'String'),
	`event_previous_timestamp` DateTime64(3),
	`event_bundle_sequence_id` Nullable(Int64),
	`event_server_timestamp_offset` Nullable(Int64),
	`user_id` Nullable(String),
	`user_pseudo_id` Nullable(String),
	`privacy_info` Tuple(analytics_storage Nullable(String), ads_storage Nullable(String), uses_transient_token Nullable(String)),
	`user_first_touch_timestamp` DateTime64(3),
	`device` Tuple(category Nullable(String), mobile_brand_name Nullable(String), mobile_model_name Nullable(String), mobile_marketing_name Nullable(String), mobile_os_hardware_model Nullable(String), operating_system Nullable(String), operating_system_version Nullable(String), vendor_id Nullable(String), advertising_id Nullable(String), language Nullable(String), is_limited_ad_tracking Nullable(String), time_zone_offset_seconds Nullable(Int64), browser Nullable(String), browser_version Nullable(String), web_info Tuple(browser Nullable(String), browser_version Nullable(String), hostname Nullable(String))),
	`geo` Tuple(city Nullable(String), country Nullable(String), continent Nullable(String), region Nullable(String), sub_continent Nullable(String), metro Nullable(String)),
	`app_info` Tuple(id Nullable(String), version Nullable(String), install_store Nullable(String), firebase_app_id Nullable(String), install_source Nullable(String)),
	`traffic_source` Tuple(name Nullable(String), medium Nullable(String), source Nullable(String)),
	`stream_id` Nullable(String),
	`platform` Nullable(String),
	`event_dimensions` Tuple(hostname Nullable(String)),
	`collected_traffic_source` Tuple(manual_campaign_id Nullable(String), manual_campaign_name Nullable(String), manual_source Nullable(String), manual_medium Nullable(String), manual_term Nullable(String), manual_content Nullable(String), gclid Nullable(String), dclid Nullable(String), srsltid Nullable(String)),
	`is_active_user` Nullable(Bool)
)
ENGINE = MergeTree
ORDER BY (event_timestamp, event_name, ga_session_id)
```

这张表为每个 GA4 事件保留一行，只要提对 SQL 问题，像「给我看过去 30 天博客文章的 returning users」这类问题都可以从中推导出来。

我们预期 GA 数据上的大多数问题是上面这种结构化的形式，但同时也希望能回答基于「概念」的更微妙的问题。举例来说，假设我们想要「按时间统计访问过讲物化视图（materialized views）的页面的新用户总数」。这个问题的大部分是结构化的，需要精确的列匹配和一个按日期的 GROUP BY；但「物化视图」这个概念本身要微妙一些。因为需要定一个拉伸目标，我认为只要想办法把一个概念表示成用户可以进一步细化的具体东西，这件事就是可实现的。

## Amazon Bedrock

到这里，大概率可以假设大多数读者都用过或听过大型语言模型（LLM）与生成式 AI，甚至很可能用过 ChatGPT 这类把它们包装成服务的产品。这些服务在很多场景里已被证明有用，包括需要写代码片段的技术用户。当给定 schema 和问题时，SQL 生成的表现相当出色。在 ClickHouse，我们其实已经在利用这些能力——[ClickHouse Cloud SQL 控制台](https://clickhouse.com/blog/announcing-genai-powered-query-suggestions-clickhouse-cloud)里就提供了用自然语言查询的功能。

虽然 ChatGPT 通常足以让你起步，但当我们要在规模化场景里构建，或把这些能力集成进生产应用时，去看看云厂商提供的等价服务往往是有意义的。对 AWS 来说，Bedrock 服务通过把基础机器学习模型（包括 LLM）以全托管服务的形式暴露出来，提供了这些能力。这些模型由 Anthropic、Cohere 等公司提供，通过简单的 API 就能调用。对我的应用来说，这是最简单的起步方式。

## 检索增强生成（RAG）

RAG 这个词目前看来也极为流行，有些公司甚至押注它的需求会普遍到足以支撑起一整类数据库。**检索增强生成（RAG）是一种旨在把预训练语言模型的能力与信息检索系统的优点结合起来的技术**。目标通常很简单：通过给模型提供额外信息，提升生成文本的质量与相关性。这属于 prompt engineering（提示工程）的范畴——我们修改问题或 prompt，把更有用的信息塞进去，帮助 LLM 组织出更准确的答案。

![](https://clickhouse.com/uploads/Click_House_RAG_Flow_31846db18a.png)

通过给 LLM 提供额外信息，RAG 试图解决用户依赖模型生成文本时常遇到的几个问题，其中大部分源于 LLM 的内部知识基于某个时间点的固定训练语料。在无法访问领域专属或最新信息的情况下，当问题超出这份基础知识时，模型就力不从心，结果要么答不出来，要么产生「幻觉」——回答没有事实依据，甚至在事实上是错的。

要为我们的 Google Analytics 用例给模型提供额外的支撑信息，我们需要一种能找出与当前问题在上下文上相关的内容的手段。在[更早的一篇博客](https://clickhouse.com/blog/vector-search-clickhouse-p2#searching-vectors-in-clickhouse)里，我们探讨了如何用向量 embedding 做到这一点。具体做法是：用另一个模型为我们将作为上下文的文档（例如内部文档）生成 embedding，存进数据库；然后用同一个模型把用户的自然语言问题也转成 embedding，检索出最相关的内容（例如 top 10 文档），在向 LLM 模型/服务发起请求时作为上下文使用。

专用的向量数据库确实是为这一项功能而设计的，但像 ClickHouse 这样的数据库也原生支持向量能力。这意味着 ClickHouse 可以**同时**充当向量数据库与分析数据库，通过省掉 RAG 管道里多个专门的数据存储来简化整体架构。

> 💡 **译注**：把 embedding 存进 ClickHouse 而不是另起一套向量库，实际收益不只是「少一个组件」。RAG 的检索结果往往要立刻和业务数据 join——比如按 `content ILIKE '%dictionary%'` 筛出页面后，再去 `ga_daily` 里按 `page_location` 取数。如果向量在 A 库、事件在 B 库，这个 join 就只能拉到应用层做，或者两边各存一份。放同一个引擎里，`cosineDistance` 排序和 `IN (SELECT url ...)` 可以在一条 SQL 里完成。

这个「检索 + 生成」的两步流程，坦白说是对 RAG 的极简概述（尤其略过了检索文档相关性这个最大的挑战），但足够应付我们的需求。

下面的内容会说明，在我们的用例里 RAG 也确实有用：我们不仅要提供表 schema，还需要提供可能的问题示例，来应对「怎么识别 returning users」这类问题，或者应对「关于物化视图的文章」这种结构不那么规整的问题。

## 一点研究

我们应用的基础是 text-to-SQL。这是一个活跃的研究领域，多亏了 [Spider：耶鲁语义解析与 Text-to-SQL 挑战赛](https://yale-lily.github.io/spider)，要看出哪些方法在准确率上领先相对容易。

> *「Spider 挑战赛的目标是为跨域数据库开发自然语言接口。它包含 10,181 个问题和 5,693 条在 200 个数据库（含多表、覆盖 138 个不同领域）上的唯一复杂 SQL 查询。要想在其中取得好成绩，系统不仅要对新的 SQL 查询有良好的泛化能力，还要能泛化到新的数据库 schema。」*

这个特定的挑战比我们的 Google Analytics 问题-文本问题更通用——我们的是领域专属的，而 Spider 旨在衡量跨域的零样本性能。尽管如此，那些领先的论文仍值得一读以获取灵感。令人安心的是，当前领先的方案（包括 [DAIL-SQL](https://github.com/BeachWang/DAIL-SQL)）都依赖 prompt engineering 加基于 RAG 的方法这一原则。

[DAIL-SQL](https://github.com/BeachWang/DAIL-SQL) 的主要创新在于：把一组可能有用的候选 prompt 问题（即「candidate set」）中的关键词（例如列名与取值）遮蔽掉，并为问题生成 embedding；然后用一个专门的预训练 transformer 模型生成（同样被遮蔽的）「骨架」查询。接着，把当前问题及其骨架 SQL 与候选问题及其 SQL 相比对，据此挑选用于 prompt 的示例问题。更详细的概述见[这里](https://github.com/ClickHouse/bedrock_rag/blob/main/DAIL-SQL.md)。这个做法简单得令人意外却又有效，并给出了一些取得不错结果的有用指引。

虽然我并不需要上述流程的跨域灵活性，但它确实提示了取得好结果需要什么。为相似问题提供 SQL 示例似乎是好性能的关键——尤其是在我们这个领域，像「returning users」这样的概念无法从 schema 轻易推导出来。不过，鉴于我的问题是领域专属的，遮蔽问题、比对 SQL 查询这两步看起来并不必要。

最重要的一点是：这个问题显然应该被分解成多个步骤。

## 用 UDF 生成 embedding

基于上面的研究，我们的 RAG 流程不可避免地需要能为文本生成 embedding（例如用来找相似问题）。这里我们用一个简单的 [Python UDF `embed.py`](https://github.com/ClickHouse/bedrock_rag/blob/main/embed.py)，它可以在查询时或插入时被调用。它使用通过 Bedrock 提供的 Amazon `titan-embed-text-v1` 模型。`embed.py` 的主要代码如下，完整的配套文件见[这里](https://github.com/ClickHouse/bedrock_rag)：

```python
#!/usr/bin/python3
import json
import sys
from bedrock import get_bedrock_client
from tenacity import (
   retry,
   stop_after_attempt,
   wait_random_exponential,
)
import logging
logging.basicConfig(filename='embed.log', level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

bedrock_runtime = get_bedrock_client(region="us-east-1", silent=True)

accept = "application/json"
contentType = "application/json"
modelId = "amazon.titan-embed-text-v1"
char_limit = 10000  # 1500 tokens effectively


@retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(20))
def embeddings_with_backoff(**kwargs):
   return bedrock_runtime.invoke_model(**kwargs)


for size in sys.stdin:
   # collect batch to process
   for row in range(0, int(size)):
       try:
           text = sys.stdin.readline()
           text = text[:char_limit]
           body = json.dumps({"inputText": text})
           response = embeddings_with_backoff(
               body=body, modelId=modelId, accept=accept, contentType=contentType
           )
           response_body = json.loads(response.get("body").read())
           embedding = response_body.get("embedding")
           print(json.dumps(embedding))
       except Exception as e:
           logging.error(e)
           print(json.dumps([]))
   sys.stdout.flush()
```

对应的 ClickHouse 配置放在 `/etc/clickhouse-server/` 下：

```xml
<functions>
   <function>
       <name>embed</name>
        <type>executable_pool</type>
        <pool_size>3</pool_size>
        <send_chunk_header>true</send_chunk_header>
        <format>TabSeparated</format>
        <return_type>Array(Float32)</return_type>
        <argument>
          <type>String</type>
        </argument>
        <command>embed.py</command>
        <command_read_timeout>10000000</command_read_timeout>
        <command_write_timeout>10000000</command_write_timeout>
        <max_command_execution_time>1000000</max_command_execution_time>
   </function>
</functions>
```

关于上面这些配置，有几点很重要：

* 我们用 [tenacity](https://github.com/jd/tenacity) 库来保证失败的调用能带退避地重试。在触到 Bedrock 的配额上限时（[token 吞吐量或每分钟 API 调用数](https://docs.aws.amazon.com/bedrock/latest/userguide/quotas.html)），这一点是必需的。注意 Bedrock 支持为更高吞吐的工作负载[预置吞吐（provisioned throughput）](https://docs.aws.amazon.com/bedrock/latest/userguide/prov-throughput.html)。
* 我们用 executable pool 来保证可以同时发出多个请求。它实际上会启动 N 个 Python 进程（配置里是 3 个），从而把请求并行化。
* 参数 `send_chunk_header` 保证一次把多行的值一起送给 UDF。这包含开头一行说明行数。因此我们要先从 `stdin` 读出这个数字，再遍历各行。这对性能至关重要。
* 我们的 UDF 收到文本，返回一个 Float32 数组。

要调用这个 UDF，直接跑：

```sql
SELECT embed('some example text')
FORMAT Vertical

Row 1:
──────
embed('some example text'): [0.5078125,0.09472656,..,0.18652344]

1 row in set. Elapsed: 0.444 sec.
```

这个函数也可以在插入时调用。下面的 `INSERT INTO SELECT` 从 `site_pages_raw` 表读行，对 `content` 字段调用 `embed` 函数：

```sql
INSERT INTO pages SELECT url, title, content, embed(content) as embedding FROM site_pages_raw SETTINGS  merge_tree_min_rows_for_concurrent_read = 1, merge_tree_min_bytes_for_concurrent_read=0, min_insert_block_size_rows=10, min_insert_block_size_bytes=0
```

关于上面用到的这些 settings，注意以下几点：

* [`merge_tree_min_rows_for_concurrent_read = 1`](https://clickhouse.com/docs/en/operations/settings/settings#setting-merge-tree-min-rows-for-concurrent-read) 与 [`merge_tree_min_bytes_for_concurrent_read = 0`](http://merge_tree_min_bytes_for_concurrent_read) 这两个设置保证表 `temp` 被并行读取。当源表行数较少时，通常需要这些设置。它能确保 UDF 不是只被单个线程调用。行数与字节数超过默认值（分别是 163840 和 251658240）的较大表不需要这些设置。但用户通常是为较小的表生成 embedding，所以这些设置很有用。关于这两个设置的更多细节，见[这段视频](https://youtu.be/hP6G2Nlz_cA?si=6jTkG0zhFG3Gtjsp)。
* [`min_insert_block_size_rows=10`](https://clickhouse.com/docs/en/operations/settings/settings#min-insert-block-size-rows) 与 [`min_insert_block_size_bytes=0`](https://clickhouse.com/docs/en/operations/settings/settings#min-insert-block-size-bytes) 两个设置保证我们以更少的行数调用 UDF。考虑到调用 Bedrock 的吞吐通常是每秒 10–20 行，上面的取值能让行以合理的速率出现在目标表里。更高的吞吐（例如调用本地模型）则需要把这些设置提高到 128 到 4096（需要实测）。关于这些设置的更多细节，见[这里](https://clickhouse.com/blog/supercharge-your-clickhouse-data-loads-part1)。如果要对 embedding 做大范围读取，[`max_block_size`](https://clickhouse.com/docs/en/operations/settings/settings#setting-max_block_size) 这个设置也很关键。

## RAG 流程概览

最终的流程如下图所示。RAG 流程的各个组件基本是独立搭建、逐块测试，以确保每一部分都能给出准确结果。

![](https://clickhouse.com/uploads/Click_House_App_RAG_Flow_3b178d282e.png)

![RAG 问数流程：问题先被拆成「概念」与「指标」两条检索路径，各自补齐上下文后再拼成 prompt，交给 Claude 生成 SQL。](/images/posts/clickhouse/blog-0809-retrieval-augmented-generation-rag-with-clickhouse-bedrock/01-flow.svg)

总结一下，我们的流程包含两个主要阶段来辅助 prompt 生成：概念处理（Handling Concepts）与指标抽取（Metric Extraction）。

概念抽取试图判断问题里是否包含一个概念性的过滤条件，并执行步骤 (1) 到 (5)：

1. 我们先用 [`anthropic.claude-v2`](https://www.anthropic.com/index/claude-2) 模型加[一段简单的 prompt](https://github.com/ClickHouse/bedrock_rag/blob/d7727bf25c5a3650b0875dab4228a21096b911b0/question_to_sql.py#L210) 判断问题里是否含有一个概念。如果不含，跳到指标抽取的第 (6) 步。
2. 用 `amazon.titan-embed-text-v1` 模型把这个概念转成 embedding。
3. 用第 (2) 步得到的 embedding 在 ClickHouse 里搜索最相关的 3 个页面。
4. [提示](https://github.com/ClickHouse/bedrock_rag/blob/d7727bf25c5a3650b0875dab4228a21096b911b0/question_to_sql.py#L89) `anthropic.claude-v2` 模型，从第 (3) 步返回的页面中提取关键词与短语。
5. 修改原始问题，把这个概念与上面这些词关联起来。

指标抽取旨在识别问题需要计算的主要指标，以确保相关示例被加入 prompt。这包含步骤 (6) 到 (9)：

6. [通过提示](https://github.com/ClickHouse/bedrock_rag/blob/d7727bf25c5a3650b0875dab4228a21096b911b0/question_to_sql.py#L257) `anthropic.claude-v2` 模型抽取 GA 指标。
7. 用 `amazon.titan-embed-text-v1` 模型把指标转成 embedding。
8. 用第 (7) 步的 embedding 为每个指标查询最匹配的问题，并把它们加入示例集合。
9. 用一条简单的 regex 判断问题是否指向站点的某个区域，并补充相应示例。

最后，我们生成 prompt：

10. 为 `anthropic.claude-v2` 模型生成最终的 SQL prompt 以产出 SQL，并对站点页面与 `ga_daily` 表执行这条 SQL。

## 处理概念（步骤 1 到 5）

如上所述，我们还希望能灵活处理「关于 X 的页面」这类概念性问题。为此需要上下文信息对应的文本内容——在我们的用例里，就是站点上的页面。写一个通用爬虫可能很有挑战，但针对我们这种规模有限的站点，一个简单的[基于 Scrapy 的](https://scrapy.org/)爬虫，利用我们的 sitemap[[1](https://clickhouse.com/sitemap.xml)][[2](https://clickhouse.com/docs/sitemap.xml)] 与页面结构，应该足够了。[这份代码](https://github.com/ClickHouse/bedrock_rag/tree/main/spider)可以作为那些想在自己站点上实现类似服务的人的复用基础。

要把页面与一个概念作比较，我们需要一种手段来：

1. 从问题中抽取概念。
2. 把概念表示成能据此找出相关页面的形式。

对于 (1)，我们试过多种技术，发现 Bedrock 中可用的 [`anthropic.claude-v2` 模型](https://www.anthropic.com/index/claude-2)效果极佳。在带示例的[合适 prompt](https://github.com/ClickHouse/bedrock_rag/blob/d7727bf25c5a3650b0875dab4228a21096b911b0/question_to_sql.py#L210) 下，它在抽取目标概念上被证明是准确的。

对于 (2)，我们首先找出与第 (1) 步抽出的概念相关的页面。为此，我们基于站内页面的文本内容以及概念本身，为每个页面创建并存储 embedding。给定下面这个含 `url`、`raw_title`、`raw_content` 列的源表 `source_pages`，我们可以在插入时调用 `embed` 函数把行写入目标表 `site_pages`。注意我们还用 [`extractTextFromHTML`](https://clickhouse.com/docs/en/sql-reference/functions/string-functions#extracttextfromhtml) 函数从页面里抽取内容，并把 embedding 生成限制在 300 个 token 内（用 [`tokens`](https://clickhouse.com/docs/en/sql-reference/functions/splitting-merging-functions#tokens) 函数清洗文本）。

```sql
CREATE TABLE source_pages
(
	`url` String,
	`raw_title` String,
	`raw_content` String
)
ENGINE = MergeTree
ORDER BY url

CREATE TABLE site_pages
(
	`url` String,
	`raw_title` String,
	`raw_content` String,
	`title` String,
	`content` String,
	`embedding` Array(Float32)
)
ENGINE = MergeTree
ORDER BY url

INSERT INTO site_pages
SELECT url, raw_title, raw_content, extractTextFromHTML(raw_title) AS title, extractTextFromHTML(raw_content) AS content, embed(arrayStringConcat(arraySlice(tokens(concat(title, content)), 1, 300), ' ')) AS embedding
FROM source_pages
SETTINGS merge_tree_min_rows_for_concurrent_read = 1, merge_tree_min_bytes_for_concurrent_read = 0, min_insert_block_size_rows = 10, min_insert_block_size_bytes = 0

0 rows in set. Elapsed: 390.835 sec. Processed 2.95 thousand rows, 113.37 MB (7.55 rows/s., 290.08 KB/s.)
Peak memory usage: 266.70 MiB.
```

我们可以用下面这个查询来搜索这张表，它调用前面的 `embed` 函数、用 titan 模型为我们的概念生成 embedding。对这个模型而言，我们发现 [`cosineDistance`](https://clickhouse.com/docs/en/sql-reference/functions/distance-functions#cosinedistance) 给出的结果最好：

```sql
SELECT url, title, content FROM site_pages ORDER BY cosineDistance(embedding, embed('<concept>')) ASC LIMIT 3
```

接着，我们用这 3 个最相关页面的聚合文本（再次借助 `anthropic.claude-v2` 模型）抽取主要短语与关键词。这些短语和关键词会作为示例「问答」加入 prompt。这就是我们的领域专属上下文，帮助 LLM 在我们的用例上表现得更准确。举例来说，「dictionaries」这个概念可能会让下面这段内容被加进 prompt：

```sql
/* Answer the following: To filter by pages containing words: */
 SELECT page_location FROM ga_daily WHERE page_location IN (SELECT url FROM site_pages WHERE content ILIKE 'dictionary engine' OR content ILIKE 'dictionary functions' OR content ILIKE 'dictionary' OR content ILIKE 'dictionary configuration' OR content ILIKE 'cache' OR content ILIKE 'dictionary updates' OR content ILIKE 'dictionaries')
```

此外，我们还会改写原始问题，以表明这个概念涉及按词过滤。

```
What are the number of new users for blogs about dictionaries over time?

becomes…

What are the number of new users for blogs about dictionaries over time? For the topic of dictionaries, filter by dictionary configuration,dictionaries,dictionary functions,cache,dictionary engine,dictionary,dictionary updates
```

![](https://clickhouse.com/uploads/RAG_extracting_concepts_82f7e5c9a7.png)

这里的核心想法是：把这些短语呈现给用户，作为最能代表目标概念的词（可能连同匹配到的页面一起），用户再据此增删短语与词。虽然这未必是表示概念的唯一方式，但它的优点是把「概念」这种松散的想法变成了具体的东西。这个做法也比另一个显而易见的替代方案更简单——后者是直接在主查询里加一个过滤条件，用与概念 embedding 的距离函数来筛页面。那种做法要求我们么定义一个最低分数（而这个阈值需要被确定下来），要么只用 top K。这两者对最终用户来说都不现实、也不好解释。

## 抽取指标（步骤 6 到 9）

基于前面的研究，把问题加入 prompt 似乎是取得好结果的关键。考虑到对许多 Google Analytics 指标（例如「Returning users」或「Total sessions」）而言，没有办法从 schema 里轻易推导出来，这一点就显得更为重要。举例来说，如[我们早前的博客所述](https://clickhouse.com/blog/enhancing-google-analytics-data-with-clickhouse)，我们把「Returning users」这个指标估算为下面这条查询：

```sql
SELECT event_date, uniqExact(user_pseudo_id) AS returning_users
FROM ga_daily
WHERE (event_name = 'session_start') AND is_active_user AND (ga_session_number > 1 OR user_first_touch_timestamp < event_date)
GROUP BY event_date
ORDER BY event_date ASC
```

这条查询如果只给 LLM 一份 schema，它是很难推断出来的。因此我们的目标是在需要时把它作为上下文放进 prompt。例如：

```sql
/*Answer the following: find returning users:*/
SELECT uniqExact(user_pseudo_id) AS returning_users FROM ga_daily WHERE (event_name = 'session_start') AND is_active_user AND (ga_session_number > 1 OR user_first_touch_timestamp < event_date)
```

从最初的一些实验来看，把所有可能的指标及其 SQL 示例都作为问题塞进 prompt，会降低生成文本的预测质量。prompt 越长，关键细节越容易被忽略，速度也越慢、消耗的 token 越多。因此我们选择用一张简单的补充表来存放问题、对应的 SQL，以及问题本身的 embedding：

```sql
CREATE TABLE default.questions
(
  `question` String,
  `query` String,
  `embedding` Array(Float32)
)
ENGINE = MergeTree
ORDER BY question
```

我们可以像之前一样用同一个 UDF `embed` 函数来填充它。

最初的实验用下面这条查询找出最相关的 3 个示例问题：

```sql
SELECT question, query FROM questions ORDER BY cosineDistance(embedding, embed("Show me returning users over the last 30 days for blog posts")) ASC LIMIT 3
```

这个做法虽然简单，结果却不理想——返回结果并不总是包含所需的 GA 指标。我们需要一种手段来抽取：

* 问题中包含的具体 Google Analytics 指标，例如「returning users」。
* 问题是否针对站点的某个区域，例如 blogs 或 docs。这在我们这个用例里很可能常见，且对应到 url 上的一个特定过滤条件。这类「领域知识」同样无法从 schema 推断。

为此，我们复用 Claude 模型，[用一个带示例的 prompt](https://github.com/ClickHouse/bedrock_rag/blob/d7727bf25c5a3650b0875dab4228a21096b911b0/question_to_sql.py#L257) 从查询中抽取关键指标。它返回关键指标，这些指标随后被 embed，用来定位合适的问题。

举例来说，对于问题「What are the number of returning users per day for the month of October for doc pages?」，我们抽出指标「returning users」，并据此得到下面这条查询：

```sql
SELECT question, query FROM questions ORDER BY cosineDistance(embedding, embed("returning users")) ASC LIMIT 1
```

匹配到的问题及其附带的 SQL 随后被加入最终的 prompt。最后，如果问题按 blogs 或 documentation 过滤（通过一条简单的 regex 匹配判断），我们再补一个如何按该站点区域过滤的示例。

## prompt（步骤 10）

考虑到前面的研究强调了 prompt 结构的重要性，我们也尝试遵循 [Claude 模型的 anthropic 文档](https://docs.anthropic.com/claude/docs)中给出的指引。其中包含一份[极佳的该模型 prompt engineering 演示文稿](https://docs.google.com/presentation/d/1zxkSI7lLUBrZycA-_znwqu8DDyVhHLkQGScvzaZrUns/edit#slide=id.g288a92597fe_0_487)，其中以下几点对我的任务看起来是相关的：

* 遵循 Human/Assistant 所要求的结构。
* 利用 XML 标签来组织结构、并让响应可被界定，例如把示例放在 `<example>` 标签里，把 schema 放在 `<schema>` 标签里。
* 把额外信息作为 schema 的规则提供。
* prompt 各部分的顺序。这包括确保对输出格式的要求与问题都放在 prompt 的底部。

考虑到这些，我们的 prompt 大致如下：

```
Human: You have to generate ClickHouse SQL using natural language query/request <request></request>. Your goal -- create accurate ClickHouse SQL statements and help the user extract data from ClickHouse database. You will be provided with rules <rules></rules>, database schema <schema></schema> and relevant SQL statement examples </examples></examples>.

This is the table schema for ga_daily.

<schema>
CREATE TABLE ga_daily
(
	`event_date` Date,
	`event_timestamp` DateTime64(3),
	`event_name` Nullable(String),
	`event_params` Map(String, String),
	`ga_session_number` MATERIALIZED CAST(event_params['ga_session_number'], 'Int64'),
	`ga_session_id` MATERIALIZED CAST(event_params['ga_session_id'], 'String'),
	`page_location` MATERIALIZED CAST(event_params['page_location'], 'String'),
	`page_title` MATERIALIZED CAST(event_params['page_title'], 'String'),
	`page_referrer`  MATERIALIZED CAST(event_params['page_referrer'], 'String'),
	`event_previous_timestamp` DateTime64(3),
	`event_bundle_sequence_id` Nullable(Int64),
	`event_server_timestamp_offset` Nullable(Int64),
	`user_id` Nullable(String),
	`user_pseudo_id` Nullable(String),
	`privacy_info` Tuple(analytics_storage Nullable(String), ads_storage Nullable(String), uses_transient_token Nullable(String)),
	`user_first_touch_timestamp` DateTime64(3),
	`device` Tuple(category Nullable(String), mobile_brand_name Nullable(String), mobile_model_name Nullable(String), mobile_marketing_name Nullable(String), mobile_os_hardware_model Nullable(String), operating_system Nullable(String), operating_system_version Nullable(String), vendor_id Nullable(String), advertising_id Nullable(String), language Nullable(String), is_limited_ad_tracking Nullable(String), time_zone_offset_seconds Nullable(Int64), browser Nullable(String), browser_version Nullable(String), web_info Tuple(browser Nullable(String), browser_version Nullable(String), hostname Nullable(String))),
	`geo` Tuple(city Nullable(String), country Nullable(String), continent Nullable(String), region Nullable(String), sub_continent Nullable(String), metro Nullable(String)),
	`app_info` Tuple(id Nullable(String), version Nullable(String), install_store Nullable(String), firebase_app_id Nullable(String), install_source Nullable(String)),
	`traffic_source` Tuple(name Nullable(String), medium Nullable(String), source Nullable(String)),
	`stream_id` Nullable(String),
	`platform` Nullable(String),
	`event_dimensions` Tuple(hostname Nullable(String)),
	`collected_traffic_source` Tuple(manual_campaign_id Nullable(String), manual_campaign_name Nullable(String), manual_source Nullable(String), manual_medium Nullable(String), manual_term Nullable(String), manual_content Nullable(String), gclid Nullable(String), dclid Nullable(String), srsltid Nullable(String)),
	`is_active_user` Nullable(Bool)
)
ENGINE = MergeTree
ORDER BY event_timestamp
</schema>

This is the table schema for site_pages.

<schema>
CREATE TABLE site_pages
(
	`url` String,
	`title` String,
	`content` String
)
ENGINE = MergeTree
ORDER BY url
</schema>

<rules>
You can use the tables "ga_daily" and "site_pages".

The table ga_daily contains website analytics data with a row for user events. The following columns are important:
	- event_name - A string column. Filter by 'first_visit' if identifying new users, 'session_start' for returning users and 'page_view' for page views.
	- event_date - A Date column on which the event occured
	- event_timestamp - A DateTime64(3) with the event time to milli-second accuracy
	- ga_session_id - A string identifying a user session.
	- ga_session_number - The session number for the user
	- user_pseudo_id - A string uniquely identifying a user
	- is_active_user - A boolean indicating if the user was active. True if active or engaged.
	- user_first_touch_timestamp - The first time a user visited the site.
	- page_location - the full url of the page.
	- page_title - The page title.
	- page_referer - The referer for the page. A full url.
	- traffic_source.name provides the source of the traffic.
</rules>

<examples>
/*Answer the following: find new users:*/
SELECT count() AS new_users FROM ga_daily WHERE event_name = 'first_visit'

/*Answer the following: filter by blogs:*/
SELECT page_location FROM ga_daily WHERE page_location LIKE '%/blog/%'

/* Answer the following: To filter by pages containing words: */
 SELECT page_location FROM ga_daily WHERE page_location IN (SELECT url FROM site_pages WHERE content ILIKE 'cache' OR content ILIKE 'dictionary' OR content ILIKE 'dictionaries' OR content ILIKE 'dictionary configuration' OR content ILIKE 'dictionary updates' OR content ILIKE 'dictionary functions' OR content ILIKE 'dictionary engine')

</examples>

<request> Considering all above generate a ClickHouse SQL statement for the following query:
<query>What are the number of new users for blogs about dictionaries over time?. For the topic of dictionaries, filter by cache,dictionary,dictionaries,dictionary configuration,dictionary updates,dictionary functions,dictionary engine</query></request>

Put result statement in <sql></sql> tags:
```

## 模型参数

按照 Anthropic 的建议，我们把模型 temperature 设为 0，以在重复试验中获得更一致的结果。top_k 取 100 似乎能给出相当一致的结果，同时避免了长尾里的随机词被注入进来。

## 结果与挑战

那么问题来了：这套东西表现如何？为了评估，我们造了一组测试问题。下面呈现生成的问题以及它是否产出了预期的答案。

以上并不是一个覆盖面很广的测试集。生产系统需要一套完整得多的题库，以及一个测试框架，把查询结果与权威结果作比对（测试「响应」似乎更合适，因为问题生成本身可能不稳定）。

**1. What are the number of returning users for the month of October 2023 for doc pages per day?**

```sql
SELECT event_date, uniqExact(user_pseudo_id) AS returning_users
FROM ga_daily
WHERE event_name = 'session_start' AND is_active_user
  AND (ga_session_number > 1 OR user_first_touch_timestamp < event_date)
  AND event_date BETWEEN '2023-10-01' AND '2023-10-31'
  AND page_location LIKE '%/docs/%'
GROUP BY event_date ORDER BY event_date
```

判定：正确。

**2. What are the number of new users for blogs about dictionaries over time?**

```sql
SELECT toStartOfMonth(event_date) AS month, count() AS new_users
FROM ga_daily
WHERE event_name = 'first_visit'
	AND page_location IN (
    	SELECT url
    	FROM site_pages
    	WHERE content ILIKE '%dictionary%'
        	OR content ILIKE '%dictionary functions%'
        	OR content ILIKE '%dictionaries%'
        	OR content ILIKE '%dictionary configuration%'
        	OR content ILIKE '%dictionary engine%'
        	OR content ILIKE '%cache%'
        	OR content ILIKE '%dictionary updates%')
GROUP BY month ORDER BY month
```

判定：正确。

**3. What are the total sessions since January 2023 by month for pages where the url contains '/docs/en'?**

```sql
SELECT toStartOfMonth(event_date) AS month, uniqExact(ga_session_id, '_', user_pseudo_id) AS total_sessions
FROM ga_daily
WHERE page_location LIKE '%/docs/en%'
	AND event_date >= '2023-01-01'
GROUP BY month ORDER BY month
```

判定：正确。

**4. What are the total page views over time?**

```sql
SELECT toStartOfDay(event_date) AS day, count() AS total_page_views
FROM ga_daily
WHERE event_name = 'page_view'
GROUP BY day ORDER BY day
```

判定：正确。

**5. How many active users have visited blogs about codecs and compression techniques?**

```sql
SELECT count(DISTINCT user_pseudo_id) AS active_users
FROM ga_daily
WHERE ((event_name = 'session_start') AND is_active_user)
   OR (event_name = 'first_visit')
   AND page_location IN (
    	SELECT url
    	FROM site_pages
    	WHERE content ILIKE ANY ('%codecs%', '%zstd%', '%lz4%', '%techniques%', '%compression%')
    )
```

判定：正确。

**6. What are the total users over time?**

```sql
SELECT
	toDate(event_timestamp) AS date,
	uniq(user_pseudo_id) AS total_users
FROM ga_daily
WHERE event_name = 'session_start'
GROUP BY date ORDER BY date
```

判定：正确。

**7. What are the total users over time for pages about materialized views?**

```sql
SELECT toStartOfMonth(event_date) AS month,
	uniq(user_pseudo_id) AS total_users
FROM ga_daily
WHERE event_name = 'session_start'
AND page_location IN (
	SELECT url
	FROM site_pages
	WHERE content ILIKE '%monthly aggregated%'
    	OR content ILIKE '%materialized views%'
    	OR content ILIKE '%system tables%'
    	OR content ILIKE '%materialized%'
    	OR content ILIKE '%materialized view%'
    	OR content ILIKE '%queries%'
    	OR content ILIKE '%yearly aggregated%'
)
GROUP BY month ORDER BY month
```

判定：正确。

**8. What is the source of traffic over time?**

```sql
SELECT toStartOfHour(event_timestamp) AS hour,
	traffic_source.name AS source,
	count(*) AS visits
FROM ga_daily
WHERE event_name = 'session_start'
GROUP BY hour, source ORDER BY hour
```

判定：正确，但问题本身模糊，例如时间粒度没有明确。

**9. What are the total website sessions for pages about Snowflake?**

```sql
SELECT count(DISTINCT ga_session_id, '_', user_pseudo_id) AS total_sessions
FROM ga_daily
WHERE page_location IN (
   SELECT url
   FROM site_pages
   WHERE content ILIKE '%snowflake%'
	OR content ILIKE '%cloud data warehouse%'
	OR content ILIKE '%real-time analytics%'
	OR content ILIKE '%materialized views%'
	OR content ILIKE '%micro-partitions%'
)
```

判定：正确。

**10. What are the average number views per blog post over time?**

```sql
SELECT
	toStartOfMonth(event_date) AS month,
	page_title,
	count() AS views
FROM ga_daily
WHERE page_location LIKE '%/blog/%' AND event_name = 'page_view'
GROUP BY month, page_title ORDER BY month, views DESC
```

判定：正确。`page_title` 可能不唯一，但用户可以自己细化。

**11. How many users who visited the blog with the title 'Supercharging your large ClickHouse data loads - Tuning a large data load for speed?' were new?**

```sql
SELECT count() AS new_users
FROM ga_daily
WHERE event_name = 'first_visit'
AND page_location IN (
   SELECT url
   FROM site_pages
   WHERE content ILIKE '%clickhouse%' OR content ILIKE '%loads%' OR content ILIKE '%large%' OR content ILIKE '%speed%' OR content ILIKE '%data loads%' OR content ILIKE '%supercharging%' OR content ILIKE '%tuning%' OR content ILIKE '%data%'
   AND title = 'Supercharging your large ClickHouse data loads - Tuning a large data load for speed?'
)
```

判定：正确。由于概念识别不准确，这里对 content 做了不必要的过滤。

**12. What was the ratio of new to returning users in October 2023?**

```sql
WITH (
	SELECT count() AS new_users
	FROM ga_daily
    	WHERE (event_name = 'first_visit') AND (toYYYYMM(event_date) = 202310)
	) AS new_users,
	(
    	SELECT uniqExact(user_pseudo_id) AS returning_users
    	FROM ga_daily
    	WHERE (event_name = 'session_start') AND is_active_user AND ((ga_session_number > 1) OR (user_first_touch_timestamp < event_date)) AND (toYYYYMM(event_date) = 202310)
	) AS returning_users
SELECT if(new_users = 0, 0, returning_users / new_users) AS new_to_returning_ratio
```

判定：正确。

**13. What is the average number of views for doc pages for each returning user per day?**

```sql
SELECT user_pseudo_id, event_date, count() AS page_views
FROM ga_daily
WHERE event_name = 'page_view'
	AND page_location LIKE '%/docs/%'
	AND is_active_user = 1
GROUP BY user_pseudo_id, event_date
ORDER BY user_pseudo_id, event_date
```

判定：错误。这条算的是每个用户每天的平均浏览量，没有过滤到 returning users。

**14. For each day from September 2003 how many blog posts were published?**

```sql
SELECT toDate(event_timestamp) AS event_date, count(*) AS blog_posts_published
FROM ga_daily
WHERE page_location LIKE '%/blog/%'
GROUP BY event_date
HAVING event_date >= '2003-09-01' AND event_date <= '2003-09-30'
```

判定：错误。没有「发布」这个概念。

从这批样本结果中可以得到几点观察：

* 当问题可以用 GROUP BY 表达、且只针对单个 Google Analytics 指标时，所提供的上下文看起来效果很好。
* 基于「把概念定义为一组词」的概念过滤看起来效果不错，最终以子查询的形式落地。任何界面都应该请用户来细化这些词，因为它们充其量只是对概念的估计。
* ClickHouse 的文档显然参与过 LLM 的训练，因为像 [`toStartOfMonth`](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions#tostartofmonth) 这样的函数虽然没出现在 prompt 里，模型却也用了。不过补充更多基于文档的上下文很可能仍然有用。
* 当时间段含糊时（例如「What is the source of traffic over time?」），模型给出的努力还算像样——它自己选了一个时间间隔。这大概可以通过修改 prompt 来解决。
* 即便没有提供示例问题，正确答案也给出了，例如识别流量来源那次。在这个例子里，合适的列是从 schema 与额外上下文推断出来的。
* 模型在最后两个查询上吃了亏。「What is the average number of views for doc pages for each returning user per day?」组合了两个 GA 指标，并且需要用一个子查询先识别出 returning users、再把人均浏览量过滤到这个集合上。然而生成的查询（本身就是错的）算的是每个用户每天的平均浏览量。这个概念上就有挑战，可能受益于微调。
* 我们的后一个问题失败于上下文不足。我们没有任何示例问题展示如何计算一篇博客的发布日期。

## 经验、挑战与下一步

这次实现最大的收获是：要把 RAG 流程分解成多个步骤。在上面的流程里，我们分别多次使用基础模型来识别概念与指标，以确保 prompt 里被提供了合适的上下文。

上面的 prompt 也迭代了好几轮才正确。prompt 的结构、以及对 Anthropic 文档中指引的遵循被证明是关键——尤其是 prompt 的顺序与 XML 标签的使用。不遵守这些规范时，我们发现信息会被忽略——特别是示例。prompt engineering 与细化的过程高度迭代，现实中它需要一套测试框架，配上一组多样化的示例问题。没有这个，整个过程会变得极其令人沮丧。

总的来说，上面的表现是有希望的，但显然，当无法为某个具体问题提供示例查询时，这个方案就吃力。具体来说，我们缺少能帮助组织更复杂的 join 查询或子过滤的示例问题。这些更难一般化地表达成问题，而我们大多数示例只是展示如何计算某个指标。下一步也许是收集更多样化的示例问题。之后，可以为当前问题找出概念上最接近的示例，在现有那些基于显式指标的示例之外一并放进 prompt。

问题必须精确、并且要向用户提供如何构造问题的指引，这显然很重要。我们的 RAG 管道目前相当慢，多个步骤中有些或许可以用更轻量的模型、和/或更少的 token。模型的细化也可能在若干步骤上提升准确率。每一步的模型微调同样值得探索，以改善性能与准确率。

目前的准确率还不足以支撑一个自动渲染图表的应用。因此我们决定探索这样一种方式：把生成的 SQL 连同图表一起展示给用户，同时也展示被加入 prompt 的上下文。这符合我们很可能需要用户去细化的那些「表示概念的词」的需求。虽然这可能没有解决我们最初的问题，但我们猜，刚接触这份数据集的用户大概仍能从这种方式中获得价值。

## 总结

- **RAG 在 text-to-SQL 上的核心不是「喂 schema」，而是「喂同类问题的示例」**：像 `returning users`、`total sessions` 这些指标无法从 schema 推断，必须把对应 SQL 作为示例检索出来拼进 prompt，否则模型只能靠猜。
- **拆成多步比一次性拼好 prompt 更可靠**：先用 Claude 判断问题里有没有「概念」，再让它抽取指标，两条路径各自检索、最后组装。作者明确把「分解成多个步骤」列为这次实现最大的收获。
- **把概念变成具体的词，而不是变成距离阈值**：用 embedding 检索出 top 3 相关页面后，让 Claude 从页面里抽出关键词，改写成 `content ILIKE ...` 的子查询；这样用户能看见、能增删这些词，否则就要去解释一个最低相似度分数。
- **ClickHouse 兼做向量库与分析库省掉一次跨库 join**：`Array(Float32)` 存 embedding、`cosineDistance` 排序，检索结果可以直接作为 `IN (SELECT url ...)` 子查询与 `ga_daily` 对齐。
- **失败模式是可预期的两类**：多指标组合（第 13 题把「returning user 的人均浏览量」算成「人均浏览量」）与缺示例（第 14 题「发布数」完全没有对应概念）。这两类都不是调 temperature 能解决的，前者要更复杂的示例，后者要新的上下文。
- **准确率不足时要退一步交付可验证性**：作者没有硬渲染图表，而是把生成的 SQL 和注入的上下文一起展示，让用户能核对、能修正「概念对应的词」——这是在准确率追上之前更诚实的界面设计。
