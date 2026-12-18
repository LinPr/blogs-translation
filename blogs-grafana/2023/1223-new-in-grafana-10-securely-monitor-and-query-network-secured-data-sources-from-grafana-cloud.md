# Grafana 10 新特性：从 Grafana Cloud 安全地监控与查询受网络保护的数据源

> 原文标题：New in Grafana 10: Securely monitor and query network-secured data sources from Grafana Cloud
> 原文链接：https://grafana.com/blog/new-in-grafana-10-securely-monitor-and-query-network-secured-data-sources-from-grafana-cloud/
> 发布日期：2023-06-24

---


## 核心要点

- 该特性是近期 Grafana 10 发布的一部分，该版本在 GrafanaCON 2023 上公布
- 3. 在 Grafana Cloud 中使用内部主机名配置数据源，并在每个数据源的配置中启用 secure socks proxy 选项
- 1. 目前每个 Grafana Cloud stack 只能连接一个私有网络，但你可以通过同一条连接访问该网络上的许多数据源
- 2. PDC 目前只适用于一部分 Grafana 数据源，清单见我们的 Grafana Cloud 文档
- 要从 Grafana Cloud 查询这些数据源，你必须把私有网络开放给一批 IP 地址范围，这对很多 IT 安全团队而言完全不可接受

## 导读

该特性是近期 Grafana 10 发布的一部分，该版本在 GrafanaCON 2023 上公布；3. 在 Grafana Cloud 中使用内部主机名配置数据源，并在每个数据源的配置中启用 secure socks proxy 选项；1. 目前每个 Grafana Cloud stack 只能连接一个私有网络，但你可以通过同一条连接访问该网络上的许多数据源。全文分 1 个小节展开。

---

