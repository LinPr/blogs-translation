# CoreOS Fest 2016：CoreOS 与 Kubernetes 社区相聚柏林（及旧金山）

> 原文标题：CoreOS Fest 2016: CoreOS and Kubernetes Community meet in Berlin (& San Francisco)
> 原文链接：https://kubernetes.io/blog/2016/05/coreosfest2016-kubernetes-community/
> 发布日期：2016-05-03
> 原文作者：Sarah Novotny（独立）

---

## 核心要点

- CoreOS Fest 2016 是第二届 CoreOS 社区大会，首次在柏林举办，日期为 5 月 9–10 日，地点是 Berlin Congress Center。
- 大会设有专门的 Kubernetes 议题轨道，覆盖性能与可扩展性、持续交付、rktnetes、stackanetes 等方向。
- 柏林场共列出 8 个 Kubernetes 相关演讲，讲者来自 Google、CoreOS、Sysdig、Engine Yard、Huawei、Wercker、Deutsche Telekom R&D 等。
- 旧金山场是 5 月 9–10 日的单日卫星活动，Kubernetes 联合创造者 Tim Hockin（Google 高级主任工程师）做开场 keynote，主题是 Kubernetes 更新。
- 旧金山还有一场实操工作坊「Getting Started with Kubernetes」，5 月 10 日 9:00–13:00 在 Google 旧金山办公室举行，免费但席位有限。
- CoreOS 表达的核心判断是：Kubernetes 是那个用来交付 GIFEE（Google's Infrastructure for Everyone Else）的容器编排组件。

## 导读

这是一篇会议通告，篇幅很短，但信息密度集中在两处：谁来讲、讲什么。它回答的是「2016 年 5 月想听 Kubernetes 的一手实践该去哪儿」，答案是柏林的 CoreOS Fest 主会场和旧金山的卫星活动。读完你能拿到完整的两地议程清单——从 Google 的性能深潜、Sysdig 的 rkt 排障，到 Deutsche Telekom 的电信应用部署；也能看到当时社区关注的几条主线：性能与规模化、容器运行时之争（rkt vs Docker）、以及从「跑起来」到「怎么用起来」的落地问题。

---

