# 迁移之前：Ingress-NGINX 五个出人意料的行为

> 原文标题：Before You Migrate: Five Surprising Ingress-NGINX Behaviors You Need to Know
> 原文链接：https://kubernetes.io/blog/2026/02/27/ingress-nginx-before-you-migrate/
> 发布日期：2026-02-27
> 原文作者：Steven Jin（Microsoft）

---

## 核心要点

- Ingress-NGINX 将于 **2026 年 3 月**退役，而它的这些「意外默认值」此刻很可能正在你的集群里生效；SIG Network 的 [Ingress2Gateway](https://github.com/kubernetes-sigs/ingress2gateway) 可辅助翻译常见注解，Gateway API 1.5 同日发布、`ListenerSet` 与 HTTPRoute CORS filter 转 GA。
- **正则匹配是前缀式且大小写不敏感**：`/[A-Z]{3}` 会匹配 `/uuid`；而 Istio、Envoy Gateway、Kgateway 的 `RegularExpression` 默认做完整、大小写敏感的匹配。
- **`use-regex` 注解的作用域是整个 host**：同一 host 上任何一条 Ingress 带了该注解，其它 Ingress 的 `Exact`/`Prefix` path 也会被当成正则，拼写错误（`/Header` vs `/headers`）会被静默吞掉。
- **`rewrite-target` 注解会隐式打开 `use-regex`**，于是它同样把整个 host 的 path 变成正则，副作用完全等价。
- **路径缺尾斜杠时会被 301 重定向**到带斜杠的同一路径（正则 path 除外），而符合规范的 Gateway API 实现不会静默加这种重定向。
- **Ingress-NGINX 匹配前会做 URL 规范化**（`.`、`..`、重复斜杠），Gateway API 实现大多默认也会做，但需逐家确认。

## 导读

Ingress-NGINX 用了这么多年，很多行为已经变成「事实标准」——但它的大量行为来自注解的隐式副作用，而不是 Ingress API 的语义。这篇文章列出五类最容易在迁移中出事的行为：正则的前缀+大小写不敏感、注解跨 Ingress 的 host 级污染、`rewrite-target` 隐式开启正则、缺尾斜杠的 301、以及 URL 规范化。每一条都给出了 Ingress-NGINX 的实际表现、等价的 Gateway API 写法、以及「照字面翻译会怎么炸」。如果你正在做迁移评估，这五条应该直接进你的检查清单。

---

正如 [2025 年 11 月宣布](/blog/2025/11/11/ingress-nginx-retirement/)的那样，Kubernetes 将于 2026 年 3 月退役 Ingress-NGINX。尽管它被广泛使用，Ingress-NGINX 却充满了出人意料的默认值和副作用——而这些很可能此刻就存在于你的集群里。本文把这些行为挑出来，让你能安全迁移，并有意识地决定保留哪些行为。文章还会对比 Ingress-NGINX 与 Gateway API，并说明如何在 Gateway API 中保留 Ingress-NGINX 的行为。每一节里反复出现的风险模式是同一个：一个看起来正确的翻译，如果没有考虑 Ingress-NGINX 的怪癖，仍然可能导致故障。

我假设作为读者的你对 Ingress-NGINX 和 Ingress API 有一定了解。大多数示例使用 [`httpbin`](https://github.com/postmanlabs/httpbin) 作为后端。

另外请注意，Ingress-NGINX 和 NGINX Ingress 是两个不同的 Ingress controller。[Ingress-NGINX](https://github.com/kubernetes/ingress-nginx) 是由 Kubernetes 社区维护和治理、将于 2026 年 3 月退役的 Ingress controller。[NGINX Ingress](https://docs.nginx.com/nginx-ingress-controller/) 是 F5 的 Ingress controller。两者都用 NGINX 作为数据面，但除此之外没有关系。从现在起，本文只讨论 Ingress-NGINX。

## 1. 正则匹配是前缀式且大小写不敏感的

假设你想把所有「路径恰好是三个大写字母」的请求路由到 `httpbin` 服务。你可能会创建下面这条 Ingress，带上 `nginx.ingress.kubernetes.io/use-regex: "true"` 注解，正则模式写 `/[A-Z]{3}`。

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: regex-match-ingress
  annotations:
    nginx.ingress.kubernetes.io/use-regex: "true"
spec:
  ingressClassName: nginx
  rules:
  - host: regex-match.example.com
    http:
      paths:
      - path: "/[A-Z]{3}"
        pathType: ImplementationSpecific
        backend:
          service:
            name: httpbin
            port:
              number: 8000
```

然而，由于正则匹配是前缀式且大小写不敏感的，Ingress-NGINX 会把任何以三个字母开头的路径请求都路由到 httpbin：

```bash
curl -sS -H "Host: regex-match.example.com" http://<your-ingress-ip>/uuid
```

输出类似：

```json
{
  "uuid": "e55ef929-25a0-49e9-9175-1b6e87f40af7"
}
```

**注意：** httpbin 的 `/uuid` 端点返回一个随机 UUID。响应体里出现 UUID，说明请求成功路由到了 httpbin。

在 Gateway API 中，你可以使用 `type` 为 `RegularExpression` 的 [HTTP path match](https://gateway-api.sigs.k8s.io/reference/spec/#httppathmatch) 来做正则路径匹配。`RegularExpression` 的匹配是实现相关的，因此需要与你所用 Gateway API 实现的语义确认。流行的基于 Envoy 的 Gateway API 实现，例如 [Istio](https://istio.io/)（可以只把 Istio 当作 Gateway API controller 使用，不启用任何其它 service mesh 特性）、[Envoy Gateway](https://gateway.envoyproxy.io/) 和 [Kgateway](https://kgateway.dev/)，做的是完整大小写敏感匹配。

因此，如果你不知道 Ingress-NGINX 的模式是前缀式且大小写不敏感的，而又在不知情的情况下让客户端或应用把流量发往 `/uuid`（或 `/uuid/some/other/path`），你可能会写出下面这条 HTTP route。

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: regex-match-route
spec:
  hostnames:
  - regex-match.example.com
  parentRefs:
  - name: <your gateway>  # Change this depending on your use case
  rules:
  - matches:
    - path:
        type: RegularExpression
        value: "/[A-Z]{3}"
    backendRefs:
    - name: httpbin
      port: 8000
```

不过，如果你的 Gateway API 实现做的是完整大小写敏感匹配，上面这条 HTTP route 就不会匹配路径为 `/uuid` 的请求。于是它会造成故障：原本被 Ingress-NGINX 路由到 httpbin 的请求，会在 gateway 上以 404 Not Found 失败。

要保留大小写不敏感的正则匹配，可以使用下面这条 HTTP route。

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: regex-match-route
spec:
  hostnames:
  - regex-match.example.com
  parentRefs:
  - name: <your gateway>  # Change this depending on your use case
  rules:
  - matches:
    - path:
        type: RegularExpression
        value: "/[a-zA-Z]{3}.*"
    backendRefs:
    - name: httpbin
      port: 8000
```

另一种方式是，上述代理都支持用 `(?i)` 标志表示大小写不敏感匹配。使用该标志，模式可以写成 `(?i)/[a-z]{3}.*`。

{{< figure src="/images/posts/kubernetes/710-ingress-nginx-before-you-migrate/01-regex-semantics.svg" caption="同一个 path 模式在两侧的匹配语义：Ingress-NGINX 把正则当「大小写不敏感的前缀」来用，因此 /uuid、/UUID、/uuid/x 全部命中；Envoy 系 Gateway API 实现把它当完整、大小写敏感的模式，只有恰好三个字母才命中。迁移时若保持模式不变，前缀流量会整段落到 404。" >}}

> 💡 **译注**：为什么 Ingress-NGINX 的正则会变成「前缀式」？因为它在生成 NGINX 配置时把这个 location 渲染成 `~*` 修饰符的正则 location，NGINX 的正则 location 是**从路径开头开始匹配**的（相当于隐式加了 `^`），匹配成功后也不要求吃完整条路径；而 `~*` 正是大小写不敏感。Gateway API 的 `RegularExpression` 没有规定这两点，Envoy 的 `safe_regex` 默认做完整匹配（隐式 `^...$`）、大小写敏感。所以两边不是「同一套正则语法、参数不同」，而是**匹配模型不同**——这也解释了为什么修复方式通常要显式补 `.*` 和 `(?i)`。

## 2. `nginx.ingress.kubernetes.io/use-regex` 会作用于该 host 上所有（Ingress-NGINX 的）Ingress 的所有 path

现在假设你有一条带 `nginx.ingress.kubernetes.io/use-regex: "true"` 注解的 Ingress，同时你想把路径恰好为 `/headers` 的请求路由到 `httpbin`。不幸的是你打错了字，把路径写成了 `/Header` 而不是 `/headers`。

```yaml
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: regex-match-ingress
  annotations:
    nginx.ingress.kubernetes.io/use-regex: "true"
spec:
  ingressClassName: nginx
  rules:
  - host: regex-match.example.com
    http:
      paths:
      - path: "<some regex pattern>"
        pathType: ImplementationSpecific
        backend:
          service:
            name: <your backend>
            port:
              number: 8000
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: regex-match-ingress-other
spec:
  ingressClassName: nginx
  rules:
  - host: regex-match.example.com
    http:
      paths:
      - path: "/Header" # typo here, should be /headers
        pathType: Exact
        backend:
          service:
            name: httpbin
            port:
              number: 8000
```

大多数人会认为 `/headers` 的请求应该返回 404 Not Found，因为 `/headers` 并不匹配 `/Header` 这条 `Exact` 路径。然而，由于 `regex-match-ingress` 这条 Ingress 带有 `nginx.ingress.kubernetes.io/use-regex: "true"` 注解、且 host 是 `regex-match.example.com`，**所有（Ingress-NGINX 的）Ingress 中该 host 下的全部 path 都被当作正则表达式处理。** 由于正则模式是大小写不敏感的前缀匹配，`/headers` 匹配上了 `/Header` 模式，于是 Ingress-NGINX 把这类请求路由到了 `httpbin`。执行命令

```bash
curl -sS -H "Host: regex-match.example.com" http://<your-ingress-ip>/headers
```

输出看起来像：

```json
{
  "headers": {
    ...
  }
}
```

**注意：** httpbin 的 `/headers` 端点返回请求头。响应体里包含请求头，说明请求成功路由到了 httpbin。

{{< figure src="/images/posts/kubernetes/710-ingress-nginx-before-you-migrate/02-host-scoped-annotation.svg" caption="注解的污染范围：use-regex 写在一条 Ingress 上，但它改变的是整个 host 的匹配语义，同 host 下其它 Ingress 的 Exact/Prefix path 一并被当作正则处理。这也让 /Header 这样的拼写错误被静默容忍——迁移到 Gateway API 后错误暴露，流量直接 404。" >}}

Gateway API 不会静默地把 `Exact` 和 `Prefix` 匹配转换或解释成正则模式。所以如果你把上面的 Ingress 转换成下面这条 HTTP route、并保留了拼写错误与匹配类型，那么 `/headers` 的请求会返回 404 Not Found 而不是 200 OK。

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: regex-match-route
spec:
  hostnames:
  - regex-match.example.com
  rules:
  ...
  - matches:
    - path:
        type: Exact
        value: "/Header"
    backendRefs:
    - name: httpbin
      port: 8000
```

要保留大小写不敏感的前缀匹配，可以把

```yaml
  - matches:
    - path:
        type: Exact
        value: "/Header"
```

改成

```yaml
  - matches:
    - path:
        type: RegularExpression
        value: "(?i)/Header"
```

或者更好的是，修掉拼写错误，把匹配改成

```yaml
  - matches:
    - path:
        type: Exact
        value: "/headers"
```

## 3. rewrite target 隐含正则

在这个例子中，假设你想把路径为 `/ip` 的请求在路由到 `httpbin` 之前重写为 `/uuid`；并且如同第 2 节，你想把路径恰好为 `/headers` 的请求路由到 `httpbin`。但你不小心打错了字，把路径写成了 `/IP` 而不是 `/ip`，以及 `/Header` 而不是 `/headers`。

```yaml
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: rewrite-target-ingress
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: "/uuid"
spec:
  ingressClassName: nginx
  rules:
  - host: rewrite-target.example.com
    http:
      paths:
      - path: "/IP"
        pathType: Exact
        backend:
          service:
            name: httpbin
            port:
              number: 8000
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: rewrite-target-ingress-other
spec:
  ingressClassName: nginx
  rules:
  - host: rewrite-target.example.com
    http:
      paths:
      - path: "/Header"
        pathType: Exact
        backend:
          service:
            name: httpbin
            port:
              number: 8000
```

`nginx.ingress.kubernetes.io/rewrite-target: "/uuid"` 注解会让匹配 `rewrite-target-ingress` 这条 Ingress 中路径的请求，在路由到后端之前把路径重写为 `/uuid`。

尽管没有任何 Ingress 带 `nginx.ingress.kubernetes.io/use-regex: "true"` 注解，`rewrite-target-ingress` 中存在 `nginx.ingress.kubernetes.io/rewrite-target` 注解这一点，就会让**所有 host 为 `rewrite-target.example.com` 的 path 被当作正则模式处理。** 换句话说，`nginx.ingress.kubernetes.io/rewrite-target` 会静默地加上 `nginx.ingress.kubernetes.io/use-regex: "true"` 注解，以及上面讨论过的全部副作用。

举例来说，`/ip` 的请求路径会被重写为 `/uuid`，因为 `/ip` 匹配上了 `rewrite-target-ingress` 中 `/IP` 这条大小写不敏感的前缀模式。执行命令

```bash
curl -sS -H "Host: rewrite-target.example.com" http://<your-ingress-ip>/ip
```

输出类似：

```json
{
  "uuid": "12a0def9-1adg-2943-adcd-1234aadfgc67"
}
```

和 `nginx.ingress.kubernetes.io/use-regex` 的例子一样，Ingress-NGINX 会把 host 为 `rewrite-target.example.com` 的其它 Ingress 的 `path` 当作大小写不敏感的前缀模式。执行命令

```bash
curl -sS -H "Host: rewrite-target.example.com" http://<your-ingress-ip>/headers
```

得到的输出类似

```json
{
  "headers": {
    ...
  }
}
```

你可以在 Gateway API 中通过 [HTTP URL rewrite filter](https://gateway-api.sigs.k8s.io/reference/spec/#httpurlrewritefilter) 配置路径重写，它不会把你的 `Exact` 和 `Prefix` 匹配静默转换成正则模式。但如果你没有意识到 `nginx.ingress.kubernetes.io/rewrite-target` 注解的副作用，也没有发现 `/Header` 和 `/IP` 都是拼写错误，你可能会写出下面这条 HTTP route。

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: rewrite-target-route
spec:
  hostnames:
  - rewrite-target.example.com
  parentRefs:
  - name: <your-gateway>
  rules:
  - matches:
    - path:
        type: Exact
        value: "/IP"
    filters:
    - type: URLRewrite
      urlRewrite:
        path:
          type: ReplaceFullPath
          replaceFullPath: /uuid
    backendRefs:
    - name: httpbin
      port: 8000
  - matches:
    - path:
        # This is an exact match, irrespective of other rules
        type: Exact
        value: "/Header"
    backendRefs:
    - name: httpbin
      port: 8000
```

如同第 2 节，因为 `/IP` 在你的 HTTP route 里现在是 `Exact` 匹配类型，`/ip` 的请求会返回 404 Not Found 而不是 200 OK。同样，`/headers` 的请求也会返回 404 Not Found 而不是 200 OK。因此，这条 HTTP route 会打断依赖 `/ip` 和 `/headers` 路由的应用与客户端。

要修复它，你可以把 HTTP route 里的匹配改成正则匹配，并把 path 模式改成大小写不敏感的前缀匹配，如下所示。

```yaml
  - matches:
    - path:
        type: RegularExpression
        value: "(?i)/IP.*"
...
  - matches:
    - path:
        type: RegularExpression
        value: "(?i)/Header.*"
```

或者，你也可以保留 `Exact` 匹配类型，并把拼写错误修掉。

## 4. 缺少尾斜杠的请求会被重定向到带尾斜杠的同一路径

考虑下面这条 Ingress：

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: trailing-slash-ingress
spec:
  ingressClassName: nginx
  rules:
  - host: trailing-slash.example.com
    http:
      paths:
      - path: "/my-path/"
        pathType: Exact
        backend:
          service:
            name: <your-backend>
            port:
              number: 8000
```

你可能会以为 Ingress-NGINX 对 `/my-path` 会返回 404 Not Found，因为 `/my-path` 并不精确匹配 `Exact` 路径 `/my-path/`。然而，Ingress-NGINX 会把请求 301 Moved Permanently 重定向到 `/my-path/`，因为 `/my-path` 与 `/my-path/` 的唯一差别就是一个尾斜杠。

```bash
curl -isS -H "Host: trailing-slash.example.com" http://<your-ingress-ip>/my-path
```

输出看起来像：

```http
HTTP/1.1 301 Moved Permanently
...
Location: http://trailing-slash.example.com/my-path/
...
```

把 `pathType` 改成 `Prefix` 也是同样效果。不过，如果路径是正则模式，就不会发生重定向。

符合规范的 Gateway API 实现不会静默配置任何形式的重定向。如果客户端或下游服务依赖这个重定向，而迁移到 Gateway API 时没有显式配置请求重定向，就会造成故障：`/my-path` 的请求会返回 404 Not Found 而不是 301 Moved Permanently。你可以通过 [HTTP request redirect filter](https://gateway-api.sigs.k8s.io/reference/spec/#httprequestredirectfilter) 显式配置重定向，如下所示：

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: trailing-slash-route
spec:
  hostnames:
  - trailing-slash.example.com
  parentRefs:
  - name: <your-gateway>
  rules:
  - matches:
    - path:
        type: Exact
        value: "/my-path"
    filters:
      requestRedirect:
        statusCode: 301
        path:
          type: ReplaceFullPath
          replaceFullPath: /my-path/
  - matches:
    - path:
        type: Exact # or Prefix
        value: "/my-path/"
    backendRefs:
    - name: <your-backend>
      port: 8000
```

## 5. Ingress-NGINX 会规范化 URL

*URL 规范化*是这样一个过程：在把 URL 与 Ingress 规则匹配并路由之前，先把它转换成规范形式。规范化的具体规则定义在 [RFC 3986 第 6.2 节](https://datatracker.ietf.org/doc/html/rfc3986#section-6.2)，以下是一些例子：

- 去掉只是 `.` 的路径段：`my/./path -> my/path`
- `..` 路径段会吃掉前一段：`my/../path -> /path`
- 把路径中连续的斜杠去重：`my//path -> my/path`

Ingress-NGINX 在把 URL 与 Ingress 规则匹配之前会先做规范化。例如，考虑下面这条 Ingress：

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: path-normalization-ingress
spec:
  ingressClassName: nginx
  rules:
  - host: path-normalization.example.com
    http:
      paths:
      - path: "/uuid"
        pathType: Exact
        backend:
          service:
            name: httpbin
            port:
              number: 8000
```

Ingress-NGINX 会把下面这些请求的路径规范化成 `/uuid`。既然请求匹配上了 `Exact` 路径 `/uuid`，Ingress-NGINX 就会返回 200 OK，或者 301 Moved Permanently 重定向到 `/uuid`。

对于下面这些命令

```bash
curl -sS -H "Host: path-normalization.example.com" http://<your-ingress-ip>/uuid
curl -sS -H "Host: path-normalization.example.com" http://<your-ingress-ip>/ip/abc/../../uuid
curl -sSi -H "Host: path-normalization.example.com" http://<your-ingress-ip>////uuid
```

输出分别类似于

```json
{
  "uuid": "29c77dfe-73ec-4449-b70a-ef328ea9dbce"
}
```

```json
{
  "uuid": "d20d92e8-af57-4014-80ba-cf21c0c4ffae"
}
```

```http
HTTP/1.1 301 Moved Permanently
...
Location: /uuid
...
```

你的后端可能依赖 Ingress/Gateway API 实现来做 URL 规范化。话虽如此，大多数 Gateway API 实现默认会启用某种路径规范化。例如，Istio、Envoy Gateway 和 Kgateway 都开箱即用地把 `.` 和 `..` 段规范化掉。更多细节请查阅你所用 Gateway API 实现的文档。

## 结论

在我们都在争相应对 Ingress-NGINX 退役的时候，我希望这篇文章能给你一些信心：尽管 Ingress-NGINX 有这么多细微之处，你仍然可以安全有效地完成迁移。

SIG Network 也一直在 [Ingress2Gateway](https://github.com/kubernetes-sigs/ingress2gateway) 中支持最常见的 Ingress-NGINX 注解（以及其中一些出人意料的行为），帮助你把这些配置翻译成 Gateway API，并为不受支持的行为提供替代方案。

SIG Network 今天（2026 年 2 月 27 日）早些时候发布了 Gateway API 1.5，其中转 GA 的特性包括 [ListenerSet](https://gateway-api.sigs.k8s.io/api-types/listenerset/)（让应用开发者能更好地管理 TLS 证书）以及允许配置 CORS 的 HTTPRoute CORS filter。

---

## 总结

- **迁移的核心风险不是 API 差异，而是语义差异**：`pathType: ImplementationSpecific`、注解隐式副作用、NGINX 侧的 location 行为，这些都没有写进 Ingress API 契约，却实实在在决定了流量去向。
- **正则三件套必须逐个显式化**：前缀 vs 完整、大小写敏感 vs 不敏感、是否要求吃完整条路径。Gateway API 侧要用 `(?i)` 与 `.*` 把这些语义写明，否则默认值往往更严格。
- **注解的作用域可能超出你的直觉**：`use-regex` 与 `rewrite-target` 都以 **host** 为单位污染匹配语义，跨 Ingress 生效。迁移前应该按 host 汇总所有 Ingress，而不是逐条翻译。
- **301 与规范化是容易被忽略的行为**：依赖尾斜杠重定向、或依赖 `.`/`..`/重复斜杠归一化的客户端，在 Gateway API 侧需要显式配置重定向或确认实现默认行为。
- **工具可以帮但不能替代验证**：Ingress2Gateway 能翻译常见注解，但它不知道你集群里是否存在依赖这些怪癖的客户端——灰度对比流量才是最终判据。

一句话：把 Ingress-NGINX 翻译成 Gateway API 时，逐字对应的 YAML 只是起点；真正要迁移的是那些从未被写进规范、却已经被客户端依赖了几年的行为。
