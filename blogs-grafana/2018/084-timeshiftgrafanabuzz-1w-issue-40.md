# timeShift（GrafanaBuzz，周报）第 40 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 40
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-40/
> 发布日期：2018-04-14

---

## 核心要点

- 稳定版依然是 **Grafana 5.0.4**，修复清单未变，本周没有新版本发布。
- 博客圈 5 篇里最值得看的两条：Tom Wilkie 发布 Hashicorp Vault 的 Prometheus exporter（含示例 dashboard 与告警），以及 k6 压测结果如何接进 Grafana 可视化。
- 插件只更新了一个：Piechart Panel，修渲染与图例问题。
- KubeCon EU 的演讲清单里，Goutham Veeramanchaneni 有两场关于 TSDB 的分享：一场讲「Prometheus 背后的引擎」，一场讲 TSDB 的过去/现在/未来。
- 本周推文是一个用 Grafana 时间序列拼出来的「泰坦尼克号」艺术图，出自 @TimeSeriesArt。

## 导读

这是 timeShift 周报第 40 期。结构仍是版本、博客圈、插件、活动四段，内容比上一期更偏「工程实践」。版本栏继续挂 5.0.4，说明此时团队的重心在即将到来的 5.1 beta（下一期就会公布）。博客圈这一期提供了两条可以直接落地的线索：一是用 `vault_exporter` 把 Vault 的内部指标接进 Prometheus，配套的 dashboard 和告警都有现成示例——安全组件的自身可观测性长期是被忽略的一环；二是 k6 与 Grafana 的配合，压测数据不落在 k6 自己的报告里，而是进 Grafana 与生产指标同图对比。KubeCon 演讲清单里那两场 TSDB 分享则能帮你理解 Prometheus 2.0 存储层的设计取舍。读完你能补上这一周的生态动态，也能顺手把 Vault 监控和压测可视化这两件事排进待办。

---

### 欢迎回到 TimeShift

纽约的春天终于来了！希望你所在的地方天气也一样好。本周我们要分享几个关于 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-40&plcmt=in-text) 与 Grafana 的视频，还有几篇文章：把 Grafana 与新的压测工具集成、监控你的 AWS 资源，以及为 Prometheus 新增的一个 Hashicorp Vault exporter。另外我们还有一批即将参加演讲与赞助的活动，希望到时能见到你、跟你打个招呼。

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

