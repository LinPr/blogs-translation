# 创建具备运行时可观测性的 Kubernetes 集群

> 原文标题：Creating a Kubernetes Cluster with Runtime Observability
> 原文链接：https://opentelemetry.io/blog/2023/k8s-runtime-observability/
> 发布日期：2023-05-18

---

## 核心要点

- Kubernetes 的日志和指标观测能力已经很成熟，但应用级别的分布式追踪支持是近年来的新进展
- samplingRatePerMillion：采样率，单位为百万分之一（1000000 = 100%）
- APIServerTracing：启用 API Server 追踪（v1.27 中为 beta）
- KubeletTracing：启用 Kubelet 追踪（v1.27 中为 beta）
- endpoint：OpenTelemetry Collector 的地址

## 导读

本文由 [Sebastian Choren](https://github.com/schoren)、[Adnan Rahić](https://github.com/adnanrahic) 与 [Ken Hamric](https://github.com/kdhamric) 联合贡献。（全文分 5 个小节展开。）

---

[Kubernetes](https://kubernetes.io/) 是云原生领域广泛使用的开源系统，用于在云中部署和扩缩容器化应用。它观测日志和指标的能力早已[广为人知并有据可查](https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-usage-monitoring/)，但其在应用链路追踪（traces）方面的可观测性却是新近才出现的。

以下是 Kubernetes 生态系统近期相关进展的简要回顾：

- 最早的相关讨论始于 2018 年 12 月，首个 PR 是关于[实现插桩](https://github.com/Monkeyanator/kubernetes/pull/15)。
- 2020 年 1 月创建了一份 KEP（Kubernetes Enhancement Proposal，Kubernetes 增强提案），随后将其范围限定在 API Server（[KEP 647 - API Server Tracing](https://github.com/kubernetes/enhancements/tree/f52255413e79b6905fd074370611c0841cb8effe/keps/sig-instrumentation/647-apiserver-tracing?from_branch=master)）；2021 年 7 月又提出了一份针对 Kubelet 的新 KEP（[KEP 2831 Kubelet Tracing](https://github.com/kubernetes/enhancements/tree/f52255413e79b6905fd074370611c0841cb8effe/keps/sig-instrumentation/2831-kubelet-tracing?from_branch=master)）。
- [etcd](https://github.com/etcd-io/etcd)（Kubernetes 用它作为内部数据存储）于 2020 年 11 月开始讨论追踪能力（[Add Distributed Tracing using OpenTelemetry](https://github.com/etcd-io/etcd/issues/12460)），并在 2021 年 5 月[合并了首个版本](https://github.com/etcd-io/etcd/pull/12919)。
- [containerd](https://github.com/containerd/containerd) 和 [CRI-O](https://github.com/cri-o/cri-o) 这两种 Kubernetes 容器运行时接口在 2021 年开始实现追踪（[CRI-O 在 2021 年 4 月](https://github.com/cri-o/cri-o/issues/4734)，[containerd 在 2021 年 8 月](https://github.com/containerd/containerd/pull/5731)）。
- API Server 追踪于 [v1.22 进入 alpha](https://github.com/kubernetes/enhancements/blob/f52255413e79b6905fd074370611c0841cb8effe/keps/sig-instrumentation/647-apiserver-tracing/kep.yaml?from_branch=master#L26)（2021 年 8 月），并于 [v1.27 进入 beta](https://github.com/kubernetes/kubernetes/blob/29e4f5a893bf47c608aa8593ae6e67d20b0fd775/CHANGELOG/CHANGELOG-1.27.md?from_branch=master)（2023 年 4 月）。
- Kubelet 追踪于 [v1.25 进入 alpha](https://github.com/kubernetes/enhancements/blob/f52255413e79b6905fd074370611c0841cb8effe/keps/sig-instrumentation/2831-kubelet-tracing/kep.yaml?from_branch=master#L29)（2022 年 8 月），并于 [v1.27 进入 beta](https://github.com/kubernetes/kubernetes/blob/29e4f5a893bf47c608aa8593ae6e67d20b0fd775/CHANGELOG/CHANGELOG-1.27.md?from_branch=master)（2023 年 4 月）。

在调研 Kubernetes 追踪现状时，我们发现记录如何启用它的文章很少，比如 Kubernetes 博客上这篇关于 `kubelet` 可观测性的[文章](https://kubernetes.io/blog/2022/12/01/runtime-observability-opentelemetry/)。因此我们决定把调研结果整理出来，并提供一个分步指南，在本地搭建 Kubernetes 并查看 traces。

你将学会如何结合 Kubernetes 使用这套插桩，开始观测其 API（[kube-apiserver](https://kubernetes.io/docs/concepts/overview/components/#kube-apiserver)）、节点代理（[kubelet](https://kubernetes.io/docs/concepts/overview/components/#kubelet)）和容器运行时（[containerd](https://github.com/containerd/containerd)），方式是先在本地搭建一个可观测性环境，然后在本地安装一个开启追踪的 Kubernetes。

首先，在本地机器上安装以下工具：

- [Docker](https://www.docker.com/)：容器运行环境，让我们可以运行容器化的环境
- [k3d](https://k3d.io/)：用 Docker 运行 [k3s](https://k3s.io/)（一个轻量级 Kubernetes 发行版）的封装工具
- [kubectl](https://kubernetes.io/docs/reference/kubectl/)：用于与集群交互的 Kubernetes 命令行工具

## 搭建可观测性栈以监控 traces

要搭建可观测性栈，你将运行 OpenTelemetry（OTel）[Collector](https://opentelemetry.io/docs/collector/)，它是一个从不同应用接收遥测数据并把数据发送到追踪后端的工具。作为追踪后端，你将使用 [Jaeger](https://www.jaegertracing.io/)，一个开源的 trace 收集与查询工具。

> 💡 **译注**：Collector 是 OTel 的核心组件，按 receiver（接收）→ processor（处理）→ exporter（导出）的管道（pipeline）方式组织，用于接收、处理并转发遥测数据。下方配置即体现了这一流水线结构。

在你的机器上创建一个名为 `kubetracing` 的目录，创建一个名为 [otel-collector.yaml](https://github.com/kubeshop/tracetest/blob/33151f8df4bf708856ab9c564d849486eb45bbe2/examples/tracetesting-kubernetes/kubetracing/otel-collector.yaml?from_branch=main) 的文件，把下面的内容复制进去，保存到你喜欢的目录。

该文件会把 OpenTelemetry Collector 配置为以 OpenTelemetry 格式接收 traces，并导出到 Jaeger。

```yaml
receivers:
  otlp:
    protocols:
      grpc:
      http:
processors:
  probabilistic_sampler:
    hash_seed: 22
    sampling_percentage: 100
  batch:
    timeout: 100ms
exporters:
  logging:
    logLevel: debug
  otlp/jaeger:
    endpoint: jaeger:4317
    tls:
      insecure: true
service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [probabilistic_sampler, batch]
      exporters: [otlp/jaeger, logging]
```

> 💡 **译注**：`probabilistic_sampler` 是一种头部采样（head sampling）处理器，按百分比随机采样；`sampling_percentage: 100` 表示全量保留。OTLP 是 OpenTelemetry Protocol 的缩写，是 OTel 的标准数据传输协议。

之后，在同一目录下创建一个 [docker-compose.yaml](https://github.com/kubeshop/tracetest/blob/87c20b32e8cb0447e922037ba659ef487fc88369/examples/tracetesting-kubernetes/kubetracing/docker-compose.yaml?from_branch=main) 文件，其中包含两个容器，一个跑 Jaeger，另一个跑 OpenTelemetry Collector。

```yaml
services:
  jaeger:
    healthcheck:
      test:
        - CMD
        - wget
        - --spider
        - localhost:16686
      timeout: 3s
      interval: 1s
      retries: 60
    image: jaegertracing/all-in-one:latest
    restart: unless-stopped
    environment:
      - COLLECTOR_OTLP_ENABLED=true
    ports:
      - 16686:16686
  otel-collector:
    command:
      - --config
      - /otel-local-config.yaml
    depends_on:
      jaeger:
        condition: service_started
    image: otel/opentelemetry-collector:0.54.0
    ports:
      - 4317:4317
    volumes:
      - ./otel-collector.yaml:/otel-local-config.yaml
```

现在，在 `kubetracing` 目录下运行下面的命令来启动可观测性环境：

```bash
docker compose up
```

这会同时启动 Jaeger 和 OpenTelemetry Collector，让它们可以接收来自其他应用的 traces。

下图示意整体数据流向：

```
   Kubernetes 集群                        本地可观测性栈
  ┌───────────────────┐   OTLP/4317   ┌──────────────────┐
  │ kube-apiserver    │──────────────▶│ OTel Collector    │
  │ kubelet           │               │  receiver         │
  │ containerd        │               │  → processor      │
  └───────────────────┘               │  → exporter       │
                                      │     │             │
                                      │     ▼  OTLP/4317  │
                                      │  ┌────────┐       │
                                      │  │ Jaeger │       │
                                      │  └────────┘       │
                                      └──────────────────┘
```

## 创建具备运行时可观测性的 Kubernetes 集群

可观测性环境搭好之后，创建配置文件以在 `kube-apiserver`、`kubelet` 和 `containerd` 中启用 OpenTelemetry 追踪。

在 `kubetracing` 目录下创建一个名为 `config` 的子目录，里面放下面这两个文件。

第一个是 [apiserver-tracing.yaml](https://github.com/kubeshop/tracetest/blob/efb642fd82fb4187a8c14522bbcfc01d7f5739a6/examples/tracetesting-kubernetes/kubetracing/config/apiserver-tracing.yaml?from_branch=main)，其中包含 `kube-apiserver` 用来导出包含 Kubernetes API 执行数据的 traces 的配置。在该配置中，通过 `samplingRatePerMillion` 设置 API 以 100% 的采样率发送 traces。把 endpoint 设为 `host.k3d.internal:4317`，这样 `k3d/k3s` 创建的集群就能调用你机器上的另一个 API，也就是通过 `docker compose` 部署在 `4317` 端口上的 OpenTelemetry Collector。

```yaml
apiVersion: apiserver.config.k8s.io/v1beta1
kind: TracingConfiguration
endpoint: host.k3d.internal:4317
samplingRatePerMillion: 1000000 # 100%
```

第二个文件是 [kubelet-tracing.yaml](https://github.com/kubeshop/tracetest/blob/efb642fd82fb4187a8c14522bbcfc01d7f5739a6/examples/tracetesting-kubernetes/kubetracing/config/kubelet-tracing.yaml?from_branch=main)，它为 `kubelet` 提供额外配置。在这里你会启用特性门控 `KubeletTracing`（在 Kubernetes 1.27 中为 beta 特性，也是本文写作时的当前版本），并设置与 `kube-apiserver` 相同的追踪配置。

```yaml
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
featureGates:
  KubeletTracing: true
tracing:
  endpoint: host.k3d.internal:4317
  samplingRatePerMillion: 1000000 # 100%
```

回到 `kubetracing` 目录，创建最后一个文件 [config.toml.tmpl](https://github.com/kubeshop/tracetest/blob/33151f8df4bf708856ab9c564d849486eb45bbe2/examples/tracetesting-kubernetes/kubetracing/config.toml.tmpl?from_branch=main)，它是 `k3s` 用来配置 `containerd` 的模板文件。该文件与 `k3s` 默认使用的配置类似，只是在文件末尾多了两段用于配置 `containerd` 发送 traces 的内容。

```go-html-template
version = 2

[plugins."io.containerd.internal.v1.opt"]
  path = "{{ .NodeConfig.Containerd.Opt }}"
[plugins."io.containerd.grpc.v1.cri"]
  stream_server_address = "127.0.0.1"
  stream_server_port = "10010"
  enable_selinux = {{ .NodeConfig.SELinux }}
  enable_unprivileged_ports = {{ .EnableUnprivileged }}
  enable_unprivileged_icmp = {{ .EnableUnprivileged }}

{{- if .DisableCgroup}}
  disable_cgroup = true
{{end}}
{{- if .IsRunningInUserNS }}
  disable_apparmor = true
  restrict_oom_score_adj = true
{{end}}

{{- if .NodeConfig.AgentConfig.PauseImage }}
  sandbox_image = "{{ .NodeConfig.AgentConfig.PauseImage }}"
{{end}}

{{- if .NodeConfig.AgentConfig.Snapshotter }}
[plugins."io.containerd.grpc.v1.cri".containerd]
  snapshotter = "{{ .NodeConfig.AgentConfig.Snapshotter }}"
  disable_snapshot_annotations = {{ if eq .NodeConfig.AgentConfig.Snapshotter "stargz" }}false{{else}}true{{end}}
{{ if eq .NodeConfig.AgentConfig.Snapshotter "stargz" }}
{{ if .NodeConfig.AgentConfig.ImageServiceSocket }}
[plugins."io.containerd.snapshotter.v1.stargz"]
cri_keychain_image_service_path = "{{ .NodeConfig.AgentConfig.ImageServiceSocket }}"
[plugins."io.containerd.snapshotter.v1.stargz".cri_keychain]
enable_keychain = true
{{end}}
{{ if .PrivateRegistryConfig }}
{{ if .PrivateRegistryConfig.Mirrors }}
[plugins."io.containerd.snapshotter.v1.stargz".registry.mirrors]{{end}}
{{range $k, $v := .PrivateRegistryConfig.Mirrors }}
[plugins."io.containerd.snapshotter.v1.stargz".registry.mirrors."{{$k}}"]
  endpoint = [{{range $i, $j := $v.Endpoints}}{{if $i}}, {{end}}{{printf "%q" .}}{{end}}]
{{if $v.Rewrites}}
  [plugins."io.containerd.snapshotter.v1.stargz".registry.mirrors."{{$k}}".rewrite]
{{range $pattern, $replace := $v.Rewrites}}
    "{{$pattern}}" = "{{$replace}}"
{{end}}
{{end}}
{{end}}
{{range $k, $v := .PrivateRegistryConfig.Configs }}
{{ if $v.Auth }}
[plugins."io.containerd.snapshotter.v1.stargz".registry.configs."{{$k}}".auth]
  {{ if $v.Auth.Username }}username = {{ printf "%q" $v.Auth.Username }}{{end}}
  {{ if $v.Auth.Password }}password = {{ printf "%q" $v.Auth.Password }}{{end}}
  {{ if $v.Auth.Auth }}auth = {{ printf "%q" $v.Auth.Auth }}{{end}}
  {{ if $v.Auth.IdentityToken }}identitytoken = {{ printf "%q" $v.Auth.IdentityToken }}{{end}}
{{end}}
{{ if $v.TLS }}
[plugins."io.containerd.snapshotter.v1.stargz".registry.configs."{{$k}}".tls]
  {{ if $v.TLS.CAFile }}ca_file = "{{ $v.TLS.CAFile }}"{{end}}
  {{ if $v.TLS.CertFile }}cert_file = "{{ $v.TLS.CertFile }}"{{end}}
  {{ if $v.TLS.KeyFile }}key_file = "{{ $v.TLS.KeyFile }}"{{end}}
  {{ if $v.TLS.InsecureSkipVerify }}insecure_skip_verify = true{{end}}
{{end}}
{{end}}
{{end}}
{{end}}
{{end}}

{{- if not .NodeConfig.NoFlannel }}
[plugins."io.containerd.grpc.v1.cri".cni]
  bin_dir = "{{ .NodeConfig.AgentConfig.CNIBinDir }}"
  conf_dir = "{{ .NodeConfig.AgentConfig.CNIConfDir }}"
{{end}}

[plugins."io.containerd.grpc.v1.cri".containerd.runtimes.runc]
  runtime_type = "io.containerd.runc.v2"

[plugins."io.containerd.grpc.v1.cri".containerd.runtimes.runc.options]
  SystemdCgroup = {{ .SystemdCgroup }}

{{ if .PrivateRegistryConfig }}
{{ if .PrivateRegistryConfig.Mirrors }}
[plugins."io.containerd.grpc.v1.cri".registry.mirrors]{{end}}
{{range $k, $v := .PrivateRegistryConfig.Mirrors }}
[plugins."io.containerd.grpc.v1.cri".registry.mirrors."{{$k}}"]
  endpoint = [{{range $i, $j := $v.Endpoints}}{{if $i}}, {{end}}{{printf "%q" .}}{{end}}]
{{if $v.Rewrites}}
  [plugins."io.containerd.grpc.v1.cri".registry.mirrors."{{$k}}".rewrite]
{{range $pattern, $replace := $v.Rewrites}}
    "{{$pattern}}" = "{{$replace}}"
{{end}}
{{end}}
{{end}}

{{range $k, $v := .PrivateRegistryConfig.Configs }}
{{ if $v.Auth }}
[plugins."io.containerd.grpc.v1.cri".registry.configs."{{$k}}".auth]
  {{ if $v.Auth.Username }}username = {{ printf "%q" $v.Auth.Username }}{{end}}
  {{ if $v.Auth.Password }}password = {{ printf "%q" $v.Auth.Password }}{{end}}
  {{ if $v.Auth.Auth }}auth = {{ printf "%q" $v.Auth.Auth }}{{end}}
  {{ if $v.Auth.IdentityToken }}identitytoken = {{ printf "%q" $v.Auth.IdentityToken }}{{end}}
{{end}}
{{ if $v.TLS }}
[plugins."io.containerd.grpc.v1.cri".registry.configs."{{$k}}".tls]
  {{ if $v.TLS.CAFile }}ca_file = "{{ $v.TLS.CAFile }}"{{end}}
  {{ if $v.TLS.CertFile }}cert_file = "{{ $v.TLS.CertFile }}"{{end}}
  {{ if $v.TLS.KeyFile }}key_file = "{{ $v.TLS.KeyFile }}"{{end}}
  {{ if $v.TLS.InsecureSkipVerify }}insecure_skip_verify = true{{end}}
{{end}}
{{end}}
{{end}}

{{range $k, $v := .ExtraRuntimes}}
[plugins."io.containerd.grpc.v1.cri".containerd.runtimes."{{$k}}"]
  runtime_type = "{{$v.RuntimeType}}"
[plugins."io.containerd.grpc.v1.cri".containerd.runtimes."{{$k}}".options]
  BinaryName = "{{$v.BinaryName}}"
{{end}}

[plugins."io.containerd.tracing.processor.v1.otlp"]
  endpoint = "host.k3d.internal:4317"
  protocol = "grpc"
  insecure = true

[plugins."io.containerd.internal.v1.tracing"]
  sampling_ratio = 1.0
  service_name = "containerd"
```

创建好这些文件后，在 `kubetracing` 目录下打开一个终端并运行 `k3d` 来创建集群。运行该命令前，请把 `[CURRENT_PATH]` 占位符替换为 `kubetracing` 目录的完整路径。你可以在该目录下的终端里执行 `echo $PWD` 来获取它。

```bash
k3d cluster create tracingcluster \
  --image=rancher/k3s:v1.27.1-k3s1 \
  --volume '[CURRENT_PATH]/config.toml.tmpl:/var/lib/rancher/k3s/agent/etc/containerd/config.toml.tmpl@server:*' \
  --volume '[CURRENT_PATH]/config:/etc/kube-tracing@server:*' \
  --k3s-arg '--kube-apiserver-arg=tracing-config-file=/etc/kube-tracing/apiserver-tracing.yaml@server:*' \
  --k3s-arg '--kube-apiserver-arg=feature-gates=APIServerTracing=true@server:*' \
  --k3s-arg '--kubelet-arg=config=/etc/kube-tracing/kubelet-tracing.yaml@server:*'
```

该命令会创建一个版本为 `v1.27.1` 的 Kubernetes 集群，并在你的机器上用三个 Docker 容器启动它。如果你现在运行 `kubectl cluster-info`，会看到如下输出：

```text
Kubernetes control plane is running at https://0.0.0.0:60503
CoreDNS is running at https://0.0.0.0:60503/api/v1/namespaces/kube-system/services/kube-dns:dns/proxy
Metrics-server is running at https://0.0.0.0:60503/api/v1/namespaces/kube-system/services/https:metrics-server:https/proxy
```

回到可观测性环境的日志，你应该会看到一些 Kubernetes 内部操作的 spans 已经发布到 OpenTelemetry Collector，类似这样：

```text
Span #90
    Trace ID       : 03a7bf9008d54f02bcd4f14aa5438202
    Parent ID      :
    ID             : d7a10873192f7066
    Name           : KubernetesAPI
    Kind           : SPAN_KIND_SERVER
    Start time     : 2023-05-18 01:51:44.954563708 +0000 UTC
    End time       : 2023-05-18 01:51:44.957555323 +0000 UTC
    Status code    : STATUS_CODE_UNSET
    Status message :
Attributes:
     -> net.transport: STRING(ip_tcp)
     -> net.peer.ip: STRING(127.0.0.1)
     -> net.peer.port: INT(54678)
     -> net.host.ip: STRING(127.0.0.1)
     -> net.host.port: INT(6443)
     -> http.target: STRING(/api/v1/namespaces/kube-system/pods/helm-install-traefik-crd-8w4wd)
     -> http.server_name: STRING(KubernetesAPI)
     -> http.user_agent: STRING(k3s/v1.27.1+k3s1 (linux/amd64) kubernetes/bc5b42c)
     -> http.scheme: STRING(https)
     -> http.host: STRING(127.0.0.1:6443)
     -> http.flavor: STRING(2)
     -> http.method: STRING(GET)
     -> http.wrote_bytes: INT(4724)
     -> http.status_code: INT(200)
```

## 测试集群运行时

可观测性环境和 Kubernetes 集群都搭好之后，你现在可以对 Kubernetes 触发命令，并在 Jaeger 中查看这些操作的 traces。

打开浏览器，访问位于 <http://localhost:16686/search> 的 Jaeger UI。你会看到 `apiserver`、`containerd` 和 `kubelet` 这几个服务都在发布 traces：

![Jaeger 界面，服务下拉框中显示 apiserver、containerd 和 kubelet 服务作为选项](https://opentelemetry.io/blog/2023/k8s-runtime-observability/k8s-services-reported-on-jaeger.png)

选择 `apiserver` 并点击 **"Find Traces"**。这里可以看到来自 Kubernetes 控制面的 traces：

![Jaeger 界面，显示为 apiserver 找到的一组 spans](https://opentelemetry.io/blog/2023/k8s-runtime-observability/spans-found-for-apiserver.png)

让我们用 `kubectl` 对 Kubernetes 运行一个示例命令，比如运行一个 echo：

```console
$ kubectl run -it --rm --restart=Never --image=alpine echo-command -- echo hi

# Output
# If you don't see a command prompt, try pressing enter.
# warning: couldn't attach to pod/echo-command, falling back to streaming logs: unable to upgrade connection: container echo-command not found in pod echo-command_default
# Hi
# pod "echo-command" deleted
```

现在再次打开 Jaeger，选择 `kubelet` 服务、`syncPod` 操作，并加上标签 `k8s.pod=default/echo-command`，你应该能看到与这个 pod 相关的 spans：

![Jaeger 界面，显示在 kubelet 服务上 syncPod 操作找到的一组 spans](https://opentelemetry.io/blog/2023/k8s-runtime-observability/syncpod-operations-on-kubelet.png)

展开某条 trace，你会看到创建该 pod 的各项操作：

![Jaeger 界面，展开单个 syncPod](https://opentelemetry.io/blog/2023/k8s-runtime-observability/single-syncpod-expanded.png)

## 结论

尽管仍处于 beta 阶段，[kubelet](https://github.com/kubernetes/enhancements/tree/f52255413e79b6905fd074370611c0841cb8effe/keps/sig-instrumentation/2831-kubelet-tracing?from_branch=master) 和 [apiserver](https://github.com/kubernetes/enhancements/tree/f52255413e79b6905fd074370611c0841cb8effe/keps/sig-instrumentation/647-apiserver-tracing?from_branch=master) 的 traces 已经能帮助开发者了解 Kubernetes 底层到底发生了什么，并开始排查问题。

这对开发自定义任务的开发者尤其有用，比如那些[通过更新内部资源来扩展 Kubernetes 功能的 Kubernetes Operator](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/) 开发者。

作为一个专注于在可观测性领域打造开源工具的团队，帮助整个 OpenTelemetry 社区对我们来说意义重大。这也是我们研究从 Kubernetes 核心引擎中采集 traces 新方法的原因。鉴于 Kubernetes 当前暴露出的可观测性水平，我们希望把调研结果发表出来，帮助其他对 Kubernetes 引擎中分布式追踪现状感兴趣的人。Daniel Dias 和 Sebastian Choren 正在开发 Tracetest，这是一个开源工具，允许你基于 OpenTelemetry 来开发和测试分布式系统。它可与任何 OTel 兼容系统配合，并支持创建基于 trace 的测试。欢迎访问 <https://github.com/kubeshop/tracetest>。

本文使用的[示例源码](https://github.com/kubeshop/tracetest/tree/87c20b32e8cb0447e922037ba659ef487fc88369/examples/tracetesting-kubernetes/kubetracing?from_branch=main)和[安装说明](https://github.com/kubeshop/tracetest/blob/33151f8df4bf708856ab9c564d849486eb45bbe2/examples/tracetesting-kubernetes/setup-k8s-with-k3d.md?from_branch=main)可在 Tracetest 仓库中获取。

## 参考资料

- [Traces For Kubernetes System Components](https://kubernetes.io/docs/concepts/cluster-administration/system-traces/)
- [Tracing on ContainerD](https://github.com/containerd/containerd/blob/459a95287ba66a0cde820435e9883bc3b0d0ab17/docs/tracing.md?from_branch=main)
- [Kubernetes: Tools for Monitoring Resources](https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-usage-monitoring/)
- [OTel Collector quick start](https://opentelemetry.io/docs/collector/quick-start/)
- [Boosting Kubernetes container runtime observability with OpenTelemetry](https://kubernetes.io/blog/2022/12/01/runtime-observability-opentelemetry/)

---

## 总结

**关键结论**

- Kubernetes 的日志和指标观测能力已经很成熟，但应用级别的分布式追踪支持是近年来的新进展
- samplingRatePerMillion：采样率，单位为百万分之一（1000000 = 100%）
- APIServerTracing：启用 API Server 追踪（v1.27 中为 beta）

**行文脉络**

- 搭建可观测性栈以监控 traces
- 创建具备运行时可观测性的 Kubernetes 集群
- 测试集群运行时
- 结论
- 参考资料

*（本段由正文结构与核心要点自动整理。）*
