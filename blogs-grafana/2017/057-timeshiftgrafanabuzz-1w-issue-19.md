# timeShift(GrafanaBuzz, 1w) 第 19 期：Grafana 4.6 正式版、Zabbix 直连数据库与关掉滚轮缩放的 Worldmap

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 19
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-19/
> 发布日期：2017-10-28

---

## 核心要点

- Grafana 4.6 稳定版发布，四项新能力：Postgres 数据源、在 Graph 面板上直接创建 Annotation、CloudWatch 告警支持、Prometheus 查询编辑器增强。
- Zabbix App 插件新增 Direct DB Connection 的 PostgreSQL 支持，并加入按 group / host / application 统计活跃告警数的 Triggers 查询模式（#141）。
- Worldmap 面板关掉了鼠标滚轮缩放（滚动页面时太容易误放大），改为双击或 shift + 拖拽框选，同时支持 Dynamic JSON endpoint 数据源（#103）。
- GrafanaCon EU 早鸟票 10 月 31 日截止；11 月还有三场线下活动：纽约的云原生圆桌、瑞典 Malmö 的 Øredev、旧金山的 InfluxDays。
- 社区侧三篇值得看：Lyft 公开了自己的 Envoy dashboard、有人用 Prometheus + Grafana 监控 SQL Server 查询结果、还有一块加密货币交易所的公开 dashboard。

## 导读

这期周报站在 2017 年 10 月底：Grafana 4.6 刚落地，团队已经把注意力转向 5.0。比发布清单更值得读的是两条能力线索——4.6 新增的 Postgres 数据源把「SQL 行集」正式纳入面板体系，而 Zabbix 插件的 Direct DB Connection 示范了「API 太慢就绕过去直连数据库」这个后来被反复复用的套路。插件侧还有一处典型的取舍：Worldmap 为了让页面滚动不误触，宁可把滚轮缩放整个关掉。读完你能知道这一周该升级什么、该装什么，以及新增的每一项能力究竟改动了 Grafana 的哪一段链路。

---

本周我们忙着准备最新的稳定版 Grafana 4.6！这是一次体量不小的发布，带来了几项关键的新能力，但没时间自我表扬——现在该把注意力放到 Grafana 5.0 上了。这期间，你可以到发布博客里看看 4.6 都包含什么，也欢迎告诉我们你对这些新特性和改进的看法。

## 最新版本

Grafana 4.6 Stable 现已可用！本次发布包含几项令人期待的新增：

- 新的 Postgres 数据源
- 在 Graph 面板上创建自己的 Annotation
- CloudWatch 告警支持
- Prometheus 查询编辑器增强

**立即下载 Grafana 4.6 Stable**

> 💡 **译注**：Postgres 数据源真正改变的不是「能查第几种数据库」，而是 Grafana 对「查询结果长什么样」的假设。时序库的接口天然返回「时间 + 数值」的序列，Grafana 可以自己推断怎么画；SQL 返回的是一个行集，哪一列是时间、哪一列是指标值、多序列怎么区分，全得由查询显式声明。所以 SQL 面板看起来比 Graphite 面板「笨」是有原因的：它拿不到任何可以自动推断的序列结构。同理，面板的时间范围不会自动生效——必须靠 `$__timeFilter` 这类宏把它下推成 `WHERE` 条件；宏写漏了，查询就会把全表拉回来再在浏览器里裁，数据量一大直接卡死。

## 来自博客圈

