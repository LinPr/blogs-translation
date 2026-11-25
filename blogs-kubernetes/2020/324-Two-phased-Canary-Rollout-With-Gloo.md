# 用开源 Gloo 实现两阶段金丝雀发布

> 原文标题：Two-phased Canary Rollout with Open Source Gloo
> 原文链接：https://kubernetes.io/blog/2020/04/Two-phased-Canary-Rollout-With-Gloo/
> 发布日期：2020-04-22
> 原文作者：Rick Ducott

---

## 核心要点

- 两阶段金丝雀把发布拆成「先验证、后放量」：Phase 1 用小流量（示例中靠 `stage: canary` 请求头）做冒烟与正确性测试，Phase 2 用权重逐步放量，边放边看指标。
- 关键设计是**只用一个 Service 和一个 Upstream**，v1/v2 的流量分配完全交给 Gloo 的 subset routing 与 weighted destinations，不再靠增删 Service 来切流。
- 两个 Deployment 共享 `app: echo` 标签、用 `version: v1` / `version: v2` 区分；`Upstream` 的 `subsetSpec` 以 `version` 为键，路由里用 `subset.values.version` 选择目标。
- Phase 1 的落地顺序很重要：先把 VirtualService 收窄到 v1 subset，再部署 v2——这样 v2 上线时天然不分流，验证完再加 header 路由。
- Phase 2 用 `routeAction.multi.destinations` 配合 `weight`，把权重从 100:0 经 50:50 走到 0:100，最后删掉 `echo-v1` Deployment 完成下线。
- 回滚代价极低：整个过程改的都是 VirtualService 的配置，出问题只需把权重调回去，不需要动工作负载。

## 导读

平台团队经常要回答的问题不是「怎么部署」，而是「怎么安全地换版本，并且能随时退回去」。这篇文章用一个可跑通的示例把这件事拆成两段：第一段用小比例流量验证新版本「对不对」，第二段用比例放量验证新版本「扛不扛得住」。有意思的地方在于流量切分的位置——作者没有用两个 Service、也没有在 Deployment 层面折腾，而是把所有切流动作收敛到网关配置里，工作负载保持稳定。文章从零开始：装 Gloo、部署 v1、暴露路由，再做 Phase 1（subset + header）、Phase 2（权重），最后下线 v1，中间穿插了每一步的 `curl` 验证输出。

---

