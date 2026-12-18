# timeShift(GrafanaBuzz, 1w) 第 5 期：自建插件、Kubernetes 仪表盘与告警配置

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 5
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-5/
> 发布日期：2017-07-22

---

## 核心要点

- 本期是 2017-07-22 的 timeShift 周报第 5 期，收录 6 篇外部文章、2 个插件动态、1 位社区贡献者。
- Grafana 3.0 引入插件机制后，数据源不再是官方包办：Jonas 用 AWS Lambda + API Gateway 配 `SimpleJson` 数据源，给 Grafana 原生不支持的系统写适配层。
- 新插件 **Bubble Chart Panel** 把 tag 值聚成气泡簇，圆的大小代表该时间序列的聚合值，目前只支持 OpenTSDB 与 Bosun。
- **Zabbix App** 更新到 3.5.1，补上 annotations、template variables、alerting 三项能力。
- 官方明确 alerting 仍在迭代中，后续会加更多数据源支持、通知渠道、集群与静默规则。
- 本周 MVC（Most Valuable Contributor）是 mk-dhia，改进集中在 Elasticsearch 数据源。

## 导读

这是一封节奏很快的社区周报，回答的是「这一周 Grafana 生态里有什么值得看的东西」。内容分三块：别人写的六篇文章（从 Kubernetes 仪表盘挑选、vSphere 性能数据、JMeter 压测可视化到 Grafana 告警配置），两个插件 Update（一个新的气泡图面板、一个 Zabbix App 大版本更新），以及推特与线下活动。读完之后你至少能拿到两条可操作的信息：Grafana 原生不支持的数据源可以自己写适配器接进来；告警功能在 2017 年年中还很年轻，配置项不算多，官方正在补数据源、渠道和集群能力。

---

本周 timeShift 覆盖面很广：从动手写自己的插件、挑选合适的 dashboard、告警功能的配置项，一直到监控你家门口的天气，总能找到对胃口的。你正在写关于 Grafana 的文章，或者看到过觉得有意思的文章？[联系我们](mailto:hello@grafana.com)，我们会把它收进下一期。

#### 博客圈

