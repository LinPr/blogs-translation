# 大学如何用 Grafana 看板保存与保护数字资产

> 原文标题：How universities preserve and protect digital assets with Grafana dashboards
> 原文链接：https://grafana.com/blog/how-universities-preserve-and-protect-digital-assets-with-grafana-dashboards/
> 发布日期：2023-09-23

---


## 核心要点

- 虽然我们的 Grafana 实例只对成员开放，但借助 Grafana 10 新增的 public dashboards 功能，我们公开了一个看板
- 得益于 Grafana 开箱即用的指标、日志、看板与告警，我们开发看板的时间缩短为原来的 1/10，安全性也显著提升
- 在过去二十年中，它已被证明是健壮的 P2P 数字保存方案，并获得认证专家的最高评级
- %3Aquality(90)%2F&w=3840&q=75)
- 从设计上看，LOCKSS 网络的 P2P 架构使其真正去中心化，并对内外部攻击都具有很强的韧性

## 导读

*Anthony Leroy 自 2011 年起在[布鲁塞尔自由大学](https://www.ulb.be/)（比利时）图书馆担任软件工程师。他负责大学图书馆的数字化基础设施与数字保存项目，协调 SAFE 分布式保存网络的活动 —— 这是一个由七所合作大学运营的国际 LOCKSS 网络。他是电子与电信工程师，拥有微电子学博士学位（ULB），并与多家产业伙伴合作做了近十年研究。*（全文分 6 个小节展开。）

---

在当今世界，数字资产的保存是组织能面对的最困难任务之一。长期来看，有各种各样的问题会让数据处于风险之中，包括硬件故障、软件过时或自然灾害。但在实践中，数据丢失主要由人为错误、计算机攻击，或财务与组织问题造成。

为解决这些问题，我所在的布鲁塞尔自由大学与另外六所大学一起，搭建了自己的分布式数字保存网络 [SAFE PLN](https://www.safepln.org/)。这个网络的目标是超长期（数十年）归档并保存参与大学的科研成果。我们的馆藏包括科学出版物、学位论文与研究数据。这些数字对象被复制成七份，分散在跨欧洲与加拿大的服务器上，以缓解风险。

这些副本基于斯坦福大学开发的 [LOCKSS](https://www.lockss.org/) 技术自动校验与修复。这款开源软件专门为保护大量分布式数字归档副本、并确保其超长期完整性而构建。在过去二十年中，它已被证明是健壮的 P2P 数字保存方案，并获得认证专家的最高评级。

过去三年，我们一直用 [Grafana OSS](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 监控网络状态。Grafana [看板](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt)提供了关键的可见性、透明度与安全性 —— 这些对我们的数字保存方案不可或缺。

配合 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 与 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)，我们的 [Grafana](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt) 看板为所有成员提供网络状态的全局与细粒度视图，让每个参与者都能实时跟踪自己归档副本的状况。网络中的问题会被即时发现并上报，从而让我们快速反应。

此前我们开发过自己的监控应用，但维护和更新都很困难。Grafana 对我们来说是颠覆性的：它提供了健壮、安全且可定制的方案，容易适配我们的需求。

虽然我们的 Grafana 实例只对成员开放，但借助 [Grafana 10 新增的 public dashboards 功能](https://grafana.com/blog/2023/06/13/grafana-10-release-all-the-new-features-to-know/?pg=how-universities-preserve-and-protect-digital-assets-with-grafana-dashboards&plcmt=in-text#share-grafana-dashboards-with-public-dashboards)，我们[公开](https://dashboard.safepln.org/public-dashboards/3c5442776069490992e93ab5767e8482)了一个看板。

%3Aquality(90)%2F&w=3840&q=75)

本文中，我会解释我们如何搭建这套方案，用 Grafana 为 LOCKSS 网络提供可观测性，并介绍我们看板的功能。

## 背景基础

对许多组织来说，缓解数据丢失风险的常识做法是给数字资产做多份归档副本，并把它们分散在多个被认为不受自然灾害影响的地点。

问题在于，单个机构 —— 尤其在学术或文化遗产领域 —— 通常不太可能拥有构建这种高效分布式保存方案所需的人力与技术资源。但如果一批需求相近的机构联合起来，就能组建一个充满各自归档副本的网络，每个网络节点都为其他节点维护副本。

拥有分布式副本是有帮助的，但还不足以确保数据保存。LOCKSS 技术加入了关键一环：它实现了一套精巧的完整性校验与修复协议，基于使用 proof-of-work 的去中心化共识机制。该协议让每个保存节点通过与网络中维护副本的其他节点定期进行完整性校验轮询（poll），确保自身归档完好，并在需要时修复。

目前有十几个[网络](https://www.lockss.org/join-lockss/networks)在使用 LOCKSS，范围、目标与治理模型各不相同，用于保存特定内容。这些网络构成了一个活跃且不断增长的社区，最近还开始共享与开发[通用工具](https://github.com/Cross-PLN-Technical-Working-Group)。

从设计上看，LOCKSS 网络的 P2P 架构使其真正去中心化，并对内外部攻击都具有很强的韧性。但同样出于这个原因，监控网络中的活动也相当困难。

理想情况下，组织的数字档案管理员希望回答以下问题：

- 我的馆藏是否完好，并且已在预期站点完成复制？
- 网络运行是否正常？（是不是防火墙挡了流量？所有节点都活着吗？）
- 我的副本是否不得不被修复？

同时，能够保留整个网络的历史记录也很重要，这样可以追溯过去发生的一切，并用于审计目的。

## 让 Grafana 看板适配所有 LOCKSS 网络

为满足我们网络的分布式数字保存需求，最初我们开发了一套包含两部分的监控应用：

- 一个 Java 应用，通过专用 API 从各保存节点收集状态数据，存入 Postgres 数据库
- 一个基于 Apache Wicket Java 框架的看板 Web 应用

我们对那个后台守护进程（daemon）非常满意，但很快意识到，管理、维护并确保一个自研看板 Web 应用的安全性，对我们团队来说要耗费太多时间与精力。

因此，三年前我们决定用 Grafana 替换那个看板 Web 应用。

得益于 Grafana 开箱即用的指标、日志、看板与告警，我们开发看板的时间缩短为原来的 1/10，安全性也显著提升。除此之外，Grafana 还通过让用户对看板有更多控制权、提供更响应式的界面，大幅提升了体验。

下图示意 SAFE PLN 中数据从各节点汇聚到看板的链路：

```
   保存节点 1..7（欧洲 / 加拿大）          中心侧
   ┌──────────────────────┐
   │ LOCKSS daemon        │──┐
   │ Promtail  ──▶ 日志   │  │  采集
   │ node_exporter ▶ 指标 │  │
   │ DaemonStatusService  │  │
   └──────────────────────┘  │
                             ▼
                    ┌────────────────────┐
                    │ Postgres（状态数据）│
                    │ Loki（日志）        │
                    │ Prometheus（指标）  │
                    └─────────┬──────────┘
                              ▼
                    ┌────────────────────┐
                    │ Grafana OSS        │
                    │ 全局状态 / 节点 /  │
                    │ 馆藏 三类看板      │
                    └─────────┬──────────┘
                              ▼
                    Traefik 反向代理（HTTPS
                    + Let's Encrypt 自动续期）
```

三种数据（状态库、日志、指标）在看板里被拼成同一幅「网络是否健康」的画面。

## LOCKSS 网络看板

我们使用的 LOCKSS 看板基于 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)、[Loki](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt) 与 [Prometheus](https://prometheus.io/)。

它组合了：

- 通过专用 API（DaemonStatusService）从所有网络节点收集到 Postgres 数据库中的保存数据
- 通过 [Promtail agent](https://grafana.com/docs/loki/latest/clients/promtail/?pg=blog&plcmt=body-txt)从每个保存节点完整软件栈收集的日志文件
- 通过 [Node exporter agent](https://prometheus.io/docs/guides/node-exporter/)从每个保存节点收集的性能指标

从 Web 访问 Grafana 通过 [Traefik 反向代理](https://traefik.io/traefik/)组件保护，它处理 HTTPS 流量与 Let's Encrypt 证书的自动续期。

下图是包含所有组件的架构：

%3Aquality(90)%2F&w=3840&q=75)

### 首页亮点

LOCKSS 看板首页为用户提供可用看板的全局视图：

• 一个全局网络状态看板

• 活跃告警摘要

• 每个保存节点的专属看板

• 每个归档馆藏的专属看板

%3Aquality(90)%2F&w=3840&q=75)

## 全局状态 Grafana 看板

这个看板让管理员确认网络运行正常，并快速识别任何问题。带有特定触发条件的自定义告警也分配到所有看板组件上，告警可通过多种可定制渠道（邮件、MS Teams、Slack 等）发送。

在主页看板（见下图）的顶部横幅中，用户可以快速看到关键指标的简明信息。

%3Aquality(90)%2F&w=3840&q=75)

这个面板展示：

- 归档总大小
- 活跃保存节点数量
- 网络中被保存的馆藏数量
- 网络中每份馆藏的平均已验证副本数
- 网络中的平均完整性一致度
- 网络中上次轮询完成至今经过的时间

主页看板还包含一张网络地图，显示活跃 LOCKSS 盒子的位置及其包含的归档馆藏数量。

%3Aquality(90)%2F&w=3840&q=75)

还有一张图表展示每个归档馆藏中归档单元（archival unit）的分布。

%3Aquality(90)%2F&w=3840&q=75)

此外，还有一个展示 LOCKSS 节点配置细节的面板。

%3Aquality(90)%2F&w=3840&q=75)

最后是一张矩阵视图，详细展示网络每个节点中每份归档的完整性状态。

%3Aquality(90)%2F&w=3840&q=75)

