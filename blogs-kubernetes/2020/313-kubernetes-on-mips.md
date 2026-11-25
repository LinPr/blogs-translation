# MIPS 上的 Kubernetes

> 原文标题：Kubernetes on MIPS
> 原文链接：https://kubernetes.io/blog/2020/01/15/kubernetes-on-mips/
> 发布日期：2020-01-15
> 原文作者：TimYin Shi、Dominic Yin、Wang Zhan、Jessica Jiang、Will Cai、Jeffrey Gao、Simon Sun（Inspur）

---

## 核心要点

- Kubernetes 官方此前支持 x86、arm/arm64、ppc64le、s390x，唯独没有 MIPS；浪潮在 mips64el 平台上补齐了这条路。
- 关键前提是**所有组件都得自己编**：golang 1.12.5、docker-ce 18.09.8、hyperkube、pause、etcd、calico、coredns、metrics-server 上游都没有 MIPS 安装包或镜像。
- 用 QEMU 做指令翻译配合交叉编译，再改 Kubernetes 的构建脚本与 e2e 镜像脚本，才在 x86 构建机上产出 mips64el 产物。
- 集群用 kubespray / kubeadm 组装，跑通了 **Kubernetes v1.16.2 的 conformance 测试**，并把结果以 PR 形式提交到 k8s-conformance（#779）。
- 为了跑 conformance，还需要自建**约四十个镜像**：alpine 不支持 mips64el，只能把 base image 换成 Debian-stretch / fedora / ubuntu 并连带改依赖安装命令。
- 后续计划只承诺了三件事：把 e2e 测试镜像、hyperkube、kubeadm 等部署工具的 MIPS 源码贡献回社区。

## 导读

MIPS 是 1981 年就出现的 RISC 指令集，至今仍大量存在于路由器、机顶盒、国产化设备里，但云原生生态基本绕着它走。这篇文章记录了浪潮团队把 Kubernetes 搬上 mips64el 的完整过程：哪些组件必须从源码编起、交叉编译踩了哪些系统调用层面的坑、conformance 测试的几十个镜像为什么要一个个重建。结论写得克制——技术可行性验证了，但一切仍是手工构建，尚未进入 upstream。读完你能判断把 Kubernetes 迁到非主流架构上真正的成本在哪一层。

---

## 背景

