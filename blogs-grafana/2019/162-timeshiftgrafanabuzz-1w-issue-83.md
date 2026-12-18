# timeShift（GrafanaBuzz，周报）第 83 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 83
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-83/
> 发布日期：2019-03-30

---

## 核心要点

- Grafana v6.1.0-beta1 发布，两个主要新特性是 Prometheus 的 Ad-hoc Filtering（在 dashboard 里临时加过滤条件探索数据）和权限调整：Editor 可以拥有自己创建的 dashboard、folder 和 team。
- 本期博客圈里 Klaviyo 讲了把 Graphite 扩到百万级活跃指标（1700 万总量）；John Harris 讲了 Grafana 数据源与 dashboard 的动态配置发现。
- 三个插件更新：WorldPing v1.2.5 支持 Grafana v6.0、Polystat v1.0.16 修复 clickthrough URL 的变量编码、Instana 数据源补上应用指标与 `beacon.meta` 分组。
- Loki 当时的对外叙事已经定调为「像 Prometheus，但为日志而生」：不索引日志内容、只索引标签，发布时已有 4.5k GitHub star 并登上 Hacker News 榜首 12 小时以上。
- 活动列表里出现了 Cortex（CNCF sandbox）与 Loki 的多场演讲，Tom Wilkie 在 KubeCon EU 连讲三场。

## 导读

这是 timeShift 周报第 83 期，信息量集中在两条线：一是 v6.1.0-beta1 的两个改动——Ad-hoc Filtering 把"临时过滤"塞进了 dashboard，权限变更让 Editor 能拥有自己创建的东西；二是 Loki 上线不到半年时的对外叙事，本期反复出现"不索引日志内容、只索引标签"这个设计取舍。读完你能看到 2019 年 3 月 Grafana 生态的几个关键方向：探索式查询、团队自助、以及日志系统怎么用低成本换可用性。

---

### 欢迎回到 TimeShift

本周有来自 Grafana Labs 团队的更新和文章、一些关于我们受 Prometheus 启发的日志聚合项目 Loki 的初步印象，以及更多内容。另外还有教程教你做一个自己的空气质量监测器。

看到我们漏掉的文章了？[联系我们](mailto:hello@grafana.com)。

```
    最新 Beta 版本：Grafana v6.1.0-beta1
    主要新特性

        Prometheus：Ad-hoc Filtering 让在 Grafana dashboard 里探索数据变得更容易。
        权限：新增一个选项，让 Editor 可以拥有自己创建的 dashboard、folder 和 team。这让团队在使用 Grafana 时更容易自组织。

    查看最新 beta 版本的全部特性与 bug 修复。
    立即下载 Grafana v6.1.0-beta1
```

> 💡 **译注**：Ad-hoc Filtering 为什么值得单列？在这之前，dashboard 上的过滤条件是由 dashboard 作者预先定好的固定变量，看板的人只能在下拉框里选。Ad-hoc Filtering 允许看板使用者在查询时临时追加 label 过滤条件，而且这个条件只影响当前这次查看、不会改到 dashboard 本身。它把"探索"从 Explore 页面的一对一临时查询，扩展到了既有 dashboard 上——排障时不必新建 panel，直接在现成的图上加一个 `pod=xxx` 看异常是否只出现在某个实例上。这是 Grafana 从"只读展示"向"可交互分析"走的又一步。

#### 博客圈精选

