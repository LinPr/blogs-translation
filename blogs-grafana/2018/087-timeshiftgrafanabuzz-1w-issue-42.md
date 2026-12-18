# timeShift（GrafanaBuzz，周报）第 42 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 42
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-42/
> 发布日期：2018-04-28

---

## 核心要点

- **Grafana v5.1 稳定版发布**，两个主打特性是 MSSQL Server 原生数据源与 Prometheus heatmap 面板。
- 该版本的 Docker 镜像改动带有**破坏性变更**，升级前必须先确认挂载卷、启动参数与已装插件的兼容性。
- 同一版本还带来面板复制/粘贴、Graph 面板左右 Y 轴 Zero-Line 对齐、滚动体验改进等一批可用性修复。
- Tom Wilkie 与 Goutham Veeramachaneni 将在 KubeCon + CloudNativeCon Europe 2018 分别讲 Monitoring Mixins（用 Jsonnet 打包监控配置）与 Prometheus 的存储引擎 TSDB。
- 本周博客圈收录 6 篇：v5.1 详解、纽约企业基础设施生态、EEG 脑波可视化、Django on k8s 第 6 篇、Istio 101、dashboard 工具演进史。

## 导读

这是 Grafana 周报 timeShift 的第 42 期，核心事件是 Grafana v5.1 稳定版发布，因此正文前半部分是版本说明与「本周生态里有什么值得读」。它回答的问题是：5.1 到底带来了什么、哪些改动会让人升级时踩坑、以及接下来一个月社区在讨论什么。最有长期价值的两条线索是 MSSQL 数据源（意味着 Grafana 开始正面覆盖传统关系型数据库的监控场景）和 Prometheus heatmap（把 histogram 的分布可视化补齐）。活动部分给出的三场演讲则指向同一件事——2018 年 Grafana Labs 押注的方向是「监控配置即代码」与自研时序存储。读完你能判断 5.1 是否值得立刻升级，也能顺手拿到几篇可直接上手操作的教程。

---

### 欢迎回到 TimeShift

Grafana v5.1 稳定版已发布！两个最大的新特性是 MSSQL Server 的原生数据源，以及 Prometheus 的 heatmap 支持。下载最新版本，并在下面查看其他新特性与修复。

