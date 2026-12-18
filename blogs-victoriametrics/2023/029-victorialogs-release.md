# 发布 VictoriaLogs，VictoriaMetrics 从监控走向可观测性

> 原文标题：VictoriaMetrics bolsters move from monitoring to observability with VictoriaLogs release
> 原文链接：https://victoriametrics.com/blog/victorialogs-release/
> 发布日期：2023-06-22

---


## 核心要点

- 在生产负载下，所需磁盘空间与内存最多比 ElasticSearch 少 10x
- 今天即可试用，2023 年夏季正式可用（GA）
- 这使内部与外部团队都能降低宕机带来的即时与长期业务风险、平滑产品更新，并提升客户体验
- 当今市场上许多现有日志方案，只能给 IT 专业人员提供一个观察数据库与集群实时运行的有限窗口
- VictoriaLogs 还显著提升了系统的可观测性，帮助企业识别与分析数据库性能问题、调试它们并预测未来行为

## 导读

在生产负载下，所需磁盘空间与内存最多比 ElasticSearch 少 10x；今天即可试用，2023 年夏季正式可用（GA）；这使内部与外部团队都能降低宕机带来的即时与长期业务风险、平滑产品更新，并提升客户体验。全文分 6 个小节展开。

---

## **新的可扩展开源方案，简化用户与企业的日志复杂度**

