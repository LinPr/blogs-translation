# Lima 晋升为 CNCF 孵化项目

> 原文标题：Lima becomes a CNCF incubating project
> 原文链接：https://www.cncf.io/blog/2025/11/11/lima-becomes-a-cncf-incubating-project/
> 发布日期：2025-11-11

---

## 核心要点

- CNCF 技术监督委员会（TOC）投票通过，Lima 从 Sandbox 升为**孵化（Incubating）**项目，投票公告日期为 2025-11-11；Lima 于 2022 年 9 月以 Sandbox 身份加入 CNCF。
- Lima 的定位是「**Linux Machines**」——在本地跑一台为容器优化的 Linux 虚拟机，默认容器引擎为 containerd，默认 guest OS 为 Ubuntu。
- 同期发布的 **v2.0** 带来三件事：VM 驱动插件子系统（第三方可不改上游就挂驱动）、基于 krunkit 的 GPU 加速、以及用于约束 VM 外部 AI coding agent 的 MCP server。
- 最受关注的新场景是**沙箱化 AI 编码代理**：把 Aider、Claude Code、Codex、Gemini、GitHub Copilot CLI 关进 VM，恶意指令造成的破坏被限制在 VM 内或指定的挂载目录里。
- 项目现有 18,200+ GitHub Stars、2,600+ PR、160 位贡献者、8 位维护者；下游采用者包括 Colima、Rancher Desktop、AWS Finch、Podman Desktop。

## 导读

容器时代的本地开发一直有个隐形前提：你得先有一台 Linux。macOS 和 Windows 上没有它，于是「在本地跑一台 Linux 虚拟机」这件本来很重的事，被 Lima 做成了一条 `limactl start` 命令。这次从 Sandbox 升入孵化，某种程度上是 CNCF 对「本地开发基础设施」这一类项目的正式承认。更有意思的是它这次的叙事重心已经不只是容器——文章把大量篇幅给了 AI 编码代理的隔离，因为一个能执行任意命令的 agent 需要的正是一台可丢弃、可限额、可切断主机访问的机器。读完之后你会清楚 Lima 在哪一层、由哪些部件拼成，以及为什么它突然和 AI 安全扯上了关系。

---

