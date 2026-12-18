# timeShift（GrafanaBuzz，周报）第 81 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 81
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-81/
> 发布日期：2019-03-16

---

## 核心要点

- Grafana v6.0 稳定版已发布，本期对应的小版本是 **v6.0.1**，主体是 14 条 bug 修复，其中安全相关一条：限制对 org admin 与 alerting 页面的访问（#15761）。
- 修复项里最影响日常使用的是 **kiosk 模式 URL 参数**（`&kiosk` / `kiosk=tv` 与 header 的配合，#15765、#15650）和 **dashboard 面板 JSON 的编辑权限校验**（#15805）——后者属于权限模型漏洞，不只是体验问题。
- GrafanaCon LA 的演讲视频几乎全部上线，这是当时获取 v6.0 与 Loki 一手信息最完整的渠道。
- 生态侧三条信号：Linux Foundation 推出 CommunityBridge、Grafana 成为 DigitalOcean Marketplace 首批 1-click App、Oracle 官方博客跟进解读 OCI 数据源插件。
- 即将举行的活动里值得记的两个：3 月 26 日 InfluxData × Grafana 的 DevOps 监控 webinar，以及 5 月 KubeCon EU 上 Tom Wilkie 的 Cortex 与 Loki 三场演讲。

## 导读

这是 timeShift 周报的第 81 期，停更几周后回归。它回答的是「v6.0 稳定版发布后，第一周该关注什么」：一边是 v6.0.1 这一批修补（kiosk 模式、权限校验、LDAP 匿名初始绑定、Stackdriver 分布型指标），一边是 GrafanaCon LA 视频上线带来的学习资源。社区部分基本是 2019 年初 Grafana 生态的横截面——CommunityBridge、DigitalOcean 一键部署、IoT 远程监控、Loki + promtail 的博客监控实践。读完你能看清 v6 落地初期的真实摩擦点在哪里，也能顺手拿到几条当年最实用的接入教程。

---

### 欢迎回到 TimeShift

