# timeShift（GrafanaBuzz，周报）第 54 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 54
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-54/
> 发布日期：2018-07-28

---

## 核心要点

- Grafana 5.2.2 是一次纯 bug 修复版：修掉 Prometheus 对齐查询下的柱宽异常（#12379）、切换变量时 dashboard 链接不更新（#12506）、Postgres/MySQL/MSSQL 连接泄漏（#12636、#9827）、外部插件加载失败（#12551）、嵌入式面板多余滚动条（#12589）与 `$__interval_ms` 查询报错（#12533）。
- 同周上线 Grafana Flux 插件，配合 InfluxData 新查询引擎 Flux，InfluxDB 用户可以开始走 InfluxQL 之外的第二条查询路径。
- 博客圈六篇里有三篇是「Grafana + 温度/天气数据」：openweathermap API、树莓派 DHT22 + InfluxDB，说明 Grafana 已经溢出运维场景，被当成通用时序数据前端在用。
- 插件侧本周只有一条更新：OpenNMS Helm App 2.0.0 新增 flow 数据源与查询超时配置，并开始要求 Grafana 5.x。
- 活动清单三场：PromCon 2018（慕尼黑）、2018 Sensu Summit（波特兰）、CloudNative London 2018（伦敦）。

## 导读

这是 timeShift 周报第 54 期。本周没有新功能发布，5.2.2 是集中清账的修复版，六条修复里 SQL 连接泄漏和外部插件加载失败这两条会真实影响生产实例，值得先看。博客圈部分呈现出 2018 年年中一个有意思的走向：一半的第三方文章在拿 Grafana 画天气和传感器数据，而不是服务器指标。读完你可以判断 5.2.2 是否值得立刻升级、Flux 插件是否该试，以及了解接下来两个月 Grafana 团队会在哪些会议上讲什么。

---

### 欢迎回到 TimeShift

本周的大新闻是 Grafana v5.2.2 发布，修复了 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-54&plcmt=in-text) 图表、dashboard 链接、外部插件加载、SQL 连接泄漏等问题。另外，也请看看我们新的 Grafana Flux 插件，以及用 Grafana 加 openweathermap API 监控温度与天气预报的玩法。

有想在后续 TimeShift 里推荐的文章？[联系我们](mailto:hello@grafana.com)。

#### 最新稳定版：Grafana 5.2.2

```
    Bug Fixes

        Prometheus: Fix graph panel bar width issue in aligned prometheus queries #12379
        Dashboard: Dashboard links not updated when changing variables #12506
        Postgres/MySQL/MSSQL: Fix connection leak #12636 #9827
        Plugins: Fix loading of external plugins #12551
        Dashboard: Remove unwanted scrollbars in embedded panels #12589
        Prometheus: Prevent error using $__interval_ms in query #12533, thx @mtanda

        See everything new in Grafana v5.2.2.

    Download Grafana 5.2.2 Now
```

#### 博客圈精选

