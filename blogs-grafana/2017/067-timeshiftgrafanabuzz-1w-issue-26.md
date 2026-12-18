# timeShift(GrafanaBuzz, 1w) 第 26 期：Grafana v5.0 合入 master、4.6.3 与 DeviceHive 插件

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 26
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-26/
> 发布日期：2017-12-16

---

## 核心要点

- **Grafana v5.0 已合入 master 分支并进入 nightly 构建**，这是本周唯一的大事，官方明确开始征集社区对新特性的反馈（好的坏的都要）。
- v5.0 的改动集中在五处：新的**网格布局引擎**（搭建更复杂的面板排版）、**Dashboard 文件夹与权限**、**用户团队（User Teams）**、重做的 Dashboard 设置页交互、以及整体页面设计与导航。
- 稳定版仍是 **Grafana 4.6.3**，四条修复里值得注意的两条是：启用 gzip 后 Gravatar 头像失效（#5952），以及使用 `OR` 运算符时所有条件都为 false 却仍被判定为 firing 告警（#93183）。
- 插件侧新增 **DeviceHive 数据源插件**（IoT 平台，可把设备的实时命令与通知画到面板上）；**Kubernetes App** 同步更新，自带 Cluster / Node / Pod-Container / Deployment 四张面板，并通过 Intel Snap 采集器收集群健康指标。
- 社区侧七篇文章覆盖 MySQL、Docker/cAdvisor、Magento、Icinga2、sitespeed、阿里云 ECS 上的 Zabbix，以及用 annotation + Prometheus 标记测试结果——基本把 2017 年底「拿 Grafana 做什么」的版图铺全了。

## 导读

这是一期典型的年终前周报：产品线只发生了一件事——Grafana v5.0 合入 master，官方放出一段演示视频并列出五个重点改动方向；但要真正用上它还得等 nightly 构建，生产环境仍应停在 4.6.3。所以这一期的信息价值主要落在两处：一是 v5.0 的方向预告（布局引擎、文件夹权限、团队），它们决定了之后一年 Grafana 在多租户和权限模型上的形态；二是四条 4.6.3 的修复项，其中告警 `OR` 逻辑的误判属于会直接影响值班判断的缺陷。其余是固定栏目：七篇社区文章、DeviceHive 与 Kubernetes App 两个插件动静、GrafanaCon EU 的讲者补充，以及一条展台海报的推文。读完你会知道该不该升 4.6.3、v5.0 大概会带来什么，以及这一周社区又拿 Grafana 拼出了哪些场景。

---

## 欢迎回到 TimeShift

