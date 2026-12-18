# timeShift（GrafanaBuzz，周报）第 59 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 59
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-59/
> 发布日期：2018-09-08

---

## 核心要点

- 本期同时放出两个版本：稳定版 5.2.4 只修了一条 `grafana-cli install plugin` 因源返回损坏 http 响应而失败的问题（#13079），属于补 5.2.3 的漏。
- beta 版 5.3.0-beta1 有四个大特性：告警通知提醒（notification reminders，#7330）、dashboard 的 TV/Kiosk 模式新增 cycle view 按钮（#13025）、GitLab OAuth 支持按组过滤（#5623）、Postgres 图形化查询构建器（#10095）。
- 「通知提醒」补的是 Grafana 告警最容易踩的坑：告警长期处于触发状态时，通知只在状态切换时发一次，之后就静默了。
- Postgres 图形化查询构建器让 SQL 数据源第一次有了「不完全依赖手写 SQL」的路径，和同期 InfluxDB 的查询编辑器方向一致。
- 博客圈三篇里 `Tealemetry` 值得一提：用温度传感器 + Grafana 内置告警找泡茶的最佳水温，是把监控栈用在非 IT 场景的典型样本。

## 导读

这是 timeShift 第 59 期，结束休假后的第一期。内容重心是版本：稳定版 5.2.4 修补了 grafana-cli 装插件失败的问题，beta 版 5.3.0-beta1 则带来四项此前呼声较高的功能，其中告警通知提醒和 Postgres 图形化查询构建器影响面最大。开头还再次提醒 5.2.3 / 4.6.4 的 LDAP 与 OAuth 安全修复必须升级。读完你能判断 5.3 的哪些新特性和自己的用法相关，也能看清 2018 年 9 月 Grafana 在告警与 SQL 数据源两条线上的推进节奏。

---

### 欢迎来到 TimeShift

