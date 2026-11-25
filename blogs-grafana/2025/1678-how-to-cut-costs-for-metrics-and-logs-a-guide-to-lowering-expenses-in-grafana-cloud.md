# 如何降低 metrics 与 logs 成本：Grafana Cloud 降本指南

> 原文标题：How to cut costs for metrics and logs: a guide to lowering expenses in Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-cut-costs-for-metrics-and-logs-a-guide-to-lowering-expenses-in-grafana-cloud/
> 发布日期：2025-02-13

---


## 核心要点

- TeleTracking 是 Adaptive Logs 的早期采用者，其日志量已减少 50%——这是潜在成本节省的领先指标
- 截至目前，Adaptive Metrics 已为 1,500 多个组织平均降低 35% 的 metrics 成本
- 不过，有时确实需要更高的抓取间隔（<10% 的用例），例如
- 例如，管理一批 Web 服务器时，如果不小心把抓取间隔设为 10 秒（6 DPM）而非 60 秒（1 DPM），就意味着你要摄取 6 倍的数据，却没有额外的可见性收益
- 对大多数用例来说，1 DPM 通常已经足够，而且这也是大多数采集器的默认设置，包括 OpenTelemetry Collector、Prometheus 与 Grafana Alloy

## 导读

可观测性对维护系统可靠性至关重要，但随着基础设施扩展，成本也随之上升。在 metrics 与 logs 之间，管理遥测数据可能变得既繁重又昂贵。（全文分 3 个小节展开。）

---

