# Grafana Alerting：更快解决事故、避免告警疲劳的新工具

> 原文标题：Grafana Alerting: new tools to resolve incidents faster and avoid alert fatigue
> 原文链接：https://grafana.com/blog/grafana-alerting-new-tools-to-resolve-incidents-faster-and-avoid-alert-fatigue/
> 发布日期：2024-05-15

---


## 核心要点

- 即便在一个只有 5 条简单规则的基础实例上，这个修复也能把 Grafana 的整体内存占用降低多达 30%！
- 用 transformations 更充分利用数据的 10 种方式
- 在 notification policy 中使用新字符。 我们加入了对 UTF-8 的支持，因此你可以在通知中加入 emoji 和其他字符
- 例如，你可能会设置当某台服务器利用率达到 90% 时触发告警，以便在它继续升温、性能开始下降之前做出必要调整
- 假设那台服务器的利用率是 85%：告警会被解除，但很可能不久后又会被重新触发，让你陷入「告警—解除」的循环

## 导读

你的告警策略成熟度直接影响基础设施与应用的可靠性，也会对工程效率产生很大影响。因此，无论你说的是更快解决事故还是避免告警疲劳，告警都应该始终是核心议题。（全文分 13 个小节展开。）

---

借助 [Grafana Alerting](https://grafana.com/products/cloud/alerting/?pg=blog&plcmt=body-txt)，无论数据存放在哪里，你都能对日志与指标告警，这使它成为统一并自动化系统观测方式的强大工具。近几个月来，我们努力让告警的创建、管理与分诊（triage）更简单。我们也着力满足企业用户在 as-code 部署扩展性、以及多团队在同一环境协作方面的需求。

本文中，我们回顾走向 [Grafana 11](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=blog&plcmt=body-txt)（现已正式可用）过程中做出的一些令人兴奋的更新。这些升级能帮你更快地识别并解决问题，也改善了那些凌晨 3 点因故障被通知的工程师的生活质量。

想深入了解 Grafana Alerting 的最新特性，也可以看看 GrafanaCON 2024 的[「Evolution of Grafana Alerting」](https://grafana.com/about/events/grafanacon/2024/grafana-alerting-tips-and-tricks-and-roadmap/?pg=blog&plcmt=body-txt)场次，现已可按需观看。

## 简化的动态告警路由

**可用范围：** Grafana Cloud、Grafana Enterprise、Grafana OSS

你早已可以在 Grafana Alerting 的 notification policy 上添加 label，把告警路由到不同 receiver（email、Slack、Grafana OnCall 等），从而改变告警的投递位置。这种动态能力非常强大，但对不熟悉这种独特方式的用户、以及不需要搭建动态路由树的人来说，往往令人困惑。有些用户喜欢这个特性，另一些用户则发现自己在制造比解决更多的问题，或者干脆绕开它。

在「简化路由」（simplified routing）中，我们把同样的能力做了抽象，[解决了妨碍许多用户利用这些能力的复杂度问题](https://grafana.com/blog/2024/04/02/simplified-routing-in-grafana-alerting-easy-secure-and-powerful/?pg=blog&plcmt=body-txt)。现在你只需选择希望告警投递到的 contact point，我们会在后台自动生成对应的 policy。随后你可以修改 policy、mute timing、分组方式等。

## 为加速分诊而重新设计的详情视图

**可用范围：** Grafana Cloud、Grafana Enterprise、Grafana OSS

我们重新设计了告警详情视图，以更好地支持告警分诊。它把此前埋在 UI 各处的重要信息——例如某条告警的查询语句——汇聚到一起，并在你打开页面时一眼可扫。现在你能在面包屑导航中看到 namespace 与 group，并可借此轻松筛选规则。

我们还新增了 History 标签页，让你更容易理解发生了什么；为实例提供了更丰富的视图；并重构了布局，让整体体验更顺畅。

## 通过优化规则评估降低 TCO

**可用范围：** Grafana Cloud、Grafana Enterprise、Grafana OSS

我们刚刚对规则评估做了一次更新，它几乎能让所有 Grafana Alerting 用户获得显著改善：既消除了存储某些历史数据的需求，也修复了一个已存在的内存泄漏问题。

此前，state manager 会保存多次历史评估的结果，这意味着用户可以写出最终耗尽全部可用内存的规则。但由于 Grafana Alerting 只读取最近一次评估，我们更新了系统，只保留我们真正需要的最近数据。

我们预计重度 Grafana Alerting 用户将因此节省数 GB 的存储。即便在一个只有 5 条简单规则的基础实例上，这个修复也能把 Grafana 的整体内存占用降低多达 30%！为直观展示节省效果，请看下图：三条时间序列跟踪相同的告警规则，上面那条线是修复前的内存使用，下面几条是修复后的内存使用。

下图示意这次修复前后 state manager 保留数据量的差异：

```
  修复前                                修复后
  ┌────────────────────────────┐      ┌────────────────────────────┐
  │ state manager              │      │ state manager              │
  │ 评估 1 结果  (仍保留)      │      │                            │
  │ 评估 2 结果  (仍保留)      │      │ 仅最近一次评估结果         │
  │ 评估 3 结果  (仍保留)      │      │ (其余丢弃)                 │
  │ ...                        │      │                            │
  │ 评估 N 结果  (最新, 被读)  │      │                            │
  └────────────────────────────┘      └────────────────────────────┘
       内存随时间持续增长                  内存保持平稳

  受益：重度用户可省下 GB 级存储；基础实例内存可降约 30%
```

## 用「keep last state」减少噪声

**可用范围：** Grafana Cloud、Grafana Enterprise、Grafana OSS

我们很高兴地宣布，[keep last state](https://grafana.com/docs/grafana/latest/alerting/fundamentals/alert-rules/state-and-health/?pg=blog&plcmt=body-txt#keep-last-state)——这个在我们已废弃的旧版 Alerting 中很受欢迎的降噪设置——现在已在当前版本的 Grafana Alerting 中可用。

你是否遇到过间歇性的 `NoData` 或 `Error` 告警，并因此不确定该拉响警报还是维持现状？这个设置为此困境提供了细致的解法，体现了这样一种观念：数据源返回这些响应，未必等同于系统状态发生了变化。

它不急于下结论，而是保持每个实例最后已知的状态。因此，如果某个 region 此前运行正常、随后出现 `NoData` 或 `Error`，它会保持在 `Normal` 状态；而当前确实有问题的 region 则会继续 `Firing`。这确保告警能更动态地适应变化的条件，既不会过早报警，也不会草率地忽略潜在问题。

不过必须注意，这不是万无一失的。长时间持续的 `NoData` 或 `Error` 响应，最终会削弱「假定最后已知状态仍然有效」这一假设的可靠性。在严格监控至关重要的场景中，只依赖这个设置可能并不合适。这类情况下，请改用其他设置，或添加独立的告警规则，确保长时间的数据源问题能被有效暴露出来。

## 强化 as-code 部署的安全性

**可用范围：** Grafana Cloud、Grafana Enterprise、Grafana OSS

我们为角色 provisioning 增加了 RBAC，让普通用户能更安全地访问 Grafana Alerting 的 provisioning API。此前你需要一个服务管理员账号，于是团队不得不在不同用户组之间共享访问权。这可能带来安全隐患，因为它会让这些用户获得服务器范围的设置与资源。

有了 RBAC，同样的用户即可访问 API 来创建告警或静默告警，而管理员可以确信这种访问会与其 [Grafana 权限](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/?pg=blog&plcmt=body-txt)绑定。这对以代码方式运行告警的团队尤其有用，因为你不必给所有用户都开管理员级访问权限。

## 与 Grafana OnCall 更紧密的集成

**可用范围：** Grafana Cloud、Grafana Enterprise、Grafana OSS

Grafana OnCall [现在在 Grafana Alerting 中是一等公民](https://grafana.com/docs/oncall/latest/integrations/grafana-alerting/?pg=blog&plcmt=body-txt)。Grafana OnCall 现在是一种独立的 contact point 类型，因此你可以在同一个 UI 里极简单地搭起值班配置，或通过下拉选择连接已有的 OnCall 集成。你会得到一整套功能，且不再需要自定义 webhook，从而更容易在告警工作流中识别具体的 OnCall 集成。

## 分布式评估区间带来更稳定的性能

**可用范围：** Grafana Cloud、Grafana Enterprise、Grafana OSS

当你在 Grafana Alerting 中创建规则并把它们加入不同的评估组时，这些组可能有不同的评估窗口。这些窗口决定了告警以多高频率打到数据源，以便你判断告警是否处于触发状态。这提供了不错的灵活性，但也可能带来问题。

此前，所有规则都在这些区间的起点被评估，于是产生大量并发请求。这导致被查询的数据源资源使用出现突发尖峰，拖慢性能，甚至让繁忙的数据库崩溃。在最近的 Grafana Alerting 更新中，我们把评估分散到整个时间范围内，因此你消耗的资源更少，也不必担心那些突发尖峰。

下图示意评估在同一区间内由「齐发」改为「错开」：

```
  修复前：区间起点齐发
  时间轴 →
  ├────────────────── 1 个评估区间 ──────────────────┤
  █████ 所有规则同时请求数据源 → 资源尖峰

  修复后：分散在整个区间
  时间轴 →
  ├────────────────── 1 个评估区间 ──────────────────┤
  ▁▁██▁▁▁▁██▁▁▁██▁▁▁▁██▁▁▁██▁▁▁▁██▁▁▁██▁▁ 请求均匀分布
```

打个比方，就像经营一个售票窗口。如果你把所有顾客都安排在同一时间来买票，你就会遭遇大量请求涌入、排长队，还得额外努力才能处理完所有请求。但如果你把顾客分散开，就不需要开那么多窗口，也能用更少资源处理完所有请求。

## 用告警恢复阈值降低噪声

**可用范围：** Grafana Cloud、Grafana Enterprise、Grafana OSS

告警阈值是主动可观测性策略的基础组成部分。例如，你可能会设置当某台服务器利用率达到 90% 时触发告警，以便在它继续升温、性能开始下降之前做出必要调整。这很好，但它不允许太多细微控制。此外，它还可能导致告警持续[抖动（flapping）](https://en.wikipedia.org/wiki/Route_flapping)。

抖动发生在同一条告警被触发并随后恢复，但利用率其实还没有降到应有的水平时。假设那台服务器的利用率是 85%：告警会被解除，但很可能不久后又会被重新触发，让你陷入「告警—解除」的循环。

现在，你可以为告警的触发与恢复分别设置不同阈值。因此对那条 90% 触发的规则，你可以把恢复阈值设为 70% 利用率。这样一来，在你分诊告警时，就能更清楚需要把它降到什么程度才算进入舒适区。

下图示意触发阈值与恢复阈值之间的「迟滞区间」：

```
   利用率
   100% ┤
    90% ┼────── 触发阈值 ──────┐        ┌──── 再次触发
        │                      │        │
        │        迟滞区间      │        │
    70% ┼────── 恢复阈值 ──────┘        └──── 恢复
        │   （只有降到 70% 以下才解除告警，避免抖动）
     0% ┴────────────────────────────────────────────▶ 时间
```

## 更多 Grafana Alerting 改进

我们刚刚介绍了 Grafana Alerting 的一些最重要更新，但我们还做了许多其他改动来改善并简化使用方式，包括：

- **把告警资源导出为 Terraform。** 你现在可以把告警规则、contact point、notification policy 等导出为 Terraform 资源，从而在 as-code 工具中开始 provisioning 资源。
- **通过仪表盘查看告警。** 我们在仪表盘顶部新增了一个告警按钮，展示与该仪表盘关联的所有告警。
- **更轻松地评估路由性能。** 我们重构了 contact point 列表视图，让你更容易看出某个 contact point 是否在被使用、上次运行时间，以及投递耗时。这应能简化对数据源集成性能问题的排查过程。
- **在 notification policy 中使用新字符。** 我们加入了对 [UTF-8](https://en.wikipedia.org/wiki/UTF-8) 的支持，因此你可以在通知中加入 emoji 和其他字符。
- **获得告警性能的整体视图。** 我们为 Grafana Cloud 用户新增了 insights 页面，让你在一个地方看到全部配置。你可以看到哪些告警触发最多、评估失败情况、性能统计等。

我们深知告警对可观测性策略有多重要，因此我们会继续增加功能、让 Grafana Alerting 更易使用。同时，如果你仍在使用旧版 Alerting，请看看[这篇博客](https://grafana.com/blog/2024/04/04/legacy-alerting-removal-what-you-need-to-know-about-upgrading-to-grafana-alerting/?pg=blog&plcmt=body-txt)，它给出了关于为何以及如何立即切换的全部信息。

## 进一步了解 Grafana 11

Grafana 11 已正式可用，包含大量新特性，让 Grafana 更易使用、运维与扩展。进一步了解有哪些新东西，包括：

- [如何不写任何 PromQL 也能探索指标](https://grafana.com/blog/2024/05/14/how-to-explore-metrics-without-promql-queries-in-grafana/?pg=grafana-alerting-new-tools-to-resolve-incidents-faster-and-avoid-alert-fatigue&plcmt=in-text)
- [用 transformations 更充分利用数据的 10 种方式](https://grafana.com/blog/2024/05/14/grafana-transformations-10-new-ways-to-get-more-out-of-your-data/?pg=grafana-alerting-new-tools-to-resolve-incidents-faster-and-avoid-alert-fatigue&plcmt=in-text)
- [如何用 Canvas 面板中的最新工具创建自定义可视化](https://grafana.com/blog/2024/05/14/canvas-panel-in-grafana-create-custom-visualizations-with-all-the-latest-features/?pg=grafana-alerting-new-tools-to-resolve-incidents-faster-and-avoid-alert-fatigue&plcmt=in-text)

想看所有最新特性的实际效果，请观看我们在 GrafanaCON 2024 的[「Grafana 11 Deep Dive」](https://grafana.com/about/events/grafanacon/2024/grafana-11-deep-dive/?pg=grafana-alerting-new-tools-to-resolve-incidents-faster-and-avoid-alert-fatigue&plcmt=in-text)场次，现已可按需观看。

Grafana 11 全部新特性的详尽清单，请查阅我们的 [Grafana 文档](https://grafana.com/docs/grafana/v11.0/?pg=grafana-alerting-new-tools-to-resolve-incidents-faster-and-avoid-alert-fatigue&plcmt=in-text)、Grafana [changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的[新特性文档](https://grafana.com/docs/grafana/v11.0/whatsnew/whats-new-in-v11-0/?pg=blog&plcmt=body-txt)。

## 升级到 Grafana 11

[今天下载 Grafana 11](https://grafana.com/grafana/download/11.0.0?pg=blog&plcmt=body-txt)，或注册 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 体验所有新特性——它提供真正有用的 Cloud Free 套餐，以及适配各种用例的方案。今天就注册一个[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt) 账号吧。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=blog&plcmt=body-txt)也为希望从更早版本升级的用户提供了分步说明，以确保平滑过渡。

## 加入 Grafana Labs 社区

我们也邀请你到 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=blog&plcmt=body-txt)与其他 Grafana 用户交流。分享你对新特性的体验、讨论最佳实践，并探索把这些更新整合进你工作流的创意方式。

## 特别感谢我们的社区

我们向 [Grafana 社区](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=grafana-alerting-new-tools-to-resolve-incidents-faster-and-avoid-alert-fatigue&plcmt=in-text)致以衷心感谢！

从 pull request 到宝贵反馈，你们的贡献对持续改进 Grafana 至关重要。你们的热情与投入，激励着 Grafana Labs 不断创新、持续提升 Grafana 平台。

> 💡 **译注**：告警抖动（flapping）是「触发 → 恢复 → 立刻又触发」的循环，根因是单一阈值在噪声数据上反复穿越。恢复阈值（recovery threshold）本质是引入迟滞（hysteresis）：触发用 90%、恢复用 70%，中间 70%–90% 这段区域不改变状态，从而把「数值在阈值附近波动」与「真实状态变化」区分开来。这与 `for` 持续时长（要求持续 N 分钟才触发）是互补手段：前者管「方向」，后者管「时间」。

---

## 总结

**关键结论**

- 即便在一个只有 5 条简单规则的基础实例上，这个修复也能把 Grafana 的整体内存占用降低多达 30%！
- 用 transformations 更充分利用数据的 10 种方式
- 在 notification policy 中使用新字符。 我们加入了对 UTF-8 的支持，因此你可以在通知中加入 emoji 和其他字符

**行文脉络**

- 简化的动态告警路由
- 为加速分诊而重新设计的详情视图
- 通过优化规则评估降低 TCO
- 用「keep last state」减少噪声
- 强化 as-code 部署的安全性
- 与 Grafana OnCall 更紧密的集成
- 分布式评估区间带来更稳定的性能
- 用告警恢复阈值降低噪声

*（本段由正文结构与核心要点自动整理。）*
