# timeShift（GrafanaBuzz，周报）第 76 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 76
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-76/
> 发布日期：2019-01-19

---

## 核心要点

- 稳定版升到 **Grafana v5.4.3**，本版最重要的改动是**为 ARMv7 与 ARM64 构建并发布 Docker 镜像**，树莓派一类设备从此可以原生跑官方镜像。
- 后端升级到 **Go 1.11.4**，同时修掉一个告警调度器里由非法 frequency 引发的**除零**问题 #14810——这是能让告警静默失效的那类 bug。
- 单个 org 的数据源上限从 1000 放开到更多 #13883，对大租户场景是硬约束解除。
- Azure Data Explorer 有了专用插件，通过 **Kusto Query Language（KQL）** 查询，官方文章几分钟就能跑通。
- Polystat 面板 1.0.15 加入**点击穿透（clickthrough）时的模板变量求值**，并支持按「cell」引用名字与取值。

## 导读

这是 timeShift 周报第 76 期。除了常规的社区文章推荐，本期真正的信息量在发布说明里：ARM 镜像落地、Go 版本跟进、告警调度器的除零修复，这三条各自对应一类真实用户的痛点。它回答的问题是「5.4 这条线上这周补了什么、社区又在拿 Grafana 做什么」。值得一提的是 Azure Data Explorer 插件——它意味着 Grafana 的数据源版图从「时序数据库 + 日志」扩展到了「大规模遥测分析引擎」，查询语言也从 PromQL/LogQL 扩展到了 KQL。读完你能知道这周该不该升级，以及一堆可以直接拿去读的实践文章。

---

### 欢迎回到 TimeShift