- [**开源监控实践第三部分：监控 Kubernetes 与服务的 10 个最有用 Grafana 仪表盘**](https://medium.com/@SergeyNuzhdin/going-open-source-in-monitoring-part-iii-10-most-useful-grafana-dashboards-to-monitor-kubernetes-7d22ac4645db)：我们已经准备了上百个[仪表盘](https://grafana.com/dashboards?utm_source=blog&utm_campaign=timeshift_5&pg=timeshiftgrafanabuzz-1w-issue-5&plcmt=in-text)可以直接装进自建或托管的 Grafana，但并不是每一个都贴合你的具体监控需求。系列第三篇里，Sergey 讲了他挑选仪表盘的经验，并展示了十个用来监控 Kubernetes 集群及其上服务的优秀仪表盘。
- [**用 AWS Lambda 和 API Gateway 实现 serverless 的 Grafana 适配器**](https://www.linkedin.com/pulse/using-aws-lambda-api-gateway-server-less-grafana-adapters-jonas-birm%C3%A9)：有时你想可视化的指标来自一个 Grafana 尚未原生支持的数据源。借助 Grafana 3.0 引入的插件机制，任何人都能创建自己的数据源。Jonas 介绍了自己如何用 [SimpleJson](https://grafana.com/plugins/grafana-simple-json-datasource?utm_source=blog&utm_campaign=timeshift_5&pg=timeshiftgrafanabuzz-1w-issue-5&plcmt=in-text) 数据源，配合 AWS Lambda 与 AWS API Gateway 来为 Grafana 编写数据源适配器。
- [**如何用 Grafana 监控 JMeter 非 GUI 模式的结果（第二篇）**](https://www.blazemeter.com/blog/how-to-use-grafana-to-monitor-jmeter-non-gui-results-part-2)：几期之前我们推荐过一篇用 Grafana 监控 JMeter 非 GUI 结果的教程，那篇需要若干不简单的步骤才能跑通。这一篇给出了一条更省事的路径，不需要对 InfluxDB 做额外配置。
- [**给你的个人天气图表编程**](http://robstechlog.com/2017/06/30/personal-weather-chart-module/)：看到 Grafana 被用在典型 DevOps 场景之外，总是让人高兴。这篇文章带你一步步做出自己的天气图表，把你所在地区的天气数据展示在 Grafana 里。**附赠**：Rob 还展示了他做的一块[魔镜](http://robstechlog.com/2017/06/25/building-a-big-magicmirror-with-metal-frame-the-summary/)，可以把这些数据投在上面。
- [**vSphere 性能数据（第六部分）：仪表盘**](http://www.rudimartinsen.com/2017/07/21/vsphere-performance-data-part-6-the-dashboards/)：这个六篇的系列非常细致，带你把获取 vSphere 性能数据的各种方法、把数据存进 TSDB、再为这些指标创建仪表盘全走一遍。第六部分专门讲 Grafana，但我强烈建议把六篇都读了——它记录的是一位此前完全没有时间序列数据经验的人，如何一路摸索指标采集、存储与可视化的过程。
- [**Grafana 中的告警**](https://blog.netapsys.fr/lalerting-dans-grafana/)：Grafana 的告警还是一个相当新的功能，我们也在持续迭代。很快会补上更多数据源支持、新的通知渠道、集群化、静默规则等等。这篇文章把配置项逐一走了一遍，帮你配出第一条告警。

上面 Jonas 那篇里的适配器链路大致是这样一条数据流：

![SimpleJson 适配器链路：Grafana 用固定契约访问 `/search` 与 `/query`，中间层把查询翻译成上游系统的原生 API，再把结果折回 Grafana 要求的 JSON 结构。](/images/posts/grafana/041-timeshiftgrafanabuzz-1w-issue-5/01-simplejson-adapter.svg)

> 💡 **译注**：`SimpleJson` 是 Grafana 3.0 随插件机制一起给出的一个「数据源契约」——它把数据源要实现的接口收敛成两个 HTTP 端点：`/`（返回 200 即表示可用）、`/search`（返回可选的目标列表）、`/query`（接收时间范围与目标列表，返回时间序列数组）。只要你的服务能吐出这种 JSON，Grafana 就把它当成一等公民的数据源，不用写一行前端代码、也不用重新编译 Grafana。Jonas 那篇的价值在于把这个契约落到 serverless 上：API Gateway 负责路由与鉴权，Lambda 负责把 SimpleJson 的查询翻译成上游系统的私有 API，于是「Grafana 不支持某系统」这个问题，就从等官方发版变成了自己写两百行函数。

#### 插件与仪表盘

七八月份看起来像是工作节奏会放慢的时候，但社区里的动静一点没少。这周我们有一个新的图表面板可以介绍，它能做出外观相当独特的仪表盘；另外 Zabbix 数据源也有一版更新，加了几个相当好用的功能。两个插件现在都能装上：自建 Grafana 通过我们的 CLI 安装，GrafanaCloud 上一键即可。

**新插件：Bubble Chart Panel**

这个外观非常酷的面板会把你的 tag 值聚成一个个圆圈簇。圆的大小代表该时间序列数据的聚合值。面板还提供多套配色方案，让这些气泡更「炸眼」（双关是有意的）。目前它对接 OpenTSDB 与 Bosun，值得一试。

**插件更新：Zabbix**

Alex 一直在为 Grafana 的 Zabbix App 做改进。这次更新加入了 annotations、template variables、alerting 等等。感谢 Alex！想试这个 App 的话，可以直接访问 http://play.grafana-zabbix.org/dashboard/db/zabbix-db-mysql?orgId=2 。

#### 本周最有价值贡献者

开源软件离不开社区的贡献。每周我们会表彰一位 Grafana 贡献者，感谢他提交的 PR、bug 报告和反馈。

本周是 **mk-dhia（Dhia）**——非常感谢你对 Elasticsearch 数据源所做的改进！

> 💡 **译注**：这个「MVC」指的是 Most Valuable Contributor，不是前端那个 MVC 架构模式。它每周点名一位贡献者，形式上是致谢，实质上是把一个项目的健康度指标公开化：一个数据源插件能不能活下去，往往取决于有没有这样一两个持续提 PR 的人。

#### 本周推文

我们每周都会在 Twitter 上翻找有意思、好看的仪表盘并展示出来！#monitoringLove

本周的推文来自 @geek\_dave：

> Just released v2 of the @k6\_io #loadtesting dashboard for @grafana - Download and view release notes at: <https://t.co/z0GMMuceWW>[pic.twitter.com/bRnE0grDzw](http://pic.twitter.com/bRnE0grDzw)
>
> — Dave Cadwallader (@geek\_dave) 2017 年 7 月 18 日

Dave，这个仪表盘真漂亮！也谢谢你不断加新功能、持续维护它。正是像你这样的作者，让仪表盘仓库变得这么有价值。

#### 即将举行的活动

我们很喜欢看到有人在 meetup 和会议上讲 Grafana。

**2017 年 7 月 24 日（周一）19:30｜Google Campus Warsaw**

波兰华沙 Ząbkowska 27/31

**IoT 与家庭自动化 #3：openHAB、InfluxDB、Grafana**

如果你对物联网和家庭自动化这些话题感兴趣，这大概是个认识同好的好机会。如果你打算参与，我们也会展示大家如何在共同项目上协作。

#### 告诉我们做得怎么样

我们很想听听你对内容的偏好——喜欢哪类题材、篇幅多长、什么形式等等，请继续把意见发给我们！你可以在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_5&pg=timeshiftgrafanabuzz-1w-issue-5&plcmt=in-text)发帖。帮我们把它做得更好。

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_5&pg=timeshiftgrafanabuzz-1w-issue-5&plcmt=in-text)。

---

## 总结

- **这期周报最实用的一条是「自己写数据源」**：Grafana 3.0 之后，`SimpleJson` 契约 + 一层薄适配器就能把原生不支持的系统接进来，链路可以完全 serverless（API Gateway + Lambda），不必等官方排期。
- **面板的外观也是功能**：Bubble Chart Panel 把 tag 聚成气泡簇、用圆的大小编码聚合值，适合一眼看出「哪个分组的量最大」，但它依赖 OpenTSDB / Bosun 的 tag 模型，接 Prometheus 类数据源用不上。
- **Zabbix 3.5.1 的意义在于补齐交互能力**：annotations 让事件能叠在图上，template variables 让一份仪表盘能切多台主机，alerting 让它从「只读展示」变成能报警——这三点是 2017 年把外部监控系统接入 Grafana 的标准动作。
- **告警在 2017 年年中仍处于早期**：官方在同一期里预告了数据源扩展、通知渠道、集群化、静默规则，说明当时的生产可用性还有明显缺口，把核心告警放在 Grafana 里要谨慎。
- 一句话：这一期是 Grafana 插件生态开始「外溢」的样本——社区不再只消费官方功能，而是自己往生态里长数据源和面板。
