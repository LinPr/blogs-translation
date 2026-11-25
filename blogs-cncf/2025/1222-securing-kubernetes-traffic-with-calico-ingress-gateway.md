# 用 Calico Ingress Gateway 保护 Kubernetes 流量

> 原文标题：Securing Kubernetes Traffic with Calico Ingress Gateway
> 原文链接：https://www.cncf.io/blog/2025/06/06/securing-kubernetes-traffic-with-calico-ingress-gateway/
> 发布日期：2025-06-06

---

## 核心要点

- Calico v3.30 引入 Calico Ingress Gateway：基于 Envoy 实现 Kubernetes Gateway API，用 `GatewayAPI` 这个 Tigera Operator CR 一键开启，无需另装入口控制器。
- Gateway API 相比 Ingress 的三个实质差异：标准可移植（换实现只换 `gatewayClassName`）、角色分离（平台团队管 Gateway，应用团队管 HTTPRoute）、原生支持更多协议与流量切分。
- 完整链路只需 4 个对象：`GatewayAPI`（开启开关）→ `Gateway`（:80 与 :443 两个 listener）→ 两个 `HTTPRoute`（一个做 ACME challenge + 301 跳转，一个做 HTTPS 转发）→ 后端 Service。
- TLS 全自动：cert-manager 通过 `gatewayHTTPRoute` solver 走 HTTP-01 挑战，签发的证书直接写进 Gateway 引用的 Secret，应用代码零改动。
- 关键顺序坑：必须先让 `/.well-known/acme-challenge/` 路径在 :80 上可达，否则 ACME 验证失败；签发完成后再靠 `RequestRedirect` 把其余流量 301 到 HTTPS。

## 导读

这是一篇带完整可复现步骤的动手文：在一台 EKS 集群上装 Calico v3.30、部署 Google 的 Online Boutique 示例应用、用 Calico Ingress Gateway 做入口，再用 cert-manager 自动签发 Let's Encrypt 证书并强制 HTTPS。真正值得读的不是命令本身，而是它演示的 Gateway API 角色分工——Gateway 归平台团队、HTTPRoute 归应用团队，这个边界同时也是权限边界。文中的 ACME 路径顺序与 DNS 前置条件，是照抄命令时最容易踩的两个坑。

---

***Kubernetes、Envoy、GatewayAPI、cert-manager、CNI、Calico***

如果你管理过 Kubernetes 里的流量，多半已经熟悉 Ingress 控制器的世界。多年来，Ingress 一直是我们把 HTTP/S 服务暴露出去的标准方式。但说实话，它常常让人感觉像是一种妥协。我们为了开启关键特性去和各种控制器专属的 annotation 搏斗，把基础设施关注点和应用关注点的界线搞得模糊，有时还希望能有更丰富的协议支持，或者更标准化的做法。这堆"厂商注解"虽然能用，却凸显了一个标准的局限——它难以跟上现代多团队环境日益复杂的需求，甚至导致了安全漏洞。

## 稍等，这是不是"Ingress vs Gateway API"那场争论？

是的，而且这场争论很关键。Kubernetes Gateway API 不是 Ingress v2，而是一次根本性的重新设计，是 Kubernetes 入口的"未来"，由社区构建，正面回应上述这些挑战。

## Gateway API 到底哪里不同？

在评估 GatewayAPI 与 Ingress 控制器时，我总结出三个要点：

- **标准化与可移植性**：它试图提供一个核心的、标准的方式来管理入口，减少对厂商私有 hack 的依赖，让切换实现变得更容易——换掉 class，它应该就"直接能用"。
- **基于角色的架构**：它最大的收益大概是把关注点分开了。基础设施团队管理 Gateway（入口、TLS、端口），应用团队管理自己的 HTTPRoute（或 TCPRoute 等），定义自己的流量该往哪去。这与现代分权型组织的运作方式一致。
- **更丰富的能力**：它原生支持更多协议，并提供实现高级路由、流量切分与过滤的标准方式——这些能力在 Ingress 里往往要靠非标准方案才能做到。

