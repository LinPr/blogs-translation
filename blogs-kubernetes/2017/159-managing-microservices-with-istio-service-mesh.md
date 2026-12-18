# 用 Istio service mesh 管理微服务

> 原文标题：Managing microservices with the Istio service mesh
> 原文链接：https://kubernetes.io/blog/2017/05/managing-microservices-with-istio-service-mesh/
> 发布日期：2017-05-31
> 原文作者：Istio team（Frank Budinsky、Andra Cismaru、Israel Shalom）

---

## 核心要点

- Kubernetes 的 Service 只提供名称抽象和粗糙的 L4 负载均衡，L7 指标、流量切分、限流、熔断这些能力它并不覆盖，这正是 service mesh 要补的位。
- Istio 2017 年 5 月在 GlueCon 上发布，运行时代理用 Envoy，外加一层可扩展的中介层（Mixer）做全局策略与遥测采集。
- 接入方式只有一条命令：`istioctl kube-inject` 在创建 Deployment 前把 Envoy sidecar 注入 Pod，应用代码一行不改、无需重新编译。
- 开箱即得两类可观测性：Envoy 里的 Istio filter 产生指标送 Prometheus（Grafana 的 Istio dashboard 展示），调用链 span 送 Zipkin。
- 外部流量也要走 mesh：通过带 `kubernetes.io/ingress.class: "istio"` 注解的 Ingress 接入 Istio Ingress controller，外部请求才能享受版本路由、熔断、策略等能力。
- service mesh 的价值不止于"方便"——它看见所有流量（包括无埋点的遗留黑盒服务），因此能给出全网格口径一致的指标。

## 导读

微服务拆得越细，单体的"一次性问题"就变成每个服务的"重复问题"：安全、负载均衡、监控、限流都得各做一遍。这篇是 Istio 团队在 2017 年 5 月发布的入门演示，用一个四服务的 BookInfo 应用，对比"裸 Kubernetes 部署"和"注入 sidecar 后部署"的差别。读者可以看到接入 Istio 的全部代价就是一条 `istioctl kube-inject`，换来的是 Prometheus 指标、Grafana 看板与 Zipkin 调用链。文中保留了完整的 Service/Deployment YAML 与 Ingress 定义，可以直接照着复现。

---

作为现代软件架构的核心，服务承担着系统的主要职责。相比部署一批庞大的单体，部署一系列模块化的小（微）服务能让开发者在一个系统内用不同的语言、技术和发布节奏协作，从而获得更高的生产力与迭代速度，对较大的团队尤其如此。

然而随着微服务的普及，大型系统中服务数量激增也带来了新问题。原本对单体只需要解决一次的事情——安全、负载均衡、监控、限流——现在每一项都要为每个服务分别处理。

## Kubernetes 与 Service

