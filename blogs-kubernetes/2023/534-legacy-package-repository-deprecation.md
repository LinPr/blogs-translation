# Kubernetes 旧版软件包仓库将于 2023 年 9 月 13 日冻结

> 原文标题：Kubernetes Legacy Package Repositories Will Be Frozen On September 13, 2023
> 原文链接：https://kubernetes.io/blog/2023/08/31/legacy-package-repository-deprecation/
> 发布日期：2023-08-31
> 原文作者：Bob Killen (Google), Chris Short (AWS), Jeremy Rickard (Microsoft), Marko Mudrinić (Kubermatic), Tim Bannister (The Scale Factory)

---

## 核心要点

- 2023 年 8 月 15 日，社区自营的 `pkgs.k8s.io` 正式可用，取代 Google 托管的 `apt.kubernetes.io` 与 `yum.kubernetes.io`。
- 旧仓库于 2023 年 9 月 13 日冻结，此后不再发布任何新包；2024 年 3 月 4 日旧仓库彻底下线，已无法从中安装。
- 2023 年 9 月的补丁版本（v1.28.2、v1.27.6、v1.26.9、v1.25.14）是最后一批**同时**发布到新旧两处仓库的版本。
- `pkgs.k8s.io` 只提供 v1.24.0 及之后的 Linux 包；更早版本官方从未提供，Kubernetes 1.29 及以后只发布到新仓库。
- 受影响的不只是集群节点：在个人 Linux 机器上用旧仓库装过 `kubectl` 的人同样要迁移。
- 官方不提供迁移工具，必须手工改 sources/repo 配置，理由是自动迁移技术上有风险。

## 导读

这是一次「供给链收尾」的公告，而不是功能发布。Kubernetes 从 v1.5 起就把 Linux 软件包托管在 Google 的基础设施上，七年之后项目把它迁到了社区自营的 `pkgs.k8s.io`，由 SUSE 的 OpenBuildService 支撑。这篇文章讲清了三件事：谁会受影响（自建集群、用上游安装器的发行版、以及在自己电脑上装过 `kubectl` 的人）、冻结与下线的确切时间点、以及如何判断自己是否还在用旧仓库。文中给出的检查方法很具体——去 `/etc/apt/sources.list.d/` 或 `/etc/yum.repos.d/` 里找有没有指向 `apt.kubernetes.io`、`packages.cloud.google.com` 的定义。

---

