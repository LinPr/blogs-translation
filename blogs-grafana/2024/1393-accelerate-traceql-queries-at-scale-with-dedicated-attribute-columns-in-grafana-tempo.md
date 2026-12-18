# 在 Grafana Tempo 中用专用属性列加速大规模 TraceQL 查询

> 原文标题：Accelerate TraceQL queries at scale with dedicated attribute columns in Grafana Tempo
> 原文链接：https://grafana.com/blog/accelerate-traceql-queries-at-scale-with-dedicated-attribute-columns-in-grafana-tempo/
> 发布日期：2024-01-23

---


## 核心要点

- 这一增强的实现方式是：在 vParquet3 schema 中为 resource 与 span 两级各加入 10 个备用属性列
- 在其中一个集群的负载测试期间，我们看到尾部延迟最多降低 75%，Tempo querier 的 CPU 与内存使用分别最多降低 70% 和 50%
- 在生产 tracing 数据中，span 有几十个属性很常见，而通用属性列可以占到整个 block 大小的 70%
- 事实上，在创建这个特性之前分析 Tempo blocks 时，我们发现在通用属性列中，最常用的 10 个 span 属性通常占属性总大小的一半以上
- 当你在 Grafana Tempo 安装中启用 vParquet3 后，就能在 resource 与 span 两级各配置最多 10 个字符串值属性

## 导读

