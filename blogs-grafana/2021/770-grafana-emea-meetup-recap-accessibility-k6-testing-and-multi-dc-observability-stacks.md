# Grafana EMEA Meetup 回顾：无障碍、k6 测试与多 DC 可观测栈

> 原文标题：Grafana EMEA meetup recap: accessibility, k6 testing, and multi-DC observability stacks
> 原文链接：https://grafana.com/blog/grafana-emea-meetup-recap-accessibility-k6-testing-and-multi-dc-observability-stacks/
> 发布日期：2021-10-19

---

## 核心要点

- 2021 年 10 月 5 日举办的首场 EMEA 线上 Grafana Meetup 共 5 个分享，主题从数据「可听化」一路铺到多数据中心可观测栈。
- Grafana Labs 用 sonification（把时间序列转成声音）做无障碍实验：受视障天文学家 Wanda Diaz Merced 用声音理解天文光谱的启发，给 Grafana 告警加上声音维度。
- Pa11y CI 被接入 Grafana 的 CI 流水线：把可访问性指标送进 Grafana 看板做趋势追踪，并在合并前拦住可访问性回归。
- WebAIM 的研究显示其每年检查的 100 万个首页中有 97.4% 存在可检测的 WCAG 失败项——「可检测」意味着这类问题能用自动化在 CI 里持续守住。
- k6 通过 k6 data source 插件或 Prometheus Remote Write 与 Grafana 打通：Grafana 负责可观测性，k6 负责造出被测负载的数据。
- Bram Vogelaar 以 2021 年 3 月 OVH 机房火灾为例论证多 DC 的必要性；Wiard van Rij 则用 Thanos 的全局查询视图把多个集群收口到一个查询入口。

## 导读

这是一篇线上 meetup 的回顾，五个 talk 覆盖了三件互不相关但都属「可观测性外围」的事：让数据对所有人可及（声音化 + CI 里的可访问性门禁）、让测试数据进入观测体系（k6 与 Grafana 打通）、以及让监控本身不因单点故障而失明（多 DC 与 Thanos）。文章没有深入任何一项的技术细节，但给出了每条路线的动机和工具组合，适合用来判断「我们团队下一步该补哪块」。文中的 k6 更新提示还标注了后续产品变化，读的时候要注意时间点。

---

10 月 5 日，我们举办了首场面向 EMEA 地区受众的 Grafana 线上 Meetup。

