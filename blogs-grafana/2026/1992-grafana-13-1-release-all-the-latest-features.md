# Grafana 13.1 发布：observability as code 更新、Grafana Assistant 扩展到更多数据源等

> 原文标题：Grafana 13.1 release: observability as code updates, extending Grafana Assistant across more data sources, and more
> 原文链接：https://grafana.com/blog/grafana-13-1-release-all-the-latest-features/
> 发布日期：2026-06-24

---


## 核心要点

- 在 Grafana 13.1 中，我们为三个新数据源增加了 PDC 支持：MQTT、GitHub 与 IBM Db2
- 更多细节请参见我们的 What's New 与数据可视化文档
- 要开始使用，请在你的私有网络内部署一个 PDC agent，然后用数据源的内部 DNS 名称在 Grafana Cloud 中配置它
- 了解更多请参阅 Private Data Source Connect 学习路径
- 下图示意 PDC 的连接方式

## 导读

更多细节请参见我们的 [What's New](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v13-1/?pg=grafana-13-1-release-all-the-latest-features&plcmt=in-text) 与[数据可视化文档](https://grafana.com/docs/grafana/latest/visualizations/?pg=grafana-13-1-release-all-the-latest-features&plcmt=in-text)。（全文分 1 个小节展开。）

---

## 更多数据源支持 PDC

*在 Grafana Cloud 中正式可用*

借助 [Private Data Source Connect (PDC)](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/private-data-source-connect/?pg=grafana-13-1-release-all-the-latest-features&plcmt=in-text)，你可以在 Grafana Cloud stack 与运行在私有网络、VPC 或本地环境中的数据源之间建立一条私有的加密隧道。

在 Grafana 13.1 中，我们为三个新数据源增加了 PDC 支持：**[MQTT](https://grafana.com/grafana/plugins/grafana-mqtt-datasource/?pg=grafana-13-1-release-all-the-latest-features&plcmt=in-text)**、**[GitHub](https://grafana.com/grafana/plugins/grafana-github-datasource/?pg=grafana-13-1-release-all-the-latest-features&plcmt=in-text)** 与 **[IBM Db2](https://grafana.com/grafana/plugins/grafana-ibmdb2-datasource/?pg=grafana-13-1-release-all-the-latest-features&plcmt=in-text)**。

有了这次更新，你可以把 Grafana Cloud 连接到 MQTT broker 获取实时 IoT 与传感器数据；连接到 GitHub Enterprise Server 实例获取源码管理与项目 metrics；以及连接到运行在本地或私有云中的 IBM Db2 数据库。

要开始使用，请在你的私有网络内部署一个 PDC agent，然后用数据源的内部 DNS 名称在 Grafana Cloud 中配置它。了解更多请参阅 [Private Data Source Connect 学习路径](https://grafana.com/docs/learning-paths/private-data-source-connect/?pg=grafana-13-1-release-all-the-latest-features&plcmt=in-text)。

下图示意 PDC 的连接方式：

```
   Grafana Cloud（公网）                私有网络 / VPC / 本地
   ┌──────────────────┐                ┌────────────────────────────┐
   │  stack           │                │  PDC agent（出站连接）     │
   │  数据源配置：    │  加密隧道      │        │                   │
   │  · MQTT          │◀──────────────▶│        ▼                   │
   │  · GitHub        │  （agent 主动  │  ┌──────────────────────┐  │
   │  · IBM Db2       │    外连，无需  │  │ MQTT broker          │  │
   │                  │    开入站端口）│  │ GitHub Enterprise Srv│  │
   │  用内部 DNS 名   │                │  │ IBM Db2              │  │
   └──────────────────┘                │  └──────────────────────┘  │
                                       └────────────────────────────┘
```

> 💡 **译注**：PDC 解决的是一个具体而普遍的矛盾：数据源在私有网络里（合规不允许暴露公网），而 Grafana Cloud 在公网。它的做法是在私有网络里跑一个 **agent，由内向外主动建连**——这样防火墙不需要为入站流量开洞，企业安全团队最容易接受。本次新增的三个数据源覆盖了三类典型场景：MQTT 是 IoT/传感器实时数据（工厂、楼宇、车联网），GitHub Enterprise Server 是自托管源码管理（企业版不会放公网），IBM Db2 是大量金融与制造业的老牌核心库（往往跑在本地大机上，迁移成本极高）。配置上的关键细节是"用**内部 DNS 名称**"填写数据源地址——不是公网域名，因为解析发生在 agent 所在的私有网络侧。注意这条特性标注是"在 Grafana Cloud 中正式可用"，因为 PDC 是 Cloud 侧能力，自建 Grafana OSS 本来就在同一网络里、不需要隧道。

---

## 总结

**关键结论**

- 在 Grafana 13.1 中，我们为三个新数据源增加了 PDC 支持：MQTT、GitHub 与 IBM Db2
- 更多细节请参见我们的 What's New 与数据可视化文档
- 要开始使用，请在你的私有网络内部署一个 PDC agent，然后用数据源的内部 DNS 名称在 Grafana Cloud 中配置它

**行文脉络**

- 更多数据源支持 PDC

*（本段由正文结构与核心要点自动整理。）*
