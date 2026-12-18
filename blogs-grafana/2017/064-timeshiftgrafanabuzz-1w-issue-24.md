# timeShift(GrafanaBuzz, 1w) 第 24 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 24
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-24/
> 发布日期：2017-12-02

---

## 核心要点

- **Grafana 4.6.2 仍是本周的当前版本**，内容与上一期一致：Prometheus 告警修复（#9777）之外，其余四条都是体验层修复。
- **ClickHouse 数据源获得一次实质更新**：接入 Ace Editor，其 reformat 功能会自动格式化 SQL；文中同时建议搭配 ClickHouse 侧的 CHProxy 使用。
- **Gnocchi 数据源新增 dynamic aggregations 支持**——聚合方式可以在查询时决定，而不必在每块面板里写死。
- **BT 系列四个面板插件（Trend Box、Status Dot、Peak Report、Alarm Box）同批更新**；Influx Admin Panel 再修六处小问题，并预告下一个版本会带新功能。
- **Thoughtworks Technology Radar 把 Grafana 列为 Prometheus 的首选可视化工具**——这是当年第三方技术选型报告里对 Grafana 定位最直接的一次背书。
- 团队当前的开发重心是 **Grafana v5** 的新功能与增强，同时 GrafanaCon EU 的议程正在定稿。

## 导读

这一期是 2017 年 12 月初的生态切片：主程序停在 4.6.2，所有人的工程时间都投向了 Grafana v5 与 GrafanaCon EU 的议程，所以版本一节几乎是上一期的复述。可读的部分在插件侧——ClickHouse 数据源引入 Ace Editor 之后，长 SQL 在浏览器里第一次有了可读的排版；Gnocchi 补上动态聚合，意味着聚合粒度从面板配置挪到了查询里。社区侧最值得看的是 Thoughtworks Technology Radar 的那条，它解释了为什么一个「只负责画图」的工具会在监控选型里占据位置。读完你会知道这周哪些插件值得升级，以及 2017 年底 Grafana 在产品节奏上处于什么阶段。

---

## 欢迎阅读 TimeShift

