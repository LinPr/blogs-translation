# WasmEdge 与 OpenYurt 把云计算带到边缘

> 原文标题：WasmEdge and OpenYurt bring cloud computing to the edge
> 原文链接：https://www.cncf.io/blog/2022/02/07/wasmedge-and-openyurt-bring-cloud-computing-to-the-edge/
> 发布日期：2022-02-07

---

## 核心要点

- 标准 Kubernetes 直接上边缘会撞四堵墙：边缘设备资源受限、通常没有公网 IP、经常离线、且常走非 TCP 网络。
- OpenYurt 解决的是「把 Kubernetes 延伸到边缘」这一层：它用上游 Kubernetes API 交付、管理和监控边缘工作负载，是 CNCF Sandbox 项目，最初由阿里巴巴创建。
- 但 OpenYurt 之上还有一层问题没解决：典型 Linux 容器镜像动辄以 GB 计、启动要数秒，对小型边缘设备仍然太重。
- 答案是 OCI 兼容、Kubernetes 兼容的 WebAssembly 运行时 WasmEdge：capability 沙箱、几乎不假设宿主 OS 提供什么、前端支持多语言，甚至能跑在 seL4 这类 RTOS 上。
- 落地路径是把 containerd 的默认 runtime 从 runc 换成支持 WasmEdge 的 crun，再由 OpenYurt 用 `module.wasm.image/variant=compat` 这个 pod annotation 触发 Wasm 执行。
- 原文跑通的是一次 demo：两台机器（master 跑 K8s、node 跑 OpenYurt），用 `kubectl run` 启动一个 `.wasm` 容器并在控制台拿到输出。

## 导读

这篇文章回答的是「云原生的容器化应用能不能真的跑到边缘设备上」，以及「为什么标准 Kubernetes 加 Linux 容器这条路走不通」。作者把障碍拆成两层：编排层用 OpenYurt 解决，运行时层用 WasmEdge 解决。文章的后半部分是完整的可复现步骤——关 swap、装 containerd、装 WasmEdge、自己编译带 WasmEdge 支持的 crun、转换集群、最后跑一个 wasm 容器。读完你能理解边缘运行时的选型逻辑，也能照着步骤在一台 Ubuntu 机器上加一台边缘节点把这个栈搭起来。

---