[**Lyft 的 Envoy dashboard**](https://medium.com/@mattklein123/lyfts-envoy-dashboards-5c91738816b1)：Lyft 开发 Envoy，是为了解决运维与可靠性上的种种头疼问题。Envoy 是一层「service mesh」底座，为应用架构提供 service discovery、load balancing、rate limiting、circuit breaking、stats、logging、tracing 等公共能力。他们最近公开了自己的 Envoy dashboard，并带你走一遍搭建过程。

[**用 Prometheus 和 Grafana 监控 SQL 表里的数据**](https://jcooney.net/post/2017/10/23/prometheus-grafana-sql.html)：Joseph 最近做了一个概念验证，为一条 Microsoft SQL Server 查询的结果加上监控与告警。因为预见到以后还要从更多来源监控更多东西，他选择以 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-19&plcmt=in-text) 和 Grafana 作为起点。文章完整走了一遍把 SQL 查询暴露给 Prometheus、采集指标、配置告警、再在 Grafana 里可视化的步骤。

[**加密货币交易所的交易数据**](https://cointradeanalysis.com/dashboard/db/wex-tokens?refresh=15m&orgId=2)：发现有趣的公开 Grafana dashboard 这件事，最近越来越[常见](https://grafana.wikimedia.org/?orgId=1)了。本周我就碰到一块把加密货币交易所交易数据画出来的 dashboard。如果你也有想分享的公开 dashboard，告诉我们。

## GrafanaCon EU 早鸟票即将结束

早鸟折扣将于 10 月 31 日结束，这是享受折扣票价的最后机会！

**立即获取早鸟票**

## Grafana 插件

每周我们都会评审有更新的插件，确认代码质量与兼容性之后才发布到 [grafana.com](https://grafana.com/?pg=timeshiftgrafanabuzz-1w-issue-19&plcmt=in-text)。这个过程需要时间，感谢所有插件作者的沟通。本周有两个插件经受了大幅打磨，它们都相当受欢迎，所以我们建议你更新。更新方式很简单：自建 Grafana 用 `grafana-cli` 工具，Hosted Grafana 一键即可。

### Zabbix App 插件

Zabbix App 插件刚拿到一次大更新，主要变更如下：

- Direct DB Connection 支持 PostgreSQL
- Triggers 查询模式：可以按 group、host 和 application 统计活跃告警数（#141）
- `sortSeries()` 函数，按名字对多条时间序列排序（#447，感谢 @mdorenkamp）
- `percentil()` 函数（感谢 @pedrohrf）
- Zabbix System Status 示例 dashboard

**立即更新**

> 💡 **译注**：Triggers 模式为什么非要直连数据库？因为它问的是「现在一共有多少条告警处于触发状态」，这个数字要遍历 Zabbix 全部触发器的当前状态才能算出来；而 Zabbix API 每次调用都有开销、还受查询限流约束，主机一多就会退化成几百次串行请求。绕过 API 直接读 PostgreSQL 里的历史表与触发器状态，等于把「多次远程调用」换成「一次 SQL」。代价是插件从此绑定了 Zabbix 的库表结构，Zabbix 升级改了表就得跟着改——这也是 Direct DB Connection 始终只是一个可选连接方式的原因。

### Worldmap 面板

Worldmap 面板也迎来了新版本：

- 关掉了鼠标滚轮缩放：滚动页面时太容易误放大。现在放大地图要双击，或者按住 shift 拖拽框选一块区域。
- 支持与新的数据源集成：Dynamic JSON endpoint（#103，感谢 @LostInBrittany）。
- 修复了阈值中使用浮点数的问题（#79，感谢 @fabienpomerol）。

**立即更新**

## 即将举行的活动

写代码之余，我们喜欢演讲、赞助和参加各种会议与 meetup。11 月我们排了几场很棒的分享，希望能在其中一场见到你！

- **11.1.17 | 纽约** —— Cloud Native in the Datacenter: Why, How & Who。Raj Dutt 参与圆桌讨论：和 Cloud Native Computing Foundation、Packet 一起聊聊在自有或非「公有云」数据中心里跑云原生时的成功案例、失败教训、动机与实战挑战——包括裸金属、托管机房、私有云、特殊硬件或网络环境，以及合规与安全导向的部署。
- **11.7.17 – 11.10.17 | 瑞典 Malmö** —— Øredev。Carl Bergquist：Monitoring for Everyone。产品开始产生价值之后，你自然会想确认系统是否按预期运行、性能是否符合预期——这就是监控的起点。可到底什么是监控？有哪些监控工具？它们最近又是怎么演进的？
- **11.14.17 | 旧金山** —— InfluxDays。Dan Cech：Data Visualization & Alerting with Grafana。用 Grafana 搭配 InfluxDB 做出有说服力的数据可视化，并顺手把基于这份数据的告警与通知接进来。

## 本周推文

我们每周都会翻一遍 Twitter，找一个有意思、好看的 dashboard 展示出来！#monitoringLove

> Cool #Dashboards with #Grafana #Icinga2 #Graphite #NOC #Monitoring #Security https://t.co/cGXQS5EDXW pic.twitter.com/QqoFcA0E2S
>
> —— Quality NOC S.L. (@QualityNoc) 2017 年 10 月 23 日

很漂亮——但 dashboard 本来就是用来分享的！你应该把它上传到我们那份 Icinga2 dashboard 列表里。

## Grafana Labs 正在招人！

我们热爱开源软件，也乐于迎接复杂挑战、去构建未来。我们的代码来自世界各地，我们也喜欢和社区一起工作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

**查看我们的开放职位**

## 我们做得怎么样？

又一周过去了！告诉我们我们做得如何：在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_19&pg=timeshiftgrafanabuzz-1w-issue-19&plcmt=in-text)发帖。帮我们把这份周报做得更好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_19&pg=timeshiftgrafanabuzz-1w-issue-19&plcmt=in-text)。

---

## 总结

- **4.6 的四项能力各自改动了不同的一段**：Postgres 数据源动的是「取数」，Annotation 动的是「事件层」，CloudWatch 告警动的是「后端求值」，Prometheus 查询编辑器只是浏览器里的输入体验——升级前想清楚自己要的是哪一段。
- **SQL 数据源的隐性成本在查询本身**：时间列和 `$__timeFilter` 宏是硬要求，写漏了就是一次全表扫描；面板越复杂，这个坑越容易被忽视。
- **直连数据库是性能与耦合的交换**：Zabbix 的 Triggers 模式靠直连 PostgreSQL 把多次 API 调用压成一条 SQL，换来的是对库表结构的依赖，升级 Zabbix 前要先确认插件还认识新表。
- **插件的「默认值」往往比「新特性」更能说明设计取舍**：Worldmap 宁可牺牲滚轮缩放的便利，也要避免页面滚动误触——交互里最贵的从来不是功能缺失，而是误操作。
- 一句话：这一周的产品增量是「Grafana 能查更多东西」，插件增量是「查得更快、更不容易误触」，两件事都指向同一个方向——让 dashboard 离真实数据更近一步。
