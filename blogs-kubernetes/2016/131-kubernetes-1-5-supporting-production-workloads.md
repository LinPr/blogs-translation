# Kubernetes 1.5：支撑生产工作负载

> 原文标题：Kubernetes 1.5: Supporting Production Workloads
> 原文链接：https://kubernetes.io/blog/2016/12/kubernetes-1-5-supporting-production-workloads/
> 发布日期：2016-12-13
> 原文作者：Aparna Sinha（Google）

---

## 核心要点

- StatefulSet（原 PetSet）与 PodDisruptionBudget 在 1.5 同时进入 beta：前者给 Pod 稳定身份与每实例存储，后者保证自愿驱逐时可用副本数不低于 SLA。
- 为了绝不出现两个同身份 Pod，node controller 不再对无响应节点强制删除 Pod，改为等 kubelet 回报、管理员删节点、或 DBA 确认后手动强删。
- `kubefed` 以 alpha 形式提供了联邦集群的命令行管理；HA master 脚本（每 zone 至少一个 etcd 与 apiserver）也进了 kube-up。
- CRI（Container Runtime Interface）以 alpha 引入 v1 API，把容器运行时从 kubelet 中抽象出来，用户可按需替换运行时。
- Windows Server 2016 容器进入 alpha，IIS、.NET、ASP.NET 之类应用可以在 Windows 节点上被 Kubernetes 调度。
- 节点一致性测试以容器镜像 `gcr.io/google_containers/node-test:0.2` 形式提供，通过即具备入集群的最低资格。

## 导读

这是 Kubernetes 1.5 的发布公告，主线只有一条：把「能跑生产工作负载」这件事从口号变成一组具体特性。文章先交代三个 beta/alpha 的核心能力——StatefulSet、PodDisruptionBudget、CRI，再补上 kubefed、HA master、Windows 容器、节点一致性测试这些配套项。后半段是社区侧的快照：用户案例（Yahoo! JAPAN、Walmart、Monzo）、生态进展（Azure、VMware Photon、Canonical）、以及三个月内 100+ 新贡献者、5000 次提交的增速。读完后你应当能判断：在 2016 年底这个时间点，把一个有状态服务搬上 Kubernetes 需要接受哪些前提。

---

今天我们宣布 Kubernetes 1.5 发布。这次发布紧跟在 KubeCon/CloudNativeCon 之后——那场大会上，用户聚在一起分享他们如何在 Kubernetes 上运行应用。你们中很多人表达了对「在容器里跑有状态应用」的兴趣，终极目标是让所有应用都跑在 Kubernetes 上。如果你一直在等待在 Kubernetes 上跑分布式数据库，或者在寻找为有状态与无状态应用保住「应用中断 SLO」的办法，这个版本就是答案。

StatefulSet 与 PodDisruptionBudget 双双进入 beta。这两项特性合起来，既让部署与伸缩有状态应用更简单，也让「节点升级」这类集群操作可以在不违反应用中断 SLO 的前提下完成。

整个版本里还有大量易用性改进，从你每天都在用的 `kubectl` 命令行开始。对那些觉得多集群联邦难搭的人，新的命令行工具 `kubefed` 来帮忙了。呼声很高的多 zone 高可用（HA）master 安装脚本也被加进了 kube-up。

你知道 Kubernetes 社区正在支持 Windows 容器吗？如果你有 .NET 开发者，看看这个版本里 Windows 容器相关的工作。这部分还处在早期 alpha 阶段，我们非常希望听到你的反馈。

最后，对 Kubernetes 内部实现感兴趣的人：1.5 引入了 Container Runtime Interface（CRI），它提供了一个内部 API，把容器运行时从 kubelet 中抽象出来。这种解耦让用户可以选择最适合自己需求的运行时。这个版本还引入了容器化的节点一致性测试，用来验证节点软件是否满足加入 Kubernetes 集群的最低要求。

**新增内容**

