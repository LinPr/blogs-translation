# Kubernetes 1.15：可扩展性与持续改进

> 原文标题：Kubernetes 1.15: Extensibility and Continuous Improvement
> 原文链接：https://kubernetes.io/blog/2019/06/19/kubernetes-1-15-release-announcement/
> 发布日期：2019-06-19
> 原文作者：Kubernetes 1.15 Release Team

---

## 核心要点

- Kubernetes 1.15 共包含 **25 项增强**：2 项进入 stable、13 项 beta、10 项 alpha，是 2019 年的第二个版本。
- 两大主题是**持续改进**（测试覆盖、核心特性稳定性、清理积压）和**可扩展性**（CRD 与 API Machinery），多数增强来自 SIG API Machinery 及其相关领域。
- CRD 进入 **structural schema** 时代：1.15 起每个 schema 都要接受结构校验，非结构化的 schema 会在 CRD 上留下 `NonStructural` condition。
- 四项 CRD 能力同时推进：**Webhook 版本转换（beta）、OpenAPI 发布（beta）、字段裁剪 Pruning（beta）、默认值 Defaulting（alpha）**，其中除 Defaulting 外都只对 structural schema 生效。
- Mutating admission webhook 支持 `reinvocationPolicy: IfNeeded`，让先执行的 webhook 有机会看到后执行 webhook 的改动，但要求 webhook 具备幂等行为。
- kubeadm 的高可用能力升至 **beta**，可直接用 `kubeadm init` / `kubeadm join` 部署 HA 控制平面，并在升级时自动轮换即将过期的证书。

## 导读

这是一份版本发布公告，回答的是「1.15 里有什么值得你现在就关注」。文章的主线不是堆功能清单，而是两条：一是 CRD 从「存任意 JSON」走向「有完整结构、能裁剪、能发布 OpenAPI、能转换版本」，二是 kubeadm 与 CSI 在稳定性上的补课。读完你能判断自己手上的 CRD 是否需要迁到 structural schema、哪些能力必须等 1.16 的 `apiextensions.k8s.io/v1` 才能用，以及 1.15 里哪些 API 已经进入退役倒计时。

---

我们很高兴宣布 Kubernetes 1.15 发布，这是 2019 年的第二个版本！Kubernetes 1.15 包含 25 项增强：2 项进入 stable，13 项处于 beta，10 项处于 alpha。本次发布的主题是：

- 持续改进
  - 项目的可持续性不只是功能。许多 SIG 一直在改进测试覆盖、确保基础设施保持可靠，并致力于核心特性集的稳定性，同时推进现有特性的成熟、清理积压工作。
- 可扩展性
  - 社区一直在要求继续支持可扩展性，因此本周期在 CRD 和 API Machinery 上投入了更多工作。本周期的大部分增强来自 SIG API Machinery 及相关领域。

下面深入看本次发布的关键特性：

## 围绕核心 Kubernetes API 的可扩展性

CustomResourceDefinitions 这批新进展的主题是数据一致性与原生行为。用户不应该察觉到自己在交互的是 CustomResource 还是 Golang 原生资源。我们正大步朝着 CRD GA 以及 admission webhook GA 迈进，二者会落在接下来某个版本中。

沿着这个方向，我们重新思考了 CRD 中基于 OpenAPI 的校验 schema：从 1.15 起，我们会用一项名为「structural schema」的约束检查每个 schema。它基本上强制 CustomResource 中每个字段都具备非多态、完整的类型。未来我们将要求使用 structural schema，尤其是下面列出的所有新特性，并把违规情况记录在 `NonStructural` condition 中。非结构化 schema 在 v1beta1 API group 中暂时仍可继续工作。但任何严肃的 CRD 应用都应在可预见的未来迁移到 structural schema。

