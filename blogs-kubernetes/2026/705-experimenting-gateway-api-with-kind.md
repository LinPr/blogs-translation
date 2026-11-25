# 用 kind 动手试验 Gateway API

> 原文标题：Experimenting with Gateway API using kind
> 原文链接：https://kubernetes.io/blog/2026/01/28/experimenting-gateway-api-with-kind/
> 发布日期：2026-01-28
> 原文作者：Ricardo Katz（Red Hat）

---

## 核心要点

- 用 `kind create cluster` 起一个单节点本地集群，再加一个 `cloud-provider-kind` 容器，就能在没有云的环境里跑通 Gateway API。
- `cloud-provider-kind` 一身两职：既给 `LoadBalancer` 类型 Service 分配地址，又实现 Gateway API 控制器（GatewayClass 名为 `cloud-provider-kind`），并自动装上 Gateway API CRD。
- 最小可用配置是三层对象：Gateway（监听 80、hostname `*.exampledomain.example`）→ HTTPRoute（`parentRefs` 跨 namespace 绑定）→ echo 应用 Service（`:3000`）。
- 验收标准是 `kubectl get gateway` 里 `PROGRAMMED` 为 `True` 且 `ADDRESS` 有值，然后用 `curl --resolve` 把域名指到该地址完成端到端验证。
- 这套环境只适合学习与测试；生产必须换成正式的 Gateway API 实现。

## 导读

Gateway API 是 Ingress 的继任者，但很多人卡在第一步：本地没有云、没有 LoadBalancer，怎么试？这篇文章给出一条最小路径——kind 起集群、cloud-provider-kind 补上「云」的能力，然后用一个 Gateway、一个 HTTPRoute 和一个 echo 应用走完端到端链路。它把每一步的 manifest、期望输出和排障方法都列出来了，属于边做边学的教程，可以当成 Gateway API 概念（GatewayClass / Gateway / HTTPRoute / parentRefs）的第一次实机演练。

---