[**StatefulSet**](https://kubernetes.io/docs/concepts/abstractions/controllers/statefulsets/) beta（原名 PetSet）让那些需要持久身份或每实例存储的工作负载可以在 Kubernetes 上被[创建](https://kubernetes.io/docs/tutorials/stateful-application/basic-stateful-set/#creating-a-statefulset)、[伸缩](https://kubernetes.io/docs/tutorials/stateful-application/basic-stateful-set/#scaling-a-statefulset)、[删除](https://kubernetes.io/docs/tutorials/stateful-application/basic-stateful-set/#deleting-statefulsets)和[修复](https://kubernetes.io/docs/tasks/manage-stateful-set/debugging-a-statefulset/)。你可以用 StatefulSet 简化任何有状态服务的部署，仓库里提供了教程示例。为了确保永远不会出现两个身份相同的 Pod，Kubernetes 的 node controller 不再对无响应的节点强制删除 Pod。它改为等待旧 Pod 被确认死亡，确认方式有几种：kubelet 回报并确认旧 Pod 已终止时自动确认；集群管理员删除该节点时自动确认；或者数据库管理员确认安全后强制删除旧 Pod。现在用户如果试图通过 CLI 强制删除 Pod，会收到警告。对于将从 PetSet 迁移到 StatefulSet 的用户，请遵循升级[指南](https://kubernetes.io/docs/tasks/manage-stateful-set/upgrade-pet-set-to-stateful-set)。

**[PodDisruptionBudget](https://kubernetes.io/docs/admin/disruptions/)** beta 是一个 API 对象，用来指定一组 Pod 在任意时刻必须保持运行的最小副本数或最小百分比。有了 PodDisruptionBudget，应用部署者可以确保「自愿驱逐 Pod」的集群操作永远不会同时干掉太多副本，以致造成数据丢失、服务中断或不可接受的服务降级。在 Kubernetes 1.5 中，`kubectl drain` 命令支持 PodDisruptionBudget，从而可以为了维护活动安全地 drain 节点；不久的将来，节点升级与集群 autoscaler（移除节点时）也会用到它。对于基于 quorum 的应用，这可以用来保证运行中的副本数永远不低于 quorum 所需数量；对于 Web 前端，则可以用来保证承载负载的副本数永远不低于某个百分比。

**[Kubefed](https://kubernetes.io/docs/admin/federation/kubefed.md)** alpha 是一个新的命令行工具，用于帮助管理联邦集群，让部署新的联邦控制面、往已有联邦里增删集群都变得简单。集群联邦的另一项新增是把 [ConfigMaps](https://kubernetes.io/docs/user-guide/federation/configmap.md) alpha、[DaemonSets](https://kubernetes.io/docs/user-guide/federation/daemonsets.md) alpha 和 [deployments](https://kubernetes.io/docs/user-guide/federation/deployment.md) alpha 加入了[联邦 API](https://kubernetes.io/docs/user-guide/federation/index.md)，让你可以从单一端点跨多个集群创建、更新、删除这些对象。

**[HA Masters](https://kubernetes.io/docs/admin/ha-master-gce.md)** alpha 提供了在 GCE 上用 kube-up/kube-down 脚本创建与删除带高可用（复制）master 的集群的能力。它支持部署按 zone 分布的 HA master：每个 zone 至少一个 etcd 副本、至少一个 API server，而 scheduler、controller-manager 这类通过 master 选举工作的组件也跨 zone 分布。

**[Windows server containers](https://kubernetes.io/docs/getting-started-guides/windows/)** alpha 提供了对 Windows Server 2016 节点的初步支持，以及调度 Windows Server Containers 的能力。

**[Container Runtime Interface](https://github.com/kubernetes/kubernetes/blob/release-1.5/docs/devel/container-runtime-interface.md)**（CRI）alpha 引入 v1 CRI API，以支持可插拔的容器运行时；一个实验性的 docker-CRI 集成已经可以测试并收集反馈。

[**Node conformance test**](https://kubernetes.io/docs/admin/node-conformance.md) beta 是一个容器化的测试框架，为节点提供系统验证与功能测试。该测试验证节点是否满足 Kubernetes 的最低要求；通过测试的节点才有资格加入 Kubernetes。节点一致性测试位于 `gcr.io/google_containers/node-test:0.2`，供用户验证节点配置。

这些只是我们今年最后一个版本的部分亮点。完整列表请访问[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG.md#v151)。

> 💡 **译注**：这一版最容易被忽略但影响最深远的是 node controller 的行为变化。以前节点失联后 Pod 会被很快强制删除并在别处重建，这对无状态服务是优点，对有状态服务却是灾难——存储还挂在旧 Pod 上，新 Pod 却带着同一个身份起来了。改成「等确认死亡」之后，可用性让位于正确性，代价是节点故障时该 Pod 的恢复会变慢，这也正是 PodDisruptionBudget 与人工干预流程被同时强调的原因。

**可用性**
Kubernetes 1.5 可以在 GitHub 上[这里](https://github.com/kubernetes/kubernetes/releases/tag/v1.5.1)下载，也可以通过 [get.k8s.io](http://get.k8s.io/) 获取。想开始用 Kubernetes，试试新的[交互式教程](https://kubernetes.io/docs/tutorials/kubernetes-basics/)。别忘了在假期前把 1.5 跑起来试试！

**用户采用**
距离 GA 已经一年半，[Kubernetes 的用户采用](http://kubernetes.io/case-studies/)速度持续超出预期。在生产环境运行 Kubernetes 的组织里，既有全球最大的公司，也有年轻的创业公司，以及介于两者之间的一切。由于 Kubernetes 是开放的、可以在任何地方运行，我们看到了形态各异的平台上的采用：Pokémon Go（Google Cloud）、Ticketmaster（AWS）、SAP（OpenStack）、Box（裸金属），以及上述环境混合搭配的混合环境。以下是几个用户亮点：

- **[Yahoo! JAPAN](https://kubernetes.io/blog/2016/10/kubernetes-and-openstack-at-yahoo-japan)** —— 构建了一条自动化工具链，让从代码推送到部署变得简单，同时还在 Kubernetes 上运行 OpenStack。
- **[Walmart](http://www.techbetter.com/walmart-will-manage-200-distribution-centers-oneops-jenkins-nexus-kubernetes/)** —— 将用 Kubernetes 配合 OneOps 管理其数量惊人的配送中心，帮助团队提升交付速度、系统可用性与资产利用率。
- **[Monzo](https://www.youtube.com/watch?v=YkOY7DgXKyw)** —— 一家打造移动优先银行的欧洲创业公司，用 Kubernetes 支撑其核心平台，该平台需要应对极端的性能与一致性要求。

**Kubernetes 生态**
Kubernetes 生态在快速成长，包括 Microsoft 在 Azure Container Service 中对 Kubernetes 的支持、VMware 在其 Photon Platform 中集成 Kubernetes，以及 Canonical 对 Kubernetes 的商业支持。这还不算已经为 Kubernetes 用户提供商业服务的三十多家[技术和服务合作伙伴](https://kubernetes.io/blog/2016/10/kubernetes-service-technology-partners-program)。

CNCF 最近宣布了 [Kubernetes Managed Service Provider](https://kubernetes.io/blog/2016/11/kubernetes-certification-training-and-managed-service-provider-program)（KMSP）计划，这是一个预先认证的服务商层级，其中的服务商有帮助企业成功采用 Kubernetes 的经验。为进一步推广 Kubernetes 的知识与认知，Linux 基金会将与 CNCF 合作开发并运营 Kubernetes 培训与认证项目——设计的第一门课程是 [Kubernetes Fundamentals](https://training.linuxfoundation.org/linux-courses/system-administration-training/kubernetes-fundamentals)。

**社区动能**
过去三个月里，我们看到一百多位新贡献者加入项目，推送了约 5000 次提交，让核心项目的贡献者总数达到 1000+、提交总数达到 40,000+，创下新的里程碑。这种势头只有靠开放的设计、对新想法的开放态度，以及一个对新人和资深贡献者同样友善的开放社区才可能实现。特别感谢 1.5 的发布团队——Google 的 Saad Ali、Mirantis 的 Davanum Srinivas、CoreOS 的 Caleb Miles，感谢他们把 1.5 带到大家面前。

在线下，社区的身影出现在世界各地众多 Kubernetes 相关的[聚会](https://www.meetup.com/topics/kubernetes/)上。社区的力量与规模在 CloudNativeCon/KubeCon Seattle 拥挤的会场里清晰可见（用户演讲的录像在[这里](https://www.youtube.com/playlist?list=PLj6h78yzYM2PqgIGU1Qmi8nY7dqn9PCr4)）。下一场 [CloudNativeCon + KubeCon 在柏林](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)举行，时间是 2017 年 3 月 29–30 日，记得买票，并在 12 月 16 日 CFP 截止前[提交你的演讲](https://docs.google.com/a/google.com/forms/d/e/1FAIpQLSc0lPQhSuDusPXLKJDTcWrH3DbOuoQlTD0lB4IGUz6NAmcf2g/viewform)。

准备好开始贡献了吗？来我们的每周[社区会议](https://kubernetes.io/community/)发出你的声音。

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 Twitter 关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流

感谢你的贡献与支持！

---

## 总结

- 1.5 的主题是「有状态工作负载能不能上生产」：StatefulSet 给身份与存储，PodDisruptionBudget 给可用性下限，两者互补而非替代。
- 最重要的行为变更是 node controller 不再强制删除失联节点上的 Pod——正确性优先于恢复速度，运维流程需要相应调整。
- CRI 是长期影响最大的一项：把运行时从 kubelet 里抽象出来，才使得后来 runtime 的多样化与更替成为可能。
- kubefed、HA master、Windows 容器、节点一致性测试都属于「把集群当产品运营」的基础设施，而不是应用层特性。
- 判断是否适用时要注意版本时点：这些能力在 2016 年底都是 beta/alpha，其中 Windows 容器、CRI、kubefed 明确标注为 alpha，不适合直接押生产。
- 一句话：这次发布把「Kubernetes 能跑有状态服务」从演示推进到了有明确语义与边界的 beta 阶段。