[CoreOS Fest 2016](https://coreos.com/fest/) 将把容器与开源分布式系统社区聚在一起，其中包含许多 Kubernetes 领域的思想领袖。这是 CoreOS 第二届年度社区大会，首次在柏林举办，时间为 5 月 9 日和 10 日。CoreOS 认为 Kubernetes 是那个用来交付 GIFEE（Google's Infrastructure for Everyone Else，即「给其他人的 Google 基础设施」）的容器编排组件。

在今年的 CoreOS Fest 上，有专门以 Kubernetes 为主题的议题轨道，你会听到从 Kubernetes 性能与可扩展性、持续交付与 Kubernetes，到 rktnetes、stackanetes 等等各种话题。此外还有形式多样的演讲，从入门工作坊，到对容器及相关软件一切细节的深度探讨。

不要错过**柏林**会场的这些精彩演讲：

- [Kubernetes 性能与可扩展性深潜](https://coreosfest2016.sched.org/event/6ckp/kubernetes-performance-scalability-deep-dive?iframe=no&w=i:100;&sidebar=yes&bg=no)，讲者 Filip Grzadkowski，Google 高级软件工程师
- [在 Kubernetes 云中启动一个复杂应用](http://coreosfest2016.sched.org/event/6T0b/launching-a-complex-application-in-a-kubernetes-cloud)，讲者 Thomas Fricke 与 Jannis Rake-Revelant，immr Gmbh 运维与基础设施负责人（该服务由 Deutsche Telekom 研发部门开发）
- [我有 Kubernetes 了，然后呢？](https://coreosfest2016.sched.org/event/6db3/i-have-kubernetes-now-what?iframe=no&w=i:100;&sidebar=yes&bg=no)，讲者 Gabriel Monroy，Engine Yard CTO、Deis 创造者
- [当 rkt 遇上 Kubernetes：一个排障故事](https://coreosfest2016.sched.org/event/6YGg/when-rkt-meets-kubernetes-a-troubleshooting-tale?iframe=no&w=i:100;&sidebar=yes&bg=no)，讲者 Luca Marturana，Sysdig 软件工程师
- [用 Kubernetes 部署电信应用](https://coreosfest2016.sched.org/event/6eSE/use-kubernetes-to-deploy-telecom-applications?iframe=no&w=i:100;&sidebar=yes&bg=no)，讲者 Victor Hu，Huawei Technologies 高级工程师
- [持续交付、Kubernetes 与你](https://coreosfest2016.sched.org/event/6qCs/continuous-delivery-kubernetes-and-you?iframe=no&w=i:100;&sidebar=yes&bg=no)，讲者 Micha Hernandez van Leuffen，Wercker CEO 兼创始人
- [#GIFEE，更多容器，更多问题](https://coreosfest2016.sched.org/event/6YJl/gifee-more-containers-more-problems?iframe=no&w=i:100;&sidebar=yes&bg=no)，讲者 Ed Rooth，CoreOS Tectonic 负责人
- [用 dex 做 Kubernetes 访问控制](https://coreosfest2016.sched.org/event/6YH4/kubernetes-access-control-with-dex?iframe=no&w=i:100;&sidebar=yes&bg=no)，讲者 Eric Chiang，CoreOS 软件工程师

> 💡 **译注**：反复出现的 GIFEE 是 2016 年前后 CoreOS 主推的说法——把 Google 内部那套 Borg/Omega 式的基础设施能力「平民化」给所有公司。它不只是营销口号：正因为要承担「别人家的生产环境」，这一时期的讨论重心才会落在多租户、访问控制（如上文的 dex）、升级与一致性这些运维问题上，而不是单纯的调度功能。

如果你来不了柏林，Kubernetes 也是 **CoreOS Fest [旧金山](https://www.eventbrite.com/e/coreos-fest-san-francisco-satellite-event-tickets-22705108591)**[**卫星活动**](https://www.eventbrite.com/e/coreos-fest-san-francisco-satellite-event-tickets-22705108591)的焦点。这是一个为期一天、专注于 CoreOS 与 Kubernetes 的活动。事实上，Google 高级主任工程师、Kubernetes 创造者之一 Tim Hockin 将以一场专门讲 Kubernetes 更新的 keynote 为当天开场。

**旧金山**场专门面向 Kubernetes 的演讲包括：

- Tim Hockin（Google 高级主任工程师）的 keynote
- 当 rkt 遇上 Kubernetes：一个排障故事，讲者 Loris Degioanni，Sysdig CEO
- rktnetes：容器运行时与 Kubernetes 的新进展，讲者 Derek Gonyeo，CoreOS 软件工程师
- 神奇的安防糖霜：CoreOS 与 Kubernetes 上安全、有韧性的微服务，讲者 Oliver Gould，Buoyant CTO

**旧金山 Kubernetes 工作坊**：[Getting Started with Kubernetes](https://www.eventbrite.com/e/getting-started-with-kubernetes-tickets-25180552711)，由 Google 开发者项目的工程师 Carter Morgan 与 Bill Prin 主持，地点在 Google 旧金山办公室（345 Spear St，7 层），时间是 5 月 10 日（周二）9:00 至 13:00，之后提供午餐。席位有限，请[在此免费预约](https://www.eventbrite.com/e/getting-started-with-kubernetes-tickets-25180552711)。

**购票**：

- [CoreOS Fest - 柏林](https://ti.to/coreos/coreos-fest-2016/en)，地点 [Berlin Congress Center](https://www.google.com/maps/place/bcc+Berlin+Congress+Center+GmbH/@52.5206732,13.4165195,15z/data=!4m2!3m1!1s0x0:0xd2a15220241f2080)（[酒店选项](http://www.parkinn-berlin.de/)）
- [旧金山](https://www.eventbrite.com/e/coreos-fest-san-francisco-satellite-event-tickets-22705108591)卫星活动，地点 [111 Minna Gallery](https://www.google.com/maps/place/111+Minna+Gallery/@37.7873222,-122.3994124,15z/data=!4m2!3m1!1s0x0:0xb55875af8c0ca88b?sa=X&ved=0ahUKEwjZ8cPLtL7MAhVQ5GMKHa8bCM4Q_BIIdjAN)

了解更多：[coreos.com/fest/](https://coreos.com/fest/)，或在 Twitter 上关注 [@CoreOSFest](https://twitter.com/coreosfest) 与 #CoreOSFest

## 总结

- 这份议程本身就是一份 2016 年中的技术切片：性能与规模化、持续交付、容器运行时（rkt）、访问控制（dex）四条线同时出现在一个 Kubernetes 轨道里。
- 「I have Kubernetes, now what?」这个标题精准点出了当时的普遍状态——集群能跑起来了，但缺少上层的交付与运维方法。
- rkt 相关演讲占了两场（柏林一场、旧金山一场），说明当年容器运行时仍是开放竞争格局；这一格局后来随 CRI 与 OCI 的标准化而收敛。
- 两地联动（柏林主会场 + 旧金山卫星活动）是当时跨大西洋社区活动的常见做法，也解释了为什么同一主题会有不同讲者。
- 这类通告的时效性极强：票务、日程、场地链接基本都已完成使命，可复用的只有议题清单所反映的关注点。
