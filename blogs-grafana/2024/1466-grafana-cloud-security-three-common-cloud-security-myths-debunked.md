# Grafana Cloud 安全：破除三个常见的云安全迷思

> 原文标题：Grafana Cloud security: Three common cloud security myths debunked
> 原文链接：https://grafana.com/blog/grafana-cloud-security-three-common-cloud-security-myths-debunked/
> 发布日期：2024-04-11

---


## 核心要点

- 它意味着 Grafana Cloud 会定期接受详细审计，由 A-Lign Assurance（全球 SOC 报告领域的顶尖事务所）在 12 个月周期内评估各项安全措施
- 想深入了解我们的安全实践，我们最新的 SOC II Type 2 报告可按需提供
- 该认证最近已更新到新的 2022 标准 —— 新标准为云安全与威胁管理引入了更强的控制项
- %3Aquality(90)%2F&w=3840&q=75)
- SOC II Type 2 认证尤其意味着随时间推移的运维一致性与可靠性

## 导读

Grafana Cloud 为组织提供一个端到端的可观测性平台，无需自建自维护可观测性栈的额外开销。我们一直在[发布新的 Grafana Cloud 功能](https://grafana.com/blog/2024/03/20/grafana-cloud-updates-cool-visualizations-log-monitoring-made-easier-simplified-alert-routing/?pg=grafana-cloud-security-three-common-cloud-security-myths-debunked&plcmt=in-text)，确保用户能从这套完全托管的平台中获得最大价值 —— 它由我们的开源 Grafana LGTM Stack 驱动（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 存日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 做可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 存链路、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 存指标）。（全文分 1 个小节展开。）

---

但尽管 Grafana Cloud 带来了种种好处与强大能力，我们仍会收到潜在用户的疑问（这完全合理）：云托管的平台对于敏感数据与关键业务来说，是否足够安全？

简短的回答是*安全*，但我们理解你的顾虑。所以本文想梳理并破除我们听到的关于云平台的三个常见安全迷思，并解释 Grafana Labs 如何致力于在 Grafana Cloud 中维持最高标准的数据隐私与安全。

## 破除云安全迷思

### 迷思 1：在多租户环境里，我的机密数据有被他人访问的风险。

> **事实：** 即便在多租户环境里，你的数据也是隔离并受保护的。你可以信任那些保护你信息私密性的屏障。

Grafana Cloud 为数据库后端 Mimir、Loki 与 Tempo 采用多租户（multi-tenancy）。数据在所有读写操作上通过 tenant ID 隔离，由 `X-Scope-OrgID` 请求头管理。这确保了每个租户的数据都有专属的存储与访问路径。

为防止跨租户访问数据，Grafana Cloud 的 gateway 与认证服务会拿你的凭证与 tenant ID 做校验。只有在验证通过之后，系统才授予对相应数据库的访问权。你可以为租户定义细粒度的访问策略，并签发进一步限定访问范围的 token，确保查询只返回与正确租户 token 关联的数据。

每个数据库实例（或称「cell」）都会分配一个专属的对象存储桶。在这些桶里，所有对象都打上 tenant ID 标记，从而保证属于某个租户的数据独立于其他租户地存储与检索。

这套架构确保你在 Grafana Cloud 里的数据既安全又隔离，在共享环境中维持严格的数据机密性。

%3Aquality(90)%2F&w=3840&q=75)

### 迷思 2：为了集成和可视化来自私有数据源（托管在本地或 VPC 内）的数据，我需要暴露 IP 地址范围。

> **事实：** 当你把私有数据源接入 Grafana Cloud 时，你的 IP 范围保持私有。你享受的是安全加密的连接，优先保障你数据的机密性。

你可能会担心在 Grafana Cloud 里可视化来自本地或 VPC 的敏感数据源，尤其当这意味着要白名单放行一大片 IP 地址范围。Grafana Cloud 通过一项叫 [Private data source connect（PDC）](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/private-data-source-connect/?pg=grafana-cloud-security-three-common-cloud-security-myths-debunked&plcmt=in-text)的能力来解决这个问题，它让你能[在私有网络与你的 Grafana Cloud stack 之间建立安全连接](https://youtu.be/9pnf2U3KhG4?feature=shared)。

这让你能安全地可视化数据并对其告警，而无需暴露一大片 IP 地址。

%3Aquality(90)%2F&w=3840&q=75)

### 迷思 3：总体而言，云平台达不到本地系统那样严格的安全标准。

> **事实：** 有了 Grafana Cloud，你的数据受益于最新的安全实践，从而保障你的信息安全。