[**新的 Influx 查询引擎是怎么设计的——以及如何在 Grafana 里用它**](https://grafana.com/blog/2018/07/26/how-the-new-influx-query-engine-was-designedand-how-to-use-it-with-grafana/?utm_source=blog&utm_campaign=timeshift_54&pg=timeshiftgrafanabuzz-1w-issue-54&plcmt=in-text)：从 GrafanaCon EU 的回顾里了解 InfluxData 新函数式查询引擎 Flux 的设计，并试试 Grafana 新的 Flux 插件，今天就能开始用！

[**如何采集 Docker daemon 指标**](https://ops.tips/gists/how-to-collect-docker-daemon-metrics/)：Docker 自带原生 Prometheus 集成——Docker daemon 能生成关于自身的指标并让你去抓取。看看在 Linux 与 macOS 上如何收集 Docker daemon 指标。

[**Grafana + Prometheus = 很棒**](https://www.olivercoding.com/2018-07-24-grafana/)：一步步带你搭建和配置 Prometheus/Grafana 技术栈，附几个示例查询，帮你做出第一个 dashboard。

[**用 Grafana 玩转天气 API**](https://gonzalo123.com/2018/07/23/playing-with-grafana-and-weather-apis/)：Gonzalo 拿到一个 [Beewi](http://www.bee-wi.com/produits/capteurs/capteur-de-temperature/) 温度传感器之后，想用 Grafana 可视化 [openweathermap](https://openweathermap.org/) API 的数据。这篇文章展示了如何采集数据，并在一个 Grafana dashboard 里可视化温度、紫外线指数、当前天气状况与预报。

[**用树莓派 3、DHT22 传感器、InfluxDB 与 Grafana 监控温湿度**](https://www.definit.co.uk/2018/07/monitoring-temperature-and-humidity-with-a-raspberry-pi-3-dht22-sensor-influxdb-and-grafana/)：第二篇与天气相关的文章。Sam 需要跟踪车库的温度，理由非常重要——酿啤酒。他分享了自己的设备、配置、脚本，以及后续打算怎么改进这套装置。

[**ServiceNow table API 与 Grafana 的集成**](https://funinit.wordpress.com/2018/07/20/integration-for-servicenow-table-api-and-grafana/)：这是[把 ServiceNow 集成进 Grafana](https://funinit.wordpress.com/2018/02/20/simple-integration-of-servicenow-and-grafana/) 那篇文章的后续，介绍了重写后的 snow-grafana-proxy 插件，以及新的配置选项、参数与命令行选项。

#### Grafana 插件

OpenNMS 本周更新了他们的 Helm app。取决于你的 Grafana 安装方式，更新插件有两种办法——自建 Grafana 用 grafana-cli 工具，Hosted Grafana 一键更新。

```
            UPDATED PLUGIN

            OpenNMS Helm App - Version 2.0.0 has been released. It includes a new datasource for querying flow data from OpenNMS and requires Grafana 5.x or greater.

            Other new features are:

            Support for "fallback" attributes to the performance datasource.
            The ability to configure query timeouts for all of the datasources in the OpenNMS helm plugin.

            Install
```

> 💡 **译注**：5.2.2 六条修复里，「SQL 连接泄漏」（#12636、#9827）和「外部插件加载失败」（#12551）是唯二会真正伤到生产的两条。连接泄漏意味着 Grafana 对 Postgres/MySQL/MSSQL 的连接会只增不减，跑久了把数据库连接池吃干净，表现是「dashboard 用着用着就全部超时、重启就好」——这类问题最难归因，因为故障现象离根因很远。外部插件加载失败则常见于从 4.x 升到 5.x 的实例：插件签名校验与加载路径在 5.x 变了，升级后「插件列表里还在、图却渲染不出来」多半就是这条。

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 上周四我写了一套自定义数据流栈做 POC，用 @grafana 可视化输出。结果周末下班前忘了关掉它。这就是这段时间 ISS 走过的轨迹：pic.twitter.com/qy6UqAzXAb —— Drew Furgiuele (@Pittfurg) 2018 年 7 月 23 日

太棒了！谢谢分享。

#### 我们在招人！

我们为 Grafana Labs 新增了开放职位！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！

查看我们的开放职位。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**PromCon 2018 | 德国慕尼黑 - 2018 年 8 月 9–10 日**

- **Tom Wilkie：Prometheus Monitoring Mixins——用 Jsonnet 把 dashboard、告警与 exporter 打包在一起** —— Prometheus 提供了强大的开源监控与告警能力，但这份能力伴随很高的自由度，导致预配置好的监控「软件包」很难构建。与此同时，一种共识正在形成：某个软件包的开发者最适合运维这个软件，或者至少最适合构建基础的监控配置。

  在这场演讲里我们介绍一种用 Jsonnet（Google 出的一种配置语言）打包与部署「Monitoring Mixins」的技术——dashboard、告警定义与 exporter 的可扩展、可定制的组合。这项技术让开源项目的开发者可以把最佳实践的监控配置与代码一起发布，用户则可以直接消费、定制并保持更新。我们会给出 Kubernetes 以及其他服务（Consul、Vault、Cassandra）的 Mixin 示例。

- **David Kaltschmidt：在 Grafana 里探索你的 Prometheus 数据** —— Grafana 是 Prometheus 事实上的 dashboard 方案。现在设想你收到了一个告警呼叫（page）。Grafana 往往是你事件响应的起点：你看着一个时间序列面板，形成一个假设，然后想再往下钻。我们做了一个全新的区块专门支持这件事——在不破坏已有 dashboard 的前提下，快速迭代 Prometheus 查询。我会演示新的 Explore UI，以及它如何嵌入你排障与数据探索的工作流。

我们也是 PromCon 2018 晚宴社交活动与 diversity scholarship 的骄傲赞助方。希望在那儿见到你！

**2018 Sensu Summit | 俄勒冈州波特兰 - 2018 年 8 月 22–23 日**

我们很自豪赞助今年的 Sensu Summit！来波特兰过夏天，向监控领域最敏锐的运维工程师们学一手！

**CloudNative London 2018 | 英国伦敦 - 2018 年 9 月 26–28 日**

- **Tom Wilkie：用 Prometheus 监控 Kubernetes** —— 这场演讲里 Tom 会拆解一套可用的 Prometheus-on-Kubernetes 监控系统的所有活动部件，包括 kube-state-metrics、node-exporter、cAdvisor 与 Grafana。你会了解到搭起这套系统的几种方式：手工方式、用 CoreOS 的 Prometheus Operator，或者用 Prometheus Ksonnet Mixin。

  Tom 还会分享一些把小技巧榨干 Prometheus 监控的小贴士，包括常见坑和到底该对什么告警。

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_54&pg=timeshiftgrafanabuzz-1w-issue-54&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_54&pg=timeshiftgrafanabuzz-1w-issue-54&plcmt=in-text)。

## 总结

- 5.2.2 是清账版本，没有新功能。若你的实例跑在 Postgres/MySQL/MSSQL 上且长期不重启，这条连接泄漏修复是升级的唯一充分理由。
- 升级到 5.x 之后插件图渲染异常，优先怀疑外部插件加载路径与签名校验，而不是插件本身坏了。
- Flux 插件与 InfluxDB 新查询引擎是同一件事的两半：插件只是入口，真正换掉的是查询语言与执行模型，迁移前要先确认自己的查询能改写成 Flux。
- 周报里「刚发布的功能」与「刚提交的 PR」经常混排（本期 David 的 Explore UI 就是后者），读的时候要按链接判断成熟度，别把预告当成可用特性。
- 三篇天气/传感器文章说明 Grafana 的用户面在 2018 年已经从运维扩散到创客与 DIY 场景，这也解释了后来「任何时序数据都想接进 Grafana」的产品取向。
