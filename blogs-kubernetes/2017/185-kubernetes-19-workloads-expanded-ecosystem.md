# Kubernetes 1.9：Apps Workloads 正式 GA，生态进一步扩展

> 原文标题：Kubernetes 1.9: Apps Workloads GA and Expanded Ecosystem
> 原文链接：https://kubernetes.io/blog/2017/12/kubernetes-19-workloads-expanded-ecosystem/
> 发布日期：2017-12-15
> 原文作者：Kubernetes v1.9 Release Team

---

## 核心要点

- `apps/v1` Workloads API 在 1.9 正式 GA 并默认启用，把 DaemonSet、Deployment、ReplicaSet、StatefulSet 四类资源收进同一组 API，承诺长期向后兼容。
- Batch Workloads API（Job 与 CronJob）**不在**这次 GA 范围内，走独立的稳定性路径。
- Windows Server 支持进入 beta，这是 Kubernetes 第一次能把 Windows 专用工作负载纳入同一套编排。
- Container Storage Interface（CSI）以 **alpha** 形态引入，让第三方存储厂商不必再往核心代码库里加 in-tree 插件，但 1.9 阶段需显式开启、不建议生产使用。
- 其他：CRD Validation 进入 beta 并默认启用；SIG Node 的硬件加速器（GPU）进入 alpha；CoreDNS 进入 alpha；kube-proxy 的 IPVS 模式进入 beta，为大集群提供更好的扩展性。
- CNCF 的调查数据显示 61% 的组织在评估、83% 已在生产中使用 Kubernetes；Kubernetes 是 GitHub 上讨论最活跃的项目之一，评论超过 75,000 条。

## 导读

这是 2017 年的第四个、也是最后一个版本发布。它的意义不在功能数量，而在于「毕业」——`apps/v1` 的 GA 意味着企业采用者最担心的 API 稳定性问题有了正式承诺，DaemonSet 与 StatefulSet 也借这次机会一起从 beta 毕业。同一版本里，Windows 支持走到 beta、CSI 走到 alpha，分别对应「扩大适用范围」与「把存储插件移出核心代码库」两条长期路线。文章后半部分是常规的发布团队致谢、社区数据与活动信息，能看出 2017 年底 Kubernetes 的增长节奏。读这篇时值得注意的一点是：公告里哪些是 GA、哪些是 beta、哪些只是 alpha，这三档的运维含义完全不同。

---

我们很高兴地宣布 Kubernetes 1.9 发布，这是今年的第四个也是最后一个版本。

今天的发布延续了一贯的演进：功能集越来越丰富、稳定性更扎实、社区贡献更多。作为今年的第四个版本，它也给了我们一个机会回顾关键领域的进展。特别值得注意的是 Apps Workloads API 推进到稳定版——这消除了潜在采用者对「运行关键任务工作负载所需的功能稳定性」的顾虑。另一个重要里程碑是 Windows 支持的 beta 发布，它为许多 Windows 专用应用与工作负载打开了在 Kubernetes 上运行的大门，显著扩展了 Kubernetes 的实现场景与企业就绪度。

## Workloads API 正式 GA

