# 为什么公司会从 OSS 迁移到 Grafana Cloud 做指标管理

> 原文标题：Why companies migrate from OSS to Grafana Cloud for metrics management
> 原文链接：https://grafana.com/blog/why-companies-migrate-from-oss-to-grafana-cloud-for-metrics-management/
> 发布日期：2024-01-31

---


## 核心要点

- 在应用 Adaptive Metrics 建议、并结合工程团队内部努力几个月后，SailPoint 把指标量减少了 33%，并且突然发现控制成本变得容易多了
- 最终通过这次迁移，他们把 Grafana Cloud Metrics 的支出降低了 50%
- 即便产品用户数增长了 100 倍、指标从 20 万活跃 series 膨胀到近 400 万，团队仍然从迁移带来的时间节省中获益显著
- 自 2009 年成立以来，无论在员工人数还是市值上，公司都实现了显著增长
- 2022 年，我们推出了 Grafana Mimir —— 全球可扩展性与性能最好的开源时序数据库

## 导读

2022 年，[我们推出了 Grafana Mimir](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=why-companies-migrate-from-oss-to-grafana-cloud-for-metrics-management&plcmt=in-text) —— 全球可扩展性与性能最好的开源时序数据库。自发布以来我们一直没闲着：[持续扩大 Mimir 的规模](https://grafana.com/blog/2023/03/27/a-year-in-mimir-massive-scale-new-metrics-formats-increased-adoption/?pg=why-companies-migrate-from-oss-to-grafana-cloud-for-metrics-management&plcmt=in-text)、[让它更容易上手](https://grafana.com/blog/2022/04/25/video-how-to-migrate-to-grafana-mimir-in-less-than-4-minutes/?pg=why-companies-migrate-from-oss-to-grafana-cloud-for-metrics-management&plcmt=in-text)、[提升查询性能](https://grafana.com/blog/2023/07/17/improving-query-performance-in-grafana-mimir-why-we-dropped-mmap-from-the-store-gateway/?pg=why-companies-migrate-from-oss-to-grafana-cloud-for-metrics-management&plcmt=in-text)。（全文分 4 个小节展开。）

---

但即便有这些进步，我们也清楚自托管、自管理的 OSS 工具会带来哪些挑战。

「虽然我们热爱开源，但一路走来，我们忘了最初的目标 —— 让可观测性变得有效、自助且低成本，」TeleTracking 生产力工程部软件工程总监 Oren Lion 在一篇[近期博客](https://grafana.com/blog/2024/01/26/inside-teletrackings-journey-to-build-a-better-observability-platform-with-grafana-cloud/?pg=why-companies-migrate-from-oss-to-grafana-cloud-for-metrics-management&plcmt=in-text)中写道，该文由他与 TeleTracking 物流工程副总裁 Tim Schruben 合著。那篇文章讲的是该公司从 OSS 迁到 Grafana Cloud 的过程，Lion 与 Schruben 提到：「随着运维规模扩大，我们[意识到]需要一个托管方案。」

正是这个认知以及类似的认知，促使许多可观测性团队从 OSS 转向 Grafana Cloud Metrics —— Grafana Cloud 中全托管、高可扩展的指标服务。本文将通过四家已经完成迁移的组织，探讨迁移到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=why-companies-migrate-from-oss-to-grafana-cloud-for-metrics-management&plcmt=in-text) 做指标管理的几大好处。

## 1. 指标量减少 33% —— 并降低开销

迁移到 Grafana Cloud Metrics 之前，下一代身份安全解决方案的领先提供商 SailPoint 在规模化可观测性上遇到了一些挑战 —— 以及随之而来的成本问题。

随着公司的 Prometheus 服务器规模增长，它们开始把 AWS 实例跑满。可观测性团队对基础设施做了水平扩展，先是用 Cortex，后来用自管理 Grafana Mimir。

但当他们评估自托管指标的总拥有成本、把基础设施成本与维护成本都算进去后，才发现月度支出已经变得多高。为应对这一点，他们转向了 Grafana Cloud Metrics。

「我们把数字算了一遍，Grafana Labs 能更便宜地帮我们把所有东西跑起来，还能减轻工程团队负担，」Lopez 说。「那就是我们的『啊哈』时刻。」

SailPoint 也开始使用 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=why-companies-migrate-from-oss-to-grafana-cloud-for-metrics-management&plcmt=in-text) —— Grafana Cloud 的指标管理功能，让团队可以把未被使用与部分使用的指标聚合成低 cardinality 版本以降低成本。在应用 Adaptive Metrics 建议、并结合工程团队内部努力几个月后，SailPoint 把指标量减少了 33%，并且突然发现控制成本变得容易多了。

