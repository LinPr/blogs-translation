# 在 Linux 上用 MicroK8s 本地运行 Kubernetes

> 原文标题：Running Kubernetes locally on Linux with Microk8s
> 原文链接：https://kubernetes.io/blog/2019/11/26/running-kubernetes-locally-on-linux-with-microk8s/
> 发布日期：2019-11-26
> 原文作者：Ihor Dvoretskyi (Cloud Native Computing Foundation), Carmine Rimi

---

## 核心要点

- MicroK8s 用 snap 包在宿主机上直接跑 Kubernetes，不需要 Minikube 那样的虚拟机；代价是只支持 Linux，且必须是可以安装 snapd 的发行版。
- 装一个集群就是一条命令 `sudo snap install microk8s --classic`，几秒内得到一个单节点集群，卸载同样只有 `sudo snap remove microk8s` 一条命令。
- 省掉 Hypervisor 与客户机操作系统之后，闲置时占用的磁盘更少、运行时占用的 CPU 和内存更少，因此 MicroK8s 也能跑在 Raspberry Pi 这类 IoT 设备上。
- snap 的 channel 机制让 MicroK8s 可以在上游 Kubernetes 发布后几乎立刻提供 stable，同时允许你消费 beta 与 release candidate。
- 文章写作时 MicroK8s 已有带集群能力的早期 alpha 版本，可以把若干台机器组成多节点集群——但节点间网络与外部负载均衡需要你自己搭建。

## 导读

这是「在 Linux 上本地跑 Kubernetes」系列的第二篇，第一篇讲 Minikube，这一篇讲 MicroK8s。两者的根本分歧在于要不要虚拟机：Minikube 起一台 VM 装集群，MicroK8s 用 snap 直接装在宿主机上。文章把这一分歧展开成三点比较——跨平台可移植性、资源开销、发布节奏（另加多节点成熟度），然后给出一份从安装、用 kubectl、开 add-on、到卸载的完整操作路径。读完之后你能判断自己的场景该选哪一个，以及把几台机器拼成多节点集群的门槛在哪。

---

