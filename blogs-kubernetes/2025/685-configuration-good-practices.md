# Kubernetes 配置良好实践

> 原文标题：Kubernetes Configuration Good Practices
> 原文链接：https://kubernetes.io/blog/2025/11/25/configuration-good-practices/
> 发布日期：2025-11-25
> 原文作者：Kirti Goyal

---

## 核心要点

- 配置问题在 Kubernetes 里看着小，代价却最大：一个漏掉的引号、写错的 API 版本、错位的 YAML 缩进就能毁掉整次部署。
- 通用习惯四条：用最新稳定 API 版本（`kubectl api-resources` 可查）、配置进 Git、写 YAML 不写 JSON、只写必要的字段。
- YAML 布尔值只写 `true` / `false`，不要写 `yes` / `no` / `on` / `off`；疑似布尔的值一律加引号（如 `"yes"`）。
- 不要创建裸 Pod：无人托管的 Pod 在节点故障时不会自动重建；该常驻的用 Deployment，该跑完就停的用 Job。
- 如果 Pod 依赖某个 Service，必须**先创建 Service 再创建后端工作负载**——因为 Service 的环境变量是在 Pod 启动时注入的，顺序反了就注入不进来。
- 除调试或写网络插件外避免 `hostPort` / `hostNetwork`；临时本地访问用 `kubectl port-forward`，真需要对外暴露用 `type: NodePort`。

## 导读

这篇文章把散落在官方文档、社区经验和踩坑记录里的 Kubernetes 配置习惯收拢成一份清单，按「通用配置 → 工作负载 → Service 与网络 → 标签 → kubectl 技巧」五段展开。每一条都很短，但都指向同一个结论：**配置的可读性和可回滚性，比配置的短小更值钱**。文中给出了若干可直接复制的命令和 YAML 片段，例如用 `kubectl label pod mypod app-` 把 Pod 从控制器手里「摘出来」做隔离排查，这类技巧在真实故障处理中非常实用。适合当作新成员 onboarding 的检查表，也适合当作老集群的体检清单。

---

配置在 Kubernetes 里就是那种「看着不起眼，直到它出事」的东西。配置是每个 Kubernetes 工作负载的核心。一个漏掉的引号、一个写错的 API 版本，或者一处错位的 YAML 缩进，都能毁掉你整次部署。

本文汇总了经过反复验证的配置最佳实践，也就是那些让你的 Kubernetes 环境更整洁、更一致、更容易管理的小习惯。无论你是刚起步，还是每天在部署应用，这些小事都能让集群更稳定，也让你未来的自己少受点罪。

*本文受最初的「Configuration Best Practices」页面启发，那个页面经由 Kubernetes 社区许多成员的贡献不断演进。*

## 通用配置实践

### 使用最新的稳定 API 版本

Kubernetes 演进很快，旧 API 最终会被弃用并停止工作。所以，在定义资源时，务必使用最新的稳定 API 版本。你随时可以用下面的命令检查：

```
kubectl api-resources
```

这个简单的动作能帮你避开未来的兼容性问题。

### 把配置存放在版本控制里

永远不要直接从桌面 apply manifest 文件。始终把它们放进 Git 这样的版本控制系统中——这是你的安全网。一旦出问题，你可以立刻回滚到上一个提交、对比变更，或者在不必惊慌的情况下重建集群配置。

### 用 YAML 而不是 JSON 写配置

用 YAML 而不是 JSON 来写配置文件。两者在技术上都能用，但 YAML 对人更友好：读起来更干净、噪音更少，社区也普遍使用它。

YAML 在布尔值上有一些隐蔽的坑：只用 `true` 或 `false`，不要写 `yes`、`no`、`on`、`off`。它们可能在某一个 YAML 版本里能用，换个版本就坏掉。保险起见，任何看起来像布尔值的东西都加引号（例如 `"yes"`）。

### 保持配置简单、精简

不要设置那些 Kubernetes 已经处理好的默认值。精简的 manifest 更容易调试、更容易评审，也更不容易在日后出问题。

### 把相关对象归到一起

