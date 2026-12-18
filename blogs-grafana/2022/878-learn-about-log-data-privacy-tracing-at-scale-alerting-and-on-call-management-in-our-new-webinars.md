# 在我们的新一期网络研讨会中了解日志数据隐私、大规模链路追踪、告警与 on-call 管理

> 原文标题：Learn about log data privacy, tracing at scale, alerting, and on-call management in our new webinars
> 原文链接：https://grafana.com/blog/learn-about-log-data-privacy-tracing-at-scale-alerting-and-on-call-management-in-our-new-webinars/
> 发布日期：2022-03-16

---

## 核心要点

- 2022 年 3 月共有三场免费研讨会：3 月 17 日 Loki 日志隐私、3 月 23 日 Tempo 大规模链路追踪（EMEA 场）、3 月 24 日统一告警与 on-call 管理。
- 关键前提：按 GDPR、CCPA 等法规，**日志聚合平台本身就是「数据存储」**，因此必须纳入合规评估范围，不能当成只是「存的日志」。
- 大规模链路追踪的瓶颈往往不是写入，而是企业级诉求：访问控制、责任赔付（indemnification）、支持保障——这些是企业版 Grafana Enterprise Traces（GET）的存在理由。
- 告警一场覆盖三条线：8.4 的 enhanced alerting、Prometheus 风格告警与 Grafana Cloud alerting 侧的 unified alerting、以及 Grafana OnCall。
- 三场都由 Grafana Labs 技术专家主讲并带现场 Q&A，全部按需免费观看。

## 导读

这是一篇三场网络研讨会的预告，篇幅不长但信息密度集中在「主题为什么值得听」上。第一场讲 Loki 与日志隐私合规，切入点很实用：日志系统被法规当作 data store，所以隐私评估绕不开它。第二场讲 Tempo 如何在大企业里扩展，重点不在吞吐而在权限与合同保障，并由此引出 GET。第三场把 Grafana 8.4 的告警改动、unified alerting 和 OnCall 串成一条从「产生告警」到「把人叫起来」的链路。文中给出具体日期、时区和报名链接，适合直接照着安排日程。

---

