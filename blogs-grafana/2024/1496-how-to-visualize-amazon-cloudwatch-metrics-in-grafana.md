# 如何在 Grafana 中可视化 Amazon CloudWatch 指标

> 原文标题：How to visualize Amazon CloudWatch metrics in Grafana
> 原文链接：https://grafana.com/blog/how-to-visualize-amazon-cloudwatch-metrics-in-grafana/
> 发布日期：2024-05-23

---


## 核心要点

- 这累计起来是超过 200 个来自 Grafana Labs 员工的 PR，以及若干重要特性
- AWS SDK v2 支持
- 除非你把 EC2 instance ID 背得滚瓜烂熟（我就背不下来！
- AWS DDoS 防护支持及其他 CloudWatch namespace
- 大量性能增强、缺陷修复与代码质量改进

## 导读

在广阔的可观测性世界里，可视化 Amazon CloudWatch 采集的指标有很多选择。正因如此，你常常要面对一堆决策——关于成本、配置、灵活性等等。在 Grafana Labs，我们坚持「大帐篷」（big tent）理念，意思是不会逼你做某个选择，甚至不会告诉你必须把 CloudWatch 指标搬到 Grafana Cloud。（全文分 5 个小节展开。）

---

这种灵活性很好，但也常让用户困惑：哪个选项才适合我？所以我们写了这篇文章，帮你理解在 Grafana 中可视化 AWS 指标的四种主要选项：

