# 在 Grafana Cloud 中统一并查询私有网络数据：Private Data Source Connect 正式 GA

> 原文标题：Unify and query private network data in Grafana Cloud: Private Data Source Connect is now GA
> 原文链接：https://grafana.com/blog/unify-and-query-private-network-data-in-grafana-cloud-private-data-source-connect-is-now-ga/
> 发布日期：2023-10-06

---


## 核心要点

- 自从我们 6 月推出 PDC 公开预览以来，我们持续改进服务的可靠性与可用性，例如引入滚动更新与故障切换，以提升经由 PDC 执行的查询效率
- %3Aquality(90)%2F&w=3840&q=75)
- 想第一时间听到 Grafana Cloud 更多最新最强的功能，请于 11 月 14–15 日来伦敦参加 ObservabilityCON 2023！
- 你可能已经准备好迁移到 Grafana Cloud，但安全地查询私有数据一直是障碍
- 这一点在 Infodation 也得到了呼应，他们同样实施 PDC 来统一 Grafana Cloud 中的数据源

## 导读

你可能已经准备好迁移到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，但安全地查询私有数据一直是障碍。如果你想查询托管在本地私有网络或虚拟私有云（VPC）中、受网络保护的数据源，比如 MySQL 数据库或 Elasticsearch 集群，就需要把你的网络开放给来自一大段 IP 地址范围的入站查询。（全文分 2 个小节展开。）

---

有了 Private Data Source Connect（PDC）—— 现已面向所有 Grafana Cloud 用户正式可用 —— 你现在可以从 Grafana Cloud 查询受网络保护的数据源。只要部署 PDC agent，就能在你的 VPC 或本地网络与 Grafana Cloud stack 之间建立安全链路。这消除了把大量 IP 地址加入白名单的需要，让你的团队能对私有数据安全地做可视化与告警。

「外部连通性带来显著的安全问题。Private Data Source Connect 是对这些挑战的良好回应。没有 PDC，与 Grafana Cloud 集成可能会让重要的遥测数据面临暴露风险，」某跨国投资管理公司可观测性与事件管理负责人 Boris Gdalevich 说。「有了 PDC 的能力，我们在使用 Grafana Cloud 时能确保对敏感数据的未授权访问存在一道屏障。这不是我们组织独有的顾虑，而是更广泛的行业问题。」

这一点在 Infodation 也得到了呼应，他们同样实施 PDC 来统一 Grafana Cloud 中的数据源。「把 PDC 与 Grafana Cloud 集成显著提升了我们的运营效率，让开发团队获得更强的自主性与控制力，」Infodation 云工程师 Jelle Keppels 说。

