# Grafana Tempo 2.2 发布：TraceQL 结构运算符来了！

> 原文标题：Grafana Tempo 2.2 release: TraceQL structural operators are here!
> 原文链接：https://grafana.com/blog/grafana-tempo-2-2-release-traceql-structural-operators-are-here/
> 发布日期：2023-08-03

---


## 核心要点

- 如果你想要更深入的内容，别犹豫，直接跳进 changelog 或我们的 Grafana Tempo 2.2 发布说明
- 还有，我们新增了 ipv6 支持、一个用于配置 limits 的新 API、metrics generator 中的 span 过滤，以及更多！
- 来为 Grafana Tempo 2.2 兴奋一下吧！
- 结构运算符是 Tempo 2.2 的亮点功能
- 1. traceDuration trace 的总时长，即最大 span 结束时间减去最小 span 开始时间

## 导读

来为 [Grafana Tempo 2.2](https://github.com/grafana/tempo/releases/tag/v2.2.0) 兴奋一下吧！这次发布不仅准时，而且塞满了 TraceQL 特性与性能改进。老实说，在总结 changelog 时，我对过去三个月我们完成的工作量有点吃惊。（全文分 3 个小节展开。）

---

这次的头条功能毫无疑问是结构运算符（structural operators）。自从写下 [TraceQL](https://grafana.com/blog/2023/02/07/get-to-know-traceql-a-powerful-new-query-language-for-distributed-tracing/?pg=grafana-tempo-2-2-release-traceql-structural-operators-are-here&plcmt=in-text)——Tempo 用于分布式追踪的查询语言——的最初几个版本以来，我对这个功能的期待超过其他任何功能。结构运算符让用户可以非常清晰、简洁地搜索 trace 中的复杂结构条件。这是一项强大的能力，也是开源分布式追踪世界里独一份的提供。合并这些运算符之后的**三天内**，我们就已经用它调试生产问题了；一周之后，我已经无法想象没有它的分布式追踪是什么样子。详情见下文！

同时，继续往下读，你可以快速了解 Tempo 的最新更新。如果你想要更深入的内容，别犹豫，直接跳进 [changelog](https://github.com/grafana/tempo/releases) 或我们的 [Grafana Tempo 2.2 发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-2/?pg=blog&plcmt=body-txt)。

## 新的 TraceQL 特性与更新

这次发布我们给 TraceQL 加了不少好东西。老实说，我们本来打算更聚焦性能，但我们在 Parquet 之上打的地基实在太稳了，特性就源源不断地涌出来。

### 结构运算符

结构运算符是 Tempo 2.2 的亮点功能。这些简单的运算符能以非常简单的方式，对 trace 的**结构**提出强大的问题。本次发布新增了后代（`>>`）、子（`>`）与兄弟（`~`）运算符。下面是一些示例。

找出某个有问题的 endpoint 之下任何报错或高延迟的 span：

`{ span.http.route = "/api/failing" } >> { status = error }`

`{ span.http.route = "/api/slow" } >> { duration > 1s }`

判断是否存在调用穿过了某一组特定服务：

`{ resource.service.name = "foo" } >> { resource.service.name = "bar" } >> { resource.service.name = "baz" }`

判断服务 foo 是否调用过任何别的服务：

`{ resource.service.name = "foo" } > { resource.service.name != "foo" }`

判断数据库访问与缓存访问是否曾作为兄弟节点出现：

`{ span.db.system = "postgres" } ~ { span.db.system = "redis" }`

这三个运算符匹配的是 trace 树上的不同关系：

```
  一个 trace 的 span 树
  ───────────────────────────────────────────────────────────────

  root  resource.service.name = shop
   │
   ├── GET /api/failing                 ← 直接子：root > "GET /api/failing"
   │    │
   │    ├── db.query   status = error   ← 后代：root >> status=error
   │    └── cache.get                   ← 与 db.query 是兄弟：~ 命中
   │
   └── GET /api/ok
        └── db.query   status = ok

  ───────────────────────────────────────────────────────────────
  A >> B   在 A 的整棵子树里任意深度找 B      「B 埋在 A 下面」
  A >  B   只在 A 的直接子层找 B               「B 紧贴 A 下一层」
  A ~  B   A 与 B 有共同的父节点               「同一层并列」

  查询示例 { resource.service.name = "shop" } >> { status = error }
  → 命中 GET /api/failing 下的 db.query
```

用一棵具体的树来对照，就能看出 `>>` 与 `>` 的边界：`root > "GET /api/failing"` 命中，而 `root > db.query` 不命中——中间隔了一层。

> 💡 **译注**：结构运算符的意义在于，它把「筛选 span」升级成了「筛选 span 之间的**树形关系**」。在它们出现之前，你只能用属性条件过滤出若干 span，然后靠肉眼在看图界面里比对父子层级；而 `>>`/`>`/`~` 直接把层级关系变成了查询谓词。
>
> | 运算符 | 语义 | 记号上的直觉 |
> |--------|------|-------------|
> | `>>` 后代 | A 的任意深度子树中出现 B | 「B 埋在 A 下面，隔几层都算」 |
> | `>` 子 | B 是 A 的**直接**子 span | 「B 紧贴 A 下一层」 |
> | `~` 兄弟 | A 与 B 共享同一个父 span | 「同一层并列」 |
>
> 差别可以用一棵极小的心智模型来说明：
>
> ```
>   root
>    ├── login            ← 直接子（root > login 命中）
>    │    └── db.query    ← 后代（root >> db.query 命中）
>    │    └── cache.get   ← 与 db.query 是兄弟（~ 命中）
>    └── checkout
> ```
>
> 注意 `>>` 与 `>` 的**性能差异方向**：`>` 只需比较相邻的父 span ID，`>>` 则需要沿祖先链回溯，判断成本更高。所以在「直接子关系就足够」时优先用 `>`，这是比 `>>` 更严格也更便宜的表达。文末提到 Parquet schema 改版会给运维更多列控制权、让查询拉更少数据，说的也是同一件事：TraceQL 的能力上限由**存储层的列裁剪能力**决定，语言特性再花哨，落到磁盘上都是「读多少字节」的账。

### 取反正则表达式

社区成员 [kousikmitra](https://github.com/kousikmitra) 抽时间贡献了取反正则运算符。它让你能快速简便地搜索**不**匹配某个正则的字段。下面这条查询能找出所有 SQL 语句不是 `SELECT` 的 span：

`{ span.db.statement !~ "SELECT.*" }`

### 新的 trace 级 intrinsics

TraceQL 查询语言新增了三个 trace 级 intrinsics。

1. `traceDuration` trace 的总时长，即最大 span 结束时间减去最小 span 开始时间。
2. `rootName` trace 中根 span 的 `name`。
3. `rootServiceName` trace 中根 span 的 `resource.service.name`。

这些 intrinsics 的搜索效率显著高于类似选项，因为它们只存在于 trace 级别。`rootName` 与 `rootServiceName` 还开启了 TraceQL 此前无法回答的新问题。

例如，让我们找出任何源自特定服务的 trace 中的错误：

`{ rootServiceName = "foo" && status = error }`

尽可能使用这些 intrinsics 来提升查询速度！

### select()

Select 是一个新的 pipeline 运算符，让你以极低开销把 span 中的字段「呈现」出来。Select 只在所有其他搜索条件都满足之后才执行，因此对性能几乎没有影响。

`{ status = error && span.db.name = "postgres" } | select(span.db.statement)`

### by()

by 运算符允许你把一个 spanset 「按」某个字段切分，供下游 pipeline 使用。如果你想查找诸如「单个进程里错误太多」的 trace，它相当有用：

`{ status = error } | by(resource.service.name) | count() > 2`

提醒一下：Grafana 目前还不能正确渲染 `by()` 返回的全部结果，但这很快就会到来！

## 等等，还有更多！

神奇的是，列完所有这些 TraceQL 特性之后，我们仍然还有值得一说的不错更新。而事实确实如此！

为节省篇幅，我就简要[提一下](https://github.com/grafana/tempo/pull/2677)[本次发布中的](https://github.com/grafana/tempo/pull/2484)[全部](https://github.com/grafana/tempo/pull/2676)[性能](https://github.com/grafana/tempo/pull/2165)[改进](https://github.com/grafana/tempo/pull/2530)。好了，就这样。

那这个[实验性 metrics endpoint](https://grafana.com/docs/grafana-cloud/data-configuration/traces/metrics-summary-api/?pg=grafana-tempo-2-2-release-traceql-structural-operators-are-here&plcmt=in-text)如何——它让你从追踪数据里动态生成指标？

或者 TraceQL 的结果流式返回（results streaming）？

还有，我们新增了 [ipv6 支持](https://github.com/grafana/tempo/pull/1555)、一个用于[配置 limits](https://github.com/grafana/tempo/pull/2543) 的新 API、[metrics generator 中的 span 过滤](https://github.com/grafana/tempo/pull/2274)，以及更多！去翻 [发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-2/?pg=blog&plcmt=body-txt)看全部细节吧。

## Grafana Tempo 接下来做什么？

Tempo 目前是全速运转。未来是光明的，而且必然包含更多 TraceQL 特性。最重要的是，我们想支持一些目前还无法查询的字段，比如 events、links、kvmaps 与 lists。

接下来，我们得想清楚指标这块该怎么做。如上所述，Tempo 2.2 有一个[实验性的动态指标 API](https://grafana.com/docs/grafana-cloud/data-configuration/traces/metrics-summary-api/?pg=grafana-tempo-2-2-release-traceql-structural-operators-are-here&plcmt=in-text)。我们想先从 trace 里感受一下动态指标的味道，而暂不承诺一个固定 API。在接下来几个月里，我们打算退一步，真正把「我们到底想从 trace 的动态指标里得到什么」想透。如果你有兴趣参与讨论，欢迎加入 [Tempo 社区会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)！

最后，性能永远是第一优先。我们即将对 Parquet schema 做一次改版，让运维者对列有更多控制权，从而让查询拉取的数据量显著减少。请期待 Tempo 2.3 的好消息！

如果你有兴趣了解更多 Grafana Tempo 新闻或搜索进展，请在 [Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=grafana-tempo-2-2-release-traceql-structural-operators-are-here&plcmt=in-text) 的 #tempo 频道找我们，在[我们的社区论坛](https://community.grafana.com/c/grafana-tempo/40?pg=grafana-tempo-2-2-release-traceql-structural-operators-are-here&plcmt=in-text)提问，在 [Twitter](https://twitter.com/actually_chores) 上找我们，或者参加我们[每月的 Tempo 社区会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。到时候见！

如果你想更靠近「魔法发生的地方」，何不看看 Grafana Labs 的[开放职位](https://grafana.com/about/careers/?pg=grafana-tempo-2-2-release-traceql-structural-operators-are-here&plcmt=in-text)？

*上手* *[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text)* *最简单的方式是用* *[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)**, 我们的永久免费层级现在包含 50GB 追踪、50GB 日志与 10K 序列指标。你可以* *[免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)**！*

---

## 总结

**关键结论**

- 如果你想要更深入的内容，别犹豫，直接跳进 changelog 或我们的 Grafana Tempo 2.2 发布说明
- 还有，我们新增了 ipv6 支持、一个用于配置 limits 的新 API、metrics generator 中的 span 过滤，以及更多！
- 来为 Grafana Tempo 2.2 兴奋一下吧！

**行文脉络**

- 新的 TraceQL 特性与更新
- 等等，还有更多！
- Grafana Tempo 接下来做什么？

*（本段由正文结构与核心要点自动整理。）*
