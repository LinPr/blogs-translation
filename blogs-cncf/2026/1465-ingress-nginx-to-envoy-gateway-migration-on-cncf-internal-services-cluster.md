# 在 CNCF 内部服务集群上把 ingress-nginx 迁移到 Envoy Gateway

> 原文标题：ingress-nginx to Envoy Gateway migration on CNCF internal services cluster
> 原文链接：https://www.cncf.io/blog/2026/04/13/ingress-nginx-to-envoy-gateway-migration-on-cncf-internal-services-cluster/
> 发布日期：2026-04-13
> 原文作者：Koray Oksay（Kubermatic）

---

## 核心要点

- Kubernetes 项目已宣布 **ingress-nginx 退役**，CNCF 内部服务集群因此必须换掉入口层，最终选了 **Gateway API + Envoy Gateway**。
- 迁移的形态不是「一个 Ingress 换一个 Gateway」，而是**共享一个 Gateway**：一个 Gateway 只创建一个 `LoadBalancer` Service，也就只对应一个云负载均衡器，成本和 IP 管理都可控。
- 最容易踩的坑是 `externalTrafficPolicy: Local`（默认值）：Oracle Cloud 的 LB 对没有 Envoy Pod 的节点做健康检查会失败，导致**全部后端被判定不健康**，必须显式改成 `Cluster`。
- 证书是最麻烦的部分：原证书的 `ownerReferences` 指向 Ingress 对象，**删 Ingress 会级联删掉 Certificate 和 Secret**，必须先用一条 `jq` 脚本摘掉 ownerReference。
- 迁移刻意**分成两期**：先搬流量、后交证书；等到让 cert-manager 通过 Gateway API 接管证书时，还需要拆 listener 才能配合 HTTP01 solver。
- 结论是 Gateway API 的**多层架构**分离度更好，代价是必须理解 `ReferenceGrant`、`BackendTLSPolicy` 这些额外资源类型。

## 导读

这篇文章是一个真实的迁移记录，不是产品介绍。Kubernetes 在 2025 年底宣布 ingress-nginx 退役后，CNCF 那个跑着 codimd、GUAC、kcp 的内部服务集群必须换入口，作者所在的 Kubermatic 团队把方案定成了 Gateway API + Envoy Gateway。文章按「架构差异 → 配置 → 怎么切流量 → 排障 → 证书 day 2 运维」的顺序走完了一遍，其中暴露的问题都带具体配置和命令：`externalTrafficPolicy` 的默认值、交叉命名空间证书的 `ReferenceGrant`、后端 HTTPS 的 `BackendTLSPolicy`，以及 cert-manager 接管 Gateway 时的 listener 拆分。如果你也在为 ingress-nginx 退役做方案，这篇可以直接当检查清单用。

---