## 让看板适配所有 LOCKSS 网络

由于我们希望看板能轻松部署到任何 LOCKSS 网络，我们正在开发一个 Web 应用，按每个网络的具体配置自动生成看板。

安装时，用户只需提供 LOCKSS 网络配置文件的 URL，软件就会自动为网络中的每个节点、每份归档馆藏生成看板。所有看板都来自 JSON 模板。用户还可以提供需要显示在看板上的附加信息。

随后，所有生成的看板与数据源都通过[预置目录（provisioning directory）](https://grafana.com/tutorials/provision-dashboards-and-data-sources/?pg=blog&plcmt=body-txt)提交给 Grafana。

接着，软件用 Docker compose 自动部署一个 Grafana 实例。

%3Aquality(90)%2F&w=3840&q=75)

## 整体收益

多年来，我们发现 Grafana 看板为用户带来许多好处。每天它都：

- 提供关于保存网络状态的业务报告
- 借助自动告警帮助发现网络中的问题
- 通过集中并组合网络中的所有状态信息加快问题解决
- 增强网络的安全性

通过交付可观测性与透明度，Grafana 正帮助保存网络变得更高效，也让任何担心组织数字资产保护的人更安心。

在证明其有效性之后，这套方案正被其他 LOCKSS 网络逐步采用。特别是 [Alabama Digital Preservation Network](https://adpn.org) —— 一个在阿拉巴马与路易斯安那设有节点的全州级 LOCKSS 网络 —— 已实施该方案，并在其网站上发布了看板的公开视图。[MetaArchive Cooperative](https://metaarchive.org/) —— 北美历史最悠久的社区型 LOCKSS 网络，在巴西与西班牙也有成员机构 —— 也在实施该看板的过程中。

> 💡 **译注**：LOCKSS（Lots Of Copies Keep Stuff Safe）的核心思路是「多副本 + 投票比对」：节点定期就同一份内容的哈希互相投票，若某节点内容与多数派不一致，就用多数派的副本修复它。这也解释了看板中「完整一致性」（integrity agreement）这个指标的含义 —— 它衡量的是网络中内容共识的程度，而非简单的可用性。

*想把你的 Grafana 故事和看板分享给社区？给我们发邮件：[stories@grafana.com](mailto:stories@grafana.com)。*

---

## 总结

**关键结论**

- 虽然我们的 Grafana 实例只对成员开放，但借助 Grafana 10 新增的 public dashboards 功能，我们公开了一个看板
- 得益于 Grafana 开箱即用的指标、日志、看板与告警，我们开发看板的时间缩短为原来的 1/10，安全性也显著提升
- 在过去二十年中，它已被证明是健壮的 P2P 数字保存方案，并获得认证专家的最高评级

**行文脉络**

- 背景基础
- 让 Grafana 看板适配所有 LOCKSS 网络
- LOCKSS 网络看板
- 全局状态 Grafana 看板
- 让看板适配所有 LOCKSS 网络
- 整体收益

*（本段由正文结构与核心要点自动整理。）*
