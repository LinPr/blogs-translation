# timeShift（GrafanaBuzz，周报）第 77 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 77
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-77/
> 发布日期：2019-01-26

---

## 核心要点

- 版本没有变化，仍是 **Grafana v5.4.3**，本期把上周的技术亮点与 5 项 bug 修复原样重贴，说明这周没有新补丁。
- **Azure Monitor 数据源插件进入 public preview**，Grafana 里终于能直接查 Azure Monitor Log Analytics 的日志，不必再绕到别的工具。
- 本期 6 篇社区文章里有 3 篇是系列续作（Java 监控第二部分、SCCM dashboard 系列、Azure Monitor 系列），说明 Grafana 相关内容正在被写成结构化教程而非零散技巧。
- 案例跨度从 Fitbit 手环数据到 Hyperledger Sawtooth 区块链性能指标，同一套 dashboard 语法能覆盖个人量化与联盟链运维两端。
- 演讲资源方面，Loki 作者 Tom Wilkie 将在 FOSDEM（2 月 2–3 日）与 GrafanaCon LA（2 月 25–26 日）讲同一主题。

## 导读

这是 timeShift 周报第 77 期。它属于典型的「生态速览」：一张发布说明截图、六条带链接的社区文章、一条插件/招聘/推文的边角信息。它回答的问题是「这一周又有哪些人把 Grafana 用到了什么奇怪或硬核的地方」。最值得记的是 Azure Monitor Log Analytics 进入 public preview——这补上了 Grafana 在「云厂商托管日志」这块的入口，也让「一个 Grafana 同时看自建 Prometheus 和云上日志」成为可行方案。读完你能拿到一份按难度分层的阅读清单：想入门就看视频和 Java 系列，想看极限玩法就看 blockchain 和 Fitbit。

---

### 欢迎回到 TimeShift

我们补充了 [GrafanaCon LA](https://grafanacon.org) 即将进行的演讲的更多信息，看着议程逐渐成形，我们很兴奋。趁最后的机会拿下门票，2 月 25–26 日来参加两天的精彩演讲与动手 workshop。

本周我们很高兴分享这些文章：如何在 Grafana 中查看 Azure Monitor Log Analytics 数据、一个可视化 Fitbit 数据的概念验证、如何快速上手 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-77&plcmt=in-text)，以及更多。

看到我们漏掉的文章？[联系我们](mailto:hello@grafana.com)。

#### 最新稳定版本：Grafana v5.4.3

**技术亮点**

- **Docker**：为 ARMv7 和 ARM64 构建并发布 Docker 镜像 #14617，感谢 @johanneswuerbach
- **后端**：升级到 golang 1.11.4 #14580
- **MySQL**：仅在必要时才更新 MySQL 数据库中的 session #14540

**Bug 修复**

- **告警**：非法的 frequency 会导致告警调度器中出现除零 #14810
- **Dashboard**：时间范围变化时，dashboard 链接不更新 #14493
- **限制**：每个 org 支持超过 1000 个数据源 #13883
- **后端**：修复 orgId=0 时登录用户应返回活跃 org id 的问题 #14574
- **Provisioning**：为 provisioned dashboard 的用户 DTO 补上 orgId #14678

**立即下载 Grafana v5.4.3**

#### 博客圈精选

