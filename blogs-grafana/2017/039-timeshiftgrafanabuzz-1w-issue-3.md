# timeShift(GrafanaBuzz, 1w) 第 3 期：Grafana 4.4 发布，仪表盘终于有了版本历史

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 3
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-3/
> 发布日期：2017-07-08

---

## 核心要点

- Grafana v4.4 发布，核心新功能是**仪表盘历史与版本控制（dashboard history and version control）**，主体代码由 **Walmart Labs** 贡献。
- 本期收录 5 篇外部文章：Taboola 的合成监控选型、Vert.x + Prometheus 的雾霾传感器、JMeter 非 GUI 压测结果可视化、SQLCAT 的 SQL on Linux 监控、DC/OS 容器监控。
- 插件机制自 Grafana v3 上线以来累计安装量突破 **100,000** 次，插件已可从官网发现并直接装进自建或托管实例。
- **Zabbix 插件升到 v3.5.0**：新增 `rate()` 函数、模板查询格式改为 `{group}{host}{app}{item}`（允许名字里带点号）、`groupBy()` 性能提升 6–10 倍。
- 官方推荐的三个热门预置仪表盘分别绑定三条采集栈：Collectd + Graphite、Telegraf + InfluxDB、node_exporter + Prometheus。
- 本周 MVC 是 **ryantxu（Ryan McKinley）**，除向 Grafana 提交 PR 外，还维护 Ajax Panel、Discrete Panel、Plotly Panel、Influx Admin 四个插件。

## 导读

这是一封 2017 年 7 月初的 Grafana 社区周报，回答的是「这一周 Grafana 生态里发生了什么、有什么值得看的东西」。最硬的一条消息是 v4.4 发布：仪表盘从「一个 JSON 文件反复被覆盖」进入「每次保存留一个版本、可以回滚」的阶段，而这块能力来自 Walmart Labs 的大规模代码贡献。其余内容是社区文章索引（合成监控选型、IoT 数据接入 Prometheus、压测结果可视化、SQL Server 与 DC/OS 监控）与插件动态（Zabbix 插件 3.5.0 的函数与性能改进）。读完你会知道 2017 年年中 Grafana 的能力边界在哪里：能画图、能管版本，但告警与数据源适配仍要靠插件和社区。

---

本周美国不少人因为独立日休假，但我们没慢下来：斯德哥尔摩团队甚至发布了一个新的 Grafana 版本。这一期 timeShift 有不少好文章要推荐。如果你最近看到过关于 Grafana 的文章，或者自己正在写，欢迎[联系我们](mailto:hello@grafana.com)，我们很乐意在这里推荐。

#### Grafana 4.4 发布

