# 搭建运行 Kubernetes 的树莓派集群：安装篇（第二部分）

> 原文标题：Creating a Raspberry Pi cluster running Kubernetes, the installation (Part 2)
> 原文链接：https://kubernetes.io/blog/2015/12/creating-raspberry-pi-cluster-running/
> 发布日期：2015-12-22
> 原文作者：Arjen Wassink（Quintor）

---

## 核心要点

- 这是两篇系列的第二篇：第一篇列采购清单，本篇在 HypriotOS 上把 Kubernetes 真正跑起来，用的镜像是 `hypriot-rpi-20151004-132414`。
- 前提是三件事：每块 Pi 装好 HypriotOS、交换机接上外网让 DHCP 分配 IP、给每块 Pi 设唯一 hostname（Hypriot 上改 `/boot/occidentalis.txt` 而不是 `/etc/hostname`）。
- 之所以能跑，是因为 Brendan Burns 提供了 ARM 版 Kubernetes 组件，镜像在 Google Container Registry 上，例如 `gcr.io/google_containers/hyperkube-arm:v1.1.2`。
- 安装方式是「容器化」而非直接装在系统上：master 装 5 个 systemd 服务，worker 装 4 个，用 systemd 保证 etcd → flannel → docker 的启动顺序，并让节点重启后自动拉起。
- 关键设计是**两个 Docker daemon**：`docker-bootstrap.service` 先起 etcd 与 flannel，因为 flannel 必须在标准 daemon 之前提供网络；标准 `docker.service` 则以 flannel 为网桥。
- 验证路径很短：`kubectl get nodes` 看到 `127.0.0.1` 为 Ready，`kubectl run busybox` 起 pod，`kubectl expose` 用 master 的 IP 作 external IP 对外暴露，最后 `kubectl scale --replicas=2` 把第二个 pod 调度到新加的 worker 上。

## 导读

这是一篇「手把手」的安装记录，回答的问题是：手上已经有几块装了 HypriotOS 的树莓派，怎么把它们组成一个能跑 Kubernetes 1.1 的集群？答案不是一个二进制安装包，而是一组 systemd 服务加两个 Docker daemon 的编排——作者把这段繁琐的启动顺序固化成了 `k8s-on-rpi` 仓库里的两个脚本。文章给出的验证步骤非常具体，包括该看到几个 docker 进程、哪些容器必须 Up、`kubectl get nodes` 的输出长什么样。读完之后你能理解 2015 年「容器化部署 Kubernetes」的典型形态（hyperkube 单镜像跑所有组件）、ARM 平台的额外门槛，以及为什么 flannel 必须抢在 Docker 之前起来。

---

