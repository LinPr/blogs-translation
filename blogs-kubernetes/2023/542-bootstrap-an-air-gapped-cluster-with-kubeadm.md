# 用 kubeadm 引导一个气隙（Air Gap）集群

> 原文标题：Bootstrap an Air Gapped Cluster With Kubeadm
> 原文链接：https://kubernetes.io/blog/2023/10/12/bootstrap-an-air-gapped-cluster-with-kubeadm/
> 发布日期：2023-10-12
> 原文作者：Rob Mengert (Defense Unicorns)

---

## 核心要点

- 全文在一台 Fedora 37 VM 上复现气隙：把默认路由指向 dummy 接口，公网不可达，但到宿主机网桥的直连路由仍在，因此 `scp` 仍可用来「跨气隙搬东西」。
- 实验版本组合固定：Kubernetes v1.27.3、CNI plugins v1.3.0、Flannel v0.22.0，containerd 需手动启用被默认关闭的 `cri` 插件。
- 需要跨气隙搬运的制品共 14 类，从 rpm、二进制、systemd unit 文件到组件镜像 tar、CNI 清单，漏掉任何一类都要多跑一趟。
- 镜像分两处落位：K8s 组件镜像用 `ctr -n k8s.io images import` 直接灌进 containerd；CNI 与业务镜像走 Docker 起的 `localhost:5000` 本地仓库（`insecure-registries` + `allow-nondistributable-artifacts`）。
- 单节点集群必须去掉 `node-role.kubernetes.io/master` 的 `NoSchedule` taint，否则 CoreDNS 起不来。
- 后半段展示 Zarf 的方案：用 `zarf.yaml` 声明 chart + 镜像，`zarf package create` 产出**单个** `.tar.zst` 文件，跨气隙只需搬这一个包。

## 导读

「气隙环境（air gap）」是个听起来很抽象的词：一套故意与互联网断开的网络。断开的原因通常很实在——电网、水务、银行、医疗、武器系统。这篇文章不讨论战略，只解决一个工程问题：在这样的环境里，怎么把一个 Kubernetes 集群从零搭起来。作者先在一台笔记本的 VM 上造出一个可控的气隙，然后老老实实列出需要搬过气隙的每一件制品，把它们逐个装到位，最后用两种方式部署同一个示例应用——手工搬运与 Zarf 打包。价值在于那份清单和那些坑：哪些插件默认是关的、镜像该进 containerd 还是本地 registry、单节点为什么 CoreDNS 起不来。

---

