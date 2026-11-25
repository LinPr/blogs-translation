# Grafana OnCall OSS 进入维护模式：你的问题我们都答了

> 原文标题：Grafana OnCall OSS in maintenance mode: your questions answered
> 原文链接：https://grafana.com/blog/grafana-oncall-maintenance-mode/
> 发布日期：2025-03-12

---


## 核心要点

- 维护模式意味着我们仍会为关键 bug 以及 CVSS 评分 7.0 及以上的有效 CVE 提供修复
- Grafana OnCall（OSS）依然是完全开源的，采用 AGPLv3 许可
- 该连接将于 2026-03-24 弃用，因此你需要迁移到替代的通知方案
- 截至今天（2025-03-11），Grafana OnCall（OSS）处于维护模式
- 它将在一年后的 2026-03-24 被归档

## 导读

*在 Grafana Labs，我们相信要以尊重对待每一个人，而尊重的一个核心方面就是清晰透明的沟通。当我们决定把 Grafana OnCall（OSS）转入维护模式时，我们就知道除了公开声明之外，还会有很多问题。正如当初* *[把核心项目重新授权为 AGPLv3](https://grafana.com/blog/2021/04/20/grafana-loki-tempo-relicensing-to-agplv3/?pg=grafana-oncall-maintenance-mode&plcmt=in-text)* *和* *[宣布 Grafana Mimir](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=grafana-oncall-maintenance-mode&plcmt=in-text)* *时一样，我们请公司里每个人就这一决定提出尖锐问题，而我们团队在这篇文章中给出诚实的回答。*（全文分 17 个小节展开。）

---

## 一句话总结是什么？

截至今天（2025-03-11），[Grafana OnCall（OSS）](http://github.com/grafana/oncall/)处于维护模式。它将在一年后的 2026-03-24 被归档。

你可以在无限期内继续使用任何当前的 OnCall（OSS）部署，但在 2026-03-24 之后，我们的 API、Cloud Connection 以及其他服务将不再与 OnCall（OSS）配合工作。

维护模式意味着我们仍会为关键 bug 以及 CVSS 评分 7.0 及以上的有效 CVE 提供修复。

我们发布这篇博客以及技术文档，是为了给 Grafana OnCall（OSS）用户所需的信息，以及一年的时间来规划其部署的未来。

在此期间，OnCall（OSS）部署将继续工作。这确保所有用户有足够时间做规划、同步与工程改造，而不必再去救另一场火。

Grafana OnCall（OSS）依然是完全开源的，采用 AGPLv3 许可。如果社区决定 fork OnCall 并把它继续下去，我们会以合理的最佳努力支持他们。

同时，我们推出了[全新的统一 Grafana Cloud IRM 应用](https://grafana.com/blog/2025/03/11/oncall-management-incident-response-grafana-cloud-irm/?pg=grafana-oncall-maintenance-mode&plcmt=in-text)，把现有彼此分离的 OnCall（Cloud）与 Incident 应用的功能与工作流整合进 Grafana Cloud 中的一体化体验。

> 💡 **译注**：维护模式（maintenance mode）在这个语境下是有明确定义的：只修关键 bug 和 CVSS ≥ 7.0 的安全漏洞，不接受新功能、不做常规迭代。它与"弃用（deprecated）"和"归档（archived）"是不同的阶段——归档意味着仓库转为只读、不再发布任何更新。

如果你赶时间，可以直接跳到文末的[时间线](#这些变更的时间线是什么)。

## 什么是 Grafana Cloud IRM？

全新的统一 Grafana Cloud IRM 应用把现有彼此分离的 OnCall（Cloud）与 Incident 应用的功能与工作流整合进 Grafana Cloud 中的一体化体验。这让我们能提供一致的 UI/UX、通用的配置模式以及更深的集成。

## 什么是 Grafana Incident？

Grafana Incident 是 Grafana Cloud 中一款闭源、仅云端的事故管理工具，通过聊天、移动端与 Web UI 来管理事故，让事故管理更轻松。其功能包括例行任务自动化、自动异常检测，以及为事后分析自动生成事故时间线。

## 什么是 Grafana OnCall (Cloud)？

Grafana OnCall（Cloud）是 Grafana Cloud 中一款可配置的值班管理工具。它让你收集并分析来自多个监控系统的告警、管理值班表，并确保告警在正确的时间、通过每位工程师偏好的通知渠道，送达正确的工程师。

## 什么是 Grafana OnCall (OSS)？

Grafana OnCall（OSS）是一个功能集与 Grafana OnCall（Cloud）类似的开源项目。迄今为止，它正是支撑 Grafana OnCall（Cloud）的技术。

## 为什么这两个东西同名？

没有好理由。

通常，我们的开源项目有好玩的代号，而产品名非常有描述性。两者总共享同一个首字母。

我们在命名上犯了个错，甚至把我们自己都搞混了，我们会努力不再犯这个错误。

## 为什么做这个改变？

Grafana 的软件之所以成功，原因之一在于我们在可观测性领域拥有最高的功能迭代速度（即便不是最高，也是数一数二）。同时参与 OnCall 与 Incident 的软件工程师早就把"维护两套紧密耦合却又彼此分离的代码库"（一套开源、一套闭源）视为技术债。

## 为什么是现在？

有一些重大架构决策必须做出，我们无法再拖延。要说的话，我们的软件工程师更希望更早做这个决定。

## 你们是要把 OnCall (OSS) 闭源吗？

不是。Grafana OnCall（OSS）将保持完全开源，采用 AGPLv3 许可。

不过，除关键 bug 修复与安全修复之外，我们不再为 Grafana OnCall（OSS）做贡献。

## OnCall (OSS) 会怎样？

OnCall（OSS）现在处于维护模式，将在一年后的 2026-03-24 被归档。

维护模式意味着我们仍会为关键 bug 以及 CVSS 评分 7.0 及以上的有效 CVE 提供修复。

## Grafana Labs 是不是不再投入开源了？

Grafana Labs 依然致力于开源。

[我们的代码](https://github.com/grafana)绝大多数是开源的。我们持续[招聘](https://grafana.com/about/careers/open-positions/?pg=blog&plcmt=body-txt)，并持续把这些新同事投入到开源工作中。在 GitHub 上，Grafana 组织按总 star 数排名第 49，grafana/grafana 仓库全球排名第 119。Grafana Labs 的工程师继续承担着大部分 [Prometheus 工作](https://grafana.com/blog/2024/11/06/prometheus-3.0-and-opentelemetry-a-practical-guide-to-storing-and-querying-otel-data/?pg=grafana-oncall-maintenance-mode&plcmt=in-text)。我们投入大量精力改进 OpenTelemetry——确保 [Prometheus 与 OpenTelemetry 之间的兼容性](https://grafana.com/blog/2023/07/20/a-practical-guide-to-data-collection-with-opentelemetry-and-prometheus/?pg=grafana-oncall-maintenance-mode&plcmt=in-text)、帮助改进易用性与效率、把 [Grafana Beyla](https://grafana.com/blog/2025/02/10/grafana-beyla-2.0-distributed-traces-scalable-kubernetes-deployments-and-more/?pg=grafana-oncall-maintenance-mode&plcmt=in-text#beylas-donation-proposal-to-the-otel-project)（一个基于 eBPF 的自动插桩工具）贡献给上游等等。我们也增加了[上游 OpenTelemetry 岗位的招聘](https://grafana.com/about/careers/open-positions/?pg=blog&plcmt=body-txt)。

## 你们是在逼 OnCall (OSS) 用户迁到 Grafana Cloud 吗？

不是。

我们希望给每个人尽可能多的时间，去做出自己的工程与商业决策。通常被认为是良好实践的做法是：把事故响应系统托管在别处，以防你自己的基础设施发生重大故障——就像大多数状态页（例如 [Grafana 状态页](https://status.grafana.com/?pg=grafana-oncall-maintenance-mode&plcmt=in-text)）通常独立于主基础设施托管与更新那样。

如果你在考虑托管方案，我们当然对哪个工具最健壮、最贴合真正干活的人有自己的看法。

如果你偏好其他托管方案，那也没问题。

如果你偏好开源且自托管的方案，我们希望本文的信息能给你一个不错的起点与充足的时间。

## 我可以直接 fork OnCall (OSS) 吗？

可以。事实上，我们鼓励你这么做。

如果你还没有一个能找到志同道合者、一起协作的公共空间，我们邀请你在 <https://github.com/grafana/oncall/issues/> 提 issue，或在 [https://community.grafana.com/](https://community.grafana.com/?pg=grafana-oncall-maintenance-mode&plcmt=in-text) 开一个讨论帖。

我们不会试图阻止任何人 fork OnCall（OSS），并会在合理可行的范围内支持新的维护者。

## OnCall (OSS) 采用什么许可？

OnCall（OSS）采用 AGPLv3 许可。

## Grafana IRM 移动端 App 会继续与 OnCall (OSS) 配合工作吗？

会，Grafana IRM 移动端 App 将继续与自托管的 OnCall（OSS）栈配合工作，直至 2026-03-24。在此期间，App 中会有横幅提示用户并链接到我们的迁移指南。

我们也承诺在此日期之前保持 API 与 Grafana IRM 移动端 App 的向后兼容。然而，无限期为该移动端 App 提供支持并不可行，有两个关键原因：

1. **长期 API 兼容性**：如今发布到应用商店的 App 同时服务于 OnCall（OSS）与 Grafana Cloud IRM，这使得为 OSS API 维持向后兼容越来越困难。
2. **推送通知中继**：Grafana OnCall（OSS）目前依赖 Grafana Cloud 作为推送通知中继，而这类 Cloud Connection 功能整体支持也将在 2026-03-24 结束。（更多信息见下一问。）

## 短信、电话与推送通知还能与 Grafana OnCall (OSS) 一起用吗？

Grafana OnCall（OSS）目前依赖与 Grafana Cloud 的 [Cloud Connection](https://grafana.com/docs/oncall/latest/set-up/open-source/?pg=grafana-oncall-maintenance-mode&plcmt=in-text#cloud-connection-update) 来支持短信、电话与推送通知。该连接将于 **2026-03-24** 弃用，因此你需要迁移到替代的通知方案。

对于电话与短信通知，你可以选择以下之一：

- **使用第三方服务商** —— 配置 **Twilio**、**Exotel** 或 **Zvonok** 来发送短信与电话。更多信息见我们的[文档](https://grafana.com/docs/oncall/latest/set-up/open-source/?pg=blog&plcmt=body-txt#supported-phone-providers)。
- **使用 webhook** —— 让 OnCall（OSS）通过自托管方案触发自定义的短信与电话工作流。

更多细节请参考[文档](https://grafana.com/docs/oncall/latest/manage/notify/?pg=blog&plcmt=body-txt)。

对于推送通知，我们最近合并了一项[改动](https://github.com/grafana/oncall/pull/5426)，允许在个人通知规则中使用出站 webhook。这使得可以用 Pushover、Gotify 或 ntfy 等第三方服务继续接收推送通知（包括那些能覆盖"请勿打扰"的通知）。

更多细节请参考[文档](https://grafana.com/docs/oncall/latest/manage/notify/push-notifications/?pg=blog&plcmt=body-txt)。

## 这些变更的时间线是什么？

2025-03-06：向使用 Grafana OnCall（OSS）的 Grafana Cloud 客户发送内部信息
2025-03-11：宣布 Grafana Cloud IRM 统一应用
2025-03-11：公开宣布 Grafana OnCall（OSS）进入维护模式，仅修复关键 bug 与 CVSS 评分 7.0 及以上的有效 CVE
2025-04-21：Grafana OnCall（Cloud）应用下线，客户可使用 Grafana Cloud IRM 应用
2025-04-21：Grafana Incident 应用下线，客户可使用 Grafana Cloud IRM 应用
2026-03-24：Grafana OnCall（OSS）被归档
2026-03-24：Grafana OnCall（OSS）的 Cloud Connection 被禁用

下图示意各组件的时间线与依赖关系：

```
 2025-03      2025-04-21              2026-03-24
   │             │                       │
   ▼             ▼                       ▼
 ┌───────────┐ ┌──────────────────┐ ┌───────────────────────────┐
 │ OSS 进入  │ │ OnCall(Cloud)    │ │ OSS 仓库归档              │
 │ 维护模式  │ │ Incident 应用下线│ │ Cloud Connection 关闭     │
 │           │ │  └▶ 统一并入 IRM │ │  ├ 短信/电话/推送失效     │
 └───────────┘ └──────────────────┘ │  └ 需迁移到第三方服务商   │
                                    └───────────────────────────┘
        仅修关键 bug + CVSS≥7.0 CVE      一年缓冲期，仓库仍只读可用
```

真正需要留意的是 2026-03-24 这一天：代码本身仍可运行，但"经由 Grafana Cloud 发送通知"这条依赖会断，自托管用户必须在那之前接上自己的 Twilio/Exotel/Zvonok 或 webhook 方案。

---

## 总结

**关键结论**

- 维护模式意味着我们仍会为关键 bug 以及 CVSS 评分 7.0 及以上的有效 CVE 提供修复
- Grafana OnCall（OSS）依然是完全开源的，采用 AGPLv3 许可
- 该连接将于 2026-03-24 弃用，因此你需要迁移到替代的通知方案

**行文脉络**

- 一句话总结是什么？
- 什么是 Grafana Cloud IRM？
- 什么是 Grafana Incident？
- 什么是 Grafana OnCall (Cloud)？
- 什么是 Grafana OnCall (OSS)？
- 为什么这两个东西同名？
- 为什么做这个改变？
- 为什么是现在？

*（本段由正文结构与核心要点自动整理。）*
