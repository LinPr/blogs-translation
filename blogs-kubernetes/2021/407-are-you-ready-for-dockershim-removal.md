# Dockershim 即将移除，你准备好了吗？

> 原文标题：Dockershim removal is coming. Are you ready?
> 原文链接：https://kubernetes.io/blog/2021/11/12/are-you-ready-for-dockershim-removal/
> 发布日期：2021-11-12
> 原文作者：Sergey Kanzhelev（Google）

---

## 核心要点

- Kubernetes 在 1.20 宣布废弃 dockershim（内置的 Docker Engine 集成），计划在 **1.24** 中从代码库彻底移除，1.24 预计 2022 年 4 月发布。
- 开发或运行 alpha/beta 版本的人时间更紧：dockershim 会在 2021 年 12 月、1.24 开发周期启动时就被移除。
- 官方判断 Docker 与 CRI 运行时之间已具备功能对等，迁移文档、containerd、CRI-O 与 Mirantis 的 `cri-dockerd` 都已是可用路径。
- 当时 dockershim 的使用率依然很高（DataDog 的 Container Report 有公开数字），部分托管厂商到近期才支持其他运行时（尤其 Windows 节点），第三方可观测性与安全 agent 厂商也未全部就绪。
- 调查只问两件事：当前使用的 Kubernetes 版本、预计何时采用 1.24；聚合结果会公开，自由文本由 SIG Node 领导层审阅。

## 导读

这是一篇「提前打招呼」的公告：dockershim 要从 Kubernetes 代码库里删掉了，官方想知道你有没有准备好。文章交代了时间表（1.24 移除、alpha/beta 分支 2021 年 12 月就删）、当前生态的迁移进度（多数用户已顺利切换，但托管厂商与 agent 厂商参差不齐），以及你能走的几条替代路线。它的价值不在技术细节，而在于给出一个明确的 Deadline 与一份自查清单——如果你还在靠 Docker Engine 当运行时，这份公告就是倒计时的起点。

---

### 投票已关闭

此次调查已于 2022 年 1 月 7 日关闭。

