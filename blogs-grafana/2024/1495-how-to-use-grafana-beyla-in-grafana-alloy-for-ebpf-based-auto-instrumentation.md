# 如何在 Grafana Alloy 中使用 Grafana Beyla 做基于 eBPF 的自动插桩

> 原文标题：How to use Grafana Beyla in Grafana Alloy for eBPF-based auto-instrumentation
> 原文链接：https://grafana.com/blog/how-to-use-grafana-beyla-in-grafana-alloy-for-ebpf-based-auto-instrumentation/
> 发布日期：2024-05-22

---


## 核心要点

- 随着 Grafana Beyla 1.2 发布，我们宣布了 Beyla 对 Kubernetes 的原生支持
- 本月发布的 Grafana Alloy 1.1 就带有 Grafana Beyla 1.5
- 为了演示这如何工作，我们重温 Beyla 1.2 发布博客中的一个例子
- 假设你有一个正在运行的服务，它接收 HTTP 请求并监听 8080 端口
- 在这份配置里，beyla.ebpf 组件为监听 8080 端口的服务插桩

## 导读

在上个月的 GrafanaCON 上，我们[发布了 Grafana Alloy](https://grafana.com/blog/2024/04/09/grafana-alloy-opentelemetry-collector-with-prometheus-pipelines/?pg=how-to-use-grafana-beyla-in-grafana-alloy-for-ebpf-based-auto-instrumentation&plcmt=in-text)——我们基于 OpenTelemetry Collector 的开源发行版。Alloy 是一个 100% 兼容 OTLP 的遥测采集器，为 OpenTelemetry 与 Prometheus 两种遥测格式提供原生 pipeline，支持指标、日志、trace 与 profile。（全文分 3 个小节展开。）

---

今天，我们很高兴地分享：[Grafana Beyla](https://grafana.com/blog/2023/09/13/grafana-beyla-open-source-ebpf-auto-instrumentation/?pg=how-to-use-grafana-beyla-in-grafana-alloy-for-ebpf-based-auto-instrumentation&plcmt=in-text) 现在已作为默认的、基于 eBPF 的应用自动插桩方案在 Grafana Alloy 中可用。借助它，Alloy 用户能自动采集运行中服务的指标与 trace，并接入现有的遥测 pipeline。本月发布的 [Grafana Alloy 1.1](https://github.com/grafana/alloy/releases) 就带有 Grafana Beyla 1.5。

本文会走几个在 Grafana Alloy 中使用 Grafana Beyla 的例子，包括如何从运行中的服务获取 RED 指标，以及如何在 Kubernetes 中自动为应用插桩。

## 从运行中的服务获取 RED 指标

假设你有一个正在运行的服务，它接收 HTTP 请求并监听 8080 端口。通常，你需要在服务里引入 Prometheus client 库，并在代码中插桩才能采集 RED 指标。

用下面这份配置，你可以在不改代码的前提下从服务获取 RED 指标：

```hcl
beyla.ebpf "default" {
    open_port = "8080"
}

prometheus.scrape "beyla" {
  targets = beyla.ebpf.default.targets
  forward_to = [prometheus.remote_write.demo.receiver]
}

prometheus.remote_write "demo" {
  endpoint {
    url = <PROMETHEUS_REMOTE_WRITE_URL>

    basic_auth {
      username = <USERNAME>
      password = <PASSWORD>
    }
  }
}
```

在这份配置里，`beyla.ebpf` 组件为监听 8080 端口的服务插桩。`open_port` 参数接受端口范围、单个端口，或用逗号分隔的端口列表，因此你可以一次为多个服务插桩。你也可以用 `executable_name` 参数指定要插桩服务的可执行文件路径。

`prometheus.scrape` 组件从 `beyla.ebpf` 组件抓取指标，并转发到 Prometheus remote write endpoint。

请把 `<PROMETHEUS_REMOTE_WRITE_URL>`、`<USERNAME>` 与 `<PASSWORD>` 替换为你的 Prometheus remote write endpoint URL、用户名与密码。

你需要用 `sudo` 权限运行 Alloy，基于 eBPF 的插桩才能工作。

关于配置选项的更多细节，请参阅 [Grafana Alloy beyla.ebpf 组件文档](https://grafana.com/docs/alloy/latest/reference/components/beyla.ebpf/?pg=how-to-use-grafana-beyla-in-grafana-alloy-for-ebpf-based-auto-instrumentation&plcmt=in-text)。

## 在 Kubernetes 中自动为应用插桩

随着 [Grafana Beyla 1.2 发布](https://grafana.com/blog/2024/01/24/grafana-beyla-1.2-release-ebpf-auto-instrumentation-with-full-kubernetes-support/?pg=how-to-use-grafana-beyla-in-grafana-alloy-for-ebpf-based-auto-instrumentation&plcmt=in-text)，我们宣布了 Beyla 对 Kubernetes 的原生支持。现在借助 Grafana Alloy，你可以用 Helm chart 在 Kubernetes 集群中部署 Beyla，并自动为应用插桩。

为了演示这如何工作，我们重温 [Beyla 1.2 发布博客](https://grafana.com/blog/2024/01/24/grafana-beyla-1.2-release-ebpf-auto-instrumentation-with-full-kubernetes-support/?pg=how-to-use-grafana-beyla-in-grafana-alloy-for-ebpf-based-auto-instrumentation&plcmt=in-text)中的一个例子。

### 1. 在 Kubernetes 中准备 Alloy 环境

你需要在 Kubernetes 集群中安装 Grafana Alloy 的 Helm chart。

```bash
helm install --namespace alloy alloy grafana/alloy
```

这条命令把 Grafana Alloy Helm chart 安装到 `alloy` namespace。

### 2. 部署服务

你可以为 Kubernetes 集群中任何 HTTP、HTTPS 或 gRPC 服务插桩。你可以使用 Grafana Beyla 仓库里的 [`sampleapps.yml`](https://github.com/grafana/beyla/blob/main/examples/alloy/sampleapps.yml) [文件](https://github.com/grafana/beyla/blob/main/examples/alloy/sampleapps.yml)，用 `kubectl apply -f sampleapps.yml` 命令部署它。

### 3. 配置凭据

Alloy 可以把指标与 trace 导出到任何 OpenTelemetry endpoint，也可以把指标暴露为 Prometheus endpoint。不过，我们推荐使用 Grafana Cloud 中的 Grafana Tempo remote write endpoint。（还没有免费的 Grafana Cloud 账号？[今天就注册一个](https://grafana.com/auth/sign-up/create-user?pg=how-to-use-grafana-beyla-in-grafana-alloy-for-ebpf-based-auto-instrumentation&plcmt=in-text)）

在 Grafana Cloud portal 中找到 **Tempo** 卡片，点击 **Send Traces**。

创建一个 `secrets.yml` 文件，放入你用于 Prometheus 与 Tempo remote write 的 Grafana Cloud 凭据。用 `kubectl apply -f secrets.yml` 命令部署它。

```yaml
apiVersion: v1
kind: Secret
metadata:
  namespace: alloy
  name: grafana-credentials
type: Opaque
stringData:
  tempo-rw-user: "tempo-user"
  tempo-rw-pwd: "tempo-pwd"
```

### 4. 用 Alloy 配置创建 ConfigMap

把以下内容复制到文件里（例如 `config.alloy`），并用命令 `kubectl create configmap --namespace alloy alloy-config "--from-file=config.alloy=./config.alloy"` 部署它。

```hcl
beyla.ebpf "default" {
    attributes {
     kubernetes {
         enable = "true"
     }
    }

    discovery {
     services {
         exe_path   = "http"
         open_ports = "80"
     }
    }

    output {
     traces = [otelcol.processor.batch.default.input]
    }
}

otelcol.processor.batch "default" {
    output {
    traces  = [otelcol.exporter.otlp.grafana_cloud_tempo.input]
    }
}

otelcol.exporter.otlp "grafana_cloud_tempo" {
    client {
     endpoint = "tempo-us-central1.grafana.net:443"
     auth   = otelcol.auth.basic.grafana_cloud_tempo.handler
    }
}

otelcol.auth.basic "grafana_cloud_tempo" {
    username = env("TEMPO_REMOTE_WRITE_USERNAME")
    password = env("TEMPO_REMOTE_WRITE_PASSWORD")
}
```

在这份配置中，Beyla 被配置为给 Kubernetes 集群中运行的服务插桩，并把 trace 发送到 Grafana Cloud Traces。

`discovery > services > exe_path` 参数指定要插桩服务的可执行文件路径。`discovery > services > open_ports` 参数指定服务监听的端口。

指标与 trace 可以用承载被自动插桩服务的 Kubernetes 实体的元数据来装饰。要启用这个特性，把 `attributes > kubernetes > enable` 参数设为 `true`。

Beyla 组件的 `output` 部分指定 trace 应发送到 `otelcol.exporter.otlp`。`otelcol.exporter.otlp` 部分则配置 OTLP exporter 把 trace 发到 Grafana Cloud Tempo。

### 5. 用 Helm 部署 Alloy

创建一个 `values.yaml` 文件，放入 Alloy Helm chart 的配置。你可以参考 Grafana Beyla GitHub 仓库里的 [`values.yaml`](https://github.com/grafana/beyla/blob/main/examples/alloy/values.yaml) [文件](https://github.com/grafana/beyla/blob/main/examples/alloy/values.yaml)，然后用命令 `helm upgrade --namespace alloy alloy grafana/alloy -f values.yaml` 部署它。

请注意：

- 要以 DaemonSet 模式运行，Beyla 需要访问节点上的所有进程。因此 `controller` 部分设置了 `hostPID: true`。
- Beyla 容器以特权方式运行，因为它需要执行加载 BPF 程序、创建 BPF map 等特权操作。因此 `securityContext` 部分设置了 `privileged: true`。若要以 `unprivileged` 容器（即不带 `privileged: true` 选项）运行 Beyla，请参阅[以非特权方式部署 Beyla 指南](https://grafana.com/docs/beyla/latest/setup/kubernetes/?pg=how-to-use-grafana-beyla-in-grafana-alloy-for-ebpf-based-auto-instrumentation&plcmt=in-text#deploy-beyla-unprivileged)。
- `extraEnv` 部分为 Tempo remote write 凭据设置环境变量。

### 6. 测试这套配置

让第一步的 `kubectl port-forward` 命令继续运行，测试这两个 web server 实例。例如：

```bash
curl http://localhost:8080
curl http://localhost:8080/foo
curl http://localhost:8081
curl http://localhost:8081/foo
```

现在进入 Grafana Cloud 中的实例，在左侧面板的 **Explore** 部分选择 trace 的数据源（通常命名为 `grafanacloud-<your user name>-traces`）。

选择 traces 数据源

要搜索所有 trace，在查询栏选中 **Search** 框，表单留空，点击 **Run query**。

搜索系统中的所有 trace

这会显示 `docs` 实例（8081 端口）的 trace。你可能会看到自己服务的 trace，但不应看到 `website` 服务的 trace，因为它没有被 Beyla 插桩。

Grafana Cloud 的 trace 列表

在 trace 详情中，trace 的 resource attribute 会用运行被插桩服务的 Kubernetes Pod 的元数据来装饰。

trace 的详情

下图示意这套 Kubernetes 部署中 Beyla 的数据通路：

```
  ┌───────────────────── Kubernetes Node ─────────────────────┐
  │                                                           │
  │  ┌──────────────────────┐    ┌─────────────────────────┐  │
  │  │ 业务 Pod             │    │ Alloy DaemonSet Pod     │  │
  │  │ ┌──────────────────┐ │    │ ┌─────────────────────┐ │  │
  │  │ │ app (port 80)    │ │    │ │ beyla.ebpf          │ │  │
  │  │ └────────┬─────────┘ │    │ │  (eBPF 内核态挂载)  │ │  │
  │  │          │ syscalls  │    │ └──────────┬──────────┘ │  │
  │  └──────────┼───────────┘    │            │            │  │
  │             │  hostPID:true  │            ▼            │  │
  │             └───────────────▶│  otelcol.processor.     │  │
  │                              │  batch                  │  │
  │                              │            │            │  │
  │                              │            ▼            │  │
  │                              │  otelcol.exporter.otlp  │  │
  │                              └────────────┼────────────┘  │
  └───────────────────────────────────────────┼───────────────┘
                                              │ OTLP/443
                                              ▼
                                  ┌────────────────────────┐
                                  │ Grafana Cloud Tempo    │
                                  │ (trace 存储 + Explore) │
                                  └────────────────────────┘
```

## 下一步是什么？

本文中，我们走了一遍如何在 Grafana Alloy 中使用 Grafana Beyla 从运行中的服务获取 RED 指标，以及如何在 Kubernetes 中自动为应用插桩。

未来，我们计划为 Beyla 增加更多配置选项，让用户能自定义应用的插桩方式。我们也计划支持更多可自动插桩的协议。最后，在后续版本的 Beyla 中，我们计划支持更多基于 eBPF 的能力，例如网络监控。敬请期待更多更新！

> 💡 **译注**：RED 指标指 **R**ate（请求速率）、**E**rrors（错误率）、**D**uration（响应时长）三个服务端视角的黄金指标。基于 eBPF 的自动插桩（如 Beyla）在内核层拦截 socket 系统调用，从而在完全不改应用代码、不加载语言 agent 的情况下还原 HTTP/gRPC 请求的这三项数据——代价是拿不到应用内部函数级的细节，这部分仍需 OpenTelemetry SDK 或 Pyroscope 补足。

---

## 总结

**关键结论**

- 随着 Grafana Beyla 1.2 发布，我们宣布了 Beyla 对 Kubernetes 的原生支持
- 本月发布的 Grafana Alloy 1.1 就带有 Grafana Beyla 1.5
- 为了演示这如何工作，我们重温 Beyla 1.2 发布博客中的一个例子

**行文脉络**

- 从运行中的服务获取 RED 指标
- 在 Kubernetes 中自动为应用插桩
- 下一步是什么？

*（本段由正文结构与核心要点自动整理。）*
