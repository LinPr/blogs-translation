# Kubernetes 1.19：把「爪子」上的正能量放大

> 原文标题：Kubernetes 1.19: Accentuate the Paw-sitive
> 原文链接：https://kubernetes.io/blog/2020/08/26/kubernetes-release-1.19-accentuate-the-paw-sitive/
> 发布日期：2020-08-26
> 原文作者：Kubernetes 1.19 Release Team

---

## 核心要点

- Kubernetes 1.19 是 2020 年的第二个版本，也是迄今为止最长的发布周期，历时 **20 周**，共包含 **34 项 enhancement**：10 项进入 stable、15 项处于 beta、9 项处于 alpha。
- 从 1.19 起 **Kubernetes 支持窗口从 9 个月延长到一年**；LTS 工作组的调研显示，窗口延长到 12–14 个月后，停留在受支持版本上的用户比例会从 50–60% 升到 80% 以上。
- Ingress 正式毕业为 `networking.k8s.io/v1`：它在 beta 状态下停留太久，已通过实际使用获得事实上的 GA 地位，社区决定先把现有 API 认定并固化为 V1，再讨论 V2。
- 存储侧新增两个 alpha：**storage capacity tracking**（CSI 驱动上报容量，调度器据此选节点）与 **generic ephemeral volumes**（任意支持动态供给的存储驱动都能当临时卷用，生命周期绑定 Pod）；CSI 卷健康监控也进入 alpha。
- 控制平面开始支持**结构化日志**：klog 新增 `InfoS` / `ErrorS`，可与 `Infof` / `Errorf` 并存，允许渐进式迁移；**kubelet 客户端 TLS 证书轮换**同时毕业为 stable。
- 本周期延长带来了可量化收益：enhancement 冻结前的准备期从 3–4 周延长到 5 周，实现期从 5 周延长到 7 周（多 40% 时间），exception 请求从上一周期的 14 个降到 6 个；4 月到 8 月间共有 **382 家公司、2,464 名个人** 贡献代码，项目累计贡献者超过 49,000 人。

## 导读

这是 Kubernetes 1.19 的发布公告。本周期因为 COVID-19、George Floyd 抗议等事件被拉长到 20 周，发布团队用多出来的时间换取了更少的赶工和更低的疲劳度。功能上最值得关注的三条主线是：支持窗口延长到一年、Ingress 终于 GA、以及存储与日志两个方向的基础能力补齐（容量感知调度、通用临时卷、结构化日志）。文章逐条给出主要特性的动机与实现要点，后面附上完整的毕业/变更清单、发布说明入口、发布团队与社区数据。

---

Kubernetes 1.19 终于来了。这是 2020 年的第二个版本，也是迄今为止最长的发布周期，总共持续了 20 周。它包含 34 项 enhancement：10 项进入 stable，15 项处于 beta，9 项处于 alpha。

由于 COVID-19、George Floyd 抗议，以及我们作为发布团队经历的若干其他全球事件，1.19 的发布与常规发布相当不同。因为这些事件，我们决定调整时间线，给 SIG、工作组和贡献者更多时间把事情做完。多出来的时间也让人可以抽身关注 Kubernetes 项目之外的生活，确保自己的心理状态处在良好位置。

贡献者是 Kubernetes 的心脏，而不是反过来。Kubernetes 的行为准则要求人们彼此善待；尽管世界动荡，我们从社区看到的只有卓越与谦逊。

## 主要主题

### 把 Kubernetes 支持窗口延长到一年