今天我们很高兴地宣布我们的新开源可扩展日志方案 [VictoriaLogs](https://victoriametrics.com/products/victorialogs)，它帮助用户与企业把当前的应用程序监控扩展为更具战略意义的、企业范围的「全系统状态」可观测性。

当今市场上许多现有日志方案，只能给 IT 专业人员提供一个观察数据库与集群实时运行的有限窗口。

随着运维在全球范围扩大、复杂度上升，这些早期世代的监控方案已无法提供所需的「既细粒度又简化」的视角——而这正是准确观察 time series 数据如何近乎实时地影响业务表现所必需的。

[VictoriaLogs](https://victoriametrics.com/products/victorialogs) 由曾在 Google 与 Lyft 工作过的工程师打造，解决了这个问题。

它建立在自 VictoriaMetrics 创立以来一直坚持的同一套原则之上：简单、可靠、成本高效。

## **VictoriaLogs 的关键亮点**

- 在生产负载下，所需磁盘空间与内存最多比 ElasticSearch 少 10x
- 比 ElasticSearch 与 Grafana Loki 更易配置与运维
- [LogsQL](https://victoriametrics.com/products/logsql)：一门简单却强大的查询语言

[](https://victoriametrics.com/blog/victorialogs-release/image1.webp)

关于该 benchmark 的细节，请查看：

<https://github.com/VictoriaMetrics/VictoriaLogs/tree/master/deployment/logs-benchmark>

> 💡 **译注**：「日志系统」与「指标系统」在数据模型上有一个根本差异，理解它才能理解 LogsQL 的设计取向。日志是**半结构化文本**，每条记录字段可能各不相同、内容长度不定，且通常按时间顺序追加；因此日志系统的核心矛盾是「写入吞吐 + 全文检索速度 + 存储成本」三者之间的权衡。Elasticsearch 靠倒排索引换取检索速度，代价是索引本身往往比原始日志更大；Loki 只索引 label 不索引内容，存储便宜但全文检索要扫描 chunk；VictoriaLogs 则试图把「按字段建索引」和「列式压缩存储」结合起来，在原文字段上建轻量索引，从而同时压低存储与提升检索速度。LogsQL 的语法风格也与 MetricsQL/LogQL 有明显渊源，熟悉 PromQL 的人能很快上手。

## **开源 Benchmark**

别只听我们说——把 VictoriaLogs 预览版与现有方案一起跑在生产上，比较它们的资源占用，并分享你的经验。

我们发布了一套开源 benchmark，让你可以做到这一点。

在这里试一试，并告诉我们你的结果：<https://github.com/VictoriaMetrics/VictoriaLogs/tree/master/deployment/logs-benchmark>

## **高效、易用的监控，带来更好的可观测性**

[VictoriaLogs](https://victoriametrics.com/products/victorialogs) 在运行上高度高效，可处理结构化与非结构化日志，从而与用户所需的复杂大规模基础设施保持最大程度的向后兼容——无论用户来自学术还是商业领域，处于电商还是视频游戏团队。

VictoriaLogs 以易于安装与使用为设计目标，加速基础设施性能分析，并缩短复杂问题的平均修复时间——这些问题在实时 time series 环境中出现得很快，每一秒都很重要。

VictoriaLogs 还显著提升了系统的可观测性，帮助企业识别与分析数据库性能问题、调试它们并预测未来行为。这使内部与外部团队都能降低宕机带来的即时与长期业务风险、平滑产品更新，并提升客户体验。

## **更快的日志查询**

为进一步提升易用性，VictoriaMetrics 的新查询语言 [LogsQL](https://victoriametrics.com/products/logsql) 是一门易用而强大的 VictoriaLogs 查询语言。它提供全文检索能力，可对数十亿条日志做任意分析查询。VictoriaLogs 接受来自现有日志 agent、流水线与 stream 的日志，把它们高效存储在一个高度优化的日志数据库中，之后可用 LogsQL 以闪电般的速度查询。

VictoriaMetrics 联合创始人 Roman Khavronenko 表示：「作为工程师，我们都太熟悉现代日志系统带来的挫败感了——它们制造了更多复杂度，而不是消除复杂度。日志存在的时间远比监控更久，所以人们很容易忘记它们对现代可观测性有多有用。我们已经成功打造了一个简单易用、易于扩展的监控方案，转向日志是自然而然的下一步。[VictoriaLogs](https://victoriametrics.com/products/victorialogs) 为承压的团队提供了对复杂系统及其交互的更强可观测性。它非常适合需要快速识别数据离群点与异常，或识别站点可靠性与可用性的团队。」

VictoriaLogs 非常适合需要为公司或团队整体提供日志解决方案的 SRE、DevOps 与系统工程师。

今天即可试用，2023 年夏季正式可用（GA）。

随着时间推移，它将接受来自 FluentBit、Promtail 与 Logstash 的数据，并适合运行在 Kubernetes、Docker、云、边缘或裸金属上。

下图示意 VictoriaLogs 在日志流水线中的位置：

```
   ┌────────────────┐   ┌────────────────┐   ┌────────────────┐
   │   FluentBit    │   │    Promtail    │   │    Logstash    │
   └───────┬────────┘   └───────┬────────┘   └───────┬────────┘
           │                    │                    │
           └────────────────────┼────────────────────┘
                                │ 推送日志
                                ▼
   ┌──────────────────────────────────────────────────────────────┐
   │                        VictoriaLogs                          │
   │  ┌──────────────────┐   ┌────────────────┐   ┌────────────┐  │
   │  │ 接收 / 解析      │──▶│ 高度优化的     │──▶│ LogsQL     │  │
   │  │ 结构化+非结构化  │   │ 日志数据库     │   │ 全文检索   │  │
   │  └──────────────────┘   └────────────────┘   └─────┬──────┘  │
   └─────────────────────────────────────────────────────┼────────┘
                                                         │
                                                         ▼
                                    ┌────────────────────────────────┐
                                    │ Grafana / vmui 查看与分析      │
                                    └────────────────────────────────┘

   对比物料消耗（官方 benchmark，生产类负载）：
   ┌──────────────────┬──────────────────┬──────────────────┐
   │                  │ 磁盘空间         │ 内存             │
   ├──────────────────┼──────────────────┼──────────────────┤
   │ ElasticSearch    │ 基准 1x          │ 基准 1x          │
   │ VictoriaLogs     │ 最多省 10x       │ 最多省 10x       │
   └──────────────────┴──────────────────┴──────────────────┘
```

## **相关资源**

- [VictoriaLogs 产品页](https://victoriametrics.com/products/victorialogs)
- [LogsQL 页面](https://victoriametrics.com/products/logsql)
- [GitHub 上的 VictoriaLogs 与 LogsQL](https://github.com/VictoriaMetrics/VictoriaMetrics)
- [VictoriaLogs 与 LogsQL 文档](https://docs.victoriametrics.com/victorialogs/)
- [开源 benchmark](https://github.com/VictoriaMetrics/VictoriaLogs/tree/master/deployment/logs-benchmark)

---

## 总结

**关键结论**

- 在生产负载下，所需磁盘空间与内存最多比 ElasticSearch 少 10x
- 今天即可试用，2023 年夏季正式可用（GA）
- 这使内部与外部团队都能降低宕机带来的即时与长期业务风险、平滑产品更新，并提升客户体验

**行文脉络**

- **新的可扩展开源方案，简化用户与企业的日志复杂度**
- **VictoriaLogs 的关键亮点**
- **开源 Benchmark**
- **高效、易用的监控，带来更好的可观测性**
- **更快的日志查询**
- **相关资源**

*（本段由正文结构与核心要点自动整理。）*
