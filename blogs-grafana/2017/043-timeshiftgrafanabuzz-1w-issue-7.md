# timeShift(GrafanaBuzz, 1w) 第 7 期：Docker 搭栈、加密货币仪表盘与 Elasticsearch 告警

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 7
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-7/
> 发布日期：2017-08-05

---

## 核心要点

- Grafana v4.4.2 可用，本次只有少量改进与 bug 修复，完整改动见社区帖中的 changelog。
- 本期 9 篇社区文章里，「collectd / InfluxDB / Graphite + Grafana」的 Docker 与自建搭栈教程占了大半，家庭自动化（Jeedom、FHEM）也开始被接进 Grafana。
- 新数据源插件 **PRTG Data Source** 上线，可把 Paessler PRTG 的 Status、Message、Active、Tags、Priority 等元数据查进面板，并支持用 annotation 在图上标出传感器状态消息。
- 本周 MVC 是 **lvheyang（Cui Wenzheng）**，他提交的 Elasticsearch Alerting PR 计划随 Grafana 5.0.0 发布。
- 本周推文是 @jorgedlcruz 用 Grafana 监控 Zimbra 的仪表盘；8 月 16 日在 Troy 的 Apprenda HQ 还有一场 Kubernetes 主题 meetup。

## 导读

这是 2017 年 8 月第一周的 timeShift 周报，回答的是「这一周社区里在拿 Grafana 做什么」。答案是：绝大多数人在搭监控栈——把 collectd、InfluxDB、Graphite、Prometheus 用 Docker 组合起来，再接上 Grafana；也有少数人把 Grafana 用到 DevOps 之外，比如盯加密货币账户、盯家里的智能设备。产品侧只有一条小新闻：Grafana v4.4.2 发布，内容基本是 bug 修复；但社区侧有一条大的——有人替 Grafana 补上了长期缺失的 Elasticsearch 告警。读完你能拿到三件事：几条可以直接照着做的搭栈教程、一个新插件、以及「Elasticsearch 告警要等到 5.0.0」这个明确的时间预期。

---

很难相信已经到八月了！这一周值得推荐的文章特别多。看到有这么多数据爱好者想方设法把 Grafana 接到自己数据所在的地方，实在让人兴奋。本期我们覆盖了加密货币可视化、家庭自动化方案，以及若干环境下的安装拆解。慢慢看！

#### Grafana 4.4.2 发布