Grafana Cloud 每年接受外部专家的审计，以取得 [ISO 27001:2022](https://www.iso.org/standard/27001) 与 [SOC II Type 2](https://www.aicpa-cima.com/topic/audit-assurance/audit-and-assurance-greater-than-soc-2) 认证。这些认证反映了我们对最高安全实践标准的承诺，遵循一个经过验证的行业框架 —— 涵盖安全性、可用性、处理完整性、机密性与隐私。

SOC II Type 2 认证尤其意味着随时间推移的运维一致性与可靠性。它意味着 Grafana Cloud 会定期接受详细审计，由 A-Lign Assurance（全球 SOC 报告领域的顶尖事务所）在 12 个月周期内评估各项安全措施。想深入了解我们的安全实践，我们最新的 [SOC II Type 2 报告](https://trust.grafana.com/?pg=grafana-cloud-security-three-common-cloud-security-myths-debunked&plcmt=in-text)可按需提供。

为追求全面合规，Grafana Cloud 还满足一系列其他标准行业框架，包括 CSA Star、GDPR、ISO 27001/27017 SoA、Microsoft SSPA 与 PCI DSS。我们的 ISO 27001 认证由经认可的机构执行，获得全球认可，证明了我们对信息安全与风险管理的坚定承诺。该认证最近已更新到新的 2022 标准 —— 新标准为云安全与威胁管理引入了更强的控制项。

除了认证与渗透测试之外，Grafana Labs 维护着一份已处理安全公告的清晰记录，并运行着一个主动的[漏洞赏金计划](https://grafana.com/blog/2023/05/04/introducing-the-grafana-labs-bug-bounty-program/?pg=grafana-cloud-security-three-common-cloud-security-myths-debunked&plcmt=in-text)。该计划由我们专门的内建团队管理，加强了与威胁研究社区的联系，为有价值的贡献提供奖励，并在名人堂中表彰个人。

我们的经验显示，一旦组织理解了我们的安全措施覆盖范围之广，他们往往会[继续完成向 Grafana Cloud 的迁移](https://grafana.com/docs/grafana-cloud/account-management/e2c-guide/?pg=grafana-cloud-security-three-common-cloud-security-myths-debunked&plcmt=in-text)。这支撑了他们的云优先（cloud-first）举措，也让他们能用上我们提供的全部功能与服务。很多人还反馈运营风险降低，尤其因为他们不再需要自己管理补丁。

下图把三个迷思与对应的机制画在一起：

```
  ┌─────────────────────── 迷思 ──────────────────────┐
  │                                                    │
  │  ① 多租户 → 数据会被别人看到                        │
  │  ② 接私有数据源 → 得开放 IP 段                      │
  │  ③ 云平台 → 安全标准不如本地                         │
  │                                                    │
  └────────────────────────┬───────────────────────────┘
                           │ 对应的实际机制
        ┌──────────────────┼───────────────────┐
        ▼                  ▼                   ▼
  ┌───────────────┐  ┌────────────────┐  ┌──────────────────────┐
  │ 租户隔离        │  │ PDC            │  │ 审计与认证             │
  │               │  │                │  │                      │
  │ X-Scope-OrgID │  │ 私有网络 ⇄     │  │ ISO 27001:2022       │
  │  读写都带     │  │ Grafana Cloud  │  │ SOC II Type 2        │
  │  tenant ID    │  │ 之间建加密隧道  │  │  （12 个月观察期）     │
  │               │  │                │  │ CSA Star / GDPR      │
  │ gateway +     │  │ 无需白名单      │  │ ISO 27017 SoA        │
  │ 认证服务校验   │  │ 大片 IP 段      │  │ Microsoft SSPA       │
  │               │  │                │  │ PCI DSS              │
  │ 每个 cell     │  │ 查询由本地      │  │ 渗透测试 + 漏洞赏金    │
  │ 独享对象桶     │  │ 代理发起        │  │                      │
  │ 对象打 tenant  │  │                │  │                      │
  │ ID 标记       │  │                │  │                      │
  └───────────────┘  └────────────────┘  └──────────────────────┘

  共享环境的数据边界       网络方向反过来了        合规靠第三方审计背书
```

三个答案的共同点是：**安全边界不是靠「云」或「本地」决定的，而是靠具体的隔离与验证机制决定的**。

> 💡 **译注**：几个要点。第一，**`X-Scope-OrgID` 是 Loki/Mimir/Tempo 多租户的核心机制**：这三个组件共享同一套租户模型，每个请求都带这个头，存储层按 tenant ID 分片；少了它，单租户模式下会拒绝请求，配错了则可能串数据 —— 所以 gateway 层的校验是关键防线。第二，**「cell」是 Grafana Cloud 的部署单元**：它不是一个巨型共享集群，而是多个独立单元，每个有自己的对象存储桶。这既限制了故障爆炸半径，也让租户隔离有物理边界可依。第三，**PDC 的方向很关键**：不是让你在防火墙上开洞让云进来，而是在你的私有网络里跑一个代理，由它**主动向外**建立隧道 —— 出站连接通常比入站放行更容易通过安全评审。第四，**SOC II Type 2 与 Type 1 的区别**：Type 1 只说明「某一时刻设计合理」，Type 2 说明「在一段观察期内实际运行有效」—— 文中强调 12 个月观察期，就是在说这个差别。第五，**ISO 27001 与 ISO 27017 的区别**：前者是通用信息安全管理体系，后者是云服务的专项控制，文中把两者合写为 "ISO 27001/27017 SoA"，指的是这两套标准的适用性声明（Statement of Applicability）。

[注册](https://grafana.com/auth/sign-up/create-user?pg=grafana-cloud-security-three-common-cloud-security-myths-debunked&plcmt=in-text) Grafana Cloud 的永久免费套餐，今天就开始安全地观测你的关键数据！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 它意味着 Grafana Cloud 会定期接受详细审计，由 A-Lign Assurance（全球 SOC 报告领域的顶尖事务所）在 12 个月周期内评估各项安全措施
- 想深入了解我们的安全实践，我们最新的 SOC II Type 2 报告可按需提供
- 该认证最近已更新到新的 2022 标准 —— 新标准为云安全与威胁管理引入了更强的控制项

**行文脉络**

- 破除云安全迷思

*（本段由正文结构与核心要点自动整理。）*
