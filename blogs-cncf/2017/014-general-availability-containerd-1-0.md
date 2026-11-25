# containerd 1.0 正式发布

> 原文标题：General availability of containerd 1.0 is here!
> 原文链接：https://www.cncf.io/blog/2017/12/05/general-availability-containerd-1-0/
> 发布日期：2017-12-05
> 原文作者：CNCF

---

## 核心要点

- containerd（读作 Con-Tay-Ner-D）达成 1.0 里程碑：从 2016 年 12 月 Docker 宣布把它从核心运行时中拆分出来，到 2017 年 3 月捐赠给 CNCF，仅用一年。
- 1.0 在最初的镜像传输、容器执行与监管、本地存储与网络接口、跨平台能力之上，补齐了完整的存储与分发系统（同时支持 OCI 与 Docker 镜像格式）、健壮的事件系统，以及更精细的 snapshotter 模型。
- snapshotter 接口被收窄的同时仍满足 builder 之类组件的需求，代码量因此减少，长期可维护性提升。
- 数月的 alpha/beta 阶段沉淀出压力测试系统、垃圾回收改进与 shim 内存占用优化等性能工作。
- Kubernetes 已通过 cri-containerd 项目使用 containerd 作为底层运行时；Docker 平台也把它当作关键上游组件，彼时服务数亿终端用户。
- 与 CNCF 生态对齐良好：用 gRPC 暴露 API、以 Prometheus 格式暴露指标，并完整沿用 OCI 运行时规范、镜像格式规范与参考实现 runC，待 OCI 认证开放后会去申请。

## 导读

这是一篇发布公告，回答的问题是「containerd 1.0 到底交付了什么，以及它在容器栈里处于什么位置」。结论不在功能列表本身，而在那个刻意的取舍：把接口做小（尤其是 snapshotter），把能力做完整（镜像分发、事件、跨平台），因为它的目标是被更高层系统嵌入，而不是成为用户直接面对的 CLI。读完你能分清 containerd 与 runC、CRI、Docker 的边界，理解为什么「1.0」对基础设施组件意味着接口冻结而非功能封顶，也能看到 2017 年底 Kubernetes 运行时版图的分岔口。文中所有数字（star、contributor、commit）都是发布当日口径。

---

