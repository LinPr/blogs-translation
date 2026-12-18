# 在 Grafana Cloud 中用 Private Data Source Connect 安全查询您 Tailscale 网络上的数据源

> 原文标题：Securely query data sources on your Tailscale network using Private Data Source Connect in Grafana Cloud
> 原文链接：https://grafana.com/blog/securely-query-data-sources-on-your-tailscale-network-using-private-data-source-connect-in-grafana-cloud/
> 发布日期：2025-07-25

---


## 核心要点

- 2. 简化配置、降低运维开销：使用 Tailscale 的 Private Data Source Connect 是运行 PDC agent 的一种更简单替代方案
- 3. 用 Grafana Cloud 扩展可观测性：相比自建 stack，Grafana Cloud 提供更高级的可观测性方案与更大的便利性
- 1. 安全且私密的数据访问：借助 Tailscale，查询私有数据源可以保持私密——不需要向公网开放任何端点
- 到目标数据源的连接随后由 Tailscale 提供。这意味着你可以用你的 Tailscale 网络查询 PDC 支持的任何数据源
- 把 Tailscale 的易用性、安全性与运维效率，与 Grafana Cloud 的高级可观测性和可扩展性结合起来，监控内部基础设施会变得更简单、更安全，同时降低开销与复杂度

## 导读

在安全与可观测性需求之间取得平衡可能很难。我们清楚用户既想借助 Grafana Cloud 这类平台来可视化数据、获得有价值的洞察，又想保持数据源私有且安全。（全文分 3 个小节展开。）

---

