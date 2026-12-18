# Loki 2.3 新特性：LogQL 的 pattern parser 让非结构化日志提取更简单

> 原文标题：New in Loki 2.3: LogQL pattern parser makes it easier to extract data from unstructured logs
> 原文链接：https://grafana.com/blog/new-in-loki-2-3-logql-pattern-parser-makes-it-easier-to-extract-data-from-unstructured-logs/
> 发布日期：2021-08-10
> 原文作者：Cyril Tovena

---

## 核心要点

- Loki 2.3 引入 pattern parser，用 `| pattern "<pattern-expression>"` 替代冗长的正则，把非结构化日志切成字段。
- 语法只有两种元素：字面量（照抄日志里的固定文本）与捕获（`<name>` 命名保留、`<_>` 匹配后丢弃）。
- 同一个 NGINX 解析需求，正则版本塞满转义字符（作者自己写它迭代了多轮、花了 20 分钟），pattern 版本只需一行可读模板。
- pattern parser 的解析速度比 regex parser 快一个数量级——对日志这种逐行、高吞吐的负载，这个差距直接体现在查询延迟上。
- 表达式默认锚定行首；想让匹配从行中任意位置开始，表达式必须以 `<_>` 打头。
- 任何一个捕获不匹配，整行直接放弃——这让 pattern 表达式天然带有「格式校验」的副作用。

## 导读

这篇回答的是「Loki 里给非结构化日志打标签，能不能不写正则」。答案是 pattern parser：把日志行当成「字面量 + token」的序列，你只抄下固定的分隔文本、把想要的部分标成 `<name>`，剩下的用 `<_>` 跳过。效果对同一条 NGINX 日志查询而言，是从一坨需要仔细数转义的正则，缩成一行可读的模板；而且按官方说法，它的解析速度比 regex parser 快一个数量级。读完你能自己写出 NGINX、Envoy 这类常见格式的 pattern 表达式，并知道锚定位置和匹配失败这两条语义会怎么影响结果。

---

