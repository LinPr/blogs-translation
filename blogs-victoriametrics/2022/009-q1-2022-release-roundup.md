# 2022 年 Q1 版本汇总：发布 VictoriaMetrics v1.76 及更多内容

> 原文标题：Q1/2022 Release Roundup: Announcing VictoriaMetrics v1.76 & More
> 原文链接：https://victoriametrics.com/blog/q1-2022-release-roundup/
> 发布日期：2022-04-08

---


## 核心要点

- VictoriaMetrics 组件的 arm64 构建性能提升最高 15%
- 6 个版本共 23 位贡献者
- 从这个版本开始，VictoriaMetrics 组件的 arm64 构建性能提升最高 15%！
- 扩展对 PromQL @ modifier 的支持（Prometheus 从 v2.33.0 起默认启用）
- 多级 downsampling（2021 年最受期待的 Vicky 特性）

## 导读

从年初开始，我们的团队一直忙于与 VictoriaMetrics 用户的开源社区以及我们的客户协作，不断改进和打磨 Vicky！（全文分 7 个小节展开。）

---

感谢每一位提供反馈、提出问题、提交特性请求和 bug 报告的人。

我们每 3–4 周发布一个新版本，有时更频繁，以确保用户社区和客户能尽快受益于用户与客户所要求的新特性与改进。

我们会在 GitHub 上为每个新版本发布 release note，今后也将每季度发布一篇版本汇总博客，概述过去三个月发布的版本。

这是我们的第一篇版本汇总博客，过去一个季度的 VictoriaMetrics 有不少出色的新增内容，包括：

- 6 个新版本
- 54 个新特性
- 36 个 bug 修复
- 6 个版本共 23 位贡献者
- 332 次提交

## 2022 年 Q1 最重要的特性

> 💡 **译注**：多级 downsampling（multi-level downsampling）指 VictoriaMetrics 在保留原始数据的同时，按固定粒度额外生成聚合后的样本副本（例如保留最近 3 个月的原始精度数据，再叠加 5 分钟、1 小时精度的降采样副本）。查询跨度很大的 range query 会自动改走精度更低的那份数据，从而在不牺牲最近数据细节的前提下大幅降低长周期查询的 IO 与 CPU 开销——这正是企业版「历史数据无限保留、查询仍然快」的底层机制。

- 多级 downsampling（2021 年最受期待的 Vicky 特性）
- VictoriaMetrics 组件的 arm64 构建性能提升最高 15%
- 改进对高 churn 率 series（例如 Kubernetes 指标）的摄入性能
- VictoriaMetrics Cluster（企业版）：集群组件之间现支持 mTLS 通信（以及 Zero-Trust）
- Vicky 现在有了自己的内置 UI（vmui）用于绘制临时图表。试用一下，告诉我们你的想法！

## 发布 VictoriaMetrics v1.76

