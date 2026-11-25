# 用 Envoy Gateway 统一 Ambient Mesh 的 Ingress Gateway 与 Waypoint Proxy

> 原文标题：Use Envoy Gateway as the Unified Ingress Gateway and Waypoint Proxy for Ambient Mesh
> 原文链接：https://www.cncf.io/blog/2025/08/26/use-envoy-gateway-as-the-unified-ingress-gateway-and-waypoint-proxy-for-ambient-mesh/
> 发布日期：2025-08-26

---

## 核心要点

- Istio Ambient 模式下 `VirtualService` 只有 Alpha 级别，且不能与 Gateway API 资源混用；`EnvoyFilter` 在 Ambient 中完全不支持——这两点把「精细控制 L7」的能力挡在门外。
- Envoy Gateway 与 Ambient 都建立在 Envoy 之上，因此 Envoy Gateway 可以同时充当 Ingress Gateway 和 Waypoint Proxy，用同一套 Gateway API + 策略 CRD 覆盖南北向和东西向流量。
- 关键机制是「三明治」模型：ztunnel 负责两侧的 HBONE 隧道，waypoint 只做 L7 流量管理与策略执行，因此内置 waypoint 可以被替换掉。
- 把 Envoy Gateway 当 Ingress 用时只需要在它后面放一个 ztunnel（前面不放），因为入口流量来自网格外部、不走 HBONE。
- 通过 `BackendTrafficPolicy` 可以拿到 Ambient 原生 L7 缺失的能力：实验里 3 请求/小时的全局限流返回 429，`maxParallelRequests: 10` 的熔断把延迟从平均 3.67 秒压到 0.17 秒（503 + `UO`）。
- 代价是要多跑一套控制面（Envoy Gateway 自身），并额外管理它的配置；如果内置 Gateway 已够用，就没必要换。

## 导读

Istio Ambient 模式用「无 sidecar」换来了更轻的运维，但代价是 L7 能力还不成熟：虚拟服务只有 Alpha、EnvoyFilter 不可用、限流与熔断这类生产必需品得绕道实现。这篇文章给出的答案是——既然 Ambient 和 Envoy Gateway 底层都是 Envoy，那就让 Envoy Gateway 顶替内置的 Ingress Gateway 与 waypoint proxy，用 Gateway API 加一组策略 CRD 把 Envoy 的完整能力接回来。文中有一份可直接照抄的实操路径：安装、打标、建路由、验证 ztunnel 拦截、接 Redis 做全局限流、再用一条熔断策略把慢服务打回去。读完你会清楚它的适用边界，以及为什么这个组合不是「二选一」而是叠加。

---