[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 已经能让你通过 [Private Data Source Connect（PDC）](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/private-data-source-connect/?pg=blog&plcmt=body-txt)安全地查询私有数据源——这套方案用于在 Grafana Cloud 实例（或 stack）与私有网络中受保护的数据源之间建立私密、安全的连接。PDC 让你轻松享受 Grafana Cloud 的便利与特性，同时仍能访问你的全部数据，无论它在哪。

今天，PDC 变得更强、更灵活。我们很高兴分享 **[Tailscale](https://tailscale.com/) 与 Grafana Cloud 之间新的集成**——它让你能直接从 Grafana Cloud stack 查询 Tailscale 网络上的数据源。

继续阅读以了解这个新集成，也可以观看下方视频了解它如何工作。

## Tailscale 与 Grafana Cloud 集成概览

Tailscale 让你通过直接连接用户、设备与资源来创建一个安全网络（称为 [tailnet](https://tailscale.com/kb/1136/tailnet)）。这个新集成——现已进入私有预览——会代表你在你的 tailnet 中临时加入一台[临时（ephemeral）](https://tailscale.com/kb/1111/ephemeral-nodes)机器。你可以给这些机器加[标签（tags）](https://tailscale.com/kb/1068/tags)，进而配置 Tailscale 的 [ACL](https://tailscale.com/kb/1018/acls) 与 [Grant](https://tailscale.com/kb/1324/grants)，让你完全控制 Grafana Cloud stack 能访问什么。

它的工作方式如下：

- 当一个数据源配置了 Tailscale auth key 后，它的所有查询都会通过 PDC 发送。
- PDC 在收到查询时，会在你的 tailnet 上新建一个临时节点；如果已有节点在运行，则复用已有的节点。
- 到目标数据源的连接随后由 Tailscale 提供。这意味着你可以用你的 Tailscale 网络查询 PDC 支持的任何数据源。

## 该集成的关键好处

把 Tailscale 的易用性、安全性与运维效率，与 Grafana Cloud 的高级可观测性和可扩展性结合起来，监控内部基础设施会变得更简单、更安全，同时降低开销与复杂度。

下面细看这个集成提供了什么。

1. **安全且私密的数据访问**：借助 Tailscale，查询私有数据源可以保持私密——不需要向公网开放任何端点。Grafana Cloud 可以代表你临时加入你的 tailnet，并安全地查询 tailnet 内的数据源。由于 Grafana Cloud stack 与 tailnet 之间的所有流量都加密，数据保持安全。你还能享用 Tailscale 强大的访问控制机制，也就是说你的 Grafana Cloud stack 只能访问你需要的那些端点。
2. **简化配置、降低运维开销**：使用 Tailscale 的 Private Data Source Connect 是运行 [PDC agent](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/private-data-source-connect/?pg=securely-query-data-sources-on-your-tailscale-network-using-private-data-source-connect-in-grafana-cloud&plcmt=in-text#private-data-source-connect-pdc-concepts) 的一种更简单替代方案。要连接 tailnet 上的数据源，你只需用 [MagicDNS](https://tailscale.com/kb/1081/magicdns) 填入数据源的 [tailnet 地址](https://tailscale.com/kb/1015/100.x-addresses)或机器名，并提供 Tailscale auth key。你无需承担运维 PDC agent、监控其连接状态的开销。连接私有 tailnet 上的内部数据源变得直截了当，而且借助 Grafana Cloud，你获得的是一个全托管的可观测性平台，减少运维负担。
3. **用 Grafana Cloud 扩展可观测性**：相比自建 stack，Grafana Cloud 提供更高级的可观测性方案与更大的便利性。它让你能利用 [Prometheus](https://prometheus.io/)、[Grafana Loki](https://grafana.com/oss/loki/?pg=securely-query-data-sources-on-your-tailscale-network-using-private-data-source-connect-in-grafana-cloud&plcmt=in-text) 与 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=securely-query-data-sources-on-your-tailscale-network-using-private-data-source-connect-in-grafana-cloud&plcmt=in-text) 等开源工具的能力，而无需自行安装或维护它们的开销。使用 Grafana Cloud 也意味着你不必把 Grafana 服务器暴露到互联网上，也不必为远程访问维护反向代理。你可以从任何地方查询私有网络中的数据源，且不牺牲安全——这使它非常适合分布式团队与远程办公。

## 了解更多并开始使用

[Tailscale 与 Grafana Cloud 集成](https://tailscale.com/blog/grafana-integration-secure-data-sources)目前处于私有预览，所以目前我们建议只在非生产 stack 上使用。你可以[注册](https://forms.gle/ZyG714ABiUq4Auiv8)私有预览，我们会联系符合条件的用户进行上线引导。如果你不在首批名单里也别担心；等该特性准备好进入公开预览，我们会给你发邮件。

想进一步了解 PDC，请查看我们的 [Private Data Source Connect 文档](https://grafana.com/docs/grafana-cloud/private-data-source-connect/?pg=blog&plcmt=body-txt)。

*Tailscale 是一个"身份优先"的连接方案，能在任何网络或环境中安全地连接人、机器与服务。想进一步了解 Tailscale 如何简化你的网络访问，请访问 [tailscale.com](http://tailscale.com)。*

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、dashboard 等最简单的方式。我们提供慷慨的永久免费额度，以及适用于各种场景的套餐。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

下图对比"传统 PDC agent"与"PDC + Tailscale"两条路径：

```
 传统方式（PDC agent）                          PDC + Tailscale
 ┌────────────────────────────┐                ┌────────────────────────────┐
 │  Grafana Cloud stack       │                │  Grafana Cloud stack       │
 │        │                   │                │        │                   │
 │        │ 出站连接            │                │        │ 出站连接            │
 │        ▼                   │                │        ▼                   │
 │  ┌──────────────────┐      │                │  ┌──────────────────┐      │
 │  │ PDC agent        │ ◀你运维 │                │  │ PDC              │      │
 │  │ （你部署、你监控）  │      │                │  │ 自动建临时节点     │      │
 │  └────────┬─────────┘      │                │  └────────┬─────────┘      │
 │           │ 需放通路由/防火墙 │                │           │ MagicDNS 解析  │
 │           ▼                │                │           ▼                │
 │  ┌──────────────────┐      │                │  ┌──────────────────┐      │
 │  │ 私有网络中的数据源  │      │                │  │ tailnet          │      │
 │  └──────────────────┘      │                │  │  100.x 地址 / 机器名│      │
 └────────────────────────────┘                │  └──────────────────┘      │
                                              └────────────────────────────┘
 优点：完全自控、无第三方依赖                      优点：无需部署 agent
 缺点：要部署、要监控连接状态、要配路由              缺点：依赖 Tailscale + 需配置 ACL/Grant

                        ┌──────────────────────────────┐
                        │ 安全边界：ACL / Grant 决定谁能访问谁 │
                        │ 流量全程加密，公网不开任何端点         │
                        └──────────────────────────────┘
```

> 💡 **译注**：**"临时的（ephemeral）节点"是这个集成最关键的安全设计**。常规做法是"在私有网络里长期跑一个 agent，让 SaaS 通过它访问内网"——那个 agent 就是一个**常驻的入口**，一旦它的凭证泄漏，攻击者就能持续进入。而 ephemeral 节点的语义是"用完即走"：PDC 在需要查询时创建、空闲后自动消失。这把"常驻入口"变成了"按需的、可审计的一次性通道"，暴露窗口从"永久"缩短到"查询期间"。理解这一点，就能明白为什么 Tailscale 能做出 PDC agent 做不到的事。

> 💡 **译注**：**ACL 与 Grant 的区别值得澄清**（文中并列提到容易混）。在 Tailscale 的模型里，**ACL** 是传统的"谁可以访问哪个端口/哪台机器"策略文件；**Grant** 是较新的、更细粒度的授权机制，用于表达"某身份对某资源的某种能力"，并且能在策略里做更灵活的匹配。实践上的含义是：你可以让 Grafana Cloud 的那台 ephemeral 节点**只被允许访问 100.x 网段上的特定端口**，而不是整个内网——**默认拒绝、显式放通**。这正是"零信任"落地的方式。

> 💡 **译注**：注意这个集成的**定位不是"替代 PDC"，而是"PDC 的一种接入方式"**。文中第 2 点说得很明确：使用 Tailscale 是"运行 PDC agent 的更简单替代方案"——但底层的查询转发仍然走 PDC。所以理解上应该画成：**PDC 是机制（建立私有通道），Tailscale 是这条通道的一种实现/路由方式**。文中"当一个数据源配置了 Tailscale auth key 后，它的所有查询都会通过 PDC"这句话就是这个意思。

> 💡 **译注**：**"不必把 Grafana 服务器暴露到公网、也不必维护反向代理"是自建 stack 的痛点**，被这篇文章轻描淡写地带过了，但实际很重。如果你自建 Grafana 供远程团队用，典型做法是：公网 IP + 反代 + TLS 证书 + 认证加固 + 持续打补丁——每一项都是运维负担和攻击面。用 Grafana Cloud 后这些全部由厂商承担，你只需要解决"数据怎么连过来"这一个问题，而 PDC/Tailscale 正是答案。这也是"托管服务"真正卖的东西：不是功能更多，而是**把攻击面和打补丁的责任转移出去**。

> 💡 **译注**：文中说"目前处于私有预览，建议只在非生产 stack 上使用"——这句话在评估时不能忽略。私有预览意味着 API、配置字段、甚至"是否需要 PDC agent"这类基本假设都可能变；更重要的是**私有预览阶段通常没有完整的 SLA 与支持承诺**。如果你打算把它用于生产，正确顺序是：非生产环境验证 → 观察 1–2 个版本迭代的变更 → 再考虑迁移生产。

---

## 总结

**关键结论**

- 2. 简化配置、降低运维开销：使用 Tailscale 的 Private Data Source Connect 是运行 PDC agent 的一种更简单替代方案
- 3. 用 Grafana Cloud 扩展可观测性：相比自建 stack，Grafana Cloud 提供更高级的可观测性方案与更大的便利性
- 1. 安全且私密的数据访问：借助 Tailscale，查询私有数据源可以保持私密——不需要向公网开放任何端点

**行文脉络**

- Tailscale 与 Grafana Cloud 集成概览
- 该集成的关键好处
- 了解更多并开始使用

*（本段由正文结构与核心要点自动整理。）*