CNCF [技术监督委员会](https://www.cncf.io/people/technical-oversight-committee/)（TOC）已投票通过，接受 [Lima](https://lima-vm.io) 成为 CNCF 孵化项目。Lima 为运行云原生与 AI 工作负载提供安全、隔离的环境。

## Lima 是什么？它在云原生版图中处于什么位置？

Lima 是 *"Linux Machines"* 的缩写，它提供针对本地开发环境优化的 Linux 虚拟机，专门为跑容器而设计。Lima 内置了以下[容器引擎](https://lima-vm.io/docs/examples/containers/)的集成：

- containerd **[CNCF Graduated]**（默认）
- Docker
- Podman **[CNCF Sandbox]**
- Kubernetes **[CNCF Graduated]**
  - k3s **[CNCF Sandbox]**
  - k0s **[CNCF Sandbox]**
  - Usernetes
  - RKE2
- Apptainer

下图是该项目的运行栈：命令行的 `limactl` 与模板站在最上层，往下逐层落到 VM 驱动，最后进入 guest Linux 系统：

{{< figure src="/images/posts/cncf/1352-lima-becomes-a-cncf-incubating-project/01-stack.svg"
    caption="Lima 的四层结构：limactl 读模板并启动 VM，VM 驱动负责把虚拟机真正跑起来，guest 里才谈得上容器引擎；文件系统、网络、端口转发这组横切能力则贯穿每一层。" >}}

## 适用场景

除容器化之外，Lima 还被证明适用于多种其他场景。其中最"前沿"的一种，是把 AI 编码代理放进 VM 里运行，从而把它与主机上的文件和命令隔离开。这种布置确保即使 AI 代理被从互联网上搜到的恶意指令欺骗（例如伪装成正常的软件包安装），潜在损害也被限制在 VM 内部，或仅限于明确指定从主机挂载进来的文件。Lima 官网列有[多个加固 AI 代理的示例](https://lima-vm.io/docs/examples/ai/)：

- Aider
- Claude Code
- Codex
- Gemini
- GitHub Copilot CLI
- [Visual Studio Code 中的 GitHub Copilot](https://lima-vm.io/docs/examples/vscode/)

> 💡 **译注**：这里的「隔离」是**粗粒度、机器级**的，而不是进程级沙箱。差别在于：进程沙箱（seccomp、gVisor 之类）挡的是系统调用，一旦逃逸就回到主机；Lima 挡的是「这台机器上根本没有你的文件」。代价是你要多管一台 VM 的生命周期，好处是即使 agent 开始执行任意命令，它能碰到的也只有 VM 磁盘和显式挂载的那几个目录——这类「宁可少给权限」的取舍，在 agent 会自己写代码、自己装依赖的今天，性价比明显高于细粒度沙箱。

## Lima 的起点与成长

Lima 项目由 Akihiro Suda 于 2021 年 5 月发起，他是 [containerd](https://github.com/containerd) 以及容器生态中众多其他项目的维护者。项目最初被设计为一台 *"containerd machine"*，目标是在 Mac 用户中演示并推广 containerd，包括 [nerdctl](https://github.com/containerd/nerdctl)（contaiNERD CTL）。此后项目范围扩展，也开始支持其他容器引擎和非容器类应用。Lima 支持非 macOS 主机，例如 Linux、NetBSD 和 Windows。

Lima 于 [2022 年 9 月](https://medium.com/nttlabs/lima-is-now-a-cncf-project-a7affde4f03c)作为 Sandbox 项目加入云原生计算基金会。自那以后，项目在贡献与采用上持续增长，GitHub Stars 数量翻了一倍。

值得注意的采用者包括：

- [Colima](https://github.com/abiosoft/colima)
- [Rancher Desktop](https://rancherdesktop.io/)
- [AWS Finch](https://runfinch.com)
- [Podman Desktop](https://podman-desktop.io) **[CNCF Sandbox]**（作为扩展）

另见 [GitHub Discussions 中的其他用户故事](https://github.com/lima-vm/lima/discussions/2390)。

## 维护者视角

"我很高兴 Lima 在 CNCF 的指导下，从一个简单的演示工具成长为现代容器生态的基础设施。我希望 Lima 能被更多人采用，尤其是在为 AI 编码代理提供沙箱这一方向上。"

—— **Akihiro Suda**，Lima 创始维护者，NTT

"我很兴奋地看到开发者已经在尝试 Lima 2.0 的外部驱动 API，试用 Apple Containers、libkrun 和 Proxmox。能在不触碰核心代码的前提下扩展 Lima，让我很期待社区会如何探索并拓展本地虚拟化。"

—— **Jan Dubois**，Lima 维护者，SUSE

## TOC 的声音

"随着 AI 与云原生的融合，Lima 在为测试和开发提供安全、隔离的环境方面扮演着重要角色。它轻量的 VM 方案支撑了那些需要额外保护或可重现性、又不愿牺牲速度与易用性的工作负载。该项目进入 CNCF 孵化，既反映了它的技术成熟度，也反映了它在开发者社区和 AI 社区中不断扩大的影响力。"

—— **Ricardo Rocha**，CNCF TOC Sponsor

"Lima 体现了云原生那种务实、由社区驱动的创新。它让「以容器的使用方式跑 Linux VM」变得简单，从而在安全性和一致性上把本地开发与生产环境连接起来。我很期待 Lima 继续演进、继续扩大影响。"

—— **Chad Beaudin**，CNCF TOC Sponsor

## 主要组件

- [**limactl CLI**](https://lima-vm.io/docs/usage/)
- **containerd**，作为默认容器引擎，并提供可选的功能增强器：
  - [gomodjail](https://lima-vm.io/docs/examples/containers/containerd/advanced/gomodjail/)，用于增强供应链安全
  - [bypass4netns](https://lima-vm.io/docs/examples/containers/containerd/advanced/bypass4netns/)，用于加速 rootless 网络
  - [eStargz](https://lima-vm.io/docs/examples/containers/containerd/advanced/stargz/)，用于加速容器启动
- **Ubuntu**，作为默认 guest OS
- [**模板（Templates）**](https://lima-vm.io/docs/templates/)
  - 其他容器引擎（Docker、Podman 等）
  - 其他 guest OS（AlmaLinux、Debian、Fedora、openSUSE 等）
- [**VM 驱动**](https://lima-vm.io/docs/config/vmtype/)
  - Virtualization.framework（macOS 的系统组件）
  - QEMU
  - WSL2
- [**文件系统驱动**](https://lima-vm.io/docs/config/mount/)
  - virtiofs（由 Virtualization.framework 提供）
  - 9p（由 QEMU 提供）
  - reverse-sshfs
- [**网络驱动**](https://lima-vm.io/docs/config/network/)
  - 基于 gVisor 的用户态网络
  - vzNAT（由 Virtualization.framework 提供），用于直接 IP 访问与更高吞吐
  - socket\_vmnet，用于高级网络模式
- [**端口转发器**](https://lima-vm.io/docs/config/port/)
  - eBPF 端口扫描器
  - Kubernetes 端口扫描器
  - SSH 传输
  - gRPC 传输

## 重要里程碑

- 18,200+ GitHub Stars
- 2,600+ Pull Requests
- 1,200+ Issues
- 78 个 Release
- 160 位贡献者
- 8 位来自不同组织与独立个人的维护者

## 最新版本

项目还一同迎来了 [v2.0 发布](https://github.com/lima-vm/lima/releases)，其特性包括：

- [VM 驱动的插件子系统](https://lima-vm.io/docs/dev/drivers/)，允许在不修改上游的前提下实现第三方 VM 驱动
- [GPU 加速支持](https://lima-vm.io/docs/config/vmtype/krunkit/)，通过 krunkit VM 驱动实现
- [Model Context Protocol（MCP）server](https://lima-vm.io/docs/config/ai/outside/)，用于保护运行在 VM 之外的 AI 编码代理
- 大量 CLI 改进

在 GitHub 上阅读更多[项目里程碑](https://github.com/lima-vm/lima/milestones)信息。

作为 CNCF 托管的项目，Lima 归属于一个与自身技术利益一致的中立基金会，同时也属于更大的 Linux Foundation，后者提供治理、市场支持与社区外联。Lima 加入了这些孵化阶段的技术项目：Backstage、Buildpacks、cert-manager、Chaos Mesh、CloudEvents、Container Network Interface（CNI）、Contour、Cortex、CubeFS、Dapr、Dragonfly、Emissary-Ingress、Falco、gRPC、in-toto、Keptn、Keycloak、Knative、KubeEdge、Kubeflow、KubeVela、KubeVirt、Kyverno、Litmus、Longhorn、NATS、Notary、OpenFeature、OpenKruise、OpenMetrics、OpenTelemetry、Operator Framework、Thanos 和 Volcano。关于每个成熟度级别的要求，请访问 [CNCF 毕业标准](https://github.com/cncf/toc/blob/main/process/graduation_criteria.md)。

---

## 总结

- **定位清晰**：Lima 不是容器运行时，也不是 Kubernetes 发行版，它是「本地 Linux VM 的编排器」；containerd、k3s、Podman 这些才是跑在它里面的东西。
- **升级动因指向 AI**：从 Sandbox 到 Incubating，官方叙述的重心已经从「给 Mac 用户演示 containerd」转向「给 AI 编码代理提供隔离边界」，v2.0 的 MCP server 和 GPU 支持都在为这个方向铺路。
- **可扩展性是被重点验证过的**：VM 驱动插件子系统让第三方（Apple Containers、libkrun、Proxmox）不改上游就能接入，这是从「一个工具」走向「一层基础设施」的标志。
- **采用方式是「被嵌进去」**：Colima、Rancher Desktop、AWS Finch、Podman Desktop 都把它当作本地 VM 底层，普通用户往往在用 Lima 却不知道它的名字。
- 需要注意：孵化意味着项目治理、贡献者多样性与长期可持续性通过了 TOC 的尽调，但**不代表 API 已冻结**——v2.0 的驱动插件接口仍在演进，锁定版本前先看 release notes 比看这篇公告更有用。
