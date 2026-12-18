# VictoriaMetrics Cloud：2024 年 Q4 有哪些新东西？

> 原文标题：VictoriaMetrics Cloud: What's New in Q4 2024?
> 原文链接：https://victoriametrics.com/blog/q4-2024-whats-new-victoriametrics-cloud/
> 发布日期：2025-01-02

---


## 核心要点

- 自 VictoriaMetrics Cloud 发布以来，这段旅程令人兴奋：我们让许多人用上了一套托管式、简单、可靠、高效的监控方案，把监控成本降低最多 5 倍
- VictoriaMetrics Cloud 将监控成本降低 5 倍
- 在我们的 Q3 更新中，我们分享了新的集成、新的 cluster 拓扑以及大量易用性改进，如何把企业从基础设施维护中解放出来，同时提供深入、可行动的洞察
- 2. 我们会使用 OpenTelemetry 的 write url，它大致长这样
- 这意味着用户可以专注于自己的业务运营与代码，而由我们来负责监控基础设施的管理，包括自动备份与弹性扩展，并采用按量付费（pay-as-you-go）的计费方式

## 导读

自 VictoriaMetrics Cloud 发布以来，这段旅程令人兴奋：我们让许多人用上了一套托管式、简单、可靠、高效的监控方案，[把监控成本降低最多 5 倍](https://victoriametrics.com/blog/victoriametrics-cloud-reduces-monitoring-costs-by-5x/)。 VictoriaMetrics Cloud 的设计目标是消除运行基础设施的负担，事实证明它带来了颠覆性变化： 它提供了广受欢迎的 VictoriaMetrics 开源 time-series 数据库的可扩展性与能力，并附加 Enterprise 特性，但这一次是完全托管的。 这意味着用户可以专注于自己的业务运营与代码，而由我们来负责监控基础设施的管理，包括自动备份与弹性扩展，并采用按量付费（pay-as-you-go）的计费方式。（全文分 6 个小节展开。）

---

自 VictoriaMetrics Cloud 发布以来，这段旅程令人兴奋：我们让许多人用上了一套托管式、简单、可靠、高效的监控方案，[把监控成本降低最多 5 倍](https://victoriametrics.com/blog/victoriametrics-cloud-reduces-monitoring-costs-by-5x/)。
VictoriaMetrics Cloud 的设计目标是消除运行基础设施的负担，事实证明它带来了颠覆性变化：
它提供了广受欢迎的 VictoriaMetrics 开源 time-series 数据库的可扩展性与能力，并附加 Enterprise 特性，但这一次是完全托管的。
这意味着用户可以专注于自己的业务运营与代码，而由我们来负责监控基础设施的管理，包括自动备份与弹性扩展，并采用按量付费（pay-as-you-go）的计费方式。

在我们的 [Q3 更新](https://www.youtube.com/live/KcWJXAhNUTA?feature=shared&t=2017)中，我们分享了新的集成、新的 cluster 拓扑以及大量易用性改进，如何把企业从基础设施维护中解放出来，同时提供深入、可行动的洞察。

今天，在新年伊始，如果你错过了我们最新的[线上聚会](https://www.youtube.com/watch?v=F1SBAUy563M)，
我们想更详细地介绍 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 最新、最棒的增强。
这些更新包括两个新集成、改进的计费功能、更丰富的文档、更友好的界面以及更强的易用性——每一项都旨在让你的监控体验更顺畅、更高效。

但这还不是全部——继续往下读，看看 VictoriaMetrics Cloud 接下来会有什么！

> 💡 **译注**：VictoriaMetrics Cloud 是 VictoriaMetrics 的托管服务形态，底层仍是同一套 VictoriaMetrics 引擎，但把部署、扩缩容、备份、升级这些运维工作交给服务方。它与自建的关键差异在于：写入/查询要走带 `accountID` 的 URL 路径（如 `/insert/0/...`、`/select/0/...`），鉴权靠 Bearer token；此外还多出 `opentelemetry.usePrometheusNaming` 这类托管侧的开关来抹平不同协议的命名差异。

## 集成

VictoriaMetrics Cloud 已经提供了许多方式，方便从各种不同来源与技术栈进行数据写入、可视化、检索甚至通知。
从启用 [Kubernetes 监控](https://docs.victoriametrics.com/victoriametrics-cloud/how-to-monitor-k8s/#)、
[设置告警](https://docs.victoriametrics.com/victoriametrics-cloud/alertmanager-setup-for-deployment/)，
到通过 VMAgent 和 Vector 采集工作负载数据，再到在 Perses 或 Grafana 中做仪表盘。这项工作还在持续演进，这一次我们又要加入两个新集成。

![](https://victoriametrics.com/blog/q4-2024-whats-new-victoriametrics-cloud/integrations.webp)VictoriaMetrics Cloud 中可用的集成

在深入之前，请记住：接入 VictoriaMetrics Cloud 非常简单。这是因为 VictoriaMetrics 几乎兼容市面上所有协议（如果我们漏了什么，[告诉我们！](https://victoriametrics.com/contact-us/)）。基于这种灵活性，**一切归结为只需调整一些 read 或 write token**。就这么简单！无论如何，我们知道这个领域很庞杂，逐个翻阅每个工具的文档会让人精疲力尽。这就是为什么我们在 VictoriaMetrics Cloud 用户界面里内嵌了直接、易用的分步指南，来简化云用户的这类体验。

无论如何，如果你想知道具体怎么做，下面我们总结两个全新集成所需的步骤——它们都能在最新版本的 VictoriaMetrics Cloud 中找到：通过 Data Firehose 和 curl 实现基于 CloudWatch 的无 agent AWS 监控服务。

下图示意 CloudWatch 指标经 Data Firehose 写入 VictoriaMetrics Cloud 的链路：

```
   ┌──────────────┐   metric stream   ┌─────────────────────┐
   │  AWS         │──────────────────▶│ Amazon Data Firehose│
   │  CloudWatch  │                   │ Source: Direct PUT  │
   └──────────────┘                   │ Dest: HTTP Endpoint │
                                      └──────────┬──────────┘
                                                 │ OTLP + GZIP
                                                 │ Bearer token
                                                 ▼
                                   ┌──────────────────────────────┐
                                   │  VictoriaMetrics Cloud       │
                                   │  /opentelemetry/api/v1/push  │
                                   │  或 /insert/0/opentelemetry/ │
                                   │      api/v1/push             │
                                   └──────────────┬───────────────┘
                                                  │
                                    查询时需打开 naming 转换开关
                                                  ▼
                                   ┌──────────────────────────────┐
                                   │ opentelemetry.usePrometheus  │
                                   │ Naming = true（Settings）     │
                                   └──────────────────────────────┘
```

### CloudWatch 集成

对那些想观测运行在 AWS 上的工作负载与平台、并导出
[Amazon CloudWatch 指标](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/working_with_metrics.html)的用户来说，这是一个很棒的补充。
在这个方案里，数据传输走
[OpenTelemetry](https://opentelemetry.io)，经由 [Amazon Data Firehose](https://aws.amazon.com/firehose/)。
顺便说一句，如果你想更深入了解这个集成，可以阅读 [ITNEXT](https://itnext.io/) 上由 [Arseny Zinchenko](https://setevoy.medium.com/) 撰写的
[这篇文章](https://itnext.io/victoriametrics-cloud-integration-with-aws-data-firehose-for-cloudwatch-metrics-2420c53dc854)。

![](https://victoriametrics.com/blog/q4-2024-whats-new-victoriametrics-cloud/cloudwatch.webp)VictoriaMetrics Cloud 中的 CloudWatch 集成

总而言之，你只需要按以下步骤操作：

1. 在 AWS Console 中创建一个 Firehose Stream，*Source* 选 **Direct PUT**，*Destination* 选 **HTTP Endpoint**，并给它起个名字。
2. 我们会使用 OpenTelemetry 的 write url，它大致长这样：

   - Url：`https://<your_cluster_url>/opentelemetry/api/v1/push`；如果你运行的是 cluster 版本，则是 `https://<your_cluster_url>/insert/0/opentelemetry/api/v1/push`
   - Access key：`Bearer *******`（你的 write bearer token）
   - Encoding：`GZIP`
3. 配置一个 S3 bucket
4. 之后，在 AWS CloudWatch 中**创建一个 metric stream**，目标指向刚创建的 **Custom setup with Firehose**，并给它起个名字。

由于我们是通过 OpenTelemetry 把这些 metric 导出到 VictoriaMetrics Cloud 的，需要注意查询时两种格式存在差异。但别担心！要自动把 metric 转换成 Prometheus 兼容格式，我们只需在 Settings 标签页（“Advanced settings” 区域）中启用 `opentelemetry.usePrometheusNaming` flag：

![](https://victoriametrics.com/blog/q4-2024-whats-new-victoriametrics-cloud/otelflag.webp)启用 OpenTelemetry 到 Prometheus 的命名转换 flag

没那么难，对吧？记住你可以在用户界面里找到完成这个集成的分步指南。

### 用 curl 读取、查询与导出数据

漂亮的仪表盘和现代集成很棒，我们也很喜欢！但有时候我们就是需要靠 curl 摆脱很多困境。无论是想手动加一点数据做测试、在生产中通过几百行的 bash 脚本做大规模自动化，还是在 Jenkins job 里导出一些 metric 供后续分析，curl 一个 API 都既实用又方便。

这就是为什么我们加入了这个简单却强大的集成来引导你完成。和之前的集成一样，你会在用户界面里看到这些信息，并有向导带你一步步操作！

![](https://victoriametrics.com/blog/q4-2024-whats-new-victoriametrics-cloud/curl.webp)用 curl 读取、查询与导出数据

当然，没有比这更简单的了！记住，我们只需要从 VictoriaMetrics Cloud 部署中取得 Read 或 Write 的 **Access token**，再把它们加到 Authorization header 里：

#### 用 curl 写入数据：

```
curl \
  -H 'Authorization: Bearer <your_token>' \
  -X POST 'https://<your_cluster_url>/insert/0/prometheus/api/v1/import/prometheus' \
  -d 'foo{bar="baz"} 123'
```

#### 用 curl 查询数据：

```
curl \
  -H 'Authorization: Bearer <your_token>' \
  'https://<your_cluster_url>/select/0/prometheus/api/v1/query' \
  -d 'query=sum(foo)'
```

#### 用 curl 导出数据：

```
curl \
  -H 'Authorization: Bearer <your_token>' \
  'https://<your_cluster_url>/select/0/prometheus/api/v1/export' \
  -d 'match={__name__=~".*"}'
```

当然，你也可以使用 [VictoriaMetrics 提供的其他 API](https://docs.victoriametrics.com/url-examples/)。

## 计费增强

*「我把这张发票放哪了？」「这个我已经付过钱了吗？」「我是不是忘了付那笔？」……*

如果这些问题听起来耳熟，那这项增强就是为你准备的。在收集了用户反馈之后，我们清楚地意识到：除了通知和 AWS 集中支付页面之外，还需要一个 Invoices 页面，让你可以在单一页面上查看并下载所有账单，同时通过信用卡跟踪过去和近期付款的状态。

你可以在 Invoices 中找到这些新信息，它与 Usage 和 Payment methods 标签页并列。

![](https://victoriametrics.com/blog/q4-2024-whats-new-victoriametrics-cloud/billing-2.webp)计费页面中新增的 Invoices 标签页

## 文档改进

*如果没有写进文档，它就不存在。* 这是软件界的一条铁律，就像「周五上线不是个好主意」一样确凿。这就是为什么我们持续改进文档。看看我们新的
[Billing](https://docs.victoriametrics.com/victoriametrics-cloud/billing/)、
[Audit logs](https://docs.victoriametrics.com/victoriametrics-cloud/audit-logs/) 和
[VictoriaMetrics Cloud API](https://docs.victoriametrics.com/victoriametrics-cloud/api/)
文档页面，并告诉我们你的想法！

![](https://victoriametrics.com/blog/q4-2024-whats-new-victoriametrics-cloud/docs.webp)包含产品信息与指南的 Documentation 区域

## UI 与易用性

最后要提的一件事（但在今年最后这段时间里，它**真的、真的**占用了我们大量注意力）是我们基于你们宝贵反馈，对用户界面导航与易用性所做的改进。

我们正在投入重大改动，让页面更具响应性（你懂的），这些改动已经体现在更短的加载时间和更顺滑的导航上。这是一项极其重要的任务，它为我们在规划中的后续改进扫清了障碍。敬请期待更多！

## 下一步是什么？

VictoriaMetrics Cloud 团队很兴奋能基于反馈继续提升用户体验，我们会始终专注于改进易用性与导航，让托管监控方案用起来更简单。

此外，我们已经在开发新的 Alert Manager 部署选项、更多集成、在云 UI 内直接支持 Organizations 管理，以及一种监控和管理云部署的新方式。敬请期待，因为新的更新很重磅！

最后但同样重要……你听说过 [VictoriaLogs](https://victoriametrics.com/products/victorialogs/) 吗？
你想要它的托管版本吗？如果是，请在 [victoriametrics.com/contact-us/](https://victoriametrics.com/contact-us/) 告诉我们你的用例。

感谢阅读并提供宝贵反馈。无论是 Open Source、Enterprise 还是 Cloud，你的反馈与贡献都是我们每天变得更好的原因。下次更新见！

还有……记住你可以[免费试用 VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/)！
[今天就注册](https://console.victoriametrics.cloud/signUp)！

## 延伸阅读

- [VictoriaMetrics Cloud 将监控成本降低 5 倍](https://victoriametrics.com/blog/victoriametrics-cloud-reduces-monitoring-costs-by-5x/)
- [VictoriaMetrics Cloud：与 AWS Data Firehose 集成以获取 CloudWatch 指标 | 作者 Arseny Zinchenko (setevoy) | ITNEXT](https://itnext.io/victoriametrics-cloud-integration-with-aws-data-firehose-for-cloudwatch-metrics-2420c53dc854)
- [VictoriaMetrics 借助 VictoriaLogs 高效简化日志复杂性](https://victoriametrics.com/blog/victoriametrics-efficiently-simplifies-log-complexity-with-victorialogs/)
- [https://victoriametrics.com/products/cloud/](https://victoriametrics.com/products/cloud/)
- [https://victoriametrics.com/products/victorialogs/](https://victoriametrics.com/products/victorialogs/)

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [cloud](https://victoriametrics.com/blog/tags/cloud/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [roadmap](https://victoriametrics.com/blog/tags/roadmap/)
- [opentelemetry](https://victoriametrics.com/blog/tags/opentelemetry/)
- [aws](https://victoriametrics.com/blog/tags/aws/)

---

## 总结

**关键结论**

- 自 VictoriaMetrics Cloud 发布以来，这段旅程令人兴奋：我们让许多人用上了一套托管式、简单、可靠、高效的监控方案，把监控成本降低最多 5 倍
- VictoriaMetrics Cloud 将监控成本降低 5 倍
- 在我们的 Q3 更新中，我们分享了新的集成、新的 cluster 拓扑以及大量易用性改进，如何把企业从基础设施维护中解放出来，同时提供深入、可行动的洞察

**行文脉络**

- 集成
- 计费增强
- 文档改进
- UI 与易用性
- 下一步是什么？
- 延伸阅读

*（本段由正文结构与核心要点自动整理。）*