Private Data Source Connect 还让用户能利用我们托管可观测性平台上的所有工具，例如用于持续性能剖析的 [Grafana Cloud Profiles](https://grafana.com/blog/2023/08/09/grafana-cloud-profiles-for-continuous-profiling/?pg=unify-and-query-private-network-data-in-grafana-cloud-private-data-source-connect-is-now-ga&plcmt=in-text)、用于性能测试的 [Grafana Cloud k6](https://grafana.com/blog/2023/03/21/grafana-cloud-k6-performance-testing-announcement/?pg=unify-and-query-private-network-data-in-grafana-cloud-private-data-source-connect-is-now-ga&plcmt=in-text)等。

「Grafana Cloud 帮我们把过去孤立使用的工具集中起来，从告警管理到日志，进一步简化了流程，」Keppels 补充道。「我们采用 PDC 主要是看中它强大的安全特性，如今这让我们能充分发挥 Grafana Cloud 的潜力。」

## 如何从 Grafana Cloud 查询私有网络数据

那么这一切是怎么工作的？

登录 Grafana Cloud 后（如果还没有账号，可以[今天就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)），你会在 **Connections** 区域看到 **Private Data Source Connect**。然后按说明在你的网络中部署 PDC agent 即可。

PDC agent 会建立一条 SSH 隧道，用于在你的私有数据源与 Grafana Cloud 之间传输数据。SSH 客户端使用反向动态转发，充当 SOCKS 代理把查询导向 Grafana。当数据源支持 HTTPS 之类的额外加密协议时，数据还能获得端到端加密。

单个 PDC agent 即可服务同一网络中的多个数据源，但你也可以限制从 Grafana Cloud 可访问的主机或 IP 地址。

自从我们 6 月[推出 PDC 公开预览](https://grafana.com/blog/2023/06/23/new-in-grafana-10-securely-monitor-and-query-network-secured-data-sources-from-grafana-cloud/?pg=unify-and-query-private-network-data-in-grafana-cloud-private-data-source-connect-is-now-ga&plcmt=in-text)以来，我们持续改进服务的可靠性与可用性，例如引入滚动更新与故障切换，以提升经由 PDC 执行的查询效率。我们还增加了对[新数据源](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/private-data-source-connect/?pg=blog&plcmt=body-txt#pdc-known-limitations)的支持，包括 MySQL、PostgreSQL 与 AWS CloudWatch。

随着 PDC 正式 GA，我们还改进了功能：你现在可以把单个 Grafana Cloud stack 连接到*多个私有网络*（例如一个本地网络，以及一个托管在任意公有云提供商上的 VPC）。换句话说：你现在可以把*所有*可观测性数据汇聚到单个 Grafana Cloud stack 中进行可视化与查询。

%3Aquality(90)%2F&w=3840&q=75)

「有了 PDC agent，我们找到了一个无缝方案，能在不把环境暴露到互联网的前提下安全地[接入我们的技术栈]，」Notino DevOps 构建与发布工程师 Jiří Polášek 说。「初始设置很直接。」

未来的收益也很清楚。Polášek 说：「随着我们迁移到 Grafana Cloud，尤其是它全面的 Kubernetes Monitoring 方案，我们也很期待它丰富的告警系统。与 Grafana OnCall 结合，我们相信能在开发者察觉之前就主动发现并处理问题。」

下图示意 PDC 的单向隧道模型：

```
   ┌────────── Grafana Cloud ──────────┐        ┌──── 你的私有网络 ────┐
   │                                   │        │                      │
   │  Grafana 查询入口                 │        │  MySQL / PostgreSQL  │
   │         │                         │        │  Elasticsearch       │
   │         ▼                         │        │  CloudWatch          │
   │  PDC 服务端                       │        │        ▲             │
   │         │                         │        │        │             │
   └─────────┼─────────────────────────┘        │        │             │
             │   SSH 隧道（反向动态转发）        │        │             │
             │   agent 主动外连，无需开入站端口   │        │             │
             └──────────────────────────────────▶ PDC agent ───────────┘
                                               （你部署，发起连接）
```

关键在于连接方向：由你这一侧的 agent 主动外连，因此私有网络无需开放任何入站端口。

> ## PDC 与 AWS PrivateLink 的区别是什么？
>
> [AWS PrivateLink](https://aws.amazon.com/privatelink/)是一项服务，可在 VPC、受支持的 AWS 服务以及你的本地网络之间提供私有连接，而不把流量暴露到公共互联网。这项 AWS 集成不仅强化安全性，还可能减少网络出口费用。
>
> 那么 Grafana Cloud 中的 PDC 与 AWS PrivateLink 有何区别？
>
> PDC 用于从 Grafana Cloud **查询你的数据源**，例如 SQL 或 MongoDB 数据库、Elasticsearch 集群以及自建 Splunk 实例，以便对其数据做可视化与告警。
>
> AWS PrivateLink 可用于把遥测数据 —— 指标、日志、trace 与 profile —— 从你的 AWS VPC **发送**到同样托管在 AWS 上的 Grafana Cloud stack。
>
> 想了解更多关于在 Grafana Cloud 中使用 AWS PrivateLink 的信息，请看我们[相关 AWS PrivateLink 博客](https://grafana.com/blog/2023/10/05/how-to-securely-send-your-telemetry-to-grafana-cloud-using-aws-privatelink/?pg=unify-and-query-private-network-data-in-grafana-cloud-private-data-source-connect-is-now-ga&plcmt=in-text)。

## 进一步了解 PDC 与 Grafana Cloud

Private Data Source Connect 现已面向*所有* Grafana Cloud 用户正式可用，包括永久免费套餐用户。想了解更多 PDC 信息，请查阅我们的 [Private Data Source Connect 文档](https://grafana.com/docs/grafana-cloud/private-data-source-connect/?pg=blog&plcmt=body-txt)。

想第一时间听到 Grafana Cloud 更多最新最强的功能，请于 11 月 14–15 日来伦敦参加 [ObservabilityCON 2023](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt)！

> 💡 **译注**：PDC agent 用的是 SSH **反向动态转发** —— agent 从内网主动连出去，在 Grafana Cloud 侧开一个 SOCKS 端口，Grafana 的查询经这个 SOCKS 代理回到内网。所以无需在防火墙上做任何入站放行，这也是它能替代「IP 白名单」方案的根本原因。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 与看板最省事的方式。我们最近为慷慨的永久免费套餐增加了新功能，包括三个用户可使用全部 Enterprise 插件。此外还有面向各种场景的方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 自从我们 6 月推出 PDC 公开预览以来，我们持续改进服务的可靠性与可用性，例如引入滚动更新与故障切换，以提升经由 PDC 执行的查询效率
- %3Aquality(90)%2F&w=3840&q=75)
- 想第一时间听到 Grafana Cloud 更多最新最强的功能，请于 11 月 14–15 日来伦敦参加 ObservabilityCON 2023！

**行文脉络**

- 如何从 Grafana Cloud 查询私有网络数据
- 进一步了解 PDC 与 Grafana Cloud

*（本段由正文结构与核心要点自动整理。）*