在这篇版本汇总博客中，我们很高兴宣布最新版本 [VictoriaMetrics v1.76.0](https://github.com/VictoriaMetrics/VictoriaMetrics/releases/tag/v1.76.0) 已可用。

#### 特性亮点包括：

- 我们在 [vmctl](https://docs.victoriametrics.com/victoriametrics/vmctl/) 中增加了校验通过[原生格式导出](https://docs.victoriametrics.com/victoriametrics/#how-to-export-data-in-native-format)所得文件的能力。参见[这些文档](https://docs.victoriametrics.com/victoriametrics/vmctl/#verifying-exported-blocks-from-victoriametrics)与[这个特性请求](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/2362)。
- [VictoriaMetrics Cluster](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/) 的新特性：在高摄入速率下，`vminsert` 与 `vmstorage` 的内存占用最多可降低 50%。
- 新增五个命令行 flag，可用于在各种 API 调用中细粒度地限制 CPU 与内存使用。

阅读 release note 了解 v1.76 新版本的全部细节：<https://github.com/VictoriaMetrics/VictoriaMetrics/releases/tag/v1.76.0>

下面是我们在 2022 年 Q1 全部版本的摘要：

## VictoriaMetrics v1.75.0 —— 发布于 2022 年 3 月 30 日

#### 特性亮点包括：

- [VictoriaMetrics Cluster](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/)（企业版）：集群组件之间现支持 mTLS 通信（以及 Zero-Trust）——这通常只在企业环境中需要。详见[这些文档](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#mtls-protection)与[这个特性请求](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/550)。
- 正确释放以下缓存中被删除条目所占用的内存：`indexdb/dataBlocks`、`indexdb/indexBlocks`、`storage/indexBlocks`。这应能缓解从 v1.73.0 开始出现的内存占用升高。更多信息见[这个](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/2242)与[这个](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/2007) issue。
- [vmalert](https://docs.victoriametrics.com/victoriametrics/vmalert/)：为 `-datasource.url`、`-notifier.url` 与 `-remoteRead.url` 增加 OAuth2 支持。参见[这里](https://docs.victoriametrics.com/victoriametrics/vmalert/#flags)名字中带 `oauth2` 的相应命令行 flag。
  - 并且可以通过 `-notifier.bearerToken` 与 `-notifier.bearerTokenFile` 命令行 flag，为 `-notifier.url` 使用 Bearer Token。参见[这个 issue](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/1824)。

下图示意这些 flag 在 vmalert 数据流中的位置：

```
                   ┌──────────────────────────────────────────┐
                   │                vmalert                   │
                   │                                          │
   ┌──────────┐    │  ┌──────────────┐   ┌────────────────┐   │    ┌──────────┐
   │ 数据源   │◀───┼──│ -datasource  │   │  rule 求值     │   │    │ 告警通知 │
   │ (VM/Prom)│    │  │  .url        │──▶│  (MetricsQL)   │   ├───▶│ 接收端   │
   └──────────┘    │  │  + OAuth2    │   └────────────────┘   │    │ +OAuth2  │
                   │  └──────────────┘                        │    │ +Bearer  │
                   │                                          │    └──────────┘
                   │  ┌──────────────┐                        │
                   │  │ -remoteRead  │──▶ 远端读（回填/调试）  │
                   │  │  .url+OAuth2 │                        │
                   │  └──────────────┘                        │
                   └──────────────────────────────────────────┘
```

## VictoriaMetrics v1.74.0 —— 发布于 2022 年 3 月 3 日

#### 特性亮点包括：

- 通过 `if` 过滤器支持条件式 relabeling
- 改进注册新 time series 时的性能。参见[这个 issue](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/2247)。感谢 @ahfuzhang
- 如何从 vmagent 向 Kafka 推送数据：在把多个 tenant 的数据推送到 #Kafka 时复用 Kafka 客户端。详见：<https://docs.victoriametrics.com/victoriametrics/integrations/kafka/#writing-metrics>

## VictoriaMetrics v1.73.1 —— 发布于 2022 年 2 月 22 日

#### 特性亮点包括：

- 允许覆盖以下内存缓存（通常占用内存最多）的默认上限：
  - `storage/tsid` —— 该缓存在数据摄入阶段加速按 `metric_name{labels...}` 查找内部 metric id。缓存大小可通过 `-storage.cacheSizeStorageTSID` 命令行 flag 调整。
  - `indexdb/dataBlocks` —— 该缓存加速在 `<-storageDataPath>/indexdb` 文件中的数据查找。缓存大小可通过 `-storage.cacheSizeIndexDBDataBlocks` 命令行 flag 调整。
  - `indexdb/indexBlocks` —— 该缓存加速在 `<-storageDataPath>/indexdb` 文件中的索引查找。缓存大小可通过 `-storage.cacheSizeIndexDBIndexBlocks` 命令行 flag 调整。另见[缓存调优文档](https://docs.victoriametrics.com/victoriametrics/#cache-tuning)。参见[这个 issue](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/1940)。
- 新增 `-influxDBLabel` 命令行 flag，用于覆盖[通过 InfluxDB line protocol 导入 VictoriaMetrics](https://docs.victoriametrics.com/victoriametrics/integrations/influxdb/#influxdb-compatible-agents-such-as-telegraf) 的数据中 db label 的名称。感谢 [@johnatannvmd](https://github.com/johnatannvmd) 提交 pull request。
- 在[InfluxDB 写请求](https://docs.victoriametrics.com/victoriametrics/integrations/influxdb/#influxdb-compatible-agents-such-as-telegraf)的响应中返回 `X-Influxdb-Version` HTTP header。某些 InfluxDB 客户端需要它。参见[这条评论](https://github.com/ntop/ntopng/issues/5449#issuecomment-1005347597)与[这个 issue](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/2209)。

## VictoriaMetrics v1.73.0 —— 发布于 2022 年 2 月 14 日

除了其他内容，我们现在还在 release note 中发布 MacOS amd64 与 MacOS arm64（也就是 MacBook M1）的 VictoriaMetrics 二进制。

从这个版本开始，VictoriaMetrics 组件的 arm64 构建性能提升最高 15%！

#### 特性亮点包括：

进一步亮点包括：

- 降低每 `-retentionPeriod` 发生一次 `indexdb` 轮转时的 CPU 与磁盘 IO 占用。参见[这个 issue](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/1401)。
- [VictoriaMetrics Cluster](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/)：为 `vminsert` 新增 `-dropSamplesOnOverload` 命令行 flag。若设置该 flag，则当目标 `vmstorage` 临时不可用或跟不上摄入速率时，`vminsert` 会丢弃入向数据。被丢弃的行数可以通过 `vminsert` 上的 `vm_rpc_rows_dropped_on_overload_total` 指标[监控](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/#monitoring)。
- [VictoriaMetrics Cluster](https://docs.victoriametrics.com/victoriametrics/cluster-victoriametrics/)：改进重路由逻辑，当部分 `vmstorage` 节点临时不可用或接受数据的速度慢于其他节点时，能更均匀地重路由入向数据。同时显著减少 `vminsert` 以 `-disableRerouting=false` 命令行 flag 运行时可能出现的重路由风暴。这应有助于以下 issue：[一](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/1337)、[二](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/1165)、[三](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/1054)、[四](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/791)、[五](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/1544)。
- [MetricsQL](https://docs.victoriametrics.com/metricsql/)：让[label 过滤器下推优化](https://utcc.utoronto.ca/~cks/space/blog/sysadmin/PrometheusLabelNonOptimization)覆盖更多场景。这应提升实际查询的平均性能。
- [MetricsQL](https://docs.victoriametrics.com/metricsql/)：优化与 `*_info labels` 的 join。例如：`kube_pod_created{namespace="prod"} * on (uid) group_left(node) kube_pod_info` 现在会在为 `*` 右侧选择 series 之前，自动为 `kube_pod_info` 的 `uid` label 添加所需过滤条件。这可节省 CPU、RAM 与磁盘 IO 资源。关于 `*_info` labels 的细节见[这篇文章](https://www.robustperception.io/exposing-the-software-version-to-prometheus)。参见[这个 issue](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/1827)。

## VictoriaMetrics v1.72.0 —— 发布于 2022 年 1 月 18 日

#### 特性亮点：

- 扩展对 PromQL `@` modifier 的支持（Prometheus 从 v2.33.0 起默认启用）
  - 它可以包含任意表达式
  - 它可以放在查询中的任何位置
- 在计算任意 [MetricsQL](https://docs.victoriametrics.com/metricsql/) 与 PromQL 函数时保留原始 metric name。例如 `rate(foo) keep_metric_names`。
- 根据用户请求改进 vmui 的用户体验（谢谢！）

另外提醒一下 v1.71.0 版本的一些特性亮点：

- 多级 downsampling（2021 年最受期待的 Vicky 特性）
- 可以在 vmui 中的同一张图上比较两个查询
- vmagent 可以从 http 与 https URL 读取配置

以上就是我们 2022 年初的版本汇总！

你可以在以下地址找到全部 release note：<https://github.com/VictoriaMetrics/VictoriaMetrics/releases>

如果你需要支持，请访问我们的支持页面：[https://victoriametrics.com/support/](https://victoriametrics.com/support/)

如果你有兴趣进一步了解我们的企业版产品，请访问：[https://victoriametrics.com/products/enterprise/](https://victoriametrics.com/products/enterprise/)

---

## 总结

**关键结论**

- VictoriaMetrics 组件的 arm64 构建性能提升最高 15%
- 6 个版本共 23 位贡献者
- 从这个版本开始，VictoriaMetrics 组件的 arm64 构建性能提升最高 15%！

**行文脉络**

- 2022 年 Q1 最重要的特性
- 发布 VictoriaMetrics v1.76
- VictoriaMetrics v1.75.0 —— 发布于 2022 年 3 月 30 日
- VictoriaMetrics v1.74.0 —— 发布于 2022 年 3 月 3 日
- VictoriaMetrics v1.73.1 —— 发布于 2022 年 2 月 22 日
- VictoriaMetrics v1.73.0 —— 发布于 2022 年 2 月 14 日
- VictoriaMetrics v1.72.0 —— 发布于 2022 年 1 月 18 日

*（本段由正文结构与核心要点自动整理。）*