[**Grafana 中的 Azure Monitor 日志——现已进入 public preview**](https://azure.microsoft.com/en-us/blog/azure-monitor-logs-in-grafana-now-in-public-preview/)：[Azure Monitor 数据源](https://grafana.com/plugins/grafana-azure-monitor-datasource?pg=timeshiftgrafanabuzz-1w-issue-77&plcmt=in-text)插件的最新更新让你可以在 Grafana 中查看 Azure Monitor Log Analytics 数据。看看有哪些新东西、如何上手，并深入[文档](https://docs.microsoft.com/en-us/azure/azure-monitor/platform/grafana-plugin?toc=%2Fazure%2Fazure-monitor%2Ftoc.json)了解更多。

[**[视频] 用 Prometheus 和 Grafana 搭起服务器监控**](https://www.youtube.com/watch?v=4WWW2ZLEg74)：在这段视频演示里，你会学到如何安装和配置 Prometheus，并导入一个现成的 Grafana dashboard，快速把服务器指标可视化出来。

[**用 Prometheus 和 Grafana 监控 Java 应用：第二部分**](http://blog.klocwork.com/open-source/monitoring-java-applications-with-prometheus-and-grafana-part-2/)：第二部分讲如何把 Prometheus 接到 Grafana 上并搭建第一个 dashboard。想看怎么把指标送进 Prometheus，请翻阅[第一部分](http://blog.klocwork.com/open-source/monitoring-java-applications-prometheus-grafana-part-1/)。

[**用 Telegraf 和 Grafana 分析 Fitbit 数据**](https://mike-greene.com/blog/2019/1/21/analyzing-fitbit-data-with-telegraf-grafana)：Michael 做了一个概念验证，用来采集他 Fitbit Blaze 的数据并在 Grafana 中可视化。这篇文章把脚本和配置都摆出来了，你可以自己试。

[**用 Grafana 看 Hyperledger Sawtooth 区块链的性能指标**](https://www.hyperledger.org/blog/2019/01/25/hyperledger-sawtooth-blockchain-performance-metrics-with-grafana)：学习如何配置 Grafana 来展示 Sawtooth 与系统统计信息，并查看所有可用指标的列表。

[**用于 SCCM 的 Grafana dashboard**](https://sccm-zone.com/grafana-sccm-dashboard-part-1-d0af56e94cab)：一个多部分系列，覆盖 Microsoft System Center Configuration Manager（SCCM）的 Grafana dashboard 安装与配置。

> 💡 **译注**：这期里 Azure Monitor Log Analytics 进入 public preview 是条容易被略过的消息，但它补的是 Grafana 数据源版图上的一块长期空缺。在此之前，Grafana 看日志主要靠 Loki 或 Elasticsearch，而用 Azure 的团队要么在 Azure 门户里看 Log Analytics，要么把数据导出再想办法——「指标在 Grafana、日志在门户」的割裂直接影响排障效率：看到一个尖峰，要换工具、换查询语言（PromQL 与 KQL 语法完全不同）才能查因果。插件打通后，指标与日志能落在同一张 dashboard 的同一个时间轴上，这才是「关联排查」的前提。也要注意它的边界：public preview 意味着接口可能变、覆盖范围可能不全，生产环境的告警链路不要急着压上去。

> 门票有限，先到先得！
>
> 2019 年 2 月 25–26 日，来加州洛杉矶参加为期两天的演讲与深度 workshop，主题覆盖 Grafana 与开源监控生态。了解 Grafana 以及新的/即将推出的功能与项目（*咳咳* Grafana Loki *咳咳*），还有 Prometheus、Graphite、InfluxDB、Kubernetes 等更广阔的生态。
>
> 注册 GrafanaCon
>
> GrafanaCon LA 将于 2019 年 2 月 25–26 日举行，第二天排满了围绕 TSDB 的专题和动手 workshop。你可以学到如何把 Grafana 用到极致、如何扩展 Grafana 的可视化能力，并直接跟专家上手练。我们还安排了一场 IoT 专场，可以亲手做传感器数据可视化。这会非常过瘾，趁票还没卖完赶紧拿下！
>
> 课程将涵盖这些主题：
>
> 感谢我们的赞助商，让这场大会得以举办！

#### Grafana Labs 正在招人

我们以 2019 年的招聘季开局，带来了若干新职位！如果你做技术客户支持，或者想看看我们所有开放职位，请访问我们的招聘页面。

**查看全部开放职位**

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 小测验：你觉得这张 #Grafana 指标图里发生了什么？#art —— ᴡɪʟᴅɪꜱʜ ꜱᴜᴍʙɪɴᴏ 🛴 (@sum_ballER) 2019 年 1 月 24 日
>
> 我觉得你这是把 Grafana 玩成了万花尺（Spirograph）。

#### 我们做得怎么样？

我们一直想让 TimeShift 更好。如果你有反馈，请告诉我们！发邮件、发推，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_77&pg=timeshiftgrafanabuzz-1w-issue-77&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_77&pg=timeshiftgrafanabuzz-1w-issue-77&plcmt=in-text)。

## 总结

- 本期无新版本，发布说明与上周完全相同（仍是 v5.4.3）。读周报时这是正常现象：周报节奏是每周一期，而补丁发布按需，两者并不同步，别把重复的发布说明当成第二次发布。
- Azure Monitor Log Analytics 进入 public preview 是本期实质进展。价值在于「指标与日志同屏」，但 preview 状态意味着接口和覆盖范围都可能变，不适合立刻承载生产告警。
- 六篇文章里有三篇是系列续作，这个比例说明 Grafana 的教学内容正在从「单篇技巧」走向「结构化课程」——对读者是好事（有路径可循），对作者则意味着维护成本（续作需要保持上下文一致）。
- 案例的跨度值得注意：Fitbit 是个人量化、Sawtooth 是联盟链出块性能、SCCM 是企业桌面管理。同一个可视化工具能横跨这三端，靠的是「数据源可插拔 + 面板可组合」这个设计，而不是某个特定领域的深耕。
- 想快速上手的人可以按这条路径走：先看那段 Prometheus + Grafana 视频建立整体印象，再跟 Java 监控两篇走一遍「采集 → 存储 → 展示」全链路，比一上来就啃配置文档有效。