Grafana v4.4.2 现在可以下载了。本次发布包含少量更新和一些 bug 修复。完整[改动记录（changelog）](https://community.grafana.com/t/release-notes-for-grafana-v4-4-x/1650/2?utm_source=blog&utm_campaign=timeshift_7&pg=timeshiftgrafanabuzz-1w-issue-7&plcmt=in-text)请到我们的社区站点查看。

#### 博客圈

[**用 Prometheus、Grafana 和 Docker 监控 CouchDB**](https://medium.com/@redgeoff/monitoring-couchdb-with-prometheus-grafana-and-docker-4693bc8408f0)：Geoff 把在 Docker 里装好 Prometheus、Alertmanager 与 Grafana、进而对一个 CouchDB 集群做监控和告警的每一步都写了出来。六个步骤，很快就能跑起来。

- [**用 Docker 试一把 InfluxDB 和 Grafana**](https://blog.laputa.io/try-influxdb-and-grafana-by-docker-6b4d50c6a446)：接着 Docker 这个主题，Xiao 把各个部件逐一拆开，讲解了配置项，并给出用 collectd、InfluxDB 和 Grafana 搭一套简单监控栈的 Docker 命令。
- [**安装 Collectd、Graphite 和 Grafana —— 第二部分**](https://mnt-tech.fr/blog/installation-collectd-graphite-grafana-partie-2/)：上一周我们推荐过这个系列聚焦于搭一套完整 Graphite 栈的[第一篇](https://mnt-tech.fr/blog/installation-collectd-graphite-grafana-partie-1/)。这一周讲的是在服务器上安装 Graphite 及其各个组件，以及 Grafana。
- [**Grafana 与家庭自动化**](https://carmagnole.ovh/grafana-et-la-domotique.htm)：家里越来越多的东西变「智能」了，那为什么不监控它们？这篇文章带你从家庭自动化软件 [Jeedom](https://www.jeedom.com/site/fr/) 采集数据、把指标送进 InfluxDB，再在 Grafana 里可视化并告警——这样你就能知道你那台智能烤面包机表现如何了。
- [**三步做出漂亮的加密货币仪表盘**](https://blog.haschek.at/2017/making-an-awesome-dashboard-for-your-crypto.html)：Christian 用三个步骤帮你看住自己的比特币和以太坊投资。他的 PHP 脚本会抓取当前价格、当前余额、收益等信息，并通过 UDP 把数据发给 InfluxDB。他还做好了一份可直接导入的 dashboard，让你能安心回去挖矿。
- [**FHEM #6 —— Grafana 与 InfluxDB**](https://www.frombeyond.de/2017/fhem-6-grafana-und-influxdb/)：关于用 Grafana 监控家庭自动化的文章越来越多。这是系列第六篇，讲如何用 InfluxDB 把 [FHEM](https://fhem.de/) 的数据送进 Grafana。文中还涉及把 Grafana 接到 MariaDB，用上了 Grafana 当时仍处于 alpha 阶段的原生 MySQL 支持。
- [**Node Exporter、Prometheus 与 Grafana 安装概览**](https://fritshoogland.wordpress.com/2017/07/31/installation-overview-of-node_exporter-prometheus-and-grafana/)：想上手 Prometheus？Frits 带你安装 Node Exporter、Prometheus 和 Grafana，并导入第一块仪表盘。
- [**从 Liberty 应用采集指标并显示在 Grafana 中**](https://developer.ibm.com/wasdev/docs/collect-metrics-from-liberty-apps-and-display-in-grafana/)：这篇深度文章讲怎么给自己的 Liberty 应用加自定义指标，以及如何用 collectd、Graphite 和 Grafana 监控这些指标。
- [**Gatling、Graphite、Grafana：让你的应用处于高强度监视之下！**](https://blog.netapsys.fr/gatling-graphite-grafana-votre-application-sous-haute-surveillance/)：David 探索了压测工具 [Gatling](http://gatling.io/)，它能把压测数据写进 Graphite，再交给 Grafana 做可视化与告警。

这些文章看起来主题各异，但拆开之后链路几乎是同一个模子：采集端 → 时序库 → Grafana 查询。本期出现的几种组合如下：

{{< figure src="/images/posts/grafana/043-timeshiftgrafanabuzz-1w-issue-7/01-issue-stack.svg" caption="本期文章的监控栈组合：采集端换无数种，中间的时序库在 InfluxDB / Graphite / Prometheus 之间切换，Grafana 只负责按数据源插件去查询并渲染，不存数据。" >}}

> 💡 **译注**：这三条链路的角色分工值得记一下——collectd 之类的采集端只负责「定时取数并推出去」，InfluxDB / Graphite 负责落盘和按时间范围查询，Grafana 全程不存指标，它只是在收到面板刷新请求时，用对应的数据源插件（InfluxDB、Graphite、Prometheus、MySQL）向时序库发一条查询，再把结果画成图。所以「Grafana 里看不到数据」这件事，九成要先查数据源能不能连通、查询语句对不对，而不是查 Grafana 本身。也正因为 Grafana 与存储解耦，本期这些文章才能把同一块 dashboard 在 InfluxDB、Graphite、Prometheus 之间来回移植。

#### 插件与仪表盘

上一周的 timeShift 塞满了一堆插件更新，还带了两个全新的。这一周插件方面安静了一些，但还是有一个新的数据源插件要公布。自建 Grafana 可以用 grafana-cli 轻松装上这个新插件，Hosted Grafana 上一键即可安装。

**新插件：PRTG Data Source**

这个数据源把 Paessler PRTG 监控系统里的数据可视化出来。插件自带的查询编辑器很好用，可以访问 PRTG 的一系列元数据属性，包括 Status、Message、Active、Tags、Priority 等等。它还支持 annotation，可以在图上显示传感器的状态消息。

**立即安装**

> 💡 **译注**：2017 年的 Grafana 插件机制还很朴素——数据源插件就是一个放在 `plugins/` 目录下的前端 JS 包，`grafana-cli plugins install <id>` 要做的只是下载解包、然后重启 Grafana 让它加载。这也是「Hosted Grafana 一键安装」得以成立的前提：插件不涉及后端编译，装上刷新页面就生效。真正的后端插件要等到 Grafana 7.0 才出现。

#### 本周最有价值贡献者

这一周我们要表彰一位贡献者——他让所有等着在 Grafana 里对 Elasticsearch 做告警的人都要高兴得跳起来！

**lvheyang（Cui Wenzheng）**

lvheyang 提交了一个 Elasticsearch 告警的 PR，工作量想必极大，质量也令人印象深刻。非常感谢你的付出，我们期待在 Grafana 5.0.0 中发布 Elasticsearch 的告警功能。

> 💡 **译注**：Grafana 的告警是按数据源逐个实现的——查询要由后端定时执行、再拿结果去比对阈值，所以每支持一个新数据源，就得在后端补一段查询与序列化逻辑。这也解释了为什么「Elasticsearch 告警」会被社区等这么久：日志型数据源在 Grafana 里一直只能看、不能告警，用户只能自己写 watcher 或用别的手段补上这一环。

#### 本周推文

我们每周都会在 Twitter 上翻找有意思、好看的仪表盘并展示出来！#monitoringLove

@jorgedlcruz，干得漂亮！——一次把一个无聊的数字变好看一点 :) 另外我还在里面瞄到了自己最喜欢的面板之一，Worldmap Panel！

> 玩 pflogsumm 和 mailq 玩上瘾了！我把无聊的数字变成了漂亮的仪表盘。如何用 Grafana 监控 Zimbra，马上就来 [pic.twitter.com/WFNtg7vHNk](http://pic.twitter.com/WFNtg7vHNk)
>
> —— Jorge de la Cruz (@jorgedlcruz) 2017 年 8 月 2 日

#### 即将举行的活动

我们很喜欢看到有人在 meetup 和会议上讲 Grafana。

**2017 年 8 月 16 日（周三）19:30｜Apprenda HQ**

433 River Street, 4th Floor, Troy, NY

**Kubernetes 主题活动！** 有来自 Apprenda 的演示，以及 Kubernetes 在 GitHub 的使用方式：

Steve Wade 是来自伦敦的 Principal Kubernetes Consultant，他会介绍 Kubernetes 生态的基础知识，并概览其核心组件。他还会分享在与 Kubernetes 客户合作中学到的监控与告警最佳实践，并演示如何用 Prometheus、Grafana 和 Slack 来监控、可视化并对 Kubernetes 平台与应用负载做告警。

Aaron Brown 是 GitHub 的 Site Reliability Engineer，他会深入讲解 GitHub 内部是如何使用 Kubernetes 来让软件开发和部署更高效的。

**RSVP**

#### 你觉得怎么样？

请告诉我们做得如何。我们希望这份内容能一直是 Grafana 社区的有价值资源。在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_7&pg=timeshiftgrafanabuzz-1w-issue-7&plcmt=in-text)发帖。帮我们把它做得更好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_7&pg=timeshiftgrafanabuzz-1w-issue-7&plcmt=in-text)。

---

## 总结

- **本期的信息密度在教程而不是产品**：Grafana 4.4.2 只是一次补丁级发布，真正有用的是那 9 篇搭栈文章——它们覆盖了 Docker、collectd、InfluxDB、Graphite、Prometheus、Gatling 这些 2017 年的标准组合。
- **选型的关键是「中间那个时序库」，不是 Grafana**：采集端换成 collectd、Jeedom、FHEM、PHP 脚本都不影响 Grafana 侧的用法，真正决定查询能力和运维成本的是 InfluxDB 还是 Graphite。
- **数据源插件是 Grafana 的扩张方式**：PRTG 插件说明「官方不支持某系统」不再是死路，写一个查询编辑器 + 一层 API 适配，就能让第三方监控系统的元数据（Status、Tags、Priority）直接变成面板上的图。
- **告警能力按数据源逐个补齐**：Elasticsearch 告警要等 Grafana 5.0.0，意味着 4.x 时代把告警押在日志类数据源上是不现实的，得靠 Prometheus / Graphite 那一侧兜底。
- **Grafana 的边界正在往 DevOps 之外扩**：加密货币账户、智能家居这些场景说明它更像一块通用的时序可视化前端，而不是运维专用工具。
- 一句话：这一周社区在做的，是把「采集 → 存储 → 展示」这条流水线用 Docker 变成一条命令的事。
