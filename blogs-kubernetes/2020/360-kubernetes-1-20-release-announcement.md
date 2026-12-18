# Kubernetes 1.20：史上最 rad 的版本

> 原文标题：Kubernetes 1.20: The Raddest Release
> 原文链接：https://kubernetes.io/blog/2020/12/08/kubernetes-1-20-release-announcement/
> 发布日期：2020-12-08
> 原文作者：Kubernetes 1.20 Release Team

---

## 核心要点

- Kubernetes 1.20 共包含 42 项增强：11 项转为 stable、15 项进入 beta、16 项进入 alpha，是相当长一段时间里功能密度最高的版本。
- 发布周期恢复为正常的 11 周（2020-09-25 至 12-09）；本周期有 967 家公司、1335 名个人贡献者参与，其中 44 人完成了自己的第一次 Kubernetes 贡献，覆盖 26 个国家。
- 主题级变更：Volume Snapshot 操作转 GA、`kubectl debug` 转 beta、API Priority and Fairness 默认启用、IPv4/IPv6 双栈重写、PID 限制转 GA、节点优雅关机进入 alpha。
- 两处会被动影响现有集群的变更：dockershim 进入弃用流程（Docker 镜像仍可用，因为镜像遵循 OCI 规范）；exec probe 的 `timeoutSeconds` 缺陷被修复，未显式设置时默认 1 秒。
- `kubectl alpha debug` 已被弃用，并且 `kubectl debug` 作为内置命令会遮蔽同名插件，需要改插件名。

## 导读

这是 Kubernetes 1.20 的官方发布公告，2020 年的第三个也是最后一个版本。它先把 42 项增强按 stable/beta/alpha 分开计数，再逐个介绍六个主题级特性，然后单独点出两项可能打破现有工作负载的变更——dockershim 弃用和 exec probe 超时修复，这两项是升级前必须逐条核对的。公告后半部分是常规栏目：release notes 入口、下载地址、发布团队与 logo 故事、用户案例、项目速度统计、生态与活动动态。读完之后你应该能判断自己的集群升级到 1.20 时，哪些地方需要提前改配置。

---

我们很高兴地宣布 Kubernetes 1.20 发布，这是 2020 年的第三个也是最后一个版本！本次发布包含 42 项增强：11 项增强已转为 stable，15 项增强进入 beta，16 项增强进入 alpha。

在上一轮被延长的发布周期之后，1.20 周期恢复了 11 周的正常节奏。这是相当长一段时间里功能密度最高的版本之一：Kubernetes 的创新周期仍处于上行趋势。本次发布中 alpha 增强的数量多于 stable，说明云原生生态里还有很多东西值得探索。

## 主要主题

### 卷快照操作转 stable

该特性提供了一种标准方式来触发卷快照操作，让用户可以在任何 Kubernetes 环境、任何受支持的存储提供商上，以可移植的方式把快照操作纳入自己的流程。

此外，这些 Kubernetes 快照原语是基础构建块，为 Kubernetes 上开发高级的、企业级的存储管理能力（包括应用级或集群级备份方案）提供了可能。

请注意，要支持快照，Kubernetes 发行方需要打包 Snapshot controller、Snapshot CRD 以及 validation webhook。集群上还必须部署支持快照功能的 CSI driver。

### kubectl debug 转 beta

`kubectl alpha debug` 在 1.20 中转为 beta，成为 `kubectl debug`。该特性让你可以直接在 kubectl 里完成常见的调试工作流。这个版本的 kubectl 支持的排障场景包括：

- 排查启动即崩溃的工作负载：复制一份 Pod，改用不同的容器镜像或命令。
- 排查 distroless 容器：添加一个带调试工具的容器，可以放在 Pod 的新副本里，也可以用 ephemeral container（临时容器是 alpha 特性，默认不启用）。
- 在节点上排查：创建一个运行在宿主 namespace 中、并能访问宿主文件系统的容器。

请注意，作为一个新的内置命令，`kubectl debug` 会优先于任何名为 "debug" 的 kubectl 插件。你需要给受影响的插件改名。

使用 `kubectl alpha debug` 的调用现在已被弃用，并将在后续版本中移除。请更新你的脚本，改用 `kubectl debug`。关于 `kubectl debug` 的更多信息，见[调试运行中的 Pod](https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/)。

