# Qonto 如何用 Grafana Loki 构建它的网络可观测性平台

> 原文标题：How Qonto used Grafana Loki to build its network observability platform
> 原文链接：https://grafana.com/blog/how-qonto-used-grafana-loki-to-build-its-network-observability-platform/
> 发布日期：2023-08-12

---


## 核心要点

- 为了应对不可避免的网络事故，我们的目标是通过每秒摄入 40,000 条记录、每月约产生 30 TB 压缩数据，实现对网络中所有网络流量的完整可观测性
- 尽管它提供完全托管的服务，但在这种规模下，每 GB 未压缩数据 $0.59 的成本相比其他方案显著更高
- 一个主队列，每当 VPC Flow Log 桶里有新文件落盘时接收 S3 通知事件
- 源 IP 属于 10.0.0.0/8 网段
- 我在 2022 年加入 Qonto 时，我们完全用 Elasticsearch 做日志摄入与搜索

## 导读

*Christophe 是一位来自法国的自学成才工程师，专攻站点可靠性工程。他大部分时间都在用开源技术构建系统。业余时间，Christophe 喜欢旅行、探索不同文化，不过他也愿意在泳池边捧一本好书、配一杯柠檬冰沙。*（全文分 5 个小节展开。）

---

作为 [Qonto](https://qonto.com/en)（一家专注于为企业简化并精简银行流程的金融科技公司）的站点可靠性工程师（SRE），我处理的最常见事故类型之一就是网络问题。其他 SRE 都知道，一个失误就可能让用户留下失望的苦涩滋味，让你的产品显得不可靠。

Qonto 提供一个数字银行平台，让用户能开立企业账户、付款、管理开支并使用各种金融工具。我们的目标是通过直观可靠的金融方案，赋能并激活中小企业（SME）与自由职业者。

对 Qonto 的 SRE 来说，我们的优先级是确保最短的停机时间、避免用户遭遇局部不可用。为了应对不可避免的网络事故，我们的目标是通过**每秒摄入 40,000 条记录、每月约产生 30 TB 压缩数据**，实现对网络中所有网络流量的完整可观测性。

是的，这是相当可观的日志量。

我在 2022 年加入 Qonto 时，我们完全用 Elasticsearch 做日志摄入与搜索。老实说，我们对额外这些日志量给现有 Elasticsearch 集群带来的成本影响有些担忧。于是我们开始探索替代工具。我们只会切换到能带来实质优势的方案——而我们找到了 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)。

自 2023 年 1 月起，我们一直用 [Loki](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt) 摄入全部网络日志。Loki 的查询语言 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt)非常强大，我们用它毫不费力地检测发往特定 TCP 端口或 IP 段的被阻断流量，**在几秒内搜过数百 GB 数据**。单凭这一点，就足以让网络这件事对我们来说（几乎）重新变得有趣！

本文中，我将带你走一遍我们是如何决定用 Grafana Loki 构建网络可观测性平台的、我们的新架构，以及我们现在如何用 Loki 探索日志。

## Grafana Loki vs. Elasticsearch

在选择网络日志数据存储时，我们需要一个能满足以下条件的产品：

- 记录所有网络流量（VPC Flow Logs），同时保持成本效益
- 能生成指标并触发告警，最好能复用我们现有的 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 与 AlertManager 配置
- 能高效地搜索与过滤日志

当时桌面上有三个选项：AWS 原生工具链（CloudWatch Logs、Athena、Glue 等）、Elasticsearch，以及 Grafana Loki。

AWS 工具链选项因其高昂定价很快被排除。尽管它提供完全托管的服务，但在这种规模下，每 GB 未压缩数据 $0.59 的成本相比其他方案显著更高。（在我们的场景里，AWS 内部的数据传输成本可以忽略，因为我们使用 VPC endpoints。）

于是只剩下两个选项，它们的对比如下：

|  |  |  |
| --- | --- | --- |
|  | **Grafana Loki** | **Elasticsearch** |
| **数据摄入成本** | 低 | 低 |
| **数据存储成本** | 低 | 高 |
| **数据请求成本** | 高 | 低 |
| **对 Prometheus Metrics / Alerts 的支持** | ✅ | ❌（需使用 Elastic 的监控/告警栈） |
| **每月摄入成本估算（30 TB 压缩 S3 数据，按 eu-west-3 定价）** | $5,600 | $5,600 |
| **每月成本估算（30 TB 压缩数据，含集群运行与 1 个月保留期的存储，按 eu-west-3 定价）** | 运行 Loki 并把数据存在 S3：$1,000-$2,000 | 运行 Elasticsearch 并把数据存在 AWS EBS（gp3）：$7,000-$8,000 |
| **总价** | $6,600-$7600 | $12,600-$13600 |