本文是[关于 Linux 本地部署方案的系列文章](/blog/2019/03/28/running-kubernetes-locally-on-linux-with-minikube-now-with-kubernetes-1.14-support/)中的第二篇，主题是 [MicroK8s](https://microk8s.io/)。MicroK8s 是本地部署 Kubernetes 集群的「点一下就运行」方案，最初由 Ubuntu 的发行方 Canonical 开发。

Minikube 通常会为 Kubernetes 集群启动一台本地虚拟机（VM），而 MicroK8s 不需要 VM。它使用 [snap](https://snapcraft.io/) 包——一种应用打包与隔离技术。

这个差异有利也有弊。下面我们会讨论几个有意思的区别，并比较基于 VM 的方案与非 VM 方案各自的优势。下图先把两者的取舍并排放：Minikube 走 VM 路线，多出 Hypervisor 与客户机操作系统两层，换来跨平台可移植性；MicroK8s 走 snap 路线，让 Kubernetes 组件直接落在宿主机上，把开销压到最低，代价是绑定 Linux + snapd。

{{< figure src="/images/posts/kubernetes/304-running-kubernetes-locally-on-linux-with-microk8s/01-vm-vs-snap.svg"
    caption="Minikube 与 MicroK8s 的四点取舍：可移植性、资源开销、平台绑定、多节点成熟度。走 VM 还是走 snap，决定了你优先牺牲哪一列。" >}}

第一个因素就是跨平台可移植性。Minikube 的 VM 可以跨操作系统移植——它不仅支持 Linux，还支持 Windows、macOS 甚至 FreeBSD；而 MicroK8s 要求 Linux，并且只支持那些[支持 snap 的发行版](https://snapcraft.io/docs/installing-snapd)。大多数流行的 Linux 发行版都在支持之列。

另一个要考虑的因素是资源消耗。VM 方案给你更好的可移植性，但确实意味着运行 VM 会消耗更多资源：主要原因是 VM 里装了一整套操作系统，而且运行在 hypervisor 之上。VM 闲置时你要占用更多磁盘空间，运行时你要占用更多内存和 CPU。由于 MicroK8s 不需要启动虚拟机，你会有更多资源留给工作负载和其他应用。考虑到它更小的占用，MicroK8s 非常适合 IoT 设备——你甚至可以在 Raspberry Pi 上用它！

最后，两个项目似乎遵循不同的发布节奏与策略。MicroK8s 以及 snap 总体上提供 [channel](https://snapcraft.io/docs/channels)，让你可以消费 Kubernetes 新版本的 beta 与 release candidate 版本，以及上一个 stable 版本。MicroK8s 通常在上游 Kubernetes 发布 stable 后几乎立刻跟进。

但还不止这些！Minikube 和 MicroK8s 最初都是单节点集群，本质上它们让你创建一个只有一个 worker 节点的 Kubernetes 集群。这一点即将改变——MicroK8s 有一个包含集群能力的早期 alpha 版本。有了这个能力，你可以创建任意 worker 节点数量的 Kubernetes 集群。这实际上是一个「不带主见」的集群创建选项——开发者必须自己建立节点之间的网络连通性，并与可能需要的外部基础设施（比如外部负载均衡器）集成。总结一下，MicroK8s 提供了一种快速简便的方式，把几台计算机或 VM 变成多节点 Kubernetes 集群。我们会在后续文章中更详细地讨论这类架构。

## 免责声明

这不是 MicroK8s 的官方指南。你可以在它的官方[网页](https://microk8s.io/docs/)上找到运行和使用 MicroK8s 的详细信息，其中覆盖了不同的使用场景、操作系统、环境等。本文的目的是给出在 Linux 上运行 MicroK8s 的清晰、简单的指引。

## 前置条件

需要一个[支持 snap](https://snapcraft.io/docs/installing-snapd) 的 Linux 发行版。本指南使用 Ubuntu 18.04 LTS，它开箱即支持 snap。

如果你有兴趣在 Windows 或 Mac 上运行 MicroK8s，应该看看 [Multipass](https://multipass.run)——它是官方推荐的、在你的系统上跑虚拟 Ubuntu 的方式，可以快速起一台 Ubuntu VM。

## 安装 MicroK8s

MicroK8s 的安装很直接：

```
sudo snap install microk8s --classic
```

上面这条命令会在几秒内安装一个本地单节点 Kubernetes 集群。命令执行完毕后，你的 Kubernetes 集群就已经启动并在运行了。

你可以用下面的命令验证 MicroK8s 的状态：

```
sudo microk8s.status
```

## 使用 microk8s

使用 MicroK8s 和安装它一样直接。MicroK8s 自带一个 `kubectl` 二进制，通过 `microk8s.kubectl` 命令访问。例如：

```
microk8s.kubectl get nodes
```

使用 `microk8s.kubectl` 这个前缀的好处是，你可以在系统里并行安装另一个全局 kubectl 而互不影响；不过你也可以用 `snap alias` 命令轻松去掉这个前缀：

```
sudo snap alias microk8s.kubectl kubectl
```

这样之后你就可以直接用 `kubectl` 了。你可以用 `snap unalias` 命令还原这项改动。

```
kubectl get nodes
```

> 💡 **译注**：为什么这里推荐用 alias 而不是把 `microk8s.kubectl` 加进 PATH？因为 `snap alias` 建立的是 snap 层面的别名，卸载 snap 时别名会被一并清理，不会留下指向已删除二进制的悬空软链；而且它保留了 `microk8s.kubectl` 这个原名，回滚只需 `snap unalias` 一条命令。

## MicroK8s 的 add-on

使用 MicroK8s 最大的好处之一是它也支持各种 add-on 与扩展。更重要的是它们开箱即带，用户只需要启用。

完整列表可以通过运行 `microk8s.status` 命令查看：

```
sudo microk8s.status
```

截至本文写作时，支持以下 add-on：

> 💡 **译注**：原文此处是一份由页面动态渲染的 add-on 列表，抓取时未能保留实际条目，因此这里不臆造内容。请在目标机器上执行 `microk8s.status` 或 `microk8s.enable --help` 获取当前版本真实可用的 add-on 清单（不同版本差异较大）。

社区一直在创建和贡献更多 add-on，经常查看一下绝对有帮助！

## 发布 channel

```
sudo snap info microk8s
```

## 安装示例应用

本教程用 NGINX 作为示例应用（[Docker Hub 上的官方镜像](https://hub.docker.com/_/nginx)）。

它会以 Kubernetes Deployment 的形式安装：

```
kubectl create deployment nginx --image=nginx
```

为了验证安装，我们运行：

```
kubectl get deployments
```

```
kubectl get pods
```

另外，我们还可以取回集群内所有可用对象的完整输出：

```
kubectl get all --all-namespaces
```

## 卸载 MicroK8s

卸载 microk8s 集群就像卸载这个 snap 一样简单：

```
sudo snap remove microk8s
```

## 录屏演示

[MicroK8s 在 Linux 上的操作录屏（asciinema）](https://asciinema.org/a/263394)

---

## 总结

- **选型只看两条约束**：需要 Windows/macOS 上的集群，就选 Minikube；宿主机本来就是 Linux 且能装 snapd，MicroK8s 的资源开销明显更低。
- **省掉的那层 VM 是有真实代价的**：没有 VM 隔离意味着集群与宿主机共享内核和资源，做破坏性实验时不如 VM 干净。
- **add-on 是 MicroK8s 的差异化优势**：dashboard、DNS、Ingress、监控等组件随 snap 一起下载，`microk8s.enable` 即可打开，不必自己逐个装 chart。
- **多节点不是开箱能力**：写作时的集群支持仍在早期 alpha，节点间网络和外部负载均衡都得自己解决，这也是它被称为「不带主见」的原因。
- **别把它当生产方案**：snap 单机 + 单节点定位下，它适合本地开发、CI、边缘小设备和学习；生产多集群更该看 kubeadm、kind 之外的托管或 Gardener 这类方案。