本周的大新闻：**Grafana v5.0 已经合入 master 分支，并且可以在 nightly 构建里跑起来了**。我们非常兴奋能把这一版交给社区，也期待收到大家对新特性和改进的反馈——说好说坏都欢迎。下面这段视频里可以看到，有几个改动相当大，目标都是改善工作流、团队组织、权限管理和整体使用体验。看视频，然后[自己下载一个 nightly 构建试试](https://grafana.com/grafana/download?pg=timeshiftgrafanabuzz-1w-issue-26&plcmt=in-text)。

v5.0 的重点改动：

- **新的网格布局引擎**：让搭建 dashboard 更容易，并支持更复杂的布局
- **Dashboard 文件夹与权限**
- **用户团队（User Teams）**
- **重做的 Dashboard 设置页交互**
- **改进的页面设计与导航**

顺手可以做的事：下载 nightly 构建、到社区站点反馈、在 GitHub 上提 bug。

> 💡 **译注**：这里说的「合入 master + nightly 可用」不等于发布。Grafana 的稳定版走的是带 tag 的 release 分支，master 上的代码随时可能回退或改动，所以官方只说「试试并反馈」，而同一期的「最新稳定版」栏仍然是 4.6.3。生产环境升级的正确姿势是等 v5.0 的正式 tag，而不是追 nightly。

顺带一提：视频配乐里弹吉他的那位，其实是 Grafana 的作者 Torkel Odegaard。

## 最新稳定版

**Grafana 4.6.3** 已发布，包含若干 bug 修复：

- **Gzip**：修复启用 gzip 后 Gravatar 头像失效的问题 #5952
- **Alert list**：在 dashboard 上添加手动 annotation 之后，告警面板现在仍能显示告警状态变化 #99513
- **Alerting**：修复使用 `OR` 运算符时，所有条件都为 false 却被判定为 firing 的 bug #93183
- **Cloudwatch**：CloudWatch 不再显示指标的默认别名 #101514，感谢 @mtanda

[立即下载 Grafana 4.6.3](https://grafana.com/grafana/download)

## 来自博客圈

[**用 Prometheus 和 Grafana 监控 MySQL**](https://www.youtube.com/watch?v=mTmzPnAj-iE&list=PLeoxx10paaAn_xHJ5wBhnBJyW_d5G7-Bl&index=17)：Julien Pivotto（他也会在 GrafanaCon EU 上演讲）上个月做了一场关于用 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-26&plcmt=in-text) 加 Grafana 监控 MySQL 的分享，讲得很好，slides 也可以看。

[**监控你的 Docker 容器**](https://blog.eleven-labs.com/fr/monitorer-ses-containers-docker/)：`docker stats` 给出的信息通常不足以有效管理容器。这篇文章讨论如何用 cAdvisor、Prometheus 和 Grafana 摸清 Docker 的性能状况。

[**用 Grafana Dashboard 和告警做 Magento 性能监控**](https://firegento.com/blog/2017/12/15/turchen-15-magento-performance-monitoring-with-grafana-dashboards-and-alerts/)：这篇圣诞主题的文章带你走一遍如何监控 Magento 性能、开始搭 dashboard、配置 Slack 告警——按作者的说法，全程可以窝在摇椅里喝着蛋酒完成。

[**Icinga Web2 与 Grafana 协作**](https://funinit.wordpress.com/2017/12/07/icinga-web2-and-grafana-working-together/)：这是「在 Grafana 里展示 Icinga2 服务性能数据」系列的后续。既然已经会在 dashboard 上列出服务清单，下一步自然是加上过滤，让不同团队只看自己负责的那部分服务状态。

[**跟 Peter Hedenskog 一起在 AWS 上搭 sitespeed**](https://youtu.be/1hGqucegbiE)：视频里 Wikimedia 的 Peter Hedenskog 和 Stefan Judis 连线，讲怎么在 AWS 上搭 sitespeed，并做出一个完整可用的 Grafana dashboard——数据源是 Stefan 个人网站在云上跑出来的 Web 性能指标。

[**在阿里云 ECS 上部署 Grafana 访问 Zabbix**](https://youtu.be/1hGqucegbiE)：这篇文章带你走一遍如何在阿里云 ECS 上部署 Grafana、接上 Zabbix，把你网站或应用的性能数据可视化出来。

[**用 Grafana Annotation + Prometheus 汇总测试结果**](https://qiita.com/haeena/items/6576acb1b7772184e0d3)：NTT Communications 的工程师们搞了个 Advent Calendar，每天一篇。12 月 14 日那篇讲的是通过 UI 和 API 使用 Grafana 新的 annotation 功能。

> 💡 **译注**：annotation 是 Grafana 里「把某一时刻的事件画到时间轴上」的机制。它本身不存指标，只存一段带时间戳的文本/标签，面板渲染时以竖线或图标叠在曲线之上。监控场景里它的价值在于**给曲线加上上下文**：一次发布、一次压测、一次数据库主从切换，都能直接在图上标出来，排障时就不用靠回忆去对时间点。

## GrafanaCon EU：新增讲者

GrafanaCon 的讲者名单又更新了，新的讲者和议题标题已经挂到 grafanacon.org 上，剩下几个这周之内补齐。

2018 年 3 月 1–2 日，阿姆斯特丹，两天议程围绕 Grafana 及其周边的监控生态展开：Graphite、Prometheus、InfluxData、Elasticsearch、Kubernetes，以及很多别的主题。

今年的讲者来自 Bloomberg、CERN、Tinder、Red Hat、Prometheus、InfluxData、Fastly、Automattic、Percona 等公司。

[立即购票](https://grafanacon.org)

## Grafana 插件

本周为一个流行的 IoT 平台 **DeviceHive** 上了新插件，另外我们自家的 **Kubernetes App** 也更新了。要在自建（on-prem）Grafana 里安装或更新插件，用 `grafana-cli` 工具；在 Hosted Grafana 上则是一键安装/更新。

**新插件 — DeviceHive**

DeviceHive 是一个 IoT 平台，现在有了数据源插件，意味着你可以把设备上实时的命令和通知可视化出来。

[立即安装](https://grafana.com/plugins/devicehive-datasource)

**更新插件 — Kubernetes App**

Grafana Kubernetes App 用来监控 Kubernetes 集群的性能。它包含四张 dashboard：Cluster、Node、Pod/Container、Deployment；同时还带了部署到集群里采集健康指标的 Intel Snap 采集器。

[更新](https://grafana.com/plugins/grafana-kubernetes-app)

## 即将举行的活动

在两次代码提交之间，我们喜欢去各类会议和 meetup 演讲、赞助和参会。我们也乐于把世界各地与 Grafana 相关的活动列出来。如果你正在办这样的活动，告诉我们，我们会加到这里。

**FOSDEM | 比利时布鲁塞尔 - 2018 年 2 月 3–4 日**：FOSDEM 是一个免费的开发者大会，成千上万名自由与开源软件的开发者聚在一起分享想法与技术。Carl Bergquist 负责 Cloud and Monitoring Devroom，我们听说已经有一些很棒的议题提交了。无需注册，欢迎所有人。

## 本周推文

我们每周都会翻一遍 Twitter，找一个有意思、好看的 dashboard 展示出来！#monitoringLove

来自 @grafana 在 #kubeCon 展位上的一张超有苏联冷战风格的海报。

> If u don't know Grafana, you don't know dashboards — Christopher Hanson (@CloudNativChris) 2017 年 12 月 8 日

好吧好吧——这条推文其实没在展示 dashboard，但有人晒我们的海报系列，实在忍不住要高兴一下。我们正在做第四张海报，准备在 GrafanaCon EU 上揭幕！

## Grafana Labs 正在招人！

我们热爱开源软件，也乐于迎接复杂挑战、去构建未来。我们的代码来自世界各地，我们也喜欢和社区一起工作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

[查看我们的开放职位](https://grafana.com/about/careers/)

## 我们做得怎么样？

告诉我们你怎么看 timeShift。在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_26&pg=timeshiftgrafanabuzz-1w-issue-26&plcmt=in-text)发帖。发现了我漏掉的文章？发给我。帮我们把 timeShift 做得更好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_26&pg=timeshiftgrafanabuzz-1w-issue-26&plcmt=in-text)。

---

## 总结

- **v5.0 是方向，4.6.3 是当下**：master 已合入 v5.0 并出 nightly，但生产环境该升的是 4.6.3；把 nightly 当预研环境，别当发布版本。
- **4.6.3 里最该在意的是告警 `OR` 误判**（#93183）：条件全为 false 却触发 firing，会直接污染值班判断；其余三条（Gravatar、Alert list、CloudWatch 别名）属于显示层问题。
- **v5.0 的三个改动彼此咬合**：网格布局解决「面板画不下」，文件夹/权限和用户团队解决「多人共用一个 Grafana 时谁看到什么」，设置页则是对这两者的操作入口——它们合起来才构成从个人工具到团队平台的转变。
- **Kubernetes App 的定位是「开箱即用」而非「深度」**：四张 dashboard 加 Intel Snap 采集器，覆盖集群、节点、Pod 与 Deployment 四个层级，适合刚接手集群时快速建立观察面，长期仍要按业务补自己的指标。
- **社区用例的共同点是「先有指标、再谈可视化」**：MySQL、cAdvisor、Magento、Icinga2、sitespeed 都是已有采集端，Grafana 只负责最后一层；反过来，如果指标侧没打通，换任何 dashboard 工具都不会有用。
- 一个容易踩的坑：`docker stats` 这类即时命令给的是瞬时值，不做持久化就没有趋势，这也是 cAdvisor + Prometheus 这套组合存在的理由。