[MIPS](https://en.wikipedia.org/wiki/MIPS_architecture)（Microprocessor without Interlocked Pipelined Stages）是一种精简指令集（RISC）指令集架构（ISA），1981 年出现，由 MIPS Technologies 开发。如今 MIPS 架构被广泛用于许多电子产品之中。

[Kubernetes](https://kubernetes.io) 官方支持多种 CPU 架构，比如 x86、arm/arm64、ppc64le、s390x。但可惜的是，Kubernetes 并不支持 MIPS。随着云原生技术的普及，MIPS 架构下的用户对 Kubernetes on MIPS 也有了迫切需求。

## 成果

多年来，为了丰富开源社区的生态，我们一直在为 Kubernetes 的使用场景调整 MIPS 架构。随着持续的迭代优化与 MIPS CPU 的性能提升，我们在 mips64el 平台上取得了一些突破性进展。

这些年来，我们一直积极参与 Kubernetes 社区，在 Kubernetes 技术的使用与优化上有丰富经验。最近，我们尝试为 Kubernetes 适配 MIPS 架构平台，并在这条路上走到了一个新阶段。团队完成了 Kubernetes 及相关组件的迁移与适配，不仅搭建起一个稳定、高可用的 MIPS 集群，还完成了面向 Kubernetes v1.16.2 的 conformance 测试。

*（原文图 1：Kubernetes on MIPS）*

## K8S-MIPS 组件的构建

几乎所有与 Kubernetes 相关的原生云组件都不提供 MIPS 版本的安装包或镜像。要在 MIPS 平台上部署 Kubernetes，前提是在 mips64el 平台上编译并构建所有必需的组件。这些组件包括：

- golang
- docker-ce
- hyperkube
- pause
- etcd
- calico
- coredns
- metrics-server

多亏了 Golang 出色的设计以及它对 MIPS 平台的良好支持，上述云原生组件的编译过程被大大简化。首先，我们为 mips64el 平台编译了最新稳定版本的 Golang，然后用源码编译了上面的大部分组件。

下图是这条构建链：源码在 x86 构建机上借助 QEMU 翻译 MIPS 指令完成编译，产物推到私有 registry 供集群拉取。

{{< figure src="/images/posts/kubernetes/313-kubernetes-on-mips/01-cross-compile.svg"
    caption="交叉编译链路：Kubernetes 源码在 x86 构建机上经 QEMU 指令翻译编出 mips64el 二进制，打成镜像后推入 registry.inspurcloud.cn 供集群使用。" >}}

在编译过程中，我们不可避免地遇到了许多平台兼容性问题，比如 Golang 的系统调用兼容性问题（syscall）、syscall 的类型转换、`Stat_t` 从 uint32 到 uint64、为 `EpollEvent` 打补丁等等。

为了构建 K8S-MIPS 组件，我们使用了交叉编译技术。我们的流程包括集成 QEMU 工具来翻译 MIPS CPU 指令，以及修改 Kubernetes 的构建脚本、Kubernetes 的 E2E 镜像脚本，还有 MIPS 架构上的 Hyperkube 与 E2E 测试镜像。

> 💡 **译注**：这里之所以非用 QEMU 不可，是因为交叉编译只能解决「编译出目标架构二进制」这一步——很多构建脚本在执行期间还要运行刚编出来的产物（比如 `go run` 生成代码、跑测试、执行 `hyperkube` 生成证书），而这些二进制在 x86 宿主上直接执行会立刻报「无法执行二进制文件」。QEMU 的用户态模拟（`qemu-mips64el` + binfmt_misc）让这些 mips64el 程序在 x86 上「看起来能跑」，构建脚本才不用为每种架构改写。

成功构建上述组件之后，我们使用 kubespray、kubeadm 等工具完成了 Kubernetes 集群的搭建。

| 名称 | 版本 | MIPS 仓库 |
| --- | --- | --- |
| golang on MIPS | 1.12.5 | - |
| docker-ce on MIPS | 18.09.8 | - |
| metrics-server for CKE on MIPS | 0.3.2 | `registry.inspurcloud.cn/library/cke/kubernetes/metrics-server-mips64el:v0.3.2` |
| etcd for CKE on MIPS | 3.2.26 | `registry.inspurcloud.cn/library/cke/etcd/etcd-mips64el:v3.2.26` |
| pause for CKE on MIPS | 3.1 | `registry.inspurcloud.cn/library/cke/kubernetes/pause-mips64el:3.1` |
| hyperkube for CKE on MIPS | 1.14.3 | `registry.inspurcloud.cn/library/cke/kubernetes/hyperkube-mips64el:v1.14.3` |
| coredns for CKE on MIPS | 1.6.5 | `registry.inspurcloud.cn/library/cke/kubernetes/coredns-mips64el:v1.6.5` |
| calico for CKE on MIPS | 3.8.0 | `registry.inspurcloud.cn/library/cke/calico/cni-mips64el:v3.8.0` `registry.inspurcloud.cn/library/cke/calico/ctl-mips64el:v3.8.0` `registry.inspurcloud.cn/library/cke/calico/node-mips64el:v3.8.0` `registry.inspurcloud.cn/library/cke/calico/kube-controllers-mips64el:v3.8.0` |

**注意**：CKE 是浪潮推出的基于 Kubernetes 的云容器引擎。

*（原文图 2：K8S-MIPS 集群组件）*

*（原文图 3：CPU 架构）*

*（原文图 4：集群节点信息）*

## 运行 K8S Conformance 测试

验证 K8S-MIPS 集群稳定性与可用性最直接的办法，是跑一次 Kubernetes [conformance 测试](https://github.com/kubernetes/kubernetes/blob/v1.16.2/cluster/images/conformance/README.md)。

Conformance 是一个独立容器，用来启动 Kubernetes 的端到端测试以完成一致性验证。

测试一旦开始，它会启动若干 Pod 跑各种端到端测试。这些 Pod 所用镜像的源码大多来自 `kubernetes/test/images`，构建出的镜像位于 `gcr.io/kubernetes-e2e-test-images`。由于仓库里没有 MIPS 镜像，我们必须先把所有需要的镜像都构建出来才能跑测试。

下图把整条链路自上而下摊开：每一层都依赖下一层，任何一层缺失都得先补上。

{{< figure src="/images/posts/kubernetes/313-kubernetes-on-mips/02-build-stack.svg"
    caption="K8S-MIPS 的构建依赖栈：工具链 → 核心组件 → e2e 测试镜像 → 集群与 conformance 验证，下层不齐则上层无从谈起。" >}}

### 为测试构建所需镜像

第一步是找出测试所需的全部镜像。我们可以运行 `sonobuoy images-p e2e` 命令列出所有镜像，也可以在 [/test/utils/image/manifest.go](https://github.com/kubernetes/kubernetes/blob/master/test/utils/image/manifest.go) 里找到这些镜像。虽然 Kubernetes 官方有完整的 Makefile 和 shell 脚本提供构建测试镜像的命令，但仍有一批与架构相关的问题没有解决，比如 base image 与依赖项的不兼容。所以我们无法直接执行这些命令来构建 mips64el 架构的镜像。

大多数测试镜像用 golang 编写，编译成二进制后基于对应的 Dockerfile 构建为 Docker 镜像。这类镜像容易构建。但要注意，多数镜像使用 alpine 作为 base image，而 alpine 目前官方并不支持 mips64el 架构。此时此刻我们无法做出 [alpine](https://www.alpinelinux.org/) 的 mips64el 版本，只能把 alpine 替换成已有的 MIPS 镜像，比如 Debian-stretch、fedora、ubuntu。替换 base image 的同时，还要替换安装依赖的命令，甚至这些依赖的版本。

有些镜像并不在 `kubernetes/test/images` 里，比如 `gcr.io/google-samples/gb-frontend:v6`。没有明确的文档说明这些镜像位于何处，不过我们在仓库 [github.com/GoogleCloudPlatform/kubernetes-engine-samples](https://github.com/GoogleCloudPlatform/kubernetes-engine-samples) 中找到了源码。很快我们又遇到新问题：要构建这些 Google 示例镜像，必须先构建它使用的 base image，甚至 base image 的 base image，比如 `php:5-apache`、`redis`、`perl`。

经历了一段漫长的镜像构建过程后，我们最终完成了大约四十个镜像，包括测试 Pod 用到的镜像以及它们的 base image。跑测试前的最后一步，是把所有这些镜像放到集群里的每个节点上，并确保 Pod 的镜像拉取策略是 `imagePullPolicy: ifNotPresent`。

下面是我们构建的部分镜像：

- `docker.io/library/busybox:1.29`
- `docker.io/library/nginx:1.14-alpine`
- `docker.io/library/nginx:1.15-alpine`
- `docker.io/library/perl:5.26`
- `docker.io/library/httpd:2.4.38-alpine`
- `docker.io/library/redis:5.0.5-alpine`
- `gcr.io/google-containers/conformance:v1.16.2`
- `gcr.io/google-containers/hyperkube:v1.16.2`
- `gcr.io/google-samples/gb-frontend:v6`
- `gcr.io/kubernetes-e2e-test-images/agnhost:2.6`
- `gcr.io/kubernetes-e2e-test-images/apparmor-loader:1.0`
- `gcr.io/kubernetes-e2e-test-images/dnsutils:1.1`
- `gcr.io/kubernetes-e2e-test-images/echoserver:2.2`
- `gcr.io/kubernetes-e2e-test-images/ipc-utils:1.0`
- `gcr.io/kubernetes-e2e-test-images/jessie-dnsutils:1.0`
- `gcr.io/kubernetes-e2e-test-images/kitten:1.0`
- `gcr.io/kubernetes-e2e-test-images/metadata-concealment:1.2`
- `gcr.io/kubernetes-e2e-test-images/mounttest-user:1.0`
- `gcr.io/kubernetes-e2e-test-images/mounttest:1.0`
- `gcr.io/kubernetes-e2e-test-images/nautilus:1.0`
- `gcr.io/kubernetes-e2e-test-images/nonewprivs:1.0`
- `gcr.io/kubernetes-e2e-test-images/nonroot:1.0`
- `gcr.io/kubernetes-e2e-test-images/resource-consumer-controller:1.0`
- `gcr.io/kubernetes-e2e-test-images/resource-consumer:1.5`
- `gcr.io/kubernetes-e2e-test-images/sample-apiserver:1.10`
- `gcr.io/kubernetes-e2e-test-images/test-webserver:1.0`
- `gcr.io/kubernetes-e2e-test-images/volume/gluster:1.0`
- `gcr.io/kubernetes-e2e-test-images/volume/iscsi:2.0`
- `gcr.io/kubernetes-e2e-test-images/volume/nfs:1.0`
- `gcr.io/kubernetes-e2e-test-images/volume/rbd:1.0.1`
- `registry.k8s.io/etcd:3.3.15`（镜像在文章发布后变更，此前使用 `k8s.gcr.io` registry）
- `registry.k8s.io/pause:3.1`（镜像在文章发布后变更，此前使用 `k8s.gcr.io` registry）

最后，我们运行了测试并拿到了结果，其中包括 `e2e.log`，它显示所有测试用例都通过了。此外，我们把测试结果以 [pull request](https://github.com/cncf/k8s-conformance/pull/779) 的形式提交到了 [k8s-conformance](https://github.com/cncf/k8s-conformance)。

*（原文图 5：conformance 测试结果的 pull request）*

## 下一步

我们手工构建了 kubernetes-MIPS 组件并完成了 conformance 测试，这验证了 Kubernetes 在 MIPS 平台上的可行性，也大大增强了我们推动 Kubernetes 支持 MIPS 架构的信心。

未来，我们计划积极把经验和成果贡献给社区，提交 PR 和针对 MIPS 的 patch。我们希望社区里更多的开发者和公司加入我们，一起推动 Kubernetes on MIPS。

贡献计划：

- 贡献 MIPS 版 e2e 测试镜像的源码
- 贡献 MIPS 版 hyperkube 的源码
- 贡献 MIPS 版 kubeadm 等部署工具的源码

---

## 总结

- **真正的成本不在「能不能编」，而在「生态里没有现成产物」**：八个基础组件、约四十个测试镜像、外加层层递归的 base image，全部要自己产出——这是把 Kubernetes 迁到新架构时最大的一块工作量。
- **交叉编译必须配指令翻译**：构建脚本会在宿主上执行刚编出的 mips64el 二进制，QEMU 用户态模拟是让这套脚本不改写就跑通的关键。
- **alpine 缺席会连锁放大工作量**：大量上游镜像以 alpine 为底座，而 alpine 没有 mips64el，只能换 Debian / fedora / ubuntu，并在替换 base image 的同时改依赖安装命令与版本。
- **conformance 是最硬的验收标准**：v1.16.2 全部用例通过并合并进 k8s-conformance，才算对外可复现的证据；文章里 `e2e.log` 与 PR #779 就是这个证据。
- **注意版本混杂**：清单里 hyperkube 是 1.14.3、etcd 是 3.2.26、pause 是 3.1，而 conformance 跑的是 1.16.2，说明这是一套自建适配而非与上游版本严格对齐的发行版。
- **尚未进入 upstream**：所有组件仍在 `registry.inspurcloud.cn` 私有仓库，贡献计划也只列了源码回馈三项，不要把本文的成果理解为 Kubernetes 官方已支持 MIPS。
