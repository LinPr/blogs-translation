# GrafanaCONline 2021：Grafana Labs 最新发布一览

> 原文标题：GrafanaCONline 2021: Your guide to the newest announcements from Grafana Labs
> 原文链接：https://grafana.com/blog/grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs/
> 发布日期：2021-06-09

---

## 核心要点

- 大会主线是 Grafana 8.0：新增 State timeline 面板，Time series 面板结束 beta 成为默认可视化，Library panels 让同一面板跨 dashboard 复用并自动同步更新。
- 插件目录（plugin catalog）支持在界面内安装、升级、卸载插件，全程无需重启服务端。
- 统一告警（unified alerting）把 Prometheus 告警与 Grafana dashboard 告警合并到一个页面，但**默认不启用**，需手动打开 feature toggle 触发迁移，旧告警仍保留支持。
- Grafana Enterprise 新增细粒度访问控制、数据源查询缓存（支持 Redis / Memcached / 内存）与更强的报表能力。
- Tempo 1.0 GA，Grafana Cloud Traces 同步 GA，免费层每月 50GB；Loki 侧给日志视图加上了分页。
- 首次公布 Grafana Machine Learning 早期访问计划，思路是只给用户关心的关键指标做预测与自适应告警，而不是对所有指标做 ML 再捞「洞察」。

## 导读

这篇文章是 GrafanaCONline 2021 的发布索引，回答的是「这一周 Grafana Labs 到底宣布了什么、哪些和我有关」。内容分成五块：Grafana 8.0 的可视化与面板、插件生态、企业版的安全与缓存、新的统一告警、以及 tracing / logs / 机器学习三条产品线。读完你会知道 8.0 里哪些是默认生效的、哪些需要主动开启（统一告警就必须 opt in），企业版的三项新能力分别解决什么问题，以及 Tempo 与 Machine Learning 在 2021 年中的成熟度。这是一篇公告合集，具体操作细节都在它链接的文档里。

---

