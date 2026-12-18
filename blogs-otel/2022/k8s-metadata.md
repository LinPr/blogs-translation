# 利用 Kubernetes 元数据改进故障排查

> 原文标题：Improved troubleshooting using k8s metadata
> 原文链接：<https://opentelemetry.io/blog/2022/k8s-metadata/>
> 发布日期：文中未注明

---

## 核心要点

- k8s.node.name：节点名称
- k8s.pod.name：Pod 名称
- k8s.pod.uid：Pod UID
- k8s.namespace.name：命名空间

## 导读

k8s.node.name：节点名称；k8s.pod.name：Pod 名称；k8s.pod.uid：Pod UID。全文分 5 个小节展开。

---

> [!NOTE]
>
> 关于如何用 Kubernetes 元数据增强遥测数据的最新信息，请参阅文档。详见 [Kubernetes 入门](https://opentelemetry.io/docs/platforms/kubernetes/getting-started/)。

将 Kubernetes 资源元数据附加到 OpenTelemetry trace 上，有助于识别哪个资源（例如某个 pod）出现故障或性能问题。它也有助于跨信号关联，例如：你可以关联由同一个 pod 生成的日志和 span。

在本文中，你将学习如何在不同场景下配置 OpenTelemetry Collector 以使用 [k8sattributesprocessor][]。

本文不会涉及 OpenTelemetry Collector pipeline 的细节。相关详情请参阅 [collector 文档](https://opentelemetry.io/docs/collector/)。

## K8s 属性是如何附加的

从高层来看，K8s 属性作为[资源](https://opentelemetry.io/docs/concepts/glossary/#resource)附加到 trace 上。这样做有两个原因：

1. K8s 属性符合资源的定义：遥测数据所记录的实体。
2. 它将这些元数据集中化，而这些元数据对任何生成的 span 都相关。

让我们深入看看如何实现！

## 使用 k8sattributes processor

这是一个 OpenTelemetry processor，能自动发现 pod 元数据并将其附加到由该 pod 生成的 span 所关联的资源上。如果 pod 属于某个 `Deployment` 或 `ReplicaSet`，它还会发现其属性。

我们可以附加到资源上的一些属性包括：

- 节点名 `k8s.node.name`
- Pod 名 `k8s.pod.name`
- Pod UID `k8s.pod.uid`
- 命名空间 `k8s.namespace.name`
- 部署名 `k8s.deployment.name`（如果 pod 由 deployment 创建）

这些属性遵循 OpenTelemetry 语义约定。详情请参阅 [Kubernetes 资源语义约定][]。

> 💡 **译注**：
> - **Resource（资源）**：OpenTelemetry 中描述遥测数据来源实体的概念，例如一个 pod、一台主机、一个进程。同一资源产生的所有 span 共享相同的资源属性。
> - **语义约定（Semantic Conventions）**：对属性名和取值的标准约定（如 `k8s.pod.name`），保证不同实现间可互通、可被后端统一理解。

该 processor 在内部维护一个 pod 列表和一个关联属性（通常是 pod 的 IP 地址），并使用这个属性来确定某个 span 由哪个 pod 生成。

![k8sattributes processor data flow](<https://opentelemetry.io/blog/2022/k8s-metadata/k8sprocessor.png)

在上图中你可以看到数据流：pod 表通过 Kubernetes API 获取，而 pod IP 则从 pod 与 collector 之间的连接上下文中提取。

`k8sattributesprocessor` 可以根据 collector 的配置方式在不同模式下工作。让我们探索一个常见场景——collector 以 daemonset 部署时。

### Daemonset 模式

让我们看看如何在 daemonset 模式下配置 collector，在 k8sattributes 文档中也称为 agent 模式。

当以 daemonset 模式部署 collector 时，每个节点上有一个 collector pod。我们需要配置 collector 的 service account，使其具有获取所有 pod 信息的权限。为此，我们将创建一个具有必要权限的 `ClusterRole`。

以下是使 `k8sattributesprocessor` 工作所需的最低权限：

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: otel-collector
rules:
  - apiGroups: ['']
    resources: ['pods', 'namespaces']
    verbs: ['get', 'watch', 'list']
```

接下来，以 daemonset 模式部署 collector。我们建议设置过滤器，只获取部署 collector 所在节点的 pod。因为如果你有一个大型集群，你不希望维护一个庞大的 pod 列表。

这是本博客中用于展示 processor 工作方式的清单：

```yaml
apiVersion: opentelemetry.io/v1alpha1
kind: OpenTelemetryCollector
metadata:
  name: otel-collector-daemonset
spec:
  mode: daemonset
  image: ghcr.io/open-telemetry/opentelemetry-collector-releases/opentelemetry-collector-contrib:0.47.0
  serviceAccount: attributes-account
  env:
    - name: KUBE_NODE_NAME
      valueFrom:
        fieldRef:
          apiVersion: v1
          fieldPath: spec.nodeName
  config: |
    receivers:
      jaeger:
          protocols:
              grpc:
              thrift_binary:
              thrift_compact:
              thrift_http:
      otlp:
          protocols:
              grpc:
              http:

    processors:
         k8sattributes:
             filter:
                 node_from_env_var: KUBE_NODE_NAME
    exporters:
      jaeger:
        endpoint: jaeger-all-in-one-collector:14250
        tls:
          insecure: true

    service:
      pipelines:
        traces:
          receivers: [otlp, jaeger]
          processors: [k8sattributes]
          exporters: [jaeger]
```

需要注意的主要部分是使用了 contrib collector 镜像。`k8sattributesprocessor` 不是 OpenTelemetry Collector core 的一部分，但 contrib 发行版包含它。其他需要注意的是上面提到的过滤器，以及使用先前创建的特定 service account，其中包含获取 pod 列表的权限。

> 💡 **译注**：OpenTelemetry Collector 分为 **core**（仅核心组件）和 **contrib**（包含社区贡献的扩展，如 k8sattributes、resourcedetection 等）两种发行版。需要 k8sattributes processor 时必须使用 contrib 版镜像。

接下来，部署清单和 [vert.x 示例应用][vert.x example app] 以生成一些 trace。

![Jaeger UI showing the span attributes](<https://opentelemetry.io/blog/2022/k8s-metadata/jaeger-k8sattributes.png)

如你所见，trace 的每个 span 现在都附加了相应的 pod 属性。

如果你在 `k8sattributesprocessor` 过滤器中添加命名空间，可以将上述配置限制在某个命名空间内：

```yaml
processors:
  k8sattributes:
    filter:
      namespace: my_namespace
```

这样，你可以创建一个 `Role` 而无需创建 `ClusterRole`，从而将 collector service account 的范围缩小到单个命名空间。

## 使用资源检测 processor

从[最近][pr#832]开始，[OpenTelemetry operator][] 会在 collector 容器上设置 `OTEL_RESOURCE_ATTRIBUTES` 环境变量，其中包含 K8s pod 属性。这让你可以使用资源检测 processor（resource detector processor），将环境变量的值附加到 span 上。这仅在 collector 以 sidecar 模式部署时有效。

例如，如果你部署以下清单：

```yaml
apiVersion: opentelemetry.io/v1alpha1
kind: OpenTelemetryCollector
metadata:
  name: sidecar-for-my-app
spec:
  mode: sidecar
  image: ghcr.io/open-telemetry/opentelemetry-collector-releases/opentelemetry-collector-contrib:0.47.0
  config: |
    receivers:
      jaeger:
        protocols:
          grpc:
          thrift_binary:
          thrift_compact:
          thrift_http:
      otlp:
        protocols:
          grpc:
          http:

    processors:
      resourcedetection:
        detectors: [env]
        timeout: 2s
        override: false

    exporters:
      jaeger:
        endpoint: jaeger-all-in-one-collector:14250
        tls:
          insecure: true

    service:
      pipelines:
        traces:
          receivers: [otlp, jaeger]
          processors: [resourcedetection]
          exporters: [jaeger]
```

然后部署 [vert.x 示例应用][vert.x example app]，你可以看到 `OTEL_RESOURCE_ATTRIBUTES` 环境变量在 sidecar 容器中被注入了一些值。其中一些使用 Kubernetes downward API 来获取属性值。

以下是该环境变量值的一个示例：

```yaml
- name: OTEL_RESOURCE_ATTRIBUTES
  value: k8s.deployment.name=dep-vert-x,k8s.deployment.uid=ef3fe26b-a690-4746-9119-d2dbd94b469f,k8s.namespace.name=default,k8s.node.name=$(OTEL_RESOURCE_ATTRIBUTES_NODE_NAME),k8s.pod.name=(OTEL_RESOURCE_ATTRIBUTES_POD_NAME),k8s.pod.uid=$(OTEL_RESOURCE_ATTRIBUTES_POD_UID),k8s.replicasetname=dep-vert-x-59b6f76585,k8s.replicaset.uid=5127bc38-e298-40e1-95df-f4a777e3176c
```

> 💡 **译注**：**Kubernetes downward API** 允许容器在运行时获取自身 pod 的元数据（如 pod 名称、节点名、命名空间等），而无需直接调用 Kubernetes API。这里 operator 借助它把 pod 属性预先填入环境变量，再由 resourcedetection processor 读取并附加到资源属性上。

## 了解更多

本文介绍了如何配置 OpenTelemetry Collector，将 Kubernetes 资源元数据作为资源属性附加到 OpenTelemetry trace 上。所涵盖的场景虽然基础，但说明了如何将这类元数据附加到 trace 上，以便你将此技术融入其他更复杂的场景中。如果你想了解更多场景或 processor 配置选项，可以查阅 [K8sattributes processor 文档][k8sattributesprocessor]，其中包含 sidecar 等更多场景，以及一个 collector 作为 agent 向另一个 collector 上报的场景。

## 参考

- [K8sattributes processor 文档][k8sattributesprocessor]
- [K8sattributes processor RBAC](https://pkg.go.dev/github.com/open-telemetry/opentelemetry-collector-contrib/processor/k8sattributesprocessor#hdr-RBAC)
- [OpenTelemetry Kubernetes 属性](https://opentelemetry.io/docs/specs/semconv/resource/k8s)
- [资源检测 processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/549e115b28292c164eb671618c0ec8b728b69d2a/processor/resourcedetectionprocessor/README.md?from_branch=main)

[pr#832]: https://github.com/open-telemetry/opentelemetry-operator/pull/832
[opentelemetry operator]:
  https://github.com/open-telemetry/opentelemetry-operator
[k8sattributesprocessor]:
  https://pkg.go.dev/github.com/open-telemetry/opentelemetry-collector-contrib/processor/k8sattributesprocessor
[kubernetes resource semantic conventions]: /docs/specs/semconv/resource/k8s
[vert.x example app]: https://github.com/jaegertracing/vertx-create-span

---

## 总结

**关键结论**

- k8s.node.name：节点名称
- k8s.pod.name：Pod 名称
- k8s.pod.uid：Pod UID

**行文脉络**

- K8s 属性是如何附加的
- 使用 k8sattributes processor
- 使用资源检测 processor
- 了解更多
- 参考

*（本段由正文结构与核心要点自动整理。）*
