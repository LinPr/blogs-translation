# Grafana 社区插件巡礼：2021 年 8 月

> 原文标题：Grafana Community Plugin Showcase: August 2021
> 原文链接：https://grafana.com/blog/grafana-community-plugin-showcase-august-2021/
> 发布日期：2021-08-11
> 原文作者：Sam Coren

---

## 核心要点

- 本期介绍 6 组由社区贡献的新插件：Apache Cassandra、gRPC、Druid、Pyroscope（数据源 + 面板两个）、CDF Panel、Base64 Image/PDF 面板。
- Cassandra 数据源等了多年才出现——不是 Grafana Labs 不做，而是社区需求排序靠后，最终由 DataStax 的开发者 Aleksandr Volochnev 贡献。
- Pyroscope 团队同时提交了数据源插件和面板插件，使「持续 profiling 数据 + 指标/日志/链路」能在同一个 dashboard 里关联排查。
- CDF Panel 直接画出 P(x ≤ X)，让「预测值 vs 实际值」的偏差与离群点在图上一眼可见。
- Base64 Image/PDF 面板绕开了 `disable_sanitize_html` 配置限制，用 Base64 编码嵌入图片与 PDF。

## 导读

这篇是 Grafana 插件目录的月度社区精选，回答的是「最近有哪些值得装的新插件」。入选的六组插件覆盖了三类需求：接入新数据源（Cassandra、gRPC、Druid）、把新信号画出来（Pyroscope 的 profiling、CDF 的分布视角）、以及在 dashboard 里嵌入非图表内容（Base64 Image/PDF）。读完你会知道每个插件解决什么具体问题、依赖哪些版本，以及如果你也想发布插件，该从哪份文档和哪个渠道开始。

---

