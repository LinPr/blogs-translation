# timeShift（GrafanaBuzz，周报）第 58 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 58
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-58/
> 发布日期：2018-08-25

---

## 核心要点

- 本期没有新版本，稳定版仍是 Grafana 5.2.2；下周因美国劳动节休刊一期。
- 博客圈五篇里主线是 Kubernetes 监控：Sysdig 的 Prometheus on K8s 四部曲第一篇（架构总览）、Windows 上 K8s 的 Prometheus+Grafana 逐步安装，构成「原理 + 实操」配对。
- `PromQL for Humans` 是这期最实用的一篇，把 PromQL 的 instant vector / range vector 与选择器讲成人话，还附了查询速查表。
- 插件更新只有一条：Single Stat Math Panel 新增「圆形背景」选项；该面板借 math.js 支持跨序列数学运算，能补原生 Singlestat 的短板。
- 五场活动里三场是 Tom Wilkie / David Kaltschmidt 的同一批演讲，内容与第 57 期重合——周报的活动段落有很强的复制性，读时不必逐期细看。

## 导读

这是 timeShift 第 58 期，也是休假前的最后一期。它没有版本发布，重心全在博客圈的五篇文章上：两篇讲 Kubernetes 上搭 Prometheus + Grafana（一篇讲架构、一篇讲 Windows 实操），一篇讲 dashboard 设计方法论，一篇专门「祛魅」PromQL，一篇是入门级的可视化走查。读完你能拿到一条 2018 年最标准的 K8s 监控上手路径，也能理解为什么 PromQL 的学习曲线在当时被反复抱怨。

---

### 欢迎来到 TimeShift

本周重点推荐的文章包括：用 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-58&plcmt=in-text) 和 Grafana 监控 Kubernetes 的终极指南、如何构建有效的 dashboard，以及一篇帮你把 PromQL 弄明白的指南。

因为美国劳动节假期将至，TimeShift 要短暂休刊，但我们很快回来！

看到适合放进后续某期的文章？有新内容建议？[联系我们](mailto:hello@grafana.com)！

#### 最新稳定版：Grafana 5.2.2

**Bug 修复**

- Prometheus：修复对齐 Prometheus 查询时 graph 面板柱状宽度异常的问题 #12379
- Dashboard：修改变量时 dashboard links 未随之更新 #12506
- Postgres/MySQL/MSSQL：修复连接泄漏 #12636 #9827
- Plugins：修复外部插件的加载 #12551
- Dashboard：移除内嵌面板中多余的滚动条 #12589
- Prometheus：避免在查询中使用 `$__interval_ms` 时报错 #12533，感谢 @mtanda

查看 Grafana v5.2.2 的全部新内容。

**立即下载 Grafana 5.2.2**

**GrafanaCon LA**：CFP 现已开放！2019 年 2 月 25–26 日，加州洛杉矶，两天演讲全部围绕 Grafana 与开源监控生态。今天就提交你的 CFP。

#### 博客圈精选

