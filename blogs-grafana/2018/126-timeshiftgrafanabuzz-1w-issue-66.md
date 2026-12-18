# timeShift（GrafanaBuzz，周报）第 66 期

> 原文标题：timeShift(GrafanaBuzz, 1w) Issue 66
> 原文链接：https://grafana.com/blog/timeshiftgrafanabuzz-1w-issue-66/
> 发布日期：2018-10-27

---

## 核心要点

- Grafana **v5.3.2** 共 12 条修复，其中两条是**安全修复**：InfluxDB/Graphite/Postgres 查询编辑器里的跨站脚本（XSS，#13667）、LDAP 超级管理员同时成为组织管理员的权限问题（#13710）。
- Postgres 数据源在同一版里被修两次：查询编辑器的 XSS（#13667，同期还涉及 InfluxDB/Graphite）与模板变量报错（#13692）——5.3 新上的 Postgres 查询编辑器在补丁版里补了安全与变量两处。
- Cloudwatch 修复竞态导致的服务 panic（#13674）与非法 percentile 统计量的校验（#13633）；Docker 镜像把 `curl` 加了回去（#13794）。
- All Things Open 到场 **4500+** 人，Tom Wilkie 的 RED 方法演讲站满全场；GrafanaCon LA 早鸟票只剩少量，10 月 31 日后涨价。
- 插件更新三个：Kentik Connect Pro 支持自定义维度与保存的过滤器、Instana 数据源补充指标目录、Dynatrace 数据源支持正则过滤序列。

## 导读

这是 timeShift 周报第 66 期。主线是 v5.3.2 的修复清单，以及三条插件更新（其中一条是付费插件）。修复清单里有两条安全项和一条竞态崩溃，实用价值高于同期的一般补丁；插件那一节则能看出 2018 年底 Grafana 的商业化路径：付费插件与 SaaS 厂商的深度集成已经开始成规模。读完你可以判断 5.3.2 是否必须升、以及当时 Grafana 插件生态里"数据源即产品"的形态。

---

### 欢迎来到 TimeShift

本周，专注开源技术的会议 All Things Open 在北卡罗来纳州罗利举行，现场挤得满满当当，超过 **4,500** 名参会者。Grafana Labs 的 Tom Wilkie 带着他的 [RED 方法：如何给你的服务做插桩](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?utm_source=blog&utm_campaign=timeshift_66&pg=timeshiftgrafanabuzz-1w-issue-66&plcmt=in-text) 演讲登台，听众站满了全场。我们很高兴能在 ATO 演讲并赞助，也期待明年再来。

