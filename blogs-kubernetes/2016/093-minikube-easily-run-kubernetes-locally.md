# Minikube：在本地轻松跑起 Kubernetes

> 原文标题：Minikube: easily run Kubernetes locally
> 原文链接：https://kubernetes.io/blog/2016/07/minikube-easily-run-kubernetes-locally/
> 发布日期：2016-07-11
> 原文作者：Dan Lorenc（Google）

---

## 核心要点

- Minikube 的目标是给 Kubernetes 补上一个一直缺失的环节：一条命令，在 Mac / Linux / Windows 的笔记本上起一个与完整集群 API 兼容的本地发行版。
- 首个正式版支持 Kubernetes 1.3，并带 xhyve（macOS）和 KVM（Linux）两个实验性驱动。
- 用 `minikube start` 起集群后会得到一个单节点集群，自动配置好 `kubectl`，`minikube ip` 给出宿主访问 Pod 与 Service 该用的地址，`minikube dashboard` 直接拉起 Kubernetes Dashboard。
- 因为是本地而非云上，LoadBalancer 与 PersistentVolume 开箱不可用，需要改用 NodePort 与 HostPath。
- 实现分两层：libmachine 负责虚拟机的生命周期，RedSpread 捐给项目的 localkube 把 etcd、DNS、Kubelet 和全部 master 组件打包成一个 Go 二进制，用 goroutine 分别运行。
- 路线图三件事：接原生 hypervisor（Hypervisor.framework / Hyper-V）去掉 VirtualBox 依赖、补齐 Ingress 等特性、支持用户自选 Kubernetes 版本。

## 导读

这篇是 Minikube 的发布文，回答的是「我到底该在哪里写第一个 YAML」这个问题。结论很直接：本地要的不是一个缩小的 Kubernetes，而是一个 API 完全一致、只是节点数为一的 Kubernetes——牺牲的是云厂商特性，不是接口。读完你能知道它当时依赖什么（VirtualBox + libmachine + localkube）、哪些能力开箱就缺、以及为什么「版本可配置」会成为后续几年最实用的一项改进。

---

Kubernetes 是当今管理容器化应用最好的工具之一，也已经在生产环境可用一年多，但它一直缺一个足够好的本地开发平台。

