# Lima v2.3：Windows 原生运行、Linux 上的 VMnet，以及菜单式 TUI

> 原文标题：Lima v2.3: Native on Windows, VMnet on Linux, and menu TUI
> 原文链接：https://www.cncf.io/blog/2026/11/08/lima-v2-3-native-on-windows-vmnet-on-linux-and-menu-tui/
> 发布日期：2026-11-08

---

## 核心要点

- v2.3 于 2026 年 11 月 6 日发布，Windows 上新增实验性的 `hcs` 驱动：直接调用 WSL2 所用的 **Host Compute System (HCS)** API，**无需 QEMU、无需 Unix 工具链**。
- Linux 主机新增 `lima-privileged-net` 特权 helper，让 `lima: shared`／`lima: host`／`lima: bridged` 三种网络第一次在 Linux 上可用，此前只有 macOS 的 `socket_vmnet` 能做到。
- macOS 上可以把整块物理磁盘（USB 盘、外置 SSD）直通给 VZ 客户机，经 `--block-device` 传入，客户机内以 `/dev/disk/by-id/virtio-<name>` 出现。
- 磁盘直通的设计前提是「Lima 本体永不以 root 打开磁盘」，权限按设备逐个由 `sudoers` 文件授予，并由 `visudo -cf` 校验。
- `limactl menu` 提供交互式 TUI；面向 AI agent 场景新增 `--sync-exclude`（避免把 `.env`、`.git`、`node_modules` 同步进 VM）、`networkOpts.hostLoopback: false` 与 MCP 工具的 `replace`。

## 导读

Lima 一直有个不太好意思说的定位问题：在 macOS 上它是最省事的容器虚拟机方案，到了 Windows 和 Linux 上却总差一口气——Windows 得先装 QEMU，Linux 上则拿不到「真 IP」。v2.3 补的正是这两处结构性缺口：Windows 走 HCS（也就是 WSL2 底下那层），Linux 走一个特权 helper 建 bridge 和 tap。除此之外还有两项值得注意的变化：macOS 的物理磁盘直通（安全模型设计得比功能本身更值得读），以及一批为 AI coding agent 加的安全开关。这篇是发布公告，但含金量在「当前限制」和「安全模型」两节。

---

