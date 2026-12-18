# timeShift（GrafanaBuzz，周报）第 50 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 50
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-50/
> 发布日期：2018-06-23

---

## 核心要点

- timeShift 周报满一周年，本期是第 50 期。
- **Grafana 5.2.0-beta3** 发布：新增「导入 dashboard 到指定 folder」（#10796）；所有 rpm 包应签名（#12359）；含一条针对 viewer 角色 API key 的**重要安全修复**（#12343）；另有 15 项面板、单位、告警、数据源与部署层面的修复。
- 单位系统新增 W/m2（能量）、l/h 与 litre/min、milliLitre/min（流量）、kPa（压力），明显是往工业/能源场景补。
- Flux 数据源插件在 InfluxDays London 现场发布，演讲者是 David Kaltschmidt；同期核心开发者 Marcus Efraimsson 提交了 graph 面板的 X 轴时间阈值着色 PR（#12371）。
- 插件侧 1 新 4 更新：新增 Radar Graph Panel（基于 Chart.JS），SimpleJson 数据源加入 ad-hoc 过滤，Boom Table、GLPI App、Clock Panel 各有改动。
- 活动清单覆盖莫斯科 Zabbix Meetup、TimeSeries Boston、PromCon 2018、2018 Sensu Summit 四场。

## 导读

这是 timeShift 周报第 50 期，也是它满一周年的那期。内容是标准的周报三件套，但 5.2.0-beta3 的变更清单信息密度很高：它把安全修复、rpm 包签名、面板交互细节（面板标题不换行、保存防双击、add-panel 搜索框自动聚焦）混在一起，同时暴露出一个方向——新增的单位 W/m2、l/h、kPa 说明 Grafana 正在认真对待能源与工业场景。博客圈部分给了 Flux 插件的现场发布视频和一条还没合并的 PR，能看到「特性从哪来」的过程。读完你能判断 beta3 是否值得升级、哪些修复与自己的部署环境相关，也能理解 2018 年中 Grafana 在产品化上的取向。

---

### 欢迎回到 TimeShift

**TimeShift 满一岁啦！** 我真心希望你们读这些周报的乐趣，不亚于我写它们的乐趣。本周有 Grafana v5.2.0-beta3 的消息、一堆插件更新要分享，还有你每周固定的近期博客文章。

有想在后续 TimeShift 里推荐的文章？[联系我们](mailto:hello@grafana.com)。

#### 最新 beta 版本：Grafana 5.2.0-beta3

**新特性**

- Dashboard：支持把 dashboard 导入到指定 folder #10796

**小幅更新**

- 构建：所有 rpm 包都应签名 #12359
- 权限：针对 viewer 角色 API key 的**重要安全修复** #12343
- Dashboard：修复面板标题换行的问题 #11074
- Dashboard：防止保存 dashboard 时的双击 #11963
- Dashboard：为 add-panel 搜索框加自动聚焦 #12189，感谢 @ryantxu
- 单位：W/m2（能量）、l/h（流量）与 kPa（压力）#11233，感谢 @flopp999
- 单位：Litre/min（流量）与 milliLitre/min（流量）#12282，感谢 @flopp999
- 告警：修复 Microsoft Teams 告警通知器在移动端的通知 #11484，感谢 @manacker
- Influxdb：增加对 mode 函数的支持 #12286
- Cloudwatch：修复错误时间范围设置引发的 panic #12199
- Auth Proxy：改为白名单代理 IP 而非客户端 IP #10707
- 用户管理：确保用户始终被分配一个当前 org #11076
- 快照：修复标注未被正确提取、导致标注渲染错误的问题 #12278
- LDAP：允许在 group_search_filter_user_attribute 与 member_of 中使用 DN #3132，感谢 @mmolnar
- Graph：修复图例小数精度计算 #11792
- Dashboard：导出 dashboard 时确保处理折叠行中的面板 #12256

欢迎试用这个新的 beta 版本并告诉我们你的想法。看看 Grafana v5.2 的全部新内容。

**立即下载 Grafana 5.2.0-beta3**

#### 博客圈精选