在 Devoxx Belgium 和 Devoxx Morocco 上，[Ray Tsang](https://twitter.com/saturnism) 和我（[Arjen Wassink](https://twitter.com/ArjenWassink)）展示了我们在 Quintor 搭建的一个树莓派集群，上面跑着 HypriotOS、Docker 和 Kubernetes。虽然演讲收获了很多称赞，但最常见的问题是如何自己搭一个 Pi 集群！我们就来做这件事，分两部分。[第一部分讲集群的采购清单](https://kubernetes.io/blog/2015/11/creating-a-Raspberry-Pi-cluster-running-Kubernetes-the-shopping-list-Part-1)，这第二部分会告诉你怎么把 Kubernetes 跑起来……

现在你的树莓派集群已经装好了，是时候在上面跑点软件了。正如前一篇博客提到的，这个教程基于面向 ARM 处理器的 Hypriot Linux 发行版，主要原因是它自带对 Docker 的支持。本教程用的是[这个版本的 Hypriot](http://downloads.hypriot.com/hypriot-rpi-20151004-132414.img.zip)，所以如果你用其他版本的 Hypriot 遇到问题，请考虑换回我用的这个版本。

第一步是确认每块 Pi 都跑着 Hypriot，如果还没装，请看它们的[入门指南](http://blog.hypriot.com/getting-started-with-docker-on-your-arm-device/)。同时把集群交换机接到网络上，保证能上互联网，并且每块 Pi 都能通过 DHCP 分配到 IP 地址。因为我们要跑多块 Pi，给每块设一个唯一的 hostname 比较实用。为了方便，我把我的 Pi 重命名为 rpi-master、rpi-node-1、rpi-node-2 等。注意在 Hypriot 上，hostname 是通过编辑 `/boot/occidentalis.txt` 文件设置的，不是 `/etc/hostname`。你也可以用 Hypriot 的刷写工具设置 hostname。

在 Pi 上跑软件最重要的一点，是有可用的 ARM 发行版。多亏了 [Brendan Burns](https://twitter.com/brendandburns)，[Google Cloud Registry](https://cloud.google.com/container-registry/docs/) 上有 ARM 版的 Kubernetes 组件。这很棒。第二个门槛是怎么安装 Kubernetes。有两种方式：直接装在系统上，或者装在 Docker 容器里。虽然容器方式的支持还是实验性状态，我还是选了它，因为这样能让你安装 Kubernetes 更容易。Kubernetes 需要在一个节点上跑好几个进程（etcd、flannel、kubectl 等），而这些进程必须按特定顺序启动。为了简化这件事，提供了 systemd 服务来按正确的方式启动必需的进程。systemd 服务还能保证节点（重新）启动时 Kubernetes 会被拉起来。为了让安装真正简单，我为 master 节点和 worker 节点各写了一个简单的安装脚本。所有东西都在 [GitHub](https://github.com/awassink/k8s-on-rpi) 上。那我们现在开始吧！

### 安装 Kubernetes master 节点

首先我们在 master 节点上安装 Kubernetes，稍后再把 worker 节点加入集群。基本上就是下载 git 仓库内容、执行安装脚本。

```
$ curl -L -o k8s-on-rpi.zip https://github.com/awassink/k8s-on-rpi/archive/master.zip

$ apt-get update

$ apt-get install unzip

$ unzip k8s-on-rpi.zip

$ k8s-on-rpi-master/install-k8s-master.sh
```

安装脚本会安装五个服务：

- `docker-bootstrap.service` —— 一个独立的 Docker daemon，用来跑 etcd 和 flannel，因为出于网络配置的原因，flannel 必须在标准 Docker daemon（`docker.service`）之前就开始运行。
- `k8s-etcd.service` —— etcd 服务，用于存放 flannel 和 kubelet 的数据。
- `k8s-flannel.service` —— flannel 进程，为集群内所有节点提供 overlay 网络。
- `docker.service` —— 标准 Docker daemon，但以 flannel 作为网络网桥。它负责运行所有 Docker 容器。
- `k8s-master.service` —— Kubernetes master 服务，提供集群功能。

下图是这五个服务之间的依赖关系——注意最底下那个「独立 daemon」是整条链能成立的前提：

{{< figure src="/images/posts/kubernetes/042-creating-raspberry-pi-cluster-running/01-layers.svg" caption="master 节点上的五个 systemd 服务：flannel 必须先于标准 Docker daemon 提供网络，因此 etcd 与 flannel 被放在独立的 bootstrap daemon 上。" >}}

这套安装流程的基本细节也记录在 Kubernetes 的 [Getting Started Guide](https://github.com/kubernetes/kubernetes/blob/release-1.1/docs/getting-started-guides/docker-multinode/master.md) 里。请查阅它，以便更深入地了解多节点 Kubernetes 集群是怎么搭起来的。

我们来检查一下是否一切正常。必须有两个 docker daemon 进程在跑。

```
$ ps -ef|grep docker
root       302     1  0 04:37 ?        00:00:14 /usr/bin/docker daemon -H unix:///var/run/docker-bootstrap.sock -p /var/run/docker-bootstrap.pid --storage-driver=overlay --storage-opt dm.basesize=10G --iptables=false --ip-masq=false --bridge=none --graph=/var/lib/docker-bootstrap

root       722     1 11 04:38 ?        00:16:11 /usr/bin/docker -d -bip=10.0.97.1/24 -mtu=1472 -H fd:// --storage-driver=overlay -D
```

etcd 和 flannel 容器必须处于 Up 状态。

```
$ docker -H unix:///var/run/docker-bootstrap.sock ps

CONTAINER ID        IMAGE                        COMMAND                  CREATED             STATUS              PORTS               NAMES

4855cc1450ff        andrewpsuedonym/flanneld     "flanneld --etcd-endp"   2 hours ago         Up 2 hours                              k8s-flannel

ef410b986cb3        andrewpsuedonym/etcd:2.1.1   "/bin/etcd --addr=127"   2 hours ago         Up 2 hours                              k8s-etcd
```

hyperkube 的 kubelet、apiserver、scheduler、controller 和 proxy 必须处于 Up 状态。

```
$ docker ps

CONTAINER ID        IMAGE                                           COMMAND                  CREATED             STATUS              PORTS               NAMES

a17784253dd2        gcr.io/google\_containers/hyperkube-arm:v1.1.2   "/hyperkube controller"   2 hours ago         Up 2 hours                              k8s\_controller-manager.7042038a\_k8s-master-127.0.0.1\_default\_43160049df5e3b1c5ec7bcf23d4b97d0\_2174a7c3

a0fb6a169094        gcr.io/google\_containers/hyperkube-arm:v1.1.2   "/hyperkube scheduler"   2 hours ago         Up 2 hours                              k8s\_scheduler.d905fc61\_k8s-master-127.0.0.1\_default\_43160049df5e3b1c5ec7bcf23d4b97d0\_511945f8

d93a94a66d33        gcr.io/google\_containers/hyperkube-arm:v1.1.2   "/hyperkube apiserver"   2 hours ago         Up 2 hours                              k8s\_apiserver.f4ad1bfa\_k8s-master-127.0.0.1\_default\_43160049df5e3b1c5ec7bcf23d4b97d0\_b5b4936d

db034473b334        gcr.io/google\_containers/hyperkube-arm:v1.1.2   "/hyperkube kubelet -"   2 hours ago         Up 2 hours                              k8s-master

f017f405ff4b        gcr.io/google\_containers/hyperkube-arm:v1.1.2   "/hyperkube proxy --m"   2 hours ago         Up 2 hours                              k8s-master-proxy
```

> 💡 **译注**：为什么非要两个 Docker daemon？因为 flannel 要接管容器网络，而 Docker 在启动时就会创建 `docker0` 网桥并写 iptables 规则；如果 flannel 晚于 Docker 启动，它改不了已经建好的网络，pod 之间就不通。所以常规做法是：第一个 daemon 用 `--bridge=none --iptables=false`（参数见上面第一条 `ps` 输出）只跑 etcd 和 flannel 这两个「基础设施容器」，等 flannel 拿到子网、写好路由之后，第二个 daemon 再用 `--bip=10.0.97.1/24` 和 flannel 分配到的网段启动，业务容器全部跑在它上面。这个「bootstrap daemon」模式在当年几乎所有容器化部署方案里都能看到。

### 在集群上部署第一个 pod 和 service

看起来一切正常之后，我们就能用 kubectl 访问 Kubernetes 集群的 master 节点了。ARM 版 kubectl 可以从 googleapis 存储下载。`kubectl get nodes` 会显示哪些集群节点已注册及其状态。master 节点的名字是 127.0.0.1。

```
$ curl -fsSL -o /usr/bin/kubectl https://dl.k8s.io/release/v1.1.2/bin/linux/arm/kubectl

$ kubectl get nodes

NAME              LABELS                                   STATUS    AGE

127.0.0.1         kubernetes.io/hostname=127.0.0.1         Ready      1h
```

测试集群的一个简单办法是跑一个 ARM 版的 busybox docker 镜像。可以用 `kubectl run` 把镜像作为容器跑在一个 pod 里。`kubectl get pods` 会显示已注册的 pod 及其状态。

```
$ kubectl run busybox --image=hypriot/rpi-busybox-httpd

$ kubectl get pods -o wide

NAME                   READY     STATUS    RESTARTS   AGE       NODE

busybox-fry54          1/1       Running   1          1h        127.0.0.1

k8s-master-127.0.0.1   3/3       Running   6          1h        127.0.0.1
```

现在 pod 跑起来了，但应用还不能被普遍访问。要让它可访问，需要创建一个 service。cluster IP 地址是 service 在集群内可用的 IP 地址。用你 master 节点的 IP 地址作为 external IP，service 就能从集群外部访问了（例如在我的例子里是 `http://192.168.192.161`）。

```
$ kubectl expose rc busybox --port=90 --target-port=80 --external-ip=<ip-address-master-node>

$ kubectl get svc

NAME         CLUSTER_IP   EXTERNAL_IP       PORT(S)   SELECTOR      AGE

busybox      10.0.0.87    192.168.192.161   90/TCP    run=busybox   1h

kubernetes   10.0.0.1     <none>            443/TCP   <none>        2h

$ curl http://10.0.0.87:90/
```

```
<html>

<head><title>Pi armed with Docker by Hypriot</title>

  <body style="width: 100%; background-color: black;">

    <div id="main" style="margin: 100px auto 0 auto; width: 800px;">

      <img src="pi_armed_with_docker.jpg" alt="pi armed with docker" style="width: 800px">

    </div>

  </body>

</html>
```

### 安装 Kubernetes worker 节点

下一步是在每个 worker 节点上安装 Kubernetes，并把它加入集群。这同样基本上就是下载 git 仓库内容、执行安装脚本。不过在这个安装中，需要事先把 `k8s.conf` 文件复制过去，并编辑成包含 master 节点的 IP 地址。

```
$ curl -L -o k8s-on-rpi.zip https://github.com/awassink/k8s-on-rpi/archive/master.zip

$ apt-get update

$ apt-get install unzip

$ unzip k8s-on-rpi.zip

$ mkdir /etc/kubernetes

$ cp k8s-on-rpi-master/rootfs/etc/kubernetes/k8s.conf /etc/kubernetes/k8s.conf
```

### 把 /etc/kubernetes/k8s.conf 里的 IP 地址改成 master 节点的地址

```
$ k8s-on-rpi-master/install-k8s-worker.sh
```

安装脚本会安装四个服务。它们和 master 节点上的服务很像，区别是不再跑 etcd 服务，并且 kubelet 服务被配置为 worker 节点。

worker 节点上的服务全部起来之后，我们可以在 master 节点上确认该节点已加入集群。

```
$ kubectl get nodes

NAME              LABELS                                   STATUS    AGE

127.0.0.1         kubernetes.io/hostname=127.0.0.1         Ready     2h

192.168.192.160   kubernetes.io/hostname=192.168.192.160   Ready     1h

$ kubectl scale --replicas=2 rc/busybox

$ kubectl get pods -o wide

NAME                   READY     STATUS    RESTARTS   AGE       NODE

busybox-fry54          1/1       Running   1          1h        127.0.0.1

busybox-j2slu          1/1       Running   0          1h        192.168.192.160

k8s-master-127.0.0.1   3/3       Running   6          2h        127.0.0.1
```

### 享受你的 Kubernetes 集群吧！

恭喜！你现在有一个跑起来的 Kubernetes 树莓派集群，可以开始玩 Kubernetes、开始学习了。看看 [Kubernetes User Guide](https://github.com/kubernetes/kubernetes/blob/master/docs/user-guide/README.md)，了解你能做的所有事情。另外别忘了偶尔拔一下插头，就像 Ray 和我那样 :-)

## 总结

- ARM 平台的门槛不是编译而是镜像：`hyperkube-arm` 单个镜像装下了 apiserver、scheduler、controller-manager、kubelet、proxy 五个组件，`kubectl` 也要单独装 ARM 版。
- 两个 Docker daemon 的设计是全篇的核心机制：bootstrap daemon 用 `--bridge=none --iptables=false` 只跑 etcd 与 flannel，标准 daemon 再以 flannel 网段为 `--bip` 承载业务容器。
- 启动顺序是硬约束（etcd → flannel → docker → master），作者用 systemd 的依赖关系把它固化下来，顺带解决了重启后自动恢复。
- 验证要按层来：先看进程数，再看 bootstrap daemon 里的容器，再看标准 daemon 里的五个 hyperkube 容器，最后才用 `kubectl get nodes` / `get pods` 确认控制面可用。
- 容易踩的坑：Hypriot 的 hostname 在 `/boot/occidentalis.txt` 而非 `/etc/hostname`；worker 安装前必须先改 `k8s.conf` 里的 master IP，否则 kubelet 找不到 apiserver；`kubectl expose` 用的是已经废弃的 `rc` 语义与 `--external-ip`，这些在现代 Kubernetes 上都不再适用。
