# 在生产环境做测试，真的可行吗？

> 原文标题：Is testing in production even possible?
> 原文链接：https://www.cncf.io/blog/2024/05/28/is-testing-in-production-even-possible/
> 发布日期：2024-05-28
> 原文作者：Antonio Berben（Solo.io 首席解决方案架构师）

---

## 核心要点

- 测试即生产（TIP）的关键前提是**按运行时上下文路由流量**，而上下文需要跨多个服务传递——这正是 baggage 的用武之地。
- W3C baggage 是标准化的键值对请求头（<https://www.w3.org/TR/baggage/>），OpenTelemetry、Jaeger、Zipkin 等追踪系统都支持，且由追踪库**自动透传**，不需要改业务代码。
- 对比两种传参方式：写进 payload 会让每个中间服务都知道这份数据，自定义 header 则要逐服务改代码，都不如 baggage。
- Istio 的 `VirtualService` 可以用 `headers.baggage.regex` 匹配，`pr=XXX` 存在时把流量导向蓝版 app3，不存在时走绿版。
- 演示仓库 `antonioberben/test-in-production` 包含 app1/app2/app3 三个 Python 服务、Istio 安装配置与 VirtualService，用一条 `curl -H "baggage: pr=123"` 即可验证分流。

## 导读

这篇文章回答一个很实际的问题：想在线上灰度某个新功能，怎么让「这次请求走新版本」这件事穿过一整条服务调用链，而不去改三个服务的代码？作者的答案是复用 W3C baggage——一个本来为分布式追踪设计的标准请求头。文章从原理讲到 `VirtualService` 的匹配规则，再给出一套可以直接 clone 下来跑的 demo（Python + Flask + OpenTelemetry + Istio），最后用代理日志验证 baggage 确实被逐跳透传。读完你能拿到一条不需要侵入业务代码的按需分流路径，也能明白它的边界在哪里：baggage 是明文请求头，不是安全边界。

---

在测试即生产（Testing In Production，TIP）的场景中，一个关键环节是**基于运行时上下文数据来路由流量**。这类数据通常称为路由属性（routing attributes），它决定一个请求是打到生产环境（green deployment），还是打到包含待测新功能的 blue/green 部署。选择过程依赖把这些属性与预先定义的路由规则做匹配。

但问题来了：你怎么把这份上下文数据跨多个服务传下去？

Baggage 就是在服务之间传递上下文的一种方式。它们是附加在请求上的键值对，会一路传给下游服务。这样你就能把信息传下去。

举个例子：

你有一条服务链（svc1、svc2、svc3），你希望 svc3 拿到 svc1 收到的某个信息。

你可以把它放进 payload 里传。但这意味着 svc2 也知道这份数据。所以这不是个好主意。

你也可以用一个自定义 header，顺着链一路传下去。但这同样不是好主意，因为你得改每个服务的代码才能传递这个 header。

如果你已经在用某个追踪库来传递 header，那么最好的做法就是使用 baggage header。它是一个顺着链传递、且不需要修改各服务代码的 header。

三种传递方式的差别，本质上是「链路上有几个服务被迫知道这份数据」：

{{< figure src="/images/posts/cncf/830-is-testing-in-production-even-possible/02-payload-vs-baggage.svg"
    caption="payload 字段与 W3C baggage 头的取舍：走 payload 时每个中间服务都要解析该字段，走 baggage 头时业务代码无感。" >}}

## **它是怎么工作的**

baggage header 定义在 W3C 关于在分布式追踪上下文中传递用户自定义数据的标准里：<https://www.w3.org/TR/baggage/>。

这也是 OpenTelemetry、Jaeger、Zipkin 等众多追踪系统都支持它的原因。

因此，当你集成了追踪、并且不得不在服务之间传递上下文时，你也可以使用 baggage header。

它由追踪系统**透明地**透传。

下面是一个使用 OpenTelemetry 的 Python 示例：

```python
import os
import logging
from flask import Flask, request
import requests
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider

app = Flask(__name__)
app.logger.setLevel(logging.INFO)

trace.set_tracer_provider(TracerProvider())

FlaskInstrumentor().instrument_app(app)
RequestsInstrumentor().instrument()

@app.route('/')
def hello():
    headers = dict(request.headers)
    app.logger.info(f"Received headers: {headers}")

    request_url = os.environ.get("REQUEST_URL")
    app.logger.info(f"Calling: {request_url}")
    response = requests.get(f'{request_url}')
    return f"\nHello from API 2!\n{response.text}"

if __name__ == '__main__':
    app.run(host=os.environ.get("HOST", "0.0.0.0"), port=os.environ.get("PORT", 5000))
```

