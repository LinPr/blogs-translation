# 用 LlamaIndex 和 ClickHouse 为 Hacker News 与 Stack Overflow 构建聊天机器人

> 原文标题：Building a Chatbot for Hacker News and Stack Overflow with LlamaIndex and ClickHouse
> 原文链接：https://clickhouse.com/blog/building-hackernews-stackoverflow-chatbot-with-llamaindex-and-clickhouse
> 发布日期：2024-02-28
> 原文作者：Dale McDiarmid

---

## 核心要点

- HackBot 是一个把「结构化问卷数据（Stack Overflow 2021，83,439 份回答）」和「非结构化评论（Hacker News，2,800 万行以上，384 维向量）」组合起来给 LLM 提供上下文的聊天机器人，全部代码不到几百行。
- LlamaIndex 负责三件事：把自然语言转成 SQL（`NLSQLTableQueryEngine`）、把问题转向量检索（`VectorIndexAutoRetriever`）、以及用 `SQLAutoVectorQueryEngine` 自动判断该走哪条路径、是否需要互相增强。
- 自定义 prompt 是必需的：`surveys` 表里有 `Array(String)` 列，必须用 `arrayJoin` 聚合，所以模板里要给 LLM 一个正确示例，否则生成不出可执行的 SQL。
- 向量检索靠 `ClickHouseVectorStore` 发出的 `cosineDistance` 查询完成，并且可以用 metadata（`post_score`、`by`、`time`）自动追加过滤条件，甚至能加 `length >= 20` 这样的质量过滤把结果变好。
- 端到端示例：「100 人以下公司的人最想用哪些 Web 技术」→ 自动生成 SQL → 得到 React.js（9,765 票）等前五名 → 把问题改写成「为什么想用它们」→ 向量检索 HN 评论 → LLM 生成回答。
- 作者对生产化非常克制：这套 demo 的流水线「相当脆弱」，多步决策都可能走错分支，真正难的是对 RAG 流水线做可观测性与评测。

## 导读

这是一篇 ClickHouse 官方的实战教程，作者 Dale McDiarmid 用真实数据（Hacker News 评论 + Stack Overflow 开发者调查）搭了一个叫 HackBot 的问答机器人，用来回答「开发者社区到底怎么看某个技术」这类问题。文章的价值在于它演示了 RAG 里最容易含糊带过的一环：如何让「查表的精确问题」和「翻评论的模糊问题」在同一个查询引擎里自动路由、互相补全。全文给出可运行的 schema、完整的 prompt 模板、三条查询引擎的组装代码，以及 Streamlit 的界面代码，最后还诚实地点出了这类 demo 到生产之间的鸿沟。适合想动手做 RAG 应用、或者想看看 ClickHouse 作为向量库怎么用的读者。

---

## 引言

Hacker News 和 Stack Overflow 里有大量关于开发者工具现状的数据，既包括人们为之兴奋的东西，也包括他们正在挣扎的东西。虽然这些工具的使用是按帖子逐条记录的，但如果你把所有数据聚合起来，就能对生态有一个很好的全局认识。作为这两者的重度用户，我们想知道一些问题的答案：

**「在超过 1000 人的组织里工作的人，最想用哪个基础设施工具，主流的看法是什么？」**

本篇博文里，我们会用 ClickHouse、LlamaIndex、Streamlit 和 OpenAI 构建一个由 LLM 驱动的聊天机器人「HackBot」，用它来回答这类问题。**你将学到：**

* 如何在 ClickHouse 中存储和查询向量
* 如何用 LlamaIndex 把文本转成 SQL 查询，并通过新的 ClickHouse-LlamaIndex 集成，把查询在 ClickHouse 里的 Stack Overflow 问卷数据上执行
* 如何用 LlamaIndex 在 Hacker News 上做带 metadata 过滤的向量检索
* 如何把两种检索方式结合起来，为 LLM 提供丰富的上下文
* 如何用 Streamlit 快速搭一个聊天式 UI

## 一些背景

