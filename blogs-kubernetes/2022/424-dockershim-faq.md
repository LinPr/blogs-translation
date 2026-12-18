# 更新版：Dockershim 移除常见问题

> 原文标题：Updated: Dockershim Removal FAQ
> 原文链接：https://kubernetes.io/blog/2022/02/17/dockershim-faq/
> 发布日期：2022-02-17

---

## 核心要点

- 本问答应 Kubernetes **v1.24** 发布更新，取代 2020 年底发布的初版 Dockershim 废弃 FAQ；dockershim 在 1.20 宣布废弃，在 1.24 真正从代码库中删除。
- 移除的原因是 Docker Engine 不实现 CRI，Kubernetes 只能内嵌一层 shim 来转译，这层代码长期成为维护者的沉重负担，也阻碍了 cgroups v2、user namespace 等新特性的实现。
- 用 `docker build` 构建的镜像**不需要改**，OCI 镜像在所有 CRI 实现上行为一致；私有镜像的 pull secret 也照旧通过 PodSpec 或 ServiceAccount 配置。
- 想继续用 Docker Engine 作为运行时，可以安装 Mirantis 与 Docker 共同维护的 `cri-dockerd` 适配器；只用 Docker 在本地开发/测试容器的人完全不受影响。
- 迁移时必须自查的边缘项包括日志配置、运行时资源限制、调用 `docker` 或 Docker 控制 socket 的节点脚本、`registry-mirrors`/不安全镜像仓库配置，以及 GPU 等特殊硬件的接入方式。
- `Detector for Docker Socket (DDS)` 这个 kubectl 插件可以扫描集群里是否还有工作负载挂载了 `docker.sock`，是迁移前最省事的排查工具。

## 导读

Kubernetes 1.24 真正把 dockershim 从代码库里删掉了，于是「我的集群会不会挂」成了很多运维团队 2022 年最实际的问题。这篇官方 FAQ 用问答形式把边界划清楚：删掉的是 kubelet 里那层临时转接代码，不是 Docker 镜像、不是 Dockerfile，也不是你本地开发用的 Docker。真正需要动的是节点上的运行时选择——换 containerd、CRI-O，或者装 `cri-dockerd` 继续用 Docker Engine。文章还列了一份迁移自查清单，覆盖日志、镜像仓库配置、`docker` 命令依赖和 GPU 等容易被忽略的角落。

---

