# timeShift（GrafanaBuzz，周报）第 62 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 62
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-62/
> 发布日期：2018-09-29

---

## 核心要点

- 本周没有新版本，内容重心转向 GrafanaCon：早鸟票限量开售，CFP 截止 10 月 15 日，会期为 2019 年 2 月 25–26 日洛杉矶。
- 稳定版仍是 5.2.4（仍是那条 `grafana-cli install plugin` 的损坏 http 响应修复 #13079），beta 版仍是 5.3.0-beta1。
- 5.3 的四项主特性被完整复述：通知提醒 #7330、TV/Kiosk 模式 cycle view #13025、GitLab OAuth 按组过滤 #5623、Postgres 图形化查询构建器 #10095。
- 商业插件 New Relic Datasource 更新：全面支持 Insights API 与 NQRL 查询语言，并新增对 Insights API 注解查询的支持。
- KubeCon NA 2018 的预告透露了 Grafana 的路线图：metrics 与 logs 已打通，正在补 tracing，目标是减少被 page 之后那几分钟里切换上下文的成本。

## 导读

这是 timeShift 第 62 期，也是 5.3.0-beta1 发布后的第二周——版本信息完全没有变化，增量全在活动与生态侧。开头是 GrafanaCon LA 2019 的早鸟票与 CFP 提醒，随后博客圈推荐了五篇外部文章，从 Porcupine 的 MicroProfile 指标到自动化导入 dashboard。插件段落介绍了 New Relic 数据源对 Insights API 与 NQRL 的完整支持。最后的活动预告比往期更有信息量：KubeCon NA 那场演讲把 Grafana 的「metrics + logs + tracing 三支柱」路线讲清楚了。读完你能判断这一期是否值得细读，也能看清 2018 年 9 月底 Grafana 产品叙事的重心正在从 dashboard 转向告警与可观测性整合。

---

### 欢迎来到 TimeShift