5 月 2–4 日要去丹麦哥本哈根参加 [KubeCon + CloudNativeCon Europe 2018](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-europe-2018/) 吗？来我们的展台打个招呼！另外别错过 Tom Wilkie 的演讲 [Prometheus Monitoring Mixins: Using Jsonnet to Package Together Dashboards, Alerts and Exporters](https://kccnceu18.sched.com/event/Dqvp/prometheus-monitoring-mixins-using-jsonnet-to-package-together-dashboards-alerts-and-exporters-tom-wilkie-kausal-intermediate-skill-level)，以及 Goutham Veeramanchaneni 的两场演讲：[TSDB: The Engine behind Prometheus](https://kccnceu18.sched.com/event/Dqwc/lightning-talk-tsdb-the-engine-behind-prometheus-goutham-veeramachaneni-iit-hyderabad-beginner-skill-level) 和 [TSDB: The Past, Present and the Future](https://kccnceu18.sched.com/event/ENwd/tsdb-the-past-present-and-the-future-goutham-veeramachaneni-iit-hyderabad-advanced-skill-level)。

#### 最新版本

我们收到了来自出色社区的大量好建议、bug 报告与 pull request——谢谢大家！完整变更见 changelog。

- 改进滚动体验
- 改进 Docker 镜像，**含一个破坏性变更**！
- Prometheus 的 heatmap 支持
- Microsoft SQL Server 可作为 metric 与 table 数据源！
- 面板支持复制粘贴，向 dashboard 添加面板时的其他改进
- Graph 面板中左右 Y 轴的 Zero-Line 对齐

查看 release 博客文章，深入了解新版本带来了什么。

**立即下载 Grafana 5.1 稳定版**

#### 博客圈精选

[**Grafana v5.1 有什么新东西**](https://grafana.com/blog/2018/04/26/grafana-v5.1-released/?utm_source=blog&utm_campaign=timeshift_42&pg=timeshiftgrafanabuzz-1w-issue-42&plcmt=in-text)：Daniel 写了一篇详尽的博客，介绍 Grafana v5.1 稳定版包含的更新，涵盖新特性、bug 修复和其他值得关注的亮点。

[**特别报道：纽约的企业基础设施生态**](https://techcrunch.com/2018/04/21/new-yorks-enterprise-infrastructure-ecosystem/)：TechCrunch 写了一篇特别报道，讲纽约的企业科技生态以及这座城市里蓬勃生长的创业公司，其中提到了「Voxel Mafia」——[NS1](https://ns1.com)、[Packet](https://packet.net) 和 Grafana Labs 这些公司都出自这个圈子。

[**用 Kafka、OpenTSDB 和 Grafana 做大脑监测**](https://www.svds.com/brain-monitoring-kafka-opentsdb-grafana/)：这篇 2016 年 7 月的有趣文章最近又被翻了出来，讲一组数据科学家如何用 Grafana 可视化脑电波（EEG）数据。

[**Kubernetes，从本地到生产（Django 系列）：6——用 Helm 加上 Prometheus 与 Grafana 监控**](https://medium.com/@markgituma/kubernetes-local-to-production-with-django-6-add-prometheus-grafana-monitoring-with-helm-926fafbe1d)：该系列的第 6 篇教程，讲如何为 k8s 资源与应用监控集成 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-42&plcmt=in-text) 和 Grafana。别忘了看看[这个系列的其余部分](https://medium.com/@markgituma/kubernetes-local-to-production-with-django-1-introduction-d73adc9ce4b4)。

[**Istio 101：用 Minikube 上手**](https://medium.com/google-cloud/istio-101-with-minikube-9a748ec59546)：学习如何在 Minikube 上安装 Istio 以及 Prometheus、Grafana 这类 add-on。Minikube 给你一个本地 k8s 集群，非常适合在会议 WiFi 不稳的时候做现场 demo。

[**交互式设计打磨到高光泽**](https://www.becon.de/interaktiv-auf-hochglanz-poliert/)：Andre 讨论了 Grafana 这类现代 dashboard 工具，以及监控从当年 MRTG 时代以来的演进。

> 💡 **译注**：为什么 5.1 要专门给 Prometheus 加 heatmap？因为 Prometheus 的 histogram 是**按 bucket 累计计数**存储的——`_bucket{le="0.1"}`、`le="0.5"` 这些序列各自是一个只增不减的 counter，单独看任意一条都看不出「请求大多落在哪个区间」。要还原分布，必须把相邻 bucket 在同一时间点的值相减，再把差值按时间轴摊成热力块。这正是 heatmap 面板做的事：横轴时间、纵轴 bucket 区间、颜色是落入该区间的数量。没有它，你只能用 `histogram_quantile()` 猜分位数，而分位数会把双峰分布压成一个数字，掩盖掉「两个峰」这类关键形态。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**KubeCon + CloudNativeCon Europe 2018 | 丹麦哥本哈根 - 2018 年 5 月 2–4 日**

Tom Wilkie —— *Prometheus Monitoring Mixins：用 Jsonnet 把 Dashboard、告警与 Exporter 打包在一起*

在这场演讲中，我们介绍一种用 Jsonnet（Google 的一种配置语言）打包与部署「Monitoring Mixins」的技巧——它是 dashboard、告警定义与 exporter 的可扩展、可定制的组合。这个技巧让开源项目的开发者可以把最佳实践的监控配置随代码一起发布，让用户可以消费、定制并保持更新。我们会给出 Kubernetes 以及 Consul、Cassandra 等其他服务的示例 Mixins。

Goutham Veeramanchaneni —— *The Engine behind Prometheus*

这场演讲介绍 TSDB 的高层用法与它提供的保证，并告诉大家：只要有一点 Go 基础，就能把一个扎实的时序数据库引入自己的技术栈。

Goutham Veeramanchaneni —— *TSDB: The Past, Present and the Future*

TSDB 是驱动 Prometheus 2.0 的存储引擎，也为它带来了整体上速度与资源利用率的巨大提升。但它同时是一个 Go 库——Prometheus 只是它的使用者之一——任何人拿来都能当一个靠谱的时序数据库用。

它仍在活跃开发中，这场演讲会带你走一遍这段历程：benchmark、新特性、骇人的 bug 和「登月」级的想法。这也能帮助听众理解这个库，并希望推动大家去使用它、为它贡献。

我们同时以 Startup Sponsor 身份赞助 KubeCon + CloudNativeCon。欢迎到我们的展台，了解如何用 GrafanaCloud 监控 Kubernetes。

**Monitorama 2018 PDX | 俄勒冈州波特兰 - 2018 年 6 月 4–6 日**

再次加入我们，听行业专家与社区领袖讨论监控与可观测性的最新方法。了解世界上一些最大的 Web 架构正在使用哪些工具与技巧。

**InfluxDays London 2018 | 英国伦敦 - 2018 年 6 月 14 日**

David Kaltschmidt —— *Grafana and IFQL*

我们也是 InfluxDays London 的自豪赞助商——两天技术演讲，围绕 Telegraf、InfluxDB、Chronograf、Kapacitor、Grafana 及相关技术。

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 我终于让 iSpindel 能和我的 InfluxDB、Grafana 通信了。周日那批 DIPA 在发酵全程应该能把温度和 SG 都监控起来。我爱这些技术小设备。;）它能让啤酒更好喝吗？绝对不会。;）…… 用话题标签 #hillbillyb… — Hillbilly Brewery (@breweryhill) 2018 年 4 月 26 日

我们来当这个评委吧——欢迎寄几瓶到 29 Broadway, FL 31, New York, NY 10006 ;)。

#### Grafana Labs 正在招人！

我们对开源软件充满热情，也乐于攻克复杂挑战来构建未来。我们的代码从全球各个角落发出，并且热爱与社区协作。如果你觉得这很带劲，那你运气不错——我们正在招人！

查看我们的开放职位。

#### 下周见！

感谢你读完又一期 timeShift。你希望在这里看到什么？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_42&pg=timeshiftgrafanabuzz-1w-issue-42&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_42&pg=timeshiftgrafanabuzz-1w-issue-42&plcmt=in-text)。

## 总结

- 5.1 的两个主打特性是场景上的扩张：MSSQL 数据源把 Grafana 拉进传统企业数据库的监控场景，heatmap 则补上了 Prometheus histogram「只能看分位数、看不到分布形态」的短板。
- 「Docker 镜像带破坏性变更」这条是升级前唯一必须停下来确认的点：镜像层面（用户、入口、目录权限）的改动不会出现在 Grafana 的 UI 或 API 里，但会让容器直接起不来或插件加载失败。
- 用 Jsonnet 打包 dashboard + 告警规则 + exporter 的 Mixins 思路，本质是把「监控配置」当代码做版本化与参数化，这是后来各类 monitoring mixin、Grafana dashboards as code 的起点。
- TSDB 那两场演讲值得配合着看：一场讲它作为 Prometheus 引擎的用法与保证，一场讲它作为通用 Go 库的演进史，两者合起来才是「为什么 Prometheus 2.0 快了一个数量级」的完整答案。
- 周报里的会议日期与场地只在 2018 年上半年有效；里面的教程链接（Istio on Minikube、Django + Helm 系列）也带有明显的版本时效性，照做时先核对当前版本。
