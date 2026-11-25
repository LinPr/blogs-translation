# Kubernetes 属性在 OTel 语义约定中升级为发布候选

> 原文标题：Kubernetes attributes promoted to release candidate in OTel Semantic Conventions
> 原文链接：https://opentelemetry.io/blog/2026/k8s-semconv-rc/
> 发布日期：文中未注明

---

## 核心要点

- Kubernetes 属性在 OpenTelemetry 语义约定中晋升至 Release Candidate (RC) 状态，这是迈向稳定版本的关键里程碑
- 此举与 Collector SIG 的目标对齐，为 k8sattributes 和 resourcedetection 处理器的稳定化铺平道路
- K8s 语义约定 SIG 在过去几个月专注于稳定化工作，完成了从 experimental 到 RC 的提升
- 下一步计划：等待社区反馈，同时推进 K8s 指标和实体的稳定性工作
- 用户现在可通过特性门控（feature gates）选择性启用新 schema，在正式稳定发布前提供反馈

## 导读

过去几个月，K8s（Kubernetes）语义约定 SIG 专注于稳定 OpenTelemetry Collector 中诸如 `k8sattributes` 和 `resourcedetection` 等 processor 使用的 Kubernetes 属性。这项工作如今已见成效：Kubernetes 属性已升级为发布候选（release candidate）状态。用户可以通过 feature gate 试用这一新 schema，并在最终稳定发布前提供反馈。继续阅读，了解我们如何到达这一里程碑，以及未来还有什么。（全文分 6 个小节展开。）

---

> 💡 **译注**：Semantic Conventions（SemConv，语义约定）是 OpenTelemetry 对遥测属性命名与取值的标准化规范。K8s 语义约定定义了描述 Kubernetes 资源（如 Pod、Deployment、Node）的属性命名与含义。release candidate 表示该约定已接近稳定，但仍可据社区反馈调整。feature gate 是 Collector 中用于渐进式启用新行为的开关机制。

## 既有的工作

去年十月，K8s 语义约定 SIG [完成了](https://github.com/open-telemetry/semantic-conventions/issues/1032#issuecomment-3401648352) 该组目标的第一项：将 OpenTelemetry Collector 已有的 K8s 相关 metrics 定义为语义约定，即 `k8s.pod.cpu.time` 等。

## KubeCon NA 2025

在 2025 年 11 月的上一次 KubeCon NA 期间，小组当面会面并讨论了 SIG 的下一步计划。提案是聚焦于 K8s 属性的稳定性，将 metrics 作为次要优先级。主要原因是与新近设定的 [Collector SIG 目标](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/44130)对齐工作，其中一个目标是稳定 `k8sattributes` processor 组件——该组件严重依赖 K8s 属性语义约定。在此背景下，拥有稳定的 K8s 属性语义约定将极大有利于 `k8sattributes` processor 的稳定性进展。

## 与 Collector SIG 对齐

基于这次讨论，我们做出决定并起草了[未来几个月的计划](https://github.com/open-telemetry/semantic-conventions/issues/3119)。计划确实是按与 Collector SIG 优先级对齐地聚焦于属性稳定性，之后再相应聚焦于 K8s metrics 的稳定性。

## 近期成果

因此，过去几个月小组聚焦于 K8s 属性语义约定的稳定性，特别是 OpenTelemetry Collector Contrib 组件中面向稳定性的组件所已使用的那些（即 `k8sattributes` processor、`resourcedetection` processor 等）。相应的 issue（[issue 3120](https://github.com/open-telemetry/semantic-conventions/issues/3120)）跟踪这项工作，K8s SemConv SIG 很高兴地分享 [K8s 属性现已处于发布候选稳定性等级](https://github.com/open-telemetry/semantic-conventions/pull/3491)。

## 下一步

接下来，在下一次语义约定发布之后，`k8sattributes` processor 将相应更新，在相关 feature gate 之后使用最新的 `release_candidate` K8s 语义约定，遵循 Collector 的[指南](https://github.com/open-telemetry/opentelemetry-collector/blob/v0.147.0/docs/rfcs/semconv-feature-gates.md#proposed-mechanism)。这将允许用户使用 feature gate 可选地切换到新 schema，使社区能在 K8s 属性语义约定升级为 `stable` 之前提供反馈。在此期间，K8s SemConv SIG 将接受反馈，同时推进 K8s metrics 和 entities 的稳定性。feature gate `processor.k8sattributes.DontEmitV0K8sConventions` 和 `processor.k8sattributes.EmitV1K8sConventions` 已在 `k8sattributes` processor 中可用，你可以在组件[文档](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.147.0/processor/k8sattributesprocessor/README.md#semantic-conventions-compatibility)中了解更多用法。

## 征求反馈

因此，如果你正在使用或依赖 K8s 语义约定，现在是提供反馈的好时机，趁它们仍处于 `release_candidate` 稳定性等级。欢迎在 CNCF Slack 的 [#otel-k8s-semconv-sig](https://cloud-native.slack.com/archives/C07Q1L0FGKX) 频道联系，或直接加入 [K8s SemConv SIG](https://github.com/open-telemetry/community/blob/184336e3d39010eb22496d97a01cc2120763c929/projects/k8s-semconv.md) 的一次会议。我们很想听到你的声音！

---

## 总结

**关键结论**

- Kubernetes 属性在 OpenTelemetry 语义约定中晋升至 Release Candidate (RC) 状态，这是迈向稳定版本的关键里程碑
- 此举与 Collector SIG 的目标对齐，为 k8sattributes 和 resourcedetection 处理器的稳定化铺平道路
- K8s 语义约定 SIG 在过去几个月专注于稳定化工作，完成了从 experimental 到 RC 的提升

**行文脉络**

- 既有的工作
- KubeCon NA 2025
- 与 Collector SIG 对齐
- 近期成果
- 下一步
- 征求反馈

*（本段由正文结构与核心要点自动整理。）*