每场 Grafana meetup 都有来自用户社区和 [Grafana Labs 团队](https://grafana.com/about/careers/?pg=grafana-emea-meetup-recap-accessibility-k6-testing-and-multi-dc-observability-stacks&plcmt=in-text) 的「bite-sized」短演讲。我们希望（哪怕在线上）给社区成员提供彼此连接、分享正在做的事或学到的东西的机会。

如果你有兴趣在将来的 [Grafana Meetup](https://www.meetup.com/topics/grafana/) 上演讲，记得用你的话题想法填写我们的[演讲嘉宾申请表](https://grafana-labs.typeform.com/to/VG7Zhmqp)！

五个 talk 覆盖了很广的话题谱系，从提升无障碍的解决方案，到搭建多 DC 云原生技术栈，这次 EMEA 线上 Meetup 的议程排得满满当当。如果你错过了，下面是每场分享的回顾和对应视频。我们来看看都聊了什么！

## 让数据可以用声音被「听见」

在 Grafana，我们从 Web 标准的角度处理可访问性，同时也在努力寻找让软件更易用的新办法、创新办法。

在一次[内部黑客松](https://grafana.com/blog/2021/10/01/highlights-from-grafana-labs-first-company-wide-hackathon/?pg=grafana-emea-meetup-recap-accessibility-k6-testing-and-multi-dc-observability-stacks&plcmt=in-text)上，住在希腊的 Grafana Labs 软件工程师 Kostas Pelelis 和常驻柏林的工程总监 David Kaltschmidt 尝试用 sonification（声音化）技术让数据变得可及。

他们从一位视障天文学家——了不起的 Wanda Diaz Merced——那里了解到，用声音化去理解天文光谱是可行的。于是他们决定把 Grafana 的[时间序列](https://grafana.com/docs/grafana/next/visualizations/time-series/?pg=grafana-emea-meetup-recap-accessibility-k6-testing-and-multi-dc-observability-stacks&plcmt=in-text)转成音频，并给 Grafana 的告警系统加上声音。

这个特性的下一步包括识别不同的指标、给特定告警分配不同的声音。虽然项目还在「实验阶段」、尚未合并，Kostas 邀请所有人反馈意见：加入 Grafana 社区 Slack 的 `#accessibility` 频道告诉我们你的想法！

## Grafana OSS 里的 A11y 故事：把 Pa11y CI 引入流水线

住在荷兰的 Grafana Labs 软件工程师 Alexa Vargas 分享了 Grafana 最近如何把 Pa11y CI 引入 Grafana 的持续集成流水线。

回应用户的诉求，Grafana 一直在努力让 GUI 更易用。WebAIM 的一项研究显示，他们每年检查的 100 万个首页中有 97.4% 存在可检测的 Web Content Accessibility Guidelines（WCAG）失败项。这些失败包括对比度低的文字、缺失的 ALT 文本、缺失的表单输入标签等等。不过这个问题的关键词是「可检测」——意思是你可以用自动化手段在你的项目里跟踪这些问题。

借助 [Pa11y CI](https://github.com/pa11y/pa11y-ci)，Grafana 能够：

- 收集可访问性指标并送到 Grafana 的 CI 指标看板，以便跟踪长期表现
- 通过尽早发现问题，阻止可访问性回归被合入项目

想看演示，请看 Alexa 的演讲：

## 用 k6 + Grafana 做测试：合起来更好

> 更新：Grafana k6 负载与性能测试现已在 Grafana Cloud 中原生提供。既有 k6 Cloud 客户不受影响，他们会在稍后被迁移到新的体验。[开始使用 Grafana Cloud k6 →](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)

Nicole van der Hoeven 是 k6 的 Developer Advocate，住在荷兰。k6 是 Grafana Labs 家族的[最新成员之一](https://grafana.com/about/press/2021/06/17/grafana-labs-brings-modern-open-source-load-testing-to-observability-with-acquisition-of-k6/?pg=grafana-emea-meetup-recap-accessibility-k6-testing-and-multi-dc-observability-stacks&plcmt=in-text)，为开放、可组合的 [Grafana 可观测性栈](https://grafana.com/products/enterprise/?pg=grafana-emea-meetup-recap-accessibility-k6-testing-and-multi-dc-observability-stacks&plcmt=in-text)带来了可扩展的测试能力。

Grafana 提供可观测性，k6 提供数据。Nicole 演示了怎么用 k6、怎么写贴近真实的负载测试脚本，以及怎么[把 k6 和 Grafana 集成](https://grafana.com/blog/2021/08/23/how-we-use-the-k6-load-testing-tool-for-developing-grafana/?pg=grafana-emea-meetup-recap-accessibility-k6-testing-and-multi-dc-observability-stacks&plcmt=in-text)——用 Grafana 的 [k6 data source 插件](https://grafana.com/grafana/plugins/grafana-k6cloud-datasource/?pg=grafana-emea-meetup-recap-accessibility-k6-testing-and-multi-dc-observability-stacks&plcmt=in-text)或者 [Prometheus Remote Write](https://k6.io/docs/cloud/integrations/prometheus-remote-write/)。

在一场现场 demo 里，Nicole 展示了怎么使用命令行工具（CLI），并论证了在大规模测试和持续测试场景下使用云的能力（以及 [k6 Cloud SaaS 方案](https://k6.io/docs/cloud/)）的理由。

## 从零搭一套多 DC 云原生可观测栈

Bram Vogelaar 职业生涯的第一段是分子生物学家，后来转向用开源技术为同行构建工具和平台。他现在在 The Factory 做 DevOps 云工程师。

他的分享是可观测性入门，以及如何搭建一个高可用监控平台——跨多个数据中心，或者部署在本地。

多 DC 真的是必需的吗？按 Bram 的说法，应该是；他引用了去年 3 月的 [OVH 园区火灾](https://www.reuters.com/article/us-france-ovh-fire-idUSKBN2B20NU)，那场火灾造成了大规模宕机。

Bram 展示了如何跨两个数据中心配置一套监控：指标用 Prometheus，日志用 [Grafana Loki](https://grafana.com/oss/loki/?pg=grafana-emea-meetup-recap-accessibility-k6-testing-and-multi-dc-observability-stacks&plcmt=in-text)，链路用 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=grafana-emea-meetup-recap-accessibility-k6-testing-and-multi-dc-observability-stacks&plcmt=in-text)，再加 Prometheus 的 Alertmanager、[Grafana](https://grafana.com/oss/?pg=grafana-emea-meetup-recap-accessibility-k6-testing-and-multi-dc-observability-stacks&plcmt=in-text) 和 HashiCorp Consul。

![多 DC 观测栈的两种收口方式：Grafana 作为统一查询端点分别查各数据中心的 Prometheus，或者用 Thanos 的全局查询层跨集群聚合。](/images/posts/grafana/770-grafana-emea-meetup-recap-accessibility-k6-testing-and-multi-dc-observability-stacks/01-multi-dc.svg)

## 用 Thanos 统一查询多个集群

Wiard van Rij 是 Fullstaq 的「Buzzword Engineer」，帮助个人、团队和组织应对各种云原生挑战，重点在 Kubernetes 和可观测性。Wiard 也是 [Thanos](https://thanos.io) 团队成员。

Wiard 展示了如何跨集群聚合结果——即使这些集群用的是不同技术栈——办法是引入一个「observee」/ 监控集群，按集中式 endpoint 的方式跑 Grafana，让各个 Prometheus（复数，不是笔误，这是我们在 meetup 上学到的）去连它。这样你就有了一个统一的查询位置，而不用「追着 GUI 跑」。

Thanos 的用途之一，就是提供全局查询视图，或者通过让你跨多个 server 和集群查询 Prometheus 指标来扩展你的 Prometheus / Prometheis 部署。Wiard 还强调了 Thanos 提供的「无限保留期」。

[Thanos.io](https://thanos.io) 上有大量文档可以帮你上手这个项目。Wiard 也活跃在 Grafana 社区 Slack 上，看完他的演讲后有任何问题都可以找他。

> 💡 **译注**：Thanos 能做到「全局视图 + 无限保留」，靠的是把 Prometheus 的本地 TSDB block 上传到对象存储，再由 Querier 层统一检索——这也是它和「联邦（federation）」的关键区别：federation 是上游再抓一次、数据重复存一份，Thanos 则是让历史数据只存一处、按需下推查询。代价是查询路径变长（Querier 要跨 StoreAPI 拉数据），延迟敏感的场景要配缓存或分层 Store 才能压住。

*我们会在 12 月 8 日（周三）回来办下一场 EMEA 版 Grafana 线上 Meetup。在那之前，你可以通过 [grafana.com/about/events](https://grafana.com/about/events/?pg=grafana-emea-meetup-recap-accessibility-k6-testing-and-multi-dc-observability-stacks&plcmt=in-text) 或 [Meetup.com](https://www.meetup.com/pro/grafana) 找到更多活动、网络研讨会和工作坊。*

---

## 总结

- **五个 talk 的共同线索是「别让观测体系自己有盲区」**：数据对人不可及、可访问性回归没人拦、监控自己单点故障，都是同一个问题的不同侧面。
- **无障碍可以工程化**：Pa11y CI 把「97.4% 的站点有 WCAG 失败」这种宏观统计，变成每次 PR 都能拦住的检查项，趋势还能进 Grafana 看板。
- **k6 的定位是「造数据的那一端」**：它不替代 Grafana，而是把负载测试的产物（脚本指标）通过插件或 Remote Write 灌进同一个观测体系。
- **多 DC 的论证方式是具体事故**：OVH 机房火灾这类事件说明「同一栋楼里做副本」不等于高可用，跨数据中心才是。
- **Thanos 解决的是查询收口，不是采集**：数据仍由各集群的 Prometheus 本地写入，Thanos 把跨集群查询和长期保留接在这一层之上。
