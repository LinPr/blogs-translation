# VictoriaMetrics 2021 年有哪些新东西？

> 原文标题：What's new in VictoriaMetrics 2021?
> 原文链接：https://victoriametrics.com/blog/features-roundup-2021/
> 发布日期：2022-01-07

---


## 核心要点

- 2021 年期间 VictoriaMetrics 发布了 20 多个新版本，完整 changelog 见此页
- label_graphite_group(q, groupNum1, …, groupNumN) 函数，可以从 Graphite 指标名中提取指定的分组。详见这些文档
- 因此我们在 2021 年初为 VictoriaMetrics 增加了对 Graphite 查询语言的支持——详见这些文档
- 此外，2021 年我们还为 VictoriaMetrics 引入了以下 Graphite 相关特性
- 改进 vmagent 对 Kubernetes、EC2、GCE 与 Consul 的服务发现

## 导读

2021 年已经结束，是时候回顾 VictoriaMetrics 在过去一年中获得的变化了。2021 年的第一个版本是 [v1.52.0](https://docs.victoriametrics.com/victoriametrics/changelog/#v1520)，最后一个版本是 [v1.71.0](https://docs.victoriametrics.com/victoriametrics/changelog/#v1710)。2021 年期间 VictoriaMetrics 发布了 20 多个新版本，完整 changelog 见[此页](https://docs.victoriametrics.com/victoriametrics/changelog/)。我们来看看其中最有趣的改动。（全文分 9 个小节展开。）

---

## 查询 Graphite 数据

VictoriaMetrics 从 2019 年起就能接收 Graphite 数据——参见[这些文档](https://docs.victoriametrics.com/victoriametrics/integrations/graphite/#ingesting)。相比默认的 Graphite 数据库 [Whisper](https://graphite.readthedocs.io/en/latest/whisper.html)，它对摄入的 Graphite 数据占用磁盘空间小得多，磁盘 IO 也低得多。摄入的 Graphite 数据可以通过 [MetricsQL](https://docs.victoriametrics.com/metricsql/)——一种兼容 PromQL 的查询语言——来查询。

> 💡 **译注**：MetricsQL 是 VictoriaMetrics 对 PromQL 的扩展方言，向后兼容 PromQL（绝大多数 PromQL 查询可直接使用），并额外提供 `rollup_*` 系列函数、自动处理 `rate()` 的 lookbehind 窗口、`WITH` 表达式模板、`label_graphite_group` 等扩展能力。因此「兼容 PromQL」并不等于「与 Prometheus 完全一致」。

MetricsQL 与 PromQL 都是[强大的查询语言](https://valyala.medium.com/promql-tutorial-for-beginners-9ab455142085)，但 Graphite 用户希望能直接从 VictoriaMetrics 使用 Graphite 查询语言，这样可以无缝从 Graphite 迁移到 VictoriaMetrics，无需修改 Grafana 中的仪表盘与告警规则。因此我们在 2021 年初为 VictoriaMetrics 增加了对 Graphite 查询语言的支持——详见[这些文档](https://docs.victoriametrics.com/victoriametrics/integrations/graphite/#graphite-api-usage)。这让 VictoriaMetrics 可以作为其他 Graphite 后端的无缝替代品。

此外，2021 年我们还为 VictoriaMetrics 引入了以下 Graphite 相关特性：

- MetricsQL 中的 `__graphite__` 伪 label，可以用 [Graphite 查询路径与通配符](https://graphite.readthedocs.io/en/latest/render_api.html#paths-and-wildcards)选择指标。例如 `{__graphite__=~"dc*.{appA,appB}.host*.memory"}` 匹配 Graphite 通配符 `dc*.{appA,appB}.host*.memory` 对应的 Graphite 指标。详见[这些文档](https://docs.victoriametrics.com/victoriametrics/integrations/graphite/#selecting-graphite-metrics)。
- `label_graphite_group(q, groupNum1, …, groupNumN)` 函数，可以从 Graphite 指标名中提取指定的分组。详见[这些文档](https://docs.victoriametrics.com/metricsql/#label_graphite_group)。
- vmalert 中的 alerting rule 与 recording rule 可以使用 Graphite 查询。详见[这些文档](https://docs.victoriametrics.com/victoriametrics/vmalert/#graphite)。

## 对已存数据进行 downsampling

Downsampling 会自动减少每条 time series 存储的原始 sample 数量。由于写入磁盘的 sample 变少，这有助于降低磁盘空间占用；同时查询时扫描的 sample 也更少，因此长时间范围查询的性能也可能得到改善。VictoriaMetrics 在 2021 年获得了 downsampling 支持——详见[这些文档](https://docs.victoriametrics.com/victoriametrics/#downsampling)。

下图示意 downsampling 对存储的影响：

```
   原始数据（高精度，保留期短）             降采样后（低精度，保留期长）
   ┌────────────────────────────┐          ┌────────────────────────────┐
   │ ● ● ● ● ● ● ● ● ● ● ● ● ● ●│          │ ●       ●       ●       ●  │
   │ 每秒一个 sample            │  ──────▶ │ 每 5 分钟一个 sample       │
   │ 磁盘占用大、查询扫描多     │  降采样  │ 磁盘占用小、长周期查询更快 │
   └────────────────────────────┘          └────────────────────────────┘
              │                                        ▲
              │            retention 到期后归档         │
              └────────────────────────────────────────┘
```

## 用于数据探索与问题排查的 Web UI

VictoriaMetrics 现在支持用于数据探索与问题排查的 Web UI——参见 [vmui 文档](https://docs.victoriametrics.com/victoriametrics/#vmui)。它支持与 Prometheus 的 `/graph` Web UI 相同的查询参数，因此可以在 Grafana 中编辑图表时无缝用于查询排查。

## 兼容 Prometheus 的 staleness marker

兼容 Prometheus 的 staleness marker 修复了监控高度动态环境时的许多边界情况——这些环境中的、兼容 Prometheus 的 scrape 目标会频繁变化（例如 Kubernetes 监控）。详见[这些文档](https://docs.victoriametrics.com/victoriametrics/vmagent/#prometheus-staleness-markers)。

> 💡 **译注**：staleness marker 是 Prometheus 生态中的特殊 sample（值为 `NaN`），当某个 scrape 目标消失后，抓取端会为它的 time series 写入该标记，告诉查询端「这条 series 已不再更新」，从而让 `up`、`absent()` 等表达式得到正确结果。缺少它会导致目标下线后图表仍显示旧值。

## 针对兼容 Prometheus 目标的水平可扩展抓取

[vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 获得了把 scrape 目标分散到多个 vmagent 实例的能力。这在你需要 scrape 数万个目标时很有用：此时单个 vmagent 实例会触及可扩展性上限，解决方案就是把目标分散到多个 vmagent 实例上。现在按[这些说明](https://docs.victoriametrics.com/victoriametrics/vmagent/#scraping-big-number-of-targets)即可轻松做到。

```
                    ┌──────────────────────┐
                    │  目标发现（SD 配置） │
                    └───────────┬──────────┘
                                │ 分片
        ┌───────────────┬───────┴───────┬───────────────┐
        │               │               │               │
   ┌────▼─────┐    ┌────▼─────┐    ┌────▼─────┐    ┌────▼─────┐
   │ vmagent-1│    │ vmagent-2│    │ vmagent-3│    │ vmagent-4│
   │ targets  │    │ targets  │    │ targets  │    │ targets  │
   │  1/4     │    │  1/4     │    │  1/4     │    │  1/4     │
   └────┬─────┘    └────┬─────┘    └────┬─────┘    └────┬─────┘
        │               │               │               │
        └───────────────┴───────┬───────┴───────────────┘
                                │ remote_write
                         ┌──────▼───────┐
                         │ VictoriaMetrics│
                         └──────────────┘
```

## vmalert 中 recording rule 的历史回填

[vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/) 在 2021 年获得了为 recording rule 回填历史数据的能力。详见[这些文档](https://docs.victoriametrics.com/victoriametrics/vmalert/#rules-backfilling)。

## vmctl 工具

[vmctl 工具](https://docs.victoriametrics.com/victoriametrics/vmctl/)于 2020 年在一个独立的 GitHub 项目中推出，可用于把数据从其他监控系统迁移到 VictoriaMetrics。2021 年 vmctl 被移入 VictoriaMetrics 主仓库，因此它与其他 VictoriaMetrics 组件一起发布。详见 [vmctl 文档](https://docs.victoriametrics.com/victoriametrics/vmctl/)。

多亏了 [John Seekins](https://github.com/johnseekins)，vmctl 在 2021 年获得了[从 OpenTSDB 迁移数据到 VictoriaMetrics](https://docs.victoriametrics.com/victoriametrics/vmctl/opentsdb/) 的能力。

## 其他有趣的特性

2021 年 VictoriaMetrics 还获得了许多其他特性。下面是最有趣的一部分：

- VictoriaMetrics 的[全部企业版组件](https://victoriametrics.com/products/enterprise/)都可以从 [releases 页面](https://github.com/VictoriaMetrics/VictoriaMetrics/releases)与 [DockerHub](https://hub.docker.com/u/victoriametrics) 下载并试用。
- [能够接收来自 DataDog agent 与 DogStatsD 的指标](https://docs.victoriametrics.com/victoriametrics/integrations/datadog/)。
- [支持从 Kafka 读取数据、向 Kafka 写入数据](https://docs.victoriametrics.com/victoriametrics/integrations/kafka/)。
- [VictoriaMetrics 组件的官方告警规则](https://docs.victoriametrics.com/victoriametrics/#monitoring)。
- 大量用户提出的新 MetricsQL 函数——参见[这些文档](https://docs.victoriametrics.com/metricsql/#metricsql-functions)。
- 通过受支持的基于 HTTP 的数据摄入协议写入 VictoriaMetrics 时，可以为所有摄入的 sample 追加额外 label。额外 label 可通过 `extra_label` 查询参数设置。详见[这些文档](https://docs.victoriametrics.com/victoriametrics/#how-to-import-time-series-data)。
- 可以通过 `extra_label` 与 `extra_filters[]` 查询参数，为所有查询（MetricsQL 与 Graphite）添加额外的 label 过滤条件。这可用于基于 label 的多租户方案。详见[这些文档](https://docs.victoriametrics.com/victoriametrics/#prometheus-querying-api-enhancements)。
- 对 VictoriaMetrics 组件官方 Grafana 仪表盘的大量改进。参见 [VictoriaMetrics dashboards for Grafana](https://grafana.com/orgs/victoriametrics)。
- 改进 vmauth 中针对入站查询的路由规则与负载均衡。详见[这些文档](https://docs.victoriametrics.com/victoriametrics/vmauth/#auth-config)。
- vmagent、vmctl、vmauth 与 vmalert 的官方 Windows 构建版本现已发布在 [releases 页面](https://github.com/VictoriaMetrics/VictoriaMetrics/releases)。
- 改进 vmagent 对 Kubernetes、EC2、GCE 与 Consul 的服务发现。
- 为 vmagent 增加了对 Docker、DockerSwarm、DigitalOcean 以及 [http\_sd\_config](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#http_sd_config) 的、兼容 Prometheus 的服务发现。
- 降低 VictoriaMetrics 典型工作负载的内存占用并提升查询性能；降低 vmagent 的内存占用。
- VictoriaMetrics 组件的官方 ARM 与 ARM64 构建版本现已发布在 [releases 页面](https://github.com/VictoriaMetrics/VictoriaMetrics/releases)与 [DockerHub](https://hub.docker.com/u/victoriametrics)。
- 可以在 vmagent 与 VictoriaMetrics 的数据摄入阶段限制唯一 time series 的数量。参见[这里](https://docs.victoriametrics.com/victoriametrics/#cardinality-limiter)与[这里](https://docs.victoriametrics.com/victoriametrics/#cardinality-limiter)的文档。
- [vmalert 的多租户支持](https://docs.victoriametrics.com/victoriametrics/vmalert/#multitenancy)。
- [vmagent 的多租户支持](https://docs.victoriametrics.com/victoriametrics/vmagent/#multitenancy)。
- 可以用任意 label 过滤条件过滤 `/api/v1/status/tsdb` 的输出——参见[这些文档](https://docs.victoriametrics.com/victoriametrics/#tsdb-stats)。
- 改进 VictoriaMetrics 组件的日志，目标是简化问题排查。
- [能够从多个文件读取兼容 Prometheus 的 scrape 配置](https://docs.victoriametrics.com/victoriametrics/vmagent/#loading-scrape-configs-from-multiple-files)。
- 能够从 http 与 https URL 读取基于文件的配置，例如 `-promscrape.config`。
- [vmalert 中用于 alerting rule 与 recording rule 的 Web UI](https://docs.victoriametrics.com/victoriametrics/vmalert/#web)。
- 改进 relabeling——参见[这些文档](https://docs.victoriametrics.com/victoriametrics/relabeling/)。
- [能够通过 http、https 或 socks5 代理 scrape 目标](https://docs.victoriametrics.com/victoriametrics/vmagent/#scraping-targets-via-a-proxy)。
- [磁盘可用空间不足时自动切换到只读模式](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/269)。
- [改进与 PromQL 的兼容性](https://medium.com/@romanhavronenko/victoriametrics-promql-compliance-d4318203f51e)。

## 结论

感谢用户与客户，VictoriaMetrics 在 2021 年做了许多有用的改动。完整 changelog 见[这里](https://docs.victoriametrics.com/victoriametrics/changelog/)。现在或许正是按[这些说明](https://docs.victoriametrics.com/victoriametrics/#how-to-upgrade-victoriametrics)把 VictoriaMetrics 升级到更新版本的好时机。2022 年应该会带来更多新特性与改进。如果你觉得 VictoriaMetrics 缺少某些特性，请在 [VictoriaMetrics 的 GitHub 项目](https://github.com/VictoriaMetrics/VictoriaMetrics/issues)提交 feature request，或为已有的需求投票。

---

## 总结

**关键结论**

- 2021 年期间 VictoriaMetrics 发布了 20 多个新版本，完整 changelog 见此页
- label_graphite_group(q, groupNum1, …, groupNumN) 函数，可以从 Graphite 指标名中提取指定的分组。详见这些文档
- 因此我们在 2021 年初为 VictoriaMetrics 增加了对 Graphite 查询语言的支持——详见这些文档

**行文脉络**

- 查询 Graphite 数据
- 对已存数据进行 downsampling
- 用于数据探索与问题排查的 Web UI
- 兼容 Prometheus 的 staleness marker
- 针对兼容 Prometheus 目标的水平可扩展抓取
- vmalert 中 recording rule 的历史回填
- vmctl 工具
- 其他有趣的特性

*（本段由正文结构与核心要点自动整理。）*
