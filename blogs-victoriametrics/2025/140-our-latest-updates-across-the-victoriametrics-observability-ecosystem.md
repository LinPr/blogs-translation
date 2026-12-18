# VictoriaMetrics 可观测性生态的最新更新

> 原文标题：Our latest updates across the VictoriaMetrics Observability ecosystem
> 原文链接：https://victoriametrics.com/blog/our-latest-updates-across-the-victoriametrics-observability-ecosystem/
> 发布日期：2025-12-01

---


## 核心要点

- 修复了 vmauth 中的负载均衡问题（偏差从 3% 降至 0.04%）
- 说到 gRPC，Zhu Jiekun 发表了一篇文章，更详细地揭示了 VictoriaTraces 中是如何以 HTTP/2 + easyproto 的方式加入对 OTLP/gRPC 支持的
- vmctl 改进，包括支持多个 --remote-read-filter-label 标志。这有助于用更精确的过滤器缩小待迁移数据的范围
- 通过 HTTP API 删除日志支持符合 GDPR 要求的日志删除。面向数据泄露清理或监管要求这类罕见但关键的操作
- 慢查询检测VictoriaLogs 现在支持慢查询检测，会自动记录超过配置执行时间阈值的查询。这有助于排查与优化慢查询，理解哪些查询导致了长耗时或 CPU/内存占用尖峰

## 导读

我们很高兴宣布整个 VictoriaMetrics 开源产品套件的一系列更新——涵盖 VictoriaMetrics、VictoriaLogs、VictoriaTraces 以及 VictoriaMetrics Kubernetes Operator。这些改进带来更好的性能、更强的安全能力、更完善的元数据可见性，以及在大规模运行可观测性时更顺畅的体验。（全文分 5 个小节展开。）

---

## VictoriaMetrics v1.130.0 与 v1.129.0 —— 元数据、性能与兼容性改进

最新的 VictoriaMetrics 版本为其部分核心组件带来了重大增强：vmagent、vmalert、vmctl 以及相关工具集。