**本文取代 2020 年底发布的初版 [Dockershim 废弃常见问题](https://kubernetes.io/blog/2020/12/02/dockershim-faq/)文章，内容已包含 Kubernetes v1.24 发布带来的更新。**

---

本文梳理关于从 Kubernetes 中移除 *dockershim* 的一些常见问题。这次移除最初是作为 Kubernetes v1.20 发布的一部分[宣布](https://kubernetes.io/blog/2020/12/08/kubernetes-1-20-release-announcement/)的。Kubernetes [v1.24 版本](https://kubernetes.io/releases/#release-v1-24)才真正把 dockershim 从 Kubernetes 里移除。

想了解这到底意味着什么，可以看博客文章 [别慌：Kubernetes 与 Docker](https://kubernetes.io/blog/2020/12/02/dont-panic-kubernetes-and-docker/)。

要判断 dockershim 的移除对你或你的组织有什么影响，可以阅读[检查 dockershim 移除是否影响你](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/check-if-dockershim-removal-affects-you/)。

在 Kubernetes 1.24 发布前的几个月乃至几天里，Kubernetes 贡献者们一直在努力让这次过渡尽可能平滑：

- 一篇说明[我们的承诺与后续步骤](https://kubernetes.io/blog/2022/01/07/kubernetes-is-moving-on-from-dockershim/)的博客文章。
- 检查迁移到[其他容器运行时](https://kubernetes.io/docs/setup/production-environment/container-runtimes/#container-runtimes)是否存在重大阻塞项。
- 新增[从 dockershim 迁移](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/)指南。
- 整理了一份[关于 dockershim 移除与使用 CRI 兼容运行时的文章清单](https://kubernetes.io/docs/reference/node/topics-on-dockershim-and-cri-compatible-runtimes/)。该清单既包含前面提到的官方文档，也收录了一些精选的外部资料（含厂商指南）。

### 为什么要从 Kubernetes 中移除 dockershim？

早期版本的 Kubernetes 只能配合一种特定的容器运行时工作：Docker Engine。后来，Kubernetes 增加了对其他容器运行时的支持。CRI 标准是[为](https://kubernetes.io/blog/2016/12/container-runtime-interface-cri-in-kubernetes/)让编排器（比如 Kubernetes）与许多不同容器运行时之间能互操作而创建的。

Docker Engine 并没有实现这个接口（CRI），所以 Kubernetes 项目专门写了一些代码来帮助过渡，并把这段 *dockershim* 代码放进了 Kubernetes 自身。

dockershim 这段代码从一开始就打算作为临时方案（所以才叫 shim，垫片）。关于社区讨论与规划的更多内容，可以看 [Dockershim 移除 Kubernetes 增强提案](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2221-remove-dockershim)。事实上，维护 dockershim 已经成为 Kubernetes 维护者的一大沉重负担。

此外，一些与 dockershim 基本不兼容的特性，比如 cgroups v2 和 user namespace，正在这些更新的 CRI 运行时中实现。把 dockershim 从 Kubernetes 中移除，才能在这些方向上继续推进。

下图示意移除前后 kubelet 与各类运行时的连接关系：

![kubelet 只认 CRI：containerd、CRI-O 原生实现 CRI，cri-dockerd 充当 CRI 与 Docker Engine 之间的适配器，而 Docker Engine 自身并不实现 CRI。](/images/posts/kubernetes/424-dockershim-faq/01-runtime-paths.svg)

> 💡 **译注**：为什么「Docker 不实现 CRI」会变成 Kubernetes 的负担，而不是 Docker 自己的问题？因为 CRI 是 kubelet 调用运行时的唯一接口约定，任何不走 CRI 的运行时都必须由 Kubernetes 代码库自己写一层转译。这层转译要跟随 kubelet 的每次内部重构同步更新，还要跟随 Docker Engine 的 API 变化同步更新，等于让 Kubernetes 维护者长期维护一份「别人产品的适配器」。把它移出去交给 Mirantis 与 Docker 以独立项目（`cri-dockerd`）维护，责任边界才回到正确的位置。

### Docker 和容器是同一回事吗？

Docker 让 Linux 容器这一模式流行起来，并且在底层技术的发展中起了关键作用，不过 Linux 上的容器本身已经存在很久了。容器生态已经成长得远比 Docker 本身更宽广。OCI、CRI 这样的标准帮助许多工具在我们的生态中生长、繁荣，其中一些取代了 Docker 的某些方面，另一些则增强了既有功能。

### 我现有的容器镜像还能用吗？

能。用 `docker build` 产出的镜像可以在所有 CRI 实现上工作。你现有的所有镜像都会以完全相同的方式继续工作。

#### 私有镜像呢？

也能。所有 CRI 运行时都支持 Kubernetes 里同一套拉取凭证（pull secrets）配置，无论是通过 PodSpec 还是 ServiceAccount。

### 我还能在 Kubernetes 1.23 里用 Docker Engine 吗？

能。1.20 里唯一的变化是：如果在 [kubelet](https://kubernetes.io/docs/reference/command-line-tools-reference/kubelet/) 启动时使用 Docker Engine 作为运行时，会打印一条警告日志。直到 1.23 的所有版本你都会看到这条警告。dockershim 的移除发生在 Kubernetes 1.24。

如果你运行的是 Kubernetes v1.24 或更高版本，请看下文「我还能把 Docker Engine 用作容器运行时吗？」一节。（请记住，只要你还在用任何受支持的 Kubernetes 版本，就可以从 dockershim 切走；而从 v1.24 起，你**必须**切换，因为 Kubernetes 不再包含 dockershim。）

### 我应该用哪个 CRI 实现？

这是个复杂的问题，取决于很多因素。如果 Docker Engine 目前对你的工作良好，那么迁到 containerd 应该是相对轻松的替换，而且性能严格更优、开销更低。不过我们鼓励你去探索 [CNCF 全景图](https://landscape.cncf.io/?group=projects-and-products&view-mode=card#runtime--container-runtime)里的所有选项，也许有更契合你环境的方案。

#### 我还能把 Docker Engine 用作容器运行时吗？

首先，如果你只是在自己的 PC 上用 Docker 开发或测试容器：什么都不会变。无论你的 Kubernetes 集群用哪种容器运行时，你都可以继续在本地用 Docker。容器这种技术本身就让这种互操作成为可能。

Mirantis 和 Docker 已经[承诺](https://www.mirantis.com/blog/mirantis-to-take-over-support-of-kubernetes-dockershim-2/)维护一个面向 Docker Engine 的替代适配器，并且即便树内（in-tree）的 dockershim 从 Kubernetes 中移除之后，也会继续维护这个适配器。这个替代适配器名为 [`cri-dockerd`](https://mirantis.github.io/cri-dockerd/)。

你可以安装 `cri-dockerd`，用它把 kubelet 连接到 Docker Engine。详情请阅读[把 Docker Engine 节点从 dockershim 迁移到 cri-dockerd](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/migrate-dockershim-dockerd/)。

### 现在有在生产环境使用其他运行时的例子吗？

Kubernetes 项目产出的所有制品（Kubernetes 二进制）都会在每次发布时验证。

此外，[kind](https://kind.sigs.k8s.io/) 项目使用 containerd 已有一段时间，并观察到在其使用场景下稳定性有所提升。kind 与 containerd 每天被用来多次验证 Kubernetes 代码库的任何改动。其他相关项目也遵循类似模式，这本身就证明了其他容器运行时的稳定性与可用性。举例来说，OpenShift 4.x 自 2019 年 6 月起就在生产环境使用 [CRI-O](https://cri-o.io/) 运行时。

更多例子与参考资料，可以看 containerd 和 CRI-O 的采用者名单——这两个容器运行时都隶属于云原生计算基金会（[CNCF](https://cncf.io)）：

- [containerd](https://github.com/containerd/containerd/blob/master/ADOPTERS.md)
- [CRI-O](https://github.com/cri-o/cri-o/blob/master/ADOPTERS.md)

### 大家老提到 OCI，那是什么？

OCI 指 [Open Container Initiative](https://opencontainers.org/about/overview/)，它把容器工具与技术之间的许多接口标准化了。他们维护打包容器镜像的标准规范（OCI image-spec）与运行容器的标准规范（OCI runtime-spec）。他们还以 [runc](https://github.com/opencontainers/runc) 的形式维护了 runtime-spec 的一份实际实现，runc 正是 [containerd](https://containerd.io/) 与 [CRI-O](https://cri-o.io/) 两者底层的默认运行时。CRI 建立在这些底层规范之上，为管理容器提供端到端的标准。

### 更换 CRI 实现时需要注意什么？

虽然 Docker 与大多数 CRI（包括 containerd）底层的容器化代码是同一套，但在边缘处仍有一些差异。迁移时通常需要考虑的事项：

- 日志配置
- 运行时资源限制
- 调用 docker 或通过 Docker Engine 控制 socket 使用 Docker Engine 的节点制备脚本
- 需要 `docker` CLI 或 Docker Engine 控制 socket 的 `kubectl` 插件
- Kubernetes 项目中需要直接访问 Docker Engine 的工具（例如已废弃的 `kube-imagepuller` 工具）
- `registry-mirrors`、不安全镜像仓库这类功能的配置
- 其他在 Kubernetes 之外运行、但期望 Docker Engine 可用的支撑脚本或守护进程（例如监控或安全 agent）
- GPU 或特殊硬件，以及它们与你所用运行时和 Kubernetes 的集成方式

如果你使用 Kubernetes 的资源 requests/limits 或基于文件的日志采集 DaemonSet，它们会照旧工作；但如果你定制过 `dockerd` 配置，就需要尽可能把这部分适配到新的容器运行时上。

另一个要留意的地方是：任何期望为系统维护而运行的东西，或者在构建镜像时嵌套在容器里运行的东西，都不再可用。对于前者，可以用 [`crictl`](https://github.com/kubernetes-sigs/cri-tools) 工具作为直接替代（参考 [docker CLI 到 crictl 的映射](https://kubernetes.io/docs/tasks/debug/debug-cluster/crictl/#mapping-from-docker-cli-to-crictl)）；对于后者，可以用 [img](https://github.com/genuinetools/img)、[buildah](https://github.com/containers/buildah)、[kaniko](https://github.com/GoogleContainerTools/kaniko) 或 [buildkit-cli-for-kubectl](https://github.com/vmware-tanzu/buildkit-cli-for-kubectl) 这类不依赖 Docker 的新式镜像构建方案。

对 containerd 来说，可以先从他们的[文档](https://github.com/containerd/cri/blob/master/docs/registry.md)入手，看看迁移过程中有哪些可用的配置项。

关于如何在 Kubernetes 中使用 containerd 与 CRI-O 的说明，见 Kubernetes 文档中的[容器运行时](https://kubernetes.io/docs/setup/production-environment/container-runtimes/)一节。

### 我还有更多问题怎么办？

如果你使用厂商支持的 Kubernetes 发行版，可以向厂商询问其产品的升级计划。终端用户的问题请发到我们的最终用户社区论坛：<https://discuss.kubernetes.io/>。

你也可以通过一个专门的 [GitHub issue](https://github.com/kubernetes/kubernetes/issues/106917) 讨论移除 dockershim 的决定。

此外，还可以看看这篇很不错的博客文章 [等等，Docker 在 Kubernetes 里被废弃了？](https://dev.to/inductor/wait-docker-is-deprecated-in-kubernetes-now-what-do-i-do-e4m)，它对这次变化做了更深入的技术讨论。

### 有什么工具能帮我发现仍在使用 dockershim 的地方吗？

有！[Detector for Docker Socket (DDS)](https://github.com/aws-containers/kubectl-detector-for-docker-socket) 是一个 kubectl 插件，安装之后就可以用它检查你的集群。DDS 能检测活跃的 Kubernetes 工作负载是否把 Docker Engine 的 socket（`docker.sock`）作为卷挂载进去。更多细节与用法模式见 DDS 项目的 [README](https://github.com/aws-containers/kubectl-detector-for-docker-socket)。

### 能给我一个拥抱吗？

可以，我们依然按要求提供拥抱。🤗🤗🤗

---

## 总结

- **影响面在节点，不在镜像**：Docker 构建的镜像遵循 OCI 规范，在 containerd、CRI-O 上行为一致；真正要改的是节点的容器运行时配置，以及围绕 `docker` 命令与 socket 建立的工具链。
- **迁移有两条路，不是一条**：换成原生 CRI 运行时（containerd 最省事）是长期方向；装 `cri-dockerd` 保留 Docker Engine 是过渡方案，两者都被官方认可，取决于你团队的时间窗。
- **清单里最容易被漏掉的是「外围」**：日志配置、`registry-mirrors`、不安全仓库、GPU 设备插件、节点上的监控/安全 agent、调用 `docker` 的运维脚本——这些不在 Kubernetes 的 API 里，却常常是迁移当天真正出错的地方。
- **用工具先摸底再动手**：`Detector for Docker Socket` 能直接扫出还有哪些 Pod 挂着 `docker.sock`，把「谁依赖 Docker」从猜测变成一份清单。
- **一句话概括**：这次移除删掉的是 Kubernetes 自己维护的一份临时转接代码，代价是每个集群运维者要做一次运行时资产盘查。