[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 在设计上本就追求成本效率，但规模化仍会带来成本挑战。好消息是？Grafana 提供强大的工具与最佳实践，帮助你优化可观测性数据并控制支出。

本文探讨在 Grafana Cloud 中随规模增长而降低 metrics 与 logs 成本的方法。无论你是刚接触 Grafana 还是长期用户，这些策略都旨在让你的可观测性投入更高效、更有效。

## 优化 metrics 成本的最佳实践

![](https://grafana.com/media/blog/2025/02/cut-costs/cut-costs-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Metrics 是用于监控系统的最常见遥测数据类型，但随着数据量指数级增长，它们很快就会失控。我们先介绍 Grafana 中指标摄取率偏高的两个最常见原因：数据点每分钟数（DPM）与 cardinality。

> 💡 **译注**：DPM 和 cardinality 之所以被放在一起讲，是因为它们**相乘**决定计费量：摄入量 ≈ 活跃时间序列数 × 每条序列的点数。前者由 label 组合数（基数）决定，后者由抓取间隔决定。这也解释了两类工具的分工——客户端过滤砍基数、调 `scrape_interval` 砍 DPM，二者互不替代，只调一个往往只能拿到一半的降幅。

### DPM

DPM 指你配置的指标抓取间隔。例如：

- **1 DPM** = 每 60 秒抓取一次指标
- **2 DPM** = 每 30 秒抓取一次指标
- **4 DPM** = 每 15 秒抓取一次指标

对大多数用例来说，1 DPM 通常已经足够，而且这也是大多数采集器的默认设置，包括 OpenTelemetry Collector、Prometheus 与 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt)。

![](https://grafana.com/media/blog/2025/02/cut-costs/cut-costs-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

意外的配置错误或从其他系统继承来的设置，是意外尖峰与不必要的高抓取间隔的主要成因。

不过，有时确实需要更高的抓取间隔（<10% 的用例），例如：

- **何时可能需要更高 DPM：** 关键系统的实时监控，如高频交易或医疗设备。
- **何时不需要更高 DPM：** 变化缓慢的指标，如服务器健康检查、基础设施性能基线或标准应用日志。

例如，管理一批 Web 服务器时，如果不小心把抓取间隔设为 10 秒（6 DPM）而非 60 秒（1 DPM），就意味着你要摄取 6 倍的数据，却没有额外的可见性收益。调回 1 DPM 可同时把噪声与成本降低到 1/6！

作为 Grafana Cloud 用户，要查看当前 DPM 配置，请登录你的 Grafana 实例。（如果你还没有，可以今天就注册[永久免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。）在左侧菜单选择 **Administration** > **Cost management** > **Billing dashboard**。

进入计费 Dashboard 后，向下滚动到 metrics 区域，选择 "Metrics Ingestion Details" 下拉项。

![](https://grafana.com/media/blog/2025/02/cut-costs/cut-costs-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

这里你会看到当前的 stack 及其运行的 DPM，大致如下：

![](https://grafana.com/media/blog/2025/02/cut-costs/cut-costs-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

如果 DPM 高于所需，请在 Prometheus 或其他兼容采集器的配置中修改 `scrape_interval`。（[这里](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/metrics-costs/adjust-data-points-per-minute/?pg=blog&plcmt=body-txt)是降低 DPM 的文档。）Grafana Alloy 或 OpenTelemetry Collector 等系统的文档中通常都有默认配置，简单调整就能立刻省钱。

### Adaptive Metrics

![](https://grafana.com/media/blog/2025/02/cut-costs/cut-costs-5.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

手工分析数百万条时间序列的使用模式是一项困难且易错的工作。它要求你逐一检查指标在 Dashboard、告警、查询与脚本中的使用情况。

这就是 [Adaptive Metrics](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/metrics-costs/control-metrics-usage-via-adaptive-metrics/?pg=blog&plcmt=body-txt) 如此革命性的原因。Adaptive Metrics 是 Grafana Cloud 独有功能，它分析你的指标使用情况，并建议把未使用或部分使用的指标聚合为自身更低基数的版本。截至目前，**Adaptive Metrics 已为 1,500 多个组织平均降低 35% 的 metrics 成本**。

"我们会仔细关注指标与成本消耗，过去我们要手工评估每一条指标来判断该丢弃什么，这个过程极其耗时且枯燥，"[SailPoint 的 DevOps 工程师 Lydia Clarke 说](https://grafana.com/success/sailpoint/?pg=blog&plcmt=body-txt)。"Grafana Cloud Adaptive Metrics 通过为我们的环境生成精选建议，简化了这个过程，把花费的时间减少了一半。真希望我能早点用上这个功能。"

在尚未使用 Adaptive Metrics 的人中，我们经常听到一个担忧：*"万一我把以后需要的东西删了怎么办？"* 别担心——你可以随时切换规则并回滚改动。此外，我们会聚合基数最高的 label 而保留其他 label，从而围绕该指标保留一条线索，方便开发者将来需要时发现它。

需要注意的是，我们专门把该方案设计为对你的现有系统毫无影响。聚合并不新鲜，但这里的独特之处在于能尊重你的使用模式，意味着无需重写 Dashboard、告警或此前执行过的查询。

![](https://grafana.com/media/blog/2025/02/cut-costs/cut-costs-6.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

要开始优化指标，只需打开 Grafana 实例 > 在左侧菜单选择 **Administration** > **Cost management** > **Metrics cost management** > **Adaptive Metrics**。

这样你就能看到当前所有可切换的建议。

![](https://grafana.com/media/blog/2025/02/cut-costs/cut-costs-7.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 客户端过滤

当然，如果你的指标完全没用，那最好从一开始就不要采集它们。

如果说 Adaptive Metrics 是在*摄取之后*优化数据，那么[客户端过滤](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/reduce-costs/metrics-costs/client-side-filtering/?pg=blog&plcmt=body-txt)让你从一开始就控制发给 Grafana Cloud 的内容。这涉及配置数据采集器，在源头过滤掉不必要的指标。

![](https://grafana.com/media/blog/2025/02/cut-costs/cut-costs-8.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

在这里你可以精确控制发送哪些指标与 label，从而聚焦于对具体用例最重要的数据。剩下的可以用 Adaptive Metrics 优化，或者反过来。

现在你可能想问：为什么有人会用客户端过滤来省钱，而不是全靠 Adaptive Metrics？主要有两个原因：

- 它通过提前排除低价值数据来降低摄取成本。
- 它让团队能精确控制转发哪些指标与 label。

例如，一个管理 Kubernetes 集群的 DevOps 团队可能发现若干未使用的指标——比如 debug 级日志或内部组件状态更新——并在源头把它们过滤掉。这既降低成本，又保留了排障所需的相关数据。

接下来看如何把它付诸实践。实现 metrics 客户端过滤的一种方式是使用 [`write_relabel_config`](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#relabel_config) [这一 Prometheus 特性](https://prometheus.io/docs/prometheus/latest/configuration/configuration/#relabel_config)。它让你控制哪些指标被发送到远程存储（如 Grafana Cloud）。

```yaml
remote_write:
- url:
 remote_timeout: 30s
 write_relabel_configs:
 - source_labels: [__name__]
   regex: "apiserver_request_total|kubelet_node_config_error|kubelet_runtime_operations_errors_total"
   action: keep
 basic_auth:
   username: <your_remote_endpoint_username_here>
   password: <your_remote_endpoint_password_here>
```

这个配置片段演示了"允许列表"（allowlisting）方式。它只保留指定的指标（`apiserver_request_total`、`kubelet_node_config_error` 与 `kubelet_runtime_operations_errors_total`），在发送到远程存储之前丢弃其他所有指标。

下图对比两种降本时机的差异：

```
  应用 / exporter                Grafana Cloud
 ┌──────────────┐              ┌──────────────────────┐
 │              │              │ ① 摄取（按用量计费） │
 │              │──全部发送──▶ │    ▲                 │
 │              │              │    │ client-side     │
 └──────────────┘              │    │ filtering       │
                               │    │ 在此拦截        │
                               │  ┌─┴──────────────┐  │
                               │  │ ② 存储与查询   │  │
                               │  └─┬──────────────┘  │
                               │    │ adaptive metrics│
                               │    │ 在此聚合降基数  │
                               │  ┌─▼──────────────┐  │
                               │  │ ③ 计费         │  │
                               │  └────────────────┘  │
                               └──────────────────────┘
```

客户端过滤在计费前拦截，省的是摄取费；Adaptive Metrics 在存储层聚合，省的是 active series 计费。两者互补。

## 优化 logs 成本的最佳实践

![](https://grafana.com/media/blog/2025/02/cut-costs/cut-costs-9.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

日志是遥测成本上升的第二大驱动因素，但 ROI 往往不成比例地扩展。随着系统增长，服务、交互与用户数量也在增加。这种日志的指数级增长常常超出有效利用它们的能力。

日志中经常包含重复或低价值的数据，例如调试信息、冗长输出或冗余元数据。这些数据带来存储与处理成本，却没有相应的收益。

不仅如此，在捕获了所有这些额外数据之后，团队还要为留存与处理开销付费。这简直是一场噩梦！

话虽如此，日志仍是大多数团队可观测性设置中不可或缺的部分，所以我们来看看如何让它们更经济。

### Adaptive Logs

又一个改变游戏规则的功能！作为我们[不断壮大的 Adaptive Telemetry 套件](https://grafana.com/blog/2025/01/14/what-is-adaptive-telemetry-and-how-can-it-reduce-mttr-noise-and-cost/?pg=blog&plcmt=body-txt)的一部分，Adaptive Logs 是一个由 AI/ML 驱动的功能，它大规模分析可观测性数据，识别频繁出现的日志模式，并基于使用情况提供量身定制的优化建议。和 Adaptive Metrics 一样，我们建议丢弃你未使用的遥测。（除成本之外，这还能通过降低噪声改善系统可见性。）

![](https://grafana.com/media/blog/2025/02/cut-costs/cut-costs-10.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Adaptive Logs 在 ObservabilityCON 2024 上推出，用户已经在享受它的收益。

"Adaptive Logs 有助于降低噪声，让有价值的日志更容易被发现，最终帮我们节省成本，"TeleTracking 的 Software Engineer II Andrew Qu 说。TeleTracking 是 Adaptive Logs 的早期采用者，其日志量已减少 50%——这是潜在成本节省的领先指标。

找到这个方案很容易。步骤与 Adaptive Metrics 类似：打开 Grafana 实例 > 在左侧菜单选择 **Administration** > **Cost management** > **Logs cost management** > **Adaptive Logs**。

![](https://grafana.com/media/blog/2025/02/cut-costs/cut-costs-11.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### Log Volume Explorer

![](https://grafana.com/media/blog/2025/02/cut-costs/cut-costs-12.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

Adaptive Logs 很好，但意外的日志尖峰仍会造成混乱。团队常常手忙脚乱地要确定来源（例如哪个团队、应用、容器或命名空间）、评估日志能否减少，并弄清尖峰原因（比如新项目或新服务）。

[Log Volume Explorer](https://grafana.com/docs/grafana-cloud/whats-new/2024-02-29-log-volume-explorer/?pg=blog&plcmt=body-txt)提供日志量的只读视图，帮助用 label 精确定位日志流量来源，让你更好地理解与管理日志用量。

这个强大的视图帮助你：

- 识别产生日志最多的团队、环境、集群或应用
- 可视化日志量趋势，发现尖峰或成本驱动因素
- 下钻到特定 label 以聚焦关注点
- 通过理解日志模式优化留存策略，降低存储成本
- 发现降低冗长程度或裁剪不必要日志的机会

很酷吧？

要开始使用，在 Grafana Cloud 实例左侧菜单进入 **Administration**，然后 **Cost management** > **Logs cost management** > **Log Volume Explorer**。

假设你想找出过去一周环境中哪个服务产生了最高日志量。在 Log Volume Explorer 中，选择要探索的日志实例，然后在时间范围选择器中选择 "last 7 days" > 从下拉菜单中选择 `service_name` label > 选择 "a group by value"（可选）> **Submit**。魔法发生！

![](https://grafana.com/media/blog/2025/02/cut-costs/cut-costs-13.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 在 Grafana Cloud 中降本的更多方式

我们已经介绍了高可观测性账单的主要贡献者（metrics 与 logs）以及如何优化它们，不过还有一些其他 Grafana Cloud 功能，可帮助你在保持正确可见性水平的前提下，优化整个技术栈的成本：

- **成本管理中心（cost management hub）：** 这本质上是 Grafana Cloud 中一套[集中的工具集](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/?pg=blog&plcmt=body-txt)，用于帮助你监控、控制并优化可观测性支出。它可通过 Admin 菜单访问，包含用量归因报表（识别团队级消耗）、计费/用量 Dashboard（跟踪月度用量与预估成本）、用量告警（防止意外超额）以及 cardinality 管理 Dashboard（有效分析与管理指标基数）等功能。
- **持续 profiling：** 另一种新兴的可观测性遥测信号，[持续 profiling](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/profiles/concepts/what-is-profiling/?pg=blog&plcmt=body-txt)通过提供代码级应用性能的详细洞察，帮助团队优化成本。通过识别资源密集的函数或代码库中的瓶颈，团队可以针对性地优化特定区域，减少不必要的计算与内存使用。这不仅提升应用效率，也降低基础设施成本。
- **Adaptive Tracing（路线图）：** 我们会持续投入以降低成本为导向的方案。为应对 traces 采纳率的上升，Grafana Labs [近期收购了 TailQtrl](https://grafana.com/blog/2024/09/24/grafana-labs-acquires-tailctrl/?pg=blog&plcmt=body-txt)，以加速 Adaptive Tracing 的开发，敬请期待更多内容。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、Dashboard 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- TeleTracking 是 Adaptive Logs 的早期采用者，其日志量已减少 50%——这是潜在成本节省的领先指标
- 截至目前，Adaptive Metrics 已为 1,500 多个组织平均降低 35% 的 metrics 成本
- 不过，有时确实需要更高的抓取间隔（<10% 的用例），例如

**行文脉络**

- 优化 metrics 成本的最佳实践
- 优化 logs 成本的最佳实践
- 在 Grafana Cloud 中降本的更多方式

*（本段由正文结构与核心要点自动整理。）*
