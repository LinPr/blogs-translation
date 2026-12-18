# kubeletstats Receiver 中的 Kubernetes CPU 指标：从 .cpu.utilization 到 .cpu.usage 的迁移

> 原文标题：Kubernetes CPU Metrics in the kubeletstats Receiver: Transition from .cpu.utilization to .cpu.usage
> 原文链接：<https://opentelemetry.io/blog/2025/kubeletstats-receiver-metrics-deprecation/>
> 发布日期：文中未注明

---

## 核心要点

- v0.125.0 或更高版本的用户升级后，依赖 .cpu.utilization 的仪表盘、告警规则和查询将失效，需要更新为 .cpu.usage
- Alpha：默认禁用，需显式启用才能使用新功能
- Beta：默认启用，但可以显式禁用以回退到旧行为
- Stable：默认启用且无法禁用，旧行为完全移除
- 正确的命名应为 .cpu.usage

## 导读

OpenTelemetry Collector 的 [`kubeletstats`](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.127.0/receiver/kubeletstatsreceiver/README.md) receiver 是收集 Kubernetes 节点、Pod 和容器指标的关键组件。为提高指标准确性并遵循 [OpenTelemetry 语义约定](https://opentelemetry.io/docs/specs/semconv/general/naming/#instrument-naming)， 我们正在更新 CPU 指标的命名和输出方式。（全文分 7 个小节展开。）

---

OpenTelemetry Collector 的
[`kubeletstats`](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.127.0/receiver/kubeletstatsreceiver/README.md)
receiver 是收集 Kubernetes 节点、Pod 和容器指标的关键组件。为提高指标准确性并遵循
[OpenTelemetry 语义约定](https://opentelemetry.io/docs/specs/semconv/general/naming/#instrument-naming)，
我们正在更新 CPU 指标的命名和输出方式。

本篇博客解释了此变更背后的动机、对用户的影响、为此变更引入的 feature gate 的作用，以及迁移指导。

## 为什么要变更？

历史上，[`kubeletstats`](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.127.0/receiver/kubeletstatsreceiver/README.md)
receiver 输出的 CPU 指标以 `.cpu.utilization` 标记，例如：

- [`k8s.node.cpu.utilization`](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.127.0/receiver/kubeletstatsreceiver/documentation.md#k8snodecpuutilization)
- [`k8s.pod.cpu.utilization`](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.127.0/receiver/kubeletstatsreceiver/documentation.md#k8spodcpuutilization)
- [`container.cpu.utilization`](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.127.0/receiver/kubeletstatsreceiver/documentation.md#containercpuutilization)

这些指标实际上表示的是
[**原始 CPU 使用量（以核为单位）**](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.127.0/receiver/kubeletstatsreceiver/internal/kubelet/cpu.go#L25-L26)，
源自 Kubernetes Kubelet 的
[`UsageNanoCores`](https://github.com/kubernetes/kubernetes/blob/8adc0f041b8e7ad1d30e29cc59c6ae7a15e19828/staging/src/k8s.io/kubelet/pkg/apis/stats/v1alpha1/types.go#L230-L233)
字段，该字段是 CPU 使用量的绝对度量（以纳核为单位）。

术语 _utilization（利用率）_ 通常指一个相对指标，一般表示为已用 CPU 与总 CPU 容量或限制的比率或百分比。对绝对使用量值使用 `.cpu.utilization` 违反了
[语义约定](https://opentelemetry.io/docs/specs/semconv/general/naming/#instrument-naming)，
可能误导用户和期望利用率指标为相对值的工具。

## 变更了什么？

为解决这一语义不匹配问题，我们引入了新的 `.cpu.usage` 指标，正确表示原始 CPU 使用量值：

- [`k8s.node.cpu.usage`](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.127.0/receiver/kubeletstatsreceiver/documentation.md#k8snodecpuusage)
- [`k8s.pod.cpu.usage`](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.127.0/receiver/kubeletstatsreceiver/documentation.md#k8spodcpuusage)
- [`container.cpu.usage`](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.127.0/receiver/kubeletstatsreceiver/documentation.md#containercpuusage)

同时，旧版 `.cpu.utilization` 指标已被
[**标记为弃用（deprecation）**](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.127.0/receiver/kubeletstatsreceiver/README.md#metrics-deprecation)。

## Feature Gate：`receiver.kubeletstats.enableCPUUsageMetrics`

注意，`.cpu.utilization` 指标此前默认启用。为平稳管理过渡，引入了一个名为 `receiver.kubeletstats.enableCPUUsageMetrics` 的 **feature gate**
[（参见 PR）](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/35139)：

- **Alpha 阶段
  （[v0.111.0](https://github.com/open-telemetry/opentelemetry-collector-contrib/releases/tag/v0.111.0)）：**
  feature gate 已引入但默认禁用。用户需要显式启用才能默认接收 `.cpu.usage` 指标而非 `.cpu.utilization`。
- **Beta 阶段
  （[v0.125.0](https://github.com/open-telemetry/opentelemetry-collector-contrib/releases/tag/v0.125.0)）：**
  feature gate
  [已提升至 beta](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/39488)
  并**默认启用**。在此状态下：
  - `.cpu.usage` 指标默认输出。尝试启用 `.cpu.utilization` 指标将失败。
  - 用户可以**显式禁用 feature gate**，以在需要时临时恢复已弃用的 `.cpu.utilization` 指标。
- **稳定阶段（即将到来）：** feature gate 将在 beta 阶段保持多个版本，为社区提供充足的适应时间。将其推进到稳定阶段的计划和讨论记录在
  [Issue #39650](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/39650)。

> 💡 **译注**：Feature Gate 是 OpenTelemetry Collector 中用于逐步引入变更的机制。每个 feature gate 有三个阶段——Alpha（默认禁用）、Beta（默认启用）、Stable（稳定），允许用户在变更完全落地前进行测试和适应。

## 这对你意味着什么？

### 对现有用户的影响

- 如果升级到 **v0.125.0 或更高版本**，Collector 将默认输出 `.cpu.usage` 指标。
- 任何依赖 `.cpu.utilization` 指标的监控仪表板、告警规则或查询将**中断或无法按预期工作**。
- 已弃用的 `.cpu.utilization` 指标计划最终移除，因此更新是长期兼容性所必需的。

### 建议采取的行动

1. **审查你的可观测性管道**中对 `.cpu.utilization` 指标的引用。
2. **更新仪表板、告警和查询**以使用新的 `.cpu.usage` 指标。
3. **测试新指标**——在预发环境中启用 feature gate（或依赖 v0.125.0+ 中默认启用的状态）。
4. **规划迁移时间表**，考虑到 `.cpu.utilization` 将在未来版本中移除。
5. **保持参与** OpenTelemetry 社区的
   [GitHub issues](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/27885)
   和 PR 讨论。

## 为什么让 Feature Gate 在 Beta 阶段保持多个版本？

让 feature gate 在多个版本中保持 beta 阶段的决定基于以下考虑：

- kubeletstats CPU 指标对许多生产可观测性管道具有**关键性**。
- 需要**为用户和厂商提供充足的时间**来适应和更新工具。
- 希望在变更永久生效前**收集反馈**并解决任何意外问题。

这种方式最大限度地减少干扰，有助于确保所有人平稳过渡。

## 有用的链接和参考

- [Issue #27885 - kubeletstats CPU 指标的语义更新](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/27885)
- [PR #35139 - 引入 `.cpu.usage` 指标和 feature gate（alpha）](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/35139)
- [PR #39488 - 将 feature gate 提升至 beta 并默认启用](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/39488)
- [Issue #39650 - 将 feature gate 推进到稳定的计划](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/39650)
- [OpenTelemetry 指标语义约定](https://opentelemetry.io/docs/specs/semconv/general/metrics/)
- [Kubernetes Kubelet Stats API](https://pkg.go.dev/k8s.io/kubernetes@v1.19.16/pkg/kubelet/apis/stats/v1alpha1)

## 结语

`kubeletstats` receiver 从 `.cpu.utilization` 到 `.cpu.usage` 指标的迁移是确保 Kubernetes 指标符合语义最佳实践的重要一步。感谢社区在改进过程中的耐心与协作。

如有问题、想分享反馈或需要迁移帮助，请加入
[CNCF Slack](https://slack.cncf.io/)。

感谢你帮助我们构建更清晰、更可靠的 Kubernetes 可观测性！

---

## 总结

**关键结论**

- v0.125.0 或更高版本的用户升级后，依赖 .cpu.utilization 的仪表盘、告警规则和查询将失效，需要更新为 .cpu.usage
- Alpha：默认禁用，需显式启用才能使用新功能
- Beta：默认启用，但可以显式禁用以回退到旧行为

**行文脉络**

- 为什么要变更？
- 变更了什么？
- Feature Gate：`receiver.kubeletstats.enableCPUUsageMetrics`
- 这对你意味着什么？
- 为什么让 Feature Gate 在 Beta 阶段保持多个版本？
- 有用的链接和参考
- 结语

*（本段由正文结构与核心要点自动整理。）*
