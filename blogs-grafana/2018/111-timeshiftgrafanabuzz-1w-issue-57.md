# timeShift（GrafanaBuzz，周报）第 57 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 57
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-57/
> 发布日期：2018-08-18

---

## 核心要点

- Grafana 5.2.2 是纯 bug 修复版，6 条修复里 2 条落在 Prometheus 查询链路上：对齐查询（aligned queries）的柱宽 #12379、`$__interval_ms` 报错 #12533。
- 最该关注的是 Postgres/MySQL/MSSQL 的连接泄漏修复 #12636 #9827——长期运行的实例会因数据源连接不释放而逐步耗尽连接池。
- PromCon 2018 上 David Kaltschmidt 演示 Explore UI 的视频放出，Explore 把「先写好查询再画图」改成「边调查询边看结果」。
- 博客圈 6 篇里 3 篇是纯入门向（VKE 上装 Prometheus+Grafana、Graphite/Grafana 栈、Grafana+InfluxDB+Collectd），2018 年周报的读者主体仍是第一次搭监控栈的人。
- GrafanaCon LA 定在 2019 年 2 月 25–26 日且 CFP 已开放；同期排了 5 场线下活动，从波特兰 Sensu Summit 一直排到纽伦堡 OSMC。

## 导读

这是 timeShift 周报第 57 期，内容是「一个补丁版本 + 六篇博客 + 五场活动」的标准结构，但两处细节值得单独拎出来：5.2.2 的修复清单集中在查询渲染和数据源连接上，说明这一版更像是给 5.2.x 擦屁股而不是加功能；Explore UI 的演讲视频则记录了 Grafana 交互范式的一次转向。它回答的是「一个没有新功能的补丁版本还需要读吗」——答案是需要，因为连接泄漏这类缺陷不会在升级说明里喊出来，只会以几周后数据源超时的形式出现。读完你能判断 5.2.2 值不值得升、Explore 到底解决了什么痛点，以及 2018 年下半年 Grafana 官方把注意力放在了哪些场景上。

---

### 欢迎来到 TimeShift

八月过得飞快，希望你还来得及享受几个夏夜。本周要分享的是：上周 PromCon 上演示 Grafana 全新 Explore UI 的视频、用 Prometheus 监控 VMware 的 VKE、如何低成本托管一个博客，以及更多内容。

看到适合放进后续某期的文章？有新内容建议？[联系我们](mailto:hello@grafana.com)。

#### 最新稳定版：Grafana 5.2.2

**Bug 修复**

- Prometheus：修复对齐 Prometheus 查询（aligned queries）时 graph 面板柱状宽度异常的问题 #12379
- Dashboard：修改变量时 dashboard links 未随之更新 #12506
- Postgres/MySQL/MSSQL：修复连接泄漏 #12636 #9827
- Plugins：修复外部插件的加载 #12551
- Dashboard：移除内嵌面板中多余的滚动条 #12589
- Prometheus：避免在查询中使用 `$__interval_ms` 时报错 #12533，感谢 @mtanda

查看 Grafana v5.2.2 的全部新内容。

**立即下载 Grafana 5.2.2**

> 💡 **译注**：`$__interval` 是 Grafana 按当前时间范围和面板宽度算出的步长，它同时被注入到 PromQL 的 `step` 参数和查询表达式里；`$__interval_ms` 是同一个值的毫秒形式，供表达式内做算术（比如把计数器增量换算成速率）。一旦变量替换发生在错误的阶段，字面量 `$__interval_ms` 会被原样发给 Prometheus，解析失败、面板直接报错。这版里「对齐查询的柱宽」和「`$__interval_ms` 报错」其实是同一区域的毛病：多个查询共用一条时间栅格后，渲染和变量替换都得更小心地处理边界。

**GrafanaCon LA**：CFP 现已开放！2019 年 2 月 25–26 日，加州洛杉矶，两天演讲全部围绕 Grafana 与开源监控生态。今天就提交你的 CFP。

#### 博客圈精选

