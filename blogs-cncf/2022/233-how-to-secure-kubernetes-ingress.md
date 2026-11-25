# 如何为 Kubernetes Ingress 加固？

> 原文标题：How to secure Kubernetes Ingress?
> 原文链接：https://www.cncf.io/blog/2022/07/12/how-to-secure-kubernetes-ingress/
> 发布日期：2022-07-12

---

## 核心要点

- Ingress 的 TLS 用「引用」而不是「内联」：证书与私钥放在 `kubernetes.io/tls` 类型的 Secret 里，`spec.tls` 只写 `secretName`，敏感信息不进 Ingress 资源定义。
- NGINX Ingress Controller 靠 `ssl_certificate_by_lua_block { certificate.call() }` 在每次握手时动态取证书，因此换证书不必重启或 reload。
- 签发链路由 cert-manager 的 `ClusterIssuer`（ACME + Let's Encrypt）驱动，`http01` solver 的 `ingress.class: nginx` 决定用哪个 Ingress 完成域名校验。
- Ingress 上的 `cert-manager.io/cluster-issuer` 注解是触发签发的开关；`spec.tls.hosts` 必须与 `rules` 里的 host 完全一致，否则证书发了也对不上流量。
- NetworkPolicy 只回答「连接是否允许」，不做身份认证，也不做传输加密——这两件事要由 Ingress 层的 TLS 补上。

## 导读

这篇文章回答的是：Kubernetes 里把服务暴露出去之后，TLS 到底该在哪一层、以什么顺序配好。作者没有停在「加个 tls 段」的层面，而是把 Secret、Ingress 资源、Ingress Controller 的握手钩子、cert-manager 的 issuer 与 ACME 校验串成一条完整链路，并解释每一步失败时现象是什么。读完你会得到一套可直接套用的 YAML 模板与命令，也会清楚 `tls.hosts` 与 `rules.host` 不一致、以及误把 NetworkPolicy 当成加密手段这两类常见坑。

---