我们很高兴地宣布 [apps/v1 Workloads API](https://kubernetes.io/docs/reference/workloads-18-19/) 正式可用（GA），并且现在默认启用。Apps Workloads API 把 DaemonSet、Deployment、ReplicaSet 和 StatefulSet 这几个 API 归到一起，构成 Kubernetes 中长期运行的无状态与有状态工作负载的基础。注意 Batch Workloads API（Job 与 CronJob）不属于这次工作，它们会有独立的通往 GA 稳定性的路径。

Deployment 与 ReplicaSet 是 Kubernetes 中最常用的两个对象，在经过一年多真实环境使用与反馈后，现在稳定下来了。[SIG Apps](https://github.com/kubernetes/community/tree/master/sig-apps) 把这一过程中的经验应用到了所有四类资源上，使 DaemonSet 与 StatefulSet 也得以一同毕业。v1（GA）这个标识意味着生产级加固与就绪，并附带长期向后兼容的保证。

> 💡 **译注**：为什么 `apps/v1` 的 GA 比多一个功能更重要？因为在 Kubernetes 里 API 版本号是契约：只要资源还是 `apps/v1beta1`，任何一个小版本都可能改变字段含义或默认值，企业就没法把关键业务押在上面。GA 之后，字段语义、默认值与行为都被承诺向后兼容——升级集群时旧 manifest 仍然有效。这也是为什么这次把四类资源一次性收进 `apps/v1`：单独给 Deployment 毕业而让 StatefulSet 停留在 beta，等于告诉用户「有状态负载还不能上生产」，那就失去了打包的意义。

## Windows 支持（beta）

Kubernetes 最初是为 Linux 系统开发的，但随着用户在规模化场景下体会到容器编排的好处，我们看到了让 Kubernetes 运行 Windows 工作负载的需求。支持 Windows Server 的工作大约在 12 个月前正式启动。[SIG-Windows](https://github.com/kubernetes/community/tree/master/sig-windows) 现在已经把这个特性提升到 beta 状态，也就是说我们可以去评估它的[使用方式](https://kubernetes.io/docs/getting-started-guides/windows/)。

## 存储增强

从第一个版本起，Kubernetes 就支持多种持久化数据存储方案，包括常用的 NFS 或 iSCSI，以及对主流公有云与私有云存储方案的原生支持。随着项目与生态成长，可用于 Kubernetes 的存储方案越来越多。然而，为新存储系统添加卷插件一直是个挑战。

Container Storage Interface（CSI）是一项跨行业的标准倡议，目标是降低云原生存储开发的壁垒并保证兼容性。[SIG-Storage](https://github.com/kubernetes/community/tree/master/sig-storage) 与 [CSI 社区](https://github.com/container-storage-interface/community)正在协作，为 Kubernetes 提供一套统一的接口，覆盖存储的置备（provisioning）、挂接（attaching）与挂载（mounting）。

Kubernetes 1.9 引入了 Container Storage Interface（CSI）的 [alpha 实现](https://github.com/kubernetes/features/issues/178)，它会让安装新卷插件变得像部署一个 pod 一样简单，并让第三方存储提供商无需向 Kubernetes 核心代码库添加代码就能开发自己的方案。

由于该特性在 1.9 中还是 alpha，必须显式启用，也不建议用于生产，但它指明了路线图的方向：一个更可扩展、更基于标准的 Kubernetes 存储生态。

## 其他特性

- Custom Resource Definition（CRD）Validation 毕业到 beta 并默认启用，帮助 CRD 作者对非法对象给出清晰、即时的反馈
- SIG Node 的硬件加速器进入 alpha，从而支持 GPU，进而支持机器学习与其他高性能工作负载
- CoreDNS 进入 alpha，使得用标准工具安装 CoreDNS 成为可能
- kube-proxy 的 IPVS 模式进入 beta，为大集群提供更好的扩展性与性能

社区中的每个特别兴趣小组（SIG）都在持续交付各自领域最被需要的用户功能。完整列表请见[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG.md#v190)。

## 可用性

Kubernetes 1.9 可以[从 GitHub 下载](https://github.com/kubernetes/kubernetes/releases/tag/v1.9.0)。想开始用 Kubernetes，可以看这些[交互式教程](https://kubernetes.io/docs/tutorials/kubernetes-basics/)。

## 发布团队

这次发布得益于数百位贡献者的努力，他们贡献了技术与非技术内容。特别感谢由 Google 软件工程师 Anthony Yeh 带领的[发布团队](https://github.com/kubernetes/features/blob/master/release-1.9/release_team.md)。发布团队的 14 位成员协调了发布的方方面面，从文档到测试、验证与功能完备度。

随着 Kubernetes 社区壮大，我们的发布流程已经成为开源软件开发协作的一个绝佳展示。Kubernetes 持续快速获得新用户。这种增长创造了正向反馈循环：更多贡献者提交代码，生态更活跃。

## 项目活跃度

CNCF 启动了一个雄心勃勃的项目，用来可视化投入到这个项目中的海量贡献。[K8s DevStats](https://devstats.k8s.io/) 展示了主要公司贡献者的贡献分布。在整个发布周期里，未关闭的 issue 数量相对稳定，fork 数上升了约 20%，给各项目仓库点 star 的人数也同样上升。Approver 数量比上次发布略有增加，但每年最后一个季度出现放缓是常态。Kubernetes 拥有 75,000 多条评论，仍是 GitHub 上讨论最活跃的项目之一。

## 用户亮点

根据 [CNCF 最新的调查](https://www.cncf.io/blog/2017/12/06/cloud-native-technologies-scaling-production-applications)，61% 的组织在评估 Kubernetes，83% 已在生产中使用它。社区中的用户故事示例包括：

BlaBlaCar 是全球最大的长途拼车社区，连接 22 个国家的 4000 万会员。公司大约有 3,000 个 pod，其中 [1,200 个跑在 Kubernetes 上](https://kubernetes.io/case-studies/blablacar/)，从而为客户带来了更好的网站可用性。

Pokémon GO 是 Niantic 为 iOS 与 Android 设备开发的热门免费位置增强现实游戏，它的应用逻辑跑在由 Kubernetes 驱动的 Google Container Engine 上。这是 Google Container Engine 上[有史以来规模最大的 Kubernetes 部署](https://cloudplatform.googleblog.com/2016/09/bringing-Pokemon-GO-to-life-on-Google-Cloud.html)。

Kubernetes 对你的团队有帮助吗？把[你的故事](https://docs.google.com/a/google.com/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)分享给社区。

## 生态更新

11 月 13 日宣布的 [Certified Kubernetes Conformance Program](https://www.cncf.io/announcement/2017/11/13/cloud-native-computing-foundation-launches-certified-kubernetes-program-32-conformant-distributions-platforms/)确保 Certified Kubernetes™ 产品交付一致性与可移植性。目前已有 32 个认证的 Kubernetes 发行版与平台[可供使用](https://kubernetes.io/partners/#dist)。该认证项目的开发涉及 CNCF 与 Kubernetes 社区其他部分的紧密协作，尤其是 Testing 与 Architecture 两个 SIG。Kubernetes Architecture SIG 是该项目的 API 一致性定义的最终仲裁者。项目还包含强有力的保证：Kubernetes 的商业提供商会持续发布新版本，确保客户能跟上持续开发的快速节奏。

CNCF 还提供[在线培训](https://www.cncf.io/certification/training/)，教授创建与配置真实 Kubernetes 集群所需的技能。

## KubeCon

想看这场最大规模 Kubernetes 聚会的录像，可以访问 2017 年 12 月 6–8 日在 Austin 举办的 [KubeCon + CloudNativeCon](http://events.linuxfoundation.org/events/cloudnativecon-and-kubecon-north-america) 在 [YouTube/CNCF](https://www.youtube.com/channel/UCvqbFHwN-nwalWPjPUKpvTA) 上的视频。这个首屈一指的 Kubernetes 活动将于 2018 年 5 月 2–4 日在哥本哈根回归，内容包括技术演讲、案例研究、开发者深度剖析、沙龙等！[CFP](http://events.linuxfoundation.org/events/kubecon-and-cloudnativecon-europe/program/cfpguide) 将于 2018 年 1 月 12 日截止。

## Webinar

欢迎在 **太平洋时间 1 月 9 日上午 10 点至 11 点**参加 Kubernetes 1.9 发布团队的在线研讨会，了解本次发布的主要特性；他们会现场演示 Windows 与 Docker 支持、存储、准入控制以及 workloads API 方面的亮点。[~~点此注册~~](https://zoom.us/webinar/register/WN_oVjQMwyzQFOmWsfVzDsa2A)。

## 参与进来

参与 Kubernetes 最简单的方式，是加入与你的兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。有什么想向 Kubernetes 社区广播的吗？在我们每周的[社区会议](https://github.com/kubernetes/community/blob/master/communication.md#weekly-meeting)以及下面的渠道发出你的声音。

感谢你一直以来的反馈与支持。

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 布道者可以加入社区门户 [K8sPort](http://k8sport.org/)
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)。

---

## 总结

- **1.9 的关键词是「毕业」而不是「新增」。** `apps/v1` 的 GA 把四类最常用的工作负载资源一次性收进稳定 API，从此升级集群不再需要跟着 API 版本改 manifest——这是企业敢上生产的前提。
- **别把 GA、beta、alpha 混为一谈。** 同一篇文章里，`apps/v1` 是 GA（可承诺兼容）、Windows 支持与 IPVS 是 beta（可试用、行为可能变）、CSI 是 alpha（默认关闭、明确不建议生产）。选型时按这三档区别对待，是最实用的读法。
- **CSI 的意义在于解耦发布节奏。** 在它之前，每接一家存储厂商都要往 Kubernetes 核心代码里加 in-tree 插件，发版节奏被绑定在一起；CSI 把这层关系变成进程外的标准接口，于是「装插件像部署 pod 一样简单」。
- **Batch API 被刻意排除在 GA 之外。** Job 与 CronJob 的语义（重试、并发策略、清理）比长期运行的负载更难稳定，所以宁可让它们单独走一条路径，也不为了整齐而提前宣布 GA。
- **社区数据给出了这个阶段的体量。** 83% 的组织已在生产使用、75,000+ 条评论、32 个认证发行版——这些数字解释了为什么后续版本的重点会从「加特性」转向「稳定性与可扩展性」。