[**v1.130.0**](https://docs.victoriametrics.com/victoriametrics/changelog/#v11300) **中的新内容**：

- **Metric 元数据支持（Prometheus 兼容 API）**VictoriaMetrics 现在可以通过 vmsingle 或 vmagent 抓取并存储元数据，并通过 `/api/v1/metadata` 暴露。在 vmsingle、vmagent 与 vminsert 上用 `-enableMetadata=true` 启用。
- **Kubernetes 目标的 namespace 元数据**vmagent 现在可以为发现的 pods、services、endpoints 等附加 namespace 元数据，从而支持更丰富的过滤与发现规则。
- [**VMUI**](https://docs.victoriametrics.com/victoriametrics/#vmui) **改进**VictoriaMetrics UI 现在更快、更直观。
- [**vmalert**](https://docs.victoriametrics.com/victoriametrics/vmalert/) **的告警模板行为更佳**模板错误现在会作为 annotation 值呈现，而告警仍会继续生成，这与 Prometheus 的行为一致。

[**v1.129.0**](https://docs.victoriametrics.com/victoriametrics/changelog/#v11290) **的亮点**：

- **vmalert**
  - 间隔很长的 group 启动更快。
  - 新增 `now` 模板函数，便于做时间计算。
  - 支持按 notifier 配置 `alert_relabel_configs`。
  - 修复了 UI 搜索与 annotation 中的 HTML 格式问题。
- **vmctl** 改进，包括支持多个 `--remote-read-filter-label` 标志。这有助于用更精确的过滤器缩小待迁移数据的范围。
- 改进了 vmagent 中[流式聚合（stream aggregation）](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/)在配置多条规则时的性能。push 操作现在可以利用所有 CPU 核心。
- 修复了 vmauth 中的负载均衡问题（偏差从 3% 降至 0.04%）。
- 新增面向 Linux 的 s390x 构建。
- 新增 `/remotewrite-*` 端点，用于检查 relabel 配置。

## VictoriaLogs v1.38.0 —— 安全与运维洞察增强

**新特性**

- [**通过 HTTP API 删除日志**](https://docs.victoriametrics.com/victorialogs/#how-to-delete-logs)支持符合 GDPR 要求的日志删除。面向数据泄露清理或监管要求这类罕见但关键的操作。
- **按查询对敏感字段做脱敏（redaction）**平台所有者可以对某些用户隐藏特定字段（邮箱、凭据、SSN 等），而授权用户仍能看到完整数据——这对托管平台与多租户部署至关重要。
- **慢查询检测**[**VictoriaLogs**](https://victoriametrics.com/products/victorialogs/) 现在支持慢查询检测，会自动记录超过配置执行时间阈值的查询。这有助于排查与优化慢查询，理解哪些查询导致了长耗时或 CPU/内存占用尖峰。

查看本次发布的完整 [Changelog](https://docs.victoriametrics.com/victorialogs/changelog/#v1380)！

下图示意 VictoriaLogs 这三项新能力的调用位置：

```
  查询请求 ──▶ vlselect
                │
                ├─▶ 执行时间 > 阈值 ──▶ 记录慢查询日志
                │
                ├─▶ 按用户/租户应用字段脱敏 ──▶ 返回裁剪后的结果
                │
                └─▶ 正常返回

  管理请求 ──▶ HTTP API 删除日志 ──▶ 按条件移除已存储日志
                （GDPR / 数据泄露清理 / 监管要求）
```

## VictoriaTraces v0.5.0 —— 追踪管道的 OTLP/gRPC 支持

VictoriaTraces 现在与现代追踪基础设施的兼容性更好。

**关键特性**

- **单机与集群部署均支持 OTLP/gRPC 摄入**
  需要在 VictoriaTraces 或 vtinsert 上指定 `-otlpGRPCListenAddr`。这简化了从 OpenTelemetry SDK 与 collector 的摄入。

[这次更新](https://docs.victoriametrics.com/victoriatraces/changelog/#v050)让那些正在标准化到 OpenTelemetry 的团队更容易采用 VictoriaTraces。

说到 gRPC，Zhu Jiekun [发表了一篇文章](https://victoriametrics.com/blog/opentelemetry-without-grpc-go/)，更详细地揭示了 VictoriaTraces 中是如何以 HTTP/2 + easyproto 的方式加入对 OTLP/gRPC 支持的。

> 💡 **译注**：OTLP/gRPC 是许多 SDK 与 Collector 的默认导出方式，端口通常是 `4317`。此前 VictoriaTraces 只支持 OTLP/HTTP（`4318`），像 kube-apiserver 这类只能通过 gRPC 发送数据的组件就无法接入。新增 `-otlpGRPCListenAddr` 后，接入方式与 OpenTelemetry 生态的标准做法保持一致。

## VictoriaMetrics Kubernetes Operator —— 支持 VictoriaLogs 与 VictoriaTraces

[**v0.63.0**](https://docs.victoriametrics.com/operator/changelog/#v0630) **重大更新**

- 这是一个非常重要的版本：operator 现在同时支持 [VictoriaLogs](https://docs.victoriametrics.com/victorialogs/) 与 [VictoriaTraces](https://docs.victoriametrics.com/victoriatraces/) 的单机版与集群版。

[**v0.65.0**](https://docs.victoriametrics.com/operator/changelog/#v0650) **—— 更好的 Prometheus Operator 兼容性**

- **所有 VM\*Scrape 对象都支持 scrapeClass 与 scrapeClassName**已加入 VMServiceScrape、VMPodScrape、VMProbe、VMScrapeConfig、VMStaticScrape 与 VMNodeScrape。这一增强为从 Prometheus Operator 迁移到 VictoriaMetrics 的用户铺平了道路。

## 下一步

在整个 VictoriaMetrics 生态中，我们会继续推进：

- metrics、logs 与 traces 之间更深的交叉关联
- 进一步的元数据改进
- 大规模摄入管道的性能增强
- 改进安全与合规工具

感谢你选择 VictoriaMetrics —— 敬请期待更多更新！

---

## 总结

**关键结论**

- 修复了 vmauth 中的负载均衡问题（偏差从 3% 降至 0.04%）
- 说到 gRPC，Zhu Jiekun 发表了一篇文章，更详细地揭示了 VictoriaTraces 中是如何以 HTTP/2 + easyproto 的方式加入对 OTLP/gRPC 支持的
- vmctl 改进，包括支持多个 --remote-read-filter-label 标志。这有助于用更精确的过滤器缩小待迁移数据的范围

**行文脉络**

- VictoriaMetrics v1.130.0 与 v1.129.0 —— 元数据、性能与兼容性改进
- VictoriaLogs v1.38.0 —— 安全与运维洞察增强
- VictoriaTraces v0.5.0 —— 追踪管道的 OTLP/gRPC 支持
- VictoriaMetrics Kubernetes Operator —— 支持 VictoriaLogs 与 VictoriaTraces
- 下一步

*（本段由正文结构与核心要点自动整理。）*
