# 在 Linux 上用 Minikube 本地运行 Kubernetes——现已支持 Kubernetes 1.14

> 原文标题：Running Kubernetes locally on Linux with Minikube - now with Kubernetes 1.14 support
> 原文链接：https://kubernetes.io/blog/2019/03/28/running-kubernetes-locally-on-linux-with-minikube-now-with-kubernetes-1.14-support/
> 发布日期：2019-03-28

---

## 核心要点

- Minikube 刚跨过 **1.0** 里程碑，并**默认支持 Kubernetes 1.14**；它是社区驱动、跨平台的单节点 Kubernetes 发行版，专为本地环境设计。
- 在 Linux 上更推荐用 **KVM2 驱动**而非 VirtualBox：KVM 是 Linux 原生方案，可以在没有 GUI 的远程无头服务器上跑 Minikube 集群。
- 一条 `minikube config set vm-driver kvm2` 把 KVM2 设为默认驱动，之后 `minikube start` 即可，不必每次带 `--vm-driver`。
- 完整准备只需三个组件：`libvirt` + QEMU-KVM、`docker-machine-driver-kvm2` 驱动、`kubectl`；前两者用 `kvm-ok` 与 `virt-host-validate` 各验一次。
- VirtualBox 与 KVM **不能同时使用**；如果机器上已有 KVM 工作负载，必须选 KVM 驱动，否则只能二选一。
- 这是「Linux 本地部署 Kubernetes 方案」系列的第 1 篇，后续还会覆盖其他本地方案。

## 导读

这篇是一篇实操教程，回答「在 Linux 机器上从零跑起一个本地 Kubernetes 集群，最短路径是什么」。作者先说明为什么本地单节点集群值得关注、为什么在 Linux 上该选 KVM 而不是 VirtualBox，然后给出 Ubuntu 18.04 上逐条可复制的命令：验证虚拟化能力、装 libvirt/KVM、装 kubectl、装 kvm2 驱动与 minikube、启动集群、跑一个 nginx 验证。读完你能得到一套可直接照做的本地环境，并理解每一步装的东西在链路里起什么作用。

---