3 月，Grafana Labs 将推出几场[免费网络研讨会](https://grafana.com/videos/?pg=blog&plcmt=body-txt)，讨论可观测性领域最热门的一些话题：用 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 处理日志数据隐私；保护并扩展分布式链路追踪方案；以及当事情出岔子时如何管理告警风暴。

下面详细了解本月 Grafanista 们将主持的直播场次与坦诚的 Q&A。

## [用 Grafana Loki 管理日志数据隐私](https://grafana.com/go/webinar/managing-log-privacy-with-loki/?pg=blog&plcmt=body-txt)

**3 月 17 日（周四）9:30 PDT、12:30 EDT、16:30 UTC**

数据隐私相关的法律复杂且变化迅速。组织往往难以弄清自己的责任、落地正确的隐私策略，以及界定哪些数据必须纳入其中。

按 GDPR、CCPA 等法规，日志聚合平台被视为数据存储（data store），因此必须纳入就绪性评估。在这场研讨会中，Grafana Labs 技术专家 Andrae Middleton 将讲解 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 如何帮助组织满足这些要求。你还会了解到如何对日志应用简单的隐私处理技巧，以及如何把 Loki 集成进企业的隐私策略。

[立即报名！](https://grafana.com/go/webinar/managing-log-privacy-with-loki/?pg=blog&plcmt=body-txt-btn)

## [用 Grafana Tempo 扩展你的分布式链路追踪](https://grafana.com/go/webinar/grafana-tempo-for-distributed-tracing-emea/?pg=blog&plcmt=body-txt)（EMEA）

**3 月 23 日（周三）10:00 CET、09:00 UTC**

如果你在找 2 月那场「[Get started with tracing and Grafana Tempo](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo-emea/?pg=blog&plcmt=body-txt)」研讨会的下一步（现在已可[按需观看](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo-emea/?pg=blog&plcmt=body-txt)），这场会接着聊怎么扩展你的分布式链路追踪方案。

在大型企业内保护和扩展分布式链路追踪工具面临诸多挑战，组织常常需要额外能力，包括访问控制、责任赔付（indemnification）和支持保障。于是有了 Grafana Enterprise Traces（GET）——我们基于 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 构建的、可扩展且安全的自管理链路追踪服务。

Grafana Labs 技术专家 Aengus Rooney 会先回顾[用 Grafana Tempo 做链路追踪](https://grafana.com/blog/2022/01/25/grafana-tempo-1.3-released-backend-datastore-search-auto-forget-compactors-and-more/?pg=blog&plcmt=body-txt)，然后现场演示 [Grafana Enterprise Traces](https://grafana.com/docs/enterprise-traces/latest/?pg=blog&plcmt=body-txt)（GET），展示企业如何在大规模下运营 GET，同时利用内置的 Grafana 界面轻松管理权限与设置、把所需资源的访问权授予具体人员，而不牺牲成本。

[立即报名！](https://grafana.com/go/webinar/grafana-tempo-for-distributed-tracing-emea/?pg=blog&plcmt=body-txt-btn)

## [Grafana 中的统一告警与 on-call 管理](https://grafana.com/go/webinar/unified-alerting-and-on-call-management/?pg=blog&plcmt=body-txt)

**3 月 24 日（周四）9:30 PDT、12:30 EDT、16:30 UTC**

Grafana、Prometheus 与 Alertmanager 这套[组合](https://grafana.com/blog/2020/02/25/step-by-step-guide-to-setting-up-prometheus-alertmanager-with-slack-pagerduty-and-gmail/?pg=blog&plcmt=body-txt)是产生告警的事实标准，但在本场研讨会中，我们会探讨 Grafana 用户的其他常见告警选项。

Grafana Labs 技术专家 Charity Anderson 将讲解 [Grafana 8.4 增强的告警功能](https://grafana.com/blog/2022/02/17/grafana-8.4-release-new-panels-better-query-caching-increased-security-accessibility-features-and-more/?pg=learn-about-log-data-privacy-tracing-at-scale-alerting-and-on-call-management-in-our-new-webinars&plcmt=in-text#enhanced-alerting-features?pg=blog&plcmt=body-txt)，以及它们如何改善使用传统 Grafana dashboard 告警的体验。对于使用 Prometheus 风格告警和 [Grafana Cloud alerting](https://grafana.com/docs/grafana-cloud/alerts/grafana-cloud-alerting/?pg=blog&plcmt=body-txt) 的用户，我们还会展示[统一告警（unified alerting）](https://grafana.com/go/webinar/intro-to-unified-alerting-in-grafana/?pg=blog&plcmt=body-txt)如何让直接在 Grafana 内管理告警比以往更容易。最后，我们会介绍 [Grafana OnCall](https://grafana.com/blog/2021/11/09/announcing-grafana-oncall/?pg=blog&plcmt=body-txt)——一个易用的 on-call 管理工具，帮助 DevOps 与站点可靠性工程（SRE）团队改善协作，并通过在 Grafana 内集中查看事件，最终更快地解决故障。

[立即报名！](https://grafana.com/go/webinar/unified-alerting-and-on-call-management/?pg=blog&plcmt=body-txt-btn)

*查看我们所有[网络研讨会与可点播的会议视频](https://grafana.com/videos/?pg=blog&plcmt=body-txt)，获取深入演示、深度讨论和实用 Q&A 等内容！*

---

## 总结

- **三场研讨会的共同线索是「从一个工具走到完整链路」**：Loki 讲合规边界、Tempo/GET 讲企业级规模化、告警一场讲从产生告警到把人叫起来，正好是可观测性从「有数据」到「能响应」的三段。
- **日志平台是合规对象，不是法外之地**：GDPR/CCPA 把日志聚合系统定义为 data store，意味着日志的保留期、字段脱敏、访问审计都要像数据库一样对待。
- **分布式追踪的规模问题往往不是技术问题**：访问控制、赔付条款、支持保障这些非功能性诉求，才是在大企业里把 Tempo 推到生产的主要阻力，也是 GET 的商业定位。
- **告警侧 2022 年的主线是「收拢」**：把 dashboard alert、Prometheus 风格规则和 Cloud alerting 统一到 unified alerting 一个入口，再用 OnCall 补上「告警之后」的协作环节。
- 三场都提供现场 Q&A 与按需回放，适合团队一起看后再决定要不要改自己的配置。

> 💡 **译注**：为什么把「日志聚合平台」当成 data store 会改变设计？因为一旦被法规认定为数据存储，日志就不再是「排障用的临时副本」，而要承担保留期限（不能想留多久就留多久）、数据主体权利（用户要求删除时必须能删到日志里）、跨境传输和访问审计等义务。Loki 的 `retention_period` 按 stream 分租户设置、以及 label 里不宜放高基数个人标识，都是在这个前提下才显得必要——它不是性能建议，而是合规约束。