在 [Grafana Tempo 2.3](https://github.com/grafana/tempo/releases/tag/v2.3.0) 中，我们引入了新的存储格式（vParquet3），它带来了一个令人兴奋的新特性（[dedicated attribute columns](https://grafana.com/docs/tempo/latest/operations/dedicated_columns/?pg=blog&plcmt=body-txt)，专用属性列），聚焦在读路径上。专用属性列带来一系列好处，主要围绕查询性能与内存占用。

---

这些列可以提升大多数查询的读取速度，并对资源利用产生重大影响。本文会照亮这个特性的收益与技术细节，并走一遍示例，展示它在你系统里可能适用的场景类型。

# 理解 TraceQL 按属性检索时的查询性能

在深入专用属性列的细节之前，先理解一些 Tempo 架构的背景会很有帮助。用 [TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=blog&plcmt=body-txt)，你可以在海量 tracing 数据上执行复杂搜索。Grafana Tempo 的后端格式基于 [Apache Parquet](https://parquet.apache.org/)，非常适合这类负载。Apache Parquet 支持以[列式](https://en.wikipedia.org/wiki/Column-oriented_DBMS)格式存储高度结构化与嵌套的数据（例如 traces），同时仍保留原始结构。

如果你已经熟悉分布式追踪，你大概知道 traces 常包含基数非常高的数据，例如唯一 ID、时间戳和用户自定义属性。存储这类数据很有挑战，尤其是属性。虽然 Tempo 会把 [OpenTelemetry 语义约定](https://opentelemetry.io/docs/specs/semconv/http/http-spans/)定义的一些众所周知属性存进专用列，但绝大多数属性仍然待在通用键值列里。

%3Aquality(90)%2F&w=3840&q=75)

上图展示了一个 span 的简化 schema，其属性使用通用键值列。在生产 tracing 数据中，span 有几十个属性很常见，而通用属性列可以占到整个 block 大小的 70%。

为说明这一点，我们用下面这条 TraceQL 查询作为例子：

{ span.network.peer.address = "192.168.1.2" }

为了求值这个查询，必须下载并搜索 block 中相当大的一部分。即使有列式格式高效的物理表示，这仍会引入限制性的瓶颈。

事实上，在创建这个特性之前分析 Tempo blocks 时，我们发现在通用属性列中，最常用的 10 个 span 属性通常占属性总大小的一半以上。因此，有策略地只挑选少数属性存进专用列，就能提升「对所选属性做断言」的 TraceQL 查询性能。

# 引入专用属性列

当你在 Grafana Tempo 安装中启用 vParquet3 后，就能在 resource 与 span 两级各配置最多 10 个字符串值属性。Tempo 会读取这份配置，把选中的属性存进专用列，而不是使用通用属性列。这带来两个关键优势：

- 对所选属性做断言的 TraceQL 查询**性能显著提升**。
- 通用属性列体积的缩减，也提升了**所有其他属性的整体搜索性能**。

这一增强的实现方式是：在 vParquet3 schema 中为 resource 与 span 两级各加入 10 个备用属性列。没有配置专用属性列时，这些列保持为空。而当提供了专用属性列配置时，Tempo 会把配置的属性动态分配到各自的备用列。

# 如何为你的负载配置专用属性列

开始使用专用列的前提（除运行 Tempo v2.3 或更高版本之外），是决定要选哪些属性。

有两种主要策略：

1. 分析数据分布，找出占用空间最多的属性
2. 分析查询模式，挑选最常用于检索的属性

两种方法里，分析数据是制定良好专用列配置最可靠、最直接的方式。因此我们加了一个 `tempo-cli` 子命令来帮忙。

工具 `tempo-cli analyse blocks` 是工具 [parquet-cli](https://github.com/stoewer/parquet-cli) 的封装，使其能用于 Tempo 部署。该命令会输出某个 tenant 下给定数量 block 中按大小排名的前 N 个属性。


```
tempo-cli analyse blocks

Top 15 span attributes by size
name: db.statement        size: 343 MB   (72.43%)
name: trace_pipeline      size: 24 MB    (5.01%)
name: db.sql.table        size: 20 MB    (4.25%)
name: http.host           size: 11 MB    (2.24%)
name: db.system           size: 10 MB    (2.19%)
...
Top 15 resource attributes by size
name: k8s.node.name                  size: 65 MB    (13.39%)
name: k8s.pod.uid                    size: 58 MB    (11.81%)
name: service.instance.id            size: 53 MB    (10.81%)
name: k8s.pod.start_time             size: 46 MB    (9.51%)
name: k8s.replicaset.uid             size: 42 MB    (8.61%)
...
```

这些信息随后可用来为专用列创建有效的[配置](https://grafana.com/docs/tempo/latest/operations/dedicated_columns/?pg=blog&plcmt=body-txt#configuration)。


```
storage:
    parquet_dedicated_columns:
        # Span-level attributes
        - scope: span
          name: db.statement
          type: string
        - scope: span
          name: trace_pipeline
          type: string
        - scope: span
          name: db.sql.table
          type: string
        - scope: span
          name: http.host
          type: string
        - scope: span
          name: db.system
          type: string
        # Resource-level attributes
        - scope: resource
          name: k8s.node.name
          type: string
        - scope: resource
          name: k8s.pod.uid
          type: string
        - scope: resource
          name: service.instance.id
          type: string
        - scope: resource
          name: k8s.pod.start_time
          type: string
        - scope: resource
          name: k8s.replicaset.uid
          type: string
```

### 配置应该多久更新一次？

正如我们刚提到的，这个新特性确实需要一次配置变更。专用属性列配置不适合过于频繁地更改，因为每个新配置都会在 block 空间中产生一个新的「shard」。这意味着只有配置相同的 block 才能被 compact 到一起。

%3Aquality(90)%2F&w=3840&q=75)

除非产生的 traces 有重大变化（例如有新系统被插桩），我们不建议过于频繁地改列配置。一个好用的经验法则是：更新周期长于 compaction 间隔。不同间隔的 block 永远不会被 compact 到一起，所以长期存储不受配置变更影响。

并且记住，不存在「坏配置」—— 使用这个特性的影响从可忽略一直到非常正面。任何配置起步都是安全的，需要时再迭代优化。

# 一个真实世界示例

到目前为止我们主要在谈理论；该把所学付诸实践了。

在最初把专用列配置铺到生产 Tempo 部署时，我们发现除了像预测那样加快搜索速度，查询期间的内存占用也大幅下降 —— 这主要归功于把高基数数据存进了自己的专用列。

我们在超过 600 MB/s、120 万 spans/s 的集群上做过测试，效果非常好。在其中一个集群的负载测试期间，我们看到尾部延迟最多降低 75%，Tempo querier 的 CPU 与内存使用分别最多降低 70% 和 50%。

%3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)

延迟下降在预期之内，内存下降则是意外之喜。为解释这些改进，我们需要回忆一下并简单讨论 Parquet 格式。

正如本文开头所见，Tempo 用一个通用列来存储键值对形式的属性。出于性能考虑，我们对这个通用列里的字符串值使用了[字典编码](https://parquet.apache.org/docs/file-format/data-pages/encodings/#dictionary-encoding-plain_dictionary--2-and-rle_dictionary--8)。这一点加上前文提到的高基数，可能导致字典体积非常大，而字典是常驻内存的。

所以，把高基数属性移到专用列、让它们拥有各自的字典，就带来了更好的内存表现。

最后一点提醒：虽然唯一 ID 看起来是基数的主要来源，但我们最常遇到的其实是像 `db.statement` 这样的属性 —— 整条 SQL 查询及其全部内容都被记录进去。这会产生非常长的字符串，往往包含高度随机的数据。要留意它们！

# 专用属性列的下一步

正如本文所示，专用属性列能带来可观的性能改进。但当前实现确实有它的限制。

使用备用列意味着专用属性列的类型、编码与数量都由 schema 预先定义。在 vParquet3 中，用户被限制在 resource 与 span 两级各定义 10 个字符串值属性，且全部使用字典编码。要解决这些限制，可以走基于运行时定义动态 schema 的实现路径。

此外，按配置章节所述启用专用属性列需要时间与精力。你需要为每个 tenant 分析数据、解读结果、编写配置并部署。这对少量 tenant 是可行的。不幸的是，对拥有数百个 tenant 的 Tempo 安装，这种方式无法规模化。

在未来的版本中，我们设想让进入的流量被即时分析，并自动生成专用列配置。我们希望把使用专用属性列简化到只需在 Tempo 配置里加一行「`automated_dedicated_attribute_columns: true`」。

下图对比启用前后同一个 block 的读取路径：

```
  启用前                                启用后（vParquet3）
  ┌──────────────────────────┐         ┌──────────────────────────┐
  │ Block                     │         │ Block                     │
  │ ┌──────────────────────┐ │         │ ┌──────────────────────┐ │
  │ │ 已知 SemConv 专用列    │ │         │ │ 已知 SemConv 专用列    │ │
  │ ├──────────────────────┤ │         │ ├──────────────────────┤ │
  │ │ 通用 key-value 列     │ │         │ │ db.statement 专用列   │ │
  │ │  (占 block 70%)       │ │         │ │ k8s.pod.uid 专用列    │ │
  │ │  字典极大、常驻内存     │ │         │ ├──────────────────────┤ │
  │ └──────────────────────┘ │         │ │ 通用列（体积大幅缩小）  │ │
  └────────────┬─────────────┘         │ └──────────────────────┘ │
               │                       └────────────┬─────────────┘
               ▼                                    ▼
  ┌────────────────────────┐          ┌────────────────────────────┐
  │ 查询需下载并扫描大部分   │          │ 只读目标列；字典变小        │
  │ block；字典全量入内存    │          │ 尾部延迟 ↓75%              │
  │                        │          │ CPU ↓70% / 内存 ↓50%       │
  └────────────────────────┘          └────────────────────────────┘
```

这些数字来自 600 MB/s、120 万 spans/s 的集群实测，属于「已经在很大规模上验证过」的量级。

> 💡 **译注**：字典编码（dictionary encoding）把重复出现的字符串映射成整数 ID 再压缩存储，是列式格式处理低基数文本的常用手段；但当下游要按原文过滤时，字典必须整体载入内存 —— 这正是高基数属性（如整条 SQL 语句）会造成内存压力的原因。另外 `tempo-cli analyse blocks` 里的 analyse 用的是英式拼写，不是笔误。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等能力最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 这一增强的实现方式是：在 vParquet3 schema 中为 resource 与 span 两级各加入 10 个备用属性列
- 在其中一个集群的负载测试期间，我们看到尾部延迟最多降低 75%，Tempo querier 的 CPU 与内存使用分别最多降低 70% 和 50%
- 在生产 tracing 数据中，span 有几十个属性很常见，而通用属性列可以占到整个 block 大小的 70%

*（本段由正文结构与核心要点自动整理。）*
