# 如何用 AWS 与 Grafana Cloud 免 agent 查询私有网络数据

> 原文标题：How to query private network data without an agent using AWS and Grafana Cloud
> 原文链接：https://grafana.com/blog/private-datasource-connect-aws-privatelink-amazon-vpc-lattice/
> 发布日期：2024-12-03

---


## 核心要点

- 这意味着你的团队不再需要把一大段 IP 地址加入白名单；相反，你可以在 AWS 网络内部安全地查询数据并发送告警，在最小化外部威胁暴露的同时满足各行业的合规标准
- 连接私有网络或 Amazon Virtual Private Cloud（Amazon VPC）中的数据源时，需要额外留意网络安全配置，以防意外的网络暴露
- 幸运的是，有一些工具可以帮助防范这些风险
- 你可以使用 Private Data Source Connect（PDC）从 Grafana Cloud 查询受网络保护的数据源
- 而如果你想在 AWS VPC 资源与 Grafana Cloud 之间建立安全高效的集成，这个过程现在变得简单多了

## 导读

***注***：*截至 2025 年 8 月，此功能的 private preview 已经结束。该功能允许 Grafana Cloud 用户使用 AWS PrivateLink 和 Amazon VPC Lattice 建立私有连接，而无需在 AWS 环境中部署 Private Data Source Connect（PDC）agent。我们目前没有进一步开发它的计划。我们建议改用基于 PDC agent 的方案，详见[文档](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/private-data-source-connect/pdc-agent-aws-privatelink/?pg=private-datasource-connect-aws-privatelink-amazon-vpc-lattice&plcmt=in-text)。*（全文分 2 个小节展开。）

---

连接私有网络或 Amazon Virtual Private Cloud（Amazon VPC）中的数据源时，需要额外留意网络安全配置，以防意外的网络暴露。例如，如果你想查询某个受网络保护的数据源——比如托管在本地私有网络中的 MySQL 数据库或 Elasticsearch 集群——你就需要把网络开放给来自一段 IP 范围的入站查询。

