# 介绍 client-go 第 6 版：对齐 Kubernetes 1.9 的官方 Go 客户端

> 原文标题：Introducing client-go version 6
> 原文链接：https://kubernetes.io/blog/2018/01/introducing-client-go-version-6/
> 发布日期：2018-01-12

---

## 核心要点

- client-go v6 是随 **Kubernetes 1.9** 发布的版本，语义化标签从 5.x 跨到 6.0.0，配套的 k8s.io/api、k8s.io/apimachinery、k8s.io/apiextensions-apiserver 必须一起对齐到 `release-1.9` / `kubernetes-1.9.0`。
- 工作负载对象（Deployment、DaemonSet、ReplicaSet、StatefulSet）在 1.9 升入 `apps/v1`，客户端要改用 `k8s.io/api/apps/v1` 与 `Clientset.AppsV1()`。
- Admission Webhook 注册升为 `admissionregistration.k8s.io/v1beta1`，旧的 `ExternalAdmissionHookConfiguration` 被拆成互不兼容的 `ValidatingWebhookConfiguration` 与 `MutatingWebhookConfiguration`，发给 webhook 的对象也变成带版本的。
- CRD 的 pre-persistence schema 校验从 alpha 升为 beta 并**默认开启**，用 OpenAPI v3 schema 就能在 API server 侧挡掉非法字段。
- 新增 `NewFilteredSharedInformerFactory`（按 namespace / label 过滤 ListWatch）与多态 scale client（把各 API group 的 `/scale` 统一成 `autoscaling/v1.Scale`）。
- `Scheme.Copy()` 被类型安全的 `DeepCopy()` 取代，调用方不再需要强制类型断言，也不再需要错误处理。

## 导读

client-go 是 Kubernetes 官方 Go 客户端，kubectl、各种 operator 和上层平台都构建在它之上，但它的版本节奏长期跟着 Kubernetes 主版本走，升级时的 API 迁移成本让第三方消费者颇为头疼。这篇 v6 发布说明做的正是「把 breaking change 讲清楚」，逐条列出 1.9 带来的 API group 调整、CRD 校验、命名空间 informer、多态 scale client、DeepCopy 与代码生成，最后给出用 dep/godep 升级的具体 manifest 改动。读完你能判断自己的项目该不该升、要改哪几行 import、以及 vendoring 为什么会踩坑。

---

