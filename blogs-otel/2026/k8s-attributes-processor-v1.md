# Kubernetes attributes processor 达到 v1.0.0 里程碑

> 原文标题：Kubernetes attributes processor reaches v1.0.0 milestone
> 原文链接：<https://opentelemetry.io/blog/2026/k8s-attributes-processor-v1/>
> 发布日期：2026-06-30

---

## 核心要点

- OpenTelemetry Collector 的 Kubernetes Attributes Processor 正式发布 v1.0.0 稳定版本
- 达到 v1.0.0 意味着组件已满足"stable"稳定性标准，包括测试、基准测试、文档和遥测稳定性等方面的要求
- 同时确保用户可以将其作为 Go 库重新分发或集成到二进制文件中，而无需担心 API 破坏性变更

## 导读

OpenTelemetry Collector 的 Kubernetes Attributes Processor 正式发布 v1.0.0 稳定版本；达到 v1.0.0 意味着组件已满足"stable"稳定性标准，包括测试、基准测试、文档和遥测稳定性等方面的要求；同时确保用户可以将其作为 Go 库重新分发或集成到二进制文件中，而无需担心 API 破坏性变更。全文分 1 个小节展开。

---

LLMS 索引：[llms.txt](https://opentelemetry.io/llms.txt)

---

用于以 Kubernetes 元数据丰富你的遥测数据的 [Kubernetes attributes processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/42e6adb99d409af1935536652e633d49c98e77cd/processor/k8sattributesprocessor#kubernetes-attributes-processor) 已正式升级到 v1.0.0！你可以在自定义发行版中试用它，它也已作为最新 opentelemetry-collector-contrib 和 opentelemetry-collector-k8s 发行版的一部分提供。

达到 v1.0.0 意味着该组件现已验证满足["stable" 稳定性标准](https://github.com/open-telemetry/opentelemetry-collector/blob/7d1c25d46b14cce04a820d92a4ce462bf7a04b0b/docs/component-stability.md#stable)，包括测试、基准测试、文档和遥测稳定性方面的要求。它还确保你可以将其作为 Go 库或作为二进制文件的一部分重新分发，而不会出现 API 破坏。

请阅读[迁移指南](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/42e6adb99d409af1935536652e633d49c98e77cd/processor/k8sattributesprocessor#semantic-conventions-compatibility)，了解这带来了哪些变更以及如何管理过渡期。

## 我们如何走到这里，接下来是什么

自 2025 年底起，OpenTelemetry Collector SIG 一直在致力于[多个组件的稳定性](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/44130)，作为 OpenTelemetry 项目["Stable by Default"](https://opentelemetry.io/blog/2025/stability-proposal-announcement/) 工作的一部分。这些工作延续并补充了[已有努力](https://github.com/open-telemetry/opentelemetry-collector/issues/9375)，以提供 Collector 库框架稳定性并产出 v1 Collector 发行版。

感谢终端用户在 [Collector 调查](https://opentelemetry.io/blog/2026/otel-collector-follow-up-survey-analysis/) 中的反馈，我们了解了最常用的组件，以及稳定性和可靠性是用户最优先的关注点之一。这明确了应聚焦哪些组件以及通向稳定性的路线图——它聚焦于[一套严格的标准](https://github.com/open-telemetry/opentelemetry-collector/blob/7d1c25d46b14cce04a820d92a4ce462bf7a04b0b/docs/component-stability.md#stable)，旨在满足用户期望。

满足这些标准并非易事：稳定一个组件还涉及稳定其依赖的相应语义约定和规范的部分内容，因此 Collector SIG 与 K8s 语义约定 SIG、系统语义约定 SIG 和 Prometheus 互操作性 SIG 等其他 SIG 密切协作。

K8s 语义约定 SIG [很早就发现了这一依赖](https://opentelemetry.io/blog/2026/k8s-semconv-rc/)，并于 2025 年 11 月开始[聚焦稳定化相应 K8s 语义约定](https://github.com/open-telemetry/semantic-conventions/issues/3120)的工作。2026 年 3 月，这些语义约定达到 Release Candidate 状态，并于 2026 年 6 月[作为稳定版在语义约定 v1.42.0 中发布](https://github.com/open-telemetry/semantic-conventions/releases/tag/v1.42.0)。

这使 Kubernetes attributes processor 能够以稳定的 K8s 属性丰富遥测数据，确保组件的遥测在未来保持稳定。伴随着使组件满足稳定性要求的[长期工作](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/44483)，该组件[经历了毕业流程](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/49274)。经过数周的沟通和已在生产中使用该组件的终端用户以及重新分发它的厂商的支持，该组件被批准为 v1.0.0。

应用迁移到新语义约定名称及其他若干与晋升相关变更的最终 PR [随后通过评审](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/49152)。如开头所述，这意味着现有 processor 用户会面临一些破坏性变更，我们为此编写了[变更摘要和迁移指南](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/42e6adb99d409af1935536652e633d49c98e77cd/processor/k8sattributesprocessor#semantic-conventions-compatibility)以帮助更新。

这一里程碑为更多组件的跟进铺平了道路，我们将非常感谢社区的更多帮助。如果你想帮助 OpenTelemetry Collector 走向更稳定的未来，仍有很多[工作待做](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/44130)。欢迎以反馈和想法加入我们，或询问维护者如何更直接地提供帮助。

> 💡 **译注**：Kubernetes attributes processor 是 Collector 中用于把 K8s 元数据（如 Pod 名称、命名空间、节点、标签、注解等）自动附加到遥测数据的 processor。它从 K8s API Server 订阅资源变化，把遥测数据与产生它的工作负载关联起来——让你能在后端按 service.name、k8s.pod.name、k8s.namespace.name 等过滤/聚合 trace、metric、log。达到 v1.0.0 意味着其配置 API 和产出的属性命名已锁定，不会在 v1.x 内发生破坏性变更。

---

## 总结

**关键结论**

- OpenTelemetry Collector 的 Kubernetes Attributes Processor 正式发布 v1.0.0 稳定版本
- 达到 v1.0.0 意味着组件已满足"stable"稳定性标准，包括测试、基准测试、文档和遥测稳定性等方面的要求
- 同时确保用户可以将其作为 Go 库重新分发或集成到二进制文件中，而无需担心 API 破坏性变更

**行文脉络**

- 我们如何走到这里，接下来是什么

*（本段由正文结构与核心要点自动整理。）*
