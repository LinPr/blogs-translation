# Kubernetes 两岁生日快乐：一份回顾

> 原文标题：Happy Second Birthday: A Kubernetes Retrospective
> 原文链接：https://kubernetes.io/blog/2017/07/happy-second-birthday-kubernetes/
> 发布日期：2017-07-28
> 原文作者：Sarah Novotny（Kubernetes 社区项目经理）

---

## 核心要点

- 从 1.0 发布算起两年，Kubernetes 已聚集 2,611 名以上贡献者，最近 12 个月产生 50,685 个 commit。
- 在 GitHub 上的 5,400 万个项目中，Kubernetes 按独立贡献开发者数量进入前 5，PR 与 issue 评论数则居首。
- 2016 年 7 月到 2017 年 7 月，项目走过 v1.3、v1.4、v1.5、v1.6、v1.7 五个版本，并发布了让安装大幅简化的 kubeadm。
- Meetup 组织从一周年的 130 个增长到超过 322 个、104,195 名成员；2017 年 6 月 Kubernetes 在开源项目速度榜上排第 4。
- 采用方覆盖 Box、Comcast、Pearson、GolfNow、eBay、Ancestry.com 等财富 500 强，贡献方包括 CoreOS、Fujitsu、Google、Huawei、Mirantis、Red Hat、Weaveworks、ZTE。
- SIG（特别兴趣小组）是社区的骨架：在项目高速增长期，它承担了培养与分散领导权、推进提案与设计评审的职责。

## 导读

这是 Kubernetes 两周年的社区回顾，作者是社区项目经理 Sarah Novotny。它不讲技术，讲的是一年之内项目跑得多快：版本节奏、贡献者规模、Meetup 数量、企业采用与榜单排名，都被按月串成一条时间线。文中散落着一批可对照的数字（2,611 名贡献者、50,685 个 commit、322 个 Meetup 小组），也在解释一个组织问题——为什么 SIG 结构是高速增长的前提。想理解云原生社区在 2017 年的形态，这篇是第一手材料。

---

