# timeShift（GrafanaBuzz，周报）第 79 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 79
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-79/
> 发布日期：2019-02-09

---

## 核心要点

- **Grafana v6.0 Beta1** 仍是当前最新的 Beta 版本，本期继续逐条列出它的新特性：Explore 的对半切分对比视图、Google Hangouts Chat 告警通知 #11221、Elasticsearch bucket script 流水线聚合 #5968、InfluxDB 的 `tz` 时区子句 #10322。
- 运维侧的两项「可管理性」改进同样上榜：public snapshot 支持删除 #14109，告警通知渠道（alert notifiers）支持 provisioning #10487——通知配置第一次能进版本管理。
- GrafanaCon LA 进入倒计时，Day 2 分三条 track：IoT 实时分析、Cloud Native observability、SQL 与业务分析；workshop 覆盖「成为贡献者」「写 React 插件」「功能深潜」「插件演示」。
- Loki 作者 Tom Wilkie 在 FOSDEM 2019 的演讲视频**次日即上线**，主题是「像 Prometheus，但为日志而生」——Loki 的对外叙事此时已定型。
- 社区案例集中在两类：FOSDEM 用 Grafana 监控会场噪声与人流（公开 dashboard），以及 Swetugg 大会上用 Hue 灯泡 + 心率传感器把「个人体征」实时可视化。

## 导读

这是 timeShift 周报第 79 期，紧接 v6.0 Beta1 发布之后。它回答的问题很具体：Beta1 里到底有哪些东西值得你现在就去试，以及 Grafana 社区这一周在拿它做什么。结论是两条线——产品侧继续把「通知/快照/provisioning」这类运维脏活收进可版本化管理，社区侧则在把 Grafana 用到越来越不像「监控面板」的地方（会场噪声、舞台上演讲者的心率）。读完你能拿到 v6.0 Beta1 的完整特性清单，也能看到 2019 年初 Grafana 生态的活跃度：一场 FOSDEM 演讲的视频第二天就发布，这在当年的会议节奏里是很高的标准。

---

### 欢迎回到 TimeShift

