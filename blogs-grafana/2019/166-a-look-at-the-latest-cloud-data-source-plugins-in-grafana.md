# 一览 Grafana 最新的云数据源插件

> 原文标题：A Look at the Latest Cloud Data Source Plugins in Grafana
> 原文链接：https://grafana.com/blog/a-look-at-the-latest-cloud-data-source-plugins-in-grafana/
> 发布日期：2019-04-05

---

## 核心要点

- 到 2019 年 4 月，Grafana 的云数据源版图是四家：2015 年内置的 AWS CloudWatch，以及在 v6.0 加入核心的 Azure Monitor 和 Google Stackdriver，加上走插件形式的 Oracle Cloud Infrastructure。
- Azure Monitor 一个数据源覆盖 4 类 Azure 服务（基础设施指标、应用指标与 insights、基于日志的指标、监控），并顺带继承 Grafana 的告警能力。
- Azure 大约两年前就有社区插件，此次「收入核心」的实际含义是支持等级升级：从「支持是零星发生的」变成承诺持续修复与改进。
- Stackdriver 插件的重要身份是 Grafana 里第一个用 React 写的数据源，2018 年 10 月在 Google Next 上发布 beta，几个月后在 Grafana v6.0 GA。
- Oracle 插件可安装在本地环境、Kubernetes 或虚拟机上，第一批支持 Compute Agent、Block Store、Load Balancer、Virtual Cloud Networks 四类 OCI 指标。
- 三家云厂商讲的是同一件事——避免厂商锁定：微软强调跨公有云/政府云体验一致，Google 强调开源可选择性，Oracle 强调托管 Kubernetes 不 fork。

## 导读

这篇是对 GrafanaCon 2019 一场演讲的整理，回答「Grafana 在云厂商数据源上到底做到哪一步了」。文章按 Azure、Stackdriver、Oracle 三段展开，每段都配了各自产品负责人的原话，因此除了功能清单，还能看到三家云厂商为什么要主动配合一个第三方可视化工具：云厂商提供指标 API，Grafana 提供一致的分析与告警体验，两边都不希望用户被单一控制台绑住。读完你能分清「社区插件」与「核心数据源」在支持承诺上的差别，也能知道 React 数据源这条技术路线是从 Stackdriver 开始试的。

---

Grafana Labs 的工程师们正把目光投向云端。