本文档将带你在 [kind](https://kind.sigs.k8s.io/) 上搭建一个 [Gateway API](https://gateway-api.sigs.k8s.io/) 的本地实验环境。这套环境是为学习和测试设计的，帮你绕开生产环境的复杂度来理解 Gateway API 的概念。

#### 注意：

这是一个实验性的学习环境，不应在生产中使用。本文用到的组件都不适合生产。
等你准备好在生产环境部署 Gateway API 时，请选择一个适合你需求的[实现](https://gateway-api.sigs.k8s.io/implementations/)。

## 概览

在本指南中，你将：

- 用 kind（Kubernetes in Docker）搭建一个本地 Kubernetes 集群
- 部署 [cloud-provider-kind](https://github.com/kubernetes-sigs/cloud-provider-kind)，它同时提供 LoadBalancer Service 和 Gateway API 控制器
- 创建 Gateway 与 HTTPRoute，把流量路由到一个演示应用
- 在本地测试你的 Gateway API 配置

这套环境非常适合学习、开发和实验 Gateway API 的各种概念。

## 前置条件

开始之前，请确认本地机器上已安装：

- **[Docker](https://docs.docker.com/get-docker/)** —— 运行 kind 和 cloud-provider-kind 所必需
- **[kubectl](https://kubernetes.io/docs/tasks/tools/)** —— Kubernetes 命令行工具
- **[kind](https://kind.sigs.k8s.io/docs/user/quick-start/#installation)** —— Kubernetes in Docker
- **[curl](https://curl.se/)** —— 测试路由所必需

### 创建 kind 集群

运行下面的命令创建一个新的 kind 集群：

```
kind create cluster
```

这会创建一个运行在 Docker 容器里的单节点 Kubernetes 集群。

### 安装 cloud-provider-kind

接下来需要 [cloud-provider-kind](https://github.com/kubernetes-sigs/cloud-provider-kind/)，它为这套环境提供两个关键组件：

- 一个 LoadBalancer 控制器，为 `LoadBalancer` 类型的 Service 分配地址
- 一个实现了 Gateway API 规范的 Gateway API 控制器

它还会自动在你的集群里安装 Gateway API 的 Custom Resource Definition（CRD）。

在创建 kind 集群的同一台主机上，把 cloud-provider-kind 作为 Docker 容器运行：

```
VERSION="$(basename $(curl -s -L -o /dev/null -w '%{url_effective}' https://github.com/kubernetes-sigs/cloud-provider-kind/releases/latest))"
docker run -d --name cloud-provider-kind --rm --network host -v /var/run/docker.sock:/var/run/docker.sock registry.k8s.io/cloud-provider-kind/cloud-controller-manager:${VERSION}
```

**注意：** 在某些系统上，访问 Docker socket 可能需要更高权限。

确认 cloud-provider-kind 正在运行：

```
docker ps --filter name=cloud-provider-kind
```

你应该能看到该容器，且状态为 running。也可以查看日志：

```
docker logs cloud-provider-kind
```

## 试验 Gateway API

集群搭好了，现在可以开始试验 Gateway API 资源了。

cloud-provider-kind 会自动提供一个名为 `cloud-provider-kind` 的 GatewayClass。你将用这个 class 来创建 Gateway。

值得注意的是，kind 并不是云厂商，但项目仍命名为 `cloud-provider-kind`，因为它提供的功能是在模拟一个具备云能力的环境。

> 💡 **译注**：为什么需要一个「假云」才能试 Gateway API？Gateway API 把「谁来真正实现路由」交给 GatewayClass 背后的控制器，而 Gateway 对象本身要求控制器把数据面地址写回 `.status.addresses`。在本地 kind 集群里既没有 LoadBalancer 实现、也没有任何 Gateway 控制器，Gateway 会永远停在 `PROGRAMMED: False`——你能 apply 成功，但流量无处可去。cloud-provider-kind 正是把这两块空缺以「模拟云」的方式补上，所以它才同时提供 LoadBalancer 控制器和 Gateway API 控制器。理解这一点，也就理解了为什么这套环境不能上生产：它只是让状态字段变绿，并没有对应的生产级数据面。

### 部署 Gateway

下面的 manifest 会：

- 创建一个名为 `gateway-infra` 的 namespace
- 部署一个监听 80 端口的 Gateway
- 接受 hostname 匹配 `*.exampledomain.example` 模式的 HTTPRoute
- 允许任意 namespace 的路由挂到这个 Gateway 上。
  **注意**：在真实集群中，建议在 [`allowedRoutes` 的 namespace 选择器](https://gateway-api.sigs.k8s.io/reference/spec/#fromnamespaces)字段上使用 `Same` 或 `Selector` 取值，以限制可挂载的范围。

应用以下 manifest：

```
---
apiVersion: v1
kind: Namespace
metadata:
  name: gateway-infra
---
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: gateway
  namespace: gateway-infra
spec:
  gatewayClassName: cloud-provider-kind
  listeners:
  - name: default
    hostname: "*.exampledomain.example"
    port: 80
    protocol: HTTP
    allowedRoutes:
      namespaces:
        from: All
```

然后验证你的 Gateway 已被正确编程并分配了地址：

```
kubectl get gateway -n gateway-infra gateway
```

期望输出：

```
NAME      CLASS                 ADDRESS      PROGRAMMED   AGE
gateway   cloud-provider-kind   172.18.0.3   True         5m6s
```

`PROGRAMMED` 列应显示 `True`，`ADDRESS` 字段应包含一个 IP 地址。

下图是这类配置里请求从客户端走到 Pod 所经过的对象：

{{< figure src="/images/posts/kubernetes/705-experimenting-gateway-api-with-kind/01-request-path.svg"
    caption="Gateway API 请求链路：curl 通过 --resolve 把域名指向 Gateway 地址，Gateway 按 listener 的 hostname 接收，HTTPRoute 用 parentRefs 跨 namespace 挂载并匹配路径，最后转发到 echo 的 Service 与 Pod。" >}}

### 部署演示应用

接下来部署一个简单的 echo 应用，用来测试你的 Gateway 配置。这个应用会：

- 监听 3000 端口
- 回显请求详情，包括路径、header 和环境变量
- 运行在名为 `demo` 的 namespace 中

应用以下 manifest：

```
apiVersion: v1
kind: Namespace
metadata:
  name: demo
---
apiVersion: v1
kind: Service
metadata:
  labels:
    app.kubernetes.io/name: echo
  name: echo
  namespace: demo
spec:
  ports:
  - name: http
    port: 3000
    protocol: TCP
    targetPort: 3000
  selector:
    app.kubernetes.io/name: echo
  type: ClusterIP
---
apiVersion: apps/v1
kind: Deployment
metadata:
  labels:
    app.kubernetes.io/name: echo
  name: echo
  namespace: demo
spec:
  selector:
    matchLabels:
      app.kubernetes.io/name: echo
  template:
    metadata:
      labels:
        app.kubernetes.io/name: echo
    spec:
      containers:
      - env:
        - name: POD_NAME
          valueFrom:
            fieldRef:
              apiVersion: v1
              fieldPath: metadata.name
        - name: NAMESPACE
          valueFrom:
            fieldRef:
              apiVersion: v1
              fieldPath: metadata.namespace
        image: registry.k8s.io/gateway-api/echo-basic:v20251204-v1.4.1
        name: echo-basic
```

### 创建 HTTPRoute

现在创建一个 HTTPRoute，把流量从 Gateway 路由到 echo 应用。
这个 HTTPRoute 会：

- 响应 hostname `some.exampledomain.example` 的请求
- 把流量路由到 echo 应用
- 挂到 `gateway-infra` namespace 中的 Gateway 上

应用以下 manifest：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: echo
  namespace: demo
spec:
  parentRefs:
  - name: gateway
    namespace: gateway-infra
  hostnames: ["some.exampledomain.example"]
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /
    backendRefs:
    - name: echo
      port: 3000
```

### 测试你的路由

最后一步是用 curl 测试路由。你会向 Gateway 的 IP 地址发起请求，并带上 hostname `some.exampledomain.example`。下面的命令仅适用于 POSIX shell，可能需要按你的环境调整：

```
GW_ADDR=$(kubectl get gateway -n gateway-infra gateway -o jsonpath='{.status.addresses[0].value}')
curl --resolve some.exampledomain.example:80:${GW_ADDR} http://some.exampledomain.example
```

你应该会收到类似下面的 JSON 响应：

```
{
 "path": "/",
 "host": "some.exampledomain.example",
 "method": "GET",
 "proto": "HTTP/1.1",
 "headers": {
  "Accept": [
   "*/*"
  ],
  "User-Agent": [
   "curl/8.15.0"
  ]
 },
 "namespace": "demo",
 "ingress": "",
 "service": "",
 "pod": "echo-dc48d7cf8-vs2df"
}
```

如果看到这个响应，恭喜！你的 Gateway API 配置已经正常工作了。

## 排障

如果事情没有按预期工作，可以通过检查资源状态来排障。

### 检查 Gateway 状态

首先，查看你的 Gateway 资源：

```
kubectl get gateway -n gateway-infra gateway -o yaml
```

查看 `status` 部分的 condition。你的 Gateway 应该有：

- `Accepted: True` —— Gateway 被控制器接受
- `Programmed: True` —— Gateway 配置成功
- `.status.addresses` 中填入一个 IP 地址

### 检查 HTTPRoute 状态

接着查看你的 HTTPRoute：

```
kubectl get httproute -n demo echo -o yaml
```

检查 `status.parents` 部分的 condition。常见问题包括：

- `ResolvedRefs` 为 `False`，原因为 `BackendNotFound`；这意味着后端 Service 不存在或名字写错
- `Accepted` 为 `False`；这意味着路由无法挂到 Gateway 上（检查 namespace 权限或 hostname 匹配）

后端不存在时的错误示例：

```
status:
  parents:
  - conditions:
    - lastTransitionTime: "2026-01-19T17:13:35Z"
      message: backend not found
      observedGeneration: 2
      reason: BackendNotFound
      status: "False"
      type: ResolvedRefs
    controllerName: kind.sigs.k8s.io/gateway-controller
```

### 检查控制器日志

如果资源状态无法揭示问题，查看 cloud-provider-kind 的日志：

```
docker logs -f cloud-provider-kind
```

这会显示 LoadBalancer 控制器和 Gateway API 控制器两边的详细日志。

## 清理

实验结束后，可以清理这些资源：

### 删除 Kubernetes 资源

删除 namespace（其中的所有资源会一并删除）：

```
kubectl delete namespace gateway-infra
kubectl delete namespace demo
```

### 停止 cloud-provider-kind

停止并移除 cloud-provider-kind 容器：

```
docker stop cloud-provider-kind
```

因为容器是用 `--rm` 标志启动的，停止后会被自动移除。

### 删除 kind 集群

最后删除 kind 集群：

```
kind delete cluster
```

## 下一步

既然你已经在本地试验过 Gateway API，就可以开始探索生产可用的实现了：

- **生产部署**：查阅 [Gateway API 实现列表](https://gateway-api.sigs.k8s.io/implementations/)，找到符合你生产需求的控制器
- **继续学习**：浏览 [Gateway API 文档](https://gateway-api.sigs.k8s.io/)，了解 TLS、流量拆分、header 操纵等高级特性
- **进阶路由**：参照 [Gateway API 用户指南](https://gateway-api.sigs.k8s.io/guides/getting-started/)试验基于路径的路由、header 匹配、请求镜像等功能

### 最后一点提醒

这套 *kind* 环境只用于开发和学习。
真实工作负载请始终使用生产级的 Gateway API 实现。

---

## 总结

- **最小可跑组合**：kind 集群 + cloud-provider-kind 容器，就足以让 Gateway API 的 Gateway 拿到地址并 `PROGRAMMED=True`，这是本地演练的最低成本路径。
- **三个对象的职责边界**：GatewayClass 决定由谁实现数据面，Gateway 定义监听端口/hostname/准入，HTTPRoute 定义匹配规则与后端；`parentRefs` 是跨 namespace 挂载的关键字段。
- **验收要看状态而非 apply 结果**：`kubectl apply` 成功不代表生效，必须确认 Gateway 的 `Accepted` / `Programmed` 与 `.status.addresses`，以及 HTTPRoute 的 `status.parents`。
- **两个高频报错**：`ResolvedRefs=False / BackendNotFound` 是后端 Service 名字或 namespace 对不上；`Accepted=False` 是路由挂不上 Gateway，通常是 `allowedRoutes` 的 namespace 限制或 hostname 不匹配。
- **血泪教训**：`from: All` 只是为了让教程能跑通；真实集群必须收窄为 `Same` 或 `Selector`，否则任意 namespace 都能劫持入口流量。
- 一句话：这套环境的价值是让你在 10 分钟内建立 GatewayClass → Gateway → HTTPRoute 的心智模型，而不是拿来承载业务流量。
