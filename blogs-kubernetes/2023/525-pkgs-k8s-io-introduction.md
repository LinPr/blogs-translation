# pkgs.k8s.io：Kubernetes 社区自有的软件包仓库简介

> 原文标题：pkgs.k8s.io: Introducing Kubernetes Community-Owned Package Repositories
> 原文链接：https://kubernetes.io/blog/2023/08/15/pkgs-k8s-io-introduction/
> 发布日期：2023-08-15
> 原文作者：Marko Mudrinić (Kubermatic)

---

## 核心要点

- SIG Release 推出社区自有的 Debian / RPM 仓库 `pkgs.k8s.io`，取代自 Kubernetes v1.5 起使用的 `apt.kubernetes.io` 与 `yum.kubernetes.io`。
- 这是**需要手动迁移**的变更：旧仓库 **2023-08-31 废弃、2023-09-13 冻结（不再接收新包）**，并在 **2024-03-04 彻底下线**，之后无法再从旧仓库安装任何 Kubernetes 包。
- 新仓库**每个 minor 版本一个**：`core:/stable:/v1.28` 只放 v1.28.x；升 minor 时必须新增一条仓库定义，旧的可选删除。
- 包由 [OpenBuildService](http://openbuildservice.org) 在 SUSE 提供的 `build.opensuse.org` 上构建，覆盖 **AMD64 / ARM64 / PPC64LE / S390X** 四种架构，产物自动推入社区自有 S3，再由 CloudFront 分发。
- 新仓库只覆盖 **v1.24.0 及以后**的版本；`cri-tools` 与 `kubernetes-cni` 从 v1.28 起只发布与该 minor 精确对齐的版本。
- 包版本号里的 revision 改为 OBS 生成的 `-x.y` 格式，例如 `1.28.0-1.1`（原来是 `1.28.0-00`）；同时**不再提供固定的域名/IP 白名单**，依赖 allow list 的代理与网络策略会失效。

## 导读

这是一篇带着「作业」的公告：它不只是宣布一个新的 apt/yum 源，而是要求每个集群所有者自己动手改配置，而且改与不改有明确的分界线——2023 年 9 月 13 日之后，旧仓库不再有新包。文章把「为什么要换」讲得很坦白：旧仓库的发布是一个只能由 Google Build Admins 手动执行的动作，发布经理和 Build Admin 必须同时在线；而且只有一个仓库，就发不了 alpha/beta/rc 预发布包。新方案用 OpenBuildService 把这套流程接到 SIG Release 自己的工具链上。如果你的环境里有镜像站、MITM 代理或 IP allow list，第三、四节是需要逐条核对的，因为新架构下域名指向的是一组会变的镜像后端。

---

我代表 Kubernetes SIG Release，非常高兴地介绍 Kubernetes 社区自有的 Debian 与 RPM 软件包仓库：`pkgs.k8s.io`！新的软件包仓库用于取代自 Kubernetes v1.5 以来一直在用的 Google 托管仓库（`apt.kubernetes.io` 与 `yum.kubernetes.io`）。

本文包含这些新软件包仓库的相关信息、它们对最终用户意味着什么，以及如何迁移到新仓库。

**ℹ️ 更新（2024 年 3 月 26 日）：*Google 托管的旧仓库已于 2024 年 3 月 4 日下线。已经无法再从这些旧仓库安装 Kubernetes 软件包了。***
关于这次变更的更多细节，请查看[废弃公告](https://kubernetes.io/blog/2023/08/31/legacy-package-repository-deprecation/)。

## 关于新软件包仓库，你需要知道什么？

*（2024 年 1 月 12 日与 3 月 26 日更新）*

- 这是一个**需要主动选择（opt-in）的变更**；你需要手动从 Google 托管仓库迁移到 Kubernetes 社区自有仓库。迁移信息与步骤见本文后面的[如何迁移](#如何迁移到-kubernetes-社区自有的仓库)。
- **Google 托管的旧软件包仓库已于 2024 年 3 月 4 日下线。已经无法再从这些旧仓库安装 Kubernetes 软件包了。** 这些仓库**自 2023 年 8 月 31 日起被废弃**，**自 2023 年 9 月 13 日起被冻结**。关于这次变更的更多细节，请查看[废弃公告](https://kubernetes.io/blog/2023/08/31/legacy-package-repository-deprecation/)。
- ~~**Google 托管的旧软件包仓库将于 2024 年 1 月下线。** 这些仓库**自 2023 年 8 月 31 日起被废弃**，**自 2023 年 9 月 13 日起被冻结**。关于这次变更的更多细节，请查看[废弃公告](https://kubernetes.io/blog/2023/08/31/legacy-package-repository-deprecation/)。~~
- ~~旧仓库中已有的软件包在可预见的未来仍然可用。不过，Kubernetes 项目无法保证这段时间有多长。这些已废弃的旧仓库及其内容可能在未来任何时候被移除，且不再提供额外的通知期。**旧软件包仓库将于 2024 年 1 月下线。**~~ **Google 托管的旧软件包仓库已于 2024 年 3 月 4 日下线。**
- 考虑到 2023 年 9 月 13 日这个截止点之后不会再有新版本发布到旧仓库，如果你不迁移到新的 Kubernetes 软件包仓库，就无法升级到该日期之后发布的任何补丁版或 minor 版本。~~因此，我们建议**尽快**迁移到新的 Kubernetes 软件包仓库。~~ 要使用官方 Kubernetes 软件包，就必须迁移到新的 Kubernetes 软件包仓库。
- **新的 Kubernetes 软件包仓库包含的软件包，起始于社区接手包构建时仍在受支持期内的那些 Kubernetes 版本。这意味着新仓库拥有从 v1.24.0 开始的所有 Kubernetes 版本的 Linux 软件包。**
- Kubernetes 不提供更早版本的官方 Linux 软件包；不过，你的 Linux 发行版可能提供自己的软件包。
- **每个 Kubernetes minor 版本都有独立的软件包仓库。** 升级到另一个 minor 版本时，你必须记住软件包仓库的地址也会变化。关于升级 Kubernetes minor 版本时需要执行的步骤，请查看[更换 Kubernetes 软件包仓库](https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/change-package-repository/)指南。

## 为什么要引入新的软件包仓库？

随着 Kubernetes 项目不断成长，我们希望为最终用户提供尽可能好的体验。Google 托管仓库多年来一直服务得很好，但我们开始遇到一些问题，这些问题要求我们大幅改变发布软件包的方式。我们的另一个目标是：把所有关键组件都建立在社区自有的基础设施上，软件包仓库也包括在内。

向 Google 托管仓库发布软件包是一个手动过程，只能由被称为 [Google Build Admins](https://kubernetes.io/releases/release-managers/#build-admins) 的 Google 员工团队执行。[Kubernetes Release Managers 团队](https://kubernetes.io/releases/release-managers/#release-managers)是一个非常多元的团队，尤其在我们所处的时区上。受此限制，每次发布我们都必须非常仔细地做规划，确保 Release Manager 与 Google Build Admin 都能到场执行发布。

另一个问题是我们只有一个软件包仓库。因此，我们无法为预发布版本（alpha、beta 与 rc）发布软件包。这让任何有兴趣测试 Kubernetes 预发布版本的人都更加困难。我们从测试这些版本的人那里得到的反馈，对保证发布质量至关重要，所以我们希望让测试预发布版本尽可能容易。除此之外，只有一个仓库也限制了我们在发布 `cri-tools` 和 `kubernetes-cni` 这类依赖时的选择。

尽管有这些问题，我们仍然非常感谢 Google 与 Google Build Admins 这些年来的参与、支持与帮助！

## 新的软件包仓库如何工作？

新的软件包仓库托管在 `pkgs.k8s.io` 上，同时提供 Debian 与 RPM 软件包。目前，这个域名指向一个由 S3 存储桶支撑的 CloudFront CDN，桶里存放仓库与软件包。不过我们计划未来接入更多镜像，让其他公司也能帮我们分发软件包。

下图是从发布到用户可安装的完整链路：

![发布工具链把包规格推到 build.opensuse.org，触发四架构构建，产物落进社区自有 S3，再经 CDN 以 pkgs.k8s.io 对外服务。](/images/posts/kubernetes/525-pkgs-k8s-io-introduction/01-package-pipeline.svg)

软件包通过 [OpenBuildService (OBS) 平台](http://openbuildservice.org)构建与发布。在长时间评估了不同方案之后，我们决定使用 OpenBuildService 作为管理仓库与软件包的平台。首先，OpenBuildService 是一个开源平台，被大量开源项目与公司使用，例如 openSUSE、VideoLAN、Dell、Intel 等。OpenBuildService 有很多特性，使它非常灵活、也容易与既有的发布工具链集成。它还允许我们以与 Google 托管仓库类似的方式构建软件包，从而让迁移过程尽可能平滑。

SUSE 赞助 Kubernetes 项目访问他们的参考 OpenBuildService 环境（[`build.opensuse.org`](http://build.opensuse.org)），并提供技术支持，把 OBS 与我们发布流程集成起来。

我们使用 SUSE 的 OBS 实例来构建与发布软件包。构建一个新版本时，我们的工具会自动把需要的构件与包规格（spec）推送到 `build.opensuse.org`。这会触发构建流程，为所有受支持的架构（AMD64、ARM64、PPC64LE、S390X）构建软件包。最后，生成的包会被自动推送到我们社区自有的 S3 存储桶，从而对所有用户可用。

我们想借这个机会感谢 SUSE，感谢他们允许我们使用 `build.opensuse.org`，也感谢他们对这次集成的慷慨支持！

> 💡 **译注**：为什么从「一个仓库」改成「每个 minor 一个仓库」是必要的？因为一个 apt/yum 仓库只能有一份元数据，所有 minor 版本（甚至 alpha/beta/rc）的包都得挤进同一份索引。改成按 minor 拆分后，v1.28 的仓库可以只放 v1.28.x，再单独开一个 `core:/prerelease` 之类的仓库放预发布包——这才让「能发 rc 包」在工程上可行。代价是升级时多一次配置改动，这也是本文强调「升 minor 要新增仓库定义」的原因。

## Google 托管仓库与 Kubernetes 软件包仓库之间有哪些重要差异？

有三处重要差异你应该知道：

- **每个 Kubernetes minor 版本都有独立的软件包仓库。** 例如，名为 `core:/stable:/v1.28` 的仓库只托管 Kubernetes v1.28 稳定版的包。这意味着你可以从这个仓库安装 v1.28.0，但无法安装 v1.27.0 或其他任何非 v1.28 的 minor 版本。升级到另一个 minor 版本时，你必须新增一个仓库，并可选地移除旧的仓库。
- **各 Kubernetes 仓库中可用的 `cri-tools` 与 `kubernetes-cni` 包版本有所不同。**
  - 这两个包是 `kubelet` 与 `kubeadm` 的依赖。
  - v1.24 到 v1.27 的 Kubernetes 仓库中，这两个包的版本与 Google 托管仓库相同。
  - v1.28 及之后的 Kubernetes 仓库只会发布该 minor 版本实际用到的版本。
    - 以 v1.28 来说，Kubernetes v1.28 的仓库里只会提供 kubernetes-cni 1.2.0 与 cri-tools v1.28。
    - v1.29 同理，我们只计划发布 cri-tools v1.29 以及 Kubernetes v1.29 所使用的那个 kubernetes-cni 版本。
- **包版本中的 revision 部分（`1.28.0-00` 里的 `-00`）现在由 OpenBuildService 平台自动生成，格式不同。** revision 现在形如 `-x.y`，例如 `1.28.0-1.1`。

下图对比了两代仓库的差异：

![旧架构是单一仓库、单一发布权；新架构按 minor 拆分仓库，并把发布权交回 SIG Release 工具链。](/images/posts/kubernetes/525-pkgs-k8s-io-introduction/02-repo-compare.svg)

## 这会对现有的 Google 托管仓库产生任何影响吗？

*（2024 年 3 月 26 日更新）*

**Google 托管的旧仓库已于 2024 年 3 月 4 日下线。已经无法再从这些旧仓库安装 Kubernetes 软件包了。**
关于这次变更的更多细节，请查看[废弃公告](https://kubernetes.io/blog/2023/08/31/legacy-package-repository-deprecation/)。

~~Google 托管仓库以及发布到其中的所有软件包将继续像以前一样工作。我们向 Google 托管仓库构建与发布软件包的方式没有变化，所有新引入的变更只影响发布到社区自有仓库的软件包。~~

~~不过，正如本文开头提到的，我们计划在未来停止向 Google 托管仓库发布软件包。~~

## 如何迁移到 Kubernetes 社区自有的仓库？

### Debian、Ubuntu，以及使用 `apt`/`apt-get` 的操作系统

1. 替换 `apt` 的仓库定义，让 `apt` 指向新仓库而不是 Google 托管仓库。请务必把下面命令里的 Kubernetes minor 版本替换成你当前使用的 minor 版本：

   ```
   echo "deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring.gpg] https://pkgs.k8s.io/core:/stable:/v1.28/deb/ /" | sudo tee /etc/apt/sources.list.d/kubernetes.list
   ```
2. 下载 Kubernetes 软件包仓库的公开签名密钥。所有仓库使用同一个签名密钥，因此你可以忽略 URL 中的版本号：

   ```
   curl -fsSL https://pkgs.k8s.io/core:/stable:/v1.28/deb/Release.key | sudo gpg --dearmor -o /etc/apt/keyrings/kubernetes-apt-keyring.gpg
   ```

   *更新：在低于 Debian 12 与 Ubuntu 22.04 的发行版中，`/etc/apt/keyrings` 目录默认不存在，需要在执行 curl 命令之前先创建。*
3. 更新 `apt` 的软件包索引：

   ```
   sudo apt-get update
   ```

### CentOS、Fedora、RHEL，以及使用 `rpm`/`dnf` 的操作系统

1. 替换 `yum` 的仓库定义，让 `yum` 指向新仓库而不是 Google 托管仓库。请务必把下面命令里的 Kubernetes minor 版本替换成你当前使用的 minor 版本：

   ```
   cat <<EOF | sudo tee /etc/yum.repos.d/kubernetes.repo
   [kubernetes]
   name=Kubernetes
   baseurl=https://pkgs.k8s.io/core:/stable:/v1.28/rpm/
   enabled=1
   gpgcheck=1
   gpgkey=https://pkgs.k8s.io/core:/stable:/v1.28/rpm/repodata/repomd.xml.key
   exclude=kubelet kubeadm kubectl cri-tools kubernetes-cni
   EOF
   ```

## 从哪里可以获取 v1.24.0 之前 Kubernetes 版本的软件包？

*（2024 年 3 月 26 日更新）*

对于 Kubernetes v1.24 及之后的版本，Kubernetes 组件的 Linux 软件包可通过官方 Kubernetes 软件包仓库下载。Kubernetes 不为早于 v1.24.0 的版本发布任何软件包；不过，你的 Linux 发行版可能提供自己的软件包。另一种选择是直接下载二进制文件而不使用软件包，例如参见[「安装 kubeadm」](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/install-kubeadm/)文档中的 `Without a package manager` 说明。

## 迁移到 Kubernetes 仓库后，我能回滚到 Google 托管仓库吗？

*（2024 年 3 月 26 日更新）*

**Google 托管的旧仓库已于 2024 年 3 月 4 日下线，因此已经无法回滚到旧仓库了。**

~~一般来说可以。执行与迁移相同的步骤，但使用 Google 托管仓库的参数即可。你可以在[「安装 kubeadm」](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/install-kubeadm/)这类文档中找到这些参数。~~

## 为什么没有固定的域名/IP 列表？为什么我不能限制软件包下载？

我们对 `pkgs.k8s.io` 的规划，是让它根据用户位置充当一组后端（软件包镜像）的重定向器。这次变更的性质意味着，下载软件包的用户随时可能被重定向到任意镜像。考虑到这个架构，以及我们近期接入更多镜像的计划，我们无法提供一份可以加入 allow list 的 IP 地址或域名列表。

像中间人代理（MITM proxy），或者把访问限制在特定 IP/域名列表上的网络策略这类限制性控制机制，会因这次变更而失效。对于这些场景，我们鼓励你把发布包镜像到你严格控制的本地软件包仓库。

## 如果我检测到新仓库有异常，该怎么办？

如果你遇到新 Kubernetes 软件包仓库的任何问题，请在 [`kubernetes/release` 仓库](https://github.com/kubernetes/release/issues/new/choose)提交 issue。

---

## 总结

- **迁移是强制性的，只是没有强制的时间点**：旧仓库自 2023-09-13 起冻结，2024-03-04 下线。判断标准很简单——如果你的 `sources.list.d/kubernetes.list` 或 `yum.repos.d/kubernetes.repo` 里还写着 `apt.kubernetes.io` / `yum.kubernetes.io`，就已经落后于官方支持了。
- **升级 minor 时仓库地址必须一起改**：这是新架构带来的唯一额外运维动作。用 kubeadm 的话按[更换软件包仓库](https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/change-package-repository/)的流程走，别指望 `apt upgrade` 自己切过去。
- **依赖版本策略收紧了**：v1.28+ 的仓库只提供该 minor 实际使用的 `cri-tools` 与 `kubernetes-cni`。如果你之前靠仓库里的「旧版本依赖」做混搭，升级前先核对版本。
- **revision 格式变了**：`1.28.0-00` → `1.28.0-1.1`。任何用正则匹配版本号的自动化（Ansible、镜像构建脚本、包比对工具）都需要检查。
- **网络管控要改造**：`pkgs.k8s.io` 是重定向到多个镜像的入口，无法给出固定的 IP/域名白名单。有 IP allow list、MITM 代理或出口管控的环境，正确做法是自建本地镜像仓库，而不是放宽策略。
- 一句话：这次变更的实质不是「换一个源」，而是把包的**构建、发布、分发**三件事从 Google 的内部流程搬到社区自有基础设施上。