和每年 7 月一样，我们很高兴庆祝 Kubernetes 的两岁生日！自 1.0 作为开源项目 GA 发布以来的两年里，[Kubernetes](https://kubernetes.io/docs/whatisk8s/)（缩写 K8s）已经成长为速度最快的云相关项目。项目拥有超过 2,611 名多元背景的贡献者，从独立开发者到全球领先企业；过去 12 个月里产生了 50,685 个 commit。在 GitHub 全部 5,400 万个项目中，Kubernetes 按贡献代码的独立开发者数量排进前 5；它的 [PR 与 issue 评论数](https://www.cncf.io/blog/2017/02/27/measuring-popularity-kubernetes-using-bigquery/)也超过 GitHub 上的任何其他项目。

图 1：Kubernetes [排名](https://www.cncf.io/blog/2017/02/27/measuring-popularity-kubernetes-using-bigquery)

社区的核心是[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG），成员来自不同公司与组织，因对某个具体主题的共同兴趣聚在一起。考虑到 Kubernetes 的增长速度，SIG 帮助培养并分散领导力，同时推进新的提案、设计与发布更新。下面是支撑 Kubernetes 的 SIG 构件：

Kubernetes 也赢得了许多[财富 500 强公司](https://kubernetes.io/case-studies/)的信任，Box、Comcast、Pearson、GolfNow、eBay、Ancestry.com 都已部署，CoreOS、Fujitsu、Google、Huawei、Mirantis、Red Hat、Weaveworks、ZTE 等公司则有贡献。今天，在 Kubernetes 1.0 发布两周年之际，我们回顾过去一年的一些主要成就：

### 2016 年 7 月

- Kubernauts 庆祝 Kubernetes 1.0 发布[一周年](https://kubernetes.io/blog/2016/07/happy-k8sbday-1)，全球举办了 20 场 [#k8sbday](https://twitter.com/search?q=k8sbday&src=typd) 派对
- Kubernetes [v1.3 发布](https://kubernetes.io/blog/2016/07/kubernetes-1-3-bridging-cloud-native-and-enterprise-workloads/)

### 2016 年 9 月

- Kubernetes [v1.4 发布](https://kubernetes.io/blog/2016/09/kubernetes-1-4-making-it-easy-to-run-on-kuberentes-anywhere/)
- [kubeadm](https://kubernetes.io/blog/2016/09/how-we-made-kubernetes-easy-to-install) 发布，这个工具让 Kubernetes 的安装变得大幅简单
- [Pokemon Go](https://www.sdxcentral.com/articles/news/google-dealt-pokemon-go-traffic-50-times-beyond-expectations/2016/09/)——Kubernetes 历史上规模最大的安装之一

### 2016 年 10 月

- 推出 [Kubernetes 服务合作伙伴计划](https://kubernetes.io/blog/2016/10/kubernetes-service-technology-partners-program)，并重新设计了[合作伙伴页面](https://kubernetes.io/partners/)

### 2016 年 11 月

- CloudNativeCon/KubeCon [西雅图](https://www.cncf.io/blog/2016/11/17/cloudnativeconkubecon-2016-wrap/)
- Cloud Native Computing Foundation 与 The Linux Foundation 合作，推出[新的 Kubernetes 认证、培训与托管服务提供商计划](https://www.cncf.io/blog/2016/11/08/cncf-partners-linux-foundation-launch-new-kubernetes-certification-training-managed-service-provider-program/)

### 2016 年 12 月

- Kubernetes [v1.5 发布](https://kubernetes.io/blog/2016/12/kubernetes-1-5-supporting-production-workloads/)

### 2017 年 1 月

- 来自 CloudNativeCon + KubeCon 西雅图的[调查](https://www.cncf.io/blog/2017/01/17/container-management-trends-kubernetes-moves-testing-production/)显示 Kubernetes 部署正在走向成熟

### 2017 年 3 月

- CloudNativeCon/KubeCon [欧洲](https://www.cncf.io/blog/2017/04/17/highlights-cloudnativecon-kubecon-europe-2017/)
- Kubernetes [v1.6 发布](https://kubernetes.io/blog/2017/03/kubernetes-1-6-multi-user-multi-workloads-at-scale)

### 2017 年 4 月

- [Battery 开源软件（BOSS）指数](https://www.battery.com/powered/boss-index-tracking-explosive-growth-open-source-software/)把 Kubernetes 列入最受欢迎的开源软件 100 强，排名第 33

### 2017 年 5 月

- [四个 Kubernetes 相关项目](https://www.cncf.io/blog/2017/05/04/cncf-brings-kubernetes-coredns-opentracing-prometheus-google-summer-code-2017/)被 [Google Summer of Code](https://developers.google.com/open-source/gsoc/)（GSOC）2017 计划接收
- Shutterstock 与 Kubernetes 登上[《华尔街日报》](https://blogs.wsj.com/cio/2017/05/26/shutterstock-ceo-says-new-business-plan-hinged-upon-total-overhaul-of-it/)："平均而言，我们 [Shutterstock] 每天用这套框架向生产环境部署 45 个不同的发布。我们用 Docker、Kubernetes 和 Jenkins 来构建和运行容器、自动化开发流程，"CTO Marty Brodbeck 在谈到公司的 IT 改造与容器化采用时说。

### 2017 年 6 月

- Kubernetes [v1.7 发布](https://kubernetes.io/blog/2017/06/kubernetes-1-7-security-hardening-stateful-application-extensibility-updates)
- 来自 CloudNativeCon + KubeCon 欧洲的[调查](https://www.cncf.io/blog/2017/06/28/survey-shows-kubernetes-leading-orchestration-platform/)显示 Kubernetes 是首选的编排平台
- Kubernetes 在[最活跃的 30 个开源项目](https://www.cncf.io/blog/2017/06/05/30-highest-velocity-open-source-projects/)中排[第 4](https://github.com/cncf/velocity)

图 2：最活跃的 30 个开源项目。来源：<https://github.com/cncf/velocity>

### 2017 年 7 月

- Kubernauts 在全球举办 [#k8sbday](https://twitter.com/search?q=k8sbday&src=typd) 派对，庆祝 Kubernetes 1.0 发布两周年！

在 Kubernetes 1.0 发布一周年时，全世界有 130 个 Kubernetes 相关的 Meetup 组织。今天，这个数字超过 [322 个](http://www.meetup.com/topics/kubernetes/)，共有 104,195 名成员。世界各地的本地 Meetup 都加入了 [#k8sbday](https://twitter.com/search?q=k8sbday&src=typd) 的庆祝！下面是他们庆祝活动的一些照片。希望你能参加 12 月 6–8 日在德州奥斯汀举行的 CloudNativeCon + [KubeCon](http://events.linuxfoundation.org/events/cloudnativecon-and-kubecon-north-america)。

旧金山 K8s 生日派对上的庆祝现场。

北卡罗来纳州 RTP 的庆祝活动，IBM Cloud Platform 副总裁兼 CTO Jason McGee 做了分享。照片由 [@FranklyBriana](https://twitter.com/FranklyBriana) 提供。

Kubernetes 新加坡 Meetup 用一场 GKE 入门分享来庆祝。照片由 [@hunternield](https://twitter.com/hunternield) 提供。

纽约的庆祝活动准备了迷你 k8s 纸杯蛋糕，CNCF 执行总监 Dan Kohn 讲了云原生的历史。照片由 [@arieljatib](https://twitter.com/arieljatib) 与 [@coreos](https://twitter.com/coreos?lang=en) 提供。

魁北克城也做了定制的 k8s 纸杯蛋糕！照片由 [@zig\_max](https://twitter.com/zig_max) 提供。

北京用定制的 k8s 棒棒糖庆祝。照片由 [@maxwell9215](https://twitter.com/maxwell9215) 提供。

*——Sarah Novotny，Kubernetes 社区项目经理*

> 💡 **译注**：文中反复出现的 "velocity"（速度/活跃度）不是代码行数，而是 CNCF 用 GitHub 事件数据算出的一组指标——commit 数、独立作者数、issue/PR 评论数等。它被单独拿出来做榜单，原因是 2017 年前后"哪个开源项目更健康"缺少可比的量化口径，而这类指标能同时反映贡献广度（多少人）与协作强度（讨论多密）。它衡量的是社区吞吐，不是代码质量，别把它读成"项目更好"的证明。

---

## 总结

- **两年的核心数字是规模而非功能。** 2,611 名贡献者、50,685 个年 commit、322 个 Meetup 小组——这些数字说明 Kubernetes 的竞争力在 2017 年已经从"技术方案"转移到"生态与协作网络"。
- **发布节奏是增长的前提。** 一年五个 minor 版本（1.3→1.7），且每版都带可用的生产特性；高频发布反过来吸引了更多贡献者，形成正循环。
- **SIG 结构解决了扩展期的治理问题。** 项目变快时，瓶颈往往不是代码而是决策权集中；按主题划分的 SIG 把领导权分散出去，让提案与设计评审可以并行。
- **企业采用已跨过试验阶段。** GolfNow 成本减半、Shutterstock 日均 45 次生产发布、Ocado 用它搭分布式数据中心，这些是"跑在生产上"的证据，而不再是 POC 故事。
- **排名类指标要看清口径。** BOSS 指数第 33、velocity 榜第 4、独立开发者数前 5，三者统计维度各不相同，混用会得出互相矛盾的结论。
