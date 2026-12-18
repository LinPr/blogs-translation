# 暴露 Collector 以实现跨集群通信

> 原文标题：Exposing a Collector for cross cluster communication
> 原文链接：<https://opentelemetry.io/blog/2022/k8s-otel-expose/>
> 发布日期：文中未注明

---

## 核心要点

- HTTP Basic Auth 通过在每个请求的 Authorization 头中传递用户名和密码（Base64 编码）
- TLS Authentication：基于证书的双向认证
- OpenID Connect (OIDC)：使用外部身份提供商（如 Keycloak）

## 导读

暴露 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 目前需要若干配置步骤。本文的目标是演示`如何在不同 Kubernetes 集群的两个 collector 之间建立安全通信`。（全文分 6 个小节展开。）

---

本文不涉及 CRD 和依赖安装的细节。

## 概览

当谈到让 collector 可被公开访问时，首先想到的是通过 TLS 安全传输用户数据。然而，对服务器的身份认证至少同样重要，以防止未授权的服务发送数据。

OpenTelemetry Collector 支持多种认证方式。最常用的可能是：

1. TLS 认证
2. OpenID Connect（OIDC 认证）
3. HTTP Basic 认证

本文为简便起见聚焦于 **HTTP Basic 认证**。意在展示如何在无需密钥管理或额外第三方服务的情况下运营一个安全设置。

