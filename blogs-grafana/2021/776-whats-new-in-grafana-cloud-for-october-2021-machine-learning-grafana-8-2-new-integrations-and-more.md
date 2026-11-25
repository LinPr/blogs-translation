# Grafana Cloud 2021 年 10 月更新：机器学习、Grafana 8.2、新集成等

> 原文标题：What’s new in Grafana Cloud for October 2021: Machine Learning, Grafana 8.2, new integrations, and more
> 原文链接：https://grafana.com/blog/whats-new-in-grafana-cloud-for-october-2021-machine-learning-grafana-8-2-new-integrations-and-more/
> 发布日期：2021-10-27

---

## 核心要点

- Grafana Machine Learning 上线，用指标预测支撑三类场景：自适应告警、异常检测、容量规划；仅对 Pro 与 Advanced 套餐开放。
- Grafana 8.2 强化统一告警：新增 contact points 测试功能，可在告警触发前先验证通知通道是否可用。
- Grafana 8.2 有两处易用性改进：新插件目录默认开启，装/卸插件不再需要 Grafana CLI，也不用重启 Grafana；时间选择器支持可配置的财年季度。
- 图像渲染优化后，10 张图并发渲染的加载时间从 95 分位的最多 20 秒降到 5 秒以内。
- 新增 Ceph 与 MongoDB 两个 Cloud 集成；Loki 支持乱序写入，不再因时间戳乱序丢日志。
- Datadog 互操作能力增强：Datadog agent 可直接把指标送到 Grafana Cloud，还可把部分 Datadog 看板转成 Grafana 看板。

## 导读

这是一份按月的产品更新清单，但里面藏着两条贯穿全篇的线索：一是「让告警不再误报」，从机器学习做动态阈值到 contact points 先测再发；二是「抹平迁移成本」，典型例子是 Loki 允许乱序写入，以及 Datadog 指标与看板可以直接过来。清单本身很好读，读者按需取用即可；如果你想判断哪些更新真正改变了运维方式，重点看机器学习的三类用途和图像渲染的性能数字。

---

在 Grafana Labs，我们一直在为帮助用户充分利用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 而持续发布新功能。为了让新老客户都能了解最新最好的东西，下面汇总了你应该知道的所有新功能与改进，帮你把 Grafana Cloud 用足。

