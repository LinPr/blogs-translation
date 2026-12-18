# Grafana Drilldown 应用：更完善的免查询体验（原 Explore apps）

> 原文标题：Grafana Drilldown apps: the improved queryless experience formerly known as the Explore apps
> 原文链接：https://grafana.com/blog/grafana-drilldown-apps-the-improved-queryless-experience-formerly-known-as-the-explore-apps/
> 发布日期：2025-02-21

---


## 核心要点

- 并回顾自去年 9 月完整套件发布以来我们对 Grafana Drilldown 应用所做的一些改进
- 新名称最快今天就会体现在 Grafana Cloud UI 中，并会包含在三月份发布的 Grafana 11.6 里
- 在这个示例中，你可以看到一个正则表达式被应用，匹配任何使用 8010 端口的 URL
- Prometheus 早已支持 OpenTelemetry 协议（OTLP），但查询未被提升（non-promoted）的 resource attributes 仍然很麻烦
- own 中添加了对原生直方图（native histograms）的支持，提高了兼容直方图的分辨率

## 导读

去年在 ObservabilityCON 2024 上，当我们为 metrics、logs、traces 与 profiles [推出 Explore apps](https://grafana.com/blog/2024/09/24/queryless-metrics-logs-traces-profiles/?pg=blog&plcmt=body-txt)套件时，目标很简单：提供无需查询、点击即可的操作体验，让你快速在可观测性数据中找到洞察——不需要写查询或掌握复杂语法。（全文分 6 个小节展开。）

---

我们对这一目标的承诺始终未变，但我们很高兴宣布 Explore apps 有了新名字：**Grafana Drilldown**。下面我们聊聊为什么改名，并回顾自去年 9 月完整套件发布以来我们对 Grafana Drilldown 应用所做的一些改进。

## 为什么叫 Grafana Drilldown？

"Explore" 在 Grafana 中是一个早于 Explore apps 的既有术语。对许多用户来说，它代表他们每天依赖的[强大查询界面](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt)，所以把我们这个直观、点击式的套件命名为 Explore apps，会让一些用户困惑，以为仍然需要写查询或与类代码语法搏斗。

此外，Explore 遵循我们的 big tent 理念，支持数百种不同数据源；而 Grafana Drilldown 则被设计为只与我们自己的 OSS 后端配合——Grafana Mimir、Grafana Loki、Grafana Tempo 与 Grafana Pyroscope。

通过改用 Grafana Drilldown，我们消除了这一困惑，并把重点放在这些应用如何让你毫不费力地*下钻（drill down）*到数据中。这也反映了我们的使命：让每个人——无论你是可观测性新手还是资深 SRE——都能借助引导式导航快速找到答案。

新名称最快今天就会体现在 Grafana Cloud UI 中，并会包含在三月份发布的 Grafana 11.6 里。

（另外请放心：Grafana 的经典查询编辑器 Explore 不会消失，它保留原名。）

下图说明两者的分工：

```
   数据源范围                        交互方式
 ┌──────────────────────────┐   ┌────────────────────────────┐
 │ Explore（大帐篷）        │   │ 手写 PromQL / LogQL /      │
 │  ├ Prometheus            │   │ TraceQL / PPL，自由探索    │
 │  ├ Loki / Tempo          │   │ 任意数据源                 │
 │  ├ SQL 数据源            │◀─▶│                            │
 │  └ 数百种插件数据源      │   ├────────────────────────────┤
 ├──────────────────────────┤   │ Drilldown（只做自家后端）  │
 │ Drilldown（仅 LGTM）     │   │ 点选式下钻，无需语法       │
 │  ├ Mimir                 │   │ 引导式路径 + 推荐视图      │
 │  ├ Loki                  │   │                            │
 │  ├ Tempo                 │   │                            │
 │  └ Pyroscope             │   │                            │
 └──────────────────────────┘   └────────────────────────────┘
```

改名解决的是"名字暗示要写查询"这一误解，能力边界并没有缩小。

## Grafana Metrics Drilldown 有什么新东西

命名规范说清楚了，我们来看看对你最重要的变化：帮助你更快从数据中获得洞察的最新 Grafana Drilldown 特性。先从[这一切的起点](https://grafana.com/blog/2024/05/14/how-to-explore-metrics-without-promql-queries-in-grafana/?pg=blog&plcmt=body-txt#how-explore-metrics-works/)——Grafana Metrics Drilldown 说起。

### OpenTelemetry 过滤支持

Prometheus 早已支持 OpenTelemetry 协议（OTLP），但查询未被提升（non-promoted）的 resource attributes 仍然很麻烦。Grafana Metrics Drilldown 的 **OTel experience** 模式现在自动完成这些底层的 label join，把你从复杂的手工查询中解放出来，专注于洞察。

![](https://grafana.com/media/blog/2025/02/grafana-drilldown/grafana-drilldown-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

> 💡 **译注**：所谓"promoted"（提升）指 OTLP 的 resource attributes 在写入 Prometheus 兼容存储时被映射成普通的 metric label。未被提升的属性只保留在 metadata 里，用 PromQL 直接过滤不到。OTel experience 模式在查询层替你补上这些 join。

### 原生直方图

我们在 Grafana Metrics Drilldown 中添加了对原生直方图（native histograms）的支持，提高了兼容直方图的分辨率。这项新能力在指标可视化中带来更丰富的细节，帮你更准确地定位性能热点。

![](https://grafana.com/media/blog/2025/02/grafana-drilldown/grafana-drilldown-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 从 metrics 跳到 logs

有没有注意到某个指标出现尖峰，并想知道哪些日志行能解释它？现在你可以从 Grafana Metrics Drilldown 无缝转到相关日志——不用再在分开的界面里对齐时间戳或 label。几次点击就能关联 metrics 与 logs，更快找到根因。

该特性目前位于一个实验性特性开关之后。如果你是 Grafana Cloud 客户，今天就提交支持请求启用该功能。要在 OSS Grafana 中启用，请把 `exploreMetricsRelatedLogs` 加入 [Grafana 配置文件](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/?pg=blog&plcmt=body-txt)中的已启用特性开关列表。

![](https://grafana.com/media/blog/2025/02/grafana-drilldown/grafana-drilldown-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 新首页

Grafana Metrics Drilldown 现在有一个专属新首页迎接你，帮你接着上次的地方继续，或快速开始一次新的探索。随着我们持续迭代，你可以期待一个更可定制、信息更丰富的首页来精简工作流。敬请期待！

![](https://grafana.com/media/blog/2025/02/grafana-drilldown/grafana-drilldown-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## Grafana Logs Drilldown 有什么新东西

### 可定制的顶层过滤

当 Grafana Logs Drilldown [首次发布](https://grafana.com/blog/2024/04/09/find-your-logs-data-with-explore-logs-no-logql-required/?pg=blog&plcmt=body-txt)时，用户通过按服务名过滤来浏览日志。但我们很快发现每个环境都不同——有时你需要按 namespace 或团队过滤。现在你可以按任意已建索引的 label 来拆分日志，从而精确看到与你用例最相关的内容。

![](https://grafana.com/media/blog/2025/02/grafana-drilldown/grafana-drilldown-5.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 性能改进

我们在 Grafana Logs Drilldown 中投入了几项性能改进，以适配哪怕最大的 Loki 环境。你会体验到更快的加载、更顺畅的搜索，以及在海量日志数据中更流畅的导航。下面简要看两项具体改动。

#### 查询流式返回（Query streaming）

借助查询流式返回，结果在处理过程中就逐步出现——不用再等整个查询完成。这种实时方式帮你更早发现趋势与异常。

该特性目前位于一个实验性特性开关之后。如果你是 Grafana Cloud 客户，今天就提交支持请求启用该功能。要在 OSS Grafana 中启用，请把 `exploreLogsShardSplitting` 加入 [Grafana 配置文件](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/?pg=blog&plcmt=body-txt)中的已启用特性开关列表。

#### 无限滚动

撞上行数上限的日子结束了。无限滚动会自动获取下一批日志行，你可以持续挖掘，无需手工分页或任意截断。

### 正则过滤支持

需要更强大的方式筛选日志行？正则过滤给你一个工具，发现隐藏在原始日志行深处的模式或文本。在这个示例中，你可以看到一个正则表达式被应用，匹配任何使用 8010 端口的 URL。

![](https://grafana.com/media/blog/2025/02/grafana-drilldown/grafana-drilldown-6.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 分享就是关爱

协作不止于你的发现——现在你可以分享指向特定日志行、特定时间范围或整个结果集的直接链接。我们还加了 URL 缩短，让这些链接整洁、易于在团队内分享。

![](https://grafana.com/media/blog/2025/02/grafana-drilldown/grafana-drilldown-7.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## Grafana Traces Drilldown 有什么新东西

我们仍在努力为 Grafana Traces Drilldown 的正式可用做准备。虽然尚未完全就绪，但以下是我们为改善体验已经做的一些事情。

### Exemplars

Metrics 适合给你系统的聚合概览——问题在*何时*、*何处*发生。但 traces 揭示每个请求或事务背后的详细故事——*为什么*与*如何*发生。借助 exemplars，我们无缝连接这两个世界。每个用星标高亮的 exemplar 都会链接到对应的 trace，让你从关心的指标直接跳到单请求视图。

![](https://grafana.com/media/blog/2025/02/grafana-drilldown/grafana-drilldown-8.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 在抽屉中查看 trace

你现在可以在可调整大小的抽屉（或称滑出面板）中查看 trace 详情，而不是固定的并排布局。这在深入 trace span 时给你更多灵活性，也让探索深层 trace 有更多空间、不再局促。按需展开或收起 trace 详情，并可在不丢失屏幕其余部分上下文的情况下浏览 trace 树。

![](https://grafana.com/media/blog/2025/02/grafana-drilldown/grafana-drilldown-9.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## Grafana Profiles Drilldown 正式可用

最后，我们非常高兴宣布 Grafana Profiles Drilldown 现已正式可用。过去几个月里，我们针对常见用例打磨功能——例如降低延迟、削减成本、加快事故解决。无论你是在生产环境 debug 代码的开发者，还是在追查内存泄漏的 DevOps 工程师，Grafana Profiles Drilldown 都能精简通往可执行答案的路。

![](https://grafana.com/media/blog/2025/02/grafana-drilldown/grafana-drilldown-10.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 准备好下钻到你的遥测数据了吗？

随着 Grafana Drilldown 的发布，我们发现洞察变得比以往更简单、更快速、更直观——同时不牺牲资深用户依赖的原始能力。无论你是在排查 metrics、logs、traces 还是 profiles，每个 Grafana Drilldown 应用都致力于帮你快速找到答案并高效协作。

试试这些新特性，并告诉我们你的想法。探索愉快——现在，也下钻愉快！

更多信息请参考我们的[技术文档](https://grafana.com/docs/grafana/latest/explore/simplified-exploration/?pg=blog&plcmt=body-txt)，或先在 [Grafana Play](https://play.grafana.org/?pg=blog&plcmt=body-txt) 上体验一下演示。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces、Dashboard 等能力最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 并回顾自去年 9 月完整套件发布以来我们对 Grafana Drilldown 应用所做的一些改进
- 新名称最快今天就会体现在 Grafana Cloud UI 中，并会包含在三月份发布的 Grafana 11.6 里
- 在这个示例中，你可以看到一个正则表达式被应用，匹配任何使用 8010 端口的 URL

**行文脉络**

- 为什么叫 Grafana Drilldown？
- Grafana Metrics Drilldown 有什么新东西
- Grafana Logs Drilldown 有什么新东西
- Grafana Traces Drilldown 有什么新东西
- Grafana Profiles Drilldown 正式可用
- 准备好下钻到你的遥测数据了吗？

*（本段由正文结构与核心要点自动整理。）*