Kubernetes API server [暴露 REST 接口](https://blog.openshift.com/tag/api-server/)，任何客户端都能消费。[client-go](https://github.com/kubernetes/client-go) 是 Go 语言的官方客户端库。它不仅被 Kubernetes 自身内部使用（例如 kubectl 内部就是它），也被[大量外部消费者](https://github.com/search?q=k8s.io%2Fclient-go&type=Code&utf8=%E2%9C%93)使用：像 [etcd-operator](https://github.com/coreos/etcd-operator)、[prometheus-operator](https://github.com/coreos/prometheus-operator) 这样的 operator，像 [KubeLess](https://github.com/kubeless/kubeless)、[OpenShift](https://openshift.io/) 这样的上层框架，以及更多其他项目。

client-go 的第 6 版增加了对 Kubernetes 1.9 的支持，从而可以访问 Kubernetes 的最新特性。[changelog](https://github.com/kubernetes/client-go/blob/master/CHANGELOG.md) 里记录了全部细节，本文只挑最值得注意的改动，并指导如何从第 5 版升级。

本文是一系列「让 client-go 更容易被第三方消费者使用」的努力之一。这项降低使用门槛的工作由多家公司的许多人共同推进，大家聚集在 [Kubernetes Slack](http://slack.k8s.io/) 的 #client-go-docs 频道里。我们很乐意听到反馈和进一步改进的想法，当然也欢迎任何愿意贡献的人。

## API group 变更

以下 API group 提升是 Kubernetes 1.9 的一部分：

- 工作负载对象（Deployment、DaemonSet、ReplicaSet 和 StatefulSet）已在 Kubernetes 1.9 中[提升到 apps/v1 API group](https://kubernetes.io/docs/reference/workloads-18-19/)。client-go 跟随这一迁移，开发者只需导入 `k8s.io/api/apps/v1` 包（而不是 `k8s.io/api/apps/v1beta1`），并使用 `Clientset.AppsV1()` 即可用上最新版本。
- Admission Webhook 注册在 Kubernetes 1.9 中提升到 `admissionregistration.k8s.io/v1beta1` API group。原先的 `ExternalAdmissionHookConfiguration` 类型被替换为互不兼容的 `ValidatingWebhookConfiguration` 和 `MutatingWebhookConfiguration`。此外，`admission.k8s.io` 中 webhook 准入的 payload 类型 `AdmissionReview` 也提升到了 v1beta1。注意现在传给 webhook 的是带版本的对象。细节请参考 admission webhook [文档](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#admission-webhooks)。

## CustomResource 的校验

在 Kubernetes 1.8 中我们以 alpha 特性引入了 CustomResourceDefinition（CRD）的[持久化前 schema 校验](https://kubernetes.io/docs/tasks/access-kubernetes-api/extend-api-custom-resource-definitions/#validation)。到 1.9，该特性升为 beta 并将默认启用。作为 client-go 用户，你可以在 `k8s.io/apiextensions-apiserver/pkg/apis/apiextensions/v1beta1` 找到这些 API 类型。

[OpenAPI v3 schema](https://github.com/OAI/OpenAPI-Specification/blob/master/versions/3.0.0.md#schemaObject) 可以这样定义在 CRD spec 里：

```yaml
apiVersion: apiextensions.k8s.io/v1beta1
kind: CustomResourceDefinition
metadata: ...
spec:
  ...
  validation:
    openAPIV3Schema:
      properties:
        spec:
          properties:
            version:
                type: string
                enum:
                - "v1.0.0"
                - "v1.0.1"
            replicas:
                type: integer
                minimum: 1
                maximum: 10
```

上面这个 CRD 中的 schema 会对实例施加如下校验：

1. `spec.version` 必须是字符串，且必须是 “v1.0.0” 或 “v1.0.1” 之一。
2. `spec.replicas` 必须是整数，最小值为 1，最大值为 10。

若 CustomResource 的 `spec.version` 取值非法（v1.0.2）、`spec.replicas` 也非法（15），它会被拒绝：

```yaml
apiVersion: mygroup.example.com/v1
kind: App
metadata:
  name: example-app
spec:
  version: "v1.0.2"
  replicas: 15
```

```
$ kubectl create -f app.yaml

The App "example-app" is invalid: []: Invalid value: map[string]interface {}{"apiVersion":"mygroup.example.com/v1", "kind":"App", "metadata":map[string]interface {}{"creationTimestamp":"2017-08-31T20:52:54Z", "uid":"5c674651-8e8e-11e7-86ad-f0761cb232d1", "clusterName":"", "name":"example-app", "namespace":"default", "deletionTimestamp":interface {}(nil), "deletionGracePeriodSeconds":(*int64)(nil)}, "spec":map[string]interface {}{"replicas":15, "version":"v1.0.2"}}:
validation failure list:
spec.replicas in body should be less than or equal to 10
spec.version in body should be one of [v1.0.0 v1.0.1]
```

注意，借助 [Admission Webhook](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#admission-webhooks)，Kubernetes 1.9 还提供了另一个 beta 特性，可在对象被创建或更新之前做校验。从 1.9 开始，这些 webhook 还允许修改对象（例如设置默认值或注入值）。当然，webhook 对 CRD 同样适用。此外，webhook 可以用来实现那些难以用 CRD 校验表达的校验逻辑。但要注意 webhook 的实现难度高于 CRD 校验，所以很多场景下 CRD 校验才是合适的工具。

## 创建按命名空间过滤的 informer

控制器经常只处理某个命名空间里的对象，或者只处理带特定 label 的对象。informer [现在允许](https://github.com/kubernetes/kubernetes/pull/54660)你调整用于向 API server list 和 watch 对象的 `ListOptions`。通过把 `IncludeUninitialized` 设为 true，可以让未初始化的对象（供 [initializer](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#what-are-initializers) 消费）也可见。所有这些都可以用 shared informer 的新构造函数 `NewFilteredSharedInformerFactory` 完成：

```go
import "k8s.io/client-go/informers"
...
sharedInformers := informers.NewFilteredSharedInformerFactory(
    client,
    30*time.Minute,
    "some-namespace",
    func(opt *metav1.ListOptions) {
        opt.LabelSelector = "foo=bar"
    },
)
```

注意，对应的 lister 只会知道那些匹配该命名空间与给定 `ListOptions` 的对象。同样要记住，对 client 发起的 List 或 Watch 调用也受相同限制。

cert-manager 的这段[生产代码示例](https://github.com/jetstack/cert-manager/blob/b978faa28c9f0fb0414b5d7293fab7bde65bde76/cmd/controller/app/controller.go#L123)演示了命名空间 informer 在真实代码中的用法。

## 多态 scale client

从历史上看，只有 extensions API group 里的类型才能配合自动生成的 Scale 客户端使用。此外，不同 API group 的 `/scale` 子资源使用各自的 Scale 类型。为解决这些问题，`k8s.io/client-go/scale` 提供了[多态 scale client](https://github.com/kubernetes/client-go/tree/master/scale)，以统一的方式对处在不同 API group 中的不同资源做扩缩容：

```go
import (
    apimeta "k8s.io/apimachinery/pkg/api/meta"

    discocache "k8s.io/client-go/discovery/cached"
    "k8s.io/client-go/discovery"
    "k8s.io/client-go/dynamic"
    "k8s.io/client-go/scale"
)

...

cachedDiscovery := discocache.NewMemCacheClient(client.Discovery())
restMapper := discovery.NewDeferredDiscoveryRESTMapper(
    cachedDiscovery,
    apimeta.InterfacesForUnstructured,
)
scaleKindResolver := scale.NewDiscoveryScaleKindResolver(
    client.Discovery(),
)
scaleClient, err := scale.NewForConfig(
    client, restMapper,
    dynamic.LegacyAPIPathResolverFunc,
    scaleKindResolver,
)
scale, err := scaleClient.Scales("default").Get(groupResource, "foo")
```

返回的 scale 对象是通用的，以 `autoscaling/v1.Scale` 对象的形式暴露。它由内部 Scale 类型支撑，并定义了与所有支持扩缩容的 API group 中那些特殊 Scale 类型之间的相互转换。我们计划[在 1.10 中把它扩展到 CustomResource](https://github.com/kubernetes/kubernetes/pull/55168)。

如果你正在实现 `/scale` 子资源的支持，我们建议你暴露 `autoscaling/v1.Scale` 对象。

## 类型安全的 DeepCopy

以往要深拷贝一个对象，必须调用 `Scheme.Copy(Object)`，其显著缺点是丢失类型安全。client-go 第 5 版里典型的一段代码需要做强类型转换：

```go
newObj, err := runtime.NewScheme().Copy(node)
if err != nil {
    return fmt.Errorf("failed to copy node %v: %s", node, err)
}
newNode, ok := newObj.(*v1.Node)
if !ok {
    return fmt.Errorf("failed to type-assert node %v", newObj)
}
```

得益于 [k8s.io/code-generator](https://github.com/kubernetes/code-generator)，`Copy` 现在被替换为挂在每个对象上的类型安全方法 `DeepCopy`，让代码在行数和 API 出错面上都大幅简化：

```go
newNode := node.DeepCopy()
```

不需要任何错误处理：这个调用永远不会失败。当且仅当 node 为 nil 时，`DeepCopy()` 才返回 nil。

要拷贝 `runtime.Object`，`runtime.Object` 接口里还额外提供了 `DeepCopyObject()` 方法。

旧方法已被彻底移除，客户端需要相应地更新自己的拷贝调用。

## 代码生成与 CustomResource

我们不再鼓励用 client-go 的 dynamic client 访问 CustomResource，这种做法已被 [k8s.io/code-generator](https://github.com/kubernetes/code-generator) 生成器产出的类型安全代码取代。想了解如何配合 client-go 使用代码生成，可以看 Open Shift 博客上的[深入解析](https://blog.openshift.com/kubernetes-deep-dive-code-generation-customresources/)。

### 注释块

现在你可以把 tag 放在紧邻类型或函数上方的注释块里，或者放在其上第二个注释块里。这两个注释块之间不再有区别。这在过去是[使用生成器时出现隐蔽错误](https://github.com/kubernetes/kubernetes/issues/53893)的一个来源：

```go
// second block above
// +k8s:some-tag

// first block above
// +k8s:another-tag
type Foo struct {}
```

### 自定义客户端方法

现在你可以用扩展的 tag 定义来创建自定义 verb。这让你可以超出 HTTP 已定义的 verb 范围，为更高程度的定制打开了大门。

例如下面这个注释块会生成方法 `UpdateScale(s *autoscaling.Scale) (*autoscaling.Scale, error)`：

```go
// genclient:method=UpdateScale,verb=update,subresource=scale,input=k8s.io/kubernetes/pkg/apis/autoscaling.Scale,result=k8s.io/kubernetes/pkg/apis/autoscaling.Scale
```

### 解决 Golang 命名冲突

在更复杂的 API group 中，Kind、group 名、Go 包名和 Go group 别名之间有可能发生冲突。在 1.9 之前这没被正确处理。下面这些 tag 可以解决命名冲突，并让生成的代码更整洁：

```go
// +groupName=example2.example.com
// +groupGoName=SecondExample
```

它们通常[放在 API 包的 doc.go 文件里](https://github.com/kubernetes/code-generator/blob/release-1.9/_examples/crd/apis/example2/v1/doc.go#L18)。第一个被用作通过 HTTP 以 RESTful 方式与 API server 通话时的 CustomResource group 名。第二个用在生成的 Golang 代码里（例如 clientset 中）访问该 group version：

```go
clientset.SecondExampleV1()
```

Go 包名里终于可以有点了。在本节的例子中，你会把 `groupName` 那段放进项目的 `pkg/apis/example2.example.com` 目录。

## 示例项目

Kubernetes 1.9 包含了若干示例项目，可以作为你自己项目的蓝本：

- [k8s.io/sample-apiserver](https://github.com/kubernetes/sample-apiserver) 是一个简单的用户自建 API server，通过 [API 聚合](https://kubernetes.io/docs/concepts/api-extension/apiserver-aggregation/) 集成进集群。
- [k8s.io/sample-controller](https://github.com/kubernetes/sample-controller) 是一个功能完整的[控制器](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-api-machinery/controllers.md)（也叫 operator），带有 shared informer 和 workqueue，用于处理被创建、变更或删除的对象。它基于 CustomResourceDefinition，并使用 [k8s.io/code-generator](https://github.com/kubernetes/code-generator) 生成 deepcopy 函数、类型化 clientset、informer 和 lister。

## Vendoring

为了从上一个版本 5 升级到 client-go 版本 6，库本身以及某些第三方依赖都必须更新。以前这个过程很繁琐，因为各版本之间大量代码在既有包布局内被重构或搬迁。幸运的是，最新版本中需要搬动的代码少得多，这应该能减轻大多数用户的升级负担。

### 已发布仓库的状态

过去 [k8s.io/client-go](https://github.com/kubernetes/client-go)、[k8s.io/api](https://github.com/kubernetes/api) 和 [k8s.io/apimachinery](https://github.com/kubernetes/apimachinery) 的更新频率很低。Tag（例如 v4.0.0）往往在 Kubernetes 发布之后很久才被打上。随着 1.9 发布，我们恢复了运行一个 nightly bot，在人工打 tag 之前就为公众消费更新所有这些仓库。涉及的 branch 包括：

- master
- release-1.8 / release-5.0
- release-1.9 / release-6.0

Kubernetes 的 tag（例如 v1.9.1-beta1）也会自动应用到已发布的仓库上，并加上 `kubernetes-` 前缀（例如 `kubernetes-1.9.1-beta1`）。

这些 tag 的测试覆盖有限，但可以被 client-go 及其他库的早期采用者使用。此外，它们有助于 vendor 正确版本的 [k8s.io/api](https://github.com/kubernetes/api) 和 [k8s.io/apimachinery](https://github.com/kubernetes/apimachinery)。注意我们只在 [k8s.io/client-go](https://github.com/kubernetes/client-go) 上创建类似 v6.0.3 的语义化版本 tag。k8s.io/api 和 k8s.io/apimachinery 对应的 tag 是 `kubernetes-1.9.3`。

还要注意，只有这些 tag 才对应经过测试的 Kubernetes 发布版本。如果你依赖 release branch（例如 release-1.9），你的客户端就跑在未发布的 Kubernetes 代码上。

下图示意这次升级需要对齐的三套标识与四个仓库：

![client-go v6 的版本对齐：api / apimachinery / apiextensions-apiserver 用 kubernetes-1.9.0 标签，client-go 用语义化版本 v6.0.0，三者的 release-1.9 分支是同一套代码的另一种引用方式。](/images/posts/kubernetes/191-introducing-client-go-version-6/01-version-alignment.svg)

> 💡 **译注**：这里说的正是 client-go 长期让使用者困惑的版本号问题——同一个「版本」在不同仓库里有三套标识：client-go 用语义化版本（v6.0.x），api / apimachinery 用 `kubernetes-1.9.x`，分支则叫 `release-1.9`。之所以必须严格对齐，是因为这几个库共享同一套 Go 类型定义与 `runtime.Scheme` 注册逻辑，只要版本错配，编译期就会出现「类型相同但包路径不同」的诡异报错，运行期则可能遇到 scheme 注册冲突。所以原文反复强调「只有 tag 对应已测试的发布」、「release 分支等于未发布代码」，这是在告诉你：想要可复现，就锁 tag，不要锁分支。

### client-go 的 vendoring 状态

一般来说，要 vendor 哪些依赖是自动生成并写入 `Godeps/Godeps.json` 的。只有那里列出的 revision 是经过测试的。这意味着我们尤其不会、也无法针对依赖的 master 分支来测试代码库。根据你使用的 vendoring 工具不同，情况如下：

- [godep](https://github.com/tools/godep) 会在你的 GOPATH 中从 k8s.io/client-go 运行 `godep restore` 来读取 `Godeps/Godeps.json`，然后用 `godep save` 把依赖 vendor 进你的项目。godep 会从 GOPATH 中挑出正确的版本。
- [glide](https://github.com/Masterminds/glide) 会在 init 和 update 时自动从依赖（包括 k8s.io/client-go）读取 `Godeps/Godeps.json`。因此只要没有冲突，glide 基本是全自动的。
- [dep](https://github.com/golang/dep) 目前并不能一致地尊重 `Godeps/Godeps.json`，在 update 时尤其如此。你必须把 client-go 的依赖（包括非 k8s.io/* 的依赖）手动写成 constraint 或 override。没有这些，dep 会直接选依赖的 master 分支，而这些分支更新频繁，很容易出问题。
- Kubernetes 社区和 golang/dep 社区都清楚这些问题 [[issue #1124](https://github.com/golang/dep/issues/1124)、[issue #1236](https://github.com/golang/dep/issues/1236)]，并[正在合作寻找方案](https://github.com/kubernetes-dep-experiment/client-go)。在那之前必须格外小心。

更多细节请看 client-go 的 [INSTALL.md](https://github.com/kubernetes/client-go/blob/master/INSTALL.md)。

### 更新依赖 – golang/dep

即便 golang/dep 今天还有这些缺陷，dep 正在慢慢成为 Go 生态里的事实标准。只要足够小心并清楚缺失的特性，dep 是可以（而且确实被）成功使用的。下面演示如何用 dep 把一个使用 client-go 5 的项目更新到最新的版本 6：

（如果你还在用 client-go 版本 4，并希望稳妥起见不跳版本，现在正是看看我们 Heptio 的朋友写的[这篇优秀博客](https://medium.com/@andy.goldstein/upgrading-kubernetes-client-go-from-v4-to-v5-bbd5025fe381)的好时机，它讲的是如何升级到版本 5。）

开始之前，重要的是理解 client-go 依赖另外两个 Kubernetes 项目：[k8s.io/apimachinery](https://github.com/kubernetes/apimachinery) 和 [k8s.io/api](https://github.com/kubernetes/api)。此外，如果你在用 CRD，你很可能还依赖 [k8s.io/apiextensions-apiserver](https://github.com/kubernetes/apiextensions-apiserver) 提供的 CRD 客户端。第一个暴露偏底层的 API 机制（例如 scheme、序列化和类型转换），第二个存放 API 定义，第三个提供与 CustomResourceDefinition 相关的 API。为了让 client-go 正确工作，它的这些伴随库必须以相互匹配的版本被 vendor 进来。每个库仓库都提供名为 `release-<version>` 的分支，其中 `<version>` 指某个特定的 Kubernetes 版本；对 client-go 版本 6 而言，必须在每个仓库上都指向 `release-1.9` 分支。

假设当前通过 dep vendor 的是 client-go 版本 5 的最新 patch 版本，`Gopkg.toml` 清单文件大致如下（也可能用 branch 而不是 version）：

```toml
[[constraint]]
  name = "k8s.io/api"
  version = "kubernetes-1.8.1"
[[constraint]]
  name = "k8s.io/apimachinery"
  version = "kubernetes-1.8.1"
[[constraint]]
  name = "k8s.io/apiextensions-apiserver"
  version = "kubernetes-1.8.1"
[[constraint]]
  name = "k8s.io/client-go"
  version = "5.0.1"
```

注意，如果客户端实际上不需要某些库，它们可能并不在清单里。

升级到 client-go 版本 6 意味着把版本与 tag 标识改成下面这样（**重点**已标出）：

```toml
[[constraint]]
  name = "k8s.io/api"
  version = "kubernetes-1.9.0"
[[constraint]]
  name = "k8s.io/apimachinery"
  version = "kubernetes-1.9.0"
[[constraint]]
  name = "k8s.io/apiextensions-apiserver"
  version = "kubernetes-1.9.0"
[[constraint]]
  name = "k8s.io/client-go"
  version = "6.0.0"
```

升级的结果可以在[这里](https://github.com/ncdc/client-go-4-to-5/tree/v5-to-v6)看到。

一句提醒：如前所述，dep 无法以可靠且可复现的方式捕获完整的依赖集合。这意味着对于一个 100% 面向未来的项目，你得为 client-go `Godeps/Godeps.json` 里列出的许多其他包补上 constraint（甚至 override）。出问题时要有心理准备去补。我们正与 golang/dep 社区合作，让这件事更简单、更顺畅。

最后，我们需要执行 `dep ensure` 来让 dep 升级到指定版本。如果一切顺利，命令输出应该为空，唯一的成功迹象是 vendor 目录里一批文件被更新。

如果你在用 CRD，你很可能也用了代码生成。下面这段 `Gopkg.toml` 会把所需的代码生成包加入项目：

```toml
required = [
  "k8s.io/code-generator/cmd/client-gen",
  "k8s.io/code-generator/cmd/conversion-gen",
  "k8s.io/code-generator/cmd/deepcopy-gen",
  "k8s.io/code-generator/cmd/defaulter-gen",
  "k8s.io/code-generator/cmd/informer-gen",
  "k8s.io/code-generator/cmd/lister-gen",
]

[[constraint]]
  branch = "kubernetes-1.9.0"
  name = "k8s.io/code-generator"
```

至于你是否还要通过 dep 裁掉不需要的包（例如测试文件），或者在此刻就把改动提交进 VCS，由你自己决定——但从升级的角度看，你现在已经准备好去利用 Kubernetes 1.9 通过 client-go 带来的那些新特性了。

---

## 总结

1. **版本矩阵是升级的第一道坎**。client-go 用语义化版本（6.0.0），api / apimachinery / apiextensions-apiserver 用 `kubernetes-1.9.0`，分支叫 `release-1.9`，三者表达的是同一件事，但写法完全不同；锁错任何一个都会在编译或 scheme 注册时炸掉。
2. **两处真正的 breaking change**：工作负载从 `apps/v1beta1` 换到 `apps/v1`，以及 `ExternalAdmissionHookConfiguration` 被拆成 Validating / Mutating 两个 Webhook 配置类型。这两处不做代码改动就无法编译通过，其余多为新增能力。
3. **CRD 校验从 alpha 到 beta 是体验分水岭**。默认开启意味着用户写错字段会在 `kubectl create` 时直接收到 API server 的拒绝信息，而不是等到控制器里才发现异常；但它表达力有限，复杂规则仍需 Admission Webhook，代价是实现复杂度上升。
4. **DeepCopy 的收益不只是少写几行**。去掉 `Scheme.Copy` 之后，「拷贝失败」这个错误分支从 API 面消失，调用方不需要类型断言，也就不再有断言失败的运行期 panic——这是把一类缺陷从设计上消除，而不是靠更小心的编码。
5. **2018 年的依赖管理仍未收敛**。原文给出的 dep 示例要求手动补大量 constraint，说明当时「可复现构建」还依赖运气；如果你的项目经历过那个时期，升级文档里关于 `Godeps/Godeps.json` 的警告值得保留下来当作历史注脚。