## Ingress 的困境

Ingress 控制器的格局是一堆各有想法的厂商拼在一起。它们都能把 HTTP/S 流量路由进你的集群，但当你把服务扩展到其他协议时，就只能任凭那个厂商摆布、看它实现了哪些能力。更糟的是，当你某天想从旧的 Ingress 控制器迁移到新的实现时，就会遇到"厂商锁定"这场令人愉快的对话——它把你的手绑住了。如果你想知道厂商锁定在这里怎么起作用，不妨仔细看看你的 Ingress 资源：它们是不是都共享某种 annotation？

那堆"厂商注解"虽然能用，却只属于你当前使用的那个优秀方案——这正凸显了一个标准的局限：它难以跟上节奏，甚至导致了[安全漏洞](https://kubernetes.io/blog/2025/03/24/ingress-nginx-cve-2025-1974/)。

下图对比两代入口标准的分工方式：

{{< figure src="/images/posts/cncf/1222-securing-kubernetes-traffic-with-calico-ingress-gateway/02-role-split.svg" caption="Ingress 把职责压在一堆厂商注解上；Gateway API 用 Gateway / HTTPRoute 两个 CRD 把基础设施职责与应用职责切开，切开的边界同时也就是 RBAC 的授权边界。" >}}

> 💡 **译注**：角色分离之所以是"最大的收益"，关键不在可读性而在权限模型。Ingress 时代，改一条路由通常意味着要能改 Ingress 资源本身，而 Ingress 资源往往和 TLS Secret、负载均衡配置挤在一起，于是应用团队实际上拿到了远超其应用范围的权限。Gateway API 把这块切成两个对象：`Gateway`（集群级入口，由平台团队授予 `gateway.networking.k8s.io` 的写权限）+ `HTTPRoute`（命名空间级路由，应用团队自己管）。`parentRefs` 就是这两个对象之间的显式契约——没有 `allowedRoutes` 授权，应用团队写不出能生效的路由。

# 这篇博客的目的

虽然 Ingress 不会明天就消失，但方向已经清楚。Gateway API 提供了一条通往更健壮、更安全、更易管理的入口策略的路径。而现在，在 Calico v3.30 里，我们推出了 Calico Ingress Gateway——一个强大的、基于 Envoy 的下一代标准实现，触手可及。

本文会带你过一遍配置与基本设置，让你能运行一个安全的网站部署。我们会搭起 Calico Ingress Gateway，演示它的核心概念如何实际运作，并且关键地展示如何用自动化 TLS 证书和强制 HTTPS 轻松保护你的应用，把那些 annotation 的挣扎留在身后。让我们一起构建 Kubernetes 入口的未来。

# 前置条件

本文某种意义上是一份技术梳理：你该期待什么、该做什么、各部分如何串起来。你可以逐节阅读以理解基本原理与流程，也可以直接复制粘贴这些命令在你自己的环境里跑一遍 demo。话说回来，有一些前置条件是需要的：

- `eksctl`
- `awscli` + AWS 账号
- 一个支持负载均衡的 Kubernetes 环境（本示例使用 EKS）
- 最新版本的 Calico，v3.30.0 或以上
- 一个有效域名，[本教程使用 Route53](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/domain-register.html)。（SSL 证书需要它；下一节也提供了自签名证书的替代方案）
- 一个浏览器，用来验证某些设置

# 启动一个 Kubernetes 集群

我们需要一个运行中的 Kubernetes 环境来部署 Calico、我们的应用，以及 Gateway API 资源——这一步就做这件事。本示例用 EKS，因为我们想把 GatewayAPI 资源绑到一个真实域名和有效证书上，以强调它在真实场景中的应用。**不过，如果你没有任何云厂商的访问权限，也不用担心！**

只需按[这个链接](https://github.com/frozenprocess/calico-gateway-api-examples)用自签名证书搭一个本地环境。

我们用 `eksctl` 创建一个 EKS 集群。

```
eksctl create cluster --name  my-calico-cluster
```

## 用 Operator 安装 Calico

首先安装 Tigera Operator，这是管理 Calico 及其组件生命周期的推荐方式。Operator 简化了 Calico 与集群网络的安装、升级与配置过程。

```
kubectl create -f https://raw.githubusercontent.com/projectcalico/calico/v3.30.0/manifests/operator-crds.yaml
kubectl create -f https://raw.githubusercontent.com/projectcalico/calico/v3.30.0/manifests/tigera-operator.yaml
```

用以下命令验证 Operator 安装：

```
kubectl rollout status -n tigera-operator deployment/tigera-operator
```

接下来，我们应用一个 Installation 自定义资源（CR）来为具体的 EKS 环境配置 Calico。这个 CR 定义了 Calico 该如何部署。在 EKS 上，我们指定 AmazonVPC CNI 插件并显式禁用 BGP，因为网络由底层 AWS 基础设施处理。

**注意**：要使用 Calico eBPF 数据面，请查阅[这份文档](https://docs.tigera.io/calico/latest/operations/ebpf/enabling-ebpf)。

用以下命令告诉 Operator 如何在我们的环境里安装 Calico。

```
kubectl create -f - <<EOF
kind: Installation
apiVersion: operator.tigera.io/v1
metadata:
 name: default
spec:
 kubeletVolumePluginPath: None
 kubernetesProvider: EKS
 cni:
   type: AmazonVPC
 calicoNetwork:
   bgp: Disabled
EOF
```

安装流程先是应用 Tigera Operator 所需的 CRD，然后部署 Operator 本身。Operator 跑起来之后，Installation CR 告诉它如何针对环境裁剪 Calico，确保与 EKS 网络平滑集成。

用以下命令验证安装：

```
kubectl get tigerastatus
```

你应该会看到类似下面的结果：

```
NAME         AVAILABLE   PROGRESSING   DEGRADED   SINCE
calico       True        False         False      4d10h
ippools      True        False         False      4d10h
```

## 部署一个示例应用

为了演示 Gateway API 与 Calico Ingress Gateway 的能力，我们部署 [Google 的 "Online Boutique"](https://github.com/GoogleCloudPlatform/microservices-demo)，一个流行的微服务 demo 应用。它提供了真实的多服务架构和面向用户的前端，非常适合展示流量管理与安全。

我们用下面的命令部署，它会直接从官方 GitHub 仓库拉取 Kubernetes manifest 并创建所需的 Deployment 与 Service：

```
kubectl create -f 
https://raw.githubusercontent.com/GoogleCloudPlatform/microservices-demo/refs/heads/release/v0.10.2/release/kubernetes-manifests.yaml
```

部署完成后，我们检查 frontend 的部署状态并找出关联的 ClusterIP Service：

```
kubectl  rollout status deployment/frontend
```

你可以用以下命令检查 Service：

```
kubectl get svc  | egrep frontend
```

你应该会看到类似下面的结果：

```
frontend                ClusterIP      10.100.42.132    <none>                                                                   80/TCP         5d19h
frontend-external       LoadBalancer   10.100.43.33     a78ef864683d543e59c7d91fba812176-247554297.us-west-2.elb.amazonaws.com   80:30816/TCP   5d19h
```

到这里我们可以确认，应用已经成功部署，客户可以用负载均衡提供的 DNS 名称访问它。但这份流量是未加密的——这正是我们要处理的关键安全缺口。

接下来的步骤里，我们会用 Calico Ingress Gateway 给应用配上 SSL，让它在 HTTPS 下运行，而不改动任何应用或服务端代码。

# 启用 Calico Ingress Gateway

现在，把 Calico Ingress Gateway 打开。我们通过应用一个 GatewayAPI CR 来完成。记住，这个 CR 属于 Tigera Operator（`operator.tigera.io/v1`），起"开关"的作用。创建它就告诉 Operator 去部署它托管的 Envoy Proxy，由它来处理进来的流量。Calico 用 Envoy 作为引擎来实现官方 Kubernetes Gateway API 标准，让我们获得强大的路由与安全能力。

用以下命令启用 Calico Ingress Gateway 能力：

```
kubectl create -f - <<EOF
apiVersion: operator.tigera.io/v1
kind: GatewayAPI
metadata:
 name: default
EOF
```

这个 Calico 专属的 GatewayAPI 资源是一个必要前提——有了它，我们才能使用标准的 Kubernetes Gateway API 对象。

用以下命令检查部署状态：

```
kubectl wait --for=condition=Available tigerastatus gatewayapi
```

为确保 Envoy 部署完全就绪再继续，我们等上一条命令返回 "condition met"。

Calico Ingress Gateway 打包了一个安全的自构建 Envoy Proxy 镜像——Envoy 是一个流行且功能丰富的开源项目，无需多做介绍。我们的集成提供了一组工具，你可以用它们来保护、操纵甚至改变 L7 通信，比如 HTTP、gRPC 等。

# SSL 证书与 cert-manager 自动化签发

手动管理 TLS 证书既繁琐又易错。cert-manager 自动化了签发、续期与配置，确保我们的应用始终持有有效证书。

```
kubectl create -f 
https://github.com/cert-manager/cert-manager/releases/download/v1.17.2/cert-manager.yaml
```

## Gateway API 集成

cert-manager 的 GatewayAPI 集成默认不启用。这部分负责监听 gateway api 资源并为其签发证书。

用以下命令启用 gatewayapi 集成：

```
kubectl patch deployment -n cert-manager cert-manager --type='json' --patch '
[
  {
    "op": "add",
    "path": "/spec/template/spec/containers/0/args/-",
    "value": "--enable-gateway-api"
  }
]'
```

## ClusterIssuer

Issuer 与 ClusterIssuer 是 cert-manager 中代表可签发证书请求的证书颁发机构（CA）的资源。cert-manager 中每个 Certificate 资源都需要一个关联的 Issuer（或 ClusterIssuer）。

在我们的场景里，创建一个 ClusterIssuer——一个集群级资源，用于配置本示例中的 CA：Let's Encrypt。我们把它配置为使用 HTTP-01 挑战方式做域名验证，并显式告诉它通过 `calico-demo-gw` 这个 Gateway 来完成挑战（这在后面的步骤里更说得通）。

📌 注意：务必把 `<USER-YOUR-EMAIL-HERE>` 替换成你真实的邮箱地址。Let's Encrypt 需要它来发送重要的过期通知和服务条款更新。

用以下命令创建 clusterissuer 资源：

```
kubectl create -f -<<EOF
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt
spec:
  acme:
    server: https://acme-v02.api.letsencrypt.org/directory
    email: <USER-YOUR-EMAIL-HERE>
    privateKeySecretRef:
      name: letsencrypt-account-key
    solvers:
    - http01:
        gatewayHTTPRoute:
          parentRefs:
          - kind: Gateway
            name: calico-demo-gw
            namespace: default
EOF
```

# 部署 Gateway API 资源

这里是 Gateway API 施展魔法的地方！我们用标准的、可移植的资源来定义流量如何进入集群、又往哪里去。

在这个示例中，需要创建两个关键的 Gateway API 资源：

- **Gateway**：作为外部流量的入口，绑定到特定地址和端口。
- **HTTPRoute**：定义实际的路由规则，指定请求应如何匹配并转发到后端服务。

### Gateway

Gateway 资源定义集群对外的流量入口，通常由平台或基础设施团队拥有和管理。它指定一个 `gatewayClassName`（在我们的场景里是 `tigera-gateway-class`），表示这个 Gateway 实例应由 Calico 的 Ingress Gateway 管理。

在 spec 里我们定义两个 listener，它们描述 Gateway 暴露的网络接口，例如 80 端口的 HTTP 流量和 443 端口的 HTTPS 流量。每个 listener 都可以通过名字与路由关联（下一节详述）。根据每个 section 的协议能力，这些 listener 决定接受哪些协议以及如何处理它们。

用以下命令创建一个 gateway：

```
kubectl create -f - <<EOF
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
 annotations:
  cert-manager.io/cluster-issuer: letsencrypt
 name: calico-demo-gw
spec:
 gatewayClassName: tigera-gateway-class
 listeners:
   - name: http
     protocol: HTTP
     port: 80
   - name: https
     protocol: HTTPS
     port: 443
     hostname: <REPLACE_WITH_YOUR_DOMAIN>
     tls:
       mode: Terminate
       certificateRefs:
       - kind: Secret
         group: ""
         name: secure-demo-cert
EOF
```

当 Gateway 被创建时，会触发一个 Kubernetes LoadBalancer Service 的创建，使 Gateway 可被外部客户端访问。你可以通过列出 `tigera-gateway` 命名空间中名为 `envoy-default-calico-demo-gw-xxxxxxx` 的 Service 来确认这一点。

**注意**：这一步需要把 Calico Ingress Gateway 的 IP 加到我们在 https 部分添加的域名 A 记录上。请记住，不同域名注册商更新 DNS 记录的方式不同。

下面的图把这条请求路径画出来——注意两个 listener 各自挂一条 HTTPRoute：

{{< figure src="/images/posts/cncf/1222-securing-kubernetes-traffic-with-calico-ingress-gateway/01-request-path.svg" caption="请求路径：:80 的 listener 由 http-redirect 路由接管，除 ACME 挑战路径外一律 301 跳转到 :443；:443 的 listener 终止 TLS 后由 https-access 路由转发到 frontend Service。" >}}

### HTTPRoute

现在 Gateway 已就绪，我们需要写路由逻辑。

HTTPRoute 是应用级路由逻辑的所在，通常由应用或平台团队管理。它定义流量在被 Gateway 接受之后，应如何在集群内路由。

在我们的示例里，HTTPRoute 通过 `parentRef` 和 `sectionName` 挂到前面定义的 Gateway 上。这形成了一次清晰的交接：Gateway 负责入口流量，HTTPRoute 决定拿它怎么办。

首先，我们要允许任何到 `/.well-known/acme-challenge/` 的连接通过，这是 ACME 证书挑战所必需的。我们可以在其他规则之前加一条特殊匹配来做到这点。

```
 - matches:
      - path:
          type: PathPrefix
          value: /.well-known/acme-challenge/
```

接下来要确保其他任何 http 请求都拿到一个重定向响应头，把用户送到 HTTPS 网关。

```
   - matches:
      - path:
          type: PathPrefix
          value: /
      filters:
      - type: RequestRedirect
        requestRedirect:
          scheme: https
          statusCode: 301
          port: 443
```

最后，要确保所有连到 HTTPS 网关的请求都被路由到我们的内部服务。

```
backendRefs:
      - group: ""
        kind: Service
        name: frontend
```

用以下命令创建 HTTPRoute：

```
kubectl create -f - <<EOF
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: http-redirect
  namespace: default
spec:
  parentRefs:
  - group: gateway.networking.k8s.io
    kind: Gateway
    name: calico-demo-gw
    namespace: default
    port: 80
    sectionName: http
  rules:
    - matches:
      - path:
          type: PathPrefix
          value: /.well-known/acme-challenge/
      backendRefs:
      - group: ""
        kind: Service
        name: frontend
        namespace: default
        port: 80
        weight: 1
    - matches:
      - path:
          type: PathPrefix
          value: /
      filters:
      - type: RequestRedirect
        requestRedirect:
          scheme: https
          statusCode: 301
          port: 443
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: https-access
  namespace: default
spec:
  parentRefs:
  - group: gateway.networking.k8s.io
    kind: Gateway
    name: calico-demo-gw
    namespace: default
    port: 443
    sectionName: https
  rules:
    - matches:
      - path:
          type: PathPrefix
          value: /
      backendRefs:
      - group: ""
        kind: Service
        name: frontend
        namespace: default
        port: 80
        weight: 1
EOF
```

此时，把浏览器指向你的域名，应该就能打开 Online Boutique。

```
curl -I https://secure-demo.calico.ninja/
```

你应该会看到类似下面的结果：

```
HTTP/2 200 
set-cookie: shop_session-id=dac269ac-ff27-4749-a494-5d5d6793eb7a; Max-Age=172800
date: Fri, 23 May 2025 00:53:42 GMT
content-type: text/html; charset=utf-8
```

**注意**：如果你对 HTTP 端口执行 curl，应该会看到一个 301 响应头，把用户重定向到 HTTPS 端点。

你也可以用惯用的浏览器检查证书。

恭喜，你已经用一个有效的 HTTPS 证书安全地部署了网站！

# 清理

如果你照着本文步骤创建了 demo 环境，用以下命令清理资源。

```
kubectl delete gateway calico-demo-gw
eksctl delete cluster my-calico-cluster
```

# 结论

Kubernetes 流量管理的旅程仍在演进。多年来 Ingress 为我们服务得很好，但随着应用与运维模型愈发复杂，它的局限也越来越明显。那堆"厂商注解"、模糊的责任边界、以及对更丰富协议支持的挣扎，都昭示着需要改变。

虽然 Ingress 不会一夜消失，但前进的道路已经清楚。Kubernetes Gateway API——由 Calico Ingress Gateway 这类实现带到现实中——提供了一条更可持续、更安全、功能更丰富的路径。跨出这一步，你采用的不只是一项新技术，而是在投资一种更精简、更有韧性、更面向未来的 Kubernetes 流量管理方式。

# 下一步

学习如何在真实场景中使用 Gateway API——[现在就观看该场次](https://www.youtube.com/live/Q8pbFLJIi5I?si=9FKzyxdvfAHYZ3Jj)。

探索 Calico Ingress Controller 的能力——[阅读文档](https://docs.tigera.io/calico/latest/networking/gateway-api)。

塑造 Gateway API 的未来——[在此参与](https://gateway-api.sigs.k8s.io/)。发现更多 Envoy 教程与技巧——[开始探索](https://gateway.envoyproxy.io/docs/tasks/)。

---

## 总结

- **这篇文的真正价值是"角色分工的可操作化"**：`Gateway` 由平台团队持有（含 listener、TLS Secret 引用），`HTTPRoute` 由应用团队在各自命名空间里写，`parentRefs` 是两者之间的契约。这个切分让 RBAC 边界和职责边界重合，也顺带解决了 Ingress 时代"改路由就要拿到入口资源全权限"的问题。
- **Calico Ingress Gateway 的形态**：不是新的独立控制器，而是 Tigera Operator 的一个开关（`kind: GatewayAPI`）+ 托管的一个自构建 Envoy 镜像。开启后 Gateway 会拉起一个 `LoadBalancer` Service，入口实现完全由 Operator 的版本管理。
- **ACME 与重定向的顺序不能反**：HTTP-01 挑战要求 `/.well-known/acme-challenge/` 在 :80 上以明文可达，所以 `http-redirect` 路由必须先放行这条 PathPrefix，再对 `/` 做 301。反过来写会让签发永远卡在 pending。
- **两个前置条件容易被忽略**：一是 `cert-manager` 部署要打上 `--enable-gateway-api` 参数（默认关闭，不打这个 patch 就不会监听 Gateway 资源），二是域名的 A 记录必须指向 Gateway 拉起的 LB IP，否则挑战请求根本到不了集群。
- **适用边界**：这套组合适合已有 Calico 做 CNI 的集群——入口与网络策略同源，省掉一层组件；若你只是想试 Gateway API 而不打算用 Calico，Envoy Gateway、Cilium Gateway、Istio 等实现同样遵循这套 CRD，这套 Gateway/HTTPRoute 的写法基本可以平移。
