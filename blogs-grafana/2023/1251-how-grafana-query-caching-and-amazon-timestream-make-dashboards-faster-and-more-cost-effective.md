# Grafana 查询缓存与 Amazon Timestream 如何让仪表盘更快、更省

> 原文标题：How Grafana query caching and Amazon Timestream make dashboards faster and more cost-effective
> 原文链接：https://grafana.com/blog/how-grafana-query-caching-and-amazon-timestream-make-dashboards-faster-and-more-cost-effective/
> 发布日期：2023-08-01

---


## 核心要点

- 虽然最初查询的规模（一个月的 Timestream 数据）导致这个仪表盘完整加载出现延迟，但利用查询缓存刷新耗时不到 100 毫秒——降低了 99%！
- 首次使用 Timestream 时，你还可以享受 1 个月免费试用
- 7. 通过编写查询并选择可视化来创建面板
- 5. 切换到 Cache 标签页，点击 Enable
- 8. 重新加载面板，观察响应现在已来自缓存

## 导读

*本文由 Amazon Timestream 高级技术产品经理 Igor Shvartser 与 Grafana Labs 高级软件工程师 Michael Mandrus 共同撰写。Grafana Labs 高级软件工程师 Stephanie Hingtgen 与 Kevin Minehart 也对内容提供了帮助。*（全文分 5 个小节展开。）

---

