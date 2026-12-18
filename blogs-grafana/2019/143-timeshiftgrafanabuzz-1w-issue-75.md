# timeShift（GrafanaBuzz，周报）第 75 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 75
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-75/
> 发布日期：2019-01-12

---

## 核心要点

- 稳定版停在 **Grafana v5.4.2**，本期修的是三个具体故障：同名数据源重复创建、OAuth 自动登录无法用环境变量配置、标签过滤下拉框搜索失效。
- 本周插件生态新增 2 个（Sensu App、SCADAvis Synoptic Panel），另有 7 个插件更新，其中 SVG Panel 把面板数据从 `ctrl.series` 迁到 `ctrl.data`，属于会打断旧面板的破坏性变更。
- Western Digital 用 **40,000 个 EC2 Spot 实例**跑了 **250 万 HPC 任务**做 HDD 磁头设计仿真，监控侧全部由 Grafana 承载。
- Azure Monitor 数据源插件能直连 Azure Log Analytics，但那篇是系列第一篇，只讲连通，建 dashboard 与查询留给第二篇。
- GrafanaCon LA 定档 2019 年 2 月 25–26 日，第二天整日安排 TSDB 专题与动手 workshop，含一场 IoT 传感器数据可视化实操。

## 导读

这是 timeShift 周报第 75 期，主体是「这周生态里有什么值得读的」加一份插件更新清单，而不是一篇技术长文。它回答的问题很具体：Grafana 5.4 这条线上还有哪些坑刚被填掉，插件作者们这周在忙什么。最值得留意的信息有两条——一是 SVG Panel 的数据字段改名，说明自定义面板这类「贴着内部 API 写」的插件，在 Grafana 内核演进时会最先被波及；二是 Western Digital 那个案例，4 万 Spot 实例的规模说明 Grafana 早已不只是「小团队看几个指标」的工具。读完你能拿到一份可直接点开的阅读清单，也能从插件更新里看出当时哪些可视化需求正在被社区补齐。

---

### 欢迎回到 TimeShift

