# 用 Gateway API 在 SpinKube 上暴露 Spin 应用

> 原文标题：Exposing Spin apps on SpinKube with GatewayAPI
> 原文链接：https://www.cncf.io/blog/2026/02/26/exposing-spin-apps-on-spinkube-with-gatewayapi/
> 发布日期：2026-02-26
> 原文作者：Thorsten Hans（SpinKube 维护者、Akamai 高级开发者布道师）

---

## 核心要点

- **Gateway API 不是「Ingress v2」**：它把路由能力从厂商特有的注解里拆出来，变成 `GatewayClass`、`Gateway` 和 `HTTPRoute`/`GRPCRoute` 这类原子资源，按角色分工。
- **SpinKube 跑 Spin 应用不用容器**：它依赖 `containerd-shim` 实现（`containerd-shim-spin`）直接在 Kubernetes 工作节点上拉起进程，Pod、Service、Deployment 这些原语照常复用。
- **两个 Spin 应用走同一个 Gateway**：`spin-greeter` 与 `spin-prime-numbers` 各 2 副本，通过两条 `HTTPRoute` 按 `PathPrefix` 分流，`ReplacePrefixMatch` 把前缀剥掉再转发。
- **流程可以完整照抄**：`spin build` 编译到 `wasm32-wasip1` → `spin registry push` 推到 OCI registry（示例用 `ttl.sh`，24 小时有效）→ `spin kube scaffold` 生成清单 → `kubectl apply`。
- **控制器用 NGINX Gateway Fabric**：先装 Gateway API CRD（`v2.3.0`），再 `helm install ngf oci://ghcr.io/nginx/charts/nginx-gateway-fabric`，Gateway 会自动获得一个 `LoadBalancer` 类型的外部 IP。
- **分工带来的是收敛**：集群管理员维护可被多个应用共享的 `Gateway`，应用开发者只写自己那条 `HTTPRoute`，不需要往注解里塞路由逻辑。

## 导读

这篇文章解决一个很具体的问题：把 WebAssembly 应用跑在 Kubernetes 上之后，怎么让集群外面的人访问到它们。答案不是继续用 Ingress 加一堆厂商注解，而是换成 Gateway API——文章用一个完整可复现的 demo 走完全程：编译两个 Spin 应用、推到 OCI registry、生成清单、装 CRD 和控制器、创建 `Gateway` 与两条 `HTTPRoute`，最后用 `curl` 验证路径前缀确实把流量分到了正确的应用。读完你能拿到一套可以直接改成自己项目的工作流，也能理解为什么「管理员管入口、开发者管路由」这件事要被写进 API 结构里。

---

*Gateway API 并不只是「Ingress v2」，而是一套彻底重做的方式，用来把 Kubernetes 集群内的服务暴露出去，并且消除了把路由能力编码进厂商特有、非结构化注解里的需要。这篇文章将探讨如何用 Gateway API 暴露由 CNCF Spin 框架构建、由 SpinKube 提供运行时的 WebAssembly 应用。*

## SpinKube 是什么