幸运的是，有一些工具可以帮助防范这些风险。你可以使用 Private Data Source Connect（PDC）从 Grafana Cloud 查询受网络保护的数据源。我们[去年](https://grafana.com/blog/2023/10/05/unify-and-query-private-network-data-in-grafana-cloud-private-data-source-connect-is-now-ga/?pg=private-datasource-connect-aws-privatelink-amazon-vpc-lattice&plcmt=in-text)已在 Grafana Cloud 的所有层级中推出了这一能力。而如果你想在 AWS VPC 资源与 Grafana Cloud 之间建立安全高效的集成，这个过程现在变得简单多了。

**PDC 现在可以使用 AWS PrivateLink 和 Amazon VPC Lattice 建立私有连接，绕过公共互联网，也无需在 AWS 环境中部署 PDC agent。**

这一新功能[在 AWS re:Invent 上宣布](https://aws.amazon.com/about-aws/whats-new/2024/12/access-vpc-resources-aws-privatelink/)，现已进入 private preview。这意味着你的团队不再需要把一大段 IP 地址加入白名单；相反，你可以在 AWS 网络内部安全地查询数据并发送告警，在最小化外部威胁暴露的同时满足各行业的合规标准。你还能用熟悉的 Grafana dashboard 更快速、更容易地对私有数据做可视化和告警。

## 关键特性与收益

**1. 精细化控制**：把资源共享给你的 Grafana Cloud stack，之后即可作为 Grafana 数据源使用。对这些资源的所有查询都会走 AWS PrivateLink。对这些共享资源的访问权完全在你掌控之中——你随时可以撤销访问。

**2. 增强的安全性**：借助 AWS PrivateLink 和 VPC Lattice，数据流经安全的私有网络，降低数据被截获的风险，并确保符合 GDPR、HIPAA 等法规要求。

**3. 优化的性能**：AWS PrivateLink 可靠、低延迟的通路带来更好的响应能力和效率，从而改善 Grafana dashboard 的整体使用体验。

**4. 易于集成**：Grafana Cloud 中的 PDC 简化了连接 AWS 托管数据源的过程，无需复杂的 VPN 配置，配置流程直截了当。

**5. 成本效益**：所有流量都留在你的 AWS 网络内，省去了数据经公共互联网传输的出网（egress）费用。

下图对比了「无 agent」的 PDC over PrivateLink 与传统的公网白名单方式：

```
  传统方式（需开放入站）                        PDC + PrivateLink（无 agent）

  ┌──────────────┐                        ┌──────────────┐
  │Grafana Cloud │                        │Grafana Cloud │
  └──────┬───────┘                        └──────┬───────┘
         │ 公网 IP 段需加白名单                   │ 私有连接
         │ 数据出网计费                           │ （PrivateLink）
         ▼                                       ▼
  ┌──────────────────────┐               ┌──────────────────────┐
  │ 防火墙 / 安全组      │               │ VPC Lattice 资源     │
  │  ┌────────────────┐  │               │  ┌────────────────┐  │
  │  │ MySQL / ES ... │  │               │  │ MySQL / ES ... │  │
  │  └────────────────┘  │               │  └────────────────┘  │
  └──────────────────────┘               └──────────────────────┘
        暴露面大、成本高                        暴露面小、无出网费
```

## 了解更多关于 Grafana Cloud 中 PDC 与 AWS PrivateLink 的信息

PDC 中基于 AWS PrivateLink 和 VPC Lattice 的这项能力目前处于 private preview。如果你有兴趣了解更多，[请联系 Grafana Labs 团队](https://docs.google.com/forms/d/e/1FAIpQLSeYOWQDHVFmHJXsqXL63lHtTWhD2fmJhrFAVhgr1C4pXP8bkA/viewform)。

想进一步了解 PDC，请查阅我们的 [Private Data Source Connect 文档](https://grafana.com/docs/grafana-cloud/private-data-source-connect/?pg=blog&plcmt=body-txt)。关于 AWS 的更多产品信息，请查阅 [AWS PrivateLink 文档](https://docs.aws.amazon.com/vpc/latest/privatelink/what-is-privatelink.html)与 [Amazon VPC Lattice 页面](https://docs.aws.amazon.com/vpc-lattice/latest/ug/what-is-vpc-lattice.html)。

> 💡 **译注**：这篇前面那段 2025 年 8 月的补注很重要——它说明这条「无 agent」路线最终没有走下去，官方推荐回到 agent 方案。理解这个转变的关键在于 PDC 的两种拓扑：agent 方案是在你的网络里跑一个小进程、由它主动向外建立反向隧道，因此你的网络**不需要**任何入站开口；而无 agent 路线则依赖 AWS 侧的 PrivateLink/VPC Lattice 资源分享，虽然同样绕开公网，但把配置负担转移到了 AWS 侧的资源授权上。从产品角度看，后者要覆盖多云与非 AWS 环境必须再实现一套等价机制，成本高于收益，这大概是它停掉的原因。

*想了解 Grafana Cloud？[免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)* *即可获得永久免费层。*

---

## 总结

**关键结论**

- 这意味着你的团队不再需要把一大段 IP 地址加入白名单；相反，你可以在 AWS 网络内部安全地查询数据并发送告警，在最小化外部威胁暴露的同时满足各行业的合规标准
- 连接私有网络或 Amazon Virtual Private Cloud（Amazon VPC）中的数据源时，需要额外留意网络安全配置，以防意外的网络暴露
- 幸运的是，有一些工具可以帮助防范这些风险

**行文脉络**

- 关键特性与收益
- 了解更多关于 Grafana Cloud 中 PDC 与 AWS PrivateLink 的信息

*（本段由正文结构与核心要点自动整理。）*