我们最近一直在更新 [GrafanaCon LA 官网](https://grafanacon.org)，陆续加上新的演讲嘉宾，而且每天都在增加，请保持关注。别错过[买票](https://ti.to/grafanacon/grafanacon-la-2019)的机会。本周我们还有一大堆插件更新，以及 2 个全新的插件值得一看。

看到我们漏掉的文章？[联系我们](mailto:hello@grafana.com)。

#### 最新稳定版本：Grafana v5.4.2

**版本亮点**

- **数据源管理**：修复了同名数据源已存在时创建新数据源报错的问题 #14467
- **OAuth**：修复 OAuth 自动登录设置，现在可以通过环境变量配置 #14435
- **Dashboard 搜索**：修复标签过滤下拉框中的标签搜索

**立即下载 Grafana v5.4.2**

#### 博客圈精选

[**Western Digital 在云上做 HDD 仿真：250 万 HPC 任务、4 万个 EC2 Spot 实例**](https://aws.amazon.com/blogs/aws/western-digital-hdd-simulation-at-cloud-scale-2-5-million-hpc-tasks-40k-ec2-spot-instances/)：这篇文章里有大量 Grafana 图表和 dashboard，讲的是 Western Digital 如何在 AWS 上搭起一个云规模的 HPC 集群，并用它来仿真下一代 HDD 磁头设计中的关键要素。

[**把 Grafana 接到 Azure Log Analytics**](https://www.ciraltos.com/connect-grafana-to-azure-log-analytics/)：这是「用 [Azure Monitor 数据源插件](https://grafana.com/plugins/grafana-azure-monitor-datasource?pg=timeshiftgrafanabuzz-1w-issue-75&plcmt=in-text)连接 Azure Log Analytics」系列的第一篇，后续一篇会讲如何在 Grafana 里建 dashboard 并查询数据。

[**用 Prometheus 和 Grafana 监控 Java 应用（第一部分）**](http://blog.klocwork.com/open-source/monitoring-java-applications-prometheus-grafana-part-1/)：一份用 Prometheus 和 Grafana 监控 Java 应用的逐步指南。第一部分讲如何在 Prometheus 中采集和存储指标，第二部分会深入讲 Grafana 配置和第一个 dashboard 的搭建。

[**云上故障：该怪谁，又该怎么证明？**](https://www.claudiokuenzler.com/blog/822/outages-in-the-cloud-whom-to-blame-and-prove-it-using-mtr-influxdb-grafana#.XDkeaM9KgWo)：Claudio 讲了他如何在混合基础设施出现周期性中断时，用数据可视化来结束「互相甩锅」这件事。

> 💡 **译注**：这期的插件清单里同时出现了 App、Datasource、Panel 三种后缀，它们的角色完全不同，读清单时别混。Panel 是最小的可视化单元，只负责把查询结果画出来（比如 SVG Panel、Discrete Panel）；Datasource 是数据入口，负责把某种后端翻译成 Grafana 的统一查询模型（比如 Thruk Datasource、JSON datasource）；App 则是一个「打包产品」，装进去可以同时带来 datasource + dashboard + 自定义面板（比如 Sensu App 就自带一个 summary dashboard）。理解这个分层，就能预判插件升级的风险：Panel 和 Datasource 贴着内核 API 写，Grafana 大版本一动它们最容易坏，本期 SVG Panel 改字段名正是这个规律的例子。

**[GrafanaCon LA](https://grafanacon.org)** 将于 2019 年 2 月 25–26 日举行，**第二天**排满了**围绕 TSDB 的专题和动手 workshop**。你可以学到如何把 Grafana 用到极致、如何扩展 Grafana 的可视化能力，并直接跟专家上手练。我们还安排了一场 IoT 专场，可以亲手做传感器数据可视化。这会非常过瘾，趁票还没卖完[赶紧拿下](https://www.grafanacon.org/)！

**课程将涵盖这些主题：**

> 门票有限，先到先得！
>
> 2019 年 2 月 25–26 日，来加州洛杉矶参加为期两天的演讲与深度 workshop，主题覆盖 Grafana 与开源监控生态。了解 Grafana 以及新的/即将推出的功能与项目（*咳咳* Grafana Loki *咳咳*），还有 Prometheus、Graphite、InfluxDB、Kubernetes 等更广阔的生态。
>
> 注册 GrafanaCon

#### Grafana 插件更新

本周有 2 个全新插件，外加大量更新。自建 Grafana 用 `grafana-cli` 工具安装或更新，Hosted Grafana 一键更新。

**全新插件**

- **Sensu App** —— 这个新的 App 插件为 SensuCore 提供数据源和 summary dashboard。后续版本会加入自定义面板，并兼容 SensuGo。
- **SCADAvis Synoptic Panel** —— 这个新的 Panel 插件可以在 Grafana 里加入类 SCADA 的图形，并与指标结合。做法是先用 SCADAvis.io 编辑器生成 SVG 图像，再在这个图像上打标签（tag），标签会与 Grafana 中的指标查询别名匹配。

**插件更新**

- **Statusmap Panel** —— 小幅更新，修复多值 bucket 中存在空单元格时的显示问题。
- **JSON datasource** —— JSON 数据源插件 fork 自 SimpleJSON，增加了若干高级能力。本次更新修复了一个小 bug。
- **Parity Report Panel** —— 最新版增加了一个让 alias key 可配置的选项，因此能兼容更多类型的数据源。
- **SVG Panel** —— SVG Panel 用于在 Grafana 中创建或导入 SVG，并用 JavaScript 与时间序列数据关联。最新版包含两项改动：
  - 支持 docs 类型的数据（例如 Elasticsearch Raw Document）
  - 传给面板的数据改为存放在 `ctrl.data` 属性中，原来的 `ctrl.series` 属性已废弃
- **Peak Report Panel** —— 新版本修复了在较新 Grafana 版本中出现的滚动 bug。
- **Thruk Datasource** —— Thruk 是 Nagios、Icinga、Shinken、Naemon 的 Web 界面。最新版为该数据源的表格面板 datetime 列加入了新的格式化选项。
- **ePict Panel** —— ePict 面板可以选一张图，在上面叠加实时指标。最新版修复了小数分隔符的本地化。
- **Discrete Panel** —— Discrete Panel 用横向图展示离散值，特别适合可视化字符串或布尔类型的状态迁移。最新版是一次包含大量技术更新的大版本，同时带来：
  - 可配置的 duration resolution 选项
  - bug 修复：悬停时不再隐藏序列名

#### Grafana Labs 正在招人

我们以 2019 年的招聘季开局，带来了若干新职位！如果你做技术客户支持，或者想看看我们所有开放职位，请访问我们的招聘页面。

**查看全部开放职位**

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 监控，也是一种美！#grafana —— Ненависть к картошке (@batterywithin) 2019 年 1 月 10 日
>
> 不知怎么的，我有点想去玩《Excitebike》了。

#### 我们做得怎么样？

2019 年你想在这里看到什么内容？发邮件、发推，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_75&pg=timeshiftgrafanabuzz-1w-issue-75&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_75&pg=timeshiftgrafanabuzz-1w-issue-75&plcmt=in-text)。

## 总结

- 5.4.2 修的三处问题都落在「运维体感」上：同名数据源的幂等创建、OAuth 自动登录可用环境变量配置、标签过滤框的搜索。这类补丁不影响新功能，但直接决定日常操作是否顺手，说明 5.4 已进入稳定收尾期。
- 插件清单里 App / Datasource / Panel 的分层值得记住。贴着内核 API 写的插件在升级时最先受伤，SVG Panel 把 `ctrl.series` 换成 `ctrl.data` 就是典型：面板作者的代码没写错，只是内部契约变了。
- Western Digital 那个案例的说服力在规模数字而不是工具：4 万 Spot 实例、250 万 HPC 任务，这类负载对监控系统压的是「指标量与查询并发」，而不是「图表画得好不好看」。
- 催生新插件的需求也从清单里透出来：SCADAvis 面向工业组态图、ePict 面向「在拓扑图上叠加指标」、Statusmap 面向多值状态格。这些都不是通用折线图能覆盖的场景。
- 读周报要注意时间语境：文中提到的 OpenTracing、SensuCore、Grafana v5 都已是历史版本，把它们当作「当年社区在解决什么问题」的切片，而不是今天的选型建议。
