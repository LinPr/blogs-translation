# CloudNativeCon/KubeCon NA 2016 落幕：1000 人、108 场演讲与云原生的第一次集体亮相

> 原文标题：CloudNativeCon/KubeCon 2016 – It's a wrap!
> 原文链接：https://www.cncf.io/blog/2016/11/17/cloudnativeconkubecon-2016-wrap/
> 发布日期：2016-11-17
> 原文作者：Natasha Woods

---

## 核心要点

- 门票售罄：1000 多名终端用户、核心贡献者与开发者，在西雅图连开两天，共 108 场 session / keynote / lightning talk / breakout / BoF，赞助商 38 家。
- 会期四起发布全部指向同一个方向——把 Kubernetes 做成可交付的产品：Aporeto 的 Trireme、Caicloud 的 Cyclone、Gravitational 的 Telekube、StackPointCloud 的多云聚合。
- 七个 keynote 没有一个是纯技术深潜，Box、Comcast、Google、CoreOS、LightStep 讲的全是「在生产里怎么跑、跑成什么样」。
- 2017 年扩到 Berlin + Austin 双站，柏林早鸟 12 月 6 日截止、CFP 12 月 16 日截止——本文同时是一份带截止日期的招募公告。
- 公告的另一半是人与社区：Top Ambassador 给 Kelsey Hightower，Top Committer 给 Tim Hockin 与 Fabian Reinartz，2017 年多样性奖学金名额翻三倍。

## 导读

这是一篇会议回顾，回答的问题是「2016 年底的云原生社区关心什么、下一步去哪」。结论很直接：Kubernetes 已经不再是需要被介绍的单个项目，而是变成了承载 Fluentd、Prometheus、OpenTracing 的底座，议程的重心从「它是什么」移到了「怎么把它运营成产品」。读完你能拿到会期的四起产品发布、七个 keynote 的链接与主题、2017 年双城站的关键截止日期，以及一个常被忽略的事实：这类会议的价值有一半发生在展台、派对和奖学金午宴上，而不是讲台。文中大量推文是现场氛围的一手记录，保留作者与时间戳以便回查。

---

