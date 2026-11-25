# 用 LTSP 为 Kubernetes 搭建可网络启动的服务器集群

> 原文标题：Building a Network Bootable Server Farm for Kubernetes with LTSP
> 原文链接：https://kubernetes.io/blog/2018/10/02/building-a-network-bootable-server-farm-for-kubernetes-with-ltsp/
> 发布日期：2018-10-02
> 原文作者：Andrei Kvapil（WEDOS）

---

## 核心要点

- 核心思路是把「装系统」也交给 Dockerfile：镜像是 CI 用 Dockerfile 构建出来的 squashfs 根文件系统，节点每次启动都从网络重新下载，本地不留任何持久状态。
- 节点根文件系统跑在 overlay 上，重启即回到初始状态（和 Docker 容器一样）；需要持久化的目录靠 `lts.conf` 里的 `FSTAB_*` 变量挂到本地盘上。
- 服务端只有两个必需组件：**TFTP-server**（下发 kernel、initramfs 和 `lts.conf`）与 **NBD-server**（分发 squashfs 根镜像，可换成 NFS 或 AoE）；DHCP 负责下发 `next-server` 和 `filename`。
- 作者另外维护 3 个补丁（EFI 的 GRUB2 支持、`PREINIT` 钩子、从 chroot 内的 `lts.conf` 读 initramfs 参数）和 1 个让 NBD-server 在前台运行的 wrapper 脚本。
- 构建用 Docker 多阶段：`ltsp-base`（装 LTSP 服务端）→ `basesystem`（debootstrap 出 chroot）→ `builder`（可选，源码编译内核模块）→ `ltsp-image`（装 Docker/kubelet 并 `ltsp-update-image`）→ 最终阶段只留 squashfs、kernel 与 initramfs。
- 两个硬约束：TFTP 无法穿透 NAT，所以 Deployment 必须用 `hostNetwork: true`（或 pipework 这类非常规手段），不能走 Service 抽象；另外作者自己声明这只是 hack，Kubernetes 并不官方支持。

## 导读

这是一篇把「不可变基础设施」推到极致的实践文章：作者不满足于在节点上装 OS 再用配置管理收敛，而是让节点完全无盘启动——kernel 和 initramfs 从 TFTP 拉，根文件系统从 NBD 拉的 squashfs 镜像，重启后所有改动自动消失。整套镜像的组装过程写在一个 Dockerfile 里，于是版本控制、分支、CI 这些本来服务于容器的工具直接用来产出「节点镜像」，新的裸机服务器开机即入集群。文章给出了完整的 Dockerfile 分阶段写法、`lts.conf` 的变量体系、`hostNetwork` 的 Deployment 示例和 `dhcpd.conf` 片段。读完之后你应该能判断这套方案适不适合自己的裸机集群，以及它在 2018 年受到的边界限制（TFTP 与 NAT、非官方支持）在哪里。

---

本文介绍一个对 Kubernetes 来说很酷的技术：LTSP。它对大规模裸机 Kubernetes 部署很有用。

你不再需要操心在每台节点上安装操作系统和二进制文件了。为什么？因为你可以通过 Dockerfile 自动完成这件事！

你可以买 100 台新服务器、直接放进生产环境，它们立刻就能干活——这真的挺惊人的。

有兴趣了吗？我带你走一遍它是怎么工作的。

## 概要

***请注意**：这是一个很酷的 hack，但 Kubernetes 并不官方支持它。*

首先，我们需要搞清楚它究竟是怎么工作的。

简单说，我们为所有节点准备好了包含操作系统、Docker、Kubelet 以及其他一切所需内容的镜像。这个带内核的镜像由 CI 用 Dockerfile 自动构建。终端节点通过网络从这个镜像启动内核和操作系统。

节点把 overlay 当作根文件系统，重启之后任何改动都会丢失（就像 Docker 容器里那样）。你有一个配置文件，可以在里面描述挂载点和节点启动时要执行的一些初始化命令（例如：设置 root 用户的 ssh-key、执行 kubeadm join 命令）。

> 💡 **译注**：能「重启即还原」的前提是根文件系统被拆成两层——下层是只读的 squashfs 镜像（可以多台节点共享同一份，甚至用 `NBD_TO_RAM` 一次性读进内存），上层是可写的 tmpfs 或本地盘，overlayfs 把两层叠成 `/`。这也是为什么节点启动并不需要「安装」这一步：没有写盘动作，就没有安装过程。反过来，镜像再怎么改都不可能改变已经启动的节点，所以作者把「更新」定义成「重启」，把「配置差异」推到 `lts.conf` 的 `FSTAB_*`/`RCFILE_*` 变量里。