CNCF 维护着一个 Kubernetes 集群，用来跑一些内部用途的服务（具体是 [codimd](https://github.com/hackmdio/codimd)、[GUAC](https://guac.sh/)、[kcp](https://www.kcp.io/)）。

Kubernetes 项目宣布了 **[ingress-nginx 退役](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/)**（注意不要和 [NGINX](https://github.com/nginx/nginx) 或 [NGINX Ingress Controller](https://github.com/nginx/kubernetes-ingress) 混淆），这也影响到了上面那个集群。于是我们开始找替代方案。

经过一些讨论，我们决定继续走 [gateway-api](https://gateway-api.sigs.k8s.io/guides/getting-started/) 这条路线，实现选 [Envoy Gateway](https://gateway.envoyproxy.io/)。

Envoy Gateway 是一个 CNCF 开源项目，用来把 Envoy Proxy 当作独立应用网关或基于 Kubernetes 的应用网关来管理。它通过 Gateway API 资源动态地创建并配置被托管的 Envoy Proxy。

> 💡 **译注**：这里的关键区别在于「谁拥有数据面」。ingress-nginx 的做法是控制器读取 Ingress 对象、自己生成一份 nginx.conf 再 reload；Envoy Gateway 的做法是把 Gateway / HTTPRoute 这些声明式对象翻译成 xDS 配置，通过 gRPC 推给 Envoy。前者的配置模型是「一张 conf 文件 + 注解」，后者的配置模型是「一组有层级关系的 CRD」。这就是为什么迁移时注解（annotation）没有对应物——`nginx.ingress.kubernetes.io/*` 这套东西必须翻译成显式的 API 对象，比如后端 HTTPS 就变成了 `BackendTLSPolicy`。

## gateway api 与 ingress-nginx 的架构差异

`ingress-nginx` 靠一个 `LoadBalancer` Service 工作：ingress controller 接收全部流量，再按 Ingress 对象里的配置分发。

而 gateway api 是多层设计的：

{{< figure src="/images/posts/cncf/1465-ingress-nginx-to-envoy-gateway-migration-on-cncf-internal-services-cluster/01-layering.svg"
    caption="两种入口层的结构差异：ingress-nginx 把所有行为压进一份 conf 和注解，Gateway API 把实现、监听器与路由拆成三层对象。" >}}

基于这个设计，可以为每个 `HTTPRoute` 和/或 `TLSRoute` 单独创建一个 `Gateway` 对象（每个 `Gateway` 在集群里都会创建一个 `LoadBalancer` 类型的 Service）。

## 服务集群的配置

也可以只配置一个共享的 `Gateway` 对象，然后在多个 `HTTPRoute` 上使用它。这是最接近当前 `ingress-nginx` 部署形态的配置方式，并且带来一些额外好处：

- *成本与资源效率*：单个 Gateway 意味着一个 LoadBalancer Service，也就对应一个云负载均衡器。多个 Gateway = 多个负载均衡器 = 成本显著上升。
- *运维简单*：管一个 Gateway 比管几十个简单。TLS 配置、监听器、整体网关策略都只有一个地方。
- *IP 地址管理*：入口点只有一个稳定 IP。如果有多个 Gateway，就得管理多个 IP 和 DNS 记录。

[这个目录](https://github.com/cncf/automation/tree/main/ci/cluster/services/manifests/envoy-gateway)包含了我们落地的全部配置：

1. 指定使用 Envoy Gateway 的 GatewayClass
2. 一个共享的 `Gateway`，为 Guac、codimd 和 kcp 提供服务
3. `EnvoyProxy`，用于配置 HPA、Service 类型以及其他代理设置
4. `ReferenceGrants`，允许 Gateway 跨命名空间访问 SSL 证书
5. 每个服务各自的 `HTTPRoutes`
6. `BackendTLSPolict`，用来承接原有的 nginx 注解中关于后端 HTTPS 连接的行为

> 💡 **译注**：原文这里把 `BackendTLSPolicy` 拼成了 `BackendTLSPolict`，属于原文笔误；实际资源名是 `BackendTLSPolicy`。另外，`ReferenceGrant` 的存在理由值得记一下：Gateway API 默认禁止跨命名空间引用对象（防止某个租户的路由偷偷挂上别人的证书），`ReferenceGrant` 是目标命名空间主动开的口子。这和 ingress-nginx 时代「注解里随手写个 secret 名字就能用」是完全不同的安全模型。

## 我们是怎么迁移的

我们有两个选项：

1. 先把 Envoy Gateway 挂到另一个公网 IP 上，配置 DNS 在 ingress-nginx 与 Envoy 之间做轮询
2. 让 Envoy Gateway 直接使用当前 IP，一次性把流量整体切过去

第一种更安全，但为了运维简单，我们选了第二种。

预留的 IP 地址以 EnvoyProxy 配置的形式提交进了仓库：

```
apiVersion: gateway.envoyproxy.io/v1alpha1
kind: EnvoyProxy
metadata:
  name: ha-envoy-proxy
  namespace: envoy-gateway
spec:
  provider:
    type: Kubernetes
    kubernetes:
      envoyService:
        externalTrafficPolicy: Cluster
        type: LoadBalancer
        patch:
          type: StrategicMerge
          value:
            spec:
              loadBalancerIP: "146.235.214.235" # Reserved IP address on the cloud provider
              ports:
              - name: https-443
                port: 443
                targetPort: 10443
                protocol: TCP
                nodePort: 32050 # Fixed NodePort for external LB backend and firewall configuration
...
```

**关键点：externalTrafficPolicy 设置**

我们最初因为 `externalTrafficPolicy: Local`（默认值）遇到了连接失败。这个设置会让 NodePort 只在有 Envoy Pod 运行的节点上监听。当 Oracle Cloud 的负载均衡器对没有 Pod 的节点做健康检查时，检查失败，于是所有后端都被标记为不健康。

> 💡 **译注**：这里值得展开一层，因为它是最容易在迁移中浪费几小时的问题。`externalTrafficPolicy: Local` 的本意是保留客户端源 IP（不经过 SNAT），代价是 kube-proxy 只在本地有 Pod 的节点上开放 NodePort。云 LB 的健康检查是打在所有注册节点上的，没 Pod 的节点自然拒绝连接，健康检查失败次数一多，LB 就把整个后端组判死。改成 `Cluster` 后，任何节点都能转发，健康检查恢复正常，但源 IP 会被 SNAT 掉。如果业务需要真实客户端 IP，正确做法不是改回 `Local`，而是在 Envoy 侧依赖 `X-Forwarded-For` 或配置 `preserveClientIP` 之类的代理协议支持。

### 证书怎么办？

我们选择继续使用由 `ingress-nginx` 通过注解申请出来的那批证书：

```
---
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
...
spec:
  gatewayClassName: envoy
  listeners:
  - name: https
    protocol: HTTPS
    port: 443
    hostname: "*.cncf.io"
    tls:
      mode: Terminate
      certificateRefs:
      - name: guac-tls
        namespace: guac
        kind: Secret
        group: ""
      - name: auth-dex-tls
        namespace: auth
        kind: Secret
        group: ""
...
```

但这些证书的 owner reference 指向的是 `Ingress` 对象。这意味着删掉一个 Ingress 会级联删除对应的 Certificate 和它的 Secret。

下面这条一行命令，可以把所有引用了 Ingress 的 Certificate 上的 ownerReference 去掉：

```
kubectl get certificate -A -o json | jq -r '.items[] | select(.metadata.ownerReferences[]? | .kind == "Ingress") | "\(.metadata.namespace) \(.metadata.name)"' | while read NS NAME 
do 
    kubectl patch certificate $NAME -n $NS --type=json \
      -p='[{"op": "remove", "path": "/metadata/ownerReferences"}]' 
done
```

### 跨命名空间的证书访问

由于证书存放的命名空间和 Gateway 不同，我们配置了 `ReferenceGrant` 资源来允许跨命名空间访问：

```
apiVersion: gateway.networking.k8s.io/v1beta1
kind: ReferenceGrant
metadata:
  name: allow-gateway-to-certs
  namespace: codimd
spec:
  from:
  - group: gateway.networking.k8s.io
    kind: Gateway
    namespace: envoy-gateway
  to:
  - group: ""
    kind: Secret
    name: codimd-tls
```

这个模式对每个存放证书的命名空间都重复了一遍。

### HTTPRoutes

[ingress2gateway](https://github.com/kubernetes-sigs/ingress2gateway) 帮助我们基于已有的 `Ingress` 资源生成 `HTTPRoute` 对象。

我们有一个特例：某个 ingress 配置了后端 HTTPS：

```
nginx.ingress.kubernetes.io/backend-protocol: HTTPS
nginx.ingress.kubernetes.io/proxy-ssl-name: api.services.cncf.io
nginx.ingress.kubernetes.io/proxy-ssl-secret: kdp/kcp-ca
nginx.ingress.kubernetes.io/proxy-ssl-verify: "on"
```

要在 Envoy Gateway 里实现同样的行为，我们创建了一个 `BackendTLSPolicy`：

```
apiVersion: gateway.networking.k8s.io/v1
kind: BackendTLSPolicy
metadata:
  name: kdp-backend-tls
  namespace: kdp
spec:
  targetRefs:
  - group: ''
    kind: Service
    name: kcp-front-proxy
  validation:
    caCertificateRefs:
    - name: kcp-ca
      group: ''
      kind: Secret
    hostname: api.services.cncf.io
```

下图把这次迁移的流量路径与配置对象对应关系画出来：

{{< figure src="/images/posts/cncf/1465-ingress-nginx-to-envoy-gateway-migration-on-cncf-internal-services-cluster/02-request-path.svg"
    caption="迁移后的请求路径：云 LB 经固定 NodePort 打到共享 Gateway，再按 hostname 分给各服务的 HTTPRoute，后端 HTTPS 由 BackendTLSPolicy 声明。" >}}

## 排障

### TLS 握手失败

如果在 TLS 握手时遇到 `SSL_ERROR_SYSCALL` 错误：

1. 检查 Gateway listener：确认 HTTPS listener 配置在 443 端口
2. 确认证书已加载：检查所有被引用的证书都存在且可访问
3. 检查 ReferenceGrants：确认跨命名空间访问证书是被允许的
4. 查看 Envoy 日志：

```
kubectl logs -n envoy-gateway-system -l gateway.envoyproxy.io/owning-gateway-name=shared-gateway
```

### 负载均衡器健康检查失败

如果云负载均衡器把后端显示为不健康：

1. 确认 externalTrafficPolicy：应该是 Cluster，不是 Local
2. 检查 NodePort 可达性：从节点上测试 NodePort 是否有响应
3. 检查健康检查配置：确认 LB 的健康检查与服务配置匹配
4. 检查防火墙规则：确认安全组/NSG 允许来自 LB 子网到 NodePort 的流量

### 证书没有被提供

如果 OpenSSL 拿不到证书：

```
echo | openssl s_client -connect <lb-ip>:443 -servername <hostname> 2>/dev/null | openssl x509 -noout -text
```

这说明证书没有被加载。检查：

1. 证书已在 Gateway 的 certificateRefs 中被引用
2. 跨命名空间访问所需的 ReferenceGrant 存在
3. Gateway 状态显示 Programmed: True

## 证书的 day 2 运维

我们决定稍后再迁移证书，以此收窄迁移范围，并在迁移当时直接复用现有证书。但当它们过期时，我们可能会陷入麻烦。要确保证书由 Gateway API + cert-manager 管理，你需要做下面这些事：

### 1. 确认 cert-manager 支持 Gateway API

你需要在 cert-manager 上启用 Gateway API 支持：

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: cert-manager
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://charts.jetstack.io
    targetRevision: v1.17.2
    chart: cert-manager
    helm:
      values: |
        config:
          enableGatewayAPI: true ## Make sure this exists!
```

### 2. 更新 `ClusterIssuer`

要么更新当前 issuer，要么新建一个：

```
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-prod
spec:
  acme:
    preferredChain: ""
    privateKeySecretRef:
      name: letsencrypt-prod
    server: https://acme-v02.api.letsencrypt.org/directory
    solvers:
    - http01:
        gatewayHTTPRoute:
          parentRefs:
          - group: gateway.networking.k8s.io
            kind: Gateway
            name: shared-gateway       ## this is the name of your gateway
            namespace: envoy-gateway   ## where your gateway resides
```

### 3. 给 Gateway 打上 cert-manager 注解

就像我们对 ingress-nginx 做的那样，需要加上注解：

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: shared-gateway
  namespace: envoy-gateway
  annotations:
    # needs to match with the ClusterIssuer you created/updated on previous step
    cert-manager.io/cluster-issuer: letsencrypt-prod  
spec:
  gatewayClassName: envoy
```

### 4. 拆分 listener

我们最初所有 host 共用一个 listener，但它们必须拆开（除非你为泛域名证书使用 DNS solver）。

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: shared-gateway
  namespace: envoy-gateway
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
spec:
  gatewayClassName: envoy
  addresses:
   - type: IPAddress
     value: 146.235.214.235
  listeners:
  - name: https-guac
    protocol: HTTPS
    port: 443
    hostname: guac.cncf.io
    tls:
      mode: Terminate
      certificateRefs:
      - name: guac-tls-gw
        kind: Secret
        group: ""
    allowedRoutes:
      namespaces:
        from: All

    # added for cert-manager HTTP01 solver
  - name: http-guac
    protocol: HTTP
    port: 80
    hostname: guac.cncf.io
    allowedRoutes:
      namespaces:
        from: All

  - name: http-api-guac
    protocol: HTTP
    port: 80
    hostname: api.guac.cncf.io
    allowedRoutes:
      namespaces:
        from: All

    # added for cert-manager HTTP01 solver
  - name: https-notes
    protocol: HTTPS
    port: 443
    hostname: notes.cncf.io
    tls:
      mode: Terminate
      certificateRefs:
      - name: codimd-tls
        kind: Secret
        group: ""
    allowedRoutes:
      namespaces:
        from: All

  - name: http-notes
    protocol: HTTP
    port: 80
    hostname: notes.cncf.io
    allowedRoutes:
      namespaces:
        from: All
...
```

> 💡 **译注**：为什么必须拆 listener？cert-manager 的 HTTP01 solver 会在同一个 Gateway 上临时创建一条指向 challenge 服务的 `HTTPRoute`，而这条路由是绑在某个 hostname 上的。如果 HTTPS 与 HTTP 共用一个 listener，hostname 只能写一个值（或通配符），challenge 路由就无法精确匹配到待验证的域名。拆成「每域名一对 HTTPS/HTTP listener」后，challenge 才能落在对应域名的 80 端口 listener 上。这也是为什么每个 HTTPS listener 旁边都跟着一条同名 hostname 的 HTTP listener。

### 5. 移除多余的 `ReferenceGrants`

因为新证书与 Envoy Gateway 创建在同一个命名空间（我们的例子中是 `shared-gateway`），我们不再需要 `ReferenceGrants` 了。于是删掉它们：

```
kubectl delete referencegrant --all -A
```

## 结论

从 ingress-nginx 迁移到 Envoy Gateway，需要特别注意：

- 证书所有权与跨命名空间访问
- 云负载均衡器集成（NodePort、健康检查、externalTrafficPolicy）
- 需要 HTTPS 上游连接的服务，其后端 TLS 配置

与 ingress-nginx 相比，Gateway API 的多层架构提供了更好的关注点分离，代价是需要理解 `ReferenceGrants` 和 `BackendTLSPolicy` 这些额外的资源。

一句话总结：云原生世界在 ingress nginx 日落之前就已经给出了替代方案。希望这点小经验能帮到正在迁离 ingress nginx 的你。

## 总结

- **架构差异决定了迁移工作量**：ingress-nginx 的「一个 Service + 一份 conf」被换成了 GatewayClass → Gateway → HTTPRoute 三层，注解不再有对应物，所有行为都要落到显式 API 对象上。
- **共享 Gateway 是这类中小集群的最优选**：一个 Gateway = 一个云 LB = 一个稳定 IP，成本和 DNS 管理都简单；只有确实需要隔离入口（不同 IP、不同 TLS 策略）时才多建 Gateway。
- **`externalTrafficPolicy` 是切换瞬间最容易翻车的开关**：默认的 `Local` 会让云 LB 的健康检查在无 Pod 节点上失败，把整个后端组判为不健康。
- **证书的坑在所有权而不在配置**：`ownerReferences` 指向 Ingress 意味着删 Ingress 会带走 Secret，迁移前必须先把所有权摘掉，否则清理旧 Ingress 时证书一起消失。
- **分两期迁移是合理的取舍**：先切流量、后交证书能显著收窄单次变更的风险面，但必须提前确认 cert-manager 的 Gateway API 支持、ClusterIssuer 的 `gatewayHTTPRoute` solver、listener 拆分这三件事都通了。
- **可复用的排障顺序**：TLS 失败先看 listener 与 certificateRefs，再看 ReferenceGrant 与 Gateway `Programmed` 状态；LB 不健康先看 `externalTrafficPolicy`，再看 NodePort 与安全组。