售罄的 [CloudNativeCon/KubeCon NA 2016](http://events.linuxfoundation.org/events/cloudnativecon) 已经结束。来自全球的 1000 多名终端用户、核心贡献者与开发者齐聚西雅图，用两天时间交流 [Fluentd](http://www.fluentd.io/)、[Kubernetes](http://www.kubernetes.io/)、[Prometheus](http://www.prometheus.io/)、[OpenTracing](http://www.opentracing.io/) 以及其他云原生技术的知识、最佳实践与经验。CloudNativeCon/KubeCon NA 2016 共有 108 场 session、keynote、lightning talk、breakout 和 BoF，以及 38 家赞助商，取得了漂亮的成功。你可以在[这个 YouTube 播放列表](https://www.youtube.com/playlist?list=PLj6h78yzYM2PqgIGU1Qmi8nY7dqn9PCr4)里看完整个会议！也可以在 Twitter 上用 #CloudNativeCon 和 #KubeCon 两个话题标签跟进讨论。

> 💡 **译注**：把 Fluentd、Kubernetes、Prometheus、OpenTracing 并列写进一句话，在 2016 年是刻意的：那时 Kubernetes 刚在 1.2/1.3 里把集群规模推到 1000 节点量级，Fluentd 是事实上的日志采集标准，Prometheus 刚在 2016 年 5 月成为 CNCF 第二个托管项目，OpenTracing 还在规范阶段。会议名字仍然是「CloudNativeCon / KubeCon」双名并列——CloudNativeCon 是 CNCF 自己的会，KubeCon 是社区办的会，两家合办才凑出这套议程。到 2017 年两者彻底合并成一个品牌，这层并列关系就消失了，所以这篇回顾也算是一份「合办时代」的存档。

下图把这篇回顾里散落的时间点串起来：会议本身、会期公告、以及通向 2017 年双城站的几个截止日期。

{{< figure src="/images/posts/cncf/002-cloudnativeconkubecon-2016-wrap/01-timeline.svg" caption="从 2016 年 11 月的西雅图到 2017 年的 Berlin / Austin：会期公告集中在 11 月上旬释放，而 12 月的两个截止日期决定了下一年谁能上台。" >}}

以下是现场的第一批印象：

> 和 [@DeirdreStorck](https://twitter.com/DeirdreStorck?ref_src=twsrc%5Etfw) 一起完成了 [#Kubecon](https://twitter.com/hashtag/Kubecon?src=hash&ref_src=twsrc%5Etfw) 的注册——准备好学习了！[#CloudNativeCon](https://twitter.com/hashtag/CloudNativeCon?src=hash&ref_src=twsrc%5Etfw) [pic.twitter.com/9Af1DpzdTk](https://t.co/9Af1DpzdTk)
>
> — Leah Petersen (@eccomi\_leah) [2016 年 11 月 8 日](https://twitter.com/eccomi_leah/status/795806382385557507?ref_src=twsrc%5Etfw)

> [#Kubecon](https://twitter.com/hashtag/Kubecon?src=hash&ref_src=twsrc%5Etfw) 对我来说信息量太大了。我既敬畏又自觉浅薄。
>
> — Tim Hockin (thockin.yaml) (@thockin) [2016 年 11 月 8 日](https://twitter.com/thockin/status/796136951778709504?ref_src=twsrc%5Etfw)

> [#Kubecon](https://twitter.com/hashtag/Kubecon?src=hash&ref_src=twsrc%5Etfw) 证明这个社区拥有基础设施软件领域最聪明的一批头脑。为身在其中而自豪。
>
> — Gabe Monroy (@gabe\_monroy) [2016 年 11 月 10 日](https://twitter.com/gabe_monroy/status/796558405527666688?ref_src=twsrc%5Etfw)

> 已经骄傲地穿上了我的 [#Kubecon](https://twitter.com/hashtag/Kubecon?src=hash&ref_src=twsrc%5Etfw) 2016 T 恤 🙂 [@kubernetesio](https://twitter.com/kubernetesio?ref_src=twsrc%5Etfw) [@CloudNativeFdn](https://twitter.com/CloudNativeFdn?ref_src=twsrc%5Etfw) [pic.twitter.com/ygxrFNItRw](https://t.co/ygxrFNItRw)
>
> — Sean Doherty 🇺🇦 (@Sean\_M\_Doherty) [2016 年 11 月 17 日](https://twitter.com/Sean_M_Doherty/status/799283504089538560?ref_src=twsrc%5Etfw)

## 新闻速览

CloudNativeCon/KubeCon NA 2016 举办的那一周，出现了若干重要公告，包括：

- [Trireme](https://www.aporeto.com/trireme/)：Aporeto 发布的一款面向 Kubernetes 与 Docker 的开源安全项目。
- Caicloud 将其 CI/CD 项目「Cyclone」[开源](https://github.com/caicloud/cyclone)。
- [Telekube](http://servicehostnet.com/domain/telekube.com)：Gravitational 推出的全托管 Kubernetes 平台。
- StackPointCloud 发布了一款软件，借助 [Kubernetes Federation Control Plane](https://github.com/kubernetes-sigs/kubefed) 简化跨不同云厂商的多个 Kubernetes 部署的聚合。

## Keynote 精选

来自大小公司的演讲者分享了他们如何使用 Kubernetes、Prometheus、OpenTracing，如何围绕它们构建解决方案，以及安全、网络等云原生议题。来自终端用户、开发者和贡献者的重点 session 包括：

- [《How Box Runs Containers in Production with Kubernetes》](https://www.youtube.com/watch?v=of45hYbkIZs)，讲者：Box 联合创始人 Sam Ghods
- [《Kubernetes: As Seen On TV》](https://www.youtube.com/watch?v=7g4da6-JXfE&list=PLj6h78yzYM2PqgIGU1Qmi8nY7dqn9PCr4&index=81)，讲者：Comcast 系统架构师 Erik St. Martin
- [《Backstage with Kubernetes》](https://www.youtube.com/watch?v=zQoDJ70eLME)，讲者：Google 工程总监（Container Engine & Kubernetes）Chen Goldberg
- [《Monitoring Kubernetes Clusters with Prometheus》](https://www.youtube.com/watch?v=A760lwRDg9U&list=PLj6h78yzYM2PqgIGU1Qmi8nY7dqn9PCr4&index=79)，讲者：CoreOS 工程师、Prometheus 核心开发者 Fabian Reinartz
- [《Kubernetes》](https://www.youtube.com/watch?v=8SvQqZNP6uo)，讲者：Google 开发者布道师 Kelsey Hightower
- [《Kubernetes 1.4 and Beyond》](https://www.youtube.com/watch?v=Sic5-8ikz9g&list=PLj6h78yzYM2PqgIGU1Qmi8nY7dqn9PCr4&index=76)，讲者：Google 产品经理 David Aronchick
- [《OpenTracing and Containers: Depth, Breadth, and the Future of Tracing》](https://www.youtube.com/watch?v=n8mUiLIXkto)，讲者：LightStep 联合创始人、OpenTracing 共同作者 Ben Sigelman

> 看到一位女性技术人在 [#Kubecon](https://twitter.com/hashtag/Kubecon?src=hash&ref_src=twsrc%5Etfw) / [#CloudNativeCon](https://twitter.com/hashtag/CloudNativeCon?src=hash&ref_src=twsrc%5Etfw) 做 keynote，太棒了。[@GoldbergChen](https://twitter.com/GoldbergChen?ref_src=twsrc%5Etfw) [#womenintech](https://twitter.com/hashtag/womenintech?ref_src=twsrc%5Etfw) [#DiversityInTech](https://twitter.com/hashtag/DiversityInTech?ref_src=twsrc%5Etfw) [pic.twitter.com/8fyB4jO8pC](https://t.co/8fyB4jO8pC)
>
> — Bindi Belanger (@BindiBelanger) [2016 年 11 月 8 日](https://twitter.com/BindiBelanger/status/796052933737492480?ref_src=twsrc%5Etfw)

## 展区现场

把社区聚到一起、帮助建立职业与个人连接，是这次会议的一个主题。参会者有机会在展馆的展台上与 CNCF 成员和赞助商交谈，一边吃着 mac'n cheese、纸杯蛋糕和爆米花，一边和「太空人」合影、赢取飞行无人机。

> 一大堆公司在招 [#Kubernetes](https://twitter.com/hashtag/Kubernetes?src=hash&ref_src=twsrc%5Etfw) 人才：
> - bloomberg
> - box
> - ticketmaster
> - nordstrom
> - evernote
> - nytimes
> - disney
> 以及更多 [#KubeCon](https://twitter.com/hashtag/KubeCon?src=hash&ref_src=twsrc%5Etfw) [pic.twitter.com/QwZdwzm5cs](https://t.co/QwZdwzm5cs)
>
> — Kubernetes (@kubernetesio) [2016 年 11 月 9 日](https://twitter.com/kubernetesio/status/796451141810651136?ref_src=twsrc%5Etfw)

## 派对时间

在西雅图艺术博物馆、Loulay Kitchen & Bar 和 Hard Rock Cafe 举办的派对，提供了更多彼此连接、交流、把社区纽带织得更紧的机会！

> 感谢 [@ClusterHQ](https://twitter.com/ClusterHQ?ref_src=twsrc%5Etfw) [@datadoghq](https://twitter.com/datadoghq?ref_src=twsrc%5Etfw) [@sysdig](https://twitter.com/sysdig?ref_src=twsrc%5Etfw) [@tigeraio](https://twitter.com/tigeraio?ref_src=twsrc%5Etfw) [@wercker](https://twitter.com/wercker?ref_src=twsrc%5Etfw) 和 [@Ticketmaster](https://twitter.com/Ticketmaster?ref_src=twsrc%5Etfw) 赞助昨晚的 [#Kubernetes](https://twitter.com/hashtag/Kubernetes?src=hash&ref_src=twsrc%5Etfw) [#KubeCon](https://twitter.com/hashtag/KubeCon?src=hash&ref_src=twsrc%5Etfw) 会后派对 [pic.twitter.com/9GFxFvqO16](https://t.co/9GFxFvqO16)
>
> — CoreOS, Inc. (@coreos) [2016 年 11 月 10 日](https://twitter.com/coreos/status/796845845370925060?ref_src=twsrc%5Etfw)

## 其他亮点

- [The New Stack](http://thenewstack.io/) 的 Judy 和 [Alex Williams](https://twitter.com/alexwilliams) 在会议两个早晨为社区提供了现磨咖啡和虚拟 3D 打印薄饼（pancake）。早起的人还能听到 Alex 主持的圆桌：
  - 第一天：CNCF 的 [Dan Kohn](https://www.linkedin.com/in/dankohn)、Comcast 的 [Erik St. Martin](https://twitter.com/erikstmartin)、CoreOS 的 [Alex Polvi](https://www.linkedin.com/in/polvi)、Wercker 的 [Andy Smith](https://www.linkedin.com/in/termie)，讨论 Kubernetes 的演进与未来。录像见[这里](http://thenewstack.io/kubecon-pancake-breakfast-kubernetes-beyond-valley-peak-confusion/)。
  - 第二天：Cisco 的 [Ken Owens](https://twitter.com/kenowens12)、独立分析师兼 TNS 撰稿人 [Janakiram MSV](https://twitter.com/janakiramm)、Google 的 [Kelsey Hightower](https://twitter.com/kelseyhightower)、Bitnami 的 [Erica Brescia](https://twitter.com/ericabrescia)，讨论 Kubernetes 作为一个社区如何继续前进。录音见[这里](http://thenewstack.io/kubernetes-keep-the-dream-alive/)。
- theCUBE 的主持人 John Furrier 在现场与 Apprenda、Canonical、CNCF、CoreOS、Microsoft、Platform9、Red Hat、Samsung 和 Weaveworks 对谈。所有精彩讨论见 http://siliconangle.tv/kubecon-2016/。
- 2016 CNCF Community Award 获奖者公布！恭喜 Google 的 [Kelsey Hightower](https://twitter.com/kelseyhightower) 获得 Top Ambassador，Google 的 [Tim Hockins](https://twitter.com/thockin) 与 CoreOS 的 [Fabian Reinartz](https://twitter.com/fabxc) 获得 Top Committer（译注：原文拼作 Tim Hockins，即 Tim Hockin）。
- 我们欢迎了来自世界各地的五位 CNCF 多样性奖学金（Diversity Scholarship）获奖者来到 CloudNativeCon/KubeCon，并把 2017 年的奖学金名额增加到原来的三倍。请关注 [www.cncf.io/newsroom/blog](http://www.cncf.io/newsroom/blog) 上 2016 年获奖者即将发布的系列博客，以及明年奖学金的申请入口！

在 Loulay Kitchen & Bar 举办的多样性午宴上，Red Hat 的 [Diane Mueller](https://twitter.com/pythondj?ref_src=twsrc%5Egoogle%7Ctwcamp%5Eserp%7Ctwgr%5Eauthor)、Intel 的 [Michelle Xu](https://twitter.com/michelleycxu) 与另外 75 位参会者围绕多样性与包容性展开了讨论。

> .[@pythondj](https://twitter.com/pythondj?ref_src=twsrc%5Etfw) 为 [#cloudnativecon](https://twitter.com/hashtag/cloudnativecon?src=hash&ref_src=twsrc%5Etfw) + [#kubecon](https://twitter.com/hashtag/kubecon?src=hash&ref_src=twsrc%5Etfw) 的多样性午餐开场！[@openshift](https://twitter.com/openshift?ref_src=twsrc%5Etfw) @RedHatCloud [pic.twitter.com/8DpBoilWdr](https://t.co/8DpBoilWdr)
>
> — CNCF (@CloudNativeFdn) [2016 年 11 月 9 日](https://twitter.com/CloudNativeFdn/status/796467723593056256?ref_src=twsrc%5Etfw)

## 致谢

没有赞助商、讲者、参会者和组织者的帮助，CloudNativeCon/KubeCon NA 2016 不可能办成。非常感谢你们所有人！特别感谢 Events 团队为策划与执行这次会议付出的不懈努力！我们的 Diamond 和 Platinum 赞助商值得单独一提，因为所有的食物、饮品、视频录制和周边都来自他们：

**Diamond Sponsors**

**Platinum Sponsors**

（译注：原文此处的赞助商名单是两排 logo 图片，转成 Markdown 后只剩标题；这里保留原有层级，未虚构任何公司名。）

## 走向 2017

2017 年，CloudNativeCon/KubeCon 将来到德国柏林和美国德州奥斯汀！两场活动都会汇集主要贡献者，展示支撑云原生生态的全谱系技术，帮助云原生项目社区走到一起。柏林和奥斯汀两站的早鸟注册、赞助与 CFP 信息现已开放。注意：柏林的早鸟注册折扣于 12 月 6 日截止，CFP 提交于 12 月 16 日截止。

为了进一步推广云原生教育，CNCF 还将举办 Cloud Native/Kubernetes 101 Roadshow：Pacific Northwest，时间为 2016 年 1 月 24–26 日（译注：据上下文应为 2017 年，原文年份写作 2016）。行程覆盖温哥华、西雅图与波特兰，面向新的终端用户、开发者和其他潜在社区成员，向他们讲述云原生技术——把容器作为微服务架构的一部分来编排——为什么是现代应用的最佳部署方式。访问 <https://www.cncf.io/events> 报名参加！

---

## 总结

- **2016 年的会议主轴是「落地」而不是「定义」。** 108 场 session 里最受关注的七个 keynote，讲的全是 Box、Comcast 这类公司怎么把 Kubernetes 跑进生产；项目介绍已经让位给运营经验，这是技术进入主流的分水岭信号。
- **会期公告的共同点是「把 Kubernetes 变成可交付物」。** Trireme 补安全、Cyclone 补 CI/CD、Telekube 补托管、StackPointCloud 补多集群聚合——四家都在同一层做产品化，而不是再造一个编排器。这条路线在 2017 年之后演化成了托管 Kubernetes 服务和 Operator 生态。
- **这篇回顾的信息价值一半是日期。** 柏林的早鸟（12/6）与 CFP（12/16）只隔十天，且都在会后才一个月内截止；Pacific Northwest Roadshow 定在次年 1 月——从参会到投稿再到上台，社区的节奏被压得非常紧。
- **容易踩的坑：把回顾里的推文当成技术结论。** 这些推文是现场氛围记录，不是议程摘要；想看真实技术内容必须点开 YouTube 播放列表，本文提供的七个链接才是干货入口。
- **别忽略非议程部分。** 奖项、多样性奖学金、早餐圆桌、展台招聘（Bloomberg、Box、Ticketmaster、Nordstrom、Evernote、NYTimes、Disney 都在招 Kubernetes 人才）说明 2016 年底的市场已经出现岗位缺口——这是判断一项技术是否越过临界点最直白的指标。