几天前，Kubernetes 社区发布了 [Kubernetes 1.14](https://kubernetes.io/blog/2019/03/25/kubernetes-1-14-release-announcement/)，这是 Kubernetes 的最新版本。与此同时，作为 Kubernetes 项目一部分的 Minikube 也刚刚达到 [1.0 里程碑](https://github.com/kubernetes/minikube/releases/tag/v1.0.0)，默认支持 [Kubernetes 1.14](https://kubernetes.io/blog/2019/03/25/kubernetes-1-14-release-announcement/)。

Kubernetes 在分布式云原生计算领域是真正的赢家（也是事实上的标准）。它能在单个集群里支撑多达 [5000 个节点](https://kubernetes.io/blog/2017/03/scalability-updates-in-kubernetes-1-6/)，而在单台机器（例如笔记本、开发者工作站等）上做本地部署，也已成为越来越常见的 Kubernetes 使用场景。

几周前我在 Twitter 上发起了一次投票，请社区说明他们在 Linux 上运行 Kubernetes 的首选方案：

> 好，Twitter ✋
>
> 你在 Linux 上的本地 Kubernetes 集群是用什么部署的：
>
> — ihor dvoretskyi (@idvoretskyi) [2019 年 2 月 6 日](https://twitter.com/idvoretskyi/status/1093154369040773120?ref_src=twsrc%5Etfw)

这是关于 Linux 本地部署方案系列的第 1 篇，将介绍 Minikube——社区构建的、最流行的在本机运行 Kubernetes 的方案。

[Minikube](https://github.com/kubernetes/minikube) 是一个跨平台、社区驱动的 [Kubernetes](https://kubernetes.io/) 发行版，主要面向本地环境使用。它部署一个单节点集群，是在 localhost 上快速跑起一个简单 Kubernetes 集群的极佳选择。

Minikube 被设计为以虚拟机（VM）形式运行，默认的 VM 运行时是 [VirtualBox](https://www.virtualbox.org/)。同时，可扩展性是 Minikube 的关键优势之一，因此它也可以配合 VirtualBox 之外的[驱动](https://minikube.sigs.k8s.io/docs/drivers/)使用。

默认情况下，Minikube 使用 VirtualBox 作为运行虚拟机的运行时。VirtualBox 是跨平台方案，可用于多种操作系统，包括 GNU/Linux、Windows 和 macOS。

与此同时，QEMU/KVM 是 Linux 原生的虚拟化方案，相比 VirtualBox 可能带来一些优势。例如在 GNU/Linux 服务器上使用 KVM 要容易得多，因此你不仅可以在带 GUI 的 Linux 工作站或笔记本上运行单节点 Minikube 集群，也可以在远程无头服务器上运行。

遗憾的是，VirtualBox 与 KVM 无法同时使用，所以如果你已经在某台机器上运行 KVM 工作负载，又想在上面跑 Minikube，那么使用 KVM 驱动的 Minikube 是更好的选择。

在本指南中，我们聚焦于在 Ubuntu 18.04 上用 KVM 驱动运行 Minikube（我使用的是一台运行在 [packet.com](https://www.packet.com) 上的裸金属机器）。

Minikube 的启动链路如下：`minikube` 命令读取驱动配置，通过 `kvm2` 驱动交给 libvirt 创建虚拟机，再在 VM 内用 kubeadm 拉起单节点集群，最后把 kubeconfig 写给宿主机的 `kubectl`。

{{< figure src="/images/posts/kubernetes/272-running-kubernetes-locally-on-linux-with-minikube-now-with-kubernetes-1.14-support/01-flow.svg"
    caption="Minikube + KVM 的启动链路：命令行只负责下发配置，真正的集群跑在 libvirt 管理的虚拟机里，kubectl 通过 kubeconfig 接入。" >}}

## 免责声明

这不是 Minikube 的官方指南。关于运行和使用 Minikube 的详细信息，你可以在它的官方[网页](https://github.com/kubernetes/minikube)上找到，其中覆盖了不同的使用场景、操作系统、环境等。本指南的目的只是提供在 Linux 上用 KVM 运行 Minikube 的清晰、简便的步骤。

## 前置条件

- 任意你喜欢的 Linux（本教程使用 Ubuntu 18.04 LTS，下面所有指令都适用于它。如果你偏好其他 Linux 发行版，请查阅相应文档）
- 已安装并正确配置 `libvirt` 与 QEMU-KVM
- 用于操作 Kubernetes 集群的 Kubernetes CLI（`kubectl`）

### 安装 QEMU/KVM 与 libvirt

*注意：若已安装可跳过*

在继续之前，我们必须确认宿主机器能运行基于 KVM 的虚拟机。这可以用 Ubuntu 提供的 [kvm-ok](https://manpages.ubuntu.com/manpages/bionic/man1/kvm-ok.1.html) 工具轻松检查。

```
sudo apt install cpu-checker && sudo kvm-ok
```

如果运行 `kvm-ok` 后得到下面的输出，说明你的机器可以使用 KVM（否则请检查你的配置）：

```
$ sudo kvm-ok
INFO: /dev/kvm exists
KVM acceleration can be used
```

现在安装 KVM 与 libvirt，并把当前用户加入 `libvirt` 组以获得足够权限：

```
sudo apt install libvirt-clients libvirt-daemon-system qemu-kvm \
    && sudo usermod -a -G libvirt $(whoami) \
    && newgrp libvirt
```

安装 libvirt 之后，你可以用 `virt-host-validate` 工具（libvirt 的一部分）验证宿主机是否满足运行虚拟机的条件。

```
sudo virt-host-validate
```

### 安装 kubectl（Kubernetes CLI）

*注意：若已安装可跳过*

为了管理 Kubernetes 集群，我们需要安装 [kubectl](https://kubernetes.io/docs/reference/kubectl/overview/)，即 Kubernetes CLI 工具。

在 Linux 上推荐的安装方式是下载预编译二进制，并把它移到 `$PATH` 下的某个目录。

```
curl -LO https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl \
    && sudo install kubectl /usr/local/bin && rm kubectl
```

或者，kubectl 也可以用多种不同方式安装（例如以 .deb 或 snap 包安装——查看 [kubectl 文档](https://kubernetes.io/docs/tasks/tools/install-kubectl/) 找到最适合你的方式）。

## 安装 Minikube

### 安装 Minikube 的 KVM 驱动

VM 驱动是本地部署 Minikube 的必要条件。由于本教程选择 KVM 作为 Minikube 驱动，我们用下面的命令安装 KVM 驱动：

```
curl -LO https://storage.googleapis.com/minikube/releases/latest/docker-machine-driver-kvm2 \
    && sudo install docker-machine-driver-kvm2 /usr/local/bin/ && rm docker-machine-driver-kvm2
```

> 💡 **译注**：这个驱动名字里带 `docker-machine`，是因为它复用了 Docker Machine 的驱动接口来创建和管理虚拟机；它并不需要安装 Docker，也不通过 Docker 运行集群。Minikube 把「创建 VM」这件事抽象成驱动接口，才得以同时支持 VirtualBox、KVM、HyperKit 等多种后端。

### 安装 Minikube

现在安装 Minikube 本身：

```
curl -LO https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64 \
    && sudo install minikube-linux-amd64 /usr/local/bin/minikube && rm minikube-linux-amd64
```

### 验证 Minikube 安装

在继续之前，我们需要确认 Minikube 已正确安装。最简单的做法是查看 Minikube 的状态。

```
minikube version
```

### 使用 KVM2 驱动

现在用 Minikube 与 KVM 启动本地 Kubernetes 集群：

```
minikube start --vm-driver kvm2
```

### 把 KVM2 设为 Minikube 的默认 VM 驱动

如果 KVM 是你机器上 Minikube 的唯一驱动，把它设为默认驱动、让 `minikube` 命令少带参数会更方便。下面的命令把 KVM 驱动设为默认：

```
minikube config set vm-driver kvm2
```

现在就可以像平常一样运行 Minikube：

```
minikube start
```

## 验证 Kubernetes 安装

我们来看一下 Kubernetes 集群是否已启动并在运行：

```
kubectl get nodes
```

现在运行一个简单的示例应用（这里用 nginx）：

```
kubectl create deployment nginx --image=nginx
```

再确认 Kubernetes Pod 已正确创建：

```
kubectl get pods
```

## 录屏

[](https://asciinema.org/a/237106)

## 后续步骤

至此，一个基于 Minikube 与 KVM 的 Kubernetes 集群已在你本机上妥善搭建并配置完成。

要继续深入，可以查看项目网站上的 Kubernetes 教程：

- [Hello Minikube](https://kubernetes.io/docs/tutorials/hello-minikube/)

此外，The Linux Foundation/Cloud Native Computing Foundation 的「Introduction to Kubernetes」课程也值得一看，它在 EDX 上免费提供：

- [Introduction to Kubernetes](https://www.edx.org/course/introduction-to-kubernetes)

---

## 总结

- **本地单节点集群的定位**：Minikube 用一台 VM 撑起完整控制平面，适合开发、学习与 CI 场景；它不解决多节点行为（调度打散、节点故障、跨节点网络）的验证问题。
- **Linux 上优先 KVM2**：KVM 原生、性能好、支持无头服务器；VirtualBox 更跨平台但依赖 GUI 环境，且与 KVM 互斥——同一台机器上二者只能选一个。
- **配置落盘比参数更省事**：`minikube config set vm-driver kvm2` 之后，团队里其他人只需 `minikube start`，避免每个人各自记不同的 `--vm-driver`。
- **容易踩的坑**：`usermod -a -G libvirt` 之后必须重新登录或 `newgrp` 才生效，否则 `minikube start` 会报权限不足；另外 Docker 版本更新后 kvm2 驱动偶发不兼容，遇到启动失败先核对驱动与 minikube 的版本组合。
- 一句话概括：在 Linux 上跑本地 Kubernetes，KVM2 + Minikube 1.0 是当时步骤最少、验证最充分的一条路。
