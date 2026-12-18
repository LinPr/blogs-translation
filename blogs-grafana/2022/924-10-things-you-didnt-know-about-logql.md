# 关于 LogQL，你可能不知道的 10 件事

> 原文标题：10 things you didn’t know about LogQL
> 原文链接：https://grafana.com/blog/10-things-you-didnt-know-about-logql/
> 发布日期：2022-05-13

---

## 核心要点

- `rate()` 也能作用于 `unwrap` 出来的数值上，此时它统计的不是行数，而是 counter 的增长速率；但它会自动做**计数器重置的外推**，所以只能用在单调递增的值上。
- LogQL 的解析器**解析失败不会过滤数据**，因此可以在同一条查询里串多个解析器，用 `line_format` 把日志改写成下一种格式再解析。
- 与 Prometheus 不同，LogQL 的 range vector 聚合支持 `by` / `without` 分组——因为分位数这类聚合不能被 `sum` 二次合并，只能在聚合处直接分组。
- Text/template 的 `len` 可以量出提取值的长度，`__line__` 变量则代表整行原始日志，二者配合 `line_format` / `label_format` 能原地改造日志。
- 标签过滤能根据字面量**自动推断类型**，所以 `duration >= 5s`、`throughput < 4GB` 这类写法无需手动转换单位。
- 另有三个容易忽略的能力：`ip()` 过滤支持 IPv6 与 CIDR、`line_format` 可以插入任意 UTF-8（包括 emoji）、JSON 解析器可用 `servers[0]` 取数组元素；此外 LogQL 支持 `#` 与 `/**/` 注释。

## 导读

LogQL 常被当成「PromQL 的日志版」，但它 2020 年之后加的一批扩展，做的事情远不止选日志行：把字段提取成标签、按类型做数值比较、把行重新排版、甚至直接算出指标。这篇清单式的文章挑了 10 个容易被忽略的特性，每一条都配了能直接跑的查询。它们的共同点是——不需要改应用、不需要在采集侧加处理，只要在查询里多写一层管道，原本要写脚本才能得到的答案就能直接出图。

---