[SpinKube](https://spinkube.dev/) 是一个 CNCF sandbox 项目，一套用于在 Kubernetes 之上运行无服务器 WebAssembly 应用（Spin 应用）的开源技术栈。虽然 SpinKube 复用了 Deployment、Service、Pod 这些 Kubernetes 原语，但运行你的无服务器 [Spin](https://spinframework.dev/) 应用完全不需要容器。它依靠一个 `containerd-shim` 实现，在底层 Kubernetes 工作节点上拉起进程来跑 Spin 应用。

想深入了解 SpinKube、以及如何把它部署到你的 Kubernetes 集群，可以看 [https://spinkube.dev](https://spinkube.dev/)。

> 💡 **译注**：为什么「不用容器」这件事值得单独说一句？Kubernetes 的调度、重启、滚动更新这一整套能力，本质上是在管 Pod；而 Pod 里的 workload 由容器运行时通过 CRI 提供。`containerd-shim-spin` 的价值就在于它把自己伪装成一个 shim——kubelet 照常调 CRI，shim 却在节点上直接起一个 wasm 运行时进程来执行 `.wasm`。于是 WebAssembly 应用不需要被打进镜像、不需要被解包成 rootfs，却能获得 Pod 级别的生命周期管理。反过来说，这也意味着调试时 `crictl` 看到的进程和传统容器不一样，别拿查容器的习惯去查它。

## Gateway API 是什么

**Gateway API** 是传统 `Ingress` 资源的现代继任者，并且是面向角色的设计，目标是为 Kubernetes 提供更具表达力、更可扩展的网络接口。Ingress 处理复杂逻辑时往往依赖一堆杂乱、厂商特有的注解，Gateway API 则把流量管理拆成原子资源——`GatewayClass`、`Gateway` 和各类路由（例如 `HTTPRoute`、`GRPCRoute`）。

这种拆分让基础设施管理员可以管理入口点，同时把「自己的服务怎么暴露」交给开发者控制，从而原生支持金丝雀发布、基于 header 的路由、流量镜像这类高级流量模式，而不需要定制配置。

想深入了解技术规范与资源层级，请移步官方的 [Gateway API 文档](https://gateway-api.sigs.k8s.io/)。

预置 Kubernetes 集群、安装 SpinKube、以及实现 Spin 应用都超出本文范围。不过你可以访问 <https://github.com/akamai-developers/exposing-spin-apps-with-gatway-api> ——这个仓库包含全部源码，以及在一台 LKE 集群上配置好 SpinKube 所需的说明。

要跟着本文的 demo 走一遍，你需要把相关制品部署到自己的 Kubernetes 集群。请先确认已安装以下工具：

- `spin` CLI（安装说明见 [https://spinframework.dev](https://spinframework.dev/)）
- Rust 以及 `wasm32-wasip1` target（详细说明见 <https://rust-lang.github.io/rustup/>）
- `kubectl` 和 `helm` 两个 CLI，用于操作 Kubernetes 集群（分别见 <https://kubernetes.io/docs/tasks/tools/> 和 <https://helm.sh/docs/intro/install>）
  - 装好 `kubectl` 后，请下载访问你集群所需的凭据

## 构建 Spin 应用并部署到 Kubernetes

先编译示例 Spin 应用的源码，把它变成 WebAssembly。在每个应用目录里执行一次 `spin build` 就可以了：

```
# Build the greeter application
pushd apps/greeter
spin build

 Building component greeter with `cargo build --target wasm32-wasip1 --release`
     Finished `release` profile [optimized] target(s) in 0.21s
 Finished building all Spin components

popd

# Build the prime_numbers application
pushd apps/prime-numbers
spin build

  Building component prime-numbers with `cargo build --target wasm32-wasip1 --release`
    Finished `release` profile [optimized] target(s) in 0.18s
  Finished building all Spin components
popd
```

应用编译完成后，我们用 `spin registry` 的 `push` 把它作为 OCI 制品分发出去。（如果你使用的 OCI 兼容仓库需要认证，必须先登录。在推送之前用 `spin registry login` 完成认证。）

提示：为了测试方便，我们使用 [ttl.sh](https://ttl.sh/)——一个允许匿名访问、临时性的 OCI 兼容仓库。只要在 tag 里指定 TTL，就能把应用存放 24 小时。

```
# specify variables
greeter_app_artifact=ttl.sh/spin-greeter:24h
primenumbers_app_artifact=ttl.sh/spin-prime-numbers:24h

# optional: Authenticate against registry
oci_reg_server=
oci_reg_user=
oci_reg_password=
spin registry login $oci_reg_server -u $oci_reg_user -p $oci_reg_password

# distribute the Spin applications
pushd apps/greeter
spin registry push $greeter_app_artifact --build
popd

pushd apps/prime-numbers
spin registry push $primenumbers_app_artifact --build
popd
```

最后，我们用 `spin kube scaffold` 命令生成所需的 Kubernetes 清单。

提示：Spin 对你如何把资源部署到 Kubernetes 不做任何规定。你可以用 `kubectl`，也可以做一个 Helm chart 用 helm CLI 部署，或者以 GitOps 的方式声明期望状态再部署。

为便于演示，我们直接把生成的清单通过管道交给 `kubectl apply`。清单的实际内容如下，供参考：

```
# Deploy the Spin applications to Kubernets
spin kube scaffold --from $greeter_app_artifact | kubectl apply -f -
spin kube scaffold --from $primenumbers_app_artifact | kubectl apply -f -
```

```
apiVersion: core.spinkube.dev/v1alpha1
kind: SpinApp
metadata:
  name: spin-greeter
spec:
  image: "ttl.sh/spin-greeter:24h"
  executor: containerd-shim-spin
  replicas: 2
---
apiVersion: core.spinkube.dev/v1alpha1
kind: SpinApp
metadata:
  name: spin-prime-numbers
spec:
  image: "ttl.sh/spin-prime-numbers:24h"
  executor: containerd-shim-spin
  replicas: 2
```

显然，执行 `spin kube scaffold` 时还有不少可调参数，强烈建议用 `--help` 参数查看该命令的文档。

## 测试 Spin 应用

我们用 `kubectl` 提供的传统端口转发来验证两个 Spin 应用是否按预期运行：

```
kubectl port-forward svc/spin-greeter 8080:80
```

用 `curl` 向应用发一个 GET 请求：

```
curl -i localhost:8080/hello/Akamai%20Developers

HTTP/1.1 200 OK
content-type: text/plain
transfer-encoding: chunked
date: Mon, 19 Jan 2026 13:55:34 GMT

Hello, Akamai Developers!
```

接着测试第二个 Spin 应用：

```
kubectl port-forward svc/spin-prime-numbers 8080:80
```

同样用 curl 调用该 Spin 应用暴露的某个端点：

```
curl -i localhost:8080/above/42

HTTP/1.1 200 OK
transfer-encoding: chunked
date: Mon, 19 Jan 2026 17:05:02 GMT

Next prime number above 42 is 43
```

两个应用都能正常工作了，现在可以终止端口转发（`CTRL+C`），开始把这两个 Spin 应用暴露出去。

## 安装 Gateway API CRD 与控制器

要使用 Gateway API，必须先在集群上安装对应的 Gateway API 资源（CRD），以及一个 Gateway API 控制器。

实现了 Gateway API 的控制器有好几个，你可以在 <https://gateway-api.sigs.k8s.io/implementations/> 找到可用控制器列表。本文先用 [NGINX Gateway Fabric](https://docs.nginx.com/nginx-gateway-fabric/)。

安装 Gateway API 资源：

```
kubectl kustomize "https://github.com/nginx/nginx-gateway-fabric/config/crd/gateway-api/standard?ref=v2.3.0" | kubectl apply -f -
```

安装 NGINX Gateway Fabric：

```
helm install ngf oci://ghcr.io/nginx/charts/nginx-gateway-fabric --create-namespace -n nginx-gateway
```

### 创建集群级的 Gateway API 资源

Gateway API 控制器装好后，我们先把一个 `Gateway` 部署到集群。可以把 `Gateway` 理解为进入 Kubernetes 集群的入口，它可以被多个应用共享。下面创建 `spinkube` 这个 `Gateway`，它将作为已经运行在 `default` 命名空间里的两个 Spin 应用的前置入口。

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
	name: spinkube
	namespace: default
spec:
	gatewayClassName: nginx
	listeners:
	- protocol: HTTP
	  port: 8080
	  name: http
	  allowedRoutes:
	  	namespaces:
	  		from: Same
```

`Gateway` 部署完成后，你应该会看到 `default` 命名空间里新出现一个名为 `spinkube-nginx`、类型为 `LoadBalancer` 的 Service；等云控制器分配到公网 IP，这个 IP 也会出现在输出里。

```
kubectl get services

NAME            TYPE         EXTERNAL-IP
spinkube-nginx  LoadBalancer 172.238.61.25
```

记下 `spinkube-nginx` 这个 Service 的外部 IP 地址，几分钟后我们要用它从集群外部向 Spin 应用发请求。

## 创建应用级的 Gateway API 资源

既然集群里部署了两个不同的 Spin 应用，我们也要创建两个 `HTTPRoute` 实例，并把它们关联到上一节创建的 `Gateway` 上。

提示：管理外部 DNS 超出本文范围，所以我们用简单的基于 PathPrefix 的路由，配合一个 Rewrite 过滤器，把进来的请求路由到目标 Spin 应用。

在 `default` 命名空间里创建以下 `HTTPRoute` 资源：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: greeter
  namespace: default
spec:
  parentRefs:
  - name: spinkube
  rules:
  - backendRefs:
    - name: spin-greeter
      port: 80
    filters:
    - type: URLRewrite
      urlRewrite:
        path:
          replacePrefixMatch: /
          type: ReplacePrefixMatch
    matches:
    - path:
        type: PathPrefix
        value: /greeter
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: prime-numbers
  namespace: default
spec:
  parentRefs:
  - name: spinkube
  rules:
  - backendRefs:
    - name: spin-prime-numbers
      port: 80
    filters:
    - type: URLRewrite
      urlRewrite:
        path:
          replacePrefixMatch: /
          type: ReplacePrefixMatch
    matches:
    - path:
        type: PathPrefix
        value: /prime-numbers
```

下图是这些对象之间的层级关系——上面三层由集群侧负责，最下面一行才是应用自己的东西：

{{< figure src="/images/posts/cncf/1415-exposing-spin-apps-on-spinkube-with-gatewayapi/01-gateway-layers.svg"
    caption="Gateway API 的对象层级：Gateway 定义入口与监听端口，GatewayClass 绑定到具体实现，HTTPRoute 负责路径匹配与后端，最终指向 SpinApp。" >}}

两条路由挂在同一个 Gateway 下，共享同一个外部 IP，靠路径前缀区分：

{{< figure src="/images/posts/cncf/1415-exposing-spin-apps-on-spinkube-with-gatewayapi/02-routing.svg"
    caption="一个 Gateway 扇出到两条 HTTPRoute：/greeter 与 /prime-numbers 分别指向两个 SpinApp 的 Service。" >}}

> 💡 **译注**：`ReplacePrefixMatch: /` 这一行是整份清单里最容易漏、也最容易配错的地方。Spin 应用自己只认识 `/hello/<name>` 和 `/above/<n>` 这样的路径，它并不知道自己被挂在 `/greeter` 或 `/prime-numbers` 下面。如果不改写，请求 `/greeter/hello/x` 会被原样转发给后端，应用匹配不到路由直接返回 404。`URLRewrite` 过滤器的作用就是在转发前把匹配到的前缀替换成 `/`，让后端看到的仍是它原本认识的那个路径。这也是 Gateway API 相比 Ingress 的一个实在好处：改写逻辑是 CRD 里的结构化字段，而不是某个厂商的 `nginx.ingress.kubernetes.io/rewrite-target` 注解。

## 访问 Spin 应用

所有 Kubernetes 资源都就位了，做最后一次测试。本文前面已经拿到了与 `Gateway` 关联的公网 IP 地址，我们再次用 `curl` 向两个 Spin 应用发请求：

```
# Send request to the greeter app
curl -i http:///<your_gateway_ip>:8080/greet/hello/Akamai%20Developers

HTTP/1.1 200 OK
Server: nginx
Date: Mon, 19 Jan 2026 16:37:22 GMT
Content-Type: text/plain
Transfer-Encoding: chunked
Connection: keep-alive

Hello, Akamai Developers!

# Send request to the prime-numbers app
curl -i http://<your_gateway_ip>:8080/prime-numbers/above/999

HTTP/1.1 200 OK
Server: nginx
Date: Mon, 19 Jan 2026 16:37:50 GMT
Transfer-Encoding: chunked
Connection: keep-alive

Next prime number above 999 is 1009
```

可以看到，请求因为路径前缀（`greeter` 或 `prime-numbers`）被路由到了目标 Spin 应用。

## 结语

Kubernetes Gateway API 简化了把集群内服务暴露出去的方式，并实现了精确的关注点分离。云基础设施与集群运维人员创建并管理 `Gateway` 这类可被多个应用共享的资源，而应用开发者提供应用（或服务）专属的资源，例如一个 `HTTPRoute`。

尤其在 SpinKube 之上运行几十甚至几百个不同的无服务器应用时，拥有健壮可靠的路由能力、确保应用能从集群外部访问，是至关重要的。Kubernetes 的 Gateway API 让这些管理工作变得轻松。

---

Akamai 的贡献者参与 SpinKube 的开发，把这个运行时带到其全球云与边缘网络。更多信息见 [akamai.com](https://www.akamai.com/blog/cloud/building-distributed-apps-akamai-fermyon-changing-game)。

---

## 总结

- **先分清「谁负责哪一层」**：`GatewayClass` 与 `Gateway` 属于集群管理员，`HTTPRoute` 属于应用开发者。这个边界是 Gateway API 存在的理由，也是它和 Ingress 最本质的差别。
- **`ReplacePrefixMatch` 不能省**：后端应用只认识自己的根路径，前缀匹配而不改写会导致 404；这一条在从 Ingress 迁移时最容易踩。
- **Spin 应用并非「特殊的 Pod」**：它走 `containerd-shim-spin` 在节点上直接起进程，但 Service、`kubectl port-forward`、`LoadBalancer` 这些排障与访问手段都一样可用——先用端口转发确认应用本身没问题，再排查路由。
- **demo 里有两处不影响理解的笔误**：仓库链接写成了 `...gatway-api`，第一条 `curl` 请求里多了一段 `/greet`。照抄时留意，否则会得到 404 或 404 之外的连接错误。
- 一句话概括：Gateway API 把「入站流量」从注解堆里解放成有结构的资源，而 SpinKube 证明了这套抽象不只适用于容器——无服务器 WebAssembly 应用照样能挂上去。
