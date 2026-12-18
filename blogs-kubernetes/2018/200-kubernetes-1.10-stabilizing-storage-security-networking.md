# Kubernetes 1.10：让存储、安全与网络更稳定

> 原文标题：Kubernetes 1.10: Stabilizing Storage, Security, and Networking
> 原文链接：https://kubernetes.io/blog/2018/03/26/kubernetes-1.10-stabilizing-storage-security-networking/
> 发布日期：2018-03-26

---

## 核心要点

- 1.10 是 2018 年的第一个版本，重点是把三个领域的特性推向稳定：**存储、安全、网络**。
- 存储侧最大的变化是 **CSI 与本地持久卷同时进入 beta**：安装新卷插件变得和部署一个 Pod 一样简单，本地盘则成为 PV 来源，为分布式文件系统和数据库带来更高性能、更低成本。
- 安全侧新增 **external kubectl credential providers（alpha）**：云厂商可以把处理自家 IAM 认证的二进制插件外置，无需改 in-tree 代码。
- 网络侧可以在安装时把 DNS 服务切换为 **CoreDNS（beta）**——它是单可执行文件、单进程，活动部件更少。
- PV 保护机制进入 beta：正在被 Pod 使用的 PVC、已绑定 PVC 的 PV 都不再会被误删，存储对象的删除顺序有了保障。
- 生态数据：GitHub 上 75,000+ 条评论，发布末期 issue 数量仅比初期略高；CNCF 调查显示亚洲受访者中 49% 以上已在生产使用 Kubernetes，另有 49% 正在评估。

## 导读

这是一篇版本发布公告，篇幅不长，但信息密度集中在「哪些特性从 alpha 变成了 beta」以及「这些变化对使用者意味着什么」。三个关键词——存储、安全、网络——对应 CSI、credential provider、CoreDNS 三条主线，其中 CSI 与本地持久卷会在随后的「2 Days of Kubernetes」系列里各用一篇深入展开。文末还给了用户案例（华为、锦江旅行、Haufe、BlackRock）、生态更新（CKAD 认证、user journeys）、KubeCon 与 webinar 信息，可以当作 2018 年春天 Kubernetes 生态的一张快照来读。

---

我们很高兴宣布 Kubernetes 1.10 发布，这是我们在 2018 年的第一个版本！

本次发布继续推进 Kubernetes 的成熟度、可扩展性与可插拔性。这个新版本让 **3 个关键领域**的特性走向稳定，包括存储、安全与网络。本次发布的显著新增内容包括：引入外部 kubectl credential provider（alpha）、可以在安装时把 DNS 服务切换为 CoreDNS（beta），以及容器存储接口（CSI）与持久化本地卷推进到 beta。

下面深入看看本次发布的关键特性：

## 存储 —— CSI 与本地存储进入 beta