如果你的 Deployment、Service 和 ConfigMap 都属于同一个应用，把它们放进同一个 manifest 文件，这样更容易跟踪变更，也能作为一个整体来 apply。这种写法的例子可以看 [Guestbook 的 all-in-one.yaml](https://github.com/kubernetes/examples/blob/master/web/guestbook/all-in-one/guestbook-all-in-one.yaml)。

你甚至可以一次 apply 整个目录：

```
kubectl apply -f configs/
```

一条命令，那个目录里的所有东西就都部署出去了。

### 添加有用的注解

manifest 文件不只是给机器看的，也是给人看的。用注解描述某个东西为什么存在、它做什么。一行简短的说明，在日后调试时可能省下几小时，也让协作更顺畅。

最值得设置的注解是 `kubernetes.io/description`。它就像写注释，区别在于这个注释会被复制进 API，因此即使在你部署之后，其他人也能看到它。

## 管理工作负载：Pod、Deployment 和 Job

在 Kubernetes 里，早期最常见的错误之一就是直接创建 Pod。Pod 能用，但出问题时它不会把自己重新调度起来。

*裸 Pod*（即不受 [Deployment](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) 或 [StatefulSet](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 等控制器管理的 Pod）用于测试没问题，但在真实环境中是有风险的。

为什么？

因为一旦承载该 Pod 的节点挂掉，Pod 就跟着挂掉，而 Kubernetes 不会自动把它拉回来。

### 对需要常驻的应用使用 Deployment

Deployment 会创建一个 ReplicaSet 来保证期望数量的 Pod 始终可用，同时指定替换 Pod 的策略（例如 [RollingUpdate](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-update-deployment)）。它几乎总是比直接创建 Pod 更可取：你可以滚动发布新版本，一旦出问题就立刻回滚。

### 对需要结束的任务使用 Job

当你需要某件事跑一次然后停下——比如数据库迁移或批处理任务——[Job](https://kubernetes.io/docs/concepts/workloads/controllers/job/) 是完美的选择。如果 Pod 失败它会重试，完成时会报告成功。

## Service 配置与网络

Service 是工作负载在集群内部（有时也对外）互相通信的方式。没有它们，你的 Pod 虽然存在，却谁也访问不到。我们来确保这不会发生。

### 在使用方工作负载之前创建 Service

当 Kubernetes 启动一个 Pod 时，它会为已存在的 Service 自动注入环境变量。因此，如果一个 Pod 依赖某个 Service，请在该 Service 对应的后端工作负载（Deployment 或 StatefulSet）**之前**创建这个 [Service](https://kubernetes.io/docs/concepts/services-networking/service/)，也要在任何需要访问它的工作负载之前创建。

例如，如果已存在一个名为 foo 的 Service，所有容器在初始环境中都会拿到以下变量：

```
FOO_SERVICE_HOST=<the host the Service runs on>
FOO_SERVICE_PORT=<the port the Service runs on>
```

基于 DNS 的服务发现没有这个问题，但无论如何，这仍然是个值得遵守的好习惯。

下图展示了这条顺序约束的成因：环境变量在 Pod 创建那一刻被写入，之后新增的 Service 不会再补进去；而 DNS 记录是运行时查询的，天然不受创建顺序影响。

![Service 尚未存在时创建 Pod，环境变量注入会缺失；DNS 路径则在运行时解析，不受创建顺序限制。](/images/posts/kubernetes/685-configuration-good-practices/01-service-discovery.svg)

> 💡 **译注**：为什么这个坑至今仍然存在？因为环境变量注入是 kubelet 在**构造容器进程环境**时做的快照，属于「一次性写入」，而 Service 是后于 Pod 存在的集群内对象。理论上 Kubernetes 完全可以在 Service 变化时重建 Pod 环境，但那意味着大量 Pod 会被无谓地重启，代价远大于收益。所以社区选择了 DNS —— 让名字解析在运行时发生，把「存在性」从启动时延后到调用时。这也是为什么新应用应优先用 DNS 而不是 `FOO_SERVICE_HOST` 这类变量：前者能感知后续变化，后者不能。

### 用 DNS 做 Service 发现

如果你的集群装了 DNS [add-on](https://kubernetes.io/docs/concepts/cluster-administration/addons/)（大多数都装了），每个 Service 都会自动获得一条 DNS 记录。这意味着你可以用名字而不是 IP 访问它：

```
curl http://my-service.default.svc.cluster.local
```

这是让 Kubernetes 网络显得像魔法的特性之一。

### 除非绝对必要，避免 `hostPort` 和 `hostNetwork`

你有时会在 manifest 里看到这些选项：

```
hostPort: 8080
hostNetwork: true
```

但问题在于：它们把 Pod 绑死到特定节点上，让调度和扩缩容都变难。因为每一组 `hostIP`、`hostPort`、`protocol` 的组合必须是唯一的。如果你没有显式指定 `hostIP` 和 `protocol`，Kubernetes 会把 `0.0.0.0` 当作默认的 `hostIP`、把 `TCP` 当作默认的 `protocol`。

除非你在调试，或者在写网络插件之类的东西，否则请避开它们。

如果你只是需要本地访问来测试，试试 [`kubectl port-forward`](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_port-forward/)：

```
kubectl port-forward deployment/web 8080:80
```

更多内容见[使用端口转发访问集群中的应用](https://kubernetes.io/docs/tasks/access-application-cluster/port-forward-access-application-cluster/)。如果你确实需要对外暴露，请使用 [`type: NodePort` 的 Service](https://kubernetes.io/docs/concepts/services-networking/service/#type-nodeport)，那是更安全、更 Kubernetes 原生的做法。

### 用 headless Service 做内部发现

有时候你并不想让 Kubernetes 做负载均衡，而是想直接跟每一个 Pod 通信。这就是 [headless Service](https://kubernetes.io/docs/concepts/services-networking/service/#headless-services) 的用武之地。

把 `clusterIP: None` 设上，你就创建了一个 headless Service。DNS 不再返回单个 IP，而是返回所有 Pod IP 的列表——这非常适合那些自己管理连接的应用程序。

## 高效使用标签

[标签](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/)是附加到 Pod 等对象上的键值对。标签帮你组织、查询和分组资源。它们本身不做任何事，但它们让从 Service 到 Deployment 的一切能顺畅协作。

### 使用语义化标签

好的标签能帮你弄清什么是什么，哪怕几个月之后。定义并使用能标识应用或 Deployment 语义属性的[标签](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/)。例如：

```
labels:
  app.kubernetes.io/name: myapp
  app.kubernetes.io/component: web
  tier: frontend
  phase: test
```

- `app.kubernetes.io/name`：这个应用是什么
- `tier`：它属于哪一层（frontend/backend）
- `phase`：它处于哪个阶段（test/prod）

然后你就可以用这些标签构造强大的选择器。例如：

```
kubectl get pods -l tier=frontend
```

这会列出整个集群里所有 frontend 的 Pod，无论它们来自哪个 Deployment。本质上你不是在手工罗列 Pod 名字，而是在描述你要什么。这种做法的示例可以参考 [guestbook](https://github.com/kubernetes/examples/tree/master/web/guestbook/) 应用。

### 使用 Kubernetes 的通用标签

Kubernetes 实际上推荐了一组[通用标签](https://kubernetes.io/docs/concepts/overview/working-with-objects/common-labels/)。这是一种在不同工作负载或项目之间统一命名的标准化方式。遵循这套约定能让 manifest 更干净，也意味着 [Headlamp](https://headlamp.dev/)、[dashboard](https://github.com/kubernetes/dashboard#introduction) 或第三方监控系统这类工具都能自动理解集群里正在跑什么。

### 用标签做调试

由于控制器（如 ReplicaSet 或 Deployment）依赖标签来管理 Pod，你可以移除某个标签，把 Pod 暂时「摘出去」。

示例：

```
kubectl label pod mypod app-
```

`app-` 这部分会移除名为 `app` 的标签键。一旦这样做了，控制器就不再管理那个 Pod。这有点像把它隔离开来检查，是一种调试用的「隔离区模式」。要以交互方式增删标签，使用 [`kubectl label`](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_label/)。

之后你可以查看日志、exec 进去，等处理完再手动删掉它。这是每个 Kubernetes 工程师都该知道的、被严重低估的技巧。

## 实用的 kubectl 技巧

这些小技巧在你同时处理多个 manifest 文件或多个集群时会很省事。

### 一次 apply 整个目录

不要一次只 apply 一个文件，直接 apply 整个文件夹：

```
# 使用 server-side apply 也是一个好习惯
kubectl apply -f configs/ --server-side
```

这条命令会查找该文件夹下的 `.yaml`、`.yml` 和 `.json` 文件并一起 apply。它更快、更干净，也有助于按应用组织资源。

### 用标签选择器批量获取或删除资源

你不必总是把资源名字一个个敲出来。改用[选择器](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/#label-selectors)，就能一次对整组资源操作：

```
kubectl get pods -l app=myapp
kubectl delete pod -l phase=test
```

这在 CI/CD 流水线里尤其有用——你常常需要动态清理测试资源。

### 快速创建 Deployment 和 Service

做快速实验时，你不一定非得写 manifest。可以直接从命令行起一个 Deployment：

```
kubectl create deployment webapp --image=nginx
```

然后把它暴露成 Service：

```
kubectl expose deployment webapp --port=80
```

当你只想在写完整 manifest 之前先试一下，这非常合适。另外可以参考[使用 Service 访问集群中的应用](https://kubernetes.io/docs/tasks/access-application-cluster/service-access-application-cluster/)这个示例。

## 结语

更干净的配置带来更从容的集群管理员。只要你坚持几个简单习惯：保持配置简单精简、一切纳入版本控制、使用一致的标签、避免依赖裸 Pod，就能为自己省下日后数小时的调试时间。

最棒的部分是什么？

干净的配置能长期保持可读。哪怕过了几个月，你或团队里任何人扫一眼，就能确切知道发生了什么。

---

## 总结

- **顺序决定成败**：Service 必须先于依赖它的工作负载创建，因为环境变量只是启动时的快照；而 DNS 方案天然免疫这个问题，这也是新代码应优先用 DNS 的原因。
- **避免「看起来能用」的写法**：`hostPort` / `hostNetwork` 会让 Pod 绑定节点，破坏调度与扩缩容；YAML 的 `yes` / `no` 会在不同解析器之间产生歧义。
- **控制器 > 裸 Pod**：常驻用 Deployment，跑完就停用 Job；裸 Pod 在节点故障时不会自愈。
- **标签是隐式契约**：它决定 Service 能否选中 Pod、监控能否自动识别组件；`app.kubernetes.io/*` 通用标签让第三方工具免配置就能读懂你的工作负载。
- **一个小技巧值得记住**：`kubectl label pod <name> app-` 能把 Pod 从控制器手里摘出来做隔离排查，排查完再删除。
- 一句话：配置规范的价值不在「好看」，而在于故障发生时你还能读懂它、还能回滚。