GrafanaCon LA 的门票正在告急，但你仍可以[抢到最后几个席位](https://grafanacon.org)。

Day 2 上午的 track 会排满这些主题：

- IoT 中的实时分析
- Cloud Native observability
- SQL 与业务分析

此外还有动手 workshop 与演讲：

- 成为贡献者——从零开始开发 Grafana
- 编写 React 插件
- Grafana 功能深潜
- Grafana 插件演示与展示

日程成型的样子让我们非常兴奋，希望你能来参加！

#### 最新 Beta 版本：Grafana v6.0 Beta1

**新特性**

- **Explore**：一种全新的临时指标查询与探索方式。可以把视图从中间对半切开，同时对比指标与日志，还有更多能力。详见文档。
- **告警**：新增对 Google Hangouts Chat 通知的支持 #11221，感谢 @PatrickSchuster
- **Elasticsearch**：支持 bucket script 流水线聚合 #5968
- **Influxdb**：新增对时区（`tz`）子句的支持 #10322，感谢 @cykl
- **Snapshot**：支持删除 public snapshot #14109
- **Provisioning**：告警通知渠道（alert notifiers）支持 provisioning #10487，感谢 @pbakulev

完整变更列表请阅读 release notes，功能细节请看文档。

**立即下载 Grafana v6.0 Beta1**

> 💡 **译注**：为什么「告警通知渠道支持 provisioning」会和 Explore 一起被列进新特性？因为这两条解决的是同一类痛点的两端。Explore 解决「临时查一下」——不产出可保存的 panel，只给你一个随手敲查询的入口；provisioning 解决「配置别靠手点」——在此之前，数据源和 dashboard 可以从文件加载，但 alert notifier（告警发到哪、用哪个 webhook、带什么模板）只能一个个在 UI 里填，于是多环境之间必然漂移，配置成了「雪花」。一旦通知渠道能进 Git，告警链路才谈得上可复现、可 code review、可回滚。Grafana 后来的 provisioning 体系（`provisioning/alerting/`）就是从这里长出来的。

#### 博客圈精选

[**[视频] Grafana Loki：像 Prometheus，但为日志而生**](https://ftp.osuosl.org/pub/fosdem/2019/UB2.252A/loki_prometheus_for_logs.mp4)：Loki 作者、Grafana Labs 产品 VP Tom Wilkie 上周在 FOSDEM 做了演讲，这是他 Loki 巡回演讲的最新一站。FOSDEM 的组织者状态极佳，第二天就把演讲视频上线了！这给我们立了个很高的标杆——GrafanaCon LA 的视频我们也会尽快发布。

[**FOSDEM 公开 Dashboard**](https://dashboard.fosdem.org/d/q4EXc9lik/noisy-rooms?orgId=1&from=1549075554720&to=1549232280301)：FOSDEM 的组织者追踪了大量指标并在 Grafana 里可视化——从剩余的会议周边数量，到各会场容量，甚至每个会场的噪声水平。

[**用 Ansible 部署 Prometheus + Grafana**](https://itnext.io/prometheus-with-grafana-using-ansible-549e575c9dfa)：这篇实操演示了如何用 Ansible 安装 Grafana。装好之后，Mitesh 会带你添加数据源，并用 Prometheus 指标创建第一个 dashboard。

[**用 Hue 灯泡、心率传感器和 .NET 在舞台上可视化我的心率**](https://danielwertheim.se/visualising-my-heart-rate-on-stage-using-a-hue-lamp-and-a-heart-rate-sensor-and-net/)：本周斯德哥尔摩的 Swetugg 大会上，Daniel 用一个传感器加 ANT+ SDK 实时采集自己的心率，数据通过 NATS 发布。然后他用两种方式可视化：一是 Grafana dashboard，二是智能灯泡——根据他的压力水平变色。这篇文章讲了他是怎么做的，以及演讲后收到的反馈。

[**Couchbase 与 Prometheus、Grafana 的监控集成**](https://blog.couchbase.com/couchbase-monitoring-integration-with-prometheus-and-grafana/)：借助新的 Couchbase Prometheus exporter，你可以在 Grafana 里可视化 Couchbase 集群的性能。这篇教程带你安装配置各组件，并导入第一个 dashboard。

> 门票有限，先到先得！
>
> 2019 年 2 月 25–26 日，来加州洛杉矶参加为期两天的演讲与深度 workshop，主题覆盖 Grafana 与开源监控生态。了解 Grafana 以及新的/即将推出的功能与项目（*咳咳* Grafana Loki *咳咳*），还有 Prometheus、Graphite、InfluxDB、Kubernetes 等更广阔的生态。
>
> 立即注册！
>
> 感谢我们的赞助商，让 GrafanaCon 得以举办！

#### Grafana Labs 正在招人

我们在寻找来自世界各个角落、有热情的人，在有趣且互相支持的环境里解决有意思的难题。加入我们！看看我们所有的开放职位。

**查看全部开放职位**

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 我们全新的 70 英寸显示屏，用来展示所有可爱的 #Grafana dashboard，用了 #elastic #influxdb #metricbeat #filebeat 等等 😍 [pic.twitter.com/72LuVndY8v](https://t.co/72LuVndY8v) —— Alex Gläser (@APGlaeser) 2019 年 2 月 7 日
>
> 这些显示屏看起来真棒！T 恤也不错！

#### 我们做得怎么样？

我们一直想让 TimeShift 更好。如果你有反馈，请告诉我们！发邮件、发推，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_79&pg=timeshiftgrafanabuzz-1w-issue-79&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_79&pg=timeshiftgrafanabuzz-1w-issue-79&plcmt=in-text)。

## 总结

- 本期的新特性清单大半在 v6.0 Beta1 里就已公布，价值在于对照：Explore 是「功能」，而 snapshot 删除、notifier provisioning 是「可用性的补丁」——后者决定这个版本能不能进生产环境。
- provisioning 支持的边界要看清：这次覆盖的是 alert notifiers，不是完整的告警规则。规则本身、静默、通知策略的配置化还要再等，别以为从此告警就能全部 declarative。
- FOSDEM 那场 Loki 演讲的视频链接（mp4 直链）至今可访问，是了解 Loki 设计初衷（「只索引标签，不索引日志全文」）的一手材料，比二手解读靠谱。
- 两个社区案例展示了 Grafana 的「非监控」用法：会场噪声是一种典型的「环境指标」，心率是一种「个人体征」。它们的共同点是数据源非标准、但只要能产出时间序列就能上图——这也是 Grafana 数据源插件模型的价值所在。
- GrafanaCon LA 的 workshop 名单里出现了「编写 React 插件」和「成为贡献者」，说明 2019 年初 Grafana 已经把插件生态和外部贡献者当作产品战略的一部分，而不只是内部工程细节。
