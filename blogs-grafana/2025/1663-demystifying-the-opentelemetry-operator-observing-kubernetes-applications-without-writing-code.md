# 揭开 OpenTelemetry Operator 的面纱：不写代码也能观测 Kubernetes 应用

> 原文标题：Demystifying the OpenTelemetry Operator: Observing Kubernetes applications without writing code
> 原文链接：https://grafana.com/blog/demystifying-the-opentelemetry-operator-observing-kubernetes-applications-without-writing-code/
> 发布日期：2025-01-22

---


## 核心要点

- instrumentation 定义了每种受支持语言的默认设置，包括 OTLP endpoint（即我们的 collector service）
- OpenTelemetry Operator 旨在借助 operator 与 custom resource 这些广为人知的模式，为 Kubernetes 环境实现这一梦想
- Collector： 管理集群内运行的 OpenTelemetry Collector 实例的生命周期
- Instrumentation： 定义自动插桩应如何配置
- 在 /otel-auto-instrumentation-java 下挂载一个共享卷

## 导读

不写代码就能观测应用（即自动插桩，auto-instrumentation）这个承诺并不新鲜，而且极具吸引力：在集群里跑一条命令，应用的遥测数据立刻就开始流到你的可观测性后端。你还能要求更多吗？（全文分 7 个小节展开。）

---

