# CRI-O 正在迁移到 pkgs.k8s.io

> 原文标题：CRI-O is moving towards pkgs.k8s.io
> 原文链接：https://kubernetes.io/blog/2023/10/10/cri-o-community-package-infrastructure/
> 发布日期：2023-10-10
> 原文作者：Sascha Grunert

---

## 核心要点

- CRI-O 未来所有软件包都将作为 K8s 官方基础设施的一部分，随 `pkgs.k8s.io` 发布，与 Kubernetes 自身的 `deb` / `rpm` 走同一套流水线。
- 新基础设施只支持 `>= v1.28.2` 的 CRI-O 版本，以及比 `release-1.28` 更新的发布分支；更早的 `release-1.y` 分支**不再**提供包。
- 包由 OBS 的 `isv:kubernetes:addons:cri-o` 子项目构建，分 `stable`（对应 CRI-O tag）与 `prerelease`（对应 `release-1.y` 与 `main` 分支）两条流，`v1.29` 仓库此时还没有 stable 包，因为 v1.29.0 要到 12 月才发布。
- 包路径里的 `prerelease:/main` 可替换为 `stable:/v1.28`、`stable:/v1.29`、`prerelease:/v1.28` 或 `prerelease:/v1.29`，切换流不需要改别的配置。
- 底层机制：新增 [cri-o/packaging](https://github.com/cri-o/packaging) 仓库，GitHub Action 每天对账所有支持分支与 tag；OBS 侧的测试管线先验证可安装再发布，staging 与发布复用 Kubernetes 的 krel 工具。
- 包构建输入来自 CRI-O CI 为每个 commit 构建并签名的静态二进制包，由 [nixpkgs](https://github.com/NixOS/nixpkgs) 支持的**可复现构建**产出，仅覆盖 `x86_64`、`aarch64`、`ppc64le`。

## 导读

这篇文章表面上是一次「搬家通知」：CRI-O 的软件包从自己手工维护的 OBS 项目，搬到 Kubernetes 官方的 `pkgs.k8s.io`。但它真正讲清的是容器运行时这类基础设施组件在打包上的两难——跟发行版的软件源走，版本永远落后；自己维护一套源，又得独自扛 GPG 签名、仓库结构、跨架构构建与回归测试。CRI-O 选择并入 K8s 的打包流水线，代价是砍掉 `release-1.28` 之前的分支。文末给了 rpm 与 deb 两套完整安装命令，可以直接照抄。

---

Kubernetes 社区[最近宣布](https://kubernetes.io/blog/2023/08/31/legacy-package-repository-deprecation/)，他们的旧版软件包仓库已被冻结，随后迁移到了由 [OpenBuildService（OBS）](https://build.opensuse.org/project/subprojects/isv:kubernetes)驱动的、[社区自有的新包仓库](https://kubernetes.io/blog/2023/08/15/pkgs-k8s-io-introduction)。CRI-O 长期以来一直[使用 OBS 构建自己的软件包](https://github.com/cri-o/cri-o/blob/e292f17/install.md#install-packaged-versions-of-cri-o)，但到目前为止，所有打包工作都是手工完成的。

CRI-O 社区非常热爱 Kubernetes，因此很高兴地宣布：

**未来所有 CRI-O 软件包都将作为受官方支持的 Kubernetes 基础设施的一部分，托管在 pkgs.k8s.io 上发布！**

现有软件包会有一个弃用阶段，目前正在 [CRI-O 社区中讨论](https://github.com/cri-o/cri-o/discussions/7315)。新基础设施只支持 CRI-O `>= v1.28.2` 的版本，以及比 `release-1.28` 更新的发布分支。

下图是这套打包与分发链路的全貌：上游 tag 与分支经每日对账进入 CRI-O CI，产出可复现的静态二进制包；OBS 子项目将其编译为 rpm 与 deb，测试管线验证可安装后，再由 krel 发布到 pkgs.k8s.io，最终由节点侧的 `dnf` / `apt` 安装。

![CRI-O 包的构建与分发：上游 tag 与分支经每日对账进入 CI 生成可复现静态包，再由 OBS 编译为 rpm/deb，经测试管线验证后由 krel 发布到 pkgs.k8s.io。](/images/posts/kubernetes/541-cri-o-community-package-infrastructure/01-package-pipeline.svg)

## 如何使用新软件包

与 Kubernetes 社区的方式相同，CRI-O 在 OBS 中通过一个专用子项目提供 `deb` 与 `rpm` 包，名为 [`isv:kubernetes:addons:cri-o`](https://build.opensuse.org/project/show/isv:kubernetes:addons:cri-o)。该项目是一个伞形项目（umbrella），同时提供 `stable`（对应 CRI-O tag）与 `prerelease`（对应 CRI-O 的 `release-1.y` 和 `main` 分支）两种包的构建。

**稳定版（Stable Releases）：**

- [`isv:kubernetes:addons:cri-o:stable`](https://build.opensuse.org/project/show/isv:kubernetes:addons:cri-o:stable)：稳定包
  - [`isv:kubernetes:addons:cri-o:stable:v1.29`](https://build.opensuse.org/project/show/isv:kubernetes:addons:cri-o:stable:v1.29)：`v1.29.z` tag
  - [`isv:kubernetes:addons:cri-o:stable:v1.28`](https://build.opensuse.org/project/show/isv:kubernetes:addons:cri-o:stable:v1.28)：`v1.28.z` tag

**预发布版（Prereleases）：**

- [`isv:kubernetes:addons:cri-o:prerelease`](https://build.opensuse.org/project/show/isv:kubernetes:addons:cri-o:prerelease)：预发布包
  - [`isv:kubernetes:addons:cri-o:prerelease:main`](https://build.opensuse.org/project/show/isv:kubernetes:addons:cri-o:prerelease:main)：[`main`](https://github.com/cri-o/cri-o/commits/main) 分支
  - [`isv:kubernetes:addons:cri-o:prerelease:v1.29`](https://build.opensuse.org/project/show/isv:kubernetes:addons:cri-o:prerelease:v1.29)：[`release-1.29`](https://github.com/cri-o/cri-o/commits/release-1.29) 分支
  - [`isv:kubernetes:addons:cri-o:prerelease:v1.28`](https://build.opensuse.org/project/show/isv:kubernetes:addons:cri-o:prerelease:v1.28)：[`release-1.28`](https://github.com/cri-o/cri-o/commits/release-1.28) 分支

v1.29 仓库中目前还没有可用的稳定版，因为 v1.29.0 要到 12 月才发布。CRI-O 社区也**不会**支持比 `release-1.28` 更早的发布分支，因为已经有一些 CI 需求被合入 `main`，要把它们回移到 `release-1.28` 之外需要额外投入。

举例来说，如果最终用户想安装 CRI-O `main` 分支上当前最新的版本，可以和配置 Kubernetes 仓库一样，把仓库加进来。

> 💡 **译注**：为什么 `release-1.28` 之前的分支被直接放弃，而不是「尽力兼容」？关键在 CI 需求被合入 `main` 这一句——CRI-O 的仓库从某个时间点开始要求特定的测试、签名或构建流程，这些流程依赖的脚本与工作流本身就在仓库里。老分支里没有这些脚本，回移就意味着维护两套流水线，而老分支的包本来就在弃用窗口内。这是「基础设施上移」的典型代价：享受统一流水线的收益，就要接受流水线强加的版本下限。

### 基于 `rpm` 的发行版

对基于 `rpm` 的发行版，你可以用 `root` 用户执行以下命令，把 CRI-O 与 Kubernetes 一起安装。

#### 添加 Kubernetes 仓库

```bash
cat <<EOF | tee /etc/yum.repos.d/kubernetes.repo
[kubernetes]
name=Kubernetes
baseurl=https://pkgs.k8s.io/core:/stable:/v1.28/rpm/
enabled=1
gpgcheck=1
gpgkey=https://pkgs.k8s.io/core:/stable:/v1.28/rpm/repodata/repomd.xml.key
EOF
```

#### 添加 CRI-O 仓库

```bash
cat <<EOF | tee /etc/yum.repos.d/cri-o.repo
[cri-o]
name=CRI-O
baseurl=https://pkgs.k8s.io/addons:/cri-o:/prerelease:/main/rpm/
enabled=1
gpgcheck=1
gpgkey=https://pkgs.k8s.io/addons:/cri-o:/prerelease:/main/rpm/repodata/repomd.xml.key
EOF
```

#### 安装官方依赖包

```bash
dnf install -y \
    conntrack \
    container-selinux \
    ebtables \
    ethtool \
    iptables \
    socat
```

#### 从已添加的仓库安装软件包

```bash
dnf install -y --repo cri-o --repo kubernetes \
    cri-o \
    kubeadm \
    kubectl \
    kubelet
```

### 基于 `deb` 的发行版

对基于 `deb` 的发行版，你可以用 `root` 用户执行以下命令。

#### 安装添加仓库所需的依赖

```bash
apt-get update
apt-get install -y software-properties-common curl
```

#### 添加 Kubernetes 仓库

```bash
curl -fsSL https://pkgs.k8s.io/core:/stable:/v1.28/deb/Release.key |
    gpg --dearmor -o /etc/apt/keyrings/kubernetes-apt-keyring.gpg
echo "deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring.gpg] https://pkgs.k8s.io/core:/stable:/v1.28/deb/ /" |
    tee /etc/apt/sources.list.d/kubernetes.list
```

#### 添加 CRI-O 仓库

```bash
curl -fsSL https://pkgs.k8s.io/addons:/cri-o:/prerelease:/main/deb/Release.key |
    gpg --dearmor -o /etc/apt/keyrings/cri-o-apt-keyring.gpg
echo "deb [signed-by=/etc/apt/keyrings/cri-o-apt-keyring.gpg] https://pkgs.k8s.io/addons:/cri-o:/prerelease:/main/deb/ /" |
    tee /etc/apt/sources.list.d/cri-o.list
```

#### 安装软件包

```bash
apt-get update
apt-get install -y cri-o kubelet kubeadm kubectl
```

#### 启动 CRI-O

```bash
systemctl start crio.service
```

如果把 CRI-O 包路径中的 `prerelease:/main` 前缀换成 `stable:/v1.28`、`stable:/v1.29`、`prerelease:/v1.28` 或 `prerelease:/v1.29`，就可以使用另一条流的包。

[用 `kubeadm` 引导集群](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/install-kubeadm/)可以通过执行 `kubeadm init` 命令完成，它会自动检测到 CRI-O 正在后台运行。另外还有针对 [Fedora 38](https://github.com/cri-o/packaging/blob/91df5f7/test/rpm/Vagrantfile) 和 [Ubuntu 22.04](https://github.com/cri-o/packaging/blob/91df5f7/test/deb/Vagrantfile) 的 `Vagrantfile` 示例，可用于配合 `kubeadm` 测试这些包。

## 底层是如何工作的

与这些包相关的一切都放在新的 [CRI-O packaging 仓库](https://github.com/cri-o/packaging)中。它包含一个针对所有受支持的 CRI-O 发布分支与 tag 的[每日对账](https://github.com/cri-o/packaging/blob/91df5f7/.github/workflows/schedule.yml) GitHub Action 工作流。OBS 工作流中的[测试管线](https://github.com/cri-o/packaging/actions/workflows/obs.yml)会确保软件包在发布前能被正确安装和使用。所有 staging 与发布工作都借助 [Kubernetes Release Toolbox（krel）](https://github.com/kubernetes/release/blob/1f85912/docs/krel/README.md)完成，官方 Kubernetes 的 `deb` 与 `rpm` 包也是用它。

包构建的输入会经过每日对账，并由 CRI-O 的静态二进制包提供。这些静态包在 CRI-O CI 中为每个 commit 构建并签名，包含 CRI-O 在特定架构上运行所需的一切。静态构建是可复现的，由 [nixpkgs](https://github.com/NixOS/nixpkgs) 驱动，并且仅提供 `x86_64`、`aarch64` 与 `ppc64le` 架构。

CRI-O 维护者对新的打包工作非常乐意听取任何反馈或建议！感谢阅读本文，欢迎通过 Kubernetes [Slack 频道 #crio](https://kubernetes.slack.com/messages/CAZH62UR1) 联系维护者，或在 [packaging 仓库](https://github.com/cri-o/packaging/issues)中创建 issue。

---

## 总结

- **变的是什么**：包不再由 CRI-O 社区手工发布，改为并入 Kubernetes 官方 `pkgs.k8s.io`，与 K8s 自身包共用 OBS 子项目、krel 发布流程与签名机制。
- **版本下限**：只支持 `>= v1.28.2` 与 `release-1.28` 之后的分支；老分支的包进入弃用阶段，需要更新的用户得先升级 CRI-O。
- **两条流**：`stable` 跟 tag 走（`v1.28.z`、`v1.29.z`），`prerelease` 跟分支走（`main`、`release-1.28`、`release-1.29`）；切流只改仓库 URL 里的那一段。
- **可靠性来自哪**：静态二进制由 nixpkgs 保证可复现、每个 commit 签名；OBS 侧有测试管线先验证安装再发布，避免「能构建但装不上」。
- **容易踩的坑**：`v1.29` 的 stable 仓库此时是空的（v1.29.0 尚未发布），照着文档配 `stable:/v1.29` 会装不到东西；另外 Docker 的 `insecure-registries` 那类配置与此处无关，不要混为一谈。
