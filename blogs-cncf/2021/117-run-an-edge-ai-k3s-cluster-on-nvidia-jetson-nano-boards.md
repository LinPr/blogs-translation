# 在 NVIDIA Jetson Nano 开发板上跑一个边缘 AI K3s 集群

> 原文标题：Run an Edge AI K3s Cluster on NVIDIA Jetson Nano Boards
> 原文链接：https://www.cncf.io/blog/2021/03/31/run-an-edge-ai-k3s-cluster-on-nvidia-jetson-nano-boards/
> 发布日期：2021-03-31
> 原文作者：Carlos Crisóstomo Vals

---

## 核心要点

- 用两块 NVIDIA Jetson Nano（ARM64）+ K3s v1.19.7+k3s1 就能搭出带完整 GPU 加速的边缘 AI 集群，硬件成本是消费级开发板级别。
- 关键难点不在 Kubernetes，而在把 GPU 透传进容器：必须在 K3s 的 containerd 里挂上 `nvidia-container-runtime`，否则 Pod 里看不到 GPU。
- K3s 的 `/var/lib/rancher/k3s/agent/etc/containerd/config.toml` **每次启动都会重新生成**，改它无效；要改必须写成同目录下的 `config.toml.tmpl` 模板。
- GPU 可用性按 Docker → containerd(ctr) → K3s Pod 三级验证，逐级排除问题；`deviceQuery` 返回 `Result = PASS` 即说明链路打通。
- 官方 L4T r32.5 没有 TensorFlow 镜像，需自己基于 `nvcr.io/nvidia/l4t-base:r32.5.0` 构建（TensorFlow 通过 NVIDIA 的 `redist/jp/v45` 源安装）。
- 这套环境是 PoC 定位：2 节点、microSD 卡、8GB swap，可克隆卡扩容，但不应直接照搬为生产集群。

## 导读

这是一篇完整的动手实录：作者想在本地跑通「带 GPU 的边缘 AI 集群」，于是拿两块 Jetson Nano 装 K3s，逐步验证 Docker、containerd 和 Kubernetes 三层能否都访问到 GPU。文章的价值在于把「为什么 Pod 里没有 GPU」这个最常见的坑拆开了——一边是 L4T 里的 `nvidia-container-runtime`，另一边是 K3s 每次启动都会覆盖的 containerd 配置，两者必须在模板文件里接上。读完你能照着命令复现整个集群，也能明白每个配置项解决的是哪一层的问题。

---

## 边缘人工智能概念验证简介

多年来我与不少客户合作过，他们想在产品（大多是嵌入式硬件）里用人工智能（AI），最后却不得不依赖云端。随着近年嵌入式平台的进步，这种依赖正在逐步消失，于是有了所谓的边缘 AI。

结合我的职业背景与对这个领域的个人兴趣，我想做一个最前沿的概念验证平台，要求是：

- 标准化、低成本、带 GPU 加速的货架硬件
- 软件尽可能标准化、开源
- 硬件与软件层面都易于扩展（工作负载分发与资源优化）
- 易于与现有云基础设施和工具集成
- 搭建、测试、部署都简单且有趣

为了实现这些，我们会用 NVIDIA Jetson Nano 嵌入式开发套件（ARM64 架构）搭一个低成本、带完整 GPU 加速的边缘 AI 集群。同时我们也会看到，如何用 K3s——一个轻量级 Kubernetes 发行版（由 Rancher Labs 创建，现为 CNCF Sandbox 项目）——把这些设备接入云端现有集群。

## 什么是边缘人工智能（Edge AI）？

先问一句：*边缘 AI* 到底指什么？在边缘 AI 中，人工智能算法在本地硬件设备上处理，不依赖外部条件。算法使用设备或本地集群上的数据。一台使用边缘 AI 的设备可以在没有网络连接的情况下独立处理数据并做出决策。

相比传统的云端方案，这种做法有几个明显优势：

