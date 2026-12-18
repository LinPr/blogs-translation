# timeShift（GrafanaBuzz，周报）第 55 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 55
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-55/
> 发布日期：2018-08-04

---

## 核心要点

- GrafanaCon LA 定档 2019 年 2 月 25–26 日（加州洛杉矶），CFP 已开放，两天议程聚焦 Grafana 与开源监控生态。
- 稳定版仍是 Grafana 5.2.2，修复项与上期一致，本周没有新版本发布。
- 官博本周推的就是自家的 RED 方法演讲：面向微服务的 Rate / Errors / Duration 三指标，可与 USE 等方法组合使用。
- 博客圈里最值得读的是 Plaid.com 的案例：用 AWS Kinesis + Prometheus + Alertmanager + Grafana 撑起 9600+ 家金融机构集成的监控，解决的是规模与延迟问题。
- 插件侧只有 Instana Data Source 1.1.0：新增开关以启用 Instana 新的应用模型，从而产出新的实体类型与指标。
- 同周活动：PromCon 2018（慕尼黑）、2018 Sensu Summit（波特兰）、CloudNative London 2018（伦敦）。

## 导读

这是 timeShift 周报第 55 期，内容标准：一个公告、一个稳定版清单、五篇文章、一个插件、三场活动。公告是 GrafanaCon LA 定档并开 CFP，这是本文里唯一面向读者行动的信息。文章部分最有价值的是 Plaid 的案例——9600 家机构的集成不是靠加机器解决的，而是靠 Kinesis 解耦采集与存储。读完你能知道 2019 年初 Grafana 社区活动的时间线，也能从 Plaid 的架构里拿到一个「超大规模集成监控」的参照。

---

### 欢迎回到 TimeShift