**开始使用 Grafana Cloud：** 如果你还不熟悉，[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 是上手观测指标（[Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=in-text) 和 Graphite）、日志（[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text)）、追踪（[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text)）与看板最简单的方式。我们提供[免费与付费的 Grafana Cloud 套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=blog&plcmt=in-text) 覆盖各种场景——你现在就可以[免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

## Grafana Cloud 现已可用的新功能

### Grafana Machine Learning

本月早些时候，我们推出了 Grafana Machine Learning，这是一项新的指标预测能力，让客户能在 Grafana Cloud 的指标上运行现代数据科学技术。借助机器学习，客户可以对预测结果做可视化，并解决一些现实问题，例如：

**自适应告警** —— 让告警跟随系统的自然起伏。想象一个外卖应用：午餐和晚餐时段用量很大，而凌晨则相当安静。同一个阈值在这两种场景下都不好使，可能导致漏报和/或告警风暴。如果我们能从过去的指标中学习，创建出随时间适应数据与上下文的告警呢？Grafana Machine Learning 让你训练一个模型去学习系统内部的模式，并用它对未来做出有把握的预测。**异常检测** —— 检测意外。当你知道可能发生什么时，也就能推断出什么时候事情落到了预期之外。尽早发现异常，可以让你在潜在问题爆发之前就采取行动，而不是被打个措手不及。

*上图：Grafana Machine Learning 在预测未来。绿线是实际数据，蓝线表示对未来的预测值，蓝色阴影区域显示模型的置信水平。可以看到，在这个例子里，随着时间推远，它的信心在下降。*

**容量规划** —— 自动预判何时需要扩容与缩容。大多数容量规划是被动的：按需求起资源。有了对未来的预测，你就能提前规划。当准备资源很昂贵或耗时较长时，这一点尤其有用。

Grafana Machine Learning 现已向所有 Pro 或 Advanced 套餐的客户开放。你可以在[发布博客](https://grafana.com/blog/2021/10/13/introducing-grafana-machine-learning-for-grafana-cloud-with-metrics-forecasting/?pg=whats-new-in-grafana-cloud-for-october-2021-machine-learning-grafana-8-2-new-integrations-and-more&plcmt=in-text)里读到更多，或参照[文档](https://grafana.com/docs/grafana-cloud/machine-learning/tutorial/?pg=blog&plcmt=in-text)开始使用。

> 💡 **译注**：为什么「自适应告警」在 2021 年突然变得可行？因为固定阈值本质上把「业务节律」这一层信息硬编码成了一个数字，而外卖、电商、媒体这类流量有明显周期性，单一阈值注定在高峰漏报、在低谷误报。机器学习做的是把周期性、趋势从历史样本里学出来，预测出一条「此刻本该是多少」的基线，再对残差设阈值。代价是这类模型需要足够长的历史数据才能学准，冷启动阶段仍然要靠静态阈值兜底——这也是为什么它被放在 Pro/Advanced 套餐里：误报的代价要由有人值守的团队来承担。

## Grafana 8.2 来了！

Grafana 8.2 标志着我们开始把 Grafana 带给更多用户，重点是提升 Grafana 的可访问性（accessibility），这是我们「让每个人都能用上指标」这一使命的延续。新功能和改进不少，你可以在[发布博客](https://grafana.com/blog/2021/10/07/grafana-8.2-released-dynamic-plugin-catalog-new-fine-grained-access-control-permissions-and-more/?pg=whats-new-in-grafana-cloud-for-october-2021-machine-learning-grafana-8-2-new-integrations-and-more&plcmt=in-text)里读到全部内容，下面是对 Grafana Cloud 客户而言的几处亮点：

我们持续加强 Grafana 8.0 引入的[统一告警系统](https://grafana.com/blog/2021/06/14/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/?pg=whats-new-in-grafana-cloud-for-october-2021-machine-learning-grafana-8-2-new-integrations-and-more&plcmt=in-text)。其中一个关键更新是 **contact points**（联系点）。

[Contact points](https://grafana.com/blog/2021/10/12/new-in-grafana-8.2-test-contact-points-for-alerts-before-they-fire/?pg=whats-new-in-grafana-cloud-for-october-2021-machine-learning-grafana-8-2-new-integrations-and-more&plcmt=in-text) 让客户可以直接在 contact points 页面上测试告警通知。这个功能让配置 Grafana 8.0 告警变得更容易，也让你在告警真正触发之前就有信心：你的 contact points 工作正常。

Contact point 测试在 Grafana Cloud 中可用。新建 Grafana Cloud 实例的用户会拿到最新版本的 Grafana 以及这个功能。关于 contact points 和 Grafana 8.0 告警的更多信息，见[官方文档](https://grafana.com/docs/grafana/latest/alerting/unified-alerting/contact-points/?pg=blog&plcmt=in-text)。

> 💡 **译注**：contact point 的「测试」按钮看着是个小功能，实际解决的是统一告警里最让人心里没底的一环：告警规则写对不难，难的是确认「这条通知到底能不能送到 Slack / PagerDuty / 邮件」。以往只能在真正出事时才知道通道是坏的——而那正是最不能出错的时刻。把验证提前到配置阶段，等于把「告警链路」也纳入了可测试范围，这与代码要跑测试是同一个逻辑。

Grafana 8.2 里另一个令人兴奋的功能是**新的插件目录**，它现在默认开启。你可以用[插件目录](https://grafana.com/docs/grafana/latest/plugins/catalog/?pg=blog&plcmt=in-text)直接在 Grafana 内部查找、安装和卸载插件，不再需要 Grafana CLI，也不用重启 Grafana。

Grafana 8.2 中看板最大的变化是**更新后的时间选择器**，它包含可配置的财年季度。这个选项把财年季度作为时间范围启用，对面向业务和高管的看板以及其他许多常见场景都很有帮助。配置选项见[时间范围控件文档](https://grafana.com/docs/grafana/latest/dashboards/time-range-controls/?pg=blog&plcmt=in-text)。

*上图：随着时间范围的选项越来越多，我们也为快捷时间范围加了搜索，进一步加快你的操作速度。*

Grafana 的**图像渲染**也有增强，让客户可以生成面板与看板的 JPEG 与 PDF 图像。最近的更新为 image renderer 增加了更多指标，帮你诊断它的性能；我们也在[文档里给出了指引](https://grafana.com/docs/grafana/next/image-rendering/?pg=whats-new-in-grafana-cloud-for-october-2021-machine-learning-grafana-8-2-new-integrations-and-more&plcmt=in-text#rendering-mode)，帮你把它配置到性能与资源占用的最佳平衡点。

*上图：遵循这份指引后，我们让 10 张图并发渲染时的图像加载时间从 95 分位的最多 20 秒降到了 5 秒以内。*

## 新的 Cloud 集成

最新的两个集成提供了开箱即用的看板与告警：

- [Ceph](https://grafana.com/blog/2021/10/20/how-to-monitor-a-ceph-cluster-using-grafana-cloud/?pg=whats-new-in-grafana-cloud-for-october-2021-machine-learning-grafana-8-2-new-integrations-and-more&plcmt=in-text) —— Grafana Cloud 的 Ceph 集成包含告警和一块单一、完整的看板，一眼汇总 Ceph 集群的全部信息。
- [MongoDB](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-mongodb/?pg=blog&plcmt=in-text) —— 这个集成包含三块看板，分别用于监控 MongoDB 集群、单个实例和 ReplicaSet。它还自带 Prometheus 告警。

如果你还不熟悉：Cloud 集成包含一套精选的默认指标、预配置的 Grafana 看板和告警，全部由部署在你环境里的 Grafana Agent 驱动。因此，Cloud 集成把以往在 Grafana 里监控任何服务所需的配置、安装、连接与维护工作都抽象掉了。参见文档了解如何[安装和管理集成](https://grafana.com/docs/grafana-cloud/integrations/install-and-manage-integrations/?pg=blog&plcmt=in-text)，以及查看[当前可用的集成列表](https://grafana.com/docs/grafana-cloud/integrations/integrations/?pg=blog&plcmt=in-text)。

{{< figure src="/images/posts/grafana/776-whats-new-in-grafana-cloud-for-october-2021-machine-learning-grafana-8-2-new-integrations-and-more/01-integration-flow.svg"
    caption="Cloud 集成的通用形状：用户侧只部署一个 Grafana Agent，采集默认指标集写入 Grafana Cloud，看板与告警规则由集成预置，Out-of-the-box 的部分全在托管侧。" >}}

## 用 Grafana Cloud Logs 避免日志丢失

因为时间戳乱序而导致日志行被丢弃，现在已成往事！允许乱序写入是呼声最高的功能之一，我们很高兴地宣布：不再要求日志行按时间戳顺序到达。更多内容和新功能的示例见[发布博客](https://grafana.com/blog/2021/09/16/avoid-dropped-logs-due-to-out-of-order-timestamps-with-a-new-loki-feature/?pg=whats-new-in-grafana-cloud-for-october-2021-machine-learning-grafana-8-2-new-integrations-and-more&plcmt=in-text)。

> 💡 **译注**：Loki 早期要求同一日志流的样本按时间戳递增写入，原因是它的存储按「流 + 时间窗口」切 chunk，乱序样本会落进已封盘（甚至已上传对象存储）的 chunk，从而只能丢弃。允许乱序写入并不等于乱序免费：实现上要么在 ingester 里保留一个可回填的窗口，要么在查询侧做归并，代价是内存与查询开销。真正受益的是那些日志由多个 agent 分别抓取、时钟不完全同步的场景——这正是乱序最主要的来源。

## Datadog 与 Grafana Cloud 之间更好的互操作性

Datadog 是许多团队在用的强大产品，我们也经常听到客户说，应该进一步拥抱并支持这个重要的数据源——这也是我们几年前做 [Datadog 数据源插件](https://grafana.com/grafana/plugins/grafana-datadog-datasource/?pg=blog&plcmt=in-text)的原因。最近，我们的社区和客户希望与 Datadog 有更深的互操作，提供一种不被 Datadog API 速率限制所束缚的体验。

这就是我们最近在插件中引入新能力的原因，它让你可以：

- 把指标从 Datadog agent 直接发送到 Grafana Cloud，无需重写埋点代码。然后你就可以用 Datadog 风格的查询语言查询存储在 Grafana Cloud 中的指标。
- 把某些 Datadog 看板转换成 Grafana 看板，简化 Datadog 数据源用户把看板搬到 Grafana Cloud 的过程。

*上图：你现在可以在 Grafana Cloud 中探索和可视化你的 Datadog 指标了。*

此功能仅对使用 Grafana Cloud Advanced 套餐并持有 Enterprise 插件许可的客户开放。更多内容见[开始用 Grafana Cloud 配置你的 Datadog agent](https://grafana.com/docs/plugins/grafana-datadog-datasource/v2.3.9/hosted/?pg=blog&plcmt=in-text)。

## ObservabilityCON 2021：11 月 8–10 日见

11 月 8 日至 10 日，我们将汇聚全球的可观测性专家，在 [ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 期间带来一系列技术分享与激动人心的新产品发布。你不会想错过[这些议程](https://grafana.com/blog/2021/10/06/the-observabilitycon-2021-agenda-is-live/?pg=whats-new-in-grafana-cloud-for-october-2021-machine-learning-grafana-8-2-new-integrations-and-more&plcmt=in-text)：可观测性驱动的开发、把 Prometheus 与遗留监控打通、IoT SecOps，以及来自 Grafana、Prometheus、Loki 和 Tempo 的最新功能与消息。

以下是围绕 Grafana Cloud 等的部分议程亮点：

- [TomTom 如何借助 Grafana Cloud 打造以可观测性为中心的文化，从而改善开发者体验](https://grafana.com/go/observabilitycon/2021/observability-centric-culture-tomtom/?pg=blog&plcmt=in-text)
- [从自建的 Graphite 方案迁移到 Grafana Cloud](https://grafana.com/go/observabilitycon/2021/migrating-from-graphite-to-grafana-cloud/?pg=blog&plcmt=in-text)
- [用 Grafana Cloud 与 Prometheus 监控用户工作站](https://grafana.com/go/observabilitycon/2021/monitoring-workstations-prometheus-grafana-cloud/?pg=blog&plcmt=in-text)

现在就[报名](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) ObservabilityCON 2021。（免费！）

## 顺便一提：帮你用好 Grafana Cloud 的最新资源

技巧与提示：

- [视频：用 Grafana Cloud 监控 Kubernetes 入门](https://grafana.com/go/webinar/intro-to-monitoring-kubernetes/?pg=blog&plcmt=in-text)
- [用 Tempo、OpenTelemetry 与 Grafana Cloud 入门分布式追踪](https://grafana.com/blog/2021/09/23/intro-to-distributed-tracing-with-tempo-opentelemetry-and-grafana-cloud/?pg=whats-new-in-grafana-cloud-for-october-2021-machine-learning-grafana-8-2-new-integrations-and-more&plcmt=in-text)

不错的用例：

- [Sitech 如何基于 Grafana Cloud 构建现代工业 IoT 监控方案](https://grafana.com/blog/2021/09/22/how-sitech-builds-modern-industrial-iot-monitoring-solutions-on-grafana-cloud/?pg=whats-new-in-grafana-cloud-for-october-2021-machine-learning-grafana-8-2-new-integrations-and-more&plcmt=in-text)
- [我们如何用 Grafana 与 Prometheus 监控众多 GitHub 仓库的流量](https://grafana.com/blog/2021/09/20/how-we-use-grafana-and-prometheus-to-monitor-the-traffic-of-our-many-github-repositories/?pg=whats-new-in-grafana-cloud-for-october-2021-machine-learning-grafana-8-2-new-integrations-and-more&plcmt=in-text)

*Grafana Cloud 是上手指标、日志、追踪和看板最简单的方式。我们提供慷慨的永久免费额度和适配各种场景的套餐。[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)！*

---

## 总结

- **本月的两条主线**：告警要更准（机器学习动态基线 + contact points 先测再发），迁移要更省（Loki 乱序写入、Datadog 指标与看板直接搬）。
- **机器学习的三类用途本质相同**：先学会「正常长什么样」，再用残差判断异常、预测容量；它替代的是「拍一个固定阈值」的做法，而不是替代告警系统本身。
- **图像渲染的 20 秒 → 5 秒值得记住**，因为它说明渲染慢通常不是渲染器本身的算力问题，而是没按推荐模式配置（并发数与资源配比）。
- **Ceph 与 MongoDB 集成延续了 Cloud 集成的模式**：Grafana Agent 采集 + 预置看板 + 预置告警，用户侧的配置量趋近于零。
- **Datadog 互操作有门槛**：需要 Advanced 套餐加 Enterprise 插件许可，属于「大客户迁移路径」而非通用功能。
- 一句话：这个月的更新都在降低「用起来」和「搬过来」的摩擦，而不是增加新的信号类型。