- 可用于不允许外部连接、或外部连接会带来时间与成本依赖的场景
- 因为系统没有外部依赖，执行任务所需的延迟更低
- 数据在本地处理，避免存储与上云传输的问题，在隐私与安全方面减少依赖

## 平台选型：NVIDIA Jetson 开发板与 K3s

NVIDIA 的 Jetson 系列 SoC（system on a chip）因其带 GPU 与 CUDA 支持的 ARM 架构，是 AI 项目、机器人和 GPU 边缘计算中应用最广的开发板。配合 Kubernetes 技术（例如 K3s），我们可以在集群里做训练和推理，并按需加节点，不依赖外部环境。

这个 PoC 里，我用了上一台机器人项目留下的两块 Jetson Nano。我用 TensorFlow 实现了实时目标跟踪与识别算法（所以 GPU 支持是硬要求）。两块节点对传统 Kubernetes 生产集群可能不够，但 Nano 板的扩展很容易，操作系统层面改动极小；而且这套方案下克隆 microSD 卡、换用 SSD 硬盘都很简单。

在架构层面，我们会用 K3s 以及 Docker、ctr、kubectl 这些标准工具。

Docker 是最知名的运行时方案，在开发环境里很流行。但 Docker 在 [2020 年 12 月](https://kubernetes.io/blog/2020/12/02/dockershim-faq/) 被弃用为 Kubernetes kubelet 的容器运行时，取而代之的是 [containerd](https://containerd.io/) 这类运行时。这个方案已成为新的行业标准，尤其在生产部署中（它也是 K3s 的默认选项，[虽然你可以改](https://rancher.com/docs/k3s/latest/en/advanced/#using-docker-as-the-container-runtime)）。

对于 GPU 支持，我们会用最新修订版 [L4T](https://developer.nvidia.com/embedded/linux-tegra) 里提供的 NVIDIA 工具与库，包括 nvidia-container-runtime、deviceQuery 和 TensorFlow。NVIDIA 早就通过 nvidia-container-runtime 在 Docker 里支持 GPU 加速；2021 年 2 月，他们宣布通过其 runc 运行时实现 nvidia-container-runtime [为 containerd 提供同样的 GPU 加速支持](https://developer.nvidia.com/blog/announcing-containerd-support-for-the-nvidia-gpu-operator/)。在这个 PoC 里我们**两种**运行时都会用：Docker 用于单独测试 GPU 容器（作为开发环境），containerd 用于 Kubernetes 集群（作为生产环境），两者都通过 nvidia-container-runtime 获得 GPU 支持。

> 💡 **译注**：为什么换个运行时就要重做一遍 GPU 验证？因为 GPU 并不是一个普通的文件句柄——容器要拿到 `/dev/nvidia*` 设备节点、驱动库和 CUDA 用户态库，这些都需要由运行时在创建容器的瞬间注入（通过 OCI hook 或 runtime shim）。kubelet 只通过 CRI 跟运行时对话，所以「容器运行时是否配了 nvidia-container-runtime」直接决定 Pod 里 `nvidia-smi` 有没有输出。这也解释了下文为什么必须改 containerd 的配置模板，而不是改 Pod 的 YAML。

## 环境要求

硬件

- 2 块 NVIDIA Jetson Nano 开发板
- 2 张 microSD 卡（建议 64GB）
- 2 个电源（5V/4W）
- 2 个风扇
- 1 个集群外壳（可选）
- 2 个跳线帽（用于切到高功耗模式）

软件

- JetPack：[4.5](https://developer.nvidia.com/EMBEDDED/Jetpack)
- L4T：32.5.0（包含在 JetPack 4.5 中）
- K3s：[v1.19.7+k3s1（arm64 版本）](https://github.com/k3s-io/k3s/releases/download/v1.19.7%2Bk3s1/k3s-arm64)
- kubectl：[v1.20（arm64 版本）](https://dl.k8s.io/v1.20.0/kubernetes-client-linux-arm64.tar.gz)

*注：所有用到的脚本、配置文件和 Docker 镜像都在 <https://github.com/xiftai/jetson_nano_k3s_cluster_gpu/> 与 <https://hub.docker.com/orgs/xift/repositories/>*

开始吧！

## 操作步骤

### Linux 基础系统配置

要部署集群，必须**在所有开发板上**完成如下配置：

- 8GB swap 空间

使用 [JetsonHacks](https://www.jetsonhacks.com/) 的 setSwapMemorySize 脚本，可从[其仓库](https://github.com/JetsonHacksNano/resizeSwapMemory)获取。

```bash
./setSwapMemorySize.sh -g 8
```

- 高功耗模式

接上 J48 跳线帽（参见 [Jetson Nano Developer Kit 用户指南](https://developer.nvidia.com/embedded/dlc/Jetson_Nano_Developer_Kit_User_Guide)的 Power Guide 一节）。给开发板上电后执行：

```bash
sudo nvpmodel -m 0
```

- 在 `/etc/hosts` 中加入各节点 IP 与主机名

我们的例子里只有两块板：

```
192.168.0.34    jetson1
192.168.0.35    jetson2
```

- 关闭 IPv6

```bash
sudo sysctl -w net.ipv6.conf.all.disable_ipv6=1
sudo sysctl -w net.ipv6.conf.default.disable_ipv6=1
sudo sysctl -w net.ipv6.conf.lo.disable_ipv6=1
```

**NVIDIA Docker 支持**

L4T 镜像里已预装。可以用下面的命令确认它工作正常：

```bash
nvidia-container-runtime --version
```

完成这些改动后，操作系统就准备好进入下一步了。

> 💡 **译注**：原文这一节标题写的是 4W 功耗模式，但命令用的是 `-m 0`——在 Jetson Nano 上这是最高性能档。这里以命令为准：Jetson Nano 的功耗档位由 `nvpmodel` 控制，直接决定 GPU 能否跑到额定频率，而 J48 跳线帽是进入高性能档的**硬件前提**，没接跳线时命令会成功但实际跑在低功耗档。同理，8GB swap 不是可选项——Nano 只有 4GB 内存，编译 TensorFlow 依赖时很容易 OOM。

### 部署 K3s

*注：如无特别说明，命令都要在所有 Jetson 板上执行。*

#### 下载 K3s 与 kubectl

先下载 [K3s](https://github.com/k3s-io/k3s/releases/download/v1.19.7%2Bk3s1/k3s-arm64) 和 [kubectl](https://dl.k8s.io/v1.20.0/kubernetes-client-linux-arm64.tar.gz) 的 ARM64 二进制，复制到 `/usr/local/bin` 并赋予执行权限：

```bash
sudo wget -c "https://github.com/k3s-io/k3s/releases/download/v1.19.7%2Bk3s1/k3s-arm64" -O /usr/local/bin/k3s ; chmod 755 /usr/local/bin/k3s
sudo wget -c "https://dl.k8s.io/v1.20.0/kubernetes-client-linux-arm64.tar.gz" -O /usr/local/bin/kubectl ; chmod 755 /usr/local/bin/kubectl
```

#### 配置 K3s

*注：配置文件中各参数的含义参见 Rancher K3s 的 [Server](https://rancher.com/docs/k3s/latest/en/installation/install-options/server-config/) 与 [Agent](https://rancher.com/docs/k3s/latest/en/installation/install-options/agent-config/) 配置参考。*

*Master（jetson1）* —— `/etc/rancher/k3s/config.yaml`

```yaml
node-ip: 192.168.0.34
token: PRE_SHARED_TOKEN_KEY
```

*Agent（jetson2）* —— `/etc/rancher/k3s/config.yaml`

```yaml
node-ip: 192.168.0.35
server: https://192.168.0.34:6443
token: PRE_SHARED_TOKEN_KEY
```

如果集群里有三块或更多开发板，其余节点可以直接套用 jetson2 的配置。

#### 启动 K3s 节点

**Server 节点**

*Master（jetson1）*

```bash
k3s server -c /etc/rancher/k3s/config.yaml
```

K3s 会生成两个重要的文件，我们按需修改它们：

`/etc/rancher/k3s/k3s.yaml`

这是用 kubectl 与集群交互所需的 Kubernetes 配置文件。你可以把它的 server URL 改成 `http://192.168.0.34:6443`（我们的 jetson1 地址），并在调用 kubectl 前把 `KUBECONFIG` 环境变量指向该文件，这样任何装了 kubectl 的机器都能操作这个集群。

`/var/lib/rancher/k3s/agent/etc/containerd/config.toml`

这是 containerd 的配置文件。它**每次 K3s 启动都会重新生成**，所以按照 [K3s 高级选项与配置指南](https://rancher.com/docs/k3s/latest/en/advanced/#configuring-containerd)，我们可以把它复制成同路径下的模板文件 `config.toml.tmpl` 来替代原文件。我们需要修改这个模板文件，为 containerd 加上 nvidia-container-runtime 支持：在文件末尾追加下面几行，然后重启 K3s 让改动生效。

```toml
[plugins.cri.containerd.runtimes.runc]
  runtime_type = "io.containerd.runtime.v1.linux"

  [plugins.linux]
  runtime = "nvidia-container-runtime"
```

下图说明了 GPU 能力到底要在哪一层接上：

{{< figure src="/images/posts/cncf/117-run-an-edge-ai-k3s-cluster-on-nvidia-jetson-nano-boards/01-gpu-stack.svg"
    caption="GPU 透传是一条自下而上的链：L4T 提供驱动与 CUDA，nvidia-container-runtime 负责注入设备节点，containerd 的配置决定是否启用它，K3s/Kubernetes 只是最后按 CRI 消费。" >}}

**Agent 节点**

*Agent（jetson2）*

```bash
k3s agent -c /etc/rancher/k3s/config.yaml
```

如果你有三块或更多开发板，其余板子用同样的命令。

#### 检查 K3s 集群状态与日志

用 kubectl 的常规命令即可查看集群状态：

```bash
KUBECONFIG=/etc/rancher/k3s/k3s.yaml kubectl get nodes
KUBECONFIG=/etc/rancher/k3s/k3s.yaml kubectl get pods --all-namespaces
```

### 测试 GPU 支持

我们用 NVIDIA 的 `deviceQuery` 测试程序（L4T 自带）来确认集群里能否访问 GPU。先做一个包含相应软件的 Docker 镜像，直接用 Docker 跑一遍，再用 containerd 的 `ctr` 跑一遍，最后放到 Kubernetes 集群上跑。

#### 测试 1：在 Docker 中运行 deviceQuery（启用 GPU）

把 deviceQuery 所在的 demos 复制到将要构建镜像的工作目录：

```bash
cp -R /usr/local/cuda/samples .
```

然后为 deviceQuery 镜像编写 Dockerfile：`Dockerfile.deviceQuery`

```dockerfile
FROM nvcr.io/nvidia/l4t-base:r32.5.0
RUN apt-get update && apt-get install -y --no-install-recommends make g++
COPY ./samples /tmp/samples
WORKDIR /tmp/samples/1_Utilities/deviceQuery
RUN make clean && make
CMD ["./deviceQuery"]
```

构建镜像（tag 名字随你改）：

```bash
docker build -t xift/jetson_devicequery:r32.5.0 . -f Dockerfile.deviceQuery
```

最后用 NVIDIA 运行时启动容器：

```bash
docker run --rm --runtime nvidia xift/jetson_devicequery:r32.5.0
```

如果一切正常（`Result = PASS`），就可以把镜像推到 Docker Hub，供后续步骤使用。

*注：为方便起见，我们把构建好的镜像放在[这里](https://hub.docker.com/repository/docker/xift/jetson_devicequery/)。*

#### 测试 2：在 containerd 中运行 deviceQuery（启用 GPU）

由于 K3s 默认用 containerd 作为运行时，我们用 `ctr` 命令行来测试、并以 containerd 部署刚才推送的 deviceQuery 镜像，脚本如下：

```bash
#!/bin/bash
IMAGE=xift/jetson_devicequery:r32.5.0
export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
ctr i pull docker.io/${IMAGE}
ctr run --rm --gpus 0 --tty docker.io/${IMAGE} deviceQuery
```

如果一切正常（`Result = PASS`，与 Docker 时一样），就可以进入最后一步：在 K3s 集群里跑一个 Pod。

#### 最终测试：在 K3s 集群中运行 deviceQuery

这最后一步，我们写一个 Pod 文件部署到集群：`pod_deviceQuery.yaml`

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: devicequery
spec:
  containers:
  - name: nvidia
    image: xift/jetson_devicequery:r32.5.0
    command: [ "./deviceQuery" ]
```

然后用 kubectl 部署：

```bash
KUBECONFIG=/etc/rancher/k3s/k3s.yaml kubectl apply -f ./pod_deviceQuery.yaml
```

用下面的 kubectl 命令确认一切正常：

```bash
KUBECONFIG=/etc/rancher/k3s/k3s.yaml kubectl describe pod devicequery
KUBECONFIG=/etc/rancher/k3s/k3s.yaml kubectl logs devicequery
```

如果一切正常（`Result = PASS`），我们可以用 `nodeName` 参数把部署强制打到第二个节点（jetson2）：`pod_deviceQuery_jetson2.yaml`

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: devicequery
spec:
  nodeName: jetson2
  containers:
  - name: nvidia
    image: xift/jetson_devicequery:r32.5.0
    command: [ "./deviceQuery" ]
```

同样用 kubectl 部署：

```bash
KUBECONFIG=/etc/rancher/k3s/k3s.yaml kubectl apply -f ./pod_deviceQuery_jetson2.yaml
```

检查 jetson2 上是否一切正常：

```bash
KUBECONFIG=/etc/rancher/k3s/k3s.yaml kubectl describe pod devicequery
KUBECONFIG=/etc/rancher/k3s/k3s.yaml kubectl logs devicequery
```

如果一切正常，**恭喜！** 你有了一个带 GPU 支持的 K3s Kubernetes 集群！（是的，这只是一个测试镜像，但依然很酷。）

### TensorFlow 的 GPU 支持

何必止步于一个测试镜像？要做真正的事，我们需要一个完整支持 GPU 的 [TensorFlow](https://www.tensorflow.org/) 镜像。TensorFlow 是当今生产环境中使用最广的机器学习平台。撰写本文时，L4T r32.5 还没有官方的 TensorFlow Docker 镜像，所以我们得自己构建。

#### 构建并运行带 GPU 支持的 TensorFlow 镜像

`Dockerfile.tf`

```dockerfile
FROM nvcr.io/nvidia/l4t-base:r32.5.0
RUN apt-get update -y
RUN apt-get install python3-pip -y
RUN pip3 install -U pip
RUN DEBIAN_FRONTEND=noninteractive apt-get install libhdf5-serial-dev hdf5-tools libhdf5-dev zlib1g-dev zip libjpeg8-dev liblapack-dev libblas-dev gfortran -y
RUN DEBIAN_FRONTEND=noninteractive apt-get install python3 python-dev python3-dev build-essential libssl-dev libffi-dev libxml2-dev libxslt1-dev zlib1g-dev -yq
RUN pip install -U Cython
RUN pip install -U testresources setuptools==49.6.0
RUN pip install numpy==1.16.1 h5py==2.10.0
RUN pip install future==0.18.2 mock==3.0.5 keras_preprocessing==1.1.1 keras_applications==1.0.8 gast==0.2.2 futures protobuf pybind11
RUN pip3 install -U grpcio absl-py py-cpuinfo psutil portpicker gast astor termcolor wrapt google-pasta
RUN pip3 install --pre --extra-index-url https://developer.download.nvidia.com/compute/redist/jp/v45 tensorflow
```

构建：

```bash
docker build -t xift/l4t-tensorflow:r32.5.0-tf2.3.1-py3 -f Dockerfile.tf
```

在 Docker 里运行（同前）：

```bash
docker run -ti --rm --runtime nvidia xift/l4t-tensorflow:r32.5.0-tf2.3.1-py3
```

最后检查 TensorFlow 的 GPU 支持：

```bash
python3 -c "from tensorflow.python.client import device_lib; print(device_lib.list_local_devices());"
```

### 在 K3s 集群上部署 TensorFlow

我们创建一个用于部署的 Pod yaml：`pod_tf.yaml`

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: tf
spec:
  containers:
  - name: nvidia
    image: xift/l4t-tensorflow:r32.5.0-tf2.3.1-py3
    command: [ "sleep" ]
    args: [ "1d" ]
```

和前面一样运行：

```bash
KUBECONFIG=/etc/rancher/k3s/k3s.yaml kubectl apply -f pod_tf.yaml
```

检查是否可用：

```bash
KUBECONFIG=/etc/rancher/k3s/k3s.yaml kubectl exec -it tf -- /bin/bash
python3 -c "from tensorflow.python.client import device_lib; print(device_lib.list_local_devices());"
```

如果一切正常，可以像前一例那样看到 TensorFlow 正确检测到了 GPU。

就是这样。我们有了一个功能完整的边缘 AI 集群，具备 TensorFlow 与 GPU 支持。现在你可以在任何 Dockerfile 里把 `xift/l4t-tensorflow:r32.5.0-tf2.3.1-py3` 当作基础镜像，轻松部署并运行你的 Python 代码。

## 结论与后续工作

我们已经证明：借助 NVIDIA L4T 工具、轻量级 Kubernetes 发行版 K3s 和基础容器技术，用低成本、高性能的 NVIDIA 开发板搭一个可扩展的边缘 AI 集群相当可行（而且好玩！）。

我要感谢 Rancher Labs（现为 SUSE）几位很棒的人：Raúl Sánchez 支持我推进这个想法并向我介绍了 K3s 项目；Caroline Kvitka 和 Mark Abrams 帮助审阅了本文。谢谢各位的帮助与支持，希望有机会再聊！

在后续文章里，我会给出一个带代码的示例，演示在这个集群里做分布式训练与推理的应用型深度学习用例。在架构层面还有更有意思的做法，比如用 Wireguard 构建低延迟分布式集群，以及混合方案（在云端训练、在边缘部署）。

感谢阅读！

准备好试一试了吗？先从[下载 K3s](https://k3s.io/) 开始。

*Carlos 是一位多学科的技术顾问、创业者与教授，在 GNU/Linux 系统方面有超过 25 年经验，是 xift.ai 的创始人。在职业生涯中，他做过各类系统上的开源技术项目，涉及嵌入式硬件、人工智能与网络安全，并在多所技术学校授课。* 可以在 [LinkedIn](https://www.linkedin.com/in/ccvals/) 或 [GitHub](https://github.com/Kr0n0) 找到他。

## 总结

- **GPU 透传的成败点在 containerd，不在 Kubernetes**：Pod 只是声明要用 GPU，真正把设备节点注入容器的是运行时；K3s 若不改 `config.toml.tmpl`，`deviceQuery` 在 Pod 里必然失败，而 Docker 里却是成功的。
- **改配置文件要改模板**：`/var/lib/rancher/k3s/agent/etc/containerd/config.toml` 每次 K3s 启动都会被重写，直接编辑等于没改；必须放一份 `config.toml.tmpl` 在同目录。
- **三级验证顺序不能颠倒**：Docker（排除驱动与 CUDA 问题）→ `ctr`（排除 containerd 运行时配置问题）→ Pod（排除调度与 CRI 问题），一级失败就不要往下走，否则会同时面对多个变量。
- **适用边界**：两块 Nano + microSD + 8GB swap 是 PoC 配置，能跑通训练与推理链路，但存储 IO 与内存是明显瓶颈；要上生产至少要换 SSD、加节点、并把 J48 高功耗档固定下来。
- 一句话：边缘 AI 集群的难点从来不是 Kubernetes 本身，而是把硬件能力一路透传到容器里。