去年我们[宣布](https://kubernetes.io/blog/2020/12/08/kubernetes-1-20-release-announcement/#dockershim-deprecation) Kubernetes 的 dockershim 组件（它为 Docker Engine 提供内置集成）已废弃。

*更新：这里有一份 [Dockershim 废弃常见问题](https://kubernetes.io/blog/2020/12/02/dockershim-faq/) 提供更多信息，你也可以通过专门的 [GitHub issue](https://github.com/kubernetes/kubernetes/issues/106917) 讨论这次废弃。*

> 💡 **译注**：为什么非要删掉 dockershim？因为它是 kubelet 里唯一内嵌了具体容器运行时实现的「特例」，所有其他运行时都走 CRI（Container Runtime Interface）这层抽象。保留它意味着 kubelet 每改一次容器生命周期逻辑，都要同时维护两条代码路径——而 Docker 本身也不实现 CRI，中间必须靠 dockershim 这层 shim 转译。删掉它不是讨厌 Docker，而是把「运行时」彻底变成可插拔的接口：containerd 本来就是 Docker 引擎内部用的运行时，换成它通常不改镜像、不改 Dockerfile，只是节点上少了一层 shim。

我们当前的计划是很快把 dockershim 从 Kubernetes 代码库中移除。我们想听听你的反馈：你是否已经为 dockershim 的移除做好了准备，并确保在时间点到来时真的准备就绪。

让 Docker 可以作为 Kubernetes 容器运行时使用的 dockershim 组件正在被废弃，取而代之的是直接使用为 Kubernetes 创建的 [Container Runtime Interface](https://kubernetes.io/blog/2016/12/container-runtime-interface-cri-in-kubernetes/) 的运行时。下图对比了移除前后的调用链：

![移除前 kubelet 经内置的 dockershim 调 dockerd；移除后 kubelet 只对接 CRI，运行时由节点在 containerd、CRI-O 或 cri-dockerd 之间自行选择。](/images/posts/kubernetes/407-are-you-ready-for-dockershim-removal/01-before-after.svg)

许多 Kubernetes 用户已经顺利迁移到了其他容器运行时。但我们看到 dockershim 依然非常流行，你可以在 DataDog 最近发布的 [Container Report](https://www.datadoghq.com/container-report/#8) 里看到一些公开数字。一些 Kubernetes 托管厂商直到最近才启用对其他运行时的支持（尤其是 Windows 节点）。而且我们知道很多第三方工具厂商也还没准备好：[迁移遥测与安全 agent](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/migrating-telemetry-and-security-agents/#telemetry-and-security-agent-vendors)。

此时此刻，我们相信 Docker 与其他运行时之间已经具备功能对等。许多终端用户已经使用我们的[迁移指南](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/)并在这些不同的运行时上跑生产负载。目前记录在案的计划是 dockershim 将在 1.24 版本中移除，该版本预计在明年 4 月左右发布。对于开发或运行 alpha 与 beta 版本的人来说，dockershim 会在 12 月、1.24 发布开发周期启动时就被移除。

留给反馈的时间只剩一个月。我们希望你能告诉我们准备得怎么样。

为了更好地理解对 dockershim 移除的准备情况，我们的调查询问你当前使用的 Kubernetes 版本，以及你预计何时采用 Kubernetes 1.24。所有关于 dockershim 移除准备度的聚合信息都会公开发布。自由形式的意见将由 SIG Node 领导层审阅。如果你想讨论从 dockershim 迁移的任何细节、报告 bug 或采用障碍，可以随时使用 SIG Node 的联系方式之一：<https://github.com/kubernetes/community/tree/master/sig-node#contact>。

Kubernetes 是一个成熟的项目。这次废弃是「摆脱永久 beta 特性、提供更强稳定性与兼容性保证」这一努力的又一步。随着从 dockershim 迁移，你将获得容器运行时特性的更多灵活性与选择，同时你的应用对特定底层技术的依赖也会减少。请花些时间阅读 [dockershim 迁移文档](https://kubernetes.io/docs/tasks/administer-cluster/migrating-from-dockershim/)，并咨询你的 Kubernetes 托管厂商（如果你有的话）有哪些容器运行时选项可用。读一读[容器运行时文档，里面有如何使用 containerd 与 CRI-O 的说明](https://kubernetes.io/docs/setup/production-environment/container-runtimes/#container-runtimes)，这有助于你为升级到 1.24 做好准备。CRI-O、containerd，以及配合 [Mirantis cri-dockerd](https://mirantis.github.io/cri-dockerd/) 使用的 Docker 并不是仅有的容器运行时选项，我们鼓励你去看看 [CNCF 的容器运行时全景图](https://landscape.cncf.io/?group=projects-and-products&view-mode=card#runtime--container-runtime)，也许有更合适你的选择。

谢谢！

---

## 总结

- **这是一个有日期的事实，不是讨论题**：1.24 移除 dockershim 已写入计划，alpha/beta 分支在 2021 年 12 月就会先删——跑预发布版本的环境反而要最早动手。
- **迁移通常不需要改镜像**：containerD、CRI-O 都实现 CRI，镜像构建与 Dockerfile 一般不用变；真正要核查的是照旧直连 `docker` socket 的工具链（监控、日志、安全 agent、节点上的脚本）。
- **Windows 节点是薄弱环节**：文中特别点出部分托管厂商刚刚才支持 Windows 上的其他运行时，Windows 工作负载的团队应该先确认托管平台的支持情况再排期。
- **`cri-dockerd` 是过渡而非终点**：Mirantis 的方案让 Docker 继续能当运行时，适合短期止血；长期仍应迁到原生 CRI 运行时，以免再吃一次「依赖被移除」的亏。
- **一句话概括**：dockershim 的移除是把运行时从「内置集成」改成「可插拔接口」的最后一步，代价是一次不算小的资产盘查。
