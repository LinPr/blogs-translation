# 更省钱的 AWS 指标摄取：省钱，并把近实时数据流接入 Grafana Cloud

> 原文标题：AWS metric ingestion for less: Save money and get near real-time stream into Grafana Cloud
> 原文链接：https://grafana.com/blog/aws-metric-ingestion-for-less-save-money-and-get-near-real-time-stream-into-grafana-cloud/
> 发布日期：2025-09-03

---


## 核心要点

- pull 式 scrape job 默认每 5 分钟向 CloudWatch 查询一次新指标
- 发现它不仅更易运维，而且至少省钱 10 倍
- Streams 观测自己的 AWS 资源，发现它比旧的 scrape job 至少省钱 10 倍
- 比如我们只看到 S3 每天更新一次，这对某些查询来说可能比较难处理
- 这个设计的优点是：它只需要在 AWS 侧定义好资源、在 Grafana Cloud 侧提供凭证

## 导读

现在有一种把 AWS metrics 摄取进 Grafana Cloud 的新方式，让你观测 AWS 资源更省钱、更易运维、也更准确。（全文分 3 个小节展开。）

---

得益于我们与 Amazon CloudWatch、Amazon Data Firehose 的[新集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/aws/cloudwatch-metrics/config-cw-metric-streams/?pg=blog&plcmt=body-txt)，你现在可以把指标以近实时方式流式导入 Grafana Cloud 中的 [AWS Observability app](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/aws/?pg=blog&plcmt=body-txt)。我们已经在内部使用它，发现它不仅更易运维，而且至少省钱 10 倍。

本文将解释这个新集成如何工作，以及你今天就能怎么用起来。

## Push——而不是 pull——换来安心

我们的方案基于 [CloudWatch Metric Streams](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/aws/cloudwatch-metrics/config-cw-metric-streams/?pg=blog&plcmt=body-txt)，它把指标通过一条 Data Firehose 投递流（delivery stream）输送到我们自定义的 HTTP endpoint。对大多数用例来说，这是对 AWS Observability app 中另一种采集方式（按固定间隔从 AWS pull 指标）的升级。

