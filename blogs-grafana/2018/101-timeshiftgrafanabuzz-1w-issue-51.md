# timeShift（GrafanaBuzz，周报）第 51 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 51
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-51/
> 发布日期：2018-06-30

---

## 核心要点

- 本期之后周报休刊一周（暑期），下一期在两周后。
- Grafana **v5.2.1** 稳定版发布，内容就是 v5.2 的八项：Elasticsearch 告警、ARM 原生构建、支持 docker secrets 的镜像、安全加固、Prometheus 对齐、InfluxDB 新函数、Discord 通知渠道、dashboard 保存与导入改进。
- 新增两个可视化插件：**SVG Panel**（用 Snap.svg + JavaScript 把指标值绑定到自绘 SVG 上，相当于一个迷你 IDE）与 **Traffic Lights Panel**（用一个查询同时显示多台服务器的红黄绿状态）。
- **Worldmap Panel** 更新：支持带经纬度列的表格数据、支持无法改列名的数据源（如列名是 `metric`）、可开关滚轮缩放，并升级了 Leaflet。
- **Prometheus Alert Manager Data Source** 许可证从 MIT 切到 Apache 2.0，并加入绕开 Grafana 某 bug 的 workaround，使插件可在 provisioning 场景下工作。
- 活动部分值得单独看两场：TimeSeries Boston 讲「监控 Kubernetes 到底该采什么」，CloudNative London 由 Tom Wilkie 拆解 Prometheus-on-Kubernetes 的整套组件与三种搭建路径。

## 导读

这是 timeShift 的第 51 期，也是暑期休刊前的最后一期。它的信息密度不高但方向很明确：版本部分只是 v5.2.1 的重复播报，真正有增量的是四个插件的状态变化。其中 SVG Panel 值得注意——它把「可视化」从选一个面板类型变成了写一小段 JS，这在 2018 年是插件生态开始长出「可编程可视化」的信号；而 Prometheus Alert Manager 数据源的许可证切换，则是那个时期 Grafana 生态从 MIT 向 Apache 2.0 迁移的一个样本。博客圈六篇文章覆盖了从 Bloomberg 的大规模遥测到 Spring Boot、HiveMQ、Sensu 的入门教程，可以作为当时监控实践的横切面来读。读完你能拿到一份插件更新清单，以及两份对当时 k8s 监控选型有直接参考价值的演讲摘要。

---

### 欢迎回到 TimeShift

暑期将至、假期也排上了日程，TimeShift 下周休刊一期。我们期待在再下一周回来。

本周我们很高兴地宣布 Grafana v5.2.1 稳定版已可用！在下面了解更多并下载新的稳定版、安装最新的插件更新，再看看本周从网络各处收集的文章。祝你阅读愉快！

有想投给后续 TimeShift 的文章？[联系我们](mailto:hello@grafana.com)。

#### 最新稳定版：Grafana 5.2.1

**新特性**

- **Elasticsearch 告警**终于来了！
- **ARM 原生构建**Grafana 原生构建覆盖了多得多的平台！
- **改进的 Docker 镜像**支持 docker secrets
- **安全**让你的 Grafana 实例更安全
- **Prometheus**对齐方面的增强
- **InfluxDB**支持一个新函数
- **告警**新增 Discord 类型的告警通知渠道
- **Dashboard 与面板**保存与导入的改进

查看 Grafana v5.2.1 的全部新内容，并**立即下载 Grafana 5.2.1**。

#### 博客圈精选

