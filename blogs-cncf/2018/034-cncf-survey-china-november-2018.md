# CNCF 调查：自 2018 年 3 月以来，亚洲云使用率增长 135%

> 原文标题：CNCF Survey: Cloud usage in Asia has grown 135% since March 2018
> 原文链接：https://www.cncf.io/blog/2018/11/13/cncf-survey-china-november-2018/
> 发布日期：2018-11-13
> 原文作者：Kaitlyn Barnard

---

## 核心要点

- 亚洲公有云与私有云使用率自 2018 年 3 月以来上升 135%，同期本地部署（on-premise）下降 48%，回答者是 300 位中文问卷受访者（上一轮 187 位）。
- 容器管理工具几乎全线增长：商业现成方案（COTS）整体 +58%，自研方案（Shell Scripts、CAPS）+690%，Kubernetes 仅 +11%——说明增量主要流向「非 Kubernetes」工具，尤其是自研脚本。
- 生产集群规模在变大：跑 1–5 个生产集群的组织减少 37%，跑 11–50 个的增加 154%，而最大比重（29%）仍是 6–10 个。
- Serverless 采用率从 25% 翻到 50%，其中 29% 用可安装软件、21% 用托管平台；可安装侧 Apache OpenWhisk 以 11% 领先，托管侧 AWS Lambda 以 11% 领先。
- 最大障碍是「缺乏培训」（46%），其次是「难以选择编排方案」（30%）、复杂度（28%）、厂商支持（28%）、监控（25%）。
- 与北美/欧洲相比，亚洲更看重可用性（47%）与开发效率（45%），更不看重部署速度（38% vs 英文版 50%）。

## 导读

这篇是 CNCF 第二次用中文做的半年度云原生采用调查，回答的问题是「亚洲（主要是中国）的云原生落地与欧美差在哪」。结论不是「亚洲更落后」，而是「路径不同」：亚洲从本地部署快速迁向云，同时大量保留自研的 Shell 脚本与 CAPS 类土办法，而欧美早已收敛到 Kubernetes 这类商业现成方案；亚洲跑 Kubernetes 的第一大环境是阿里云（38%），且华为云、百度云、腾讯云首次进入榜单。读完你能拿到 2018 年亚洲云原生的一手分布数据，也会看清这类调查最容易误读的地方——百分比是「受访者占比」的同比变化，不是市场规模的增长。

---

