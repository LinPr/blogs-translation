# 用 Gateway API 与 mTLS 在 Kubernetes 中暴露 OTel Collector

> 原文标题：Exposing OTel Collector in Kubernetes with Gateway API & mTLS
> 原文链接：<https://opentelemetry.io/blog/2025/expose-otel-collector-gateway-api/>
> 发布日期：文中未注明

---

## 核心要点

- 这种场景常见于混合云环境、多集群遥测聚合、边缘计算、无服务器函数、外部监控代理以及客户端监控等场景
- 零信任原则：要求双方验证，永不默认信任
- 双向 TLS 扩展了标准 TLS，要求客户端和服务器双方都提供并验证证书以实现双向认证
- GatewayClass：定义负载均衡器类型（如 Istio、GKE LB），由基础设施管理员管理
- Gateway：表示负载均衡器实例，定义监听器（端口、协议、TLS），由集群运维人员管理，可跨命名空间共享

## 导读

本篇博客的目标是演示如何使用 [Kubernetes Gateway API](https://gateway-api.sigs.k8s.io/) 和 [双向 TLS（mTLS）](https://www.buoyant.io/mtls-guide) 进行认证和加密，安全地把运行在 Kubernetes 内部的 OpenTelemetry（OTel）Collector 暴露给外部。（全文分 8 个小节展开。）

---

本篇博客的目标是演示如何使用
[Kubernetes Gateway API](https://gateway-api.sigs.k8s.io/) 和
[双向 TLS（mTLS）](https://www.buoyant.io/mtls-guide) 进行认证和加密，安全地把运行在 Kubernetes 内部的 OpenTelemetry（OTel）Collector 暴露给外部。

随着可观测性在现代分布式系统中愈发关键，把遥测数据通过部署在一个或多个 Kubernetes 集群中的 OTel Collector 集中处理已是常见做法。通常，运行在 Kubernetes 集群_之外_的服务或 agent 需要_向_这些 Collector 发送数据。暴露内部服务需要在安全和标准化上仔细考量。这正是 Kubernetes Gateway API 和 mTLS 大显身手之处。

这种设置通常在你有集群外部的应用或工作负载、需要收集其遥测数据时有用。一些示例：

- **混合云/本地环境：** 运行在传统数据中心、或不同云、或 Kubernetes 集群外部的应用或服务器，需要把其指标、traces 或日志转发到你的中央可观测性方案。
- **多集群遥测聚合：** 在跨多个 Kubernetes 集群的设置中，你可能会指定一个集群托管主 OTel Collector 部署。其他"分支"集群中的 Collector 作为客户端，通过中央 Collector 的外部端点导出数据。例如，在多集群服务网格设置中，工作负载可能需要集中进行尾部采样（tail sampling）。在这种情况下，配置了
  [tail sampling processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/v0.127.0/processor/tailsamplingprocessor)
  并通过 Gateway 暴露的中央 Collector 会汇聚所有集群的 span 以做出采样决策。

  > 💡 **译注**：Tail Sampling（尾部采样）是一种在请求结束后根据完整信息（如延迟、错误、属性）决定是否保留 trace 的采样策略，相对于 Head Sampling（头部采样，在 trace 起点即决定）可以更精准地保留有价值的 trace，同时降低数据量。

- **边缘计算 / IoT：** 部署在边缘的设备通常需要把运营数据回传到中央平台。
- **Serverless 函数 / PaaS：** 运行在 serverless 平台（如 AWS Lambda、Google Cloud Functions）或集群外平台即服务上的应用可能需要导出 OTLP 数据。
- **外部监控 agent：** 第三方 agent 或本地运行的开发实例需要连接集群内的共享 Collector。
- **客户端监控：** 来自浏览器和移动应用等外部客户端的遥测。虽然 mTLS 可能不用于
  [从浏览器导出遥测](https://opentelemetry.io/docs/languages/js/getting-started/browser/)，
  但 Collector 最终仍必须对外可用。

下图示意整体数据流：

```
   外部客户端                   Kubernetes 集群
   ┌──────────────┐            ┌───────────────────────────────────────┐
   │ OTel Collector│  OTLP/gRPC │   Gateway (Istio)        OTel Collector │
   │ (client cert) │───────────▶│  mTLS 终止 + GRPCRoute  ──────────▶  │
   │               │            │   :4317                            :4317│
   └──────────────┘            └───────────────────────────────────────┘
        (rootCA.crt 校验服务端)        (校验 client.crt 是否由受信 CA 签发)
```

## 前置条件

开始之前，请确保你具备以下条件：

1.  **一个 Kubernetes 集群：** Minikube、Kind、Docker Desktop、Gardener 或云厂商的托管 Kubernetes 服务均可。
2.  **`kubectl`：** 已[配置](https://kubernetes.io/docs/reference/kubectl/)好以与集群交互。
3.  **`helm`：** 已[配置](https://helm.sh/)好以安装 Helm chart。
4.  **一个 Gateway API 实现：** 本示例使用
    [Istio](https://istio.io/latest/docs/overview/what-is-istio/)。其他实现如 Contour、NGINX Gateway Fabric 等也可在细微配置调整下使用。
5.  **`openssl`：** 用于生成证书的 OpenSSL
    [CLI](https://github.com/openssl/openssl/wiki/Binaries)。

> [!WARNING] API 稳定性说明
>
> 由于 Gateway API 的某些部分仍处于 alpha/beta 阶段，对特定方面的支持可能因实现而异或默认未启用。请参阅你所使用的 Gateway 实现的文档。例如，截至撰稿时，若使用 Istio，请确保安装时启用了 `PILOT_ENABLE_ALPHA_GATEWAY_API`。

## 什么是 Kubernetes Gateway API？

[Kubernetes Gateway API](https://gateway-api.sigs.k8s.io/) 是对旧版 Ingress API 的演进。它提供了一种更具表达力、角色导向且更灵活的方式来管理进入集群的流量。
[GAMMA initiative](https://gateway-api.sigs.k8s.io/concepts/gamma/) 定义了 Gateway API 的实现。它被引入的原因如下：

- **Ingress 的局限：** Ingress API 虽然有用，但已显局限。它缺乏跨实现的标准化，且路由能力有限，在不同实现间差异很大。
- **角色分离：** Gateway API 分离关注点：
  - `GatewayClass`：定义一类负载均衡器（例如 Istio、GKE LB）。由基础设施管理员管理。
  - `Gateway`：表示一个请求特定 `GatewayClass` 的负载均衡器实例。定义监听器（端口、协议、TLS）。由集群运维管理。它们也可以跨命名空间共享。
  - `HTTPRoute`、`GRPCRoute`、`TCPRoute`、`TLSRoute` 等：定义应用级路由规则，附加到 `Gateway`。由应用开发者/所有者管理。
- **可移植性：** 标准化的 API 定义旨在实现跨不同底层 gateway/服务网格实现的更高可移植性。
- **表达力：** 原生支持头部操作、流量切分、mTLS 配置、gRPC 路由等高级特性。

本质上，与传统的 Ingress API 相比，Gateway API 为管理南北向流量提供了更健壮、更标准化的模型。

## mTLS——简介

双向 TLS（mTLS）扩展了标准 TLS，要求_客户端和服务端双方_都出示并校验证书以进行双向认证。

标准 TLS（如网站上的 HTTPS）由服务端向_客户端_证明其身份。双向 TLS（mTLS）更进一步：

- 客户端校验服务端身份（使用服务端证书）。
- 服务端_同时_校验客户端身份（使用客户端证书）。

双向 TLS 很重要，因为它提供强认证、确保端到端加密，并与零信任（Zero Trust）安全原则一致：

- 确保只有受信客户端（持有受信证书机构（CA）签发的有效证书者）能连接到你暴露的服务。
- 已认证客户端与服务端（如 Gateway）之间的所有通信都被加密。
- 它通过要求双方都进行校验来支持零信任模型，从不默认假设信任。

## 场景

以下是我们将用来把 OTel Collector 部署暴露到集群外的步骤：

- 在 Kubernetes 内部署一个配置了简单 OTLP/gRPC receiver 的 OTel Collector。
- 生成自签名 Root CA、一份服务端证书（给 Gateway）、一份客户端证书（给外部客户端）。
- 配置一个 Kubernetes `Gateway` 资源，在指定端口监听、终止 TLS，并要求客户端证书（mTLS）。
- 配置一个 `GRPCRoute`，把来自 `Gateway` 的 gRPC 流量路由到内部 OTel Collector 服务。
- 配置一个外部客户端（另一个 OTel Collector），使用客户端证书并信任 Root CA，通过 OTLP/gRPC 导出数据。

![场景图](<https://opentelemetry.io/blog/2025/expose-otel-collector-gateway-api/scenario-flow.png)

## 设置

### 步骤 1：安装 Gateway API CRD

默认情况下，Kubernetes 集群中并未安装 Gateway API。截至撰写本文时，最新版本是
[v1.2](https://gateway-api.sigs.k8s.io/implementations/v1.2/)。若尚未安装，请安装 Gateway API CRD：

```bash
kubectl get crd gateways.gateway.networking.k8s.io &> /dev/null || \
kubectl apply -f https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.2.1/standard-install.yaml

#To support GRPCRoute as of now. Would not be required once GRPCRoute CRD becomes GA.
kubectl kustomize "github.com/kubernetes-sigs/gateway-api/config/crd/experimental?ref=v1.2.0" | kubectl apply -f -
```

### 步骤 2：生成自签名证书

为了在客户端和服务端之间设置 mTLS，我们需要一组证书。本演示场景使用自签名证书。本 demo 中，我们用同一个 CA 为客户端和服务端签发证书。我们将使用 `openssl` 创建证书。配置详情请参阅 `openssl` 文档。

```bash
# Variables (adjust domain/names as needed)
export ROOT_CA_SUBJ="/CN=MyDemoRootCA"
# Use a relevant CN/SAN for the server/gateway. If clients connect via IP, include it.
# For DNS, use the hostname clients will use (e.g., otel.example.com)
export SERVER_HOSTNAME="otel-gateway.example.com"
export SERVER_SUBJ="/CN=${SERVER_HOSTNAME}"
export CLIENT_SUBJ="/CN=external-otel-client"

# 1. Create Root CA certificate and key
openssl req -x509 -sha256 -nodes -days 365 -newkey rsa:2048 -subj "${ROOT_CA_SUBJ}" -keyout rootCA.key -out rootCA.crt

# 2. Create Server CSR & sign with Root CA
openssl req -newkey rsa:4096 -nodes -keyout server.key -out server.csr -subj "${SERVER_SUBJ}" \
  -addext "subjectAltName = DNS:${SERVER_HOSTNAME}" # Add SAN for hostname validation

openssl x509 -req -in server.csr -CA rootCA.crt -CAkey rootCA.key -CAcreateserial -out server.crt -days 365 -sha256 \
  -extfile <(printf "subjectAltName=DNS:${SERVER_HOSTNAME}") # Ensure SAN is in the final cert

# 3. Create Client CSR and sign with Root CA
openssl req -newkey rsa:4096 -nodes -keyout client.key -out client.csr -subj "${CLIENT_SUBJ}"

openssl x509 -req -in client.csr -CA rootCA.crt -CAkey rootCA.key -CAcreateserial -out client.crt -days 365 -sha256
```

> [!WARNING]
>
> 生产环境中，对于可从公共互联网访问的外部端点，切勿使用自签名证书。请使用受信公共 CA（如通过 cert-manager 颁发 Let's Encrypt 证书）或托管的内部 PKI 系统签发的证书。获取证书的流程会有所不同，但在 Kubernetes 中使用它们的概念类似。请确保服务端证书的 Common Name（CN）或 Subject Alternative Name（SAN）与客户端用于连接的主机名匹配。

### 步骤 3：创建 `otel-collector` 命名空间

我们将在给定命名空间中部署 OTel Collector。进一步地，取决于你使用的 Gateway/服务网格实现，你可能需要相应地配置命名空间。例如，使用 Istio 时，我们可以在命名空间上创建 `istio-injection:enabled` 标签，以便 Istio 自动与该命名空间中部署的工作负载协同工作。

`namespace.yaml`：

```yaml
# OpenTelemetry Collector Namespace
---
apiVersion: v1
kind: Namespace
metadata:
  name: otel-collector
  labels:
    istio-injection: enabled #Relavent only if you are using Istio.
```

应用此配置：

```bash
kubectl apply -f namespace.yaml
```

### 步骤 4：部署 OTel Collector（服务端）

我们来创建一个简单的 OTel Collector 部署和服务。在给定配置中，OTel Collector 会打印收到的遥测数据。此配置将根据你的用例而变化。

`otel-collector-server.yaml`：

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: otel-collector-conf
  namespace: otel-collector # Deploy collector in otel-collector namespace
data:
  config.yaml: |
    receivers:
      otlp:
        protocols:
          grpc:
            # Note: No TLS config here. TLS terminates at the Gateway.
            endpoint: 0.0.0.0:4317

    processors:
      batch:

    exporters:
      # For demo purposes, log to stdout
      debug:

    service:
      pipelines:
        traces:
          receivers: [otlp]
          processors: [batch]
          exporters: [debug]
        metrics:
          receivers: [otlp]
          processors: [batch]
          exporters: [debug]
        logs:
          receivers: [otlp]
          processors: [batch]
          exporters: [debug]
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: otel-collector-server
  namespace: otel-collector # Deploy collector in otel-collector namespace
spec:
  replicas: 1
  selector:
    matchLabels:
      app: otel-collector-server
  template:
    metadata:
      labels:
        app: otel-collector-server
    spec:
      containers:
        - name: otel-collector
          # Use a specific, recent version tag in production
          image: otel/opentelemetry-collector:latest
          ports:
            - containerPort: 4317 # OTLP gRPC
              name: otlp-grpc
          volumeMounts:
            - name: otel-collector-config-vol
              mountPath: /etc/otelcol
      volumes:
        - name: otel-collector-config-vol
          configMap:
            name: otel-collector-conf
---
apiVersion: v1
kind: Service
metadata:
  name: otel-collector-server-svc
  namespace: otel-collector
spec:
  selector:
    app: otel-collector-server
  ports:
    - name: grpc
      protocol: TCP
      port: 4317
      targetPort: 4317
```

应用此配置：

```bash
kubectl apply -f otel-collector-server.yaml
```

### 步骤 5：将证书存为 Kubernetes Secret

Gateway 需要访问服务端证书/密钥以及用于校验客户端的 CA 证书。

创建一个包含服务端证书和密钥的 Secret。我们也将用于签发客户端的 CA 证书一并存储。本 demo 为简便起见，把它放在 otel-collector 命名空间。

```bash
kubectl create -n otel-collector secret generic otel-gateway-server-cert --from-file=tls.crt=server.crt --from-file=tls.key=server.key --from-file=ca.crt=rootCA.crt
```

### 步骤 6：配置 Kubernetes Gateway API 资源

我们需要两个资源：`Gateway` 和 `GRPCRoute`。为简便起见，本 demo 把它们放在同一个 `otel-collector` 命名空间。这会根据你的部署设置而变化。

`otel-gateway-resources.yaml`：

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: otel-gateway
  namespace: otel-collector
spec:
  gatewayClassName: istio
  listeners:
    - name: otlp-grpc-mtls
      port: 4317
      protocol: HTTPS
      hostname: 'otel-gateway.example.com'
      tls:
        mode: Terminate
        certificateRefs:
          - group: '' # Core API group for Secrets
            kind: Secret
            name: otel-gateway-server-cert # The certificates that were uploaded as secrets in the provious step.
        options:
          # This structure might vary  depending on the implementation of your Gateway/Service Mesh
          # Please refer  documentation of the implementation installed.
          # For Istio, we set tls termination mode here
          gateway.istio.io/tls-terminate-mode: MUTUAL
---
# GRPCRoute is generally preferred for OTLP/gRPC
# Ensure GRPCRoute CRD (v1alpha2 or v1) is installed
apiVersion: gateway.networking.k8s.io/v1
kind: GRPCRoute
metadata:
  name: otel-collector-grpcroute
  # Namespace where the backend service resides
  namespace: otel-collector
spec:
  # Link this route to our Gateway in the istio-system namespace
  parentRefs:
    - name: otel-gateway
      namespace: otel-collector # Namespace of the Gateway resource
      sectionName: otlp-grpc-mtls # Attach to the specific listener by name
  # Define routing rules for gRPC traffic
  rules:
    - backendRefs:
        - name: otel-collector-server-svc # Name of your internal OTel service
          namespace: otel-collector # Namespace of the backend service
          port: 4317 # Target port on the service
```

- 在 `Gateway` CRD 中，我们配置 `gatewayclass` 和 `listeners`。这里我们配置一个 `listener`，带有所需的 `port` 和 `hostname`。我们还配置在这里终止的 `tls`。我们使用作为 Secret 上传的证书。`options` 块用于配置 `implementation specific` 参数（如有）。

- 在 `GRPCRoute` 中，我们选择一个 gateway 和特定的 `listener`。我们还配置路由转发请求的后端。本例中是 `otel-collector-server-svc`。

> [!NOTE]
>
> 我们在 gateway 中使用 `options` 进行 mTLS 的实现特定配置。目前，Gateway API 尚未明确提供 `Mutual TLS`
> [mode](https://gateway-api.sigs.k8s.io/reference/api-spec/1.5/spec/#tlsmodetype)。
> 请参阅 Gateway API 最新文档以获取更新。

应用 Gateway 配置：

```bash
kubectl apply -f otel-gateway.yaml
```

此时，Istio（或其他）Gateway 应已配置为在端口 4317 上监听（通常通过 LoadBalancer Service 暴露），使用指定的服务端证书和客户端 CA 要求 mTLS，并将有效 gRPC 流量路由到 `otel-collector-server-svc`。

获取 Gateway 详情，可运行：

```bash
# To get the Gateway hostname/IP
kubectl -n otel-collector get gateway otel-gateway -o jsonpath='{.status.addresses[0].value}'

# To get the port
kubectl -n otel-collector get gtw otel-gateway -o jsonpath='{.spec.listeners[?(@.name=="otlp-grpc-mtls")].port}'
```

你也可以看到为 `Gateway` 创建的 Kubernetes service。

```bash
kubectl -n otel-collector get svc
```

### 步骤 7：配置外部 OTel Collector（客户端）

为测试该设置，请在集群_之外_配置一个 OTel Collector，使用 mTLS 向 Gateway 的外部端点发送数据。

本 demo 中，客户端（OTel Collector）用 Docker 在本地运行。

下面的 `otel-client-config.yaml` 示例是一个简单配置，用于抓取 CPU 和内存指标并发送给服务端：

```yaml
receivers:
  # Example: Receiver generating some data, e.g., host metrics
  hostmetrics:
    collection_interval: 10s
    scrapers:
      cpu:
      memory:
      # Add other scrapers as needed

processors:
  batch:

exporters:
  otlp/grpc:
    # IMPORTANT: Point to the Gateway's external IP/hostname and port
    # Replace <GATEWAY_EXTERNAL_IP_OR_HOSTNAME> with the actual address
    # It should match the hostname/SAN in the server certificate if using hostname
    # Use the hostname 'otel-gateway.example.com' if you have DNS configured at the gateway.
    endpoint: <GATEWAY_EXTERNAL_IP_OR_HOSTNAME>:4317

    tls:
      # We MUST enable TLS configuration for the client for mTLS
      insecure: false # Ensure server certificate is validated against the CA
      # Path to the CA certificate file to verify the server
      ca_file: /etc/cert/rootCA.crt
      # Path to the client's certificate file
      cert_file: /etc/cert/client.crt
      # Path to the client's private key file
      key_file: /etc/cert/client.key
      # Optional but recommended: Specify the server name for validation
      # Must match the CN or SAN in the server certificate (server.crt)
      # This is required if DNS is not configured at the Gateway and endpoint does not match the Gateway Hostname
      server_name_override: otel-gateway.example.com
service:
  pipelines:
    # Example sending host metrics
    metrics:
      receivers: [hostmetrics]
      processors: [batch]
      exporters: [otlp/grpc]
    # Add additional traces/logs pipelines if the client generates them
```

运行客户端：

1.  把 `<GATEWAY_EXTERNAL_IP_OR_HOSTNAME>` 替换为 Istio Gateway LoadBalancer service 的实际外部 IP 地址或 DNS 名称。若使用主机名（`otel-gateway.example.com`），请确保你的客户端机器能将该主机名解析为正确 IP（例如测试时通过 `/etc/hosts`，或使用真实 DNS）。

2.  如果 `endpoint` 与服务端证书中的 SAN/CN 值不同，请使用 `server_name_override`。

3.  把生成的 `rootCA.crt`、`client.crt` 和 `client.key` 文件放在客户端 Collector 可访问的目录中。本 demo 中，我们放在 `certs` 文件夹。

4.  运行客户端 Collector（按需调整路径和镜像 tag）：

    ```bash
    # Running command assuming certificates and config are in the current directory.

    docker run --rm -v $(pwd)/certs:/etc/cert/ \
               -v $(pwd)/otel-client-config.yaml:/etc/otelcol-contrib/config.yaml \
               otel/opentelemetry-collector-contrib:0.119.0
    ```

我们通过挂载 `otel-client-config.yaml` 和包含证书的 `certs` 文件夹，运行一个 `opentelemetry-collector-contrib` 容器。

### 步骤 8：测试连接

1.  **检查服务端日志：** 查看 Kubernetes 内部 `otel-collector-server` pod 的日志。如果配置了 `debug` exporter，应看到表明正在接收数据批次的条目。

    ```bash
    kubectl logs -n otel-collector -l app=otel-collector-server -f
    ```

2.  **检查客户端日志：** 查看外部客户端 Collector 的日志（例如 Docker 容器输出）。应看到类似 `Everything is ready. Begin running and processing data.` 的消息。任何连接错误消息（例如 `"certificate signed by unknown authority"`、`"bad certificate"`）或 `connection refused` 错误都表示存在问题。请检查：
    - Gateway IP/主机名可达性。
    - 防火墙规则。
    - 客户端使用的证书（`ca_file`、`cert_file`、`key_file`）是否正确。
    - `server_name_override` 是否与服务端证书 SAN/CN 匹配。
    - Gateway 上的 mTLS 配置是否正确（包括客户端 CA 校验）。
    - Gateway controller 日志（例如 `istio-system` 中 `istio-ingressgateway` pod 的日志）是否有 TLS 错误。
3.  **测试失败场景：**
    - 尝试在客户端 `otlp/grpc` exporter 配置中_不带_ `tls:` 段运行客户端。连接应被 Gateway 拒绝（可能是 TLS 握手失败或连接重置）。
    - 尝试注释掉客户端配置中的 `ca_file`、`cert_file` 或 `key_file`。连接应失败。
    - 如果你有一份由_不同_ CA 签发的证书，尝试用它作为客户端证书。Gateway 应在 mTLS 握手时拒绝，因为它不是由受信 CA 签发。

## 注意事项

本演练中某些步骤以特定方式完成，是为了便于运行和理解配置与场景。在生产中配置此设置时，必须注意以下几点：

- 生产中**不应**使用 `自签名` 证书。此外，用于客户端的 `CA` 证书通常也不同于用于签发服务端证书的 CA。
- Kubernetes Gateway API 正在不断演进，越来越多特性进入规范。其中许多现在处于 alpha/beta，很快将变为正式可用（GA），例如 `GRPCRoute`。请参阅 Kubernetes Gateway API 最新文档。
- Kubernetes Gateway API 旨在尽可能使配置可移植且与实现无关。理想情况下，一旦规范成熟和演进，这将成为现实。在此之前，配置的某些方面在不同实现间会有细微差异，例如当前 Gateway 中 mTLS 的配置方式。
- 生产运行时，你可能希望使用 `spec` 的 `infrastructure` 块来配置基础设施提供商特定参数，例如 `DNS`。
- 生产设置应有端到端加密通信。例如，使用 Istio 时，可以强制集群中运行在 Istio 管理命名空间内的所有组件彼此通信。这是通过
  [PeerAuthentication](https://istio.io/latest/docs/reference/config/security/peer_authentication/)
  实现的。其他服务网格实现也有类似概念。
- 在多个命名空间中处理路由和 Gateway 时，你可能需要引用其他命名空间中的资源，如后端 `services` 及其他配置。详见 Gateway
  [ReferenceGrant](https://gateway-api.sigs.k8s.io/reference/api-types/referencegrant/)。

## 其他 Gateway 实现

我们使用 Istio（`gatewayClassName: istio`），但 Gateway API 的核心益处在于其标准化潜力。如果你使用 Contour、NGINX Gateway Fabric、HAProxy 等，`Gateway` 和 `GRPCRoute` 资源定义理想情况下会非常相似。主要差异可能是：

- `gatewayClassName` 的具体值。
- 实现特定特性或 options 的配置方式上的细微差异（例如在 `options` 结构中指定客户端配置的确切语法）。
- 底层 Gateway controller/proxy 的部署、管理和暴露方式（例如 LoadBalancer service 的名称和命名空间）。

务必查阅你所选 Gateway API 实现的文档，尤其是 mTLS 配置细节。

## 结论

Kubernetes Gateway API 相较旧版 Ingress API 有显著改进，提供了一种更强大、可移植、标准化的方式。它是管理入口流量的更灵活、角色导向方式。

通过把 Gateway API 与双向 TLS（mTLS）结合，你可以安全地暴露内部服务（如 OpenTelemetry Collector），确保健壮的客户端认证和加密通信。

---

## 总结

**关键结论**

- 这种场景常见于混合云环境、多集群遥测聚合、边缘计算、无服务器函数、外部监控代理以及客户端监控等场景
- 零信任原则：要求双方验证，永不默认信任
- 双向 TLS 扩展了标准 TLS，要求客户端和服务器双方都提供并验证证书以实现双向认证

**行文脉络**

- 前置条件
- 什么是 Kubernetes Gateway API？
- mTLS——简介
- 场景
- 设置
- 注意事项
- 其他 Gateway 实现
- 结论

*（本段由正文结构与核心要点自动整理。）*
