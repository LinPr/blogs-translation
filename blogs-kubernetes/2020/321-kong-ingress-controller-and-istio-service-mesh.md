# Kong Ingress Controller 与 Service Mesh：在 Kubernetes 上为 Istio 配置 Ingress

> 原文标题：Kong Ingress Controller and Service Mesh: Setting up Ingress to Istio on Kubernetes
> 原文链接：https://kubernetes.io/blog/2020/03/18/kong-ingress-controller-and-istio-service-mesh/
> 发布日期：2020-03-18
> 原文作者：Kevin Chen（Kong）

---

## 核心要点

- Ingress 资源本身只是一组规则，没有 Ingress controller 的 Kubernetes 不知道该怎么处理它；本文用 Kong Ingress Controller 充当这层南北向入口。
- Kong Ingress Controller 0.7 新增三项能力：内置 Kubernetes Admission Controller 校验 CRD、内存模式（每个 Pod 内自配置，把故障爆炸半径限制在单个 Pod）、原生 gRPC 路由（支持按方法路由）。
- 关键坑只有一个注解：`ingress.kubernetes.io/service-upstream: "true"`。不加它，Kong 会自己从 Endpoints 里挑 Pod IP 作为上游，Envoy 拿到的就不是 Service 的 Cluster IP，负载均衡会失效。
- 同理，进入 Istio 的请求还要用 `KongIngress` 把 `preserve_host` 置为 `false`，并把 `host_header` 固定为 `productpage.default.svc`，Envoy 才能正确路由。
- 部署后的 Kong Pod 里有三个容器：Kong Gateway、Ingress controller、Istio 注入的 Envoy sidecar，请求按此顺序穿过。
- Bookinfo 的 6 个 Pod 每个都是 2/2（业务容器 + Envoy），3 个 reviews 版本共用一个 Service，由 sidecar 做版本间的负载均衡。

## 导读

Kubernetes 的 Ingress API 只定义「外部流量按什么规则进来」，真正执行规则的组件叫 Ingress controller。当集群里已经跑着 Istio 时，问题就变成两层代理怎么串：外层 Kong 负责南北向入口，内层 Envoy 负责服务间的东西向通信，两者都懂负载均衡，于是很容易在「谁定上游地址」这件事上打架。这篇文章是一份可照做的操作记录，从 Bookinfo 部署、Kong 无数据库模式安装，到 Ingress 规则落地，最关键的部分是两个注解——它们决定了请求是被 Kong 直接打到某个 Pod，还是老老实实交给 Envoy 再分发。照着走一遍，你会同时理解 Ingress controller 的职责边界和 service mesh 的接管点。

---

Kubernetes 已经成为编排容器以及容器内服务的既成标准。但集群外部的服务要如何访问集群内的服务呢？Kubernetes 提供了 Ingress API 对象，用来管理从集群外部对内部服务的访问。

Ingress 是一组规则，把入站连接代理到后端定义的 endpoint。然而，如果没有 Ingress controller，Kubernetes 拿到 Ingress 资源也不知道该做什么——这正是开源 controller 的用武之地。本文使用其中一个选项：Kong Ingress Controller。Kong Ingress Controller 在一年前开源，最近下载量达到一百万次。在最近的 0.7 版本中，还加入了 service mesh 支持。该版本的其他特性包括：

- **内置 Kubernetes Admission Controller**：在 Custom Resource Definition（CRD）被创建或更新时进行校验，拒绝任何无效配置。
- **内存模式（In-memory Mode）**：每个 Pod 里的 controller 主动配置同一 Pod 内的 Kong 容器，从而把 Kong 容器或 controller 容器单点故障的爆炸半径限制在该 Pod 之内。
- **原生 gRPC 路由**：现在可以通过 Kong Ingress Controller 原生路由 gRPC 流量，并支持基于方法（method-based）的路由。

