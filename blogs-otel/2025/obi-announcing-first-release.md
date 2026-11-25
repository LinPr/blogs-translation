# OpenTelemetry eBPF 插桩标记首个发布

> 原文标题：OpenTelemetry eBPF Instrumentation Marks the First Release
> 原文链接：https://opentelemetry.io/blog/2025/obi-announcing-first-release/
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry eBPF Instrumentation (OBI) 发布首个 alpha 版本，标志着 Grafana Beyla 项目捐赠后的重要里程碑
- OBI 采用进程外运行方式，在协议层而非库层进行插桩，利用 eBPF 的深度内核集成、进程隔离、运行时安全和性能优势
- 2. 性能： - 内核级执行 - 最小化上下文切换 - 高效的事件过滤
- 3. 动态性： - 运行时加载/卸载 - 无需重启应用或系统
- 无需修改内核代码或加载内核模块
- 进程外（Out-of-process）：独立进程运行

## 导读

在 Grafana Labs、Splunk、Coralogix、Odigos 和许多其他社区成员的深入合作之后，我们很高兴地宣布 [OpenTelemetry eBPF 插桩][otel-ebpf-instrumentation]（简称 OBI）的首个 alpha 版本发布。（全文分 5 个小节展开。）

---

在 Grafana Labs、Splunk、Coralogix、Odigos 和许多其他社区成员的深入合作之后，我们很高兴地宣布 [OpenTelemetry eBPF
插桩][otel-ebpf-instrumentation]（简称 OBI）的首个 alpha 版本发布。

这一事件标志着该项目在年初由 Grafana Labs 捐赠后的一个重要里程碑，该项目最初名为 Grafana Beyla。在项目置于 OpenTelemetry 保护伞下管理后，eBPF 插桩的开发显著加速。许多新协议被加入，质量得到提升——尤其是在大规模部署时，测试运行速度提高了 10 倍。这是 OpenTelemetry 社区价值的真正证明。

## 那么 OpenTelemetry eBPF 插桩是什么，你为什么应该关注？

与许多其他 OpenTelemetry 插桩方法不同，OpenTelemetry eBPF 插桩（OBI）在进程外运行，在协议级别而非库级别进行插桩。它利用 eBPF 技术的深度内核集成、进程隔离、运行时安全和性能优势。

由于 OBI 在协议级别插桩，这意味着你基本上可以用零努力插桩所有应用（所有编程语言、所有库），只需一条命令，你就能始终获得一致的视图。让我们把前面的陈述分解一下，看看它对终端用户实际意味着什么：

1. 无需重启、无需代码更改、无需应用配置更改！仅 OBI 就提供了全自动的 metrics 和 traces 捕获。eBPF 的美妙之处在于你可以把某物放入运行环境中，并确定它不会使你的系统/集群/应用不稳定。

2. 没有新的应用依赖——没有新的安全漏洞。由于 OBI 在进程外运行，我们不会向你的应用添加任何东西。你不需要升级或添加 OpenTelemetry SDK 依赖，也不需要在你添加的 OpenTelemetry SDK 依赖有漏洞时修补应用。你可以在系统上单独保护对 OBI 的访问，这不会影响你已安装的任何其他东西。

3. 你的应用永远不会因添加遥测而变慢。由于你的应用永远不需要添加任何东西或做任何工作来导出遥测，你的应用性能不会受遥测捕获的影响。OBI 在内核级别完成大部分工作，并针对性能进行了大量优化。即使在非常高的请求速率下，它也有最小的 CPU 和内存占用。

4. 你的遥测在所有编程语言和库之间始终一致。OBI 将使你的遥测保持最新的稳定 OpenTelemetry 规范，覆盖所有服务，而无需你费力协调合规性。

5. 广泛支持的协议插桩，HTTP/HTTPS、HTTP/2、gRPC、SQL、Redis、MongoDB、Kafka、GraphQL、Elasticsearch/OpenSearch、AWS S3。所有编程语言的自动 trace 上下文传播。

> 💡 **译注**：eBPF（extended Berkeley Packet Filter）是 Linux 内核技术，允许在不修改内核源码或加载内核模块的情况下，在内核中运行沙箱程序；OBI（OpenTelemetry eBPF Instrumentation）利用 eBPF 实现零代码改动的协议级自动插桩。

## 我应该对所有东西都只使用 OpenTelemetry eBPF 插桩吗？

是的，而且……