### 镜像准备过程

我们要用 LTSP 项目，因为它提供了搭建网络启动环境所需的一切。基本上，LTSP 就是一堆 shell 脚本，它们让我们的日子好过很多。

LTSP 提供了一个 initramfs 模块、一些辅助脚本，以及一套配置系统，在启动早期、主 init 进程被调用之前把系统准备好。

**镜像准备流程是这样的：**

- 在 chroot 环境里部署基础系统。
- 在里面做所有需要的改动，安装软件。
- 执行 `ltsp-build-image` 命令。

之后，你会从 chroot 得到一个打包了所有软件的 squashfs 镜像。每台节点在启动时下载这个镜像，把它当作 rootfs 使用。要更新节点，重启它就行：新的 squashfs 镜像会被下载并挂载成 rootfs。

### 服务端组件

**在我们这个场景里，LTSP 的服务端部分包含两个组件：**

- **TFTP-server**：TFTP 是最初的协议，用来下载内核、initramfs 和主配置 `lts.conf`。
- **NBD-server**：NBD 协议用来把 squashfs 根镜像分发给客户端。这是最快的方式，但如果你愿意，也可以换成 NFS 或 AoE 协议。

你还需要：

- **DHCP-server**：它会向客户端下发 IP 配置和几个特定选项，让客户端能够从我们的 LTSP-server 启动。

下图是启动期的服务端组件与协议分工——两段式下载是最关键的设计点：

{{< figure src="/images/posts/kubernetes/240-building-a-network-bootable-server-farm-for-kubernetes-with-ltsp/01-boot-flow.svg"
    caption="DHCP 只负责指路，TFTP 下发内核与 initramfs，NBD 负责把整个根文件系统以块设备形式喂给节点。" >}}

### 节点启动过程

**节点是这样启动的：**

- 第一次，节点向 DHCP 请求 IP 配置以及 `next-server`、`filename` 选项。
- 接着，节点应用这些配置并下载引导器（pxelinux 或 grub）。
- 引导器会下载并读取带有内核和 initramfs 镜像的配置。
- 然后引导器下载内核和 initramfs，带上特定的 cmdline 选项执行它。
- 启动过程中，initramfs 模块处理 cmdline 里的选项，执行一些动作，比如连接 NBD 设备、准备 overlay rootfs 等。
- 之后它会调用 ltsp-init 系统，而不是常规的 init。
- ltsp-init 脚本会在更早的阶段、主 init 被调用之前准备好系统。基本就是应用 `lts.conf`（主配置）里的设置：写入 fstab 和 rc.local 条目等等。
- 调用主 init（systemd），它会像往常一样启动配置好的系统，挂载 fstab 里的共享、启动 target 与服务、执行 rc.local 文件里的命令。
- 最后你得到一个完全配置好、已经启动、可以继续操作的系统。

下图把这一串步骤按时间顺序排开，标出每一步由谁执行：

{{< figure src="/images/posts/kubernetes/240-building-a-network-bootable-server-farm-for-kubernetes-with-ltsp/02-boot-sequence.svg"
    caption="从 DHCP 到 kubeadm join：前五步在 initramfs 里完成，ltsp-init 接管后交给 systemd，最后靠 rc.local 把节点加入集群。" >}}

## 准备服务端

就像我之前说的，我用 Dockerfile 自动准备带 squashfs 镜像的 LTSP-server。这个方法相当好，因为所有步骤都描述在你的 git 仓库里。你有版本控制、分支、CI，以及你在准备常规 Docker 项目时用惯的一切。

另一种做法是手动执行所有步骤来部署 LTSP 服务器。这对学习和理解基本原理来说是很好的练习。

就照这里列出的所有步骤手动重复一遍，试试不用 Dockerfile 来安装 LTSP。

### 用到的补丁列表

LTSP 还有一些问题，作者暂时不想合入。不过 LTSP 很容易定制，所以我为自己准备了几个补丁，在这里分享出来。

如果社区能热情接受我的方案，我会创建一个 fork。

