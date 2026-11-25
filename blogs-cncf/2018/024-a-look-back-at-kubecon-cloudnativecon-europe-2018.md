# 回顾 KubeCon + CloudNativeCon Europe 2018

> 原文标题：A look back At KubeCon + CloudNativeCon Europe 2018
> 原文链接：https://www.cncf.io/blog/2018/05/15/a-look-back-at-kubecon-cloudnativecon-europe-2018/
> 发布日期：2018-05-15

---

## 核心要点

- 哥本哈根这场 KubeCon + CloudNativeCon Europe 2018 有 4,300+ 名贡献者、终端用户、厂商与开发者参加，为期三天，规模是上一年柏林站的三倍，为 CNCF 当时最大的一场活动。
- 增长最快的不是厂商而是终端用户社区：成员数达到 52 家，横跨金融、医疗、汽车、科技、政府、保险等行业——这是 CNCF 用来证明「不只是厂商聚会」的关键指标。
- 共发放 62 个 diversity 与 need-based 注册奖学金，捐助方为 AWS、Google、Helm、Heptio 与 VMware；并与 Google、Heptio 合办 diversity 午餐会与专项项目。
- 首届 Top End-User Award 颁给 Bloomberg，由同行投票选出，表彰其对云原生生态的贡献。
- 技术侧三条主线：Red Hat 发布 Operator Framework；CNCF Serverless 工作组放出 CloudEvents v0.1，并计划当月申请进入 Sandbox；Google Cloud 宣布 Kubernetes 版 Stackdriver 监控（将在 Kubernetes 1.10 前后进入生产可用）并开源沙箱容器运行时 gVisor。
- 同期的组织数据：CNCF 有 20 个项目处于不同开发阶段，会员数突破 200、终端用户超过 50，且每一家主流云服务商都已是会员。

## 导读

这是一篇活动复盘，回答的问题不是「会上讲了什么」，而是「2018 年年中云原生生态长成了什么形状」。答案藏在两个数字里：参会人数同比三倍，以及终端用户社区扩到 52 家——前者说明热度，后者说明采购方开始下场，而不只是厂商在现场互相寒暄。文章同时把技术发布（Operator Framework、CloudEvents、Stackdriver、gVisor）、社区治理动作（diversity 奖学金与首届终端用户奖）与外部媒体的解读并置在一起，读完后你能拿到一份 2018 年 5 月的时间切片：Kubernetes 已经赢下容器编排，生态的下一步争夺点在「如何把有状态应用与运维知识打包」以及「serverless 事件如何标准化」上。

---

KubeCon 已经结束，这里是迄今为止我们最爆满的一场活动的成绩快照。KubeCon + CloudNativeCon Europe 2018 是 CNCF 历届活动中参会人数最多的一场：来自全球的 4,300 多名贡献者、终端用户、厂商与开发者，在丹麦哥本哈根聚集了三天多，推动云原生计算的教育与采用，并围绕这个快速增长的生态分享见解。

这场年度欧洲活动比上一年在柏林的那场增长了三倍。看到贡献者与项目为成为社区一员而竞相投入，感觉非常惊人。但最令人印象深刻的是终端用户社区的增长——它现在有 52 家成员，横跨金融、医疗、汽车、科技、政府、保险等多个行业。

不过，尽管终端用户社区大幅增长，走过展区、听到旁边的对话、感受到人们对刚出现不久的新项目的兴奋，看到贴满贴纸的笔记本电脑的海洋、找不到一件西装，仍然能明显感到：这依旧是一场开发者大会。

会议联合主席 Liz Rice 与 Kelsey Hightower 再一次以各种方式点燃全场：从摇滚明星级别的主题演讲，到策划出一份来自 Adidas、Booking.com、Checkfront、eBay、Lyft、New York Times、Norwegian Tax Administration、Spotify 与 The Financial Times 等公司的精彩讲者名单，覆盖 serverless、硬件破解（hardware hacking）、service mesh、机器学习与「未来的 API」等新兴趋势。他们对于让这场会议保持「真正的开发者会议」的底色至关重要。

**在 KubeCon 上拥抱多样性**

教育与协作对云原生生态的未来固然关键，但对 CNCF 的成功而言，同样必要的是：社区里每一位愿意参与的人，无论性别、性取向、残障、种族、民族、年龄、宗教或经济状况，都感到自己受到欢迎。

为了增加并鼓励多元视角，CNCF 在 AWS、Google、Helm、Heptio 与 VMWare 的慷慨捐助下，提供了 62 个 diversity 与 need-based 注册奖学金。

我们还与 Google、Heptio 合作举办了一场 diversity 午餐会与专项项目，围绕「如何招募更多女性与代表性不足群体进入技术行业」「导师的角色」「职场中对软技能与硬技能存在的性别偏见」展开了深入讨论。