本周我们公布了 [GrafanaCon LA](https://www.grafanacon.org/) 的日期，并正式开放了 [CFP](https://www.grafanacon.org/2019/cfp)！虽然我们没法预测天气，但几乎可以确定这次不会有暴风雪了。另外，如果你下周要去慕尼黑参加 [PromCon](http://promcon.io)，记得来打个招呼！

希望你喜欢本周的文章与插件更新汇总。如果你看到某篇文章适合放进后续的 TimeShift，请[联系我们](mailto:hello@grafana.com)。

#### 最新稳定版：Grafana 5.2.2

```
    Bug Fixes

        Prometheus: Fix graph panel bar width issue in aligned Prometheus queries #12379
        Dashboard: Dashboard links not updated when changing variables #12506
        Postgres/MySQL/MSSQL: Fix connection leak #12636 #9827
        Plugins: Fix loading of external plugins #12551
        Dashboard: Remove unwanted scrollbars in embedded panels #12589
        Prometheus: Prevent error using $__interval_ms in query #12533, thx @mtanda

        See everything new in Grafana v5.2.2.

    Download Grafana 5.2.2 Now
```

#### 博客圈精选

[**RED 方法：如何为你的服务做指标埋点**](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?utm_source=blog&utm_campaign=timeshift_55&pg=timeshiftgrafanabuzz-1w-issue-55&plcmt=in-text)：Grafana Labs 自家的 Tom Wilkie 在 GrafanaCon EU 上做了一场精彩的演讲，讲他那套面向微服务的监控哲学「RED 方法」，以及如何把它与其他方法组合使用，从而同时了解用户与机器「开不开心」。

[**Plaid.com 支撑 9600+ 个集成的监控系统**](https://www.infoq.com/news/2018/08/plaid-monitoring-scaling)：[Plaid.com](http://plaid.com) 是一家金融科技公司，与超过 9600 家金融机构做了集成。这篇文章讨论 [Plaid.com](http://Plaid.com) 如何用 AWS Kinesis、Prometheus、Alertmanager 与 Grafana 解决可扩展性与延迟方面的挑战，以监控他们数量庞大的集成。

[**如何用 Grafana 与 Prometheus 监控 Ubuntu 服务器**](https://oastic.com/how-to-monitor-an-ubuntu-server-with-grafana-prometheus/)：这份安装指南能让你很快跑起来，开始监控你的 Linux 服务器。

[**用 ESP8266、Protocol Buffers、Grafana、Go 与 Kubernetes 做高效 IoT**](https://medium.com/@vladimirvivien/efficient-iot-with-the-esp8266-protocol-buffers-grafana-go-and-kubernetes-a2ae214dbd29)：数据的高效存储与序列化，会对 IoT 设备的电池寿命与性能产生很大影响。这篇文章讨论如何用 Protocol Buffers 为 IoT 设备做高效的二进制编码，以及如何把数据送进 TSDB、再画到 Grafana dashboard 上。

[**搭建 Homelab Dashboard：第 6 部分，Grafana 入门**](https://www.epmmarshall.com/grafana-homelab-dashboard/)：Homelab dashboard 系列的第 6 部分带我们安装和配置 Grafana，并做出第一个 dashboard。你可能需要从[第 1 部分](https://www.epmmarshall.com/homelab-dashboard-01/)读起，先跟上进度。

**GrafanaCon LA — CFP 现已开放！** 2019 年 2 月 25–26 日来加州洛杉矶，和我们一起度过两天聚焦 Grafana 与开源监控生态的演讲。今天就提交你的 CFP。

#### Grafana 插件更新

本周 Instana 更新了他们的插件，增加了额外功能。更新 Instana（或任何）插件有两种简单办法——自建 Grafana 用 grafana-cli 工具，Hosted Grafana 在 [grafana.com](https://grafana.com/?pg=timeshiftgrafanabuzz-1w-issue-55&plcmt=in-text) 上一键更新。

```
            UPDATED PLUGIN

            Instana Data Source - Version 1.1.0 has been released which adds a configuration that lets users enable the new Instana application model, yielding new/additional entity types and metrics.

            Install
```

> 💡 **译注**：Instana 这条更新看着是「加了个开关」，实际影响的是数据模型。APM 厂商的「应用模型」决定了后端怎样把零散的 host、process、service 聚合成一棵服务树，一旦换了模型，同一个插件采回来的实体类型、指标名、以及它们之间的父子关系都会变——所以它被做成配置项而不是默认行为：老用户的 dashboard 与告警规则是按旧实体类型写的，强行切换会让查询直接查不到数据。这类「模型迁移放在开关后面」的做法值得记住，升级任何 APM 插件时都要先确认默认值是哪一边。

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 热到必须给 @grafana 里的某个 dashboard 设一条来跟进 #Grafana #HeatWave pic.twitter.com/8EaDnaxMVZ —— João Trigo Soares (@suvl) 2018 年 8 月 2 日

呃……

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

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_55&pg=timeshiftgrafanabuzz-1w-issue-55&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_55&pg=timeshiftgrafanabuzz-1w-issue-55&plcmt=in-text)。

## 总结

- 本期唯一的可执行信息是 GrafanaCon LA 的日期与 CFP 截止窗口：2019 年 2 月 25–26 日开会，想在会上讲就趁 2018 年下半年提交。
- 三条产品线没有变化，稳定版仍是 5.2.2，说明这是一个周报「无新版本」的常态周——遇到这种周可以直接跳过版本段。
- Plaid 案例值得深读：9600+ 集成的监控不是靠堆 Prometheus 实例解决的，而是先用 Kinesis 卸载采集端的写入压力，再让 Prometheus 只面对归一化后的时序数据。
- Instana 插件把新应用模型放在配置开关后面，是插件升级影响面被低估的典型例子：插件升了但数据模型没跟着对齐，dashboard 会静默查空。
- 读周报时的实用习惯：作者推荐的「自家文章」与外部文章含金量差别很大，前者往往是产品叙事的延伸，后者才有第三方踩坑细节。
