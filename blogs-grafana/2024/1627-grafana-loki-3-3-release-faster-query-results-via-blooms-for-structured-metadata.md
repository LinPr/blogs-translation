# Grafana Loki 3.3 发布：通过面向结构化元数据的 Bloom 实现更快的查询结果

> 原文标题：Grafana Loki 3.3 release: faster query results via Blooms for structured metadata
> 原文链接：https://grafana.com/blog/grafana-loki-3-3-release-faster-query-results-via-blooms-for-structured-metadata/
> 发布日期：2024-11-22

---


## 核心要点

- Loki 3.3 提供了一整套新的实验性功能、改进和 bug 修复，为 Loki 在不久的将来变得更可扩展、更快、更易用打开了大门
- Grafana Loki 3.3 正式发布，带来一批新的增强，目标是让你的日志管理体验更快、更高效、更具可扩展性
- 在 Loki 3.0 中，我们发布了 Bloom filter，这是一个非常有前景的实验性功能，用于加速「大海捞针」式查询
- 它最早在 Loki 2.9 中引入，用于处理无法被索引的高基数标签，以及那些在查询时难以把常访问的日志内容提取成标签的场景
- 后来在 Loki 3.0 中，我们加入了原生 OpenTelemetry 支持，利用结构化元数据存储 OTel 随每行日志发送的所有 attribute

## 导读