> 2023-10-05 更新：Private Data Source Connect 现已正式可用（GA），对所有 Grafana Cloud 用户开放，包括永久免费档用户。想了解 PDC 的最新更新，请阅读我们[近期的博客文章](https://grafana.com/blog/2023/10/05/unify-and-query-private-network-data-in-grafana-cloud-private-data-source-connect-is-now-ga/?pg=new-in-grafana-10-securely-monitor-and-query-network-secured-data-sources-from-grafana-cloud&plcmt=in-text)。

Grafana 生来就是为了把数据可视化进漂亮的仪表盘，无论这些信息存放在哪里。不过，如果你正考虑用托管的 Grafana Cloud 可观测性栈来可视化数据，可能会撞上一堵墙：网络安全。

问题在于，有些数据源——比如 MySQL 数据库或 Elasticsearch 集群——托管在私有网络中。这些网络可能运行在本地基础设施上，也可能是虚拟私有云（VPC），即在 AWS、GCP 或 Azure 等公有云上运行的隔离网络。

目前，要从 Grafana Cloud 查询这些数据源，你必须把私有网络开放给一批 IP 地址范围，这对很多 IT 安全团队而言完全不可接受。所以挑战就是：如何在不暴露网络的前提下，从 Grafana Cloud 连接你的私有数据？

# 如何用 Grafana Cloud 监控私有网络数据

我们对安全监控私有网络数据的答案是 **Private Data Source Connect（PDC）**，现已在 Grafana Cloud Pro 与 Advanced 中以公开预览形式提供。该特性是近期 [Grafana 10 发布](https://grafana.com/blog/2023/06/13/grafana-10-release-all-the-new-features-to-know/?pg=new-in-grafana-10-securely-monitor-and-query-network-secured-data-sources-from-grafana-cloud&plcmt=in-text)的一部分，该版本[在 GrafanaCON 2023 上公布](https://grafana.com/blog/2023/06/13/grafanacon-2023-a-guide-to-all-the-big-announcements-from-grafana-labs/?pg=new-in-grafana-10-securely-monitor-and-query-network-secured-data-sources-from-grafana-cloud&plcmt=in-text)。

[免费试用 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)

PDC 使用 SOCKS over SSH，在你部署到自己网络中的一个轻量 PDC agent 与你的 Grafana Cloud stack 之间建立安全连接。PDC 让网络连接完全处于你的控制之下。

它易于搭建与管理，使用业界标准的安全协议，并可在各大公有云厂商以及各种安全网络上工作。

下面是它的工作方式：

> 💡 **译注**：**SOCKS over SSH** 这个组合值得拆开讲，因为它正是「不暴露网络」的关键。
> - **SSH** 建立一条从你的内网到外部的**加密隧道（反向隧道）**。发起方是内网的 PDC agent——也就是说，连接是**由内向外**主动建立的，因此你不需要在防火墙上开任何入站端口，也不需要把任何 IP 段加入白名单。这正是传统方案（开放 IP 白名单）与 PDC 的根本差别。
> - **SOCKS** 是一个代理协议，让 Grafana Cloud 侧可以把「我要连 10.0.0.5:3306」这样的请求塞进那条隧道里，由 agent 在内网代为发起连接。
>
> 两者叠加的效果是：Grafana Cloud 看起来「能连到」你内网的 MySQL，但实际上它只是在借用 agent 的手。agent 是唯一的出入口，你可以随时停掉它、看它的日志、限制它能访问哪些地址——控制权始终在你这边。

下图示意 PDC 的连接方向与传统白名单方案的区别：

```
 传统方案：开放入站                     PDC 方案：由内向外建隧道
 ┌───────────┐                        ┌───────────┐
 │ Grafana   │  ── 需加白名单 ──▶     │ Grafana   │
 │ Cloud     │     开入站端口         │ Cloud     │
 └───────────┘                        └─────┬─────┘
       │                                    │ SSH 隧道（已建立）
       │ 直连内网 IP                        │
       ▼                                    ▼
 ┌───────────────────┐              ┌───────────────────┐
 │ 防火墙：必须放行  │              │ 防火墙：无需放行  │
 │ 外部 IP 段        │              │ 任何入站          │
 └─────────┬─────────┘              └─────────┬─────────┘
           ▼                                  ▼
 ┌───────────────────┐              ┌───────────────────┐
 │ 私有网络          │              │ PDC agent（内网） │
 │ MySQL / ES        │              │   ↓ SOCKS 代理    │
 └───────────────────┘              │ MySQL / ES        │
                                    └───────────────────┘
   攻击面：暴露一个入口             攻击面：不新增入站入口
```

注意 PDC 并没有「绕过」防火墙，它只是把连接方向反转了：出站流量通常本来就允许，而入站端口一个都不用开。

## 如何在 Grafana Cloud 中配置 Private Data Source Connect

1. 进入你的 Grafana 实例，点击 **Connections** > **Private Data Source Connections**
2. 按照分步说明生成 API key，并用 Kubernetes 或 Docker 把 agent 部署到你的网络中。你可以用同一份配置向网络内部署多个 PDC agent，以实现水平扩展与容错。
3. 在 Grafana Cloud 中使用内部主机名配置数据源，并在每个数据源的配置中启用 secure socks proxy 选项。

Private Data Source Connect 处于*公开预览*阶段，这意味着我们仍在积极开发该特性。目前有两个已知限制：

1. 目前每个 Grafana Cloud stack 只能连接一个私有网络，但你可以通过同一条连接访问该网络上的许多数据源。将来你可以从单个 Grafana Cloud stack 连接多个网络——例如同时连接 Azure 与 AWS 上的 VPC。
2. PDC 目前只适用于一部分 Grafana 数据源，清单见我们的 [Grafana Cloud 文档](https://grafana.com/docs/grafana-cloud/data-configuration/configure-private-datasource-connect/?pg=new-in-grafana-10-securely-monitor-and-query-network-secured-data-sources-from-grafana-cloud&plcmt=in-text#known-limitations)。我们会逐步支持更多数据源。

想了解更多关于 Private Data Source Connect 的内容，请前往我们的 [Grafana Cloud 文档](https://grafana.com/docs/grafana-cloud/data-configuration/configure-private-datasource-connect/?pg=new-in-grafana-10-securely-monitor-and-query-network-secured-data-sources-from-grafana-cloud&plcmt=in-text)。

*如果你还没在用 Grafana Cloud——上手可观测性最简单的方式——请[立即注册，免费试用 Grafana Cloud Pro 14 天](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)，享受不限量的指标、日志、trace 与用户，长期保留，以及访问全部企业级插件。*

---

## 总结

**关键结论**

- 该特性是近期 Grafana 10 发布的一部分，该版本在 GrafanaCON 2023 上公布
- 3. 在 Grafana Cloud 中使用内部主机名配置数据源，并在每个数据源的配置中启用 secure socks proxy 选项
- 1. 目前每个 Grafana Cloud stack 只能连接一个私有网络，但你可以通过同一条连接访问该网络上的许多数据源

**行文脉络**

- 如何在 Grafana Cloud 中配置 Private Data Source Connect

*（本段由正文结构与核心要点自动整理。）*