[**Grafana 与 Flux**](https://www.youtube.com/watch?v=oZYXQPNR8Bc)：David Kaltschmidt 最近在 InfluxDays London 讲了 Grafana 里对新的 Flux（原 IFQL）的支持。在这段演讲视频里，David 简要介绍了这门语言的特性和一个可用部署需要的各个部件。他还现场演示了 Grafana 里新的 Flux 数据源插件，并且在没有备份的情况下直接在台上发布了它！[试试这个新插件](https://grafana.com/plugins/grafana-influxdb-flux-datasource?utm_source=blog&utm_campaign=timeshift_50&pg=timeshiftgrafanabuzz-1w-issue-50&plcmt=in-text)，告诉我们你的想法。

[**graph 面板支持 X 轴（时间）阈值**](https://github.com/grafana/grafana/pull/12371)：Grafana 核心开发者 Marcus Efraimsson 提交了一个 PR，允许你给时间范围着色。这些范围被颜色标出来后，你可以扫一眼数据就识别出规律。它还需要一些打磨，但我们鼓励你试用并给出反馈。

[**VividCortex 与 Grafana：在一起更好**](https://www.vividcortex.com/blog/vividcortex-grafana-better-together)：现在你可以在 Grafana 里可视化 VividCortex 的数据了。Grafana 最受喜爱的特性之一是：不管你的数据在哪里，你都能在同一个 dashboard、甚至同一张图里把它可视化出来。Grafana 支持超过 [40 种数据源](https://grafana.com/plugins?type=datasource&utm_source=blog&utm_campaign=timeshift_50&pg=timeshiftgrafanabuzz-1w-issue-50&plcmt=in-text)，而且这个列表还在变长！

[**Prometheus 与 Grafana**](https://medium.com/@salohyprivat/prometheus-and-grafana-d59f3b1ded8b)：如果你是 Grafana 和 Prometheus 的新手，或者对整个监控领域都刚入门，这篇小文章会帮你把各个组件配置并安装进一个 Docker 容器，让你很快跑起来。

[**实时帆船性能 - Kafka（第 2 部分）**](https://www.rittmanmead.com/blog/2018/06/real-time-sailing-yacht-performance-getting-started-part-2/)：在这个连载里，Paul 从自己帆船的仪表上采集数据，以便在比赛时真实了解它的性能。第 2 部分给出架构的高层视图、如何搭建 Kafka，并附上帆船指标 dashboard 的预览。也可以读[第 1 部分](https://www.rittmanmead.com/blog/2018/01/real-time-yacht-performance/)和[稍微退一步（第 1.1 部分）](https://www.rittmanmead.com/blog/2018/06/real-time-sailing-yacht-performance-stepping-back-a-bit-part-1-1/)。

#### Grafana 插件

本周有一批插件更新，外加一个新的图表面板插件。我们已经把插件的安装和更新做得很简单——自建 Grafana 用 grafana-cli 工具，Hosted Grafana 一键更新。

**新插件**

- **Radar Graph Panel** —— 这个新面板用 Chart.JS 库绘制雷达图。

**更新插件**

- **SimpleJson Data Source** —— 感谢 @DracoBlue，SimpleJson 数据源增加了对 adhoc 过滤的支持。

- **Boom Table Panel** —— 这个最新版本做了几处 UI 调整：
  - 可以给 pattern 命名
  - 可以禁用一个 pattern
  - 可以反转背景色并变换 pattern 中的值

- **GLPI App** —— 用于 GLPI 问题跟踪系统的这个 app 得到以下更新：
  - 不选择日期字段也能拿到查询计数
  - 修复了接收到未格式化为字符串的整数值时的报错
  - 修正了一些拼写错误

- **Clock Panel** —— 感谢 @jareware，Clock 面板现在可以自定义倒计时的格式。

#### 我们在招人！

我们正在纽约 / 斯德哥尔摩以及远程岗位招聘有热情、有才华的工程师！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！

查看我们的开放职位。

> 💡 **译注**：beta3 清单里最该单独拎出来的是「viewer 角色 API key 的重要安全修复」(#12343)。Grafana 的 API key 绑定角色，viewer 本应只读；如果这条鉴权在某个路径上没生效，持有 viewer key 的调用方就能执行超出权限的操作——这类越权问题在 Grafana 挂在公网、或 dashboard 对外分享的组织里尤其危险。同理，「Auth Proxy 改为白名单代理 IP 而非客户端 IP」(#10707) 也是安全相关的行为变更：反向代理后面所有请求的客户端 IP 都是代理自身，用客户端 IP 做白名单等于没做，必须用代理 IP。升级到 beta3 时，这两条都可能改变现有鉴权行为。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**Zabbix Moscow Meetup 2018 | 俄罗斯莫斯科 - 2018 年 6 月 23 日**

下一场 Zabbix Moscow meetup 我们会有 5 个演讲：

- **如何高效使用 Zabbix**：Oleg Ivanivsky，Zabbix —— 了解如何定位问题、修复问题，以及总体上如何提升 Zabbix 的性能。
- **ElasticSearch 中的 Zabbix 事件**：Ilya Ableev，Badoo —— 用 ElasticSearch 存储事件（不是历史数据！）。
- **Grafana Zabbix 插件的新变化**：Alexander Zobnin，Grafana Labs —— 了解 Zabbix 插件的新特性，看看它内部是怎么实现的，并了解 Grafana 里的 SQL 数据源如何帮你提升作图性能。
- **Zabbix 4.0 详解**：Alexey Vladyshev，Zabbix —— 了解 Zabbix 4.0 的新功能，以及这些创新如何帮助日常工作；同时了解 4.2 与 4.4 的计划。
- **把 Zabbix 当作安全扫描器**：Nikolai Samosvat，QIWI —— 了解如何扫描整个基础设施的漏洞，并用 Zabbix 与 Vulners 自动化消除过程。

**TimeSeries Boston | 马萨诸塞州波士顿 - 2018 年 7 月 17 日**

Jacob Lisi：*Kubernetes 长什么样？用 Grafana 做性能监控与可视化* —— 监控 Kubernetes 对理解集群健康与性能至关重要，但哪些指标最该放进 dashboard、最该拿来告警？Jacob 会讲如何用 Grafana Kubernetes 插件和 PromQL 最有效地监控与可视化你的 Kubernetes 集群。讨论的话题包括：(1) 监控 Kubernetes 时该采什么、怎么采；(2) 如何把 Kubernetes 当作数据源，让你的 Grafana dashboard 更上一层；(3) 管理多集群时该怎么办。这些话题都会展开，帮大家把 Kubernetes 监控做到位。

**PromCon 2018 | 德国慕尼黑 - 2018 年 8 月 9–10 日**

PromCon 是一个连接全球 [Prometheus](https://grafana.com/oss/prometheus/) 用户与开发者的活动，用于交流知识、最佳实践并积累 Prometheus 使用经验。Grafana Labs 是晚宴与 diversity scholarship 的赞助方之一。更多细节稍后公布——希望能见到你！

**2018 Sensu Summit | 俄勒冈州波特兰 - 2018 年 8 月 22–23 日**

我们很自豪赞助今年的 Sensu Summit！来波特兰过夏天，向监控领域最敏锐的运维工程师们学一手！

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 你有没有过这样的需要：在 Grafana 图里把周末或非工作时间高亮并过滤出来？用我的 PR 你就能做到 #Pride @grafana #monitoringLove —— Marcus Efraimsson (@mefraimsson) 2018 年 6 月 21 日

正好赶上骄傲周 ;)

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_50&pg=timeshiftgrafanabuzz-1w-issue-50&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_50&pg=timeshiftgrafanabuzz-1w-issue-50&plcmt=in-text)。

## 总结

- beta3 里两条安全相关改动（viewer API key 越权修复、Auth Proxy 白名单对象改为代理 IP）会改变既有鉴权行为，升级前应先核对自己的反向代理与 API key 用法。
- 新增的 W/m2、l/h、kPa 等单位表明 Grafana 正把工业与能源场景当作一等公民，与同一时期「用 Grafana 运营水电站」这类案例互为印证。
- 「导入 dashboard 到 folder」(#10796) 是 5.2 少见的纯功能新增，对多团队共用实例的组织价值最大——它让 dashboard 的组织方式从扁平走向可分层。
- Flux 数据源插件的发布视频值得看：它演示了 InfluxQL 之外的第二条查询路径，也解释了为什么同一时期 InfluxDB 用户的数据源配置会分叉。
- 本周推文里的时间阈值着色，与博客圈那条 PR 是同一件事——周报里「刚提交的 PR」和「已发布的功能」经常混在一起，读时要注意区分成熟度。