关于什么样的 schema 才算结构化，本周晚些时候会在 kubernetes.io 上发布一篇博客详述，当然它也[记录在 Kubernetes 文档中](https://kubernetes.io/docs/tasks/access-kubernetes-api/custom-resources/custom-resource-definitions/#specifying-a-structural-schema)。

![1.15 中所有 CRD 新能力的共同前置是 structural schema：OpenAPI 发布、版本转换、pruning、defaulting 都挂在它上面，非结构化 schema 只是「还能跑」。](/images/posts/kubernetes/288-kubernetes-1-15-release-announcement/01-crd-prereq.svg)

**beta：CustomResourceDefinition Webhook 版本转换**

CustomResourceDefinitions 从 1.14 起就以 beta 形式支持多版本。在 Kubernetes 1.15 中，它们获得了在不同版本之间即时转换的能力，就像用户长期以来对原生资源所习惯的那样。CRD 的转换通过 webhook 实现，由集群管理员部署在集群内。该特性在 Kubernetes 1.15 中升级为 beta，把 CRD 提升到了能承载严肃应用的完全新层次。

**beta：CustomResourceDefinition OpenAPI 发布**

原生类型的 OpenAPI spec 长期由 kube-apiserver 在 `/openapi/v2` 提供，并被若干组件消费，尤其是 kubectl 客户端校验、kubectl explain 以及基于 OpenAPI 的客户端代码生成器。

CRD 的 OpenAPI 发布将在 Kubernetes 1.15 中以 beta 形式提供，同样只针对 structural schema。

**beta：CustomResourceDefinitions Pruning（字段裁剪）**

Pruning 指的是自动移除发送给 Kubernetes API 的对象中未知字段。若某字段未在 OpenAPI 校验 schema 中指定，它就是未知的。这既是数据一致性特性，也是安全相关特性。它强制只有 CRD 开发者指定的数据结构才会被持久化到 etcd。这是原生资源的行为，从 Kubernetes 1.15 的 beta 起，CRD 也将具备。

Pruning 通过在 CustomResourceDefinition 中设置 `spec.preserveUnknownFields: false` 激活。未来 `apiextensions.k8s.io/v1` 版本的 CRD 将强制启用 pruning（可以显式选择退出，但必须明确写出）。

Pruning 要求 CRD 开发者提供完整的 structural 校验 schema，无论是在顶层还是在 CRD 的所有版本上。

**alpha：CustomResourceDefinition Defaulting（默认值）**

CustomResourceDefinitions 获得了默认值支持。默认值通过 OpenAPI 校验 schema 中的 `default` 关键字指定。默认值会在对象中被发送到 API 时对未指定的字段生效，也会在从 etcd 读取时生效。

Defaulting 将在 Kubernetes 1.15 中以 alpha 形式提供，仅针对 structural schema。

**beta：Admission Webhook 重复调用与改进**

对扩展 Kubernetes API 的项目来说，mutating 与 validating admission webhook 正变得越来越主流。此前 mutating webhook 只按字母序被调用一次。先执行的 webhook 无法对链上更晚调用的 webhook 的输出作出反应。在 Kubernetes 1.15 中这一情况改变：

Mutating webhook 可以通过指定 `reinvocationPolicy: IfNeeded`，选择加入至少一次重复调用。如果更晚的 mutating webhook 修改了对象，先前的 webhook 将获得第二次机会。

这要求 webhook 具备类似幂等的行为，才能应对这次重复调用。

我们并不打算再加一轮调用，因此 webhook 作者仍需谨慎对待自己对被准入对象所做的修改。最后，validating webhook 会被调用，以验证承诺的不变量得到满足。

admission webhook 还有其他较小的改动，尤其是 `objectSelector`（用于把带有特定标签的对象排除在准入之外）、以及 webhook server 可使用任意端口（不再只限 443）。

## 集群生命周期的稳定性与易用性改进

让 Kubernetes 的安装、升级和配置更健壮，是本周期 SIG Cluster Lifecycle 的主要关注点（见我们上一次[社区更新](https://docs.google.com/presentation/d/1QUOsQxfEfHlMq4lPjlK2ewQHsr9peEKymDw5_XwZm8Q/edit?usp=sharing)）。1.15 优先处理了裸金属工具链和生产级用户故事（例如高可用场景）中的缺陷修复。

**kubeadm** 这个集群生命周期构建块，持续获得高效引导生产集群所需的功能与稳定性工作。kubeadm 将高可用（HA）能力提升为 beta，允许用户使用熟悉的 `kubeadm init` 和 `kubeadm join` 命令来[配置并部署 HA 控制平面](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/high-availability/)。我们还专门创建了一整套新的测试套件，以确保这些特性长期保持稳定。

1.15 中证书管理变得更健壮，kubeadm 现在会在证书过期前（升级时）无缝轮换你的所有证书。关于如何管理证书，请查阅 [kubeadm 文档](https://kubernetes.io/docs/reference/setup-tools/kubeadm/kubeadm-alpha/)。

kubeadm 配置文件 API 在 1.15 中从 v1beta1 迁移到 v1beta2。

最后，值得庆祝的是 kubeadm 现在[有了自己的 logo](https://github.com/kubernetes/kubeadm/issues/1588)！

## CSI 的持续改进

在 Kubernetes v1.15 中，SIG Storage 继续推进[把 in-tree 卷插件迁移](https://github.com/kubernetes/enhancements/issues/625)到 Container Storage Interface（CSI）。SIG Storage 致力于让 CSI 功能与 in-tree 功能对等，包括 resizing、inline volumes 等。SIG Storage 还在 CSI 中引入了 Kubernetes 存储子系统此前并不存在的新 alpha 功能，例如 volume cloning。

Volume cloning 让用户可以在创建新卷时，把另一个 PVC 指定为 "DataSource"。如果底层存储系统支持该功能，并在其 CSI driver 中实现了 "CLONE\_VOLUME" 能力，那么新卷就会成为源卷的克隆。

**其他值得注意的特性更新**

- Kubernetes 核心支持 go modules
- 持续推进 cloud provider 抽取与代码整理。cloud provider 代码已移至 [kubernetes/legacy-cloud-providers](https://github.com/kubernetes/legacy-cloud-providers)，以便日后更容易移除并供外部消费。
- Kubectl 的 [get 和 describe](https://github.com/kubernetes/enhancements/issues/515) 现在可用于 extensions
- Node 现在支持[第三方监控插件](https://github.com/kubernetes/enhancements/issues/606)。
- 面向调度插件的新 [Scheduling Framework](https://github.com/kubernetes/enhancements/issues/624) 进入 Alpha
- 为不同用例在容器中[触发 hook 命令](https://github.com/kubernetes/enhancements/issues/962)而设计的 ExecutionHook API 进入 Alpha。
- 继续弃用 extensions/v1beta1、apps/v1beta1 和 apps/v1beta2 API；这些扩展将在 1.16 中退役！

完整的显著特性与修复列表，请查阅[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.15.md#kubernetes-v115-release-notes)。

**获取方式**

Kubernetes 1.15 已可[从 GitHub 下载](https://github.com/kubernetes/kubernetes/releases/tag/v1.15.0)。要开始使用 Kubernetes，请看这些[交互式教程](https://kubernetes.io/docs/tutorials/)。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 轻松安装 1.15。

**特性博客系列**

如果你想更深入地探索这些特性，请在本周和下周回来看我们的 Days of Kubernetes 系列，我们将在其中详细讲解以下特性：

- Future of CRDs: Structural Schemas
- Introducing Volume Cloning Alpha for Kubernetes
- Automated High Availability in Kubeadm

**发布团队**

本次发布得以完成，离不开数百位在技术与非技术内容上做出贡献的个人的努力。特别感谢由 Pivotal Software 高级技术项目经理 Claire Laurence 领导的[发布团队](https://git.k8s.io/sig-release/releases/release-1.15/release_team.md)。发布团队的 38 位成员协调了本次发布的诸多方面，从文档到测试、验证以及特性完备性。

随着 Kubernetes 社区的发展，我们的发布流程展示了开源软件开发中令人惊叹的协作。Kubernetes 继续以极快的速度获得新用户。这种增长形成了正向反馈循环：更多贡献者提交代码，创造更有活力的生态。迄今为止 Kubernetes 已拥有超过 [32,000 名个人贡献者](https://k8s.devstats.cncf.io/d/24/overall-project-statistics?orgId=1)，活跃社区超过 66,000 人。

**项目活跃度**

CNCF 持续打磨 DevStats——一个雄心勃勃的项目，用来可视化投入该项目的各类贡献。[K8s DevStats](https://devstats.k8s.io) 展示了主要公司贡献者的贡献构成，以及一整套预配置报表：从个人贡献者到 pull request 生命周期时长，应有尽有。过去一年平均每月有 [379 家不同公司和超过 2,715 名个人](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&from=now-1y&to=now)为 Kubernetes 做贡献。前往[查看 DevStats](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=m&var-repogroup_name=All)，了解更多关于 Kubernetes 项目与社区整体活跃度的信息。

**用户亮点**

成熟的全球性组织正在[在生产中使用 Kubernetes](https://kubernetes.io/case-studies/)，规模巨大。社区最近发布的用户故事包括：

- **China Unicom** 使用 Kubernetes [把资源利用率提升 20-50%](https://kubernetes.io/case-studies/chinaunicom/)，降低 IT 基础设施成本，并把部署时间从数小时缩短到 10-15 分钟。
- **蒙特利尔市** 使用 Kubernetes [把部署从数月缩短到数小时](https://kubernetes.io/case-studies/city-of-montreal/)，并在 8 台机器上运行 200 个应用组件，仅由 5 个人运维 Kubernetes 集群。
- **SLAMTEC** 使用 Kubernetes 及其他 CNCF 项目实现[超过 18 个月的 100% 可用性](https://kubernetes.io/case-studies/slamtec/)，在故障排查与调试上节省 50% 时间，在 CI/CD 工作上节省 30% 时间。
- **ThredUP** 将关键服务的部署时间[平均缩短约 50%](https://kubernetes.io/case-studies/thredup/)，并把部署前置时间压缩到 20 分钟以内。

Kubernetes 是否正在帮助你的团队？把你的故事[分享](https://docs.google.com/a/google.com/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)给社区。

**生态更新**

- Kubernetes 最近在 KubeCon + CloudNativeCon 巴塞罗那站庆祝了[五周年](https://www.cncf.io/blog/2019/06/06/reflections-on-the-fifth-anniversary-of-kubernetes/)
- [Certified Kubernetes Administrator (CKA) 考试](https://www.cncf.io/certification/expert/cka/)已成为 Linux Foundation 迄今为止最受欢迎的认证之一，超过 9,000 人报名，超过 1,700 人通过并获得认证。
- 继成功举办 [KubeCon + CloudNativeCon Europe 2019](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-europe-2019/) 之后，CNCF 宣布其成员已超过 400 家，年同比增长率达 130%。

**KubeCon**

全球最大的 Kubernetes 聚会 KubeCon + CloudNativeCon 将于 2019 年 6 月 24-26 日来到[上海](https://www.lfasiallc.com/events/kubecon-cloudnativecon-china-2019/)（与 Open Source Summit 同场举办），并于 11 月 18-21 日来到[圣迭戈](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-north-america-2019/)。这些大会将包含技术演讲、案例研究、开发者深入探讨、沙龙等！[立即注册](https://www.cncf.io/community/kubecon-cloudnativecon-events/)！

## **网络研讨会**

7 月 23 日太平洋夏令时上午 10 点，加入 Kubernetes 1.15 发布团队成员的分享，了解本次发布的主要特性。在[此处](https://zoom.us/webinar/register/8415609575308/WN_AtjsGjz5TRqOsLrEFTWlJQ)注册。

**参与其中**

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。有想向 Kubernetes 社区广播的内容？欢迎在每周的[社区会议](https://github.com/kubernetes/community/tree/master/communication)以及下列渠道分享你的声音。感谢你持续的反馈与支持。

- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 参与社区讨论
- 在 [Slack](http://slack.k8s.io/) 加入社区
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)

> 💡 **译注**：为什么 structural schema 会成为 1.15 的中心议题？根因在于 CRD 最初「存任意 JSON」的设计：因为 OpenAPI spec 只能描述「必须有什么」，无法穷举「不能有什么」，API server 从来不知道一个 CustomResource 的完整结构，于是只能把收到的 JSON 全量落盘。Pruning、Defaulting、OpenAPI 发布、版本转换这四项能力全都依赖「完整结构」这个前提——没有它，裁剪不知道哪些字段该丢、默认值不知道该往哪填、`kubectl explain` 也生成不出文档。所以 structural schema 不是又一个可选校验，而是后面这些能力的地基，这也是为什么它被要求成为 `apiextensions.k8s.io/v1` 的准入门槛。

## 总结

- **CRD 是本次发布的主战场**：转换（beta）、OpenAPI 发布（beta）、Pruning（beta）、Defaulting（alpha）四个方向同时推进，且都以 structural schema 为前提，迁移宜早不宜迟。
- **适用边界**：`apiextensions.k8s.io/v1beta1` 中的非结构化 CRD 在 1.15 里仍能工作，但所有新特性都用不上；1.16 计划的 `apiextensions.k8s.io/v1` 会把 structural schema 变成硬要求。
- **webhook 的作者要改思路**：`reinvocationPolicy: IfNeeded` 意味着 mutating webhook 可能被调用两次，必须按幂等方式实现，不能假设「我只跑一次」。
- **容易踩的坑**：pruning 一旦开启，schema 里没声明的字段会被真实删掉——包括你用来做透传的 `x-kubernetes-preserve-unknown-fields` 之外的任意字段；上线前务必先在测试集群验证 schema 完整性。
- **退役倒计时**：extensions/v1beta1、apps/v1beta1、apps/v1beta2 将在 1.16 退役，1.15 是最后的迁移窗口。
- **一句话**：1.15 不是加功能的一年，而是给 CRD 建立「数据结构契约」的一年。