Grafana v4.4 现在可以下载了。**仪表盘历史与版本控制来了！** 特别感谢 [**Walmart Labs**](https://github.com/walmartlabs) 提交的大量代码。Grafana 4.4 有哪些新东西，请看[发布公告](https://grafana.com/blog/2017/07/04/grafana-4.4-release/?utm_source=blog&utm_campaign=timeshift_3&pg=timeshiftgrafanabuzz-1w-issue-3&plcmt=in-text)。

> 💡 **译注**：在 4.4 之前，仪表盘的「保存」是破坏性的——整份 dashboard JSON 被新内容覆盖，改错了只能靠外部 git 或手工导出的备份找回。版本控制把这个动作改成追加式：每次保存都留一份带注释的历史版本，随时可以查看差异、回滚到任意一版。它解决的不是「可视化」问题，而是多人协作时「谁在什么时候把面板改坏了」这个运维现场最常见的问题；这也是为什么一家零售公司的工程师会成为这块功能的主要贡献者。

#### 博客圈

- [**如何选择一个在关键时刻不掉链子的合成监控方案——基于一个真实故事**](http://engineering.taboola.com/choosing-a-synthetic-monitoring-solution-that-will-not-fail-you-when-you-need-it-based-on-a-true-story/)：我们的重要客户 Taboola 的 Ariel Pisetzky 写了一篇关于合成监控的好文章。在经历几次严重故障和一套过于复杂的遗留系统之后，Taboola 最终选择了 [worldPing](https://grafana.com/cloud/worldping?utm_source=blog&utm_campaign=timeshift_3&pg=timeshiftgrafanabuzz-1w-issue-3&plcmt=in-text)——一个 GrafanaCloud 应用，帮你了解自己的全球性能与可用性。worldPing 装进任何 Grafana 都很简单，先[注册一个免费账号](https://grafana.com/worldping/signup?utm_source=blog&utm_campaign=timeshift_3&pg=timeshiftgrafanabuzz-1w-issue-3&plcmt=in-text)即可。

> 💡 **译注**：合成监控（synthetic monitoring）与真实用户监控（RUM）是互补的两件事：前者用探针从多个地理位置主动发起请求，测的是「你的服务从外面看还能不能用」，不依赖有没有真实用户；后者统计真实用户的实际体验。合成监控的价值恰恰在故障时刻——真实流量已经掉下去了，只有主动探针还在持续给出「哪里访问不了、DNS 解析花了多久、TLS 握手是否失败」这类定位信息。Taboola 那篇文章讲的正是「老方案在出故障时自己也挂了」这个反模式。

- [**借助 Vert.x、Prometheus 和 Grafana 可视化雾霾传感器数据**](https://developers.redhat.com/blog/2017/07/06/visualizing-smog-sensor-data-with-the-help-of-vert-x-prometheus-and-grafana/)：一个端到端的例子：IoT 设备以某种格式上报数据，把数据转换成 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-3&plcmt=in-text) 期望的格式，最后在 Grafana 里可视化。
- [**如何用 Grafana 监控 JMeter 非 GUI 模式的结果**](https://www.blazemeter.com/blog/how-to-use-grafana-to-monitor-jmeter-non-gui-results)：Iurii 介绍了一种实用的方法，用 Apache JMeter 的非 GUI 模式监控压测结果——这种方式更快，占用的机器资源也更少。
- [**SQLCAT 客户实验室如何监控 Linux 上的 SQL**](https://blogs.msdn.microsoft.com/sqlcat/2017/07/03/how-the-sqlcat-customer-lab-is-monitoring-sql-on-linux/)：SQLCAT 一直在寻找更好的 SQL Server 性能监控方式。这篇文章完整介绍了他们的方案：InfluxDB、collectd 与 Grafana。
- [**用 cAdvisor、InfluxDB 和 Grafana 监控 DC/OS 节点与容器**](https://dzone.com/articles/monitoring-dcos-nodes-and-containers-with-cadvisor)：介绍如何安装和配置一套 DC/OS 监控栈，用 cAdvisor、InfluxDB 和 Grafana 完成指标的采集、导出、存储与展示。

#### 插件与仪表盘

自从 Grafana v3 引入新的插件化架构以来，插件安装量已经超过 **100,000** 次，这让我们很兴奋。你可以在自建实例或 Hosted Grafana 里从[官网](https://grafana.com/plugins?utm_source=blog&utm_campaign=timeshift_3&pg=timeshiftgrafanabuzz-1w-issue-3&plcmt=in-text)发现并安装插件。下面是近期的一些新增与更新。

```
Zabbix 更新到 v3.5.0 CHANGELOG.md

    rate() 函数：为持续增长的计数器计算每秒变化率。
    模板查询格式：新格式为 {group}{host}{app}{item}，允许使用带点号的名称。
    groupBy() 函数性能提升（比旧实现快 6-10 倍）。
    大量 bug 修复，以及更多。
```

> 💡 **译注**：这里的两处改动都不是装饰性的。`rate()` 处理的是计数器（counter）——像网络收发包数这种只增不减的指标，直接画绝对值没有意义，必须做「单位时间增量」；它还要处理进程重启导致的计数归零，否则图上会出现一个巨大的负向尖刺。而 `{group}{host}{app}{item}` 这套模板查询格式，把 Zabbix 的四个层级拼进一条 Grafana 模板变量查询里，允许名称带点号（`web-01.example.com` 这类主机名）才算是真的能用。`groupBy()` 快 6–10 倍，意味着在主机数量上千时面板才不至于卡住。

除了可以下载的插件，还有数百个[预置仪表盘](https://grafana.com/dashboards?utm_source=blog&utm_campaign=timeshift_3&pg=timeshiftgrafanabuzz-1w-issue-3&plcmt=in-text)等着你导入 Grafana，快速跑起来。下面是一些热门仪表盘。

```
Server Metrics (Collectd)
    Collectd / Graphite 的服务器指标仪表盘（负载、CPU、内存、温度等）。
    数据源：Graphite | 采集器：Collectd

Apache Overview
    系统状态：运行时长、CPU 核数、内存、空闲内存占比，外加负载、I/O、
    网络流量的面板；还有 Apache worker 与 scoreboard 面板，以及运行时长
    和 CPU 负载的 single stat。
    数据源：InfluxDB | 采集器：Telegraf

Node Exporter Server Metrics
    一个配置简单、可以把多台服务器的指标并排对比查看的仪表盘。
    数据源：Prometheus | 采集器：Nodeexporter
```

![三个热门预置仪表盘背后的三条采集栈：Collectd→Graphite、Telegraf→InfluxDB、node_exporter→Prometheus。换掉中间存储层，面板至少要改写查询语句。](/images/posts/grafana/039-timeshiftgrafanabuzz-1w-issue-3/01-three-stacks.svg)

#### 本周 MVC（Most Valuable Contributor）

每周我们会表彰一位 Grafana 贡献者，感谢他提交的所有 PR、bug 报告和反馈。许多修复与改进都来自我们出色的社区！

##### [ryantxu](https://github.com/ryantxu)（Ryan McKinley）

Ryan 不仅向 Grafana 提交了 PR，还是 4 个维护良好的插件的作者（Ajax Panel、Discrete Panel、Plotly Panel 和 Influx Admin 插件）。感谢你的辛苦付出！

> 💡 **译注**：2017 年的 Grafana 插件生态里，「面板插件」是最活跃的一类——因为核心仓库只提供 graph、singlestat 等少数几种可视化，把表格、散点图、离散状态图这些需求留给了社区。Ryan 的四个插件恰好覆盖了当时最缺的几块：Ajax Panel 让面板能直接渲染任意外部 HTML，Discrete Panel 用来画状态型数据（up/down、颜色分档），Plotly Panel 补上科学计算风格的散点与 3D 图，Influx Admin 则把 InfluxDB 的管理操作搬进 Grafana。

#### 你怎么看？

这一系列文章里有没有你特别想看到的内容？太长？太短？无聊？告诉我们。可以在下面评论这篇文章，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_3&pg=timeshiftgrafanabuzz-1w-issue-3&plcmt=in-text)发帖。有你的帮助，我们才能把它做成真正有价值的资源。

关注我们的 [Twitter](https://twitter.com/grafana)，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_3&pg=timeshiftgrafanabuzz-1w-issue-3&plcmt=in-text)。

---

## 总结

- **v4.4 的实质增量是协作能力，不是画图能力**：仪表盘历史与版本控制让「改坏了怎么回滚」有了答案，而这套代码主要来自 Walmart Labs，说明 Grafana 的功能演进此时已高度依赖外部贡献。
- **三条采集栈决定了三块预置面板的写法**：Collectd/Graphite、Telegraf/InfluxDB、node_exporter/Prometheus 各自绑定一套查询语言，仪表盘不是「装上就能用」，换存储层就要改查询。
- **Zabbix 插件的 3.5.0 才算补齐基础函数**：`rate()`、带点号的模板查询、`groupBy()` 提速 6–10 倍，这三项直接决定它能不能用在主机规模较大的环境里。
- **合成监控在故障时才见真章**：Taboola 的案例说明，探针方案的价值在于真实流量消失后仍能给出定位信息，选型时要看的是「它自己挂了怎么办」。
- **生态规模已经成型**：插件安装量破 10 万次，社区贡献者既是使用者也是插件作者——这是 2017 年年中 Grafana 与纯前端可视化工具拉开差距的地方。
