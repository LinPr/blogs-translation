# 我们如何在 Cozystack 中为 API 聚合层构建一个动态 Kubernetes API Server

> 原文标题：How we built a dynamic Kubernetes API Server for the API Aggregation Layer in Cozystack
> 原文链接：https://kubernetes.io/blog/2024/11/21/dynamic-kubernetes-api-server-for-cozystack/
> 发布日期：2024-11-21
> 原文作者：Andrei Kvapil（Ænix）

---

## 核心要点

- Cozystack 用 API 聚合层实现了一个扩展 API Server，把 `kind: Postgres`、`kind: Redis`、`kind: Kubernetes` 这类资源**双向透明代理**成 `HelmRelease`，全程不写 controller、不存中间状态。
- 动机之一：Kubernetes RBAC 的 `resourceNames` 对 **list** 动词不生效，无法按名称限制列表；改成「一种 chart 对应一种 kind」后，就能直接用标准 RBAC 管粒度权限。
- 动机之二：不能把 `HelmRelease` 直接暴露给租户（否则可指定任意 chart 与参数），但需要一门「只能部署被允许的服务」的公开 API。
- 实现基于 `sample-apiserver`：给 `RecommendedOptions.Etcd` 传 nil 关掉 etcd，用一个通用 `Application` 类型承载所有 kind，靠 ConfigMap 在运行时动态注册资源类型。
- 反向不推荐的场景很明确：后端不稳定会阻塞 namespace 删除等集群级操作；响应慢会让整个集群变脆。官方文档明确建议这类场景用 CRD + controller。
- 代价同样具体：扩展 API Server 不可用会阻塞 namespace 删除，并且每个 API 请求后都会追加一条 `metrics.k8s.io is unavailable` 之类的告警噪声。

## 导读

大多数「扩展 Kubernetes」的教程到 CRD + controller 就结束了，这篇文章讲的是另一条路：API 聚合层。作者在开源 PaaS 平台 Cozystack 里用聚合层做了一个扩展 API Server，把用户可见的应用类型动态映射到内部的 `HelmRelease`，用一套 ConfigMap 描述「有哪些 kind、对应哪个 chart」，不需要为新应用改代码重新编译。文章前半段是聚合层的适用与不适用场景梳理，后半段是具体的实现路径与踩坑，最后给出上线后的实际效果。如果你正在纠结「该用 CRD 还是聚合层」，这篇的分类标准比官方文档更贴近工程现实。

---

