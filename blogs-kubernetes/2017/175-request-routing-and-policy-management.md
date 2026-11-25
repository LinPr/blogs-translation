# 用 Istio service mesh 做请求路由与策略管理

> 原文标题：Request Routing and Policy Management with the Istio Service Mesh
> 原文链接：https://kubernetes.io/blog/2017/10/request-routing-and-policy-management/
> 发布日期：2017-10-10
> 原文作者：Frank Budinsky（IBM）、Andra Cismaru（Google）、Israel Shalom（Google）

---

## 核心要点

- Istio 把「流量走向」与「基础设施伸缩」解耦：`RouteRule` 用 `version` 标签加 `weight` 决定请求打给哪批 Pod，与副本数、自动伸缩状态无关。
- 正确顺序是先钉一条「100% 发给 v1」的默认规则，再部署 v2，这样新版本在规则放开前对外完全不可见，避免不稳定版本被意外暴露。
- 同一份 reviews 流量既能按权重切分（10/90 做金丝雀），也能按请求头精确匹配（只有带 `user=jason` cookie 的测试用户看到 v2），后者靠更高的 `precedence` 覆盖默认规则。
- 策略执行是三段式配置：`memquota` handler 提供配额计数，`quota` 实例把请求属性映射成配额维度，`rule` 把两者接起来；文中默认 5000 次/秒，对 `destination=ratings` 覆写为 1 次/秒。
- 全程不需要重启任何服务——路由规则和限流规则都是运行时创建、替换、删除的配置对象（`istioctl create/replace/delete`）。

## 导读

这是 Istio 三篇系列文章的第二篇，接续上一篇的 Bookinfo 示例应用：四个微服务、一个启用了 Istio 的集群。上一篇解决了「怎么接入」，这一篇解决「接进来之后能干什么」——在不改应用代码、不重启服务的前提下，把 HTTP 请求精确地导到某个版本，以及给某个下游服务加配额。文章的价值在于它把「金丝雀发布」这件事从「靠 Pod 数量碰运气」变成了「一条规则对象」：权重、请求头匹配、优先级都写在 YAML 里，`istioctl` 一敲即生效。读完你能照着复现三次流量切换：默认钉 v1、按 cookie 定向 v2、全量切 v2；以及一次 1 req/sec 的限流演练。

---

*编者按：本文是关于 Istio 的三篇系列文章中的第二篇。*