这是我持续更新的 [Grafana Loki 实操系列](https://grafana.com/author/cyril/?pg=blog&plcmt=body-txt)的其中一篇，我想在这里分享一些关于 LogQL（Loki 的查询语言）的实用——或许还有点出人意料——的事实。

如果你还不了解 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)：它是一个 2018 年创建的日志聚合系统，此后 Loki 团队一直与社区一起[引入新特性](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)、[让部署更简单](https://grafana.com/blog/2022/04/11/new-in-grafana-loki-2.5-faster-queries-more-log-sources-so-long-s3-rate-limits-and-more/?pg=10-things-you-didnt-know-about-logql&plcmt=in-text)。LogQL 深受 PromQL 启发，后者是流行 CNCF 项目 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 用来查询指标的语言。

2020 年，LogQL 获得了大量新扩展，可以提取、转换和过滤日志。本文我们来看 10 个你可能还不知道的特性。

下图是一条 LogQL 查询里各阶段的先后顺序，后文的技巧大多是在这条链上换某一环：

![LogQL 的处理链：行过滤先缩小候选行，解析器把字段变成标签，标签过滤与 unwrap 负责取值，line_format 最后重塑输出。](/images/posts/grafana/924-10-things-you-didnt-know-about-logql/01-logql-pipeline.svg)

## 1. 可以用 unwrapped rate 计算每秒的样本值

Unwrapped range vector 聚合是从日志行中提取样本值的常用方式。通常你会把它们与 `sum_over_time` 或 `quantile_over_time` 这类 range 聚合算子配合使用。不过，`rate` 聚合除了用来统计每秒的日志条数，也可以配合 unwrapped range vector，对日志行里的样本值求速率。当日志行中包含 counter 值时，这非常有用。注意不要对可能上升也可能下降的值使用 `rate( ... | unwrap)`，只对单调递增的值使用。

例如，下面这条查询计算的是各 namespace 的订单速率：

```
sum by (namespace) (
     rate({cluster="dev-us-central-1"}
           | json | unwrap order_count[$__interval])
)
```

与统计日志条数的 rate 不同，unwrapped rate 会通过外推来处理计数器重置，就像 Prometheus 对 Counter 所做的那样。

## 2. 可以计算提取值的长度

Text template 是 LogQL 配合 `line_format` 和 `label_format` 使用的模板引擎。这门语言有大量常被我们忘掉的有用函数——包括返回变量大小的 `len`——在查询日志时很有用。

如果你想算出 Cortex 里最长的一次查询，可以试试：

```
max_over_time(
  {namespace="cortex-prod", container="query-frontend"}
   | logfmt
   | label_format param_query_count=`{{ .param_query | len }}`
   | unwrap param_query_count [$__interval]
) by (cluster)
```

## 3. text/template 有了新变量

我们最近新增了 `__line__`——text/template 的一个新变量，它会打印或输出实际的日志行。当你想裁剪、前置或整体改造日志行时，这很有用。

要从日志行中删除所有 `\`，可以这样写：

```
{name="query-frontend", namespace="loki"} | line_format `{{ Replace __line__ "\\" "" -1 }}`
```

## 4. 可以同时使用多个解析器

LogQL 里的解析器在解析失败时**并不会**过滤数据。这意味着你完全可以在同一条查询里放多个解析器，用来从不同格式中提取内容。

例如，Loki 里有这样一行日志：

```
level=debug ts=2022-03-15T10:06:21.308662138Z caller=logging.go:67
traceID=7acfb2b833acb3e2 orgID=29 msg="GET
/loki/api/v1/query_range?start=1647337422075409296&end=1647337442075409296&query=%
7Bstream%3D%22stdout%22%2Cpod%3D%22loki-canary-x672l%22%7D&limit=1000 (200)
27.806027ms"
```

如果你想解析出请求信息（method、status、duration），可以把 `logfmt` 和 pattern 解析器像下面这样组合起来：

```
{name="query-frontend", namespace="loki-ops"} 
 |= "logging.go" != "gRPC" 
 | logfmt | line_format `{{.msg}}` | pattern `<method> <_> (<status>) <duration>`
```

可以看到，诀窍就是用 `line_format` 把日志行改成你接下来要解析的那个属性。

> 💡 **译注**：解析器「失败不过滤」这一点容易被误解成宽松，其实它是 Loki 的刻意设计：解析器在管道里只是「尝试新增标签」，抽不出来就不新增，行本身照旧往下走。好处是你可以把 `logfmt`、`json`、`pattern` 串起来，让每个解析器只负责它能处理的片段，不必先判断「这一行到底是哪种格式」；代价是解析失败不会报错，你会拿到空标签而不是报错信息，排查时通常还要配一条 `| __error__=""` 把解析错误显式滤掉。

## 5. range vector 聚合也能分组

在 Prometheus 里，range vector 聚合不允许使用 `by` 和 `without` 分组；但在 Loki 里是可以的——否则有些查询根本无法表达。

例如，如果你想拿到按 method 和 status 分组的延迟 99 分位，你不能用 `sum by (method,status)` 把 quantile 包起来，因为延迟分位数是不能相加的。不过你可以像下面这样直接在 quantile 上分组，从而得到正确结果：

```
quantile_over_time(0.99,
  {name="query-frontend", namespace="loki-ops"}
  |= "logging.go" | logfmt | line_format `{{.msg}}`
  | pattern `<method> <_> (<status>) <duration>`
  | unwrap duration(duration) | __error__=""[$__interval]
) by (method,status)
```

对大多数 range vector 聚合都是如此，除了那些本身可以相加的，比如 rate、count\_over\_time 等。

## 6. 有 bytes 和 duration 类型的标签过滤器

新标签一旦解析出来，就可以用[标签过滤器](https://grafana.com/docs/loki/latest/logql/log_queries/?pg=10-things-you-didnt-know-about-logql&plcmt=in-text#label-filter-expression)做进一步过滤。这些过滤器的妙处在于，它们能根据表达式里的字面量推断类型。

例如，下面这样的查询会过滤出延迟高于五秒、且字节吞吐低于 4GB 的请求。

```
{container="query-frontend"} |= "metrics.go" | logfmt | duration >= 5s or throughput < 4GB 
```

## 7. 可以重新排版日志行

有时屏幕上的日志读起来很费劲。Loki 的 `line_format` 不仅能帮你过滤内容，还能把日志行重排成更易读的样子。

我用下面这条查询去掉重复的反斜杠，同时用 `t` 把日志行里的值间隔开，并把 `.query` 变量限制在 100 个字符以内。

```
{name="query-frontend", namespace="loki"}
  |= "metrics.go" | logfmt
  | label_format query="{{ Replace .query \"\\n\" \"\" -1 }}"
  | line_format "{{ .ts}}\t{{.duration}}\ttraceID = {{.traceID}}\t{{ printf \"%100s\" .query }}"
```

## 8. 有 IP 过滤

如果你在处理网络设备，或者只是需要记录 IP，这条是给你的。

我们最近在 Loki 里加了 [IP 过滤](https://grafana.com/docs/loki/latest/logql/ip/?pg=blog&plcmt=body-txt)。严格来说，你原本就可以用正则表达式做到，但 IP 过滤器支持更多场景，比如 IPv6、CIDR 匹配、区间等。

下面这条查询会返回不匹配指定 IP 区间的日志。

```
{job_name="myapp"} != ip("192.168.4.5-192.168.4.20")
```

## 9. 可以在日志里放 emoji

Loki 和 Grafana 支持任意 UTF-8 字符，配合 `line_format` 可以帮你做出漂亮的 visualization。

想在所有请求前面加一个状态 emoji，试试这个：

```
{name="query-frontend", namespace="loki-ops"}
  |= "logging.go" != "gRPC" | logfmt
  | line_format `{{.msg}}`
  | pattern `<_> <_> (<status>) <_>`
  | line_format `{{ if eq .status "500" }} ❌ {{else}} ✅ {{end}} {{__line__}}`
```

## 10. JSON 里可以访问数组值

默认情况下，[JSON 解析器](https://grafana.com/docs/loki/latest/logql/log_queries/?pg=10-things-you-didnt-know-about-logql&plcmt=in-text#parser-expression)会自动提取 JSON 文档里所有可能的属性。不过它会**有意跳过数组**。如果你想访问这类数据，可以用带参数的另一种 JSON 解析器写法。

要从 JSON 数组里取出第一个 server，可以这样写：

```
{app="infrastructure"} | json first_server="servers[0]"
```

## 附加：LogQL 里可以写注释

最后但同样重要的一点：你可以分别用 `#` 和 `/**/` 在查询里注释掉一行或多行。排查查询问题时这非常有用。

希望这些技巧对你有用！想了解更多 LogQL 的内容，请前往我们的 [LogQL 文档页](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt)。

你也可以参加我们 5 月 19 日的网络研讨会「[Scaling and securing your logs with Grafana Loki](https://grafana.com/go/webinar/scaling-logs-with-grafana-loki/?pg=blog&plcmt=body-txt)」。现在就可以[免费注册](https://grafana.com/go/webinar/scaling-logs-with-grafana-loki/?pg=blog&plcmt=body-txt)！

*上手 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 最省事的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **解析失败不污染数据，这是组合解析器的前提**：正因解析器解析不出来时只是不产生新标签、并不丢弃日志行，才能用 `line_format` 把一行改写成另一种格式后再解析一次。若解析器会过滤，第二段管道就永远收不到输入。
- **`unwrap` 之后 `rate` 的语义变了**：它不再数行数，而是在时间序列上算 counter 的增长并外推重置。所以第 1 条末尾那句警告是硬约束——对可能下降的 gauge 用 `rate | unwrap`，得到的是无意义的数字。
- **分组位置决定了数学上是否正确**：`quantile_over_time(...) by (method,status)` 之所以必须把 `by` 写在聚合上，是因为分位数不可加，先 sum 再求分位得到的是两回事。能不能把 `by` 挪到外层，取决于这个聚合函数是否满足可加性。
- **类型推断发生在字面量一侧**：`duration >= 5s`、`throughput < 4GB` 能工作，靠的是解析器给出字段值、字面量给出类型，两边一比对就知道该按数值还是字节比较。所以单位后缀不是装饰，写错单位比较结果就会错。
- **多数技巧只改查询，不改采集**：这 10 条（除了解析器需要日志本身带结构化字段）都不需要在应用侧加埋点，也不需要在 Agent 侧加 pipeline，属于「日志已经在那儿了，只差把它读出来」的那类优化。
- **注释与 emoji 看着琐碎，其实都指向可维护性**：`#` 注释让一条长查询能被临时禁掉某一段来二分排查；emoji 则是在纯文本结果里塞一层廉价的可视编码——两者都不影响数据本身。

一句话概括：LogQL 的价值不在「能选日志」，而在管道可以在查询期反复解析、改形、再聚合，很多原本要写脚本的取数需求因此变成一条查询。
