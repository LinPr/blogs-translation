# Lima v2.2：Windows 客户机与 TPM 2.0 模拟

> 原文标题：Lima v2.2: Windows guests and TPM 2.0 emulation
> 原文链接：https://www.cncf.io/blog/2026/07/28/lima-v2-2-windows-guests-and-tpm-2-0-emulation/
> 发布日期：2026-07-28
> 原文作者：Ansuman Sahoo（Lima 项目维护者）

---

## 核心要点

- Lima v2.2 加入实验性 Windows 客户机支持（Windows Server 2025 与 Windows 11），`limactl` 一套工作流现在可启动 Linux、macOS、FreeBSD 与 Windows 虚拟机。
- 同时引入实验性的 TPM 2.0 模拟：通过 `swtpm` 在每个实例旁拉起一个软件 TPM 进程，经 Unix domain socket 与 QEMU 通信，这是 Windows 11 能启动的前提。
- Windows 安装靠生成的 `autounattend.xml` 应答文件驱动，配合 virtio-win 驱动 ISO，首次登录时由 PowerShell 脚本生成随机密码、安装 OpenSSH Server、放行 22 端口并注入公钥。
- 当前限制明确：只支持 QEMU 驱动，Windows 模板必须设 `plain: true`，因此挂载、端口转发等依赖 Linux guest agent 的便利能力全部不可用。
- 该能力来自 LFX Mentorship 2026 Term 2，mentee 为 Mie Tokunaga；早期 `swtpm` 集成的概念验证来自 Arnav Sharma（PR #5079）。
- 下一步方向：virtio-fs 或 SMB 文件共享、Windows 侧 guest agent、ARM64 与多语言镜像，以及原生的 Host Compute System（HCS）后端。

## 导读

Lima 从「在笔记本上跑容器」起步，一路走到能启动 macOS、FreeBSD，现在又加上 Windows——它正在变成一个与客户机操作系统无关的本地虚拟机启动器。v2.2 的两项核心变更互相咬合：Windows 11 强制要求 TPM 2.0，所以要先有 `swtpm` 模拟才有可能谈 Windows 客户机。本文讲清 Windows 客户机在底层是怎么被「无人值守」装起来的、TPM 模拟在 QEMU 驱动下怎么落地，以及现阶段哪些能力还缺席。如果你的团队正用 Lima 做 AI 沙箱或多系统本地验证，这篇能帮你判断 Windows 部分是否已经可用。

---