今天，我们很高兴地宣布：containerd（读作 Con-Tay-Ner-D），一个用于构建容器方案的行业标准运行时，达成了 1.0 里程碑。从去年 12 月 [Docker 宣布](https://blog.docker.com/2016/12/introducing-containerd/)将其核心运行时拆分出来，到 2017 年 3 月[将其捐赠给 CNCF](https://blog.docker.com/2017/03/docker-donates-containerd-to-cncf/)，containerd 项目在过去 12 个月里经历了显著的增长与进展。在 Docker 与 Kubernetes 两个社区中，投入都明显上升，贡献者既有独立开发者，也有 CNCF 会员公司，包括 Docker、Google、NTT、IBM、Microsoft、AWS、ZTE、Huawei 和 ZJU。

同样地，maintainer 们一直在为 containerd 添加关键功能。最初捐赠的 containerd 包含以下方法：

- 传输容器镜像；
- 容器的执行与监管；
- 底层本地存储与网络接口；
- 在 Linux、Windows 及其他平台上工作的能力。

此后又额外完成了：

- 完整的存储与分发系统，同时支持 OCI 与 Docker 镜像格式；
- 健壮的事件系统；
- 更精细的 snapshot 模型，用于管理容器文件系统。

这些改动帮助团队为 snapshotter 构建出更小的接口，同时仍满足 builder 之类组件所提出的需求。它还减少了所需的代码量，让长期维护容易得多。

containerd 1.0 里程碑是在数月的 alpha 与 beta 状态之后达成的，这段过程让团队得以落地许多性能改进：建立压力测试系统、改进垃圾回收、优化 shim 内存占用。

> 💡 **译注**：要理解 containerd 的定位，得先分清这一层的三个角色。runC 是 OCI 运行时规范的参考实现，负责「按配置真正把进程拉起来并管住它」（namespace、cgroup、pivot_root 这些脏活）；containerd 是 runC 之上的常驻守护进程，负责镜像拉取与分发、快照（snapshot）管理、容器生命周期、事件与任务监管，并通过 gRPC 对外提供 API；再往上是 Kubernetes 的 CRI 或 Docker 这样的高层系统。所以「containerd 1.0」的意义在于**接口稳定**：它不面向终端用户敲命令，而是面向 kubelet、Docker daemon 这类嵌入方，一旦 1.0 冻结 API，上层才敢依赖。文中强调 snapshotter 接口收窄、代码量减少，正是这种「把接口做小、把语义做稳」的取舍——一个被嵌入的组件，接口越小越不容易成为别人的负担。

“2017 年，containerd 添加了关键功能，以满足 Docker 这类现代容器平台与 Kubernetes 这类编排系统的需求，”containerd maintainer、Docker 工程师 Michael Crosby 说。“自我们去年 12 月发布公告以来，我们一直在推进项目设计，目标是让它易于嵌入更高层系统，从而提供核心容器能力。我们将继续与社区合作，打造一个轻量却强大的运行时，在新功能与「代码易于支持和维护」的意愿之间取得平衡。”

Kubernetes 已经通过 [cri-containerd 项目](http://blog.kubernetes.io/2017/11/containerd-container-runtime-options-kubernetes.html)使用 containerd，该项目让用户能以 containerd 作为底层运行时来运行 Kubernetes 集群。containerd 也是 Docker 平台的关键上游组件，当时已被数以百万计的终端用户使用。它与其他 CNCF 项目也高度对齐：containerd 用 [gRPC](http://www.grpc.io/) 暴露 API，并以 [Prometheus](https://prometheus.io/) 格式暴露指标。containerd 还完整利用了 Open Container Initiative（OCI）运行时规范、镜像格式规范以及 OCI 参考实现（[runC](https://github.com/opencontainers/runc)），并将在 OCI 认证可用时去申请。

走向 1.0 过程中的关键里程碑包括（原文此处为一张时间线图）：

**containerd 值得注意的事实与数字：**

- 1922 个 GitHub star，401 个 fork
- 108 位贡献者
- 8 位 maintainer，来自独立开发者与会员公司，包括 Docker、Google、IBM、ZTE 和 ZJU
- 2949+ 次提交，26 个 release

**获取方式与资源**

参与 [containerd](https://github.com/docker/containerd/)：

- containerd 入门：
- [Roadmap](https://github.com/docker/containerd/blob/master/ROADMAP.md)
- [Scope 表](https://github.com/docker/containerd#scope)
- [架构文档](https://github.com/docker/containerd/blob/master/design/architecture.md)
- [API](https://github.com/docker/containerd/tree/master/api/)

## 总结

- 「1.0」对基础设施组件而言是接口承诺：containerd 的用户不是终端运维，而是 kubelet、Docker daemon 这类嵌入方，API 冻结比功能完备更有价值。
- 本次补的三块能力恰好是「能被嵌入」的前提：完整的存储与分发（同时吃 OCI 与 Docker 镜像格式）、事件系统（让上层能观察容器生命周期）与 snapshot 模型（把文件系统管理从执行逻辑里剥离）。
- 接口收窄与代码减少是同一件事的两面：把 snapshotter 抽象成更小的接口，既满足 builder 的需求，也让长期维护成本下降——这是运行时类项目最容易被忽视的架构收益。
- 与生态的耦合是刻意的：gRPC 暴露 API、Prometheus 格式暴露指标、OCI 规范加 runC 参考实现，意味着 containerd 不试图自立标准，而是复用既有标准，从而降低被编排系统采纳的门槛。
- 稳定性来自过程而非声明：数月的 alpha/beta 期产出的是压力测试系统、GC 与 shim 内存优化，这类「不出现在 feature list 里」的工作才是 1.0 能站住的真实原因。
