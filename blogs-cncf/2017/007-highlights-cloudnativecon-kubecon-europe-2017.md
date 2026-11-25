# CloudNativeCon + KubeCon Europe 2017 回顾：九个项目、1500 人与柏林的三天

> 原文标题：Highlights from CloudNativeCon + KubeCon Europe 2017
> 原文链接：https://www.cncf.io/blog/2017/04/17/highlights-cloudnativecon-kubecon-europe-2017/
> 发布日期：2017-04-17
> 原文作者：Natasha Woods

---

## 核心要点

- 门票售罄：来自全球的 1500 多名终端用户、核心贡献者与开发者，在柏林连开三天，共 115 场 session、keynote、lightning talk、panel、breakout 与 BoF。
- 会场上方那一圈项目 logo 从 7 个变成 9 个——执行总监 Dan Kohn 在台上揭晓 containerd 与 rkt 两个新项目并加了上去，这是 CNCF 项目组合扩容的现场标记。
- 会期同一周发布的重要公告包括 containerd 与 rkt 加入 CNCF、Dell Technologies 成为白金会员、五家新国际会员、KCAA 考试大纲免费开放、以及 Kubernetes 1.6 发布。
- Kubernetes 1.6 是议程的绝对重心：RBAC、高级调度、存储改进与规模目标被反复讲，多场 keynote 讨论的是「怎么在生产里跑」，而不是「它是什么」。
- 项目侧的两次发布值得单独记：Linkerd 宣布 linkerd-tcp，CoreDNS 发布可配合 proxy middleware 使用的 gRPC server 模块。

## 导读

这是一篇会议回顾，回答的问题是「2017 年 4 月的云原生社区把注意力放在哪里」。结论可以从一个细节读出来：主视觉上项目 logo 的数量——从 7 个到 9 个，containerd 与 rkt 的加入让 CNCF 同时握住了「容器运行时」的两条不同路线；而议程的重心则从项目介绍移到了 Kubernetes 1.6 的生产化细节（RBAC、调度、存储）。读完你能拿到完整的会期公告清单、带视频链接的 keynote 目录，以及两个容易被忽略的项目级发布。原文夹杂大量现场推文与参会推广（派对、早鸟票、奖学金申请截止日），按本仓库约定已剔除，只保留可核验的事实与链接。

---

