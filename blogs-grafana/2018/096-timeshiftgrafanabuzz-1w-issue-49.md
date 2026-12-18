# timeShift（GrafanaBuzz，周报）第 49 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 49
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-49/
> 发布日期：2018-06-16

---

## 核心要点

- **Grafana 5.2.0-beta1** 继续处于 beta 阶段，除 Elasticsearch 告警外还带来 ARM / Mac 下载包、改进的 Docker 镜像、Prometheus 改进、Discord 告警通知和面板改动。
- Monitorama PDX 2018 的全部演讲视频已在 Vimeo 上线，是本期博客圈的头条推荐。
- 博客圈还收了 4 篇：DZone 上的可视化插件开发教程、JAXenter 的 Prometheus 微服务监控访谈、NetApp 用 Grafana + Docker + Trident + Graphite 做 HCI 性能可视化的技术报告（TR-4694）、Scaleway 上的 Prometheus + Grafana 安装指南。
- 插件侧本期只有 1 个更新：**Pie Chart Panel** 修复了图例显示方式上的一些问题。
- 活动清单新增 **PromCon 2018**（8 月 9–10 日，慕尼黑），Grafana Labs 赞助晚宴与 diversity scholarship。

## 导读

这是 timeShift 周报第 49 期，内容以「外部创作」为主：Grafana Labs 自己只做了一次插件更新，其余篇幅都给了社区文章和会议视频。它回答的问题是「这一周社区里有哪些值得花时间看的 Grafana 相关内容」。实用价值集中在两条线上：一是 NetApp 那份 TR-4694 技术报告，展示了在企业存储场景里用 Docker + Trident + Graphite + Grafana 拼出一套完全可定制的可视化栈；二是 DZone 那篇插件开发教程，如果你想自己写面板插件，它给的是从零到能跑通的路径。Monitorama 的视频则适合当作监控领域的方法论输入。读完你能得到一份 2018 年 6 月中旬的监控内容清单，也能判断 5.2 beta 的升级节奏是否已经稳定。

---

### 欢迎回到 TimeShift

本周的汇总重点包括 Monitorama 的演讲视频、如何开发你自己的 Grafana 插件、NetApp 完全开源的监控栈等等。有想在后续 TimeShift 里推荐的文章？[联系我们](mailto:hello@grafana.com)。

#### 最新 beta 版本：Grafana 5.2.0-beta1

除 Elasticsearch 告警之外，我们还带来了一批其他增强：

- 下载包现已支持 ARM 与 Mac 平台
- 改进的 Docker 镜像
- Prometheus 相关改进
- Discord 告警通知
- Dashboard 与面板改进

欢迎试用并告诉我们你的想法。看看 Grafana v5.2.0-beta1 还有哪些新东西。

**立即下载 Grafana 5.2.0-beta1**

#### 博客圈精选

