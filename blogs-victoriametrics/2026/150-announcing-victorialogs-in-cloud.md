# VictoriaMetrics Cloud 正式上线 VictoriaLogs：快速、高性价比的日志管理来了

> 原文标题：VictoriaLogs in VictoriaMetrics Cloud: Fast, Cost-Effective Log Management is Here
> 原文链接：https://victoriametrics.com/blog/announcing-victorialogs-in-cloud/
> 发布日期：2026-02-10

---


## 核心要点

- 而且就是这么简单：要取出过去一小时内带错误的 k8s 日志并按时间排序，只需
- 1. 注册之后，你就可以直接 2. 部署 VictoriaLogs 实例
- 几秒之后一切就绪，你便可以 3. 发送数据，方式与今天的 VictoriaMetrics 实例完全一致
- 如果你一直在跟我们的季度更新，就会知道我们为这次发布已经筹备了一段时间
- UI 在每一步都帮你：自动补全建议与查询美化（query prettification），让复杂查询既好写又好懂

## 导读

是的，你没看错：**VictoriaLogs 现在在 VictoriaMetrics Cloud 上正式可用（Generally Available）了**！（全文分 4 个小节展开。）

---

我们相信，这是我们在交付用户期待之物的道路上的一座重要里程碑：一套完整、托管的可观测性解决方案。

