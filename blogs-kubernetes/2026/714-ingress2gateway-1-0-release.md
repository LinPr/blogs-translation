# 宣布 Ingress2Gateway 1.0：通往 Gateway API 的路径

> 原文标题：Announcing Ingress2Gateway 1.0: Your Path to Gateway API
> 原文链接：https://kubernetes.io/blog/2026/03/20/ingress2gateway-1-0-release/
> 发布日期：2026-03-20
> 原文作者：Beka Modebadze（Google）、Steven Jin（Microsoft）

---

## 核心要点

- 随着 Ingress-NGINX 于 2026 年 3 月退役，迁移到 Gateway API 已从「要不要做」变成「怎么安全地做」。
- Ingress2Gateway 1.0 把 Ingress-NGINX 注解支持从 3 个扩展到 30 多个（CORS、后端 TLS、正则匹配、路径重写等），并明确标注哪些配置无法精确翻译。
- 1.0 的关键不是翻译率，而是**控制器级集成测试**：真的起一个 Ingress-NGINX 和多个 Gateway API 控制器，对比运行时行为（路由、重定向、重写），而不只是比对 YAML 结构。
- 工具是「迁移助手」而非一键替换：它负责翻译已支持的配置、指出不支持的配置并给建议，剩下「哪些配置本来就该丢掉」需要人判断。
- 三个典型陷阱被点名：`configuration-snippet` 不支持、Ingress-NGINX 的正则是「大小写不敏感前缀匹配」（会翻成 `(?i)/users/(\d+).*`）、`proxy-body-size` 在 Gateway API 里没有标准对应物。
- 正确姿势是四步：翻译 → 逐条读 WARN/INFO → 在开发集群验证行为 → 用加权 DNS/负载均衡灰度切流，最后才删 Ingress。

## 导读

Ingress2Gateway 1.0 既是发布公告，也是一份可以直接照着做的迁移指南。这次迁移比以往任何一次 API 迁移都难，原因在于 Ingress 的「简单」是靠各家控制器用注解、ConfigMap、CRD 堆出来的隐式语义撑起来的，这些语义没有标准写法可翻译。1.0 的两个实质改进正对着这个难点：注解覆盖从 3 个扩到 30 多个，以及在真实集群里用真实控制器跑行为等价性测试。文章最后用一份带 6 条注解的 Ingress 完整走了一遍流程，把每条告警的含义、每个需要人工拍板的决策点都摊开讲。

---