在[上一篇文章](https://kubernetes.io/blog/2017/05/managing-microservices-with-istio-service-mesh)里，我们看了一个由四个独立微服务组成的[简单应用（Bookinfo）](https://istio.io/docs/guides/bookinfo.html)。那篇文章展示了如何在不改动任何应用代码的前提下，用 Kubernetes 加一个启用了 Istio 的集群来部署应用，也概述了如何查看 Istio 为运行中的服务提供的 L7 指标。

本文顺着这条线，用 Bookinfo 更深入地看 Istio。具体来说，我们会介绍 Istio 的另外两项能力：请求路由与策略管理。

## 运行 Bookinfo 应用

和之前一样，我们运行 Bookinfo 应用的 v1 版本。在集群里[安装 Istio](https://istio.io/docs/setup/kubernetes/quick-start.html) 之后，用下面的命令启动 [bookinfo-v1.yaml](https://raw.githubusercontent.com/istio/istio/master/samples/kubernetes-blog/bookinfo-v1.yaml) 中定义的应用：

```bash
kubectl apply -f <(istioctl kube-inject -f bookinfo-v1.yaml)
```

我们为这个应用创建了一个 Ingress 资源：

```bash
cat <<EOF | kubectl create -f -
apiVersion: extensions/v1beta1
kind: Ingress
metadata:
  name: bookinfo
  annotations:
    kubernetes.io/ingress.class: "istio"
spec:
  rules:
  - http:
      paths:
      - path: /productpage
        backend:
          serviceName: productpage
          servicePort: 9080
      - path: /login
        backend:
          serviceName: productpage
          servicePort: 9080
      - path: /logout
        backend:
          serviceName: productpage
          servicePort: 9080
EOF
```

接着取出 Istio Ingress controller 的 NodePort 地址：

```bash
export BOOKINFO_URL=$(kubectl get po -n istio-system -l istio=ingress -o jsonpath={.items[0].status.hostIP}):$(kubectl get svc -n istio-system istio-ingress -o jsonpath={.spec.ports[0].nodePort})
```

最后把浏览器指向 `http://$BOOKINFO_URL/productpage`，就能看到运行中的 v1 应用。

## HTTP 请求路由

Kubernetes、Mesos 这类已有的容器编排平台以及其他微服务框架，允许运维通过增删特定标签之类的方式，控制某一组 Pod/VM 何时接收流量。与这些既有做法不同，Istio 把**流量走向**和**基础设施伸缩**解耦了。正因为这样，Istio 才能在应用代码之外提供一整套流量管理能力，包括用于 A/B 测试、金丝雀发布、渐进式发布的动态 HTTP [请求路由](https://istio.io/docs/concepts/traffic-management/#routing-rules)，用超时、重试、熔断实现的[故障恢复](https://istio.io/docs/concepts/traffic-management/#network-resilience-and-testing)，以及用来验证跨服务故障恢复策略兼容性的[故障注入](https://istio.io/docs/concepts/traffic-management/fault-injection.html)。

作为演示，我们部署 **reviews** 服务的 v2 版本，并用 Istio 让它只对某个特定的测试用户可见。下面[这个 YAML 文件](https://raw.githubusercontent.com/istio/istio/master/samples/kubernetes-blog/bookinfo-reviews-v2.yaml)可以创建名为 reviews-v2 的 Kubernetes Deployment：

```yaml
apiVersion: extensions/v1beta1
kind: Deployment
metadata:
  name: reviews-v2
spec:
  replicas: 1
  template:
    metadata:
      labels:
        app: reviews
        version: v2
    spec:
      containers:
      - name: reviews
        image: istio/examples-bookinfo-reviews-v2:0.2.3
        imagePullPolicy: IfNotPresent
        ports:
        - containerPort: 9080
```

从 Kubernetes 的视角看，v2 的 Deployment 无非是新增了一些 Pod，reviews service 的 selector 会把它们纳入轮询负载均衡。这也是 Istio 的默认行为。

在启动 reviews:v2 之前，我们先把 Bookinfo 四个服务里的最后一个 ratings 起起来——v2 版本需要它来给每条评论配上星级评分：

```bash
kubectl apply -f <(istioctl kube-inject -f bookinfo-ratings.yaml)
```

如果现在就启动 **reviews:v2**，我们会看到浏览器响应在 v1（评论没有对应评分）和 v2（评论带黑色星级）之间交替。但这不会发生，因为我们会用 Istio 的流量管理能力来控制流量。

用 Istio，新版本不需要靠「有多少 Pod 在跑」来变得可见。版本可见性由精确指定条件的规则控制。为了演示，我们先让 Istio 把 reviews 的 100% 流量只发给 v1 的 Pod。

立刻在 mesh 里为[每个服务](https://github.com/istio/istio/blob/master/samples/bookinfo/kube/route-rule-all-v1.yaml)设一条默认规则，是 Istio 的最佳实践。这样做能避免更新、可能还不稳定的版本被意外暴露出去。不过在这篇演示里，我们只对 reviews 服务这么做：

```bash
cat <<EOF | istioctl create -f -
apiVersion: config.istio.io/v1alpha2
kind: RouteRule
metadata:
  name: reviews-default
spec:
  destination:
    name: reviews
  route:
  - labels:
      version: v1
    weight: 100
EOF
```

这条命令让 service mesh 把 reviews 服务的 100% 流量发给带 `version: v1` 标签的 Pod。规则就位之后，我们就可以安全地部署 v2 而不暴露它：

```bash
kubectl apply -f <(istioctl kube-inject -f bookinfo-reviews-v2.yaml)
```

刷新 Bookinfo 页面，确认没有任何变化。

下图是这次演示里请求的完整路径，以及 `RouteRule` 在链路中起作用的位置：

{{< figure src="/images/posts/kubernetes/175-request-routing-and-policy-management/01-request-path.svg"
    caption="Bookinfo 的请求链路：外部请求经 Istio Ingress 的 Envoy 进入 productpage，productpage 调用 reviews 时由 sidecar 依据 RouteRule 决定转发给 v1 还是 v2 的 Pod。" >}}

到这一步，暴露 **reviews:v2** 的方式有很多种可选。比如只想做个简单的金丝雀测试，可以用下面这条规则把 10% 的流量发给 v2：

```yaml
apiVersion: config.istio.io/v1alpha2
kind: RouteRule
metadata:
  name: reviews-default
spec:
  destination:
    name: reviews
  route:
  - labels:
      version: v2
    weight: 10
  - labels:
      version: v1
    weight: 90
```

对服务版本做早期测试，更好的做法是把访问权限限得更具体。为了演示，我们设一条只让 reviews:v2 对特定测试用户可见的规则。做法是再加一条优先级更高的规则，只有在请求满足特定条件时才生效：

```bash
cat <<EOF | istioctl create -f -
apiVersion: config.istio.io/v1alpha2
kind: RouteRule
metadata:
  name: reviews-test-v2
spec:
  destination:
    name: reviews
  precedence: 2
  match:
    request:
      headers:
        cookie:
          regex: "^(.*?;)?(user=jason)(;.*)?$"
  route:
  - labels:
      version: v2
    weight: 100
EOF
```

这里我们指定的条件是：请求头里要带一个值为“tester”的 user cookie。如果这条规则没有匹配上，就回退到 v1 的默认路由规则。

> 💡 **译注**：这段规则在本篇原文里有一处前后不一致——`regex` 匹配的是 `user=jason`，而正文（以及下面登录步骤）说的是用户名“tester”。照 YAML 原样复现的话，只有把 cookie 设成 `user=jason` 的请求才会命中。所以照抄示例时以正则为准：把正文里的用户名当笔误处理，实际登录用 `jason`；或者统一改成 `user=tester` 再测一遍。另外 `precedence: 2` 的意义是「数字大的先评估」——`match` 命中的规则优先于无条件的默认规则，这正是「特殊规则覆盖默认规则」得以成立的原因。

如果我们用用户名“tester”（不需要密码）登录 Bookinfo 界面，现在就会看到应用的 v2 版本（每条评论都带上 1–5 颗黑色星级）。其他用户完全不受这次变更影响。

v2 版本充分测试之后，我们可以用前面那条规则继续做金丝雀测试，也可以干脆把 v1 的流量全部迁到 v2——如果想渐进迁移，就用一串权重小于 100 的规则（例如 10、20、30……100）。这种流量控制与各版本上的 Pod 数量无关。举例来说，如果我们启用了自动伸缩、流量又很大，很可能会看到 v2 的 Pod 在扩容、v1 的 Pod 在缩容，两件事同时独立发生。关于版本路由与自动伸缩的更多内容，见[《Canary Deployments using Istio》](https://istio.io/blog/canary-deployments-using-istio.html)。

{{< figure src="/images/posts/kubernetes/175-request-routing-and-policy-management/02-traffic-vs-scaling.svg"
    caption="两种做法的区别：Kubernetes 原生路由只能按 selector 命中的 Pod 做轮询，流量比例被副本数绑定；Istio 的 RouteRule 在代理层按权重分流，与副本数解耦。" >}}

在我们的场景里，用一条命令把所有流量切到 v2：

```bash
cat <<EOF | istioctl replace -f -
apiVersion: config.istio.io/v1alpha2
kind: RouteRule
metadata:
  name: reviews-default
spec:
  destination:
    name: reviews
  route:
  - labels:
      version: v2
    weight: 100
EOF
```

我们还应该把为测试用户建的那条特殊规则删掉，免得它覆盖之后任何一次发布：

```bash
istioctl delete routerule reviews-test-v2
```

在 Bookinfo 界面里，我们会看到 reviews 的 v2 版本现在对所有用户可见了。

## 策略执行

Istio 提供策略执行能力，例如配额、前置条件检查与访问控制。我们用一个例子——限流——来演示 Istio 那套开放、可扩展的策略框架。

假设 Bookinfo 的 ratings 服务是一个外部付费服务——比如 [Rotten Tomatoes®](https://www.rottentomatoes.com/)——免费额度是每秒 1 个请求（req/sec）。为确保应用不超过这个限制，我们会指定一条 Istio 策略，在到达限额后切断请求。这里用的是 Istio 的内置策略之一。

要设置 1 req/sec 的配额，我们先配置一个带速率限制的 **memquota** handler：

```bash
cat <<EOF | istioctl create -f -
apiVersion: "config.istio.io/v1alpha2"
kind: memquota
metadata:
  name: handler
  namespace: default
spec:
  quotas:
  - name: requestcount.quota.default
    maxAmount: 5000
    validDuration: 1s
    overrides:
    - dimensions:
        destination: ratings
      maxAmount: 1
      validDuration: 1s
EOF
```

然后我们创建一个 **quota** 实例，把进来的属性映射成配额维度；再创建一条 **rule**，让它与 **memquota** handler 一起使用：

```bash
cat <<EOF | istioctl create -f -
apiVersion: "config.istio.io/v1alpha2"
kind: quota
metadata:
  name: requestcount
  namespace: default
spec:
  dimensions:
    source: source.labels["app"] | source.service | "unknown"
    sourceVersion: source.labels["version"] | "unknown"
    destination: destination.labels["app"] | destination.service | "unknown"
    destinationVersion: destination.labels["version"] | "unknown"
---
apiVersion: "config.istio.io/v1alpha2"
kind: rule
metadata:
  name: quota
  namespace: default
spec:
  actions:
  - handler: handler.memquota
    instances:
    - requestcount.quota
EOF
```

要看到限流生效，我们给应用打一些负载：

```bash
wrk -t1 -c1 -d20s http://$BOOKINFO_URL/productpage
```

在浏览器里会注意到，压测跑起来之后（也就是请求超过 1 req/sec 时），浏览器的流量被切断了。页面上原本每条评论旁边的黑色星级不见了，取而代之的是一条提示：评分当前不可用。

停掉压测，限额就不再被超过：刷新页面，黑色星级又回来了。

> 💡 **译注**：这段配置值得拆开看，因为它是 Istio 策略框架的典型三段式——handler 决定「怎么计数」，instance（`quota`）决定「按什么维度计数」，rule 决定「什么时候调用」。`maxAmount: 5000 / validDuration: 1s` 只是一个宽到不该触发的兜底值，真正生效的是 `overrides` 里对 `destination: ratings` 的 1 req/sec。另外 `memquota` 顾名思义把配额状态放在**内存**里，是单实例的固定窗口计数：它适合演示和单副本场景，多副本 Mixer 之间不共享计数，所以生产上限流要考虑这一层语义，而不是指望它天然全局一致。

## 小结

我们演示了如何在不重启任何服务的前提下，把 HTTP 请求路由、策略注入这类高级能力引入一个用 Istio 配置的 service mesh。这让你在开发和部署时不必操心 service mesh 持续的运维管理：面向整个服务的策略，随时可以后补。

在系列的下一篇、也是最后一篇里，我们会聚焦 Istio 的安全与认证能力。我们会讨论如何在 mesh 内保护所有服务间的通信——即使面对有网络访问权的内部人——同时既不改应用代码，也不改部署。

---

## 总结

1. **入口先补齐，否则前面的都白费**。Ingress 上那个 `kubernetes.io/ingress.class: "istio"` 注解决定了外部流量是否进网格；绕开它直达 NodePort 的请求享受不到任何版本路由。
2. **顺序比配置更重要**。先写「100% → v1」的默认规则再部署 v2，是个刻意的操作顺序；反过来做，v2 会有一小段时间被轮询选中，所谓「可控发布」就没了。
3. **权重与匹配是两套机制，不是一个**。`weight` 解决「按比例分」，`match` + `precedence` 解决「按条件分」；金丝雀用前者，定向内测用后者，两者可以叠在同一份默认规则之上。
4. **限流是「外挂」的，不是应用内嵌的**。`memquota` + `quota` + `rule` 三段式让限流变成可替换的配置：想换成 Redis 版本的后端，改的是 handler，不用碰 ratings 一行代码。
5. **一句话**：Istio 在这个阶段提供的核心价值，是把发布策略从「改标签、数 Pod」变成「改一条运行时规则」，代价是每次请求多一跳 sidecar 代理。
