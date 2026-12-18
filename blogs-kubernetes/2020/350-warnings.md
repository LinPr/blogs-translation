# 警告：有用的警告来了

> 原文标题：Warning: Helpful Warnings Ahead
> 原文链接：https://kubernetes.io/blog/2020/09/03/warnings/
> 发布日期：2020-09-03
> 原文作者：Jordan Liggitt（Google）

---

## 核心要点

- Kubernetes v1.19 让 API server 能向客户端发送警告，走的是标准 `Warning` 响应头，**不改状态码、不改响应体**，因此旧客户端可以安全忽略。
- `kubectl` v1.19+ 把警告输出到 `stderr`，`k8s.io/client-go` v0.19.0+ 输出到日志，并可按进程或按客户端定制行为。
- 第一个落地场景是弃用警告：请求已弃用的 REST API 时，响应里会说明该 API 在哪个版本移除、应改用哪个版本。
- 管理员侧有两条轨迹可查：metric `apiserver_requested_deprecated_apis`（带 `removed_release` 标签）与审计注解 `"k8s.io/deprecated":"true"`。
- CRD 可以按版本标注 `deprecated: true` 并自定义 `deprecationWarning`；admission webhook 也能在响应里返回 `warnings` 数组，允许或拒绝时都可以带。
- `kubectl --warnings-as-errors` 把警告升级为错误并以非零码退出，适合放进 CI 拦住新引入的弃用 API。

## 导读

弃用信息过去只能靠 release notes、邮件、文档这些「带外」渠道传播，用户不主动去找就永远不知道自己在用一个即将消失的 API。v1.19 的 warnings 机制把这条信息挪到了请求的响应里：服务端在响应头里带上警告，客户端在 stderr 或日志里打出来，于是「用错了 API」这件事在你敲命令的当下就被指出，而不是等升级那天才炸。这篇文章讲清了警告的传输机制、管理员用来盘点和拦截的两类工具（metric 与 audit 注解）、CRD 与 webhook 如何自定义警告，以及客户端如何控制这些警告的输出方式。

---

作为 Kubernetes 的维护者，我们一直在寻找既能提升易用性、又能保持兼容性的方法。在开发特性、排查缺陷、回答支持问题的过程中，我们积累了很多对 Kubernetes 用户有帮助的信息。过去，分享这些信息只能依赖 release notes、公告邮件、文档和博客文章这类带外方式。除非有人知道要去找这些信息并且真的找到了，否则就享受不到它的价值。

