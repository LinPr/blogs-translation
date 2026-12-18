# Grafana Beyla 1.2 发布：完全支持 Kubernetes 的 eBPF 自动插桩

> 原文标题：Grafana Beyla 1.2 release: eBPF auto-instrumentation with full Kubernetes support
> 原文链接：https://grafana.com/blog/grafana-beyla-1-2-release-ebpf-auto-instrumentation-with-full-kubernetes-support/
> 发布日期：2024-01-25

---


## 核心要点

- 随着 Grafana Beyla 1.2 发布，Kubernetes 支持现已完全集成
- 在 Beyla 1.2 之前，想用 Kubernetes 元数据丰富 metrics 与 traces 的用户必须搭一个中间 OpenTelemetry collector
- Beyla 1.2 已完全为 Kubernetes 做好准备，引入了 Kubernetes 专属的服务选择条件
- k8s_namespace：只插桩名称匹配所给正则的 namespace 中的应用
- k8s_deployment_name：只插桩属于名称匹配所给正则的 deployment 的 pods

## 导读

我们很高兴宣布：随着 [Grafana Beyla 1.2](https://github.com/grafana/beyla/releases) 发布，Kubernetes 支持现已完全集成。（全文分 3 个小节展开。）

---

有了这次更新，[Grafana Beyla](https://grafana.com/docs/beyla/latest/?pg=blog&plcmt=body-txt) 的配置现在能「理解」Kubernetes 语义，从而更细粒度地选择要插桩的服务。Beyla 用户可以用运行自动插桩服务的 Kubernetes 实体元数据（例如 [pods](https://kubernetes.io/docs/concepts/workloads/pods/) 与 [deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/)）来装饰指标与 traces。在 Beyla 1.2 之前，想用 Kubernetes 元数据丰富 metrics 与 traces 的用户必须搭一个中间 OpenTelemetry collector。总的来说，这次更新让你在可视化与查询 metrics 和 traces 时获得更丰富的体验。

与此同时，DaemonSet [已成为 Beyla 首选的部署模式](https://grafana.com/docs/beyla/latest/setup/kubernetes/?pg=blog&plcmt=body-txt/#deploying-as-a-daemonset)。得益于新服务选择器的多面性，用户可以精确界定哪些服务需要插桩、哪些不需要。单个 Beyla 实例就能对单个 Kubernetes 节点内所选的一组服务做插桩。

本文我们会细看这些新特性，以及如何用它们基于 Kubernetes 属性来选择要自动插桩的服务。我们还会走一遍 traces 如何被 Kubernetes 实体元数据装饰的过程。

*注：想进一步了解 Grafana Beyla 1.2，可以看我们的 [Beyla 技术文档](https://grafana.com/docs/beyla/latest/?pg=blog&plcmt=body-txt)与 [release notes](https://github.com/grafana/beyla/releases)。*

## Beyla 服务选择器

服务选择器是一组属性，告诉 Beyla 要给哪些进程插桩。

当 Beyla 作为普通操作系统进程部署、去插桩其他进程时，唯一的服务选择器是被插桩进程监听的网络端口（可用 `BEYLA_OPEN_PORT` 环境变量指定），或用于匹配被插桩进程可执行文件名的正则表达式（`BEYLA_EXECUTABLE_NAME` 环境变量）。

要选择多组进程，Beyla 的 YAML 配置格式提供了 `discovery.services` 段，它接受多个选择器组：


```
discovery:
    services:
        # Instrument any process using the ports from 8080 to 8089
        - open_ports: 8080-8089
        # Instrument any process whose executable contains "http"
        - exe_path: "http"
        # Instrument any process with an executable containing "nginx"
        # and using the port 443 (both conditions must be fulfilled)
        - open_ports: 443
          exe_path: "nginx"
```

对 Kubernetes pods 来说上述条件并不够 —— 在 pod 里服务端口常常是临时的、且是 pod 内部的事。此外 Kubernetes pods 涉及一层抽象，通常会隐藏细节，例如服务可执行文件的名字。Beyla 1.2 已完全为 Kubernetes 做好准备，引入了 Kubernetes 专属的服务选择条件。以下所有新选择条件都接受 [Go RE2 语法正则表达式](https://github.com/google/re2/wiki/Syntax)作为值：

- `k8s_namespace`：只插桩名称匹配所给正则的 namespace 中的应用。
- `k8s_deployment_name`：只插桩属于名称匹配所给正则的 deployment 的 pods。
- `k8s_replicaset_name`：只插桩属于名称匹配所给正则的 ReplicaSet 的 pods。
- `k8s_pod_name`：只插桩名称匹配所给正则的 pods。

## 示例场景

### 1. 部署可插桩的服务

你可以插桩 Kubernetes 集群里的任何 HTTP 或 HTTPS 服务。如果你愿意，也可以先试着插桩本示例提供的 dummy 服务。

下面的 Kubernetes 示例文件包含两个 Apache HTTP 服务器：一个假装是公司 `website`，另一个假装是文档站点（`docs`）。两个服务器在请求根目录时都只返回字符串「It Works!」，请求其他任何路径时返回 404 错误。

把以下内容复制进一个文件（例如 `sampleapps.yml`），并用命令 `kubectl apply -f sampleapps.yml` 部署它。


```
kind: Deployment
apiVersion: apps/v1
metadata:
    name: docs
spec:
    replicas: 2
    selector:
        matchLabels:
            app: docs
    template:
        metadata:
            labels:
                app: docs
        spec:
            containers:
                - name: docs-server
                  image: httpd:latest
                  ports:
                      - containerPort: 80
                        protocol: TCP
                        name: http
---
apiVersion: v1
kind: Service
metadata:
    name: docs
spec:
    selector:
        app: docs
    ports:
        - protocol: TCP
          port: 80
---
kind: Deployment
apiVersion: apps/v1
metadata:
    name: website
spec:
    replicas: 2
    selector:
        matchLabels:
            app: website
    template:
        metadata:
            labels:
                app: website
        spec:
            containers:
                - name: website-server
                  image: httpd:latest
                  ports:
                      - containerPort: 80
                        protocol: TCP
                        name: http
---
apiVersion: v1
kind: Service
metadata:
    name: website
spec:
    selector:
        app: website
    ports:
        - protocol: TCP
          port: 80
```

要测试服务是否正常运行，打开两个终端会话，在各自会话中分别运行下面其中一条命令：


```
# Redirect website to local port 8080
kubectl port-forward services/website 8080:80

# Redirect docs site to local port 8081
kubectl port-forward services/docs 8081:80
```

从你的电脑出发，对 `http://localhost:8080` 的每个请求就是对假设中公司网站的请求，对 `http://localhost:8081` 的每个请求就是对假设中文档站点的请求。你可以用简单的 `curl` 命令访问上述 URL，验证服务已正常运行。

### 2. 创建 `beyla` namespace

在配置与部署 Beyla 之前，先创建一个 `beyla` namespace。我们会用它把所有需要的权限、配置与部署选项聚在一起：


```
kubectl create namespace beyla
```

### 3. 获取 Grafana Cloud 凭据

Beyla 可以把 metrics 与 traces 导出到任何 OpenTelemetry 端点，也可以把 metrics 暴露成 Prometheus 端点。关于[如何选择不同的暴露协议](https://grafana.com/docs/beyla/latest/configure/options/?pg=blog&plcmt=body-txt)，请看我们的文档。

本文我们会用 Grafana Cloud 中的 OpenTelemetry 端点，以便尽快上手。（如果你还没有 Grafana Cloud，可以[今天注册](https://grafana.com/auth/sign-up/create-user?pg=pricing&plcmt=free&cta=create-free-account)一个免费账号。）

在 Grafana Cloud 门户中，找到 OpenTelemetry 框并点击 **Configure**。

%3Aquality(90)%2F&w=3840&q=75)

在 **Password/API Token** 下点击 **Generate now**，按提示创建一个默认 API token。

**Environment Variables** 会被填入一组标准 OpenTelemetry 环境变量，它们提供 Beyla 所需的连接端点与凭据信息。

%3Aquality(90)%2F&w=3840&q=75)

从 **Environment Variables** 部分复制 `OTEL_EXPORTER_OTLP_ENDPOINT` 与 `OTEL_EXPORTER_OTLP_HEADERS` 的值，并用它们创建一个新 secret。例如，创建下面的 secret 文件并应用它：


```
apiVersion: v1
kind: Secret
metadata:
    namespace: beyla
    name: grafana-credentials
type: Opaque
stringData:
    otlp-endpoint: "https://otlp-gateway-prod-eu-west-0.grafana.net/otlp"
    otlp-headers: "Authorization=Basic ...rest of the secret header value..."
```

### 4. 配置并运行 Beyla

接下来，你需要授予 Beyla 权限，让它能观察并检查各类 Kubernetes 资源的元数据 —— Beyla 的发现机制需要这些。为此，创建并应用下面的 YAML 文件：


```
apiVersion: v1
kind: ServiceAccount
metadata:
    namespace: beyla
    name: beyla
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
    name: beyla
rules:
    - apiGroups: ["apps"]
      resources: ["replicasets"]
      verbs: ["list", "watch"]
    - apiGroups: [""]
      resources: ["pods"]
      verbs: ["list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
    name: beyla
subjects:
    - kind: ServiceAccount
      name: beyla
      namespace: beyla
roleRef:
    apiGroup: rbac.authorization.k8s.io
    kind: ClusterRole
    name: beyla
```

现在，通过创建以下 Kubernetes 实体来部署 Beyla：

- 一个存放在 `beyla-config.yml` Beyla 配置文件中的 `ConfigMap`，它定义服务发现条件。为确保 Beyla 能按服务实例做区分（即使实例运行相同的镜像与可执行文件），Beyla 被配置为**只**选择 `docs` Apache web 服务器。
- 一个 Beyla `DaemonSet`，它提供 Beyla pod 及其配置：

  - 按 `BEYLA_CONFIG_PATH` 的指定，从 `ConfigMap` 加载 `beyla-config.yml` 文件。
  - 引用 `grafana-secrets` 中的端点与凭据值。
  - 使用 `beyla ServiceAccount` 获得全部权限。

复制并部署下面的 YAML 文件：


```
apiVersion: v1
kind: ConfigMap
metadata:
    namespace: beyla
    name: beyla-config
data:
    beyla-config.yml: |
        # this is required to enable kubernetes discovery and metadata
        attributes:
          kubernetes:
            enable: true
        # this will provide automatic routes report while minimizing cardinality
        routes:
          unmatched: heuristic
        # let's instrument only the docs server
        discovery:
          services:
            - k8s_deployment_name: "^docs$"
            # uncomment the following line to also instrument the website server
            # - k8s_deployment_name: "^website$"
---
apiVersion: apps/v1
kind: DaemonSet
metadata:
    namespace: beyla
    name: beyla
spec:
    selector:
        matchLabels:
            instrumentation: beyla
    template:
        metadata:
            labels:
                instrumentation: beyla
        spec:
            serviceAccountName: beyla
            hostPID: true # mandatory!
            volumes:
                - name: beyla-config
                  configMap:
                      name: beyla-config
            containers:
                - name: beyla
                  image: grafana/beyla:1.2
                  securityContext:
                      privileged: true # mandatory!
                  volumeMounts:
                      - mountPath: /config
                        name: beyla-config
                  env:
                      - name: BEYLA_CONFIG_PATH
                        value: /config/beyla-config.yml
                      - name: OTEL_EXPORTER_OTLP_ENDPOINT
                        valueFrom:
                            secretKeyRef:
                                name: grafana-credentials
                                key: otlp-endpoint
                      - name: OTEL_EXPORTER_OTLP_HEADERS
                        valueFrom:
                            secretKeyRef:
                                name: grafana-credentials
                                key: otlp-headers
```

有几点重要的事需要注意：

- 要以 DaemonSet 模式运行，Beyla 需要访问节点内所有进程。这就是为什么 Beyla pod 需要用 `hostPID: true` 运行。
- Beyla 容器需要用 `privileged: true` 运行，这样它才能执行特权操作，例如加载 eBPF 程序与创建 eBPF maps。

### 5. 测试被插桩的服务并在 Grafana 中查看结果

在第一步的 `kubectl port-forward` 命令仍在运行的情况下，测试两个 web 服务器实例。例如：


```
curl http://localhost:8080
curl http://localhost:8080/foo
curl http://localhost:8081
curl http://localhost:8081/foo
```

有些请求会返回 404 错误，但没关系，因为这些请求同样会被插桩。

现在到 Grafana Cloud 中的实例，在左侧面板的 **Explore** 区选择 traces 的数据源（通常名为 `grafanacloud-<your user name>-traces`）。

%3Aquality(90)%2F&w=3840&q=75)

要搜索所有 traces，在 Query bar 中选择 **Search** 框，表单留空，然后点击 **Run query**：

%3Aquality(90)%2F&w=3840&q=75)

这会显示 `docs` 实例（端口 8081）的 traces。你可能也会看到来自你自己服务的 traces，但不应该看到 `website` 服务的 traces，因为它没有被 Beyla 插桩。

%3Aquality(90)%2F&w=3840&q=75)

如果你展开 trace 详情，还会看到 traces 中的 resource 属性被运行被插桩服务的 Kubernetes pod 元数据所装饰。Kubernetes trace 属性全部以 **k8s** 为前缀，正如下例所示：

%3Aquality(90)%2F&w=3840&q=75)

## Grafana Beyla 1.2：结语

虽然 [Beyla 1.0](https://grafana.com/blog/2023/11/14/grafana-beyla-1.0-release-zero-code-instrumentation-for-application-telemetry-using-ebpf/?pg=grafana-beyla-1-2-release-ebpf-auto-instrumentation-with-full-kubernetes-support&plcmt=in-text) 在 Kubernetes 上已能工作，但早期采用者希望有更好的集成机制来让运维更顺滑 —— 这正是我们在 Beyla 1.2 中想要交付的。

有了集成的 Kubernetes 属性选择器，Beyla 用户现在能精确选择要插桩哪些 pods，而不必指定进程名或端口范围这类底层细节。

此外，用 Kubernetes 元数据装饰 metrics 与 traces 能更好地识别被插桩的应用，因为你现在可以按 pod 与 deployment 分组。总的来说，Grafana Beyla 1.2 在简化其部署方面迈出了一大步。

下图把 Beyla 1.2 在单个节点上的选择与装饰链路画出来：

```
  Kubernetes 节点
  ┌──────────────────────────────────────────────────────────────┐
  │                                                              │
  │  ┌─ pod: docs-xxxx ────────┐   ┌─ pod: website-xxxx ──────┐  │
  │  │  httpd, :80             │   │  httpd, :80              │  │
  │  │  label app=docs         │   │  label app=website       │  │
  │  └───────────┬─────────────┘   └──────────────────────────┘  │
  │              │                        ✗ 不匹配选择器          │
  │              │ eBPF 观测              │                      │
  │  ┌───────────▼─────────────────────────────────────────────┐  │
  │  │  Beyla DaemonSet pod（hostPID + privileged）              │  │
  │  │  1. 通过 API 读 pod / replicaset 元数据                   │  │
  │  │  2. discovery.services 按 k8s_deployment_name 过滤        │  │
  │  │  3. 装饰 resource attributes（k8s.pod.name 等）           │  │
  │  └───────────┬─────────────────────────────────────────────┘  │
  └──────────────┼───────────────────────────────────────────────┘
                 │ OTLP（endpoint + headers）
                 ▼
        ┌──────────────────────┐
        │  Grafana Cloud OTLP   │──▶ Tempo（traces）
        │  gateway              │──▶ Mimir（metrics）
        └──────────────────────┘
```

选择发生在采集端，装饰也发生在采集端 —— 这正是「不再需要中间 collector」的含义。

> 💡 **译注**：eBPF 插桩只能看到内核层面发生的事（系统调用、网络收发），因此 Beyla 无法知道「这个进程属于哪个 deployment」，必须额外通过 Kubernetes API 读取 pod / replicaset 元数据再做关联。这就是那段 `ClusterRole` 里需要 `list`/`watch` pods 与 replicasets 的原因，也是 `hostPID: true` 与 `privileged: true` 不能去掉的原因 —— eBPF 程序要挂到宿主机内核上，容器必须共享宿主机的 PID 命名空间。

*想进一步了解 Grafana Beyla 1.2 的 Kubernetes 支持，可以看我们关于 [Beyla 配置选项](https://grafana.com/docs/beyla/latest/configure/options/?pg=blog&plcmt=body-txt)与[以 Kubernetes DaemonSet 运行 Beyla](https://grafana.com/docs/beyla/latest/setup/kubernetes/?pg=blog&plcmt=body-txt/#deploy-beyla-as-a-daemonset)的文档。*

---

## 总结

**关键结论**

- 随着 Grafana Beyla 1.2 发布，Kubernetes 支持现已完全集成
- 在 Beyla 1.2 之前，想用 Kubernetes 元数据丰富 metrics 与 traces 的用户必须搭一个中间 OpenTelemetry collector
- Beyla 1.2 已完全为 Kubernetes 做好准备，引入了 Kubernetes 专属的服务选择条件

**行文脉络**

- Beyla 服务选择器
- 示例场景
- Grafana Beyla 1.2：结语

*（本段由正文结构与核心要点自动整理。）*