你是否想过，软件是如何被部署到一套故意与互联网及其他网络断开的系统上的？这类系统断开网络通常是因为敏感性：电力/水务等公用事业、银行、医疗、武器系统，以及其他政府用途。如果你在潜艇上运行 Kubernetes，有时它技术上算是「水隙（water gap）」。但无论如何，这些环境都需要软件才能运转。这种在断开状态下部署的概念，就是「部署到 [air gap](https://en.wikipedia.org/wiki/Air_gap_(networking)) 的另一侧」的含义。

同样地，尽管有这种姿态，软件仍然需要在这样的环境里运行。传统上，软件制品是靠硬盘、U 盘、CD 或软盘（在古老的系统上，这种事如今仍在发生）物理地带过气隙的。Kubernetes 特别适合在气隙之后运行软件，原因有好几个，主要是它的声明式特性。

在本文中，我将走一遍在气隙实验环境中、使用 Fedora Linux 与 kubeadm 引导一个 Kubernetes 集群的完整流程。

## 气隙 VM 的搭建

真实的气隙网络搭起来颇费功夫，所以本文用一台笔记本上的 VM 做示例，并对网络做一些修改。拓扑如下：

### 本地拓扑

这台 VM 会关闭网络连通性，但方式是不关掉 VM 的虚拟网卡。具体做法是注入一条指向 dummy 接口的默认路由，使得任何托管在互联网上的东西都不可达。同时，VM 仍保留一条到宿主机网桥接口的直连路由，这意味着到宿主机的网络连通性仍然工作。这种姿态意味着，即使 VM 上的默认路由把所有不以本地网桥子网为目的地的流量都黑洞掉，数据仍可以通过 `scp` 从宿主机/笔记本传到 VM。这类传输类似于把数据「搬过气隙」，本文会一直使用它。

实验环境的其他细节：

**VM 操作系统：** Fedora 37
**Kubernetes 版本：** v1.27.3
**CNI Plugins 版本：** v1.3.0
**CNI 提供者与版本：** Flannel v0.22.0

虽然这个单 VM 实验是一个简化示例，但下图更接近真实气隙环境的样子：

{{< figure src="/images/posts/kubernetes/542-bootstrap-an-air-gapped-cluster-with-kubeadm/01-airgap-topology.svg"
    caption="单机气隙实验的拓扑：左侧在联网的宿主机上备齐 rpm、二进制、镜像 tar 与清单，经 scp 搬到气隙内 VM；VM 内部署 containerd + kubeadm 控制面，另用 Docker 跑一个只承载 CNI 与业务镜像的本地 registry。" >}}

注意，环境与互联网之间仍然存在刻意的隔离。为了保持图示简洁，还有些东西没有画出来，例如气隙安全侧的恶意软件扫描。

回到单 VM 实验环境。

## 识别所需的软件制品

我已经费了一番功夫，把所有为了让这个集群立起来而必须搬过气隙的软件组件都识别出来了：

- Docker（用于承载内部容器镜像仓库）
- Containerd
- libcgroup
- socat
- conntrack-tools
- CNI plugins
- crictl
- kubeadm
- kubelet
- kubectl 与 k9s（严格来说引导集群不需要它们，但与集群交互时很方便）
- kubelet.service 的 systemd 文件
- kubeadm 配置文件
- Docker registry 容器镜像
- Kubernetes 各组件容器镜像
- CNI 网络插件容器镜像（本实验使用 [Flannel](https://github.com/flannel-io/flannel)）
- CNI 网络插件清单
- CNI 工具容器镜像

我识别它们的方式是：实际做一遍安装，并把所有因「缺少某个额外依赖」而抛出的错误逐一过一遍。在真实的气隙场景里，每一次跨气隙搬运制品，可能代表安装者 20 分钟到数周的时间开销。也就是说，目标系统可能位于与你办公桌同层的数据中心、荒郊野外的卫星下行站，或者一艘已经出海的潜艇上。随时掌握那套系统上有什么，对判断你需要带什么至关重要。

> 💡 **译注**：这份清单里最容易漏掉的不是安装包，而是「安装包之外的东西」——`kubelet.service` 这个 systemd unit、`10-kubeadm.conf` 这个 drop-in、以及 Flannel 的 YAML 清单。原因在于这些文件平时是由 `dnf install kubelet` 顺带装进去的，或者由 `kubectl apply -f` 从网上下载的，你根本不会意识到它们是独立制品。所以作者说「靠试错把报错过一遍」不是笨办法，而是在缺少仓库元数据时唯一能保证不漏的办法。

## 为 K8s 准备节点

在下载并把制品搬到 VM 之前，先让这台 VM 具备运行 Kubernetes 的条件。

### VM 准备

*以普通用户身份执行以下步骤*

**为软件制品创建目标目录**

```bash
mkdir ~/tmp
```

*以超级用户（`root`）身份执行以下步骤*

写入 `/etc/sysctl.d/99-k8s-cri.conf`：

```bash
cat > /etc/sysctl.d/99-k8s-cri.conf << EOF
net.bridge.bridge-nf-call-iptables=1
net.ipv4.ip_forward=1
net.bridge.bridge-nf-call-ip6tables=1
EOF
```

写入 `/etc/modules-load.d/k8s.conf`（启用 `overlay` 与 `br_netfilter`；原文此处写作 `nbr_netfilter`，实际模块名是 `br_netfilter`）：

```bash
echo -e overlay\\nbr_netfilter > /etc/modules-load.d/k8s.conf
```

安装 iptables：

```bash
dnf -y install iptables-legacy
```

把 iptables 设为 legacy 模式（而不是用 `nft` 模拟 `iptables`）：

```bash
update-alternatives --set iptables /usr/sbin/iptables-legacy
```

关闭 swap：

```bash
touch /etc/systemd/zram-generator.conf
systemctl mask systemd-zram-setup@.service
sed -i '/ swap / s/^\(.*\)$/#\1/g' /etc/fstab
```

禁用 `firewalld`（在演示场景下没问题）：

```bash
systemctl disable --now firewalld
```

禁用 `systemd-resolved`：

```bash
systemctl disable --now systemd-resolved
```

为 NetworkManager 配置默认 DNS 行为：

```bash
sed -i '/\[main\]/a dns=default' /etc/NetworkManager/NetworkManager.conf
```

清空系统级 DNS 解析器配置：

```bash
unlink /etc/resolv.conf || true
touch /etc/resolv.conf
```

禁用 SELinux *（仅为演示——生产环境做这件事之前请先确认！）*：

```bash
setenforce 0
```

**确保所有改动在重启后依然生效**

```bash
reboot
```

## 下载全部制品

在笔记本/宿主机上，下载上一节列举的全部制品。由于气隙 VM 运行 Fedora 37，这部分的所有依赖都是 Fedora 37 的。注意，此流程只在 AArch64 或 AMD64 架构上可行，因为它们最流行、获取渠道也最广。你可以在任何有写权限的地方执行此流程；家目录是完全可以的选择。

注意，需要跨气隙搬运的 Kubernetes 相关操作系统包现在可以在 [pkgs.k8s.io](/blog/2023/08/15/pkgs-k8s-io-introduction/) 找到。本文会组合使用 Fedora 仓库与 GitHub 来下载所有必需的制品。你为自己的集群做这件事时，应当决定是使用官方 Kubernetes 包，还是使用操作系统发行版提供的官方包——两者都是有效选择。

```bash
# Set architecture variables
UARCH=$(uname -m)

if [[ "$UARCH" == "arm64" || "$UARCH" == "aarch64" ]]; then

    ARCH="aarch64"
    K8s_ARCH="arm64"

else

    ARCH="x86_64"
    K8s_ARCH="amd64"

fi
```

设置要使用的软件版本环境变量：

```bash
CNI_PLUGINS_VERSION="v1.3.0"
CRICTL_VERSION="v1.27.0"
KUBE_RELEASE="v1.27.3"
RELEASE_VERSION="v0.15.1"
K9S_VERSION="v0.27.4"
```

**创建 `download` 目录，进入其中，并下载所有 RPM 与配置文件**

```bash
mkdir download && cd download

curl -O https://download.docker.com/linux/fedora/37/${ARCH}/stable/Packages/docker-ce-cli-23.0.2-1.fc37.${ARCH}.rpm

curl -O https://download.docker.com/linux/fedora/37/${ARCH}/stable/Packages/containerd.io-1.6.19-3.1.fc37.${ARCH}.rpm

curl -O https://download.docker.com/linux/fedora/37/${ARCH}/stable/Packages/docker-compose-plugin-2.17.2-1.fc37.${ARCH}.rpm

curl -O https://download.docker.com/linux/fedora/37/${ARCH}/stable/Packages/docker-ce-rootless-extras-23.0.2-1.fc37.${ARCH}.rpm

curl -O https://download.docker.com/linux/fedora/37/${ARCH}/stable/Packages/docker-ce-23.0.2-1.fc37.${ARCH}.rpm

curl -O https://download-ib01.fedoraproject.org/pub/fedora/linux/releases/37/Everything/${ARCH}/os/Packages/l/libcgroup-3.0-1.fc37.${ARCH}.rpm

echo -e "\nDownload Kubernetes Binaries"

curl -L -O "https://github.com/containernetworking/plugins/releases/download/${CNI_PLUGINS_VERSION}/cni-plugins-linux-${K8s_ARCH}-${CNI_PLUGINS_VERSION}.tgz"

curl -L -O "https://github.com/kubernetes-sigs/cri-tools/releases/download/${CRICTL_VERSION}/crictl-${CRICTL_VERSION}-linux-${K8s_ARCH}.tar.gz"

curl -L --remote-name-all https://dl.k8s.io/release/${KUBE_RELEASE}/bin/linux/${K8s_ARCH}/{kubeadm,kubelet}

curl -L -O "https://raw.githubusercontent.com/kubernetes/release/${RELEASE_VERSION}/cmd/kubepkg/templates/latest/deb/kubelet/lib/systemd/system/kubelet.service"

curl -L -O "https://raw.githubusercontent.com/kubernetes/release/${RELEASE_VERSION}/cmd/kubepkg/templates/latest/deb/kubeadm/10-kubeadm.conf"

curl -L -O "https://dl.k8s.io/release/${KUBE_RELEASE}/bin/linux/${K8s_ARCH}/kubectl"

echo -e "\nDownload dependencies"

curl -O "https://dl.fedoraproject.org/pub/fedora/linux/releases/37/Everything/${ARCH}/os/Packages/s/socat-1.7.4.2-3.fc37.${ARCH}.rpm"

curl -O "https://dl.fedoraproject.org/pub/fedora/linux/releases/37/Everything/${ARCH}/os/Packages/l/libcgroup-3.0-1.fc37.${ARCH}.rpm"

curl -O "https://dl.fedoraproject.org/pub/fedora/linux/releases/37/Everything/${ARCH}/os/Packages/c/conntrack-tools-1.4.6-4.fc37.${ARCH}.rpm"

curl -LO "https://github.com/derailed/k9s/releases/download/${K9S_VERSION}/k9s_Linux_${K8s_ARCH}.tar.gz"

curl -LO "https://raw.githubusercontent.com/flannel-io/flannel/master/Documentation/kube-flannel.yml"
```

**下载所有必需的容器镜像：**

```bash
images=(
    "registry.k8s.io/kube-apiserver:${KUBE_RELEASE}"
    "registry.k8s.io/kube-controller-manager:${KUBE_RELEASE}"
    "registry.k8s.io/kube-scheduler:${KUBE_RELEASE}"
    "registry.k8s.io/kube-proxy:${KUBE_RELEASE}"
    "registry.k8s.io/pause:3.9"
    "registry.k8s.io/etcd:3.5.7-0"
    "registry.k8s.io/coredns/coredns:v1.10.1"
    "registry:2.8.2"
    "flannel/flannel:v0.22.0"
    "flannel/flannel-cni-plugin:v1.1.2"
)

for image in "${images[@]}"; do
    # Pull the image from the registry
    docker pull "$image"

    # Save the image to a tar file on the local disk
    image_name=$(echo "$image" | sed 's|/|_|g' | sed 's/:/_/g')
    docker save -o "${image_name}.tar" "$image"

done
```

以上命令会查看当前宿主机/笔记本的 CPU 架构，创建并进入名为 download 的目录，最后下载所有依赖。接着，每个文件都必须通过 scp 搬过气隙。命令的确切语法会因 VM 上的用户、你是否创建了 SSH 密钥、以及气隙 VM 的 IP 而不同。大致语法是：

```bash
scp -i <<SSH_KEY>> <<FILE>> <<AIRGAP_VM_USER>>@<<AIRGAP_VM_IP>>:~/tmp/
```

一旦所有文件都被搬到气隙 VM，本文剩余部分都将在这台 VM 上进行。打开到该系统的终端会话。

### 把制品放到位

> 💡 **译注**：原文的代码块里有几处笔误，译文按意图做了补正：架构判断写成 `[["$UARCH" == ...]]`（少了空格，bash 会报错）、解包命令 `tar -C /usr/local/bin-xz`（少了一个空格）、以及 `kubeadm init --config kubeadm_config.yaml` 与上一步生成的文件名 `kubeadm_cluster.yaml` 不一致。另外 `images_files` 与 `image_files` 两个变量名在原文中混用，镜像导入那段的数组里存的是镜像名而非 tar 文件名，照抄会得到 `File ... not found!`——实际使用时请把数组内容改成 `docker save` 产出的 tar 文件名。这类笔误在气隙环境里格外昂贵，因为每改一次都得重新确认是否需要再次搬运。

引导一个 Kubernetes 集群所需的一切现在都已在气隙 VM 上。这一节要复杂得多，因为各类制品现在都已经落在气隙 VM 的磁盘上。请获取气隙 VM 的 root shell，因为本节剩余内容将在其中执行。我们先设置与宿主机/笔记本上相同的架构变量与环境变量，然后安装所有 RPM 包：

```bash
UARCH=$(uname -m)
# Set architecture variables

if [[ "$UARCH" == "arm64" || "$UARCH" == "aarch64" ]]; then

    ARCH="aarch64"
    K8s_ARCH="arm64"

else

    ARCH="x86_64"
    K8s_ARCH="amd64"

fi

# Set environment variables
CNI_PLUGINS_VERSION="v1.3.0"
CRICTL_VERSION="v1.27.0"
KUBE_RELEASE="v1.27.3"
RELEASE_VERSION="v0.15.1"
K9S_VERSION="v0.27.4"

cd ~/tmp/

dnf -y install ./*.rpm
```

接着，安装 CNI plugins 与 `crictl`：

```bash
mkdir -p /opt/cni/bin
tar -C /opt/cni/bin -xz -f "cni-plugins-linux-${K8s_ARCH}-v1.3.0.tgz"
tar -C /usr/local/bin -xz -f "crictl-v1.27.0-linux-${K8s_ARCH}.tar.gz"
```

给 kubeadm、kubelet 与 kubectl 加上可执行权限，并把它们从 `/tmp` 目录移到 `/usr/local/bin`：

```bash
chmod +x kubeadm kubelet kubectl
mv kubeadm kubelet kubectl /usr/local/bin
```

为 systemd 的 kubelet 服务文件定义一个 override，并把它放到正确位置：

```bash
mkdir -p /etc/systemd/system/kubelet.service.d

sed "s:/usr/bin:/usr/local/bin:g" 10-kubeadm.conf > /etc/systemd/system/kubelet.service.d/10-kubeadm.conf
```

containerd 的 CRI 插件默认是关闭的；启用它：

```bash
sed -i 's/^disabled_plugins = \["cri"\]/#&/' /etc/containerd/config.toml
```

放入自定义的 `/etc/docker/daemon.json` 文件：

```bash
echo '{

"exec-opts": ["native.cgroupdriver=systemd"],

"insecure-registries" : ["localhost:5000"],

"allow-nondistributable-artifacts": ["localhost:5000"],

"log-driver": "json-file",

"log-opts": {

"max-size": "100m"

},

"group": "rnd",

"storage-driver": "overlay2",

"storage-opts": [

"overlay2.override_kernel_check=true"

]

}' > /etc/docker/daemon.json
```

Docker 的 `daemon.json` 配置中有两项值得强调。`insecure-registries` 这一行意味着方括号中的仓库不支持 TLS。即便在气隙环境内部，这也不是好实践，但对本实验的目的来说是可行的。`allow-nondistributable-artifacts` 这一行告诉 Docker 允许把不可分发（nondistributable）的制品推送到这个仓库。Docker 默认不会推送这些层，以避免许可或分发权利方面的潜在问题。一个典型例子是 Windows 基础容器镜像。这一行会允许把 Docker 标记为 "foreign" 的层推送到仓库。虽然对本文来说无关紧要，但在某些气隙环境中这一行是必需的。所有层都必须本地存在，因为气隙环境内的任何东西都无法访问公共容器镜像仓库来获取所需内容。

（重新）启动 Docker，并设置开机自启：

```bash
systemctl restart docker
systemctl enable docker
```

启动并启用 containerd 与 kubelet：

```bash
systemctl enable --now containerd
systemctl enable --now kubelet
```

运行在 Docker 里的容器镜像仓库只用于 CNI 相关容器以及后续的工作负载容器。这个仓库**不**用于存放 Kubernetes 组件容器。注意，nerdctl 在这里也可以作为 Docker 的替代品，并且能直接与 containerd 交互。选择 Docker 是因为它更熟悉。

在 Docker 中启动一个容器镜像仓库：

```bash
docker load -i registry_2.8.2.tar
docker run -d -p 5000:5000 --restart=always --name registry registry:2.8.2
```

### 把 Flannel 容器载入 Docker 仓库

**注意**：*本实验选择 Flannel 是出于熟悉。请为你自己的环境选择最合适的 CNI。*

```bash
docker load -i flannel_flannel_v0.22.0.tar
docker load -i flannel_flannel-cni-plugin_v1.1.2.tar
docker tag flannel/flannel:v0.22.0 localhost:5000/flannel/flannel:v0.22.0
docker tag flannel/flannel-cni-plugin:v1.1.1 localhost:5000/flannel/flannel-cni-plugin:v1.1.1
docker push localhost:5000/flannel/flannel:v0.22.0
docker push localhost:5000/flannel/flannel-cni-plugin:v1.1.1
```

通过 `ctr` 载入 Kubernetes 组件的容器镜像：

```bash
image_files=(
    "registry.k8s.io/kube-apiserver:${KUBE_RELEASE}"
    "registry.k8s.io/kube-controller-manager:${KUBE_RELEASE}"
    "registry.k8s.io/kube-scheduler:${KUBE_RELEASE}"
    "registry.k8s.io/kube-proxy:${KUBE_RELEASE}"
    "registry.k8s.io/pause:3.9"
    "registry.k8s.io/etcd:3.5.7-0"
    "registry.k8s.io/coredns/coredns:v1.10.1"

)

for index in "${!image_files[@]}"; do

    if [[ -f "${image_files[$index]}" ]]; then

        # The below line loads the images where they need to be on the VM
        ctr -n k8s.io images import ${image_files[$index]}

    else

        echo "File ${image_files[$index]} not found!" 1>&2

    fi

done
```

这里很自然会有一个问题：「为什么不干脆用刚建好的 Docker 仓库来存放 K8s 组件镜像？」答案很简单——即使对传给 kubeadm 的配置文件做了正确修改，这样也根本行不通。

### 启动 Kubernetes 集群

检查是否已有集群在运行，如果有就先拆掉：

```bash
if systemctl is-active --quiet kubelet; then

    # Reset the Kubernetes cluster

    echo "A Kubernetes cluster is already running. Resetting the cluster..."

    kubeadm reset -f

fi
```

从气隙 VM 内部登录 Docker 仓库：

```bash
# OK for a demo; use secure credentials in production!

DOCKER_USER=user
DOCKER_PASS=pass
echo ${DOCKER_PASS} | docker login --username=${DOCKER_USER} --password-stdin localhost:5000
```

创建集群配置文件并初始化集群：

```bash
echo "---

apiVersion: kubeadm.k8s.io/v1beta3
kind: ClusterConfiguration
clusterName: kubernetes
kubernetesVersion: v1.27.3
networking:
    dnsDomain: cluster.local
    podSubnet: 10.244.0.0/16 # --pod-network-cidr
    serviceSubnet: 10.96.0.0/12
---
apiVersion: kubeadm.k8s.io/v1beta3
kind: InitConfiguration
localAPIEndpoint:
    advertiseAddress: 10.10.10.10 # Update to the IP address of the air gap VM
    bindPort: 6443
nodeRegistration:
    criSocket: unix:///run/containerd/containerd.sock # or rely on autodetection
    name: airgap # this must match the hostname of the air gap VM
# Since this is a single node cluster, this taint has to be commented out,
# otherwise the coredns pods will not come up.
# taints:
# - effect: NoSchedule
# key: node-role.kubernetes.io/master" > kubeadm_cluster.yaml

kubeadm init --config kubeadm_config.yaml
```

设置 `$KUBECONFIG`，并用 `kubectl` 等到 API server 健康：

```bash
export KUBECONFIG=/etc/kubernetes/admin.conf

until kubectl get nodes; do
    echo -e "\nWaiting for API server to respond..." 1>&2
    sleep 5

done
```

### 配置网络

更新 Flannel 清单中的镜像位置，并应用它：

```bash
sed -i 's/image: docker\.io/image: localhost:5000/g' kube-flannel.yaml
kubectl apply -f kube-flannel.yaml
```

持续运行 `kubectl get pods -A --watch`，直到所有 Pod 都处于运行状态。

## 运行一个示例 Pod

集群已经可用，下一步就是工作负载。为了这个简单演示，将部署 [Podinfo](https://github.com/stefanprodan/podinfo) 应用。

### 安装 Helm

流程的第一部分必须在宿主机/笔记本上执行。如果尚未安装，请参照 [Installing Helm](https://helm.sh/docs/intro/install/) 安装 Helm。

接着，下载 Linux 版 helm 二进制：

```bash
UARCH=$(uname -m)
# Reset the architecture variables if needed
if [[ "$UARCH" == "arm64" || "$UARCH" == "aarch64" ]]; then

    ARCH="aarch64"
    K8s_ARCH="arm64"

else

    ARCH="x86_64"
    K8s_ARCH="amd64"

fi

curl -LO https://get.helm.sh/helm-v3.12.2-linux-${K8s_ARCH}.tar.gz
```

添加 Podinfo 的 helm 仓库，下载 Podinfo helm chart，下载 Podinfo 容器镜像，最后把它保存到本地磁盘：

```bash
helm repo add https://stefanprodan.github.io/podinfo
helm fetch podinfo/podinfo --version 6.4.0
docker pull ghcr.io/stefanprodan/podinfo:6.4.0
```

### 把 podinfo 镜像保存为本地磁盘上的 tar 文件

```bash
docker save -o podinfo_podinfo-6.4.0.tar ghcr.io/stefanprodan/podinfo
```

### 把镜像搬过气隙

复用气隙 VM 上创建的 `~/tmp` 目录来把这些制品搬过气隙：

```bash
scp -i <<SSH_KEY>> <<FILE>> <<AIRGAP_VM_USER>>@<<AIRGAP_VM_IP>>:~/tmp/
```

### 在隔离侧继续

*现在切换到气隙 VM，进行安装流程的剩余部分。*

切换到 `~/tmp`：

```bash
cd ~/tmp
```

解出并移动 `helm` 二进制：

```bash
tar -zxvf helm-v3.0.0-linux-amd64.tar.gz
mv linux-amd64/helm /usr/local/bin/helm
```

把 Podinfo 容器镜像载入本地 Docker 仓库：

```bash
docker load -i podinfo_podinfo-6.4.0.tar
docker tag podinfo/podinfo:6.4.0 localhost:5000/podinfo/podinfo:6.4.0
docker push localhost:5000/podinfo/podinfo:6.4.0
```

确认 `$KUBECONFIG` 设置正确，然后安装 Podinfo Helm chart：

```bash
# Outside of a demo or lab environment, use lower (or even least) privilege
# credentials to manage your workloads.
export KUBECONFIG=/etc/kubernetes/admin.conf
helm install podinfo ./podinfo-6.4.0.tgz --set image.repository=localhost:5000/podinfo/podinfo
```

验证 Podinfo 应用已经起来：

```bash
kubectl get pods -n default
```

或者运行 k9s（一个 Kubernetes 的终端用户界面）：

```bash
k9s
```

## Zarf

Zarf 是一个开源工具，采用声明式的方式来打包与交付软件，包括跨气隙交付。本节将用 Zarf 把同一个 podinfo 应用安装到气隙 VM 上。第一步是在宿主机/笔记本上安装 [Zarf](https://zarf.dev/install/)。

另一种做法是从 [GitHub](https://github.com/defenseunicorns/zarf/releases/) 下载适用于不同 OS/CPU 架构的预编译二进制到宿主机/笔记本。

气隙内的 VM 上同样需要一个二进制：

```bash
UARCH=$(uname -m)
# Set the architecture variables if needed
if [[ "$UARCH" == "arm64" || "$UARCH" == "aarch64" ]]; then

    ARCH="aarch64"
    K8s_ARCH="arm64"

else

    ARCH="x86_64"
    K8s_ARCH="amd64"

fi

export ZARF_VERSION=v0.28.3

curl -LO "https://github.com/defenseunicorns/zarf/releases/download/${ZARF_VERSION}/zarf_${ZARF_VERSION}_Linux_${K8s_ARCH}"
```

Zarf 需要通过一个 init 包把自己引导进 Kubernetes 集群。这个包也需要搬过气隙，所以我们把它下载到宿主机/笔记本上：

```bash
curl -LO "https://github.com/defenseunicorns/zarf/releases/download/${ZARF_VERSION}/zarf-init-${K8s_ARCH}-${ZARF_VERSION}.tar.zst"
```

Zarf 的声明式能力是通过 `zarf.yaml` 文件实现的。以下是本次 Podinfo 安装所用的 `zarf.yaml`。把它写到宿主机/笔记本上任何你有写权限的目录；家目录即可：

```bash
echo 'kind: ZarfPackageConfig
metadata:
    name: podinfo
    description: "Deploy helm chart for the podinfo application in K8s via zarf"
components:
    - name: podinfo
        required: true
        charts:
            - name: podinfo
              version: 6.4.0
              namespace: podinfo-helm-namespace
              releaseName: podinfo
              url: https://stefanprodan.github.io/podinfo
        images:
        - ghcr.io/stefanprodan/podinfo:6.4.0' > zarf.yaml
```

下一步是构建 Podinfo 包。这必须在与 `zarf.yaml` 文件所在的同一目录下进行。

```bash
zarf package create --confirm
```

该命令会下载所定义的 helm chart 与镜像，并把它们放进写到磁盘的单个文件里。这个单一文件就是全部需要搬过气隙的东西：

```bash
ls zarf-package-*
```

输出示例：

```bash
zarf-package-podinfo-arm64.tar.zst
```

把 linux 版 zarf 二进制、zarf init 包与 Podinfo 包搬到气隙 VM：

```bash
scp -i <<SSH_KEY>> <<FILE>> <<AIRGAP_VM_USER>>@<<AIRGAP_VM_IP>>:~/tmp/
```

在气隙 VM 上，切换到放置所有制品的 `~/tmp` 目录：

```bash
cd ~/tmp
```

把 `$KUBECONFIG` 设为带有本地集群凭据的文件；同时设置 Zarf 版本：

```bash
export KUBECONFIG=/etc/kubernetes/admin.conf

export ZARF_VERSION=$(zarf version)
```

给 `zarf` 二进制加上可执行权限，并（以 `root` 身份）把它移到 `/usr/bin`：

```bash
chmod +x zarf && sudo mv zarf /usr/bin
```

同样地，把 Zarf init 包移到 `/usr/bin`：

```bash
mv zarf-init-arm64-${ZARF_VERSION}.tar.zst /usr/bin
```

把 Zarf 初始化进集群：

```bash
zarf init --confirm --components=git-server
```

命令结束后，一个 Zarf 包就准备好部署了。

```bash
zarf package deploy
```

该命令会在当前目录搜索 Zarf 包。选择 podinfo 包（`zarf-package-podinfo-${K8s_ARCH}.tar.zst`）并继续。包部署完成后，运行 `zarf tools monitor` 以启动 k9s 查看集群。

手工逐类搬运与 Zarf 单包交付的差异如下：

{{< figure src="/images/posts/kubernetes/542-bootstrap-an-air-gapped-cluster-with-kubeadm/02-manual-vs-zarf.svg"
    caption="两种跨气隙交付方式的对比：手工方式需要逐类梳理并分别搬运 rpm、二进制、镜像与清单，Zarf 则把 chart 与镜像声明在 zarf.yaml 中，打包成单个 tar.zst，跨气隙只搬一个文件。" >}}

## 结论

这是可以用来搭建气隙集群的一种方法，以及部署业务应用的两种方法。在不同操作系统上，需要跨气隙搬运的具体软件制品可能有所不同，但概念上这个流程仍然成立。

这个演示也制造了一个人造的气隙环境。在真实世界里，每一个被遗漏的依赖都可能意味着数小时、甚至数天或数周的返工，才能让软件在气隙环境中跑起来。这个人造气隙还掩盖了一些常见的跨气隙软件交付方法，例如使用*数据二极管（data diode）*。视环境而定，数据二极管的成本可能非常高昂。此外，本次没有任何制品在被搬过气隙之前经过扫描。气隙的存在本身就意味着那边运行的工作负载更敏感，除非确认安全，否则不应把任何东西搬过去。

---

## 总结

- **气隙可复现**：把默认路由指向 dummy 接口就能造出「公网不可达但宿主机可达」的环境，`scp` 足以模拟一次物理搬运，适合在家里反复练习这套流程。
- **清单比命令更重要**：14 类制品里最难想到的是 systemd unit、kubeadm drop-in 与 CNI 清单这类「平时被顺带装上」的文件；先做完一遍再逐条过报错，是唯一能保证不漏的办法。
- **镜像有两条通道**：K8s 组件镜像必须用 `ctr -n k8s.io images import` 直接灌进 containerd（作者明确说走本地 registry 行不通）；CNI 与业务镜像才走 Docker 的 `localhost:5000`。
- **单节点的经典坑**：master taint 不去掉，CoreDNS 就调度不上去，`kubectl get pods -A` 会永远卡在 Pending；另外 containerd 的 `cri` 插件默认关闭，不启用 kubeadm 就找不到 CRI socket。
- **Zarf 改变的是交付粒度**：手工方式是「一件件搬制品」，Zarf 是「搬一个声明好的包」，后者把依赖梳理从人工变成 `zarf package create` 的一次构建，也天然便于审计。代价是必须先在联网侧把 chart 与镜像声明清楚。
- **本文的边界**：人造气隙跳过了数据二极管与制品扫描这两件事，而它们在真实敏感环境里恰恰是硬要求；把本文当流程模板可以，当安全方案不行。