[**用 Prometheus 监控 Kubernetes：终极指南（第 1 部分）**](https://sysdig.com/blog/kubernetes-monitoring-prometheus/)：这是一个共 4 部分、深入讲解如何用 Prometheus 实现 Kubernetes 监控的系列的第 1 篇。开篇介绍 Prometheus 及其核心概念、Prometheus 与老牌监控方案的对比，以及整个架构里各个组件的总览。

[**数字 dashboard：让 dashboard 真正为你所用，第一部分**](https://medium.com/@john_27348/digital-dashboard-727d6c4db89)：这个系列先给出一个基线——什么样的 dashboard 才算「有效」。John 也点出了他眼中 Grafana 的长处和待改进之处。这类认真思考过的反馈总是很有帮助，因为我们一直在努力改善整体用户体验。很想知道这个系列后续往哪走。

[**在 Windows 上的 Kubernetes 里迈出 Prometheus 与 Grafana 的第一步**](https://technology.amis.nl/2018/08/14/first-steps-with-prometheus-and-grafana-on-kubernetes-on-windows/)：一份在 Windows 上用 Prometheus 和 Grafana 监控 Kubernetes 的逐步安装指南。

[**给人看的 PromQL**](https://timber.io//blog/promql-for-humans/)：如果你是 Prometheus 新手，PromQL 会让人望而生畏。这篇文章试图把这门查询语言讲明白。你还会得到一份顺手的查询速查表，里面有不少真实世界的例子。

[**在 Grafana 里创建可视化**](https://dzone.com/articles/creating-visualization-in-grafana)：这篇简短的走查会帮你上手，用你的 Prometheus 指标在 Grafana 里创建 dashboard。

> 💡 **译注**：PromQL 让人觉得难的根因不在语法，而在「一条查询返回的到底是什么」。`http_requests_total` 这种不带范围选择器的写法返回 instant vector（每个时间序列在求值时刻一个采样点），适合画当前值或做 `rate()` 的输入；`http_requests_total[5m]` 返回 range vector（每个序列一段采样点），它不能直接画成图，只能喂给 `rate()`、`increase()`、`avg_over_time()` 这类函数。很多人第一次写 PromQL 失败，就是把 range vector 直接填进面板查询框——Grafana 会报「无法绘制 range vector」，而不是语法错误。理解了这两种类型，剩下的大半只是标签匹配（`=`、`!=`、`=~`、`!~`）和聚合分组。

#### 我们在招人！

Grafana Labs 又开放了新职位！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！

查看我们的开放职位。

#### Grafana 插件更新

插件作者经常加新功能、修 bug，所以保持插件更新很重要。我们把更新流程做得很简单——自建 Grafana 用 grafana-cli 工具，Hosted Grafana 在 [grafana.com](https://grafana.com/?pg=timeshiftgrafanabuzz-1w-issue-58&plcmt=in-text) 一键更新。

**更新插件**

**Single Stat Math Panel** —— 这个面板新增了一个特性：可以把圆形作为背景选项。该面板与原生 Singlestat 面板类似，但额外通过 math.js 库支持跨序列的数学函数。

安装。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**Monitorama AMS 2018 | 荷兰阿姆斯特丹 - 2018 年 9 月 4–5 日**

Monitorama 把开源开发与运维社区里最敏锐的头脑聚到一起。他们的目标是持续推动监控与趋势软件（trending software）的边界，同时在一个轻松的场合里玩得开心。

这场活动在美丽的阿姆斯特丹举办。如果你还没体验过 Monitorama，这是认识他们的好机会。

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

#### 本周推文

我们每周都会翻遍 Twitter，找一个有趣/漂亮的 dashboard 或与监控相关的推文展示出来！#monitoringLove

> 有时候你的 @kubernetesio 集群 dashboard 能画出一只霸王龙！#Kubernetes #grafana pic.twitter.com/QeuoIl9KtW —— Matas Tvarijonas (@wizardmatas) 2018 年 8 月 20 日

我看到一只霸王龙……或者一只往左跑的超高鳄鱼。

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_58&pg=timeshiftgrafanabuzz-1w-issue-58&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_58&pg=timeshiftgrafanabuzz-1w-issue-58&plcmt=in-text)。

## 总结

- 这期是「休假前的最后一期」，没有版本发布，因此信息密度主要来自博客圈的选题——K8s 监控是绝对主线，两篇文章分别承担「讲清架构」和「手把手装一遍」。
- PromQL 的入门门槛在 2018 年被反复提及，但真正卡住新人的是 instant vector 与 range vector 的类型区别，而不是函数记不住；先把类型搞清，速查表才有用。
- Single Stat Math Panel 这类第三方面板填补的是原生面板的能力缺口（跨序列数学运算），代价是升级时多一个兼容性依赖——这也是周报反复提醒「保持插件更新」的原因。
- 活动段落与前一期高度重复（Tom Wilkie、David Kaltschmidt 的同一批演讲连排数场），读周报时可以直接跳过，把注意力放在版本发布和博客圈两块。
- 提到休刊时值得记一笔：TimeShift 是日更式运营的产物，一旦遇到假期就断更，反过来也说明这类内容的时效价值衰减很快。