今年 7 月发布 [v2.2](https://www.cncf.io/blog/2026/07/28/lima-v2-2-windows-guests-and-tpm-2-0-emulation/) 时，我们加上了对 Windows 客户机的支持。11 月 6 日，我们发布了 Lima [v2.3](https://github.com/lima-vm/lima/releases/tag/v2.3.0)，现在它在 Windows 上可以**不依赖任何额外依赖**运行：虚拟机通过驱动 WSL2 的同一套 **Host Compute System** 启动，不需要 QEMU，也不需要 Unix 工具链。在 Linux 上，虚拟机终于拿到了 Mac 用户通过 `socket_vmnet` 早已享有的「**真实 IP 地址**」网络。而在所有宿主平台上，管理虚拟机都变得更友好了——新增了一个**终端 UI**。

# Lima 是什么？

[Lima](https://lima-vm.io)（Linux Machines）是一个用于启动本地虚拟机的命令行工具。它最初专注于在笔记本上跑容器、把 containerd 介绍给 Mac 用户；2022 年 9 月，Lima 以 Sandbox 项目身份加入 CNCF，2025 年 10 月晋级为 Incubating。今天，Lima 支持大量非容器工作负载、非 macOS 宿主、非 Linux 客户机，以及健壮的 AI 沙箱能力。

如果你用 Homebrew，可以这样安装 Lima：

```
brew install lima
```

如果你在 Windows 上，可以用 PowerShell 安装：

```
winget install Lima.Lima
```

其他安装方式见 <https://lima-vm.io/docs/installation/>。

# v2.3 的更新

## Windows 宿主：HCS 驱动（实验性）

在此之前，想在 Windows 上用 Lima 的人只有两个选择：`wsl2` 或 QEMU 驱动。v2.3 加了第三个——新的 **`hcs`** **驱动**。它直接与 [Windows Host Compute System (HCS)](https://learn.microsoft.com/en-us/virtualization/api/hcs/overview) API 对话，也就是 WSL2 构建于其上的那层 Windows 虚拟化能力。在 v2.2 的公告里我们说过，LFX mentorship 会「探索并评估针对 Windows 宿主的原生虚拟化支持」。几周之后，这项研究已经变成了一个能用的驱动。

下图是 `hcs` 驱动在整条栈里的位置——它跳过的东西正是它省下的东西：

{{< figure src="/images/posts/cncf/1653-lima-v2-3-native-on-windows-vmnet-on-linux-and-menu-tui/01-windows-drivers.svg"
    caption="hcs 驱动的调用路径：limactl 选定驱动后由驱动直接调用 HCS API，HCS 再经 Windows 虚拟化扩展建出 micro-VM，中间不再有 QEMU 与 Unix 工具链。" >}}

### 试之前

1. 在机器上[启用虚拟化](https://support.microsoft.com/en-us/windows/experience/enable-virtualization-on-windows)。
2. 在**管理员**权限的 PowerShell 里把自己加进 `Hyper-V Administrators` 组，然后重启终端：

```
net localgroup "Hyper-V Administrators" <user name> /add
```

3. 然后在 shell 里运行 Lima：

```
limactl start --vm-type hcs --plain --dns 8.8.8.8
lima
```

### 当前限制

- [只支持 `plain` 模式。目前没有文件挂载，也没有动态端口转发。](https://github.com/lima-vm/lima/issues/5663)
- [同时只能运行一个 HCS 实例，因为 HCN 网络的子网是固定的。](https://github.com/lima-vm/lima/issues/5661)
- [必须通过 `--dns` 参数显式指定 DNS 服务器。](https://github.com/lima-vm/lima/issues/5662)

细节见 [HCS 驱动文档](https://lima-vm.io/docs/config/vmtype/hcs/)。

### 更多 Windows 改进

- Lima 现在能识别 Windows 内置的 SSH 客户端、正确处理 Windows 路径，并使用匹配的 mount server。`limactl shell`、`limactl copy` 和 reverse-sshfs 挂载在标准 Windows 安装上都能工作。
- 如果你把 QEMU 装在默认位置，以前 Lima 找不到它，除非你手工把 `%PROGRAMFILES%\QEMU` 加进 `PATH`。现在 Lima 会自己检查这些常见安装目录。
- v2.2 引入的 Windows 客户机可以启动，但启动时无法定制。现在它们对 `provision` 有了有限支持：`system`、`user`、`data` 和 `dependency` 脚本可以帮你自动装软件、配客户机。`boot`、`yq` 和 `ansible` 模式尚不支持。细节见 Windows 客户机文档。

## Linux 宿主：给虚拟机真正的网络

在 macOS 上，`socket_vmnet` 会给虚拟机一个宿主可以直接访问的 IP 地址。Linux 没有对应物，所以 `lima: shared`、`lima: host` 和 `lima: bridged` 这三种网络此前只能在 macOS 上用。

v2.3 引入了 `lima-privileged-net`——一个面向 Linux 宿主的小型特权 helper，它负责：

- 为每个网络创建 Linux bridge 并分配网关地址，
- 运行 `dnsmasq` 提供 DHCP 和 DNS，并为 `shared` 模式添加 NAT 与转发规则，
- 为每个实例创建一个 tap 设备，把它交给调用者用户，并挂到 bridge 上，
- 在最后一个实例离开时把网络删掉，并且只操作遵循 Lima 命名规则的接口。

下图对比了这次改动前后 Linux 宿主上的网络可达性差异：

{{< figure src="/images/posts/cncf/1653-lima-v2-3-native-on-windows-vmnet-on-linux-and-menu-tui/02-linux-net.svg"
    caption="改动前三种受管网络只在 macOS 上可用，Linux 客户机没有宿主可达的地址；改动后 lima-privileged-net 建立 bridge、tap 并用 dnsmasq 提供 DHCP/DNS，客户机直接拿到真实 IP。" >}}

### Linux 上的一次性设置：`sudoers` 文件

创建 bridge 和 tap 设备需要 root，所以在第一次启动之前有两步：

1. 以 root 安装 Lima，并安装 `dnsmasq`。对于不是 root 所有的 helper，`limactl sudoers` 会拒绝生成规则。
2. 生成并安装规则：

```
limactl sudoers >etc_sudoers.d_lima
less etc_sudoers.d_lima
sudo install -o root -m 0440 etc_sudoers.d_lima /etc/sudoers.d/lima
rm etc_sudoers.d_lima
```

然后在受管网络上启动一个实例：

```
limactl start --network=lima:shared --vm-type=qemu
```

细节见 [Linux 网络文档](https://lima-vm.io/docs/config/network/managed/linux/)。

## macOS 宿主：给虚拟机一块真磁盘

从 v2.3 起，Lima 可以把一个块设备（U 盘或外置 SSD）挂到 VZ 客户机上，而不用绕道文件共享。要让这个特性工作，需要 sudo 权限来配置。

### macOS 上的一次性设置：`sudoers` 文件

打开宿主磁盘需要 root，所以在第一次带 `--block-device` 启动之前有两步：

1. helper 以及它上面每一级目录都必须归 root 所有。典型的 Homebrew 安装目录是用户可写的，所以把 macOS 发布包解压到 `/opt/lima`，直接运行 `/opt/lima/bin/limactl`：

```
sudo install -d -o root -g wheel -m 0755 /opt/lima
sudo tar --no-same-owner -xzf lima-VERSION-Darwin-ARCH.tar.gz -C /opt/lima
```

2. 用你的普通用户身份生成规则、审阅它、然后安装：

```
limactl sudoers --block-device=/dev/disk4 >etc_sudoers.d_lima
less etc_sudoers.d_lima
visudo -cf etc_sudoers.d_lima
sudo install -o root -g wheel -m 0444 etc_sudoers.d_lima /etc/sudoers.d/lima
rm etc_sudoers.d_lima
```

这条规则只允许你的用户在那一块设备上运行 helper。重新生成文件时，要把所有想保留的授权都写进去，因为安装新文件会替换掉旧文件。

做完这些之后，就只剩一个参数：

```
limactl start --vm-type=vz --block-device=/dev/disk4 template:default
```

在客户机内部，每个设备会以 `/dev/disk/by-id/virtio-<name>` 的形式出现（例如 `virtio-disk4`）。之后你可以随意分区、格式化、挂载。`--block-device` 可以重复传入，挂多块设备。

💡 *如果没有多余的盘，也可以用内存盘测试：* `hdiutil attach -nomount ram://65536`

⚠️ *macOS 会自动挂载外置磁盘。请先卸载它（例如* `diskutil unmountDisk /dev/disk4` *，不要 eject），否则虚拟机会以* `resource busy` *启动失败。*

### 安全是设计前提

把一块磁盘裸交给虚拟机是很有威力的能力，因此它必须安全。这个特性的早期实现在收到一份安全报告后被回滚了。v2.3 中的版本围绕几条原则重新设计：

- Lima 本体永不以 root 身份打开磁盘。做这件事的是一个专门的特权 helper，`lima-privileged-block-device`。除非 helper 及其上面每一级目录都归 root 所有且普通用户不可写，否则 Lima 拒绝使用它。
- 访问权限**按设备**授予，通过 `limactl sudoers --block-device=/dev/diskN` 生成 `sudoers` 文件。helper 只接受真实的 macOS 磁盘设备节点，而且只接受该文件中列出的那些。你审阅文件、用 `visudo -cf` 校验，然后自己安装。启动虚拟机永远不会静默地授予 root 权限。
- 共享同一 `LIMA_HOME` 的实例会**锁定**整块磁盘，包括它的 raw 别名、block 别名和各个分区。这防止两台虚拟机同时写同一块盘。

⚠️ 永远不要授权访问你的启动盘或系统盘。永远不要同时在宿主和客户机（或两台客户机）上挂载同一个文件系统。

完整设置指南见[磁盘文档](https://lima-vm.io/docs/config/disk/#attach-host-block-devices)。

### 更多 macOS 相关

- 设置 `osOpts.Darwin.suppressFirstLoginSetup: true`，Lima 会预先配置 macOS 客户机，跳过首次登录的设置界面。这对无头或自动化虚拟机很有用。
- `audio.microphone: true` 让 VZ 客户机在扬声器之外再获得一个采集设备。它是 opt-in 的，所以只有你启用时 macOS 才会申请麦克风权限。
- `nestedVirtualization` 现在可以在 aarch64 上配合 HVF 加速器工作（需要 QEMU 11.1 及以上、macOS 15 及以上）。
- `limactl snapshot` 现在可以在实例停止状态下配合 krunkit 驱动工作。

## `limactl menu`：虚拟机的 TUI（实验性）

如果你更喜欢方向键而不是敲命令，v2.3 加了 `limactl menu`——一个用来管理 Lima 实例的交互式终端 UI。

```
limactl menu
```

它会列出你的实例，状态用颜色区分（运行中的排在最前），并显示每个实例的 VM 类型、架构、CPU 和内存。选中某个实例后可以：

- 打开 **shell**，
- **启动**、**停止**或**重启**，
- 查看 **info** 或 **port forwards**，
- **protect** 或 **unprotect**，
- **delete**。

破坏性操作会先要求确认。如果你还没有任何实例，菜单会提供创建入口。

## 更安全的 AI 沙箱

随着越来越多人用 Lima 跑 AI coding agent，v2.3 为这个场景加了几个小但有用的特性：

- 决定 agent 能看到什么。[`limactl shell --sync`](https://lima-vm.io/docs/examples/ai/) 会把你的项目复制进虚拟机，好让 agent 在上面工作，然后问你要不要把改动同步回来。在此之前，它会复制一切——包括 `.env` 这类密钥文件、`.git` 目录，以及 `node_modules` 这种体量很大的目录。新的 `--sync-exclude` 参数（可重复，使用 rsync 的 `--exclude` 模式）把这些留在宿主上：

```
limactl shell --sync . --sync-exclude .git --sync-exclude node_modules default
```

如果你想把这个清单跟着项目走，可以在同步的目录里放一个 `.limasyncignore` 文件，每行一个模式。

- 默认情况下，客户机可以经由 `host.lima.internal` 访问宿主上监听 `127.0.0.1` 的服务。用新的 `networkOpts.hostLoopback: false`（仅 VZ），这些连接会被立即拒绝。这意味着你 Mac 上的本地数据库或 dev server，不会被虚拟机里的任何东西碰到。细节见[网络文档](https://lima-vm.io/docs/config/network/user/)。
- Lima 的 [MCP 工具](https://lima-vm.io/docs/config/ai/outside/)现在包含 `replace`。Agent 可以对客户机内的文件做定点修改，而不用重发整个文件，这既省 token，也降低了误改的风险。

> 💡 **译注**：为什么这里要把 `hostLoopback` 关掉？Lima 给客户机一个 `host.lima.internal` 别名指向宿主回环，本意是方便（客户机里的服务能连你 Mac 上的本地数据库）。但对 AI agent 沙箱来说这条默认通路是反的：agent 可能执行生成出来的任意代码，而宿主 `127.0.0.1` 上通常挂着开发用的数据库、admin 面板、未加认证的内部服务。关掉之后，沙箱的逃逸面从「整台 Mac」收缩到「虚拟机自身」——这和后面 vmnet 系列改动的动机其实是一样的。

完整变更列表见 [v2.3 milestone](https://github.com/lima-vm/lima/milestone/74?closed=1)。

## 谢谢你，Mie！

Mie Tokunaga（[@mie313](https://github.com/mie313)）**顺利完成**了与 Lima 合作的 [LFX Mentorship 2026 Term 2](https://mentorship.lfx.linuxfoundation.org/) 项目。在这个学期里，她把 Windows 客户机带进了 v2.2；在 v2.3 中，她又为这些客户机加上了 `provision` 支持、Windows 宿主上的 `PATH` 自动设置，以及 HCS 驱动。整个项目期间她的工作都非常出色，和她合作很愉快。谢谢你，Mie，恭喜！🎉

## 在 KubeCon + CloudNativeCon North America 2026 见

来犹他州盐湖城跟我们打个招呼吧！

[**会议演讲：Lima as the Universal AI Sandbox**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?id=1289645)

- 讲者：[Akihiro Suda](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/?speaker=Akihiro+Suda)（NTT）
- 时间：2026 年 11 月 10 日，星期二 | 16:40 – 17:10
- 地点：Salt Palace | Level 2 | 250 D-F

[**Project Pavilion Kiosk：**](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/features-add-ons/project-engagement/#project-pavilion-kiosk-directory)

- 时间：2026 年 11 月 12 日，星期四 | 10:15 AM – 11:55 AM
- 地点：P9A

另见：

- 「[Lima v2.2：Windows 客户机与 TPM 2.0 模拟](https://www.cncf.io/blog/2026/07/28/lima-v2-2-windows-guests-and-tpm-2-0-emulation/)」
- 「[Lima v2.1：macOS 客户机与增强的 AI agent 安全性](https://www.cncf.io/blog/2026/03/25/lima-v2-1-macos-guests-and-enhanced-ai-agent-safety/)」
- 「[Lima v2.0：面向安全 AI 工作流的新特性](https://www.cncf.io/blog/2025/12/11/lima-v2-0-new-features-for-secure-ai-workflows/)」

---

## 总结

- **Windows 上的补位**：`hcs` 驱动让 Lima 直接复用 WSL2 底下的 Host Compute System，一次性去掉 QEMU 和 Unix 工具链两个安装门槛；代价是只能 `plain` 模式、同时一个实例、DNS 得显式指定。
- **Linux 上的补位**：`lima-privileged-net` 用 bridge + tap + `dnsmasq` 把 macOS 的「真实 IP」体验搬过来，`shared`／`host`／`bridged` 三种网络第一次在 Linux 可用，代价是一次性的 `sudoers` 配置。
- **磁盘直通的安全模型值得单独读**：Lima 本体不碰 root 权限，特权操作拆到 helper，权限按单个设备授予并需人工 `visudo -cf` 校验，同 `LIMA_HOME` 的实例互斥锁盘。功能与权限边界是分开设计的。
- **AI agent 场景的默认值在往紧里调**：`--sync-exclude` 防密钥外泄，`hostLoopback: false` 切断到宿主回环的通路，MCP 的 `replace` 用定点修改替代整文件重发。
- **踩坑提醒**：`hcs` 还是实验性（对应 issue 5661/5662/5663 都还开着）；macOS 直通磁盘前必须先 `unmountDisk`，别 eject；Linux 上 Lima 必须以 root 安装，否则 `limactl sudoers` 拒绝生成规则。