在 Kubernetes v1.19 中，我们增加了一个特性，允许 Kubernetes API server [向 API 客户端发送警告](https://github.com/kubernetes/enhancements/tree/master/keps/sig-api-machinery/1693-warnings)。警告通过[标准的 `Warning` 响应头](https://tools.ietf.org/html/rfc7234#section-5.5)发送，因此它在任何情况下都不会改变状态码或响应体。这让服务端能够发送任何 API 客户端都容易读懂的警告，同时保持与旧版本客户端的兼容。

`kubectl` v1.19+ 会把警告显示在 `stderr` 输出里，`k8s.io/client-go` 客户端库 v0.19.0+ 会把它输出到日志里。`k8s.io/client-go` 的行为可以按进程或按客户端覆盖（见下文「定制客户端处理方式」）。

![警告的传递路径：服务端把 Warning 头附在原本的响应上返回，客户端按自己的策略决定打印、去重还是直接忽略，状态码与响应体完全不变。](/images/posts/kubernetes/350-warnings/01-warning-path.svg)

## 弃用警告

我们使用这个新能力的第一个方式，是为「使用了已弃用的 API」发送警告。

Kubernetes 是一个[庞大且快速演进的项目](https://www.cncf.io/cncf-kubernetes-project-journey/#development-velocity)。跟上每个版本的[变更](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.19.md#changelog-since-v1180)，即使对全职参与项目的人来说也可能令人望而生畏。其中一类重要的变更就是 API 弃用。当 Kubernetes 中的 API 晋升到 GA 版本后，预发布版本的 API 会被弃用并最终移除。

尽管有[延长的弃用期](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)，而且弃用信息也[写进了 release notes](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.19.md#deprecation)，它们依然很难被跟踪到。在弃用期内，预发布 API 仍然可用，从而允许若干个版本的时间来完成向稳定 API 版本的迁移。然而我们发现，用户往往直到升级到「不再提供该 API」的那个版本时，才意识到自己依赖了一个已弃用的 API 版本。

从 v1.19 开始，每当有请求发往已弃用的 REST API，都会在 API 响应的同时返回一条警告。这条警告包含该 API 将在哪个版本不再可用，以及替代的 API 版本。

由于警告产生于服务端、被客户端层面拦截，它对所有 kubectl 命令都有效，包括 `kubectl apply` 这类高层命令，也包括 `kubectl get --raw` 这类底层命令：

这能帮助受弃用影响的人知道：自己发出的请求已被弃用、还有多长时间处理这个问题、以及应该改用哪个 API。当用户 apply 一份并非自己编写的清单时，这一点尤其有用——他们有时间去找作者索要更新版本。

我们还意识到，*使用*已弃用 API 的人往往并不是负责升级集群的那个人，因此我们增加了两个面向管理员工具，用来跟踪已弃用 API 的使用情况，并判断什么时候升级是安全的。

### 指标

从 Kubernetes v1.19 开始，当有请求发往已弃用的 REST API 端点时，kube-apiserver 进程中会把一个 `apiserver_requested_deprecated_apis` gauge 指标置为 `1`。该指标带有 API 的 `group`、`version`、`resource` 和 `subresource` 标签，还有一个 `removed_release` 标签，指示该 API 将在哪个 Kubernetes 版本不再被提供。

下面是一个使用 `kubectl`、[prom2json](https://github.com/prometheus/prom2json) 和 [jq](https://jqlang.github.io/jq/) 的示例查询，用来确定当前这个 API server 实例收到过哪些已弃用 API 的请求：

```
kubectl get --raw /metrics | prom2json | jq '
  .[] | select(.name=="apiserver_requested_deprecated_apis").metrics[].labels
'
```

输出：

```
{
  "group": "extensions",
  "removed_release": "1.22",
  "resource": "ingresses",
  "subresource": "",
  "version": "v1beta1"
}
{
  "group": "rbac.authorization.k8s.io",
  "removed_release": "1.22",
  "resource": "clusterroles",
  "subresource": "",
  "version": "v1beta1"
}
```

这表示这台服务器上收到过对已弃用的 `extensions/v1beta1` Ingress 和 `rbac.authorization.k8s.io/v1beta1` ClusterRole API 的请求，它们将在 v1.22 中被移除。

我们可以把这些信息与 `apiserver_request_total` 指标 join 起来，得到关于发往这些 API 的请求的更多细节：

```
kubectl get --raw /metrics | prom2json | jq '
  # set $deprecated to a list of deprecated APIs
  [
    .[] | 
    select(.name=="apiserver_requested_deprecated_apis").metrics[].labels |
    {group,version,resource}
  ] as $deprecated 
  
  |
  
  # select apiserver_request_total metrics which are deprecated
  .[] | select(.name=="apiserver_request_total").metrics[] |
  select(.labels | {group,version,resource} as $key | $deprecated | index($key))
'
```

输出：

```
{
  "labels": {
    "code": "0",
    "component": "apiserver",
    "contentType": "application/vnd.kubernetes.protobuf;stream=watch",
    "dry_run": "",
    "group": "extensions",
    "resource": "ingresses",
    "scope": "cluster",
    "subresource": "",
    "verb": "WATCH",
    "version": "v1beta1"
  },
  "value": "21"
}
{
  "labels": {
    "code": "200",
    "component": "apiserver",
    "contentType": "application/vnd.kubernetes.protobuf",
    "dry_run": "",
    "group": "extensions",
    "resource": "ingresses",
    "scope": "cluster",
    "subresource": "",
    "verb": "LIST",
    "version": "v1beta1"
  },
  "value": "1"
}
{
  "labels": {
    "code": "200",
    "component": "apiserver",
    "contentType": "application/json",
    "dry_run": "",
    "group": "rbac.authorization.k8s.io",
    "resource": "clusterroles",
    "scope": "cluster",
    "subresource": "",
    "verb": "LIST",
    "version": "v1beta1"
  },
  "value": "1"
}
```

输出显示，这些 API 上只有读请求，其中数量最多的是对已弃用 Ingress API 的 watch 请求。

你也可以通过下面这条 Prometheus 查询拿到这些信息，它返回的是对将在 v1.22 中移除的已弃用 API 的请求情况：

```
apiserver_requested_deprecated_apis{removed_release="1.22"} * on(group,version,resource,subresource)
group_right() apiserver_request_total
```

### 审计注解

指标是快速检查「已弃用 API 是否在被使用、速率如何」的手段，但它们不包含足够的信息来定位具体的客户端或 API 对象。从 Kubernetes v1.19 开始，发往已弃用 API 的请求所对应的[审计事件](https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/)会带有一个 `"k8s.io/deprecated":"true"` 的审计注解。管理员可以用这些审计事件定位到需要更新的具体客户端或对象。

![同一次请求留下的三条痕迹：metric 适合看趋势与速率，audit 注解适合定位责任方，响应头则让使用者在当下就知道该改什么。](/images/posts/kubernetes/350-warnings/02-observability.svg)

## 自定义资源定义（CRD）

除了 API server 能够对已弃用 API 的使用发出警告之外，从 v1.19 开始，一个 CustomResourceDefinition 也可以标明[它所定义的资源的某个特定版本已被弃用](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definition-versioning/#version-deprecation)。当有 API 请求发往自定义资源的已弃用版本时，会返回一条警告消息，行为与内置 API 一致。

CustomResourceDefinition 的作者还可以按版本自定义警告文案。这让作者可以在需要时给出迁移指南的链接或其他信息。

```
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
  name: crontabs.example.com
spec:
  versions:
  - name: v1alpha1
    # This indicates the v1alpha1 version of the custom resource is deprecated.
    # API requests to this version receive a warning in the server response.
    deprecated: true
    # This overrides the default warning returned to clients making v1alpha1 API requests.
    deprecationWarning: "example.com/v1alpha1 CronTab is deprecated; use example.com/v1 CronTab (see http://example.com/v1alpha1-v1)"
    ...

  - name: v1beta1
    # This indicates the v1beta1 version of the custom resource is deprecated.
    # API requests to this version receive a warning in the server response.
    # A default warning message is returned for this version.
    deprecated: true
    ...

  - name: v1
    ...
```

## 准入 Webhook

[准入 webhook](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/)是把自定义策略或校验集成到 Kubernetes 中的主要方式。从 v1.19 开始，准入 webhook 可以[返回警告消息](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#response)，这些消息会被传递给发起请求的 API 客户端。警告可以随「允许」或「拒绝」的准入响应一起返回。

举个例子：要允许一个请求、但就某个已知表现不佳的配置给出警告，准入 webhook 可以发送这样的响应：

```
{
  "apiVersion": "admission.k8s.io/v1",
  "kind": "AdmissionReview",
  "response": {
    "uid": "<value from request.uid>",
    "allowed": true,
    "warnings": [
      ".spec.memory: requests >1GB do not work on Fridays"
    ]
  }
}
```

如果你正在实现一个会返回警告消息的 webhook，这里有些建议：

- 不要在消息里加 "Warning:" 前缀（客户端在输出时会自己加上）
- 用警告消息描述「发起 API 请求的客户端应当修正或应当知晓」的问题
- 保持简短；如果可能，把警告限制在 120 个字符以内

准入 webhook 使用这个新特性的方式有很多，我很期待看到大家能想出什么点子。这里给两个可以上手的想法：

- webhook 实现增加一个 "complain" 模式：返回警告而不是拒绝，从而可以在真正开始强制执行某条策略之前，先试跑一遍确认它按预期工作
- "lint" 或 "vet" 风格的 webhook：检查对象，在不符合最佳实践时给出警告

## 定制客户端处理方式

使用 `k8s.io/client-go` 库发起 API 请求的应用，可以自定义服务端返回的警告如何处理。默认情况下，警告在收到时会被记录到 stderr，但这一行为可以[按进程](https://godoc.org/k8s.io/client-go/rest#SetDefaultWarningHandler)或[按客户端](https://godoc.org/k8s.io/client-go/rest#Config)定制。

下面的例子展示了如何让你的应用表现得像 `kubectl`：在进程范围内覆盖消息处理，对警告去重，并在输出支持时用彩色输出高亮消息：

```
import (
  "os"
  "k8s.io/client-go/rest"
  "k8s.io/kubectl/pkg/util/term"
  ...
)

func main() {
  rest.SetDefaultWarningHandler(
    rest.NewWarningWriter(os.Stderr, rest.WarningWriterOptions{
        // only print a given warning the first time we receive it
        Deduplicate: true,
        // highlight the output with color when the output supports it
        Color: term.AllowsColorOutput(os.Stderr),
      },
    ),
  )

  ...
```

下一个例子展示了如何构造一个忽略警告的客户端。这对那些对所有资源类型（在运行时通过 discovery API 动态发现）的元数据做操作、并且不会从「某个特定资源已弃用」的警告中获益的客户端很有用。对于需要使用特定 API 的客户端，不建议屏蔽弃用警告。

```
import (
  "k8s.io/client-go/rest"
  "k8s.io/client-go/kubernetes"
)

func getClientWithoutWarnings(config *rest.Config) (kubernetes.Interface, error) {
  // copy to avoid mutating the passed-in config
  config = rest.CopyConfig(config)
  // set the warning handler for this client to ignore warnings
  config.WarningHandler = rest.NoWarnings{}
  // construct and return the client
  return kubernetes.NewForConfig(config)
}
```

> 💡 **译注**：为什么「按客户端屏蔽警告」这件事需要专门提供一个开关，而不是干脆不管？因为 client-go 的默认行为是把警告打到 stderr，而像 `kubectl` 这类通用工具的控制器往往会对所有资源类型做动态发现式的操作——它注定会碰到已弃用版本，这类警告对它是纯噪声。而如果是一个明确依赖某个 API 版本的 operator，屏蔽警告就等于把「升级后会炸」的提示关掉了，所以文档特别强调后一种情况不建议使用。

## Kubectl 严格模式

如果你想尽量早地注意到弃用、并提前开始处理，`kubectl` 在 v1.19 中增加了一个 `--warnings-as-errors` 选项。加上这个选项后，`kubectl` 会把从服务端收到的任何警告都当作错误处理，并以非零退出码退出：

这可以用在 CI 任务里，把清单 apply 到当前版本的服务器上，并要求它以零退出码通过，CI 任务才算成功。

## 未来的可能性

既然我们已经有了在上下文中向用户传达有用信息的方式，我们就已经在考虑用它来改善人们使用 Kubernetes 体验的其他途径。我们接下来关注的两个方向是：对[已知有问题的取值](http://issue.k8s.io/64841#issuecomment-395141013)发出警告（这些取值出于兼容性原因无法直接拒绝），以及对已弃用字段或字段取值的警告（例如使用 beta 的 os/arch 节点标签的选择器，这类标签[在 v1.14 中已弃用](https://kubernetes.io/docs/reference/labels-annotations-taints/#beta-kubernetes-io-arch-deprecated)）。我很期待看到这个方向的进展，让 Kubernetes 继续变得更好用。

---

## 总结

- **兼容性靠的是响应头**：警告走 RFC 7234 定义的 `Warning` 头，不动状态码和 body，所以老客户端、老 SDK、老脚本都不会因为升级 API server 而坏掉。
- **弃用警告解决的是「不知道」**：它把 release notes 里的信息搬到请求路径上，让使用者在发出请求的那一刻就知道自己在用即将移除的 API，而不是等到升级时才撞墙。
- **metric 与 audit 面向的是不同角色**：前者回答「有没有、多快」，适合做趋势与告警；后者回答「是谁」，适合定位需要推动迁移的具体客户端或对象。
- **CRD 与 webhook 让机制可复用**：`deprecationWarning` 和 `warnings` 数组意味着这套通道不只服务内置 API，平台方可以用它给自己的资源版本和策略做迁移提示。
- **`--warnings-as-errors` 是把它接进 CI 的关键**：不阻断的话警告很容易被忽略，接进流水线才能保证新的弃用 API 不会随着时间不断堆积。
- 一句话：v1.19 把「弃用」从一份需要你去查的文档，变成了请求响应里一句你会看到的提示。
