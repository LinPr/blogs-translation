# 用 Stern 同时 tail 多个 Kubernetes 日志流

> 原文标题：Tail Kubernetes with Stern
> 原文链接：https://kubernetes.io/blog/2016/10/tail-kubernetes-with-stern/
> 发布日期：2016-10-31
> 原文作者：Antti Kupila（Wercker）

---

## 核心要点

- `kubectl logs -f` 一次只能跟一个 Pod 的一个容器，多副本加多容器时数量按乘法增长：3 副本 × 2 容器就是 6 条 `kubectl log -f`。
- Wercker 开源的 Stern 允许用正则同时匹配 Pod 名与容器名，把多路日志复用成一条输出流，每行前缀标注 `pod › container` 并着色。
- 部署期间 Pod 被重建时，Stern 会自动停止跟随旧 Pod 并挂到新 Pod 上，省掉重新查 Pod id 的步骤。
- 配置项刻意保持极简，只保留 `--timestamps`、`--since`、`--kube-config`、`--namespace` 等几个，用法与 kubectl 一致。
- 作者强调 tail 不是排障主力方案，日志应进 Elasticsearch 之类的持久化后端；tail 只适用于快速定位或本地 Minikube 开发场景。

## 导读

这篇回答的是一个很小的日常问题：副本数一多、Pod 里容器一多，`kubectl logs -f` 就变得没法用了，怎么才能像 `tail -f` 那样一次看全？答案是 Wercker 写的小工具 Stern——用正则匹配 Pod 与容器名，把多路流复用成一路输出，并在 Pod 重建后自动重连。读完后你会知道这个工具解决的具体痛点在哪、它能省掉哪些手工操作，以及作者在文章开头就明确划出的边界：它只是调试辅助，不替代集中式日志系统。

---

