# timeShift(GrafanaBuzz, 1w) 第 25 期：Grafana 加入 CNCF、4.6.2 修复与 OpenNMS Helm App

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 25
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-25/
> 发布日期：2017-12-09

---

## 核心要点

- Grafana Labs 以 Silver 会员身份加入 CNCF，同期在 Austin 的 KubeCon + CloudNativeCon North America 2017 上做赞助商，Grafana 出现在多场演讲的演示里。
- Grafana 4.6.2 发布，五项修复里最要紧的是 Prometheus 告警的 bug（#9777）——用 Prometheus 做告警的人必须升级。
- 新插件 OpenNMS Helm App 取代旧的 OpenNMS 数据源，把故障管理（FM）与性能管理（PM）数据放进同一个应用，旧数据源就此废弃。
- 其余四个插件更新：PNP 数据源修模板查询解析、Vonage Status Panel 把「Show Always」拆成 Display Alias / Display Value 并支持圆角、Google Calendar 到 1.0.4、Carpet Plot 修 IE 11 并支持自定义颜色。
- 五篇外部社区文章里，最有参考价值的是 Wikimedia 用 Grafana 4 的告警做 Web 性能回归检测——RUM 与 synthetic 两路数据合到一套告警规则上。
- GrafanaCon EU 定档 2018 年 3 月 1–2 日阿姆斯特丹，日程即将公布；FOSDEM 的 Cloud and Monitoring Devroom 由 Carl Bergquist 主持。

## 导读

这一期的主线不是某个功能，而是「位置」：Grafana Labs 在 KubeCon 上宣布成为 CNCF Silver 会员，等于把自己正式放进云原生生态的组织版图里。产品侧只有一次补丁发布，4.6.2 的五条修复基本都是回归与构建层面，其中 Prometheus 告警那条是真正需要动手升级的。插件侧的结构性变化更值得注意——OpenNMS 从 datasource 插件迁成 App 插件，这个形态变化后来成了 Grafana 生态里「带界面的数据源」的标准做法。读完你能知道 4.6.2 里哪一条必须升、OpenNMS 用户为什么要换插件，以及 2017 年底 Grafana 在社区里被用来解决什么类型的问题。

---

## 欢迎来到 timeShift

本周，我们几位同事和 4000 位好朋友一起，跑到寒冷的德州 Austin 参加了 KubeCon + CloudNativeCon North America 2017。我们看了不少精彩的演讲，也很高兴看到 Grafana 出现在其中一些演示里。我们同时是大会的赞助商，发了一堆周边（有几条定制的 Grafana 围巾是我们连夜寄过去的，正好赶上周四下雪）。

我们还宣布了一件大事：Grafana Labs 已加入 Cloud Native Computing Foundation，成为 Silver 会员！我们很期待把在时间序列数据可视化和开源软件上的经验，带到 CNCF 社区里。

## 最新版本

Grafana 4.6.2 已可用，包含若干 bug 修复：

