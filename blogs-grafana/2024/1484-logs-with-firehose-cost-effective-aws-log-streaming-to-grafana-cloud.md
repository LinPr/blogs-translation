# 用 Firehose 收集日志：把 AWS 日志低成本地流式发送到 Grafana Cloud

> 原文标题：Logs with Firehose: cost-effective AWS log streaming to Grafana Cloud
> 原文链接：https://grafana.com/blog/logs-with-firehose-cost-effective-aws-log-streaming-to-grafana-cloud/
> 发布日期：2024-05-08

---


## 核心要点

- 可以看到，Logs with Lambda 的成本很快会比 Logs with Firehose 高出 3 倍
- 为防止潜在的数据丢失，你还可以把事件备份到 Amazon S3 bucket
- 这种做法同样适用于其他服务，包括 VPC Flow Logs、AWS WAF 与 Route 53
- 此外，把基础设施与应用遥测数据统一到 Grafana Cloud 中，你能获得系统的整体视图，从而减少上下文切换、更快地解决问题
- 此外，Firehose 按数据量而非按次数计费，这让它成为流式传输大规模日志的理想方案

## 导读

如今 AWS 是许多组织技术栈中不可或缺的部分，这也是我们持续让在 Grafana Cloud 中观测你的环境变得更简单的原因。我们最近推出了 [AWS Observability](https://grafana.com/solutions/cloud-monitoring-aws/?pg=blog&plcmt=body-txt)，这是一个完全托管的应用，用于对数十种 AWS 服务进行可视化与告警。通过最新的更新，我们让 AWS 日志的摄取与查询更便宜、更简单。（全文分 3 个小节展开。）

---

[Logs with Firehose](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/aws/firehose-logs/?pg=logs-with-firehose-cost-effective-aws-log-streaming-to-grafana-cloud&plcmt=in-text) 现已正式可用，它让 AWS 用户能够通过 [Amazon Data Firehose](https://aws.amazon.com/kinesis/data-firehose/) 把日志流式发送到 Grafana Cloud。Amazon Data Firehose 是一项托管服务，可把数据实时流式发送到其他 AWS 服务、自定义 HTTP endpoint，或像 Grafana Labs 这样的第三方提供方所拥有的 HTTP endpoint。本文中，我们会解释这个新特性如何工作，以及它与在 Grafana Cloud 中采集 CloudWatch 日志的既有方式有何不同。

## 工作机制

这个方案让把 Amazon CloudWatch 日志接入 Grafana Cloud 变得很容易，因为你无需部署 agent 或做本地配置。取而代之的是，在你的 AWS 基础设施上配置一条 Firehose stream。

delivery stream 被配置为批量收集并发送摄入的记录到 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt)，后者由我们的开源日志聚合系统 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 驱动。你可以用这条 Firehose delivery stream 发送来自多种 AWS 服务的日志，包括 Amazon CloudWatch（通过 subscription filter）、VPC Flow Logs、AWS CloudTrail 等。

为防止潜在的数据丢失，你还可以把事件备份到 Amazon S3 bucket。你可以选择对所有日志事件都备份，也可以只备份投递失败的事件——例如超出 [投递配额](https://docs.aws.amazon.com/firehose/latest/dev/limits.html)时。关于如何根据日志流量的规模调整备份策略，请参阅 [AWS 关于数据投递失败处理的文档](https://docs.aws.amazon.com/firehose/latest/dev/basic-deliver.html#retry)。

下图示意日志从 CloudWatch 经 Firehose 到 Grafana Cloud 的链路：

```
  ┌───────────────────┐
  │ CloudWatch Logs   │
  │ VPC Flow Logs     │
  │ AWS CloudTrail    │
  └─────────┬─────────┘
            │ subscription filter
            ▼
  ┌───────────────────────────┐        ┌───────────────┐
  │ Amazon Data Firehose      │───────▶│ S3 bucket     │
  │ delivery stream           │ 备份   │ (失败/全部)   │
  │ ·批量 ·无需 runtime       │        └───────────────┘
  └─────────┬─────────────────┘
            │ HTTPS (第三方 endpoint)
            ▼
  ┌───────────────────────────┐
  │ Grafana Cloud Logs        │
  │ (由 Grafana Loki 驱动)    │
  └───────────────────────────┘
```

关键点在于：链路上没有需要部署或维护的 agent，Firehose 本身按字节计费、无预留成本。

### 如何开始

要配置 Logs with Firehose，你需要：

1. 在 Grafana Cloud 中创建一个 access policy 与认证 token
2. 把你的 Firehose delivery stream 连接到 Grafana Cloud
3. 运行一次查询，验证 AWS 正在把日志发送到你的 Grafana 实例

详细的上手步骤请参阅我们的[配置文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/aws/logs/firehose-logs/config-firehose-logs//?pg=blog&plcmt=body-txt)。

## 更大的帐篷：把 AWS 日志发送到 Grafana Cloud 的两种方式

历史上，[Logs with Lambda](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/aws/cloudwatch-logs/?pg=blog&plcmt=body-txt)（也被称为 `lambda-promtail`）一直是从托管在 AWS 上的应用与 AWS 原生服务把日志数据发送到 Grafana Cloud Logs 的事实标准方式。这种做法很通用，但随着日志量增长，成本可能变得非常高昂。

上面这份分析使用 [AWS Pricing Calculator](https://calculator.aws/#/) 完成，粗略展示了用 Lambda 与 Firehose 从 AWS 发送日志的成本趋势差异。可以看到，Logs with Lambda 的成本很快会比 Logs with Firehose 高出 3 倍。

使用 AWS Lambda 时，CloudWatch Logs 会为每条日志条目触发一次调用。Lambda 按调用次数计费，因此这种方式会很快变得昂贵。另一方面，Firehose 是无状态组件，没有可能出错的运行时（相比之下 Lambda 有），而且它天生就是为批量发送数据设计的。此外，Firehose 按数据量而非按次数计费，这让它成为流式传输大规模日志的理想方案。

因此，如果你的数据经过 CloudWatch，就应当使用 Logs with Firehose。这种做法同样适用于其他服务，包括 VPC Flow Logs、AWS WAF 与 Route 53。不过，仍有一些场景 Firehose 不是可行选项。例如，负载均衡器访问日志目前只能通过 Lambda 发送。

> **注意：** 所有第三方 AWS 日志方案都会在你的 AWS 账单上产生额外费用。对我们而言，问题是：我们能把用户的这部分成本降到多低？
>
> 截至本文发布，使用 Logs with Firehose 的唯一额外成本就是 Firehose delivery stream。对于该组件，AWS 按处理字节数收费，因此没有预留成本。在 Grafana Cloud 一侧，查询不收费。你只需[为存储的每个摄入字节付费](https://grafana.com/pricing/?pg=blog&plcmt=body-txt)（超出我们的[永久免费额度](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)之后），这对所有摄入的日志数据都成立。

## AWS 环境的整体视图

Logs with Firehose 让你更简单、更便宜地摄取日志，而 AWS Observability 应用则提供了观测复杂系统所需的深度与可定制性。此外，把基础设施与应用遥测数据统一到 Grafana Cloud 中，你能获得系统的整体视图，从而减少上下文切换、更快地解决问题。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：Lambda 与 Firehose 的成本差异本质是计费维度不同。Lambda 按「调用次数」计费，而 CloudWatch Logs 的 subscription filter 是逐条触发，日志条目越多调用越多；Firehose 按「处理的字节数」计费，并且天然做 batch，所以日志量越大、越细碎（短小条目多）时，Firehose 的优势越明显。反过来，如果日志量很小但条目极少，两者差距就不大。

---

## 总结

**关键结论**

- 可以看到，Logs with Lambda 的成本很快会比 Logs with Firehose 高出 3 倍
- 为防止潜在的数据丢失，你还可以把事件备份到 Amazon S3 bucket
- 这种做法同样适用于其他服务，包括 VPC Flow Logs、AWS WAF 与 Route 53

**行文脉络**

- 工作机制
- 更大的帐篷：把 AWS 日志发送到 Grafana Cloud 的两种方式
- AWS 环境的整体视图

*（本段由正文结构与核心要点自动整理。）*