CNCF 的半年一度调查为社区把脉，用来更好地理解云原生技术的采用情况。这是 CNCF 第二次用普通话开展云原生调查，目的是更准确地衡量亚洲公司如何采用开源与云原生技术。[上一轮普通话调查](https://www.cncf.io/blog/2018/03/26/cncf-survey-china/)发布于 2018 年 3 月。本文还会与 2018 年 8 月最新的北美/欧洲[同题调查](https://www.cncf.io/blog/2018/08/29/cncf-survey-use-of-cloud-native-technologies-in-production-has-grown-over-200-percent/)做对比。

## 关键结论

- 自 2018 年 3 月以来，亚洲公有云与私有云的使用率增长 135%，而本地部署下降 48%。
- 亚洲几乎所有容器管理工具的使用率都在增长：商业现成解决方案整体增长 58%，自研方案增长 690%，Kubernetes 增长 11%。
- 生产环境中的 Kubernetes 集群数量在增加。运行 1–5 个生产集群的亚洲组织减少 37%，而运行 11–50 个集群的受访者增加 154%。
- 亚洲的 Serverless 技术使用率飙升 100%：29% 的受访者使用可安装软件，21% 使用托管平台。

中文版问卷收到 300 份回答，其中 83% 来自亚洲；作为对比，2018 年 3 月的调查有 187 位受访者。

CNCF 在中国、日本与韩国共有 [42 家会员](https://www.cncf.io/about/members/)，其中 4 家白金会员：阿里云、富士通、华为与京东。其中一些会员同时也是终端用户：

- 京东是第一家进入《财富》全球 500 强的中国互联网公司，它[从 OpenStack 迁移到 Kubernetes](https://kubernetes.io/blog/2017/02/inside-jd-com-shift-to-kubernetes-from-openstack/)，资源利用率提升 30%。
- 华为是全球最大的电信设备制造商，[迁移到云原生后削减了 20%–30% 的运营开支](https://kubernetes.io/case-studies/huawei/)。
- 雅虎日本被《福布斯》评为 2018 年全球最具创新力的公司之一，它用 Kubernetes [实现了生产部署自动化](https://kubernetes.io/blog/2016/10/kubernetes-and-openstack-at-yahoo-japan/)。
- 中国移动是中国最大的运营商之一，它用容器替代虚拟机在平台上运行各类应用，并[借助 Kubernetes 提升资源利用率](https://www.zdnet.com/article/nokia-nuage-networks-vsp-chosen-for-china-mobile-cloud-infrastructure/)。

> 💡 **译注**：读这类调查最容易犯的错，是把「百分比的同比变化」当成「绝对量增长」。这里的「135%」指的是「使用云（公有或私有）的受访者占比」相比上一轮的变化幅度，分母是两轮不同的样本（187 人 → 300 人），且问卷是自愿填答、通过社区渠道分发，样本并不代表总体。真正稳的用法是看**方向与排序**（云升、本地降；自研工具仍占主流；培训缺口最大），而不是把某个小数当基准值引用。另一个坑是「涨幅」的基数效应：CAPS 从 1% 涨到 13% 是 12 倍，但绝对占比依然很低；反过来 Kubernetes 只涨 11%，是因为它的基数已经很高。

## 容器的增长

容器在开发周期的所有阶段都变得越来越普遍。用于测试的容器使用率显著上升，从 2018 年 3 月的 24% 升到 42%，另有 27% 的受访者表示未来有此计划。用于概念验证（PoC）的容器使用率也在上升（从 8% 到 14%）。

随着容器在开发各阶段普及，容器管理工具的使用也在增长。自 2018 年 3 月以来，几乎所有容器管理工具的使用率都出现了显著上升。

自 2018 年 3 月以来，Kubernetes 的使用率增长 11%。其它工具同样在增长：

- Amazon ECS：从 13% 升至 22%
- CAPS：从 1% 升至 13%
- Cloud Foundry：从 1% 升至 20%
- Docker Swarm：从 16% 升至 27%
- Shell Scripts：从 5% 升至 14%

还有两个工具在 2018 年 3 月的调查中未被提及：16% 的受访者使用 Mesos 做容器管理，另有 8% 使用 Nomad。

商业现成解决方案（Kubernetes、Docker Swarm、Mesos 等）整体增长 58%，而自研管理方案（Shell Scripts 与 CAPS）增长 690%——这说明自研方案在亚洲依然广受欢迎，而北美与欧洲市场已经放弃这类做法，转向 COTS 方案。

## 云与本地部署

本地部署方案在北美与欧洲市场被广泛使用（64%），但这一数字在亚洲市场似乎在下降。本轮调查中只有 31% 的受访者表示使用本地部署，而 2018 年 3 月是 60%。云的使用在增长：43% 的受访者使用私有云（从 24% 上升），51% 使用公有云（从 16% 上升）。

## Kubernetes

至于 Kubernetes 跑在哪里，阿里云仍居第一，38% 的受访者表示使用，但低于 2018 年 3 月的 52%。紧随其后的是 AWS，24% 的受访者提到使用，略低于此前的 26%。

此前未被报告、正在抢占份额的新环境包括：华为云（13%）、VMware（6%）、百度云（21%）、腾讯云（7%）、IBM Cloud（8%）与 Packet（5%）。

本地部署的下滑在这些回答里同样明显：24% 的受访者表示在本地运行 Kubernetes，而 2018 年 3 月是 38%。OpenStack 的使用率也大幅下降，从 2018 年 3 月的 26% 降到 9%。

对于运行 Kubernetes 的组织，生产集群数量也在增加。运行 1–5 个生产集群的受访者减少 37%，而运行 11–50 个集群的受访者增加 154%。不过，受访者最普遍的规模仍是 6–10 个生产集群，29% 的人选择了这一项（译注：原文此处写作「6–10 production containers」，按上下文应为 clusters）。

我们还询问了受访者用哪些工具来管理应用的各个方面：

**打包（Packaging）**

打包 Kubernetes 应用最流行的方式是托管式 Kubernetes 服务（37%），其次是 Ksonnet（27%）与 Helm（24%）。

**自动伸缩（Autoscaling）**

受访者主要对任务与队列处理类应用（44%）以及 Java 应用（44%）使用自动伸缩，其次是无状态应用（33%）与有状态数据库（29%）。

受访者不使用 Kubernetes 自动伸缩能力的主要原因有三个：他们用了第三方自动伸缩方案（32%）、不知道这些能力存在（30%）、或者已经自建了自动伸缩方案（26%）。

**Ingress 提供方**

受访者报告的 Kubernetes Ingress 提供方前三名是 F5（36%）、nginx（34%）与 GCP（22%）。

**对外暴露集群外部服务**

最流行的方式是 Load-Balancer Service（43%）、与第三方负载均衡器集成（37%）以及 L7 Ingress（35%）。

**在组织内用多团队隔离 Kubernetes**

受访者用命名空间（49%）、独立集群（42%）与仅靠标签（34%）来隔离组织内的多个团队。

**隔离 Kubernetes 应用**

受访者主要用独立集群（45%）、命名空间（46%）与仅靠标签（33%）来隔离 Kubernetes 应用。

## 云原生项目

云原生项目在生产中带来什么收益？受访者列出的前四个理由是：

- 提升可用性（47%）
- 提升可扩展性（46%）
- 云可移植性（45%）
- 提升开发者生产力（45%）

与北美及欧洲市场相比，可用性提升与开发者生产力在亚洲市场更重要，而更快的部署时间没那么重要（仅 38% 提到，英文版调查中为 50%）。

至于正在生产中使用与正在评估的云原生项目：

自 2018 年 3 月以来，许多云原生项目的生产使用率有所增长。生产使用率涨幅最大的项目是：gRPC（22%，从 13% 上升）、Fluentd（11%，从 7% 上升）、Linkerd（11%，从 7% 上升）、OpenTracing（27%，从 20% 上升）。

正在评估云原生项目的受访者数量也在增长：gRPC（20%，从 11% 上升）、OpenTracing（27%，从 18% 上升）、Zipkin（12%，从 9% 上升）。

## 前方的挑战

随着云原生技术被持续采用、尤其是在生产环境中，仍有挑战需要解决。受访者面临的最大挑战是：

- 缺乏培训（46%）
- 难以选择合适的编排方案（30%）
- 复杂度（28%）
- 寻找厂商支持（28%）
- 监控（25%）

一个有意思的现象是，自 2018 年 3 月上一轮调查以来，许多挑战都显著下降了，因为针对这些问题补充了更多资源。而新出现的一项挑战是「缺乏培训」。过去一年 CNCF 在 [Kubernetes 培训](https://www.cncf.io/certification/training/)上投入很大，包括面向 [Kubernetes 管理员](https://www.cncf.io/certification/cka/)与[应用开发者](https://www.cncf.io/certification/ckad/)的课程与认证，但我们仍在积极推动课程与认证的翻译版本在亚洲更易获取。CNCF 也在与全球的 [Kubernetes 培训伙伴](https://www.cncf.io/certification/training/)网络合作扩展这些资源，并通过 [Kubernetes 认证服务提供商](https://www.cncf.io/certification/kcsp/)帮助那些在云原生旅程中面对复杂度的组织。

## Serverless

Serverless 技术的使用率大幅上升：50% 的组织在使用，而 2018 年 3 月是 25%。在这 50% 里，29% 使用可安装软件，21% 使用托管平台。另有 17% 计划在未来 12–18 个月内采用。

在可安装的 Serverless 平台中，Apache OpenWhisk 最受欢迎，11% 的受访者表示使用；其次是 Dispatch（6%）、FN（5%），OpenFaaS、Kubeless 与 Fission 并列 4%。

在托管式 Serverless 平台中，AWS Lambda 最受欢迎，11% 的受访者表示使用；其次是 Azure Functions（8%），阿里云函数计算、Google Cloud Functions 与 Cloudflare Functions 并列 7%。

亚洲的 Serverless 使用率高于北美与欧洲市场（那里 38% 的组织使用 Serverless）。在北美与欧洲，托管平台（32%）远比可安装软件（6%）受欢迎，而在亚洲这两种方式的使用更均衡。亚洲使用的方案种类也更多样，而 AWS Lambda 与 Kubeless 在北美与欧洲是明显的领先者。

回到 CNCF 项目，一小部分受访者正在评估 [CloudEvents](https://cloudevents.io/)（3%）或已在生产中使用（2%）。CloudEvents 由 [CNCF Serverless 工作组](https://github.com/cncf/wg-serverless)推动，目标是制定一份以通用方式描述事件数据的规范。

## 云原生在中国持续增长

随着云原生在中国的持续发展，了解这些技术的方式变得越来越重要。以下是受访者学习云原生技术的主要途径：

**文档**

50% 的受访者通过文档学习。每个 CNCF 项目都在自己的网站上维护着大量文档，可以在[这里](https://www.cncf.io/projects/)找到。尤其是 Kubernetes，当时正在推进文档与网站的日语、韩语、挪威语与中文等多语言翻译。

**技术播客**

48% 的受访者通过技术播客学习。可学的云原生播客不少，例如 Google 的 [Kubernetes Podcast](https://kubernetespodcast.com/) 与 Red Hat 的 [PodCTL](https://www.openshift.com/blog/search-results?term=podctl)。

**技术网络研讨会**

29% 的受访者通过技术网络研讨会学习。CNCF 每周二太平洋时间 10:00–11:00 举办网络研讨会系列，可以查看[即将开始的日程](https://www.cncf.io/events/?tribe_paged=1&tribe_event_display=list&tribe-bar-search=webinar)，也可以回看[往期研讨会](https://www.cncf.io/community/recorded-events/)的录像与幻灯片。

**商业案例研究**

27% 的受访者通过商业案例研究学习。CNCF 收集了一批[终端用户案例](https://www.cncf.io/people/end-user-community/)，Kubernetes 也维护着一份详尽的 [Kubernetes 用户案例列表](https://kubernetes.io/case-studies/)。

感谢每一位参与调查的人。

往期调查结果可以在这里查看：

- [2018 年 8 月：生产环境中云原生技术的使用增长超过 200%](https://www.cncf.io/blog/2018/08/29/cncf-survey-use-of-cloud-native-technologies-in-production-has-grown-over-200-percent/)
- [2018 年 3 月：中国正在走向云原生](https://www.cncf.io/blog/2018/03/26/cncf-survey-china/)
- [2017 年 12 月：云原生技术正在支撑生产应用规模化](https://www.cncf.io/blog/2017/12/06/cloud-native-technologies-scaling-production-applications/)
- [2017 年 6 月：调查显示 Kubernetes 领跑编排平台](https://www.cncf.io/blog/2017/06/28/survey-shows-kubernetes-leading-orchestration-platform/)
- [2017 年 1 月：Kubernetes 走出测试、进入生产](https://www.cncf.io/blog/2017/01/17/container-management-trends-kubernetes-moves-testing-production/)
- [2016 年 6 月：容器调查](https://medium.com/@brendan.d.burns/container-survey-june-2016-523b255c471c)
- [2016 年 3 月：容器调查结果](https://kubernetes.io/blog/2016/04/container-survey-results-march-2016/)

**关于调查方法与受访者**

受访者覆盖多种公司规模，其中多数落在 50–499 人区间（48%）。从职能看，受访者主要是开发者（22%）、研发经理（15%）与 IT 经理（12%）。

受访者来自 31 个不同行业，占比最大的是软件（13%）与金融服务（11%）。

本次调查以普通话进行。

## 总结

- 核心趋势是「上云、下沉、自研仍存」：云使用率上升、本地部署下降，但自研脚本类工具在亚洲反增 690%，说明迁移期有大量存量土办法没被替换掉。
- Kubernetes 在亚洲的托管环境高度集中在阿里云（38%），加上百度云（21%）、华为云（13%）、腾讯云（7%），本土云厂商合计份额远超 AWS（24%），这是与欧美最显著的结构差异。
- 集群规模正在分裂成两极：小规模（1–5 个）在减少，中大规模（11–50 个）在快速增长，运维工具链要按「多集群」而不是「单集群」来设计。
- 最大障碍从「工具选型」转向「人」——缺乏培训 46% 居首，这意味着采购决策之后真正的成本在能力建设，而不是许可证。
- 引用这些数字要限定适用范围：自愿填答、样本 300 人、分母与上轮不同，只适合看方向与排序，不适合当绝对值基准。