社区的力量让 Grafana 成为可组合性最强的监控与可观测性平台之一，能覆盖各种各样的使用场景。[Grafana 插件目录](https://grafana.com/grafana/plugins/?pg=grafana-community-plugin-showcase-august-2021&plcmt=in-text)里不只有 Grafana Labs 团队做的插件，还有来自全世界 Grafana 社区成员的贡献。想找新的数据源集成、面板和应用来扩展 Grafana 功能，这里是最好的浏览入口。如果你的 Grafana dashboard 托管在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=grafana-community-plugin-showcase-august-2021&plcmt=in-text) 上，直接就能在目录列表里点几下[安装新插件](https://grafana.com/docs/grafana/latest/plugins/installation/?pg=grafana-community-plugin-showcase-august-2021&plcmt=in-text)。

过去几个月，我们一直在和社区插件作者一起改进新插件的审核流程。今年早些时候，Grafana Labs 开发者布道师 Marcus Olsson 发过一篇很棒的博客，讲了[发布 Grafana 插件前值得做的 6 项改进](https://grafana.com/blog/2024/06/06/6-tips-to-improve-your-grafana-plugin-before-you-publish/?pg=grafana-community-plugin-showcase-august-2021&plcmt=in-text)。结果是，我们收到的插件提交一下子多了不少。下面是插件生态里几个比较新的成员，值得一看。

## Apache Cassandra

这些年来，我们时不时会收到[一些请求](https://github.com/grafana/grafana/issues/9683)，希望 Grafana 增加 Apache Cassandra 数据源。但和任何大型开源项目一样，相比其他功能请求，这个需求的呼声还不够高，不足以进入路线图并承诺长期维护。Grafana 社区里的 Cassandra 用户运气不错：DataStax 的开发者布道师 Aleksandr Volochnev 接下了这件事，贡献了[这个插件](https://grafana.com/grafana/plugins/hadesarchitect-cassandra-datasource/?pg=grafana-community-plugin-showcase-august-2021&plcmt=in-text)，它兼容 Grafana 5 之后的版本以及 Cassandra 3.x。

![Cassandra 数据源插件在 Grafana 中的查询界面](https://a-us.storyblok.com/f/1022730/67ff65713a/communityplugins1.png)

## 简单的 gRPC 数据源插件

gRPC 是一个现代、开源、高性能的远程过程调用（RPC）框架，可以跑在任何环境里。它常被用来连接数据中心内部以及跨数据中心的服务，并且可插拔地支持负载均衡、链路追踪、健康检查和认证。在分布式计算的「最后一公里」，它也常被用来把设备、移动应用和浏览器连到后端服务。

这个[简单的 gRPC 数据源插件](https://grafana.com/grafana/plugins/innius-grpc-datasource/?pg=grafana-community-plugin-showcase-august-2021&plcmt=in-text)由 innius 的高级软件工程师 Ron van der Wijngaard 开发。按 Ron 在 README 里的说法，该插件「自带一套专用的 API 规范，需要数据提供方的后端实现。实现这套 API 有助于把前端可视化方案与后端数据层实现解耦，让开发者有必要的自由度去更新和改进后端，而不会破坏终端用户体验」。

## Druid

Apache Druid 是一个实时分析数据库，专为在大数据集上快速做切片分析（「OLAP」查询）而设计。这个 [Druid 数据源](https://grafana.com/grafana/plugins/grafadruid-druid-datasource/?pg=grafana-community-plugin-showcase-august-2021&plcmt=in-text)由 Skilld 联合创始人兼 CTO Jean Baptiste Guerraz 开发，目前支持：

- Druid 查询：SQL、timeseries、topn、groupby、timeboundary、segmentmetadata、datasourcemetadata、scan、search、JSON
- 变量：Grafana 全局变量替换、查询变量、`druid:json` 格式化器（让 rune 查询支持多值变量）
- 告警
- Explore
- 日志

![Druid 数据源在 Explore 中的查询与结果](https://a-us.storyblok.com/f/1022730/40083e5570/communityplugins2.png)

## Pyroscope 数据源插件与面板插件

[Pyroscope](https://pyroscope.io/) 团队多走了一步：不仅为自己开源的持续 profiling 平台做了[数据源插件](https://grafana.com/grafana/plugins/pyroscope-datasource/?pg=grafana-community-plugin-showcase-august-2021&plcmt=in-text)，还额外交付了一个带自定义可视化的[面板插件](https://grafana.com/grafana/plugins/pyroscope-panel/?pg=grafana-community-plugin-showcase-august-2021&plcmt=in-text)。这样一来，把 Pyroscope 的持续 profiling 数据与指标、日志、链路等其他数据源关联起来，在 Grafana 里搭调试 dashboard 就方便多了。他们提供了一个[公开的 Grafana 演示 dashboard](https://grafana-demo.pyroscope.io/d/9_aiZ46Gz/pyroscope-plugins?orgId=1)，可以看这两个插件的实际效果。

![Pyroscope 面板插件展示的火焰图：按函数宽度表示各自占用的内存](https://a-us.storyblok.com/f/1022730/7b83c3d15c/communityplugins3.jpeg)

## 累积分布函数（CDF）面板

这个[面板插件](https://grafana.com/grafana/plugins/sebastiangunreben-cdf-panel/?pg=grafana-community-plugin-showcase-august-2021&plcmt=in-text)由 T-Mobile 5G 集成工程师 Sebastian Gunreben 开发，它能让你在 dashboard 里加入更多「预测型」指标，并追踪「真实」指标在多大程度上符合这些预测。用它可以把「某个值 x 小于 X」的频率/概率 P 可视化出来。加上 CDF 面板之后，你就能开始看到那些不符合预期分布的离群点有多少。

![CDF 面板：两条曲线分别是 IPv4 与 IPv6 的吞吐分布，红色竖线标出预期区间](https://a-us.storyblok.com/f/1022730/81ae4467c4/communityplugins4.png)

> 💡 **译注**：CDF（累积分布函数）之所以值得单独做一个面板，是因为分位数（p50/p99）会把整条分布压成一个点：两个系统 p99 相同，尾部形态可能完全不同。CDF 把整条曲线画出来，你能直接读出「多少比例的请求慢于 X」，也能一眼看出分布是单峰、双峰还是长尾——这是排查「平均值正常但用户体感很差」这类问题的关键视角。

## Grafana 的 Base64 Image/PDF 面板插件

[Volkov Labs](https://volkovlabs.com/) 是一家专做 Grafana 定制插件开发的机构，创始人 Mikhail Volkov 是 Grafana 的长期贡献者。他们贡献了一个新的 [Base64 Image/PDF 面板插件](https://grafana.com/grafana/plugins/volkovlabs-image-panel/?pg=grafana-community-plugin-showcase-august-2021&plcmt=in-text)。对于那些没有权限修改 [Grafana 配置](https://grafana.com/docs/grafana/latest/administration/configuration/?pg=grafana-community-plugin-showcase-august-2021&plcmt=in-text#disable_sanitize_html)、无法通过 Text 面板的 HTML 支持来嵌入 PDF 的人来说，这个插件允许嵌入 Base64 编码的版本。它对 Base64 编码的 PNG、JPG 和 GIBasF 文件同样适用。想找点灵感的话，可以看看这个有趣的 [「BatCam」教程项目](https://volkovlabs.com/analyzing-camera-feed-in-real-time-using-redisai-opencv-python-and-redis-plugins-for-grafana-1c23ef0a042c)，它同时用到了 Base64 Image/PDF 面板插件和另外几个插件。

![BatCam 示例：Redis 数据源取到的摄像头画面经 Base64 面板渲染](https://a-us.storyblok.com/f/1022730/3c3be3d642/communityplugins5.png)

## 准备好写自己的插件了吗？

如果你刚开始为 Grafana 开发自定义插件，记得先读一遍 [Grafana 插件开发文档](https://grafana.com/docs/grafana/latest/developers/plugins/?pg=grafana-community-plugin-showcase-august-2021&plcmt=in-text)。文档里有大量关于如何开始构建数据源、面板和应用插件的资源。做可视化插件的话，别错过我们的点播网络研讨会[《构建你自己的面板插件》](https://grafana.com/go/webinar/building-your-first-panel-plugin/?pg=blog&plcmt=body-txt)。如果你已经写了自己的 Grafana 插件，想展示给更广泛的社区，可以考虑[申请成为 Grafana Meetup 讲师](https://grafana-labs.typeform.com/to/VG7Zhmqp)（可以做 8–15 分钟的演示），或者给我们写信：<stories@grafana.com>。我们很期待看到你在做什么。

---

## 总结

- **数据源类插件的价值在于「把数据带进来」**：Cassandra、gRPC、Druid 三个插件补的都是 Grafana 官方不打算长期维护的长尾集成，选型时要注意它们标注的兼容版本（如 Cassandra 插件要求 Grafana 5+ / Cassandra 3.x）。
- **面板插件的价值在于「换一个看数据的角度」**：Pyroscope 面板把 profiling 火焰图搬进 dashboard，CDF 面板把分位数压平的分布重新展开。两者都不是替代原生图表，而是补上原生图表表达不了的那一层。
- **社区插件的维护风险要自己评估**：这些插件由个人或第三方公司维护，不是 Grafana Labs 的产品。生产使用前建议固定版本、看 issue 活跃度，并确认升级 Grafana 时它有跟进。
- **如果你也想发布插件**：先读插件开发文档，再参考「发布前值得做的 6 项改进」；想曝光可以申请 Meetup 讲师或直接联系 `stories@grafana.com`。
