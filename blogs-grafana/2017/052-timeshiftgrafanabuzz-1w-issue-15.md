# timeShift(GrafanaBuzz, 1w) 第 15 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 15
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-15/
> 发布日期：2017-09-30

---

## 核心要点

- **Grafana 4.5.2 发布**，公告本身很简短，只指向 release notes，没有列出具体修复条目。
- **插件总数达到 88 个**，本期新增的是来自 ntop 的 **ntopng 数据源**——把网络流量探针的指标直接带进 Grafana。
- **AJAX Panel 新增 iframe 选项**，面板可以嵌入外部页面；**BT Plugins**（Trend Box、Alarm Box、Status Dot）做了小幅更新。
- **GrafanaCon EU 的 CFP 已开放**，门票开售前的最后细节在收尾；入选演讲者可获免费门票。
- **团队当周在斯德哥尔摩集中办公**，主要产出是确定下一个版本的目标，而不是发布；同期 Daniel Lee 在 Percona Live Europe 讲了 MySQL 监控与 Grafana 5 的预告。

## 导读

这一期没有发布大版本，信息量集中在「Grafana 在 2017 年 9 月底被用来做什么」。Kubernetes 监控那条给出了当时最典型的搭法：Prometheus 抓、Grafana 画，分工清晰；ntopng 插件则把网络层的流量探针接进了同一个面板体系。团队侧的动态是斯德哥尔摩的集中办公——所有工程时间都投在下一个版本的目标上，所以版本一节只剩一句「4.5.2 可用」。读完你能知道这周值得装的插件、Grafana 5 当时已经透露的方向，以及 GrafanaCon EU 的时间窗口。

---

本周 Grafana Labs 团队齐聚斯德哥尔摩。除了享受非常适合团队出游的好天气，我们也在努力工作：为下一个 Grafana 版本确定目标、敲定 GrafanaCon EU 的细节，并在一家「后地理化」的公司里享受一些久违的面对面时间。本期 TimeShift 覆盖几个近期与即将到来的演讲、Kubernetes 监控，以及插件更新。

## 最新版本

Grafana 4.5.2 现已可用！

想了解最新版本的细节，请查看 release notes。

**立即下载 Grafana 4.5.2**

> 💡 **译注**：这一节只有一句话加一个链接，在周报里通常意味着两件事之一：这次发布确实只是补丁，或者团队当周的时间被别的事占满了。结合开头那句「在为下一个版本确定目标」来看，4.5 已经走到维护收尾，真正的功能都在 4.6 及之后的 5.0 里。读者不必指望这一版带来行为变化，升级的唯一理由是拿到累积的 bug 修复。

## 来自博客圈

