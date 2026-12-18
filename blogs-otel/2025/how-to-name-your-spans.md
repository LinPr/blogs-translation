# 如何为你的 Span 命名

> 原文标题：How to Name Your Spans
> 原文链接：https://opentelemetry.io/blog/2025/how-to-name-your-spans/
> 发布日期：2025

---

## 核心要点

- 核心建议是为自定义业务 spans 使用 {verb} {object} 模式，如"process payment"、"send invoice"、"render ad"
- 这种模式保持低基数（cardinality），避免将高基数细节（如用户 ID、发票号）放入名称中
- 良好命名使 traces 从简单操作日志转变为强大的调试和分析工具

## 导读

良好插桩中最基本却常被忽视的方面之一是命名。这篇文章是 OpenTelemetry 命名艺术与科学系列的第一篇。我们将从 span——分布式追踪的构建块——开始，并在一开始就给你最重要的要点：如何命名描述你独特业务逻辑的 span。（全文分 5 个小节展开。）

---

## 命名你的业务 span

虽然 OpenTelemetry 的自动插桩在覆盖标准操作（如传入 HTTP 请求或数据库调用）方面非常出色，但最有价值的洞察通常来自你添加到自身业务逻辑中的自定义 span。这些是你的应用领域独有的操作。

对于这些自定义 span，我们推荐借鉴基本语法的模式。简单、清晰的句子通常遵循主语 -> 谓语 -> 宾语结构。"主语"（执行工作的服务）已经是追踪上下文的一部分。我们可以用这个结构的其余部分来构成 span 名：

## {verb} {object}

这个模式具有描述性、易于理解，并有助于保持低[基数](https://opentelemetry.io/docs/concepts/glossary/#cardinality)——一个我们稍后会涉及的关键概念。

- **{verb}**：描述所执行工作的动词（例如：process、send、calculate、render）。
- **{object}**：描述被操作对象的名词（例如：payment、invoice、shopping_cart、ad）。

让我们看一些例子：

| 糟糕的名称                         | 好的 Span 名          | 为什么更好                                                                  |
| :--------------------------------- | :--------------------- | :-------------------------------------------------------------------------- |
| process_payment_for_user_jane_doe  | process payment        | 动词和宾语清晰。用户 ID 应放在属性中。                                       |
| send*invoice*#98765                | send invoice           | 可聚合。你可以轻松找到发送所有发票的 P95 延迟。                                |
| render_ad_for_campaign_summer_sale | render ad              | 特定活动是细节，不是核心操作。放在属性中。                                     |
| calculate_shipping_for_zip_90210   | calculate shipping     | 操作一致。邮编是参数，不是名称的一部分。                                       |
| validation_failed                  | validate user_input    | 关注操作，不是结果。结果属于 span 的状态。                                     |

通过遵循 `{verb} {object}` 格式，你为业务操作创建了清晰、一致的词汇表。这使你的追踪变得极其强大。产品经理可以问"处理支付需要多长时间？"，工程师可以立即过滤这些 span 并得到答案。

## 为什么这个模式有效

那么为什么 `process payment` 是好的，而 `process*invoice*#98765` 是坏的？原因是**基数**。

基数指一个数据项可能拥有的唯一值数量。span 名应具有**低基数**。如果你在 span 名中包含用户 ID 或发票号等唯一标识符，你将为每个操作创建唯一名称。这会淹没你的可观测性后端，使分组和分析相似操作变得不可能，并可能显著增加成本。

> 💡 **译注**：高基数之所以致命，是因为后端几乎都按「名称 + 标签组合」建索引并各自生成一条时间序列：把发票号塞进 span 名，等于每个请求都新开一条序列，写入、索引与存储成本随请求数线性上涨。更麻烦的是聚合——P95 延迟只有在同一名称下有足够多样本时才有统计意义，名称一旦唯一化，你只剩一堆各含 1 个数据点的「序列」，图表和告警都失去基础。

`{verb} {object}` 模式天然产生低基数名称。唯一的、高基数细节（`invoice_#98765`、`user_jane_doe`）属于**span 属性**，我们将在未来的博客文章中介绍。

## 从语义约定中学习

这种 `{verb} {object}` 方法并非随意为之。它是反映官方 **OpenTelemetry 语义约定** 原理的最佳实践。语义约定为常见操作提供了标准化的名称集合，确保 HTTP 请求的 span 无论使用何种语言或框架，命名都一致。

仔细观察，你会发现在整个约定中都有描述对资源执行操作的相同模式。通过在自定义 span 中遵循它，你正在与整个 OpenTelemetry 生态系统的既定理念保持一致。

让我们看几个语义约定的示例。

### HTTP span

对于服务端 HTTP span，约定为 `{method} {route}`。

- **示例**：`GET /api/users/:ID`
- **分析**：这是动词（`GET`）作用于宾语（`/api/users/:id`）。使用路由模板而非实际路径（`/api/users/123`）是保持低基数的完美示例。

### 数据库 span

数据库 span 通常命名为 `{db.operation} {db.name}.{db.sql.table}`。

- **示例**：`INSERT my_database.users`
- **分析**：这是动词（`INSERT`）作用于宾语（`my_database.users`）。被插入的具体值是高基数的，理应排除在名称之外。

### RPC span

对于远程过程调用，约定为 `{rpc.service}/{rpc.method}`。

- **示例**：`com.example.UserService/GetUser`
- **分析**：虽然格式不同，但原理相同。它描述了服务（`com.example.UserService`，即宾语或资源）中的方法（`GetUser`，即动词）。

关键要点是，通过使用 `{verb} {object}`，你在使用与其余插桩相同的语言。

## 培养健康的系统

命名 span 不是一项琐碎的任务。它是构建健壮有效可观测性策略的基础实践。通过为业务特定 span 采用清晰、一致的模式如 `{verb} {object}`，你可以将遥测数据从混乱的纠缠变成精心照料的花园。

一个命名良好的 span 是给你和你的团队未来自己的礼物。它在压力巨大的故障期间提供清晰，支持强大的性能分析，最终帮助你构建更好、更可靠的软件。

在本系列的下一篇文章中，我们将深入下一层细节：**span 属性**。我们将探讨如何为 span 添加深度调试所需的丰富、高基数上下文，同时不损害 span 名的可聚合性。

---

## 总结

**关键结论**

- 核心建议是为自定义业务 spans 使用 {verb} {object} 模式，如"process payment"、"send invoice"、"render ad"
- 这种模式保持低基数（cardinality），避免将高基数细节（如用户 ID、发票号）放入名称中
- 良好命名使 traces 从简单操作日志转变为强大的调试和分析工具

**行文脉络**

- 命名你的业务 span
- {verb} {object}
- 为什么这个模式有效
- 从语义约定中学习
- 培养健康的系统

*（本段由正文结构与核心要点自动整理。）*