嗨！我是 Andrei Kvapil，在关注 Kubernetes 与云原生工具的社区里你可能更熟悉我的 ID [@kvaps](https://github.com/kvaps)。本文想分享我们是如何在开源 PaaS 平台 Cozystack 中实现自己的扩展 API Server 的。

Kubernetes 强大的可扩展能力确实让我惊叹。你大概已经熟悉[控制器](https://kubernetes.io/docs/concepts/architecture/controller/)（controller）的概念，以及 [kubebuilder](https://book.kubebuilder.io/) 和 [operator-sdk](https://sdk.operatorframework.io/) 这类帮你实现它的框架。概括地说，它们让你可以通过定义自定义资源（CRD）并编写额外的控制器来处理业务逻辑——对这些资源做协调与管理——从而扩展 Kubernetes 集群。这条路有大量文档，网上关于如何开发自己的 operator 的资料非常丰富。

但这并不是[扩展 Kubernetes API](https://kubernetes.io/docs/concepts/extend-kubernetes/#api-extensions) 的唯一方式。对于更复杂的场景，例如实现命令式（imperative）逻辑、管理子资源（subresource）、动态生成响应，Kubernetes API 的*聚合层*（aggregation layer）提供了一个有效的替代方案。通过聚合层，你可以开发一个自定义的扩展 API Server，并把它无缝集成进整个 Kubernetes API 框架。

本文会探讨 API 聚合层、它擅长解决哪类问题、在哪些情况下不那么合适，以及我们如何用这套模型在 Cozystack 中实现了自己的扩展 API Server。

## 什么是 API 聚合层？

先把定义理清楚，避免后面混淆。[API 聚合层](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/apiserver-aggregation/)是 Kubernetes 的一个特性，而扩展 API Server 是聚合层所用 API Server 的一个具体实现。扩展 API Server 与标准 Kubernetes API Server 很像，区别在于它独立运行，并处理你自己的特定资源类型的请求。

所以，聚合层让你可以写自己的扩展 API Server，把它轻松集成进 Kubernetes，并直接处理某个 group 下资源的请求。与 CRD 机制不同，扩展 API 以 APIService 的形式注册到 Kubernetes，告诉 Kubernetes 有一个新的 API Server，并承认它服务某些 API。

你可以执行下面的命令列出所有已注册的 apiservice：

```
kubectl get apiservices.apiregistration.k8s.io
```

一个 APIService 示例：

```
NAME                          	SERVICE                   	AVAILABLE   AGE
v1alpha1.apps.cozystack.io    	cozy-system/cozystack-api 	True    	7h29m
```

一旦 Kubernetes 的 api-server 收到针对 `v1alpha1.apps.cozystack.io` group 下资源的请求，它就会把这些请求全部重定向到我们的扩展 API Server，由后者按我们内置的业务逻辑处理。

下图示意一次请求的完整路径：

![聚合层只做路由：kube-apiserver 依据 APIService 把 apps.cozystack.io 的请求转发给 cozystack-api，扩展侧再翻译成 HelmRelease 交由 FluxCD 落地，自身不保存任何状态。](/images/posts/kubernetes/610-dynamic-kubernetes-api-server-for-cozystack/01-aggregation-routing.svg)

## 何时使用 API 聚合层

API 聚合层有助于解决若干「常规 CRD 机制不够用」的问题，下面逐一拆解。

### 命令式逻辑与子资源

除了常规资源，Kubernetes 还有所谓的子资源（subresource）。

在 Kubernetes 中，子资源是你通过 Kubernetes API 对主资源（如 Pod、Deployment、Service）可以执行的附加动作或操作。它们提供了管理资源特定方面的接口，而不影响整个对象。

一个简单例子是 `status`，它传统上作为独立子资源暴露，可以脱离父对象单独访问。

但除了 `/status`，Kubernetes 中的 Pod 还有 `/exec`、`/portforward`、`/log` 这类子资源。有意思的是，它们并不是 Kubernetes 里常见的声明式资源，而是命令式操作的端点：查看日志、代理连接、在运行中的容器里执行命令等等。

要在自己的 API 上支持这类命令式命令，你需要实现一个扩展 API 和扩展 API Server。以下是一些知名例子：

- **KubeVirt**：一个 Kubernetes 附加组件，扩展其 API 能力以运行传统虚拟机。KubeVirt 中创建的扩展 API Server 处理虚拟机的 `/restart`、`/console`、`/vnc` 等子资源。
- **Knative**：一个扩展 Kubernetes 无服务器计算能力的附加组件，为其资源类型实现了 `/scale` 子资源以支持自动伸缩。

顺便说一下，尽管 Kubernetes 中的子资源逻辑可以是*命令式*的，你仍可以用 Kubernetes 标准 RBAC 模型*声明式*地管理对它们的访问。

例如，下面这种方式可以控制对 Pod 的 `/log` 与 `/exec` 子资源的访问：

```yaml
kind: Role
apiVersion: rbac.authorization.k8s.io/v1
metadata:
  namespace: default
  name: pod-and-pod-logs-reader
rules:
- apiGroups: [""]
  resources: ["pods", "pods/log"]
  verbs: ["get", "list"]
- apiGroups: [""]
  resources: ["pods/exec"]
  verbs: ["create"]
```

### 你不必被 etcd 绑死

通常，Kubernetes API Server 使用 [etcd](https://etcd.io/) 作为后端。但实现自己的 API Server 并不会把你锁死在 etcd 上。如果把服务端状态存在 etcd 里并不合理，你可以把信息存在任何其他系统中并即时生成响应。下面是几个例子：

- [metrics-server](https://github.com/kubernetes-sigs/metrics-server) 是 Kubernetes 的标准扩展，让你查看节点与 Pod 的实时指标。它在自己的 `metrics.k8s.io` API 中定义了替代性的 Pod 与 Node 类型。对这些资源的请求会被翻译为直接从 kubelet 取指标。所以当你运行 `kubectl top node` 或 `kubectl top pod` 时，metrics-server 会实时从 cAdvisor 拉取指标并返回给你。由于信息是实时生成的，只在请求那一刻有意义，因此没有必要存进 etcd。这种做法节省资源。
- 如有需要，你可以使用 etcd 之外的后端，甚至为它实现一套兼容 Kubernetes 的 API。例如你用 Postgres，就可以在 Kubernetes API 中为它的实体建立透明表示——数据库、用户、授权这些 Postgres 内部概念会成为普通的 Kubernetes 资源，由你的扩展 API Server 提供。你可以用 `kubectl` 或任何兼容 Kubernetes 的工具管理它们。与「用自定义资源加协调方法实现业务逻辑」的控制器不同，扩展 API Server 免去了为每种 kind 单独写控制器的需要，这也意味着你不必在 Kubernetes API 与后端之间同步状态。

### 一次性资源

- Kubernetes 有一个特殊的 API，用于向用户提供其权限信息，通过 SelfSubjectAccessReview API 实现。这类资源有个不寻常之处：你不能用 **get** 或 **list** 动词查看它们，只能用 **create** 动词创建，然后拿到「此刻你能访问什么」的输出。

  如果你直接执行 `kubectl get selfsubjectaccessreviews`，只会得到这样的错误：

  ```
  Error from server (MethodNotAllowed): the server does not allow this method on the requested resource
  ```

  原因在于 Kubernetes API Server 根本不支持与这类资源的其他交互方式（你只能 CREATE 它们）。

  SelfSubjectAccessReview API 支持如下命令：

  ```
  kubectl auth can-i create deployments --namespace dev
  ```

  运行上面的命令时，`kubectl` 会通过 Kubernetes API 创建一个 SelfSubjectAccessReview。这让 Kubernetes 能获取你的用户可能拥有的权限列表，然后实时生成针对你请求的个性化响应。这套逻辑与「资源只是存在 etcd 里」的场景完全不同。
- 类似地，在 KubeVirt 的 [CDI（Containerized Data Importer）](https://github.com/kubevirt/containerized-data-importer)扩展中，允许用 `virtctl` 工具从本地机器上传文件到 PVC，但上传过程开始前需要一个特殊 token。这个 token 通过 Kubernetes API 创建一个 UploadTokenRequest 资源来生成。Kubernetes 把所有 UploadTokenRequest 的创建请求路由（代理）到 CDI 扩展 API Server，由它生成并返回 token。

### 完全掌控转换、校验与输出格式

- 你自己的 API Server 可以拥有原生 Kubernetes API Server 的全部能力。你在其中创建的资源可以在服务端立即校验，无需额外的 webhook。虽然 CRD 也支持用 [Common Expression Language（CEL）](https://kubernetes.io/docs/reference/using-api/cel/)做声明式校验，并支持 [ValidatingAdmissionPolicies](https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/) 而无需 webhook，但自定义 API Server 在需要时可以承载更复杂、更贴合业务的校验逻辑。

  Kubernetes 允许你为每种资源类型提供多个 API 版本，传统上是 `v1alpha1`、`v1beta1` 和 `v1`。其中只有一个版本能被指定为存储版本，所有发往其他版本的请求都必须自动转换成存储版本。在 CRD 中，这套机制由 conversion webhook 实现；而在扩展 API Server 中，你可以实现自己的转换机制，可以选择混用不同的存储版本（一个对象可能序列化为 `v1`，另一个序列化为 `v2`），也可以依赖外部后端 API。
- 直接实现 Kubernetes API 让你可以任意格式化表格输出，而不必遵循 CRD 中 `additionalPrinterColumns` 的逻辑。你可以写自己的格式化器，决定表格输出与其中自定义字段的样子。举例来说，使用 `additionalPrinterColumns` 时，你只能按 JSONPath 逻辑显示字段值；而在你自己的 API Server 里，你可以即时生成并插入值，按自己的意愿格式化表格输出。

### 动态注册资源

- 由扩展 API Server 提供的资源不需要预先注册为 CRD。一旦你的扩展 API Server 通过 APIService 注册完成，Kubernetes 就会开始轮询它以发现它可以提供的 API 与资源。收到发现响应后，Kubernetes API Server 会自动为该 API group 注册所有可用类型。虽然这不算常见做法，但你可以实现逻辑，把需要的资源类型动态注册进 Kubernetes 集群。

> 💡 **译注**：为什么是聚合层而不是 CRD？关键差别不在「能不能存对象」，而在「请求路径上谁说了算」。CRD 把对象交给 kube-apiserver 存储，你的逻辑只能挂在 admission webhook 与 controller 这两个被动位置：webhook 只能看单个对象的变更，controller 只能在事后补偿。聚合层则是把整条请求路径（含 list、watch、子资源、表格输出、发现机制）让给你自己实现，因此你可以让 `list` 返回根本不存在于 etcd 的对象，或者让一个对象在两种 kind 之间双向透明。代价也很直接：这条路径上的可用性和延迟从此由你负责。

## 何时不要使用 API 聚合层

有一些反模式，此时不建议使用 API 聚合层，我们逐条看一下。

### 后端不稳定

如果你的 API Server 因为后端不可用或其他原因停止响应，可能会阻塞 Kubernetes 的某些功能。例如删除 namespace 时，Kubernetes 会等待你的 API Server 响应，以确认是否还有残留资源。如果响应不来，namespace 删除就会被阻塞。

另外，你可能遇到过[这种情况](https://github.com/kedacore/keda/issues/4224)：metrics-server 不可用时，每个 API 请求（即使与指标无关）之后 stderr 都会多出一条消息，提示 `metrics.k8s.io` 不可用。这是另一个例子，说明当处理请求的 api-server 不可用时，使用 API 聚合层会带来问题。

### 请求缓慢

如果你无法保证对用户请求的即时响应，最好考虑使用 CustomResourceDefinition 加控制器，否则可能让集群变得更不稳定。许多项目只为有限的一组资源实现扩展 API Server，特别是为了命令式逻辑和子资源。官方 Kubernetes 文档也[提到](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/apiserver-aggregation/#response-latency)了这条建议。

## 为什么 Cozystack 需要它

回顾一下，我们正在开发开源 PaaS 平台 [Cozystack](https://cozystack.io/)，它也可以作为构建自有私有云的框架使用。因此，能否轻松扩展平台对我们至关重要。

Cozystack 构建在 [FluxCD](https://fluxcd.io/) 之上。每个应用都被打包成自己的 Helm chart，可直接部署到租户命名空间。在平台上部署任何应用，都是通过创建 HelmRelease 资源、指定 chart 名称和应用参数完成的，其余逻辑由 FluxCD 处理。这个模式让我们可以轻松用新应用扩展平台，也让新应用只需打包成相应的 Helm chart 即可被创建。

于是，在我们的平台里一切都配置为 HelmRelease 资源。但我们遇到了两个问题：RBAC 模型的限制，以及对公开 API 的需求。下面展开。

### RBAC 模型的限制

Kubernetes 中广泛使用的 RBAC 系统不允许基于标签或 spec 中的特定字段，来限制对同类资源列表的访问。创建 role 时，你只能通过在 `resourceNames` 中指定具体资源名来限制对同类资源的访问。对 **get** 或 **update** 这类动词这能生效；但用 **list** 动词配合 `resourceNames` 过滤则不行。也就是说，你可以限制按 kind 列举某些资源，但无法按名称限制。

- Kubernetes 有一个特殊的 API，用于向用户提供其权限信息，通过 SelfSubjectAccessReview API 实现。这类资源有个不寻常之处：你不能用 **get** 或 **list** 动词查看它们，只能用 **create** 动词创建，然后拿到「此刻你能访问什么」的输出。

于是我们决定引入新的资源类型，其名称取自它们所使用的 Helm chart，并在扩展 API Server 运行时动态生成可用 kind 的列表。这样我们就能复用 Kubernetes 标准 RBAC 模型来管理对特定资源类型的访问。

### 需要公开 API

由于平台提供部署各种托管服务的能力，我们希望为平台 API 组织公开访问。然而我们不能允许用户直接操作 HelmRelease 这类资源，因为那会让他们为要部署的 Helm chart 指定任意名称和参数，可能危及整个系统。

我们希望给用户的能力是：只要创建 kind 对应的资源，就能部署某个特定服务。这个资源的类型名应与它所部署的 chart 同名，例如：

- `kind: Kubernetes` → `chart: kubernetes`
- `kind: Postgres` → `chart: postgres`
- `kind: Redis` → `chart: redis`
- `kind: VirtualMachine` → `chart: virtual-machine`

此外，我们不希望每加一个新 chart，就得往 codegen 里加一个新类型并重新编译扩展 API Server 才能开始服务。schema 更新应当动态完成，或者由管理员通过 ConfigMap 提供。

### 双向转换

目前我们已有集成和 dashboard 在继续使用 HelmRelease 资源。在这个阶段，我们不想失去支持这套 API 的能力。考虑到我们只是把一种资源翻译成另一种，支持得以保持，而且两个方向都可用：你创建一个 HelmRelease，会得到一个 Kubernetes 自定义资源；你创建一个 Kubernetes 自定义资源，它也同样以 HelmRelease 的形式可用。

我们没有任何额外的控制器在这些资源之间同步状态。所有对扩展 API Server 中资源的请求都被透明代理到 HelmRelease，反之亦然。这消除了中间状态，也免去了编写控制器与同步逻辑的必要。

![同一份数据的两副面孔：对外暴露按 chart 命名的 Application，对内仍是 FluxCD 消费的 HelmRelease，转换发生在请求路径上，因此没有中间态与同步延迟。](/images/posts/kubernetes/610-dynamic-kubernetes-api-server-for-cozystack/02-two-way-conversion.svg)

## 实现

要实现聚合 API，可以考虑从以下项目入手：

- [apiserver-builder](https://github.com/kubernetes-sigs/apiserver-builder-alpha)：目前处于 alpha，已两年未更新。它像 kubebuilder 一样提供创建扩展 API Server 的框架，让你按步骤创建项目结构并生成资源代码。
- [sample-apiserver](https://github.com/kubernetes/sample-apiserver)：一个基于官方 Kubernetes 库实现的现成 API Server 示例，可以作为项目的基础。

出于实际考虑，我们选择了第二个项目。以下是我们需要做的事：

### 禁用 etcd 支持

在我们的场景中不需要它，因为所有资源都直接存在 Kubernetes API 里。

你可以通过给 `RecommendedOptions.Etcd` 传 nil 来禁用 etcd 相关选项：

- [禁用 etcd 选项](https://github.com/aenix-io/cozystack/blob/003edf8cf0a419bd67cd822d61ff806db49e7026/pkg/cmd/server/start.go#L70)

### 生成通用资源 kind

我们把它命名为 Application，样子如下：

- [Application 类型定义](https://github.com/aenix-io/cozystack/blob/003edf8cf0a419bd67cd822d61ff806db49e7026/pkg/apis/apps/v1alpha1/types.go)

这是一个用于任意应用类型的通用类型，对所有 chart 来说处理逻辑都一样。

### 配置加载

由于我们希望用配置文件来配置扩展 API Server，我们在 Go 中定义了配置结构：

- [Config 类型定义](https://github.com/aenix-io/cozystack/blob/003edf8cf0a419bd67cd822d61ff806db49e7026/pkg/config/config.go)

我们还修改了资源注册逻辑，让我们创建的资源以不同 `Kind` 值注册进 scheme：

- [动态资源注册](https://github.com/aenix-io/cozystack/blob/003edf8cf0a419bd67cd822d61ff806db49e7026/pkg/apis/apps/v1alpha1/register.go#L63-L77)

最终我们得到一份配置，可以在其中传入所有可能的类型，并指定它们应映射到什么：

- [ConfigMap 示例](https://github.com/aenix-io/cozystack/blob/003edf8cf0a419bd67cd822d61ff806db49e7026/packages/system/cozystack-api/templates/configmap.yaml)

### 实现自己的 registry

为了不把状态存在 etcd，而是直接翻译成 Kubernetes 的 HelmRelease 资源（以及反向），我们编写了从 Application 到 HelmRelease、以及从 HelmRelease 到 Application 的转换函数：

- [转换函数](https://github.com/aenix-io/cozystack/blob/003edf8cf0a419bd67cd822d61ff806db49e7026/pkg/registry/apps/application/rest.go#L920-L991)

我们实现了按 chart 名称、`sourceRef` 以及 HelmRelease 名称前缀过滤资源的逻辑：

- [过滤函数](https://github.com/aenix-io/cozystack/blob/003edf8cf0a419bd67cd822d61ff806db49e7026/pkg/registry/apps/application/rest.go#L747-L784)

然后借助这套逻辑，我们实现了 `Get()`、`Delete()`、`List()`、`Create()` 方法。

完整示例见这里：

- [Registry 实现](https://github.com/aenix-io/cozystack/blob/003edf8cf0a419bd67cd822d61ff806db49e7026/pkg/registry/apps/application/rest.go)

在每个方法的末尾，我们设置正确的 `Kind` 并返回 `unstructured.Unstructured{}` 对象，以便 Kubernetes 正确序列化该对象。否则它总是会被序列化成 `kind: Application`，而这不是我们想要的。

## 我们得到了什么？

在 Cozystack 中，ConfigMap 里的所有类型现在都原样出现在 Kubernetes 中：

```
kubectl api-resources | grep cozystack
```

```
buckets                   apps.cozystack.io/v1alpha1      true        Bucket
clickhouses               apps.cozystack.io/v1alpha1      true        ClickHouse
etcds                     apps.cozystack.io/v1alpha1      true        Etcd
ferretdb                  apps.cozystack.io/v1alpha1      true        FerretDB
httpcaches                apps.cozystack.io/v1alpha1      true        HTTPCache
ingresses                 apps.cozystack.io/v1alpha1      true        Ingress
kafkas                    apps.cozystack.io/v1alpha1      true        Kafka
kuberneteses              apps.cozystack.io/v1alpha1      true        Kubernetes
monitorings               apps.cozystack.io/v1alpha1      true        Monitoring
mysqls                    apps.cozystack.io/v1alpha1      true        MySQL
natses                    apps.cozystack.io/v1alpha1      true        NATS
postgreses                apps.cozystack.io/v1alpha1      true        Postgres
rabbitmqs                 apps.cozystack.io/v1alpha1      true        RabbitMQ
redises                   apps.cozystack.io/v1alpha1      true        Redis
seaweedfses               apps.cozystack.io/v1alpha1      true        SeaweedFS
tcpbalancers              apps.cozystack.io/v1alpha1      true        TCPBalancer
tenants                   apps.cozystack.io/v1alpha1      true        Tenant
virtualmachines           apps.cozystack.io/v1alpha1      true        VirtualMachine
vmdisks                   apps.cozystack.io/v1alpha1      true        VMDisk
vminstances               apps.cozystack.io/v1alpha1      true        VMInstance
vpns                      apps.cozystack.io/v1alpha1      true        VPN
```

我们可以像操作普通 Kubernetes 资源一样操作它们。

列出 S3 Bucket：

```
kubectl get buckets.apps.cozystack.io -n tenant-kvaps
```

输出示例：

```
NAME         READY   AGE    VERSION
foo          True    22h    0.1.0
testaasd     True    27h    0.1.0
```

列出 Kubernetes 集群：

```
kubectl get kuberneteses.apps.cozystack.io -n tenant-kvaps
```

输出示例：

```
NAME     READY   AGE    VERSION
abc      False   19h    0.14.0
asdte    True    22h    0.13.0
```

列出虚拟机磁盘：

```
kubectl get vmdisks.apps.cozystack.io -n tenant-kvaps
```

输出示例：

```
NAME               READY   AGE    VERSION
docker             True    21d    0.1.0
test               True    18d    0.1.0
win2k25-iso        True    21d    0.1.0
win2k25-system     True    21d    0.1.0
```

列出虚拟机实例：

```
kubectl get vminstances.apps.cozystack.io -n tenant-kvaps
```

输出示例：

```
NAME        READY   AGE    VERSION
docker      True    21d    0.1.0
test        True    18d    0.1.0
win2k25     True    20d    0.1.0
```

我们可以创建、修改、删除其中每一个，对它们的任何操作都会被翻译成 HelmRelease 资源，同时应用资源结构与名称前缀。

查看所有相关的 Helm release：

```
kubectl get helmreleases -n tenant-kvaps -l cozystack.io/ui
```

输出示例：

```
NAME                     AGE    READY
bucket-foo               22h    True
bucket-testaasd          27h    True
kubernetes-abc           19h    False
kubernetes-asdte         22h    True
redis-test               18d    True
redis-yttt               12d    True
vm-disk-docker           21d    True
vm-disk-test             18d    True
vm-disk-win2k25-iso      21d    True
vm-disk-win2k25-system   21d    True
vm-instance-docker       21d    True
vm-instance-test         18d    True
vm-instance-win2k25      20d    True
```

## 下一步

我们不打算止步于此。未来计划增加新特性：

- 基于直接从 Helm chart 生成的 OpenAPI spec 增加校验。
- 开发一个控制器，从已部署的 release 中收集 release notes，并向用户展示特定服务的访问信息。
- 改造 dashboard，使其直接与新 API 交互。

## 结论

API 聚合层为我们提供了一个灵活的机制，通过动态注册资源并即时转换，快速高效地解决了我们的问题。最终，它让我们的平台在无需为每个新资源编写代码的前提下变得更加灵活、更易扩展。

你可以在开源 PaaS 平台 Cozystack 中亲自试用这套 API，从 [v0.18 版本](https://github.com/aenix-io/cozystack/releases/tag/v0.18.0)开始即可。

---

## 总结

- **判断标准是「请求路径归谁」**：只需要存对象、写协调逻辑，用 CRD + controller；需要命令式动作、子资源、动态发现、自定义表格输出、或者「按名称做 RBAC 粒度」，才轮到聚合层。
- **聚合层最大的收益是省掉控制器**：Cozystack 没有为 21 种 kind 各写一个 controller，只在 `Get` / `List` / `Create` / `Delete` 里做双向翻译，因此也没有中间态和同步延迟。
- **最大的代价是把可用性绑到自己身上**：namespace 删除会等你的 API Server 回应，慢请求会拖累整个集群，所以官方明确建议对后端不稳或延迟不可控的场景退回到 CRD。
- **实现要点只有三条**：给 `RecommendedOptions.Etcd` 传 nil、用通用 `Application` 类型承载所有 kind、注册时按 ConfigMap 动态改写 `Kind`；返回前记得设好 `Kind`，否则一律序列化成 `Application`。
- **这个模式适合「平台所有者」而不是「平台使用者」**：它解决的是「如何给租户一门受控的白名单 API」，如果你的需求只是给集群加几个字段，CRD 永远是成本更低的选项。

一句话概括：CRD 是给集群加对象，聚合层是给集群加 API——后者能力更强，也更需要你对自己的可用性负责。