### Beta：API 优先级与公平性

API Priority and Fairness（APF）在 1.18 引入，Kubernetes 1.20 现在默认启用它。这让 `kube-apiserver` 可以按优先级对进来的请求分类。

### Alpha 且有更新：IPv4/IPv6

根据用户和社区的反馈，IPv4/IPv6 双栈被重新实现，以支持双栈 Service。这允许把 IPv4 和 IPv6 两种 Service cluster IP 分配给同一个 Service，也允许一个 Service 从单栈迁移到双栈，反之亦然。

### GA：为稳定性限制进程 PID

进程 ID（pids）是 Linux 宿主机上的基础资源。很容易在不触碰任何其他资源上限的情况下达到 task 上限，从而导致宿主机不稳定。

管理员需要一种机制，确保用户 Pod 不会造成 pid 耗尽，进而让宿主守护进程（runtime、kubelet 等）无法运行。此外，还要确保 Pod 之间的 pid 也受限，从而把某个 Pod 对节点上其他工作负载的影响限制住。

在默认启用一年之后，SIG Node 把 PID Limits 的两个特性都转为 GA：`SupportNodePidsLimit`（节点到 Pod 的 PID 隔离）和 `SupportPodPidsLimit`（限制每个 Pod 的 PID 数）。

### Alpha：节点优雅关机

用户和集群管理员都期待 Pod 遵循预期的 Pod 生命周期，包括 Pod 终止。目前，节点关机时 Pod 不会按预期的 Pod 终止生命周期被优雅终止，这可能给某些工作负载带来问题。

`GracefulNodeShutdown` 特性现在进入 Alpha。`GracefulNodeShutdown` 让 kubelet 能够感知节点系统关机，从而在系统关机期间优雅地终止 Pod。

## 重大变更

### 弃用 Dockershim

Dockershim——Docker 的容器运行时接口（CRI）shim——正在被弃用。对 Docker 的支持已弃用，将在未来版本中移除。Docker 构建的镜像会继续在你的集群中工作，所有遵循 CRI 的运行时都能运行它们，因为 Docker 镜像遵循 Open Container Initiative（OCI）镜像规范。