- **Prometheus**：修复 Grafana 中新增的 [Prometheus](https://grafana.com/oss/prometheus/) 告警的 bug。如果你用 Prometheus 做告警，务必下载这个版本。细节见 issue #9777。
- **Color picker**：用文本框输入或粘贴颜色字符串之后出现的 bug（#9769）。
- **Cloudwatch**：改用 golang 1.9.2 构建（#9667，感谢 @mtanda）。
- **Heatmap**：修复「time series buckets」模式的 tooltip（#9332）。
- **InfluxDB**：修复 WHERE 子句里使用 `>` 或 `<` 运算符时的查询编辑器问题（#9871）。

**立即下载 Grafana 4.6.2**

> 💡 **译注**：为什么一条告警相关的修复值得被单独点名「必须升级」？因为告警是少数「坏了你也不会立刻知道」的功能：查询写错你会看到一块空白面板，但告警出问题只表现为该响的时候没响、或不该响的时候一直响，而这两种情况都要等到真出事才暴露。release note 里那句 "new Prometheus alerts" 指的是新近加入的 Prometheus 告警路径，所以只要你在 Grafana 里用 Prometheus 数据源配过告警，这条修复的优先级就不该按「只是个小版本」来排，而该按「你当前告警的可信度」来排。

## 来自博客圈

[**Grafana Labs 加入 CNCF**](https://grafana.com/about/press/cncf-announcement?utm_source=blog&utm_campaign=timeshift_25&pg=timeshiftgrafanabuzz-1w-issue-25&plcmt=in-text)：Grafana Labs 正式加入 Cloud Native Computing Foundation（CNCF）。我们期待与 CNCF 社区一起推动 metrics 的民主化，帮助统一那些传统上彼此割裂的信息。

[**自动化 Web 性能回归告警**](https://calendar.perfplanet.com/2017/automating-web-performance-regression-alerts/)：Peter 和他的团队需要一种更快、更省事的方式，来发现 Wikimedia Foundation 的 Web 性能回归。Grafana 4 的告警功能正好是他们要的。这篇文章讲了他们为 RUM 和 synthetic 测试搭告警的全过程，也分享了 dashboard 上最终配好的那些告警。

[**如何在 Ubuntu 17.10 上安装 Grafana**](http://www.techsupportpk.com/2017/12/how-to-install-grafana-on-ubuntu-1710.html)：从标题就能猜到，这篇文章带你在这版最新的 Ubuntu（或更早版本）上安装并配置 Grafana。它还讲了如何用 [Grafana CLI](https://grafana.com/docs/administration/cli/?pg=timeshiftgrafanabuzz-1w-issue-25&plcmt=in-text#grafana-cli?utm_source=blog&utm_campaign=timeshift_25) 工具安装插件。

[**Prometheus：带上 Alertmanager、cAdvisor 和 Grafana 启动服务端**](https://rtfm.co.ua/prometheus-zapusk-servera-s-alertmanager-cadvisor-i-grafana/)：一份详细的分步教程，教你怎么用 cAdvisor、Prometheus 和 Grafana 从零开始监控 Docker。

[**用 Prometheus 和 Payara 监控 Java EE 服务器**](https://www.youtube.com/watch?v=Pww-8WxsXJA)：这段 screencast 里，Adam 用 [firehose](https://github.com/adamBien/firehose)（一个面向 Prometheus 的 Java EE 7+ 指标网关）把 JSON 输出转成 Prometheus 统计量，再到 Grafana 里可视化。

[**用 InfluxDB 和 Grafana 监控 Spark Streaming**](https://www.linkedin.com/pulse/monitoring-spark-streaming-influxdb-grafana-christian-g%C3%BCgi/)：这篇文章聚焦在规模化场景下，如何用 InfluxDB 和 Grafana 监控 Apache Spark Streaming 应用。

> 💡 **译注**：把这两条放在一起看能读出 2017 年的一个分界：RUM（真实用户监控）的数据是「用户实际经历了什么」，synthetic（合成监控）的数据是「在受控条件下应该经历什么」，两者粒度、噪声、采集成本完全不同。Wikimedia 的做法是把它们都变成普通时间序列，让告警规则只比较「当前窗口 vs 基线窗口」——阈值逻辑不需要知道数据来自哪一路。这个抽象的代价是要自己定义清楚基线（同比？环比？分位数？），收益是同一套告警基础设施能同时覆盖两类信号。

## GrafanaCon EU，2018 年 3 月 1–2 日

我们正在联系每一位给 GrafanaCon 提交演讲的人，很快会在 grafanacon.org 上公布最终日程。

2018 年 3 月 1–2 日来阿姆斯特丹，两天议程围绕 Grafana 以及它周边整个监控生态：Graphite、Prometheus、InfluxData、Elasticsearch、Kubernetes 等等。

**立即购票**

## Grafana 插件

这周有大量插件更新，还多了一个全新的 OpenNMS Helm App 插件！在自建 Grafana 里安装或更新插件请用 `grafana-cli` 工具，Hosted Grafana 上一键即可。

### 新插件

**OpenNMS Helm App** —— 新的 OpenNMS Helm App 插件取代了旧的 OpenNMS 数据源。Helm 让用户可以同时使用 OpenNMS® Horizon™ 和/或 OpenNMS® Meridian™ 的故障管理（FM）与性能管理（PM）数据，搭建灵活的面板。旧的数据源现已废弃。

**立即安装**

> 💡 **译注**：从 datasource 插件迁到 App 插件，变的不是取数能力，而是「交付物」。datasource 插件只提供一条查询通道，用户装上之后还得自己找 dashboard、自己拼 FM 与 PM 两套查询；App 插件是一个带页面的容器，装完就能带上预置 dashboard、数据源与配置项一起就位。对插件作者来说这意味着一件事：一旦把「怎么用」也做进产品里，就要对版本兼容性负更多责任——旧 datasource 被标为 deprecated，本质上就是这个责任转移的公告。

### 更新的插件

**PNP 数据源** —— 这个数据源插件（通过 PNP4Nagios 读取 RRD 文件）收到一次很小但很重要的更新，修复了模板查询的解析问题。

**Vonage Status Panel** —— 最新版 Status Panel 带来一批小修复与改动，其中几项增强是：

- 阈值设置：移除了 Show Always 选项，替换为两个选项：
  - Display Alias：选择何时显示指标别名。
  - Display Value：选择何时显示指标值。
- warning / critical / disabled 三种状态下的文本格式配置（粗体 / 斜体）。
- 面板圆角半径选项。现在可以把面板改成圆角。

**Google Calendar 插件** —— 这个小更新请务必装到 1.0.4 版本。

**Carpet Plot Panel** —— Carpet Plot 面板修了 IE 11 下的问题，并新增自定义颜色选择。

## 即将举行的活动

写代码之余，我们喜欢演讲、赞助和参加各种会议与 meetup。我们也很乐意提到世界各地其他与 Grafana 相关的活动。如果你正在办这样的活动，告诉我们，我们会列在这里。

- **Docker Meetup @ Tuenti | 西班牙马德里 —— 2017 年 12 月 12 日**：Javier Provecho：Intro to Metrics with Swarm, Prometheus and Grafana。讲怎么为微服务获得实时可见性：部署带持久化的 Prometheus 服务器与 Grafana，为各类服务（docker daemon、traefik 代理、postgres）开启 metrics 端点，再采集、可视化并基于这些指标配置告警。
- **Grafana Lyon Meetup n° 2 | 法国里昂 —— 2017 年 12 月 14 日**：聊 Grafana 的最新进展以及自动化相关话题。还有免费啤酒和薯片，那你当然要去。
- **FOSDEM | 比利时布鲁塞尔 —— 2018 年 2 月 3–4 日**：FOSDEM 是一个免费的开发者会议，成千上万名自由与开源软件的开发者聚在一起分享想法与技术。Carl Bergquist 负责 Cloud and Monitoring Devroom，我们听说提交上来的演讲质量很不错。无需注册，欢迎所有人。

## 本周推文

我们每周都会翻一遍 Twitter，找一个有意思、好看的 dashboard 展示出来！#monitoringLove

> On stage for the #KubeCon keynote @kelseyhightower demos the developer workflow, ft @grafana pic.twitter.com/nYijs5mzGI
>
> —— Claire Giordano (@clairegiordano) 2017 年 12 月 7 日

本周在 KubeCon + CloudNativeCon 上看到我们的 dashboard 被放大到那么大，真的很激动。谢谢你拍下这张照片并分享出来！

## Grafana Labs 正在招人！

我们热爱开源软件，也乐于迎接复杂挑战、去构建未来。我们的代码来自世界各地，我们也喜欢和社区一起工作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

**查看我们的开放职位**

## 我们做得怎么样？

很难相信这已经是 timeShift 的第 25 期了！写这些周报我很开心，但也想听听你的看法。在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_25&pg=timeshiftgrafanabuzz-1w-issue-25&plcmt=in-text)发帖。发现了我没收进来的文章？发给我。帮我们把 timeShift 做得更好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_25&pg=timeshiftgrafanabuzz-1w-issue-25&plcmt=in-text)。

---

## 总结

- **4.6.2 是「按告警可信度决定优先级」的典型补丁**：五条修复里只有 Prometheus 告警那条会让人做出错误判断，其余是显示与构建层面的回归——升级理由要按「会不会误导」而不是「改了几行」来排。
- **加入 CNCF 是组织动作，不是产品动作**：Silver 会员身份不会改变你手上的 Grafana 二进制，但它决定了 Grafana Labs 后续在云原生标准（如 OpenTelemetry、Prometheus 生态）里的参与方式。
- **App 插件取代 datasource 插件是生态演进的信号**：交付物从「一条查询通道」变成「带界面的应用」，用户省事了，插件作者则要承担版本兼容的长期成本。
- **两种监控数据的合并靠「都变成时间序列」**：RUM 与 synthetic 能共用一套 Grafana 告警，前提是先把「基线窗口」定义清楚，否则告警只会变成噪声。
- 一句话：这一周最该记住的不是某个新功能，而是一个位置变化——Grafana 从「一个可视化工具」往「云原生监控生态里的组织成员」挪了一步。