[OpenTelemetry Operator](https://opentelemetry.io/docs/kubernetes/operator/) 旨在借助 operator 与 custom resource 这些广为人知的模式，为 Kubernetes 环境实现这一梦想。不过对新手来说，这种做法带来的复杂度可能让人望而生畏，尤其是当事情没有按预期工作时。

本文会讲解 OpenTelemetry Operator 的工作方式，并给出一步步的指南，演示如何用它为应用插桩。

![](https://grafana.com/media/blog/otel-operator/otel-operator-banner.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 概览

OpenTelemetry Operator 遵循 Kubernetes 的 [operator 模式](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/)。本质上，它是运行在你集群中的一个进程，负责监听 Kubernetes 事件。例如，operator 可能发现有一个新的 Pod 被创建，检查它的 manifest，然后根据某些条件（例如其 PodSpec 中是否出现特定 annotation）决定修改它、注入一个新的容器。

operator 通过 [custom resource](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/) 来配置。custom resource 是 Kubernetes 内置资源（如 “Service” 或 “Deployment”）的推广，允许用用户自定义的新资源类型来扩展 Kubernetes API。新的资源类型可以通过 [CustomResourceDefinition](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/) 添加，后者定义了每种具体资源类型的 schema。

就 OpenTelemetry Operator 而言，它会监听自己定义的 custom resource 的变更，包括：

- **Collector：** 管理集群内运行的 OpenTelemetry Collector 实例的生命周期。
- **Instrumentation：** 定义自动插桩应如何配置。

当检测到变更时，operator 会执行某些动作，例如创建/删除 Pod，或改变为应用插桩的方式。

下图示意 operator 的两种工作循环——一边管理 Collector，一边按 Instrumentation 配置注入 sidecar/agent：

```
                    ┌──────────────────────────────────────┐
                    │      OpenTelemetry Operator          │
                    │   (watch 集群事件 + CR 变更)         │
                    └───────┬──────────────────┬───────────┘
                            │                  │
              watch CR      │                  │  watch Pod 事件
                            ▼                  ▼
                 ┌────────────────────┐  ┌───────────────────────┐
                 │ CR: OpenTelemetry  │  │ Pod 上出现            │
                 │     Collector      │  │ instrumentation.*     │
                 │ CR: Instrumentation│  │ annotation?           │
                 └─────────┬──────────┘  └──────────┬────────────┘
                           │                        │ yes
                           ▼                        ▼
                 ┌────────────────────┐  ┌───────────────────────┐
                 │ 创建/更新 Collector│  │ mutate Pod:           │
                 │ Deployment/Service │  │ initContainer + 共享卷│
                 │ /ConfigMap ...     │  │ + OTEL_* 环境变量     │
                 └────────────────────┘  └───────────────────────┘
```

现在我们已经理解了 operator 做什么，接下来看如何使用它。

## 安装

第一步是在集群中运行 OpenTelemetry Operator。为便于演示，本文使用 kind——一个用于运行轻量本地 Kubernetes 集群的工具。

先创建一个新集群：

```bash
kind create cluster -n otel-onboarding
```

OpenTelemetry Operator 要求存在特定名称、特定格式的 secret，这可以通过 cert-manager 或 OpenShift 自带的版本完成。我们把 [cert-manager](https://cert-manager.io/) 加入集群：

```bash
kubectl --context kind-otel-onboarding apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.16.1/cert-manager.yaml
```

**注意：** cert-manager 需要一些时间才能完全启动。为确保可以进行下一步，请运行：

```bash
kubectl --context kind-otel-onboarding wait --for=condition=Available deployments/cert-manager -n cert-manager
```

现在我们准备好安装 operator 了：

```bash
kubectl --context kind-otel-onboarding apply -f https://github.com/open-telemetry/opentelemetry-operator/releases/latest/download/opentelemetry-operator.yaml
```

这会运行 operator，并安装全部所需的 CustomResourceDefinition 等。我们的 operator 现在跑起来了，但还没做多少事。是时候加一个 collector 了！

> 注意：你也可以使用 [OpenTelemetry Operator Helm chart](https://github.com/open-telemetry/opentelemetry-helm-charts/tree/main/charts/opentelemetry-operator) 来安装。

## OpenTelemetry Collector

collector 会帮我们在把遥测信号（traces、metrics 与 logs）发送到后端之前，进行批处理、加工与转换。幸运的是，OpenTelemetry Operator 已经知道如何安装和配置 OpenTelemetry Collector。我们只需创建一个带配置的 manifest，剩下的它都会处理。

```yaml
kubectl --context kind-otel-onboarding apply -f - <<-"EOF"
apiVersion: opentelemetry.io/v1beta1
kind: OpenTelemetryCollector
metadata:
  name: otel-collector
spec:
  image: otel/opentelemetry-collector-contrib:latest
  env:
    - name: OTLP_ENDPOINT
      value: '<my_value>'
  config:
    receivers:
      otlp:
        protocols:
          grpc:
            endpoint: 0.0.0.0:4317
          http:
            endpoint: 0.0.0.0:4318
    processors:
      batch: {}
    exporters:
      otlphttp:
        endpoint: '${env:OTLP_ENDPOINT}'
    service:
      pipelines:
        traces:
          receivers:  [otlp]
          processors: [batch]
          exporters:  [otlphttp]
        metrics:
          receivers:  [otlp]
          processors: [batch]
          exporters:  [otlphttp]
        logs:
          receivers:  [otlp]
          processors: [batch]
          exporters:  [otlphttp]
EOF
```

把 `OTLP_ENDPOINT` 的值从 `<my_value>` 替换成你希望发送信号的 backend URL。

这一步会创建 Deployment、Service、ConfigMap、ServiceAccount、ClusterRole 与 ClusterRoleBinding 等资源。

在本例中，我们使用的是 [opentelemetry-collector-contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib)，它是打包了额外组件的 collector 发行版。

> 💡 **译注**：`OpenTelemetryCollector` 这个 CR 里的 `spec.config` 就是标准的 Collector 配置三段式：`receivers`（接收）→ `processors`（处理）→ `exporters`（导出），由 `service.pipelines` 把三者按 signal 类型串成 pipeline。operator 会把它渲染成一个 ConfigMap 并挂载给自动创建的 Collector Deployment。

## Instrumentation

collector 跑起来之后，我们就可以设置自动插桩了。第一步是告诉 operator 如何为应用插桩。我们用 custom resource 来完成：

```yaml
kubectl --context kind-otel-onboarding apply -f - <<-"EOF"
apiVersion: opentelemetry.io/v1alpha1
kind: Instrumentation
metadata:
  name: my-instrumentation
spec:
  exporter:
    endpoint: http://otel-collector:4318
  env:
    - name: OTEL_EXPORTER_OTLP_HEADERS
      value: 'Authorization=Basic x'

  python:
    env:
      - name: OTEL_EXPORTER_OTLP_ENDPOINT
        value: http://otel-collector:4318
  dotnet:
    env:
      - name: OTEL_EXPORTER_OTLP_ENDPOINT
        value: http://otel-collector:4318
  java:
    env:
      - name: OTEL_EXPORTER_OTLP_ENDPOINT
        value: http://otel-collector:4317
  nodejs:
    env:
      - name: OTEL_EXPORTER_OTLP_ENDPOINT
        value: http://otel-collector:4317
EOF
```

OpenTelemetry Operator 会把自动插桩的 agent/SDK 注入到运行中的 Pod 里。我们刚创建的 custom resource `my-instrumentation` 定义了每种受支持语言的默认设置，包括 OTLP endpoint（即我们的 collector service）。还可以指定更多自动插桩指令（文档见[此处](https://github.com/open-telemetry/opentelemetry-operator#opentelemetry-auto-instrumentation-injection)）。operator 会用这些信息为运行中的 Pod 添加正确的环境变量与库。

不过，我们还没有完成。OpenTelemetry Operator 已经运行了一个 OpenTelemetry Collector，也知道如何为所有受支持语言自动插桩，但它怎么知道该给哪些 Pod 或应用插桩？为此，我们需要为这些应用的 deployment manifest 设置一些 annotation。

## Annotation 与 resource attribute

annotation 用于向 OpenTelemetry Operator 表明我们想为某个应用插桩，并指定它的 resource attribute，例如 [service.name](http://service.name)。

我们建议通过 `resource.opentelemetry.io/*` annotation 传递 resource attribute，并让 OpenTelemetry Operator 生成一个基于容器、Pod 与命名空间名称的 `service.instance.id`。对于 `service.name` 这类 resource attribute，也可以依赖 OpenTelemetry Operator 的命名策略，它会挑选诸如 `app.kubernetes.io/name` label 或 deployment 名称之类的合理默认值，详见[文档](https://github.com/open-telemetry/opentelemetry-operator/tree/v0.116.0?tab=readme-ov-file#configure-resource-attributes)。

annotation 添加在 Kubernetes deployment 的 spec 部分。务必把它们加在 PodSpec（`spec/template/metadata/annotations`）里，而不是主 `metadata` 部分，如下例所示。

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
 name: my-app
spec:
  template:
    metadata:
      annotations:
        resource.opentelemetry.io/service.name: "adservice"
        resource.opentelemetry.io/service.namespace: "ecommerce"
        resource.opentelemetry.io/service.version: "1.2.3"
        resource.opentelemetry.io/deployment.environment.name: "production"
...
```

每种语言都有自己的插桩 annotation。下面逐个说明，并讨论一些注意事项。

在 Java 中，使用如下 annotation：

```yaml
instrumentation.opentelemetry.io/inject-java: "true"
```

operator 会对带有该 annotation 的 Pod 做以下改动：

- 在 `/otel-auto-instrumentation-java` 下挂载一个共享卷。
- 注入一个 init container。该 init container 会把 `javaagent.jar`（Java 自动插桩 agent）复制到共享卷。
- 把环境变量 `JAVA_TOOL_OPTIONS` 设为 `-javaagent:/otel-auto-instrumentation-java/javaagent.jar`，从而在运行时有效地注入 agent。
- 用我们 Instrumentation custom resource 中定义的配置，设置其余 `OTEL_*` 环境变量。

结果与手工改造应用以使用 OpenTelemetry Java agent 相同，开箱即得 traces、metrics 与 logs 的自动插桩。

对 Python 应用来说，一个重要的考虑点是 Docker 镜像使用的 C 库。这可能因应用而异，不同发行版使用不同的 `libc` 实现。operator 注入的 runtime 必须与我们的应用镜像针对同一种 `libc` 变体编译。以下是一些常见 Linux 发行版与对应的 `libc` 实现：

- `glibc`：Ubuntu、Red Hat、Arch 及其衍生版
- `musl`：Alpine

使用 `glibc` 的镜像需要标注：

```yaml
instrumentation.opentelemetry.io/inject-python: "true"
instrumentation.opentelemetry.io/otel-python-platform: "glibc"
```

使用 `musl` 的镜像需要标注：

```yaml
instrumentation.opentelemetry.io/inject-python: "true"
instrumentation.opentelemetry.io/otel-python-platform: "musl"
```

当发现 annotation 时，operator 会做以下事情：

- 在 `/otel-auto-instrumentation-python` 下挂载一个共享卷。
- 注入一个 init container。该 init container 会把 `/autoinstrumentation/.` 复制到共享卷。它实际上包含一个已经设置好插桩的替代 runtime。
- 把环境变量 `PYTHONPATH` 设为新复制进来的 runtime。
- 用我们 Instrumentation custom resource 中定义的配置，设置其余 `OTEL_*` 属性。

容器镜像使用的 C 库对 .NET 应用同样重要。

在这种情况下，使用 `glibc` 的应用需要标注：

```yaml
instrumentation.opentelemetry.io/inject-dotnet: true
instrumentation.opentelemetry.io/otel-dotnet-auto-runtime: linux-x64
```

使用 `musl` 的应用需要标注：

```yaml
instrumentation.opentelemetry.io/inject-dotnet: true
instrumentation.opentelemetry.io/otel-dotnet-auto-runtime: linux-musl-x64
```

当发现 annotation 时，operator 会做以下事情：

- 在 `/otel-auto-instrumentation-dotnet` 下挂载一个共享卷。
- 注入一个 init container。该 init container 会把 `/autoinstrumentation/.` 复制到共享卷。其中包含自动插桩所需的启动钩子与额外库。
- 设置若干启用自动插桩所需的环境变量，包括 `DOTNET_STARTUP_HOOKS` 与 `DOTNET_ADDITIONAL_DEPS`。
- 用我们 Instrumentation custom resource 中定义的配置，设置其余 `OTEL_*` 属性。

  对于 NodeJS 应用，只需一个 annotation：

  ```yaml
  instrumentation.opentelemetry.io/inject-nodejs: "true"
  ```

当发现该 annotation 时，operator 会对 Pod 做以下改动：

- 在 `/otel-auto-instrumentation-nodejs` 下挂载一个共享卷。
- 注入一个 init container。该 init container 会把 `/autoinstrumentation/.` 复制到共享卷。其中包含 JavaScript 的自动插桩库。
- 把环境变量 `NODE_OPTIONS` 设为 `--require /otel-auto-instrumentation-nodejs/autoinstrumentation.js`。这会为我们的应用注入自动插桩。
- 用我们 Instrumentation custom resource 中定义的配置，设置其余 `OTEL_*` 属性。

  Go 自动插桩采用基于 eBPF 与 sidecar 容器的另一种方式。在写作本文时，它还没有准备好用于生产。敬请关注未来的新进展！

下图归纳了从“Pod 带 annotation 被创建”到“agent 生效并上报”的完整时序：

```
  kubectl apply       API server          operator             kubelet
       │                  │                   │                   │
       │──Deployment─────▶│                   │                   │
       │                  │──Pod created─────▶│                   │
       │                  │                   │  读取 annotation  │
       │                  │                   │  + Instrumentation│
       │                  │◀──mutating webhook│                   │
       │                  │   (加 initContainer                  │
       │                  │    + 共享卷 + env) │                   │
       │                  │──────────────────────────────────────▶│
       │                  │                   │                   │ 运行 init
       │                  │                   │                   │ 复制 agent
       │                  │                   │                   │      │
       │                  │                   │                   │      ▼
       │                  │                   │                   │ 启动应用
       │                  │                   │                   │ + agent
       │                  │                   │                   │      │
       │                  │                   │◀──OTLP export──────────┘
```

operator 通过 mutating webhook 在 Pod 落地前改写它的 spec，随后 init container 把 agent 复制到共享卷，应用进程启动时便自动挂载了 agent。

## Grafana Cloud

作为参考，我们准备了一个 GitHub [仓库](https://github.com/grafana/otel-operator-demo)，其中包含本文所有步骤的可运行 demo，已预配置为把遥测发送到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) stack，并可直接配合 [Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt) 使用。这应该能帮你迅速上手。

![](https://grafana.com/media/blog/otel-operator/otel-operator-grafana-cloud.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 放心开始使用 OpenTelemetry Operator

如你所见，OpenTelemetry Operator 并非黑魔法。希望通过更好地理解它做什么、如何工作，你能更有信心地利用它提供的便利，例如把应用开发与插桩解耦（后者可以交给独立团队负责），以及管理 collector 的生命周期。此外，当事情没有按预期工作时，你也会更清楚该去哪里排查。

祝自动插桩愉快！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、Dashboard 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

## 总结

**关键结论**

- instrumentation 定义了每种受支持语言的默认设置，包括 OTLP endpoint（即我们的 collector service）
- OpenTelemetry Operator 旨在借助 operator 与 custom resource 这些广为人知的模式，为 Kubernetes 环境实现这一梦想
- Collector： 管理集群内运行的 OpenTelemetry Collector 实例的生命周期

**行文脉络**

- 概览
- 安装
- OpenTelemetry Collector
- Instrumentation
- Annotation 与 resource attribute
- Grafana Cloud
- 放心开始使用 OpenTelemetry Operator

*（本段由正文结构与核心要点自动整理。）*