离开几周后 TimeShift 回来了，有一堆更新要分享。GrafanaCon LA 的[视频与演讲](https://grafanacon.org/2019/videos)几乎全部可用，请去看看并告诉我们你的想法。另外，如果你还没听说——Grafana v6.0 稳定版最近发布了，带来大量新功能与增强。下载最新的 v6.0.1，亮点见下。

看到我们漏掉的文章？[联系我们](mailto:hello@grafana.com)。

**最新稳定版：Grafana v6.0.1**

Bug 修复：

- **Metrics**：修复 `/metrics` 上失效的 usagestats 指标 #15651
- **Dashboard**：修复 kiosk 模式应该在 URL 后追加 `&kiosk` 的问题 #15765
- **Dashboard**：修复 `kiosk=tv` 模式下 autofitpanels 应尊重 header 的问题 #15650
- **Image rendering**：修复带自动刷新的 dashboard 的图片渲染问题 #15818，@torkelo
- **Dashboard**：修复为「只有能编辑 dashboard 的用户才应能更新 panel json」#15805，@marefr
- **LDAP**：修复允许 LDAP 搜索使用匿名初始绑定 #15803，@marefr
- **UX**：修复滚动条初始不可见（仅在手动滚动后可见）的问题 #15798，@torkelo
- **Datasource Admin**：TestData #15793，@hugohaggmark
- **Dashboard**：修复导致滚动被锁定在底部的滚动问题 #15792，@torkelo
- **Explore**：拥有 `viewers_can_edit` 的 Viewer 应能访问 `/explore` #15787，@jschill
- **Security**：修复对 org admin 与 alerting 页面的访问限制 #15761，@marefr
- **Panel Edit**：MinInterval 的修改没有持久化 #15757，@hugohaggmark
- **Teams**：修复获取用户所属 team 时的 bug #15595，@hugohaggmark
- **Stackdriver**：修复分布型指标的 float64 边界问题 #14509
- **Stackdriver**：分布类型下没有可用的 reducer #15179

查看 v6.0 的全部新功能与增强，并**立即下载 Grafana v6.0.1**。

#### 博客圈精选

[**Linux Foundation 推出新平台 CommunityBridge，帮助开源社区持续发展**](https://www.linuxfoundation.org/press-release/2019/03/the-linux-foundation-launches-new-communitybridge-platform-to-help-sustain-open-source-communities/)：Linux Foundation 最近宣布了 CommunityBridge——一个旨在赋能开源开发者以及支持他们的个人与组织的新平台——Grafana Labs 很高兴成为该平台的一部分！

[**Grafana | DigitalOcean Marketplace**](https://marketplace.digitalocean.com/apps/grafana)：Grafana 是新的 DigitalOcean Marketplace 上首批 1-click App 之一。

[**为什么你应该把 Grafana 和 OCI 一起用**](https://blogs.oracle.com/developers/why-you-should-be-using-grafana-with-oci)：我们最近宣布了 [Oracle Cloud Infrastructure as a Data Source for Grafana](https://grafana.com/blog/2019/02/25/oracle-cloud-infrastructure-as-a-data-source-for-grafana/?pg=timeshiftgrafanabuzz-1w-issue-81&plcmt=in-text) 的发布。在 Oracle 博客的后续文章里，Todd Sharp 讲了他在 Grafana 里做出第一块 OCI dashboard 时立刻感受到的好处，以及你为什么该用起来。

[**New City Energy 如何用 Grafana 支撑可持续性**](https://grafana.com/blog/2019/03/14/how-new-city-energy-is-supporting-sustainability-with-grafana/?pg=timeshiftgrafanabuzz-1w-issue-81&plcmt=in-text)：在这场 GrafanaCon EU 2018 的演讲里，Andrew Rodgers 展示了 Grafana 如何帮助华盛顿特区降低能源成本与碳足迹。

[**IoT 的远程监控与告警**](https://cloud.google.com/solutions/remote-monitoring-and-alerting-for-iot)：学习如何用 Google Cloud Platform、Prometheus 和 Grafana 为 IoT 设备搭建远程监控与告警。

[**容器资源的 request/limit/usage 指标**](https://medium.com/@github.gkarthiks/container-resources-request-limit-usage-metrics-5ad2b5e822b5?sk=24110479a0e08a7cd99b3c18ba22a74c)：这篇文章讨论面向 Prometheus 的 Container Resource Exporter（CRE），它实时抓取容器的资源 request 量、limit 量和当前用量，并在越过你设定的阈值时触发主动告警。这些指标以 Prometheus 的文本格式输出，便于在 Grafana 里可视化。

[**Prometheus：用 Ansible 搭 RTFM 博客监控——Grafana、Loki 与 promtail**](https://rtfm.co.ua/en/prometheus-rtfm-blog-monitoring-set-up-with-ansible-grafana-loki-and-promtail/)：在这篇文章里，[setevoy](https://rtfm.co.ua/en/about-2/) 描述了 Prometheus、node\_exporter、Grafana、Loki 与 promtail 的搭建过程。他还列出了过程中遇到的一些小问题以及他所做的排查，好让别人轻松一点。

[**[视频] 用 Prometheus 与 Grafana 监控 Open Liberty**](https://blog.sebastian-daschner.com/entries/openliberty-monitoring-prometheus-grafana)：学习如何用 Prometheus 和 Grafana 给 Open Liberty 实例加上监控。视频里讲了如何配置 Open Liberty，以及如何在 Kubernetes 集群里把该实例和数据库、Prometheus 一起跑起来。然后看一份示例 Grafana dashboard，你可以轻松[导入](https://grafana.com/dashboards/9595?pg=timeshiftgrafanabuzz-1w-issue-81&plcmt=in-text)它来可视化这些数据。

[**如何上手用 CrateDB 与 Grafana 可视化时序数据**](https://dzone.com/articles/how-to-get-started-using-cratedb-and-grafana-to-vi)：这是一份让 CrateDB 与 Grafana 跑起来的快速演练。几分钟内你就能学会安装 CrateDB 与 Grafana、生成一些数据、添加 PostgreSQL 数据源，并把生成的数据可视化到一块新的 Grafana dashboard 上。

[**用 Prometheus 与 Grafana 监控 3D 打印机的 OctoPrint**](http://www.smbaker.com/3d-printer-octoprint-monitoring-with-prometheus-and-grafana)：Scott M. Baker 博士写了一个 Prometheus 插件，用来跟踪他 3D 打印机的各项统计，比如功耗、温度、挤出量、耗材用量等。这个视频和配套博文带你看一些细节，以及如何安装并开始使用该插件。

[**为什么你会想要易于搭建的 Grafana dashboard**](https://thenewstack.io/why-you-want-easy-to-setup-grafana-dashboards/)：看看搭建 Grafana dashboard 能给你带来什么，以及其中简单的几步。

[**Phenomenal Outages**](https://phenomenaloutages.tumblr.com/)：这个 Tumblr 图库是「数据即艺术」的好例子。正如它的标语所说：故障未必要不优雅。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议和 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都列出来。如果你正在办这样的活动，告诉我们，我们会列在这里。

**Grafana Labs 的 Go Meetup | 瑞典斯德哥尔摩 —— 2019 年 3 月 20 日 17:30–21:00 CET**

来 Grafana Labs 斯德哥尔摩办公室，一起写代码、聊 Go，或者就是见见其他 Gopher。想写代码的话带上电脑。也许你有个副业项目想展示或听听意见？

议程：

- 17:30–18:00 见面交流
- 18:00–18:10 欢迎
- 18:10–21:00 写代码／聊天

注意：该活动已满员，但仍可加入等候名单。

**Webinar：为什么开源适用于 DevOps 监控 | 2019 年 3 月 26 日 13:00 EDT**

学习如何用开源工具监控你的技术栈、系统与传感器，做到更快、更简单、更可扩展。

在这场 webinar 里，Grafana 的 Jacob Lisi 和 InfluxData 的 Chris Churilo 会一步步教你如何把 InfluxDB 与 Grafana 这两个热门开源项目结合使用，采集并分析来自虚拟与物理资产的、此前未被利用的数据，让你对客户体验与业务增长获得新的可见性。

**DevOps Days Vancouver 2019 | 加拿大不列颠哥伦比亚省温哥华 —— 2019 年 3 月 29–30 日**

Callum Styan：Grafana Loki —— 面向故障调查的日志聚合。深入了解 Grafana Labs 最新的开源日志聚合项目 Loki，并学习如何用 Grafana 新的 Explore UI 更好地调查问题。

**KubeCon + CloudNativeCon Europe 2019 | 西班牙巴塞罗那 —— 2019 年 5 月 20–23 日**

- **5 月 21 日 —— Tom Wilkie，Intro: Cortex**
- **5 月 22 日 —— Tom Wilkie，Deep Dive: Cortex**

Cortex 为 Prometheus 指标提供水平可扩展、高可用、多租户的长期存储，以及一个水平可扩展、兼容 Prometheus 的查询 API。Cortex 让用户可以部署一个集中式、全局聚合的视图，纳管所有 Prometheus 实例，并无限期保存数据。这场演讲里我们会讨论全解耦、面向微服务的 Cortex 架构的好处以及如何部署，也会谈到在规模上运维 Cortex 的一些挑战，以及 Cortex 的未来。Cortex 是 CNCF sandbox 项目。

- **5 月 23 日 —— Tom Wilkie，Grafana Loki：像 Prometheus，但为日志而生。**

Loki 是受 Prometheus 启发的水平可扩展、高可用日志聚合系统。它被设计成成本可控且易于运维，因为它不索引日志内容，而是索引每条日志流的标签。

Loki 最初面向 Kubernetes 日志，用 Prometheus 的服务发现来收集日志流的标签。因此，Loki 让你能在指标与日志之间轻松切换，简化故障响应流程——这个工作流我们已经内置到最新版本的 Grafana 里。

这场演讲我们会讨论 Loki 背后的动机、设计与架构，以及它的未来。它在 KubeCon Seattle 发布后时间还不长，但迄今为止项目的反响是压倒性的：GitHub 星标超过 4.5k，在 Hacker News 上占据头名超过 12 小时。

- **5 月 23 日 —— David Kaltschmidt，为睡眠不足的 oncall 打造不会出错的 Kubernetes dashboard**

跑在 Kubernetes 上的软件会以各种方式失败，但这些方式出人意料地明确。在这个中级难度的演讲里，David Kaltschmidt 展示：以特定方式组织 dashboard，可以在你半夜被 page 时成为有用的指引。降低认知负荷能让 oncall 更有效。当 dashboard 在服务层与资源层都按层级组织好，排障就变成分而治之：oncall 的人可以快速排除整片区域，锁定真正的问题，此时应该已经定位到某个服务或实例，可以展开更细的调试。

**Monitorama PDX 2019 | 俄勒冈州波特兰 —— 2019 年 6 月 3–5 日**

Tom Wilkie：Grafana Loki —— 受 Prometheus 启发的开源日志方案。想象一下，如果 Prometheus 是为日志文件而生会怎样。这场演讲我们会讨论 Grafana Loki，也就是我们为此所做的尝试。

**我们在招人**

在世界上任何地方解决真实问题、构建下一代开源工具，乐在其中。到招聘页面查看我们所有的空缺职位。

**本周推文**

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 正在做 @Grafana 即将推出的 Bar Gauge 可视化，会有多种外观：LCD、渐变、半透明等等 :) 开始成形了，只差在 repeat 模式下加上序列名。#monitoringlove #datavisualization [pic.twitter.com/7t0JjQb7kn](http://pic.twitter.com/7t0JjQb7kn) —— Torkel Ödegaard (@torkelo) 2019 年 3 月 15 日
>
> 我们通常不转自己的推文，但这条太漂亮了，忍不住。

> 💡 **译注**：为什么这期值得留意 `kiosk=tv` 和 `&kiosk` 这类看起来很小的修复？因为 2019 年 Grafana 最典型的生产部署形态之一是「墙上的大屏」——NOC、值班室、办公室电视用 kiosk 模式长期循环展示 dashboard。这类部署有个特点：没人会盯着它手动刷新页面，所以任何「URL 参数丢失」「header 占位导致面板被裁」「滚动被锁到底部」的问题都不会被当场发现，只会以「大屏上的图慢慢不对了」的形式表现出来。同样，#15805 那条「只有能编辑 dashboard 的用户才应能更新 panel json」也不只是体验修复：panel json 里包含查询语句与数据源引用，如果 Viewer 能改，等于绕过了 dashboard 的编辑权限模型。这就是为什么安全类修复通常伴随小版本号——它们修的是边界，不是外观。

## 总结

- 读这类周报要抓的是「修复项暴露的部署形态」。v6.0.1 这批修补里，kiosk、图片渲染、自动刷新、滚动条反复出现，说明当时大量 Grafana 是长期挂在屏幕上无人值守的，这决定了升级时该重点回归哪些场景。
- 权限相关修复（#15805 的 panel json、#15761 的 org admin 与 alerting 页面）优先级高于体验修复。小版本升级时如果只能测三件事，先测权限边界。
- 社区精选里真正有长期价值的是那两篇搭建型文章：Loki + promtail 的博客监控，以及 CrateDB + Grafana 的时序可视化。前者是 Loki 早期最典型的最小可用拓扑，后者说明 PostgreSQL 协议数据源能覆盖的存储远不止 Postgres。
- 活动部分记下的不是日程而是产品节奏：Cortex（长期存储）与 Loki（日志）在 KubeCon EU 上各占多场，LGTM 这个组合当时还在成形。回过头看，这条线正是 Grafana 从「可视化前端」走向「可观测性平台」的路径。
- 一个容易误读的点：v6.0.1 是补丁版本，不含新功能。想用 Explore 或 Loki 集成，基线是 v6.0；而任何 v6.0.1 之前的 v6.0 部署，都建议直接跳到补丁版，别停在 `.0`。