Elasticsearch 是一款出色的产品，但由于其高昂的存储成本，它与我们的场景并不完全契合。公平地说，用 Elasticsearch 搜索存在 S3 里的日志是可行的，但 Searchable Snapshot 特性需要 Enterprise 许可方案，这会带来可观的年度成本。

我们访问大量网络日志通常是为了排查目的，例如遇到连接超时错误消息这类问题时。由于网络日志体量大、访问频率低，我们决定聚焦于优化存储与摄入成本，而不是查询成本。

从这个角度看，Grafana Loki 成为最合适的候选者。

## 我们的新架构概览

下面是我们这套配置的高层概览。它已被证明长期可靠——事实上，我们几乎从不需要去想它。

#### 各组件

- **Loki：** 用 loki-distributed Helm chart 以微服务模式部署
- **Prometheus：** 接收来自 Loki-ruler 的指标并触发告警（后面会详述）
- **AWS 资源：**

  - **S3 存储桶：**

    - 一个用于临时存放待摄入的原始 VPC Flow Log 文件
    - 一个用于存储 Loki 的数据
  - **Lambda 函数：**

    - 部署 [Lambda Promtail](https://grafana.com/docs/loki/latest/clients/lambda-promtail/?pg=how-qonto-used-grafana-loki-to-build-its-network-observability-platform&plcmt=in-text) 函数，并挂一个 [SQS 触发器](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html)

      - Lambda Promtail 是 Loki 的一个子项目，作为连接器用于摄入来自 CloudFront、VPC Flow Logs、AWS Load Balancers 等 AWS 托管服务的日志
  - **SQS：**

    - 一个主队列，每当 VPC Flow Log 桶里有新文件落盘时接收 S3 通知事件
    - 一个死信队列（DLQ），接收处理失败的事件

      - 如果摄入过程中出错，Lambda 会把 S3 事件导向死信队列（DLQ），以便之后用 [AWS SQS 的 DLQ Redrive 特性](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-configure-dead-letter-queue-redrive.html)重新处理。该特性让消息能回到主队列，从而再次被 Lambda 函数取出。

整条摄入链路是这样的：

```
  ┌──────────────── AWS ──────────────────────────────────────────────────────┐
  │                                                                           │
  │  VPC Flow Logs                                                            │
  │       │  AWS 定期把 flow log 文件投递到 S3                                 │
  │       ▼                                                                   │
  │  ┌──────────────────┐  s3:ObjectCreated   ┌──────────────┐                │
  │  │ S3 桶（原始文件）│────────────────────▶│ SQS 主队列   │                │
  │  └──────────────────┘                     └──────┬───────┘                │
  │                                                  │ 触发                   │
  │                                                  ▼                        │
  │                                        ┌────────────────────┐             │
  │                                        │ Lambda Promtail    │             │
  │                                        │ 解析并推送日志     │             │
  │                                        └─────┬────────┬─────┘             │
  │                                    成功      │        │  失败             │
  │                                              │        ▼                   │
  │                                              │  ┌──────────────┐          │
  │                                              │  │ DLQ 死信队列 │          │
  │                                              │  └──────┬───────┘          │
  │                                              │         │ Redrive          │
  │                                              │         └──▶ 回主队列     │
  │                                              ▼                            │
  │                                    ┌──────────────────┐                   │
  │                                    │ Loki（微服务模式）│                  │
  │                                    │ loki-distributed │                  │
  │                                    └────────┬─────────┘                   │
  │                                             │ 索引 + chunk                │
  │                                             ▼                             │
  │                                    ┌──────────────────┐                   │
  │                                    │ S3 桶（Loki 数据）│                  │
  │                                    └──────────────────┘                   │
  │                                                                           │
  │  ┌────────────┐  Loki ruler 生成的指标   ┌──────────────┐                 │
  │  │ Prometheus │◀────────────────────────│ Loki Ruler   │                 │
  │  └─────┬──────┘                          └──────────────┘                 │
  │        │ 规则求值 → 触发告警                                              │
  │        ▼                                                                  │
  │  ┌──────────────┐                                                         │
  │  │ AlertManager │                                                         │
  │  └──────────────┘                                                         │
  └───────────────────────────────────────────────────────────────────────────┘
```

图中上半部分是**数据摄入**：S3 只负责落地原始文件，真正的解析与推送由 SQS 触发 Lambda 完成，失败事件进 DLQ 等待重放；下半部分是**指标回环**——Loki Ruler 定期跑 LogQL 记录规则，把日志聚合成 Prometheus 指标，再由既有的告警规则链路发出告警。

## 用 Grafana 探索 Loki 日志

由于 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt) 与 [Prometheus](https://prometheus.io/docs/introduction/overview/?pg=blog&plcmt=body-txt) 的 [PromQL](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=blog&plcmt=body-txt) 语法惊人地相似，我们很快就能熟悉并自如使用 Loki 的语法。

[在 Grafana 中把 Loki 添加为数据源](https://grafana.com/docs/loki/latest/operations/grafana/?pg=blog&plcmt=body-txt)之后，我们就准备好用 Grafana 的 Explore 标签页来探索 VPC Flow Logs 了。

下面是一条示例查询：

```logql
{__aws_log_type="s3_vpc_flow", __aws_s3_vpc_flow_owner="<aws-account-id>"}
|= "REJECT"
| pattern `<acc> <vpc> <eni> <srcIP> <destIP> <sPort> <dPort> <protocol> <pkt>
<bytes> <start> <end> <action> <pktsrc> <pktdest> <tcpflag>`
| srcIP = ip("10.0.0.0/8")
| line_format `srcIP: {{.srcIP}} destIP: {{.destIP}} srcPort: {{.sPort}} destPort: {{.dPort}}
action: {{.action}} protocol {{.protocol}} tcpflag: {{.tcpflag}}`
```

- 它搜索所有**被拒绝（REJECTED）**的网络流量
- 它用 **pattern** 表达式解析日志记录，并用 **`line\_format`** 关键字重写日志格式
- 它只保留满足以下条件的记录：

  - 源 IP 属于 **10.0.0.0/8** 网段

*就这样！*

## 从网络日志中产出指标与告警

在 Qonto，我们主要用 Prometheus 与 AlertManager 管理指标和告警。借助 [Loki Recording Rules](https://grafana.com/docs/loki/latest/operations/recording-rules/?pg=blog&plcmt=body-txt)，Loki Ruler 可以轻松创建 Prometheus 指标。随后我们用这些指标在意外事件发生时触发告警。以下是几条我们觉得有用的查询：

#### 观测上一分钟被拒绝流量的计数

```yaml
# Name of the Prometheus metric created
- record: loki:per_aws_account:rejectedflowlog:count1m
# LogQL query
expr: sum by (__aws_s3_vpc_flow_owner)
(count_over_time({__aws_log_type="s3_vpc_flow"}[1m]
|= `REJECT`
| pattern `<_> <_> <_> <srcIP> <_> <_> <_> <_> <_> <_> <_> <_> <_> <_> <_> <_>`
| srcIP = ip("10.0.0.0/8")))
# Extra labels
labels:
team: sre
```

上面这个指标会在一条 PrometheusRule 里被引用，用于对被阻断流量的激增告警。

#### 取得网络吞吐量最大的前 20 个目标 IP

```yaml
- record: loki:top20dstip:egressbytes:sum1m
expr: topk(20, sum by (__aws_s3_vpc_flow_owner, destIP)
(sum_over_time({__aws_log_type="s3_vpc_flow"
,__aws_s3_vpc_flow_owner="<account-id>"}
|= "ACCEPT"
| pattern `<_> <_> <_> <_> <destIP> <_> <_> <_> <_> <bytes> <_> <_> <_> <_> <_> <_>`
| destIP != ip("10.0.0.0/8")
| unwrap bytes[1m]) > 1000))
labels:
team: sre
```

这个指标计算**每个目标 IP 的出网数据量**。这里的关注点是成本与安全，而非可靠性。这个指标对**降低我们在 AWS 上的数据传输成本**很有帮助。我们用它识别出大部分数据被发往了特定的外部服务，随后通过调整部分发往外部 SaaS 服务的数据传输的压缩设置、并补上缺失的 VPC Endpoints（尤其是 AWS ECR），优化了成本。

> 💡 **译注**：这篇文章里最值得带走的一条工程经验，是那个成本对比表的**结论方向**——它没有说 Loki 全面更好，而是说「在你的数据形态下哪个更便宜」，取决于两个可测量的量：
>
> | 特征 | 数值 | 决定了什么 |
> |------|------|-----------|
> | 写入量 | 40,000 条/秒，30 TB/月 | 存储成本是主要成本项 |
> | 访问频率 | 事故时才查（低频） | 查询成本是次要成本项 |
> | 访问代价 | 每次查几百 GB，但要几秒出结果 | 查询必须能扫大范围，不能依赖全量索引 |
>
> 于是结论是「优化存储与摄入，而不是优化查询」。如果换成另一个场景——比如每秒只写 1 GB、但每秒钟都有几十个仪表盘在查——结论就会反过来，那时 Elasticsearch 的倒排索引带来的查询优势会更值钱。
>
> 这与 Loki 的存储模型直接对应：它**只索引标签**，把日志正文压进 chunk 放在对象存储里。所以：
>
> ```
>   Loki 的账本
>
>   写入侧便宜              查询侧贵
>   ┌──────────────────┐   ┌─────────────────────────────┐
>   │ 标签 → 索引（小）│   │ 查询必须：                  │
>   │ 正文 → chunk     │   │  ① 按标签定位到 chunk       │
>   │      → S3（便宜）│   │  ② 把 chunk 拉下来解压       │
>   └──────────────────┘   │  ③ 在内存里做过滤           │
>                          └─────────────────────────────┘
>                                  ↓
>                          所以「先用标签把范围缩到最小」
>                          是唯一有效的性能手段
> ```
>
> 也正因如此，文中那两条查询的写法很有讲究：`|= "REJECT"` 这类**行过滤**放在前面，`pattern` 解析放在后面，`srcIP = ip(...)` 再往后——LogQL 的管道是从左到右逐级收窄的，把便宜的字符串过滤放在最前面，能显著减少后续解析的工作量。而 `unwrap bytes[1m]` 这种「把日志字段当数值指标用」的写法，是 Loki 用来替代一部分指标场景的桥梁。
>
> 另一个细节是那个 **DLQ + Redrive** 的设计。日志摄入是典型的「不能丢」链路，但 S3 → SQS → Lambda 这条链上任何一环都可能瞬时失败（限流、超时、格式异常）。DLQ 的作用不是「告警」而是**保住重放的原料**：事件不会因为一次失败就消失，Redrive 之后还能回到主队列重跑。这个模式和 Kafka 的 consumer lag、Prometheus 的 remote write WAL 是同类思路——**摄入链路上必须有可重放的缓冲**。

## 扩展视野

我们在 VPC Flow Logs 上的内部成功，鼓励我们把这一套方法扩展到其他场景。随着需求演进，我们逐步扩展 Lambda Promtail 的能力，以支持摄入来自其他 AWS 服务的日志。我们最近向该项目贡献了对 [CloudTrail 日志摄入](https://github.com/grafana/loki/pull/9497)与 [CloudFront 日志批量模式摄入](https://github.com/grafana/loki/pull/9573)的支持，而且我们对未来还有许多想法。

希望本文为你提供了有价值的洞察，帮助你借助 Grafana Loki 这类开源技术的力量，构建你即将上线的可观测性平台。

祝记录与监控愉快！（有兴趣加入一家有挑战、能改变游戏规则的公司？看看 Qonto 的[招聘职位](https://jobs.lever.co/qonto)！）

*想与社区分享你的 Grafana 故事与仪表盘？写信到* *[stories@grafana.com](mailto:stories@grafana.com)**。*

---

## 总结

**关键结论**

- 为了应对不可避免的网络事故，我们的目标是通过每秒摄入 40,000 条记录、每月约产生 30 TB 压缩数据，实现对网络中所有网络流量的完整可观测性
- 尽管它提供完全托管的服务，但在这种规模下，每 GB 未压缩数据 $0.59 的成本相比其他方案显著更高
- 一个主队列，每当 VPC Flow Log 桶里有新文件落盘时接收 S3 通知事件

**行文脉络**

- Grafana Loki vs. Elasticsearch
- 我们的新架构概览
- 用 Grafana 探索 Loki 日志
- 从网络日志中产出指标与告警
- 扩展视野

*（本段由正文结构与核心要点自动整理。）*