每一天，我和同事都在和平台负责人、架构师、工程师交流，他们用 [Gloo](https://github.com/solo-io/gloo) 作为 API 网关把应用暴露给终端用户。这些应用可能横跨遗留单体、微服务、托管云服务和 Kubernetes 集群。幸运的是，Gloo 让设置路由来管理、保护、观测应用流量变得很容易，同时支持灵活的部署架构，满足用户各种生产需求。

在最初的搭建之外，平台负责人经常请我们帮忙设计组织内部的运维工作流：怎么上线一个新应用？怎么升级一个应用？怎么在平台、运维、开发团队之间划分职责？

本文中，我们将用 Gloo 设计一套用于应用升级的两阶段金丝雀发布工作流：

- 第一阶段，我们通过把一小部分流量切到新版本做金丝雀测试。这让你可以安全地执行冒烟测试与正确性测试。
- 第二阶段，我们逐步把流量切到新版本，从而能在承载真实流量的情况下监控新版本，最终下线旧版本。

为了保持简单，我们聚焦于用[开源 Gloo](https://github.com/solo-io/gloo) 设计工作流，并把网关与应用都部署到 Kubernetes 上。最后我们会聊几个扩展方向和高级话题，这些值得在后续文章里进一步探索。

## 初始搭建

为了开始，我们需要一个 Kubernetes 集群。这个示例不依赖任何云厂商特性，可以跑在 [minikube](https://kubernetes.io/docs/tasks/tools/install-minikube/) 这样的本地测试集群上。本文假设你对 Kubernetes 有基本了解，知道如何用 `kubectl` 与它交互。

我们会把最新的[开源 Gloo](https://github.com/solo-io/gloo) 安装到 `gloo-system` 命名空间，并把示例应用的 `v1` 版本部署到 `echo` 命名空间。我们会通过在 Gloo 中创建一条路由，把这个应用暴露到集群外，最终得到这样一幅图景：

{{< figure src="/images/posts/kubernetes/324-Two-phased-Canary-Rollout-With-Gloo/01-architecture.svg"
    caption="组件连接：客户端经 gateway-proxy 进入，VirtualService 决定命中哪个 subset，Upstream 按 version 标签把流量分到 v1/v2 的 Pod。" >}}

### 部署 Gloo

我们用 `glooctl` 命令行工具安装 Gloo，可以通过以下命令下载并加入 `PATH`：

```
curl -sL https://run.solo.io/gloo/install | sh
export PATH=$HOME/.gloo/bin:$PATH
```

现在你应该能运行 `glooctl version` 来确认它安装正确：

```
➜ glooctl version
Client: {"version":"1.3.15"}
Server: version undefined, could not find any version of gloo running
```

现在我们可以用一条简单命令把网关安装到集群：

```
glooctl install gateway
```

控制台应该显示安装成功完成：

```
Creating namespace gloo-system... Done.
Starting Gloo installation...

Gloo was successfully installed!
```

稍等片刻，我们就能看到所有 Gloo Pod 在 `gloo-system` 命名空间中运行：

```
➜ kubectl get pod -n gloo-system
NAME                             READY   STATUS    RESTARTS   AGE
discovery-58f8856bd7-4fftg       1/1     Running   0          13s
gateway-66f86bc8b4-n5crc         1/1     Running   0          13s
gateway-proxy-5ff99b8679-tbp65   1/1     Running   0          13s
gloo-66b8dc8868-z5c6r            1/1     Running   0          13s
```

### 部署应用

我们的 `echo` 应用是一个简单容器（感谢 HashiCorp 的朋友们），它会返回应用版本，方便我们在测试并把流量切到 `v2` 版本时演示金丝雀工作流。

Kubernetes 在建模这个应用时给了我们很大的灵活性。我们采用以下约定：

- 把版本号放在 Deployment 名称里，这样我们可以并行运行两个版本，并分别管理它们的生命周期。
- 给 Pod 打上 app 标签（`app: echo`）和 version 标签（`version: v1`），以支持金丝雀发布。
- 为应用部署单个 Kubernetes `Service` 来建立网络。我们不更新这个 Service，也不用多个 Service 来管理到不同版本的路由——发布由 Gloo 的配置来管理。

以下是我们的 `v1` echo 应用：

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: echo-v1
spec:
  replicas: 1
  selector:
    matchLabels:
      app: echo
      version: v1
  template:
    metadata:
      labels:
        app: echo
        version: v1
    spec:
      containers:
        # Shout out to our friends at Hashi for this useful test server
        - image: hashicorp/http-echo
          args:
            - "-text=version:v1"
            - -listen=:8080
          imagePullPolicy: Always
          name: echo-v1
          ports:
            - containerPort: 8080
```

下面是 `echo` 的 Kubernetes `Service` 对象：

```
apiVersion: v1
kind: Service
metadata:
  name: echo
spec:
  ports:
    - port: 80
      targetPort: 8080
      protocol: TCP
  selector:
    app: echo
```

为了方便，我们把这些 yaml 发布在一个仓库里，可以用以下命令部署：

```
kubectl apply -f https://raw.githubusercontent.com/solo-io/gloo-ref-arch/blog-30-mar-20/platform/prog-delivery/two-phased-with-os-gloo/1-setup/echo.yaml
```

我们应该看到如下输出：

```
namespace/echo created
deployment.apps/echo-v1 created
service/echo created
```

并且应该能看到 `echo` 命名空间里的所有资源都健康：

```
➜ kubectl get all -n echo
NAME                           READY   STATUS    RESTARTS   AGE
pod/echo-v1-66dbfffb79-287s5   1/1     Running   0          6s

NAME           TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)   AGE
service/echo   ClusterIP   10.55.252.216   <none>        80/TCP    6s

NAME                      READY   UP-TO-DATE   AVAILABLE   AGE
deployment.apps/echo-v1   1/1     1            1           7s

NAME                                 DESIRED   CURRENT   READY   AGE
replicaset.apps/echo-v1-66dbfffb79   1         1         1       7s
```

### 用 Gloo 把服务暴露到集群外

现在我们可以用 Gloo 把这个服务暴露到集群外。首先，我们把这个应用建模为一个 Gloo [Upstream](https://docs.solo.io/gloo/latest/introduction/architecture/concepts/#upstreams)——这是 Gloo 对流量目的地的抽象：

```
apiVersion: gloo.solo.io/v1
kind: Upstream
metadata:
  name: echo
  namespace: gloo-system
spec:
  kube:
    selector:
      app: echo
    serviceName: echo
    serviceNamespace: echo
    servicePort: 8080
    subsetSpec:
      selectors:
        - keys:
            - version
```

这里我们基于 `version` 标签设置 subset。路由里暂时不必用到它，但稍后我们会用它来支撑金丝雀工作流。

现在我们可以通过定义一个 [Virtual Service](https://docs.solo.io/gloo/latest/introduction/architecture/concepts/#virtual-services)，在 Gloo 中为这个 Upstream 创建路由：

```
apiVersion: gateway.solo.io/v1
kind: VirtualService
metadata:
  name: echo
  namespace: gloo-system
spec:
  virtualHost:
    domains:
      - "*"
    routes:
      - matchers:
          - prefix: /
        routeAction:
          single:
            upstream:
              name: echo
              namespace: gloo-system
```

可以用以下命令应用这些资源：

```
kubectl apply -f https://raw.githubusercontent.com/solo-io/gloo-ref-arch/blog-30-mar-20/platform/prog-delivery/two-phased-with-os-gloo/1-setup/upstream.yaml
kubectl apply -f https://raw.githubusercontent.com/solo-io/gloo-ref-arch/blog-30-mar-20/platform/prog-delivery/two-phased-with-os-gloo/1-setup/vs.yaml
```

应用完这两个资源后，我们就可以通过 Gloo 向应用发送流量了：

```
➜ curl $(glooctl proxy url)/
version:v1
```

搭建完成：集群里现在有 Gloo 的 gateway-proxy、一个 `echo` Upstream，以及一条把 `/` 全部转发到 `v1` subset 的 VirtualService。

## 两阶段发布策略

现在我们有了一个想发布的新版本 `v2`。我们知道发布完成时，所有流量最终都会落在 `v2` 上，`v1` 则可以退场。

不过为了达到那里，我们可能想先做几轮测试，确保新版本满足某些正确性和/或性能验收标准。本文中，我们介绍 Gloo 的两阶段金丝雀发布方法，它可以满足绝大多数验收测试的需求。

第一阶段，我们通过把一小段流量路由到新版本，执行冒烟测试和正确性测试。在这个演示中，我们用请求头 `stage: canary` 触发到新服务的路由，不过实践中可能希望基于请求的其他部分来做这个判断，例如已验证 JWT 中的一个 claim。

第二阶段，我们已经确立了正确性，因此准备把全部流量切到新版本。我们会配置加权目的地，并在监控某些业务指标的同时切流，确保服务质量始终维持在可接受的水平。一旦 100% 流量都切到新版本，旧版本就可以下线了。

实践中，也可能只想用其中一个阶段做测试，那样另一个阶段可以跳过。

> 💡 **译注**：为什么要把「验证正确性」和「验证承载力」拆成两个阶段？因为这两类失败的信号完全不同，混在一起放量会让问题难以归因。Phase 1 用 header 精确命中，等于给测试者开了一条「我只看 v2」的私路：请求量小、可复现、出错只影响自己；等确认了行为正确，Phase 2 再把真实流量的比例慢慢挪过去，这时才有意义去观察延迟、错误率这类只有在压力下才暴露的指标。用一个 header 而不是 IP 白名单或独立域名，好处是它天然复用同一条链路——经过的 Envoy、Upstream、subset 逻辑完全一致，不会出现「测试环境好好的，上线就不行」。

## 阶段 1：v2 的初始金丝雀发布

这个阶段我们先部署 `v2`，然后用请求头 `stage: canary` 把一小部分特定流量路由到新版本。我们会用这个 header 做基本冒烟测试，确认 `v2` 的行为符合预期：

### 设置 subset 路由

在部署 `v2` 服务之前，我们先更新 virtual service，只把流量路由到带有 subset 标签 `version: v1` 的 Pod，这用到 Gloo 的 [subset routing](https://docs.solo.io/gloo/latest/guides/traffic_management/destination_types/subsets/) 特性。

```
apiVersion: gateway.solo.io/v1
kind: VirtualService
metadata:
  name: echo
  namespace: gloo-system
spec:
  virtualHost:
    domains:
      - "*"
    routes:
      - matchers:
          - prefix: /
        routeAction:
          single:
            upstream:
              name: echo
              namespace: gloo-system
            subset:
              values:
                version: v1
```

可以用以下命令把它们应用到集群：

```
kubectl apply -f https://raw.githubusercontent.com/solo-io/gloo-ref-arch/blog-30-mar-20/platform/prog-delivery/two-phased-with-os-gloo/2-initial-subset-routing-to-v2/vs-1.yaml
```

应用应该像之前一样正常工作：

```
➜ curl $(glooctl proxy url)/
version:v1
```

### 部署 echo v2

现在我们可以安全地部署 echo 应用的 `v2` 版本了：

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: echo-v2
spec:
  replicas: 1
  selector:
    matchLabels:
      app: echo
      version: v2
  template:
    metadata:
      labels:
        app: echo
        version: v2
    spec:
      containers:
        - image: hashicorp/http-echo
          args:
            - "-text=version:v2"
            - -listen=:8080
          imagePullPolicy: Always
          name: echo-v2
          ports:
            - containerPort: 8080
```

可以用以下命令部署：

```
kubectl apply -f https://raw.githubusercontent.com/solo-io/gloo-ref-arch/blog-30-mar-20/platform/prog-delivery/two-phased-with-os-gloo/2-initial-subset-routing-to-v2/echo-v2.yaml
```

由于我们的网关被配置为只路由到 `v1` subset，这一步应该不产生任何影响。不过它确实让网关在 `v2` subset 被配置到某条路由时能够路由到 `v2`。

继续之前先确认 `v2` 正在运行：

```
➜ kubectl get pod -n echo
NAME                       READY   STATUS    RESTARTS   AGE
echo-v1-66dbfffb79-2qw86   1/1     Running   0          5m25s
echo-v2-86584fbbdb-slp44   1/1     Running   0          93s
```

应用应该像之前一样正常工作：

```
➜ curl $(glooctl proxy url)/
version:v1
```

### 为金丝雀测试添加一条到 v2 的路由

当请求带有 `stage: canary` 请求头时，我们路由到 `v2` subset；如果没有提供该 header，我们继续像之前一样路由到 `v1` subset。

```
apiVersion: gateway.solo.io/v1
kind: VirtualService
metadata:
  name: echo
  namespace: gloo-system
spec:
  virtualHost:
    domains:
      - "*"
    routes:
      - matchers:
          - headers:
              - name: stage
                value: canary
            prefix: /
        routeAction:
          single:
            upstream:
              name: echo
              namespace: gloo-system
            subset:
              values:
                version: v2
      - matchers:
          - prefix: /
        routeAction:
          single:
            upstream:
              name: echo
              namespace: gloo-system
            subset:
              values:
                version: v1
```

可以用以下命令部署：

```
kubectl apply -f https://raw.githubusercontent.com/solo-io/gloo-ref-arch/blog-30-mar-20/platform/prog-delivery/two-phased-with-os-gloo/2-initial-subset-routing-to-v2/vs-2.yaml
```

### 金丝雀测试

有了这条路由，我们就可以做些测试了。首先确保已有路由按预期工作：

```
➜ curl $(glooctl proxy url)/
version:v1
```

现在我们可以开始对新版本做金丝雀测试了：

```
➜ curl $(glooctl proxy url)/ -H "stage: canary"
version:v2
```

### subset 路由的高级用例

我们可能会认为这种「用用户提供的请求头」的做法太开放。相反，我们可能想把金丝雀测试限制在已知的、被授权的用户上。

我们见过的常见实现是：让金丝雀路由要求一个有效的 JWT，其中包含特定 claim 以表明主体被授权参与金丝雀测试。Gloo 企业版开箱即支持校验 JWT、根据 JWT claim 更新请求头，并基于更新后的 header 重新计算路由目的地。我们会把这部分留到未来一篇讲金丝雀测试高级用例的文章里。

## 阶段 2：把全部流量切到 v2 并下线 v1

此时我们已经部署了 `v2`，并创建了一条用于金丝雀测试的路由。如果对测试结果满意，我们就可以进入阶段 2，开始把负载从 `v1` 移到 `v2`。我们会用 Gloo 的[加权目的地](https://docs.solo.io/gloo/latest/guides/traffic_management/destination_types/multi_destination/)在迁移期间管理负载。

### 设置加权目的地

我们可以把 Gloo 路由改为同时指向这两个目的地，用权重决定多少流量走 `v1` subset、多少走 `v2` subset。起步时，我们把它设成 100% 流量继续路由到 `v1` subset，除非像之前那样提供了 `stage: canary` 请求头。

```
apiVersion: gateway.solo.io/v1
kind: VirtualService
metadata:
  name: echo
  namespace: gloo-system
spec:
  virtualHost:
    domains:
      - "*"
    routes:
      # We'll keep our route from before if we want to continue testing with this header
      - matchers:
          - headers:
              - name: stage
                value: canary
            prefix: /
        routeAction:
          single:
            upstream:
              name: echo
              namespace: gloo-system
            subset:
              values:
                version: v2
      # Now we'll route the rest of the traffic to the upstream, load balanced across the two subsets.
      - matchers:
          - prefix: /
        routeAction:
          multi:
            destinations:
              - destination:
                  upstream:
                    name: echo
                    namespace: gloo-system
                  subset:
                    values:
                      version: v1
                weight: 100
              - destination:
                  upstream:
                    name: echo
                    namespace: gloo-system
                  subset:
                    values:
                      version: v2
                weight: 0
```

我们可以用以下命令把这次 virtual service 更新应用到集群：

```
kubectl apply -f https://raw.githubusercontent.com/solo-io/gloo-ref-arch/blog-30-mar-20/platform/prog-delivery/two-phased-with-os-gloo/3-progressive-traffic-shift-to-v2/vs-1.yaml
```

现在对于任何不带 `stage: canary` 请求头的请求，流量都由这一组权重决定去向：

按初始权重，我们应该看到网关继续对所有流量返回 `v1`：

```
➜ curl $(glooctl proxy url)/
version:v1
```

### 开始发布

为了模拟负载测试，我们把一半流量切到 `v2`：

这可以通过调整权重在我们的 virtual service 上表达：

```
apiVersion: gateway.solo.io/v1
kind: VirtualService
metadata:
  name: echo
  namespace: gloo-system
spec:
  virtualHost:
    domains:
      - "*"
    routes:
      - matchers:
          - headers:
              - name: stage
                value: canary
            prefix: /
        routeAction:
          single:
            upstream:
              name: echo
              namespace: gloo-system
            subset:
              values:
                version: v2
      - matchers:
          - prefix: /
        routeAction:
          multi:
            destinations:
              - destination:
                  upstream:
                    name: echo
                    namespace: gloo-system
                  subset:
                    values:
                      version: v1
                # Update the weight so 50% of the traffic hits v1
                weight: 50
              - destination:
                  upstream:
                    name: echo
                    namespace: gloo-system
                  subset:
                    values:
                      version: v2
                # And 50% is routed to v2
                weight: 50
```

可以用以下命令把它应用到集群：

```
kubectl apply -f https://raw.githubusercontent.com/solo-io/gloo-ref-arch/blog-30-mar-20/platform/prog-delivery/two-phased-with-os-gloo/3-progressive-traffic-shift-to-v2/vs-2.yaml
```

现在当我们向网关发送流量时，应该看到一半请求返回 `version:v1`，另一半返回 `version:v2`。

```
➜ curl $(glooctl proxy url)/
version:v1
➜ curl $(glooctl proxy url)/
version:v2
➜ curl $(glooctl proxy url)/
version:v1
```

实践中，这个过程里你很可能要监控一些性能和业务指标，确保流量切换没导致整体服务质量下降。我们甚至可以借助 [Flagger](https://github.com/weaveworks/flagger) 这类 operator 来自动化这套 Gloo 工作流。Gloo 企业版与你的指标后端集成，开箱提供动态的、基于 Upstream 的仪表盘，用于监控发布健康度。我们会把这些话题留到未来一篇讲 Gloo 高级金丝雀测试用例的文章。

下图把整个阶段 2 的权重变迁画在一起：

{{< figure src="/images/posts/kubernetes/324-Two-phased-Canary-Rollout-With-Gloo/02-traffic-shift.svg"
    caption="两阶段切流：Phase 1 靠 header 命中 v2 做验证，Phase 2 靠权重把比例从 100:0 推到 0:100。" >}}

### 完成发布

我们会继续调整权重，直到最终所有流量都路由到 `v2`：

我们的 virtual service 会变成这样：

```
apiVersion: gateway.solo.io/v1
kind: VirtualService
metadata:
  name: echo
  namespace: gloo-system
spec:
  virtualHost:
    domains:
      - "*"
    routes:
      - matchers:
          - headers:
              - name: stage
                value: canary
            prefix: /
        routeAction:
          single:
            upstream:
              name: echo
              namespace: gloo-system
            subset:
              values:
                version: v2
      - matchers:
          - prefix: /
        routeAction:
          multi:
            destinations:
              - destination:
                  upstream:
                    name: echo
                    namespace: gloo-system
                  subset:
                    values:
                      version: v1
                # No traffic will be sent to v1 anymore
                weight: 0
              - destination:
                  upstream:
                    name: echo
                    namespace: gloo-system
                  subset:
                    values:
                      version: v2
                # Now all the traffic will be routed to v2
                weight: 100
```

我们可以用以下命令把它应用到集群：

```
kubectl apply -f https://raw.githubusercontent.com/solo-io/gloo-ref-arch/blog-30-mar-20/platform/prog-delivery/two-phased-with-os-gloo/3-progressive-traffic-shift-to-v2/vs-3.yaml
```

现在当我们向网关发送流量时，应该看到所有请求都返回 `version:v2`。

```
➜ curl $(glooctl proxy url)/
version:v2
➜ curl $(glooctl proxy url)/
version:v2
➜ curl $(glooctl proxy url)/
version:v2
```

### 下线 v1

此时我们已经部署了新版本的应用，通过 subset 路由做了正确性测试，通过逐步切流做了负载和性能测试，并完成了发布。剩下的唯一任务就是清理 `v1` 资源。

首先清理路由。我们会把路由上的 subset 保留下来，这样未来的升级都已经准备好了。

```
apiVersion: gateway.solo.io/v1
kind: VirtualService
metadata:
  name: echo
  namespace: gloo-system
spec:
  virtualHost:
    domains:
      - "*"
    routes:
      - matchers:
          - prefix: /
        routeAction:
          single:
            upstream:
              name: echo
              namespace: gloo-system
            subset:
              values:
                version: v2
```

可以用以下命令应用这次更新：

```
kubectl apply -f https://raw.githubusercontent.com/solo-io/gloo-ref-arch/blog-30-mar-20/platform/prog-delivery/two-phased-with-os-gloo/4-decommissioning-v1/vs.yaml
```

然后可以删掉不再承载任何流量的 `v1` Deployment。

```
kubectl delete deploy -n echo echo-v1
```

现在集群里只剩 `v2` 一个版本的 Deployment：

而对网关的请求返回：

```
➜ curl $(glooctl proxy url)/
version:v2
```

到这里，我们就用 Gloo 完成了一次应用更新的两阶段金丝雀发布！

## 其他高级话题

在这篇文章中，我们收集了一些可以作为高级探索起点的话题：

- 使用 **JWT** filter 校验 JWT，把 claim 提取到 header 上，并根据 claim 值路由到金丝雀版本。
- 查看 Gloo 创建的 **Prometheus metrics** 与 **Grafana dashboards**，监控发布的健康度。
- 通过把 **Flagger** 与 **Gloo** 集成来自动化发布。

另外几个值得进一步探索的话题：

- 支持**自助式**升级：让各团队拥有自己的 upstream 与路由配置
- 利用 Gloo 的 **delegation** 特性与 Kubernetes **RBAC**，安全地把配置管理去中心化
- 应用 **GitOps** 原则并使用 **Flux** 这类工具把配置推到集群，从而完全自动化持续交付流程
- 用不同的部署方式配置 Gloo，以支持**混合**或**非 Kubernetes** 的应用场景
- 利用**流量影子**（traffic shadowing），在把生产流量切过去之前先用真实数据测试新版本

## 参与 Gloo 社区

除了企业客户群之外，Gloo 还有一个庞大且不断增长的开源用户社区。想了解更多关于 Gloo 的信息：

- 看看[仓库](https://github.com/solo-io/gloo)，你可以看到代码并提交 issue
- 看看[文档](https://docs.solo.io/gloo/latest)，其中有大量指南与示例
- 加入 [slack 频道](http://slack.solo.io/)，开始与 Solo 工程团队和用户社区交流

如果你想联系我（反馈永远受欢迎！），可以在 [Solo slack](http://slack.solo.io/) 上找到我，或发邮件至 **[rick.ducott@solo.io](mailto:rick.ducott@solo.io)**。

---

## 总结

- **收敛切流位置**：v1/v2 共用同一个 `Service` 与 `Upstream`，流量分配只体现在 `VirtualService` 的 `single.subset` 或 `multi.destinations` 上。工作负载保持不变，回滚就是改配置。
- **上线顺序不能反**：先收窄路由到 `v1` subset，再部署 `v2`；否则新 Pod 一就绪就会被 Service 选中，在没有任何验证的情况下被动接流量。
- **两个阶段的判据不同**：Phase 1 回答「新版本行为对不对」（header 命中、请求量小、可复现）；Phase 2 回答「新版本扛不扛得住」（权重放量、看延迟与错误率指标）。
- **两种切流原语**：subset routing 做精确导流，weighted destinations 做比例放量；二者可以叠加——保留 `stage: canary` 路由的同时对剩余流量加权。
- **安全边界**：用用户可伪造的 header 做金丝雀入口，等于把测试通道的公开发给了所有调用方；生产环境应改用 JWT claim 校验，由网关在验证后重写路由依据。
- **适用边界**：这套方案要求流量入口统一收口在同一个网关；如果应用还要被集群内直连（Service DNS、其他服务调用），网关层的切流管不到那些流量。
