# 实时 dashboard 与告警如何对抗气候变化：拆解 Apeel Sciences 的可观测性栈

> 原文标题：How real-time Grafana dashboards and alerts combat climate change: Inside Apeel Sciences observability stack
> 原文链接：https://grafana.com/blog/how-real-time-grafana-dashboards-and-alerts-combat-climate-change-inside-apeel-sciences-observability-stack/
> 发布日期：2022-07-16

---

## 核心要点

- Apeel Sciences 用可食用的植物基涂层把果蔬保鲜期最长延长一倍，目标是削减全球食物浪费造成的 8% 温室气体排放。
- 2019 年 1 月到 2021 年 6 月，Apeel 在零售端让 4200 万颗水果免于腐坏，等效减少 1 万吨二氧化碳排放、节约 47 亿升水。
- 各地包装厂部署传感器采集干燥温度、流速、水耗与气耗，数据先汇入云端数据湖，再由 Grafana dashboard 实时呈现设备性能。
- Grafana 同时提供 SSO 与访问控制（RBAC 在 Grafana 9 中 GA），让全球运营团队能安全共享同一批 dashboard，外部用户只能看到被授权的数据。
- Grafana Alerting 监控水果表面温度等关键指标，越界即触发并通过 Slack 通知现场专家，把「发现问题」的时间压到设备开始异常的那一刻。
- 自研吞吐量可视化能按 1 秒 / 30 秒 / 3 分钟等任意区间下钻，看某台设备在一段时间内处理了多少果蔬。

## 导读

这是一篇 GrafanaCONline 2022 的用户案例整理：Apeel Sciences 的涂层必须在采收后立刻施用，所以产线散布在全球各地的包装厂里，运维和品控本身就是一个「广域、实时、跨团队」的问题。文章给出的解法是把产线传感器数据汇入云端数据湖，用 Grafana 做实时可视化，再用 Grafana Alerting 加 Slack 把异常直接推到现场工程师手上。真正值得留意的不是图长什么样，而是两个支撑性设计：SSO + RBAC 让不同地区的团队共用一套视图却互不越权，以及可自由选择时间窗口的吞吐量下钻视图，把「产能」变成可被观测的对象。

---