2023 年 8 月 15 日，Kubernetes 项目宣布面向 Debian 与 RPM 软件包的社区自营软件包仓库（位于 `pkgs.k8s.io`）正式可用。新仓库是 Google 托管的旧版软件包仓库 `apt.kubernetes.io` 和 `yum.kubernetes.io` 的替代品。[`pkgs.k8s.io` 的公告博客](https://kubernetes.io/blog/2023/08/15/pkgs-k8s-io-introduction/)曾指出，未来我们将停止向旧版仓库发布软件包。

今天，我们正式弃用旧版软件包仓库（`apt.kubernetes.io` 和 `yum.kubernetes.io`），并宣布计划自 **2023 年 9 月 13 日**起冻结仓库内容。

请继续阅读，以了解这对作为用户或发行版的你意味着什么，以及你可能需要采取哪些步骤。

**ℹ️ 更新（2024 年 3 月 26 日）：*Google 托管的旧版仓库已于 2024 年 3 月 4 日下线。已无法再从这些旧版仓库安装 Kubernetes 软件包。***

## 作为 Kubernetes 最终用户，这会如何影响我？

这项变更影响的是**直接安装 Kubernetes 上游版本**的用户：无论是按官方[安装](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/install-kubeadm/)与[升级](https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-upgrade/)说明手工安装，还是**使用基于 Kubernetes 项目所提供软件包的安装器**。

**如果你在自己的 PC 上运行 Linux，并用旧版软件包仓库安装过 `kubectl`，你同样会受此变更影响**。后文会说明如何[检查](#怎样检查我是否在用旧版仓库)自己是否受影响。

如果你使用的是**完全托管**的 Kubernetes（例如通过云厂商的服务），那么只有当你同时在自己的 Linux PC 上用旧版仓库安装过 `kubectl` 时才会受此影响。云厂商一般使用自己的 Kubernetes 发行版，因此不使用 Kubernetes 项目提供的软件包；更重要的是，既然有人替你管理 Kubernetes，通常也由他们负责这项检查。

如果你使用托管的[控制面](https://kubernetes.io/docs/concepts/architecture/#control-plane-components)，但**自己负责管理节点**，且这些节点中任何一台运行 Linux，你就应该[检查](#怎样检查我是否在用旧版仓库)自己是否受影响。

如果你按官方安装与升级说明自行管理集群，请按本文给出的指引迁移到（新的）社区自营软件包仓库。

如果你使用的 Kubernetes 安装器依赖 Kubernetes 项目提供的软件包，请查看该安装器工具的沟通渠道，了解你需要做哪些步骤；必要时向维护者反馈这一变更。

下图以可视化方式说明了谁会受此变更影响：

![受影响人群的判断路径：分叉点在「Kubernetes 的节点是否由你自行管理」以及「本机是否用旧仓库装过 kubectl」；两者皆否的人不需要任何操作。](/images/posts/kubernetes/534-legacy-package-repository-deprecation/01-who-affected.svg)

## 作为 Kubernetes 发行版提供方，这会如何影响我？

如果你的项目（例如某个 Kubernetes 安装器工具）把旧版仓库作为一部分使用，你应该尽快迁移到社区自营仓库，并告知你的用户这项变更及他们需要采取的步骤。

## 变更时间线

*（2024 年 3 月 26 日更新）*

- **2023 年 8 月 15 日**：Kubernetes 宣布为 Kubernetes 组件的 Linux 软件包提供新的、由社区管理的来源
- **2023 年 8 月 31 日**：*（即本公告）* Kubernetes 正式弃用旧版软件包仓库
- **2023 年 9 月 13 日**（约）：Kubernetes 将冻结旧版软件包仓库（`apt.kubernetes.io` 和 `yum.kubernetes.io`）。冻结将在 2023 年 9 月计划的补丁版本发布之后立即进行。
- **2024 年 1 月 12 日**：Kubernetes 宣布计划于 2024 年 1 月移除旧版软件包仓库
- **2024 年 3 月 4 日**：旧版软件包仓库已被移除。已无法再从旧版软件包仓库安装 Kubernetes 软件包

计划于 2023 年 9 月发布的 Kubernetes 补丁版本（v1.28.2、v1.27.6、v1.26.9、v1.25.14）的软件包将**同时**发布到社区自营仓库和旧版仓库。

我们会在切出 9 月补丁版本之后冻结旧版仓库，这意味着从那时起我们将完全停止向旧版仓库发布软件包。

对于 2023 年 10 月及以后的 v1.28、v1.27、v1.26 和 v1.25 补丁版本，我们只会把软件包发布到新仓库（`pkgs.k8s.io`）。

### 未来的次版本发布怎么办？

Kubernetes 1.29 及以后的软件包将**只**发布到社区自营仓库（`pkgs.k8s.io`）。

### 新的社区自营软件包仓库里有哪些发布版本？

Kubernetes v1.24.0 及之后版本的 Linux 软件包可以在 Kubernetes 软件包仓库（`pkgs.k8s.io`）中获取。Kubernetes 没有为更早版本提供官方 Linux 软件包；不过你的 Linux 发行版可能提供自己的软件包。

## 我可以继续使用旧版软件包仓库吗？

*（2024 年 3 月 26 日更新）*

**Google 托管的旧版仓库已于 2024 年 3 月 4 日下线。已无法再从 Google 托管的旧版软件包仓库安装 Kubernetes 软件包。**

~~旧版仓库中已有的软件包在可预见的未来仍然可用。但 Kubernetes 项目*无法*保证这段时间有多长。已弃用的旧版仓库及其内容可能在未来任何时候被移除，且不会再给出通知期。~~

~~Kubernetes 项目**强烈建议**尽快迁移到新的社区自营仓库。~~ 要使用官方 Kubernetes 软件包，迁移到新软件包仓库是必须的。

鉴于 **2023 年 9 月 13 日**之后不会再有新版本发布到旧版仓库，**你将无法升级到该日期之后的任何补丁版本或次版本。**

尽管项目尽一切努力发布安全的软件，但总有一天 Kubernetes 中可能出现高危漏洞，随之而来的就是一个重要的、必须升级的版本。我们现在给出的建议，能帮你为将来任何一次安全更新（无论轻微还是紧急）做好准备。

> 💡 **译注**：为什么官方不给迁移工具？看起来只是把 `sources.list` 里的一行 URL 换掉，但实际风险在于「半迁移」状态：旧仓库的 keyring 还在、新仓库的 `gpgkey` 尚未导入、`kubelet`/`kubeadm`/`kubectl` 三个包的版本被 `apt` 从不同仓库各取一部分，结果是一个版本对不上、连集群都起不来的节点。这类问题只在真机上才暴露，且往往发生在升级窗口里。所以官方宁可要求人工确认一遍，也不提供一个「看起来能用」的自动脚本。

## 怎样检查我是否在用旧版仓库？

检查步骤取决于集群使用的是 Debian 系发行版（Debian、Ubuntu 等）还是 RPM 系发行版（CentOS、RHEL、Rocky Linux 等）。

在集群中任意一个节点上执行这些步骤。

### Debian 系 Linux 发行版

在 Debian 系发行版上，仓库定义（sources）位于 `/etc/apt/sources.list` 和 `/etc/apt/sources.list.d/`。检查这两个位置，试着找出形如下的软件包仓库定义：

```
deb [signed-by=/etc/apt/keyrings/kubernetes-archive-keyring.gpg] https://apt.kubernetes.io/ kubernetes-xenial main
```

**如果你找到了形如这样的仓库定义，说明你在用旧版仓库，需要迁移。**

如果仓库定义中使用的是 `pkgs.k8s.io`，说明你已经在用社区托管的仓库，无需做任何操作。

在多数系统上，这个仓库定义应位于 `/etc/apt/sources.list.d/kubernetes.list`（这是 Kubernetes 文档推荐的位置），但在某些系统上它可能位于别处。

如果你找不到与 Kubernetes 相关的仓库定义，很可能你并不使用软件包管理器安装 Kubernetes，因此无需做任何操作。

### RPM 系 Linux 发行版

如果你使用 `yum` 包管理器，仓库定义位于 `/etc/yum.repos.d`；如果使用 `dnf` 包管理器，则位于 `/etc/dnf/dnf.conf` 和 `/etc/dnf/repos.d/`。检查这些位置，试着找出形如下的软件包仓库定义：

```
[kubernetes]
name=Kubernetes
baseurl=https://packages.cloud.google.com/yum/repos/kubernetes-el7-\$basearch
enabled=1
gpgcheck=1
gpgkey=https://packages.cloud.google.com/yum/doc/rpm-package-key.gpg
exclude=kubelet kubeadm kubectl
```

**如果你找到了形如这样的仓库定义，说明你在用旧版仓库，需要迁移。**

如果仓库定义中使用的是 `pkgs.k8s.io`，说明你已经在用社区托管的仓库，无需做任何操作。

在多数系统上，该仓库定义应位于 `/etc/yum.repos.d/kubernetes.repo`（这是 Kubernetes 文档推荐的位置），但在某些系统上它可能位于别处。

如果你找不到与 Kubernetes 相关的仓库定义，很可能你并不使用软件包管理器安装 Kubernetes，因此无需做任何操作。

## 如何迁移到新的社区运营仓库？

关于如何迁移到新的社区管理软件包，请参阅 [`pkgs.k8s.io` 公告博客](https://kubernetes.io/blog/2023/08/15/pkgs-k8s-io-introduction/)。

## Kubernetes 项目为什么要做这项变更？

自 Kubernetes v1.5 起，Kubernetes 就一直只向 Google 托管的仓库发布软件包，至今已**七**年！沿着迁移到社区管理的镜像仓库 `registry.k8s.io` 的足迹，我们现在正把 Kubernetes 软件包仓库迁移到我们自己的社区管理基础设施。我们感谢 Google 这些年持续的托管与支持，但这次迁移是项目朝着完全由社区拥有的基础设施迈进道路上的又一重要里程碑。

## 有帮我迁移的 Kubernetes 工具吗？

关于工具，我们没有任何消息要宣布。作为 Kubernetes 用户，你必须手动修改配置以使用新仓库。自动化从旧版仓库到社区自营仓库的迁移在技术上颇具挑战，我们希望避免与之相关的任何潜在风险。

## 致谢

首先，我们要感谢 Alphabet 的贡献。Google 的员工付出了时间；Google 作为企业既提供了提供软件包的基础设施，也提供了为这些软件包赋予可信数字签名的安全环境。这些对 Kubernetes 的采用与成长至关重要。

发布软件或许不够光鲜，但它很重要。Kubernetes 贡献者社区中的许多人，为我们项目构建和发布软件包的新方式做出了贡献。

最后，我们要再次感谢 SUSE 的帮助。来自 SUSE 的 OpenBuildService 是支撑新的社区管理软件包仓库的技术。

---

## 总结

- **这次变更的判定标准有两条**：节点是否由你自己用上游包管理，以及本机是否用旧仓库装过 `kubectl`。只要沾上其中一条就需要迁移，托管集群用户也不能默认「与我无关」。
- **时间点已经全部落地**：2023-09-13 冻结、2024-03-04 下线。文中 2024-03-26 的更新说明把「未来可能移除」变成了「已经移除」，因此现在读这篇通告，正确结论是「必须迁移」而非「建议迁移」。
- **检查方法很轻量**：在节点上找 `apt.kubernetes.io` 或 `packages.cloud.google.com` 字样即可，两端 URL 里出现 `pkgs.k8s.io` 就说明已经迁移完成。
- **版本边界要记牢**：`pkgs.k8s.io` 从 v1.24.0 起才有官方包，1.24 之前的集群只能依靠发行版自带包，或者升级到受支持版本。
- 迁移务必一次性完成并核对版本一致性，避免 `kubelet`/`kubeadm`/`kubectl` 从不同仓库取到不同版本——这也是官方不提供自动工具的顾虑所在。