本周我们分享 Azure Data Explorer 插件的消息、[GrafanaCon LA 演讲嘉宾名单](https://grafanacon.org)的更新、[polystat 面板插件](https://grafana.com/plugins/grafana-polystat-panel?utm_source=blog&utm_campaign=timeshift_76&pg=timeshiftgrafanabuzz-1w-issue-76&plcmt=in-text)新增的功能，以及更多内容。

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

> 💡 **译注**：这期发布说明里最该盯的是「告警：非法 frequency 导致调度器除零」这一条 #14810。除零在 Go 里会直接 panic，而告警调度器是单点串联所有规则的组件——它一挂，不是某条规则不触发，而是整批告警静默。更麻烦的是这类故障「安静得可怕」：监控系统自己不报警了，没人会收到通知，只能靠外部巡检或业务方投诉才发现。所以升级补丁版本时，别只看有没有新功能，要看这类「监控自身可用性」的修复；同样值得注意的还有 #13883，把单 org 数据源上限从 1000 放开，这是大租户才会撞到、撞到就没法绕过的硬墙。

#### 博客圈精选

[**用于 Grafana dashboard 的 Azure Data Explorer 插件**](https://azure.microsoft.com/en-us/blog/azure-data-explorer-plugin-for-grafana-dashboards/)：Grafana 与 Azure Data Explorer 团队合作做出了一个专用插件，让你可以用直观且强大的 Kusto Query Language 连接并可视化 Azure Data Explorer 中的数据。这篇文章会带你走完上手步骤，几分钟内就能跑起来。

[**用 Grafana 和 Prometheus 监控 Apache Kafka**](https://medium.com/@mousavi310/monitor-apache-kafka-using-grafana-and-prometheus-873c7a0005e2)：了解 JMX，学习如何用 Prometheus 存储 Kafka 的 JMX 指标，再用 Grafana 可视化这些指标，从而监控你的 Kafka broker。

[**用 Golang、InfluxDB 和 Grafana 给 F1 2017（游戏）搭一套自己的遥测系统**](https://medium.com/coinmonks/building-my-own-telemetry-system-for-f1-2017-game-using-golang-influxdb-and-grafana-48dedbd2cdc1)：Rafael 在 PlayStation 4 上发现 [F1 2017](https://en.wikipedia.org/wiki/F1_2017_(video_game)) 的设置里有个 UDP Telemetry 选项，于是开始琢磨怎么更好地追踪这些数据。这篇文章记录了他搭建并配置监控栈的全过程，最终用 Grafana 可视化他 F1 赛车的速度。

[**用 OpenShift 或 Kubernetes 做自动化性能测试（第三部分）**](https://developers.redhat.com/blog/2019/01/16/openshift-kubernetes-automated-performance-tests-part-3/)：本系列第三篇深入讲解了如何用 JMeter 和 Jenkins 搭建自动化性能测试环境。也别忘了看[第一篇](https://developers.redhat.com/blog/2018/11/22/automated-performance-testing-kubernetes-openshift/)和[第二篇](https://developers.redhat.com/blog/2019/01/03/leveraging-openshift-or-kubernetes-for-automated-performance-tests-part-2/)。

> 门票有限，先到先得！
>
> 2019 年 2 月 25–26 日，来加州洛杉矶参加为期两天的演讲与深度 workshop，主题覆盖 Grafana 与开源监控生态。了解 Grafana 以及新的/即将推出的功能与项目（*咳咳* Grafana Loki *咳咳*），还有 Prometheus、Graphite、InfluxDB、Kubernetes 等更广阔的生态。
>
> 注册 GrafanaCon
>
> GrafanaCon LA 将于 2019 年 2 月 25–26 日举行，第二天排满了围绕 TSDB 的专题和动手 workshop。你可以学到如何把 Grafana 用到极致、如何扩展 Grafana 的可视化能力，并直接跟专家上手练。我们还安排了一场 IoT 专场，可以亲手做传感器数据可视化。这会非常过瘾，趁票还没卖完赶紧拿下！
>
> 课程将涵盖这些主题：

#### Grafana 插件更新

本周我们给 Polystat 面板插件加上了下钻链接（drilldown link）能力。自建 Grafana 用 `grafana-cli` 工具安装或更新这个（或任何）插件，Hosted Grafana 一键更新。

**插件更新**

- **Polystat Panel** —— Polystat 面板插件 1.0.15 版加入了新的点击穿透模板变量求值，以及基于「cell」的名字与取值引用。新的模板化选项与示例见 [https://github.com/grafana/grafana-polystat-panel#templating](https://github.com/grafana/grafana-polystat-panel#templating)。

#### Grafana Labs 正在招人

我们以 2019 年的招聘季开局，带来了若干新职位！如果你做技术客户支持，或者想看看我们所有开放职位，请访问我们的招聘页面。

**查看全部开放职位**

#### 我们做得怎么样？

2019 年你想在这里看到什么内容？发邮件、发推，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_76&pg=timeshiftgrafanabuzz-1w-issue-76&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_76&pg=timeshiftgrafanabuzz-1w-issue-76&plcmt=in-text)。

## 总结

- 5.4.3 的核心是 ARM 镜像（ARMv7/ARM64）正式发布。这条对边缘与嵌入式场景意义很大：以前在树莓派一类设备上只能自己编译或找第三方镜像，现在官方 Docker 镜像直接可用，「在设备本地跑一个 Grafana 看板」成为常规做法。
- 告警调度器的除零修复属于「监控自身可用性」类缺陷，优先级高于普通 bug。判断一次补丁升级该不该做，看它有没有修「让监控变哑」的问题，比看功能列表更有效。
- Azure Data Explorer 插件的意义在于查询语言版图的扩张：Grafana 从只认 PromQL/LogQL/SQL，变成也能承载 KQL。一个 Grafana 前置多种后端、多种 DSL，这正是它作为「展示层」的核心价值。
- 本期社区文章的跨度很能说明 Grafana 的泛用性：Kafka 的 JMX 指标、PS4 游戏的 UDP 遥测、JMeter 压测结果，三类完全不同的数据最后都落到同一套 dashboard 语法上。
- Polystat 的 clickthrough 模板变量求值看似细节，实则是「从看图到跳转排查」的关键一步：没有变量求值，点击只能跳到一个静态链接；有了它，才能把当前选中的 cell 带进下一个页面的查询。