如果你一直在跟我们的季度更新，就会知道我们为这次发布已经筹备了一段时间。几周前的最近一次更新中，我们已经[宣布准备就绪](https://victoriametrics.com/blog/q4-2025-whats-new-victoriametrics-cloud/)，今天我们正式官宣。

你可能有大量疑问，而我们认为回答它们的最好方式就是亲手试一试 —— [注册](https://console.victoriametrics.cloud/signUp)即可获得一个月免费试用，无需绑定信用卡。

或者，你也可以[联系我们](https://victoriametrics.com/contact-us/)了解更多信息……又或者，就继续往下读吧！

## 里面有什么？

说白了：VictoriaLogs 就在几次点击之外。如果你还不太了解，你会发现 VictoriaLogs 与让 VictoriaMetrics 大受欢迎的哲学一脉相承：**性能、成本效率与易用性**。在 VictoriaMetrics Cloud 里，我们想再往前走一步：让你在几秒内就部署并开始使用一套完全托管的环境，而降级升级、基础设施、备份这些乏味的差事都交给我们，你只管专注在真正重要的事情上。

### 探索日志

VictoriaLogs 部署跑起来之后，探索日志就很简单了。在 **Explore** 区域你可以找到一眼看懂日志所需的一切：把日志随时间的分布可视化，按 [stream](https://docs.victoriametrics.com/victorialogs/keyconcepts/#stream-fields) 对日志分组，并立刻发现噪声大或异常的字段。

最棒的是？UI 在每一步都帮你：**自动补全建议**与**查询美化（query prettification）**，让复杂查询既好写又好懂。你的**查询历史会自动保存**（含收藏），所以你可以快速回到最重要的那些查询 —— 或者那条你当时觉得很有用、现在却怎么也想不起来的查询。

### 一览全局

`Overview` 页面给你的日志数据一个鸟瞰视图，展示总日志量、速率与 cardinality 等统计信息。`Names` 与 `Values` 两张表让你下钻到字段名与其取值，快速识别模式与离群点。点击任意名称或取值会自动过滤视图，让探索式分析顺畅自然。

### LogsQL

VictoriaLogs 的查询由 **[LogsQL](https://docs.victoriametrics.com/victorialogs/logsql/)** 语言驱动，这门语言专为日志分析设计。用 LogsQL，你可以随心地过滤、变换与聚合日志。

完整的[文档](https://docs.victoriametrics.com/victoriametrics-cloud/exploring-data/exploring-victorialogs/)列出了全部能力，包括如何把 [Loki 查询转成 LogsQL](https://docs.victoriametrics.com/victorialogs/logql-to-logsql/) 或把 [SQL 转成 LogsQL](https://docs.victoriametrics.com/victorialogs/sql-to-logsql/)。想动手学，可以看 [LogsQL 示例](https://docs.victoriametrics.com/victorialogs/logsql-examples/)与 [LogsQL 教程](https://docs.victoriametrics.com/victorialogs/logsql/#logsql-tutorial)，把日志数据的潜力充分释放出来。

而且就是这么简单：要取出过去一小时内带错误的 k8s 日志并按时间排序，只需：

```
error kubernetes _time:1h | sort by (_time)
```

## 那么……我怎么开始？

直接上手吧！这里不再重复[快速开始](https://docs.victoriametrics.com/victoriametrics-cloud/get-started/quickstart/)的内容，但整个流程可以概括为三步：

1. [注册](https://console.victoriametrics.cloud/signUp)之后，你就可以直接
2. [部署](https://docs.victoriametrics.com/victoriametrics-cloud/get-started/quickstart/#creating-deployments) VictoriaLogs 实例。几秒之后一切就绪，你便可以
3. [发送数据](https://docs.victoriametrics.com/victoriametrics-cloud/get-started/quickstart/#start-writing-and-reading-data)，方式与今天的 VictoriaMetrics 实例完全一致。

不过保险起见，我们把后两步再展开讲讲。

下图示意从注册到看到仪表盘的完整路径：

```
┌────────────────────────────────────────────┐
│ ① 注册（无需信用卡，1 个月试用）           │
│ ② 部署：Region / Capacity Tier / Retention │
│ ③ 发送：Access Token + OTLP 或 integrations│
│ ④ 分析：Explore / Overview / LogsQL        │
│ ⑤ 集成：Grafana / Perses 仪表盘            │
└────────────────────────────────────────────┘

 托管侧替你完成：升级（upgrade）· 基础设施（infra）
                 · 备份（backup）· 高可用与容量
```

### 部署

打开创建页面（即 <https://console.victoriametrics.cloud/deployments/create#logs>），在这里你可以选择：

- 实例运行的 **Region**
- 要部署的[**容量档位（Capacity Tier）**](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/victorialogs-tiers/)
- 用于保存数据的 **Retention** 与 **Storage**

不确定该选哪个档位或 retention？

我们把一部分测试结果发布在了[文档里](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/victorialogs-tiers/#victorialogs-capacity-tiers)。你也可以在[这份 FAQ](https://docs.victoriametrics.com/victorialogs/faq/#how-to-estimate-the-needed-compute-resources-for-the-given-workload) 中了解如何估算工作负载所需的计算资源（含存储）。

### 发送

部署就绪后，我们需要一个 [Access Token](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/access-tokens/) 才能向部署写入数据。我们推荐直接使用可复制粘贴的[集成](https://console.victoriametrics.cloud/integrations/)，在[文档](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/)里也能找到。但如果你想要一个示例：OpenTelemetry collector 集成只需加上 [bearertokenauth extension](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/extension/bearertokenauthextension/README.md)，并把它插到 [otlphttp exporter](https://github.com/open-telemetry/opentelemetry-collector/blob/main/exporter/otlphttpexporter/README.md) 里，像这样：

```
config:
  extensions:
    # We are using the token directly, but a filename may also be provided
    # This is used to authenticate with VictoriaMetrics Cloud, and
    # needs to be included in the otlp exporter (see below).
    bearertokenauth:
      scheme: "Bearer"
      token: <MY_TOKEN>
    # ...other extensions go here.

  exporters:
    # Here we define the VictoriaMetrics Cloud endpoint, with auth included.
    otlphttp/cloud:
      logs_endpoint: https://<MY_VMCLOUD_ENDPOINT>/insert/opentelemetry/v1/logs
      auth:
        authenticator: bearertokenauth
    # ...other exporters go here

  service:
    extensions: [bearertokenauth, health_check]
    pipelines:
      # Basic pipeline to collect metrics and send them to VictoriaMetrics Cloud.
      logs:
        receivers: [otlp]
        processors: []
        exporters: [otlphttp/cloud]
      # ...more pipelines go here.
```

### 分析

现在该去看看我们到底在发什么了。为此我举个实例。我再往前走了一步，在 OpenTelemetry exporter 配置里加上下面这段，让 [stream](https://docs.victoriametrics.com/victorialogs/keyconcepts/#stream-fields) 按容器分组：

```
  otlphttp/victorialogs:
    headers:
      VL-Msg-Field: object.note
      VL-Stream-Fields: object.regarding.fieldPath,k8s.container.name
    logs_endpoint: http://vl-svc:9428/insert/opentelemetry/v1/logs
```

这样我就告诉 VictoriaLogs：把来自同一个容器的日志归到一起。现在我可以去 [Explore 区域](https://docs.victoriametrics.com/victoriametrics-cloud/exploring-data/exploring-victorialogs/)，在 `Overview` 标签页里查看每个容器各有多少日志，连同命中数与占比统计，以及**正在使用的查询**：

我也可以切到 `Query` 标签页，用同样的查询，或者在我编写时依靠**自动补全**来做临时分析：

### 集成

VictoriaMetrics Cloud 可以轻松与数据可视化工具集成，例如 [Grafana](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/grafana/) 或 [Perses](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/perses/)。

例如，用只读 Access Token 配置好 [VictoriaLogs Plugin for Grafana](https://docs.victoriametrics.com/victorialogs/integrations/grafana/#victorialogs-datasource-for-grafana) 之后，一个 `range query` 就能帮我们在仪表盘里实时看到某台服务器收到的 GET 查询的演变：

```
GET | stats by (_stream) count() hits | sort by (hits) desc limit 5
```

它会生成类似这样的可视化：

### 开始吧！

现在你已经具备开始所需的一切。你可以开始降低成本、缩短排障时间了。当然，也欢迎[告诉我们你的反馈](https://forms.gle/ruJq1uG1rstPuENr6)。别害羞！

> 💡 **译注**：文中 `VL-Stream-Fields`、`VL-Msg-Field` 这类 HTTP header 是 VictoriaLogs 的「写入期约定」：它在**数据入口**就把指定字段提升为 stream 字段或消息体字段。之所以重要，是因为 `stream` 字段决定了数据的物理分组（类似 Loki 的 label），直接影响 cardinality 与查询效率 —— 选错字段会造成 series 爆炸。这也是为什么示例里刻意用 `k8s.container.name` 这种低基数（low cardinality）字段。

## 特别感谢我们的 Beta 社区

我们不想在结尾前不留一点篇幅来**感谢所有参与封闭 beta 计划的同学**。你们的反馈、bug 报告、特性请求与真实使用场景，在塑造 VictoriaMetrics Cloud 版 VictoriaLogs 的过程中起到了关键作用。从帮我们打磨 UI，到压测集成、把性能推到极限，你们以无数种方式让这个产品变得更好。

同样特别感谢那些填写反馈问卷、分享使用场景的用户。你们的输入直接影响了我们的路线图，从档位设计到集成优先级。没有你们，我们做不到这些。❤️

## 下一步

这是今年一个非常好的开局。但这只是开始。正如本文开头所说：这只是我们可观测性之旅上的又一座里程碑。我们已经迫不及待想告诉你更多正在酝酿的东西。敬请期待！

---

## 总结

**关键结论**

- 而且就是这么简单：要取出过去一小时内带错误的 k8s 日志并按时间排序，只需
- 1. 注册之后，你就可以直接 2. 部署 VictoriaLogs 实例
- 几秒之后一切就绪，你便可以 3. 发送数据，方式与今天的 VictoriaMetrics 实例完全一致

**行文脉络**

- 里面有什么？
- 那么……我怎么开始？
- 特别感谢我们的 Beta 社区
- 下一步

*（本段由正文结构与核心要点自动整理。）*