[**Bloomberg 遥测体系的演进**](https://grafana.com/blog/2018/06/28/evolution-of-telemetry-at-bloomberg?pg=timeshiftgrafanabuzz-1w-issue-51&plcmt=in-text)：这份 GrafanaCon EU 回顾带我们走完一家 Bloomberg 量级的公司为了拿到今天这套健壮监控系统所经历的曲折。你也可以[观看完整演讲](https://youtu.be/v6AoyEovSa4)并[下载幻灯片](https://grafana.com/files/grafanacon_eu_2018/Bloomberg_GrafanaCon_EU_2018.pdf?pg=timeshiftgrafanabuzz-1w-issue-51&plcmt=in-text)。

[**成为 Grafana/Graphite 高级用户**](https://www.hidefsoftware.co.uk/2018/06/28/be-a-grafana-power-user/)：知道一个工具的基础用法，并不能让你免于[时不时踩到那些令人抓狂的坑](https://grafana.com/blog/2016/03/03/25-graphite-grafana-and-statsd-gotchas/?pg=timeshiftgrafanabuzz-1w-issue-51&plcmt=in-text)。Robert 整理了一份建议清单，能帮你顺利走上 Graphite 与 Grafana 高级用户之路。

[**大规模生产环境监控**](https://eng.leanplum.com/production-monitoring-at-scale-b9bed6ac9725)：Leanplum 的监控栈在一两个方面已经不够用了。这篇文章概述了他们当前的环境，以及下一代监控系统的必备清单。在概念验证成功之后，他们正在拥抱一套开源监控栈。

[**用 Prometheus 2.1+、Grafana 5.1+ 与 Helm 监控 Kubernetes**](https://rohanc.me/monitoring-kubernetes-prometheus-grafana/)：一份针对 Prometheus 2.1.x、Grafana 5.1.x 与 Helm 的快速安装指南，其中用到了 dashboard 与数据源 provisioning 这两项新特性。

[**用 Prometheus 和 Grafana 监控 HiveMQ**](https://www.hivemq.com/blog/monitoring-hivemq-prometheus)：学习如何安装配置 Prometheus 与 Grafana 来监控 HiveMQ 指标。

[**用 Prometheus 和 Grafana 监控 Spring Boot Actuator 指标**](https://www.callicoder.com/spring-boot-actuator-metrics-monitoring-dashboard-prometheus-grafana/)：在[第 1 篇](https://www.callicoder.com/spring-boot-actuator/)中，Rajeev 讲了 spring-boot-actuator 模块是做什么的、以及怎么在 Spring Boot 应用里配置它。本文则教你如何为你的 Spring Boot 应用加上监控。

[**用 InfluxDB 与 Grafana 抽取 check 输出中的指标**](http://blog.sensu.io/check-output-metric-extraction-with-influxdb-grafana)：在 Grafana Labs，我们坚信互操作性——无论数据在哪里，都应该有工具能监控它。这也是我们在 Sensu 的朋友们共享的价值观。本文讨论了如何把不同工具连起来、在 Grafana 里可视化数据，从而拼出一套自定义监控方案。

> 💡 **译注**：Sensu 那篇讲的是「check 输出里顺带夹带指标」这种老派做法：健康检查脚本除了返回 OK/CRITICAL，还会把 `metric.name value timestamp` 这样的行打到 stdout，由 agent 解析后写进 InfluxDB。它的好处是「一个脚本同时产出告警信号和趋势数据」，坏处是指标格式与业务逻辑糊在一起、无法复用 exporter；这正是后来 Prometheus 用独立 exporter + 文本格式把两者拆开的动因。

#### Grafana 插件

本周有两个新的可视化面板，以及 Worldmap Panel 和 [Prometheus](https://grafana.com/oss/prometheus/?pg=timeshiftgrafanabuzz-1w-issue-51&plcmt=in-text) Alert Manager Data Source 的更新。要在自建 Grafana 上安装更新，用 `grafana-cli` 工具；Hosted Grafana 上则一键完成。

**新插件**

- **SVG Panel** —— 用新的 SVG Panel，你可以构建自己的、使用指标数据的 SVG 图像或动画。它像一个小型 IDE：借助 Snap.svg 和 JavaScript，你可以让自己的 SVG 随指标查询返回的值变化或做出响应。
- **Traffic Lights Panel** —— 这个新的 multistat 面板用红绿灯来表达多个指标的阈值。比如一次查询就能看到多台服务器的状态。

**插件更新**

- **Worldmap Panel** —— 感谢 Grafana 社区提交的一些 Pull Request，本次带来新更新：
  - 对包含经度、纬度列的表格数据新增映射选项。感谢 @kylios
  - 对那些无法把列 alias/rename 成 Worldmap 面板所期望名字的数据源，提供更多表格数据映射选项（例如指标列叫 `metric` 的情况）
  - 新增开关鼠标滚轮缩放的配置项。感谢 @Perlovka
  - 升级 Leaflet JS。感谢 @cbarbier
- **Prometheus Alert Manager Data Source** —— 在最新更新中，许可证从 MIT 切换为 Apache 2.0。该版本还包含一个针对 Grafana 某 bug 的 workaround，使插件现在可以在 provisioning 下工作。

#### Grafana Labs 正在招人！

我们在纽约/斯德哥尔摩以及远程都有职位，寻找有热情、有才华的工程师！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和很棒的人一起工作吗？来做我们团队的下一位成员吧！

查看我们的开放职位。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**TimeSeries Boston | 美国马萨诸塞州波士顿 —— 2018 年 7 月 17 日**

Jacob Lisi：*Kubernetes 长什么样？用 Grafana 做性能监控与可视化* —— 监控 Kubernetes 对理解集群的健康与性能至关重要，但哪些指标才最该放进 dashboard、最该用来告警？Jacob 会讲如何用 Grafana Kubernetes 插件和 PromQL 最有效地监控与可视化你的 Kubernetes 集群。讨论的话题包括：(1) 监控 Kubernetes 时该采什么、怎么采；(2) 如何把 Kubernetes 当数据源，让你的 Grafana dashboard 上一个台阶；(3) 管理多个集群时该怎么办。这些话题都会讲到，帮大家把 Kubernetes 监控做到最好。

**PromCon 2018 | 德国慕尼黑 —— 2018 年 8 月 9–10 日**

PromCon 是一个把全球 Prometheus 用户与开发者连起来交流知识、最佳实践、积累使用经验的活动。Grafana Labs 是晚间招待会与 diversity scholarship 的赞助商之一。更多细节稍后公布——希望在那里见到你！

**2018 Sensu Summit | 美国俄勒冈州波特兰 —— 2018 年 8 月 22–23 日**

我们是今年 Sensu Summit 的自豪赞助商！夏天来波特兰玩，顺便从监控领域最锐利的运维工程师那里学到一大堆东西！

**CloudNative London 2018 | 英国伦敦 —— 2018 年 9 月 26–28 日**

Tom Wilkie：*用 Prometheus 监控 Kubernetes* —— 在这场演讲中，Tom 会拆解一套可工作的 Prometheus-on-Kubernetes 监控系统里的所有活动部件，包括 kube-state-metrics、node-exporter、cAdvisor 与 Grafana。你会了解各种把它搭起来的方法：手工方式、使用 CoreOS 的 Prometheus Operator，或者使用 Prometheus Ksonnet Mixin。

Tom 还会分享一些榨干 Prometheus 监控价值的小技巧，包括常见陷阱以及到底该对什么告警。

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有别的类型的内容希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_51&pg=timeshiftgrafanabuzz-1w-issue-51&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_51&pg=timeshiftgrafanabuzz-1w-issue-51&plcmt=in-text)。

## 总结

- 这一期没有独家版本信息，v5.2.1 就是 v5.2 的补丁版播报；要读发布细节应回到 v5.2 的发布博文。
- SVG Panel 是本期的信号性更新：它把面板从「选类型 + 配字段」推向「写脚本 + 绑指标」，是后来 Grafana 可编程可视化（以及今天的 canvas/scenes）思路的早期形态。
- Traffic Lights Panel 与 SVG Panel 解决的是同一类问题的两端：前者给你开箱即用的多指标状态视图，后者给你完全的自由度，代价是要自己写 Snap.svg 代码。
- Prometheus Alert Manager 数据源从 MIT 改为 Apache 2.0，反映的是 Grafana 生态对专利授权条款的偏好——Apache 2.0 显式授予专利许可，而 MIT 不含这一条。
- 两场 k8s 相关演讲（Boston 的「采什么」、London 的「怎么搭」）合起来正好覆盖选型时的两个基本问题，且提到的 kube-state-metrics / node-exporter / cAdvisor / Prometheus Operator 组合直到今天仍是标准答案。