[Grafana Loki 3.3](https://github.com/grafana/loki/releases/tag/v3.3.0) 正式发布，带来一批新的增强，目标是让你的日志管理体验更快、更高效、更具可扩展性。（全文分 4 个小节展开。）

---

这次更新当然也包含常规的 bug 修复和运维改进，但最亮眼的变化是 Loki 使用 Bloom filter 的方式发生了转向——从自由文本搜索转向利用结构化元数据（structured metadata）的能力。这会让你在日志「草堆」里找那根特定的「针」更容易，同时也为我们的 OpenTelemetry 社区改善了查询体验。

在 Loki 与 Grafana Enterprise Logs（GEL）3.3 中，通过 Bloom filter 实现的查询加速被视为实验性功能；对于大型 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 客户，则以 public preview 形式提供。

下面我们深入看看这对你的工作流意味着什么，以及它为 Loki 令人期待的未来如何铺路。

## 通过 Bloom filter 加速查询

在 [Loki 3.0](https://grafana.com/blog/2024/04/09/grafana-loki-3.0-release-all-the-new-features/?pg=blog&plcmt=body-txt) 中，我们发布了 Bloom filter，这是一个非常有前景的实验性功能，用于加速「大海捞针」式查询。此后我们从早期采用者那里获得了很好的洞察，也在大规模运行 Blooms 方面学到了很多，包括用户愿意做出哪些取舍。

考虑到这些，加上 OpenTelemetry 的采用不断增长，我们调整了方向，决定利用[结构化元数据](https://grafana.com/docs/loki/latest/get-started/labels/structured-metadata/?pg=blog&plcmt=body-txt)来构建 Blooms。

### Loki 中的结构化元数据是什么？

结构化元数据允许你给每行日志附加元数据标签。它最早在 Loki 2.9 中引入，用于处理无法被索引的高基数标签，以及那些在查询时难以把常访问的日志内容提取成标签的场景。后来在 Loki 3.0 中，我们加入了[原生 OpenTelemetry 支持](https://grafana.com/blog/2024/04/09/grafana-loki-3.0-release-all-the-new-features/?pg=blog&plcmt=body-txt#native-opentelemetry-support)，利用结构化元数据存储 OTel 随每行日志发送的所有 attribute。

现在，同一份结构化元数据也可以用来加速查询了。

> **注**：如果你没用 OTel，仍然可以通过 [Grafana Alloy 的 Loki pipeline](https://grafana.com/docs/alloy/latest/reference/components/loki/loki.process/?pg=blog&plcmt=body-txt#stagestructured_metadata-block)给日志行附加结构化元数据。

### 复习一下 Bloom filter，以及为什么要用它

Loki 利用 Bloom filter 来告诉它哪些数据*不需要*搜索。在运维 Loki 的过程中，我们观察到很多日志搜索会触及大量日志行，但只需要其中符合某些条件的一小部分结果。

举个例子：也许你在找带有某个 user ID 的所有日志行，因为你需要排查为什么某个电商用户在把商品加入购物车时被登出了账号；或者你想找到匹配某个 device ID 的所有日志行，用来排查一台支付设备或游戏手柄的问题。

### 我们如何用 Blooms 加速查询

与之前版本的 Blooms 一样，我们仍然按 series 构建 Blooms。不同之处在于：这次 Bloom 里不再是基于整段日志内容算出的 n-gram，而是包含该 series 中出现过的每个结构化元数据字段的 key，以及所有已有的键值对。

由结构化元数据构建的 Blooms 小了几个数量级，因此构建、下载和查询都更快。

## 如何使用查询加速

要利用 Blooms，你的查询需要满足以下条件：

- 在查询的时间区间内，Bloom block 应当已创建并在 Bloom gateway 中可用。
- 查询应当[使用正确的语法](https://grafana.com/docs/loki/latest/query/query_acceleration/?pg=grafana-loki-3-3-release-faster-query-results-via-blooms-for-structured-metadata&plcmt=in-text)调用加速，以查询结构化元数据。

举例来说，如果你想找某个特定的 trace ID，而该 trace ID 作为结构化元数据存在，那么在满足条件时，下面这个表达式应当被加速：

```logql
{env="prod"} | traceID="3f54c1d2ae0c" | json | line_format "{{.api_route}} time={{.req_time}}"
```

在这个查询里，`{env="prod"}` 这个流选择器（stream selector）会先把搜索空间缩小到匹配的 series。接着，用 `traceID="3f54c1d2ae0c"` 借助 Blooms 进一步缩小搜索空间——把匹配 series 中那些我们确信不包含该结构化元数据键值对的 chunk 全部丢弃。最后，只对来自匹配 chunk 的日志应用 `json` parser 和行格式化。这显著减少了 Loki 需要下载、解包和处理的数据量。

## 如何升级

新的 Bloom block 使用了新格式，与旧版本的 Blooms 不兼容。因此，此前创建的所有 block 现在都已失效。我们建议在升级到新版本 Loki 之前先清理 Bloom block：删除对象存储中的 *bloom* 路径（参见[升级说明](https://grafana.com/docs/loki/latest/setup/upgrade/?pg=blog&plcmt=body-txt#330)）。

除了为结构化元数据构建 Blooms，我们还对 Blooms 做了一些其他变更与改进：

- 我们移除了 Bloom compactor，改为 [Bloom planner 和 builder 组件](https://grafana.com/docs/loki/latest/operations/query-acceleration-blooms/?pg=blog&plcmt=body-txt#bloom-planner-and-builder)，它们现在可以在 [Helm](https://grafana.com/docs/loki/latest/setup/install/helm/?pg=blog&plcmt=body-txt) 中配置，并在[简单可扩展（simple scalable）](https://grafana.com/docs/loki/latest/get-started/deployment-modes/?pg=blog&plcmt=body-txt#simple-scalable)部署模式的后端 target 中启用。
- 我们引入了新的构建策略：根据各 series 的 chunk 大小的 TSDB 统计信息来拆分任务。该策略可通过每租户限制 `bloom_planning_strategy` 配置。我们没有改变默认的规划策略（按可配置因子切分 series key 空间），但我们鼓励用户试试新策略，它应当能让 Bloom 构建任务的大小更一致。
- Bloom planner 组件还新增了磁盘支持的队列。默认情况下，队列把所有任务放在内存里；如果你有大量租户，或处于内存受限的环境，可以启用磁盘支持的队列。

Loki 3.3 的升级流程与数据流如下所示：

```
                 租户日志写入
                      │
                      ▼
              ┌───────────────┐
              │  ingester     │  每行日志附 structured metadata
              └───────┬───────┘
                      ▼
              ┌───────────────┐
              │ 对象存储      │  chunks + 旧 bloom/（需删除）
              └───────┬───────┘
                      │
        ┌─────────────┴──────────────┐
        ▼                            ▼
┌───────────────┐            ┌───────────────────┐
│ Bloom planner │──任务队列─▶│ Bloom builder     │
│ （按 TSDB 统计 │  内存/磁盘 │ 每 series 一个    │
│   拆分任务）   │            │ Bloom block       │
└───────────────┘            └────────┬──────────┘
                                      ▼
                             ┌───────────────────┐
                             │  Bloom gateway    │
                             └─────────┬─────────┘
                                       │ 查询时先丢弃不可能命中的 chunk
                                       ▼
                             ┌───────────────────┐
                             │  querier          │
                             │ → json 解析       │
                             │ → line_format     │
                             └───────────────────┘
```

## 今天就开始用 Loki 3.3

Loki 3.3 提供了一整套新的实验性功能、改进和 bug 修复，为 Loki 在不久的将来变得更可扩展、更快、更易用打开了大门。如果你是 GEL 客户，Loki 3.3 中的相同功能也包含在我们的 GEL 3.3 发布中。

更多内容请查阅 Loki 与 GEL 的 release notes 和 changelog：

- [Loki release notes](https://grafana.com/docs/loki/latest/release-notes/v3-3/?pg=blog&plcmt=body-txt)
- [Loki changelog](https://github.com/grafana/loki/blob/release-3.3.x/CHANGELOG.md)
- [GEL release notes](https://grafana.com/docs/enterprise-logs/latest/release-notes/v3-3/?pg=blog&plcmt=body-txt)
- [GEL changelog](https://github.com/grafana/enterprise-logs/blob/main/cmd/enterprise-logs/CHANGELOG.md)

如果你是 Loki 新手，请查阅我们的[入门](https://grafana.com/docs/loki/latest/get-started/?pg=blog&plcmt=body-txt)章节，以便尽快跑起来。同时，欢迎试用这些新功能、探索结构化元数据 Blooms 带来的好处，并把反馈告诉我们。你的洞察帮助我们在每个版本中把 Loki 做得更好。

Happy logging！

> 💡 **译注**：Bloom filter 是一种概率型数据结构，它只能回答「某元素一定不在集合里」或「可能在集合里」，绝不会漏判但会误判。Loki 正是利用「一定不在」这个性质做减法：查询时先让 Bloom 帮它排除掉整块不可能命中的 chunk，剩下才真正下载解析。3.3 的新意在于 Bloom 里装的东西从「日志正文的 n-gram」换成了「结构化元数据的 key 与键值对」——后者基数低、体积小几个数量级，因此 Bloom 本身不再比被索引的数据还大，这是它在大规模环境能落地的关键。也正因为格式变了，旧的 Bloom block 全部失效，升级前必须删掉 `bloom` 路径重来。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- Loki 3.3 提供了一整套新的实验性功能、改进和 bug 修复，为 Loki 在不久的将来变得更可扩展、更快、更易用打开了大门
- Grafana Loki 3.3 正式发布，带来一批新的增强，目标是让你的日志管理体验更快、更高效、更具可扩展性
- 在 Loki 3.0 中，我们发布了 Bloom filter，这是一个非常有前景的实验性功能，用于加速「大海捞针」式查询

**行文脉络**

- 通过 Bloom filter 加速查询
- 如何使用查询加速
- 如何升级
- 今天就开始用 Loki 3.3

*（本段由正文结构与核心要点自动整理。）*