对[存储特别兴趣小组（SIG）](https://github.com/kubernetes/community/tree/master/sig-storage)来说，这是一个影响重大的版本，标志着他们在多项特性上的工作告一段落。[容器存储接口](https://github.com/container-storage-interface/spec/blob/master/spec.md)（CSI）的 [Kubernetes 实现](https://github.com/kubernetes/features/issues/178)在本次发布中进入 beta：现在安装新的卷插件就像部署一个 Pod 一样简单。这反过来让第三方存储提供商可以在 Kubernetes 核心代码库之外独立开发自己的方案，延续了 Kubernetes 生态中「可扩展性」这条主线。

[持久化（非共享）本地存储管理](https://github.com/kubernetes/features/issues/121)在本次发布中推进到 beta，使本地挂接（而非网络挂接）的存储可以作为持久卷来源。这意味着分布式文件系统与数据库可以获得更高的性能和更低的成本。

本次发布还包含许多持久卷方面的更新。Kubernetes 可以自动[阻止删除正在被 Pod 使用的 PersistentVolumeClaim](https://github.com/kubernetes/features/issues/498)（beta），并[阻止删除已经绑定到 PersistentVolumeClaim 的 PersistentVolume](https://github.com/kubernetes/features/issues/499)（beta）。这有助于确保存储 API 对象按正确的顺序被删除。

> 💡 **译注**：PV 保护（PV protection）解决的是一个典型的级联删除事故：用户 `kubectl delete pvc` 时，如果 PV 的回收策略是 `Delete`，底层存储卷会连同数据一起消失，而挂载它的 Pod 还在跑。加上 finalizer 之后，删除请求会被挂起，直到确认没有 Pod 在用，才会真正删除——这是「API 对象生命周期」与「实际数据生命周期」解耦的第一步。

## 安全 —— 外部 credential provider（alpha）

已经高度可扩展的 Kubernetes 在 1.10 中获得又一个扩展点：[外部 kubectl credential provider](https://github.com/kubernetes/features/issues/541)（alpha）。云提供商、厂商以及其他平台开发者现在可以发布二进制插件，为特定云厂商的 IAM 服务处理认证，或对接 in-tree 尚不支持的内部认证系统（例如 Active Directory）。这补齐了 1.9 引入的 [Cloud Controller Manager](https://kubernetes.io/docs/tasks/administer-cluster/running-cloud-controller/) 特性。

## 网络 —— 用 CoreDNS 作为 DNS 提供商（beta）

在[安装时](https://kubernetes.io/docs/tasks/administer-cluster/coredns/)把 [DNS 服务](https://github.com/kubernetes/website/pull/7638)切换为 CoreDNS 的能力现已进入 beta。CoreDNS 的活动部件更少：它是一个单一可执行文件、单一进程，并支持更多用例。

社区中的每个特别兴趣小组（SIG）都在持续为自己的专业领域交付呼声最高的增强、修复与功能。完整的 SIG 收录清单请见[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.10.md#110-release-notes)。

## 可用性

Kubernetes 1.10 已可在 [GitHub 下载](https://github.com/kubernetes/kubernetes/releases/tag/v1.10.0)。想开始使用 Kubernetes，可以看看这些[交互式教程](https://kubernetes.io/docs/tutorials/)。

## 两天的特性博客系列

如果你想更深入地探索这些特性，请在下周回来看我们的「2 Days of Kubernetes」系列，我们会详细走读以下特性：

Day 1 - 面向 Kubernetes 的容器存储接口（CSI）进入 Beta
Day 2 - 面向 Kubernetes 的本地持久卷进入 Beta

## 发布团队

本次发布得以完成，靠的是数百位贡献者在技术与非技术内容上的努力。特别感谢由微软 Kubernetes Ambassador Jaice Singer DuMars 带领的[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.10/release_team.md)。发布团队的 10 位成员协调了发布的诸多方面，从文档到测试、验证以及特性完整性。

随着 Kubernetes 社区不断成长，我们的发布流程成为开源软件开发中协作精神的一次精彩展示。Kubernetes 仍在快速获得新用户。这种增长形成了正向反馈循环：更多贡献者提交代码，造就更有活力的生态。

## 项目活跃度

CNCF 一直在持续打磨一个雄心勃勃的项目，用来可视化投入到这个项目中的海量贡献。[K8s DevStats](https://devstats.k8s.io/) 展示了主要公司贡献者的贡献分布，并附有一套令人印象深刻的预置报表，覆盖从个人贡献者到 pull request 生命周期时长的一切内容。得益于自动化程度的提升，发布末期的 issue 数量只比初期略高。这标志着在 issue 可管理性上的一次重大转变。凭借 75,000+ 条评论，Kubernetes 仍然是 GitHub 上讨论最活跃的项目之一。

## 用户亮点

根据[最近一次 CNCF 调查](https://www.cncf.io/blog/2018/03/26/cncf-survey-china/)，亚洲受访者中有超过 49% 在生产中使用 Kubernetes，另有 49% 正在评估将其用于生产。成熟的全球性组织正在[大规模地在生产中使用 Kubernetes](https://kubernetes.io/case-studies/)。社区最近发布的用户故事包括：

1. **Huawei**，全球最大的电信设备制造商，[将其内部 IT 部门的应用迁移到 Kubernetes 上运行](https://kubernetes.io/case-studies/huawei/)。这使全球部署周期从一周缩短到几分钟，应用交付效率提升了十倍。
2. **Jinjiang Travel International**，五大 OTA 与酒店公司之一，使用 Kubernetes 把[软件发布速度](https://www.linux.com/blog/managing-production-systems-kubernetes-chinese-enterprises)从数小时提升到只需几分钟。此外，他们还借助 Kubernetes 提升在线工作负载的可扩展性与可用性。
3. **Haufe Group**，总部位于德国的媒体与软件公司，借助 Kubernetes 把[新版本交付时间](https://kubernetes.io/case-studies/haufegroup/)从数天缩短到半小时。该公司还能在夜间把容量缩减到约一半，节省 30% 的硬件成本。
4. **BlackRock**，全球最大的资产管理公司，使用 Kubernetes 快速推进，从[立项到交付不到 100 天](https://kubernetes.io/case-studies/blackrock/)就构建出一个投资者研究 Web 应用。Kubernetes 是否也在帮助你的团队？[分享你的故事](https://docs.google.com/a/google.com/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)给社区。

## 生态更新

1. CNCF 正在扩展其认证体系，新增 Certified Kubernetes Application Developer 考试。CKAD 考试认证个人为 Kubernetes 设计、构建、配置并暴露云原生应用的能力。CNCF 正在为该新项目寻找 beta 测试者。更多信息见[这里](https://www.cncf.io/blog/2018/03/16/cncf-announces-ckad-exam/)。
2. Kubernetes 文档现已提供[用户旅程](https://k8s.io/docs/home/)：根据读者是谁、想做什么而设计的特定学习路径。对初学者来说，学习 Kubernetes 比以往更容易；更有经验的用户则能找到面向集群管理员与应用开发者的任务旅程。
3. CNCF 还提供[在线培训](https://www.cncf.io/certification/training/)，教授创建与配置真实 Kubernetes 集群所需的技能。

## KubeCon

全球最大的 Kubernetes 聚会 [KubeCon + CloudNativeCon](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-europe-2018/) 将于 2018 年 5 月 2–4 日在哥本哈根举行，包含技术演讲、案例研究、开发者深度解析、沙龙等丰富内容！查看[演讲者日程](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-europe-2018/program/schedule/)，并[立即注册](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-europe-2018/attend/register/)！

## 网络研讨会

4 月 10 日太平洋时间上午 10 点，加入 Kubernetes 1.10 发布团队的成员，了解本次发布的主要特性，包括本地持久卷与容器存储接口（CSI）。在[这里](https://www.cncf.io/event/webinar-kubernetes-1-10/)注册。

## 参与进来

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）之一。有什么想向 Kubernetes 社区广播的？在我们的每周[社区会议](https://github.com/kubernetes/community/blob/master/communication.md#weekly-meeting)上，以及通过下面的渠道发声。

感谢你持续不断的反馈与支持。

1. 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
2. 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)
3. 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
4. 在 [Slack](http://slack.k8s.io/) 上与社区交流
5. 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)。

## 总结

1. **1.10 是一次「收口」式发布**：三条主线（CSI、本地持久卷、CoreDNS）都是从 alpha 走向 beta，而不是引入新范式。判断一个集群能否升级，关键看这些 beta 特性的行为变化，而非新增功能。
2. **CSI 进 beta 的真正意义在生态侧**：卷插件从「随 Kubernetes 一起编译发布」变成「可以像 Pod 一样部署」，从此存储厂商的发版节奏与 Kubernetes 解耦。
3. **本地持久卷补上了性能短板**：本地盘不是网络存储，延迟与吞吐都好，代价是丢失了「卷可以漂移到任意节点」这一假设，因此必须与调度器配合（后来的 volume topology 就是这个方向的延续）。
4. **两处 PV 保护属于「用 finalizer 换安全」**：删除不再立即生效，运维脚本若假设删除是同步的，需要相应调整。
5. **外部 credential provider 把认证逻辑移出核心**：与 1.9 的 Cloud Controller Manager 是同一思路——把云厂商相关的实现从 in-tree 挪到 out-of-tree。
