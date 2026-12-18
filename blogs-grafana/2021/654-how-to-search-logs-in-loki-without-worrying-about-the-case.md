# 在 Loki 里搜索日志，不必再担心大小写

> 原文标题：How to search logs in Loki without worrying about the case
> 原文链接：https://grafana.com/blog/how-to-search-logs-in-loki-without-worrying-about-the-case/
> 发布日期：2021-05-06

---

## 核心要点

- LogQL 的行过滤器（line filter）默认区分大小写，这是「搜不到错误日志」最常见的原因。
- 多个过滤器之间是 `and` 关系，所以 `|= "error" |= "Error"` 并不能覆盖两种写法，而是要求同一行同时出现两者。
- 正确做法是用 regex 行过滤器 `|~` 搭配 RE2 的 `(?i)` 标志：`{app="loki"} |~ "(?i)error"`。
- 这条查询能匹配 error、Error、ErRor 以及任意大小写组合。
- 性能上不亏：Loki 会把这类正则简化掉，最终执行的是不区分大小写的字符串搜索，而不是正则引擎。

## 导读

这篇回答的是一个很具体、很多人踩过的坑：日志明明就在 Loki 里，搜 `error` 却搜不出来，因为真实日志里写的是 `Error`。结论是别去拼多个 `|=`，那在 LogQL 里是取交集而不是取并集；应该用 `|~ "(?i)error"` 让 RE2 的大小写不敏感标志来处理。读完你会知道为什么拼接过滤器不成立、`(?i)` 具体怎么写，以及为什么这么写不会带来性能惩罚。

---

不管是在故障期间定位根因，还是在开发阶段排查代码到底在做什么，总会有那么一刻，你需要在成堆的日志里捞那根针。

[Loki](https://grafana.com/oss/loki/) 的主要使用场景就是在你的系统里搜日志。最好的做法是使用 [LogQL 的 line filter](https://grafana.com/docs/loki/latest/logql/#line-filter-expression)。但问题是，其中大多数操作符是区分大小写的。

这意味着，如果你不确定要搜的错误里有没有大写字母、大写字母又出现在什么位置，搜日志就变得很棘手。更麻烦的是，过滤器之间是按 `and` 关系组合生效的，所以你不能靠叠加多个过滤器来覆盖不同的大小写（比如 `{app="loki"} |= "error" |= "Error"`），因为它们必须同时匹配才行。

下图对比了这两种写法：

![左边是直觉上会想到的拼接方式——两个 `|=` 之间取交集，只能命中同时含有 error 与 Error 的行；右边用单个正则加 `(?i)` 标志，一次扫描覆盖所有大小写组合。](/images/posts/grafana/654-how-to-search-logs-in-loki-without-worrying-about-the-case/01-filter-compare.svg)

一个更靠谱的解法是使用 regex 行过滤器，比如 `!~` 和 `|~`，它们支持 [RE2 正则语法](https://github.com/google/re2/wiki/Syntax)。RE2 确实支持大小写不敏感标志 `(?i)`，可以让你在搜索一个词或表达式时完全不用操心大小写。

例如：

```
{app="loki"} |~ "(?i)error"
```

会匹配任何包含以下内容的日志：error、Error、ErRor，或者你同事发挥创意拼出来的任何组合。

> 💡 **译注**：为什么拼接 `|=` 行不通？LogQL 把同一条查询里的多个过滤器当作链式过滤，语义上是「这一行必须依次通过每一个过滤器」，也就是逻辑与。想要「或」的关系，要么写成一个正则（`|~ "error|Error"`），要么用多行查询再合并结果。而 `(?i)` 是 RE2 的前缀标志，作用于整个表达式而不是某个字符，所以它天然覆盖了「任意位置出现任意大小写」这种情况——这一条顶得上 2^N 个拼接分支。

最后一点也很重要：不用担心性能。Loki 会把这类正则表达式做优化、简化掉。事实上，它根本不会真的执行一次正则搜索，而只是执行一次不区分大小写的搜索。想看我们具体是怎么做的，可以读我之前那篇[博客](https://grafana.com/blog/2020/06/08/how-a-regex-simplification-in-loki-increased-performance-by-up-to-300x/)。

> 💡 **译注**：这一点反直觉但很关键——「用正则」在很多搜索引擎里意味着慢，因为正则无法走索引、只能逐字节尝试匹配。Loki 的做法是在查询规划阶段识别出 `(?i)error` 这种「带大小写标志的纯字面量」，把它降解成一个大小写不敏感的 substring 匹配，于是又能用上 skiplist 之类的索引结构。换句话说，你写的是正则，跑的是字符串查找；前提是表达式足够简单，一旦你加上 `.*`、字符类、分支，降解就会失败，那时才真的走正则引擎。

简而言之，LogQL 的行过滤器是 Loki 里搜日志最快的方式。如果你需要执行不区分大小写的搜索，可以利用 RE2 的大小写不敏感标志 `(?i)`，而不会付出性能代价。

上手 Loki 最好的方式是什么？[免费注册 Grafana Cloud](https://grafana.com/signup/cloud/connect-account)。Grafana Cloud 是开始观测 metrics、logs、traces 和 dashboards 最简单的方式，而且我们[有免费和付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/)适配各种使用场景。

---

## 总结

- **默认区分大小写，这不是 bug**：`|=`、`!=`、`|~`、`!~` 的行为都由 RE2 决定，而 RE2 默认大小写敏感。搜不到 `Error` 是因为你写的是 `error`。
- **`|=` 叠加是交集，不是并集**：`|= "error" |= "Error"` 要求同一行同时含两种写法，实际结果几乎总是空。
- **`(?i)` 是覆盖大小写的标准解**：写成 `|~ "(?i)error"`，一次扫描命中所有组合，比枚举拼写省事得多。
- **性能不是问题，但表达式要保持简单**：Loki 会把这种正则简化成大小写不敏感的字面量搜索；一旦引入复杂结构（`.*`、字符类、多分支），简化失败就会退化成真正的正则匹配。
- **优先级建议**：能用 `|=` 字面量就用 `|=`，需要忽略大小写时用 `|~ "(?i)..."`，把 regex 留给确实需要模式匹配的场景。
