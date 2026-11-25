# Grafana 安全更新：Grafana Loki 与对 Amazon S3 bucket 的非预期数据写入尝试

> 原文标题：Grafana security update: Grafana Loki and unintended data write attempts to Amazon S3 buckets
> 原文链接：https://grafana.com/blog/grafana-security-update-grafana-loki-and-unintended-data-write-attempts-to-amazon-s3-buckets/
> 发布日期：2024-06-28

---


## 核心要点

- 在最初的报告中，Maciej Pocwierz 称这些未授权写入是某个未具名开源项目「默认把备份存入 S3 bucket」的配置所导致的
- 据 Maciej 说，他后来把自己的 bucket 开放为全局可写 30 秒，收集到约 10GB 数据
- 在配置其 S3 存储时，他使用了与 Loki Helm chart 默认值同名的名称
- AWS 此后宣布了 Amazon S3 的计费变更，不再对来自其 AWS 账号或 AWS 组织之外的任何未授权 PUT 请求收费
- Loki 把数据存储在与 S3 兼容的对象存储中

## 导读

在最初的报告中，Maciej Pocwierz 称这些未授权写入是某个未具名开源项目「默认把备份存入 S3 bucket」的配置所导致的；据 Maciej 说，他后来把自己的 bucket 开放为全局可写 30 秒，收集到约 10GB 数据；在配置其 S3 存储时，他使用了与 Loki Helm chart 默认值同名的名称。全文分 8 个小节展开。

---

> 编者注：我们已更新文案，以反映 Google 合作伙伴的变更。（6 月 27 日 19:00 UTC）

*出于极其谨慎的考虑，我们以安全公告的形式发布本文。*