去年，我们[探索过 ClickHouse 如何作为向量数据库使用](https://clickhouse.com/blog/vector-search-clickhouse-p2)——当用户需要高性能的线性扫描来获得准确结果，和/或需要把向量检索与通过 SQL 对 metadata 做过滤、聚合结合起来时。用户可以利用这些能力，通过检索增强生成（RAG）流水线为基于 LLM 的应用提供上下文。随着我们对向量检索底层支持的投资持续进行[相关 PR](https://github.com/ClickHouse/ClickHouse/pull/60202)，我们意识到：要支持用户构建依赖向量检索的应用，我们也必须投资周围的生态。

本着这个精神，我们最近为 LlamaIndex [添加了 ClickHouse 支持](https://github.com/run-llama/llama_index/pull/10583)，并增强了 [Langchain 对 ClickHouse 精确匹配的支持](https://github.com/langchain-ai/langchain/pulls?q=is%3Apr+is%3Aopen+ClicKhouse)与模板，以简化上手体验。

在改进这些集成的过程中，我们也花了一点时间把它们投入实战，构建了一个叫 HackBot 的应用。这个应用基于 LlamaIndex。具体来说，我们会用 ClickHouse 与 LlamaIndex 的组合，把来自 SQL 表的结构化结果与非结构化的向量检索结合起来，为 LLM 提供上下文。

如果你好奇我们是如何用不到几百行代码做出下面这个效果的（提示：Streamlit 在这里帮了大忙），继续往下读，或者直接看[代码](https://github.com/ClickHouse/examples/tree/main/blog-examples/llama-index/hacknernews_app)……

![hackbot.png](https://clickhouse.com/uploads/hackbot_509f845c3e.png)

## 为什么选 LlamaIndex？

我们在[之前的文章](https://clickhouse.com/blog/retrieval-augmented-generation-rag-with-clickhouse-bedrock)里讨论过检索增强生成（RAG）的概念，以及这项技术如何把预训练语言模型的能力与信息检索系统的优势结合起来。这里的目标通常很直接：通过给模型提供从其他来源获得的额外信息（上下文，通常来自向量检索），提升生成文本的质量与相关性。

理论上用户可以手动搭建这些 RAG 流程，而 LlamaIndex 提供了一个灵活的数据框架与工具集，用于把数据源连接到大型语言模型。它把许多已有的工作流封装成函数库，并支持向几乎任何数据存储插入数据与查询数据，因此开发者可以专注于那些真正影响结果质量的组件，而不是被应用的「胶水」缠住。本篇博文里我们会用 LlamaIndex 的查询接口，让代码保持精简。

> LlamaIndex 的优势之一是它能在极广的集成范围内工作。除了可插拔的向量存储接口，用户还可以接入自己的 LLM、embedding 模型、图存储和文档存储，并且几乎可以 hook 并定制 RAG 流水线的每一步。所有这些集成都能够在 [LlamaHub](https://llamahub.ai/?tab=storage) 上浏览。

## 我们的应用

为了说明 LlamaIndex 带来的好处，让我们看看我们的应用「HackBot」。它接收的问题旨在获得对 Hacker News 上人们的观点以及 Stack Overflow 所做调查的总结。在我们的概念验证中，这些问题大致有三种形式：

1. **结构化**问题，可以由 Stack Overflow 问卷数据回答，例如「最流行的数据库是什么？」。要回答它，必须先生成一条 SQL 查询，然后把结果返回给用户。我们在[之前的博客](https://clickhouse.com/blog/retrieval-augmented-generation-rag-with-clickhouse-bedrock)里探讨过自然语言转 SQL 的挑战。
2. **非结构化**问题，总结人们在技术上的观点，例如「大家怎么评价 ClickHouse？」。这需要对 Hacker News 帖子做向量检索，找出相关评论，然后把这些评论作为上下文提供给 LLM，生成自然语言回答。
3. **结构化 + 非结构化**问题。这种情况下，用户提出的问题需要同时从问卷结果和帖子中获取上下文。比如用户问「大家对最流行的数据库是怎么说的？」这时我们需要先从问卷结果中确定最流行的数据库，再用它去 Hacker News 帖子里检索观点，只有到这时才能把上下文提供给 LLM 生成回答。

要支持这些，就得到一个相当复杂的 RAG 流程：上述每一类都对应一条流水线，其中包含多个决策点：

![判断问题类型](https://clickhouse.com/uploads/Determine_question_type_52c98cb110.png)

![结构化流水线](https://clickhouse.com/uploads/Structured_1_2b9279e1c6.png)

![非结构化流水线](https://clickhouse.com/uploads/Unstructured_pipeline_a13afb5f2f.png)

![结构化 + 非结构化](https://clickhouse.com/uploads/Structured_unstructured_f1385f8be9.png)

{{< figure src="/images/posts/clickhouse/blog-0141-building-hackernews-stackoverflow-chatbot-with-llamaindex-and-clickhouse/01-flow.svg" caption="SQLAutoVectorQueryEngine 的路由机制：先用 LLM 判断问题该走 SQL 还是向量检索，若走 SQL 还会判断是否要用检索结果扩写问题，最后把两路上下文交给 LLM 生成回答。" >}}

用 ClickHouse 让我们的问题简化了，因为它既可以作为结构化信息源（问卷，通过 SQL 访问），也可以作为非结构化信息源（通过向量检索）。但通常这仍需大量应用层胶水与测试工作：从确保 prompt 有效，到在决策点解析响应。

幸运的是，LlamaIndex 让所有这些复杂度都能被封装，并通过一组现成的库调用来处理。

### 数据集

任何好的应用首先要数据。如前所述，我们的 Hacker News（HN）与 Stack Overflow 帖子分别代表驱动应用的结构化与非结构化数据。我们的 HN 数据超过 2,800 万行、体积达到 NGiB 量级，而 Stack Overflow 小得多，只有 83,439 份回答。

我们的 Hacker News 行由用户评论及相关 metadata 组成，例如发帖时间、用户名、帖子的分数。文本已用 `sentence-transformers/all-MiniLM-L6-v2` 做了 embedding，产出 384 维向量。这得到如下 schema：

```sql
CREATE TABLE hackernews
(
    `id` String,
    `doc_id` String,
    `comment` String,
    `text` String,
    `vector` Array(Float32),
    `node_info` Tuple(start Nullable(UInt64), end Nullable(UInt64)),
    `metadata` String,
    `type` Enum8('story' = 1, 'comment' = 2, 'poll' = 3, 'pollopt' = 4, 'job' = 5),
    `by` LowCardinality(String),
    `time` DateTime,
    `title` String,
    `post_score` Int32,
    `dead` UInt8,
    `deleted` UInt8,
    `length` UInt32,
    `parent` UInt32,
    `kids` Array(UInt32)
)
ENGINE = MergeTree
ORDER BY (toDate(time), length, post_score)
```

你可能注意到我们除了 `text` 列还有 `comment` 列。`text` 列同时包含 `comment` 以及该帖子的父级与子级文本——例如有人回复了某条评论，它就变成子级。这样做的目的是在返回某一行时，简单地为 LLM 提供更多上下文。关于我们如何生成这份数据，见[这里](https://gist.github.com/gingerwizard/fc18cf5a3b9945b626cecb88a2deaa49)。

`metadata` 列包含一些字段，LlamaIndex 工作流可以自动对这些字段做查询——例如当它判断回答某问题需要额外过滤条件时。在当前实现里，这一列我们用的是包含 JSON 的字符串。将来生产就绪后，我们计划把它改成 JSON 类型以获得更好的查询性能。目前我们把所有列都复制到这个字符串里，从而让它们对 LlamaIndex 可用，例如：

```json
{"deleted":0,"type":"story","by":"perler","time":"2006-10-13 14:46:50","dead":0,"parent":0,"poll":0,"kids":[454479],"url":"http:\/\/www.techcrunch.com\/2006\/10\/13\/realtravel-trip-planner-cut-paste-share-travel-tips\/","post_score":2,"title":"RealTravel Trip Planner: Cut, Paste & Share Travel Tips","parts":[],"descendants":0}
```

ClickHouse 的老用户会注意到排序键。这将有助于应用后续按日期、帖子长度（文本的 token 数）以及 HN 给出的分数做过滤查询。

如果你想跟着操作，我们把所有数据放在 S3 bucket 里的一个 Parquet 文件中。你可以运行下面的命令插入数据：

```sql
INSERT INTO hackernews SELECT * FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/hackernews/embeddings/hackernews-llama.parquet')
```

我们的 HN 数据覆盖 2006 年 10 月到 2021 年 10 月。为了确保 Stack Overflow 数据与之对齐，我们只加载 2021 年的问卷结果。

> 扩展这些数据集会是一件相当直接的工作，尽管问卷的列在不同年份有所差异。把这些数据跨年份对齐之后，就能回答诸如「2022 年的人对最流行的 Web 技术是怎么说的？」这类问题。我们把这件事留给热心的读者当练习。

这份数据包含大量列，如下方 schema 所示：

```sql
CREATE TABLE surveys
(
   `response_id` Int64,
   `development_activity` Enum8('I am a developer by profession' = 1, 'I am a student who is learning to code' = 2, 'I am not primarily a developer, but I write code sometimes as part of my work' = 3, 'I code primarily as a hobby' = 4, 'I used to be a developer by profession, but no longer am' = 5, 'None of these' = 6, 'NA' = 7),
   `employment` Enum8('Independent contractor, freelancer, or self-employed' = 1, 'Student, full-time' = 2, 'Employed full-time' = 3, 'Student, part-time' = 4, 'I prefer not to say' = 5, 'Employed part-time' = 6, 'Not employed, but looking for work' = 7, 'Retired' = 8, 'Not employed, and not looking for work' = 9, 'NA' = 10),
   `country` LowCardinality(String),
   `us_state` LowCardinality(String),
   `uk_county` LowCardinality(String),
   `education_level` Enum8('Secondary school (e.g. American high school, German Realschule or Gymnasium, etc.)' = 1, 'Bachelor's degree (B.A., B.S., B.Eng., etc.)' = 2, 'Master's degree (M.A., M.S., M.Eng., MBA, etc.)' = 3, 'Other doctoral degree (Ph.D., Ed.D., etc.)' = 4, 'Some college/university study without earning a degree' = 5, 'Something else' = 6, 'Professional degree (JD, MD, etc.)' = 7, 'Primary/elementary school' = 8, 'Associate degree (A.A., A.S., etc.)' = 9, 'NA' = 10),
   `age_started_to_code` Enum8('Younger than 5 years' = 1, '5 - 10 years' = 2, '11 - 17 years' = 3, '18 - 24 years' = 4, '25 - 34 years' = 5, '35 - 44 years' = 6, '45 - 54 years' = 7, '55 - 64 years' = 8, 'Older than 64 years' = 9, 'NA' = 10),
   `how_learned_to_code` Array(String),
   `years_coding` Nullable(UInt8),
   `years_as_a_professional_developer` Nullable(UInt8),
   `developer_type` Array(String),
   `organization_size` Enum8('Just me - I am a freelancer, sole proprietor, etc.' = 1, '2 to 9 employees' = 2, '10 to 19 employees' = 3, '20 to 99 employees' = 4, '100 to 499 employees' = 5, '500 to 999 employees' = 6, '1,000 to 4,999 employees' = 7, '5,000 to 9,999 employees' = 8, '10,000 or more employees' = 9, 'I don't know' = 10, 'NA' = 11),
   `compensation_total` Nullable(UInt64),
   `compensation_frequency` Enum8('Weekly' = 1, 'Monthly' = 2, 'Yearly' = 3, 'NA' = 4),
   `language_have_worked_with` Array(String),
   `language_want_to_work_with` Array(String),
   `database_have_worked_with` Array(String),
   `database_want_to_work_with` Array(String),
   `platform_have_worked_with` Array(String),
   `platform_want_to_work_with` Array(String),
   `web_framework_have_worked_with` Array(String),
   `web_framework_want_to_work` Array(String),
   `other_tech_have_worked_with` Array(String),
   `other_tech_want_to_work` Array(String),
   `infrastructure_tools_have_worked_with` Array(String),
   `infrastructure_tools_want_to_work_with` Array(String),
   `developer_tools_have_worked_with` Array(String),
   `developer_tools_want_to_work_with` Array(String),
   `operating_system` Enum8('MacOS' = 1, 'Windows' = 2, 'Linux-based' = 3, 'BSD' = 4, 'Other (please specify):' = 5, 'Windows Subsystem for Linux (WSL)' = 6, 'NA' = 7),
   `frequency_visit_stackoverflow` Enum8('Multiple times per day' = 1, 'Daily or almost daily' = 2, 'A few times per week' = 3, 'A few times per month or weekly' = 4, 'Less than once per month or monthly' = 5, 'NA' = 6),
   `has_stackoverflow_account` Enum8('Yes' = 1, 'No' = 2, 'Not sure/can\'t remember' = 3, 'NA' = 4),
   `frequency_use_in_stackoverflow` Enum8('Multiple times per day' = 1, 'Daily or almost daily' = 2, 'A few times per week' = 3, 'A few times per month or weekly' = 4, 'Less than once per month or monthly' = 5, 'I have never participated in Q&A on Stack Overflow' = 6, 'NA' = 7),
   `consider_self_active_community_member` Enum8('Yes, definitely' = 1, 'Neutral' = 2, 'Yes, somewhat' = 3, 'No, not at all' = 4, 'No, not really' = 5, 'NA' = 6, 'Not sure' = 7),
   `member_other_communities` Enum8('Yes' = 1, 'No' = 2, 'NA' = 4),
   `age` Enum8('Under 18 years old' = 1, '18-24 years old' = 2, '25-34 years old' = 3, '35-44 years old' = 4, '45-54 years old' = 5, '55-64 years old' = 6, '65 years or older' = 7, 'NA' = 8, 'Prefer not to say' = 9),
   `annual_salary` Nullable(UInt64)
)
ENGINE = MergeTree
ORDER BY tuple()
```

> 这里的列名非常具有描述性，例如 `infrastructure_tools_have_worked_with` 描述的是用户想使用的工具列表。这些列名之所以这样选，和我们在这里宽松地使用 Enum 类型而不是 LowCardinality 是同一个原因：这些选择让数据自我描述。后面我们的 LLM 在生成 SQL 查询时需要参考这个 schema。通过使用 Enum 与自描述的列名，就避免了额外提供「每一列的含义与可能取值」这类上下文的需要。

从原始格式解析这份数据需要几个 SQL 函数。原始命令可以在[这里](https://gist.github.com/gingerwizard/d3b32ed801973498e87145ed0c6e4bdb)找到，为简洁起见我们同样把最终数据以 Parquet 形式提供：

```sql
INSERT INTO surveys SELECT * FROM s3('https://datasets-documentation.s3.eu-west-3.amazonaws.com/stackoverflow/surveys/2021/surveys-llama.parquet')
```

值得一提的是，数据也可以通过 LlamaIndex [插入 ClickHouse](https://github.com/run-llama/llama_index/blob/main/docs/examples/vector_stores/ClickHouseIndexDemo.ipynb)。出于性能和简洁的考虑，我们选择直接通过 ClickHouse 客户端来做。

## 在 LlamaIndex 里构建 RAG 流水线

LlamaIndex 有 Python 和 TypeScript 两个版本。我们的示例用 Python，原因仅仅是我更喜欢它 :)

与其一次性构建整个 RAG 流程，我们先把积木拼起来：分别为结构化查询和非结构化查询测试一个独立的查询引擎。

> 要为 LlamaIndex 安装 ClickHouse 集成，只需使用 `pip install llama-index-vector-stores-clickhouse`

### 用 LlamaIndex 生成 SQL

如前所述，我们需要把一些问题转换成针对 Stack Overflow 数据的 SQL 查询。与其自己构造包含 schema 的 prompt、向 ChatGPT 发一个 HTTP 请求、再解析响应，我们可以依靠 LlamaIndex 用几次调用完成。下面的 notebook 可以在[这里](https://github.com/ClickHouse/examples/blob/main/blog-examples/llama-index/hacknernews_app/structured_nl_to_sql.ipynb)找到。

```python
CLICKHOUSE_TEXT_TO_SQL_TMPL = (
    "Given an input question, first create a syntactically correct {dialect} "
    "query to run, then look at the results of the query and return the answer. "
    "You can order the results by a relevant column to return the most "
    "interesting examples in the database.\n\n"
    "Never query for all the columns from a specific table, only ask for a "
    "few relevant columns given the question.\n\n"
    "Pay attention to use only the column names that you can see in the schema "
    "description. "
    "Be careful to not query for columns that do not exist. "
    "Pay attention to which column is in which table. "
    "Also, qualify column names with the table name when needed. \n"
    "If needing to group on Array Columns use the ClickHouse function arrayJoin e.g. arrayJoin(columnName) \n"
    "For example, the following query identifies the most popular database:\n"
    "SELECT d, count(*) AS count FROM so_surveys GROUP BY "
    "arrayJoin(database_want_to_work_with) AS d ORDER BY count DESC LIMIT 1\n"
    "You are required to use the following format, each taking one line:\n\n"
    "Question: Question here\n"
    "SQLQuery: SQL Query to run\n"
    "SQLResult: Result of the SQLQuery\n"
    "Answer: Final answer here\n\n"
    "Only use tables listed below.\n"
    "{schema}\n\n"
    "Question: {query_str}\n"
    "SQLQuery: "
)

CLICKHOUSE_TEXT_TO_SQL_PROMPT = PromptTemplate(
    CLICKHOUSE_TEXT_TO_SQL_TMPL,
    prompt_type=PromptType.TEXT_TO_SQL,
)
# (1) Query engine for ClickHouse exposed through SQLAlchemy
engine = create_engine(
    f'clickhouse+native://{username}:{password}@{host}:' +
    f'{native_port}/{database}?compression=lz4&secure={secure}'
)
sql_database = SQLDatabase(engine, include_tables=["surveys"], view_support=True)


# (2) Natural language to SQL query engine
nl_sql_engine = NLSQLTableQueryEngine(
    sql_database=sql_database,
    tables=["surveys"],
    text_to_sql_prompt=CLICKHOUSE_TEXT_TO_SQL_PROMPT,
    llm=OpenAI(model="gpt-4"),
    verbose=True
)

response = nl_sql_engine.query("What is the most popular database?")

print(f"SQL query: {response.metadata['sql_query']}")
print(f"Answer: {str(response)}")
```

这里的关键组件是 (2) 处使用的 [`NLSQLTableQueryEngine`](https://docs.llamaindex.ai/en/stable/understanding/putting_it_all_together/structured_data.html#natural-language-sql) 引擎，它负责查询我们的 LLM（OpenAI gpt-4），并把 schema 和 prompt 传进去。在从响应中提取出 SQL 查询之后，它先在 ClickHouse 实例上执行这条查询，然后才构建回答。

上面的输出把 MySQL 列为最流行的数据库（根据 2021 年的 Stack Overflow 数据！）：

```
SQL query: SELECT d, count(*) AS count FROM surveys GROUP BY arrayJoin(database_have_worked_with) AS d ORDER BY count DESC LIMIT 1
Answer: The most popular database is MySQL.
```

你会注意到我们用了自定义 prompt，而不是 Llama 提供的默认 prompt。这是必需的，因为我们的 `surveys` 表包含 `Array(String)` 列。要聚合这些列并返回所需的标量，我们需要用 [arrayJoin](https://clickhouse.com/docs/en/sql-reference/functions/array-join#important-note) 函数。因此我们在模板里放了一个这样的示例。关于它与默认 prompt 的对比，见[这里](https://www.diffchecker.com/k3z1umdv/)。

> 💡 **译注**：必须自定义 prompt 的根因，是问卷数据的「多选」语义与关系型数据库的「一行一个值」假设冲突。`database_want_to_work_with` 是 `Array(String)`，一条回答里可能同时列出 MySQL 和 PostgreSQL；如果不展开就 `GROUP BY` 它，ClickHouse 会按整个数组的取值组合分组，得到的是「MySQL+PostgreSQL 这个组合出现几次」，而不是「MySQL 被选了几次」。`arrayJoin` 的作用是把一行按数组元素展开成多行（行数变多、其余列重复），之后 `GROUP BY arrayJoin(...) AS d` 才是真正的「按单个选项计数」。而 LLM 默认的 text-to-SQL 模板没见过这种写法，只会生成 `GROUP BY array_column`，所以必须把正确示例写进 prompt——这也说明「让模型会用某个数据库的方言」靠的是提示词里的样例，而不是模型自身的通用能力。

### 用 LlamaIndex 做向量检索获取上下文

为了处理非结构化问题，我们需要能把问题转成向量 embedding 去查询 ClickHouse，然后把结果传给 LLM 生成回答。理想情况下，这还应利用我们 Hacker News 帖子上的 metadata，例如让用户能问「用户 `zX41ZdbW` 主要在发什么内容？」这要求我们告诉 Llama，`metadata` 列里有哪些字段可供查询。

```python
CLICKHOUSE_CUSTOM_SUFFIX = """
The following is the datasource schema to work with.
IMPORTANT: Make sure that filters are only used as needed and only suggest filters for fields in the data source.

Data Source:
{info_str}

User Query:
{query_str}

Structured Request:
"""

CLICKHOUSE_VECTOR_STORE_QUERY_PROMPT_TMPL = PREFIX + EXAMPLES + CLICKHOUSE_CUSTOM_SUFFIX
Settings.embed_model = FastEmbedEmbedding(
       model_name="sentence-transformers/all-MiniLM-L6-v2",
       max_length=384,
       cache_dir="./embeddings/"
   )
client = clickhouse_connect.get_client(
   host=host, port=port, username=username, password=password,
   secure=secure
)
# (1) Build a ClickHouseVectorStore
vector_store = ClickHouseVectorStore(clickhouse_client=client, table="hackernews")
vector_index = VectorStoreIndex.from_vector_store(vector_store)
# (2) Inform the retriever of the available metadata fields
vector_store_info = VectorStoreInfo(
       content_info="Social news posts and comments from users",
       metadata_info=[
           MetadataInfo(
               name="post_score", type="int", description="Score of the comment or post",
           ),
           MetadataInfo(
               name="by", type="str", description="the author or person who posted the comment",
           ),
           MetadataInfo(
               name="time", type="date", description="the time at which the post or comment was made",
           ),
       ]
   )

# (3) A retriever for vector store index that uses an LLM to automatically set vector store query parameters.
vector_auto_retriever = VectorIndexAutoRetriever(
   vector_index, vector_store_info=vector_store_info, similarity_top_k=10,
   prompt_template_str=CLICKHOUSE_VECTOR_STORE_QUERY_PROMPT_TMPL, llm=OpenAI(model="gpt-4"),
)


# Query engine to query engine based on context
retriever_query_engine = RetrieverQueryEngine.from_args(vector_auto_retriever, llm=OpenAI(model="gpt-4"))

response = retriever_query_engine.query("What is the user zX41ZdbW saying about ClickHouse?")

print(f"Answer: {str(response)}")
```

这里我们首先在 (1) 处构建 [`ClickHouseVectorStore`](https://github.com/run-llama/llama_index/blob/da5f941662b65d2e3fe2100f2b58c3ba98d49e90/llama-index-integrations/vector_stores/llama-index-vector-stores-clickhouse/llama_index/vector_stores/clickhouse/base.py#L116)，然后用它在 (3) 处构建 [`VectorIndexAutoRetriever`](https://docs.llamaindex.ai/en/stable/examples/vector_stores/LanternAutoRetriever.html#define-vectorindexautoretriever)。注意我们还告诉了 retriever 有哪些可用的 metadata 信息，它会用这些信息自动给 ClickHouse 向量查询追加过滤条件。我们的 `sentence-transformers/all-MiniLM-L6-v2` 模型是全局设置的，任何经后续 `query` 方法传入的文本都会先用它生成 embedding，然后再去查询 ClickHouse：

> 我们也调整了默认 prompt，因为我们发现即使 metadata 里并没有相应字段，过滤条件也会被注入。

运行 [notebook](https://github.com/ClickHouse/examples/blob/main/blog-examples/llama-index/hacknernews_app/unstructured_nl_with_vector_store.ipynb) 时可以从日志里看到这一点。

`Using filters: [('by', '==', 'zX41ZdbW')]`

我们最终的回复表明 `zX41ZdbW` 对 ClickHouse 相当了解——好消息，因为他是 CTO！

> 「用户 zX41ZdbW 分享了几条关于 ClickHouse 的见解。他提到 ClickHouse 在聚合函数中简单地加上 `__restrict` 之后性能提升了 1.6 倍。他还提到他们给 ClickHouse 里的 Ryu 打了补丁，让浮点数在看起来是整数时能有更好的表示和更好的性能。他还分享说 ClickHouse 可以对数据清理做批量 DELETE 操作，能满足数据清理、保留期和 GDPR 的要求。他还提到他很期待一篇提供更多对比参考的博文，用来优化 ClickHouse 性能。」

在底层，这段代码调用了 [`ClickHouseVectorStore`](https://github.com/run-llama/llama_index/tree/main/llama-index-integrations/vector_stores/llama-index-vector-stores-clickhouse)，它会发起一条 [cosineDistance](https://clickhouse.com/docs/en/sql-reference/functions/distance-functions#cosinedistance) 查询（与[我们早前的博客](https://clickhouse.com/blog/vector-search-clickhouse-p1)里讨论的类似）来找出概念上相似的帖子。

### 把结构化与非结构化结合起来

有了上面这些查询引擎，我们就可以用 [`SQLAutoVectorQueryEngine`](https://docs.llamaindex.ai/en/stable/examples/query_engine/SQLAutoVectorQueryEngine.html#define-sqlautovectorqueryengine) 引擎把它们组合起来。这个引擎的文档很好地概括了它的功能：

> SQL + 向量索引自动检索查询引擎。
>
> 这个查询引擎可以同时查询 SQL 数据库和向量数据库。它会先判断是否需要查询 SQL 数据库或向量存储。如果判断要查 SQL 数据库，它还会判断是否用从向量存储检索到的结果来增强信息。我们使用 [VectorIndexAutoRetriever](https://docs.llamaindex.ai/en/stable/examples/vector_stores/LanternAutoRetriever.html#define-vectorindexautoretriever) 来做检索。

把 `nl_sql_engine` 与 `retriever_query_engine` 用到 [`SQLAutoVectorQueryEngine`](https://docs.llamaindex.ai/en/stable/examples/query_engine/SQLAutoVectorQueryEngine.html#define-sqlautovectorqueryengine) 上只需要几行代码。为了让这个查询引擎能判断该向 ClickHouse 发 SQL 查询还是向量检索，我们需要在 (2) 处告诉它这些引擎各自提供什么信息。做法是从每个引擎构建一个 [`QueryEngineTool`](https://docs.llamaindex.ai/en/stable/examples/query_engine/RetrieverRouterQueryEngine.html#define-query-engine-and-tool-for-these-indices)，并附上一段描述其用途的说明。

```python
# (1) create engines as above
vector_auto_retriever = VectorIndexAutoRetriever(
    vector_index, vector_store_info=vector_store_info, similarity_top_k=10,
    prompt_template_str=CLICKHOUSE_VECTOR_STORE_QUERY_PROMPT_TMPL, llm=OpenAI(model="gpt-4"),
    # require context to be of a specific length
    vector_store_kwargs={"where": f"length >= 20"}
)

retriever_query_engine = RetrieverQueryEngine.from_args(vector_auto_retriever, llm=OpenAI(model="gpt-4"))

# (2) provide descriptions of each engine to assist SQLAutoVectorQueryEngine
sql_tool = QueryEngineTool.from_defaults(
   query_engine=nl_sql_engine,
   description=(
       "Useful for translating a natural language query into a SQL query over"
       f" a table: {stackoverflow_table}, containing the survey responses on"
       f" different types of technology users currently use and want to use"
   ),
)
vector_tool = QueryEngineTool.from_defaults(
   query_engine=retriever_query_engine,
   description=(
       f"Useful for answering semantic questions abouts users comments and posts"
   ),
)

# (3) engine to query both a SQL database as well as a vector database
sql_auto_vector_engine = SQLAutoVectorQueryEngine(
   sql_tool, vector_tool, llm=OpenAI(model="gpt-4")
)

response = sql_auto_vector_engine.query("What are people's opinions on the web technology that people at companies with less than 100 employees want to work with?")

print(str(response))
```

这样我们就能回答更丰富的问题，比如「人们对于 100 人以下公司的人想用的 Web 技术有什么看法？」——这需要两个数据源。

> 你会注意到我们在 (1) 处重新创建了 `VectorIndexAutoRetriever`，并带上了参数 `vector_store_kwargs={"where": f"length >= 20"}`。这给所有发往 ClickHouse 的向量查询加了一个额外的 where 过滤，把结果限制在至少 20 个词的评论上。测试表明这显著提升了结果质量。

运行这个 notebook 时，日志很有启发性。一开始可以看到用 LLM 判断所提问题的类型。这一步确认了我们需要查询问卷数据。这是通过 LlamaIndex 的[路由功能](https://docs.llamaindex.ai/en/stable/examples/retrievers/router_retriever.html)实现的，它能够用上面提供的描述调用 ChatGPT，在两个不同的检索引擎之间做选择：

```bash
INFO:llama_index.core.query_engine.sql_join_query_engine:> Querying SQL database: The first choice is about translating natural language queries into SQL queries over a survey table. This could be used to analyze the responses of people at companies with less than 100 employees about the web technology they want to work with.
```

接着，ChatGPT 被用来得到一条 SQL 查询。注意 `organization_size` 上的过滤条件，以及 LLM 如何把取值限制在正确的范围内（多亏我们用了 Enum）：

```sql
SELECT
    arrayJoin(web_framework_want_to_work) AS web_tech,
    COUNT(*) AS count
FROM surveys
WHERE organization_size IN (1, 2, 3, 4)
GROUP BY web_tech
ORDER BY count DESC
LIMIT 5
```

这条查询在 ClickHouse 上执行，识别出 React.js 是小型公司里最多用户想使用的 Web 技术：

```bash
Based on the survey results, the top five web technologies that people at companies with less than 100 employees want to work with are React.js (9765 votes), Vue.js (6821 votes), Express (4657 votes), Angular (4415 votes), and jQuery (3397 votes).
```

这条查询的结果随后被用来扩写原始问题，背后同样用到我们的 LLM，通过 [SQLAugmentQueryTransform](https://docs.llamaindex.ai/en/stable/api_reference/query/query_engines/sql_join_query_engine.html#llama_index.core.query_engine.sql_join_query_engine.SQLAugmentQueryTransform)：

```bash
What are the reasons people at companies with less than 100 employees want to work with React.js, Vue.js, Express, Angular, and jQuery?
```

上面的问题会用我们的 `sentence-transformers/all-MiniLM-L6-v2` 模型做 embedding。这个 embedding 会再次通过 `ClickHouseVectorStore` 查询 ClickHouse，找出相关的 Hacker News 评论，为回答我们的问题提供上下文。

```none
People at smaller companies may prefer to work with React.js, Vue.js, Express, Angular, and jQuery for a variety of reasons. These technologies are widely recognized and supported by large communities, which can be advantageous for troubleshooting and learning new methods. They can also streamline and structure the development process. Furthermore, familiarity with these technologies can be a career asset for developers, as they are frequently sought after in job listings. However, the choice of technology may also be influenced by the project's specific requirements and limitations.
```

## 用 Streamlit 做得更漂亮

虽然上面给出了应用的机制，但用户期望的东西比 notebook 更有视觉吸引力！说到快速构建应用，我们很喜欢 [Streamlit](https://streamlit.io/)。它让用户只用 Python 就能构建应用，几分钟内把数据脚本变成可分享的 Web 应用。

关于把 Streamlit 与 ClickHouse 一起使用的入门，Data Mark 的这个视频可以帮你起步：

[点击观看 YouTube 视频](https://www.youtube.com/embed/2Tra0DU1tfM?si=ijIPQyu7ISIiAPyq)

对我们的应用来说，我们其实只需要一个聊天界面，让用户能输入问题。由于上面的代码需要一个 [OpenAI 的 API key](https://platform.openai.com/account/api-keys)，用户也应该能通过界面提供它。另外，由于我们发现把 Hacker News 帖子过滤到一定长度以上能提升上下文质量，所以我们也希望把这个作为可选的过滤器让用户自己调。最后，对帖子分数和日期的额外过滤也是期望的，因为我们之后可能把数据集扩展到 2021 年以外的问卷。

幸运的是，Streamlit 已经有一个[非常出色的示例应用库](https://streamlit.io/gallery?category=llms)，甚至有一个专为 [LlamaIndex 做的示例，只用了 43 行代码！](https://blog.streamlit.io/build-a-chatbot-with-custom-data-sources-powered-by-llamaindex/)通过组合其他几个相关示例[[1][2]](https://llm-examples.streamlit.app/)、熟悉 [Streamlit 缓存](https://docs.streamlit.io/library/advanced-features/caching)背后的概念，再加上我们的 `SQLAutoVectorQueryEngine`，我们能用 50 行 Python 做出相当可用的东西！

```python
st.set_page_config(
   page_title="Get summaries of Hacker News posts enriched with Stackoverflow survey results, powered by LlamaIndex and ClickHouse",
   page_icon="🦙🚀", layout="centered", initial_sidebar_state="auto", menu_items=None)
st.title("💬HackBot powered by LlamaIndex 🦙 and ClickHouse 🚀")
st.info(
   "Check out the full [blog post](https://clickhouse.com/blog/building-a-hackernews-chat-bot-with-llama-index-with-clickhouse/) for this app",
   icon="📃")
st.caption("A Streamlit chatbot 💬 for Hacker News powered by LlamaIndex 🦙 and ClickHouse 🚀")

# Llama Index code here

# identify the value ranges for our score, length and date widgets
if "max_score" not in st.session_state.keys():
   client = clickhouse()
   st.session_state.max_score = int(
       client.query("SELECT max(post_score) FROM default.hackernews_llama").first_row[0])
   st.session_state.max_length = int(
       client.query("SELECT max(length) FROM default.hackernews_llama").first_row[0])
   st.session_state.min_date, st.session_state.max_date = client.query(
       "SELECT min(toDate(time)), max(toDate(time)) FROM default.hackernews_llama WHERE time != '1970-01-01 00:00:00'").first_row


# set the initial message on load. Store in the session.
if "messages" not in st.session_state:
   st.session_state.messages = [
       {"role": "assistant", "content": "Ask me a question about opinions on Hacker News and Stackoverflow!"}]


# build the sidebar with our filters
with st.sidebar:
   score = st.slider('Min Score', 0, st.session_state.max_score, value=0)
   min_length = st.slider('Min comment Length (tokens)', 0, st.session_state.max_length, value=20)
   min_date = st.date_input('Min comment date', value=st.session_state.min_date, min_value=st.session_state.min_date,
                            max_value=st.session_state.max_date)
   openai_api_key = st.text_input("Open API Key", key="chatbot_api_key", type="password")
   openai.api_key = openai_api_key
   "[Get an OpenAI API key](https://platform.openai.com/account/api-keys)"
   "[View the source code](https://github.com/ClickHouse/examples/blob/main/blog-examples/llama-index/hacknernews_app/hacker_insights.py)"


# grab the users OPENAI api key. Don’t allow questions if not entered.
if not openai_api_key:
   st.info("Please add your OpenAI API key to continue.")
   st.stop()
if prompt := st.chat_input(placeholder="Your question about Hacker News"):
   st.session_state.messages.append({"role": "user", "content": prompt})
# Display the prior chat messages
for message in st.session_state.messages:
   with st.chat_message(message["role"]):
       st.write(message["content"])

# If last message is not from assistant, generate a new response
if st.session_state.messages[-1]["role"] != "assistant":
   with st.chat_message("assistant"):
       with st.spinner("Thinking..."):
           # Query our engine for the answer and write to the page
           response = str(get_engine(min_length, score, min_date).query(prompt))
           st.write(response)
           st.session_state.messages.append({"role": "assistant", "content": response})
```

我们推荐 Streamlit 的[教程](https://docs.streamlit.io/get-started/tutorials)和[示例](https://streamlit.io/gallery?category=llms&ref=blog.streamlit.io)来帮助你理解这里的概念，尤其是[缓存](https://docs.streamlit.io/library/advanced-features/caching)部分。我们最终的应用可以在[这里](https://github.com/ClickHouse/examples/blob/main/blog-examples/llama-index/hacknernews_app/hackbot.py)找到。

![HackBot 演示](https://clickhouse.com/uploads/hackbot_v6_636ac1edf0.gif)

## 几点观察

上面的应用代表了一条相当简单的 RAG 流水线，代码量很少。尽管如此，这条流水线可能相当脆弱：中间有多个步骤可能失败，导致走错决策分支或者答不出结果。我们只采样了极小一部分可能的问题，并没有测试应用在多样化问题集合上的回答能力。

为一个概念验证或 demo 构建基于 LLM 的应用，与把稳健可靠的东西部署到生产，是完全不同的两件事。就我们有限的经验而言，这极其困难，尤其是对流水线做内省（introspection）格外棘手。对那些暗示并非如此的博客或内容，请保持警惕！要从一个本质上带有随机性的系统里获得可预测的行为，需要的远不止几百行 Python 和几个小时的工作。

为了克服这一点，我们认为任何能为 RAG 流水线提供可观测性的东西都有巨大价值，它能让人诊断问题、轻松评估测试集。因此我们看到 [LlamaIndex](https://www.llamaindex.ai/enterprise) 和 [LangChain](https://www.langchain.com/langsmith) 最近的产品进展时备受鼓舞，也很期待试用这些产品。

关于我们上面这个应用，欢迎自由实验和改进。有一些明显的改进点。例如，应用没有对已回答问题的记忆，不会把这些当作后续问题的上下文。这在 LlamaIndex 里通过[记忆（memory）](https://docs.llamaindex.ai/en/stable/api_reference/memory.html)的概念很容易加上。此外，把其他年份的问卷结果也加进来看起来是顺理成章的扩展，这样就能问出「人们对 2019 年 vs 2023 年最想用的数据库的看法发生了什么变化？」这类问题。

## 结语

我们对支持向量检索的持续投入由几条并行的路线组成：

* 进一步提升线性扫描的性能，例如改进[距离函数的向量化](https://github.com/ClickHouse/ClickHouse/pull/60202)
* 把对 HNSW 等近似方法的支持从实验性推向生产可用
* 投资于使用向量检索的更广泛生态

在这篇博客里，我们探索的是属于最后一类的改进——ClickHouse 与 LlamaIndex 的集成，并构建了一个示例应用，基于 Hacker News 帖子和 Stack Overflow 问卷结果来回答人们对各种技术看法的问题。

最后，如果你好奇大家对 ClickHouse 是怎么评价的（需要说明的是，我们的帖子只到 2021 年）……

![clickhouse_hackbot.png](https://clickhouse.com/uploads/clickhouse_hackbot_e6360bb8f4.png)

## 总结

- **RAG 的难点在路由，不在检索。** 三种问题形态（只查表、只翻帖子、两者串联）决定了流水线必须有多个决策点，`SQLAutoVectorQueryEngine` 的价值就是把「先查哪个、要不要互相增强」这套判断从手写 glue 变成一次 `QueryEngineTool` 描述加一次 LLM 调用。
- **schema 要为 LLM 而设计。** 用 `Enum8` 而不是裸字符串、用 `infrastructure_tools_have_worked_with` 这种自描述列名、把所有列冗余进 `metadata` 字符串，都是为了少给模型补上下文，也顺带让「100 人以下公司」这类条件能正确映射成 `organization_size IN (1,2,3,4)`。
- **自定义 prompt 不是调优，是正确性前提。** `Array(String)` 列必须用 `arrayJoin` 展开才能聚合，默认模板生成不出可执行 SQL，所以模板里必须带一个可模仿的示例。
- **向量检索 + metadata 过滤是 ClickHouse 的差异化能力**：`cosineDistance` 找语义相近，`where` 再按 `post_score` / `time` / `length` 收窄范围，文中实测加 `length >= 20` 这个质量过滤能显著提升结果。
- **demo 与生产之间隔着可观测性和评测集**。作者坦率地说明这套流程「相当脆弱」，只采样了极少数问题，因此专门强调 RAG 流水线的 tracing 与测试集评估才是真正的工程投入点。
- 适用边界：本文数据只到 2021 年，向量是 384 维的 MiniLM；如果换成更高维模型或需要 HNSW 近似索引，性能特征会变，需要重新评估线性扫描与索引的取舍。