有了随 [Loki 2.3](https://grafana.com/blog/2021/08/06/loki-2.3-is-out-custom-retention-15x-query-speed-on-recent-data-prometheus-style-recording-rules/?pg=new-in-loki-2-3-logql-pattern-parser-makes-it-easier-to-extract-data-from-unstructured-logs&plcmt=in-text) 一起发布的 pattern parser，写 LogQL 查询访问 Loki 的日志数据一下子简单了。它让针对非结构化日志格式的查询变得容易书写。而且 pattern parser 比正则表达式 parser 快一个数量级。下面详细说说。

## 日志解析之痛

Loki 2.0 引入了新的 LogQL parser，分别处理 JSON、logfmt 和 regex。JSON 与 logfmt parser 又快又好用，regex parser 两样都不占。

想想用 NGINX 日志解析出标签和取值的场景。要按 method 和 status 统计请求速率，查询会写得又吓人又笨重，里面那一长串就是正则：

```
sum by (method,status) (rate({stream="stdout",container="nginx"} |
regexp "^(\\S+) (?P<user_identifier>\\S+) (?P<user>\\S+) \\[(.*)\\] \"(?P<method>\\S+) (?P<path>\\S+) HTTP/(?P<http_version>\\d+\\.\\d+)\" (?P<status>\\d+) (?P<bytes_sent>\\d+|-)"
[$__interval]))
```

我们可以让常见日志格式的解析变得简单直观。毕竟这些非结构化日志条目，本质上就是被字面量和空格分隔开的一串 token。

## 认识 pattern parser

[Loki v2.3.0](https://grafana.com/blog/2021/08/06/loki-2.3-is-out-custom-retention-15x-query-speed-on-recent-data-prometheus-style-recording-rules/?pg=new-in-loki-2-3-logql-pattern-parser-makes-it-easier-to-extract-data-from-unstructured-logs&plcmt=in-text) 带来了 pattern parser。它用起来简单，从非结构化日志里抽数据又极其高效。

剧透一下！同一条查询用 pattern parser 写出来是这样：

```
sum by (method,status) (rate({stream="stdout",container="nginx"}
| pattern `<_> - - <_> "<method> <_> <_>" <status> <_> <_> "<_>" <_>`
[$__interval]))
```

**这个 pattern 表达式和那条正则之间的差距相当大。这么说是因为这条正则就是我自己为这个例子写出来的：反复迭代了好几轮、花了 20 分钟才写对。除此之外，pattern parser 解析日志行也比 regex parser 快。**

> 💡 **译注**：为什么正则这么难写？因为正则描述的是一次「字符级扫描」，`\` 在 LogQL 字符串里要先过一层转义、到正则引擎再过一层，于是 `\S` 得写成 `\\S`、字面引号得写成 `\"`。pattern parser 换了个模型：它不做字符级正则匹配，而是把日志行按你给的**字面量**切开，中间的部分直接整段归给捕获。你写的文本和日志里肉眼可见的文本一一对应，所以不用转义，也不容易写错。

## Pattern parser 的语法与语义

在 LogQL 查询里这样调用 pattern parser：

```
| pattern "<pattern-expression>"
```

或者用反引号包裹表达式（raw string，内容里的反斜杠不用再转义）：

```
| pattern `<pattern-expression>`
```

`<pattern-expression>` 描述一条日志行的结构，由捕获（capture）和字面量（literal）组成。

捕获定义一个字段名，用 `<` 和 `>` 包起来。在上面的例子里，`<status>` 定义了名为 `status` 的字段。匿名捕获 `<_>` 会跳过并忽略匹配到的内容。

捕获的匹配范围是：从行首起，或者从上一组字面量之后起，到行尾止，或者到下一组字面量之前止。如果某个捕获匹配不上，pattern parser 就停止处理这一行。默认情况下，pattern 表达式锚定在日志行的开头。如果你想改变这个行为，就让表达式以匿名捕获 `<_>` 打头。

![pattern parser 把日志行当作文本模板来切：字面量是锚点，捕获只负责字面量之间那一段；任何一步匹配失败，整行即被丢弃。](/images/posts/grafana/719-new-in-loki-2-3-logql-pattern-parser-makes-it-easier-to-extract-data-from-unstructured-logs/01-parse-flow.svg)

## Pattern parser 示例

示例表达式作用在一条 NGINX 日志行上。下面是三条示例日志：

```
192.0.2.0 - - [04/Aug/2021:21:12:04 +0000] "GET /api/plugins/versioncheck?slugIn=&grafanaVersion=6.3.5 HTTP/1.1" 200 2 "-" "Go-http-client/2.0" "220.248.51.226, 34.120.177.193" "TLSv1.2" "CN" "CN31"

198.51.100.0 - - [04/Aug/2021:21:12:04 +0000] "GET /ws/?EIO=3&transport=polling&t=NiJ0b8H HTTP/1.1" 200 103 "https://grafana.com/grafana/download?platform=mac" "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15" "2001:240:168:3400::1:87, 2600:1901:0:b3ea::" "TLSv1.3" "JP" "JP13"

203.0.113.0 - - [04/Aug/2021:21:12:04 +0000] "GET /healthz HTTP/1.1" 200 15 "-" "GoogleHC/1.0" "-" "-" "-" "-"
```

示例 `<pattern-expression>` 如下：

`<_> - - <_> "<method> <_> <_>" <status> <_> <_> "<_>" <_>`

下面的表格把三条示例里的第三条日志与 pattern 表达式的各个片段对应起来。注意 `<pattern-expression>` 里最后一个 `<_>` 捕获吃掉了日志末尾的四个字段，因为它一直消费到行尾才停。

| NGINX 日志字段 | NGINX 示例值 | pattern 片段 |
| --- | --- | --- |
| `$remote_addr` | 203.0.113.0 | `<_>` |
| - | - | - |
| `$remote_user` | - | - |
| `[$time_local]` | [04/Aug/2021:21:12:04 +0000] | `<_>` |
| `"$request"` | "GET /healthz HTTP/1.1" | `"<method> <_> <_>"` |
| `$status` | 200 | `<status>` |
| `$bytes_sent` | 15 | `<_>` |
| `"$http_referer"` | "-" | `<_>` |
| `"$http_user_agent"` | "GoogleHC/1.0" | `"<_>"` |
| | "-" "-" "-" "-" | `<_>` |

这条示例日志行定义了 `method="GET"` 和 `status=200`。

第二个例子用 pattern parser 处理 Kubernetes 环境里的 Envoy proxy。这是一个指标查询，按 path 和 method 返回第 99 百分位延迟，单位是秒。

```
quantile_over_time(0.99,
  {container="envoy"}
 | pattern `[<_>] "<method> <path> <_>" <_> <_> <_> <_> <latency>`
 | unwrap latency[$__interval]
) by (method,path) / 1e3
```

对匹配上的日志行，这个例子定义了 `method`、`path` 和 `latency` 三个字段。

## 了解更多

为了展示 pattern 表达式有多好读、多简单，我们在 [GitHub 仓库里放了一批查询示例](https://github.com/grafana/loki/blob/main/pkg/logql/log/pattern/pattern_test.go#L15-L105)。你也可以在[文档里进一步了解 pattern parser](https://grafana.com/docs/loki/next/logql/?pg=new-in-loki-2-3-logql-pattern-parser-makes-it-easier-to-extract-data-from-unstructured-logs&plcmt=in-text#pattern)。

希望你用上这个又快又省事的日志解析方式。可以在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=new-in-loki-2-3-logql-pattern-parser-makes-it-easier-to-extract-data-from-unstructured-logs&plcmt=in-text) 上免费试用 pattern parser——那是上手指标、日志、链路和仪表盘最省事的方式。[在这里注册免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

---

## 总结

- **pattern parser 是「模板匹配」，不是正则**：你抄日志里的固定文本当锚点，用 `<name>` 取出想要的部分、`<_>` 跳过不关心的部分。没有元字符，也就没有转义地狱。
- **适用边界**：格式固定、token 之间靠字面量和空格分隔的日志最合适（NGINX、Envoy、各类 access log）。字段顺序会漂移、或者需要用「可选分组」「重复次数」这类正则能力的场景，还是得回退到 regex parser。
- **锚定语义要记牢**：表达式默认从行首开始匹配。日志行前面有可变前缀（比如容器 runtime 加的时间戳）时，必须以 `<_>` 开头，否则整行都不会匹配。
- **匹配失败即丢行**：某个捕获找不到下一组字面量就会终止解析。排查「为什么查不出数据」时，第一步应该先肉眼对齐日志和 pattern，而不是怀疑存储或索引。
- **性能与可读性同时收益**：官方说法是解析速度快一个数量级，写法也从「一长串转义」变成「一行模板」。对日志这种每行都要过一遍的高吞吐负载，这是迁移过来最直接的两个理由。