随着 Ingress-NGINX 的[退役](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/)定于 2026 年 3 月，Kubernetes 网络格局正处在一个转折点。对大多数组织来说，问题不再是「要不要」迁移到 [Gateway API](https://gateway-api.sigs.k8s.io/)，而是「怎么」安全地迁移。

从 Ingress 迁移到 Gateway API，是 API 设计上的一次根本性转变。Gateway API 提供模块化、可扩展的 API，并对 Kubernetes 原生 RBAC 有强力支持。反过来，Ingress API 很简洁，而像 Ingress-NGINX 这样的实现则通过晦涩的注解、ConfigMap 与 CRD 扩展这个 API。要从 Ingress-NGINX 这类 Ingress 控制器迁走，就得先把该控制器的所有细微之处捕捉下来，再把这些行为映射到 Gateway API——这是一项令人生畏的任务。

Ingress2Gateway 是一个助手，帮助团队有信心地从 Ingress 走向 Gateway API。它把 Ingress 资源/manifest 连同实现专属注解一起翻译成 Gateway API，同时警告你哪些配置无法翻译，并给出建议。

今天，SIG Network 自豪地宣布 **Ingress2Gateway 1.0 发布**。这个里程碑意味着，对于准备现代化其网络栈的团队来说，这是一个稳定、经过测试的迁移助手。

## Ingress2Gateway 1.0

### 支持 Ingress-NGINX 注解

1.0 版本的主要改进是更全面的 Ingress-NGINX 支持。在 1.0 之前，Ingress2Gateway 只支持三个 Ingress-NGINX 注解。到 1.0，Ingress2Gateway 支持 30 多个常用注解（CORS、后端 TLS、正则匹配、路径重写等）。

### 全面的集成测试

每一个受支持的 Ingress-NGINX 注解，以及常见注解的代表性组合，都有控制器级集成测试背书，用来验证 Ingress-NGINX 配置与生成的 Gateway API 在行为上是否等价。这些测试在真实集群里跑真实控制器，比较的是运行时行为（路由、重定向、重写等），而不只是 YAML 结构。

这些测试会：

- 启动一个 Ingress-NGINX 控制器
- 启动多个 Gateway API 控制器
- 应用带有实现专属配置的 Ingress 资源
- 用 `ingress2gateway` 把 Ingress 资源翻译成 Gateway API，并应用生成的 manifest
- 验证 Gateway API 控制器与 Ingress 控制器的行为是否等价

一套全面的测试不仅能在开发阶段抓出 bug，也确保了翻译的正确性——考虑到[那些出人意料的边界情况与意外默认值](https://kubernetes.io/blog/2026/02/27/ingress-nginx-before-you-migrate)，这一点尤其重要，否则你会在生产里才发现它们。

### 通知与错误处理

迁移不是「一键」的事。把细微之处与无法翻译的行为浮现出来，和翻译已支持的配置同样重要。1.0 版本整理了通知的格式与内容，让人一眼看清「缺了什么」以及「你可以怎么修」。

> 💡 **译注**：为什么「行为等价性测试」比「YAML 结构比对」重要得多？因为 Ingress-NGINX 的很多语义并不写在 Ingress 对象里，而是藏在控制器实现中：正则路径默认会被改写成大小写不敏感的前缀匹配、`proxy-*-timeout` 是 TCP 层超时而不是 HTTP 请求超时、snippet 注解直接注入 nginx 配置。这些行为在 YAML 上根本看不出来，只有让两个控制器跑同一批请求、比对响应（状态码、Location 头、重写后的路径），才能证明迁移后「用户看到的」没有变。这也是 1.0 敢称自己「稳定」的真正依据。

## 使用 Ingress2Gateway

Ingress2Gateway 是迁移助手，不是一次性替换方案。它的目标是

- 迁移已支持的 Ingress 配置与行为
- 找出不支持的配置并给出替代建议
- 重新评估、并可能丢弃那些本就不该保留的配置

接下来这一节会演示如何安全地迁移下面这份 Ingress-NGINX 配置

```
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  annotations:
    nginx.ingress.kubernetes.io/proxy-body-size: "1G"
    nginx.ingress.kubernetes.io/use-regex: "true"
    nginx.ingress.kubernetes.io/proxy-send-timeout: "1"
    nginx.ingress.kubernetes.io/proxy-read-timeout: "1"
    nginx.ingress.kubernetes.io/enable-cors: "true"
    nginx.ingress.kubernetes.io/configuration-snippet: |
      more_set_headers "Request-Id: $req_id";
  name: my-ingress
  namespace: my-ns
spec:
  ingressClassName: nginx
  rules:
    - host: my-host.example.com
      http:
        paths:
          - backend:
              service:
                name: website-service
                port:
                  number: 80
            path: /users/(\d+)
            pathType: ImplementationSpecific
  tls:
    - hosts:
        - my-host.example.com
      secretName: my-secret
```

### 1. 安装 Ingress2Gateway

如果你有 Go 环境，可以这样安装

```
go install github.com/kubernetes-sigs/ingress2gateway@v1.0.0
```

否则

```
brew install ingress2gateway
```

你也可以从 [GitHub](https://github.com/kubernetes-sigs/ingress2gateway/releases/tag/v1.0.0) 下载二进制，或者[从源码构建](https://github.com/kubernetes-sigs/ingress2gateway/)。

### 2. 运行 Ingress2Gateway

你可以把 Ingress manifest 传给 Ingress2Gateway，也可以让它直接从集群里读取。

```
# Pass it files
ingress2gateway print --input-file my-manifest.yaml,my-other-manifest.yaml --providers=ingress-nginx > gwapi.yaml
# Use a namespace in your cluster
ingress2gateway print --namespace my-api --providers=ingress-nginx > gwapi.yaml
# Or your whole cluster
ingress2gateway print --providers=ingress-nginx --all-namespaces > gwapi.yaml
```

#### 注意：

你还可以传 `--emitter <agentgateway|envoy-gateway|kgateway>` 来输出特定实现的扩展。

### 3. 审阅输出

这是最关键的一步。上一节的命令会把 Gateway API manifest 输出到 `gwapi.yaml`，同时发出告警，说明哪些内容没有被精确翻译、哪些需要人工复查。

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  annotations:
    gateway.networking.k8s.io/generator: ingress2gateway-dev
  name: nginx
  namespace: my-ns
spec:
  gatewayClassName: nginx
  listeners:
  - hostname: my-host.example.com
    name: my-host-example-com-http
    port: 80
    protocol: HTTP
  - hostname: my-host.example.com
    name: my-host-example-com-https
    port: 443
    protocol: HTTPS
    tls:
      certificateRefs:
      - group: ""
        kind: Secret
        name: my-secret
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  annotations:
    gateway.networking.k8s.io/generator: ingress2gateway-dev
  name: my-ingress-my-host-example-com
  namespace: my-ns
spec:
  hostnames:
  - my-host.example.com
  parentRefs:
  - name: nginx
    port: 443
  rules:
  - backendRefs:
    - name: website-service
      port: 80
    filters:
    - cors:
        allowCredentials: true
        allowHeaders:
        - DNT
        - Keep-Alive
        - User-Agent
        - X-Requested-With
        - If-Modified-Since
        - Cache-Control
        - Content-Type
        - Range
        - Authorization
        allowMethods:
        - GET
        - PUT
        - POST
        - DELETE
        - PATCH
        - OPTIONS
        allowOrigins:
        - '*'
        maxAge: 1728000
      type: CORS
    matches:
    - path:
        type: RegularExpression
        value: (?i)/users/(\d+).*
    name: rule-0
    timeouts:
      request: 10s
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  annotations:
    gateway.networking.k8s.io/generator: ingress2gateway-dev
  name: my-ingress-my-host-example-com-ssl-redirect
  namespace: my-ns
spec:
  hostnames:
  - my-host.example.com
  parentRefs:
  - name: nginx
    port: 80
  rules:
  - filters:
    - requestRedirect:
        scheme: https
        statusCode: 308
      type: RequestRedirect
```

Ingress2Gateway 成功把一部分注解翻译成了对应的 Gateway API 能力。例如 `nginx.ingress.kubernetes.io/enable-cors` 注解被翻译成了 CORS filter。但仔细看就会发现，`nginx.ingress.kubernetes.io/proxy-{read，send}-timeout` 与 `nginx.ingress.kubernetes.io/proxy-body-size` 注解并没有完美映射。日志展示了这些省略的原因，以及翻译背后的推理。

```
┌─ WARN  ────────────────────────────────────────
│  Unsupported annotation nginx.ingress.kubernetes.io/configuration-snippet
│  source: INGRESS-NGINX
│  object: Ingress: my-ns/my-ingress
└─
┌─ INFO  ────────────────────────────────────────
│  Using case-insensitive regex path matches. You may want to change this.
│  source: INGRESS-NGINX
│  object: HTTPRoute: my-ns/my-ingress-my-host-example-com
└─
┌─ WARN  ────────────────────────────────────────
│  ingress-nginx only supports TCP-level timeouts; i2gw has made a best-effort translation to Gateway API timeouts.request. Please verify that this meets your needs. See documentation: https://gateway-api.sigs.k8s.io/guides/http-timeouts/
│  source: INGRESS-NGINX
│  object: HTTPRoute: my-ns/my-ingress-my-host-example-com
└─
┌─ WARN  ────────────────────────────────────────
│  Failed to apply my-ns.my-ingress.metadata.annotations."nginx.ingress.kubernetes.io/proxy-body-size" from my-ns/my-ingress: Most Gateway API implementations have reasonable body size and buffering defaults
│  source: STANDARD_EMITTER
│  object: HTTPRoute: my-ns/my-ingress-my-host-example-com
└─
┌─ WARN  ────────────────────────────────────────
│  Gateway API does not support configuring URL normalization (RFC 3986, Section 6). Please check if this matters for your use case and consult implementation-specific details.
│  source: STANDARD_EMITTER
└─
```

有一条告警说 Ingress2Gateway 不支持 `nginx.ingress.kubernetes.io/configuration-snippet` 注解。你需要去查你所用 Gateway API 实现的文档，看有没有办法实现等价行为。

工具还提示我们：Ingress-NGINX 的正则匹配是大小写不敏感的前缀匹配，这就是为什么匹配模式是 `(?i)/users/(\d+).*`。大多数组织会希望把这一行为改成大小写敏感的精确匹配，即去掉路径模式开头的 `(?i)` 和结尾的 `.*`。

Ingress2Gateway 对 `nginx.ingress.kubernetes.io/proxy-{send，read}-timeout` 注解做了一次尽力而为的翻译，在我们的 HTTPRoute 里得到 10 秒的[请求超时](https://gateway-api.sigs.k8s.io/guides/http-timeouts/)。如果这个服务的请求应该短得多，比如 3 秒，你可以对 Gateway API manifest 做相应修改。

另外，`nginx.ingress.kubernetes.io/proxy-body-size` 在 Gateway API 里没有等价物，因此没有被翻译。不过大多数 Gateway API 实现都有合理的最大 body size 与缓冲默认值，所以实践中这可能不是问题。此外，有些 emitter 可能通过实现专属扩展支持这个注解。例如，在上面的 `ingress2gateway print` 命令里加上 `--emitter agentgateway`、`--emitter envoy-gateway` 或 `--emitter kgateway` 标志，生成的 Gateway API manifest 里就会多出实现专属配置，试图把 body size 配置表达出来。

我们还看到一条关于 URL 规范化的告警。Agentgateway、Envoy Gateway、Kgateway 与 Istio 等 Gateway API 实现都有某种程度的 URL 规范化，但行为因实现而异，且无法通过标准 Gateway API 配置。你应该检查并测试你所用的 Gateway API 实现的 URL 规范化行为，确保它与你的用例兼容。

为了匹配 Ingress-NGINX 的默认行为，Ingress2Gateway 还添加了一个 80 端口的 listener 和一个 [HTTP 请求重定向 filter](https://gateway-api.sigs.k8s.io/reference/spec/#httprequestredirectfilter)，把 HTTP 流量重定向到 HTTPS。你可能根本不打算提供 HTTP 服务，那就删掉 80 端口的 listener 以及对应的 HTTPRoute。

#### 小心：

始终彻底审阅生成的输出与日志。

在手动应用这些修改之后，Gateway API manifest 可能如下所示。

```
---
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  annotations:
    gateway.networking.k8s.io/generator: ingress2gateway-dev
  name: nginx
  namespace: my-ns
spec:
  gatewayClassName: nginx
  listeners:
  - hostname: my-host.example.com
    name: my-host-example-com-https
    port: 443
    protocol: HTTPS
    tls:
      certificateRefs:
      - group: ""
        kind: Secret
        name: my-secret
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  annotations:
    gateway.networking.k8s.io/generator: ingress2gateway-dev
  name: my-ingress-my-host-example-com
  namespace: my-ns
spec:
  hostnames:
  - my-host.example.com
  parentRefs:
  - name: nginx
    port: 443
  rules:
  - backendRefs:
    - name: website-service
      port: 80
    filters:
    - cors:
        allowCredentials: true
        allowHeaders:
        - DNT
        ...
        allowMethods:
        - GET
        ...
        allowOrigins:
        - '*'
        maxAge: 1728000
      type: CORS
    matches:
    - path:
        type: RegularExpression
        value: /users/(\d+)
    name: rule-0
    timeouts:
      request: 3s
```

### 4. 验证

现在你有了 Gateway API manifest，应该在开发集群里彻底测试它们。在这个例子里，你至少应再确认两件事：你所用 Gateway API 实现的最大 body size 默认值是否适合你，以及 3 秒超时是否足够。

在开发集群验证行为之后，把 Gateway API 配置与现有 Ingress 并排部署。我们强烈建议你随后用加权 DNS、你的云负载均衡器，或平台提供的流量切分能力，逐步迁移流量。这样，任何漏过测试的配置错误都能被快速回滚。

最后，当你把所有流量都切到 Gateway API 控制器之后，删除 Ingress 资源并卸载 Ingress 控制器。

回头再看整条路径，从那份带 6 条注解的 Ingress 出发，到最终卸载 Ingress 控制器，每一步都是一个可以停下来复核的检查点：

![从 Ingress 到 Gateway API 的迁移路径：翻译只是第一步，逐条审阅告警、在开发集群比对行为、再灰度切流量，才是避免生产事故的部分。](/images/posts/kubernetes/714-ingress2gateway-1-0-release/01-migration-path.svg)

## 结论

Ingress2Gateway 1.0 的发布只是开始，我们希望你能用 Ingress2Gateway 安全地迁移到 Gateway API。随着 2026 年 3 月 Ingress-NGINX 退役的临近，我们邀请社区一起扩大配置覆盖范围、扩展测试、改进 UX。

## Gateway API 相关资源

Gateway API 的范围可能令人生畏。以下资源可以帮助你使用 Gateway API：

- [Listener sets](https://gateway-api.sigs.k8s.io/geps/gep-1713/?h=listenersets) 允许应用开发者管理 gateway listener。
- [`gwctl`](https://github.com/kubernetes-sigs/gwctl) 让你全面查看 Gateway 资源，例如 attachment 与 linter 错误。
- Gateway API Slack：[Kubernetes Slack](https://kubernetes.slack.com) 上的 `#sig-network-gateway-api`
- Ingress2Gateway Slack：[Kubernetes Slack](https://kubernetes.slack.com) 上的 `#sig-network-ingress2gateway`
- GitHub：[kubernetes-sigs/ingress2gateway](https://github.com/kubernetes-sigs/ingress2gateway)

---

## 总结

- **1.0 的含金量在测试而非覆盖率**：30+ 注解只是数字，真正让迁移可信的是「同一批请求打到两个控制器上比对行为」的集成测试——它抓的是 YAML 上看不出来的隐式语义。
- **告警要逐条读，WARN 与 INFO 承担不同职责**：WARN 说「这条没了，你自己看怎么办」，INFO 说「我这样做了，但你可能想改」（例如大小写不敏感的正则）。
- **三个典型陷阱值得先记住**：`configuration-snippet` 直接注入 nginx 配置、无标准替代；`proxy-*-timeout` 是 TCP 层超时，被尽力翻成 HTTP `timeouts.request`；`proxy-body-size` 无标准对应物，依赖实现默认值。
- **迁移是四步而不是一步**：翻译 → 读日志 → 开发集群验证 → 灰度切流；并排部署是关键，它保证任何漏测的配置错误都能立刻回退。
- **输出要人工「减」而不是「加」**：仔细看示例里最终被删掉的那部分——80 端口 listener 与 SSL 重定向 HTTPRoute 是工具为对齐 Ingress-NGINX 默认行为加的，如果你本来就不提供 HTTP，删掉它们才是正确结果。
- 一句话：Ingress2Gateway 帮你把「不知道该翻译成什么」变成「一份明确的待办清单」，但清单上的每一项仍然要你自己拍板。