这个设计的优点是：它只需要在 AWS 侧定义好资源、在 Grafana Cloud 侧提供凭证。而且由于全都是托管基础设施，相比自己跑一个 [Grafana Alloy](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 实例，运维负担极小。

下图示意这个过程如何运作：

```
                        AWS                              Grafana Cloud
 ┌──────────────────────────────────────────┐     ┌────────────────────────┐
 │  AWS 资源（EC2 / S3 / RDS / ELB ...）      │     │                        │
 │            │                              │     │                        │
 │            ▼                              │     │                        │
 │   ┌──────────────────┐                    │     │                        │
 │   │ CloudWatch       │                    │     │                        │
 │   │ Metric Streams   │                    │     │                        │
 │   └────────┬─────────┘                    │     │                        │
 │            │  push（近实时）                │     │                        │
 │            ▼                              │     │                        │
 │   ┌──────────────────┐     失败时备份      │     │                        │
 │   │ Amazon Data      │───────────────┐    │     │                        │
 │   │ Firehose         │               ▼    │     │                        │
 │   └────────┬─────────┘        ┌─────────┐ │     │                        │
 │            │                  │   S3    │ │     │                        │
 │            │                  └─────────┘ │     │                        │
 └────────────┼──────────────────────────────┘     │                        │
              │  HTTP POST（带凭证）                 │                        │
              └───────────────────────────────────▶│ Data Firehose receiver │
                                                   │         │              │
                                                   │         ▼ 翻译          │
                                                   │  Grafana Cloud Metrics │
                                                   │         │              │
                                                   │         ▼              │
                                                   │  查询 / 告警 / dashboard│
                                                   └────────────────────────┘
```

整条链路上唯一需要人确认的动作是：检查你的指标是不是真的到了。

### 至少省 10 倍成本

我们内部一直在用 CloudWatch Metric Streams 观测自己的 AWS 资源，发现它比旧的 scrape job 至少省钱 10 倍。原因是 **Amazon Data Firehose 的操作费用低于 Amazon CloudWatch API 调用费用**。

我们用的是[配置指南](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/aws/cloudwatch-metrics/config-cw-metric-streams/?pg=blog&plcmt=body-txt#configure-metric-streams-with-terraform)里描述的那套 Terraform 脚本。

这些脚本会：

1. 在 Grafana Cloud 中创建一个 access policy 与认证 token
2. 创建 Amazon CloudWatch metric stream 与指向我们新 endpoint 的 Data Firehose 资源

唯一的手动步骤是验证你的指标确实到达了。

## 近实时的指标

pull 式 scrape job 默认每 5 分钟向 CloudWatch 查询一次新指标。这个延迟会连带影响告警——告警也会带着同样的延迟触发。改用新的 push 式方案，我们就避开了这个滞后。

指标一到我们就处理，并及时告警。此外，由于每分钟数据点数（DPM，data points per minute）更高，指标也更细粒度。

### 用资源元数据丰富你的流式指标

到这里我们还没提与 CloudWatch Metric Streams 集成一起提供的另一个新组件：**AWS resource metadata scrape job**。

AWS resource metadata scrape job 在 Grafana Cloud 中配置并运行，它会为你的 AWS 资源生成 info metrics，把元数据作为 label 携带。这些 label 之后可以在摄取时用来丰富流式 AWS 指标，附带关联资源的 ARN 与 tags。

按照我们的[配置指南](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/aws/cloudwatch-metrics/config-cw-metric-streams/?pg=blog&plcmt=body-txt#configure-an-aws-resource-metadata-scrape-job-in-terraform)，为每个你正在流式摄取指标的 AWS 账号、以及你需要的所有 region，各配置一个 AWS resource metadata scrape job。我们建议把这个 scrape job 配置成与你为 metric stream 配置的那一组 AWS namespace 相同的集合。这样你才能最大限度发挥流式指标的价值。

### 迁移，以及什么时候该继续用 scrape job

有些 Amazon CloudWatch 指标本身的 DPM 非常低。比如我们只看到 S3 每天更新一次，这对某些查询来说可能比较难处理。在这些情况下，我们建议你继续用旧的 scrape job 配置。好消息是：旧的 pull 式与新的 push 式方案可以并存、相互配合。一组指标可以走 push，另一组仍然走 pull。

这就引出了迁移策略。如果你已经通过 CloudWatch scrape job 导入指标，你可以为选定的 namespace 启用 push 式指标，不必一次性迁移所有 AWS namespace。dashboard 与告警会在你不同的指标来源之间继续正常工作。

## 接下来

通过这次更新，我们已经达到了与 CloudWatch scrape job 的功能对等，但我们的计划不止于此。未来，我们打算提供一些配置指标摄取体验的方式。其中一项功能是能够选择 resource metadata 中哪些 tag 被附加到流式指标上。另一项是能够对流式指标的 label 应用 Prometheus relabel 规则。

同时，也欢迎看看我们自去年推出 AWS Observability app 以来做的其他一些改进，包括[支持流式日志](https://grafana.com/blog/2024/05/07/logs-with-firehose-cost-effective-aws-log-streaming-to-grafana-cloud/?pg=aws-metric-ingestion-for-less-save-money-and-get-near-real-time-stream-into-grafana-cloud&plcmt=in-text)与[以代码方式管理该 app](https://grafana.com/blog/2025/06/24/grafana-cloud-manage-the-aws-observability-app-as-code-with-terraform/?pg=aws-metric-ingestion-for-less-save-money-and-get-near-real-time-stream-into-grafana-cloud&plcmt=in-text)。我们还将可观测性方案扩展到了 [Google Cloud](https://grafana.com/blog/2025/02/11/monitor-google-cloud-simplify-and-centralize-your-cloud-provider-observability-with-grafana-cloud/?pg=aws-metric-ingestion-for-less-save-money-and-get-near-real-time-stream-into-grafana-cloud&plcmt=in-text) 与 [Microsoft Azure](https://grafana.com/blog/2025/02/26/monitor-microsoft-azure-in-grafana-cloud-simplify-and-centralize-your-cloud-provider-observability-with-grafana-cloud/?pg=aws-metric-ingestion-for-less-save-money-and-get-near-real-time-stream-into-grafana-cloud&plcmt=in-text)，给你一个统一的枢纽来监控所有云厂商资源。

> 💡 **译注**：**「省 10 倍」的根因是计费模型差异，而不是技术更先进，这一点非常值得掰清**。`GetMetricData` / `GetMetricStatistics` 这类 **CloudWatch API 调用是按"请求数 × 指标数 × 数据点"计费的**，而 pull 模式下你每 5 分钟就要对所有 namespace 的所有指标拉一遍——**拉取频率越高、指标越多，费用线性上升**。而 **Data Firehose 是按"写入的数据量（GB）"计费**的，还有相当宽裕的免费额度。**关键差别在于：pull 模式下你付出的是"查询"成本，push 模式下你付出的是"传输"成本**，而在可观测性这个场景里，数据的体量远小于查询的次数×维度。**这也是为什么文中强调「Firehose 操作费用低于 CloudWatch API 调用费用」**——它说的是计费维度不同，不是说 Firehose 更便宜。**对你的实践含义**：如果你在 AWS 上可观测性账单偏高，先算清楚钱花在 API 调用上还是数据传输上；如果是前者，push 式集成几乎一定能省下大头。

> 💡 **译注**：**「近实时」这个改善的真正价值在告警上，文中那句「告警也会带着同样的延迟触发」是重点**。5 分钟的 scrape 间隔意味着**最坏情况下告警延迟 5 分钟以上**——因为你要等下一个采集周期才发现指标越界，然后再等告警规则的评估周期。对一个数据库连接数飙升、或 Lambda 错误率暴涨的场景，5 分钟可能就是几百次失败请求。**这也解释了为什么文中强调 DPM（data points per minute）更高**——不只是"图更好看"，而是**告警的评估窗口可以有更多真实数据点**，从而减少"因为数据点太少导致的抖动误报"或"漏报"。**不过要记住一个权衡**：DPM 越高，存储成本也越高（更多 time series 数据点）。所以这不是无脑调高——**高频指标适合 push，低频指标适合 pull**，这正是下文迁移策略在讲的事。

> 💡 **译注**：**「有些指标 DPM 极低，建议继续用 scrape job」这一段是全篇最务实的部分，值得深挖它背后的 Prometheus 语义问题**。为什么「S3 每天更新一次」用 push 会有问题？因为 **Prometheus 的查询语义默认假设数据是"相对规律地按固定间隔"到来的**——像 `rate()`、`increase()` 这类函数需要在一个时间窗口内找到足够的数据点，才能推算出变化率。**如果一天只有一个点，`rate(x[5m])` 里根本没有点，结果就是空**；而 `rate(x[1d])` 又需要两个点，且边界对齐会非常敏感。**更麻烦的是 `up` 类语义**：在 pull 模式下，即使 S3 指标没变化，scrape 依然会产生数据点（值不变但存在），所以你知道"采集是活的"；而 push 模式下**没变化就可能没数据推过来**，你无法区分"值没变"和"推送坏了"。**这就是文中"might be difficult to handle for some queries"的实际含义**。**实践建议**：低 DPM + 需要 `rate()` 的指标，继续 pull；高 DPM 或纯状态型（如 CPU 使用率）的指标，走 push。

> 💡 **译注**：**「resource metadata scrape job」这个设计有点反直觉——push 方案里为什么还留了个 pull 组件？值得解释**。原因是 **CloudWatch Metric Streams 推送的指标数据里，只有指标本身的维度和值，没有资源的完整元数据**（比如 tags、ARN 的完整结构、所属 VPC 等）。而这些信息恰恰是做**成本归属、责任划分、按 tag 过滤**时最需要的。**为什么不把这些元数据也塞进 metric stream？** 因为**元数据变化频率极低、体量又大**，如果每次推指标都带全量 tags，会把数据量撑爆。**所以设计成两个通道**：**指标流走 push（高频、小体量）**，**元数据走定期 scrape（低频、大体量），在摄取时通过 join 把两者结合**。**有意思的是，这个模式和上一篇 Prometheus resource attribute 那篇讲的 `target_info` 模式本质上是同一套思路**——把"高频变化的数据"和"低频变化的描述性数据"分开存储，查询时再 join。**这个模式在高基数治理里非常常见**，值得记住。

> 💡 **译注**：**迁移策略里「不必一次性迁移所有 namespace，dashboard 和告警会跨数据源继续工作」这句话，其实是这个产品设计最聪明的地方**。因为迁移最大的心理障碍不是技术，而是**"我改了会不会把现有 dashboard 和告警弄坏"**。而这里的设计让**两种采集方式产出的是同一套指标名和 label 结构**，所以下游的 PromQL 查询完全不需要改——它们根本不关心数据是 push 来的还是 pull 来的。**这是一个"可渐进替换"（strangler pattern）的经典实现**：新旧两条路径并存，按 namespace 粒度逐步切换，出问题时可以立刻切回。**这个设计原则值得推广到任何基础设施迁移**：**接口层保持一致，实现层允许并存**，迁移就从"大爆炸式切换"变成了"可回滚的渐进过程"。文末提到的「达到与 scrape job 的功能对等（feature parity）」也正是这个前提——**没有功能对等，就无法并行运行，也就无法渐进迁移**。

> 💡 **译注**：**文末"接下来"提到的两项能力——「选择哪些 tag 附加到流式指标」与「对 label 应用 Prometheus relabel 规则」——其实是在补 push 方案相比于自建 Alloy 的最大短板**。如果你自建一个 Grafana Alloy 实例去 pull CloudWatch，你可以用完整的 `relabel_config` 做任意的标签加工：丢弃、重命名、按正则过滤、组合。而**托管的 push 集成为了简化，把这一层固化掉了**——你只能接受它给的标签结构。**这在实践上会造成具体问题**：比如你想统一多个 AWS 账号的 label 命名、或者想丢掉某个高基数的 tag 来控制成本，托管方案做不到。**所以"feature parity"这个说法要打个折扣**——文中说的是与 CloudWatch scrape job 对等，不是与自建 Alloy 对等。**这就是托管服务永恒的张力的**：它把运维负担降到最低，代价是把控制权也交出去了一部分。**选择时先问自己：你的标签结构是标准化的、还是需要定制加工？** 前者适合托管，后者可能需要自建。

---

## 总结

**关键结论**

- pull 式 scrape job 默认每 5 分钟向 CloudWatch 查询一次新指标
- 发现它不仅更易运维，而且至少省钱 10 倍
- Streams 观测自己的 AWS 资源，发现它比旧的 scrape job 至少省钱 10 倍

**行文脉络**

- Push——而不是 pull——换来安心
- 近实时的指标
- 接下来

*（本段由正文结构与核心要点自动整理。）*