Kubernetes 社区写了一篇关于这次弃用的[详细博客](https://blog.k8s.io/2020/12/02/dont-panic-kubernetes-and-docker/)，并配有[专门的 FAQ 页面](https://blog.k8s.io/2020/12/02/dockershim-faq/)。

> 💡 **译注**：这里要区分「Docker 这个产品」和「dockershim 这段代码」。kubelet 通过 CRI 与运行时通信，而 Docker 本身从未实现 CRI，是 Kubernetes 自己在中间维护了一层 shim 来做适配。维护这层 shim 的成本一直由 Kubernetes 社区承担，而 containerd、CRI-O 等运行时原生实现 CRI，所以把 shim 去掉并不影响「用 Docker 构建的镜像」——镜像格式是 OCI 的，跟运行时解耦。真正会受影响的是那些依赖 Docker 特有行为（例如某些 `docker` CLI 交互、`/var/run/docker.sock` 挂载）的运维脚本。

### Exec probe 超时处理

一个存在已久的、关于 exec probe 超时的缺陷已被修复，这个缺陷可能影响已有的 Pod 定义。在此修复之前，exec probe 不遵守 `timeoutSeconds` 字段：探针会无限期运行，即使超过了配置的截止时间，也要等到返回结果才结束。有了这项变更，如果没有指定值，将应用默认值 `1 秒`；如果某个探针耗时超过一秒，已有的 Pod 定义可能不再够用。本次修复同时引入了一个名为 `ExecProbeTimeout` 的特性门控，让集群运维者可以回到旧行为，但它会在后续版本中被锁定并移除。要回到旧行为，集群运维者应把该特性门控设为 `false`。

关于配置探针的更多细节，请查看更新后的文档[配置探针](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/#configure-probes)。

> 💡 **译注**：这条比 dockershim 更容易踩坑，因为它改变的是「已经写好并且一直能跑」的 Pod 定义的行为。旧行为下 `timeoutSeconds` 对 exec probe 形同虚设，所以很多团队实际上依赖了「探针会一直等到出结果」这个副作用，比如把耗时十几秒的数据库健康检查塞进 exec probe。升级到 1.20 后这类探针会被 1 秒的默认超时打断，表现为 Pod 反复重启。正确做法是显式设置 `timeoutSeconds`，而不是靠 `ExecProbeTimeout=false` 续命——后者只是临时开关。

## 其他更新

### 转为 Stable

- [RuntimeClass](https://github.com/kubernetes/enhancements/issues/585)
- [内置 API 类型的默认值](https://github.com/kubernetes/enhancements/issues/1929)
- [为 Pod 启动增加 liveness probe 的等待期](https://github.com/kubernetes/enhancements/issues/950)
- [在 Windows 上支持 CRI-ContainerD](https://github.com/kubernetes/enhancements/issues/1001)
- [Service 支持 SCTP](https://github.com/kubernetes/enhancements/issues/614)
- [为 Service 和 Endpoint 增加 AppProtocol](https://github.com/kubernetes/enhancements/issues/1507)

### 值得关注的特性更新

- [CronJobs](https://github.com/kubernetes/enhancements/issues/19)

## 发布说明

你可以在 [release notes](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.20.md) 中查看 1.20 发布的完整细节。

## 版本获取

Kubernetes 1.20 已可在 [GitHub 上下载](https://github.com/kubernetes/kubernetes/releases/tag/v1.20.0)。市面上有不少上手 Kubernetes 的好资源：你可以在 Kubernetes 主站的[交互式教程](https://kubernetes.io/docs/tutorials/)里学习，也可以用 [kind](https://kind.sigs.k8s.io) 在本机用 Docker 容器跑一个本地集群。如果你想从零搭一个集群，可以看 Kelsey Hightower 的 [Kubernetes the Hard Way](https://github.com/kelseyhightower/kubernetes-the-hard-way) 教程。

## 发布团队

这次发布得益于一群非常专注的人，他们在世界局势纷繁复杂的时候聚成了一个团队。特别感谢发布负责人 Jeremy Rickard，也感谢发布团队里的其他每一位：你们相互支持，如此努力地把 1.20 交付给社区。

## 发布 logo

[raddest](https://www.dictionary.com/browse/rad)：*形容词*，俚语。极好的；精彩的；酷的：

> Kubernetes 1.20 是有史以来最 rad 的一个版本。

2020 年对很多人来说是艰难的一年，但 Kubernetes 贡献者在这个版本里交付了创纪录数量的增强。这是个了不起的成就，所以发布负责人想带一点轻松的气氛结束这一年，并以一只名叫 Humphrey 的 "rad" 猫，向 [Kubernetes 1.14 - Caturnetes](https://github.com/kubernetes/sig-release/tree/master/releases/release-1.14) 致敬。

Humphrey 是发布负责人的猫，它有一个永久的 [`blep`](https://www.inverse.com/article/42316-why-do-cats-blep-science-explains)。*Rad* 在 1990 年代的美国是相当常见的俚语，激光背景也是。Humphrey 的 1990 年代风格学生照，作为结束这一年的方式挺有意思。希望 Humphrey 和它的 *blep* 能在 2020 年末给你带来一点快乐！

发布 logo 由 [Henry Hsu - @robotdancebattle](https://www.instagram.com/robotdancebattle/) 创作。

## 用户亮点

- Apple 正在遍布世界各地的数据中心里运行数千节点规模的 Kubernetes 集群。观看 [Alena Prokharchyk 的 KubeCon NA 主题演讲](https://youtu.be/Tx8qXC-U3KM)，了解他们的云原生之旅。

## 项目活跃度

[CNCF K8s DevStats 项目](https://k8s.devstats.cncf.io/)汇总了一系列与 Kubernetes 及各子项目活跃度相关的有意思的数据点，从个人贡献到参与贡献的公司数量都在其中。它很好地展示了投入这个生态演进的努力有多深、多广。

在持续 11 周的 v1.20 发布周期中（9 月 25 日至 12 月 9 日），我们看到了来自 [26 个国家](https://k8s.devstats.cncf.io/d/50/countries-stats?orgId=1&from=1601006400000&to=1607576399000&var-period_name=Quarter&var-countries=All&var-repogroup_name=Kubernetes&var-metric=rcommitters&var-cum=countries)的 [967 家公司](https://k8s.devstats.cncf.io/d/9/companies-table?orgId=1&var-period_name=v1.19.0%20-%20now&var-metric=contributions)和 [1335 名个人](https://k8s.devstats.cncf.io/d/66/developer-activity-counts-by-companies?orgId=1&var-period_name=v1.19.0%20-%20now&var-metric=contributions&var-repogroup_name=Kubernetes&var-country_name=All&var-companies=All)的贡献，其中[44 人](https://k8s.devstats.cncf.io/d/52/new-contributors?orgId=1&from=1601006400000&to=1607576399000&var-repogroup_name=Kubernetes)完成了自己的第一次 Kubernetes 贡献。

## 生态动态

- KubeCon 北美站三周前刚刚结束，这是第二个线上举办的此类活动！所有演讲[现在都可以按需观看](https://www.youtube.com/playlist?list=PLj6h78yzYM2Pn8RxfLh2qrXBDftr6Qjut)，还没来得及补课的人可以去看！
- 6 月，Kubernetes 社区成立了一个新的工作组，直接回应当时席卷美国的 Black Lives Matter 抗议。WG Naming 的目标是尽可能彻底地移除 Kubernetes 项目中有害和不清晰的语言，并且要以可移植到其他 CNCF 项目的方式来做。在 [KubeCon 2020 北美站](https://sched.co/eukp)上有一场关于这项工作及其开展方式的很好的入门演讲，而这项工作的初步影响[实际上已经能在 v1.20 发布中看到](https://github.com/kubernetes/enhancements/issues/2067)。
- 今年夏天预告过的 [Certified Kubernetes Security Specialist（CKS）认证](https://www.cncf.io/announcements/2020/11/17/kubernetes-security-specialist-certification-now-available/)，在 KubeCon 北美站期间发布并开放立即预约！沿用 CKA 和 CKAD 的模式，CKS 是基于实操的考试，聚焦以安全为主题的技能与领域。这场考试面向现有的 CKA 持有者，尤其是那些想补齐云工作负载安全基础知识的人（我们都是，对吧？）。

## 活动动态

KubeCon + CloudNativeCon Europe 2021 将于 2021 年 5 月 4 日至 7 日举行！注册将于 1 月 11 日开放。会议更多信息见[这里](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)。请记住，[CFP](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/cfp/) 将于太平洋时间 12 月 13 日周日 23:59 截止！

## 即将举行的发布网络研讨会

请关注今年 1 月即将举行的发布网络研讨会。

## 参与进来

如果你有兴趣为 Kubernetes 社区做贡献，特殊兴趣小组（SIG）是个很好的起点。很多 SIG 可能与你的兴趣相投！如果你有想与社区分享的东西，可以参加每周的社区会议，或使用以下任一渠道：

- 在新的 [Kubernetes Contributor 网站](https://www.kubernetes.dev/)了解如何为 Kubernetes 做贡献
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上加入社区讨论
- 在 [Slack](http://slack.k8s.io/) 上加入社区
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在[博客](https://kubernetes.io/blog/)上了解更多 Kubernetes 的动态
- 了解 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)的更多信息

---

## 总结

- **42 项增强的构成值得记住**：11 stable / 15 beta / 16 alpha。alpha 多于 stable 是这个版本的显著特征，说明当时生态仍在快速扩张，也意味着升级时要对 alpha 特性保持距离——它们默认关闭，且不承诺兼容。
- **升级前先查两处**：一是是否还在用 dockershim（改用 containerd 或 CRI-O），二是是否有 exec probe 依赖「无限期等待」的旧行为（显式设置 `timeoutSeconds`）。这两项都不是新功能，而是会改变现有行为的变更。
- **APF 默认开启意味着限流开始生效**：1.18 引入的 API Priority and Fairness 在 1.20 变成默认，`kube-apiserver` 会按优先级对请求分类排队。大规模集群如果之前没调过 FlowSchema/PriorityLevelConfiguration，升级后应观察 apiserver 的拒绝与排队指标。
- **存储侧的 GA 是「可移植性」的胜利**：Volume Snapshot 转 GA 之后，快照成为所有支持 CSI 快照接口的存储后端上的通用原语，上层备份产品才可能做成跨云方案。
- **发布节奏回到 11 周**：上一轮延长的周期结束后恢复正常节奏，同时贡献者数量创新高，说明流程与规模在当时是匹配的。