[**Monitorama PDX 2018 - 俄勒冈州波特兰 - 视频**](https://vimeo.com/channels/1382219/videos/sort:preset/format:detail)：Monitorama 的视频已经上线！这是我们每年都期待的会议，演讲一向精彩，总能引出有意思的对话。今年也不例外。

[**开发你自己的 Grafana 可视化插件**](https://dzone.com/articles/development-of-visualization-plugin-for-grafana)：Grafana 有一套健壮的插件架构，允许你加入额外的数据源和面板。这篇文章会带你从零开发一个自己的可视化插件。

[**微服务监控：「用 Prometheus，你能很快拿到看得见的结果」**](https://jaxenter.de/monitoring-microservices-prometheus-interview-71964)：这篇来自 DevOpsCon Berlin 的访谈讨论了 Prometheus 的兴起、在 Grafana 里作图，以及当下监控需求最合适的工具组合。

[**用 Grafana、Docker、Trident 和 Graphite 可视化 NetApp HCI 性能**](https://www.netapp.com/us/media/tr-4694.pdf)：NetApp 写了一份技术报告，讲如何搭建一个完全可定制的 Grafana 实例，来可视化 SolidFire、VMWare 和 NetApp HCI 系统的数据。

[**用 Grafana Dashboard 安装 Prometheus 监控服务器**](https://www.scaleway.com/docs/configure-prometheus-monitoring-with-grafana/)：一份详细的实操指南，讲如何在 Scaleway 上安装 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-49&plcmt=in-text) 与 Grafana、配置各组件，并导入第一个 dashboard。

#### Grafana 插件

本周有一个 Pie Chart Panel 的更新。我们常开玩笑说[朋友不会让朋友滥用饼图](https://grafana.com/blog/2015/12/04/friends-dont-let-friends-abuse-pie-charts/?pg=timeshiftgrafanabuzz-1w-issue-49&plcmt=in-text)，但有时候它确实是最合适的工具。更新 Grafana 插件很简单——自建 Grafana 用 grafana-cli 工具，Hosted Grafana 一键更新。

**更新插件**

- **Pie Chart Panel** —— 这个热门面板有几次更新，修了图例显示方式上的一些问题。

#### 我们在招人！

我们正在纽约 / 斯德哥尔摩以及远程岗位招聘有热情、有才华的工程师！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！

查看我们的开放职位。

> 💡 **译注**：这期值得留意的是「插件更新只有一条」这件事本身。Grafana 的插件生态在 2018 年已经很大，但周报里稳定的更新节奏说明当时大部分插件仍由个人开发者维护，官方能做的只是「推荐 + 提示升级」。这也是为什么在 5.x 升级时容易翻车：核心改了 URL 结构或数据源接口，第三方插件往往要等几个星期甚至几个月才跟上。所以看到一个只有一条插件更新的周报，反过来说明年份越早、插件越依赖社区自觉维护，升级前的兼容性评估就越不能省。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**TimeSeries Boston | 2018 年 7 月 17 日**

Jacob Lisi：*Kubernetes 长什么样？用 Grafana 做性能监控与可视化* —— 监控 Kubernetes 对理解集群健康与性能至关重要，但哪些指标最该放进 dashboard、最该拿来告警？Jacob 会讲如何用 Grafana Kubernetes 插件和 PromQL 最有效地监控与可视化你的 Kubernetes 集群。讨论的话题包括：(1) 监控 Kubernetes 时该采什么、怎么采；(2) 如何把 Kubernetes 当作数据源，让你的 Grafana dashboard 更上一层；(3) 管理多集群时该怎么办。这些话题都会展开，帮大家把 Kubernetes 监控做到位。

**PromCon 2018 | 德国慕尼黑 - 2018 年 8 月 9–10 日**

PromCon 是一个连接全球 Prometheus 用户与开发者的活动，用于交流知识、最佳实践并积累 Prometheus 使用经验。Grafana Labs 是晚宴与 diversity scholarship 的赞助方之一。更多细节稍后公布——希望能见到你！

**2018 Sensu Summit | 俄勒冈州波特兰 - 2018 年 8 月 22–23 日**

我们很自豪赞助今年的 Sensu Summit！来波特兰过夏天，向监控领域最敏锐的运维工程师们学一手！

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 把我们的一些 @grafana 面板从 Graph 换成了 Heatmap，信息量大得多 📊🧐 #dataviz —— Michael Arndt (@MeneDev) 2018 年 6 月 14 日

很高兴你喜欢 Heatmap Panel——同样的信息换一种呈现方式就能真正把数据的上下文讲清楚，这很有意思。

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_49&pg=timeshiftgrafanabuzz-1w-issue-49&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_49&pg=timeshiftgrafanabuzz-1w-issue-49&plcmt=in-text)。

## 总结

- 这一期几乎全部是外部内容，Grafana Labs 自身只有 Pie Chart Panel 一个插件更新，适合当作「社区内容索引」来读。
- 最有复用价值的是 NetApp 的 TR-4694：它给出了一条把存储系统指标经 Graphite 汇入 Grafana 的完整链路，其中 Trident 负责在 Docker 环境里对接存储卷。
- DZone 那篇插件开发教程值得收藏，因为面板插件是 Grafana 里改动最频繁、文档最容易过时的部分，跟着官方 repo 的实际结构走比跟文章更可靠。
- Monitorama 的视频是方法论层面的输入，与产品版本无关，不会随时间失效。
- 活动信息（TimeSeries Boston、PromCon 2018、Sensu Summit）只在 2018 年下半年有效。
