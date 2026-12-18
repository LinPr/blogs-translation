# timeShift（GrafanaBuzz，周报）第 39 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 39
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-39/
> 发布日期：2018-04-07

---

## 核心要点

- 本周稳定版仍是 **Grafana 5.0.4**，重点仍是那六条修复：Kubernetes 上无法启动、折叠面板无法直接链接/渲染、`root_path` 子路径下告警回跳链接错误等。
- GrafanaCon EU 的全部演讲视频与演示文稿已上线，官方在文内单独开了一段横幅来推这件事。
- 博客圈精选 6 篇：Worldmap 面板配 Prometheus 做地理可视化、多层 dashboard 的「先问对问题」、vSphere/vSAN 性能、Jenkins pipeline 自动写 Annotation、ARM Kubernetes 集群监控。
- 插件更新 5 个：Vonage Status、Prometheus Alertmanager 数据源、OpenNMS Helm App、Ajax Panel、IBM APM；其中 Ajax Panel 支持把摄像头画面嵌进 dashboard。
- 活动版块给出 Percona Live（metrictank 演讲）与 KubeCon + CloudNativeCon EU（Monitoring Mixins 演讲）两场，日期分别是 4 月 23–25 日与 5 月 2–4 日。

## 导读

这是 timeShift 周报第 39 期，一期标准的「版本 + 文章 + 插件 + 活动」四段式周报。它回答的问题是：这一周 Grafana 生态里发生了什么值得知道的事。版本部分没有新东西——5.0.4 的修复清单与上一期完全一致，说明这周没有发版，处于两次发布之间的窗口期。真正有信息量的是插件那一节：Ajax Panel 支持用数据源做复杂认证、支持加载图片、支持模板变量进参数，这几条让「把外部页面嵌进 dashboard」从玩具变成了能用；IBM APM 插件则明确写了「在 Grafana 5 后端无需修改即可正常工作」，靠的是 Grafana 5 的一个新特性。博客圈那几篇里，Plivo 的 Jenkins Annotation 做法和 ARM 集群监控实践，是可以直接照搬的工程经验。读完你能补齐这一周的生态动态，也能从插件更新说明里判断哪些值得升级。

---

### 欢迎回到 TimeShift

欢迎阅读又一期 timeShift。本周我们有一些插件更新要分享，另外还有一批与 Grafana 及更广大开源监控生态相关的近期文章。别忘了去看看 GrafanaCon 的所有演讲。

