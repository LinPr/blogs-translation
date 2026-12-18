# timeShift(GrafanaBuzz, 1w) 第 14 期：4.5.2 补丁、SQL 数据源的前夜与被 4.5 打断的插件

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 14
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-14/
> 发布日期：2017-09-23

---

## 核心要点

- **Grafana 4.5.2 是纯补丁版**：只修 Graphite 数据源、HTTP API 与 templating 三处问题，没有新功能，也不带新面板。
- **新的 MySQL 数据源将在 9 月 26 日都柏林 Percona Live Europe 首次公开演示**，同场还有 Grafana 5.0 的预告——SQL 直连是 5.0 之前最受关注的一块拼图。
- **Postgres 数据源由社区 PR 送来**：Sven Klemm 提交的实现推进很快，而 Postgres 数据源已在 Grafana 5.0 的 roadmap 上，等于内建与社区两条线同时朝 SQL 走。
- **本周 5 个插件更新中至少 2 个是为修 Grafana 4.5 的 breaking change**（Discrete Panel、Alarm Box Panel），外加 1 个新插件，说明 2017 年的插件与主版本是强耦合的。
- **新插件 LinkSmart HDS** 把开源 IoT 平台 LinkSmart 的历史数据存储接进 Grafana，面向的是「传感器越装越多、数据越攒越大」的存储/查询/聚合场景。
- **GrafanaCon EU 的 CFP 仍然开放**，欢迎各种长度的技术与非技术演讲，以及现场 demo。

## 导读

这一期周报的产品侧信息量很小：只有一个 4.5.2 补丁，修的还是 Graphite、HTTP API 和 templating 三件旧事。真正的看点在两条暗线上——一条是 SQL 数据源，Grafana Labs 要在都柏林 Percona Live 上首次演示新的 MySQL 数据源，同时社区已经把 Postgres 数据源的 PR 递了上来，两条路线都指向「让 Grafana 直接查关系型数据库」；另一条是插件生态，本周更新的五个插件里有两个是在修 Grafana 4.5 引入的 breaking change，这解释了为什么那个年代的插件必须盯着主版本号升级。读完你能知道 5.0 之前 Grafana 要补哪块短板、为什么插件会被主版本打断，以及这周社区又拿 Grafana 画了什么。

---

夏天正式翻篇了，但 Grafana Labs 这边很兴奋。下周整个团队会聚到瑞典斯德哥尔摩，讨论 Grafana 5.0、GrafanaCon EU，并定下其他目标。如果你要去都柏林参加 Percona Live Europe 2017，别错过 9 月 26 日（周二）Grafana 开发者 Daniel Lee 的演讲——他会展示新的 MySQL 数据源，并剧透一下 Grafana 5.0。

那么，希望你喜欢这一期 TimeShift！

## 最新版本

**Grafana 4.5.2 现已发布**，包含针对 Graphite 数据源、HTTP API 与 templating 的多项修复。

想了解最新版本具体修了什么，请看 release notes。

**立即下载 Grafana 4.5.2**

> 💡 **译注**：补丁版的修复清单本身就是一份「哪里最容易坏」的地图。Graphite 是 Grafana 最早支持、也最复杂的数据源之一，它的查询函数与渲染参数经常在重构中被碰坏；HTTP API 是所有人做自动化（Provisioning、CI 里建 dashboard、对接自建门户）时唯一的入口，它一坏就是一批脚本静默失败；templating 则是 dashboard 里变量与重复面板的底座，坏了表现为「图还在、但变量下拉框选不动」。这三块恰好覆盖了「数据进来」「配置进来」「界面能用」三条链路——所以哪怕是补丁版，也值得跟一次，尤其当你重度依赖 API 做自动化时。

## 来自博客圈