[长期支持（LTS）工作组](https://github.com/kubernetes/community/tree/master/wg-lts#readme)在 2019 年初做的一项调研显示，相当一部分 Kubernetes 最终用户无法在当时的 9 个月支持期内完成升级。

这一点以及调研中的其他反馈表明：如果把补丁支持期延长到 12–14 个月，30% 的用户就能让自己的部署留在受支持的版本上。无论用户使用的是自建发行版还是商业厂商发行版，这个结论似乎都成立。因此，延长支持期会让 80% 以上的用户处在受支持版本上，而不是现在这个 50–60% 的水平。

一年的支持期提供了最终用户似乎想要的缓冲，也更契合人们熟悉的年度规划节奏。

从 Kubernetes 1.19 版本开始，支持窗口将延长到一年。

### 存储容量跟踪

传统上，Kubernetes 调度器基于这样的假设：集群里到处都有额外的持久存储可用，而且容量无限。拓扑约束解决了前半个问题，但直到现在，Pod 调度时仍然没有考虑剩余存储容量可能不足以启动一个新 Pod。[存储容量跟踪（storage capacity tracking）](https://kubernetes.io/docs/concepts/storage/storage-capacity/)是一个新的 alpha 特性，它通过增加一个让 CSI 驱动上报存储容量的 API 来解决这个问题，并在 Kubernetes 调度器为 Pod 选择节点时使用这些信息。这个特性是支持本地卷以及其他容量更受限卷类型动态供给的垫脚石。

#### 通用临时卷

Kubernetes 提供了一些生命周期与 Pod 绑定的卷插件，它们可以用作暂存空间（比如内置的 `emptydir` 卷类型），或用于把一些数据加载进 Pod（比如内置的 `configmap`、`secret` 卷类型，以及「CSI inline volumes」）。新的[通用临时卷（generic ephemeral volumes）](https://kubernetes.io/docs/concepts/storage/ephemeral-volumes/#generic-ephemeral-volumes) alpha 特性允许任何支持动态供给的既有存储驱动被用作临时卷，卷的生命周期绑定到 Pod 上。

它可以用来提供与根磁盘不同的暂存存储，例如持久内存，或该节点上的一块独立本地磁盘。

卷供给的所有 StorageClass 参数都受支持。

PersistentVolumeClaim 支持的所有特性都受支持，例如存储容量跟踪、快照与恢复、卷扩容。

#### CSI 卷健康监控

CSI 健康监控的 alpha 版本随 Kubernetes 1.19 一起发布。这个特性让 CSI 驱动能把底层存储系统里的异常卷状态共享给 Kubernetes，从而可以作为事件上报到 PVC 或 Pod 上。这个特性是朝着由 Kubernetes 以编程方式检测并解决单个卷健康问题迈出的垫脚石。

### Ingress 毕业为 GA

就把 Ingress API 推向 GA 而言，这个 API 本身在 beta 里待得太久，已经通过使用和采纳（用户侧，以及负载均衡器 / Ingress 控制器提供方侧）获得了事实上的 GA 地位。放弃它而不提供完整替代品并不是可行方案。它显然是一个有用的 API，并且覆盖了一组不可忽视的用例。此时更审慎的做法是：把当前 API 声明为社区将以 V1 支持的东西，把它的地位固化下来，同时着手设计 V2 Ingress API，或者一个功能是超集的全新 API。

> 💡 **译注**：为什么 Ingress 要「先把 V1 认下来」而不是直接设计 V2 再一起发？因为 API 的地位不确定本身就是成本。控制器厂商要同时兼容 `extensions/v1beta1`、`networking.k8s.io/v1beta1` 等多个路径，用户不敢删旧字段，文档要写「视集群版本而定」。先宣告 V1 稳定，等于给生态一个可以停止兼容的锚点；而 V2 的诉求（比如更细的路由表达、跨 namespace 引用）不必绑在「现有 API 是否有缺陷」这个争论上——两者解耦之后，反而都能往前走。

### 结构化日志

在 v1.19 之前，Kubernetes 控制平面里的日志无法保证日志消息以及日志中对 Kubernetes 对象的引用具有统一结构。这让日志的解析、处理、存储、查询和分析变得困难，并且在大多数情况下迫使管理员和开发者依赖某种基于正则表达式的临时方案。由于这些问题，任何基于这些日志的分析方案都难以实现和维护。

#### 新的 klog 方法

这个 Kubernetes 版本为 *klog* 库引入了新方法，为格式化日志消息提供了更结构化的接口。每一个既有的格式化日志方法（`Infof`、`Errorf`）现在都有一个对应的结构化方法（`InfoS`、`ErrorS`）。新的日志方法接受日志消息作为第一个参数，以及一组键值对作为可变参数的第二个参数。这个做法允许增量式地采用结构化日志，而不必一次性把**整个** Kubernetes 都转换成新 API。

### kubelet 的客户端 TLS 证书轮换

kubelet 使用私钥和证书向 kube-apiserver 认证自己。这张证书在 kubelet 第一次启动时，通过某种集群外机制提供给它。从 Kubernetes v1.8 起，集群就包含了一个（beta）流程，用来获取初始的 cert/key 对，并在证书临近过期时进行轮换。在 Kubernetes v1.19 中，这个特性毕业为 stable。

在 kubelet 启动序列中，会扫描文件系统以寻找由证书管理器管理的、已有的 cert/key 对。如果有可用的 cert/key，它会被加载。如果没有，kubelet 会检查自己的配置文件里是否有编码过的证书值，或者在 kubeconfig 里是否有文件引用。如果该证书是 bootstrap 证书，它会被用来生成密钥、创建证书签名请求（CSR），并向 API server 请求签发证书。

当过期临近时，证书管理器负责提供正确的证书、生成新的私钥并请求新证书。由于 kubelet 会在启动序列中以及持续地请求签发证书，为了让集群管理可持续，来自 kubelet 的证书签名请求需要被自动批准。

## 其他更新

### 毕业为 Stable

- [Seccomp](https://github.com/kubernetes/enhancements/issues/135)
- [kubelet 客户端 TLS 证书轮换](https://github.com/kubernetes/enhancements/issues/266)
- [限制节点访问 API](https://github.com/kubernetes/enhancements/issues/279)
- [重新设计 Event API](https://github.com/kubernetes/enhancements/issues/383)
- [Ingress 毕业为 V1](https://github.com/kubernetes/enhancements/issues/1453)
- [CertificateSigningRequest API](https://github.com/kubernetes/enhancements/issues/1513)
- [构建不依赖 Docker 的 Kubelet](https://github.com/kubernetes/enhancements/issues/1547)

### 主要变更

- [Node Topology Manager](https://github.com/kubernetes/enhancements/issues/693)
- [新的 Endpoint API](https://github.com/kubernetes/enhancements/issues/752)
- [把 Kubernetes 支持窗口延长到一年](https://github.com/kubernetes/enhancements/issues/1498)

### 其他值得关注的特性

- [运行多个调度配置（Scheduling Profiles）](https://github.com/kubernetes/enhancements/issues/1451)
- [CertificateSigningRequest API](https://github.com/kubernetes/enhancements/issues/1513)
- [不可变的 Secret 与 ConfigMap](https://github.com/kubernetes/enhancements/issues/1412)

## 发布说明

完整的 Kubernetes 1.19 发布细节请查看我们的[发布说明](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.19.md)。

## 可用性

Kubernetes 1.19 可在 [GitHub](https://github.com/kubernetes/kubernetes/releases/tag/v1.19.0) 下载。要开始使用 Kubernetes，可以看看这些[交互式教程](https://kubernetes.io/docs/tutorials/)，或者用 [kind](https://kind.sigs.k8s.io/)（Kubernetes in Docker）以 Docker 容器作为「节点」在本地跑集群。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 轻松安装 1.19。

## 发布团队

本次发布得益于数百位贡献者的努力，他们贡献了技术与非技术内容。特别感谢由 HashiCorp 高级开发者关系工程师 Taylor Dolezal 领导的[发布团队](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.19/release_team.md)。34 位发布团队成员协调了发布的方方面面，从文档到测试、验证和特性完备性。

随着 Kubernetes 社区成长，我们的发布流程成了开源软件开发中协作精神的一次绝佳展示。Kubernetes 继续以飞快的速度获得新用户。这种增长创造了一个正向反馈循环：更多贡献者提交代码，造出更有活力的生态。Kubernetes 至今已有超过 [49,000 名个人贡献者](https://k8s.devstats.cncf.io/d/24/overall-project-statistics?orgId=1)，以及一个 3,000 多人的活跃社区。

## 发布 Logo

是你们所有人启发了这个 Kubernetes 1.19 发布 logo！这次发布更像一场马拉松，也是对一个事实的见证：当世界混乱时，我们仍然可以聚在一起做出难以置信的事。

「Accentuate the Paw-sitive」被选为发布主题，因为它捕捉到了发布团队尽管身处当下世界局势、却仍保持的积极心态。1.19 logo 里画出的角色代表了发布团队里每个人的性格，从丧到欢快，还有更多！

关于设计师：Hannabeth Lagerlof 是一位常驻加州洛杉矶的视觉设计师，在环境设计与平面设计方面有丰富背景。Hannabeth 创作能激发连接感的艺术与用户体验。你可以在 Twitter 上以 @emanate\_design 找到 Hannabeth。

> 💡 **译注**：这个标题是个双关。英文老歌《Accentuate the Positive》劝人「多强调好的一面」，这里把 Positive 换成了 **Paw**-sitive（paw = 动物的爪子），把一个抽象的正能量口号变成带着动物意象的玩笑。Kubernetes 的发布主题历来由发布团队自选，往往反映当时团队的心情或内部玩笑，与版本的技术内容无关——所以「爪子」和 1.19 的存储、日志、Ingress GA 没有任何功能上的关系，不要望文生义。

## 长跑

这次发布在 enhancement 的节奏上也与以往不同。传统上，从征集 enhancement 到「Enhancement 冻结」（该里程碑结束了贡献者可以确认某个特性是否属于本周期的那一阶段）之间有 3–4 周。这个发布周期很特殊，同一个里程碑我们给了五周。延长的时长让贡献者有更多时间规划并决定各自特性的毕业。

贡献者实现特性的里程碑，从通常的五周延长到 7 周。贡献者获得了多 40% 的时间来打磨自己的特性，结果疲劳减少、有更多时间把实现想透。我们还注意到临门一脚式的赶工明显减少。本周期的 exception 请求也更少——6 个，而上一周期是 14 个。

## 用户亮点

- CNCF 把[顶级最终用户奖（Top End User Award）](https://www.cncf.io/announcement/2020/08/20/cloud-native-computing-foundation-grants-zalando-the-top-end-user-award/)授予了 Zalando——欧洲领先的时尚与生活方式在线平台。Zalando 使用了大量 CNCF 项目，并开源了自己多个开发成果。

## 生态更新

- CNCF 刚刚结束了它的第一届虚拟 KubeCon。所有演讲都[可按需观看](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/)，对已注册的任何人开放，现在还不算晚！
- [Certified Kubernetes Security Specialist](https://www.cncf.io/blog/2020/07/15/certified-kubernetes-security-specialist-cks-coming-in-november/)（CKS）将在 11 月推出！CKS 聚焦集群与系统加固、最小化微服务漏洞，以及供应链安全。
- CNCF 发布了第二份[《云原生开发现状》](https://www.cncf.io/blog/2020/08/14/state-of-cloud-native-development/)，显示使用容器与 Serverless 技术的云原生开发者数量在大幅增长。
- [Kubernetes.dev](https://www.kubernetes.dev) 上线了——这是一个面向 Kubernetes 贡献者的网站，把贡献者文档、资源和项目活动信息集中到一个地方。

## 项目速度

[Kubernetes DevStats 仪表盘](https://k8s.devstats.cncf.io/d/12/dashboards?orgId=1)展示了主要公司贡献者的贡献构成，以及一组令人印象深刻的预置报表，涵盖从个人贡献者到 Pull Request 生命周期时长等各类指标。如果你想收集 Kubernetes 与 CNCF 社区的数字、事实和统计，它是最好的起点。

在这个从 4 月持续到 8 月的发布周期中，有 382 家不同的公司、超过 2,464 名个人为 Kubernetes 做出了贡献。[看看 DevStats](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=m&var-repogroup_name=All&from=1585692000000&to=1598392799000)，了解更多关于 Kubernetes 项目与社区整体速度的信息。

## 即将举行的发布网络研讨会

请在 2020 年 9 月 25 日加入 Kubernetes 1.19 发布团队的成员，了解本次发布的主要特性，包括存储容量跟踪、结构化日志、Ingress V1 GA 以及更多内容。在这里注册：<https://www.cncf.io/webinars/kubernetes-1-19/>。

## 参与进来

参与 Kubernetes 最简单的方式，是加入众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）中与你兴趣相符的那一个。有想向 Kubernetes 社区广播的内容？在我们每月的[社区会议](https://github.com/kubernetes/community/tree/master/communication)以及下面的渠道中发出你的声音。感谢你持续不断的反馈与支持。

- 在新的 [Kubernetes 贡献者网站](https://www.kubernetes.dev/)了解如何为 Kubernetes 做贡献
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 参与社区讨论
- 在 [Slack](http://slack.k8s.io/) 加入社区
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)
- 在 [博客](https://kubernetes.io/blog/)上阅读更多 Kubernetes 动态
- 了解更多关于 [Kubernetes 发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)的信息

## 总结

- **时间线本身就是一个信号**：1.19 的 20 周周期说明，在特殊时期「放慢但不延期」是可行的——多给 40% 实现时间后，exception 请求从 14 个降到 6 个，赶工明显减少。
- **支持窗口延长到一年**是最具长期影响的变更：它直接改变企业的升级节奏，让「一年一跳」与年度规划对齐，而不是被 9 个月的窗口推着走。
- **Ingress GA 是「追认」而非「重设计」**：先固化 V1 让生态有锚点，把 V2 的功能诉求解耦出去，这是处理「事实标准已经存在」这类问题的典型手法。
- **存储侧补齐的是调度器的盲区**：容量跟踪让调度器知道「这个节点还剩多少」，通用临时卷让任意支持动态供给的驱动都能当 scratch 用，两者合起来才让本地卷类场景真正可用。
- **结构化日志是渐进式的**：`InfoS` / `ErrorS` 与旧的 `Infof` / `Errorf` 并存，意味着迁移是逐处替换而不是全量重写——这是大型项目里唯一可行的路径。
- **1.19 是「稳定 + 铺垫」的版本**：10 项 GA 收敛了历史欠账，alpha 的容量跟踪、通用临时卷、CSI 健康监控则都在为后续的动态供给与存储可观测性铺路。