在 Twitter 上[关注我们](https://twitter.com/grafana)，告诉我们你最喜欢哪一场演讲。

#### 最新稳定版本

```
        Grafana 5.0.4 is available for download. Bug fixes in the latest release include:

            Docker: Can’t start Grafana on Kubernetes 1.7.14, 1.8.9, or 1.9.4 #140 in grafana-docker repo thx @suquant
            Dashboard: Fixed bug where collapsed panels could not be directly linked to/rendered #11114 & #11086 & #11296
            Dashboard: Provisioning dashboard with alert rules should create alerts #11247
            Snapshots: For snapshots, the Graph panel renders the legend incorrectly on right hand side #11318
            Alerting: Link back to Grafana is wrong if root_path contains sub-path components #11403
            Alerting: Incorrect default value for upload images setting for alert notifiers #11413

        Check out the full release notes to see the features and fixes in Grafana v5.0.4.

    Download Grafana 5.0.4 Now
```

Grafana 5.0.4 已可下载。最新版本中的 bug 修复包括：

- **Docker**：在 Kubernetes 1.7.14、1.8.9 或 1.9.4 上无法启动 Grafana（grafana-docker 仓库 #140，感谢 @suquant）
- **Dashboard**：修复了折叠面板无法被直接链接/渲染的问题（#11114、#11086、#11296）
- **Dashboard**：带告警规则的 provisioning dashboard 应当创建告警（#11247）
- **Snapshots**：在快照中，Graph 面板在右侧错误地渲染了图例（#11318）
- **Alerting**：当 `root_path` 包含子路径时，回跳 Grafana 的链接不正确（#11403）
- **Alerting**：告警通知器的「上传图片」设置默认值不正确（#11413）

查看完整的 release notes 了解 Grafana v5.0.4 的特性与修复。

**立即下载 Grafana 5.0.4**

#### 博客圈精选

[**把 Worldmap 面板与 Prometheus 一起用**](https://www.robustperception.io/using-the-worldmap-panel-with-prometheus/)：Worldmap 面板是我们最喜欢的 Grafana 面板之一，顾名思义，它把指标画在地图上。我们在 [WorldPing](https://grafana.com/cloud/worldping?utm_source=blog&utm_campaign=timeshift_39&pg=timeshiftgrafanabuzz-1w-issue-39&plcmt=in-text) 里用它来展示各端点的 OK/Error 事件。来自 Robust Perception 的 Brian Brazil 写了一篇小文章，讲怎么把 Worldmap 面板和 Prometheus 搭配使用。

[**用 Grafana 做多层 Dashboard —— 案例：NetEye ITOA | Alyvix**](http://www.neteye-blog.com/2018/03/multi-level-dashboarding-with-grafana-use-case-neteye-itoa-alyvix/)：这篇文章关注的是「可视化指标时要有上下文」，以及为什么针对数据提出正确的问题很重要。取决于你选择的细节层级与图表类型，数据可能把你引向答案，也可能让你更糊涂。

[**Würth Phoenix @ GrafanaConEu 2018**](http://www.neteye-blog.com/2018/04/wuerth-phoenix-grafanaconeu-2018/)：上面那篇文章的作者 Susanne Greiner 也在我们最近的 GrafanaCon 上做了演讲，并写了一篇回顾，提供更多关于 Würth Phoenix 如何使用 Grafana 的背景。

[**vSphere 性能数据 —— 监控 VMware vSAN 性能**](https://www.rudimartinsen.com/2018/04/06/vsphere-performance-data-monitoring-vmware-vsan-performance/)：在「监控 [vSphere 性能](https://www.rudimartinsen.com/vsphere-performance/)」系列的最新一篇里，Rudi 讨论了如何把 vSAN 指标加进你的 dashboard。

[**用 Jenkins pipeline 为发布监控添加 Grafana Annotation**](https://www.plivo.com/blog/plivo-devops-best-practice/)：Plivo 用 Jenkins 每天在大量微服务上多次部署代码。他们密切监控这套系统，以确保服务运行在最佳状态。这篇文章讲的是他们如何通过 Jenkins pipeline 往 Grafana 里写入动态 Annotation。

[**为 ARM Kubernetes 集群搭建完整监控方案**](https://itnext.io/creating-a-full-monitoring-solution-for-arm-kubernetes-cluster-53b3671186cb)：这是第二篇，讲在把 Kubernetes 集群部署到三台 Rock64 单板计算机之后，如何实现一套动态监控栈。另外可以看[第一篇](https://itnext.io/building-an-arm-kubernetes-cluster-ef31032636f9)，了解 Carlos 是怎么把集群搭起来的。

> 💡 **译注**：这里几条插件更新的说法值得翻译成工程判断。Ajax Panel「用数据源做复杂认证」的意思是：以前这类「iframe 型」面板只能把 URL 拼进去，遇到需要 token 或 basic auth 的后端就没办法；现在把认证交给 Grafana 的数据源配置，凭据不会出现在 URL 或面板 JSON 里，也不容易被截图泄露。IBM APM 那条「Grafana 5 后端无需修改即可正常工作」指的是 Grafana 5 把后端插件（backend plugin / 数据源插件走 gRPC 进程外运行）的接口标准化了，插件作者不用再为每个 Grafana 版本重新编译，这也是后来 Grafana 插件生态能快速扩张的技术前提。

```
    GrafanaCon Videos and Presentations

        Videos and presentations from GrafanaCon EU are available. Big thanks to all of our speakers and sponsors for helping us put on such a wonderful event.

        Check out the Talks
```

GrafanaCon EU 的视频与演示文稿已经可用。非常感谢所有演讲者与赞助商，帮我们把这场活动办得如此精彩。

#### Grafana 插件

本周我们有若干插件更新要分享。如果你还不熟悉怎么安装或更新插件，其实很简单！对于自建 Grafana，用 `grafana-cli` 工具；对于 Hosted Grafana，一键更新即可。

```
            UPDATED PLUGIN  

            Vonage Status Panel - Style updates for Grafana 5.0.

            Added option to auto scroll the alerts in case the text overflows the panel view
            Fixed header padding when title is absent

            Update

            UPDATED PLUGIN  

            Prometheus Alertmanager Data Source - This data source now has improved templating support and allows for the manual definition of severity levels.

            Update

            UPDATED PLUGIN  

            OpenNMS Helm App - OpenNMS Helm replaces the original OpenNMS data source. This is the second release and received a number of small updates. View the changelog to read about specific updates.

            Update

            UPDATED PLUGIN  

            Ajax Panel - This useful panel received a huge update. It now supports embedding webcams into a Grafana dashboard along with tons of other changes. Included is an Examples tab that shows off some of the features of the Ajax Panel. Here are just some of the changes:

            Support template variables in parameters
            Use data sources for complex authentication
            Support loading images
            Support header configuration
            Support showing time info
            Include various sample configurations

            Update

            UPDATED PLUGIN  

            IBM APM - Latest updates include:

            Added support for string metrics
            Added example dashboard for Node.js application running in IBM Cloud Private.
            Simplified installation for Grafana 5. Plugin works correctly without modifications in Grafana 5 backend (thanks to Grafana 5 new feature #5457).
            More readable dropdown lists in panel query editor.
            Added datasource configuration option to deallocate dataset on ITM/APM server after every metric query

            Update
```

- **Vonage Status Panel**（更新）：针对 Grafana 5.0 的样式更新。新增选项：当文本溢出面板视图时自动滚动告警；修复无标题时的头部内边距。
- **Prometheus Alertmanager Data Source**（更新）：模板（templating）支持改进，并允许手动定义严重级别（severity）。
- **OpenNMS Helm App**（更新）：OpenNMS Helm 取代了原来的 OpenNMS 数据源。这是第二个版本，收到了一批小更新，具体变更看 changelog。
- **Ajax Panel**（更新）：这个有用的面板迎来一次大更新，现在支持把摄像头画面嵌进 Grafana dashboard，此外还有大量其他改动，并附了一个 Examples 标签页来展示它的特性。部分变更：参数里支持模板变量、用数据源做复杂认证、支持加载图片、支持头部配置、支持显示时间信息、附带多种示例配置。
- **IBM APM**（更新）：新增对字符串指标的支持；新增一个示例 dashboard，用于跑在 IBM Cloud Private 里的 Node.js 应用；简化了 Grafana 5 下的安装，插件在 Grafana 5 后端无需修改即可正常工作（得益于 Grafana 5 的新特性 #5457）；面板查询编辑器里的下拉列表更易读；新增数据源配置项，可在每次指标查询之后释放 ITM/APM 服务器上的数据集。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**Percona Live 2018 | 加州圣克拉拉 - 2018 年 4 月 23–25 日**

Raj Dutt —— *metrictank：为 GrafanaCloud 构建新的时间序列引擎*

时间序列数据库正像蘑菇一样冒出来。在 Grafana Labs，我们专门为 GrafanaCloud 构建了一个新引擎。我们为什么要这么做？来听听设计考量、经验教训，以及我们在设计这个同时兼容 Graphite 与 Prometheus 的引擎时所做的权衡。

**KubeCon + CloudNativeCon Europe 2018 | 丹麦哥本哈根 - 2018 年 5 月 2–4 日**

Tom Wilkie —— [Prometheus](https://grafana.com/oss/prometheus/) *Monitoring Mixins：用 Jsonnet 把 Dashboard、告警与 Exporter 打包在一起*

在这场演讲中，我们介绍一种用 Jsonnet（Google 的一种配置语言）打包与部署「Monitoring Mixins」的技巧——它是 dashboard、告警定义与 exporter 的可扩展、可定制的组合。这个技巧让开源项目的开发者可以把最佳实践的监控配置随代码一起发布，让用户可以消费、定制并保持更新。我们会给出 Kubernetes 以及 Consul、Cassandra 等其他服务的示例 Mixins。

我们同时以 Startup Sponsor 身份赞助 KubeCon + CloudNativeCon。欢迎到我们的展台，了解如何用 GrafanaCloud 监控 Kubernetes。

**Monitorama 2018 PDX | 俄勒冈州波特兰 - 2018 年 6 月 4–6 日**

再次加入我们，听行业专家与社区领袖讨论监控与可观测性的最新方法。了解世界上一些最大的 Web 架构正在使用哪些工具与技巧。

**InfluxDays London 2018 | 英国伦敦 - 2018 年 6 月 14 日**

来参加我们赞助的两天技术演讲，主题围绕 Telegraf、InfluxDB、Chronograf、Kapacitor、Grafana 及相关技术。

#### Grafana Labs 正在招人！

我们对开源软件充满热情，也乐于攻克复杂挑战来构建未来。我们的代码从全球各个角落发出，并且热爱与社区协作。如果你觉得这很带劲，那你运气不错——我们正在招人！

查看我们的开放职位。

#### 本期到此结束！

感谢你读完又一期 timeShift。你希望在这里看到什么内容？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_39&pg=timeshiftgrafanabuzz-1w-issue-39&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_39&pg=timeshiftgrafanabuzz-1w-issue-39&plcmt=in-text)。

## 总结

- 这一期处于 5.0.x 与 5.1 beta 之间的窗口期，版本部分没有新增内容，5.0.4 的修复清单与上一期一字不差——周报里「没变化」本身就是信息。
- 插件是本期信息密度最高的部分：Ajax Panel 把认证交给数据源、支持模板变量进参数，让「嵌入式外部页面」从玩具变成可用组件。
- IBM APM 插件「在 Grafana 5 后端无需修改即可工作」揭示了 Grafana 5 的一项架构改进（后端插件接口标准化），这是插件作者不必逐版本重编译的起点。
- 博客圈里最可复用的是 Plivo 的 Jenkins → Annotation 流水线：把部署事件写进 dashboard，让「服务变慢」与「刚发了版」在同一张图上对齐。
- 活动与会议信息只在 2018 年上半年有效，metrictank 与 Monitoring Mixins 两场演讲的价值在于它们对应的技术路线，而非日程本身。