Kubernetes 通过 [Service](https://kubernetes.io/docs/concepts/services-networking/service/) 这一构造支持微服务架构。它让开发者把一组 [Pod](https://kubernetes.io/docs/concepts/workloads/pods/pod/) 的功能抽象出来，通过定义良好的 API 暴露给其他开发者；它可以为这层抽象加一个名字，并做基本的 L4 负载均衡。但它无法处理更高层的问题，比如 L7 指标、流量切分、限流、熔断等。

上周在 GlueCon 2017 上发布的 [Istio](https://istio.io/)，通过 service mesh 框架从根本上解决这些问题。使用 Istio，开发者只需实现微服务的核心逻辑，其余的交由框架处理——流量管理、服务发现、服务身份与安全、策略执行。更好的是，这套能力同样适用于已有的微服务，不需要重写或重新编译其中任何一部分。Istio 使用 [Envoy](https://lyft.github.io/envoy/) 作为运行时代理组件，并提供一层[可扩展的中介层](https://istio.io/docs/concepts/policy-and-control/mixer.html)，用于全局的横切策略执行与遥测采集。

当前版本的 Istio 面向 Kubernetes 用户，打包方式让你只需几行命令即可安装，并开箱获得 Kubernetes 中微服务的可观测性、弹性、安全与管控能力。

在这一系列博客文章中，我们会看一个由 4 个独立微服务组成的简单应用。先从用原生 Kubernetes 部署这个应用讲起，然后在不改动任何应用代码的前提下，把完全相同的服务部署到启用了 Istio 的集群里，并观察指标。

后续文章会聚焦更高级的能力，例如 HTTP 请求路由、策略、身份与安全管理。

## 示例应用：BookInfo

我们使用一个名为 BookInfo 的简单应用，它展示书店中书籍的信息、评论和评分。该应用由四个用不同语言编写的微服务组成。

由于这些微服务的容器镜像都可以在 Docker Hub 上找到，要在 Kubernetes 中部署这个应用，我们只需要 yaml 配置。

值得一提的是，这些服务对 Kubernetes 和 Istio 都没有依赖，但仍是很有价值的案例。特别是 reviews 服务存在多个服务、语言和版本，使它成为一个有意思的 service mesh 示例。关于这个示例的更多信息见[这里](https://istio.io/docs/samples/bookinfo.html)。

## 在 Kubernetes 中运行 Bookinfo 应用

本文聚焦应用的 v1 版本。

用 Kubernetes 部署它很直接，与部署任何其他服务没有区别。**productpage** 微服务的 Service 和 Deployment 资源如下：

```yaml
apiVersion: v1
kind: Service
metadata:
  name: productpage
  labels:
    app: productpage
spec:
  type: NodePort
  ports:
  - port: 9080
    name: http
  selector:
    app: productpage
---
apiVersion: extensions/v1beta1
kind: Deployment
metadata:
  name: productpage-v1
spec:
  replicas: 1
  template:
    metadata:
      labels:
        app: productpage
        track: stable
    spec:
      containers:
      - name: productpage
        image: istio/examples-bookinfo-productpage-v1
        imagePullPolicy: IfNotPresent
        ports:
        - containerPort: 9080
```

要运行这个应用，还需要部署另外两个服务：**details** 和 **reviews-v1**。此时不需要部署 **ratings** 服务，因为 v1 版本的 reviews 服务并不使用它。其余服务遵循与 **productpage** 基本相同的模式。所有服务的 yaml 文件可以在[这里](https://raw.githubusercontent.com/istio/istio/master/samples/bookinfo/platform/kube/bookinfo.yaml)找到。

把服务作为普通 Kubernetes 应用运行：

```bash
kubectl apply -f bookinfo-v1.yaml
```

要从集群外部访问应用，我们需要 **productpage** 服务的 NodePort 地址：

```bash
export BOOKINFO_URL=$(kubectl get po -l app=productpage -o jsonpath={.items[0].status.hostIP}):$(kubectl get svc productpage -o jsonpath={.spec.ports[0].nodePort})
```

现在把浏览器指向 `http://$BOOKINFO_URL/productpage` 即可看到页面。

## 用 Istio 运行 Bookinfo 应用

看过应用之后，我们稍微调整部署方式，让它与 Istio 配合。首先需要在集群里[安装 Istio](https://istio.io/docs/tasks/installing-istio.html)。为了看到全部指标和追踪特性，我们还安装了可选的 Prometheus、Grafana 和 Zipkin 插件。接下来删掉之前的应用，用完全相同的 yaml 文件重新启动 Bookinfo 应用，只是这次走 Istio：

```bash
kubectl delete -f bookinfo-v1.yaml
kubectl apply -f <(istioctl kube-inject -f bookinfo-v1.yaml)
```

注意这次我们先用 `istioctl kube-inject` 命令修改 `bookinfo-v1.yaml`，再创建 Deployment。它会把 Envoy sidecar 注入 Kubernetes Pod，具体行为见[文档](https://istio.io/docs/reference/commands/istioctl.html#istioctl-kube-inject)。于是所有微服务都带上了一个负责管理该服务进出流量的 Envoy sidecar。

在 Istio service mesh 中，我们不希望像原生 Kubernetes 那样直接访问 **productpage**。相反，我们希望请求路径上有一个 Envoy sidecar，这样才能用 Istio 的管理能力（版本路由、断路器、策略等）来控制对 **productpage** 的外部调用，就像控制内部请求一样。Istio 的 Ingress controller 正是为此而生。

要使用 Istio Ingress controller，我们需要为应用创建一个 Kubernetes [Ingress 资源](https://raw.githubusercontent.com/istio/istio/master/samples/bookinfo/platform/kube/bookinfo-ingress.yaml)，并带上 `kubernetes.io/ingress.class: "istio"` 注解，像这样：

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

由此得到的、带 Istio 与 bookinfo v1 版本的部署结构如下：

![Istio 中的 BookInfo 请求路径：外部请求先到 Istio Ingress 的 Envoy，再进入各 pod 的 sidecar，由 sidecar 上报统一指标与调用链。](/images/posts/kubernetes/159-managing-microservices-with-istio-service-mesh/01-request-path.svg)

这次我们通过 Istio Ingress controller 的 NodePort 地址访问应用：

```bash
export BOOKINFO_URL=$(kubectl get po -l istio=ingress -o jsonpath={.items[0].status.hostIP}):$(kubectl get svc istio-ingress -o jsonpath={.spec.ports[0].nodePort})
```

现在可以打开 `http://$BOOKINFO_URL/productpage` 再次看到运行中的应用——对用户而言，它与之前没有 Istio 的部署应该毫无差别。

不过，既然应用已经跑在 Istio service mesh 里，我们可以立刻看到一些好处。

## 指标采集

Istio 带给我们的第一项开箱能力是 Prometheus 中的指标采集。这些指标由 Envoy 中的 Istio filter 生成，按默认规则（可自定义）采集后发送给 Prometheus，并在 Grafana 的 Istio dashboard 中可视化。注意，虽然 Prometheus 是开箱默认的指标后端，Istio 允许你接入其他后端，这会在后续博客中演示。

为演示效果，我们先运行下面的命令给应用制造一些负载：

```bash
wrk -t1 -c1 -d20s http://$BOOKINFO_URL/productpage
```

取得 Grafana 的 NodePort URL：

```bash
export GRAFANA_URL=$(kubectl get po -l app=grafana -o jsonpath={.items[0].status.hostIP}):$(kubectl get svc grafana -o jsonpath={.spec.ports[0].nodePort})
```

现在在浏览器中打开 `http://$GRAFANA_URL/dashboard/db/istio-dashboard`，即可查看 Bookinfo 各服务的多项性能指标。

## 分布式追踪

Istio 提供的第二项能力是用 Zipkin 做调用追踪。取得它的 NodePort URL：

```bash
export ZIPKIN_URL=$(kubectl get po -l app=zipkin -o jsonpath={.items[0].status.hostIP}):$(kubectl get svc zipkin -o jsonpath={.spec.ports[0].nodePort})
```

现在把浏览器指向 `http://$ZIPKIN_URL/`，就能看到穿过 Bookinfo 各服务的请求 trace span。

尽管 Envoy 代理会开箱地把 trace span 发给 Zipkin，但要发挥它的全部潜力，应用需要感知 Zipkin 并转发一些 header，才能把各个 span 串成一条链。细节见 [zipkin-tracing](https://istio.io/docs/tasks/zipkin-tracing.html)。

## 整个集群的统一视角

Istio 提供的指标远不只是"方便"。它通过在全网格范围内生成口径一致的指标，给出一致的服务视图。我们不必再费心去协调各种 runtime agent 吐出的不同类型指标，也不必为了采集老式未插桩应用的指标而临时加装 agent。我们也不再依赖开发流程去正确地给应用插桩以产生指标。service mesh 看得见所有流量，包括流进流出遗留"黑盒"服务的流量，并为所有这些流量生成指标。

> 💡 **译注**：这里说的"看得见"之所以成立，是因为 sidecar 位于 Pod 网络栈的必经路径上——应用无论用什么语言、有没有埋点，它的入站和出站流量都要经过同 pod 里的 Envoy。这正是 service mesh 与"SDK 埋点"路线的根本分野：埋点方案的可观测性上限由"应用是否配合"决定，sidecar 方案的上限由"流量是否经过"决定。代价是多一跳网络与一份额外的资源开销。

## 小结

上面的演示展示了如何用几步操作启动由 Istio 支撑的服务，并观察它们的 L7 指标。接下来几周，我们会继续演示更多 Istio 能力，例如策略管理与 HTTP 请求路由。

Google、IBM 和 Lyft 基于各自在内部和面向企业客户构建、运营大型复杂微服务部署中的共同经验，合力打造了 Istio。Istio 是全行业共同努力的成果，看到业界伙伴表现出的热情以及他们带来的洞见，我们非常振奋。随着我们迈出下一步、把 Istio 正式发布出去，我们迫不及待想看到更广泛的贡献者社区会带来什么。

如果你正在使用或考虑在 Kubernetes 上采用微服务架构，我们鼓励你试一下 Istio，到 [istio.io](http://istio.io/) 了解更多，告诉我们你的想法，或者更好的是[**加入**](https://istio.io/community/)开发者社区，一起塑造它的未来！

*——代表 Istio 团队。Frank Budinsky（IBM 软件工程师）、Andra Cismaru（Google 软件工程师）、Israel Shalom（Google 产品经理）。*

---

## 总结

- **Service 只到 L4。** Kubernetes 的 Service 提供的是稳定的虚拟 IP 与四层负载均衡；对 L7 的可见性与控制（按路径路由、按比例切流、熔断、限流）必须由 mesh 或应用自身补上。
- **接入成本被压到一条命令。** `istioctl kube-inject` 在 apply 之前改写 YAML，把 Envoy 作为 sidecar 注入；应用镜像、代码、编译产物全都不变，这也是它能把存量服务一并纳入的原因。
- **可观测性是副产品，而非前提。** 指标由 Envoy 的 Istio filter 产生，不需要业务代码埋点；但分布式追踪要真正串起来，应用仍需感知 Zipkin 并转发相关 header——侧车能产生 span，串联语义仍要应用配合。
- **入口也必须进网格。** 只给内部服务注入 sidecar 是不够的，外部流量若绕开 mesh 直达 NodePort，就享受不到版本路由与策略；用 `ingress.class: "istio"` 把入口交给 Istio Ingress controller 才能补上这一环。
- **一致口径是它真正的卖点。** 相比各语言 agent 拼出来的指标，同一套 sidecar 产生的指标在命名、维度、语义上天然统一，跨服务、跨语言乃至跨遗留黑盒的横向比较才成立。