[**关于开源许可证之战，你需要知道的一切（第二部分）**](https://grafana.com/blog/2019/03/28/everything-you-need-to-know-about-the-oss-licensing-war-part-2.)：我们这个开源许可证之战系列的第二篇接着上次讲：2015 年 AWS 拿走了 Elasticsearch 软件并上线了自己的云服务，而 Elastic N.V. 加码押注"开放核心策略"。

[**用 Loki 做 Grafana 日志**](https://blog.giantswarm.io/grafana-logging-using-loki/)：Julien 深入介绍 Loki 的架构、配置以及若干使用场景。

[**Tinder 与 Grafana：一段关于指标与监控的爱情故事**](https://grafana.com/blog/2019/03/26/tinder-grafana-a-love-story-in-metrics-and-monitoring/)：两年前，这家总部位于洛杉矶的公司要为自己寻找并落地一个完美的指标监控伙伴时，整个过程更像一场慢热的恋爱，而不是一场旋风式的浪漫。

[**把 Graphite 扩展到数百万指标**](https://klaviyo.tech/scaling-graphite-to-millions-of-metrics-543b830877f7)：Klaviyo 的团队讨论了他们在扩展 Graphite 栈时克服的挑战——要稳定支撑任意时刻 100 万以上的活跃指标键，总指标键数达 1700 万。

[**Grafana 里的动态配置发现**](https://johnharris.io/2019/03/dynamic-configuration-discovery-in-grafana/)：John 介绍了 Grafana 中数据源与 dashboard 的动态配置发现机制是如何工作的。

[**用 InfluxDB、Grafana 和 Docker 在树莓派上做空气质量监测器**](https://www.balena.io/blog/build-an-environment-and-air-quality-monitor-with-raspberry-pi/)：学习如何做一个自己的空气质量监测器。采集温度、湿度、气压和空气质量指标，并在 Grafana 里可视化全部数据。

[**时序，还是时序（第二部分）**](https://leonallen22.github.io/2019/03/26/timeseries-and-timeseries-again-pt-2.html)：Leon 在这个围绕他工作所用指标栈的系列第二篇里，描述了他使用我们受 Prometheus 启发的日志聚合项目 Loki 的初步印象。想跟上进度可以先看[第一部分](https://leonallen22.github.io/2019/02/16/timeseries-and-timeseries-again.html)。

[**为 Grafana 编写 React 插件**](https://grafana.com/blog/2019/03/26/writing-react-plugins/)：在 Grafana 6.0 中我们开始了向使用 React 迁移的工作。这篇文章将带你了解如何用 [ReactJS](https://reactjs.org/) 为 Grafana 创建插件。

[**如何用 Puppet Bolt 部署 Telegraf、InfluxDB 和 Grafana**](https://puppet.com/blog/how-deploy-telegraf-influxdb-and-grafana-puppet-bolt)：看一个通过 Puppet 模块配置并部署监控栈的演示。

[**Prometheus 2.8 有什么新东西：基于 WAL 的 remote write**](https://grafana.com/blog/2019/03/25/whats-new-in-prometheus-2.8-wal-based-remote-write/)：了解 Prometheus 为 `remote_write` API 新增的预写日志（WAL），它包含在 Prometheus 2.8 版本中。这项改动旨在面对任何网络问题时保护客户端指标。

#### Grafana 插件更新

本周有三个插件更新。可以在自建 Grafana 上通过 grafana-cli 工具更新或安装任何插件，或在 Hosted Grafana 上一键更新。

```
            插件已更新

            WorldPing App - WorldPing v1.2.5 已发布，新增对 Grafana v6.0 的支持，并包含若干小 bug 修复。

            安装

            插件已更新

            Polystat Panel - Polystat panel v1.0.16 已发布，包含对 clickthrough URL 中变量编码问题的修复。

            安装

            插件已更新

            Instana Data Source - Instana 数据源的最新更新包含大量 bug 修复以及一些新特性：

                新增应用指标（application metrics）
                改进了数据源连接检查
                新增对 beacon.meta 分组的支持

            安装
```

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议和 meetup 上演讲、赞助和出席。我们也乐意提及世界各地其他与 Grafana 相关的活动。如果你正在办这样的活动，告诉我们，我们会列在这里。

```
            DevOps Days Vancouver 2019 | 加拿大 BC 省温哥华 - 03.29.19-03.30.19：

            Callum Styan：Grafana Loki - 面向故障排查的日志聚合 - 深入了解 Grafana Labs 最新的开源日志聚合项目 Loki，并学习如何用 Grafana 新的 Explore UI 更好地排查问题。

        立即注册



            KubeCon + CloudNativeCon Europe 2019 | 西班牙巴塞罗那 - 05.20.19-05.23.19：

            5 月 21 日 - Tom Wilkie，Intro: Cortex

            5 月 22 日 - Tom Wilkie，Deep Dive: Cortex

            Cortex 为 [Prometheus](https://grafana.com/oss/prometheus/) 指标提供水平可扩展、高可用、多租户的长期存储，以及一个水平可扩展、兼容 Prometheus 的查询 API。Cortex 让用户可以部署一个集中式、全局聚合的视图来覆盖所有 Prometheus 实例，并无限期存储数据。本次演讲我们会讨论完全解耦、面向微服务的 Cortex 架构的好处与部署方式。我们还会讨论大规模运维 Cortex 的一些挑战，以及 Cortex 的未来。Cortex 是一个 CNCF sandbox 项目。

            5 月 23 日 - Tom Wilkie，Grafana Loki：像 Prometheus，但为日志而生。

            Loki 是一个受 Prometheus 启发的、水平可扩展且高可用的日志聚合系统。它的设计目标是成本高效、易于运维，因为它不索引日志内容，而只索引每个日志流的标签。

            Loki 最初面向 Kubernetes 日志，使用 Prometheus 的服务发现来收集日志流的标签。因此，Loki 让你可以轻松地在指标与日志之间切换，简化故障响应流程——这是我们已内建到最新版 Grafana 中的工作流。

            本次演讲我们会讨论 Loki 背后的动机、它的设计与架构，以及未来走向。它在 KubeCon Seattle 上发布后还处于早期阶段，但到目前为止反响惊人：GitHub star 超过 4.5k，并在 Hacker News 榜首停留了 12 小时以上。

            5 月 23 日 - David Kaltschmidt，为睡眠不足的 oncall 打造万无一失的 Kubernetes dashboard

            跑在 Kubernetes 上的软件会以各种方式失败，但失败方式出奇地有规律。在这个中级难度的演讲里，David Kaltschmidt 展示如何用特定的 dashboard 组织方式，在半夜被叫起来时充当有用的指引。降低认知负荷能让 oncall 更有效。当 dashboard 在服务层和资源层都按层次组织时，排障就变成分而治之的练习。oncall 的人可以快速排除整片问题区域，聚焦到真正的问题所在。到那一步时，应该已经定位到单个服务或实例，可以做更细致的调试。

        立即注册



            Percona Live 2019 | 美国德州奥斯汀 - 05.28.19-05.30.19：

            Tom Wilkie：Grafana Loki - Grafana Loki：像 Prometheus，但为日志而生。 - Loki 是一个受 Prometheus 启发的、水平可扩展且高可用的日志聚合系统。它的设计目标是成本高效、易于运维，因为它不索引日志内容，而只索引每个日志流的标签。

        了解更多

            Monitorama PDX 2019 | 美国俄勒冈州波特兰 - 06.03.19-06.05.19：

            Tom Wilkie：Grafana Loki - 受 Prometheus 启发的开源日志系统 - 想象一下如果你有面向日志文件的 Prometheus。本次演讲我们会讨论 Grafana Loki，我们为造出这个东西所做的尝试。

        了解更多

            InfluxDays London 2019 | 英国伦敦 - 06.13.19-06.14.19：

            David Kaltschmidt - 用 Grafana + Influx 混合指标与日志 - 想象一下如果你有面向日志文件的 Prometheus。本次演讲我们会讨论 Grafana Loki，我们为造出这个东西所做的尝试。

        了解更多



    我们在招人
在世界任何地方解决真实世界的问题、构建下一代开源工具，乐在其中。到我们的招聘页面查看所有当前职位。
查看全部开放职位
```

#### 我们做得怎么样？

我们一直想让 TimeShift 更好。如果你有反馈，请告诉我们！发邮件、发推，或者到我们的[社区论坛](https://community.grafana.com)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user)。

## 总结

- 这一期的技术重点落在"让看板可交互"：Ad-hoc Filtering 允许在既有 dashboard 上临时追加 label 过滤，探索与展示之间的墙被拆掉一层。对今天的读者来说，这是 Grafana 后来一大批 explore-first 交互的起点。
- 权限变更（Editor 可拥有自己创建的 dashboard/folder/team）看似小事，实际是把组织权限从"管理员集中分配"转向"团队自组织"，这个方向后来演变成 folder 级权限和 RBAC。
- Loki 的叙事在本期已经非常清晰且始终一致：不索引日志内容、只索引标签，因此成本低、易运维，代价是查询必须先用标签缩小范围。4.5k star 和 Hacker News 榜首说明这个取舍当时就被认可。
- 插件生态的信号也值得留意：WorldPing 为 v6.0 做了适配，Polystat 修的是 clickthrough URL 变量编码这种细节。插件与主版本的兼容性、以及 URL 里变量如何编码，都是运维实际会踩的坑。
- 活动列表里 Cortex 与 Loki 同台，能看出 Grafana Labs 当时的组合拳：Cortex 解决 Prometheus 的长期存储与多租户，Loki 把同一套思路搬到日志上。