[**视频：David Kaltschmidt——在 Grafana 里探索你的 Prometheus 数据**](https://youtu.be/YDkCgQ802aY?t=1798)：上周我们分享了 David 在 PromCon 2018 的[幻灯片](https://www.slideshare.net/grafana/explore-your-prometheus-data-in-grafana-promcon-2018)，但看它真正跑起来要好得多。

[**在 VMware Kubernetes Engine 上安装 Prometheus 与 Grafana**](https://cloud.vmware.com/community/2018/08/14/installing-prometheus-grafana-vmware-kubernetes-engine/)：这篇详述了把 Prometheus 作为 Kubernetes 监控框架部署、再用 Grafana 做可视化层的全过程。Bahubali 讲了为什么监控 K8s 和监控传统环境不一样、如何构建并准备集群，以及怎样把 Prometheus 和 Grafana 都装上。

[**用 Grafana 收集 DHCP 作用域数据**](https://litefoote.com/2018/08/16/collecting-dhcp-scope-data-with-grafana/)：Eric 写了一个 Python 脚本，帮他收集各组 DHCP 作用域的聚合数据，以及他的网络用户正在发生什么变化。这样他能统计每个地址段里空闲和已用的 IP 数量，并在 Grafana 里画成图。

[**我是如何托管这个博客、CI 和工具链的**](https://dizzy.zone/2018/08/15/How-I-host-this-blog-CI-and-tooling/)：Vik 是一位在意预算的博主兼开发者。这篇文章盘点了他的博客所用的基础设施，以及他如何把成本压在 $8.53/月。

[**Graphite + Grafana：让指标监控变简单**](https://dzone.com/articles/graphite-grafana-metrics-monitoring-made-easy)：这是「让指标监控变简单」系列的第一篇，带你从零起一套 Graphite/Grafana 栈。你会了解 Graphite、Grafana 各自的组件，以及怎样把一切装好——下一篇才会深入真正的监控。

[**用 Grafana、InfluxDB 和 Collectd 做系统监控**](https://medium.com/@cristianpb/system-monitoring-with-grafana-influxdb-et-collectd-7827969e1fe)：了解一套响应式 dashboard 系统由哪些组件构成，以及如何用 Docker 轻松部署它。

#### 我们在招人！

Grafana Labs 又开放了新职位！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！

查看我们的开放职位。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**2018 Sensu Summit | 俄勒冈州波特兰 - 2018 年 8 月 22–23 日**

Brian Gann：Grafana 的 Sensu 插件 —— Brian 将在 8 月 22 日演示新的 Sensu Grafana 插件，并在 23 日做一场 30 分钟的 Grafana 教程！

我们很自豪赞助今年的 Sensu Summit！来夏日的波特兰，向监控领域最敏锐的运维工程师们学一手！

**Meetup Workshop：用 Prometheus 和 Grafana 做监控 | 北爱尔兰贝尔法斯特 - 2018 年 9 月 18 日**

如果你就在贝尔法斯特，或者九月会过去，这个 meetup 很值得参加。话题包括：架构、Prometheus、Alertmanager、Pushgateway、Telegraf、JMX exporter、Grafana 等等！

**CloudNative London 2018 | 英国伦敦 - 2018 年 9 月 26–28 日**

Tom Wilkie：用 Prometheus 监控 Kubernetes —— Tom 会梳理一套能真正工作的 Prometheus-on-Kubernetes 监控系统的所有活动部件，包括 kube-state-metrics、node-exporter、cAdvisor 和 Grafana。你会了解搭起可用环境的几种路径：手工方式、使用 CoreOS 的 Prometheus Operator，或使用 Prometheus Ksonnet Mixin。

Tom 还会分享一些把 Prometheus 监控压榨到极致的小技巧，包括常见坑，以及到底应该对什么告警。

**All Things Open 2018 | 北卡罗来纳州罗利 - 2018 年 10 月 21–23 日**

Tom Wilkie：RED 方法——如何为你的服务做插桩 —— RED 方法定义了架构中每个微服务都该测量的三个关键指标；它受 Brendan Gregg 的 USE 方法启发，给开发者一套可复用、可重复的插桩与建 dashboard 模板。

在这场演讲里我们会讨论应用插桩的几种模式、各自适用与不适用的场景，以及如何用 Prometheus 实现。我们会覆盖 Google 的 Four Golden Signals、RED 方法、USE 方法和 Dye Testing。也会讨论为什么一致性是降低认知负荷的重要手段。最后会讲这些方法的局限，以及能怎么弥补。

**OSMC 2018 | 德国纽伦堡 - 2018 年 11 月 5–8 日**

David Kaltschmidt：日志即将来到 Grafana —— Grafana 是一个开源 dashboard 平台，专注把时间序列数据画成漂亮的图。现在我们正在加入在 Grafana 内直接查看日志的能力。支持日志聚合让 Grafana 成为更好的故障响应工具：先用指标图把问题范围圈出来，然后无缝切过去查看和搜索相关日志，从而更好地理解问题发生时软件在做什么。演讲主体会展示如何部署支撑这套完整体验的各个部件。此外我还会展示 Grafana 在创建 dashboard 和维护其配置方面的最新特性。最后 10–15 分钟留给 Q&A。

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 今日图表——我们某个控制面的 Pod 间网络延迟 95 分位热力图，y 轴取 log2（最小 0s，最大 1s）。数据来自 https://t.co/ViRlSiAW2l，图好看靠 @grafana —— SALISBURY HEAVY INDUSTRIES (@salisbury_joe) 2018 年 8 月 16 日

我喜欢一张好的热力图。如果你搞清楚了那个超高延迟是从哪来的，告诉我们。

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_57&pg=timeshiftgrafanabuzz-1w-issue-57&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_57&pg=timeshiftgrafanabuzz-1w-issue-57&plcmt=in-text)。

## 总结

- 5.2.2 是给 5.2.x 收尾的补丁版：修复集中在 Prometheus 查询渲染与 SQL 数据源连接管理上，功能面没有任何变化，升级风险低。
- 连接泄漏（#12636 #9827）是这期里唯一会随时间恶化的缺陷——它不报错，只是连接池慢慢见底，表现为几周后数据源开始超时，排查时很容易被误判成数据库问题。
- Explore UI 的意义在于把「写查询 → 提交 → 看图 → 改查询」的往返压缩到一屏内，这也是后来 Grafana 把 Explore 当作独立入口、并逐步接入 Loki/Tempo 的起点。
- 周报的活动段落可以当成 2018 年监控生态的切片读：Sensu、Prometheus、OSMC 同台，Ksonnet 当时还是被官方推荐的部署路径之一（一年后就被淘汰）。
- 读这类周报要注意区分成熟度：博客圈里的内容既有已发布的功能，也有刚刚提交的 PR，两者在文中并排出现。