[**如何用 Prometheus 和 Grafana 监控 Kubernetes 集群**](https://linoxide.com/linux-how-to/monitor-kubernetes-cluster-prometheus-grafana/)：Kubernetes 是由 Google 设计、并捐赠给 Cloud Native Computing Foundation 的流行容器编排平台。建好 Kubernetes 集群之后，你自然会想监控它的表现。Mihajlo 带我们走了一遍[创建集群](https://linoxide.com/containers/creating-kubernetes-cluster-kops/)、升级集群，以及安装 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-15&plcmt=in-text) 和 Grafana。

![教程里的经典分工：kubelet/cAdvisor 与 kube-state-metrics 暴露指标，Prometheus 主动拉取并短期存储，Grafana 只负责查询、渲染与告警判定。](/images/posts/grafana/052-timeshiftgrafanabuzz-1w-issue-15/01-k8s-monitoring.svg)

[**用 Grafana 可视化你的数据 - Percona Live Europe 2017**](https://docs.google.com/presentation/d/1M8phmvC402p67MUr9uiTsMOTDMPmn9UiCVr4F4Z1_kE/edit#slide=id.p)：本周早些时候，Grafana Labs 的软件开发者 Daniel Lee 在都柏林的 Percona Live Europe 2017 上做了演讲。他的幻灯片现在已经可以看了，内容涵盖什么是监控、Grafana 与各种可视化选项入门、用 Grafana 监控 MySQL，以及 Grafana 5 即将带来的功能预览。

[**ntopng 与 Grafana 集成正式发布**](http://www.ntop.org/ntopng/announcing-ntopng-and-grafana-integration/)：ntop 的 Simone Mainardi 最近为 ntopng 做了一个 Grafana 插件，并写了一篇文章教你如何配置这个新插件以及它支持哪些指标。

[**InfluxDays 真的要来了，Grafana 也会参加！**](https://www.influxdata.com/blog/influxdays-is-really-happening-and-grafana-will-be-joining-us/)：除了赞助 11 月的 InfluxDays，Grafana Labs 的平台服务总监 Dan Cech 也将在活动上演讲。在这场演讲里，Dan 会帮你理解如何把 Grafana 与 InfluxDB 结合，做出有说服力的数据可视化，并基于这些数据轻松接入告警与通知。[现在就买票](https://influxdays.com/register/)

## Grafana 插件

本周新增了一个来自 ntop 朋友的插件，这让 [grafana.com](https://grafana.com/?pg=timeshiftgrafanabuzz-1w-issue-15&plcmt=in-text) 上列出的插件数量达到了 88 个！我们已经把插件的安装与更新做得很简单：自建 Grafana 用 `grafana-cli` 工具，Hosted Grafana 上一键即可安装和更新。

### 新插件

**ntopng** —— ntopng 是最初的 ntop 的下一代版本，一个监控网络使用情况的网络流量探针。现在你可以用新的 ntopng 数据源，把这些 ntopng 指标带进 Grafana。

**立即安装**

> 💡 **译注**：ntopng 这类探针的数据形状和主机指标不一样：它关注的是「谁在和谁说话、用了多少带宽、走的是什么协议」，维度里天然带着源/目的地址与端口。这类高基数维度直接塞进时序库很容易炸——每一个会话组合都可能变成一条序列。所以把 ntopng 做成独立数据源、让 Grafana 按需查询，比把它全量转成指标再存起来更划算：面板上要看哪条流，就查哪条流。

### 更新的插件

**AJAX Panel Plugin** —— AJAX 面板插件本周收到一个小更新，现在它有了 iframe 选项。

**立即更新**

**BT Plugins** —— BT 给 Trend Box、Alarm Box 和 Status Dot 面板做了小幅更新。

## GrafanaCon EU CFP 已开放

在我们敲定门票开售前最后几项细节的同时，何不先提交一份演讲提案呢？我们在寻找各种规模的技术与非技术演讲，入选的演讲者可以获得一张免费门票！

**我想在 GrafanaCon 演讲**

## 本周推文

我们每周都会翻一遍 Twitter，找一个有意思、好看的 dashboard 展示出来！#monitoringLove

一个恒温器已经接进来了，周末还有 6 个。🤗 #Grafana #LanOfThings #SmartHome

> —— Mathias (@nasenmann) 2017 年 9 月 26 日

我们很喜欢看大家把 Grafana 用在智能家居设备上——继续把一切都画成图吧！

## 我们需要你的帮助！

你有没有一块自己很喜欢的图——因为数据本身漂亮，或者因为它提供了有趣的信息？请联系我们。在 Twitter 上发给我们，或者邮件发一张截图，我们会告诉你这个有趣的实验。

**了解更多**

## Grafana Labs 正在招人！

我们热爱开源软件，也乐于迎接复杂挑战、去构建未来。我们的代码来自世界各地，我们也喜欢和社区一起工作。如果这听起来让你兴奋，那你运气不错——我们正在招人！

**查看我们的开放职位**

## 你怎么看？我们做得怎么样？

在本文下方留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_15&pg=timeshiftgrafanabuzz-1w-issue-15&plcmt=in-text)发帖。帮我们把这份周报做得更好！

在 [Twitter](https://twitter.com/grafana) 上关注我们，给我们的 [Facebook](https://www.facebook.com/grafana) 点赞，或者加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_15&pg=timeshiftgrafanabuzz-1w-issue-15&plcmt=in-text)。

---

## 总结

- **4.5.2 是一次静默补丁**：公告不列条目，说明它不含行为变化；升级的理由只是累积修复，而 4.5 的功能面已经冻结。
- **Kubernetes 监控的经典三段式在这一期被完整讲了一遍**：建集群、装 Prometheus、接 Grafana，其中 Prometheus 负责 pull 与短期存储，Grafana 从不自己采集——这个分工是理解后续所有「Grafana 要不要自带存储」讨论的基础。
- **ntopng 插件印证了「按需查询」的价值**：网络流数据维度基数极高，先落库再画图的成本远高于查询时直接问探针。
- **AJAX Panel 的 iframe 选项扩展了面板边界**：面板不再只显示 Grafana 自己能画的图，而可以嵌外部页面；代价是那块区域的内容与权限都不再由 Grafana 控制。
- **Grafana 5 的预告已经出现**：Percona Live 的幻灯片里提到 5.0 的新功能，而团队当周正在斯德哥尔摩为它定目标——这一期正好是 4.x 向 5.0 过渡的静默期。
- 一句话：没有大新闻的一周，但 Kubernetes 监控的标准搭法和一个高基数数据源的取舍，都值得记下来。
