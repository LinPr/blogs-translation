# Dockershim 弃用 FAQ

> 原文标题：Dockershim Deprecation FAQ
> 原文链接：https://kubernetes.io/blog/2020/12/02/dockershim-faq/
> 发布日期：2020-12-02

---

## 核心要点

- dockershim 是 kubelet 里为 Docker 专门写的一段适配代码，它存在的原因只有一个：Docker 不实现 CRI（Container Runtime Interface）。
- 弃用不是「删掉 Docker」，而是删掉这段 shim；在 Kubernetes 1.20 里唯一的实际变化，是 kubelet 启动时打印一条 warning 日志。
- 时间线经过两次修正：最初说最早 1.23（2021 年底），后来更新为计划在 **v1.24** 移除。
- `docker build` 产出的镜像是 OCI 镜像，所有 CRI 实现都能运行，现有镜像与私有镜像仓库凭证配置不受影响。
- 迁移时真正会坏的通常不是容器本身，而是集群周边：日志配置、节点上直接调 docker 的脚本、依赖 docker socket 的 kubectl 插件、`registry-mirrors` 与 insecure registry 配置。
- 从 Docker 换到 containerd 是相对平滑的一步，且性能更好、开销更低；OpenShift 4.x 从 2019 年 6 月起就在生产中使用 CRI-O。

## 导读

2020 年 12 月，Kubernetes 宣布弃用 dockershim，社区里出现了大量「Kubernetes 要抛弃 Docker 了」的误解。这篇 FAQ 用问答形式把边界讲清楚：被移除的是 kubelet 中那段为 Docker 写的适配层，而不是 Docker 这个工具，也不是你已有的镜像。文中逐条回答了「1.20 里到底变了什么」「什么时候移除」「私有镜像还行不行」「该换哪个运行时」，并给出了迁移时容易踩的坑清单。

---