[**Vault Exporter**](https://github.com/grapeshot/vault_exporter#dashboards-and-alerts)：Tom Wilkie 本周发布了一个针对 Hashicorp Vault 的 Prometheus exporter。在这里他解释了会导出哪些指标，提供了示例 Grafana dashboard 与告警，还附了一份简短的安装指南。

[**学习如何用 Grafana 监控 AWS CloudWatch**](https://blog.eduonix.com/software-development/learn-monitor-aws-cloudwatch-grafana/)：Grafana 原生支持 AWS CloudWatch，可用来监控你的 AWS 资源。这篇文章带你走一遍各组件的安装与配置，并快速在[自建 Grafana](https://grafana.com/docs/administration/cli/?pg=timeshiftgrafanabuzz-1w-issue-40&plcmt=in-text#grafana-cli?utm_source=blog&utm_campaign=timeshift_40) 或免费的 [Hosted Grafana](https://grafana.com/cloud/grafana?utm_source=blog&utm_campaign=timeshift_40&pg=timeshiftgrafanabuzz-1w-issue-40&plcmt=in-text) 实例上把数据可视化出来。

[**视频 + 演示文稿：Start Your Engines：为你的压测做白盒监控**](https://www.ahus1.de/post/prometheus-and-grafana-talks)：Alexander 最近在柏林 microXchg 2018 上讲了如何配置压测工具 JMeter 与 Gatling，把它们的指标推给 Prometheus。他还主张把指标暴露当成应用开发的核心部分，而不是上线前才补的小配件。

[**视频：Grafana 中的 Prometheus 集成**](https://www.youtube.com/watch?v=agk4MJ4Ctbs&feature=youtu.be&a=)：Abhishek 录了一个视频教程，讲如何给 Grafana 添加 Prometheus 数据源并把数据可视化。安装 Grafana 与 Prometheus 的视频教程可以看[这里](https://www.youtube.com/watch?v=yq3GEs_nV0s)和[这里](https://www.youtube.com/watch?v=EDCnqnBkecw)。

[**k6 爱 Grafana**](http://blog.loadimpact.com/k6-loves-grafana)：如果你用 [k6](https://loadimpact.com/k6) 做压测，那么好消息是它和 Grafana 配合得很好。这篇文章带你了解如何轻松用 Grafana 可视化 k6 的测试结果，并给出了一些让 k6 数据更好看的建议。

> 💡 **译注**：这一期里有两条隐含的「方法论」，值得点出来。其一，`vault_exporter` 这类「给基础设施组件本身做 exporter」的项目，补的是可观测性的盲区：Vault 是发凭据的地方，它自己变慢或 seal 掉，所有依赖方会一起故障，但恰恰因为它「只是支撑组件」，最容易漏监控。其二，Alexander 那场演讲的主线「把指标暴露当成核心开发工作、而不是上线前的补充」，正是后来 OTel 与 Prometheus 客户端库默认内建 instrumentation 的思想雏形——指标不是事后加的探针，而是应用接口的一部分。另外 k6 那条背后是压测数据与生产指标同源的问题：只有都进 Prometheus/Grafana，才可能把「压测时的延迟」和「线上的延迟」画在同一根坐标轴上对比。

#### Grafana 插件

每周我们都会挑出 [grafana.com](https://grafana.com/?pg=timeshiftgrafanabuzz-1w-issue-40&plcmt=in-text) 上新增与更新的插件。让插件保持最新很重要，因为作者们在持续提交 bug 修复和新功能。更新 Grafana 插件很简单——自建 Grafana 用 `grafana-cli` 工具，Hosted Grafana 一键更新。

```
            UPDATED PLUGIN  

            Piechart Panel - This latest release addresses issues related to rendering and legends.

            Update

    GrafanaCon Videos and Presentations

        If you haven't gotten a chance to watch the talks from our most recent GrafanaCon, please check them out. All of the talks and presentation slides are available on our website website.

        Check out the Talks
```

**Piechart Panel**（更新）：这个最新版本修复了与渲染和图例相关的问题。

如果你还没来得及看最近一次 GrafanaCon 的演讲，请去看看。所有演讲与演示文稿都已发布在我们的网站上。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**Percona Live 2018 | 加州圣克拉拉 - 2018 年 4 月 23–25 日**

Raj Dutt —— *metrictank：为 GrafanaCloud 构建新的时间序列引擎*

时间序列数据库正像蘑菇一样冒出来。在 Grafana Labs，我们专门为 GrafanaCloud 构建了一个新引擎。我们为什么要这么做？来听听设计考量、经验教训，以及我们在设计这个同时兼容 Graphite 与 Prometheus 的引擎时所做的权衡。

**KubeCon + CloudNativeCon Europe 2018 | 丹麦哥本哈根 - 2018 年 5 月 2–4 日**

Tom Wilkie —— *Prometheus Monitoring Mixins：用 Jsonnet 把 Dashboard、告警与 Exporter 打包在一起*

在这场演讲中，我们介绍一种用 Jsonnet（Google 的一种配置语言）打包与部署「Monitoring Mixins」的技巧——它是 dashboard、告警定义与 exporter 的可扩展、可定制的组合。这个技巧让开源项目的开发者可以把最佳实践的监控配置随代码一起发布，让用户可以消费、定制并保持更新。我们会给出 Kubernetes 以及 Consul、Cassandra 等其他服务的示例 Mixins。

Goutham Veeramanchaneni —— *The Engine behind Prometheus*

这场演讲会介绍 TSDB：它的高层用法与保证，并展示只要会一点 Go，就能把一个可靠的时间序列数据库引入自己的技术栈。

Goutham Veeramanchaneni —— *TSDB：过去、现在与未来*

TSDB 是支撑 Prometheus 2.0 的存储引擎，也是它在速度与资源利用率上全面大幅提升的主要原因。但它同时是 Prometheus 引入的一个 Go 库，任何人都可以用它当作可靠的时间序列数据库。

它正在活跃开发中，这场演讲会带你走过这段历程：基准测试、新特性、可怕的 bug 与大胆的想法。这也会帮助听众理解这个库，并希望他们用起来、贡献起来。

我们同时以 Startup Sponsor 身份赞助 KubeCon + CloudNativeCon。欢迎到我们的展台，了解如何用 GrafanaCloud 监控 Kubernetes。

**Monitorama 2018 PDX | 俄勒冈州波特兰 - 2018 年 6 月 4–6 日**

再次加入我们，听行业专家与社区领袖讨论监控与可观测性的最新方法。了解世界上一些最大的 Web 架构正在使用哪些工具与技巧。

**InfluxDays London 2018 | 英国伦敦 - 2018 年 6 月 14 日**

来参加我们赞助的两天技术演讲，主题围绕 Telegraf、InfluxDB、Chronograf、Kapacitor、Grafana 及相关技术。

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> Titanic #timeseries #art #grafana #prometheus

感谢 @davkals 提供的截图！[pic.twitter.com/9WFU1qrlwp](http://pic.twitter.com/9WFU1qrlwp)—— Time Series Art (@TimeSeriesArt) 2018 年 4 月 12 日

```
        ICEBERG, RIGHT AHEAD!
```

前面的冰山上！

#### Grafana Labs 正在招人！

我们对开源软件充满热情，也乐于攻克复杂挑战来构建未来。我们的代码从全球各个角落发出，并且热爱与社区协作。如果你觉得这很带劲，那你运气不错——我们正在招人！

查看我们的开放职位。

#### 下周见！

感谢你读完又一期 timeShift。你希望在这里看到什么内容？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_40&pg=timeshiftgrafanabuzz-1w-issue-40&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_40&pg=timeshiftgrafanabuzz-1w-issue-40&plcmt=in-text)。

## 总结

- 本周仍无新版本，5.0.4 的修复清单第三次原样出现；周报在发布间隔期会复用版本块，看到重复内容不必以为读错了。
- `vault_exporter` 是本期最有价值的线索：它把 Vault 这个「支撑组件」自身的指标暴露出来，配套 dashboard 与告警可直接复用。
- k6 与 Grafana 的配合以及 JMeter/Gatling 推指标给 Prometheus，讲的是同一件事：压测数据只有和生产指标同源，才能在同一张图上比较。
- KubeCon 那两场 TSDB 演讲说明 Prometheus 2.0 的性能提升来自存储引擎重写，而 TSDB 同时是一个可以被独立引用的 Go 库。
- 周报中的活动、推文与招聘信息时效性极强，只有版本与插件内容具备长期参考价值。