上周 TimeShift 休了个假，但 Grafana Labs 团队一直在忙。我们公布了针对 5.2.3 和 4.6.4 的重要安全修复，专门涉及 LDAP 与 OAuth 认证。请[阅读公告](https://grafana.com/blog/2018/08/29/grafana-5.2.3-and-4.6.4-released-with-important-security-fix/?pg=timeshiftgrafanabuzz-1w-issue-59&plcmt=in-text)，如果还没升级请立即升级。

本周我们发布了 Grafana 5.2.4 稳定版和 5.3.0-beta1。关于这两个版本的更多内容见下一节。

看到适合放进后续某期的文章？有新内容建议？[联系我们](mailto:hello@grafana.com)！

#### 最新稳定版：Grafana 5.2.4

**Bug 修复**

- GrafanaCli：修复 `grafana-cli install plugin` 因源返回损坏的 http 响应而报错的问题。修复 #13079

查看 Grafana v5.2.4 的全部新内容。

**立即下载 Grafana 5.2.4**

#### 最新 beta 版：Grafana 5.3.0beta-1

**主要新特性**

- 告警：通知提醒（notification reminders）#7330，感谢 jbaublitz
- Dashboard：TV 与 Kiosk 模式调整，dashboard 工具栏新增 cycle view 模式按钮 #13025
- OAuth：GitLab OAuth，支持按组过滤 #5623，感谢 BenoitKnecht
- Postgres：图形化查询构建器 #10095，感谢 svenklemm

> 💡 **译注**：通知提醒（#7330）解决的是 Grafana 告警的一个结构性缺陷。默认行为是「状态变化时才发通知」——从 OK 变到 Alerting 发一次，从 Alerting 回到 OK 再发一次；如果某个服务持续挂了三个小时，中间不会有任何提醒。运维侧通常靠外部工具（比如 Alertmanager 的 `repeat_interval`）来补，但只要用的是 Grafana 内置告警，就只能干等。加了这个特性后，处于触发状态的告警可以按设定间隔重复发通知，等于把「提醒你还在坏」这件事从外部搬回了 Grafana 内部。这也是 5.3 之后 Grafana 告警逐渐向 Alertmanager 语义靠拢的第一步。

还有其他大量新特性与修复，包括 5.2.4 里的 grafana-cli 修复，所以请查看 release notes 了解 Grafana 5.3.0beta-1 的全部新内容。

**立即下载 Grafana 5.3.0beta-1**

**GrafanaCon LA**：CFP 现已开放！2019 年 2 月 25–26 日，加州洛杉矶，两天演讲全部围绕 Grafana 与开源监控生态。今天就提交你的 CFP。

#### 博客圈精选

[**为茶构建遥测，也就是 Tealemetry**](https://blog.benjojo.co.uk/post/tealemetry-IOT-tea-coaster)：在追求真正的可观测性的路上，Ben 挑了那个重要问题下手：茶到底该在什么温度喝。他用一个温度传感器、Grafana 及其内置告警功能，找到了「烫掉味蕾」与「只能倒进下水道」之间的甜点区间。非常好玩的一篇文章。

[**在你的 Kubernetes 集群上部署 Helm / Tiller、Prometheus、AlertManager、Grafana、Elasticsearch**](http://www.devtech101.com/2018/09/04/deploying-helm-tiller-prometheus-alertmanager-grafana-elasticsearch-on-your-kubernetes-cluster/)：这是「配置 3 节点 Kubernetes master 集群」系列的第 8 部分。本文处理 Helm、Prometheus、Alertmanager、Grafana 与 Elasticsearch 的安装与配置。

[**用云原生技术监控 Kubernetes 上的 Vault**](https://banzaicloud.com/blog/monitoring-vault-grafana/)：Bank Vaults 是 Pipeline PaaS 的核心构件。这篇文章讲的是在 Kubernetes 上用 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-59&plcmt=in-text) 监控 Vault，并把指标展示在 Grafana 上。

#### 我们在招人！

Grafana Labs 又开放了新职位！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！

查看我们的开放职位。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**Meetup Workshop：用 Prometheus 和 Grafana 做监控 | 北爱尔兰贝尔法斯特 - 2018 年 9 月 18 日**

如果你就在贝尔法斯特，或者九月会过去，这个 meetup 很值得参加。话题包括：架构、Prometheus、Alertmanager、Pushgateway、Telegraf、JMX exporter、Grafana 等等！

**CloudNative London 2018 | 英国伦敦 - 2018 年 9 月 26–28 日**

Tom Wilkie：用 Prometheus 监控 Kubernetes —— Tom 会梳理一套能真正工作的 Prometheus-on-Kubernetes 监控系统的所有活动部件，包括 kube-state-metrics、node-exporter、cAdvisor 和 Grafana。你会了解搭起可用环境的几种路径：手工方式、使用 CoreOS 的 Prometheus Operator，或使用 Prometheus Ksonnet Mixin。

Tom 还会分享一些把 Prometheus 监控压榨到极致的小技巧，包括常见坑，以及到底应该对什么告警。

**All Things Open 2018 | 北卡罗来纳州罗利 - 2018 年 10 月 21–23 日**

Tom Wilkie：RED 方法——如何为你的服务做插桩 —— RED 方法定义了架构中每个微服务都该测量的三个关键指标；它受 Brendan Gregg 的 USE 方法启发，给开发者一套可复用、可重复的插桩与建 dashboard 模板。

在这场演讲里我们会讨论应用插桩的几种模式、各自适用与不适用的场景，以及如何用 Prometheus 实现。我们会覆盖 Google 的 Four Golden Signals、RED 方法、USE 方法和 Dye Testing。也会讨论为什么一致性是降低认知负荷的重要手段。最后会讲这些方法的局限，以及能怎么弥补。

**OSMC 2018 | 德国纽伦堡 - 2018 年 11 月 5–8 日**

David Kaltschmidt：日志即将来到 Grafana —— Grafana 是一个开源 dashboard 平台，专注把时间序列数据画成漂亮的图。现在我们正在加入在 Grafana 内直接查看日志的能力。支持日志聚合让 Grafana 成为更好的故障响应工具：先用指标图把问题范围圈出来，然后无缝切过去查看和搜索相关日志，从而更好地理解问题发生时软件在做什么。演讲主体会展示如何部署支撑这套完整体验的各个部件。此外我还会展示 Grafana 在创建 dashboard 和维护其配置方面的最新特性。最后 10–15 分钟留给 Q&A。

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_59&pg=timeshiftgrafanabuzz-1w-issue-59&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_59&pg=timeshiftgrafanabuzz-1w-issue-59&plcmt=in-text)。

## 总结

- 5.2.4 只有一个修复，说明 5.2.3 的安全发布走得太急、漏掉了 grafana-cli 的安装路径；用 CLI 装插件的部署应尽快跟进。
- 5.3.0-beta1 里影响最大的是通知提醒：它改变的是告警「会不会重复告诉你」的行为，而不是界面，升级后应检查现有告警规则的重复通知间隔设置。
- TV / Kiosk 模式加 cycle view，是把 Grafana 当「值班大屏」用的组织的刚需——此前轮播要靠浏览器插件或外部脚本。
- GitLab OAuth 按组过滤，意味着可以用 GitLab 群组直接决定谁能进哪个 org/team，减少了手工维护成员的负担。
- 周报的活动段落已连续多期重复同一批演讲，可以安全跳过；真正有增量信息的永远是版本发布与博客圈两块。