***更新**：本文有[更新的版本](https://kubernetes.io/blog/2022/02/17/dockershim-faq/)可用。*

本文梳理了随 Kubernetes v1.20 发布而宣布的 Dockershim 弃用相关的一些常见问题。关于 Kubernetes kubelet 弃用 Docker 作为容器运行时的更多细节，以及这意味着什么，请参阅博文 [Don't Panic: Kubernetes and Docker](https://kubernetes.io/blog/2020/12/02/dont-panic-kubernetes-and-docker/)。

此外，你也可以阅读[检查 Dockershim 移除是否影响你](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/check-if-dockershim-removal-affects-you/)，确认自己是否受影响。

下图对比了弃用前后 kubelet 到容器的调用链：

![弃用前 kubelet 要经过 dockershim → dockerd → containerd 三层才碰到容器；改用 CRI 运行时后 kubelet 直接对话 containerd 或 CRI-O，少一层需要维护的适配代码。](/images/posts/kubernetes/357-dockershim-faq/01-cri-path.svg)

## 为什么要弃用 dockershim？

维护 dockershim 已经成为 Kubernetes 维护者的沉重负担。CRI 标准的诞生正是为了减轻这份负担，并让不同容器运行时之间能够平滑互操作。而 Docker 本身目前并不实现 CRI，问题就在这里。

> 💡 **译注**：为什么「Docker 不实现 CRI」会变成维护负担？因为 CRI 是 kubelet 与运行时之间的唯一契约，凡是符合 CRI 的运行时，kubelet 都能直接驱动。Docker 有自己的 API 和分层栈（dockerd 之下才是 containerd），于是 Kubernetes 必须自带一段代码把 CRI 调用翻译成 Docker API 调用——这段翻译代码就是 shim，它要跟着 Docker 与 CRI 两边的变化同步维护，是纯粹的成本。

dockershim 从一开始就被定位为临时方案（名字里的 shim 就是这个意思：中间垫片）。关于社区讨论与规划的更多内容，可以阅读 [Dockershim Removal Kubernetes Enhancement Proposal](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2221-remove-dockershim)。

此外，一些与 dockershim 基本不兼容的特性，例如 cgroups v2 和 user namespaces，正在这些更新的 CRI 运行时中实现。移除对 dockershim 的支持，才能让这些方向继续发展。

## 在 Kubernetes 1.20 里我还能用 Docker 吗？

可以。1.20 里唯一的变化是：如果使用 Docker 作为运行时，[kubelet](https://kubernetes.io/docs/reference/command-line-tools-reference/kubelet/) 启动时会打印一条 warning 日志。

## dockershim 什么时候会被移除？

考虑到这项变更的影响，我们采用了延长的弃用时间线。它不会在 Kubernetes 1.22 之前被移除，也就是说最早不带 dockershim 的版本会是 2021 年底的 1.23。

*更新*：dockershim 的移除已安排在 Kubernetes v1.24，详见 [Dockershim Removal Kubernetes Enhancement Proposal](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2221-remove-dockershim)。我们会与厂商及其他生态伙伴紧密合作，确保过渡平稳，并随情况演进持续评估。

## dockershim 从 Kubernetes 中移除后，我还能用它吗？

更新：
Mirantis 和 Docker 已经[承诺](https://www.mirantis.com/blog/mirantis-to-take-over-support-of-kubernetes-dockershim-2/)在 dockershim 从 Kubernetes 移除后继续维护它。

## 我现有的 Docker 镜像还能用吗？

可以。用 `docker build` 产出的镜像可以在所有 CRI 实现上工作。你现有的所有镜像都会以完全相同的方式继续工作。

## 那私有镜像呢？

可以。所有 CRI 运行时都支持 Kubernetes 中使用的那套 pull secrets 配置，无论是通过 PodSpec 还是 ServiceAccount 指定。

## Docker 和容器是同一回事吗？

Docker 让 Linux 容器这种模式流行起来，并在底层技术的发展中起了关键作用，但 Linux 上的容器其实早就存在了。容器生态已经成长得远比 Docker 本身更宽广。OCI 和 CRI 这样的标准帮助许多工具在我们的生态中成长壮大，其中一些替代了 Docker 的某些方面，另一些则增强了既有功能。

## 现在有在生产环境使用其他运行时的例子吗？

所有 Kubernetes 项目产出的制品（Kubernetes 二进制）都会在每次发版时经过验证。

此外，[kind](https://kind.sigs.k8s.io/) 项目已经使用 containerd 有一段时间了，其用例的稳定性有所改善。kind 与 containerd 每天会被使用多次，用于验证 Kubernetes 代码库的任何改动。其他相关项目也遵循类似的模式，这本身就证明了其他容器运行时的稳定性与可用性。举个例子，OpenShift 4.x 从 2019 年 6 月起就在生产环境中使用 [CRI-O](https://cri-o.io/) 运行时。

更多例子与参考可以看 containerd 和 CRI-O 的 adopters 列表——这两个容器运行时都隶属于云原生计算基金会（[CNCF](https://cncf.io)）。

- [containerd](https://github.com/containerd/containerd/blob/master/ADOPTERS.md)
- [CRI-O](https://github.com/cri-o/cri-o/blob/master/ADOPTERS.md)

## 大家一直在提 OCI，那是什么？

OCI 指 [Open Container Initiative](https://opencontainers.org/about/overview/)，它标准化了容器工具与技术之间的许多接口。他们维护着打包容器镜像（OCI image-spec）与运行容器（OCI runtime-spec）的标准规范，也维护着 runtime-spec 的一个实际实现——[runc](https://github.com/opencontainers/runc)，它同时是 [containerd](https://containerd.io/) 和 [CRI-O](https://cri-o.io/) 底层的默认运行时。CRI 构建在这些底层规范之上，为容器管理提供了端到端的标准。

下图示意这几层规范与实现的关系：

![OCI 定义镜像与运行时规范，runc 是 runtime-spec 的参考实现；CRI 在此之上定义 kubelet 与运行时之间的接口，因此换运行时不影响镜像。](/images/posts/kubernetes/357-dockershim-faq/02-oci-stack.svg)

## 我该用哪个 CRI 实现？

这个问题很复杂，取决于很多因素。如果 Docker 对你来说能正常工作，那么改用 containerd 应该是相对容易的一次替换，而且性能严格更好、开销更低。不过，我们鼓励你去 [CNCF landscape](https://landscape.cncf.io/?group=projects-and-products&view-mode=card#runtime--container-runtime) 里探索所有选项，以防另一个方案更适合你的环境。

## 更换 CRI 实现时需要注意什么？

虽然 Docker 与大多数 CRI（包括 containerd）底层使用的容器化代码是同一套，但在边缘处存在一些差异。迁移时常见的考虑点包括：

- 日志配置
- 运行时资源限制
- 节点上调用 docker 或通过其控制 socket 使用 docker 的初始化脚本
- 依赖 docker CLI 或控制 socket 的 kubectl 插件
- 需要直接访问 Docker 的 Kubernetes 工具（例如 kube-imagepuller）
- `registry-mirrors` 与 insecure registries 这类功能的配置
- 其他期望 Docker 存在、且在 Kubernetes 之外运行的支撑脚本或守护进程（例如监控或安全 agent）
- GPU 或特殊硬件，以及它们如何与你的运行时和 Kubernetes 集成

如果你使用 Kubernetes 的 resource requests/limits 或基于文件的日志采集 DaemonSet，它们会照常工作；但如果你自定义过 dockerd 配置，就需要尽可能为新的容器运行时做相应调整。

另一个需要留意的地方是：任何用于系统维护、或在构建镜像时嵌套在容器内运行的东西都将不再工作。对于前者，可以用 [`crictl`](https://github.com/kubernetes-sigs/cri-tools) 工具作为替代（参见 [docker CLI 到 crictl 的映射](https://kubernetes.io/docs/reference/tools/map-crictl-dockercli/)）；对于后者，可以使用不依赖 Docker 的新型构建方案，例如 [img](https://github.com/genuinetools/img)、[buildah](https://github.com/containers/buildah)、[kaniko](https://github.com/GoogleContainerTools/kaniko) 或 [buildkit-cli-for-kubectl](https://github.com/vmware-tanzu/buildkit-cli-for-kubectl)。

对 containerd 而言，你可以从他们的[文档](https://github.com/containerd/cri/blob/master/docs/registry.md)入手，了解迁移过程中有哪些配置选项可用。

关于如何在 Kubernetes 中使用 containerd 与 CRI-O 的说明，请参阅 Kubernetes 文档中的[容器运行时](https://kubernetes.io/docs/setup/production-environment/container-runtimes/)一节。

## 如果我有更多问题呢？

如果你使用的是厂商支持的 Kubernetes 发行版，可以向他们询问产品的升级计划。终端用户的问题请发到我们的最终用户社区论坛：<https://discuss.kubernetes.io/>。

你也可以看看这篇优秀的博文 [Wait, Docker is deprecated in Kubernetes now?](https://dev.to/inductor/wait-docker-is-deprecated-in-kubernetes-now-what-do-i-do-e4m)，它对这次变更做了更深入的技术讨论。

## 可以给我一个拥抱吗？

随时，只要你想！🤗🤗

---

## 总结

- **被弃用的是 shim，不是 Docker。** kubelet 里那段把 CRI 调用翻译成 Docker API 的适配代码失去了维护价值，Docker 作为开发工具、构建工具的地位没有改变。
- **时间线要按最新信息读。** 文中先写「最早 1.23」，随后更新为 v1.24 移除——引用这篇文章时不要只截前半段。
- **镜像层完全兼容。** `docker build` 的产物是 OCI 镜像，containerd、CRI-O 都能拉取运行，私有仓库的 pull secrets 也照旧。
- **迁移风险在集群外围。** 日志配置、节点脚本、docker socket 依赖、registry 镜像配置、GPU 集成，这些不在容器镜像里，才是真正要盘点的对象。
- **换 crictl 补上运维手感。** 习惯了 `docker ps` / `docker exec` 的人需要一份 docker CLI 到 crictl 的映射，否则排障时会立刻卡住。
- 一句话概括：这次变更是把一层长期依靠人工维护的兼容垫片去掉，用标准接口换更少的维护面和更好的性能。