对许多组织而言，高性能且高性价比的应用监控与分析是任务关键型应用的必需项。随之而来的是运维仪表盘与可视化的用量不断增长，尤其在 [DevOps](https://aws.amazon.com/blogs/database/collecting-storing-and-analyzing-your-devops-workloads-with-open-source-telegraf-amazon-timestream-and-grafana/)、[安全](https://aws.amazon.com/blogs/database/security-is-time-series-how-vmware-carbon-black-improves-and-scales-security-observability-with-amazon-timestream/)与 [IoT](https://aws.amazon.com/blogs/database/near-real-time-processing-with-amazon-kinesis-amazon-timestream-and-grafana/) 等应用中常见的活动高峰期间更是如此。这些仪表盘往往被众多分析师同时查看，并在短时间内反复刷新。这种高强度的使用可能带来不必要的成本尖峰与查询延迟，拖慢团队。在更强调时效的场景里，浪费时间等仪表盘加载是不可接受的。

本文中，我们讨论如何把 [Amazon Timestream](https://aws.amazon.com/timestream/)——一个快速、无服务器、安全的时间序列数据库与分析服务，可扩展到每天处理数万亿个时间序列事件——与 Grafana 中的[查询缓存](https://grafana.com/docs/grafana/latest/administration/data-source-management/?pg=how-grafana-query-caching-and-amazon-timestream-make-dashboards-faster-and-more-cost-effective&plcmt=in-text#query-and-resource-caching)结合使用，以缩短仪表盘加载时间、降低查询成本，并减少查询请求被限流（throttled）的可能性。

## 为什么选择 Grafana 与 Amazon Timestream？

Grafana 提供数据库查询缓存功能（在 Grafana Cloud 中可用，包括我们慷慨的永久免费额度，以及 Grafana Enterprise），它通过接管频繁访问的读数据，替你的数据库卸掉不必要的压力。缓存键由[数据源实例](https://grafana.com/docs/grafana/latest/administration/data-source-management/?pg=how-grafana-query-caching-and-amazon-timestream-make-dashboards-faster-and-more-cost-effective&plcmt=in-text)、查询与时间范围生成。当面板加载时，Grafana 先查本地缓存中是否有请求的数据，若有则立即返回；若没有，Grafana 向数据源执行查询，然后把结果存入本地缓存。这意味着仪表盘的首次加载会花典型的时间，但随后相同时间范围的加载几乎瞬时完成。这是通过把时间范围**就近取整到最接近的区间**、从而提高缓存命中概率来实现的。你可以按数据源实例配置查询缓存及其 TTL（time-to-live）。

[Amazon Timestream](https://aws.amazon.com/timestream/) 是 AWS 的时间序列数据库，内置分析能力，帮助识别时间序列数据中的趋势与模式，并与 [IAM](https://aws.amazon.com/iam/)、[Kinesis](https://aws.amazon.com/kinesis/)、[SageMaker](https://aws.amazon.com/sagemaker/) 等其他常用 AWS 服务集成。Grafana 通过 [Amazon Timestream 插件](https://grafana.com/grafana/plugins/grafana-timestream-datasource/?pg=how-grafana-query-caching-and-amazon-timestream-make-dashboards-faster-and-more-cost-effective&plcmt=in-text)方便地与 Timestream 集成，该插件在 Grafana OSS、Grafana Cloud 与 Grafana Enterprise 中都可用。来自各行业垂直领域的客户已经采用 Timestream + Grafana，从仪表盘获得实时洞察、对关键业务应用监控告警，并分析网站与应用上的数百万实时事件。把 Grafana 与 Timestream 搭配使用，让你能构建运维仪表盘，并从缓存而非源 Timestream 表加载结果。

## 开始使用 Amazon Timestream 与 Grafana

要开始使用 Timestream，请访问 AWS 网站上的[入门](https://docs.aws.amazon.com/timestream/latest/developerguide/getting-started.html)页面，其中有教程与示例应用。教程会演示如何创建一个填充了示例数据集的数据库并运行示例查询。功能完整的示例应用展示了如何创建数据库与表、向表中填充示例数据、运行示例查询。你也可以直接进入 AWS 控制台，或使用 AWS 命令行接口（CLI）或 AWS SDK。

首次使用 Timestream 时，你还可以享受 1 个月免费试用。[Timestream 免费额度](https://aws.amazon.com/timestream/pricing/)让你有机会在一个月内零成本试用并采用 Timestream，但需遵守特定的用量配额。

## Timestream 与 Grafana 查询缓存实操

下面我们带你走一遍如何配置并使用带数据库缓存的 Amazon Timestream 插件。关于搭建 Timestream 数据库并从 Grafana 查询它的更详细说明，请参见这份 [Timestream 开发者指南](https://docs.aws.amazon.com/timestream/latest/developerguide/Grafana.html)。

1. 按[这里的说明](https://grafana.com/grafana/plugins/grafana-timestream-datasource/?tab=installation&pg=how-grafana-query-caching-and-amazon-timestream-make-dashboards-faster-and-more-cost-effective&plcmt=in-text)安装 Amazon Timestream 插件。

2. 添加一个新的数据源。

3. 输入连接详情。

4. 输入额外详情，点击 **Save & test** 验证连接。

5. 切换到 **Cache** 标签页，点击 **Enable**。

6. 配置缓存设置（可选）。

7. 通过编写查询并选择可视化来创建面板。

8. 重新加载面板，观察响应现在已来自缓存。

就这么多！继续构建你的仪表盘，直到获得你想要的可视化。下面是一个使用 Amazon Timestream 数据的 Grafana 仪表盘示例，选择的时间范围特别宽。虽然最初查询的规模（一个月的 Timestream 数据）导致这个仪表盘完整加载出现延迟，但利用查询缓存刷新耗时不到 100 毫秒——降低了 99%！——而且完全不需要与 Timestream 数据库交互。

> 💡 **译注**：缓存键由「数据源实例 + 查询 + 时间范围」三者组成，这解释了两件后面提到的「注意事项」：
>
> ```
>   缓存键 = (数据源实例UID, 查询文本, 时间范围起点, 时间范围终点, ...)
>
>   ① 时间范围被「就地取整」→ 命中率提高
>      用户选 10:00:03 ~ 11:00:07
>      Grafana 取整为 10:00:00 ~ 11:00:00  ← 与他人选的同一窗口对齐
>
>   ② 但取整不是「增量拼接」，而是「整体匹配」
>      已有 t0~t1，用户要 t0~t2
>      ✗ 不会只补算 t1~t2
>      ✓ 而是整体重新执行 t0~t2  ← 这是缓存键必须完全一致的代价
> ```
>
> 所以文中说的「同一时间范围的重复加载几乎瞬时」，和「时间范围只扩一点也要重查」，是同一个设计的正反两面。这也是为什么 Grafana 仪表盘的缓存对「刷新同一张固定看板」效果极好，对「不断拉动时间窗口的探索式查询」帮助有限。理解了缓存键的构成，就不会误以为它是「智能增量缓存」。

一次面板加载在缓存命中与未命中两条路径上的走向如下：

```
  面板加载（数据源 + 查询 + 时间范围）
                │
                ├──▶ 时间范围就近取整
                │
                ▼
        ┌───────────────┐   命中    ┌──────────────────────┐
        │  本地缓存查找 │──────────▶│ 直接返回（<100ms）   │
        └───────┬───────┘           │ 不访问 Timestream    │
                │ 未命中            └──────────────────────┘
                ▼
        ┌───────────────────────┐
        │ 向 Timestream 执行查询│  ← 首次加载的典型耗时
        └───────────┬───────────┘
                    │
                    ▼
        ┌───────────────────────┐
        │ 结果写入本地缓存      │  按 TTL 过期
        └───────────────────────┘

  并发未命中（多人同时刷新同一未缓存的看板）：
    用户A ─┐
    用户B ─┼──▶ 各自独立发查询 ──▶ Timestream  ──▶ 缓存击穿
    用户C ─┘     （不去重）             ↑
                        观察 grafana_http_requests_in_flight 上升
```

## 使用 Grafana 查询缓存前的注意事项

目前在 Grafana 中使用查询缓存有两个值得注意的点：

1. 缓存键由具体时间戳决定。这意味着如果你的时间范围不能取整到缓存中已存的某个时间范围，Grafana 就需要向数据库发起全新的查询。例如，如果你查询过 *t0* 到 *t1*，然后又查询 *t0* 到 *t2*，Grafana 会执行 *t0* 到 *t2* 的查询，而不是只查 *t1* 到 *t2*。结果集的子集同理。
2. 如果多个用户同时加载同一张仪表盘、而数据当前未被缓存，那么每个查询都会被并行发给数据源，而不会被去重，这可能造成缓存击穿（cache stampede）。监控缓存击穿的一种方式是观察 Grafana 指标 `grafana_http_requests_in_flight`。发生缓存击穿时，该指标会随负载开始上升。要防止这种情况，请通过 `max_conns_per_host` 与 `max_open_conns_default` 参数配置 Grafana。

Grafana 团队正在积极探索针对这些限制的潜在增强，并考虑把它们纳入未来的 Grafana 版本。请关注后续版本中的进展与可能的修复。

## 结论

本文中，我们介绍了如何把 Grafana 查询缓存与 Amazon Timestream 搭配使用。查询缓存是提升运维仪表盘性能、降低查询成本的关键功能。关于 Grafana 与 Amazon Timestream 搭配使用的更多文档，以及创建一个示例应用与仪表盘，请查看 [Amazon Timestream 的 Grafana 开发者指南](https://docs.aws.amazon.com/timestream/latest/developerguide/Grafana.html)。

*Grafana Cloud 是开始使用指标、日志、追踪与仪表盘最简便的方式。我们最近为慷慨的永久免费额度添加了新特性，包括三个用户可访问所有 Enterprise 插件。此外还有适配各种场景的付费计划。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

*想了解更多关于 AWS Timestream 的信息并开始使用，请访问 [AWS 网站](https://aws.amazon.com/timestream/)。*

---

## 总结

**关键结论**

- 虽然最初查询的规模（一个月的 Timestream 数据）导致这个仪表盘完整加载出现延迟，但利用查询缓存刷新耗时不到 100 毫秒——降低了 99%！
- 首次使用 Timestream 时，你还可以享受 1 个月免费试用
- 7. 通过编写查询并选择可视化来创建面板

**行文脉络**

- 为什么选择 Grafana 与 Amazon Timestream？
- 开始使用 Amazon Timestream 与 Grafana
- Timestream 与 Grafana 查询缓存实操
- 使用 Grafana 查询缓存前的注意事项
- 结论

*（本段由正文结构与核心要点自动整理。）*
