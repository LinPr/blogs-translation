# 你可能不知道的 OpenTelemetry Operator —— OTel Operator 问答

> 原文标题：Things You Might Not Have Known About the OpenTelemetry Operator - An OTel Operator Q&A
> 原文链接：<https://opentelemetry.io/blog/2024/otel-operator-q-and-a/>
> 发布日期：文中未注明

---

## 核心要点

- Collector 组件，用于分配 Prometheus 抓取目标到多个 Collector 实例，实现负载均衡
- OpenTelemetryCollector：管理 Collector 部署
- OpAMPBridge：OpAMP 集成
- Instrumentation：自动插桩配置

## 导读

![西雅图的雷尼尔山从云层中升起，从飞机上拍摄。照片由 Adriana Villela 提供](<https://opentelemetry.io/blog/2024/otel-operator-q-and-a/mount-rainier.jpg)（全文分 1 个小节展开。）

---

[OpenTelemetry (OTel) Operator](https://github.com/open-telemetry/opentelemetry-operator) 是一个 [Kubernetes Operator](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/)，在你的 Kubernetes 集群中为你管理 OTel，让生活稍微轻松一些。它做以下事情：

- 管理 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 的部署，由 [`OpenTelemetryCollector`](https://github.com/open-telemetry/opentelemetry-operator?tab=readme-ov-file#getting-started) [自定义资源 (CR)](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/) 支持。
- 通过 [OpAMP](https://opentelemetry.io/docs/specs/opamp/) 集成管理一组 OpenTelemetry Collector 的配置，由 [`OpAMPBridge`](https://github.com/open-telemetry/opentelemetry-operator/blob/6022a4fef5b60f8812069a54bac44e631ef5ec8c/docs/api/opampbridges.md?from_branch=main) 自定义资源支持。
- 提供[与 Prometheus Operator 的 `PodMonitor` 和 `ServiceMonitor` CR 的集成](https://github.com/open-telemetry/opentelemetry-operator/tree/de81a64ae8d7d2f4f48945049d8ef9ad3509f89e/cmd/otel-allocator?from_branch=main)。
- 向你的 Pod 注入并配置[自动插桩](https://www.honeycomb.io/blog/what-is-auto-instrumentation)，由 [`Instrumentation`](https://github.com/open-telemetry/opentelemetry-operator?tab=readme-ov-file#opentelemetry-auto-instrumentation-injection) 自定义资源支持。

过去一年我有机会使用 Operator，学到了一些非常酷的东西，因此我觉得以问答形式分享我在过程中收集的一些 OTel Operator 小知识可能会有帮助。

请注意，本文假设你对 OpenTelemetry、[OpenTelemetry Collector](https://opentelemetry.io/docs/collector/)、[OpenTelemetry Operator](https://github.com/open-telemetry/opentelemetry-operator)（包括 [Target Allocator](https://adri-v.medium.com/prometheus-opentelemetry-better-together-41dc637f2292)）和 [Kubernetes](https://kubernetes.io) 有一定了解。

> 💡 **译注**：OpenTelemetry Operator 是一个 Kubernetes Operator，通过自定义资源（CR）声明式地管理 Collector 的部署和配置。Target Allocator（TA）是 Operator 的一个组件，负责将 Prometheus 服务发现的目标分配给 Collector 实例，实现负载均衡。OpAMP（Open Agent Management Protocol）是远程管理 OTel Collector 的协议。

## 问答

### Q1：Operator 支持多个 Collector 配置来源吗？

简短回答：不支持。

较长回答：OTel Collector 可以被提供多个 Collector 配置 YAML 文件。这样，你可以将基础配置放在例如 `otelcol-config.yaml` 中，将覆盖或添加的内容放在例如 `otelcol-config-extras.yaml` 中。参见 [OTel Demo 的 Docker compose 文件](https://github.com/open-telemetry/opentelemetry-demo/blob/06f020c97f78ae9625d3a4a5d1107c55045c567f/docker-compose.yml#L665-L668)中的示例。

遗憾的是，虽然 OTel Collector 支持多个 Collector 配置文件，但由 OTel Operator 管理的 Collector 不支持。

要解决这个问题，你可以事先通过一些外部工具合并多个 Collector 配置。例如，如果你[通过 Helm 部署 Operator](https://github.com/open-telemetry/opentelemetry-helm-charts/tree/2c6541c9914ea7ad82c00884af7fc28385fd522d/charts/opentelemetry-operator?from_branch=main)，你可以技术上[使用多个 --values 标志传入多个 Collector 配置文件](https://stackoverflow.com/a/56653384)，让 [Helm](https://helm.sh) 为你完成合并。

> **注意：** 未来计划提供更高级的构造来指定配置，参见[此 PR](https://github.com/open-telemetry/opentelemetry-operator/issues/1906)。

供参考，请查看 [#otel-operator CNCF Slack 频道中的这个讨论](https://cloud-native.slack.com/archives/C033BJ8BASU/p1709321896612279)。

### Q2：如何在 Collector 的配置中安全地引用访问令牌？

要将 OpenTelemetry 数据发送到可观测性后端，你必须定义至少一个 [exporter](https://opentelemetry.io/docs/collector/configuration/#exporters)。无论你使用 [OTLP](https://opentelemetry.io/docs/specs/otel/protocol/) 还是[某种厂商专有格式](https://opentelemetry.io/docs/specs/otel/protocol/)，大多数导出器通常要求你在向厂商后端发送数据时指定端点和访问令牌。

使用 OpenTelemetry Operator 管理 OTel Collector 时，OTel Collector 配置 YAML 定义在 [OpenTelemetryCollector](https://github.com/open-telemetry/opentelemetry-operator?tab=readme-ov-file#getting-started) CR 中。此文件应该版本控制，因此不应包含任何敏感数据，包括以纯文本存储的访问令牌。

幸运的是，`OpenTelemetryCollector` CR 为我们提供了一种以 Secret 方式引用该值的方法。操作如下：

1 — 为你的访问令牌创建一个 Kubernetes Secret。记得[base64 编码](https://www.base64encode.org/)该 Secret。

2 — [将 Secret 暴露为环境变量](https://kubernetes.io/docs/concepts/configuration/secret/#using-a-secret)，将其添加到 `OpenTelemetryCollector` CR 的 [`env` 部分](https://github.com/avillela/otel-target-allocator-talk/blob/21e9643e28165e39bd79f3beec7f2b1f989d87e9/src/resources/02-otel-collector-ls.yml#L16-L21)。例如：

```yaml
env:
  - name: TOKEN_VALUE
    valueFrom:
      secretKeyRef:
        key: TOKEN_VALUE
        name: otel-collector-secret
```

3 — 在你的[导出器定义](https://github.com/avillela/otel-target-allocator-talk/blob/21e9643e28165e39bd79f3beec7f2b1f989d87e9/src/resources/02-otel-collector-ls.yml#L43-L47)中引用该环境变量：

```yaml
exporters:
  otlp:
    endpoint: '<your_backend_endpoint_here>'
    headers:
      '<token_name>': '${TOKEN_VALUE}'
```

更多信息请参见[完整示例](https://github.com/avillela/otel-target-allocator-talk/blob/4c0eb425c90187d584c9d03b51ad918b377014a3/src/resources/02-otel-collector-ls.yml?from_branch=main)，以及[说明](https://github.com/avillela/otel-target-allocator-talk/tree/1f49e53e0b3bfc0399913ee0a1e44e61ad7a4752?tab=readme-ov-file&from_branch=main#3b--kubernetes-deployment-servicenow-cloud-observability-backend)。

> 💡 **译注**：Exporter 是 OTel Collector 中将遥测数据导出到后端的组件。在 Kubernetes 环境中，敏感信息（如 API 令牌）应通过 Secret 管理，再通过 `secretKeyRef` 注入为环境变量，最后在导出器配置中用 `${ENV_VAR}` 语法引用，避免敏感信息出现在版本控制的配置文件中。

### Q3：Operator 版本与 Collector 版本一致吗？

每个 Collector 版本发布时，都有一个对应的 Operator 版本提供对该 Collector 版本的支持。例如，截至本文撰写时，最新的 Operator 版本是 0.98.0。因此，Operator 使用的默认 Collector 镜像是 [核心发行版](https://opentelemetry.io/blog/2024/otel-collector-anti-patterns/#3--not-using-the-right-collector-distribution-or-not-building-your-own-distribution) 的 0.98.0 版本（而非 contrib 发行版）。

### Q4：我可以覆盖基础 OTel Collector 镜像吗？

可以！事实上，[你可能应该这样做](https://cloud-native.slack.com/archives/C033BJ8BASU/p1713894678225579)！

如前所述，[核心发行版](https://github.com/open-telemetry/opentelemetry-collector)是 `OpenTelemetryCollector` CR 使用的默认 Collector 发行版。核心发行版是 Collector 的精简发行版，供 OTel 开发者开发和测试使用。它包含一组基础组件——即[扩展](https://opentelemetry.io/docs/collector/configuration/#service-extensions)、[连接器](https://opentelemetry.io/docs/collector/configuration/#connectors)、[接收器](https://opentelemetry.io/docs/collector/configuration/#receivers)、[处理器](https://opentelemetry.io/docs/collector/configuration/#processors)和[导出器](https://opentelemetry.io/docs/collector/configuration/#exporters)。

如果你想使用比核心提供的更多组件，可以使用 Collector 的 [Kubernetes 发行版](https://github.com/open-telemetry/opentelemetry-collector-releases/tree/b590e8bc74a5aacca1236f02b10bafeb4959dd96/distributions/otelcol-k8s?from_branch=main)。此发行版专为在 Kubernetes 集群中使用而设计，用于监控 Kubernetes 和在 Kubernetes 中运行的服务。它包含 [OpenTelemetry Collector Core](https://github.com/open-telemetry/opentelemetry-collector) 和 [OpenTelemetry Collector Contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib) 中组件的子集。

如果你想使用自己特定的 Collector 组件，可以使用 [OpenTelemetry Collector Builder](https://opentelemetry.io/docs/collector/extend/ocb/) (OCB) 构建自己的发行版，仅包含你需要的组件。

无论哪种方式，`OpenTelemetryCollector` CR 允许你通过在 YAML 中添加 `spec.image` 来用更适合你需求的镜像覆盖默认 Collector 镜像。此外，你还可以通过添加 `spec.replicas` 来指定 Collector 副本数。这与是否覆盖 Collector 镜像完全独立。

你的代码看起来像这样：

```yaml
apiVersion: opentelemetry.io/v1alpha1
kind: OpenTelemetryCollector
metadata:
  name: otelcol
  namespace: mynamespace
spec:
  mode: statefulset
  image: <my_collector_image>
  replicas: <number_of_replicas>
```

其中：

- `<my_collector_image>` 是来自容器仓库的有效 Collector 镜像名称
- `<number_of_replicas>` 是底层 OpenTelemetry Collector 的 Pod 实例数

请注意，如果你从私有容器仓库拉取 Collector 镜像，你需要使用 [`imagePullSecrets`](https://kubernetes.io/docs/tasks/configure-pod-container/pull-image-private-registry/)。由于私有容器仓库需要认证，这将使你能够对该私有仓库进行认证。有关如何为你的 Collector 镜像使用 `imagePullSecrets` 的更多信息，请参见[说明](https://github.com/open-telemetry/opentelemetry-operator?tab=readme-ov-file#using-imagepullsecrets)。

更多信息请查看 [OpenTelemetryCollector CR API 文档](https://github.com/open-telemetry/opentelemetry-operator/blob/f6b0d947a4c48444a0483b3b0dcaf1e60c4458d6/docs/api/opentelemetrycollectors.md?from_branch=main)。

### Q5：Target Allocator 适用于所有部署类型吗？

不。Target Allocator 仅适用于 [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 和 [DaemonSet](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/)（[新引入](https://github.com/open-telemetry/opentelemetry-operator/pull/2430#discussion_r1420495631)）。更多信息请参见 [`collector_webhook.go`](https://github.com/open-telemetry/opentelemetry-operator/blob/aed905c2c3c0aa3fb608a79c2e4d0e7b73dff980/apis/v1beta1/collector_webhook.go#L328)。

### Q6：如果在 Target Allocator 中启用了 `prometheusCR`，我的 Kubernetes 集群中是否需要安装 `PodMonitor` 和 `ServiceMonitor` CR？

是的，需要。这些 CR 随 [Prometheus Operator](https://github.com/prometheus-operator/prometheus-operator) 捆绑提供；但它们可以独立安装，这意味着你不需要安装 Prometheus Operator 就能在 Target Allocator 中使用这两个 CR。

安装 [`PodMonitor`](https://github.com/prometheus-operator/prometheus-operator/blob/5e8d9c51281b62da75b9faa48d7f99a4d0a9ea79/Documentation/api-reference/api.md?from_branch=main#monitoring.coreos.com/v1.PodMonitor) 和 [`ServiceMonitor`](https://github.com/prometheus-operator/prometheus-operator/blob/5e8d9c51281b62da75b9faa48d7f99a4d0a9ea79/Documentation/api-reference/api.md?from_branch=main#monitoring.coreos.com/v1.ServiceMonitor) CR 最简单的方法是获取单独的 [PodMonitor YAML](https://github.com/prometheus-community/helm-charts/blob/ad05cfdbbf20b84325f41018e55eddbd841ec9da/charts/kube-prometheus-stack/charts/crds/crds/crd-podmonitors.yaml?from_branch=main) 和 [ServiceMonitor YAML](https://github.com/prometheus-community/helm-charts/blob/ad05cfdbbf20b84325f41018e55eddbd841ec9da/charts/kube-prometheus-stack/charts/crds/crds/crd-servicemonitors.yaml?from_branch=main) [自定义资源定义 (CRD)](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/)，如下所示：

```shell
kubectl --context kind-otel-target-allocator-talk apply -f https://raw.githubusercontent.com/prometheus-operator/prometheus-operator/main/example/prometheus-operator-crd/monitoring.coreos.com_servicemonitors.yaml

kubectl --context kind-otel-target-allocator-talk apply -f https://raw.githubusercontent.com/prometheus-operator/prometheus-operator/main/example/prometheus-operator-crd/monitoring.coreos.com_podmonitors.yaml
```

参见我的 [OpenTelemetry Operator Target Allocator 配合 `ServiceMonitor` 的示例](https://github.com/avillela/otel-target-allocator-talk/tree/1f49e53e0b3bfc0399913ee0a1e44e61ad7a4752?tab=readme-ov-file&from_branch=main#3b--kubernetes-deployment-servicenow-cloud-observability-backend)。

### Q7：使用 Target Allocator 需要创建 ServiceAccount 吗？

不需要，但你需要做一些额外的工作。情况是这样的……虽然你需要一个 [ServiceAccount](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/) 来使用 Target Allocator，但你不必自己创建。

如果你启用了 Target Allocator 且没有创建 ServiceAccount，系统会自动为你创建一个。该 ServiceAccount 的默认名称是 Collector 名称（`OpenTelemetryCollector` CR 中的 `metadata.name`）加上 `-collector` 的拼接。例如，如果你的 Collector 叫 `mycollector`，那么你的 ServiceAccount 就叫 `mycollector-collector`。

默认情况下，该 ServiceAccount 没有定义的策略。这意味着你仍需创建自己的 [`ClusterRole`](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#role-and-clusterrole) 和 [`ClusterRoleBinding`](https://kubernetes.io/docs/reference/access-authn-authz/rbac/#rolebinding-and-clusterrolebinding)，并通过 `ClusterRoleBinding` 将 `ClusterRole` 关联到 `ServiceAccount`。

有关 Target Allocator RBAC 配置的更多信息，请参见 [Target Allocator readme](https://github.com/open-telemetry/opentelemetry-operator/tree/de81a64ae8d7d2f4f48945049d8ef9ad3509f89e/cmd/otel-allocator?from_branch=main#rbac)。

> **注意：** 这将在不久的将来完全自动化（参见相关 [PR](https://github.com/open-telemetry/opentelemetry-operator/pull/2787)），作为版本 `0.100.0` 的一部分。

### Q8：可以覆盖 Target Allocator 基础镜像吗？

就像你可以在 `OpenTelemetryCollector` CR 中覆盖 Collector 基础镜像一样，你也可以覆盖 Target Allocator 基础镜像。

请记住，[通常最好保持 Target Allocator 和 OTel Operator 版本一致](https://cloud-native.slack.com/archives/C033BJ8BASU/p1709128862949249?thread_ts=1709081221.484429&cid=C033BJ8BASU)，以避免任何兼容性问题。如果你确实选择覆盖 Target Allocator 的基础镜像，可以通过在 `OpenTelemetryCollector` CR 中添加 `spec.targetAllocator.image` 来实现。你还可以通过添加 `spec.targetAllocator.replicas` 来指定副本数。这与是否覆盖 TA 镜像完全独立。

你的代码看起来像这样：

```yaml
apiVersion: opentelemetry.io/v1alpha1
kind: OpenTelemetryCollector
metadata:
  name: otelcol
  namespace: mynamespace
spec:
  mode: statefulset
  targetAllocator:
    image: <ta_image_name>
    replicas: <number_of_replicas>
```

其中：

- `<ta_image_name>` 是来自容器仓库的有效 Target Allocator 镜像。
- `<number_of_replicas>` 是底层 Target Allocator 的 Pod 实例数

### Q9：如果不建议覆盖 Target Allocator 基础镜像，那为什么要这么做？

一个用例可能是[出于安全目的需要在自己的私有容器仓库中托管 Target Allocator 镜像的镜像](https://cloud-native.slack.com/archives/C033BJ8BASU/p1713894678225579)。

如果你确实需要从私有仓库引用 Target Allocator 镜像，你需要使用 `imagePullSecrets`。详情请参见[说明](https://github.com/open-telemetry/opentelemetry-operator?tab=readme-ov-file#using-imagepullsecrets)。注意你不需要为 Target Allocator 创建 `serviceAccount`，因为如果你不自己创建，系统会自动为你创建一个（参见 [Q7](#q7-使用-target-allocator-需要创建-serviceaccount-吗)）。

更多信息请查看 [Target Allocator API 文档](https://github.com/open-telemetry/opentelemetry-operator/blob/20d055590028d991e2cd241cbf21723e5609d842/docs/api/targetallocators.md?from_branch=main)。

### Q10：OTel Operator 自动插桩与支持语言的自动插桩之间有版本延迟吗？

如果有延迟，也很小，因为维护者尽量在每个发布周期中保持更新。请注意，一些语义约定存在破坏性变更，团队正努力避免破坏用户代码。详情请参见这个 [`#otel-operator` 讨论](https://cloud-native.slack.com/archives/C033BJ8BASU/p1713894678225579)。

## 总结

希望这篇文章有助于进一步揭开 OTel Operator 的神秘面纱。它确实涉及很多内容，OTel Operator 起初可能有些令人生畏，但了解一些基础知识将让你在使用这个强大工具的道路上走得更远。

如果你对 OTel Operator 有任何问题，我强烈建议你在 [CNCF Slack](https://communityinviter.com/apps/cloud-native/cncf) 的 [#otel-operator](https://cloud-native.slack.com/archives/C033BJ8BASU) 频道提问。维护者和贡献者非常友好，总是非常乐意回答我的问题！你也可以[联系我](https://bento.me/adrianamvillela)，我会尽力回答你的问题，或者指引你找到答案的人！