5 月 1 日由 Google Cloud 赞助的 EmpowHer Evening Event 聚集了参会者，讨论如何在这个快速增长的生态中提升包容性、如何参与到不同的云原生项目中，以及与来自全球技术行业的其他人建立联系。

**首届 CNCF End-User Award**

如前所述，终端用户社区的增长非常可观，我们可以自豪地说，CNCF 拥有所有开源基金会中规模最大的终端用户社区成员群体之一。

CNCF 终端用户社区的成员拥有官方发声渠道，并能帮助塑造生态的未来。为表彰这个快速增长的社区，我们公布了首个 Top End-User Award。获奖者 Bloomberg 由其同行选出，以表彰其对云原生生态的重大贡献。

看到这个社区成长得如此之快，确实令人兴奋。如果你错过了现场那块巨大的招聘板——市场正在招人。

**技术领导力**

KubeCon 是终端用户、厂商与项目社区发布大量激动人心消息的中心，但如果不提社区的一些重大技术公告，我们就失职了——这些公告推动了云原生生态中所有项目与公司的前进。

Red Hat 介绍了 [Operator Framework](https://coreos.com/blog/introducing-operator-framework)，一套开源工具包，旨在以更高效、更自动化、更可扩展的方式管理 Kubernetes 原生应用。

> 💡 **译注**：Operator Framework 之所以在 2018 年值得单独点出，是因为它把「运维知识」变成了可交付的代码。在此之前，一个有状态服务（数据库、消息队列）上 Kubernetes 的通常做法是人肉写 StatefulSet 加一堆脚本，升级、备份、故障切换全靠 runbook；Operator 的模型是：用 CRD 声明「我要一个 3 副本的集群」这样的目标状态，再配一个控制器循环去不断把实际状态拉回目标状态。Framework 这一层的价值不在 Operator 本身，而在它把这件事工程化了——Operator SDK 负责脚手架、Operator Lifecycle Manager 负责安装与升级 Operator 自身。所以这条公告的意义是「生态开始给运维逻辑定标准」，而不只是又多了一个工具。

令人兴奋的是，CNCF Serverless 工作组发布了 [CloudEvents](https://www.cncf.io/blog/2018/05/01/serverless-and-events-are-everywhere-at-kubecon/) 的 0.1 版本。这是一个跨行业的项目，旨在降低 serverless 事件与工具链之间互操作的难度。预计它会在 5 月被提议为 CNCF Sandbox 项目。

此外，Google Cloud 宣布了用于 Kubernetes 监控的 [Stackdriver](https://cloudplatform.googleblog.com/2018/05/Announcing-Stackdriver-Kubernetes-Monitoring-Comprehensive-Kubernetes-observability-from-the-start.html?utm_source=feedburner&utm_medium=feed&utm_campaign=Feed%3A+ClPlBl+%28Cloud+Platform+Blog%29)，它将在 Kubernetes 1.10 版本前后的某个时间点进入生产可用。Google Cloud 还宣布将[开源 gVisor](https://cloudplatform.googleblog.com/2018/05/Open-sourcing-gVisor-a-sandboxed-container-runtime.html)，一个沙箱化的容器运行时。

**Tivoli Gardens 的全体参会者派对**

我们还要自豪地说，我们的活动团队在美丽的 Tivoli Gardens 办出了史上最好的全体参会者派对之一。我们吃了、喝了、继续聊云原生，有些人甚至去坐了游乐设施。

## 主题演讲与分会场亮点

所有演讲与视频都可以观看。以下是找到这场活动全部精彩内容的方式：

- 大会主题演讲与分会场演讲的幻灯片可从[日程表](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-europe-2018/program/schedule/)获取：场次详情里包含演讲材料与 YouTube 视频的链接
- 在[这个 YouTube 播放列表](https://www.youtube.com/channel/UCvqbFHwN-nwalWPjPUKpvTA)里观看主题演讲与其他所有场次
- 在 [Flickr](https://www.flickr.com/photos/143247548@N03/albums/with/72157679673946952) 上找照片！

> 「上周在哥本哈根的 KubeCon 与 CloudNativeCon 上，我们看到一个开源社区聚在一起，充满活力与干劲，散发着正能量，因为它意识到自己在企业界日益增长的影响力。酒店与会议中心里到处都是交谈声。每个角落与走廊、酒店开放式大堂酒吧的每张吧凳、大早餐室的早餐桌上、会场里散落的众多咖啡机旁，甚至整座城市里，人们都在聊天、辩论、讨论 Kubernetes，那种能量是可以触摸到的。」——Ron Miller，[TechCrunch](https://techcrunch.com/2018/05/06/kubernetes-stands-at-an-important-inflection-point/)

> 「那种乐观情绪在本周于丹麦哥本哈根举行的最新一届 [KubeCon + CloudNativeCon Europe 2018](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-europe-2018/co-located-events/) 上得到了展现。这场活动吸引了……来自全球的 4,300 名其他参会者。CNCF 表示它现在有 20 个项目——包括 Kubernetes——处于某个开发阶段。同样关键的是，CNCF 现在把每一家主流云服务商都算作会员。过去 12 个月里，CNCF 执行董事 Dan Kohn 说，他对行业伙伴（其中许多是云平台上的竞争对手）如此迅速地买账并加入基金会感到惊讶。」——Chris O'Brien，VentureBeat

> 「今天，围绕 Kubernetes（以及广义上的容器）的喧嚣很大，而且理应如此：容器标志着一套明显更好的应用构建方式，而 Kubernetes 是让大规模管理这些容器变容易这件事上的领跑者。」——Matt Assay，[TechRepublic](https://www.techrepublic.com/article/why-serverless-computing-is-one-of-the-biggest-threats-to-containers/)

> 「我确实认为 Kubernetes 尤其带来了一种行业上前所未有的一致性，」[Jason] McGee（IBM Cloud Platform CTO）说。「你现在真的可以去任何一朵公有云、以及所有本地环境，把一个工作负载拿到另一个地方运行，成功率相当高。虽然 Kubernetes 所支持的工作负载迁移并不是实时迁移（live migration），但那未必是每个组织需要或想要的东西。据 McGee 说，Kubernetes 与容器生态提供的是一套标准的应用打包方式，尽管要实现完整的可移植性还需要其他东西。」——Sean Kerner，[eWeek](http://www.eweek.com/cloud/ibm-cto-defines-multi-cloud-reality-at-kubecon-europe)

**CNCF 新闻**

- [Certified Kubernetes Application Developer（CKAD）考试发布](https://www.cncf.io/announcement/2018/05/02/cloud-native-computing-foundation-announces-launch-of-certified-kubernetes-application-developer-ckad-exam/)
- [面向 Kubernetes 培训合作伙伴（KTP）的新伙伴计划](https://www.cncf.io/announcement/2018/05/02/cloud-native-computing-foundation-announces-new-partner-program-for-kubernetes-training-partners-ktp/)
- [Kubernetes 应用调查 2018 结果](https://kubernetes.io/blog/2018/04/30/zero-downtime-deployment-kubernetes-jenkins/)
- [Serverless 与事件在 KubeCon 上无处不在](https://www.cncf.io/blog/2018/05/01/serverless-and-events-are-everywhere-at-kubecon/)
- [Bloomberg 获得 CNCF Top End User Award](https://www.cncf.io/announcement/2018/05/02/cloud-native-computing-foundation-announces-bloomberg-as-winner-of-top-end-user-award/)
- [CNCF 会员数突破 200，终端用户超过 50](https://www.cncf.io/announcement/2018/05/02/cloud-native-computing-foundation-crosses-200-member-mark-at-kubecon-cloudnativecon-europe-including-over-50-end-users/)
- [JD.com 成为新的白金会员](https://www.cncf.io/announcement/2018/05/02/jd-com-joins-cloud-native-computing-foundation-as-platinum-member/)
- [DigitalOcean 成为新的黄金会员](https://www.cncf.io/announcement/2018/05/02/cloud-native-computing-foundation-announces-digitalocean-as-gold-member/)
- [NEC 成为新的黄金会员](https://www.cncf.io/announcement/2018/05/02/nec-joins-cloud-native-computing-foundation-as-gold-member/)
- [Sumo Logic 成为新的黄金会员](https://www.cncf.io/announcement/2018/05/02/cloud-native-computing-foundation-announces-sumo-logic-as-gold-member/)

## 总结

- 读这类复盘要盯「结构」而不是「热度」：4,300 人与三倍增长只是结果，真正的信号是终端用户社区从零散成员扩到 52 家、且每家大云厂商都已成为会员——意味着采购方与平台方都入场了，生态从「项目集合」变成「有买方的市场」。
- 2018 年 5 月的三条技术主线后来都被验证：Operator Framework 定义了把运维知识代码化的路径（今天几乎所有有状态中间件都以此交付）；CloudEvents 成为 serverless 事件互操作的事实标准并进入 CNCF；gVisor 则开启了「容器隔离强度」这条独立赛道。
- 注意「即将可用」这类措辞的边界：Stackdriver for Kubernetes 当时只是宣布将随 Kubernetes 1.10 前后进入生产，CloudEvents 0.1 也还在申请 Sandbox 的阶段——把公告当成已 GA 的能力，是这类新闻稿最容易误导人的地方。
- 外部媒体引述（TechCrunch、VentureBeat、TechRepublic、eWeek）值得一读，因为它们记录的是当时产业界的判断而非 CNCF 的自我叙述，例如 IBM 的 McGee 明确区分了「工作负载可迁移」与「实时迁移」——这个区分到今天依然成立。
- diversity 奖学金（62 个）与 diversity 午餐会说明基金会在规模扩张期同时在做社区治理投入；评估一个开源社区的健康度时，这类非技术指标比参会人数更有解释力。
