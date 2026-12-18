# 用 Kubernetes 1.2 的 Deployment 对象

> 原文标题：Using Deployment objects with Kubernetes 1.2
> 原文链接：https://kubernetes.io/blog/2016/04/using-deployment-objects-with/
> 发布日期：2016-04-01
> 原文作者：Janet Kuo（Google）

---

## 核心要点

- Deployment 把「部署」与「滚动更新」这两件事声明式化：与 `kubectl rolling-update` 相比，Deployment API 更快、走服务端实现，且支持更新完成后回滚到任意历史修订（revision）。
- Deployment 本身不直接管 Pod，它在下面管 Replica Set：每个 Replica Set 对应一个 Pod 模板，Deployment 通过一升一降新旧 Replica Set 的副本数实现渐进式发布。
- 发布失败时 Deployment 会自动停下来——文中把 `nautilus` 改成不存在的 `kitty` tag，新 Pod 卡在 Pending，滚动更新自动中止，不会把旧副本全撤掉。
- 恢复只需要一条 `kubectl rollout undo deployment/update-demo`，集群立刻回到上一个可用修订。
- `kubectl run` 在 1.2 里创建的已经是 Deployment 而不是 Replication Controller；脚本里想稳定拿到资源名应加 `-o name`，输出 `deployments/update-demo`。
- Deployment 在 1.2 中为 beta 且默认启用，但 API 有非向后兼容改动，1.1 时期创建的 Deployment 资源必须先全部删除（连同其管理的 Replication Controller 与 Pod）。

## 导读

这是「Kubernetes 1.2 新特性」系列深度文章的第七篇，回答的是一个很实际的问题：既然 `kubectl run` 和 `kubectl rolling-update` 已经能把应用跑起来、也能升级，为什么还需要 Deployment。作者的答案是它把「意图」交给服务端保存——你声明目标状态，Deployment 负责在 Replica Set 之间调配副本数，失败时自动停住，成功与否都能一键回滚。读完你能走完一条完整的实操路径：部署、扩容、改镜像、看它卡住、回滚、再改对，并且知道每一步背后是哪个对象在动。

---