**GrafanaCon LA** 的[早鸟票](https://ti.to/grafanacon/grafanacon-la-2019)只剩最后几张了。一定要在 10 月 31 日涨价之前把票拿到手。

有想在这里分享的文章？[联系我们](mailto:hello@grafana.com)！

> **最新稳定版：Grafana v5.3.2**
>
> 本次发布中的更新：
>
> - InfluxDB/Graphite/Postgres：防止查询编辑器中的跨站脚本（XSS）#13667，感谢 @svenklemm
> - Postgres：修复模板变量报错 #13692，感谢 @svenklemm
> - Cloudwatch：修复因竞态条件导致的服务 panic #13674，感谢 @mtanda
> - Cloudwatch：修复对非法 percentile 统计量的校验 #13633，感谢 @apalaniuk
> - Stackdriver/Cloudwatch：当 cloudwatch/stackdriver 数据源响应中不含单位时，允许用户在图表面板里修改单位 #13718，感谢 @mtanda
> - Stackdriver：多种资源类型时 stackdriver user-metrics 响应重复 #13691
> - 变量：修复文本框模板变量在没有默认值时工作不正常 #13666
> - 变量：修复使用 `${var}` 格式时的变量依赖检查 #13600
> - Dashboard：修复 `kiosk=1` URL 参数应把 dashboard 置为 kiosk 模式 #13764
> - LDAP：修复超级管理员同时成为组织管理员的问题 #13710，感谢 @adrien-f
> - Provisioning：修复删除已 provision 的 dashboard 文件夹时应清理 provisioning 元数据 #13280
> - Docker：把 `curl` 加回 Docker 镜像以便运维使用 #13794
>
> 立即下载 Grafana v5.3.2

> **GrafanaCon LA**
>
> 早鸟票现已开售。2019 年 2 月 25–26 日，来加州洛杉矶与我们一起度过两天，主题聚焦 Grafana 与开源监控生态。你会了解到 Grafana 本身，以及更广阔生态里的新项目与即将到来的项目，比如 Prometheus、Graphite、InfluxDB、Kubernetes 等等。

> 💡 **译注**：为什么查询编辑器里的 XSS 值得单独拎出来？因为这类漏洞的位置很特殊——出问题的不是「展示数据」的地方，而是「构造查询」的地方。Grafana 的查询编辑器会把表名、列名原样渲染进下拉选项与编辑器，如果这些名字来自数据库（而数据库里的表名可能由别的系统创建），攻击者就能通过一个特制的表名在 Grafana 页面上执行脚本。查询编辑器的权限通常不低（能读所有数据源），所以一个 XSS 的实际影响远大于它的 CVSS 评分。同期的 #13280 则是另一类问题：provisioning 的元数据没有被一并清理，导致「文件已删、Grafana 里还留着一条只读的孤儿记录」，运维时表现为「怎么删都删不掉」。

#### 博客圈精选

[**用 Prometheus 和 Grafana 落地 SLO**](https://engineering.bitnami.com/articles/implementing-slos-using-prometheus.html)：这篇文章讨论了服务可用性方面的通用术语，如 SLA、SLO 与 SLI，并演示如何用 Prometheus 采集数据、用 Grafana 构建总览 dashboard。文中还提到了 Tom Wilkie 的 RED 方法概念。

[**[视频] DevOps 基础：监控你的运维**](https://www.youtube.com/watch?v=Ah0DvHzTb5M)：在这个视频里，Kai Hendry 展示了他如何用 Grafana 做 dashboard 与告警，来盯住自己的 CloudWatch 指标。

[**[视频] 用 OMS 的容器监控方案监控 AKS 集群**](https://www.youtube.com/watch?v=aq_pd2c4dqc)：[Engineers.sg](http://Engineers.sg) Meetup 最近发布了一段视频，演示监控 AKS 集群的几种方式。

[**在你的 Kubernetes 集群上部署 Helm / Tiller、Prometheus、AlertManager、Grafana、Elasticsearch —— 第 2 部分**](https://www.youtube.com/watch?v=aq_pd2c4dqc)：在这个系列的第二部分里，Eli 带我们走完 Prometheus 与 Grafana 的安装与配置。这份指南属于一个更大的系列，主题是如何配置并监控一个三主节点的 Kubernetes 集群。

#### 我们在招人！

Grafana Labs 又新增了开放职位！你热爱开源软件吗？你享受攻克复杂挑战、构建未来吗？想和一群很棒的人共事吗？来做下一个加入我们团队的人吧！查看我们的开放职位

#### Grafana 插件更新

本周我们分享几个插件更新，其中包含一个[付费插件](https://grafana.com/plugins?premium=1&utm_source=blog&utm_campaign=timeshift_66&pg=timeshiftgrafanabuzz-1w-issue-66&plcmt=in-text)的更新。要更新自建 Grafana 里的插件，用 `grafana-cli` 工具；Hosted Grafana 则支持一键更新。

**插件更新：Kentik Connect Pro** —— Kentik Detect 是一个做网络分析与 DDoS 检测的 SaaS 服务。这套 Grafana App 最近更新了两个新特性：

- 在 Grafana 里做 adhoc 过滤时，支持自定义维度（用户特定的列）。
- 支持使用 Kentik 门户里保存的过滤器（Saved Filters）在 Grafana 里做 adhoc 过滤。

**插件更新：Instana 数据源** —— 本次更新为指标目录新增了一些指标。

**付费插件更新：Dynatrace 数据源** —— Dynatrace 数据源插件最近的更新加入了按正则过滤序列的能力。

#### 即将举行的活动

在两次代码推送之间，我们喜欢在各种会议与 meetup 上演讲、赞助和参与。我们也希望把世界各地与 Grafana 相关的活动都提一下。如果你正在办这样的活动，告诉我们，我们会列在这里。

**OSMC 2018 | 德国纽伦堡 - 2018 年 11 月 5–8 日**

David Kaltschmidt：*日志正在进入 Grafana* —— Grafana 是一个开源 dashboard 平台，专注把时序数据画成漂亮的图。现在我们正在加入在 Grafana 里直接查看日志的能力。支持日志聚合让 Grafana 成为更好的事件响应工具：先用指标图做视觉上的定位，然后无缝切过去查看和搜索相关日志文件，从而更好地理解问题发生时软件在做什么。演讲的主要部分会展示如何部署这套集成体验所需的各个部分。此外我会演示 Grafana 在创建 dashboard 与维护其配置方面的最新特性。最后 10–15 分钟留给问答。

**InfluxDays 2018 | 旧金山 - 2018 年 11 月 7–8 日**

Matt Toback：*为 Flux 优化 Grafana 平台* —— Flux 是 InfluxData 新的数据脚本语言（原名 IFQL），它让分析型与数据科学型查询都变得更强。Matt 会快速过一遍这门语言的特性和一次可用部署涉及的各个组件。Grafana 是一个开源 dashboard 方案，与 Flux 一样热衷于分析与数据科学。正因如此，他们非常期待展示 Grafana 里新的 Flux 支持，以及几个常见分析场景，帮你把数据的价值榨出来。

在这个演讲中，来自 Grafana Labs 的 Matt Toback 会分享他们在 Grafana 的 Flux builder 上所做的最新更新。

**KubeCon + CloudNativeCon North America 2018 | 华盛顿州西雅图 - 2018 年 12 月 10–13 日**

David Kaltschmidt：*在 Grafana 里走开源的通向完整可观测性之路* —— Grafana 正在「离开墙面」。为了让它更有用于交互式调试，David 和他的团队已经整合了可观测性的两大支柱——指标与日志。他们目前正在加入 tracing，以补全事件响应体验。这一切都是为了把被寻呼之后那关键的几分钟里切换上下文的成本降到最低。

这个演讲会演示我们用来把数据关联起来的各种方法。[Prometheus](https://grafana.com/oss/prometheus/) 提供指标。通过它的直方图，可以提取请求延迟，用来为 Jaeger 的每个 tracing span 提供信息。Grafana 还会确保日志聚合系统里的每一行都带上 span ID 与 trace ID 注解，反过来也成立：把记录的数值关联到 span 上。

David 会展示这些开源组件应当如何部署，才能在一种吸引人的用户体验里实现完整可观测性，从而省下宝贵的几分钟。

我们也是 Cloud Native Computing Foundation 旗舰会议的骄傲赞助方。与 Kubernetes、Prometheus、Cortex、OpenTracing、Fluentd、gRPC、containerd、rkt、CNI、Envoy、Jaeger、Notary、TUF、Vitess、CoreDNS、NATS、Linkerd 和 Helm 一起，看社区如何用四天时间推进云原生计算的教育与进展。

#### 我们做得怎么样？

希望你喜欢这一期 TimeShift。你怎么看？还有哪些类型的内容你希望在这里看到？在下面给本期留言，或者到我们的[社区论坛](https://community.grafana.com?utm_source=blog&utm_campaign=timeshift_66&pg=timeshiftgrafanabuzz-1w-issue-66&plcmt=in-text)发帖。

在 [Twitter](https://twitter.com/grafana) 上关注我们，在 [Facebook](https://www.facebook.com/grafana) 上点赞，并加入 [Grafana Labs 社区](https://grafana.com/auth/sign-up/create-user?utm_source=blog&utm_campaign=timeshift_66&pg=timeshiftgrafanabuzz-1w-issue-66&plcmt=in-text)。

## 总结

- 5.3.2 是 5.3 系列里最该升的一版：两条安全修复（查询编辑器 XSS、LDAP 权限）加一条 Cloudwatch 竞态 panic，任一条命中都直接影响可用性或安全性。
- 5.3.2 一个补丁版里同时出现 Postgres 的 XSS 与模板变量修复，说明「新功能随大版本进来、问题随补丁版收尾」是常态：新数据源上线初期不宜直接放生产，先在小范围验证查询与变量。
- 两条运维体验修复容易被忽略但很实际：provisioning 删除文件夹要清元数据（否则留下删不掉的孤儿项）、`kiosk=1` 应进入 kiosk 模式（TV 场景依赖这个）。
- 插件小节是本期最有趋势价值的部分：SaaS 厂商把 Grafana 当作数据展示前端（Kentik、Instana、Dynatrace），「数据源即产品」的形态在 2018 年底已经成型。
- 全文无可验证的性能数据，修复清单的细节应回查对应 PR；周报本身适合用来补时间线，不适合当版本升级依据。