[Ingress](https://www.armosec.io/glossary/kubernetes-ingress/) 的目标是简化访问 [Kubernetes 服务](https://www.armosec.io/blog/kubernetes-deployment-and-service/) 的方式：它利用在创建 Ingress 资源时定义的流量路由规则，最终让你可以把 HTTP 和 HTTPS 从 [Kubernetes 集群](https://www.armosec.io/glossary/kubernetes-cluster/) 外部暴露出去，于是不必再逐个暴露每个服务——随着应用规模扩大、服务数量增长，逐个暴露既昂贵又繁琐。

Ingress 在保护 Kubernetes 应用安全方面也扮演着重要角色，因为你可以直接在 Ingress 资源内部提供 TLS。考虑到其他保护 Kubernetes 应用的形式（例如[网络策略](https://www.armosec.io/blog/kubernetes-security-best-practices/)）建立在以应用为中心的概念之上，即决定并保护 Pod 之间如何通信，这一点就显得尤为关键。

限制 Pod 之间的网络通信是正确方向，是保护 Kubernetes 应用的一步。但网络策略[并不等同于防火墙](https://kubernetes.io/docs/concepts/services-networking/network-policies/)：这种方法只决定连接是否被允许，不做认证，也不做传输层加密——后者由 TLS 提供，并在 Ingress 资源中配置。

本文会探讨如何通过给 Ingress 添加 TLS、再获取 TLS/SSL 证书，来保护 Ingress 资源。

下图是配置完成后一次请求的实际路径：TLS 在 Ingress Controller 处终止，进入集群后的转发已经是明文 HTTP。

{{< figure src="/images/posts/cncf/233-how-to-secure-kubernetes-ingress/01-request-path.svg"
    caption="TLS 在 Ingress Controller 终止：外部到 Controller 是 HTTPS，Controller 到 Service、Pod 是集群内 HTTP，因此 Controller 才是证书的实际持有者。" >}}

## Kubernetes Ingress 的 SSL/TLS

在 Kubernetes 应用中配置 Ingress，涉及[配置一个 Ingress Controller](https://www.armosec.io/blog/kubernetes-ingress-beginners-guide/) 以及定义 Ingress 资源。SSL 由 Ingress Controller 处理，而 TLS 证书的引用则以 Kubernetes Secret 对象的形式加到 Ingress 资源上，由 Ingress Controller 读取并成为其配置的一部分。本文使用 [NGINX](https://www.armosec.io/glossary/kubernetes-nginx/) controller。

### 为 SSL 配置 Controller

先从配置 controller 开始。因为用的是 NGINX，这相当简单。我们需要在 `nginx.conf` 中加入 `ssl_certificate_by_lua_block`。这个指令在 NGINX 即将执行 SSL 握手时运行：

```
ssl_certificate_by_lua_block {
    certificate.call()
}
```

> 💡 **译注**：为什么非要用 Lua 钩子，而不是直接 `ssl_certificate /etc/nginx/cert.pem`？因为 Ingress 的证书来自 Secret，且可能随时被 cert-manager 换掉；静态指令只在启动时读一次文件，换证书就得 reload NGINX。`ssl_certificate_by_lua_block` 把「选哪张证书」推迟到每次握手，才能按 SNI 从 Secret 里取当前版本，这就是证书能热更新的前提。

### 创建 TLS 安全对象

为此，你需要创建一个[包含证书相关信息的 Kubernetes Secret 对象](https://www.armosec.io/blog/revealing-the-secrets-of-kubernetes-secrets/)。会在 Ingress 对象里被引用的是这个 secret，所以你不需要把敏感信息放进资源定义本身。

Secret 对象将包含我们从证书颁发机构获取的 `server.crt` 与 `server.key`。究竟怎么获取，等 TLS 资源配置好之后再讲。

你必须在部署 Kubernetes 应用的那个 namespace 里创建 secret。因此需要一个如下所示的 secret YAML 定义：

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: armo-tls-example
  namespace: dev
type: kubernetes.io/tls
data:
  server.crt: |
       <crt contents here>
  server.key: |
       <private key contents here>
```

secret 文件也可以用下面的命令生成：

```
kubectl create secret armo-tls-example \
    --namespace dev \
    --key server.key \
    --cert server.crt
```

你需要在命令中指定 `server.crt` 与 `server.key` 的文件路径。在上面的例子里，secret 对象被命名为 `armo-tls-example`，之后我们在 Ingress 资源的 YAML 定义中就用这个名字引用它。

## 给 Ingress 资源添加 TLS 定义

Secret 对象创建好之后，你需要在 Ingress 资源的 YAML 定义里使用它。例如，假设 Ingress 资源 YAML 文件如下：

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: armo-ingress-example
spec:
  ingressClassName: nginx
  rules:
  - host: armoexample.com
    http:
      paths:
      - path: /kubernetes
        pathType: Prefix
        backend:
          service:
            name: armoservice1
            port:
              number: 80
      - path: /kubernetes/security/
        pathType: Prefix
        backend:
          service:
            name: armoservice2
            port:
              number: 80
```

加上 TLS 定义块后，YAML 定义应当如下：

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: armo-ingress-example
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - armoexample.com
    secretName: armo-tls-example
  rules:
  - host: armoexample.com
    http:
      paths:
      - path: /kubernetes
        pathType: Prefix
        backend:
          service:
            name: armoservice1
            port:
              number: 80
      - path: /kubernetes/security/
        pathType: Prefix
        backend:
          service:
            name: armoservice2
            port:
              number: 80
```

这段内容把 TLS 块加在 YAML 定义的 `spec` 字段下。secret 通过创建时选定的名字 `armo-tls-example` 被引用。你还需要确保 TLS 块与 rules 块具有相同的 host，因为 TLS 是按 rules 定义的规则应用到 Ingress 流量上的。

## 获取 SSL 证书

获取 SSL 证书需要先搭好证书签发者（issuer）与证书颁发机构（CA）。issuer 通过定义如何获取、续期和使用证书，简化 CA 所生成证书的生命周期自动化。

我们将使用 [cert-manager](https://cert-manager.io/)，它是最流行的证书签发者之一。CA 则用 [Let's Encrypt](https://letsencrypt.org/)，同样是较流行的 CA 工具之一。

首先要做的是在 Kubernetes 集群中安装 cert-manager。如果用 Helm，这会相当简单；需要时可以参考 [cert-manager 的文档](https://cert-manager.io/docs/installation/)。

确认 cert-manager 安装正确之后，接着为 Let's Encrypt 创建证书 issuer 的 YAML 定义。记住：仅靠 cert-manager 本身无法签发证书，真正负责签发的是 CA，本例中是 Let's Encrypt。

面向 Let's Encrypt 的证书 issuer YAML 如下所示：

```yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: armo-letsencrypt-example
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    email: example@domain.com
    privateKeySecretRef:
      name: armo-letsencrypt-example
    solvers:
      - http01:
          ingress:
            class: nginx
```

从上面的 YAML 描述看，主要需要注意这几点：

- 构建该资源所用的 API 版本是 cert-manager 的版本。查阅 cert-manager 文档，确认你使用的是最新的稳定 API 版本。
- Let's Encrypt 的访问信息记录在 `email` 与 `privateKeySecretRef` 字段中。
- `acme` 字段是 issuer 类型。你可以在 cert-manager 文档中读到更多关于 [ACME](https://cert-manager.io/docs/configuration/acme/) 的内容。

证书签发者配置好之后，你需要在 Ingress 资源的 YAML 描述里引用它。这可以通过 YAML 文件中的注解完成。

沿用前面几节用过的 Ingress YAML 文件，新的 YAML 文件应当是：

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: armo-ingress-example
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: armo-letsencrypt-example
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - armoexample.com
    secretName: armo-tls-example
  rules:
  - host: armoexample.com
    http:
      paths:
      - path: /kubernetes
        pathType: Prefix
        backend:
          service:
            name: armoservice1
            port:
              number: 80
      - path: /kubernetes/security/
        pathType: Prefix
        backend:
          service:
            name: armoservice2
            port:
              number: 80
```

这里你添加了 `cert-manager.io/cluster-issuer`，以确保 cert-manager 检测到 YAML 中定义的 `armo-letsencrypt-example` 集群 issuer 被使用，并去获取证书。证书对应的是你之前添加的 TLS hostname 字段中定义的名字。

把这些注解加到 Ingress 资源定义上，配置 SSL 证书所需的步骤就都完成了。

证书从申请到落地的完整回路如下图：注解只是触发器，Secret 才是 Ingress 真正读取的对象，而续期靠的是同一个回路重跑。

{{< figure src="/images/posts/cncf/233-how-to-secure-kubernetes-ingress/02-cert-lifecycle.svg"
    caption="证书生命周期回路：Ingress 注解触发 cert-manager，cert-manager 走 ACME http01 找 Let's Encrypt 签证书，产物写回 Secret，到期前再由同一回路续期。" >}}

## 结论

Ingress 是一个强大的 Kubernetes 资源，能够有效地保护它，你就能充分发挥它的潜力，同时也借此加固 Kubernetes 应用的安全。

本文覆盖了在 Ingress 中配置 TLS 以增强安全性的基础。不过还有更多复杂的安全措施与实践可以应用，这时就可以请出 Kubescape 这类方案。

Kubescape 是一个 Kubernetes 开源平台，提供多云 K8s 的统一视图，包含风险分析、安全合规、RBAC 可视化以及镜像漏洞扫描。

想更深入地了解 Kubescape 如何帮助你提升 Kubernetes 环境与集群的安全性，请[访问 Kubescape 的 GitHub 页面](https://github.com/armosec/kubescape)。

## 总结

- **TLS 的归属者是 Ingress Controller，不是 Ingress 资源。** 资源里只留一个 `secretName` 指针，真正的证书文件由 controller 读取；这也解释了为什么排查证书问题时应该先看 controller 的日志，而不是 `kubectl get ingress`。
- **`tls.hosts` 与 `rules.host` 必须逐字一致。** 两者不一致时证书照样会签发成功，但握手时 SNI 匹配不到对应条目，表现是浏览器报证书名不匹配——这是最容易浪费时间的一类「配置看起来都对」的故障。
- **ACME 与 cert-manager 分工不要混。** cert-manager 是流程编排器（申请、写入 Secret、续期），Let's Encrypt 才是签发实体；`ClusterIssuer` 是集群级对象，跨 namespace 复用，换成 namespace 级的 `Issuer` 则要每个 namespace 各建一份。
- **`http01` 校验依赖那个 Ingress 真的能被公网访问。** solver 会临时创建校验用的 Ingress 与 Service，如果集群入口没有对外暴露、或 `ingress.class` 与实际 controller 不符，签发会一直卡在 `Challenge` 阶段。
- **别把 NetworkPolicy 当作 TLS 的替代品。** 前者解决东西向「谁能连谁」，后者解决「传的内容是否加密、对端是否可信」，两者是正交的两层，缺一层都不算加固完成。
