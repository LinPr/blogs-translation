# OpenTelemetry Collector 全新容器日志解析器介绍

> 原文标题：Introducing the new container log parser for OpenTelemetry Collector
> 原文链接：<https://opentelemetry.io/blog/2024/otel-collector-container-log-parser/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry Collector 新增 container parser，极大简化了 Kubernetes 容器日志的解析配置
- 之前需要约 69 行复杂配置的操作，现在只需 4 行即可完成
- 旧方式：69 行复杂的 stanza operators 链
- 新方式：4 行 container parser 配置
- 自动格式检测：运行时自动识别 Docker、CRI-O、Containerd 日志格式
- 自动元数据提取：从日志文件路径提取 Kubernetes 元数据（namespace、pod、container 等）

## 导读

[Filelog receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/72087f655403778da46f4168dca2433fa0775098/receiver/filelogreceiver?from_branch=main) 是 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector) 最常用的组件之一，这在最近的[调查](https://opentelemetry.io/blog/2024/otel-collector-survey/#otel-components-usage)中得到了证实。同一调查显示，[Kubernetes 是 Collector 部署的领先平台（80.6%）](https://opentelemetry.io/blog/2024/otel-collector-survey/#deployment-scale-and-environment)。基于这两个事实，我们可以认识到在 Kubernetes 环境中无缝日志采集的重要性。（全文分 6 个小节展开。）

---

目前，[filelog receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/v0.100.0/receiver/filelogreceiver/README.md) 能够解析来自 Kubernetes Pod 的容器日志，但需要[大量配置](https://github.com/open-telemetry/opentelemetry-helm-charts/blob/aaa70bde1bf8bf15fc411282468ac6d2d07f772d/charts/opentelemetry-collector/templates/_config.tpl#L206-L282)才能根据各种容器运行时格式正确解析日志。原因是容器日志可能因容器运行时而呈现各种已知格式，因此你需要执行一组特定操作来正确解析它们：

1. 在运行时检测传入日志的格式。
2. 根据格式的特定特征相应地解析每种格式。例如，定义是 JSON 还是纯文本，并考虑时间戳格式。
3. 依赖预定义模式提取已知元数据。

这样一系列高级操作可以通过将适当的 [stanza](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/pkg/stanza?from_branch=main) 操作器链接在一起来处理。最终结果相当复杂。这种配置复杂性可以通过使用相应的 [Helm chart 预设](https://github.com/open-telemetry/opentelemetry-helm-charts/tree/8ba8e06485a1ce9fb137b8cfd29f2d8093c8f0ea/charts/opentelemetry-collector?from_branch=main#configuration-for-kubernetes-container-logs)来缓解。然而，即使有预设，用户维护和排查这种高级配置仍然具有挑战性。

社区过去已提出过[改善 Kubernetes 日志采集体验](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/25251)的问题。实现这一目标的一个步骤是提供一个简化且健壮的容器日志解析选项，无需手动指定或维护实现细节。随着新[容器解析器](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/31959)的提案和实现，所有这些实现细节都被封装在解析器的实现中。再加上通过单元测试和各种故障转移逻辑覆盖实现的能力，表明容器日志解析方面有了显著改进。

> 💡 **译注**：Receiver 是 OTel Collector 中接收遥测数据的组件。Filelog receiver 专门从文件中读取日志。Stanza 是 filelog receiver 内部的日志解析引擎，通过可组合的操作器（operator）链来解析、转换日志。操作器类型包括 regex parser、json parser、recombine 等。

## 容器日志长什么样

首先让我们快速回顾一下可能遇到的不同容器日志格式：

- Docker 容器日志：

  `{"log":"INFO: This is a docker log line","stream":"stdout","time":"2024-03-30T08:31:20.545192187Z"}`

- cri-o 日志：

  `2024-04-13T07:59:37.505201169-05:00 stdout F This is a cri-o log line!`

- Containerd 日志：

  `2024-04-22T10:27:25.813799277Z stdout F This is an awesome containerd log line!`

我们可以注意到 cri-o 和 containerd 日志格式非常相似（都遵循 CRI 日志格式），但时间戳格式略有不同。

要正确处理这三种不同格式，你需要三条不同的 [stanza](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/pkg/stanza?from_branch=main) 操作器路由，正如我们在[容器解析器操作器 issue](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/31959)中所见。

此外，CRI 格式可能提供分段日志，你希望先将它们合并为一条：

```text
2024-04-06T00:17:10.113242941Z stdout P This is a very very long line th
2024-04-06T00:17:10.113242941Z stdout P at is really, really, long and spa
2024-04-06T00:17:10.113242941Z stdout F ns across multiple log entries
```

理想情况下，你希望解析器能够在运行时自动检测格式并正确解析日志行。我们稍后将看到容器解析器会为我们做到这一点。

## 属性处理

容器日志文件遵循特定的命名模式，从中可以在解析时提取有用的元数据信息。例如，从 `/var/log/pods/kube-system_kube-scheduler-kind-control-plane_49cc7c1fd3702c40b2686ea7486091d3/kube-scheduler/1.log` 中，你可以提取 namespace、Pod 名称和 UID，以及容器名称。

提取这些元数据后，你需要按照[语义约定](https://opentelemetry.io/docs/specs/semconv/resource/k8s/)使用适当的属性正确存储它们。这种处理也可以封装在解析器的实现中，无需用户手动定义。

## 使用新的容器解析器

考虑到以上所有因素，容器解析器可以这样配置：

```yaml
receivers:
  filelog:
    include_file_path: true
    include:
      - /var/log/pods/*/*/*.log
    operators:
      - id: container-parser
        type: container
```

这个配置足以正确解析日志行并提取所有有用的 Kubernetes 元数据。很明显现在需要的配置少了很多。使用操作器组合会导致大约 69 行配置，正如在[原始提案](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/31959)中指出的那样。

一条写在 `/var/log/pods/kube-system_kube-controller-kind-control-plane_49cc7c1fd3702c40b2686ea7486091d6/kube-controller/1.log` 的日志行 `{"log":"INFO: This is a docker log line","stream":"stdout","time":"2024-03-30T08:31:20.545192187Z"}` 将产生如下日志条目：

```json
{
  "timestamp": "2024-03-30 08:31:20.545192187 +0000 UTC",
  "body": "INFO: This is a docker log line",
  "attributes": {
    "time": "2024-03-30T08:31:20.545192187Z",
    "log.iostream": "stdout",
    "log.file.path": "/var/log/pods/kube-system_kube-controller-kind-control-plane_49cc7c1fd3702c40b2686ea7486091d6/kube-controller/1.log"
  },
  "resource": {
    "attributes": {
      "k8s.pod.name": "kube-controller-kind-control-plane",
      "k8s.pod.uid": "49cc7c1fd3702c40b2686ea7486091d6",
      "k8s.container.name": "kube-controller",
      "k8s.container.restart_count": "1",
      "k8s.namespace.name": "kube-system"
    }
  }
}
```

你可以注意到无需定义格式。解析器自动检测格式并相应地解析日志。即使是 cri-o 或 containerd 运行时可能产生的分段日志也会被正确重组，无需任何特殊配置。

这确实非常方便，因为作为用户你无需关心格式指定，甚至无需为不同环境维护不同的配置。

## 实现细节

为了实现该解析器操作器，大部分代码是从头编写的，但我们能够在内部复用 recombine 操作器来处理分段日志解析。为此需要进行一些小规模重构，但这给了我们复用已存在且经过良好测试的组件的机会。

在讨论此功能的实现时，出现了一个问题：*为什么将其实现为操作器而非处理器（processor）？*

一个基本原因是到达处理器的日志记录顺序不保证。然而我们需要保证这一点，以便正确处理分段日志解析。这就是目前将其实现为操作器的原因。此外，目前[建议](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/32080#issuecomment-2035301178)尽可能在采集阶段完成工作，而拥有健壮的解析能力使这成为可能。

关于实现讨论的更多信息可在相应的 [GitHub issue](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/31959) 及其相关/关联的 PR 中找到。

最后但同样重要的是，我们应该提到，通过这个特定容器解析器的示例，我们可以注意到存在的改进空间，以及未来我们如何为具有已知日志格式的流行技术进一步优化。

## 结论：filelog receiver 让容器日志解析更简单了

想了解更多关于容器解析器的内容？请访问官方[文档](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/ae0d64c4c2131c7a4308417fa9549d984347dadc/pkg/stanza/docs/operators/container.md?from_branch=main)，如果你试用了请告诉我们你的想法。不要犹豫，在官方 CNCF [Slack 工作区](https://slack.cncf.io/)的 `#otel-collector` 频道联系我们。

## 致谢

感谢 [Daniel Jaglowski](https://github.com/djaglowski) 审查解析器的实现并提供宝贵反馈！

---

## 总结

**关键结论**

- OpenTelemetry Collector 新增 container parser，极大简化了 Kubernetes 容器日志的解析配置
- 之前需要约 69 行复杂配置的操作，现在只需 4 行即可完成
- 旧方式：69 行复杂的 stanza operators 链

**行文脉络**

- 容器日志长什么样
- 属性处理
- 使用新的容器解析器
- 实现细节
- 结论：filelog receiver 让容器日志解析更简单了
- 致谢

*（本段由正文结构与核心要点自动整理。）*
