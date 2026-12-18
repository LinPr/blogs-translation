# Loki 里一次正则简化，把性能提升了最多 300 倍

> 原文标题：How a regex simplification in Loki increased performance by up to 300x
> 原文链接：https://grafana.com/blog/how-a-regex-simplification-in-loki-increased-performance-by-up-to-300x/
> 发布日期：2020-06-09

---

## 核心要点

- 根因不是 Loki 写得差，而是 Go 的 `regexp` 包为了保证线性时间、防住 ReDoS 攻击，天生就要为每一行日志付固定成本。
- 解法是借用 `regexp/syntax` 子包拿到正则的 AST，把「只做过滤、不取值」的表达式改写成若干次 `bytes.Contains`，绕开正则引擎。
- 典型收益来自选择分支（alternation）：`{foo="bar"} |~ "(DEBUG|WARNING)"` 变成两次字节子串查找，不再逐行跑正则。
- 实测 `{namespace="loki-dev"} |~ "foo|bar"` 的 24 小时范围查询从 11.5s 降到 1.5s；不同场景的 benchmark 提升区间是 5x 到 300x 以上。
- 优化随 Loki v1.4.0 发布，只改动了行过滤这一条路径；因为没替换 `regexp` 包，Go 原有的 ReDoS 防护依旧生效。

## 导读

这篇回答的是一个很具体的问题：Loki 的日志过滤为什么慢，以及能不能不牺牲安全性把它变快。作者的判断是，慢的根源在 Go `regexp` 的「宁可慢、不可被 ReDoS 打挂」这个设计取舍上，而这个取舍在日志过滤场景其实用不上——因为 Loki 只需要判断「这一行里有没有」，根本不需要捕获匹配内容。于是他们把正则表达式解析成语法树，能改写就改写成几次字节子串查找，改不了才退回原正则。读完你会明白一个通用的性能优化套路：先确认自己到底需要正则的哪部分能力，再把不需要的能力从热路径上摘掉；也会知道这个优化在什么条件下才有效。

---