1. Grafana Labs 的 [Amazon CloudWatch 数据源](https://grafana.com/docs/grafana/latest/datasources/aws-cloudwatch/?pg=blog&plcmt=body-txt)
2. 使用 [AWS Observability app](https://grafana.com/solutions/cloud-monitoring-aws/?pg=blog&plcmt=body-txt) 的 [AWS Observability CloudWatch 指标](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/aws/cloudwatch-metrics/?pg=blog&plcmt=body-txt)
3. 运行带 [CloudWatch exporter](https://grafana.com/docs/alloy/latest/reference/components/prometheus.exporter.cloudwatch/?pg=blog&plcmt=body-txt) 的 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt)
4. 运行 [yet-another-cloudwatch-exporter](https://github.com/nerdswords/yet-another-cloudwatch-exporter)（YACE）——一个面向 CloudWatch 的开源 Prometheus exporter

## 可视化不同部署模型

在深入对比之前，我们先看看每种选项的典型部署形态，以便你对其各自做什么形成直观概念。

下图示意四种方案的部署差异：

```
  ① Amazon CloudWatch 数据源（数据留在 AWS）
  ┌──────────┐   查询即取   ┌──────────────┐
  │ Grafana  │─────────────▶│ CloudWatch   │
  │          │◀─────────────│ API          │
  └──────────┘              └──────────────┘
   按查询次数付费，支持 metric math / Metrics Insights

  ② AWS Observability app（托管 YACE）
  ┌──────────┐              ┌──────────────────────┐   ┌──────────┐
  │ Grafana  │◀──PromQL─────│ 托管 YACE (Grafana    │◀──│CloudWatch│
  │          │              │ Cloud 侧运行)        │   │  API     │
  └──────────┘              └──────────────────────┘   └──────────┘
   数据落到 Grafana Cloud 的 Prometheus 存储

  ③ Grafana Alloy + CloudWatch exporter（自托管）
  ┌──────────┐              ┌──────────────────────┐   ┌──────────┐
  │ Grafana  │◀──PromQL─────│ Alloy (你运行)       │◀──│CloudWatch│
  │          │              │ prometheus.exporter  │   │  API     │
  └──────────┘              └──────────────────────┘   └──────────┘
   抓取间隔、dimension filter 等由你掌握

  ④ YACE 直接自托管（同样数据通路，配置最灵活，无官方支持）
  ┌──────────┐              ┌──────────────────────┐   ┌──────────┐
  │ Grafana  │◀──PromQL─────│ YACE (你运行)        │◀──│CloudWatch│
  └──────────┘              └──────────────────────┘   └──────────┘
```

> **注：** 如果你对 Grafana Labs 如何把 Alloy 作为 AWS Observability app 的一部分来运维感兴趣，请留意接下来几周会有一篇深入介绍此事的博客。

## 哪种方式适合你？

本文余下部分聚焦各种方式的异同。具体哪种最合适，取决于你的系统和团队需求，需要考虑的因素不少。但在展开之前，我们想强调：开始观测 AWS 环境最简单的方式是使用 Grafana Cloud。下面这棵简明的决策树\*应该能帮你找对方向。

下图示意这棵决策树的判断路径：

```
  开始
   │
   ├─ 想尽量少花钱、数据不必搬走？
   │     └─ 是 ──▶ ① Amazon CloudWatch 数据源
   │
   ├─ 想要零运维、并在 Grafana Cloud 里用 PromQL？
   │     └─ 是 ──▶ ② AWS Observability app
   │
   ├─ 想自己掌控抓取配置，用 Alloy 统一采集？
   │     └─ 是 ──▶ ③ Grafana Alloy + CloudWatch exporter
   │
   └─ 需要 YACE 独有的高级配置（接受无官方支持）？
         └─ 是 ──▶ ④ 自托管 YACE
```

*\*你可以在 Grafana Cloud 中使用 YACE 模式，但我们不推荐，因为那样我们无法通过[标准支持工单流程](https://grafana.com/docs/grafana-cloud/account-management/support/?pg=blog&plcmt=body-txt)提供支持。*

## 它们有什么相同之处？

这里列出的所有选项都使用 Amazon CloudWatch API（[ListMetrics](https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_ListMetrics.html) 与 [GetMetricData](https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_GetMetricData.html)）把数据呈现到 Grafana 上。这是好事，因为它确保所有选项都能产出相同的数据。（你也要注意，调用这些 API 会在你的 AWS 账号上产生费用。）

此外，每个选项都支持广泛的 CloudWatch namespace，包括通过自定义 namespace 支持[自定义指标](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/publishingMetrics.html)。

还有你也许不知道的一点：除了 Amazon CloudWatch 数据源，这里列出的其他选项其实都是不同包装下的 YACE！我们非常认真地对待「[开源刻在我们的 DNA 里](https://grafana.com/oss/?pg=blog&plcmt=body-txt)」这句话，因此我们为改进 CloudWatch 指标方案所做、并将继续做的所有工作，都已进入 YACE。这累计起来是超过 [200 个来自 Grafana Labs 员工的 PR](https://github.com/search?q=repo%3Anerdswords%2Fyet-another-cloudwatch-exporter+author%3Akgeckhart+author%3Acristiangreco+author%3Athepalbi+author%3Ajeschkies+author%3Aandriikushch+author%3Anikosmeds+author%3Atristanburgess&type=pullrequests)，以及若干重要特性：

- [改进后的资源与 CloudWatch 指标匹配算法](https://github.com/nerdswords/yet-another-cloudwatch-exporter/issues/821)
- [AWS SDK v2 支持](https://github.com/nerdswords/yet-another-cloudwatch-exporter/issues/921)
- [AWS DDoS 防护支持](https://github.com/nerdswords/yet-another-cloudwatch-exporter/pull/1040)及其他 [CloudWatch namespace](https://github.com/nerdswords/yet-another-cloudwatch-exporter/pull/1222)
- 大量[性能增强](https://github.com/nerdswords/yet-another-cloudwatch-exporter/pull/1092)、[缺陷修复](https://github.com/nerdswords/yet-another-cloudwatch-exporter/pull/438)与[代码质量改进](https://github.com/nerdswords/yet-another-cloudwatch-exporter/pull/1289)

## 它们有什么不同？

尽管有相似之处，也存在一些显著差异。我们把它拆成三个主要方面：存储、保真度与运维复杂度。

### 数据存在哪里

第一个关键差异是：Amazon CloudWatch 数据源把数据留在 AWS 中，给你直接查询的访问能力。这是让 CloudWatch 数据在 Grafana 中可视化的一个极具成本效益的方案。你按查询数据的频次付费。而且由于它力求镜像 CloudWatch 的许多特性，你还能用到[指标数学（metric math）](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/using-metric-math.html)与 [Metrics Insights 查询](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/query_with_cloudwatch-metrics-insights.html)等高级功能。

基于 YACE 的选项（AWS Observability app 与 Grafana Alloy CloudWatch exporter）都会把数据从 CloudWatch 抽取出来，转换成 Prometheus 兼容格式，并放到一个集中式存储中。这种方式专注镜像 CloudWatch 的原始数据，不支持 metric math 或 Metrics Insights 查询之类的高级特性。

当然，这就引出一个问题：为什么要花钱把这些数据从 CloudWatch 拉出来并存到别处？这个模型的一大卖点是：它让你能借助 PromQL 的强大能力，构建跨账号、跨 region、跨服务的仪表盘、告警与查询。我们来看看查询两个账号、两个 region 的 CPU 利用率会是什么样，以及用 PromQL 与用 Amazon CloudWatch 数据源的差异。

首先看用 Amazon CloudWatch 数据源查询 CloudWatch 数据的方式。从下图 Grafana 的 Explore 模式截图中可以看到，你必须每个账号配置一个 Amazon CloudWatch 数据源，并且用手动构建器一次只能查一个 region。

另一种方式是用 PromQL，你只需跑这一条带过滤条件的简单查询：

```promql
aws_ec2_cpuutilization_maximum{account_id=~"974410390816|account2", region=~"us-east-1|us-east-2"}
```

### 数据保真度

Amazon CloudWatch 数据源只与 AWS 的 CloudWatch API 交互，因此它只能给你原始 CloudWatch 指标，以及 CloudWatch 可用维度内的统计值。除非你把 EC2 instance ID 背得滚瓜烂熟（我就背不下来！），否则这些信息本身往往不足以支撑可执行的决策。

考虑到 CloudWatch 这个难以填补的缺口，基于 YACE 的选项提供了一个额外特性：「资源标签关联」（Resource Tag Association）。它会额外调用 AWS Resource Tagging API，把这些标签关联到 CloudWatch 指标上。能够用标签数据配合 CloudWatch 指标一起查询，让出问题时拿到可执行数据容易得多。我们看看带标签的 CPU 利用率查询是什么样：

```promql
aws_ec2_cpuutilization_maximum{account_id=~"974410390816|account2", region=~"us-east-1|us-east-2"} + on (name) group_left(tag_Application, tag_Name) aws_ec2_info
```

注意这里用到了 PromQL 的 `group_left`，稍微进阶一些。但如果你不是 Prometheus 专家也不必担心：我们在 AWS Observability app 里已经帮你处理好了，你可以直接按标签观测全部 EC2 与 RDS 资源——无需写查询。看看 [play.grafana.com](http://play.grafana.com?pg=how-to-visualize-amazon-cloudwatch-metrics-in-grafana&plcmt=in-text) 上的示例：

- [Amazon EC2](https://play.grafana.org/a/grafana-aws-app/dashboard/ec2?var-datasource=grafanacloud-prom&var-allTagsMultipleOptions=tag_Application&var-metrics=aws_ec2_cpuutilization_average&var-metrics=aws_ec2_cpuutilization_maximum&var-metrics=aws_ec2_status_check_failed_sum)
- [Amazon RDS](https://play.grafana.org/a/grafana-aws-app/dashboard/rds?var-datasource=bdi6x8p7vm29sd&var-region=$__all&var-account=$__all&var-scrape_job=$__all)

如果你想完全避开 `group_left`，基于 YACE 的选项（AWS Observability app 与 Grafana Alloy CloudWatch exporter）提供了一个特性，允许你[把标签直接加到 CloudWatch 指标上](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/aws/cloudwatch-metrics/config-cw-metrics/?pg=blog&plcmt=body-txt#optionally-configure-resource-tag-use-1)，从而把查询还原成最初的形态：

```promql
aws_ec2_cpuutilization_maximum{account_id=~"974410390816|account2", region=~"us-east-1|us-east-2"}
```

欢迎在 [play.grafana.com](https://play.grafana.org/explore?schemaVersion=1&panes=%7B%2244l%22:%7B%22datasource%22:%22grafanacloud-prom%22,%22queries%22:%5B%7B%22refId%22:%22A%22,%22expr%22:%22aws_ec2_cpuutilization_maximum%7Baccount_id%3D~%5C%22974410390816%7Caccount2%5C%22,%20region%3D~%5C%22us-east-1%7Cus-east-2%5C%22%7D%20%2B%20on%20%28name%29%20group_left%28tag_Application,%20tag_Name%29%20aws_ec2_info%22,%22range%22:true,%22instant%22:true,%22datasource%22:%7B%22type%22:%22prometheus%22,%22uid%22:%22grafanacloud-prom%22%7D,%22editorMode%22:%22code%22,%22legendFormat%22:%22__auto%22,%22hide%22:false%7D,%7B%22refId%22:%22B%22,%22expr%22:%22aws_ec2_cpuutilization_maximum%7Baccount_id%3D~%5C%22974410390816%7Caccount2%5C%22,%20region%3D~%5C%22us-east-1%7Cus-east-2%5C%22%7D%22,%22range%22:true,%22instant%22:true,%22datasource%22:%7B%22type%22:%22prometheus%22,%22uid%22:%22grafanacloud-prom%22%7D,%22editorMode%22:%22code%22,%22legendFormat%22:%22__auto%22,%22hide%22:true%7D%5D,%22range%22:%7B%22from%22:%22now-1h%22,%22to%22:%22now%22%7D%7D%7D&orgId=1) 的 Explore 中自由试验这两个查询版本。

### 运维复杂度

有两个「我们帮你运行」的选项：Amazon CloudWatch 数据源与 AWS Observability app。但如果你想对指标体验有更多控制，也随时可以选择自行运行 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=how-to-visualize-amazon-cloudwatch-metrics-in-grafana&plcmt=in-text) 甚至 YACE。自行运行让你能更精细地控制抓取间隔，并获得 dimension filter 之类更高级的 YACE 配置。

还有更多细节需要考虑，但上面这些是最大的区分点。为帮你消化这些内容、并给一份快速参考，下面这张全面的功能对比表配合前面的决策树使用。它们应能引导你做出所有 CloudWatch 指标相关的决策。

下图示意四种方案在关键维度上的取舍：

```
                     ① CW 数据源  ② Observability  ③ Alloy CW     ④ 自托管
                                   app              exporter       YACE
  ┌──────────────────┬────────────┬────────────────┬──────────────┬─────────┐
  │ 数据存放位置     │ 留在 AWS   │ Grafana Cloud  │ 你的 Prom    │ 你的    │
  │                  │            │ Prom 存储      │ 存储         │ Prom    │
  ├──────────────────┼────────────┼────────────────┼──────────────┼─────────┤
  │ 计费依据         │ 查询次数   │ 存储 + 采集    │ 自建成本     │ 自建    │
  ├──────────────────┼────────────┼────────────────┼──────────────┼─────────┤
  │ metric math      │  ✔         │  ✘             │  ✘           │  ✘      │
  │ Metrics Insights │  ✔         │  ✘             │  ✘           │  ✘      │
  ├──────────────────┼────────────┼────────────────┼──────────────┼─────────┤
  │ 跨账号/region    │  有限      │  ✔ (PromQL)    │  ✔ (PromQL)  │ ✔       │
  │ 资源标签关联     │  ✘         │  ✔             │  ✔           │ ✔       │
  ├──────────────────┼────────────┼────────────────┼──────────────┼─────────┤
  │ 运维负担         │  最低      │  低            │ 中           │ 高      │
  │ 官方支持         │  ✔         │  ✔             │  ✔           │  ✘      │
  └──────────────────┴────────────┴────────────────┴──────────────┴─────────┘
```

## 帐篷只会越来越大

如果你熟悉 CloudWatch，可能知道拉取数据并不是唯一的数据投递方式。CloudWatch 还提供[通过 Amazon Data Firehose 的指标流式传输](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch-Metric-Streams.html?pg=blog&plcmt=body-txt)，而你可能不知道，我们最近就用这个能力支持了 [AWS Observability app 的 Logs with Firehose 支持](https://grafana.com/blog/2024/05/07/logs-with-firehose-cost-effective-aws-log-streaming-to-grafana-cloud/?pg=how-to-visualize-amazon-cloudwatch-metrics-in-grafana&plcmt=in-text)。

我们还有更多工作在推进中。路线图包括用 Grafana Alloy 支持指标流式传输，以及无需 agent 的 AWS Observability app 体验。我们还计划深入 CloudWatch for OpenTelemetry 领域，看看能做些什么，把我们为我们最爱的开源 Prometheus exporter（YACE）所做的改进同样带给 OTel 用户。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：`group_left` 是 PromQL 的「多对一」向量匹配语法：左边（CPU 利用率）每个实例多条时间序列，右边（`aws_ec2_info`）每个实例只有一条携带标签的序列，`group_left(tag_Application, tag_Name)` 表示从右侧把这些标签「贴」到左侧每条结果上。前面 `+ on (name)` 的 `+` 是为了做一次向量运算以触发标签合并；若直接用 `* 0` 则不会引入标签。这也是为什么 YACE 提供了「直接把标签加到指标上」的选项——能让仪表盘作者完全绕开这段语法。

---

## 总结

**关键结论**

- 这累计起来是超过 200 个来自 Grafana Labs 员工的 PR，以及若干重要特性
- AWS SDK v2 支持
- 除非你把 EC2 instance ID 背得滚瓜烂熟（我就背不下来！

**行文脉络**

- 可视化不同部署模型
- 哪种方式适合你？
- 它们有什么相同之处？
- 它们有什么不同？
- 帐篷只会越来越大

*（本段由正文结构与核心要点自动整理。）*