继 [v2.1](https://www.cncf.io/blog/2026/03/25/lima-v2-1-macos-guests-and-enhanced-ai-agent-safety/) 支持 macOS 与 FreeBSD 客户机之后，Lima v2.2 迈出下一个大步：**支持 Windows 客户机**。从这一版起，同一套 `limactl` 工作流可以启动 Linux、macOS、FreeBSD 和 Windows 虚拟机。Lima v2.2 还引入了**模拟 TPM（Trusted Platform Module）2.0**，这是现代客户机操作系统与磁盘加密工作流的基础构件。

## Lima 是什么？

[Lima](https://lima-vm.io/)（Linux Machines）是一个用来启动本地虚拟机的命令行工具。它最初专注于在笔记本上运行容器、向 Mac 用户推广 containerd，2022 年 9 月以 Sandbox 项目加入 CNCF，2025 年 10 月晋升为 Incubating。今天，Lima 支持大量非容器负载、非 macOS 主机、非 Linux 客户机，以及可靠的 AI 沙箱。

如果你用 Homebrew，可以通过下面的命令安装 Lima：

```
brew install lima
```

其他安装方式见 <https://lima-vm.io/docs/installation/>。

## v2.2 的更新

### Windows 客户机（实验性）

Lima v2.2 引入对 **Windows Server 2025** 和 **Windows 11** 客户机的实验性支持。v2.1 已经加上 macOS 与 FreeBSD，Windows 是让 Lima 成为「与操作系统无关的虚拟机启动器」的自然下一步。

创建并启动一台 Windows Server 2025 客户机：

```
limactl start template:windows-2025
```

虚拟机起来之后：

```
limactl shell windows-2025
```

在底层，Lima 现在知道如何做这些事：

- 依据生成的 `autounattend.xml` 应答文件驱动一次无人值守的 Windows 安装。该文件被打包成 ISO，由 QEMU 与安装介质一并挂载，从而自动完成磁盘分区、驱动加载和用户创建，全程无需手动点击。
- 下载并挂载 [virtio-win](https://github.com/virtio-win/virtio-win-pkg-scripts) 驱动 ISO，让 Windows 能用上 virtio 块设备、网络等半虚拟化设备，以获得良好性能。
- 首次登录时由 PowerShell 脚本生成随机密码（替换 `autounattend.xml` 里的初始密码），安装 OpenSSH Server，在 Windows 防火墙放行 22 端口，并把 SSH 公钥注入 `C:\ProgramData\ssh\administrators_authorized_keys`，从而让 `limactl shell` 开箱可用。

#### 当前限制

- 仅支持 **QEMU** 驱动。
- Windows 模板需要 `plain: true`。文件挂载、经 guest agent 的端口转发，以及其他依赖 Linux guest agent 的 Lima 便利能力暂不可用。

#### Windows 客户机的下一步

- 向客户机内做文件共享（很可能走 **virtio-fs**，或者 [**SMB（Server Message Block）**](https://learn.microsoft.com/en-us/windows/win32/fileio/microsoft-smb-protocol-and-cifs-protocol-overview)）。
- Windows 侧的 **guest agent**，使端口转发、环境变量传递与 provisioning 脚本的行为与 Linux 客户机一致。
- 更广的架构与镜像覆盖（Windows 11 ARM64、`en-us` 之外更多语言等）。
- 最终为在 Windows 上运行 Lima 的用户提供原生 **Windows Host Compute System（HCS）** 后端驱动，那将带来一等公民的 vTPM。

### TPM 2.0 模拟（实验性）

[**TPM（Trusted Platform Module）2.0**](https://www.intel.com/content/www/us/en/learn/what-is-a-trusted-platform-module.html) 是焊接在主板上的专用微芯片，用密码学密钥来保护硬件。为了让 Windows 11 客户机成为可能，Lima v2.2 在 QEMU 驱动上通过 [`swtpm`](https://github.com/stefanberger/swtpm)（一个行为等同物理 TPM 的软件模拟器）加入了**模拟 TPM**。

当 `tpm: true` 时，Lima 会：

- 为每个实例拉起一个 `swtpm` 进程，并在实例目录下给该进程独立的 state 目录。
- 通过 Unix domain socket 与 `swtpm` 通信。
- 按架构选择正确的 QEMU TPM 设备，并在实例停止时清理 `swtpm` 进程。

下图是 Windows 客户机首次启动时各部分的协作关系：

{{< figure src="/images/posts/cncf/1557-lima-v2-2-windows-guests-and-tpm-2-0-emulation/01-windows-boot.svg"
    caption="limactl 生成 autounattend.xml 与驱动 ISO 交给 QEMU；QEMU 通过 Unix socket 连接 swtpm 提供 vTPM，Windows 装完后靠首次登录脚本打通 SSH。" >}}

> 💡 **译注**：为什么 Windows 11 非要有 TPM？因为 BitLocker、Secure Boot 的度量链以及 Windows Hello 的凭据保护，都依赖 TPM 里那对不可导出的密钥（EK/SRK）。虚拟机没有物理芯片，就必须由 `swtpm` 在用户态实现同一套 TPM 2.0 命令集，QEMU 再把它以 virtio 或 ISA 设备的形式暴露给客户机——所以「TPM 模拟」不是可选增强，而是 Windows 11 客户机能否通过安装程序硬件检查的硬门槛。这也解释了为什么 Lima 把 TPM 与 Windows 客户机放在同一个版本里发布。

## LFX Mentorship 2026

今年 Lima 参与了 [LFX Mentorship 2026 Term 2](https://mentorship.lfx.linuxfoundation.org/) 计划（2026 年 6 月至 8 月），本期目前仍在进行中。相关工作在总括 issue [#4907](https://github.com/lima-vm/lima/issues/4907) 下跟踪。我们非常高兴地宣布，Mie Tokunaga（GitHub 上的 [@mie313](https://github.com/mie313)）当选为本期 mentee。非常感谢她推动 Windows 客户机的开发。同时也感谢 Arnav Sharma（GitHub 上的 [@Shardz4](https://github.com/Shardz4)），他早期关于 `swtpm` 集成的概念验证 [#5079](https://github.com/lima-vm/lima/pull/5079) 为 TPM 特性打下了基础。

该导师计划的主要目标是加入 Windows 客户机支持。既然 mentee 已成功实现，她的重心转向确保 Lima 在 Windows 主机上的体验顺畅，包括自动化 Windows 主机配置、消除依赖，让 Lima 开箱即用。一项关键交付物是彻底移除对 `cygpath.exe` 的依赖，使 Windows 上的 Lima 不再需要安装 Cygwin、MSYS2 或 Git for Windows。第二阶段则要探索并评估 Windows 主机上的原生虚拟化支持，包括研究 Hyper-V 与 Host Compute System（HCS，WSL2 所用）之间的取舍。

## 在 KubeCon + CloudNativeCon Japan 2026 与我们见面

来横滨跟我们打个招呼！

**会议演讲：**[*Project Lightning Talk：Lima in 5 Minutes: From Containers to AI Sandboxing*](https://kubecon-cloudnativecon-japan-2026.sessionize.com/session/1228175)
– 讲者：[Ansuman Sahoo](https://kubecon-cloudnativecon-japan-2026.sessionize.com/speaker/d6b2897f-5d4b-4f06-9d71-eb753cb934d7)（BITS Pilani）
– 时间：2026 年 7 月 29 日（周三）| 12:33 PM JST
– 地点：3F | 313+314

**Project Pavilion Kiosk：**

– 时间：2026 年 7 月 30 日（周四）| 10:45 – 13:00 JST
– 地点：Level 3 | 301-304 + Foyer | T-3

另见：

- [《Lima v2.1：macOS 客户机与增强的 AI agent 安全性》](https://www.cncf.io/blog/2026/03/25/lima-v2-1-macos-guests-and-enhanced-ai-agent-safety/)
- [《Lima v2.0：面向安全 AI 工作流的新特性》](https://www.cncf.io/blog/2025/12/11/lima-v2-0-new-features-for-secure-ai-workflows/)

---

## 总结

- **版本主线是「客户机操作系统维度」的扩张**：v2.0 做安全 AI 工作流，v2.1 加 macOS/FreeBSD，v2.2 加 Windows，Lima 的边界从「跑容器的 Linux 虚拟机」扩展成通用本地虚拟机启动器。
- **Windows 支持依赖两件配套工程**：无人值守安装（`autounattend.xml` + virtio-win ISO）与首次登录脚本，两者共同替代了 Linux 上 cloud-init 的角色。
- **TPM 2.0 是硬前提而非锦上添花**：`swtpm` 每实例一进程、独立 state 目录、Unix socket 通信、停止时清理，这套生命周期管理与真实 TPM 的语义要对齐，才能支撑后续的磁盘加密工作流。
- **现阶段按「实验性」对待**：QEMU 独占、强制 `plain: true`、无文件挂载与端口转发，意味着 Windows 客户机还只能做基础验证，不适合当日常开发环境。
- **Windows 主机侧才是下一步的大工程**：去掉 `cygpath.exe` 依赖意味着摆脱 Cygwin/MSYS2/Git for Windows，而 Hyper-V 与 HCS 的取舍将决定 Windows 上 Lima 能否拿到原生 vTPM。
