# ClickHouse Cloud 推出 GenAI 驱动的查询建议

> 原文标题：Announcing GenAI powered query suggestions in ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/announcing-genai-powered-query-suggestions-clickhouse-cloud
> 发布日期：2023-10-25

---

## 核心要点

- ClickHouse Cloud 查询控制台的 GenAI 查询建议正式 GA：用户写自然语言问题，控制台结合**当前可用表的 schema** 自动转成 SQL。
- 关键在于「带上下文」：直接问 ChatGPT 常写出不准确的 SQL，把表结构与列定义一起送进 ChatGPT API 才能显著提升准确率。
- 除生成查询外，还能在查询报错时点 **Fix query**，LLM 依据 ClickHouse 返回的错误信息做诊断，并用 diff 形式给出修改建议，一键 Apply。
- 面向所有 SQL 水平的用户：非技术用户降低门槛，熟练用户加快复杂问题或记不清的语法。
- 功能对所有 ClickHouse Cloud 用户开放；新用户有 30 天试用与 $300 额度。

## 导读

「用自然语言写 SQL」这件事本身不新鲜，难的是让模型知道你的表长什么样。ClickHouse Cloud 的做法是把当前数据库的表和 schema 作为上下文注入 ChatGPT API，让生成结果落在真实的表结构上，而不是凭空猜列名。这篇发布说明展示了两个使用场景：从一句英文描述生成按年聚合的查询，以及一键修复一个同时用错函数、写错列名的查询。读完你能判断这个功能在什么环节真正省时间，以及它为什么不能完全替代人工核对。

---

（原文此处嵌有一段 YouTube 演示视频：[GenAI powered query suggestions](https://www.youtube.com/watch?v=uc7tJki3CEo)）

我们很高兴宣布 ClickHouse Cloud 查询控制台中 GenAI 驱动的查询建议正式可用。ClickHouse Cloud 用户现在可以把查询写成自然语言问题，交给查询控制台基于可用表的上下文转成 SQL 查询。

生成式 AI 与大语言模型（LLM）近来是热门话题。我们中不少人已经用 ChatGPT 这类服务让日常工作更高效。这些技术的出现同样深刻影响了数据分析师、工程师和数据库管理员的工作。LLM 能写 SQL 这件事早已为人所知，但除非提供上下文，ChatGPT 这类服务往往不够精确、容易生成不正确的查询。通过把 ChatGPT API 直接集成进 Cloud 的 SQL 控制台，我们能把表和它们各自的 schema 作为上下文一并送给查询，从而提升回答的准确性与实用性。

所有 SQL 水平的用户都能从这个功能中受益。它既降低了非技术用户对 ClickHouse 写查询的门槛，也让熟练的 SQL 专家提升效率——用查询助手为复杂问题打个底稿，或者只是想不起某段语法时问一下 :)

举个例子，考虑我们常用的 [UK house price paid 数据集](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)中的下面这张表：

```sql
CREATE TABLE default.uk_price_paid (
  `price` UInt32,
  `date` Date,
  `postcode1` LowCardinality(String),
  `postcode2` LowCardinality(String),
  `type` Enum8('other' = 0, 'terraced' = 1, 'semi-detached' = 2, 'detached' = 3, 'flat' = 4),
  `is_new` UInt8,
  `duration` Enum8('unknown' = 0, 'freehold' = 1, 'leasehold' = 2),
  `addr1` String,
  `addr2` String,
  `street` LowCardinality(String),
  `locality` LowCardinality(String),
  `town` LowCardinality(String),
  `district` LowCardinality(String),
  `county` LowCardinality(String)
) ENGINE = MergeTree()
ORDER BY (postcode1, postcode2, addr1, addr2)
```

假设我们想按年份分析这张表的交易笔数与金额，只要输入这样的提示词：

> Show me the total price and total number of all uk_price_paid transactions by year

可以看到，LLM 返回了一条有效的查询：

![gpt-generated-query.png](https://clickhouse.com/uploads/gpt_generated_query_b7a0b7f501.png)

查询建议不一定总是完美，但它们仍能为用户提供一个可迭代的起点。除了从一句描述生成查询，这个服务还提供快速修正查询的途径——根据 ClickHouse 返回的错误上下文修复语法。

看下面这个例子：

```sql
SELECT
    startOfYear(date) as year,
    countIf(price < 1000000) as small_transactions,
    countIf(price >= 1000000) as large_transactions
FROM uk_price_paid
WHERE
    twon = 'LONDON'
GROUP BY
    year
ORDER BY
    year ASC
```

这条查询有两个不同的问题：`startOfYear` 不是 ClickHouse 的有效函数，`twon` 是拼写错误（应为 `town`）。运行它就会抛错：

![query_error.png](https://clickhouse.com/uploads/query_error_76fa58481d.png)

顺着错误信息，我们可以点「Fix query」按钮，请 LLM 帮忙调试这条查询：

![query_error_fix_gpt.png](https://clickhouse.com/uploads/query_error_fix_gpt_12111708b1.png)

从 diff 中可以看到，LLM 正确识别并修复了这条查询里的两个问题。点「Apply」提交修改，再重新运行查询即可：

![fixed_query.png](https://clickhouse.com/uploads/fixed_query_c6d630a3e4.png)

> 💡 **译注**：这类功能效果的差异几乎全在上下文里。LLM 本身知道 SQL 语法，但不知道你的库里有没有 `uk_price_paid` 这张表、`town` 是 `LowCardinality(String)` 还是 `Enum8`、排序键是什么。ClickHouse 把 schema 一起塞进 prompt，等于把「猜」变成了「读」；反过来，表数量极多时把全部 schema 塞进去也会撞上 token 上限，所以生成质量与库的规模强相关——在表多的库上，先在控制台里选中目标表再问效果会更好。

现在就去 ClickHouse Cloud 试用新的 GenAI 查询建议。[立即开始](https://clickhouse.cloud/signUp?loc=blog-cta-footer&utm_source=twitter&utm_medium=social&utm_campaign=meetup&ajs_aid=d24c2cdc-82e6-4a23-9b40-e11da125c86d)，可获得 $300 额度。30 天试用结束后，可以继续使用按量付费方案，或[联系我们](https://clickhouse.com/company/contact?loc=blog-cta-footer)了解按量折扣。详情见[定价页](https://clickhouse.com/pricing?loc=blog-cta-header)。

## 总结

- 功能的实质是「schema 注入」：把表和列定义作为上下文传给 ChatGPT API，解决 LLM 凭空猜表名列名导致 SQL 不可执行的问题。
- 两个入口：从自然语言生成查询，以及在查询报错后点 Fix query 依据错误信息给出修复 diff。
- 生成的查询仍是草稿而非结论——官方自己也说「可能不总是完美」，定位是给用户一个可迭代的起点。
- 对熟练用户的真实价值在「记不清的语法」和「复杂问题的底稿」，而不是替代对结果正确性的判断。
- 原文开头嵌了一段 [YouTube 演示视频](https://www.youtube.com/watch?v=uc7tJki3CEo)，本文以截图形式保留了三个关键界面：生成查询、报错、修复 diff。