很难相信已经到十二月了。在 Grafana Labs，我们最近花了大量时间做 Grafana v5 的新功能与增强，同时也在敲定 [GrafanaCon EU](https://grafanacon.org) 的入选议题。本周我们有一些有意思的文章要分享，还有若干插件更新。请享用！

## 最新版本

Grafana 4.6.2 现已可用，包含一批 bug 修复：

- **Prometheus**：修复了 Grafana 中新增的 [Prometheus](https://grafana.com/oss/prometheus/) 告警的 bug。如果你用 Prometheus 做告警，务必下载这个版本。详情见 issue #9777
- **Color picker**：修复了用文本框输入来修改/粘贴颜色字符串之后的 bug #9769
- **Cloudwatch**：改用 golang 1.9.2 构建 #9667，感谢 @mtanda
- **Heatmap**：修复了「time series buckets」模式下的 tooltip #9332
- **InfluxDB**：修复了在 WHERE 子句中使用 `>` 或 `<` 操作符时查询编辑器的问题 #9871

**立即下载 Grafana 4.6.2**

> 💡 **译注**：这一节与上一期（第 22 期）完全相同，说明 4.6.2 是这两周之间唯一的发布，而团队的主力已经转向 v5。对运维来说这是个信号：4.6 分支进入维护模式，之后只有零星补丁，功能增量要等 v5；如果你的环境依赖 4.6 的某个行为，最好现在就把版本钉住，而不是期待后续小版本会继续演进。

## 来自博客圈

[**在 Red Hat OpenShift 中用 Prometheus 监控 Camel**](http://www.opensourcerers.org/monitoring-camel-prometheus-red-hat-openshift/)：这份深入的分步教程会带你从零构建一个 Apache Camel 应用、把它部署到 Kubernetes 环境、用 Prometheus 采集指标，并在 Grafana 中展示。

[**如何在 DeviceHive 上运行 Grafana**](https://medium.freecodecamp.org/how-to-run-grafana-with-devicehive-b2f57fe998a8)：我们越来越多地看到人们在 IoT 场景里用 Grafana。这篇文章讨论了如何从 IoT 平台 DeviceHive 采集数据，并搭出有用的 dashboard。

[**如何在 Linux 服务器上安装 Grafana**](https://www.howtoforge.com/tutorial/how-to-install-grafana-on-linux-servers/)：标题已经把内容说清了，这份教程带你在 Ubuntu 16.04 和 CentOS 7 上安装 Grafana。安装完成后，还涵盖配置与插件安装。这是一个即将开始的 Grafana 系列的第一篇。

[**用 Grafana 监控你的 AKS 集群**](http://designthecloud.blogspot.co.uk/2017/12/monitoring-your-aks-cluster-with-grafana.html?m=1)：无论应用跑在哪里，了解它的表现都很重要；Kubernetes 也一样。这篇文章聚焦用 Heapster 聚合 Kubernetes 的数据，喂给后端供 Grafana 可视化。

[**CoinStatistics**](https://www.cryptomoney.rocks/dashboard/db/coinstatistics?orgId=2&var-coin=Bitcoin)：随着比特币价格飙升，越来越多的人对加密货币感兴趣。这是一块很酷的 dashboard，包含大量主流加密货币的统计，还带一个计算器，告诉你什么时候买得起那辆兰博基尼。

[**用 OpenNTI 作为 Juniper 设备流式遥测的采集器：第 1 部分**](https://techmocha.blog/2017/06/26/using-opennti-as-a-collector-for-streaming-telemetry-from-juniper-devices-part-1/)：这个系列会作为快速上手指南，帮你跑起来自 Juniper 设备的流式实时遥测数据。第一篇讲一些高层概念与安装，[第 2 部分](https://techmocha.blog/2017/07/21/using-opennti-as-a-collector-for-streaming-telemetry-from-juniper-devices-part-2/)则讲配置项。

[**如何获取指标来做提前告警，从而避免麻烦**](https://dzone.com/articles/how-to-get-metrics-for-alerting-in-advance-and-pre)：如果出了问题从来没人告诉你，性能监控又有什么用？这篇文章给出了一些更主动的做法，用来预防问题、避免事后手忙脚乱地排查。

[**Thoughtworks：Technology Radar**](https://www.thoughtworks.com/radar/tools)：在最新一期的 Technology Radar 的 Tools 部分，我们被点名了——作为 Prometheus 的首选 dashboard 可视化工具！

## GrafanaCon 门票售出很快

GrafanaCon EU 的门票卖得很快，但我们还为你留了一个座位。2018 年 3 月 1–2 日来阿姆斯特丹，两天演讲围绕 Grafana 及周边监控生态，涵盖 Graphite、Prometheus、InfluxData、Elasticsearch、Kubernetes 等。

**立即购票**

## Grafana 插件

本周有几个插件更新值得一说。作者们会定期改进插件、修 bug、提升性能，所以保持插件更新很重要。我们把更新做得很简单：自建 Grafana 用 `grafana-cli` 工具，用 Hosted Grafana 的话一键即可完成。

### 更新的插件

**Clickhouse Data Source** —— Clickhouse 数据源本周获得了一次较大的更新。它现在支持 Ace Editor，其 reformat 功能可以自动格式化你在查询编辑器里写的 SQL。如果你在用 Clickhouse，也应该看看 CHProxy——详见插件 readme。

**立即更新**

> 💡 **译注**：Ace Editor 带来的 reformat 解决的是一类具体痛点：ClickHouse 的查询往往很长，嵌套子查询、`WITH` 子句、窗口函数叠在一起，手写时为了对齐会反复调空格，改一个字段就得重排一遍。格式化把这个动作自动化了——但它只改变文本形态，不改变语义，也不会替你发现写错的列名。CHProxy 则完全是另一层的组件：它是放在 ClickHouse 前面的 HTTP 代理，负责连接池、按用户限流、把查询路由到不同集群。两者经常一起出现在生产部署里，但 Grafana 插件本身并不包含 CHProxy，能不能用上取决于你的 ClickHouse 侧怎么搭。

![ClickHouse 数据源的查询链路：Ace Editor 只负责浏览器里的编写与格式化，查询经服务端代理发出，CHProxy 是 ClickHouse 侧可选的独立组件。](/images/posts/grafana/064-timeshiftgrafanabuzz-1w-issue-24/01-clickhouse-query-path.svg)

**Influx Admin Panel** —— 这个面板收到了一批小修复。带新功能的版本很快就会到来。

部分变更（细节见 release notes）：

- 修复查询结果总是显示的问题
- 当只有一行时，互换行/列（例如 `SHOW DIAGNOSTICS`）
- 改进自动刷新行为
- 显示 `message` 响应（例如「please use POST」）
- 修复查询时间排序
- 显示 `status` 字段（killed 等）

**立即更新**

**Gnocchi Data Source** —— 最新版本的 Gnocchi 数据源新增了对动态聚合（dynamic aggregations）的支持。

**立即更新**

**BT Plugins** —— 所有 BT 面板插件本周都有更新。

- Trend Box
- Status Dot
- Peak Report
- Alarm Box

## 即将举行的活动

在写代码的间隙，我们喜欢去各种会议和 meetup 演讲、赞助和参会。很快有一些很棒的演讲和活动，希望能在其中一场见到你！

**KubeCon | 德州奥斯汀 - 2017 年 12 月 6–8 日**：我们赞助了 KubeCon 2017！对云原生计算从业者来说，这是必参加的会议。KubeCon + CloudNativeCon 汇聚了以下领域的领先贡献者：

- 云原生应用与计算
- 容器
- 微服务
- 中心化编排处理
- 以及更多

**购票**

**FOSDEM | 比利时布鲁塞尔 - 2018 年 2 月 3–4 日**：FOSDEM 是一个免费的开发者大会，成千上万名自由与开源软件的开发者聚在一起分享想法与技术。Carl Bergquist 负责 Cloud and Monitoring Devroom，我们听说已经有一些很棒的议题提交了。无需注册，欢迎所有人。

## 本周推文

我们每周都会翻一遍 Twitter，找一个有意思、好看的 dashboard 展示出来！#monitoringLove

有那么一分钟我真的担心自己看到了 @grafana

> —— Raj Dutt (@nopzor) 2017 年 11 月 30 日

好险！还好不是——关注有好有坏。

## Grafana Labs 正在招人！

我们热爱开源软件，也乐于迎接复杂挑战、去构建未来。我们的代码来自世界各地，我们也喜欢和社区一起工作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

**查看我们的开放职位**

## 我们做得怎么样？

如果你觉得这些周报有价值，请告诉我们。在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_24&pg=timeshiftgrafanabuzz-1w-issue-24&plcmt=in-text)发帖。发现了我漏掉的文章？发给我。帮我们把 timeShift 做得更好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_24&pg=timeshiftgrafanabuzz-1w-issue-24&plcmt=in-text)。

---

## 总结

- **本周没有主程序发布，只有生态在动**：4.6.2 是唯一版本且已在上一期讲过，4.6 分支从此进入维护状态，功能增量要等 v5。
- **ClickHouse 插件的更新是「可读性」而非「能力」**：Ace Editor 的 reformat 让长 SQL 好读好改，但语法错误与性能问题仍要到 ClickHouse 侧才暴露；CHProxy 是另一个独立组件，别把它当插件的一部分。
- **动态聚合改变了 Gnocchi 面板的写法**：聚合方式从面板配置移进查询，同一份原始数据可以按不同粒度复用，代价是不同面板的口径要靠查询本身保证一致。
- **Influx Admin 的六条修复都在「看得见」上**：`message` 响应与 `status` 字段让失败的查询不再只是空结果——「please use POST」这类提示能直接指出是方法用错了，而不是数据没有。
- **Thoughtworks Radar 的背书说明定位**：Grafana 在 2017 年被当作 Prometheus 的可视化层，而不是监控系统本身；这个分工到今天仍然成立。
- 一句话：这一期是一次「插件维护周」，产品主线安静，插件生态在补细节。