你可能读到或听说过 Medium 上的这篇博文——[《一个空的 S3 bucket 如何让你的 AWS 账单爆炸》](https://medium.com/@maciej.pocwierz/how-an-empty-s3-bucket-can-make-your-aws-bill-explode-934a383cb8b1)，它描述了针对某个 Amazon S3 存储 bucket 的未授权写入尝试如何导致 1,300 美元的账单，以及随后 AWS 对 S3 做出调整、客户未发起的未授权请求不再计费的新闻。在最初的报告中，[Maciej Pocwierz](https://medium.com/@maciej.pocwierz?source=post_page-----934a383cb8b1--------------------------------) 称这些未授权写入是某个未具名开源项目「默认把备份存入 S3 bucket」的配置所导致的。

这个开源项目正是 Grafana Loki，我们的日志聚合工具。根因的一部分在于：为方便配合 MinIO 使用，我们在 [Loki Helm chart](https://grafana.com/docs/loki/latest/setup/install/helm/?pg=blog&plcmt=body-txt) 中使用了默认值 `chunks`。当 Maciej 创建一个名为 `chunks` 的 AWS bucket 时，它对其他 AWS 客户而言看起来就是一个有效目标。该 bucket 创建时并未开放全局可写权限，但被拒绝的写入尝试仍然被计费。

针对该问题，我们已更新 Loki Helm chart，除使用 MinIO 的情况外移除了默认 bucket 名称。

调查既已结束，我们发布这篇博文。我们要感谢 Maciej 通过我们的[漏洞赏金计划](https://app.intigriti.com/programs/grafanalabs/grafanaossbbp/detail)负责任地向我们披露了该问题。

## 影响范围

AWS 的 bucket 命名空间可以跨越组织边界；因此第三方可以创建一个对其他人（包括你）而言看起来是有效目标的 bucket 名称。我们已与 AWS 合作确认，这些默认 bucket 名称目前已被合法实体占用，并且其配置方式不允许收集数据。出于极其谨慎的考虑，我们建议在 AWS 上运行 Loki 或 Grafana Enterprise Logs（GEL）部署的用户升级其 Helm chart，或按下文「解决方案与缓解措施」一节更改其 bucket 名称。

Google Cloud 的 bucket 命名空间是全局唯一的。我们已与 Google 合作确认 Google Cloud 用户未受影响。出于极其谨慎的考虑，我们建议在 Google Cloud 上运行 Loki 或 GEL 部署的用户升级其 Helm chart，或按「解决方案与缓解措施」一节更改其 bucket 名称。

Microsoft Azure 不支持跨越组织边界的 bucket 命名空间，因此在 Azure 上部署 Loki 或 GEL 的用户**不受影响**。

Grafana Cloud 用户**不受影响**。

## 背景

Loki 把数据存储在与 S3 兼容的对象存储中。为方便本地安装，Loki Helm chart 中包含用于本地 MinIO 安装的默认值。

下图示意默认 bucket 名导致数据被写到第三方桶上的链路：

```
  你的 AWS 账号                     第三方 AWS 账号
  ┌──────────────────────┐         ┌──────────────────────┐
  │ Loki 集群            │         │ bucket 名 = chunks   │
  │ Helm 默认值:         │  写入   │ （同名，不属于你）   │
  │ bucketNames.chunks ──┼────────▶│                      │
  │ （从未显式配置）     │  PUT    │ 未授权 ⇒ 403 拒绝    │
  └──────────────────────┘         │ 但当时仍按请求计费   │
                                   └──────────────────────┘
   修复后：chart 不再提供默认 bucket 名
          仅在启用内置 MinIO 时才注入默认值
```

[Maciej Pocwierz](https://medium.com/@maciej.pocwierz?source=post_page-----934a383cb8b1--------------------------------) 是 [Semantive](https://www.semantive.com/) 的资深软件工程师，也是《[一个空的 S3 bucket 如何让你的 AWS 账单爆炸](https://medium.com/@maciej.pocwierz/how-an-empty-s3-bucket-can-make-your-aws-bill-explode-934a383cb8b1)》一文的作者。他报告称自己因未授权写入尝试产生了 1,300 美元费用。在配置其 S3 存储时，他使用了与 Loki Helm chart 默认值同名的名称。这在 AWS 内部形成了一条数据路径——如果 Loki 集群是通过 Helm 并使用默认 bucket 配置安装的，那些集群就可能尝试向这条路径写入数据。据 Maciej 说，他后来把自己的 bucket 开放为全局可写 30 秒，收集到约 10GB 数据。他联系了这些数据的来源公司，但截至他发布博文时，还没有收到回复。

AWS 此后[宣布了 Amazon S3 的计费变更](https://aws.amazon.com/about-aws/whats-new/2024/05/amazon-s3-no-charge-http-error-codes/)，不再对来自其 AWS 账号或 AWS 组织之外的任何未授权 PUT 请求收费。

在此之前的任何时点，以这些默认 bucket 名称在 AWS 上运行的 Loki 或 GEL 部署都没有有效的写入目标。这些集群只能查询本地缓存数据，这会让集群基本处于不可用状态。因此，我们相当有信心，没有人会长期运行一个未配置好的集群，哪怕是用来试用。

## 受影响的版本

Grafana Loki 与 Grafana Enterprise Logs 的 Loki Helm chart 从 3.0.0 直到 5.47.2，以及额外的 6.0.0。

一个功能性检查方法：Helm chart 中的默认 bucket 未配置全局写入，因此处于这种错误配置状态的集群只能返回最近两小时的数据。因此，能返回超过两小时数据的集群不太可能受影响。

## 已修复版本

Grafana Loki 与 Grafana Enterprise Logs 的 Loki Helm chart [5.48.0](https://github.com/grafana/helm-charts/releases/download/helm-loki-5.48.0/loki-5.48.0.tgz) 与 [6.1.0](https://github.com/grafana/helm-charts/releases/download/helm-loki-6.1.0/loki-6.1.0.tgz) 版本已修复。

## 解决方案与缓解措施

有几种解决方案：

1. 把 Loki Helm chart 升级到 [5.48.0](https://github.com/grafana/helm-charts/releases/download/helm-loki-5.48.0/loki-5.48.0.tgz) 或 [6.1.0](https://github.com/grafana/helm-charts/releases/download/helm-loki-6.1.0/loki-6.1.0.tgz) 及更高版本。
2. [配置你的存储](https://grafana.com/docs/loki/latest/setup/install/helm/configure-storage/?pg=grafana-security-update-grafana-loki-and-unintended-data-write-attempts-to-amazon-s3-buckets&plcmt=in-text)：在 `values.yaml` 中，把所有适用于你实例的项改为如下：

   - 把 `loki.storage.bucketNames.chunks` 从 `chunks` 改掉
   - 把 `loki.storage.bucketNames.ruler` 从 `ruler` 改掉
   - 把 `loki.storage.bucketNames.admin` 从 `admin` 改掉

上游的修复方式是：Loki Helm chart 不再提供默认值。只有当用户启动 MinIO 实例时，Loki Helm chart 才会配置 MinIO 的默认值。

对于已签约客户，我们已主动联系，帮助缓解任何问题。

## 时间线

所有时间均为 UTC

2024-04-09 15:34：Maciej Pocwierz 通过我们的漏洞赏金计划向 Grafana Labs 报告。2024-04-09 17:04：报告完成初步定级（triaged）。2024-04-09 17:04：升级给 Loki 团队调查确认。2024-04-09 19:27：宣布进入事件状态。2024-04-09 20:32：Loki 团队部分复现。2024-04-09 22:35：修复该问题的 PR 合入 Loki Helm chart 6.1.0。2024-04-09 22:35：Loki Helm chart 6.1.0 版本发布。2024-04-10 19:01：联系 AWS 与 Google Cloud。2024-04-11 06:24：AWS 确认除 5xx 之外的所有未授权第三方请求都会被计费。2024-05-03 01:28：Google Cloud 确认失败请求不计费。2024-05-06 15:43：修复该问题的 PR 合入 Loki Helm chart 5.48.0。2024-05-06 15:43：Loki Helm chart 5.48.0 版本发布。2024-05-08 14:20：Google Cloud 确认这些 bucket 已被合法实体占用，且配置方式可防止数据收集。2024-05-13 17:30：AWS 对 Amazon S3 做出变更，客户未发起的未授权请求免费。2024-05-31 17:43：AWS 确认这些 bucket 已被合法实体占用，且配置方式不允许收集数据。2024-06-27 05:30：所有云合作伙伴对本文的审阅完成。2024-06-27 17:00：博文发布。2024-06-27 19:00：博文更新，以反映 Google 合作伙伴的变更。

## 报告安全问题

如果你认为自己发现了安全漏洞，请访问我们的[报告安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=blog&plcmt=body-txt)，了解如何提交安全报告。

Grafana Labs 会回复你，说明处理报告的后续步骤。在初次回复之后，安全团队会持续告知你修复与完整公告的进展，并可能索取更多信息或指引。

*重要提示：在漏洞被修复并公告之前，我们要求你不要公开该漏洞，除非你已收到 Grafana Labs 安全团队的回复表示可以披露。*

## 安全公告

我们在博客上维护了一个[安全分类](https://grafana.com/tags/security/?pg=blog&plcmt=body-txt)，任何包含安全修复的补丁，我们都会在此发布摘要、修复与缓解细节。你也可以订阅我们的 [RSS feed](https://grafana.com/tags/security/index.xml?pg=grafana-security-update-grafana-loki-and-unintended-data-write-attempts-to-amazon-s3-buckets&plcmt=in-text)。

> 💡 **译注**：这个问题的本质不是「桶权限配错了」，而是**对象存储的命名空间是全局共享的**：你只要把 Loki 指向一个并非自己拥有的 bucket 名称，写入就会打到别人的桶上。三方云厂商的行为差异值得记住——AWS 允许 bucket 名跨账号撞名且当时会对被拒请求计费；Google Cloud 的 bucket 名全局唯一，所以撞名不可能发生，且失败请求不计费；Azure 的命名空间按组织隔离，因此完全不受影响。另外，「只能返回最近两小时数据」是本篇给出的**自检信号**：如果你能查到更早的数据，说明你的 Loki 早已指向一个有效的自有桶。

---

## 总结

**关键结论**

- 在最初的报告中，Maciej Pocwierz 称这些未授权写入是某个未具名开源项目「默认把备份存入 S3 bucket」的配置所导致的
- 据 Maciej 说，他后来把自己的 bucket 开放为全局可写 30 秒，收集到约 10GB 数据
- 在配置其 S3 存储时，他使用了与 Loki Helm chart 默认值同名的名称

**行文脉络**

- 影响范围
- 背景
- 受影响的版本
- 已修复版本
- 解决方案与缓解措施
- 时间线
- 报告安全问题
- 安全公告

*（本段由正文结构与核心要点自动整理。）*