在本文中，我们会看如何把 [Envoy Gateway](https://gateway.envoyproxy.io/)——一个 Envoy 项目的开源方案——与运行在 Ambient 模式下的 Istio 结合使用。这样你就能用易读易用的 CRD，把 Envoy 的 L7 能力同时用在 Ingress 和网格内的东西向流量上。

要理解这个集成怎么工作，先简单看一下 **Ambient Mesh** 本身。它也被称为 [**Istio Ambient 模式**](https://istio.io/latest/docs/ambient/overview/)，是一种无 sidecar 的服务网格架构，目标是简化部署，并在特定用例下提升效率。与基于 sidecar 的网格不同，Ambient 把数据面拆成两个关键组件：负责服务间通信安全的 **ztunnel**，以及负责 L7 流量路由与策略执行的 **Waypoint Proxy**。

另一侧，**Envoy Gateway** 是构建在 Envoy Proxy 之上的 Kubernetes 原生 API 网关。它被设计为与 Kubernetes Gateway API 无缝配合，并采取「开箱即用」的路线——内置支持认证、授权、限流、CORS 处理、header 改写等。这些能力通过你熟悉的 Kubernetes 风格 API 暴露出来，让你不必写复杂配置就能充分用上 Envoy 的能力。

因为 Ambient Mesh 和 Envoy Gateway 都构建在 Envoy 之上，它们共享同一套底座。这让集成变得直接，并允许 **Envoy Gateway 同时充当 Ingress Gateway 和 Waypoint Proxy**——给你一条一致且强大的途径，在整个网格里管理流量并施加 L7 策略。

## 为什么要把 Envoy Gateway 和 Ambient Mesh 一起用？

**Ambient Mesh 通过去掉 sidecar 简化了服务网格运维，但它的功能集还没达到 sidecar 模式的成熟度。** 一些高级 L7 能力在原生 Ambient 模式下要么缺失、要么仍被视作实验性、要么需要额外复杂度才能配出来。

- **VirtualService 支持有限**

[VirtualService——经典 Istio 里做流量管理的关键资源——在 Ambient 中只有 Alpha 级别](https://istio.io/latest/docs/ambient/usage/l7-features/)。更麻烦的是，它不能与 Gateway API 资源组合使用。这就让你只剩下 Gateway API 这一个受支持的选项。Gateway API 处理基础路由没问题，但它有意保持通用，以便支持多种网关实现。结果就是：你拿不到一些更丰富的、Envoy 特有的能力——比如全局限流、熔断和 OIDC 认证。

- **缺少 EnvoyFilter 支持**

在 Ambient 模式下，[EnvoyFilter 不被支持](https://github.com/istio/istio/issues/43720)。在 sidecar 部署里，当需要在 xDS 层面调整或扩展 proxy 行为时——无论是自定义逻辑、遥测，还是与外部系统集成——这些 filter 都是关键。没有它们，你微调 proxy 行为的能力就受限，这对高级或生产级用例可能是直接卡死的地方。

这正是 **Envoy Gateway** 的用武之地。它用[一整套强大的自定义策略](https://gateway.envoyproxy.io/latest/tasks/)扩展了 Gateway API，包括 ClientTrafficPolicy、BackendTrafficPolicy、SecurityPolicy、EnvoyExtensionPolicy 和 EnvoyPatchPolicy，从而**在 Ambient Mesh 里释放 Envoy 的全部潜力**。这些策略可以直接挂到 Gateway、HTTPRoute 等核心 Gateway API 资源上，实现细致的流量管理、更强的安全、可插拔扩展，乃至低层 xDS 补丁——同时保持无 sidecar 架构的简洁。

## Envoy Gateway 在 Ambient Mesh 中如何工作？

在默认的 Ambient Mesh 部署中，waypoint proxy 既负责终结进入的 HBONE 隧道，也负责向目标服务建立一条新的 HBONE 隧道，同时在这个过程中施加 L7 流量策略。

而在 Ambient 里还支持一种更模块化的「三明治」模型：ztunnel 在逻辑上被放在 waypoint proxy 的前后两侧，像三明治一样。在这种部署下，ztunnel 负责两侧的 HBONE 隧道管理，waypoint proxy 则专注于 L7 流量管理与策略执行。

下图对比这两种部署里「谁负责隧道、谁负责 L7」：

{{< figure src="/images/posts/cncf/1281-use-envoy-gateway-as-the-unified-ingress-gateway-and-waypoint-proxy-for-ambient-mesh/02-waypoint-sandwich.svg"
    caption="默认 waypoint 既终结并新建 HBONE 隧道、又施加 L7 策略；三明治模型把隧道职责整体交给 ztunnel，waypoint 退化为纯 L7 组件，于是可以被 Envoy Gateway 顶替。" >}}

> 💡 **译注**：为什么「谁管隧道」这件事值得单独拆出来？因为 HBONE 隧道涉及 mTLS 与连接复用，属于身份与传输层的职责；L7 策略涉及路由、限流、熔断，属于应用语义。默认 waypoint 把两件事揽在一起，替换它就得同时接管隧道；而三明治模型把隧道职责留给 ztunnel，waypoint 退化成一个纯 L7 组件——这才使得「换一个 L7 实现」变成可选项，而不是重写数据面。

注意：这张图展示的是流量如何流经 Ambient Mesh 中的各个组件。虽然看起来 Envoy Gateway 前后各有一个 zTunnel，但实际上它们是同一个实例——为简化起见，我们先忽略这个细节。

这种职责分离使得用 Envoy Gateway 替换默认的 waypoint proxy 和 Ingress Gateway 成为可能。这样做，你就能用上 Envoy Gateway 高级的 Gateway API 能力，同时不放弃 Ambient Mesh 的简洁。

这也让 Envoy Gateway 可以作为 Ambient Mesh 的 Ingress Gateway。唯一的区别是：ztunnel 只需要放在 Envoy Gateway 之后（而不是之前），因为入口流量来自网格外部，并不是通过 HBONE 隧道到达的。

下图是流量进入网格时经过的组件关系：

{{< figure src="/images/posts/cncf/1281-use-envoy-gateway-as-the-unified-ingress-gateway-and-waypoint-proxy-for-ambient-mesh/01-ingress-sandwich.svg"
    caption="Ingress 场景下 Envoy Gateway 只被 ztunnel 包在后面：外部流量不来自 HBONE，所以前侧不需要 ztunnel；Envoy Gateway 终结入站请求并施加 L7 策略，再交给 ztunnel 以 HBONE 转发到目标服务。" >}}

## 把 Envoy Gateway 配置成 Ingress Gateway

我们来走一个例子：创建一个 Envoy Gateway 作为 Ingress，路由到一个后端服务，并为特定服务定义全局限流。然后，再把 Envoy Gateway 部署成 waypoint proxy。

首先，你需要一个安装了 Istio Ambient 模式的 Kubernetes 集群，比如：

```
istioctl install --set profile=ambient
```

然后安装 Envoy Gateway：

```
helm install eg oci://docker.io/envoyproxy/gateway-helm \
  --version v0.0.0-latest \
  --set config.envoyGateway.provider.kubernetes.deploy.type=GatewayNamespace \
  -n envoy-gateway-system \
  --create-namespace
```

注意那个 deploy type 参数。有了它，你可以确保 Gateway 被部署在 Gateway 资源所在的命名空间，而不是默认行为的 `envoy-gateway-system` 命名空间。

给默认命名空间打上 ambient 接入的标签：

```
kubectl label namespace default istio.io/dataplane-mode=ambient
```

最后，部署你想调用的后端服务。这里我们使用 Istio 经典的 [Bookinfo](https://raw.githubusercontent.com/istio/istio/refs/heads/master/samples/bookinfo/platform/kube/bookinfo.yaml)，放在默认命名空间。

```
kubectl apply -f https://raw.githubusercontent.com/istio/istio/refs/heads/master/samples/bookinfo/platform/kube/bookinfo.yaml
```

画布就位，该动笔了。你需要一个 GatewayClass 作为 Ingress 模板，一个实例化该 class 的 Gateway，以及一个建立数据通路的 HTTPRoute。把它们应用上去：

```
cat <<EOF | kubectl apply -f -
apiVersion: gateway.networking.k8s.io/v1
kind: GatewayClass
metadata:
  name: eg-ingress
spec:
  controllerName: gateway.envoyproxy.io/gatewayclass-controller
EOF
```

在 Gateway 里，注意 `gatewayClassName` 引用了上面的 `eg-ingress`，并且标注了接入 Ambient 网格：

```
cat <<EOF | kubectl apply -f -
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  labels:
    istio.io/dataplane-mode: ambient
  name: bookinfo-ingress
spec:
  gatewayClassName: eg-ingress
  listeners:
  - allowedRoutes:
      namespaces:
        from: Same
    name: ingress
    port: 80
    protocol: HTTP
EOF
```

```
cat <<EOF | kubectl apply -f -
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: ingress-bookinfo
spec:
  parentRefs:
  - group: gateway.networking.k8s.io
    kind: Gateway
    name: bookinfo-ingress
  rules:
  - backendRefs:
    - group: ""
      kind: Service
      name: productpage
      port: 9080
EOF
```

现在做几项验证。注意，这一步能帮你攒下 Envoy Gateway 和 Ambient 的基础排障技能。首先检查 Gateway 是否创建成功，以及它的流量是否被 ztunnel 拦截：

```
$ kubectl get pod -l app.kubernetes.io/name=envoy
NAME                                       READY   STATUS    RESTARTS   AGE
bookinfo-ingress-bcc6457b8-qfhcv           2/2     Running   0          3h11m

$ istioctl ztunnel-config connections --node <NODE_NAME> -o yaml | yq '.[].info | select(.name | test("^envoy*"))'
name: bookinfo-ingress-bcc6457b8-qfhcv
namespace: default
serviceAccount: bookinfo-ingress-bcc6457b8-qfhcv
trustDomain: ""
```

接着检查 HTTPRoute 是否真的挂到了 Gateway 上，并且能找到后端服务：

```
$ kubectl get httproute ingress-bookinfo -oyaml | yq '.status.parents'
- conditions:
    - lastTransitionTime: "2025-07-18T03:20:14Z"
      message: Route is accepted
      observedGeneration: 1
      reason: Accepted
      status: "True"
      type: Accepted
    - lastTransitionTime: "2025-07-18T03:20:14Z"
      message: Resolved all the Object references for the Route
      observedGeneration: 1
      reason: ResolvedRefs
      status: "True"
      type: ResolvedRefs
  controllerName: gateway.envoyproxy.io/gatewayclass-controller
  parentRef:
    group: gateway.networking.k8s.io
    kind: Gateway
    name: bookinfo-ingress
```

看起来一切正常。该发请求了：

```
$ export ENVOY_SERVICE=$(kubectl get svc --selector=gateway.envoyproxy.io/owning-gateway-name=bookinfo-ingress -o jsonpath='{.items[0].metadata.name}')
$ kubectl port-forward service/${ENVOY_SERVICE} 8080:80 &
$ curl localhost:8080/productpage -w '%{http_code}\n' -o /dev/null -s
200
```

ztunnel 会打出这样的日志：

```
2025-07-18T03:33:20.718599Z info access connection complete src.addr=10.244.1.70:45168 src.workload="envoy-default-bookinfo-ingress-15c0d731-57b6bb576c-8ltvl" src.namespace="default" src.identity="spiffe://cluster.local/ns/default/sa/envoy-default-bookinfo-ingress-15c0d731" dst.addr=10.244.1.68:15008 dst.hbone_addr=10.244.1.68:9080 dst.workload="productpage-v1-54bb874995-kzpnw" dst.namespace="default" dst.identity="spiffe://cluster.local/ns/default/sa/bookinfo-productpage" direction="outbound" bytes_sent=232 bytes_recv=15245 duration="2022ms"
```

这就是被 ztunnel 夹在中间的 Envoy Gateway，作为 Istio Ambient Mesh 的 Ingress 工作起来了！

先别急。这个 Ingress 需要限流。做法是引入一个新的 Redis 后端，在 Envoy Gateway 配置里引用它，然后应用一个 BackendTrafficPolicy。这里为了演示，我们部署一个 demo 版 Redis 实例。在生产环境里，你会希望提供自己的 Redis 服务——做好安全加固，并按其承载的流量规模做容量规划。

```
cat <<EOF | kubectl apply -f -
kind: Namespace
apiVersion: v1
metadata:
  name: redis-system
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: redis
  namespace: redis-system
  labels:
    app: redis
spec:
  replicas: 1
  selector:
    matchLabels:
      app: redis
  template:
    metadata:
      labels:
        app: redis
    spec:
      containers:
      - image: redis:6.0.6
        imagePullPolicy: IfNotPresent
        name: redis
        resources:
          limits:
            cpu: 1500m
            memory: 512Mi
          requests:
            cpu: 200m
            memory: 256Mi
---
apiVersion: v1
kind: Service
metadata:
  name: redis
  namespace: redis-system
  labels:
    app: redis
  annotations:
spec:
  ports:
  - name: redis
    port: 6379
    protocol: TCP
    targetPort: 6379
  selector:
    app: redis
EOF
```

Redis 就绪后，升级 `eg` 这个 helm release 的 values，加上限流后端：

```
helm upgrade eg oci://docker.io/envoyproxy/gateway-helm \
  --set config.envoyGateway.rateLimit.backend.type=Redis \
  --set config.envoyGateway.rateLimit.backend.redis.url="redis.redis-system.svc.cluster.local:6379" \
  --reuse-values \
  -n envoy-gateway-system
```

然后创建一个 BackendTrafficPolicy，对非 admin 用户施加每小时 3 次请求的上限。

```
cat <<EOF | kubectl apply -f -
apiVersion: gateway.envoyproxy.io/v1alpha1
kind: BackendTrafficPolicy
metadata:
  name: productpage-rate-limiting
spec:
  targetRefs:
  - group: gateway.networking.k8s.io
    kind: HTTPRoute
    name: ingress-bookinfo
  rateLimit:
    type: Global
    global:
      rules:
      - clientSelectors:
        - headers:
          - type: Distinct
            name: x-user-id
          - name: x-user-id
            value: admin
            invert: true
        limit:
          requests: 3
          unit: Hour
EOF
```

测一下：

```
$ while true; do curl localhost:8080/productpage -H "x-user-id: john" -w '%{http_code}\n' -o /dev/null -s; sleep 1; done
Handling connection for 8080
200
Handling connection for 8080
200
Handling connection for 8080
200
Handling connection for 8080
429
Handling connection for 8080
429
```

## 把 Envoy Gateway 启用为 Waypoint Proxy

做 waypoint proxy 时，很多步骤是一样的：你仍然要创建 GatewayClass、Gateway 和 HTTPRoute。但你要为 waypoint 单独定义一个 GatewayClass，因为它的配置与 ingress gateway 不同。

```
cat <<EOF | kubectl apply -f -
apiVersion: gateway.networking.k8s.io/v1
kind: GatewayClass
metadata:
  name: eg-waypoint
spec:
  controllerName: gateway.envoyproxy.io/gatewayclass-controller
  parametersRef:
    group: gateway.envoyproxy.io
    kind: EnvoyProxy
    name: waypoint
    namespace: default
---
apiVersion: gateway.envoyproxy.io/v1alpha1
kind: EnvoyProxy
metadata:
  name: waypoint
spec:
  provider:
    kubernetes:
      envoyService:
        type: ClusterIP
        patch:
          type: StrategicMerge
          value:
            spec:
              ports:
                # HACK:ztunnel currently expects the HBONE port to always be on the Waypoint's Service
                # This will be fixed in future PRs to both istio and ztunnel.
                - name: fake-hbone-port
                  port: 15008
                  protocol: TCP
                  targetPort: 15008
    type: Kubernetes
---
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  labels:
    istio.io/dataplane-mode: ambient
  name: waypoint
spec:
  gatewayClassName: eg-waypoint
  listeners:
  - allowedRoutes:
      namespaces:
        from: Same
    name: ratings
    port: 9080
    protocol: HTTP
  - allowedRoutes:
      namespaces:
        from: Same
    name: fake-hbone
    port: 15008
    protocol: TCP
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: ratings
spec:
  hostnames:
  - ratings
  - ratings.default
  - ratings.default.svc.cluster.local
  parentRefs:
  - group: gateway.networking.k8s.io
    kind: Gateway
    name: waypoint
  rules:
  - backendRefs:
    - group: ""
      kind: Service
      name: ratings
      port: 9080
EOF
```

给 ratings 服务打标，让它使用已部署的 waypoint。你也可以给整个命名空间打标，让所有服务都用它：

```
$ kubectl label svc ratings istio.io/use-waypoint=waypoint
```

发出和之前一样的请求后，查看 waypoint 的日志：

```
{":authority":"ratings:9080","bytes_received":0,"bytes_sent":358,"connection_termination_details":null,"downstream_local_address":"10.244.1.73:9080","downstream_remote_address":"10.244.1.68:38315","duration":3,"method":"GET","protocol":"HTTP/1.1","requested_server_name":null,"response_code":200,"response_code_details":"via_upstream","response_flags":"-","route_name":"httproute/default/ratings/rule/0/match/0/ratings","start_time":"2025-07-18T05:16:36.829Z","upstream_cluster":"httproute/default/ratings/rule/0","upstream_host":"10.244.1.65:9080","upstream_local_address":"10.244.1.73:33244","upstream_transport_failure_reason":null,"user-agent":"curl/8.7.1","x-envoy-origin-path":"/ratings/0","x-envoy-upstream-service-time":null,"x-forwarded-for":"10.244.1.68","x-request-id":"839bb7b2-af76-496c-9760-b90f118f191c"}
```

现在看一个更高级的场景——使用 Envoy Gateway 里 Ambient L7 尚未提供的能力。熔断就是个很好的例子，它能让你的服务在上游不健康时快速失败，避免级联故障。

为此我们需要一个会失败的服务。幸运的是，ratings 有延迟模式可以模拟。给它加上这个环境变量：

```
kubectl set env deployment/ratings-v1 SERVICE_VERSION=v-delayed
```

测试时，你可以用 [hey 压测工具](https://github.com/rakyll/hey)，从集群内部直接把流量打到 ratings 服务。

```
kubectl run hey --rm -i   --image=williamyeh/hey   http://ratings:9080/ratings/0

If you don't see a command prompt, try pressing enter.

Summary:
  Total: 28.5228 secs
  Slowest: 7.5211 secs
  Fastest: 0.0005 secs
  Average: 3.6650 secs
  Requests/sec: 7.0119

Response time histogram:
  0.000 [1] |
  0.753 [98] |■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■
  1.505 [0] |
  2.257 [0] |
  3.009 [0] |
  3.761 [0] |
  4.513 [0] |
  5.265 [0] |
  6.017 [0] |
  6.769 [0] |
  7.521 [101] |■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■
```

ratings 服务会为一半响应加上 7 秒延迟，你可以从 hey 的输出里看到这一点。

接下来，创建一个新的 BackendTrafficPolicy，用一套刻意激进的熔断配置——刚好容易在测试中被触发。

```
apiVersion: gateway.envoyproxy.io/v1alpha1
kind: BackendTrafficPolicy
metadata:
  name: circuit-breaker-btp
spec:
  targetRefs:
  - group: gateway.networking.k8s.io
    kind: HTTPRoute
    name: ratings
  circuitBreaker:
      maxPendingRequests: 0
      maxParallelRequests: 10
```

确认它已被接受：

```
$ kubectl get backendtrafficpolicy circuit-breaker-btp -ojsonpath='{.status.ancestors[0].conditions}'
[{"lastTransitionTime":"2025-07-22T08:53:59Z","message":"Policy has been accepted.","observedGeneration":2,"reason":"Accepted","status":"True","type":"Accepted"}]%
```

再跑一次 hey 测试，看熔断是否按预期生效：

```
$ kubectl run hey --rm -i --image=williamyeh/hey http://ratings:9080/ratings/0

If you don't see a command prompt, try pressing enter.

Summary:
  Total: 0.7135 secs
  Slowest: 0.6990 secs
  Fastest: 0.0007 secs
  Average: 0.1720 secs
  Requests/sec: 280.3131
  Total data: 16200 bytes
  Size/request: 81 bytes

Response time histogram:
  0.001 [1] |
  0.071 [149] |■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■■
  0.140 [0] |
  0.210 [0] |
  0.280 [0] |
  0.350 [0] |
  0.420 [0] |
  0.490 [0] |
  0.559 [0] |
  0.629 [0] |
  0.699 [50] |■■■■■■■■■■■■■

(trimmed)

Status code distribution:
  [503] 200 responses

pod "hey" deleted
```

注意绝大多数请求在 100ms 内就失败了——这说明熔断已经介入并开始快速拒绝流量。

如果你去看 waypoint 日志，会看到清晰的证据：`UO` 响应标志与 `response_code_details` 为 `overflow`，说明熔断被触发。正如预期，Envoy Gateway 直接丢弃了超出容量的请求，没有把它们转发给 ratings 服务。

```
$ kubectl logs waypoint-7cc857d87b-8kv2z

Defaulted container "envoy" out of: envoy, shutdown-manager

{":authority":"ratings:9080","bytes_received":0,"bytes_sent":81,"connection_termination_details":null,"downstream_local_address":"10.244.1.36:9080","downstream_remote_address":"10.244.1.41:40909","duration":0,"method":"GET","protocol":"HTTP/1.1","requested_server_name":null,"response_code":503,"response_code_details":"upstream_reset_before_response_started{overflow}","response_flags":"UO","route_name":"httproute/default/ratings/rule/0/match/0/ratings","start_time":"2025-07-22T09:14:19.407Z","upstream_cluster":"httproute/default/ratings/rule/0","upstream_host":"10.244.1.37:9080","upstream_local_address":null,"upstream_transport_failure_reason":null,"user-agent":"hey/0.0.1","x-envoy-origin-path":"/ratings/0","x-envoy-upstream-service-time":null,"x-forwarded-for":"10.244.1.41","x-request-id":"f611fd0a-8b7f-4c7d-ad18-6f0f8812ac6b"}
...
```

现在，轮到你动手试试了！

## 该不该把 Envoy Gateway 和 Ambient Mesh 一起用？

Envoy Gateway 提供完整的 L7 能力，包括限流、OIDC 与 JWT 认证、API key 校验、CORS 支持以及细致的可观测性。所有这些特性都融入了 Ambient 简单、无 sidecar 的设计里。等于把轻量的 ambient mesh 与强大的 L7 入口能力结合起来。

当然，也有取舍。你需要额外运行一套控制面来配置 Envoy Gateway，在 Istio 之外再管理一份配置。

如果内置的 ingress 和 waypoint proxy 已经满足你的需求，那就没有换的必要。但如果你追求在 L7 层面更强的控制力、更高的安全性和更大的灵活性，那么 Envoy Gateway 是在坚持全开源方案的前提下，给你的 Ambient Mesh 部署提档的强力手段。

**✅ 什么时候该用 Envoy Gateway 搭配 Ambient**

如果你属于以下情况，可以考虑：

- 需要高级 L7 能力，比如：
  - 限流
  - JWT/OIDC 认证
  - API key 校验
  - CORS 处理
  - Wasm 或 ext_proc 扩展
- 想要 Gateway API 兼容性，同时用上更强大、更有主见的策略（例如 SecurityPolicy、ClientTrafficPolicy）
- 偏好用统一控制面同时管理 ingress 与内部 L7 流量
- 欣赏一个开箱即用、不必写自定义 Envoy filter 的「全家桶」网关（除非你真的很想写）

**❌ 什么情况下可以先等等**

如果你属于以下情况，也许可以先跳过 Envoy Gateway：

- 还在试验 Ambient Mesh，并不需要高级 L7 能力
- 能接受 Ambient 内置 Gateway 支持目前的限制（例如没有 VirtualService、路由选项有限）
- 希望控制面尽可能轻量简单，不想引入额外 CRD 或配置开销

## 接下来做什么？

Envoy Gateway 和 Ambient 是一对能为部分工作负载做优化的组合，所以我们鼓励你去试。它也打通了迁移路径——你的组织不必等到 Istio 的 API 把这套你在本演示中已经体验过的 Envoy 强大能力纳入 Ambient 之后，才能用上它。

想知道 Envoy Gateway 在 Ambient Mesh 里还能做什么？去看[官方任务文档](https://gateway.envoyproxy.io/latest/tasks/)，探索它的完整能力。

不过请记住，Ambient 不是放之四海皆准的方案，它的适用性需要按工作负载逐个评估。

## 参考资料

- [Istio Ambient Assessment Advisor](https://mesh-advisor.tetr8.io/)
- [Istio Ambient 模式的 L7 特性](https://istio.io/latest/docs/ambient/usage/l7-features/)
- [为 waypoint proxy 增加 EnvoyFilter 支持](https://github.com/istio/istio/issues/43720)
- [Envoy Gateway 流量策略](https://gateway.envoyproxy.io/latest/tasks/)

---

## 总结

- **同源是这条路能成立的前提**：Ambient 和 Envoy Gateway 的数据面都是 Envoy，所以「替换」实际上只是换掉 xDS 的配置来源，不需要引入第二套数据面语义。
- **三明治模型是关键的架构让步**：把 HBONE 隧道交给 ztunnel、L7 交给 Envoy Gateway，才使内置 waypoint 可替换；如果 waypoint 仍要负责隧道终结，替换成本会高得多。
- **南北向与东西向的差别只在前置 ztunnel**：入口流量来自网格外、不走 HBONE，所以 Ingress 场景只需要后置 ztunnel，文中那张图和 `istio.io/dataplane-mode: ambient` 标签就是这条规则的落地形式。
- **策略 CRD 是真正的增量**：ClientTrafficPolicy、BackendTrafficPolicy、SecurityPolicy、EnvoyExtensionPolicy、EnvoyPatchPolicy 把限流、熔断、认证、Wasm/ext_proc 甚至 xDS 补丁都变成了挂载在 Gateway/HTTPRoute 上的声明式资源——这正是 Ambient 原生 L7 目前拿不到的东西。
- **代价与控制面数量成正比**：多一套 Envoy Gateway 控制面、多一份配置要管；内置 Gateway 够用时，这个成本换不来对等收益。
- **一个容易忽略的细节**：waypoint 的 `EnvoyProxy` 里那个 `fake-hbone-port: 15008` 是上游限制的临时补丁（源码注释里写着 HACK），不是设计意图，升级时要留意它是否已被移除。