[**一套面向 Docker 宿主机、容器与容器化服务的监控方案**](https://stefanprodan.com/2016/a-monitoring-solution-for-docker-hosts-containers-and-containerized-services/)：Stefan 在找一个可自托管的开源监控方案。面对越来越多的开源 TSDB，他讲了自己为什么选 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-14&plcmt=in-text)，并完整走了一遍他如何监控 Docker 宿主机、容器与服务。

[**用 ES、Beats、Logstash 和 Grafana 做实时 API 性能监控**](https://medium.com/aubergine-solutions/real-time-api-performance-monitoring-with-es-beat-logstash-and-grafana-21f67655f41e)：随着 API 成为业务的核心，监控 API 性能变得极其重要。Hiren 最近为一个项目搭了实时的 API 响应时间监控，并分享了实施方案与配置。

[**在 GCP 与 Kubernetes 上监控 SSL 证书过期**](http://roobert.github.io/2017/09/13/Monitoring-SSL-Certificate-Expiry/)：这篇文章讲如何用 Prometheus 和 Grafana 自动监控 GCP 各项目中负载均衡器正在使用的 SSL 证书。

[**用 Prometheus 做 Node.js 性能监控**](https://blog.risingstack.com/node-js-performance-monitoring-with-prometheus/)：这是一份不错的监控入门材料，讲了监控是什么、哪些信号值得关注、如何做埋点，以及挑选监控工具时该考虑什么。

[**用 Grafana 和 MariaDB 做一个 DIY dashboard**](https://yipee.io/2017/09/diy-dashboard-with-grafana-and-mariadb/)：Mark 想试试 Grafana 新出的 beta 版 MySQL 支持，于是写了一篇短文，讲他怎么把 Grafana 和 MariaDB 用在一起。

[**用树莓派采集温度数据**](https://learnaddict.com/2017/09/19/collecting-temperature-data-with-raspberry-pi-computers/)：我们大多数人用监控来盯关键业务系统，但搭一套环境监控其实也是提升编程能力的有趣方式。

> 💡 **译注**：这六篇连起来读，能看出 2017 年 Grafana 用户面对的一个共同问题——「数据从哪来」。前四篇的答案都是 Prometheus：要么抓 Docker 与宿主机指标，要么抓 API 的响应时间，要么把证书到期时间做成一条可告警的序列，本质上都是「先把状态变成一条带时间戳的数字，再画」。而后两篇换了路子：MariaDB 那篇是冲着新 beta 的 MySQL 数据源去的，等于跳过导出器、直接查业务库；树莓派那篇则把监控从机房搬到了室内。两条路线的差别很实在——Prometheus 适合「指标天生可聚合」，SQL 直连适合「数据本来就在表里、不想再搭一套管道」，代价是查询压力直接落在业务库上。

## GrafanaCon EU 的 CFP 已开放

有一个大想法想分享？或者有一段短演讲、一个 demo 想展示？我们在征集各种长度、技术与非技术的演讲。提案一直在进来，但我们很乐意为你留一个讲位。

**我想在 GrafanaCon 演讲**

## Grafana 插件

这周值得重点提的插件更新不少，其中很多是 Grafana 4.5 的变更带来的。保持插件更新很重要，因为 bug 修复和新特性加得很频繁。我们已经把安装与更新的流程做得很简单：自建实例用 Grafana-cli，Hosted Grafana 上一键即可安装和更新。

下图是这一周里「插件更新」这件事的三方关系：Grafana 核心先改面板渲染契约，插件作者跟进适配并发版，用户侧才拿得到能用的面板——顺序反过来，结果就是白屏。

```
┌────────────────────┐             ┌───────────────────┐             ┌───────────────────┐
│ Grafana 核心       │             │ 插件作者          │             │ 你的实例          │
│ 4.5.x 发布         │     ──▶     │ 适配 breaking     │     ──▶     │ grafana-cli       │
│ 面板 API 契约变更  │             │ change 并发新版   │             │ update-plugin     │
└────────────────────┘             └───────────────────┘             └───────────────────┘
   面板渲染契约变了                  插件滞后于主版本                 装旧插件=白屏/报错
```

### 新插件

**Linksmart HDS Data Source** —— LinkSmart Historical Data Store 是一个新的 Grafana 数据源插件。LinkSmart 是一个用于开发 IoT 应用的开源 IoT 平台。IoT 应用要处理由越来越多传感器和其他设备产生的大量数据，而 Historical Datastore 就是用来存储、查询并聚合这些（时序）传感器数据的。

**立即安装**

> 💡 **译注**：这里的 Historical Datastore 值得单独说一句。IoT 场景的时序数据和运维指标长得不一样：设备数量多、单设备采样频率高、写入几乎只增不改，查询则常常是「某台设备某段时间的原始点」和「按小时/按天聚合后的趋势」混着来。所以这类存储的关键不在「能不能存」，而在两件事——写入能否扛住持续的追加、聚合能否在查询时下推到存储侧而不是全量拉回 Grafana。判断一个 IoT 数据源插件好不好用，看它支不支持服务端聚合就够了。

### 更新的插件

**Simple JSON Data Source** —— 修复了查询编辑器里的一个 bug。

**更新**

**Stagemonitor Elasticsearch App** —— 若干小改动，并把版本号对齐到 StageMonitor 的版本号。

**更新**

**Discrete Panel** —— 修复 Grafana 4.5 引入的 breaking change。

**更新**

**Status Dot Panel** —— 这个版本做了一处小的 HTML 更新。

**更新**

**Alarm Box Panel** —— 修复 Grafana 4.5 引入的 breaking change。

**更新**

> 💡 **译注**：两个面板同时因为「4.5 的 breaking change」发版，这不是巧合。2017 年的 Grafana 面板插件跑在浏览器里，直接依赖核心暴露的渲染与数据接口，核心一改签名或改数据结构，面板不会报「不兼容」，而是安静地画不出来或者抛异常——用户看到的是「面板空了一块」，作者才在 issue 里知道要适配。这就是那几年插件必须跟主版本一起升的原因，也是后来 Grafana 推动插件走独立 SDK、加版本校验的动力：让不兼容在加载时就暴露，而不是在渲染时。

## 本周 MVC（最有价值贡献者）

每周我们都会介绍一位对 Grafana 或其周边生态做出贡献的人，感谢他们让开源软件变得更好。

Sven Klemm 提交了一个 PR，为 Grafana 增加新的 Postgres 数据源，并且在实现各方提出的修改建议时非常迅速。Postgres 数据源在我们的 Grafana 5.0 roadmap 上，所以这个 PR 帮了大忙。谢谢 Sven！

## 本周推文

我们每周都会翻一遍 Twitter，找一个有意思、好看的 dashboard 展示出来！#monitoringLove

好吧，Grafana 确实挺不错 <https://twitter.com/SharkWipf/status/910554793093369856>

> 好吧，Grafana 确实挺不错 pic.twitter.com/hbTAh6LF51
>
> —— Sebastiaan (@SharkWipf) 2017 年 9 月 20 日

很高兴你觉得 Grafana 有用！不过我们对午夜前那个 annotation 很好奇 :)

## 我们需要你的帮助

上周我们宣布了一个正在做的实验，现在需要你的帮助！你有没有一块自己很喜欢的图——因为数据本身漂亮，或者因为它提供了有趣的信息？请联系我们。在 Twitter 上发给我们，或者邮件发一张截图，我们会告诉你这个有趣的实验是什么。

**我想帮忙**

## Grafana Labs 正在招人！

我们热爱开源软件，也乐于迎接复杂挑战、去构建未来。我们的代码来自世界各地，我们也喜欢和社区一起工作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

**查看我们的开放职位**

## 我们做得怎么样？

你怎么看？希望在这里看到什么？在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_14&pg=timeshiftgrafanabuzz-1w-issue-14&plcmt=in-text)发帖。帮我们把这份周报做得更好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_14&pg=timeshiftgrafanabuzz-1w-issue-14&plcmt=in-text)。

> 💡 **译注**：读这类 2017 年的周报，最有价值的不是当时的发布公告，而是「问题形状」的留存——插件兼容、SQL 直连的取舍、IoT 时序数据的聚合下推，这三件事在 Grafana 后来的版本里都还在被反复处理，只是换成了更明确的机制（插件签名与版本校验、backend 数据源插件、Mimir/Loki 这类专用后端）。把当年的临时方案和今天的正式机制对着看，比单读一篇新功能公告更能理解这个项目为什么会变成现在这样。

---

## 总结

- **4.5.2 的修复范围就是它的价值边界**：Graphite、HTTP API、templating 三块分别对应「数据进来」「配置进来」「界面能用」，全中才值得升级；如果你只画 Prometheus 图、也不碰 API，这一版对你可以忽略。
- **SQL 数据源是 5.0 之前的主战场**：MySQL 由官方在 Percona Live 首次演示，Postgres 由社区 PR 补位，两条线合起来意味着 Grafana 正在从「时序数据库的前端」变成「能直接查业务库的前端」——代价是查询压力从专门的 TSDB 转移到业务数据库，落地时要想清楚谁来扛这些查询。
- **插件与主版本强耦合是 2017 年的结构性缺陷**：Discrete Panel 与 Alarm Box Panel 同时因 4.5 的 breaking change 发版，说明不兼容是静默发生的；升级顺序应当是「先升核心，再逐个升插件」，反过来极易出现面板白屏。
- **周报里的社区文章是最实用的部分**：六篇里有四篇其实在回答同一个问题——指标从哪来。Prometheus 适合天生可聚合的指标，SQL 直连适合数据已在表里的场景，选错路线比选错面板的代价大得多。