去年我们把 [Loki](https://grafana.com/oss/loki/?pg=how-a-regex-simplification-in-loki-increased-performance-by-up-to-300x&plcmt=in-text) 升为 GA 版本时，已经有 137 位以上的贡献者提交了 1000 多次贡献。在它被证明足够稳定——我们自己的 ops 集群每月用它存储 40TB、5000 亿行日志——之后，我们也把托管版 Loki 加进了 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-a-regex-simplification-in-loki-increased-performance-by-up-to-300x&plcmt=in-text) 的产品线。

不过有一个问题反复冒出来，尤其是在用 Go 写应用的开发者中间：[regex 包很慢](https://github.com/golang/go/issues/26623)。

我们的目标一直是让 [Loki](https://grafana.com/categories/loki/?pg=how-a-regex-simplification-in-loki-increased-performance-by-up-to-300x&plcmt=in-text) 不只是省钱，也要高效，所以我们决定正面解决这个问题。这篇博客会拆解速度问题的根因，以及 Grafana Labs 团队如何找到一条变通路径来提升 Loki 的整体性能。

## 问题

众所周知，Go 的 regex 包相当慢。这个包被 Prometheus、Thanos，基本上所有用 Go 又用正则的人在用。对使用 Loki 的人来说尤其麻烦：如果你的日志搜索需要对每一行、逐行地套一个正则，那么 Loki 的性能就不可能理想。

原因在于 Go 团队把这个正则算法实现为线性时间，也就是说输入的数据量和执行函数所需的时间是直接相关的。于是摄入的数据越多，应用处理负载花的时间就越长。

但这并非没有道理。Go 里的正则设计时把安全放在第一位。这个算法专门挡住了一种叫正则表达式拒绝服务（regular expression denial of service，ReDoS）的安全攻击：攻击者提供一个处理起来要花异常长时间的正则，进而让程序过载、变慢甚至停掉。

Go 团队最初预期更多工程师会把这个包用于生产服务——在这个场景下 regexp 的性能是够的，而那个安全特性是必要的。但对不在此类场景里使用它的人来说，这个包就会显得迟缓。Go 的作者们一直都清楚这个问题（以及相关的抱怨），但取舍一直说得通：安全比速度更重要。

> 💡 **译注**：Go 的 `regexp` 用的是 RE2 系算法，用自动机保证最坏情况下也是 O(n) 且不回溯，代价是每处理一个字节都要维护一组活跃状态，常数因子远大于「朴素子串搜索」。而 `(DEBUG|WARNING)` 这种「若干字面量取或」的表达式，用一个手写的多模式子串匹配（类似 Aho–Corasick）可以做到只扫一遍字节流、几乎不建状态机。换句话说，慢不是实现 bug，而是「通用」的代价——Loki 付了这份通用性，却只用到了其中「有没有」这一项能力。

## 解法

我们的变通思路来自这个包本身。它有一个 [syntax 子包](https://golang.org/pkg/regexp/syntax/)，允许使用者解析正则表达式并访问其抽象语法树。

这个包利用了「简化」（simplification）：把正则表达式拆解，替换成另一种表达式组合，同时原表达式保持不变。

有了这个概念，我们在 Loki 里用字节比较实现了自己的[正则简化](https://github.com/grafana/loki/pull/1787)。之所以可行，是因为我们只是在做过滤，不需要捕获匹配内容。

举个 Loki 里最基本的过滤表达式例子：`{foo="bar"} |~ "(DEBUG|WARNING)"`。

如果你用 Go 的 regex 包，这会跑得很慢，因为你要对每一行日志判断其中是否存在 debug 或 warning。而一次查询里，Loki 可能要扫过数百万行日志。

在 Loki 里，字节比较会扫描日志，看它是否包含 "debug" *或* 是否包含 "warning"。所以我们实际上根本不跑正则表达式，我们绕过了它。

怎么做到的？首先我们用 syntax 包解析用户的正则，看有没有办法换一种方式执行它。（正则表达式可以非常复杂，所以我们不想自己写解析器。幸运的是，Go 工程师把这件事做得很容易！）

如果没法改进，Loki 就用普通正则。但如果能改进、能绕开正则，Loki 就会跑 `bytes.Contains`，它比正则简单得多。

所以在上面那个例子里，由于过滤表达式可以被简化，我们不需要跑昂贵的正则，只需要对字符串做两次 `bytes.Contains`。

字节比较不仅提升了原包的性能、压低了成本，也没有牺牲 Go 团队实现的原有安全措施，因为我们不需要替换 Loki 里的 regex 包。

![同一个 `|~` 过滤器在 Loki 里有两条执行路径：能简化成字面量子串就走 `bytes.Contains`，不能简化才落回 Go 的 `regexp` 引擎。](/images/posts/grafana/433-how-a-regex-simplification-in-loki-increased-performance-by-up-to-300x/01-regex-path.svg)

## 结果

对 `{namespace="loki-dev"}` 加 `|~ "foo|bar"` 跑 24 小时范围的查询，[Loki v1.4.0](https://grafana.com/blog/2020/04/01/loki-v1.4.0-released-with-query-statistics-and-up-to-300x-regex-optimization/?pg=how-a-regex-simplification-in-loki-increased-performance-by-up-to-300x&plcmt=in-text) 引入正则简化之后，结果从 11.5s 降到 1.5s。

> 有些正则在行过滤上很慢，特别是 `{app="foo"} |~ "err|panic"` 这类选择分支。我深入看了 golang 的 regexp/syntax 包，找到了把它们简化用于行过滤的办法。结果说明一切：[pic.twitter.com/19R0r5QLVR](http://pic.twitter.com/19R0r5QLVR)
>
> — Cyril Tovena (@Kuqd) 2020 年 2 月 25 日

总体而言，在不同用例上我们看到的 [benchmark 提升](https://github.com/grafana/loki/commit/d34b0a9d3069c830eba63e016872690d864be6ad)从 5x 到 300x 以上不等。

## 下一步

未来我们想做的一件事，是把 [这个 PR](https://github.com/grafana/loki/pull/1787) 里的工作抽出来，做成一个整个生态都能用的包。我们希望任何在跑「只做过滤、不需要取值」的项目的人，也能用上这份工作。

我们还在 [GrafanaCONline 2020](https://grafana.com/blog/2020/06/01/grafanaconline-recap-grafana-7-0-prometheus-deep-dives-loki-future-electric-cars-wine-waste-and-more/?pg=how-a-regex-simplification-in-loki-increased-performance-by-up-to-300x&plcmt=in-text) 上分享了我们对 [Loki 未来的构想](https://grafana.com/go/grafanaconline/loki-future/?isource=blog&pg=how-a-regex-simplification-in-loki-increased-performance-by-up-to-300x&plcmt=in-text)，其中提到了团队的一些长期目标和非目标、我们想加哪些特性，以及围绕 LogQL 查询语言的活跃讨论和计划。你可以[在这里](https://grafana.com/go/grafanaconline/loki-future/?isource=blog&pg=how-a-regex-simplification-in-loki-increased-performance-by-up-to-300x&plcmt=in-text)看这场演讲的录像。

## 总结

- **优化本质是「卸掉没用到的通用性」**：日志过滤只需要回答「有没有」，不需要捕获组、不需要回溯语义，所以能退化成若干次子串查找；换成需要取值（如 `| regexp "..."` 抽取字段）的语句，这条快路就不适用。
- **收益高度依赖数据形态**：选择分支里全是短字面量时最赚；表达式里有字符类、重复、锚点等无法拆成字面量的结构时，仍会退回原正则，别指望普遍 300x。
- **安全边界没有被打破**：没有替换 `regexp` 包，改动只发生在「能证明等价」的表达式上，ReDoS 防护照旧。
- **容易踩的坑**：把「5x 到 300x」当成单次查询的稳定加速比——原文的最大值来自特定表达式与特定数据量，11.5s→1.5s 才是文中唯一给出的绝对值对照。
- 一句话：慢在通用引擎的常数因子，快在承认「我们不需要通用」。