过去几个月里，Kubernetes 社区的几个人一直在 GitHub 上的 [Minikube](http://github.com/kubernetes/minikube) 仓库里解决这件事。我们的目标是做一个易用、高保真的 Kubernetes 发行版，能在 Mac、Linux、Windows 的工作站和笔记本上以一条命令跑起来。

在社区成员的帮助下，我们很自豪地宣布 Minikube 正式发布。这个版本支持 [Kubernetes 1.3](https://kubernetes.io/blog/2016/07/kubernetes-1-3-bridging-cloud-native-and-enterprise-workloads/)，带来了让本地集群操作更顺手的新命令，以及 xhyve（macOS）和 KVM（Linux）两个实验性驱动。

**使用 Minikube**

Minikube 以独立的 Go 二进制形式发布，所以安装就是下载下来放进 PATH：

Minikube 目前要求你装好 VirtualBox，可以从[这里](https://www.virtualbox.org/)下载。

\_(This is for Mac, for Linux substitute “minikube-darwin-amd64” with “minikube-linux-amd64”)*curl -Lo minikube <https://storage.googleapis.com/minikube/releases/latest/minikube-darwin-amd64> && chmod +x minikube && sudo mv minikube /usr/local/bin/*

要在 Minikube 里启动一个 Kubernetes 集群，用 `minikube start` 命令：

```
$ minikube start

Starting local Kubernetes cluster...

Kubernetes is available at https://192.168.99.100:443

Kubectl is now configured to use the cluster
```

到这一步，你的笔记本上就有一个正在运行的单节点 Kubernetes 集群了。Minikube 还替你配好了 `kubectl`，所以你可以不做任何改动就跑容器。

Minikube 会创建一个 Host-Only 网络接口，路由到你的节点。要与运行中的 pod 或 service 交互，流量应该走这个地址。查看这个地址可以用 `minikube ip` 命令：

Minikube 还自带 Kubernetes Dashboard。要在浏览器里打开它，用内置的 `minikube dashboard` 命令：

总的来说，你期望 Kubernetes 集群具备的能力，Minikube 基本都支持。你可以用 `kubectl exec` 在集群里的 pod 中拿到一个 bash shell，可以用 `kubectl port-forward` 和 `kubectl proxy` 把流量从 localhost 转发到 pod 或 API server。

由于 Minikube 跑在本地而不是云厂商上，像 LoadBalancer 和 PersistentVolume 这类厂商相关的特性不会开箱可用。不过你可以用 NodePort 形式的 LoadBalancer 和 HostPath 形式的 PersistentVolume。

**架构**

Minikube 构建在 Docker 的 [libmachine](https://github.com/docker/machine/tree/master/libmachine) 之上，利用其驱动模型来创建、管理本地虚拟机并与之交互。

[RedSpread](https://redspread.com/) 慷慨地把他们的 [localkube](https://github.com/redspread/localkube) 代码库捐给了 Minikube 仓库，我们用它在一个虚拟机里拉起单进程的 Kubernetes 集群。localkube 把 etcd、DNS、Kubelet 和全部 Kubernetes master 组件打包进一个 Go 二进制，通过各自独立的 goroutine 运行它们。

{{< figure src="/images/posts/kubernetes/093-minikube-easily-run-kubernetes-locally/01-layers.svg" caption="Minikube 省掉的是多节点与云厂商集成，不是 API：master 组件和 etcd 都被压进同一个进程，用 goroutine 隔离。" >}}

> 💡 **译注**：把 master 组件塞进一个进程（localkube）是这里最关键的取舍。真实集群里 apiserver、scheduler、controller-manager、etcd 各自是独立进程、独立故障域，跨进程用网络通信；localkube 把它们变成同一进程内的 goroutine，网络退化成内存调用。好处是资源占用小、启动快；代价是部分「跨组件网络行为」在本地测不出来，所以本地跑通不等于线上一定没问题。

**后续特性**

开发 Minikube 到目前为止很有意思，我们一直在改进它，希望让 Kubernetes 的开发体验更好。如果你有特性想法，欢迎在 [issue tracker](https://github.com/kubernetes/minikube/issues) 里告诉我们。

下面是我们希望在不久后为 Minikube 增加的一些东西：

- macOS 与 Windows 的原生 hypervisor 支持
- 我们计划去掉对 Virtualbox 的依赖，改为对接 macOS 和 Windows 自带的原生 hypervisor（分别是 Hypervisor.framework 和 Hyper-v）。
- 更好的 Kubernetes 特性支持
- 我们计划扩大支持的 Kubernetes 特性范围，把 Ingress 之类也包含进来。
- 可配置的 Kubernetes 版本
- 目前 Minikube 只支持 Kubernetes 1.3。我们计划支持用户自行配置 Kubernetes 版本，这样在笔记本上就能更容易对齐生产环境跑的版本。

**社区**

我们很想听到关于 Minikube 的反馈。加入社区的方式：

- 在 [GitHub](https://github.com/kubernetes/minikube) 上提 issue 或特性请求
- 来 [Slack](https://kubernetes.slack.com/) 的 #minikube 频道找我们

请试一试 Minikube，并告诉我们体验如何！

## 总结

- Minikube 的价值定位是「高保真」而不是「轻量」：API 与完整集群一致，缺的只是云厂商相关的那部分能力，所以本地写的 YAML 可以直接推到真实集群。
- 它的资源占用小，靠的是 localkube 把 master 组件合并成单进程多 goroutine；这同时也是它测不到的东西的边界——跨组件的网络与故障域行为。
- 本地环境有两个必须记住的替代关系：LoadBalancer → NodePort，PersistentVolume → HostPath；直接照抄云上 manifest 会在 pending 上卡住。
- 「版本可配置」看似小功能，实际是本地开发最刚需的一项——本地版本与生产版本不一致，是当年最常见的踩坑来源。