关于 TLS 配置的更多信息，建议参阅文章 [How TLS provides identification, authentication, confidentiality, and integrity](https://www.ibm.com/docs/en/ibm-mq/9.1?topic=tls-how-provides-identification-authentication-confidentiality-integrity) 以及 GitHub 上的 Collector [TLS-Config](https://github.com/open-telemetry/opentelemetry-collector/blob/v0.58.0/config/configtls/README.md) 说明。

如果你有兴趣使用外部认证提供商，建议阅读 Juraci Paixão Kröhling 关于该主题的文章 [Securing your OpenTelemetry Collector](https://medium.com/opentelemetry/securing-your-opentelemetry-collector-1a4f9fa5bd6f)。他讲解了如何使用 [OIDC-Authenticator 扩展](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/v0.58.0/extension/oidcauthextension) 保护 OpenTelemetry collector，以及如何将 [Keycloak](https://www.keycloak.org/) 配置为认证提供商。

> 💡 **译注**：OpenTelemetry Collector 中常见的鉴权扩展：
> - **TLS 认证**：基于证书做双向身份认证与加密传输。
> - **OIDC（OpenID Connect）**：对接外部身份提供商（如 Keycloak）做令牌校验。
> - **HTTP Basic 认证**：用 `username:password` 经 base64 编码后放在 `Authorization` 头中，简单但需配合 TLS 使用，否则凭据会明文传输。

### Basic 认证

HTTP Basic 认证机制相当简单。HTTP 用户代理（如 Web 浏览器）在每次请求时提供用户名和密码组合。建立连接时，凭据通过 HTTP 头中的 `Authorization` 键携带。值首先是认证方法 `basic`，其后跟着编码后的凭据。注意凭据格式为 `username:password`。

在以下示例中，`dXNlci0xOjEyMzQK` 是 `username=user-1` 和 `password=1234` 组合的编码结果。注意编码或解码 base64 值时可以使用：

```YAML
# HTTP Header key: value pair
Authorization: Basic <credentials-base64-encoded>

# example: user: user-1 password: 1234
Authorization: Basic dXNlci0xOjEyMzQK
```

你可以用 [base64 cli 工具](https://linux.die.net/man/1/base64) 轻松创建自己的用户名密码组合。

```bash
# encode
$ echo "user-1:1234" | base64
dXNlci0xOjEyMzQK

# decode
$ echo "dXNlci0xOjEyMzQK" | base64 -d
user-1:1234
```

### 数据流

下图展示了目标拓扑。目标是将[测试应用](https://github.com/frzifus/jaeger-otel-test/pkgs/container/jaeger-otel-test) 产生的 trace，经由一个专用 collector 传输到一个可公开访问的集群。接收方 collector 使用传过来的 ['Basic' HTTP 认证](https://datatracker.ietf.org/doc/html/rfc7617) 凭据来校验发送方是否有权存储数据。最终，传输的 trace 会存储到 [Jaeger in-memory](https://www.jaegertracing.io/docs/1.37/deployment/#memory) 中。

![overview diagram](<https://opentelemetry.io/blog/2022/k8s-otel-expose/overview-diagram.png)

下图示意端到端的数据流：

```
   边缘集群 (Edge)                       公开集群 (Remote)
   ┌──────────────┐   OTLP/TLS+BasicAuth   ┌──────────────────┐
   │  测试应用     │──────────────────────▶│  Ingress (nginx)  │
   │ trace-gen    │                        │   + TLS 证书       │
   └──────┬───────┘                        └─────────┬────────┘
          │ OTLP(gRPC)                               │ 4317
          ▼                                          ▼
   ┌──────────────┐                        ┌──────────────────┐
   │ edge collector│                        │ remote collector  │
   │  (daemonset)  │                        │  (basicauth 校验)  │
   │ + k8sattrs    │                        └─────────┬────────┘
   └──────────────┘                                  │ OTLP
                                                     ▼
                                              ┌──────────────────┐
                                              │ Jaeger in-memory │
                                              └──────────────────┘
```

## 前置条件

接口和行为未来可能变化。因此本设置使用的版本在括号中注明。

- 一个 Kubernetes `v1.23.3` 集群，带公网地址，并安装了 [ingress-nginx-controller](https://docs.nginx.com/nginx-ingress-controller/) `v1.2.1`。
- 一个 Kubernetes `v1.23.3` 边缘集群用于创建测试集群。推荐使用 [Kind](https://kind.sigs.k8s.io/)。
- 两端都安装了 [OpenTelemetry Operator](https://opentelemetry.io/docs/platforms/kubernetes/operator/) `v0.58.0`。
- 公开集群上安装了 [Jaeger Operator](https://www.jaegertracing.io/docs/1.37/operator/) `v1.37.0`。
- 公开集群上安装了 [cert-manager](https://cert-manager.io/) `v1.9.1`。

## 远端集群配置

由于除 Jaeger 后端外，所有组件都依赖于下游组件，所以我们从部署后端开始。

```yaml
apiVersion: jaegertracing.io/v1
kind: Jaeger
metadata:
  name: my-in-memory
```

下一步我们使用 `OpenTelemetryCollector` CRD 创建一个 OpenTelemetry Collector。最重要的条目是 `mode`、`image` 以及配置好的 basicauth 扩展。下面的清单中选择了 `deployment` 模式，以保证至少有一个 collector pod 可用于处理传入信息。此外，默认 collector 镜像被[contrib 版本](https://github.com/open-telemetry/opentelemetry-collector-contrib#opentelemetry-collector-contrib) 覆盖。这是必需的，因为 [core 版本](https://github.com/open-telemetry/opentelemetry-collector) 不包含 [basicauth](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/v0.58.0/extension/basicauthextension) 扩展。该扩展以名称 `basicauth/server` 配置，并注册到 `otlp/basicauth`。[otlp exporter](https://github.com/open-telemetry/opentelemetry-collector/tree/v0.58.0/exporter/otlpexporter) 的端点配置为 Jaeger in-memory 服务。

> 💡 **译注**：
> - **core 与 contrib**：OpenTelemetry Collector 分为 core（仅核心组件）和 contrib（包含社区贡献的扩展，如 basicauth、k8sattributes 等）两种发行版。
> - **extension（扩展）**：Collector 中独立于 pipeline 的组件，用于鉴权、健康检查等附加能力；此处 `basicauth/server` 是服务端鉴权扩展，挂到 otlp receiver 上做请求认证。

```yaml
apiVersion: opentelemetry.io/v1alpha1
kind: OpenTelemetryCollector
metadata:
  name: otel-collector-app
spec:
  mode: deployment
  image: otel/opentelemetry-collector-contrib:0.58.0
  config: |
    extensions:
      basicauth/server:
        htpasswd:
          inline: |
            <REPLACE: your backend credentials, e.g.: "user-1:1234">

    receivers:
      otlp/basicauth:
        protocols:
          grpc:
            auth:
              authenticator: basicauth/server

    exporters:
      otlp/jaeger:
        endpoint: my-in-memory-collector:4317
        tls:
          insecure: true
          insecure_skip_verify: true

    service:
      extensions: [basicauth/server]
      pipelines:
        traces:
          receivers: [otlp/basicauth]
          exporters: [otlp/jaeger]
```

安装成功后，应在所选命名空间中创建 Jaeger 后端和 OpenTelemetry Collector 的 pod。

```bash
NAME                                            READY   STATUS    RESTARTS   AGE
my-in-memory-6c5f5f87c5-rnp99                   1/1     Running   0          4m
otel-collector-app-collector-55cccf4b7d-llczt   1/1     Running   0          3m
```

还应存在以下服务：

```bash
NAME                                      TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)                                                    AGE
my-in-memory-agent                        ClusterIP   None            <none>        5775/UDP,5778/TCP,6831/UDP,6832/UDP                         7m
my-in-memory-collector                    ClusterIP   10.245.43.185   <none>        9411/TCP,14250/TCP,14267/TCP,14268/TCP,4317/TCP,4318/TCP    7m
my-in-memory-collector-headless           ClusterIP   None            <none>        9411/TCP,14250/TCP,14267/TCP,14268/TCP,4317/TCP,4318/TCP    7m
my-in-memory-query                        ClusterIP   10.245.91.239   <none>        16686/TCP,16685/TCP                                         7m
otel-collector-app-collector              ClusterIP   10.245.5.134    <none>        4317/TCP                                                    5m
otel-collector-app-collector-headless     ClusterIP   None            <none>        4317/TCP                                                    5m
otel-collector-app-collector-monitoring   ClusterIP   10.245.116.38   <none>        8888/TCP                                                    5m
```

最后，配置 cert-manager 自动从 [Let's Encrypt](https://letsencrypt.org/) 申请 TLS 证书，并将其提供给 Ingress TLS 配置。以下 `ClusterIssuer` 和 `Ingress` 条目会暴露 `otel-collector-app-collector` 服务。注意你需要替换 `email` 和 `host` 字段的值。

```yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt
  namespace: cert-manager
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    email: your-email-address-here@example.com # REPLACE
    privateKeySecretRef:
      name: letsencrypt
    solvers:
      - http01:
          ingress:
            class: nginx
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: ingress-otel
  annotations:
    kubernetes.io/ingress.class: nginx
    nginx.ingress.kubernetes.io/backend-protocol: GRPC
    cert-manager.io/cluster-issuer: letsencrypt
spec:
  tls:
    - hosts:
        - your-host # REPLACE your domain endpoint, e.g., traces@example.com
      secretName: letsencrypt
  rules:
    - host: your-host # REPLACE your domain endpoint, e.g., traces@example.com
      http:
        paths:
          - pathType: Prefix
            path: '/'
            backend:
              service:
                name: otel-collector-app-collector
                port:
                  number: 4317
```

### 边缘集群配置

为了能够确定传输 trace 的来源，我们借助 [k8sattributes processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/v0.58.0/processor/k8sattributesprocessor) 用识别性元数据扩展 span-tags。它在 OpenTelemetry Collector contrib 版本中可用。下一步我们创建一个带必要权限的 service account。若想了解更多关于 K8s 元数据的内容，可阅读此文"[Improved troubleshooting using K8s metadata](https://opentelemetry.io/blog/2022/k8s-metadata)"。

> 💡 **译注**：**k8sattributes processor** 会调用 Kubernetes API 获取 pod/namespace 等元数据，并将其作为 Resource 属性附加到由该 pod 产生的 span 上，便于在后端按节点、pod、deployment 等维度过滤与排查问题。

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: attributes-role
rules:
  - apiGroups:
      - ''
    resources:
      - pods
    verbs:
      - get
      - list
      - watch
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: attributes-rolebinding
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: attributes-role
subjects:
  - kind: ServiceAccount
    name: attributes-account
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: attributes-account
```

让我们快速看一下边缘 collector 最重要的设置。部署模式使用 `daemonset`，以确保每个节点上有一个 collector 实例。`basicauth` 扩展包含向暴露的远端 collector 标识自己身份的 `username` 和 `password`。更多容器和节点特定信息由 `k8sattributes` processor 通过 Kubernetes [Kubernetes downward-api](https://kubernetes.io/docs/concepts/workloads/pods/downward-api/) 提供。未覆盖的是集群可用区和集群名称。为了以后能识别所上报的 span，我们借助 `resource` processor 手动注入它们。最后，OTLP exporter 端点也被设为占位值，必须替换为你的远端集群域名。

```yaml
apiVersion: opentelemetry.io/v1alpha1
kind: OpenTelemetryCollector
metadata:
  name: otel-collector-app
spec:
  mode: daemonset
  image: otel/opentelemetry-collector-contrib:0.58.0
  serviceAccount: attributes-account
  env:
    - name: KUBE_NODE_NAME
      valueFrom:
        fieldRef:
          apiVersion: v1
          fieldPath: spec.nodeName

  config: |
    extensions:
      basicauth/client:
        client_auth: # credentials must be consistent with those of the receiving collector.
          username: <REPLACE: your basicauth username, e.g.: "user-1">
          password: <REPLACE: your basicauth password, e.g.: "1234">

    receivers:
      otlp:
        protocols:
          grpc:

    processors:
      resource:
        attributes:
        - key: cloud.availability_zone
          value: <REPLACE: your availability zone, e.g.: "eu-west-1">
          action: insert
        - key: k8s.cluster.name
          value: <REPLACE: your cluster name, e.g.: "edge-cluster-1">
          action: insert
      k8sattributes:
        filter:
          node_from_env_var: KUBE_NODE_NAME

    exporters:
      otlp:
        endpoint: "<REPLACE: your domain endpoint, e.g.: "traces.example.com:443">"
        auth:
          authenticator: basicauth/client
      logging:

    service:
      extensions: [basicauth/client]
      pipelines:
        traces:
          receivers: [otlp]
          processors: [k8sattributes]
          exporters: [otlp,logging]
```

安装成功后，应创建一个名为 `otel-collector-app-collector` 的 `daemonset`。这确保每个集群节点都有一个本地 collector 实例在运行。

### 部署 trace 生成器以产生测试数据

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: trace-gen
spec:
  selector:
    matchLabels:
      app: trace-gen
  template:
    metadata:
      labels:
        app: trace-gen
    spec:
      containers:
        - name: trace-gen
          image: ghcr.io/frzifus/jaeger-otel-test:latest
          args:
            [
              '-otel.agent.host=otel-collector-app-collector',
              '-otel.agent.port=4317',
            ]
          env:
            - name: OTEL_SERVICE_NAME
              value: 'local-test-service'
```

## 测试

现在，边缘集群中产生的 span 应被附加来源元数据。然后它们被传输到远端集群并存储在 Jaeger 后端。Jaeger 本身提供 UI 用于检查传输的数据。

到达 UI 的一种简单方式是 port-forward 到本地系统。

```bash
$ kubectl port-forward deployments/my-in-memory 16686
Forwarding from 127.0.0.1:16686 -> 16686
```

![jaeger-ui on remote cluster](<https://opentelemetry.io/blog/2022/k8s-otel-expose/jaeger-ui-remote-cluster.png)

## 结论

客户端和服务端的 `Ingress`、`ClusterIssuer` 和 `OpenTelemetryCollector` 等配置都需要手动完成。根据已安装的 Kubernetes 组件不同，配置差异很大。整体而言，配置非常容易出错。未来暴露 collector 的工作应该会借助 OpenTelemetry operator 得到简化。如果你对开发感兴趣，可以关注 [GitHub issue #902](https://github.com/open-telemetry/opentelemetry-operator/issues/902) 了解最新进展。

## 参考

- [Securing your OpenTelemetry Collector](https://medium.com/opentelemetry/securing-your-opentelemetry-collector-1a4f9fa5bd6f)
- [Jaeger Tracing](https://www.jaegertracing.io/docs/)
- [OpenTelemetry-Collector](https://opentelemetry.io/docs/collector/)
  - Distributions:
    [contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib#opentelemetry-collector-contrib),
    [core](https://github.com/open-telemetry/opentelemetry-collector)
  - Extensions:
    [basicauth](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/v0.58.0/extension/basicauthextension),
    [oidc](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/v0.58.0/extension/oidcauthextension)
  - Processors:
    [resource](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/v0.58.0/processor/resourceprocessor),
    [k8sattributes](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/v0.58.0/processor/k8sattributesprocessor)
  - Exporters:
    [otlp](https://github.com/open-telemetry/opentelemetry-collector/tree/v0.58.0/exporter/otlpexporter),
    [logging](https://github.com/open-telemetry/opentelemetry-collector/tree/v0.58.0/exporter/loggingexporter)
- [Test-Application](https://github.com/frzifus/jaeger-otel-test/pkgs/container/jaeger-otel-test)
- [Basic HTTP Authentication](https://datatracker.ietf.org/doc/html/rfc7617)
- [Kubernetes Downward-API](https://kubernetes.io/docs/concepts/workloads/pods/downward-api/)
- [Let's Encrypt](https://letsencrypt.org/)
- [Ingress NGINX gRPC example](https://kubernetes.github.io/ingress-nginx/examples/grpc/)
- [OpenTelemetry-Collector TLS-Config](https://github.com/open-telemetry/opentelemetry-collector/blob/v0.58.0/config/configtls/README.md)
- [How TLS provides identification, authentication, confidentiality, and integrity](https://www.ibm.com/docs/en/ibm-mq/9.1?topic=tls-how-provides-identification-authentication-confidentiality-integrity)

---

## 总结

**关键结论**

- HTTP Basic Auth 通过在每个请求的 Authorization 头中传递用户名和密码（Base64 编码）
- TLS Authentication：基于证书的双向认证
- OpenID Connect (OIDC)：使用外部身份提供商（如 Keycloak）

**行文脉络**

- 概览
- 前置条件
- 远端集群配置
- 测试
- 结论
- 参考

*（本段由正文结构与核心要点自动整理。）*
