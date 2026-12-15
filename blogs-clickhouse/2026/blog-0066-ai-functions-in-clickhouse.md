# ClickHouse 里的 AI Functions：把你的 SQL 升级到 AI 时代

> 原文标题：AI Functions in ClickHouse: Upgrade your SQL to the AI age
> 原文链接：https://clickhouse.com/blog/ai-functions-in-clickhouse
> 发布日期：2026-09-11
> 原文作者：Andriy Yakovlev and George Larionov

---

## 核心要点

- ClickHouse 内置了一组 **AI Functions**，可以在 SQL 引擎里直接调用 LLM 或 embedding 提供商，模型变成像 `lower()`、`sum()` 一样的 SQL 函数，运行在数据所在的地方。
- 这些函数分三个版本落地：**26.4** 引入 `aiGenerate()`、`aiClassify()`、`aiExtract()`、`aiTranslate()`；**26.6** 加入 `aiEmbed()`；**26.8** 补齐 `aiFilter()`、`aiRedact()`、`aiSimilarity()`。当前处于 **Beta**。
- 关键能力是 `aiFilter()` 返回 `UInt8`，可以直接放进 `WHERE`、`PREWHERE` 和 `JOIN ... ON`，于是「找出某人在吐槽数据库」这类语义过滤第一次能用纯 SQL 表达。
- 配额体系有三个默认值：`ai_function_max_input_tokens_per_query` = **1000000**、`ai_function_max_output_tokens_per_query` = **500000**、`ai_function_max_api_calls_per_query` = **1000**，`0` 表示关闭限制。
- 调用额度的计数是**精确**的（每次请求发出前校验），但 token 额度会**超发**最多一个在途请求的量，所以要留余量，不要把上限设成刚好能承受的数字。
- 上生产前必须考虑四件事：提示注入、非确定性、成本随行数线性增长、以及 `remote_url_allow_hosts` 的白名单收敛。

## 导读

这篇文章介绍 ClickHouse 新增的一族内置 AI Functions——把 LLM 和 embedding 调用做成 SQL 函数，让「模型」成为查询的一部分而不是另一套栈。作者的核心论点很直接：与其把数据搬出去做分类、翻译、embedding 再搬回来，不如把模型搬到数据旁边，因为 ClickHouse 本身已经能存向量、能检索向量。文章给出了从 `aiClassify` 到 `aiSimilarity` 的完整函数清单、一份可复制的命名集合（named collection）配置，以及一整节讨论配额与成本的落地细节——这部分是最容易被忽略、也最容易在账单上炸掉的地方。读完你能判断这套函数适不适合自己的工作负载，并知道配额该按什么思路设。

---

## 在 ClickHouse Cloud 里试用 AI Functions

在 ClickHouse Cloud 中，下文提到的所有额外配置都不需要——这些函数开箱即用。目前 AI Functions 在 ClickHouse Cloud 处于私有预览阶段。