如果你想深入了解 Kong Ingress Controller 0.7，请查看 [GitHub 仓库](https://github.com/Kong/kubernetes-ingress-controller)。

不过让我们回到 service mesh 支持，因为这是本文的主要焦点。Service mesh 把服务间通信抽象成一个 mesh 层，帮助组织应对微服务在安全、可靠性和可观测性方面的挑战。但如果我们的 mesh 层位于 Kubernetes 内部，同时又需要把某些服务暴露到集群之外呢？这时你就需要一个 Ingress controller，比如 Kong Ingress Controller。本文会介绍如何把 Kong Ingress Controller 作为 Ingress 层部署到 Istio mesh 之上。我们直接开始：

下图示意流量在两层代理之间的走向，以及两个注解分别作用在哪一跳：

{{< figure src="/images/posts/kubernetes/321-kong-ingress-controller-and-istio-service-mesh/01-traffic-path.svg"
    caption="外部请求经 NodePort 进入 Kong Gateway，再由同 Pod 的 Envoy sidecar 按 Host 头转发到 Bookinfo 各服务的 Cluster IP；注解决定 Kong 的上游取 Service 还是 Pod。" >}}

### 第 0 步：在 Kubernetes 上搭好 Istio

本文假定你已经在 Kubernetes 上装好了 Istio。如果需要先把这一步补上，请查看 [Istio 文档](https://istio.io/docs/setup/)，它会带你完成在 Kubernetes 上安装 Istio 的过程。

### 1. 安装 Bookinfo 应用

首先，我们需要给承载应用和 Kong proxy 的 namespace 打上标签。为 bookinfo 应用所在的 default namespace 打标签，执行：

```
$ kubectl label namespace default istio-injection=enabled
namespace/default labeled
```

接着创建一个新 namespace，用来承载 Kong 网关和 Ingress controller：

```
$ kubectl create namespace kong
namespace/kong created
```

由于 Kong 位于 default namespace 之外，务必同样给 Kong 的 namespace 打上 istio-injection 启用的标签：

```
$ kubectl label namespace kong istio-injection=enabled
namespace/kong labeled
```

两个 namespace 都打上 `istio-injection=enabled` 是必需的，否则默认配置不会向这些 namespace 的 Pod 注入 sidecar 容器。

现在用下面的命令部署 BookInfo 应用：

```
$ kubectl apply -f http://bit.ly/bookinfoapp
service/details created
serviceaccount/bookinfo-details created
deployment.apps/details-v1 created
service/ratings created
serviceaccount/bookinfo-ratings created
deployment.apps/ratings-v1 created
service/reviews created
serviceaccount/bookinfo-reviews created
deployment.apps/reviews-v1 created
deployment.apps/reviews-v2 created
deployment.apps/reviews-v3 created
service/productpage created
serviceaccount/bookinfo-productpage created
deployment.apps/productpage-v1 created
```

我们来复查一下 Service 和 Pod，确认一切配置正确：

```
$ kubectl get services
NAME          TYPE        CLUSTER-IP       EXTERNAL-IP   PORT(S)    AGE
details       ClusterIP   10.97.125.254    <none>        9080/TCP   29s
kubernetes    ClusterIP   10.96.0.1        <none>        443/TCP    29h
productpage   ClusterIP   10.97.62.68      <none>        9080/TCP   28s
ratings       ClusterIP   10.96.15.180     <none>        9080/TCP   28s
reviews       ClusterIP   10.104.207.136   <none>        9080/TCP   28s
```

你应该会看到四个新 Service：details、productpage、ratings 和 reviews。它们都没有外部 IP，所以我们会用 [Kong gateway](https://github.com/Kong/kong) 来暴露所需的服务。检查 Pod 则运行：

```
$ kubectl get pods
NAME                              READY   STATUS    RESTARTS   AGE
details-v1-c5b5f496d-9wm29        2/2     Running   0          101s
productpage-v1-7d6cfb7dfd-5mc96   2/2     Running   0          100s
ratings-v1-f745cf57b-hmkwf        2/2     Running   0          101s
reviews-v1-85c474d9b8-kqcpt       2/2     Running   0          101s
reviews-v2-ccffdd984-9jnsj        2/2     Running   0          101s
reviews-v3-98dc67b68-nzw97        2/2     Running   0          101s
```

这条命令输出的信息很有用，花点时间理解它。看 READY 列，每个 Pod 都运行着两个容器：业务服务，以及随之注入的 Envoy sidecar。另一点值得注意的是：有三个 reviews Pod，但只有一个 reviews Service。Envoy sidecar 会把流量负载均衡到承载不同版本的三个 reviews Pod 上，从而让我们可以对改动做 A/B 测试。在访问已部署应用之前还有一步：我们需要给 `productpage` service 增加一个额外的注解。执行：

```
$ kubectl annotate service productpage ingress.kubernetes.io/service-upstream=true
service/productpage annotated
```

API 网关（Kong）和 service mesh（Istio）都能处理负载均衡。如果缺少 `ingress.kubernetes.io/service-upstream: "true"` 注解，Kong 会尝试自行从 productpage service 中选择自己的 endpoint/target 来做负载均衡。这会导致 Envoy 把该 Pod 的 IP 当作上游本地地址，而不是 Service 的 Cluster IP。而我们需要的是 Service 的 Cluster IP，Envoy 才能正确做负载均衡。

加上注解之后，你现在应该可以访问 product page 了！

```
$ kubectl exec -it $(kubectl get pod -l app=ratings -o jsonpath='{.items[0].metadata.name}') -c ratings -- curl productpage:9080/productpage | grep -o "<title>.*</title>"
<title>Simple Bookstore App</title>
```

### 2. 不使用数据库的 Kong Kubernetes Ingress Controller

要把服务暴露给外部世界，我们会把 Kong 部署为南北向流量网关。[Kong 1.1](https://github.com/Kong/kong/releases/tag/1.1.2) 发布时带来了声明式配置与 DB-less 模式。声明式配置让你通过一个 YAML 或 JSON 文件描述期望的系统状态，而不必执行一串 API 调用。使用声明式配置有几个关键收益：降低复杂度、提高自动化程度、增强系统性能。而借助 Kong Ingress Controller，你应用到集群上的任何 Ingress 规则都会自动配置到 Kong proxy 上。我们先这样搭建 Kong Ingress Controller 和实际的 Kong proxy：

```
$ kubectl apply -f https://bit.ly/k4k8s
namespace/kong configured
customresourcedefinition.apiextensions.k8s.io/kongconsumers.configuration.konghq.com created
customresourcedefinition.apiextensions.k8s.io/kongcredentials.configuration.konghq.com created
customresourcedefinition.apiextensions.k8s.io/kongingresses.configuration.konghq.com created
customresourcedefinition.apiextensions.k8s.io/kongplugins.configuration.konghq.com created
serviceaccount/kong-serviceaccount created
clusterrole.rbac.authorization.k8s.io/kong-ingress-clusterrole created
clusterrolebinding.rbac.authorization.k8s.io/kong-ingress-clusterrole-nisa-binding created
configmap/kong-server-blocks created
service/kong-proxy created
service/kong-validation-webhook created
deployment.apps/ingress-kong created
```

检查 Kong Pod 是否已启动并运行：

```
$ kubectl get pods -n kong
NAME                               READY   STATUS    RESTARTS   AGE
pod/ingress-kong-8b44c9856-9s42v   3/3     Running   0          2m26s
```

这个 Pod 内会有三个容器。第一个容器是 Kong Gateway，也就是进入集群的 Ingress 入口。第二个容器是 Ingress controller，它使用 Ingress 资源并更新 proxy，使其遵循资源中定义的规则。最后，第三个容器是 Istio 注入的 Envoy proxy。Kong 会通过 Envoy sidecar proxy 把流量路由到对应服务。要通过新部署的 Kong Gateway 向集群发送请求，先设置一个环境变量，其值是基于 Kong 可访问 IP 地址构造的 URL。

```
$ export PROXY_URL="$(minikube service -n kong kong-proxy --url | head -1)"
$ echo $PROXY_URL
http://192.168.99.100:32728
```

接下来，我们需要改一些配置，好让 sidecar 的 Envoy 进程能根据请求的 host/authority 头正确路由。执行下面的命令，让路由不保留 host：

```
$ echo "
apiVersion: configuration.konghq.com/v1
kind: KongIngress
metadata:
    name: do-not-preserve-host
route:
  preserve_host: false
upstream:
  host_header: productpage.default.svc
" | kubectl apply -f -
kongingress.configuration.konghq.com/do-not-preserve-host created
```

然后给现有的 productpage service 打上注解，把 service-upstream 设为 true：

```
$ kubectl annotate svc productpage Ingress.kubernetes.io/service-upstream="true"
service/productpage annotated
```

至此一切就绪，我们可以看看如何用 Ingress 资源把外部流量路由到 Istio mesh 内的服务。我们将创建一条 Ingress 规则，把所有路径为 `/` 的流量路由到 productpage service：

```
$ echo "
apiVersion: extensions/v1beta1
kind: Ingress
metadata:
  name: productpage
  annotations:
    configuration.konghq.com: do-not-preserve-host
spec:
  rules:
  - http:
      paths:
      - path: /
        backend:
          serviceName: productpage
          servicePort: 9080
" | kubectl apply -f -
ingress.extensions/productpage created
```

就这样，Kong Ingress Controller 能理解你在 Ingress 资源中定义的规则，并把流量路由到 productpage service！要查看 product page 服务的 GUI，在浏览器中打开 `$PROXY_URL/productpage`。或者用命令行测试：

```
$ curl $PROXY_URL/productpage
```

我的这次演练就到这里。如果你喜欢本文用到的这些技术，请查看它们的仓库——它们都是开源的，也很欢迎更多贡献者！为方便起见，链接如下：

- Kong：[[GitHub](https://github.com/Kong/kubernetes-ingress-controller)] [[Twitter](https://twitter.com/thekonginc)]
- Kubernetes：[[GitHub](https://github.com/kubernetes/kubernetes)] [[Twitter](https://twitter.com/kubernetesio)]
- Istio：[[GitHub](https://github.com/istio/istio)] [[Twitter](https://twitter.com/IstioMesh)]
- Envoy：[[GitHub](https://github.com/envoyproxy/envoy)] [[Twitter](https://twitter.com/EnvoyProxy)]

感谢跟读！

> 💡 **译注**：`service-upstream` 这个注解之所以关键，是因为 Kong 和 Envoy 都会做负载均衡，而「上游地址」只能由一方决定。默认情况下 Kong 解析 Service 得到的是 Endpoints（一堆 Pod IP），于是它把流量直接打到某个 Pod；此时该 Pod 的 Envoy sidecar 看到的入站目标是自己，mesh 的负载均衡、mTLS 和流量策略就被绕过了。改成 `service-upstream: "true"` 后 Kong 走 Cluster IP，请求先落到 kube-proxy/Envoy 这一层，Istio 才重新掌握分发权——这是所有「Ingress + mesh 双层代理」场景的通病，Kong、Nginx、Traefik 都各有对应开关。

---

## 总结

- **Ingress 只是规则，controller 才是执行者。** 没有 controller 时 Ingress 资源毫无作用，这是理解整个方案的前提。
- **双层代理必须指定谁定上游。** `ingress.kubernetes.io/service-upstream: "true"` 让 Kong 用 Cluster IP 而非 Pod IP，把负载均衡交还给 Istio。
- **Host 头也要让路。** `KongIngress` 里 `preserve_host: false` + `upstream.host_header: productpage.default.svc`，Envoy 才能按期望的虚拟主机匹配路由。
- **0.7 的三个新特性各有明确动机。** Admission Controller 拦无效 CRD、内存模式把故障限制在单 Pod、原生 gRPC 路由省掉额外转换层。
- **`3/3` 和 `2/2` 都是信息。** Kong Pod 的 3 个容器是「网关 + controller + Envoy」，Bookinfo Pod 的 2/2 是「业务 + Envoy」；读懂 READY 列就知道 sidecar 注入是否生效。
- **这套组合的适用边界：** 集群内已有 mesh、又需要统一南北向入口时值得这么叠；如果只有 Ingress 需求、没有东西向治理诉求，多一层 Envoy 只是多一跳和一份运维负担。