即便 SailPoint 持续扩张、不断推出新服务，「Adaptive Metrics 确实帮助我们高效增长……而不是让指标量和成本直接爆炸，」Lopez 说。

阅读更多关于 [SailPoint 如何用 Grafana Cloud 管理指标 cardinality 与成本](https://grafana.com/success/sailpoint/?pg=why-companies-migrate-from-oss-to-grafana-cloud-for-metrics-management&plcmt=in-text)的内容。

## 2. 把更多时间花在创新上，而不是「看护」系统

Dapper Labs 用区块链技术打造热门游戏并验证真实数字收藏品。它的监控之旅始于自己跑一个 Prometheus 实例作为数据存储、并用 Grafana OSS 作可视化层。但随着公司规模扩大，SRE 团队发现自己陷入存储管理与数据保留期的泥潭。

「要花时间小心管理存储放哪、我们的保留期是多少、还要确保 Prometheus 节点足够强到真能查询过去六个月的数据……这些都是头疼事，」Dapper Labs 当时的 SRE 负责人说。

为消除这些头疼事，SRE 团队转向了 Grafana Cloud。即便产品用户数增长了 100 倍、指标从 20 万活跃 series 膨胀到近 400 万，团队仍然从迁移带来的时间节省中获益显著。当时可观测性小组只有六个人，但 Grafana Cloud 让这个团队能支撑一个大得多的工程组织，并专注于战略性项目 —— 全都不必操心系统维护与升级。

Dapper Labs 的 SRE 负责人说：「任何需要人看护的东西，对我们来说都是机会成本。」

了解更多关于 Dapper Labs 如何用 Grafana Cloud [改造其可观测性策略](https://grafana.com/success/dapper-labs/?pg=why-companies-migrate-from-oss-to-grafana-cloud-for-metrics-management&plcmt=in-text)的内容。

## 3. 加快查询并提升可靠性

The Trade Desk 是一家技术公司，其 SaaS 平台帮助广告主创建、管理并优化数字广告活动。自 2009 年成立以来，无论在员工人数还是市值上，公司都实现了显著增长。

为支撑这种增长，公司在全球 IT 基础设施上以极高的规模运行。迁到 Grafana Cloud 之前，The Trade Desk 为监控系统自建了存储层，但那一层难以扩展、难以支持，最终也并不总是可靠。

「经常出现单个节点存储耗尽，或者因为该技术的单线程特性而被打爆，」现为 The Trade Desk 生产工程高级总监的 Carl Johnson 说。「公司里的开发者和同事都既恼火又烦躁 —— 查询跑不完，指标还缺失。」

The Trade Desk 当时已经在用 Grafana 做可视化，SRE 团队成员也知道 Grafana Labs 通过 Grafana Cloud 提供后端存储。在成功的 POC 与试用之后，团队决定迁移 —— 并很快收获了成果。

「查询时间立刻改善了，很多很多开发者都注意到了。另外我们的可靠性也提升了不少，」现为该公司 SRE 首席主任软件工程师的 Patrick O'Brien 说。

Johnson 说，这次转变还让工程团队的抱怨变少、排障工作变少。「上了托管平台之后，指标使用上的挫败感几乎一夜之间就改善了。」

> 查询时间立刻改善了，很多很多开发者都注意到了。另外我们的可靠性也提升了不少。
> ——Patrick O'Brien，现任 The Trade Desk SRE 首席主任软件工程师

阅读更多关于 The Trade Desk 如何用 Grafana Cloud [让监控系统更快、更易用、更可靠](https://grafana.com/success/thetradedesk/?pg=why-companies-migrate-from-oss-to-grafana-cloud-for-metrics-management&plcmt=in-text)的内容。

## 4. 集中并精简你的可观测性方案

TeleTracking 是一家集成的医疗运营平台提供商，它的可观测性故事颇为独特。公司从 SaaS 可观测性工具迁到 OSS —— Grafana、Prometheus、Thanos 的组合 —— 以便对其运行在 AWS 与 Microsoft Azure 各类云资源上的服务获得全局视图。

但随着运维规模扩大，他们发现自己需要一个更高效、更具成本效益的可观测性方案。于是他们又转回 SaaS 工具 —— 这次选了 Grafana Cloud 的指标与日志，如今与 Prometheus 并用，构成一套现代、中心化的可观测性栈。

「这些工具不仅让我们对服务有更好的可见性，还为持续演进的开发者体验提供了关键的反馈机制，」TeleTracking 生产力工程部软件工程总监 Oren Lion 在一篇[近期博客](https://grafana.com/blog/2024/01/26/inside-teletrackings-journey-to-build-a-better-observability-platform-with-grafana-cloud/?pg=why-companies-migrate-from-oss-to-grafana-cloud-for-metrics-management&plcmt=in-text)中写道，该文由他与 TeleTracking 物流工程副总裁 Tim Schruben 合著。

TeleTracking 特别看中的是 Grafana Cloud Metrics 的中心化方式 —— 它采用 remote-write 模型 —— 以及在同一块 Grafana 仪表盘里并排可视化指标与日志的能力。

在注意到每新增一个服务或 exporter 就会推高支出之后，团队还实施了 Adaptive Metrics。最终通过这次迁移，他们把 Grafana Cloud Metrics 的支出降低了 50%。

借助 Adaptive Metrics，「我们可以在主动调试时提高指标详细程度，需要能提供细粒度信息的标签，」Schruben 写道。「调试结束后，Adaptive Metrics 让我们可以重新聚合标签，回退到不那么详细的指标。」

了解更多关于 [TeleTracking 的可观测性之旅](https://grafana.com/blog/2024/01/26/inside-teletrackings-journey-to-build-a-better-observability-platform-with-grafana-cloud/?pg=why-companies-migrate-from-oss-to-grafana-cloud-for-metrics-management&plcmt=in-text)的内容。

下图把这四个案例的共同模式梳理出来：

```
  自托管 OSS 指标栈的典型困境
  ┌──────────────────────────────────────────────────────────┐
  │  Prometheus 实例越扩越大 → 打满机器                        │
  │  存储与保留期要人肉管理  → 「看护」成本                     │
  │  单节点存储耗尽/单线程过载 → 查询失败、指标缺失             │
  │  每个新服务都推高 cardinality → 成本随规模线性上涨           │
  └───────────────────────────┬──────────────────────────────┘
                              │ 迁移
                              ▼
  ┌──────────────────────────────────────────────────────────┐
  │  Grafana Cloud Metrics（全托管、remote-write）             │
  │   ├── 托管存储与保留：不再管存储、不再升级                  │
  │   ├── 高可用查询层：查询更快、更可靠                       │
  │   └── Adaptive Metrics：聚合无用/半用指标 → 降 cardinality │
  └───────────────────────────┬──────────────────────────────┘
                              │ 结果
                              ▼
    SailPoint: 指标量 −33%    Dapper Labs: 20 万 → 400 万 series 仍只有 6 人
    The Trade Desk: 查询变快   TeleTracking: 指标支出 −50%
```

四家公司的规模、行业、技术栈都不同，但卡点高度一致：不是「缺功能」，而是「托管运维本身就是一项不断增长的成本」。

> 💡 **译注**：这几段里反复出现的 *cardinality*（基数）指的是「唯一时间序列的条数」—— 同一个指标名配上不同的标签组合，就会各自占用一条 series。它的危险在于随服务数、Pod 数、用户数组合爆炸式增长，而云托管指标服务通常按 series 计费，所以 `Adaptive Metrics` 这类功能的本质就是：找出那些标签组合几乎从没被查询过的 series，把它们聚合成丢掉部分标签的低基数版本，用「查询精度」换「成本」。这也是为什么文中 SailPoint 强调必须结合工程团队内部努力 —— 工具给建议，代码侧减少无意义的标签才是根治。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路与仪表盘最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 在应用 Adaptive Metrics 建议、并结合工程团队内部努力几个月后，SailPoint 把指标量减少了 33%，并且突然发现控制成本变得容易多了
- 最终通过这次迁移，他们把 Grafana Cloud Metrics 的支出降低了 50%
- 即便产品用户数增长了 100 倍、指标从 20 万活跃 series 膨胀到近 400 万，团队仍然从迁移带来的时间节省中获益显著

**行文脉络**

- 1. 指标量减少 33% —— 并降低开销
- 2. 把更多时间花在创新上，而不是「看护」系统
- 3. 加快查询并提升可靠性
- 4. 集中并精简你的可观测性方案

*（本段由正文结构与核心要点自动整理。）*