- [feature-grub.diff](https://github.com/kvaps/ltsp/compare/feature-grub.diff)
  LTSP 默认不支持 EFI，所以我准备了一个补丁，加入带 EFI 支持的 GRUB2。
- [feature\_preinit.diff](https://github.com/kvaps/ltsp/compare/feature_preinit.diff)
  这个补丁给 `lts.conf` 增加了一个 `PREINIT` 选项，允许你在主 init 调用之前运行自定义命令。它对修改 systemd unit、配置网络很有用。值得注意的是，启动环境里的所有环境变量都被保存下来，你可以在自己的脚本里使用它们。
- [feature\_initramfs\_params\_from\_lts\_conf.diff](https://github.com/kvaps/ltsp/compare/feature_initramfs_params_from_lts_conf.diff)
  解决了 `NBD_TO_RAM` 选项的问题，打完这个补丁你可以在 chroot 内的 `lts.conf` 里指定它（而不是在 tftp 目录里）。
- [nbd-server-wrapper.sh](https://gist.githubusercontent.com/kvaps/1a6a7d8b73bf7444f0f99b22379c9e4e/raw/eb0d60c638ef72b7e28438b7f4d2beda89c41f75/nbd-server-wrapper.sh)
  这不是补丁，而是一个特殊的 wrapper 脚本，让 NBD-server 在前台运行。如果你想把它跑在 Docker 容器里，这个很有用。

### Dockerfile 各阶段

我们会在 Dockerfile 里使用[分阶段构建](https://docs.docker.com/develop/develop-images/multistage-build/)，让 Docker 镜像里只留下需要的部分。无用的部分会从最终镜像里移除。

```
ltsp-base
(install basic LTSP server software)
   |
   |---basesystem
   |   (prepare chroot with main software and kernel)
   |     |
   |     |---builder
   |     |   (build additional software from sources, if needed)
   |     |
   |     '---ltsp-image
   |         (install additional software, docker, kubelet and build squashed image)
   |
   '---final-stage
       (copy squashed image, kernel and initramfs into first stage)
```

#### 阶段 1：ltsp-base

开始写我们的 Dockerfile。这是第一部分：

```
FROM ubuntu:16.04 as ltsp-base

ADD nbd-server-wrapper.sh /bin/
ADD /patches/feature-grub.diff /patches/feature-grub.diff
RUN apt-get -y update \
 && apt-get -y install \
      ltsp-server \
      tftpd-hpa \
      nbd-server \
      grub-common \
      grub-pc-bin \
      grub-efi-amd64-bin \
      curl \
      patch \
 && sed -i 's|in_target mount|in_target_nofail mount|' \
      /usr/share/debootstrap/functions \
  # Add EFI support and Grub bootloader (#1745251)
 && patch -p2 -d /usr/sbin < /patches/feature-grub.diff \
 && rm -rf /var/lib/apt/lists \
 && apt-get clean
```

到这个阶段，我们的 Docker 镜像里已经装好了：

- NBD-server
- TFTP-server
- 带 grub 引导器支持的 LTSP 脚本（用于 EFI）

#### 阶段 2：basesystem

在这个阶段，我们会准备一个带基础系统的 chroot 环境，并安装基础软件和内核。

我们使用经典的 **debootstrap** 而不是 **ltsp-build-client** 来准备基础镜像，因为 **ltsp-build-client** 会安装 GUI 和其他一些我们做服务器部署时不需要的东西。

```
FROM ltsp-base as basesystem

ARG DEBIAN_FRONTEND=noninteractive

# Prepare base system
RUN debootstrap --arch amd64 xenial /opt/ltsp/amd64

# Install updates
RUN echo "\
      deb http://archive.ubuntu.com/ubuntu xenial main restricted universe multiverse\n\
      deb http://archive.ubuntu.com/ubuntu xenial-updates main restricted universe multiverse\n\
      deb http://archive.ubuntu.com/ubuntu xenial-security main restricted universe multiverse" \
      > /opt/ltsp/amd64/etc/apt/sources.list \
 && ltsp-chroot apt-get -y update \
 && ltsp-chroot apt-get -y upgrade

# Installing LTSP-packages
RUN ltsp-chroot apt-get -y install ltsp-client-core

# Apply initramfs patches
# 1: Read params from /etc/lts.conf during the boot (#1680490)
# 2: Add support for PREINIT variables in lts.conf
ADD /patches /patches
RUN patch -p4 -d /opt/ltsp/amd64/usr/share < /patches/feature_initramfs_params_from_lts_conf.diff \
 && patch -p3 -d /opt/ltsp/amd64/usr/share < /patches/feature_preinit.diff

# Write new local client config for boot NBD image to ram:
RUN echo "[Default]\nLTSP_NBD_TO_RAM = true" \
      > /opt/ltsp/amd64/etc/lts.conf

# Install packages
RUN echo 'APT::Install-Recommends "0";\nAPT::Install-Suggests "0";' \
      >> /opt/ltsp/amd64/etc/apt/apt.conf.d/01norecommend \
 && ltsp-chroot apt-get -y install \
      software-properties-common \
      apt-transport-https \
      ca-certificates \
      ssh \
      bridge-utils \
      pv \
      jq \
      vlan \
      bash-completion \
      screen \
      vim \
      mc \
      lm-sensors \
      htop \
      jnettop \
      rsync \
      curl \
      wget \
      tcpdump \
      arping \
      apparmor-utils \
      nfs-common \
      telnet \
      sysstat \
      ipvsadm \
      ipset \
      make

# Install kernel
RUN ltsp-chroot apt-get -y install linux-generic-hwe-16.04
```

注意，你可能会遇到某些软件包的问题，比如 `lvm2`。它们还没有针对在非特权 chroot 里安装做完整优化。它们安装后的脚本（postinstall）会尝试调用一些特权命令，可能以错误失败并阻塞软件包安装。

解决办法：

- 其中一些可以在装内核之前正常安装（比如 `lvm2`）。
- 但对另一些，你需要用[这个绕行方案](https://askubuntu.com/a/482936/327437)跳过 postinstall 脚本来安装。

#### 阶段 3：builder

现在我们可以构建所有必要的软件和内核模块了。能在这个阶段自动完成这些真的很棒。如果这里没什么要做的，你可以跳过这个阶段。

下面是安装最新 MLNX\_EN 驱动的示例：

```
FROM basesystem as builder

# Set cpuinfo (for building from sources)
RUN cp /proc/cpuinfo /opt/ltsp/amd64/proc/cpuinfo

# Compile Mellanox driver
RUN ltsp-chroot sh -cx \
   '  VERSION=4.3-1.0.1.0-ubuntu16.04-x86_64 \
   && curl -L http://www.mellanox.com/downloads/ofed/MLNX_EN-${VERSION%%-ubuntu*}/mlnx-en-${VERSION}.tgz \
      | tar xzf - \
   && export \
        DRIVER_DIR="$(ls -1 | grep "MLNX_OFED_LINUX-\|mlnx-en-")" \
        KERNEL="$(ls -1t /lib/modules/ | head -n1)" \
   && cd "$DRIVER_DIR" \
   && ./*install --kernel "$KERNEL" --without-dkms --add-kernel-support \
   && cd - \
   && rm -rf "$DRIVER_DIR" /tmp/mlnx-en* /tmp/ofed*'

# Save kernel modules
RUN ltsp-chroot sh -c \
    ' export KERNEL="$(ls -1t /usr/src/ | grep -m1 "^linux-headers" | sed "s/^linux-headers-//g")" \
   && tar cpzf /modules.tar.gz /lib/modules/${KERNEL}/updates'
```

#### 阶段 4：ltsp-image

在这个阶段，我们安装上一步构建出来的东西：

```
FROM basesystem as ltsp-image

# Retrieve kernel modules
COPY --from=builder /opt/ltsp/amd64/modules.tar.gz /opt/ltsp/amd64/modules.tar.gz

# Install kernel modules
RUN ltsp-chroot sh -c \
    ' export KERNEL="$(ls -1t /usr/src/ | grep -m1 "^linux-headers" | sed "s/^linux-headers-//g")" \
   && tar xpzf /modules.tar.gz \
   && depmod -a "${KERNEL}" \
   && rm -f /modules.tar.gz'
```

然后做一些额外的改动来最终确定我们的 ltsp-image：

```
# Install docker
RUN ltsp-chroot sh -c \
   '  curl -fsSL https://download.docker.com/linux/ubuntu/gpg | apt-key add - \
   && echo "deb https://download.docker.com/linux/ubuntu xenial stable" \
        > /etc/apt/sources.list.d/docker.list \
   && apt-get -y update \
   && apt-get -y install \
        docker-ce=$(apt-cache madison docker-ce | grep 18.06 | head -1 | awk "{print $ 3}")'

# Configure docker options
RUN DOCKER_OPTS="$(echo \
      --storage-driver=overlay2 \
      --iptables=false \
      --ip-masq=false \
      --log-driver=json-file \
      --log-opt=max-size=10m \
      --log-opt=max-file=5 \
      )" \
 && sed "/^ExecStart=/ s|$| $DOCKER_OPTS|g" \
      /opt/ltsp/amd64/lib/systemd/system/docker.service \
      > /opt/ltsp/amd64/etc/systemd/system/docker.service

# Install kubeadm, kubelet and kubectl
RUN ltsp-chroot sh -c \
      '  curl -s https://packages.cloud.google.com/apt/doc/apt-key.gpg | apt-key add - \
      && echo "deb http://apt.kubernetes.io/ kubernetes-xenial main" \
           > /etc/apt/sources.list.d/kubernetes.list \
      && apt-get -y update \
      && apt-get -y install kubelet kubeadm kubectl cri-tools'

# Disable automatic updates
RUN rm -f /opt/ltsp/amd64/etc/apt/apt.conf.d/20auto-upgrades

# Disable apparmor profiles
RUN ltsp-chroot find /etc/apparmor.d \
      -maxdepth 1 \
      -type f \
      -name "sbin.*" \
      -o -name "usr.*" \
      -exec ln -sf "{}" /etc/apparmor.d/disable/ \;

# Write kernel cmdline options
RUN KERNEL_OPTIONS="$(echo \
      init=/sbin/init-ltsp \
      forcepae \
      console=tty1 \
      console=ttyS0,9600n8 \
      nvme_core.default_ps_max_latency_us=0 \
    )" \
 && sed -i "/^CMDLINE_LINUX_DEFAULT=/ s|=.*|=\"${KERNEL_OPTIONS}\"|" \
      "/opt/ltsp/amd64/etc/ltsp/update-kernels.conf"
```

然后我们从 chroot 制作 squashfs 镜像：

```
# Cleanup caches
RUN rm -rf /opt/ltsp/amd64/var/lib/apt/lists \
 && ltsp-chroot apt-get clean

# Build squashed image
RUN ltsp-update-image
```

#### 阶段 5：最终阶段

在最终阶段，我们只保留 squashfs 镜像以及带 initramfs 的内核。

```
FROM ltsp-base
COPY --from=ltsp-image /opt/ltsp/images /opt/ltsp/images
COPY --from=ltsp-image /etc/nbd-server/conf.d /etc/nbd-server/conf.d
COPY --from=ltsp-image /var/lib/tftpboot /var/lib/tftpboot
```

好，现在我们有一个 Docker 镜像，里面包含：

- TFTP-server
- NBD-server
- 配置好的引导器
- 带 initramfs 的内核
- squashfs 根镜像

## 使用

好，现在带 LTSP-server、内核、initramfs 和 squashfs 根镜像的 Docker 镜像已经完全准备好了，我们可以用它来跑部署。

我们可以照常做，但还有一件事是网络。不幸的是，我们的部署没法用标准的 Kubernetes Service 抽象，因为 TFTP 无法在 NAT 后面工作。启动期间，我们的节点还不属于 Kubernetes 集群，它们需要 ExternalIP，但 Kubernetes 总是为 ExternalIP 启用 NAT，而且没有办法覆盖这个行为。

目前我有两种办法绕过：用 `hostNetwork: true`，或者用 [pipework](https://github.com/dreamcat4/docker-images/blob/master/pipework/3.%20Examples.md#kubernetes)。第二种方案还能带来冗余，因为一旦失败，IP 会随着 Pod 一起迁移到另一个节点。不幸的是，pipework 不是原生方案，安全性也更低。
如果你有更好的选择，请告诉我。

下面是使用 hostNetwork 的部署示例：

```
apiVersion: extensions/v1beta1
kind: Deployment
metadata:
  name: ltsp-server
  labels:
      app: ltsp-server
spec:
  selector:
    matchLabels:
      name: ltsp-server
  replicas: 1
  template:
    metadata:
      labels:
        name: ltsp-server
    spec:
      hostNetwork: true
      containers:
      - name: tftpd
        image: registry.example.org/example/ltsp:latest
        command: [ "/usr/sbin/in.tftpd", "-L", "-u", "tftp", "-a", ":69", "-s", "/var/lib/tftpboot" ]
        lifecycle:
          postStart:
            exec:
              command: ["/bin/sh", "-c", "cd /var/lib/tftpboot/ltsp/amd64; ln -sf config/lts.conf ." ]
        volumeMounts:
        - name: config
          mountPath: "/var/lib/tftpboot/ltsp/amd64/config"

      - name: nbd-server
        image: registry.example.org/example/ltsp:latest
        command: [ "/bin/nbd-server-wrapper.sh" ]

      volumes:
      - name: config
        configMap:
          name: ltsp-config
```

如你所见，它还需要一个带 **lts.conf** 文件的 configmap。
下面是我自己那份的示例片段：

```
apiVersion: v1
kind: ConfigMap
metadata:
  name: ltsp-config
data:
  lts.conf: |
    [default]
    KEEP_SYSTEM_SERVICES           = "ssh ureadahead dbus-org.freedesktop.login1 systemd-logind polkitd cgmanager ufw rpcbind nfs-kernel-server"

    PREINIT_00_TIME                = "ln -sf /usr/share/zoneinfo/Europe/Prague /etc/localtime"
    PREINIT_01_FIX_HOSTNAME        = "sed -i '/^127.0.0.2/d' /etc/hosts"
    PREINIT_02_DOCKER_OPTIONS      = "sed -i 's|^ExecStart=.*|ExecStart=/usr/bin/dockerd -H fd:// --storage-driver overlay2 --iptables=false --ip-masq=false --log-driver=json-file --log-opt=max-size=10m --log-opt=max-file=5|' /etc/systemd/system/docker.service"

    FSTAB_01_SSH                   = "/dev/data/ssh     /etc/ssh          ext4 nofail,noatime,nodiratime 0 0"
    FSTAB_02_JOURNALD              = "/dev/data/journal /var/log/journal  ext4 nofail,noatime,nodiratime 0 0"
    FSTAB_03_DOCKER                = "/dev/data/docker  /var/lib/docker   ext4 nofail,noatime,nodiratime 0 0"

    # Each command will stop script execution when fail
    RCFILE_01_SSH_SERVER           = "cp /rofs/etc/ssh/*_config /etc/ssh; ssh-keygen -A"
    RCFILE_02_SSH_CLIENT           = "mkdir -p /root/.ssh/; echo 'ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABAQDBSLYRaORL2znr1V4a3rjDn3HDHn2CsvUNK1nv8+CctoICtJOPXl6zQycI9KXNhANfJpc6iQG1ZPZUR74IiNhNIKvOpnNRPyLZ5opm01MVIDIZgi9g0DUks1g5gLV5LKzED8xYKMBmAfXMxh/nsP9KEvxGvTJB3OD+/bBxpliTl5xY3Eu41+VmZqVOz3Yl98+X8cZTgqx2dmsHUk7VKN9OZuCjIZL9MtJCZyOSRbjuo4HFEssotR1mvANyz+BUXkjqv2pEa0I2vGQPk1VDul5TpzGaN3nOfu83URZLJgCrX+8whS1fzMepUYrbEuIWq95esjn0gR6G4J7qlxyguAb9 admin@kubernetes' >> /root/.ssh/authorized_keys"
    RCFILE_03_KERNEL_DEBUG         = "sysctl -w kernel.unknown_nmi_panic=1 kernel.softlockup_panic=1; modprobe netconsole netconsole=@/vmbr0,@10.9.0.15/"
    RCFILE_04_SYSCTL               = "sysctl -w fs.file-max=20000000 fs.nr_open=20000000 net.ipv4.neigh.default.gc_thresh1=80000 net.ipv4.neigh.default.gc_thresh2=90000 net.ipv4.neigh.default.gc_thresh3=100000"
    RCFILE_05_FORWARD              = "echo 1 > /proc/sys/net/ipv4/ip_forward"
    RCFILE_06_MODULES              = "modprobe br_netfilter"
    RCFILE_07_JOIN_K8S             = "kubeadm join --token 2a4576.504356e45fa3d365 10.9.0.20:6443 --discovery-token-ca-cert-hash sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
```

- **KEEP\_SYSTEM\_SERVICES**：启动期间 LTSP 会自动移除一些服务，这个变量用来阻止该行为。
- **PREINIT\_**\*：这里列出的命令会在 systemd 运行之前执行（这个功能由 [feature\_preinit.diff](#用到的补丁列表) 补丁加入）。
- **FSTAB\_**\*：这里写的条目会被加到 `/etc/fstab` 文件里。
  如你所见，我用了 `nofail` 选项，意思是如果分区不存在，启动会继续而不会报错。
  如果你完全无盘，可以删掉 FSTAB 设置，或者在那里配置远程文件系统。
- **RCFILE\_**\*：这些命令会被写入 `rc.local` 文件，由 systemd 在启动期间调用。
  这里我加载内核模块、加了一些 sysctl 调优，然后调用 `kubeadm join` 命令，把节点加入 Kubernetes 集群。

你可以从 [lts.conf manpage](http://manpages.ubuntu.com/manpages/xenial/man5/lts.conf.5.html) 获取所用到变量的更多细节。

现在你可以配置 DHCP 了。基本上你需要设置 `next-server` 和 `filename` 选项。

我用的是 ISC-DHCP server，下面是 `dhcpd.conf` 示例：

```
shared-network ltsp-network {
    subnet 10.9.0.0 netmask 255.255.0.0 {
        authoritative;
        default-lease-time -1;
        max-lease-time -1;

        option domain-name              "example.org";
        option domain-name-servers      10.9.0.1;
        option routers                  10.9.0.1;
        next-server                     ltsp-1;  # write LTSP-server hostname here

        if option architecture = 00:07 {
            filename "/ltsp/amd64/grub/x86_64-efi/core.efi";
        } else {
            filename "/ltsp/amd64/grub/i386-pc/core.0";
        }

        range 10.9.200.0 10.9.250.254; 
    }
```

你可以从这里起步，但像我这样有多个 LTSP-server 的人，会用 Ansible playbook 为每台节点静态配置租约（lease）。

试着启动你的第一台节点。如果一切正确，你就会得到一个运行中的系统。节点也会被加入你的 Kubernetes 集群。

现在你可以试着做自己的修改了。

如果你需要更多东西，注意 LTSP 很容易改造以满足你的需求。随便翻翻源码，你会在里面找到很多答案。

**更新：** *很多人问我：为什么不用 CoreOS 加 Ignition？*

*我可以回答。这里的主要特性是镜像准备过程，而不是配置。用 LTSP 的话你有一个经典的 Ubuntu 系统，凡是能装在 Ubuntu 上的东西也都能写在 Dockerfile 里。用 CoreOS 的话你没有那么多自由，在启动镜像的构建阶段无法轻易添加自定义内核模块和软件包。*

---

## 总结

- **契约是「无状态节点 + 镜像即代码」**：节点的所有内容都在 squashfs 里，重启等于回滚。这让「加机器」变成纯流水线操作（开机 → DHCP → 入集群），也让「改配置」变成一次镜像构建 + 全量重启，而不是在 N 台机器上跑配置管理。代价是任何需要跨重启保留的东西，都必须显式挂到 `FSTAB_*` 指出的独立分区上。
- **两段式下载是有意为之**：TFTP 只传 kernel/initramfs/`lts.conf`，体积小、实现简单；真正的根文件系统走 NBD 的块设备，比 TFTP 传整个 rootfs 快得多。这也解释了为什么 `NBD_TO_RAM` 这类参数要写在 chroot 内的 `lts.conf` 里——它属于 initramfs 阶段的决策，不是服务端配置。
- **Dockerfile 分阶段是成本控制器**：`ltsp-base` 和 `basesystem` 是厚重的构建环境，最终镜像只 `COPY` 三样东西（squashfs、nbd 配置、tftpboot），所以镜像体积和构建层的复杂度被解耦。`builder` 阶段单独拆出来，是为了「源码编译内核模块」这种脏活不污染最终层。
- **最容易踩的坑是 TFTP 与 NAT**：TFTP 是 UDP + 明文协商端口的协议，天生过不了 NAT，而节点在启动时还不属于集群、也不受 kube-proxy 保护。所以要么 `hostNetwork: true`（简单、但占用节点 69/10809 端口），要么用 pipework 给 Pod 塞一个可漂移的 IP（能冗余、但非原生且降低隔离性）。
- **它适合什么场景**：大规模裸机、硬件规格统一、节点可随时重装的环境（比如自建 GPU/存储集群）。不适合需要节点本地长期保存状态、或者依赖云厂商镜像与 instance metadata 的场景。作者自己也强调「这不是官方支持的特性」，选型时要把它当成内部工具而不是平台能力。

一句话概括：把「节点镜像」当成「容器镜像」来构建和分发，节点就变成了可以随时销毁重建的一次性资源。