***编者注：**这是[「Kubernetes 1.2 有什么新东西」系列深度文章](https://kubernetes.io/blog/2016/03/five-days-of-kubernetes-12)的第七篇。*

Kubernetes 已经把应用的部署与管理做得很直接，大多数动作只需一次 API 调用或一条命令：上线新应用、做金丝雀测试、升级，都是如此。那么，我们为什么还需要 Deployment？

Deployment 对象把「部署应用」与「滚动更新应用」自动化了。与 `kubectl rolling-update` 相比，Deployment API 快得多，是声明式的，在服务端实现，并且功能更多（例如，即使滚动更新已经结束，你也可以回滚到任意一个之前的修订）。

在今天的这篇文章里，我们会介绍如何用 Deployment 来完成：

1. 部署／上线一个应用
2. 以声明式、渐进式的方式更新应用，且不造成服务中断
3. 在部署／更新过程中发现问题时，回滚到之前的修订

![](https://4.bp.blogspot.com/-M9Xc21XYtLA/Vv7ImzURFxI/AAAAAAAACg0/jlHU3nJ-qYwC74DMiD-joaDPqQfebj3-g/s1600/image03.gif)

话不多说，我们直接开始玩 Deployment 吧！

### 入门准备

如果你想跟着做这个例子，基本上需要三样东西：

1. **一个正在运行的 Kubernetes 集群**：如果你还没有，看看 [入门指南](https://kubernetes.io/docs/getting-started-guides/)，那里列出了一系列平台上的方案——从你笔记本上的环境，到云厂商的虚拟机，再到一整机架的裸金属服务器。
2. **kubectl，也就是 Kubernetes 的命令行工具**：如果运行 `kubectl cluster-info` 能看到 URL 响应，你就准备好了。否则请按[说明](https://kubernetes.io/docs/user-guide/prereqs/)安装并配置 kubectl；如果你用的是 Google Container Engine 集群，请看[托管方案的说明](https://cloud.google.com/container-engine/docs/before-you-begin)。
3. 本示例需要的[配置文件](https://github.com/kubernetes/kubernetes.github.io/tree/master/docs/user-guide/update-demo)。如果你不想自己跑这个例子也没关系，看这个[视频](https://youtu.be/eigalYy0v4w)就能知道每一步在干什么。

### 深入实操

配置文件里包含一个静态网站。首先，我们想把它的静态内容服务起来。在 Kubernetes 仓库的根目录下运行：

```
$ kubectl proxy --www=docs/user-guide/update-demo/local/ &
```

Starting to serve on …

这会在默认端口 8001 上运行一个代理。现在你可以访问 <http://localhost:8001/static/> 打开这个演示网站（此刻应该是一张空白页）。接下来我们想跑一个应用，并把它显示在网站上。

```
$ kubectl run update-demo   
--image=gcr.io/google\_containers/update-demo:nautilus --port=80 -l name=update-demo  

deployment “update-demo” created
```

这会用镜像 `update-demo:nautilus` 部署 1 个副本，你可以在 <http://localhost:8001/static/> 上直接看到它。¹

![](https://3.bp.blogspot.com/-EYXhcEK1upw/Vv7JL4rOAtI/AAAAAAAACg4/uy9oKePGjA82xPHhX6ak2_NiHPZ3FU8gw/s1600/deployment-API-5.png)

网站上显示的那张卡片代表一个 Kubernetes Pod，上面有 Pod 的名字（ID）、状态、镜像和标签。

### 扩容

现在我们想要这个应用的更多副本！

$ kubectl scale deployment/update-demo --replicas=4  
deployment "update-demo" scaled

![](https://1.bp.blogspot.com/-6YXQqogAGcY/Vv7JnU7g_FI/AAAAAAAAChE/00pqgQvUXkcgjPzi7NfDnSSRJeBUHFaGQ/s1600/deployment-API-2.png)

### 更新应用

那更新应用呢？

```
 $ kubectl edit deployment/update-demo  

 这会打开你的默认编辑器，你可以在其中即时修改这个 deployment。找到 .spec.template.spec.containers[0].image，把 nautilus 改成 kitty。保存文件后，你会看到：  

 deployment "update-demo" edited
```

你现在正在把这个应用的镜像从 `update-demo:nautilus` 更新为 `update-demo:kitty`。Deployment 允许你渐进式地更新应用，且不停服。

![](https://2.bp.blogspot.com/-x4FmFXdzw30/Vv7KAAQ21wI/AAAAAAAAChM/QWv8Y03lIsU4JBqjE3XFQU2EtzZgogylA/s1600/deployment-API-3.png)

过了一会儿，你会发现这次更新似乎卡住了。发生了什么？

### 调试你的发布

再仔细看，你会发现带新 `kitty` tag 的 Pod 一直停在 Pending。当发布失败时，Deployment 会自动停下来。我们来看看其中一个新 Pod 发生了什么：

```
$ kubectl describe pod/update-demo-1326485872-a4key
```

看这个 Pod 的 events，你会注意到 Kubernetes 拉取镜像失败，因为 `kitty` 这个 tag 不存在：

Failed to pull image "gcr.io/google\_containers/update-demo:kitty": Tag kitty not found in repository gcr.io/google\_containers/update-demo

### 回滚

好，现在我们想撤销这次改动，然后慢慢研究该用哪个镜像 tag。

```
$ kubectl rollout undo deployment/update-demo   
deployment "update-demo" rolled back
```

![](https://1.bp.blogspot.com/-6YXQqogAGcY/Vv7JnU7g_FI/AAAAAAAAChE/00pqgQvUXkcgjPzi7NfDnSSRJeBUHFaGQ/s1600/deployment-API-2.png)

一切恢复正常，呼！

想进一步了解回滚，请看[回滚一个 Deployment](https://kubernetes.io/docs/user-guide/deployments/#rolling-back-a-deployment)。

### 正式地更新应用

过了一会儿，我们终于弄明白正确的镜像 tag 是 `kitten`，而不是 `kitty`。现在把 `.spec.template.spec.containers[0].image` 的 tag 从 `nautilus` 改成 `kitten`。

```
$ kubectl edit deployment/update-demo  
deployment "update-demo" edited
```

![](https://4.bp.blogspot.com/-u7qPUSQOMLE/Vv7JndUqKaI/AAAAAAAAChA/jHoysiDbnNQU2prPJn19ZFOtLiatzPsMg/s1600/deployment-API-1.png)

现在你能在演示网站上看到 4 只可爱的小猫，说明应用已成功更新！想知道这背后的魔法，可以更仔细地看这个 Deployment：

```
$ kubectl describe deployment/update-demo
```

![](https://1.bp.blogspot.com/-3U1OTNqdz1s/Vv7Kfw4uGYI/AAAAAAAAChU/CgF6Mv5J6b8_lANXkpEIFytRGo9x0Bn_A/s1600/deployment-API-6.png)

从 events 部分你会看到，Deployment 在管理另一个叫 [Replica Set](https://kubernetes.io/docs/user-guide/replicasets/) 的资源，每个 Replica Set 控制着某种 Pod 模板的副本数量。Deployment 通过放大与缩小新旧 Pod 模板的 Replica Set 来实现渐进式发布。

下图就是这一层关系的示意：Deployment 自己不持有 Pod，它持有的是 Replica Set；滚动更新发生在这两个 Replica Set 的副本数一升一降之间。

![Deployment 通过两个 Replica Set 实现渐进发布：旧模板（nautilus）的副本数逐步降到 0，新模板（kitten）的副本数逐步升到目标值；任一时刻可用副本数不足时，滚动更新就停在中途——这正是把镜像 tag 写错时旧版本仍继续服务的原因。](/images/posts/kubernetes/077-using-deployment-objects-with/01-fanout.svg)

### 结论

现在你已经学会了 Deployment 对象的基本用法：

1. 用 `kubectl run` 通过 Deployment 部署一个应用
2. 用 `kubectl edit` 更新 Deployment 来更新应用
3. 用 `kubectl rollout undo` 回滚到之前部署的应用版本

但 Deployment 里还有太多本文没有涉及的内容！想继续探索，请接着读 [Deployment 的介绍](https://kubernetes.io/docs/user-guide/deployments/)。

***注意：*** *在 Kubernetes 1.2 中，Deployment（beta 版本）已经功能完整并默认启用。如果你曾在 Kubernetes 1.1 里试过 Deployment，请在 1.2 中尝试 Deployment 之前**删除所有 1.1 的 Deployment 资源**（包括它们管理的 Replication Controller 和 Pod）。这是必须的，因为我们对 API 做了一些非向后兼容的改动。*

如果你对 Kubernetes 和配置管理感兴趣，欢迎参与：

- 我们的 Configuration [slack 频道](https://kubernetes.slack.com/messages/sig-configuration/)
- 我们的 [Kubernetes Configuration Special Interest Group](https://groups.google.com/forum/#!forum/kubernetes-sig-config) 邮件列表
- Configuration「Special Interest Group」每周三太平洋时间上午 10:00（10h00）在 [SIG-Config hangout](https://hangouts.google.com/hangouts/_/google.com/kube-sig-config) 开会

当然，想了解更多项目整体信息，请访问 [www.kubernetes.io](http://www.kubernetes.io/)。

**1** `kubectl run` 会输出它所创建资源的类型和名字。在 1.2 中，它创建的是一个 deployment 资源。你可以在后续命令中使用它，例如 `kubectl get deployment`，或 `kubectl expose deployment`。如果你想写一个脚本自动完成这件事，并且保持向前兼容，请在 `kubectl run` 时加上 `-o name` 标志，它会生成简短输出 `deployments/`，这个写法同样可以用在后续命令行里。`--generator` 标志可以与 `kubectl run` 一起使用，用来生成其他类型的资源，例如把它设为 `run/v1` 会创建 Replication Controller（这是 1.1 与 1.0 的默认行为），设为 `run-pod/v1` 会创建 Pod，比如用于 `--restart=Never` 的 Pod。

> 💡 **译注**：为什么要在脚本里特意加 `-o name`？因为 `kubectl run` 创建的资源类型会随版本变化（1.0/1.1 是 Replication Controller，1.2 起默认是 Deployment），而上层脚本如果硬编码 `kubectl get rc` 就会在某次升级后失效。`-o name` 输出的是「类型/名字」这种机器可读形式，把它接进后续命令或 `xargs`，脚本就与资源类型的演进解耦了——这也是 `kubectl` 后来把「输出机器可读」做成通用约定（`-o name|json|yaml|jsonpath`）的起点。

## 总结

- 判断是否该用 Deployment 的标准是「要声明式地表达目标状态」：`rolling-update` 是一次性动作，中断了就得手工收拾；Deployment 的状态由服务端保存，进程退出也不影响它继续推进。
- 真正管 Pod 的是 Replica Set。所以排查「为什么还有旧版本的 Pod 在跑」时，要去看 Replica Set 的副本数与 `kubectl describe deployment` 里的 rolling update 参数，而不是只盯 Pod。
- 错误的镜像 tag 不会引发全量失败：新 Pod 起不来，旧 Replica Set 的副本数不会被降到 0，这层保护是自动的。但它也意味着 rollout 会长时间停留在中间态，需要有人去看 events。
- `kubectl rollout undo` 依赖 Deployment 保留的历史修订（`revisionHistoryLimit`），回滚粒度是「整个 Pod 模板」而不是单个字段。
- 从 1.1 升到 1.2 是有破坏性的：旧 Deployment 资源必须先删除再重建，否则会撞上 API 不兼容。跨版本升级前先读 release notes，这条经验直到今天仍然适用。