除了社区成员分享各自用例的精彩演讲之外，[GrafanaCONline 2021](https://grafana.com/about/events/grafanacon/2021/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text) 还包含多场由 Grafana 团队带来的分享，讲 Grafana 的最新功能和用例。整周之内，我们会陆续揭晓新功能、用现场 demo 深入细节，并分享我们对 Grafana 未来的规划。

从新的可视化到大刀阔斧的性能改进，再到统一告警、细粒度访问控制这些呼声最高的功能，要分享的东西非常多。面对这么多新公告和新功能，我们希望你能清楚去哪儿了解细节。下面就是 Grafana Labs 最新发布的全指南。

## Grafana 8.0

在 Grafana 8.0 里，我们的目标是给用户提供新的、更好的数据可视化方式，让他们能更快开始工作，并与 dashboard 的交互更顺滑。这个版本包含全新的面板、插件更新、高级安全与认证特性、启动与加载性能改进等等。

### 用面板提供新的可视化方式

从 status history 到 histogram、从饼图到柱状图，Grafana 8.0 带来了快速而灵活的可视化能力，让你想怎么呈现数据就怎么呈现。

#### 新的 State timeline 面板

新的 State timeline 面板用于展示随时间变化的离散状态。基于字符串或布尔数据，用户可以把这个面板与新的 value mapping 功能配合使用，为每个取值分配颜色，让状态切换一目了然。

这个面板非常适合可观测性与工业场景——用户需要可视化 uptime、SLA 达标情况、传感器读数，或者任何随时间处于离散状态的东西。

#### Time series 面板成为默认可视化

Time series 图面板在 Grafana 7.4 中引入，现在已经结束 beta，成为默认的可视化选项。这是一个高性能可视化，为用户带来更好的性能、更强的一致性，以及自定义面板各个方面的能力。

#### Library panels（库面板）

随着组织里用户变多、dashboard 变多，把同一个面板放进多个 dashboard 的用例也会变多。把面板复制到不同 dashboard 一直是可以的，但没法在多个 dashboard 里复用同一个面板，并在改动时让所有地方自动更新。

Library panels 解决了这个问题：用户可以构建能在多个 dashboard 中使用的面板，之后对原始面板所做的任何更新都会自动应用到所有添加了该面板的 dashboard 上。

> 💡 **译注**：为什么这个功能在 2021 年是刚需？在此之前「共享面板」的实际做法是复制 JSON，而复制出的副本彼此之间没有任何关联——改一处就要人肉找出其余 N 处逐个改，随着 dashboard 数量增长，同一个指标会出现多种口径。Library panels 的本质是把面板的定义从 dashboard 文档里抽出来，变成一份被引用的独立资源，dashboard 只存引用 ID。代价也随之而来：改库面板会影响所有引用方，所以在共享库里做破坏性修改（改查询、删字段）前，得先确认谁在用它。

#### 新的 Panel Edit 特性

有了这么多额外的面板和可视化选项，我们希望让用户更容易地探索和配置可视化。为此我们对 Panel Edit UI 做了一些改进。

新的 Panel Edit 提供了更好的导航和可发现性：用户现在可以跨所有面板选项和 override 进行搜索。还新增了一个表格视图开关，让你可以快速以表格形式查看传给可视化的数据。

### 通过插件扩展 Grafana 的更多方式

#### 插件目录

用户现在可以利用插件目录轻松安装和管理 Grafana 插件。

- 对新用户来说，插件目录是浏览并安装 Grafana 所提供的大量插件的好地方。
- 现有 Grafana 用户可以用插件目录浏览更多插件、更新和卸载插件。

更省心的一点是：插件目录里的所有操作都不需要重启服务端。

#### 最近新增与改进的插件

新增和改进数据源插件，是 Grafana Labs 践行「提供开放、可组合的可观测性平台」承诺的关键一环。数据源插件通过 API 接入已有数据源，实时渲染数据，不需要你迁移数据。

一定要看看最近的一些插件，包括：

- [Salesforce](https://grafana.com/grafana/plugins/grafana-salesforce-datasource/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)（beta）
- [Jira](https://grafana.com/grafana/plugins/grafana-jira-datasource/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)
- [GitLab](https://grafana.com/grafana/plugins/grafana-gitlab-datasource/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)
- [Splunk Infrastructure Monitoring](https://grafana.com/grafana/plugins/grafana-splunk-monitoring-datasource/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)（原 SignalFx）

如果你已经在用 Grafana 插件，可以关注以下插件的新更新与改进：

- [AppDynamics](https://grafana.com/grafana/plugins/dlopes7-appdynamics-datasource/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)
- [Azure Monitor](https://grafana.com/grafana/plugins/grafana-azure-monitor-datasource/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)
- [Elasticsearch](https://grafana.com/docs/grafana/latest/datasources/elasticsearch/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)
- [Graphite](https://grafana.com/grafana/plugins/graphite/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)
- [Jaeger](https://grafana.com/docs/grafana/latest/datasources/jaeger/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)

### 安全与认证

在 8.0 中，Grafana Enterprise 用户可以通过细粒度访问控制、查询缓存和改进的报表等新功能，获得更高的安全性和更强的用户管控。

#### 细粒度访问控制

Grafana Enterprise 现在包含细粒度访问控制，让管理员决定谁能做什么，确保组织内的用户在 Grafana 各处都拥有合适的访问级别。

具体来说，管理员可以添加或移除这类权限：

- 允许创建报表
- 允许读取统计信息或授权详情
- 拒绝创建本地用户

当你的权限模型不适配 Grafana 自带的标准角色时，这个功能就非常有价值。

#### 数据源查询缓存

Grafana 现在会缓存后端数据源查询的结果，消除不必要的重复查询，降低 dashboard 加载时间——同时也降低成本。

查询缓存会在一段时间内保存结果，这样下一个加载 dashboard 或执行查询的用户就省掉了一次到数据源的往返。这意味着 dashboard 更跟手、成本更低，用户也更不容易撞上限流、为不必要的查询付费。它可以在全局或按数据源配置，并可与 Redis、Memcached 或内存缓存配合工作。

查询缓存对以下 Grafana Enterprise 客户尤其有用：

- 基于日志计算的指标，例如 Splunk、Elastic、Cloudwatch 等
- 来自 Oracle、Postgres 等 SQL 数据源的大数据库查询
- 故障期间的 dashboard，会被大量用户在同一时刻打开
- 刷新频率很高的重查询

#### 报表

Grafana Enterprise 客户会注意到一些新工具，它们让报表更精准，也帮助报表接收者以更可交互的方式探索数据。现在，借助 Grafana Enterprise 的报表功能，用户可以：

- 为报表选择模板变量
- 把表格面板导出为 CSV 文件
- 从报表链接回它在 Grafana 中的原始 dashboard
- 用改进后的 UI 更轻松地创建报表
- 在报表中包含重复的面板与 row

### 进一步了解并开始使用 Grafana 8.0

- 6 月 9 日太平洋时间 9:00（美东 12:00，UTC 16:00）参加 [Grafana 8.0 深入解读专场](https://grafana.com/go/grafanaconline/2021/grafana-8/?pg=blog&plcmt=in-text)，看 demo 并了解更多。
- 阅读关于 Grafana 8.0 发布的[博客文章](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)。
- 在我们[新的 Grafana Play dashboard](https://play.grafana.org/d/YI95GyqMz/1-new-features-in-v8-0?orgId=1)里看看 v8 有哪些新东西。
- 今天就可以[下载 Grafana 8.0 或在云上试用](https://grafana.com/get/?utm_source=blog&utm_campaign=v80&pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)。
- 升级 Grafana 安装的更多信息请参考[升级文档](https://grafana.com/docs/grafana/latest/installation/upgrading/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)。

## 告警

过去几年里，告警一直是 Grafana 社区最期待、呼声最高的功能之一，所以我们很高兴分享全新的统一 Grafana 告警。

新的 Grafana 8 告警把 Prometheus 告警和 Grafana dashboard 告警合到一起，集中在一个页面上查看和管理，包括在同一个界面里更新和编辑告警。这意味着不再需要在不同的告警和 dashboard 之间来回跳转才能找到正确的信息和更新——所有告警信息都在一个直观、可搜索的视图里。

这些新的集中式功能既适用于使用传统 Grafana dashboard 告警的用户，也适用于更复杂的 Prometheus 后端告警。

此外，Grafana 告警现在为所有 Grafana 用户和数据源提供统一的告警能力——无论你用的是开源版，还是 Grafana Labs 的 Enterprise 与 Cloud 栈。

在这个版本里，Grafana 仍然支持旧的 Grafana 告警。要使用新的告警体验，用户必须主动选择加入并启用 feature toggle，以触发相应的迁移。请阅读文档了解[如何启用该功能](https://grafana.com/docs/grafana/next/alerting/unified-alerting/opt-in/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)以及会发生哪些变化。

> 💡 **译注**：为什么统一告警要放在 feature toggle 后面、而不是直接切换？因为两者的数据模型根本不同：dashboard 告警把规则挂在面板上、一个面板一条规则，状态存在 Grafana 自己的数据库里；Prometheus 告警的规则是外部服务里的表达式，状态由 Prometheus 与 Alertmanager 维护。合并意味着要把前者「翻译」成后者那套以查询和表达式为中心的模型，包括静默、通知策略、告警分组这些语义对齐。迁移一旦有偏差，后果是在故障时漏报或重复通知——这是少数不能靠「升级后再说」蒙过去的变更，所以官方选择让用户自己挑时间、自己确认迁移结果。

### 进一步了解并开始使用 Grafana Alerting

- 6 月 16 日太平洋时间 9:00（美东 12:00，UTC 16:00）参加 [Grafana 告警的下一步专场](https://grafana.com/go/grafanaconline/2021/alerting/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)，看 demo 并了解更多。
- 阅读[文档](https://grafana.com/docs/grafana/next/alerting/unified-alerting/opt-in/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)了解如何启用 Grafana 告警。
- 今天就可以试用[云端的 Grafana 告警](https://grafana.com/get/?utm_source=blog&utm_campaign=v80&pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)。

## 追踪

### Tempo 随 v1.0 正式 GA

在开场主题演讲中，我们宣布 Grafana Tempo 1.0 现已可用。Grafana Tempo 于 2020 年 10 月在 Grafana ObservabilityCON 上发布，它为分布式追踪带来了一种全新而彻底不同的思路：只使用对象存储来高效、可扩展地保存 trace。

借助 Grafana Tempo，用户能够更深入地分析自己的可观测性数据，并精确定位特定的 trace，从而回答诸如「这位客户的查询为什么慢？」「一个偶发 bug 又出现了，我能看到那一次具体的 trace 吗？」这样的问题。通过日志和 exemplars 发现 trace，再按 ID 把 trace 存进 Tempo，组织既能获得对应用更清晰的可见性，又能同时降低基础设施支出。

### 免费获得 Grafana Cloud Traces！

除 Tempo 1.0 之外，我们还宣布 Grafana Cloud Traces 正式可用，它在我们全托管的 [Grafana Cloud 可观测性栈](https://grafana.com/products/cloud/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)里把 trace 与 metrics、logs、dashboard 整合在一起。在 Grafana Cloud 的免费层里，用户可以免费分析最多 50GB 的 trace。

### 进一步了解并开始使用追踪

- 6 月 10 日太平洋时间 9:00（美东 12:00，UTC 16:00）参加[《用 Grafana Tempo 做开源分布式追踪》专场](https://grafana.com/go/grafanaconline/2021/grafana-tempo/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)，看 demo 并了解更多。
- 阅读关于 Tempo 1.0 发布的[博客文章](https://grafana.com/blog/2021/06/09/grafana-tempo-is-now-ga-with-the-release-of-v1.0/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)。
- [注册一个 Grafana Cloud 账号](https://grafana.com/get/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)，快速开始使用 Grafana Cloud Traces。

## 日志

### 更好的日志导航

Grafana Explore 里原来的日志视图，最多只显示查询返回的行数上限，没有办法请求更多结果。如果你没找到想找的东西，只能去改查询。在 Grafana 8.0 中，我们给日志加上了分页，这样当你触到行数上限时，可以点击查看更旧或更新的日志。

### 进一步了解并开始使用日志

- 6 月 17 日太平洋时间 9:00（美东 12:00，UTC 16:00）参加[《用 Grafana Loki 花更少的钱看更多日志》专场](https://grafana.com/go/grafanaconline/2021/loki/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)，看 demo 并了解更多。
- [注册一个 Grafana Cloud 账号](https://grafana.com/get/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)，快速开始使用 Grafana Cloud Logs。

## Grafana Machine Learning

在[《Grafana Labs 机器学习的未来》](https://grafana.com/go/grafanaconline/2021/machine-learning/?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)这场分享中，我们宣布了 Grafana Machine Learning 的早期访问计划。这个新能力让 Grafana Cloud 用户能够创建高级预测与自适应告警、自动化根因分析，最终更好地理解自己的系统。

与市面上其他 AI 和机器学习方案相比，Grafana Machine Learning 并不试图对每个指标都套用机器学习、再从结果里筛出「洞察」。相反，我们专注于构建新工具，帮用户理解对他们真正重要的关键指标。

对那些关键指标，我们让用户能方便地用最先进的机器学习模型配置时间序列预测任务，并自动让这些模型跟上最新数据。有了这样一组训练好的模型，Grafana Machine Learning 就能产出高质量预测，告诉我们基于历史表现的「正常」是什么样、未来可以预期什么。有了这些知识，我们就能创建动态告警，在真实世界的行为异常时通知我们，而不需要有人盯着 dashboard 或维护静态阈值。

[在这里了解更多并注册早期访问](https://go2.grafana.com/ml-private-beta-interest.html?pg=grafanaconline-2021-your-guide-to-the-newest-announcements-from-grafana-labs&plcmt=in-text)。

---

## 总结

- **8.0 的默认变化要立刻感知**：Time series 成为默认可视化，旧图表面板进入维护状态；新建面板时选型习惯需要调整。
- **Library panels 改变了 dashboard 的维护模型**：从「复制粘贴」变成「引用共享资源」，改一处生效于所有引用方——既是收益也是风险。
- **统一告警必须显式 opt in**：不打开 feature toggle 就仍是旧告警；打开前应先在非生产环境验证迁移后的规则语义与通知路由。
- **查询缓存是成本工具，不是加速开关**：它减少的是对数据源的重复往返，对「每次查询都不同」的场景（高基数、临时排障）收益有限，配置时要按数据源区分。
- **Tempo、Logs、Machine Learning 的成熟度各不相同**：Tempo 1.0 已 GA 但检索仍依赖 traceID 发现路径；日志侧只补了分页这类基础体验；ML 仅是早期访问，定位是为用户选中的关键指标做预测，别按通用 AIOps 平台预期它。
- 一句话：这一届 GrafanaCONline 的主线是把「可视化工具」推进成「统一告警 + 三信号一体」的可观测性平台。
