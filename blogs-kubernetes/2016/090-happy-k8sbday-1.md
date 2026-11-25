# 祝 Kubernetes 生日快乐

> 原文标题：A Very Happy Birthday Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/07/happy-k8sbday-1/
> 发布日期：2016-07-21
> 原文作者：Sarah Novotny（独立）

---

## 核心要点

- Kubernetes 1.0 发布一周年：从 OSCON 上的发布活动算起，社区已累计投入相当于 237 人年的编码工作量（数据来自 OpenHub）。
- 贡献者规模超过 830 人，从独立开发者到全球最大的公司，1.3 版本就是这批人的产出。
- 线下社区同样在扩张：KubeCon 从草根活动起步，旧金山与伦敦两场加起来聚了 1000 人；全球有 130 多个与 Kubernetes 相关的 Meetup 组织。
- 生日当天全球有 20 场 **#k8sbday** 派对，覆盖北京、新加坡、班加罗尔等城市。
- 2016 年春天项目转入 CNCF（Linux 基金会旗下），协作范围从单一项目扩到更广的云原生生态。

## 导读

这是一篇社区纪念文，回答的是「一年时间，一个开源项目能长成什么样」。作者用三个维度给出答案：代码量（237 人年）、人的广度（830+ 贡献者、130+ Meetup）、以及组织的成熟度（并入 CNCF）。它没有技术细节，但有一样东西值得读：一份早期的社区健康度快照。今天的 Kubernetes 已经很难让人回想「第一年」是什么节奏，而这份名单和数字恰好记录了那个临界点。读完你能理解为什么这个项目在 2016 年就被认为已经赢下了容器编排之争。

---

去年在 OSCON 上，我和一群朋友重新聚在一起，看他们在忙些什么。那其实就是 [Kubernetes 1.0 发布活动](https://www.youtube.com/playlist?list=PL69nYSiGNLP0Ljwa9J98xUd6UlM604Y-l)。即便在当天，也能清楚看到这个项目背后有一个广泛的社区——一群对分布式计算抱持雄心愿景的人。

今天，在 Kubernetes 1.0 发布一周年之际，看到一个由专注个体组成的社区能做到什么，实在令人惊叹。自发布以来，Kubernauts 们合计投入了[相当于 237 人年的编码工作量](https://www.openhub.net/p/kubernetes)，把我们的最新[版本 1.3](https://kubernetes.io/blog/2016/07/kubernetes-1-3-bridging-cloud-native-and-enterprise-workloads/)推到了台前。然而社区远不只是写代码。它是由人构成的——是那些把自己的专业能力和精力投入进来、让这个项目繁茂生长的个体。超过 830 位背景各异的贡献者，从独立开发者到全球最大的公司，正是他们的工作让 Kubernetes 脱颖而出。以下是几位早期贡献者回顾这个项目的故事：

- [Sam Ghods](https://www.box.com/blog/kubernetes-box-microservices-maximum-velocity/)，Box 的服务架构师与联合创始人
- [Justin Santa Barbara](https://kubernetes.io/blog/2016/07/oh-the-places-you-will-go)，独立的 Kubernetes 贡献者
- [Clayton Coleman](https://kubernetes.io/blog/2016/07/the-bet-on-kubernetes)，Red Hat 的贡献者、OpenShift 上 Kubernetes 的架构师

社区也不只是 GitHub 和 Slack 上的在线对话；第一年还见证了 Kubernetes 用户大会 KubeCon 的诞生——它始于一次草根式的努力，在旧金山和伦敦两场活动中聚起了 1000 人。这种布道在全球用户中延续：超过 [130 个 Meetup 组织](http://www.meetup.com/topics/kubernetes/)提到了 Kubernetes，其中许多正在帮忙庆祝 Kubernetes 的生日。想加入庆祝，就去全球 20 场 [**#k8sbday**](https://twitter.com/search?q=k8sbday&src=typd) 派对中的任意一场：[Austin](http://www.meetup.com/Microservices-and-Containers-Austin/)、[Bangalore](http://www.meetup.com/Bangalore-Kubernetes-Meetup/)、[Beijing](http://www.meetup.com/Kubernetes-Meetup-Beijing/events/232537953/)、[Boston](http://www.meetup.com/Boston-OpenShift-Meetup/)、[Cape Town](http://www.meetup.com/Cape-Town-DevOps)、[Charlotte](http://www.meetup.com/ccog-meetup/events/231626855/)、[Cologne](http://www.meetup.com/de-DE/Kubernetes-Meetup-Cologne/)、[Geneva](http://www.meetup.com/Kubernetes-Geneva/)、[Karlsruhe](http://www.meetup.com/inovex-karlsruhe/events/232561446/)、[Kisumu](http://www.meetup.com/Docker-Kisumu/events/232595339/)、[Montreal](http://www.meetup.com/Kubernetes-Montreal/events/232726956/)、[Portland](http://www.meetup.com/Cloud-Native-PDX)、[Raleigh](http://www.meetup.com/Raleigh-Openshift-Meetup/)、[Research Triangle](http://www.meetup.com/Triangle-Kubernetes-Meetup/)、[San Francisco](https://www.eventbrite.com/e/kubernetes-birthday-bash-tickets-26250411688)、[Seattle](http://www.meetup.com/Seattle-Kubernetes-Meetup/)、[Singapore](http://www.meetup.com/GCPUGSG/events/232659329/)、[SF Bay Area](http://www.meetup.com/Bay-Area-Kubernetes-Meetup/events/232623207/)、或 [Washington DC](http://www.meetup.com/DC-Kubernetes-Meetup/)。

Kubernetes 社区持续努力，让我们的项目对*协作伙伴*（kollaborators）更友好、更开放。今年春天，Kubernetes 和 KubeCon 转入 Cloud Native Compute Foundation（[CNCF](https://cncf.io/)）——一个 Linux 基金会旗下的项目——以加速一年前在 OSCON 上刚刚勾勒出的协作愿景……举杯，敬又一个好年份。

> 💡 **译注**：把项目捐给基金会这一步，对 Kubernetes 的意义大于任何单个特性。1.0 时期最大的疑虑是「Google 会不会既当裁判又当运动员」，而 CNCF 把商标、社区治理和厂商中立性接了过去，允许 AWS、Azure、Red Hat、VMware 等竞争者作为平等成员参与。这正是后来「容器编排之争」迅速收束的治理基础：中立治理降低了厂商押注的政治风险，比技术优势更能促成统一。

## 总结

- 第一年的关键指标不是功能数量，而是 237 人年投入与 830+ 贡献者——这两项决定了项目有没有「自转」能力。
- 社区健康度要看三层：代码（commit / 人年）、人（贡献者与 Meetup）、组织（CNCF 这类中立治理），缺一层都撑不住长期增长。
- 转入 CNCF 是分水岭事件：它把项目从「某公司的开源项目」变成「多家厂商共同下注的行业基础设施」。
- 线下活动与 Meetup 不是营销噪音，而是早期生态扩张的主要渠道——KubeCon 从草根活动变成行业大会只用了两年。
- 读这类纪念文要留意时效：文中列举的 20 座城市与 Meetup 链接绝大多数已失效，把它当历史快照而非索引。