认识一下在当前气候危机中带来改变的新面孔：[Apeel Sciences](https://www.apeel.com/)。这家农业科技公司的使命，是用可食用、植物来源的食品涂层消除全球食物浪费所造成的 8% 温室气体排放——这种涂层能让果蔬保鲜时间最长延长一倍。而且它确实在起作用：从 2019 年 1 月到 2021 年 6 月，Apeel 帮助零售门店里的 4200 万颗水果免于腐坏，等效抵消 1 万吨二氧化碳排放，并节约 47 亿升水。

在他们最近的 GrafanaCONline 2022 演讲「[How Apeel Sciences uses Grafana to optimize its treatment processes and reduce food waste](https://grafana.com/go/grafanaconline/2022/apeel-sciences-automation-alerting-use-case/?pg=blog&plcmt=body-txt)」中，产品副总裁 Brian Sohmers 与软件工程师 Bailey Heit 分享了 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 如何帮助他们监控全球生产与运营、在问题出现时通知相关方，并跟踪吞吐量以提升效率。

### 用实时 Grafana dashboard 监控全球设备指标

Apeel 涂层在刚采收的作物上立即施用效果最好，因此涂层作业设施与包装厂分布在世界各地。

每座包装厂都装有传感器，用来跟踪干燥温度、流速、水耗与气耗等性能指标。Apeel 部署了 [Grafana dashboard](https://grafana.com/grafana/dashboards/?pg=blog&plcmt=body-txt)，以便快速可视化全球各厂区的这些传感器数据。

这些来自各类传感器的数据存放在云端数据湖里，被用来支撑实时 Grafana dashboard，让 Apeel 团队可以可视化并监控设备性能，从而为现场专家与设备专家节省定位问题和排障的时间。

![Apeel 的处理产线监控链路：包装厂传感器上报后进入云端数据湖，Grafana dashboard 面向全球团队做实时查询与下钻，Grafana Alerting 在指标越界时经 Slack 通知现场专家。](/images/posts/grafana/970-how-real-time-grafana-dashboards-and-alerts-combat-climate-change-inside-apeel-sciences-observability-stack/01-monitoring-pipeline.svg)

![Apeel 的实时 Grafana dashboard：设备性能视图](https://a-us.storyblok.com/f/1022730/c1d1ec2379/grafanaconline-2022-apeel-sciences-equipment-performance-grafana-dashboards.png/m/filters:format(webp):quality(90)/)

*上图：Apeel 的实时 Grafana dashboard 提供丰富的设备性能数据，为现场专家节省宝贵时间。（出于保密需要，实际数值已替换。）*

而且因为 Grafana 同时提供 [SSO 能力](https://community.grafana.com/t/setting-sso-for-grafana/8511?pg=how-real-time-grafana-dashboards-and-alerts-combat-climate-change-inside-apeel-sciences-observability-stack&plcmt=in-text)与[访问控制](https://grafana.com/blog/2022/06/27/new-in-grafana-9-role-based-access-control-rbac-is-now-ga/?pg=blog&plcmt=body-txt)，遍布全球的运营团队可以安全地查看这些 dashboard，进而互相协作、彼此学习。「我们非常惊喜地发现，Grafana 不仅支持 SSO，还能以安全可控的方式放外部用户进来，只给他们配置应该看到的数据，」Sohmers 说。

> 💡 **译注**：这个场景里 SSO 与 RBAC 是配套的、缺一不可。SSO 解决「谁是谁」——全球几十个厂区的工程师不必各自维护一套 Grafana 账号，人员离职在 IdP 侧停用即可；RBAC 解决「能看什么」——同一份 dashboard 里，外部合作方与内部员工看到的数据范围要不同。如果只有 SSO 没有细粒度授权，所有人的视野就是同一片，这在一家把产线数据当核心资产的公司里是不可接受的。

## 把 Grafana Alerting 接入 Slack，并用 dashboard 跟踪吞吐量

除了用 Grafana dashboard 可视化生产指标，Heit 还部署了 [Grafana Alerting](https://grafana.com/products/alerting/?pg=blog&plcmt=body-txt)（在 Grafana 8 中曾称为 Unified Alerting），这样一旦哪里出了岔子，团队成员就能第一时间收到通知。通过跟踪水果表面温度这类关键指标，并创建在指标偏离规格时触发的 Grafana Alerting 查询，团队对设备和生产状况的理解要好得多。「我们还接入了 Slack，这样每次告警触发我们都会收到通知。现场专家和工程师随后可以进 Grafana，看清楚设备究竟是从什么时候开始出故障的，」Heit 说。

Apeel 也用 Grafana 跟踪吞吐量——即在特定时间段内流过产线的果蔬数量。Heit 在 Grafana 里做了自定义可视化，能精确展示全球每座加工厂在特定时间区间内有多少农产品走完了涂层流程。

![Apeel 用 Grafana 可视化跟踪全球各厂区的处理吞吐量](https://a-us.storyblok.com/f/1022730/3a3ad94c06/grafanaconline-2022-apeel-sciences-throughput-grafana-dashboard.png/m/filters:format(webp):quality(90)/)

*上图：Heit 演示了 Grafana 可视化如何帮助 Apeel 团队跟踪吞吐量，即全球任意厂区在特定时间内处理的果蔬数量。*

用户可以在该可视化里下钻取数，例如看一秒、30 秒、三分钟内有多少牛油果流过产线——任何他们需要用于排查的时间区间。这为团队提供了关于生产速率的关键洞察，帮助他们评估效率，并针对改进点做优化，从而切中全球食物浪费问题的核心。

「我们当前的实践和食物体系是不可持续的，」Sohmers 说，「为了养活当前和未来的全球人口，消除食物浪费是绝对必须的。」

*[观看完整演讲](https://grafana.com/go/grafanaconline/2022/apeel-sciences-automation-alerting-use-case/?pg=blog&plcmt=body-txt)**，了解更多 Apeel Sciences 系统架构的细节，以及他们高效的 Grafana Alerting 配置。我们在* *[GrafanaCONline 2022](https://grafana.com/about/events/grafanacon/2022/?pg=blog&plcmt=body-txt)* *的所有演讲现已可点播。*

---

## 总结

- **业务约束决定了架构**：涂层必须抢在采收后立即施用，于是产线天然分散、数据天然远程，云端数据湖 + Grafana 云端查询是唯一能覆盖全球的方案。
- **Grafana 在这里承担三件事**：实时可视化设备指标、用自定义视图跟踪吞吐量、用 Alerting 把越界事件推到 Slack，三者共用同一批数据源。
- **权限设计是前提不是附加项**：SSO 管身份、RBAC 管视野，两者组合才能让外部合作方安全地看到「该看的那部分」。
- **吞吐量是可观测对象**：把「每秒多少颗果蔬」画成可下钻的曲线，等于把产能变成一个可以设阈值、可以看趋势、可以追责的指标。
- 一句话：可观测性在这里的产出不是漂亮的图，而是让新鲜农产品少浪费一箱。