"这是一个新世界：我们有混合云和多云，" Daniel Lee 在 [GrafanaCon 2019 洛杉矶站](https://grafana.com/blog/2019/03/19/grafanacon-l.a.-recap-grafana-6.0-lgtm-and-more/?pg=a-look-at-the-latest-cloud-data-source-plugins-in-grafana&plcmt=in-text)的[演讲中](https://www.youtube.com/watch?v=CoMX5Ky7uwQ&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr&index=13)对台下听众说。而客户使用 Grafana 托管服务的优势在于，"他们可以把它部署在任何云上"，Lee 说。

"有了新的数据源和可以进入 Grafana 的新数据形态，你就能可视化、分析并理解你的所有系统，"Lee 说。"我们在与时俱进。"

除了 2015 年就加入 Grafana 的 AWS Cloudwatch，Grafana Labs 最近在 Grafana v6.0 中发布了 [Azure Monitor](https://grafana.com/docs/features/datasources/azuremonitor/?pg=a-look-at-the-latest-cloud-data-source-plugins-in-grafana&plcmt=in-text) 以及 [Google Stackdriver](https://grafana.com/docs/features/datasources/stackdriver/?pg=a-look-at-the-latest-cloud-data-source-plugins-in-grafana&plcmt=in-text) 插件。

"Grafana 的一切都是为了避开厂商锁定，"Lee 说。"这与我们『让指标民主化』的核心愿景吻合。"

下面来看最新的云数据源插件：

![四种云数据源在 Grafana 里的接入形态：三家已经进入核心、获得持续维护的承诺，Oracle 仍以独立插件形式提供；差异不在能不能连，而在支持等级。](/images/posts/grafana/166-a-look-at-the-latest-cloud-data-source-plugins-in-grafana/01-fanout.svg)

## Azure

[微软的 Azure Monitor](https://azure.microsoft.com/en-us/)对 Grafana 社区并不陌生，它已经以插件形式存在了近两年。

该插件支持四种不同的 Azure 服务：基础设施指标、应用指标与 insights、基于日志的指标，以及监控。"你可以在一个数据源里支持三种不同类型的指标，"Lee 说。"额外的好处是，你还能得到 Grafana 的告警。"

但既然它已经是插件了，为什么还要把它搬进 Grafana 的核心？"我们基本上是在承诺一个更高等级的支持，"Lee 解释道。"插件那么多，对它们的支持往往是零星的。但现在有了 Azure Monitor，我们承诺让它保持在最佳状态、持续改进它、并修掉出现的任何 bug。"

所以，如果有越来越多的 Azure Monitor 客户报告问题，"它会在一天内解决，"Lee 说。

和 Grafana Labs 一样，微软也希望 Azure 能在不同服务之间保持灵活。"比较棒的一点是，可以把来自多个来源的数据合成一张可视化，从 CPU 百分比这类指标一直到 application insights，"微软杰出工程师 Brendan Burns 说。

"说到指标，人们想要一致性，"Burns 说。虽然 Azure 既支持政府云也支持公有云，"能横跨所有这些云是很棒的，但当你碰到监控这种事时，你希望无论在哪里，它的外观和感觉都是一致的。"

除了能对不同数据源做"混搭"，"能把 Grafana 提供给那些在 Azure 内部使用 SaaS 监控的人，也是件很棒的事，"Burns 说。

Burns 强调的 Azure Monitor 插件其他特性还包括：即使在 Grafana 的行内体验里，也能编辑查询。

此外，借助其 log analytics 服务，Azure 可以帮助管理 Kubernetes 集群——把日志直接打到标准输出流、把数据送进 log analytics、再在 Grafana 里把信息可视化出来。"对用户来说这是非常强大的能力，"Burns 说。

而维度过滤、模板化和告警这类能力，"对很多人来说是很好的附加值，"Burns 说。

换句话说，Lee 说，Azure Monitor 插件"有点像个庞然大物"。

## Stackdriver

Google 通过 [Stackdriver](https://cloud.google.com/stackdriver/) 提供了一整套产品，帮助改善 GCP 以及其他云环境上的开发体验。

Stackdriver 包含的服务有：monitoring（面向平台系统应用、你自己的指标和自定义指标）、logging（基于日志的指标与告警）、APM（提供 Trace 和 Profiler；Debug 在生产中），以及 IRM（面向实例与实例仓库的指挥控制系统）。实例响应管理（instance response management）也是去年引入的。

但有一个领域是 GCP 没能领先的。"我们收到大量用户反馈说，作为 GCP 用户，我们喜欢 Stackdriver 这些年的改进，但在 UI 可视化方面，我们还是喜欢 Grafana 的做法，"Google Stackdriver 产品经理 Joy Wang 说。

于是在 2018 年初，GCP 团队联系了 Grafana Labs，一起合作构建插件。或者按 Wang 的说法："我提了一些需求，Daniel 干了所有的活。"

"和 Google 合作很棒，他们帮我们解决了所有问题，"Lee 谈到开发过程时说。"某种意义上他们有点像小白鼠，因为这是 Grafana 里第一个用 React 写的数据源。"

到 2018 年 10 月，Stackdriver 插件的 beta 版在 Google Next 上公布，几个月后，该特性在 Grafana v6.0 上进入 GA。

"在 Google，很多项目都是开源的，我们相信作为 GCP 用户，你能从 Grafana 这样的开源方案中获益，因为你可以为自己拥有的所有基础设施选择想要的监控方案，"Wang 说。

Wang 还向 GrafanaCon 的参会者预告了今年 Stackdriver 的重要更新。"基本上，我们在 UI 上做了很多事，让用户能把 SRE 最佳实践落地，并把这些最佳实践分享给同事，"她说。

在监控前端，Stackdriver 将引入更多 widget，并允许用户在仪表盘层级应用 group-by 和过滤器，以及保存某个仪表盘的视图。"你可以用不同的方式切分和组合你的指标，"Wang 说。"这会帮用户更快地做上下文内的即席分析。"

Stackdriver 也在引入 Kubernetes 监控，而 SLO 监控是 Google SRE 的另一个核心概念。"我们正在努力把服务级监控和 SLO 监控开箱即用地提供给用户，"Wang 说。

最后，会有"万物皆 API"，Wang 说。"今年晚些时候，我们还会发布 account API 仪表盘，让用户能端到端地自动搭好自己的监控。我们还会提升指标粒度与保留时长。"

"这只是我们正在做的功能中的一小部分，"Wang 说。"后面还有很多。"

> 💡 **译注**：这篇文章里三家厂商反复提到的「避免厂商锁定」，在监控领域的实际含义是「把存储与计算分开」。云厂商的数据源插件只负责把厂商 API 上的指标读出来，聚合、告警规则、仪表盘定义都留在 Grafana（或 Grafana Cloud）这一侧。这样换云时迁移的是查询与看板，而不是重新造一套监控。代价也很直接：跨云查询走的是各家的 API 限流，延迟与配额都不由你控制，所以「多云统一视图」通常只适合作为汇总层，深度排障仍要回到原厂控制台。

## Oracle

[Oracle Cloud Infrastructure](https://cloudnative.oracle.com/)（OCI）让用户可以启动从 VM 到裸金属服务器到 GPU 规格的任何类型实例，全都在同一套 API 和控制台里完成。但最近"我们一直在大量投入支持容器原生工作负载，"Oracle Cloud Native Labs 解决方案开发副总裁 Mies Hernandez van Leuffen 说。

于是在 2018 年 12 月，Oracle [发布](https://www.oracle.com/corporate/pressrelease/oracle-cloud-native-framework-121118.html)了 Oracle Cloud Native Framework，其中包含 Oracle 的托管 Kubernetes 方案（OKE），以及一个完全兼容 Docker v2 的容器镜像仓库。

"这个托管 Kubernetes 方案跑的是原版 Kubernetes，没有任何 fork，"Van Leuffen 说。

"同时，我们一直在和扎根开源的其他公司大量合作，建立这些生态伙伴关系，"Van Leuffen 说。"为此，我们非常兴奋地发布我们的 Grafana 插件。"

[Oracle 插件](https://grafana.com/plugins/grafana-oracle-datasource/license?pg=a-look-at-the-latest-cloud-data-source-plugins-in-grafana&plcmt=in-text)可以安装在本地环境、通过 Kubernetes、或者装在虚拟机上。它让用户可以把 OCI monitoring 服务中的指标呈现出来并绘制成图。"我们目前支持的指标有 Compute Agent、Block Store、Load Balancer 和 Virtual Cloud Networks，"Van Leuffen 说。

从最开始，让企业看到 Oracle 插件的价值就并不困难。"我们有一个很酷的首发客户，已经在生产里用上了，"Van Leuffen 说。"它叫 [Booster Fuels](https://www.trybooster.com/)，他们的业务本质上是把加油站送到你的车旁，而不是反过来。"

Van Leuffen 补充道："我们的使命实际上是构建客户可部署的、以容器为中心的云原生方案，弥合 OCI 今天的状态与客户希望使用的那些我们熟知且喜爱的开源项目之间的差距。"

在 [YouTube 上](https://www.youtube.com/watch?v=EsU8558QQIw&list=PLDGkOdUX1UjqKc3ryyoSpWZvs7yktklQr)查看更多 GrafanaCon2019 的演讲。

## 总结

- 「在核心」与「是插件」的区别不是技术能力，而是支持承诺：核心数据源意味着持续修复与改进，插件则常见「支持零散、随作者意愿衰减」。
- Azure Monitor 的独特之处是单一数据源覆盖三类指标（基础设施、应用 insights、日志型），这意味着「同一张图上混合基础设施与应用指标」不需要跨数据源 join。
- Stackdriver 插件在 Grafana 历史上是 React 数据源的首个落地案例，它同时也是 Grafana 6.0 那条「插件改用 React / `@grafana/ui`」技术路线的起点。
- 云厂商配合的动机是一致的：它们提供 API 和计费，Grafana 提供一致的分析与告警体验。多云统一视图适合汇总与粗排障，深度排障仍要回到原厂控制台。
- Oracle 的插件仍是外部插件形态，能力边界由 OCI monitoring 暴露的指标集决定，当时只覆盖 Compute Agent、Block Store、Load Balancer、VCN 四类。