我们在 [Wercker](http://wercker.com/) 很喜欢 Kubernetes，把全部基础设施都建在它上面。部署任何东西时你都需要对正在发生的事有良好可见性，而日志是窥视应用内部运转的第一扇窗。老牌的 `tail -f` 已经存在很久，Kubernetes 也把它内置进了 [kubectl](https://kubernetes.io/docs/user-guide/kubectl-overview/)。

我得说明，tail 绝不是用来调试问题的工具，你更应该把日志送到更持久的地方，比如 [Elasticsearch](https://www.elastic.co/products/elasticsearch)。不过在需要快速调试某个东西、或者你还没搭好持久化日志的场景下（比如在 [Minikube](https://github.com/kubernetes/minikube) 里开发应用），tail 仍然有它的位置。

**多 Pod**

Kubernetes 里有 [Replication Controller](https://kubernetes.io/docs/user-guide/replication-controller/) 的概念，它保证同时有 n 个 Pod 在运行。这使得滚动更新和冗余成为可能。考虑到配置起来相当容易，实在没什么理由不去用它。

但现在有多个 Pod 在跑，而且它们各自有唯一的 id。这里有个问题：你得知道确切的 Pod id（用 `kubectl get pods`），而每次 Pod 被创建时这个 id 都会变，所以你每次都得重新查一遍。另一个要考虑的事实是，Kubernetes 会对流量做负载均衡，所以你不会知道请求最终落到哪个 Pod 上。如果你在 tail Pod A，而流量跑到了 Pod B，你就会错过发生的事情。

假设我们有一个叫 `service` 的 Pod、3 个副本。那么看起来是这样的：

```
$ kubectl get pods                         # get pods to find pod ids

$ kubectl log -f service-1786497219-2rbt1  # pod 1

$ kubectl log -f service-1786497219-8kfbp  # pod 2

$ kubectl log -f service-1786497219-lttxd  # pod 3
```

**多容器**

我们在内部服务里大量使用 [gRPC](http://www.grpc.io/)，并通过 [gRPC Gateway](https://github.com/grpc-ecosystem/grpc-gateway) 把 gRPC 端点以 REST 形式暴露出来。通常我们让 server 和 gateway 作为同一个 Pod 里的两个容器运行（本质是同一个二进制，通过 CLI 参数设置模式）。gateway 与同一个 Pod 内的 server 通信，两个端口都暴露给 Kubernetes。对内部服务我们可以直接连 gRPC 端点，而我们的网站以标准 REST 与 gateway 通信。

但这就带来一个问题：现在不光有多个 Pod，Pod 内部还有多个容器。在这种情况下，kubectl 自带的日志功能要求你指定想取哪个容器的日志。

如果一个 Pod 有 3 个副本、Pod 里又有 2 个容器，你就需要 6 条 `kubectl log -f <pod id> <container id>`。我们用着大显示器，但这也很快变得失控……

如果我们的 service Pod 有 server 和 gateway 两个容器，大概会是这样：

```
$ kubectl get pods                                 # get pods to find pod ids

$ kubectl describe pod service-1786497219-2rbt1    # get containers in pod

$ kubectl log -f service-1786497219-2rbt1 server   # pod 1

$ kubectl log -f service-1786497219-2rbt1 gateway  # pod 1

$ kubectl log -f service-1786497219-8kfbp server   # pod 2

$ kubectl log -f service-1786497219-8kfbp gateway  # pod 2

$ kubectl log -f service-1786497219-lttxd server   # pod 3

$ kubectl log -f service-1786497219-lttxd gateway  # pod 3
```

> 💡 **译注**：为什么这件事不能靠「开更多终端」解决？因为 kubectl 的 `logs -f` 是针对单个 Pod 单次握手建立的流，Pod 一旦被替换（滚动更新、驱逐、OOM 重启）这条流就断了，你得回头重新查 id 再开一条。副本数一多，人真正累的不是窗口数量，而是「每个窗口都要手工维护生命周期」。Stern 的价值就在于把「发现 Pod → 建立流 → Pod 变更后重连」这套动作自动化。

**Stern**

为了绕开这些麻烦，我们写了 [Stern](https://github.com/wercker/stern)。它是一个极其简单的工具，允许你用正则表达式同时指定 Pod id 和容器 id。任何匹配上的都会被跟随，输出被复用成一路，加上 Pod 和容器 id 的前缀，并为方便人看而着色（如果是管道输出到文件，颜色会被去掉）。

下面是 service 这个例子的用法：

```
$ stern service
```

这会匹配任何名字里含 `service` 的 Pod，并监听其中的所有容器。如果你只想看流向 server 容器的流量，可以执行 `stern --container server service`，它会把 3 个 Pod 里所有 server 容器的日志都流出来。

输出大概长这样：

```
$ stern service

+ service-1786497219-2rbt1 › server

+ service-1786497219-2rbt1 › gateway

+ service-1786497219-8kfbp › server

+ service-1786497219-8kfbp › gateway

+ service-1786497219-lttxd › server

+ service-1786497219-lttxd › gateway

+ service-1786497219-8kfbp server Log message from server

+ service-1786497219-2rbt1 gateway Log message from gateway

+ service-1786497219-8kfbp gateway Log message from gateway

+ service-1786497219-lttxd gateway Log message from gateway

+ service-1786497219-lttxd server Log message from server

+ service-1786497219-2rbt1 server Log message from server
```

![Stern 用一次正则匹配把多个 Pod 的多个容器流复用到同一条输出上，并在 Pod 被重建后自动把跟随目标切到新 Pod。](/images/posts/kubernetes/120-tail-kubernetes-with-stern/01-fanout-stern.svg)

此外，如果某个 Pod 在部署过程中被杀掉并重新创建，Stern 会停止监听旧 Pod，并自动挂到新的那个上。再也不需要去弄清楚新建 Pod 的 id 是什么了。

**配置选项**

Stern 刻意被设计得很精简，所以它没有太多东西。不过这里还是可以点出几个配置选项。它们与 kubectl 内置的选项非常相似，如果你熟悉后者，用起来应该很顺手。

- `timestamps` 给每一行加上时间戳
- `since` 显示某个时间点之后的日志条目（例如 `--since 15min`）
- `kube-config` 让你指定另一个 Kubernetes 配置，默认是 `~/.kube/config`
- `namespace` 让你把搜索范围限制在某个 namespace 内

执行 `stern --help` 可以看到全部选项。

**示例**

在 staging 环境里 tail `envvars` Pod 中运行的 gateway 容器：

```
 + stern --context staging --container gateway envvars
```

显示 15 分钟前开始的 auth 活动，并带上时间戳：

```
+ stern -t --since 15m auth
```

在 minikube 里跟随某个新特性的开发：

```
+ stern --context minikube some-new-feature
```

查看另一个 namespace 里的 Pod：

```
+ stern --namespace kube-system kubernetes-dashboard
```

**获取 Stern**

Stern 是开源的，[已在 GitHub 上提供](https://github.com/wercker/stern)，我们很欢迎你的贡献或想法。如果你不想从源码构建，也可以从 [GitHub releases](https://github.com/wercker/stern/releases) 下载预编译的二进制文件。

[](https://4.bp.blogspot.com/-oNscZEvpzVw/WBeWc4cW4zI/AAAAAAAAAyw/71okg07IPHM6dtBOubO_0kxdYxzwoUGOACLcB/s1600/stern-long.gif)

## 总结

- Stern 解决的不是「日志能查到吗」，而是「多路流的生命周期由谁维护」：正则匹配一次，之后 Pod 增删、重建都由工具重连。
- 输出复用成一路并加 `pod › container` 前缀，是它比开一堆终端更实用的关键——多副本时你看到的是一条带来源标识的时间线，而不是六个各自为政的窗口。
- 它的能力边界取决于 API Server 的日志接口：只做 tail + follow，不做检索、不做聚合、不落盘，所以作者一开头就把它定位成调试辅助而非日志方案。
- 配置项刻意与 kubectl 对齐（`--since`、`--timestamps`、`--context`、`--namespace`），降低学习成本；这也意味着它没有超出 kubectl 能力范围的新语义。
- 管道输出时自动去色这个细节值得注意：它让 `stern service > out.log` 这类重定向仍然得到干净的文本。
