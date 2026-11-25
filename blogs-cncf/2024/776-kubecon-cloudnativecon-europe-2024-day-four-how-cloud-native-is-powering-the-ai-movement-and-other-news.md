# KubeCon + CloudNativeCon Europe 2024 第四天：回望 Kubernetes 的过去与未来（以及其他消息）

> 原文标题：KubeCon + CloudNativeCon Europe 2024 Day four: Looking to the past and the future of Kubernetes (and more news
> 原文链接：https://www.cncf.io/blog/2024/03/22/kubecon-cloudnativecon-europe-2024-day-four-how-cloud-native-is-powering-the-ai-movement-and-other-news/
> 发布日期：2024-03-22

---

## 核心要点

- 大会第四天的两场开场演讲都在讲「十年」：Kubernetes 从十年前的少数几人增长到今天的 **12,000+** 贡献者规模，同时是 GitHub 上最大的项目之一、也是最大的 Slack 频道之一。
- 回顾里最关键的一个数字是节点上限：Kubernetes 最初**只能支持 100 个节点**，2016 年成立 Scaling SIG 才把扩展性变成可推进的工程目标。
- 下一站路线已公布：**Salt Lake City**（2024 秋）→ **London**（2025 春）→ **Atlanta**（2025 秋）→ **Amsterdam**（2026 春）→ **Los Angeles**（2026 秋）。
- Cloud Native Hacks 黑客松与**联合国**合作，落地 **6** 个 UN 协作方、来自 **8** 个国家的 **22** 名参与者、**20 多小时**开发，冠军项目是 Urban Unity 的城市再规划决策应用。
- Docker 联合创始人 Solomon Hykes 的判断是：容器生态比平台本身更重要，但开发者体验仍未做好，下一步应当把交付当成**制造业的工厂模型**来做。
- TOC 在「下个十年」的预测里，社区最集中的期待是**整合（consolidation）**、异构工作负载、Serverless API、可持续性，以及让云原生变成像当年的 VM 一样的通用商品。

## 导读

这是欧洲 KubeCon 最后一天的现场速记，主线不是新发布，而是「十年」这个时间尺度带来的复盘：Kubernetes 是怎么从 100 节点走到今天、当年哪些赌注押对了、社区治理在其中起了什么作用。演讲者的共识是，技术扩张期基本结束，接下来是整合与运营效率——Dims 与 Lin Sun 转述的社区愿望清单里，「consolidation」排在很前面。文章后半段的 Hackathon 与多元化讨论则给出了另一条线索：这个社区正在把「谁能参与」也当成工程问题来处理，从术语表翻译到 KubeTrain 再到手语支持，都是具体的、可复制的做法。至于 AI 会不会取代 Kubernetes，Hykes 的回答很直接：应用和平台仍然要在，只是做这些事的人还是我们。

---

最后一天了，而这一周已经发生了太多事！我们一起展示了当社区真正聚在一起时能创造多么惊人的东西。以下是 KubeCon + CloudNativeCon Europe 2024 第四天的亮点。

**开场主题演讲：十年了！**

Linux Foundation（CNCF）CTO Chris Aniszczyk 以 Kubernetes 的历史开场。十年前只是寥寥数人，今天已经超过 12,000 人；Kubernetes 如今不仅是 GitHub 上最大的项目之一，也是最大的 Slack 频道之一。Aniszczyk 介绍了几件事：一场即将举办的 Kubernetes 庆祝派对、一个新上线的 contribcard.dev 站点（可以在上面查到自己对 Kubernetes 的首次贡献），以及一个面向教育大使的新项目——[Kubestronaut Program](https://github.com/cncf/kubestronaut)。下一站去哪？今年秋天盐湖城，然后是 2025 年春季伦敦、2025 年秋季亚特兰大、2026 年春季阿姆斯特丹、2026 年秋季洛杉矶。

**主题演讲：成功并非必然**

Heroku CEO Bob Wise 讲了云原生的起点，并指出我们走了多远。云原生这条路是[一条通往成功的漫长路径](https://kccnceu2024.sched.com/event/1b0NT/keynote-success-not-guaranteed-bob-wise-ceo-heroku?iframe=no&w=100%&sidebar=yes&bg=no)。最初 Kubernetes 最多只支持 100 个节点，但 2016 年成立了 Kubernetes Scaling SIG，因为「能扩展」才是关键。此外他们还需要社区治理，确保 Google 和其他公司都支持开源，当然也包括 CNCF 的治理。Docker 甚至一度可能被 fork，所幸没有发生。换句话说，这一路做了非常多的决策，但他们敢于在 Kubernetes 上下大注，十年之后这笔注押对了。

> 💡 **译注**：Bob Wise 提到的「100 节点上限」值得单独记住，因为它不是普通的功能缺失，而是架构假设的边界——早期实现把全量 Pod/Node 状态放在单个 etcd 与单一调度循环里，节点数一上去，写放大和调度延迟就一起爆掉。Scaling SIG 的价值在于把「能扩到多大」变成了可测量、可回归的工程指标（后来的 5000 节点规模测试就出自这条线），而不是靠个案调优。这也解释了为什么 Kubernetes 很多看起来「保守」的设计——list/watch、乐观并发、控制器解耦——在十年尺度上反而是对的。

**主题演讲：云原生 Hacks 的获胜者是……**

[黑客松挑战](https://kccnceu2024.sched.com/event/1YhKH/keynote-cloud-native-hacks-winner-announcement?iframe=yes&w=100%&sidebar=yes&bg=no)与联合国合作创建，目标是引入技术来帮助解决世界上最紧迫的一些问题。这次黑客松与 6 个联合国协作方合作，有来自 8 个不同国家的 22 名参与者，总计进行了超过 20 小时的开发。

获胜者是：

- 第三名 – Team Potato：Inhwan Hwang、Sungjin Hong、Myoenghun Yu。他们做出的是「最安全路线」而非「最快路线」的步行导航，用来支持可持续城市与社区、以及性别平等。
- 第二名 – Team Forester：Radu-Stegen Zamfir、Alex-Andrei Cioc、George-Alexandru Tudurean 做了一个监测森林砍伐、同时监测并上报森林火灾的应用，支持气候行动与陆地生物。
- 第一名 – Urban Unity：Carolina Lindqvist 与 Syed Ali Raza Zaidi 做了一个用于「城市再规划决策集体形成」的应用，帮助建设更可持续的城市与社区。

**主题演讲：应用交付的未来**

Docker 在 2013 年发布时，容器革命开始了，它彻底[改变了云基础设施的设计与消费方式](https://kccnceu2024.sched.com/event/1YhKQ/keynote-a-10-year-detour-the-future-of-application-delivery-in-a-containerized-world-solomon-hykes-ceo-daggerio?iframe=yes&w=100%&sidebar=yes&bg=no)。Dagger.io CEO Solomon Hykes 告诉听众，这一切始于 16 年前的巴黎，当时 Docker 的前身做出了第一个能用的构建。那时候，正经的人不会把正经的应用跑在云上，也没有为这种新模式准备的工具。但美国正在发生 PaaS，而容器是「赢下」平台之争的最佳选择。模块化是关键，它最终流行起来，然后我们转向了 Docker。

最终，围绕容器建立起来的生态比平台本身更重要。但开发者的体验仍不完美。我们还没有做完，现在需要想办法让开发者过得更好。这是下一个目标，而工厂模型是最好的模型——把它当成制造业来做，我们拥有这座工厂，它是一个集成的流程。

但现在有了 AI，Kubernetes 还重要吗？重要，你仍然需要应用和平台，而做这些事的人还是我们。

**主题演讲圆桌讨论：多元中的统一——云原生社区十年包容性增长**

- Stéphane Este-Gracias，Cloud Native Enablement Catalyst，ITQ，CNCF Ambassador | CNCF 术语表法语贡献者 | Cloud Native Luxembourg 组织者
- Andrea Giardini，云原生顾问 / 培训师，独立
- Jinhong Brejnholt，首席云架构师，Saxo Bank
- Anastasiia Gubska，SRE/DevOps 工程师，BT Group
- Kasper Borg Nissen，首席平台架构师，Lunar

这场圆桌探讨了[代码之外的各种贡献](https://kccnceu2024.sched.com/event/1YhKV/keynote-panel-discussion-unity-in-diversity-a-decade-of-inclusive-growth-in-the-cloud-native-community-kasper-borg-nissen-lunar-jinhong-brejnholt-saxo-bank-andrea-giardini-independent-anastasiia-gubska-bt-group-stephane-este-gracias-itq?iframe=yes&w=100%&sidebar=yes&bg=no)，并认可了本地大使、术语表翻译、Kubernetes Community Days（KCD）这类活动在让云原生体验全球可及方面所扮演的关键角色。

每个人都能贡献，即便不写代码。比如术语表项目只要求你会翻译。另一个不需要代码的贡献方向是 cartographers 工作组。

对 CNCF 的各团体来说，包容性是不可谈判的。我们希望让云原生技术对每个人都可及。我们要建设一个强大而互相支持的社区，尤其是一个拥抱多样性的社区。

另一个例子是我们大约六个月前发起的 KubeTrain——用火车把尽可能多的人从欧洲各个城市带到 KubeCon。这个倡议越做越大，最终把欧洲各地的人都带到了这场活动。

怎样才能为 CNCF 社区里的人消除更多障碍？最重要的是确保一切都对所有人可及。失聪与听障群体在活动不可及时，往往只能待在家里。有件事很多人可能不知道：手语并非通用，所以「安排了手语」还不够。但我们创造了一个空间，让失聪的人可以用自己需要的语言交谈、分享、互相教育、传授知识与技能、学习新技术。KubeCon 是极少数对失聪与听障人士可及的活动之一。

**主题演讲：下一个十年的云原生**

AWS 首席工程师 Davanum Srinivas（也就是 Dims）与 solo.io 开源负责人 Lin Sun 介绍了 CNCF 技术监督委员会（TOC）的[历史、概览与近况](https://kccnceu2024.sched.com/event/1YhKq/keynote-cloud-native-in-its-next-decade-davanum-srinivas-principal-engineer-aws-lin-sun-head-of-open-source-soloio?iframe=yes&w=100%&sidebar=yes&bg=no)——TOC 为云原生社区提供技术领导。Srinivas 展示了从最小的社区到 Prometheus、再到今天的历史脉络。

Sun 基于成员反馈分享了社区在未来十年的走向。一些预测与愿望清单包括：整合（consolidation）、工作负载层面的改进（例如异构工作负载）、Serverless API、可持续性，以及让云原生进一步走向通用商品——就像过去的 VM 那样。AI 相关的愿望清单集中在工作负载的运营化、优化，以及云支出的可持续性上。而用户期待的是整合，以及更多 AI 的使用场景。

对还是错，我们 2034 年的 KubeCon 上见分晓！

**主题演讲：毕业项目的最新进展！**

毕业项目[所有激动人心的细节](https://www.cncf.io/blog/2024/03/13/cncf-graduated-projects-have-been-busy-here-are-the-latest-updates/)在这里。

---

## 总结

- **这一届的主题是收尾，不是开场**。第四天几乎全部在复盘十年，唯一的「新增」是 contribcard.dev、Kubestronaut 项目和后续会址——发布节奏明显让位给了社区叙事。
- **100 节点到 12,000 人，是两个不同的瓶颈**。前者是调度与 etcd 的架构边界，后者是治理与参与门槛；Scaling SIG 与多元圆桌处理的是同一件事的两面：让规模可持续。
- **Hykes 的「工厂模型」是给平台团队的**。他的论点不是容器技术要变，而是交付流程要像制造业一样被集成、被拥有，而不是把一堆工具串成流水线交给开发者自己拼。
- **AI 不是 Kubernetes 的替代品**。两场演讲都回到同一个结论：模型需要应用与平台来承载，AI 只是新增了负载类型和对成本/可持续性的压力。
- **会址排期到 2026 年秋**，一年两场、欧美轮转的节奏没有变；「下个十年」的预测可以在 2026 年洛杉矶场先做一次中期检验。