[加入私有预览](https://clickhouse.com/cloud/ai-functions-and-inference-services-waitlist?loc=blog-cta-1960-try-ai-functions-in-clickhouse-cloud-join-the-private-preview&utm_blogctaid=1960)

---

## 为什么我们要做这件事 {#why_we_developed_this}

你的数据其实早就在 ClickHouse 里了：日志、产品评论、商品描述、客服工单。而传统的 LLM 工作流（比如 RAG）会把这些数据从数据库里拉出去，搬进另一套栈去跑分类或 embedding，再把结果推回来。这条路径慢、容易出错，还额外引入了运维复杂度。

AI Functions 的核心想法是**把模型搬向数据，而不是把数据搬向模型**。因为 ClickHouse 本身已经在存数据、也能[检索向量](https://clickhouse.com/docs/guides/use-cases/ai-ml/vector-search)，整个 RAG 循环可以跑在一个系统里，而不必用向量数据库、编排框架和独立的 LLM API 拼装起来。

一个最简单的例子：

```sql
SELECT aiClassify('I love this product!', ['positive', 'negative', 'neutral']);
```

返回：

```shell
positive
```

---

## 一条查询里的 AI Functions

简而言之，AI Functions 把复杂的多步工作流压缩成一句直白的 `SELECT`。

[浏览 AI Functions 文档](https://clickhouse.com/docs/reference/functions/regular-functions/ai-functions?loc=blog-cta-1961-ai-functions-in-one-query-explore-ai-functions&utm_blogctaid=1961)

---

## Beta 里有什么 {#what_is_in_the_beta}

在 26.8 中你可以使用以下 [AI Functions](https://clickhouse.com/docs/reference/functions/regular-functions/ai-functions)。**文本类**函数：

* **aiClassify** —— 用一个 LLM 提供商把给定文本归类到你提供的若干类别之一。
* **aiExtract** —— 用一个 LLM 提供商从非结构化文本中抽取结构化信息。
* **aiGenerate** —— 用一个 LLM 提供商根据 prompt 生成自由文本内容。
* **aiTranslate** —— 用一个 LLM 提供商把给定文本翻译成指定目标语言。
* **aiFilter** —— 用一个 LLM 提供商对给定文本求值一个自然语言条件，返回 `UInt8` 布尔值，可用于 **`WHERE`**、**`PREWHERE`** 和 **`JOIN ... ON`**。
* **aiRedact** —— 用一个 LLM 提供商检测并打码给定文本中的个人可识别信息（PII）。

**Embedding** 函数：

* **aiEmbed** —— 用配置好的 AI 提供商为给定文本生成一个 embedding 向量。
* **aiSimilarity** —— 用配置好的 embedding 提供商计算两段文本的语义相似度。

AI Functions 的工作方式是：对每个输入（embedding 类函数则是一批输入）向所配置提供商的 API 发起一次远程 HTTP 调用，然后把解析后的响应作为原生 ClickHouse 值返回。

## 准备工作（仅自建版） {#preparing_the_setup_oss_only}

要开始使用 AI Functions，你必须配置两个[命名集合](https://clickhouse.com/docs/concepts/features/configuration/server-config/named-collections)（分别给文本和 embedding），用来存放提供商凭据与配置。

我们建议把设置项 `ai_function_text_default_credentials` 和 `ai_function_embedding_default_credentials` 配置成这两个命名集合的名字。这样一来，所有 AI Functions 都会自动找到正确的 endpoint。你也可以在执行时覆盖这两个设置。

下面是创建一个存放 OpenAI 提供商凭据的命名集合的示例语句：你需要一个 OpenAI 的 API key，聊天（**chat**）endpoint 用一个，embedding endpoint 用一个：

```sql
CREATE NAMED COLLECTION ai_text_credentials AS
    provider = 'openai',
    endpoint = 'https://api.openai.com/v1/chat/completions',
    model = 'gpt-5.6-terra',
    api_key = 'sk-...';

-- The embedding functions (`aiEmbed`, `aiSimilarity`) do not read `model` from the named collection.
CREATE NAMED COLLECTION ai_embedding_credentials AS
    provider = 'openai',
    endpoint = 'https://api.openai.com/v1/embeddings',
    api_key = 'sk-...';
```

> **Note:** 任何 OpenAI 兼容的 API（例如 Ollama、LiteLLM）都可以通过设 `provider = 'openai'` 并把 endpoint 指向你的服务来使用。因此这套机制对本地模型同样有效。

接下来配置默认凭据设置：

```sql
SET ai_function_text_default_credentials = 'ai_text_credentials';
SET ai_function_embedding_default_credentials = 'ai_embedding_credentials';
```

现在就可以运行这些函数了。下面看几个例子。

## 理解你的数据：classify 与 filter {#understanding_your_data_classify_filter}

下面的例子使用 [Hacker News 数据集](https://clickhouse.com/docs/get-started/sample-datasets/hacker-news)——2800 万行帖子和评论，按该指南中的 Parquet schema 载入。我们关心的列是 `title`、`comment`、`author`、`score`、`type` 和 `timestamp`。请确保你已经完成上面的准备步骤。

`aiClassify` 接受一个字符串和一个常量标签列表，返回的恰好是其中某一个标签。模型被要求挑一个桶，所以它在这里的创造性很有限。

首页标题是个不错的切入点，因为它们很短，token 消耗低：

```sql
SELECT
    title,
    aiClassify(title, ['space', 'security', 'databases', 'startups', 'programming', 'other']) AS topic
FROM hackernews
WHERE (type = 'story') AND (score < 3000) AND (title != '')
ORDER BY score DESC
LIMIT 3 FORMAT Vertical;
```

返回：

```sql
Row 1:
──────
title: SpaceX’s Falcon Heavy successfully launches
topic: space

Row 2:
──────
title: Twitter Will Allow Employees to Work at Home Forever
topic: other

Row 3:
──────
title: No Cookie for You
topic: security
```

由于输出是 `String`，它能无缝融入标准 SQL。你可以在子查询里用 `aiClassify`，再对结果做聚合。凡是你会查询不止一次的东西，就把它分类进一个列，而不是每次重算。

---

## 用 SQL 分析，而不是 Python

这就是对高分 Hacker News 帖子做的主题分布统计，一行 Python 都没写。换成旧工作流，这会是一次导出、一个分类任务，再加载回 ClickHouse。

[浏览数据集](https://clickhouse.com/docs/get-started/sample-datasets/hacker-news?loc=blog-cta-1962-analyze-with-sql-not-python-explore-the-dataset&utm_blogctaid=1962)

---

`aiFilter` 返回 `UInt8`，这意味着它能直接进 `WHERE`，表现得跟任何其他布尔条件一样。这个函数最清楚地做到了 SQL 以前做不到的事。关键词检索只能找到包含 "database" 这个词的行；`aiFilter` 能找到有人正在抱怨数据库的行：

```sql
SELECT author, substring(comment, 1, 100) AS snippet
FROM (
  SELECT author, comment
  FROM hackernews
  WHERE type = 'comment' AND ilike(comment, '%database%')
  LIMIT 500
)
WHERE aiFilter(comment, 'the author is describing a production incident or outage they experienced') LIMIT 3 FORMAT Vertical;
```

返回：

```sql
Row 1:
──────
author:  0x0
snippet: Wow, the database connection ip and dbname were taken from http cookies!

Row 2:
──────
author:  AccountCreated
snippet: > The primary MCP database is comprised of 9 MongoDB shards
enough said.

Row 3:
──────
author:  tomazzi
snippet: The link goes to "Database Error - Error establishing a database connection" which is kind of intere
```

> **Note:** 由于 AI Function 调用可能处理得很慢，最好先在子查询里应用廉价谓词，再在外层查询里调用 LLM 谓词。

> 💡 **译注**：这个「先廉价谓词、后 LLM 谓词」的顺序不只是性能建议，它直接决定成本。LLM 谓词是按行计费的，`LIMIT 500` 之外的百万行如果也送进模型，账单会按行数线性膨胀。SQL 的求值顺序恰好给了你一个天然的漏斗：先用普通索引/`ilike` 把候选集削到几十上百行，再让模型做它独有的那部分判断。换句话说，把 `aiFilter` 当成一个昂贵的二级过滤器，而不是主过滤器。

## 重塑你的数据：generate 与 translate {#reshaping_your_data_generate_translate}

前面的分类例子是把文本分进桶；接下来两个函数会产出新文本。我们沿用同一个数据集和同样的配置。

`aiGenerate` 接受一个 prompt，返回模型写回来的任何内容。在 SQL 上下文里，prompt 通常是用 `concat` 从某一列拼出来的。

Hacker News 的评论是个好目标，因为很多评论很长，非常适合摘要。这个例子里我们还用 `params` map 传了 `system_prompt` 和 `temperature`，让输出的形态在行与行之间保持一致：

```sql

SELECT
    author,
    length(comment) AS original_chars,
    aiGenerate(
        concat('Summarize this Hacker News comment in one sentence: ', comment),
        map('system_prompt', 'You are terse. Reply with one sentence and no preamble.',
            'temperature', '0.3',
            'max_tokens', '2000'
)
    ) AS summary
FROM hackernews
WHERE type = 'comment' AND length(comment) > 1000
LIMIT 3 FORMAT Vertical;
```

返回：

```sql
Row 1:
──────
author:         0-_-0
original_chars: 1076
summary:        Some VPN providers have been court-verified to keep no logs, and given their financial incentive to protect their reputation plus mandatory data retention laws in many countries, using a reputable VPN is likely more private than relying on your local ISP.

Row 2:
──────
author:         0-_-0
original_chars: 1428
summary:        The comment shares Our World in Data links comparing COVID-19 confirmed cases, deaths, and case fatality rates across several countries using 7-day rolling averages.

Row 3:
──────
author:         0-_-0
original_chars: 1337
summary:        The commenter is drawing a parallel to Wim Hof, a man famous for extreme cold endurance feats and the ability to consciously control his immune system through a method combining cold exposure, breathing, and meditation.
```

你也可以做点有意思的：按组生成一次而不是按行生成一次，大概长这样：

```sql
SELECT aiGenerate(
    concat(
        'Write a three-bullet digest of what Hacker News was discussing. Titles:\n',
        arrayStringConcat(groupArray(title), '\n')
    )
) AS digest;
```

`aiTranslate` 接受文本和一个目标语言，语言可以是名称，也可以是 BCP-47 代码。值得知道的参数是 `instructions`，它把风格或方言上的指引传给模型：

```sql
SELECT title, aiTranslate(title, 'Spanish', map('instructions', 'Use polite form. Keep technical terms and product names in English.')) AS title_es
FROM hackernews
WHERE type = 'story' AND score < 3000 AND title != ''
ORDER BY score DESC LIMIT 3 FORMAT Vertical;
```

返回：

```sql
Row 1:
──────
title:    SpaceX’s Falcon Heavy successfully launches
title_es: El Falcon Heavy de SpaceX se lanza con éxito

Row 2:
──────
title:    Twitter Will Allow Employees to Work at Home Forever
title_es: Twitter Permitirá a sus Empleados Trabajar desde Casa para Siempre

Row 3:
──────
title:    No Cookie for You
title_es: Sin Cookie para Ti
```

因为两个函数都返回 `String`，它们可以嵌套。比如先摘要一条长评论，再翻译这个摘要：

```sql
aiTranslate(
 aiGenerate( concat('Summarize in one sentence: ', comment),
            map('system_prompt', 'Reply with one sentence, no preamble.') ),
 'es-MX' ) AS resumen;
```

## 完整的 RAG 循环，在数据库里 {#the_full_rag_cycle_in_the_database}

由 aiEmbed 和向量检索驱动的检索增强生成

![ClickHouse AI Functions MDSN-142.jpg](https://clickhouse.com/uploads/Click_House_AI_Functions_MDSN_142_59966a8ce7.jpg)

现在每个阶段都能用 SQL 完成：

1. 在写入时用物化视图里的 `aiEmbed()` 算 embedding，数据落地的同时向量就被填上。
2. 把数据和 Embeddings 存在一起
3. 用向量相似度索引建索引
4. 用 `cosineDistance` 对着已 embed 的数据做检索。
5. 用 `aiGenerate` 在检索到的上下文上生成答案

注意 `aiSimilarity()` 是临场任务（ad hoc）的便利路径：它一次调用就把两边都 embed 完并返回 cosine 相似度，非常适合做语义去重或给几千行排序。

{{< figure src="/images/posts/clickhouse/blog-0066-ai-functions-in-clickhouse/01-flow.svg" caption="RAG 的闭环不再跨系统：物化视图在写入时触发 aiEmbed() 把向量和原始文本存进同一张表，检索时用 cosineDistance 取 Top-K，最后把上下文拼进 prompt 交给 aiGenerate()——每一段都是 SQL。" >}}

## 给花销设一个天花板 {#putting_a_ceiling_on_spend}

和大多数 ClickHouse 函数不同，AI 函数除了 CPU 周期和内存，还有按 token 和美元计的每次调用成本。部署这类函数时，限制单次查询的 token 成本与用量很可能是你最先要考虑的事。为了帮你避免失控查询和吓人的 AI 账单，我们实现了一组配额设置，用来限制单次查询的 AI 函数用量。

以下 session 设置用于控制这些配额：

* [ai_function_max_input_tokens_per_query（默认 1000000）](https://clickhouse.com/docs/reference/settings/session-settings/ai-function#ai_function_max_input_tokens_per_query)
* [ai_function_max_output_tokens_per_query（默认 500000）](https://clickhouse.com/docs/reference/settings/session-settings/ai-function#ai_function_max_output_tokens_per_query)
* [ai_function_max_api_calls_per_query（默认 1000）](https://clickhouse.com/docs/reference/settings/session-settings/ai-function#ai_function_max_api_calls_per_query)

另外还有一个设置在触达配额上限时控制报错行为：[ai_function_throw_on_quota_exceeded](https://clickhouse.com/docs/reference/settings/session-settings/ai-function#ai_function_throw_on_quota_exceeded)（默认 1 —— 抛错）。

这些设置可以这样用：

```sql
SELECT
    title,
    aiClassify(title, ['space', 'security', 'databases', 'startups', 'programming', 'other']) AS topic
FROM hackernews
WHERE type = 'story' AND score > 100 AND title != ''
LIMIT 5000
SETTINGS ai_function_max_api_calls_per_query = 100;
```

文本类函数每行发一次请求，所以调用预算实质上就是行数预算。这条查询想要 5000 行，但只被允许 100 次请求，于是它停下了：

```sql
Code: 290. DB::Exception: AI API call limit reached: 100 calls made, maximum: 100.
This is controlled by the 'ai_function_max_api_calls_per_query' setting. (LIMIT_EXCEEDED)
```

计数是精确的，因为配额在每次请求派发之前都会校验，所以查询永远不会超出它的调用预算。把它设成 `0` 则关闭该限制。

token 配额同理，但它跟踪的是提供商实际报告的量，这更接近你真正被计费的部分。给长 Hacker News 评论做摘要是昂贵的那类，因为整条评论都会进 prompt：

```sql
SELECT
    author,
    aiGenerate(
        concat('Summarize this Hacker News comment in one sentence: ', comment),
        map('system_prompt', 'You are terse. Reply with one sentence and no preamble.',
            'temperature', '0.3')
    ) AS summary
FROM hackernews
WHERE type = 'comment' AND length(comment) > 1000
LIMIT 2000
SETTINGS
    ai_function_max_input_tokens_per_query = 500000,
    ai_function_max_output_tokens_per_query = 50000;

Code: 290. DB::Exception: AI input token limit reached or exceeded: 500642 tokens consumed,
maximum: 500000. This is controlled by the 'ai_function_max_input_tokens_per_query' setting.
```

注意措辞是 "reached or exceeded"（达到或超过）。一次调用的 token 成本要等响应回来才知道，所以总量可能超出最多每个线程一个在途请求的量。**留出余量**，不要把上限设成你刚好能承受的那个数字。

中断是合理的默认行为，但不总是你想要的。一次长时间的分类任务跑到 99% 然后什么都不返回，比返回绝大部分结果更糟。`ai_function_throw_on_quota_exceeded = 0` 把配额变成软停止：

```sql
SELECT
    topic,
    count() AS stories
FROM (
    SELECT aiClassify(title, ['space', 'security', 'databases', 'startups', 'programming', 'other']) AS topic
    FROM hackernews
    WHERE type = 'story' AND score > 100 AND title != ''
    LIMIT 5000
)
WHERE topic != ''
GROUP BY topic
ORDER BY stories DESC
SETTINGS
    ai_function_max_api_calls_per_query = 1000,
    ai_function_throw_on_quota_exceeded = 0;
```

超出配额的行会拿到该列的默认值——对 `String` 就是空字符串——查询照常成功。`WHERE topic != ''` 再把它们过滤掉，于是你得到一个部分但诚实的聚合，而不是一个异常。

想看一条查询实际花了多少，从 `system.query_log` 里读 profile events：

```sql
SELECT
    ProfileEvents['AIAPICalls']      AS api_calls,
    ProfileEvents['AIInputTokens']   AS input_tokens,
    ProfileEvents['AIOutputTokens']  AS output_tokens,
    ProfileEvents['AIRowsProcessed'] AS rows_processed,
    ProfileEvents['AIRowsSkipped']   AS rows_skipped
FROM system.query_log
WHERE query_id = 'hn_classify' AND type = 'QueryFinish'
ORDER BY event_time DESC
LIMIT 1 FORMAT Vertical;

Row 1:
──────
api_calls:      1000
input_tokens:   24310
output_tokens:  3122
rows_processed: 1000
rows_skipped:   4000
```

只要开了 `ai_function_throw_on_quota_exceeded = 0`，`AIRowsSkipped` 就是你要盯的那个指标，因为它统计的是被悄悄给了默认值的行——可能来自配额削减，也可能来自错误。给配额定尺寸最便宜的办法，是先在一个 `LIMIT 100` 的样本上跑一遍再乘上去。

配置配额时有几件事要记住：

* **把它们设成顶层查询的。** 子查询上的 `SETTINGS` 子句对配额设置是无效的。
* **它们是 per server、per query fragment 的。** 在同一个执行上下文里，上限是精确的，并被所有 AI 函数、block 和线程共享。分布式查询可以在*每个分片*上各派发到上限，所以要除以你的分片数。
* **token 配额需要一个会上报用量的提供商。** OpenAI、Anthropic 和 vLLM 都上报。省略 `usage` 对象的提供商会让 token 计数器停在 `0`，那些限制就永远不会触发，这种情况下你应该改用 `ai_function_max_api_calls_per_query` 来兜底。
* **Embedding 函数从不产生 completion token**，所以输出 token 限制对 `aiEmbed` 和 `aiSimilarity` 不适用。
* **重试也计入调用配额**。`ai_function_max_retries` 默认为 `1`，所以 1000 的预算覆盖的是 1000 *次尝试*，而不是 1000 行——如果提供商返回了瞬时错误的话。

## 上线前你需要知道的事 {#things_to_know_before_you_ship}

把它推上生产之前，请记住这些顾虑与限制：

* **提示注入**：输入文本会左右模型，所以把输出当作不可信内容，绝不要把它喂给生成的 SQL 或 shell 命令。
* **非确定性**：同样的行喂进 LLM 会得到不同的答案，所以用 temperature = 0，并考虑把结果物化而不是反复重算。
* **成本**：成本和延迟随行数线性增长，所以永远先用 `LIMIT` 测，并利用上面说的配额设置
* **安全**：把 `remote_url_allow_hosts` 限制在你的提供商范围内，endpoint 走 HTTPS，并记住提供商在 TLS 终止之后看到的是明文数据。

## 结论 {#conclusion}

AI Functions 把分类、翻译、embedding 和生成放进了 ClickHouse World 的 SQL 地图上。完整的 RAG 循环现在就跑在数据本来就在的地方。我们很期待听到你如何基于这些能力构建自己的应用。

---

## 在 ClickHouse Cloud 里试用 AI Functions

AI Functions 目前处于 ClickHouse Cloud 的私有预览阶段。

[加入私有预览](https://clickhouse.com/cloud/ai-functions-and-inference-services-waitlist?loc=blog-cta-1963-try-ai-functions-in-clickhouse-cloud-join-the-private-preview&utm_blogctaid=1963)

---

## 总结

- **定位**：AI Functions 不是又一个外部编排层，而是把 LLM 调用降级成 SQL 表达式。价值不在于「能调模型」，而在于**数据不用出库**——省掉一次导出、一次回灌，以及中间那层永远对不齐的同步逻辑。
- **函数选型**：分类用 `aiClassify`、抽取用 `aiExtract`、自由生成用 `aiGenerate`、翻译用 `aiTranslate`、打码用 `aiRedact`；语义过滤 `aiFilter` 是唯一能进 `WHERE` 的，也是最能改变查询形态的一个；`aiEmbed` / `aiSimilarity` 负责向量侧。
- **成本模型与 CPU 函数根本不同**：AI 函数按 token 和调用次数计费，默认上限是单查询 100 万输入 token、50 万输出 token、1000 次 API 调用。调用额度是精确的，token 额度会超发一个在途请求的量——**留余量**。
- **两个易踩的坑**：一是配额必须写在顶层查询的 `SETTINGS`，子查询上的会被忽略；二是分布式查询的调用上限是**每个分片**各算一份，要除以分片数。
- **软停止是个真选项**：`ai_function_throw_on_quota_exceeded = 0` 让超额行退化成默认值，配合 `WHERE col != ''` 就能拿到部分结果而不是异常——之后再从 `system.query_log` 的 `AIRowsSkipped` 里确认到底丢了多少行。
- **上生产前的底线**：输出一律视为不可信（防提示注入）、temperature 设 0 或物化结果（防非确定性）、先用 `LIMIT 100` 估成本再乘、`remote_url_allow_hosts` 收敛到自家提供商。