[边缘计算](https://en.wikipedia.org/wiki/Edge_computing)是一种分布式应用架构，把计算资源（例如 CPU 和存储）放在接近数据源头的位置。这样一来，它能为大量应用带来低延迟、高性能与安全性的优势。

不过，和数据中心里的云计算类似，边缘计算同样面临挑战：工作负载要在异构设备与异构网络之间分发、管理、编排。在云端，基于容器的方案已经成为开发者应对这些挑战的流行选择。于是开发者现在把 Kubernetes（k8s）和容器这类方案也带到了边缘计算。可惜的是，k8s 与 Linux 容器都不是为边缘计算设计的。

标准 k8s 用在边缘上，潜在问题包括以下几点。

- 边缘设备的计算、存储和网络资源都有限。在边缘设备上跑一个完整的 K8s 节点，往往太耗资源。
- K8s 只管理拥有公网 IP 的设备。但许多边缘设备并不暴露公网 IP。
- 边缘设备经常离线，而标准 k8s 要求它的 pod 始终保持连接。
- 边缘设备经常通过非 TCP 网络连接，需要专门的网络接口才能与 k8s 管理端通信。

因此，开发者做出了专为边缘计算设计的 Kubernetes 发行版。其中领先的边缘优化 k8s 发行版是 [OpenYurt](https://openyurt.io/)。它最初由阿里巴巴创建，是 CNCF Sandbox 项目，是一个拥抱上游 Kubernetes 强大编排能力的开放平台。这样一来，用户可以用同一套上游 Kubernetes API 来交付、管理和监控边缘工作负载。

即便有了 [OpenYurt](https://openyurt.io/) 这样的边缘优化 k8s 发行版，标准 Linux 容器对于在小设备上运行边缘工作负载来说仍然太重。典型 Linux 容器镜像的体积常在 GB 级别，用满一个 CPU 核心启动需要数秒。考虑到典型边缘应用本身很简单，Linux 容器在受限设备上占用的存储、CPU 和电池资源都过多。此外，Linux 容器应用在边缘设备上既不可移植，也不安全。

[OCI 兼容且 Kubernetes 兼容](https://wasmedge.org/book/en/kubernetes.html)的轻量 WebAssembly 运行时（例如 [WasmEdge](https://wasmedge.org/)）是边缘容器化应用[替代 Linux 容器](https://wasmedge.org/wasm_linux_container/)的更好选择。WasmEdge 提供基于 capability 的安全沙箱，对底层 OS 服务做极少的假设，同时前端支持[多种编程语言](https://wasmedge.org/book/en/dev.html)。除 Linux、macOS、Windows 之外，WasmEdge 甚至可以运行在 Linux Foundation 的 [seL4](https://wasmedge.org/book/en/os/sel4.html) 这类 RTOS 上。

[OpenYurt](https://github.com/openyurtio/openyurt) 与 [WasmEdge](https://github.com/WasmEdge/WasmEdge) 团队合作，展示了如何用 OpenYurt 在边缘集群里管理 WasmEdge 应用。OpenYurt 与 WasmEdge 终于能把云原生的容器化应用带到边缘计算了！我们开始吧。

> 💡 **译注**：这里的分工值得说清——OpenYurt 改的是「编排面」，它让 kube-apiserver 能管到没有公网 IP、可能离线的节点；WasmEdge 改的是「执行面」，它让落到节点上的工作负载变小。两者不重叠，缺一个都不成立：只有 OpenYurt，镜像还是 GB 级、启动还是数秒；只有 WasmEdge，云端根本不知道该把 pod 调度到哪个离线节点上。这也是为什么原文的安装顺序是 containerd → WasmEdge → crun → OpenYurt → K8s，自底向上。

## 用 OpenYurt 管理 WasmEdge

OpenYurt 在云服务器上用一个集中的 Kubernetes 控制面来管理多个边缘节点。此外，它把上游 Kubernetes 扩展到边缘。在这个 demo 里，我们准备两台机器：一台叫 Master，跑 K8s；另一台叫 Node，跑 OpenYurt。

整体工作流如下图所示。

{{< figure src="/images/posts/cncf/181-wasmedge-and-openyurt-bring-cloud-computing-to-the-edge/01-stack.svg" caption="边缘节点的运行时栈：kubelet 通过 CRI 调 containerd，containerd 用 crun 这个 runtime，crun 加载 WasmEdge 执行 .wasm，OpenYurt 的 YurtHub 则在节点与云端 apiserver 之间做流量代理。" >}}

本文余下部分会覆盖在 OpenYurt 中运行 WasmEdge 应用所需的整套工具链安装与配置步骤。

### 开始之前

先关闭 master 与 node 的 swap 空间。

```
sudo swapoff -a
//verify   
free -m
```

接下来配置 node 的 /etc/hosts。

然后加载 br\_netfilter 内核模块并修改内核参数。

```
//load the module
sudo modprobe br_netfilter
//verify   
lsmod | grep br_netfilter
// create k8s.conf
cat <<EOF | sudo tee /etc/sysctl.d/k8s.conf
net.bridge.bridge-nf-call-ip6tables = 1
net.bridge.bridge-nf-call-iptables = 1
EOF
sudo sysctl --system
```

最后设置 rp-filter 的取值——把 /etc/sysctl.d/10-network-security.conf 里两个参数的值从 2 调成 1，并把 /proc/sys/net/ipv4/ip\_forward 设为 1。

```
sudo vi /etc/sysctl.d/10-network-security.confecho 1 > /proc/sys/net/ipv4/ip_forward
sudo sysctl --system
```

### 安装 containerd

在边缘节点上用以下命令安装 containerd。

```
export VERSION="1.5.7"
echo -e "Version: $VERSION"
echo -e "Installing libseccomp2 ..."
sudo apt install -y libseccomp2
echo -e "Installing wget"
sudo apt install -y wget

wget https://github.com/containerd/containerd/releases/download/v${VERSION}/cri-containerd-cni-${VERSION}-linux-amd64.tar.gz
wget https://github.com/containerd/containerd/releases/download/v${VERSION}/cri-containerd-cni-${VERSION}-linux-amd64.tar.gz.sha256sum
sha256sum --check cri-containerd-cni-${VERSION}-linux-amd64.tar.gz.sha256sum

sudo tar --no-overwrite-dir -C / -xzf cri-containerd-cni-${VERSION}-linux-amd64.tar.gz
sudo systemctl daemon-reload
```

由于 crun 项目原生支持 WasmEdge，我们只需要为 runc 配置 containerd 配置。所以要把 /etc/containerd/config.toml 里的 runc 参数改成 curn，并加上 pod\_annotation。

```
sudo mkdir -p /etc/containerd/
sudo bash -c "containerd config default > /etc/containerd/config.toml"
wget https://raw.githubusercontent.com/second-state/wasmedge-containers-examples/main/containerd/containerd_config.diff
sudo patch -d/ -p0 < containerd_config.diff
```

之后重启 containerd 让配置生效。

```
systemctl start containerd
```

### 安装 WasmEdge

用[简单安装脚本](https://wasmedge.org/book/en/start/install.html)在边缘节点上安装 WasmEdge。

```
curl -sSf https://raw.githubusercontent.com/WasmEdge/WasmEdge/master/utils/install.sh | bash
```

### 编译并安装 crun

我们需要一个支持 WasmEdge 的 crun 二进制放在边缘节点上。目前最直接的做法是从源码自行编译。先确认 Ubuntu 20.04 上 crun 的依赖都装好了。其他 Linux 发行版请[看这里](https://github.com/containers/crun#readme)。

```
sudo apt update
sudo apt install -y make git gcc build-essential pkgconf libtool \
  libsystemd-dev libprotobuf-c-dev libcap-dev libseccomp-dev libyajl-dev \
  go-md2man libtool autoconf python3 automake
```

接下来配置、编译并安装带 WasmEdge 支持的 crun 二进制。

```
git clone https://github.com/containers/crun
cd crun
./autogen.sh
./configure --with-wasmedge
make
sudo make install
```

### 安装 OpenYurt

现在可以在边缘节点上安装 OpenYurt，由它来管理底下这套 containerd、crun 与 wasmedge 的栈。

搭建 OpenYurt 集群最省事的办法是去 OpenYurt Experience Center。你只需要注册一个测试账号，就能拿到一个 OpenYurt 集群。然后用 `yurtctl join` 命令行加入一个边缘节点。详见[这里](https://openyurt.io/docs/installation/openyurt-experience-center/overview/)。

另一种做法是按下文指南从零搭建 OpenYurt 集群。

**安装 yurtctl**

用以下命令行安装 yurtctl。yurtctl 这个 CLI 工具帮助安装/卸载 OpenYurt，也能把标准 Kubernetes 集群转换成 OpenYurt 集群。

```
git clone https://github.com/openyurtio/openyurt.git
cd openyurt
make build WHAT=cmd/yurtctl
```

**安装 OpenYurt 组件**

OpenYurt 包含若干组件。YurtHub 是节点上组件与 kube-apiserver 之间的流量代理，边缘侧的 YurtHub 会缓存云端返回的数据。Yurt controller 补充了上游的 node controller，以支持边缘计算的需求。TunnelServer 通过反向代理与每个边缘节点上运行的 TunnelAgent 守护进程相连，在云端控制面与连接在内网的边缘节点之间建立安全的网络访问。更详细的信息可以参考 [OpenYurt 文档](https://github.com/openyurtio/openyurt)。

```
yurtctl convert --deploy-yurttunnel --cloud-nodes oy-master --provider kubeadm\
--yurt-controller-manager-image="openyurt/yurt-controller-manager:v0.5.0"\
--yurt-tunnel-agent-image="openyurt/yurt-tunnel-agent:v0.5.0"\
--yurt-tunnel-server-image="openyurt/yurt-tunnel-server:v0.5.0"\
--node-servant-image="openyurt/node-servant:latest"\
--yurthub-image="openyurt/yurthub:v0.5.0"
```

这里需要把 openyurt/node-server-version 改成 latest：`–node-servant-image="openyurt/node-servant:latest"`

### 安装 K8s

最后，在 master 节点上安装并启动一个 k8s 控制器。我们把它配置成启动时加入那个 OpenYurt 节点。

```
$ sudo apt-get update && sudo apt-get install -y ca-certificates curl software-properties-common apt-transport-https
// add K8s source
$ curl -s https://mirrors.aliyun.com/kubernetes/apt/doc/apt-key.gpg | sudo apt-key add -
$ sudo tee /etc/apt/sources.list.d/kubernetes.list <<EOF
$ deb https://mirrors.aliyun.com/kubernetes/apt/ kubernetes-xenial main
// install K8s compoents 1.18.9
$ sudo apt-get update && sudo apt-get install -y kubelet=1.18.9-00 kubeadm=1.18.9-00 kubectl=1.18.9-00
// Initialize the master node
$ sudo kubeadm init --pod-network-cidr 172.16.0.0/16 \
--apiserver-advertise-address=192.168.3.167 \
--image-repository registry.cn-hangzhou.aliyuncs.com/google_containers
// join the work node
$ kubeadm join 192.168.3.167:6443 --token 3zefbt.99e6denc1cxpk9fg \
  --discovery-token-ca-cert-hash sha256:8077d4e7dd6eee64a999d56866ae4336073ed5ffc3f23281d757276b08b9b195
```

### 跑一个简单的 WebAssembly 应用

接下来，我们通过 Kubernetes 集群把一个 WebAssembly 程序作为 pod 里的容器跑起来。这一节先从 Docker hub 拉取这个基于 WebAssembly 的容器镜像。如果你想了解如何编译、打包并把 WebAssembly 程序作为容器镜像发布到 Docker hub，请参考 [WasmEdge Book](https://wasmedge.org/book/en/kubernetes/demo/wasi.html)。

在 master 节点的另一个终端窗口里执行以下命令，开始使用这个集群。

```
root@master:~# kubectl cluster-info
Kubernetes master is running at https://192.168.3.167:6443
KubeDNS is running at https://192.168.3.167:6443/api/v1/namespaces/kube-system/services/kube-dns:dns/proxy
```

要进一步调试和诊断集群问题，请使用 `kubectl cluster-info dump`。

因为 kubectl 1.18.9 缺少 annotations 参数，这里需要调整命令行。如果你用的是 OpenYurt Experience Center（默认 OpenYurt 0.6.0 与 Kubernetes 1.20.11），请参考 WasmEdge book 里的 [Kubernetes 章节](https://wasmedge.org/book/en/kubernetes/kubernetes.html)来运行 wasm 应用。

```
// kubectl 1.18.9$ sudo kubectl run -it --rm --restart=Never wasi-demo --image=hydai/wasm-wasi-example:with-wasm-annotation  --overrides='{"kind":"Pod","metadata":{"annotations":{"module.wasm.image/variant":"compat"}} , "apiVersion":"v1", "spec": {"hostNetwork": true}}' /wasi_example_main.wasm 50000000
// kubectl 1.20.11$ ​​sudo kubectl run -it --rm --restart=Never wasi-demo --image=hydai/wasm-wasi-example:with-wasm-annotation --annotations="module.wasm.image/variant=compat" --overrides='{"kind":"Pod", "apiVersion":"v1", "spec": {"hostNetwork": true}}' /wasi_example_main.wasm 50000000
```

容器化应用的输出会打印到控制台。所有 Kubernetes 版本上的输出都一样。

```
Random number: 1123434661
Random bytes: [25, 169, 202, 211, 22, 29, 128, 133, 168, 185, 114, 161, 48, 154, 56, 54, 99, 5, 229, 161, 225, 47, 85, 133, 90, 61, 156, 86, 3, 14, 10, 69, 185, 225, 226, 181, 141, 67, 44, 121, 157, 98, 247, 148, 201, 248, 236, 190, 217, 245, 131, 68, 124, 28, 193, 143, 215, 32, 184, 50, 71, 92, 148, 35, 180, 112, 125, 12, 152, 111, 32, 30, 86, 15, 107, 225, 39, 30, 178, 215, 182, 113, 216, 137, 98, 189, 72, 68, 107, 246, 108, 210, 148, 191, 28, 40, 233, 200, 222, 132, 247, 207, 239, 32, 79, 238, 18, 62, 67, 114, 186, 6, 212, 215, 31, 13, 53, 138, 97, 169, 28, 183, 235, 221, 218, 81, 84, 235]
Printed from wasi: This is from a main function
This is from a main function
The env vars are as follows.
The args are as follows.
/wasi_example_main.wasm
50000000
File content is This is in a file
pod "wasi-demo" deleted
```

现在可以通过 Kubernetes 命令行查看 pod 状态。

```
crictl ps -a
```

你能在日志里看到从调度到运行这个 WebAssembly 工作负载的事件。

```
CONTAINER           IMAGE               CREATED             STATE               NAME                 ATTEMPT             POD ID
0c176ed65599a       0423b8eb71e31       8 seconds ago       Exited              wasi-demo
```

## 下一步

[WasmEdge](https://github.com/WasmEdge/WasmEdge) 与 [OpenYurt](https://github.com/openyurtio/openyurt) 协同工作，把 Kubernetes 的全部好处带到边缘计算。在这个例子里，我们演示了一个非常简单的用例，只是触及了这套方案可能性的表层。请在 GitHub 上关注这两个项目以获取我们合作的最新进展；如果你有应用能从这种方案中受益，我们也非常想听到。

- WasmEdge GitHub 仓库：<https://github.com/WasmEdge/WasmEdge>
- OpenYurt GitHub 仓库：<https://github.com/openyurtio/openyurt>

---

## 总结

- **问题是两层的，别只看一层**：编排层是「云端管不到离线、无公网 IP 的节点」，运行时层是「镜像 GB 级、启动数秒」。OpenYurt 只管第一层，WasmEdge 只管第二层。
- **接缝在 CRI 之下**：整个方案的巧妙之处是没有任何地方需要 Kubernetes 感知 Wasm。kubelet 照常走 CRI 调 containerd，containerd 照常调 runtime，只是这个 runtime 是支持 WasmEdge 的 crun。云原生工具链一行都不用改。
- **触发靠 annotation**：`module.wasm.image/variant=compat` 这个 pod annotation 是「这个镜像该用 crun 的 Wasm 路径跑」的开关。它也是原文里唯一需要按 kubectl 版本调试的地方——1.18.9 没有 `--annotations` 参数，只能塞进 `--overrides`。
- **适用边界**：适合「单机资源受限 + 应用逻辑简单 + 希望复用 Kubernetes 交付链路」的边缘场景。反过来说，如果应用需要大量 POSIX 系统调用、依赖特定的 Linux 库，那 Wasm 这一层会顶到天花板。
- **容易踩的坑**：`yurtctl convert` 里的 node-servant 镜像必须显式指到 `latest`；swap 不关、`br_netfilter` 不加载，kubeadm 阶段就会失败；crun 必须自己编译并带 `--with-wasmedge`，发行版自带的那个不支持。
- 一句话：OpenYurt 让边缘节点「可被编排」，WasmEdge 让边缘工作负载「可被放下」，两件事凑齐了才算云原生到了边缘。
