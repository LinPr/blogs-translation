# Kubernetes 中的动态 Ingress

> 原文标题：Dynamic Ingress in Kubernetes
> 原文链接：https://kubernetes.io/blog/2018/06/07/dynamic-ingress-in-kubernetes/
> 发布日期：2018-06-07

---

## 核心要点

- 微服务架构的痛点之一是「把入站流量动态路由到每个服务」，而 Ambassador 用 Kubernetes 注解把路由配置分散到各个 Service 上。
- Ambassador 是 Kubernetes 原生的开源 API Gateway，构建在 Envoy Proxy 之上，专为服务频繁上下线的动态环境设计。
- 一条 Mapping 只是一段注解里的 YAML：`prefix`、`service`、`method`、`rewrite`，可叠加限流、协议、CORS、流量影子等能力。
- Kubeflow 用「一个 Ingress 指向 Ambassador + 各服务自带注解」的分布式配置模型，替代中心化配置文件。
- 安装用 Deployment 或 Helm chart 皆可；标准 Kubeflow 安装会自动装好并配置 Ambassador。

## 导读

当集群里有几十个微服务、而且它们频繁地被创建和销毁时，把 Ingress 规则集中写在一个文件里会迅速失控：每加一个服务都要改中心配置、重新发布网关。这篇文章介绍 Ambassador 的解法——网关从每个 Service 自己的注解（`getambassador.io/config`）里读取路由，服务上线即完成注册。文章用一个 httpbin 的例子说明基本用法，再以 Kubeflow 为例讲清楚「一个 Ingress 指向网关、网关按注解分发」的分布式配置模型，以及方法匹配、URL 重写这类 L7 能力是如何被声明的。读它能理解注解驱动路由的代价与收益。

---

Kubernetes 让部署由众多微服务组成的应用变得容易，但这类架构的关键挑战之一，是把入站流量动态路由到其中每一个服务。一种方案是 [Ambassador](https://www.getambassador.io)，一个 Kubernetes 原生、构建在 [Envoy Proxy](https://www.envoyproxy.io) 之上的开源 API Gateway。Ambassador 是为动态环境设计的——在这种环境里，服务会频繁地出现和消失。

Ambassador 通过 Kubernetes 注解来配置。注解用于配置从给定 Kubernetes 服务到某个特定 URL 的具体映射。一个映射可以包含若干注解，用于配置路由。例如限流、协议、跨源请求共享（CORS）、流量影子和路由规则。

## 一个基础的 Ambassador 示例

Ambassador 通常以 Kubernetes Deployment 的形式安装，也提供 Helm chart。要配置 Ambassador，创建一个带 Ambassador 注解的 Kubernetes service。下面这个例子把 Ambassador 配置成把 `/httpbin/` 的请求路由到公开的 httpbin.org 服务：

```
apiVersion: v1
kind: Service
metadata:
  name: httpbin
  annotations:
    getambassador.io/config: |
      ---
      apiVersion: ambassador/v0
      kind:  Mapping
      name:  httpbin_mapping
      prefix: /httpbin/
      service: httpbin.org:80
      host_rewrite: httpbin.org
spec:
  type: ClusterIP
  ports:
    - port: 80
```

这里创建了一个 Mapping 对象，前缀为 `/httpbin/`，服务名为 `httpbin.org`。`host_rewrite` 注解指明 HTTP `host` 头应被设置为 `httpbin.org`。

## Kubeflow

[Kubeflow](https://github.com/kubeflow/kubeflow) 提供了一种简单方式，在 Kubernetes 上轻松部署机器学习基础设施。Kubeflow 团队需要一个代理，作为统一入口提供认证，并把请求路由到 Kubeflow 中使用的大量服务——其中许多服务的生命周期都很短。

*原文配图：Kubeflow 架构（引入 Ambassador 之前）*

> 💡 **译注**：注意这里的场景特征——「许多服务的生命周期都很短」。这正是注解驱动路由的动机：如果路由表只能由一个中心配置文件维护，那么每次有新服务上线，都得改动并重新发布那个中心文件，发布频率被最活跃的那个服务绑死。把 Mapping 写进 Service 的注解后，创建 Service 就等于完成路由注册，删掉 Service 路由也随之消失，网关只需要 watch API Server 即可。

## 服务配置

有了 Ambassador，Kubeflow 可以采用分布式的配置模型。不再使用中心配置文件，Ambassador 允许每个服务通过 Kubernetes 注解来配置自己在 Ambassador 中的路由。下面是一个简化后的配置示例：

```
---
apiVersion: ambassador/v0
kind:  Mapping
name: tfserving-mapping-test-post
prefix: /models/test/
rewrite: /model/test/:predict
method: POST
service: test.kubeflow:8000
```

在这个例子里，`test` 服务用 Ambassador 注解动态地为自身配置了一条路由，仅当 HTTP 方法为 POST 时触发；这个注解同时指定了一条重写规则。

## Kubeflow 与 Ambassador

借助 Ambassador，Kubeflow 用 Kubernetes 注解轻松管理路由。Kubeflow 配置单个 ingress 对象，把流量指向 Ambassador，然后按需创建带 Ambassador 注解的 service，把流量导向具体的后端。例如在部署 TensorFlow 服务时，Kubeflow 会创建并标注一个 K8s service，让模型在 `https://<ingress host>/models/<model name>/` 上被提供。Kubeflow 也可以让 Envoy Proxy 来做实际的 L7 路由。使用 Ambassador，Kubeflow 得以利用 URL 重写、基于方法的路由等额外的路由配置能力。

下图示意「一个 Ingress 指向 Ambassador，Ambassador 按各 Service 的注解分发」这一结构：

{{< figure src="/images/posts/kubernetes/218-dynamic-ingress-in-kubernetes/01-annotation-routing.svg"
    caption="Ingress 只把流量交给 Ambassador；路由表由各 Service 注解（getambassador.io/config）驱动生成，Envoy 负责实际的 L7 分发。" >}}

如果你有兴趣把 Ambassador 与 Kubeflow 一起使用，标准的 Kubeflow 安装会自动安装并配置 Ambassador。

如果你有兴趣把 Ambassador 用在自己非 Kubeflow 的服务上，作为 API Gateway 或 Kubernetes ingress 方案，请看 [Ambassador 入门指南](https://www.getambassador.io/user-guide/getting-started)。

---

## 总结

- 这篇文章演示的核心不是「又一个 Ingress 实现」，而是**路由配置的所有权下放**：声明路由的责任从平台团队的中心文件转移给每个 Service 的所有者。
- 收益是发布解耦——新服务上线只需创建带注解的 Service，不必改网关配置；代价是路由信息分散在集群各处，审查与集中排查需要工具支持。
- Mapping 的字段很精简：`prefix` 决定匹配路径，`service` 决定后端，`method` 限定 HTTP 方法，`rewrite` 负责改写路径，`host_rewrite` 处理 `Host` 头。
- 真正的 L7 转发由 Envoy 完成，Ambassador 扮演的是控制面角色——从注解收集配置、生成 Envoy 路由。
- 这里演示的是 `ambassador/v0` 时代的注解写法；阅读老配置时要注意版本，后续 Ambassador 已改用 `Mapping` 等 CRD 承载同样语义。
