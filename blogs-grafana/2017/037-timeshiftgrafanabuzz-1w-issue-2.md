# timeShift(GrafanaBuzz, 1w) 第 2 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 2
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-2/
> 发布日期：2017-07-01

---

## 核心要点

- 第 2 期收录 6 篇社区文章，全部是「采集 → 存储 → Grafana 展示」的完整链路实践，覆盖 MariaDB、Docker、OpenShift、Apache NiFi、Domoticz 与 SolidFire 六个场景。
- 六篇里出现了三种采集范式：Prometheus 的 pull、Telegraf 的 push、以及 Hawkular OpenShift Agent 这种以基础设施组件形式逐节点部署的 agent。
- Grafana v3 引入可插拔架构以来，插件累计安装量已超过 100,000 次，本期新增与更新 6 个插件。
- 本期插件里最有通用价值的是 **SimpleJson**：它让任何能通过 HTTP 暴露指标的应用直接变成 Grafana 数据源，最新版补上了 basic auth。
- 本周 MVC 授予 [mtanda](https://github.com/mtanda)（Mitsuhiro Tanda），两年内提交 159 个 PR。

## 导读

这是 timeShift 周报的第 2 期，回答的是「Grafana 生态这一周又长出什么」。第一期刚把栏目立起来，这一期就显示出它的筛选口味：六篇文章没有一篇在讲 Grafana 本身的配置技巧，全是在讲「我怎么把某套系统的数据弄进 Grafana」——数据库、容器、PaaS、IoT、存储设备，覆盖面的宽度本身就是当时 Grafana 的定位说明。读完你能得到三样东西：一份按采集方式分类的实践清单、一份当时值得装的插件名单，以及一个判断——Grafana 的价值越来越不在画图，而在它成了各种指标后端的统一出口。

---

## 开场

先谢谢大家上周对 timeShift 首期的点赞、转发、评论和提问。得知大家觉得这份新资源有用，我们非常高兴，也很期待继续每周出刊。如果你看到最近有关于 Grafana 的文章，或者你自己正在写，欢迎[联系我们](mailto:hello@grafana.com)，我们很乐意在这里推荐。

> 💡 **译注**：这一期开始能看出栏目定位的取舍——它只收「用 Grafana 解决了某个具体问题」的文章，不收产品更新（那些走 release notes）也不收纯观点。判断标准其实是可复现性：读者点进去能照着搭出同样的链路。所以六篇里多数是能照着搭起来的完整采集栈，另外几篇是特定设备与系统的特殊场景。这种筛选让 timeShift 变成了一个可按图索骥的实践索引，而不是新闻聚合。

## 来自博客圈

- [**用 Prometheus 和 Grafana 监控 MariaDB 服务器**](https://medium.com/bitnami-perspectives/monitoring-a-mariadb-server-using-prometheus-and-grafana-5ee3d1c5360e)：Sameer 在这篇里讲了给一个现成的 chart（这里是 MariaDB）加上 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-2&plcmt=in-text) 端点、再用 Grafana 监控其性能的完整过程。
- [**用 Telegraf、InfluxDB 和 Grafana 监控 Docker**](https://aperogeek.fr/monitoring-docker-with-telegraf-influxdb-and-grafana/)：快速过一遍如何用 Telegraf 采集容器指标、存进 InfluxDB、再在 Grafana 里出图。
- [**用 Hawkular OpenShift Agent 监控 OpenShift 上的微服务**](http://www.hawkular.org/blog/2017/01/17/obst-hosa.html)：Hawkular 项目推出了 Hawkular OpenShift Agent（HOSA），它以基础设施级组件的形式部署在 OpenShift 中。HOSA 运行在每个节点上，监控该节点上的 pod，并把采集到的指标发送给 Hawkular-Metrics。
- [**监控 NiFi —— Ambari 与 Grafana**](https://pierrevillard.com/2017/05/16/monitoring-nifi-ambari-grafana/)：Apache NiFi 系列文章中的一篇，讨论如何用 Ambari Metrics 配合 Grafana 改进 NiFi 的监控。
- [**Domoticz 第 5 篇：Grafana、InfluxDB、Telegraf —— 又好看又简单的图表**](https://blog.jokielowie.com/en/2016/11/domoticz-cz-5-grafana-influxdb-telegraf-latwe-i-piekne-wykresy/)：学习如何快速、轻松地把 Domoticz 及其他设备的数据写入 InfluxDB，再在 Grafana 里可视化。
- [**用 Grafana 和 Graphite 采集 SolidFire 统计**](http://www.jedimt.com/2017/06/solidfire-stats-collection-wgrafana-graphite/)：Aaron 一直在搭一套完全容器化的 Grafana + Graphite 仪表盘来监控 SolidFire，目前已经有了一个早期 beta 可以展示。

下图把这六篇里出现过的三条典型链路并排画出来——它们看起来不同，区别其实只在中间那段：

![本期六篇实践可归纳为三条链路：Prometheus 主动拉取 exporter、Telegraf 推送进 InfluxDB、HOSA 以节点级 agent 写入 Hawkular-Metrics；对 Grafana 来说三者都只是一个 datasource。](/images/posts/grafana/037-timeshiftgrafanabuzz-1w-issue-2/01-three-stacks.svg)

> 💡 **译注**：pull 与 push 的差别不只是方向。Prometheus 属于 pull：它按 scrape interval 主动去抓，因此「目标是否活着」本身就是一条免费得到的指标（`up`），采集端不需要知道 Prometheus 在哪，加一台 Prometheus 也不用改 exporter 配置；代价是网络策略要放行入向流量，短命任务（几秒就结束的 job）容易抓不到，所以后来才有了 Pushgateway 这个补丁。Telegraf 属于 push：agent 知道后端地址，短命任务与 NAT 后面的设备都能报上来，但后端挂了 agent 只能先缓存，而且「目标消失」和「目标正常」在数据上区分不出来。这一期六篇文章的采样方式刚好覆盖了这两条路线的典型场景。

## 插件与仪表盘

我们很高兴地看到，自从 Grafana v3 推出新的可插拔架构以来，插件安装量已经超过 100,000 次。你可以在自己的自建环境或 Hosted Grafana 实例里，从[官网](https://grafana.com/plugins?utm_source=blog&utm_campaign=timeshift_2&pg=timeshiftgrafanabuzz-1w-issue-2&plcmt=in-text)发现并安装插件。下面是一些最近新增和更新的插件。

- **SimpleJson**：SimpleJson 是一个通用的后端数据源，是许多 Grafana 数据源插件的基础。它同时也是让任何应用直接通过 HTTP 把指标暴露给 Grafana 的一种机制。最新版本增加了 basic auth。
- **NetXMS**：面向 NetXMS 开源监控系统的 Grafana 数据源。
- **GoogleCalendar**：这个插件把日程的事件描述作为 annotation 显示在你的图上。
- **Discrete Panel**：在水平图上展示离散值。这个面板现在支持表格格式的查询结果。
- **Alarm Box**：这个面板展示所有序列中值的总数。本次更新增加了一个选项，可以自定义展示值与颜色值的计算方式。
- **Status Dot**：这个面板为每条序列显示一个彩色圆点，适合一眼查看最新值。

下图把本期六个插件按它们挂载的扩展点分开：

![六个插件分属三类扩展点：SimpleJson 与 NetXMS 在服务端把查询翻译成后端协议，Discrete Panel、Alarm Box、Status Dot 注册新的可视化类型，GoogleCalendar 则是往时间轴写事件。](/images/posts/grafana/037-timeshiftgrafanabuzz-1w-issue-2/02-plugin-hooks.svg)

> 💡 **译注**：SimpleJson 这类「通用后端」插件的存在，说明 Grafana 的 datasource 接口抽象得足够干净——它不要求后端是时序数据库，只要求能返回「时间戳 + 数值」的序列。于是协议转换被推到了写插件的人身上，Grafana 自己不必为每个后端改代码。这也是为什么 2017 年前后 Grafana 的数据源数量能迅速膨胀：接一套新系统的工作量，从「改 Grafana 核心」降到「写一个返回 JSON 的 HTTP 服务」。代价是每个插件的查询能力参差不齐，有些只支持最简单的 `timeserie` 查询，聚合、变量、告警在它们身上都不完整。

## 本周 MVC（Most Valuable Contributor）

每周我们会表彰一位 Grafana 贡献者，感谢他提交的所有 PR、bug 报告与反馈。绝大多数的修复和改进都来自我们出色的社区！

### [mtanda](https://github.com/mtanda)（Mitsuhiro Tanda）

过去两年里提交了 159 个 PR，而且势头不减。mtanda，感谢你的贡献！

> 💡 **译注**：mtanda 这个 ID 后面还会反复出现——同一时期的 CloudWatch 告警支持、Prometheus instant query、label 自动补全，以及本期推荐的 SimpleJson，背后都有他。一个人在两年里给同一个项目提 159 个 PR，平均每四五天一个，这类贡献者的存在解释了为什么 Grafana 在 2017 年能把数据源覆盖面铺得那么快：很多「官方支持」的功能，最初是社区里某个人自己需要，写完提上来的。

## 你怎么看

这一系列文章里有什么你特别想看到的内容吗？太长？太短？无聊得要命？告诉我们。可以在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_2&pg=timeshiftgrafanabuzz-1w-issue-2&plcmt=in-text)发帖。有你的帮助，我们才能把它做成一份真正有用的资源。

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_2&pg=timeshiftgrafanabuzz-1w-issue-2&plcmt=in-text)。

---

## 总结

- **这一期是一张按采集方式排序的地图**：pull（Prometheus）、push（Telegraf）、节点级 agent（HOSA）三条路各对应一类环境，选型时先看你的目标能不能被主动抓、是不是短命任务，再决定用谁。
- **Grafana 的位置被六篇文章共同确认了**：没有一篇在讲它怎么配置，全在讲「怎么把数据喂给它」。它已经从「Graphite 的前端」变成各类指标后端的统一展示层。
- **插件的价值在通用底座，不在单个面板**：Alarm Box、Status Dot 这类面板解决的是局部显示问题，而 SimpleJson 决定了「一个还没人写过插件的系统能不能接进来」——它加上 basic auth，等于给内网 HTTP 服务开了条受控的接入通道。
- **别把 newsletter 当教程读**：每篇推荐都只是一句摘要加一个链接，真正的方法在原文里；这一期的用处是给你一份「2017 年年中，大家拿 Grafana 都在监控什么」的样本。
- 一句话：第 2 期把栏目从「创刊宣言」推进成了「可查的实践索引」，而 10 万次插件安装说明这条路已经有人走了。