OpenTelemetry eBPF 插桩（OBI）在某些方面很好，但与其他 OpenTelemetry 技术结合时会变得更好。让我们看看这在实践中意味着什么。

OpenTelemetry eBPF 插桩是开始使用 OpenTelemetry 的绝佳工具。它可以快速为你提供基本信号，如 RED（Request Error Duration）metrics、服务图和某些类型应用的 traces。然而，由于数据捕获在内核级别完成，其他类型的 OpenTelemetry 插桩可以提供的某些细节级别将不存在。让我们详细了解这意味着什么：

1. 如果你完全没有遥测，或只有部分遥测，试试 OBI，这是一种让一切自动插桩的简单方法（尤其是编译好的二进制文件）。OBI 会检测到应用已使用其他 OpenTelemetry SDK 插桩，不会重复信号。因此，把它放入已插桩和未插桩应用的混合环境中既简单又安全。

2. 如果你的应用使用没有 OpenTelemetry 支持的库，试试 OBI，例如比官方支持库更旧的库，或没有人提供插桩的库。

3. 保留你已用 OpenTelemetry SDK 或 agent 成功插桩的服务。很少有理由迁移出其他类型的 OpenTelemetry 插桩，除非你遇到重大的性能或成本问题。在这种情况下，OBI 可能够帮上忙。

4. 虽然 OBI 是收集 metrics 和服务图的优秀工具，但对某些语言和技术，它没有良好的分布式 tracing 支持。例如，它目前不处理响应式编程框架、Java 虚拟线程或复杂线程池的分布式 tracing。总体而言，OBI 对 Go（HTTP 和 gRPC）、Node.js（HTTP）、Python（HTTP）、NGINX（HTTP）、PHP（HTTP/FPM）的分布式 traces 支持良好，而对于其他编程语言，支持程度会因你的应用内部如何管理线程和连接而有很大差异。我们正在寻求帮助来贡献扩展分布式 tracing 的更广泛支持。分布式 tracing 限制记录在我们文档的 [OBI 分布式 Traces][distributed-traces] 部分。

## 总结

我们相信可观测性应该是现代基础设施的内置能力，而不是附加的成本中心。OpenTelemetry eBPF 插桩让你用一条命令行就可以向环境添加基本遥测捕获。不应该再有借口说你为什么不使用 OpenTelemetry。零努力、零停机、零代码或配置更改，有各种理由试一试。

## OpenTelemetry eBPF 插桩入门

OpenTelemetry eBPF 插桩（OBI）入门很简单！你可以将其作为独立部署、Docker 镜像或 Kubernetes Daemonset（或 pod sidecar）部署。有关使用 OBI 安装、配置和运行应用的详细说明，请查看[入门指南][getting-started]。

有关在 docker 环境中安装 OBI 的完整示例，你可以查看我们的许多[集成测试示例][integration-examples]，结合了多种编程语言、数据库后端和云服务。我们的 Kubernetes [测试仓库][test-repository]中还有一些 Kubernetes 示例。

## 后续步骤

如果你想联系我们、建议我们应该开发的功能，或关注我们的工作并保持与发布同步，你始终可以在 GitHub 上的 [OpenTelemetry eBPF 插桩仓库][ebpf-repo] 找到我们。我们还每周运行一次定期且非常活跃的 [特别兴趣组（SIG）社区电话][sigs]，你可以加入并成为我们社区的一部分。如果你无法参加我们的社区电话，你也可以在 CNCF 社区 Slack 频道
[\#otel-ebpf-instrumentation][slack-ebpf]
上轻松找到我们。

## 致谢

这个 alpha 版本是来自世界各地贡献者无数小时工作的成果。感谢每一位贡献代码、文档、反馈和热情，使这一里程碑成为可能的人。

[otel-ebpf-instrumentation]:
  https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation
[distributed-traces]: /docs/zero-code/obi/distributed-traces/
[getting-started]: /docs/zero-code/obi/setup/
[integration-examples]:
  https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/tree/f6deabc4387de1e0bf4b2acdbc674f7601d4c7f2/internal/test/integration?from_branch=main
[test-repository]:
  https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation/tree/2feaeb84ef7aeeb1e57e642b46c96b965ae4b804/internal/test/integration/k8s/manifests?from_branch=main
[ebpf-repo]:
  https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation
[sigs]:
  https://github.com/open-telemetry/community?tab=readme-ov-file#sig-ebpf-instrumentation
[slack-ebpf]: https://cloud-native.slack.com/archives/C08P9L4FPKJ
