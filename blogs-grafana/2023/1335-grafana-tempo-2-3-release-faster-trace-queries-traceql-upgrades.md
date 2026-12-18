# Grafana Tempo 2.3 发布：更快的 trace 查询、TraceQL 升级

> 原文标题：Grafana Tempo 2.3 release: faster trace queries, TraceQL upgrades
> 原文链接：https://grafana.com/blog/grafana-tempo-2-3-release-faster-trace-queries-traceql-upgrades/
> 发布日期：2023-11-02

---


## 核心要点

- Grafana Tempo 2.3 已发布，带来了 vParquet 后端的最新迭代！
- Tempo 2.3 什么都有点，但这里的主角是 vParquet3 以及提升搜索速度的新特性
- 如果你想更深入，别犹豫，直接去看 changelog 或我们的 Grafana Tempo 2.3 发布说明
- vParquet3 是 Tempo 最新的 Parquet 后端版本
- 有了 vParquet3，你可以使用专用列配置来缩小这个主属性列的大小

## 导读

[Grafana Tempo 2.3](https://github.com/grafana/tempo/releases/tag/v2.3.0) 已发布，带来了 vParquet 后端的最新迭代！Tempo 2.3 什么都有点，但这里的主角是 vParquet3 以及提升搜索速度的新特性。（全文分 3 个小节展开。）

---

观看上方视频了解全部细节，或继续阅读以快速概览 Tempo 的最新更新。如果你想更深入，别犹豫，直接去看 [changelog](https://github.com/grafana/tempo/blob/main/CHANGELOG.md?pg=blog&plcmt=body-txt#v230--2023-10-30) 或我们的 [Grafana Tempo 2.3 发布说明](https://grafana.com/docs/tempo/latest/release-notes/v2-3/?pg=blog&plcmt=body-txt)。

## vParquet3

vParquet3 是 Tempo 最新的 Parquet 后端版本。这个新格式有若干小改进，但最大特性是能够自选专用的字符串属性列（dedicated string attribute column），从而让 [TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=blog&plcmt=body-txt) 查询性能大幅提升。

Parquet 后端默认会把大部分 span 属性放进一个大列。这意味着某些 TraceQL 查询会拉取远超所需的数据。有了 vParquet3，你可以使用[专用列配置](https://grafana.com/docs/tempo/latest/operations/dedicated_columns/?pg=blog&plcmt=body-txt)来缩小这个主属性列的大小。我们发现最值得抽出来的列，恰恰就是那些对该列体积贡献最大的属性，因此我们推荐用 [CLI 工具](https://grafana.com/docs/tempo/latest/operations/dedicated_columns/?pg=blog&plcmt=body-txt#tempo-cli)来帮助发现这些属性。

看看我们在某个集群上线 vParquet3 后的搜索延迟下降：

%3Aquality(90)%2F&w=3840&q=75)

> *注意：vParquet3 包含在 Tempo 2.3 中但不是默认项，我们鼓励所有人启用并配置它。vParquet3 已正式 GA，而且我们已在生产环境运行它数月。我们决定仍把 vParquet2 作为默认，以便提供更干净的升级与降级路径。*

## 新的 TraceQL 特性

如果有一天我写 Tempo 发布博客却不能包含 TraceQL 章节，那将是悲伤的一天。幸运的是，今天不是那一天！

### 结构化操作符

Tempo 2.3 带来了几个新的结构化操作符。首先是 parent 与 ancestor 操作符。请记得，所有结构化操作符都返回操作符**右侧**的结果！parent 与 ancestor 是 child 与 descendant 的反向。

查找服务 foo 的 span，其子 span 来自服务 bar：


```
{ resource.service.name = "bar" } < { resource.service.name = "foo" }
```

ancestor 可用于查找下方某处出现错误的 HTTP 请求 span。


```
{ status = error } << { span.http.route = "/api/failing" }
```

对比一下 descendant 查询，它查找某个失败 API 下方的错误。


```
{ span.http.route = "/api/failing" } >> { status = error }
```

接下来的这组结构化操作符仅处于实验阶段。我们知道在某些情况下它们会返回假阳性，因此不情愿称其为 GA。这些假阳性往往出现在写入 Tempo 的时间跨度较长的大型 trace 上。不过我们确实觉得在某些场景下它们会相当有用，所以决定纳入。

在 Tempo 2.3 中，我们加入了**取反的结构化操作符**。当左侧找不到时，这些操作符返回右侧的 span。

下面这个查询查找一个没有子错误的错误 span。这对在一连串传播错误中定位最终错误很有用。


```
{ status = error } !< { status = error }
```

这个简单查询查找所有叶子 span：


```
{ } !< { }
```

### 取反正则

取反正则（negated regex）是一个新的二元操作符，字面意思，就是取反。当正则**不**匹配时返回 `true`，与 PromQL 和 LogQL 中的类似操作符对应。


```
{ span.http.route !~ ".*v1.*" }
```

### 新的 intrinsic

我们新增了一个名为 [statusMessage](https://github.com/open-telemetry/opentelemetry-proto/blob/ac3242b03157295e4ee9e616af53b81517b06559/opentelemetry/proto/trace/v1/trace.proto#L292) 的 intrinsic。这个字段往往填有有用的人类可读错误消息。试试下面这个查询，看看你的集群里正在发生什么错误或消息：


```
{ statusMessage != "" }
```

### 完整支持 OpenTelemetry 属性

在本次发布中，Tempo 终于支持了 OpenTelemetry 属性名的完整范围。OTel 属性名没有字符限制，规范规定「[每个名字都必须是合法的 Unicode 序列](https://opentelemetry.io/docs/specs/otel/common/attribute-naming/)」。不幸的是，这意味着属性名可能包含空白、竖线、花括号等难以解析的字符。

Tempo 2.3 加入了带引号的属性名，让开发者可以自由创造糟糕的属性名，同时仍然能查询它们。


```
{ span."name with spaces" = "foo" }
```

此前，我们在一[组字符](https://github.com/grafana/tempo/blob/7e0e31015a3651c58bfd31d5dc30034bdce13b70/pkg/traceql/lexer.go#L345-L350)处终结属性名 —— 那些字符在 TraceQL 中就是不允许。而带引号的属性名允许支持任何合法 Unicode 字符。

下图示意 vParquet3 的专用列如何缩小主属性列：

```
  vParquet2（默认：所有字符串属性挤进一个大列）
  ┌──────────────────────────────────────────────────────────┐
  │  string attributes 主列                                    │
  │  http.route │ service.name │ http.target │ custom.a │ ... │
  │  ────────────────────────────────────────────────────────  │
  │  查询 http.route 时，需要扫描整列 → 读放大严重              │
  └──────────────────────────────────────────────────────────┘

  vParquet3（把高频/大体积属性提为专用列）
  ┌────────────────┐ ┌────────────────┐ ┌────────────────────┐
  │ http.route     │ │ service.name   │ │ string attributes  │
  │ （专用列）      │ │ （专用列）      │ │ 主列（已瘦身）      │
  └────────────────┘ └────────────────┘ └────────────────────┘
         ▲ 查询这两列时只扫描很小的数据块 → 延迟下降
```

选择哪些属性做专用列，取决于你的查询习惯与数据形态；官方建议用 CLI 工具统计各属性对列体积的贡献后再决定。

> 💡 **译注**：Parquet 是列式存储格式，查询某列时只需读取该列的数据块。Tempo 把大量 span 属性序列化进一个「字符串属性」大列，导致按某个属性过滤时不得不解压扫描整列；dedicated columns 本质上是把这个大列拆开，让常用过滤字段成为独立列，从而减少 I/O。这也解释了为什么「对体积贡献最大的属性」最值得抽出来。

## Grafana Tempo 的下一步？

目前 Tempo 上有两个大型计划。第一，我们想扩展 TraceQL 语言，以支持查询 links、events 与 lists。第二，我们正在做用 TraceQL 从 trace 中动态地直接查询指标。我们为这个特性铺垫了一年多，很兴奋它终于得到全身心投入的关注。我知道大家都很期待，我们也一样！

这两条战线很快都会有更多消息！我们会在仓库中为这两项更新发布设计文档，让社区有机会在我们敲定设计之前提供反馈并参与进来。如果你想在这些特性上发声，请通过下面任一渠道与社区联系。追踪愉快！

如果你有兴趣了解更多 Grafana Tempo 新闻或搜索进展，请加入我们的 [Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=grafana-tempo-2-3-release-faster-trace-queries-traceql-upgrades&plcmt=in-text) 的 #tempo 频道、在[我们的社区论坛](https://community.grafana.com/c/grafana-tempo/40?pg=grafana-tempo-2-3-release-faster-trace-queries-traceql-upgrades&plcmt=in-text)提问、在 [X（原 Twitter](https://twitter.com/actually_chores)）上联系我们，或参加我们[每月的 Tempo 社区电话会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。到时见！

如果你想更靠近「魔法发生的地方」，何不看看 Grafana Labs 的[空缺职位](https://grafana.com/about/careers/?pg=grafana-tempo-2-3-release-faster-trace-queries-traceql-upgrades&plcmt=in-text)？

*上手 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 最省事的方式是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)，我们的永久免费套餐现在包含 50GB trace、50GB 日志与 10K 序列指标。你可以[免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)！*

---

## 总结

**关键结论**

- Grafana Tempo 2.3 已发布，带来了 vParquet 后端的最新迭代！
- Tempo 2.3 什么都有点，但这里的主角是 vParquet3 以及提升搜索速度的新特性
- 如果你想更深入，别犹豫，直接去看 changelog 或我们的 Grafana Tempo 2.3 发布说明

**行文脉络**

- vParquet3
- 新的 TraceQL 特性
- Grafana Tempo 的下一步？

*（本段由正文结构与核心要点自动整理。）*