注意：在[仓库目录](https://github.com/antonioberben/test-in-production)的 “app” 下，你能找到完整的应用集合（app1、app2、app3），都是用 Python 编写并使用 OpenTelemetry 库。

你可以看到，这个函数里没有任何传递 baggage header 的代码。当你定义了 `FlaskInstrumentor` 之后，这件事就由追踪系统完成了。

在其他服务中，你可以这样读取 baggage header：

```python
# [...]
@app.route('/')
def hello():
    headers = dict(request.headers)
    app.logger.info(f"Received headers: {headers}")
    productid = baggage.get_baggage("product-id")
# [...]
```

## **基于 Baggage header 做路由**

既然我们知道可以把透明数据从一个服务传到另一个服务，就可以用它来配合 [Istio Service Mesh](https://istio.io/latest/docs/reference/config/networking/virtual-service/)控制路由。

```yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
 name: app3
spec:
 hosts:
 - app3.my-system.svc.cluster.local
 http:
 - name: "new-version"
   match:
   - headers:
       baggage:
         regex: ".*pr=(.*)?"
   route:
   - destination:
       host: app3-new-version.my-system.svc.cluster.local
 - name: "live-version"
   route:
   - destination:
       host: app3.my-system.svc.cluster.local
```

有了这条 VirtualService（原文此处写作 VirtualDestination），当 baggage header 中包含 `pr=XXX` 这样的值时，我们就将流量重定向到 app3 的蓝版；当 baggage header 不存在时，则走 app3 的绿版。

> 💡 **译注**：这里能成立的关键在于**匹配发生在请求头上，而不是在应用里**。Istio 的 sidecar（或 ambient 模式下的 ztunnel/waypoint）在 app3 的入口处看到进入的 HTTP 请求，直接用正则去匹配 `baggage` 这个头的原始值，然后决定把连接转发给哪个 cluster。业务代码完全不知道「自己是不是灰度版本」——它只是收到了一次普通调用。反过来说，这也意味着 baggage 是**明文且用户可控**的：外部请求可以自己带一个 `baggage: pr=1` 来主动命中蓝版，所以它适合做灰度分流，绝不能当作权限或安全边界。真要防滥用，得在边缘网关先剥离或校验这个头。

这种用法适用于测试即生产场景，你可以在这篇文章里读到更多：[Service Mesh for Developers, Part 2: Testing in Production](https://www.solo.io/blog/service-mesh-developers-testing-production/)。

## **演示**

在这个演示里，你将学会如何用 baggage header 控制服务路由。

架构如下：请求从 app1 进入，依次调用 app2、app3；baggage 由 OpenTelemetry SDK 逐跳透传，最后在 app3 的入口由 Istio 依据 `pr` 是否存在决定去蓝版还是绿版。

{{< figure src="/images/posts/cncf/830-is-testing-in-production-even-possible/01-baggage-routing.svg"
    caption="baggage 逐跳透传链路：app1 发起并附带 baggage，app2 由 SDK 原样透传，app3 的 sidecar 依据 baggage 内容决定转发到蓝版还是绿版。" >}}

克隆仓库：

```bash
git clone git@github.com:antonioberben/test-in-production.git
cd test-in-production
```

部署 Istio：

```bash
istioctl install -f ./k8s/istio-values.yaml -y
```

部署各服务：

```bash
kubectl create ns my-system

kubectl label namespace my-system istio.io/rev=1-21 --overwrite

kubectl apply -f ./k8s/app.yaml
kubectl apply -f ./k8s/app3-new-version.yaml
```

部署 Istio 资源：

```bash
kubectl apply -f ./k8s/istio-virtualservice.yaml
```

测试服务：

```bash
kubectl port-forward -n my-system svc/app1 5000
```

然后：

```bash
curl localhost:5000/product/123
```

你会看到 app1、app2、app3 依次返回的响应：

```text
Hello from API 1!
Hello from API 2!
Hello from API 3!
```

现在加上会在各服务间透传的 baggage header：

```bash
curl localhost:5000/product/123 -H "baggage: pr=123"
```

你会看到 app3 蓝版返回的响应：

```text
Hello from API 1!
Hello from API 2!
Hello from API 3! This is a new version of the app
```

查看代理的日志：

```bash
kubectl logs -n my-app deploy/app3 -n my-system -c istio-proxy --tail 1
```

你会看到传给应用的 baggage header 被打印出来。注意 app1 还额外加了一些 baggage。

```text
[ACCES_LOGS] "baggage":
"x=1,pr=123,product-id=123,other-baggage=value2,another-baggage=3,url-baggage=%2Ftest%2F1%3Fattr%3D1" "authority": "app3.my-system.svc.cluster.local:5000" "method": "GET" "path": "/"
```

## **结论**

你已经验证了如何借助 Istio 与 OpenTelemetry，使用 W3C baggage header 标准在微服务之间实现透明的上下文传递。这消除了手工改代码的需要，并支撑起「基于 baggage 数据做流量路由」这类能力，让生产环境中的安全测试成为可能。

既然你可以在生产环境做测试，下一个目标就是在生产环境做开发。想知道怎么做吗？

对于这一点以及其他有趣的技巧，欢迎联系我。

## **有用的链接**

- [OpenTelemetry 官方传播（Propagation）文档](https://opentelemetry.io/docs/languages/python/propagation/)
- 一篇[讲解如何使用 Baggage header 做传播的简明文章](https://trstringer.com/otel-part5-propagation/)
- [OpenTelemetry Baggage header](https://opentelemetry.io/docs/concepts/signals/baggage/)
- [用例：Lyft 如何用 Baggage header 支撑其系统](https://youtu.be/p9dYr23MVv0?t=683)

---

## 总结

- **baggage 解决的是「传递」而不是「决策」**：它只负责让一份键值对跨服务存活，真正的分流逻辑放在 Istio 的 `VirtualService` 里，两者职责分离。
- **它最大的优势是非侵入**：不需要在 payload 里加字段、不需要每个服务手工转发 header，插桩库和 sidecar 各自完成一半工作。
- **成本几乎为零**：baggage 跟着已有的追踪与请求头走，不引入新的网络调用；代价是每个请求多带一个头，值不宜过大。
- **安全边界要自己划**：baggage 是用户可构造的明文头，可以被外部主动设置，所以只能用来做灰度与实验分流，不能当鉴权依据。
- **适用边界**：链路中所有服务都在网格内、且都使用同一套追踪/传播实现时最顺；如果中间夹着网关或异构系统，要确认它不会把 baggage 头吃掉。

一句话概括：baggage 让「上下文」像追踪 ID 一样免费流动，于是灰度路由变成了一个纯粹的网格配置问题。