本周大事：GrafanaCon 早鸟票[现已开售](https://grafanacon.org)！我们放出的早鸟票数量有限，售完即止。另外，提案征集（CFP）开放到 10 月 15 日，别拖到最后一刻才提交演讲。我们已经收到一些很好的提案，但越多越好。更多更新请留意 [grafanacon.org](https://grafanacon.org)。

看到我们漏掉的内容？知道有适合后续某期的文章？[联系我们](mailto:hello@grafana.com)！

下面就进入正题！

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

还有其他大量新特性与修复，包括 5.2.4 里的 grafana-cli 修复，所以请查看 release notes 了解 Grafana 5.3.0beta-1 的全部新内容。

**立即下载 Grafana 5.3.0beta-1**

**GrafanaCon LA**：早鸟票现已开售。2019 年 2 月 25–26 日，加州洛杉矶，两天演讲全部围绕 Grafana 与开源监控生态。立即购票。

> 💡 **译注**：周报在「没有新版本」的周会把上期版本信息原样复述一遍，这是当时 timeShift 的固定版式，不是排版错误。这也解释了为什么第 59、62 两期看起来有大量重复段落——真正的增量只在「博客圈精选」「插件更新」「即将举行的活动」三块。读历史周报时，按这三块跳读能省掉一半时间。

#### 博客圈精选

[**参加 GrafanaCon 的 8 个理由（以及怎么让老板派你去）**](https://grafana.com/blog/2018/09/27/8-reasons-why-you-should-attend-grafanacon-and-how-to-get-your-boss-to-send-you/)：我们理解——会议很贵。但你学到的东西、遇到的人、留下的记忆是无价的。这篇文章梳理了参加 GrafanaCon 的主要收益，希望足以说服你公司：不派你去实在不明智。

[**用 Prometheus 与 Grafana 为 Porcupine 做插桩**](https://blog.sebastian-daschner.com/entries/porcupine-metrics-grafana)：Adam Bien 的 Porcupine 库让配置专用 executor service（充当应用层的舱壁隔离）变得简单。Sebastian 写了一个扩展，通过 MicroProfile Metrics 暴露 Porcupine 的统计数据，再经 Prometheus 在 Grafana 中可视化。

[**Prometheus 与 Grafana 监控入门**](https://technology.amis.nl/2018/09/25/getting-started-on-monitoring-with-prometheus-and-grafana/)：这份来自近期 meetup 的演讲既讲了监控的「怎么做」也讲了「为什么」，并深入 Prometheus 与 Grafana 的具体细节。文内附有 meetup 的演讲幻灯片。

[**[视频] Boskey Savla：用 Prometheus/Grafana 监控 VKE Kubernetes 集群**](https://www.youtube.com/watch?v=TGA95ritIYc)：这段来自 VMware {code} Power Sessions 的视频演示了如何用 Prometheus 与 Grafana 监控通过 VMware Kubernetes Engine 部署的 K8s 集群。

[**自动化 Grafana dashboard 导入流程**](https://blogcodevalue.wordpress.com/2018/09/16/automate-grafana-dashboard-import-process/)：文章讨论了把 dashboard 自动导入 Grafana、用于监控 Kubernetes 集群上运行的应用的组件与流程。

#### Grafana 插件更新

本周我们更新了一款[高级插件](https://grafana.com/plugins?premium=1)。要更新自建 Grafana 中的任意插件，使用 grafana-cli 工具；Hosted Grafana 则可一键更新。

**已更新插件**

**New Relic Datasource** —— New Relic Datasource 高级插件现已完整支持 Insights API 与 NQRL 查询语言。最新版本新增了对 Insights API 注解查询的支持。

Grafana 中的注解（annotation）提供了一种在图上标记富事件（例如故障或部署）的方式。鼠标悬停在注解上时，可以看到事件描述与事件标签。

安装

#### 我们在招人！

Grafana Labs 又开放了新职位！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！

查看我们的开放职位。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**All Things Open 2018 | 北卡罗来纳州罗利 - 2018 年 10 月 21–23 日**

Tom Wilkie：RED 方法——如何为你的服务做插桩 —— RED 方法定义了架构中每个微服务都该测量的三个关键指标；它受 Brendan Gregg 的 USE 方法启发，给开发者一套可复用、可重复的插桩与建 dashboard 模板。

在这场演讲里我们会讨论应用插桩的几种模式、各自适用与不适用的场景，以及如何用 Prometheus 实现。我们会覆盖 Google 的 Four Golden Signals、RED 方法、USE 方法和 Dye Testing。也会讨论为什么一致性是降低认知负荷的重要手段。最后会讲这些方法的局限，以及能怎么弥补。

**OSMC 2018 | 德国纽伦堡 - 2018 年 11 月 5–8 日**

David Kaltschmidt：日志即将来到 Grafana —— Grafana 是一个开源 dashboard 平台，专注把时间序列数据画成漂亮的图。现在我们正在加入在 Grafana 内直接查看日志的能力。支持日志聚合让 Grafana 成为更好的故障响应工具：先用指标图把问题范围圈出来，然后无缝切过去查看和搜索相关日志，从而更好地理解问题发生时软件在做什么。演讲主体会展示如何部署支撑这套完整体验的各个部件。此外我还会展示 Grafana 在创建 dashboard 和维护其配置方面的最新特性。最后 10–15 分钟留给 Q&A。

**KubeCon + CloudNativeCon North America 2018 | 华盛顿州西雅图 - 2018 年 12 月 10–13 日**

David Kaltschmidt：用 Grafana 走通完整可观测性的开源路径 —— Grafana 正在「走下墙」。为了让它更适合交互式调试，David 和他的团队已经打通了可观测性的两大支柱——指标与日志。他们目前正在补齐 tracing，以完成整套故障响应体验。这一切都是为了把被 page 之后那关键的几分钟里切换上下文的成本降到最低。

这场演讲会演示我们用来把数据关联起来的各种方法。指标由 [Prometheus](https://grafana.com/oss/prometheus/) 提供。借助它的 histogram，可以提取请求延迟，用来给 Jaeger 的每个 tracing span 提供信息。Grafana 还会确保日志聚合系统的每一行都带上 span 与 trace ID，反过来也一样：把被记录的值关联到 span 上。

David 会展示这些开源部件应该如何部署，才能获得完整可观测性、并且是在一种能省下宝贵几分钟的顺手体验里。

我们也是 Cloud Native Computing Foundation 旗舰会议的骄傲赞助商。与 Kubernetes、Prometheus、OpenTracing、Fluentd、gRPC、containerd、rkt、CNI、Envoy、Jaeger、Notary、TUF、Vitess、CoreDNS、NATS、Linkerd 和 Helm 一起，让社区聚在一起四天，共同推进云原生计算的教育与进步。

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user)。

## 总结

- 本期没有版本增量，5.2.4 与 5.3.0-beta1 的信息与上期一字不差；读历史周报时可以直接跳过版本段落。
- 真正有存档价值的是 KubeCon NA 那场演讲预告：它把 Grafana 的路线图讲成了「metrics（Prometheus histogram 提延迟）+ logs（自动打上 span/trace ID）+ tracing（Jaeger）三向关联」，这是后来 Grafana 统一可观测性叙事的最早公开表述之一。
- Prometheus histogram 提取请求延迟去标注 Jaeger span，本质是用指标侧的聚合数据补齐采样后 trace 缺失的统计口径，这个思路在 trace 采样率很低时尤其有用。
- New Relic 插件对 Insights API 注解查询的支持，说明 annotation 已经不只是「标记部署事件」，而被当作跨数据源的事件通道使用。
- CFP 截止 10 月 15 日、早鸟票限量，这两条是本期唯一带时效性的信息，其余都是可长期引用的背景。