售罄的 [CloudNativeCon + KubeCon Europe 2017](http://events.linuxfoundation.org/events/cloudnativecon-and-kubecon-europe) 把来自全球的 1500 多名终端用户、核心贡献者与开发者聚到柏林，用三天时间交流云原生知识、最佳实践与经验。

起初高悬在会场上方的是七个项目 logo，随着执行总监 Dan Kohn 揭晓两个最新项目——containerd 与 rkt——logo 增加到九个，并被加进环绕会场的那圈项目标志里。

演讲覆盖 [Kubernetes](http://www.kubernetes.io/)、[Prometheus](http://www.prometheus.io/)、[OpenTracing](http://www.opentracing.io/)、[Fluentd](http://www.fluentd.io/)、[Linkerd](https://linkerd.io/)、[gRPC](http://www.grpc.io/)、[CoreDNS](https://coredns.io/)、[containerd](http://containerd.io/)、[rkt](https://github.com/rkt/rkt) 以及其他云原生技术。115 场 session、keynote、lightning talk、panel、breakout 与 BoF，把许多云原生社区与项目聚到了一起。完整会议录像见[这个 YouTube 频道](https://www.youtube.com/channel/UCvqbFHwN-nwalWPjPUKpvTA)。

> 💡 **译注**：「logo 从七个变成九个」这句轻描淡写的话，其实是理解 2017 年初 CNCF 格局的最短路径。当时被接纳的两个项目代表了容器运行时的**两条对立路线**：containerd 是 Docker 把自身运行时拆出来捐给基金会的中立化产物，走的是「守护进程 + CRI 插件」的路线；rkt 则来自 CoreOS，主张 pod-native、无守护进程、可直接执行 OCI 镜像。两家同时进入 CNCF，意味着基金会不去替生态选边，而是把竞争双方都放进同一个治理框架里——这也解释了为什么 Kubernetes 的 CRI（Container Runtime Interface）在 2017 年变得如此关键：它让 kubelet 不必绑定某一种运行时。回头看，这场「两条路线」的竞争最后以 containerd 成为事实标准、rkt 项目于 2019 年归档收场，但当时会场上呈现的是两个 logo 并列的中立姿态。

**新闻速览**

CloudNativeCon + KubeCon Europe 2017 举办的那一周出现了若干重要公告，包括：

- [containerd 加入 CNCF](https://www.cncf.io/announcement/2017/03/29/containerd-joins-cloud-native-computing-foundation/)
- [Pod 原生的容器引擎项目 rkt 加入 CNCF](https://www.cncf.io/announcement/2017/03/29/cloud-native-computing-foundation-becomes-home-pod-native-container-engine-project-rkt/)
- [Dell Technologies 成为 CNCF 白金会员](https://www.cncf.io/announcement/2017/03/29/cloud-native-computing-foundation-announces-dell-technologies-platinum-member/)
- [CNCF 以五家新国际会员开启柏林活动](https://www.cncf.io/announcement/2017/03/29/cloud-native-computing-foundation-kicks-off-berlin-event-five-new-international-members/)
- [CNCF 免费开放 Kubernetes 认证管理员（KCAA）考试大纲](https://www.cncf.io/announcement/2017/03/29/cloud-native-computing-foundation-makes-kubernetes-certified-administrator-exam-curriculum-freely-available-2/)
- [Kubernetes 1.6 发布](https://kubernetes.io/blog/2017/03/kubernetes-1-6-multi-user-multi-workloads-at-scale/)
- Linkerd 宣布 linkerd-tcp
- CoreDNS 发布一个[可启用 gRPC server 的模块](https://coredns.io/plugins/grpc/)，用于配合 proxy middleware

**Keynote 精选**

来自不同职位、背景与公司的讲者讨论了范围广泛的 Kubernetes 话题，包括会上发布的最新 1.6 更新、容器安全、应用 registry，以及工作负载共置等。Docker 的 Patrick Chanezon 在 keynote 中向听众介绍 containerd；CoreOS 的 Brandon Phillips 则深入讲了 rkt 的历史与未来目标。

另有 keynote 讲者介绍了 containerd、rkt、Prometheus，以及企业级生产、迁移到现代基础设施等话题。keynote 与所有其他 session 的录像见[这里](https://www.youtube.com/channel/UCvqbFHwN-nwalWPjPUKpvTA)。

Kubernetes 相关的重要 keynote 包括：

- [《Kubernetes 1.6 与开源路线图》](https://www.youtube.com/watch?v=OIsCwc7qfTU)——Aparna Sinha，Google 产品管理团队负责人
- [《Red Hat 正在推动 Kubernetes/容器安全向前》](https://www.youtube.com/watch?v=9DliJjhhZuc)——Clayton Coleman，Red Hat 云编排与容器架构师/工程师
- [《Backstage with Kubernetes》](https://www.youtube.com/watch?v=FccAGOZqInk)——Chen Goldberg，Google 容器引擎与 Kubernetes 工程总监
- [《Kubernetes Application Registry：用 CoreOS Quay 轻松部署复杂应用》](https://www.youtube.com/watch?v=lp05rkUJKOY)——Brandon Philips，CoreOS CTO
- [《你的 Philips Hue 灯泡是 Kubernetes 点亮的》](https://www.youtube.com/watch?v=lLBdC40qby4)——Mark van Straten，Q42 高级软件架构师
- [《Kubernetes 对开发者来说仍然很难》](https://www.youtube.com/watch?v=aOQwyN0bTk4)——Michelle Noorali，Deis 软件工程师
- [《扩展 Kubernetes：怎么让 \*Kubernetes\* 的用户基数增长 10 倍？》](https://www.youtube.com/watch?v=4iAYIhD2mKM)——Joe Beda，Heptio CTO
- [《Kubernetes Federation》](https://www.youtube.com/watch?v=kwOvOLnFYck)——Kelsey Hightower，Google

来自终端用户、开发者与贡献者的重要 keynote 包括：

- [Keynote 圆桌：迁移到现代基础设施](https://www.youtube.com/watch?v=Cfg48kS1hz4&index=7&list=PLj6h78yzYM2PAavlbv0iZkod4IVh_iGqV)——由 Deis 软件工程师 Michelle Noorali 主持
- [《containerd 介绍》](https://www.youtube.com/watch?v=9xiMrJOmqb8)——Patrick Chanezon，Docker, Inc. 技术团队成员
- [《rkt 介绍》](https://www.youtube.com/watch?v=JgUEXKTSVXw)——Brandon Philips，CoreOS CTO
- [《构建支撑 AI 未来的基础设施》](https://www.youtube.com/watch?v=v4N3Krzb8Eg)——Vicki Cheung 与 Jonas Schneider，OpenAI 技术团队成员
- [《323 天环游（云原生）世界》](https://www.youtube.com/watch?v=-hYYA1OyfZs)——Andy Randall，Tigera CEO
- [《Prometheus：从柏林到 Bonanza》](https://www.youtube.com/watch?v=uV_sh7_lVw8)——Brian Brazil，Robust Perception CEO
- [《什么是云原生，我为什么要在意？》](https://www.youtube.com/watch?v=TKYAI19OE-c)——Alexis Richardson，Weaveworks CEO、CNCF TOC 主席
- [《企业中的云原生：生产、最佳实践与创新》](https://www.youtube.com/watch?v=2mMnAp8nCoA)——熊英博士，华为云计算首席架构师

**其他亮点**

- 参会者向 Tux's Bookworms 项目捐赠了 25 本书——该项目在全球各站会议收集儿童读物，并捐赠给会场所在社区的儿童。
- CNCF 多样性奖学金（Diversity Scholarship）迎来了 6 位来自世界各地的获奖者。
- 除主议程外还设有 Women Who Brunch、Diversity Coffee Talk 与 5K Run 等社区活动，分别面向女性技术人、开源社区的包容性讨论与柏林城市导览跑。

**致谢**

CloudNativeCon + KubeCon Europe 2017 的举办离不开赞助商、讲者、参会者与组织者的帮助。（原文此处列出 Diamond 与 Platinum 赞助商名单，staging 抓取时仅保留标题、名单未保留。）

---

## 总结

- **看项目 logo 的数量比看议程更能读出格局**：7 → 9 的背后是 containerd 与 rkt 同时入场，CNCF 选择不替运行时路线选边，而是用 CRI 这类抽象层把竞争留在生态内部。
- **Kubernetes 1.6 是这一届的实质内容**：RBAC、高级调度、存储改进与规模目标，说明讨论已经从「能不能用」进到「多租户、多工作负载怎么管」。读这些 keynote 标题时注意，几乎全是生产经验而非特性介绍。
- **公告清单要按「组织」与「技术」分开看**：containerd/rkt 加入、Dell 成为白金会员、五家新国际会员属于治理与商业面；Kubernetes 1.6、linkerd-tcp、CoreDNS 的 gRPC 模块才是技术面。两者混在一起读，容易把社区扩张误当成技术进步。
- **两个项目级发布容易被忽略**：linkerd-tcp 是 Linkerd 向「更轻的 TCP 代理」方向的延伸；CoreDNS 的 gRPC server 模块让 proxy middleware 能把查询转发到 gRPC 后端，是它「DNS 作为多协议入口」定位的又一步。
- **本文原始版本是活动推广载体**：现场推文、照片墙、闭幕派对、下一站 Austin 的报名与 CFP 截止日，都服务于门票与投稿转化。这些内容在本译文中已剔除；保留下来的是可核验的数字、公告与视频链接。
