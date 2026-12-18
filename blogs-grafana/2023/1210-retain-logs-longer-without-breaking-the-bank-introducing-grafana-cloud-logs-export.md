# 更长期地保留日志而不烧钱：Grafana Cloud Logs Export 发布

> 原文标题：Retain logs longer without breaking the bank: Introducing Grafana Cloud Logs Export
> 原文链接：https://grafana.com/blog/retain-logs-longer-without-breaking-the-bank-introducing-grafana-cloud-logs-export/
> 发布日期：2023-06-09

---


## 核心要点

- 很多客户告诉我们，他们需要把日志保留超过 30 天——那是 Grafana Cloud Logs 的默认保留期
- Cloud Logs Export 支持三大云厂商的对象存储方案：S3、GCS 与 Azure Blob Storage
- 今天，Grafana Cloud 已经可以通过简单地延长日志保留期超过标准 30 天来解决这个问题
- 1. 登录你的 Grafana Cloud 账号
- 2. 在首页左侧导航中点击 Administration，然后选择 Plugins

## 导读

去年年底，我们[宣布了 Grafana Cloud Logs Export 的早期访问计划](https://grafana.com/about/events/observabilitycon/2022/?pg=retain-logs-longer-without-breaking-the-bank-introducing-grafana-cloud-logs-export&plcmt=in-text)。这个功能让用户能轻松地把日志从 [Grafana Cloud](https://grafana.com/products/cloud/?pg=retain-logs-longer-without-breaking-the-bank-introducing-grafana-cloud-logs-export&plcmt=in-text) 导出到自己的云端对象存储，用于长期归档。我们很高兴地宣布，该功能现已面向所有 Grafana Cloud 用户公开预览，包括 Free 档用户！（全文分 4 个小节展开。）

---

借助 Cloud Logs Export，你可以经济高效地把日志归档到你选择的对象存储上——Amazon S3、Google Cloud Storage（GCS）、Microsoft Azure Blob。有了这个功能（目前仅限云端），用户可以无额外成本地导出日志数据，然后通过 [LogCLI](https://grafana.com/docs/loki/latest/query/logcli/?pg=retain-logs-longer-without-breaking-the-bank-introducing-grafana-cloud-logs-export&plcmt=in-text) 或自托管版本的 [Grafana Loki](https://grafana.com/oss/loki/?pg=retain-logs-longer-without-breaking-the-bank-introducing-grafana-cloud-logs-export&plcmt=in-text) 访问导出的数据。如果你有合规或审计要求、必须长期保留日志，这会非常合适。

> 💡 **译注**：这里值得理解的是 Loki 的**存储分层**思路。Loki 把日志按时间切成 **chunk**（压缩块），索引与 chunk 都放在对象存储里，因此「读老数据」和「留老数据」在成本结构上是可以分开的：热数据放在 Grafana Cloud 托管的部分，享受快速查询；冷数据导出成 Loki chunk 格式放在**你自己的** bucket 里，只付对象存储的钱。导出的块仍然是标准 Loki 格式，所以任何能读 Loki chunk 的工具（LogCLI、只读自托管 Loki）都能直接查——这就是「零额外成本查询」的技术前提，因为你没有为查询付 Grafana Cloud 的钱。

下图示意热/冷分层的成本与查询路径：

```
   应用 ──▶ Grafana Cloud Logs
             ┌──────────────────────────────────────┐
             │ 热层（默认保留 30 天）               │
             │ · 全托管索引 + chunk                 │
             │ · 查询走 Grafana Cloud（计入用量）   │
             └───────────────┬──────────────────────┘
                             │ Cloud Logs Export
                             │ （导出本身不额外收费）
                             ▼
             ┌──────────────────────────────────────┐
             │ 冷层：你自己的对象存储               │
             │ · Amazon S3 / GCS / Azure Blob       │
             │ · 压缩的 Loki chunk 格式             │
             │ · 你只付对象存储 + 出网费用          │
             └───────────────┬──────────────────────┘
                             │ 需要查历史时
                 ┌───────────┴────────────┐
                 ▼                        ▼
        ┌────────────────┐      ┌──────────────────────┐
        │ LogCLI         │      │ 只读自托管 Loki      │
        │ 命令行查询     │      │ 起个 Loki 指向 bucket│
        └────────────────┘      └──────────────────────┘
```

分层的关键收益：**保留期**由「对象存储的单价」决定，而不是由「可观测平台的存储单价」决定。

## 为什么要做 Cloud Logs Export

很多客户告诉我们，他们需要把日志保留超过 30 天——那是 Grafana Cloud Logs 的默认保留期。其中不少用例与合规相关：客户只是需要更长时间地保留日志，尽管他们只是偶尔访问、用于响应审计请求。另一些情况是，他们需要搜索日志来分析比标准可观测性用例更久远的过往事件。

今天，Grafana Cloud 已经可以通过简单地延长日志保留期超过标准 30 天来解决这个问题。然而，我们听到两条反馈，促使我们去构建 Cloud Logs Export：

**成本**。延长保留期对于那些需要查询较老数据的用例非常合适，但很多客户告诉我们，他们更希望有更便宜的保留选项；他们的根本目标是尽可能便宜地把数据留在手边，以便临时查询。

**控制权**。另一些客户只是希望对日志数据有更好的掌控。他们面临的合规要求规定必须直接控制某些数据；或者他们担心被 Grafana Labs 这一家厂商锁定；又或者他们希望对这些数据做下游分析或转换，而当数据还在 Grafana Cloud 里时无法这样做。

我们意识到，让客户用自己的对象存储来归档日志——毕竟他们本来就在云上！——能干净利落地同时解决这两个问题。

## 在你选择的对象存储上配置长期保留

Cloud Logs Export 支持三大云厂商的对象存储方案：S3、GCS 与 Azure Blob Storage。作为本次公开预览的一部分，用户可以完全通过 Grafana UI 自行配置该功能。

开始使用，只需按以下步骤操作：

1. 登录你的 Grafana Cloud 账号。如果你还没有，可以[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
2. 在首页左侧导航中点击 **Administration**，然后选择 **Plugins**。
3. 在搜索框中开始输入 “Cloud Logs Exporter”，此时你应该能看到对应的插件。点击它。
4. 选择目标云厂商，按相应配置步骤操作，然后填入相应细节，包括对象存储名称与区域。
5. 测试连接，然后点击 **Submit**。

为了确保数据按预期同步，用户还可以使用一张仪表盘查看同步状态，并了解哪些数据已被导出。

*注：如果「Cloud Logs Export」在你所在区域未开放自助开通，Grafana Cloud Pro 与 Advanced 档用户可以通过提交支持请求来申请访问。*

## 查询归档日志零成本

当然，客户也告诉我们，除了保留数据，他们还需要查询这些数据。

为了确保能以零成本的方式向客户提供该功能，数据以压缩的 Loki「chunk」格式导出。这意味着可以[用两种方式查询](https://grafana.com/docs/grafana-cloud/data-configuration/logs/export/query-exported-logs/?pg=blog&plcmt=body-txt)：

- 使用 LogCLI
- 使用只读的自托管版本 Loki

## 今天就试用 Grafana Cloud Logs Export

该功能面向所有 Grafana Cloud 用户与档位开放，你可以用 [Cloud Logs Exporter 插件](https://grafana.com/docs/grafana-cloud/data-configuration/logs/export/?pg=blog&plcmt=body-txt)来试一试。我们很兴奋它能解锁经济高效的长日志存储用例。我们很乐意[听听你的想法](https://grafana.com/docs/grafana-cloud/account-management/support/?pg=blog&plcmt=body-txt)！

*Grafana Cloud 是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 很多客户告诉我们，他们需要把日志保留超过 30 天——那是 Grafana Cloud Logs 的默认保留期
- Cloud Logs Export 支持三大云厂商的对象存储方案：S3、GCS 与 Azure Blob Storage
- 今天，Grafana Cloud 已经可以通过简单地延长日志保留期超过标准 30 天来解决这个问题

**行文脉络**

- 为什么要做 Cloud Logs Export
- 在你选择的对象存储上配置长期保留
- 查询归档日志零成本
- 今天就试用 Grafana Cloud Logs Export

*（本段由正文结构与核心要点自动整理。）*
