# Grafana Cloud Migration Assistant：几分钟内从自建迁移到云端

> 原文标题：Grafana Cloud Migration Assistant: from self-hosted to the cloud in minutes
> 原文链接：https://grafana.com/blog/grafana-cloud-migration-assistant/
> 发布日期：2025-05-09

---


## 核心要点

- 企业级可扩展性：轻松处理超过 10 亿活跃序列，指标保留 13 个月，日志与 Trace 保留 30 天
- 可靠性保证：99.5% 正常运行时间 SLA 与自动备份，确保你最需要监控时它绝不失效
- 这个免费的迁移助手在 Grafana 12 中提供，帮你在几分钟内加密并安全地把资源迁移到你指定的 Grafana Cloud 实例
- 2. 在你的云技术栈上，进入 Home Administration General Migrate to Grafana Cloud，生成迁移 token
- 3. 在你的自管理实例上输入该迁移 token，把它连接到 Grafana Cloud 技术栈

## 导读

把你的现有 Grafana 实例迁移到 Grafana Cloud，如今变得极其简单。（全文分 3 个小节展开。）

---

今天，我们很高兴宣布 [Grafana Cloud Migration Assistant](https://grafana.com/docs/grafana-cloud/security-and-account-management/migration-guide/cloud-migration-assistant/?pg=blog&plcmt=body-txt) 正式可用——一个强大而直观的工具，旨在简化你的迁移之旅。

传统上，从 Grafana OSS 或 Grafana Enterprise 迁移到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)，需要对 Grafana 的 HTTP API 或 Grizzly 之类的命令行工具有技术掌握。这种手工过程往往耗时且易出错，对拥有大量 dashboard 与复杂配置的组织尤其如此。

Migration Assistant 提供友好的界面，只需几次点击就能引导你完成资源迁移——无需编码。关键能力包括：

- **自动化资源迁移**：为你的 dashboard、文件夹与其它资源做快照，一次性迁移到 Grafana Cloud。
- **安全的数据源迁移**：连加密凭证一起传输数据源——无需重新配置连接。
- **直观的用户体验**：遵循清晰的、面向各技术水平用户设计的分步流程。
- **完整的结果跟踪**：轻松查看所有资源的迁移状态，清晰指示哪些成功传输、哪些问题需要处理。

## 为什么要迁移到 Grafana Cloud？

迁移到 Grafana Cloud 的组织能享受显著优势：

- **零维护**：即时升级与自动安全补丁，让团队摆脱运维负担。
- **企业级可扩展性**：轻松处理超过 10 亿活跃序列，指标保留 13 个月，日志与 Trace 保留 30 天。
- **可靠性保证**：99.5% 正常运行时间 SLA 与自动备份，确保你最需要监控时它绝不失效。
- **降低总体成本**：相比自管理部署，降低你的整体支出。
- **云专属特性**：获取仅在 Grafana Cloud 中提供的创新，包括 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)、[Adaptive Telemetry](https://grafana.com/blog/2025/01/14/what-is-adaptive-telemetry-and-how-can-it-reduce-mttr-noise-and-cost/?pg=grafana-cloud-migration-assistant&plcmt=in-text)、[Grafana Cloud IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 以及 Grafana AI 能力。

## 如何使用 Grafana Migration Assistant

这个免费的迁移助手在 [Grafana 12](https://grafana.com/blog/2025/05/07/grafana-12-release-all-the-new-features/?pg=grafana-cloud-migration-assistant&plcmt=in-text) 中提供，帮你在几分钟内加密并安全地把资源迁移到你指定的 Grafana Cloud 实例。只需遵循以下步骤：

1. 在 Grafana Cloud 上[创建账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)，配置你的云技术栈。
2. 在你的云技术栈上，进入 **Home** > **Administration** > **General** > **Migrate to Grafana Cloud**，生成迁移 token。
3. 在你的自管理实例上输入该迁移 token，把它连接到 Grafana Cloud 技术栈。
4. 选择你的资源并构建快照。
5. 点击 **Upload snapshot**，把资源复制到 Grafana Cloud 实例。

## 今天就上手

准备好从自建 Grafana 迁移到 Grafana Cloud 了吗？试试 Grafana Cloud Migration Assistant，体验更顺畅、更快速、更安全的迁移过程。访问我们的[迁移指南](https://grafana.com/docs/grafana-cloud/security-and-account-management/migration-guide/cloud-migration-assistant/?pg=blog&plcmt=body-txt)开始上手，用上 Grafana Cloud 提供的强大特性。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册！*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)

---

下图示意迁移的快照与上传流程：

```
   自管理 Grafana（OSS / Enterprise）          Grafana Cloud Stack
   ┌──────────────────────────────┐        ┌──────────────────────────┐
   │ dashboards / folders         │        │                          │
   │ data sources（含加密凭证）   │        │                          │
   │                              │        │                          │
   │  ① 生成迁移 token ◀──────────┼────────┼── ② 云端生成 token       │
   │  ③ 输入 token 建立连接       │        │                          │
   │  ④ 选择资源 → 构建快照        │        │                          │
   │  ⑤ Upload snapshot ──────────┼───────▶│  导入资源 + 还原凭证      │
   │                              │        │  ⑥ 结果表：成功 / 待处理  │
   └──────────────────────────────┘        └──────────────────────────┘
```

> 💡 **译注**：这里"加密凭证"是关键差异点。手工迁移时，数据源配置里的密码/API key 通常在导出时被剥离或脱敏，迁到新实例后必须逐个重填——dashboard 数量一多，这一步就是最大的工作量与出错源。Migration Assistant 的做法是把凭证加密后随快照一起传输，落地即可用。

> 💡 **译注**：文中"10 亿活跃序列（active series）"是个容易误读的数字。它指的是 Grafana Cloud 的**计费与容量口径**：活跃序列 = 在过去一段时间内有新数据点的唯一时间序列组合，而不是磁盘上的序列总数。所以"能处理 10 亿活跃序列"说的是并发写入规模，不是存储上限。

> 💡 **译注**：迁移工具只搬"配置类资源"（dashboard、文件夹、数据源等），**不搬历史数据**。也就是说迁移后 Prometheus / Loki / Tempo 里的既有指标、日志、Trace 不会跟着过来——如果需要保留历史，得另行规划数据回填（backfill）方案。这一步在任何迁移项目里都应该单独排期。

---

## 总结

**关键结论**

- 企业级可扩展性：轻松处理超过 10 亿活跃序列，指标保留 13 个月，日志与 Trace 保留 30 天
- 可靠性保证：99.5% 正常运行时间 SLA 与自动备份，确保你最需要监控时它绝不失效
- 这个免费的迁移助手在 Grafana 12 中提供，帮你在几分钟内加密并安全地把资源迁移到你指定的 Grafana Cloud 实例

**行文脉络**

- 为什么要迁移到 Grafana Cloud？
- 如何使用 Grafana Migration Assistant
- 今天就上手

*（本段由正文结构与核心要点自动整理。）*
