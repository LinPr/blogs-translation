# ObservabilityCON 2021：Grafana Labs 全部新发布一览

> 原文标题：ObservabilityCON 2021: Your guide to the newest announcements from Grafana Labs
> 原文链接：https://grafana.com/blog/observabilitycon-announcements/
> 发布日期：2021-11-10

---

## 核心要点

- 大会覆盖多条产品线：Grafana OnCall 进入 beta 预览（Grafana Cloud 的 Free / Pro / Advanced 三档均可用）、Grafana Enterprise Traces 补齐企业栈、Tempo 1.2、Loki 2.4、recorded queries、CloudWatch / Kubernetes / WSO2 三套 Cloud 集成、基数分析工具、查询分片，以及 k6 的 Prometheus 输出与浏览器自动化。
- Tempo 1.2 首次支持搜索，并在开启搜索的情况下仍比 v1.1 高效约 1.5 倍；不开搜索则接近 2 倍。
- Loki 2.4 引入三服务（`read` / `write` / 后端）部署模型与单二进制多副本共享 hash ring，让非 Kubernetes 环境也能跑高可用日志集群。
- 查询分片（query sharding）把一次命中 8 万 series、6 小时窗口的中等基数查询从 38 秒压到 4 秒；该能力只在 Grafana Enterprise Metrics 与 Grafana Cloud Metrics 上可用。
- CloudWatch 集成不额外收费：自定义指标不加价、查询完全免费，只按摄入数据量计费，指标统一转成 Prometheus 格式后用 PromQL 查询。
- k6 OSS 通过 `xk6-output-prometheus-remote` 获得 Prometheus 官方输出支持；`xk6-browser` 以 public beta 形式通过 Chrome DevTools Protocol 提供浏览器端到端测试。

## 导读

这是一份大会发布清单，覆盖指标、日志、追踪、告警、负载测试五条线。它本身不是技术长文，但每个条目都包含关键数字和「能用 / 不能用」的边界——比如 Tempo 1.2 的效率倍数、查询分片依赖哪个商业版本、CloudWatch 集成的计费方式。把它当作 2021 年底 Grafana 生态的能力地图来读最有效率：哪些能力已经 GA、哪些还在 beta、哪些只在付费版本里有。

---

今天上午的 [ObservabilityCON](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 主题演讲中，我们公布了一批为我们的客户与社区打造的项目和功能增强，[这些成果令人兴奋](https://grafana.com/go/observabilitycon/2021/keynote/?pg=blog&plcmt=in-text)。

而且事情还没完。整周里我们会持续揭晓新功能、用实时 demo 深入细节，并分享塑造可观测性未来的计划。要看的发布和功能实在太多，我们希望确保你知道去哪里获取更多信息。下面就是 Grafana Labs 全部最新发布的指南。

## Grafana OnCall：更好的值班管理

主题演讲中最令人兴奋的发布之一，是 Grafana OnCall 的 beta 预览——一个在 Grafana Cloud 中提供的易用值班管理工具。它源自 Grafana Labs [不久前对 Amixr 的收购](https://grafana.com/blog/2021/11/09/announcing-grafana-oncall/?pg=blog&plcmt=in-text)，旨在通过更简单的工作流和为开发者量身定制的界面，帮助 DevOps 与站点可靠性工程（SRE）团队减少值班管理中的重复劳动。

有了 Grafana OnCall，团队不必再分别管理来自 Grafana、Prometheus 和 Alertmanager 的告警，这既降低了漏掉重要更新的风险，也减少了接收和响应通知所花的时间。OnCall 可以轻松集成进现有的 Grafana Cloud 部署，与既有的告警来源和监控工具协同工作，让团队快速上手。

OnCall 包含可定制的升级策略、高级路由策略、基于 Google Calendar 的工作流、Slack 集成、自动分组等关键功能。[阅读这篇博客](https://grafana.com/blog/2021/11/09/announcing-grafana-oncall/?pg=observabilitycon-announcements&plcmt=in-text)了解详情，或[观看 demo](https://grafana.com/go/observabilitycon/2021/alerting/?pg=blog&plcmt=in-text) 看 OnCall 实战。想上手的话，[注册一个免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，再参考[文档](https://grafana.com/docs/grafana-cloud/oncall/?pg=blog&plcmt=in-text)，几分钟就能完成配置。

Grafana OnCall 以 beta 预览形式提供给使用 Free、Pro 和 Advanced 三档的 Grafana Cloud 客户。

## 更安全的追踪：Grafana Enterprise Traces

Grafana Enterprise Traces（GET）补上了[企业栈](https://grafana.com/products/enterprise/?pg=blog&plcmt=in-text)的最后一块拼图。正如 Grafana Enterprise、Grafana Enterprise Metrics 和 Grafana Enterprise Logs 把你在 Grafana、Cortex 和 Loki 里喜欢的一切变成适合大型组织运行的产品，我们用基于 [Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 的 Enterprise Traces 把这幅图景补全了。

与 Grafana Tempo 一样，GET 建立在一套独特的 trace 索引、存储与管理控制方法之上，使企业能够安全地大规模运行。组织里的每个人都可以访问所有与自己相关的 trace 数据；而那些有特定安全策略、或身处受监管行业的公司，可以借助内建的 Grafana 界面轻松管理权限与设置，把所需资源开放给具体个人，同时不牺牲成本。

想进一步了解 Grafana Enterprise Traces，请观看[演示](https://grafana.com/go/observabilitycon/2021/tracing/?pg=blog&plcmt=in-text)，并阅读[发布博客](https://grafana.com/blog/2021/11/09/introducing-grafana-enterprise-traces/?pg=observabilitycon-announcements&plcmt=in-text)。如果已经准备好上手 GET，可以查阅[文档](https://grafana.com/docs/enterprise-traces/?pg=blog&plcmt=in-text)，或直接[联系我们](https://grafana.com/contact?about=grafana-enterprise-traces&pg=blog&plcmt=body-txt)。

## Tempo 1.2 让追踪监控效率提升一倍

Grafana Tempo 1.2 是第一个支持搜索的版本，还带来了可扩展的单二进制部署、更高的效率等等。主要亮点：

- [近期 trace 搜索（Recent traces search）](https://grafana.com/docs/tempo/latest/getting-started/tempo-in-grafana/?pg=observabilitycon-announcements&plcmt=in-text#tempo-search?pg=blog) 让你可以原生地在 Tempo 中搜索那些仍留在 ingester 里的 trace。可以按来源服务、时长区间，以及应用埋点中包含的 span 级与进程级属性（例如 HTTP 状态码、客户 ID 等）来搜索。
- 新的**[可扩展单二进制（scalable single binary）](https://grafana.com/docs/tempo/latest/operations/deployment/?pg=observabilitycon-announcements&plcmt=in-text#scalable-single-binary?pg=blog)** 允许横向扩展一个包含全部组件的单二进制。这些组件的行为仍与完全分布式部署时一致（即每个 distributor 都向每个 ingester 推送），但由于打包成一个二进制，运维负担可以降低。
- Tempo 1.2 是 Tempo 有史以来**性能最好**的版本。下图展示的是「接收字节数 ÷ Tempo 总 CPU 使用量」，它大致刻画了 Tempo 摄入、组织与查询 trace 的效率。

> 💡 **译注**：为什么「不建索引 + 单二进制」这两件事会一起出现在一个发布里？因为 Tempo 的成本模型几乎全在写入侧和存储侧：不做倒排索引，写入就退化成「攒块、压缩、上传对象存储」这样可预测的顺序 IO，CPU 才可能降下来；而一旦软件本身变便宜了，最耗人力的就不再是容量规划，而是「你有多少个需要单独调度的组件」。scalable single binary 正是针对后者的：组件逻辑不变，但部署单元从十几个变成一个，适合还没有专职平台团队的规模。

如果想用 Tempo 但又不想自己运维，最简单的路径是 Grafana Cloud。[我们的免费额度包含 50GB trace](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)，几分钟就能开始。你可以[在这里免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)。

## Loki 2.4 发布

Loki 2.4 的主题是让 [Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text) 更易运维。我们构建了新的三服务部署模型，让 Loki 运维者能比以往更快地搭起高可用、可扩展的日志集群，并特别关注非 Kubernetes 环境的可用性。

除此之外，Loki 2.4 还支持[乱序日志行（OOO log lines）](https://grafana.com/blog/2021/09/16/avoid-dropped-logs-due-to-out-of-order-timestamps-with-a-new-loki-feature/?pg=observabilitycon-announcements&plcmt=in-text)、按日志流和按租户自定义的日志保留策略，以及一套便于清除你不想保留的日志数据的删除 API。别担心——好玩的功能并不全是给运维准备的。我们同样对 Loki 日志面板和 Explore 视图做了大量改进，让在 Grafana 里浏览日志比以往更容易。

要了解全部新功能，Loki 团队会在 ObservabilityCON 上带你走一遍完整的[演示](https://grafana.com/go/observabilitycon/2021/easy-to-use-loki?pg=blog&plcmt=in-text)。你也可以查阅全部 Loki [文档](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=in-text)。

上手 Loki 最简单的方式是 Grafana Cloud。[免费额度包含 50GB 日志](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)，几分钟就能开始。你可以[在这里免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)。

## recorded queries 把「某个时间点的数据」变成时间序列

recorded queries 允许你把某些非时间序列查询的结果导出到企业版后端，从而把数据按时间留存下来，让客户自行构建时间序列。

这个新功能对使用插件的企业客户尤其有用，因为我们很多新插件（比如 ServiceNow 和 Jira）不返回时间序列，客户原本无法把历史数据画成随时间变化的曲线。有了 recorded queries，现在可以了。

你可以收看我们在 ObservabilityCON 上的[演示](https://grafana.com/go/observabilitycon/2021/grafana-observability/?pg=blog&plcmt=in-text)，进一步了解 recorded queries。

## 开箱即用的仪表盘与告警

### AWS CloudWatch 集成

CloudWatch Metrics 集成是一项托管服务：点几下就能把 AWS CloudWatch 的指标自动拉进 Grafana Cloud，并获得预置仪表盘、告警和极快的查询，且不额外收费。

与其他方案相比，使用这个集成不需要安装任何额外组件：连接 CloudWatch API、拉取指标数据、存入 Grafana Cloud 所需的全部基础设施都由我们管理。

我们的系统每隔几分钟会从 CloudWatch API 请求指标数据，并将其转换为 Prometheus 指标。随后这些指标会与其他所有 Grafana Cloud 指标一起存入我们兼容 Prometheus 的后端，集中在一处。这意味着一旦指标存进 Grafana Cloud，就可以用 PromQL 语言查询且不额外收费，你还能享受到我们托管 Prometheus 后端的长期保留、可靠性与性能。

这个集成不对自定义指标额外收费，查询完全免费。只为摄入的数据付费，仅此而已。

![CloudWatch 集成是一条托管的数据搬运链：我们替你完成 API 拉取与格式转换，你的账户里不需要跑任何采集组件，指标最终落在同一个 Prometheus 兼容后端里被 PromQL 查询。](/images/posts/grafana/788-observabilitycon-announcements/01-cloudwatch-integration.svg)

要了解更多，请收看我们在 ObservabilityCON 上的 AWS CloudWatch 集成[专场](https://grafana.com/go/observabilitycon/2021/metrics-platform/?pg=blog&plcmt=in-text)，并参考[文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-cloudwatch/?pg=blog&plcmt=in-text)。

### Kubernetes 集成

今年五月，我们[发布了 Kubernetes 集成](https://grafana.com/blog/2021/05/19/easily-monitor-and-alert-on-your-kubernetes-clusters-with-the-new-grafana-cloud-integration/?pg=observabilitycon-announcements&plcmt=in-text)，帮助用户借助 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=in-text)——我们为向 Grafana Cloud 发送指标、日志和 trace 数据而优化的轻量可观测性数据采集器——轻松监控并告警 Kubernetes 集群的核心指标。自那以后我们做了一些改进，帮助客户走得更远。更多信息请参考[文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-kubernetes/?pg=blog&plcmt=in-text)。

**通过 Grafana Agent 改进指标采集**

我们做的关键改进之一在 agent 上。此前配置 kubelet、cadvisor 之类的抓取端点既耗时又容易出错，所以我们想让这件事变简单。现在，用户可以借助 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=in-text)——我们为向 Grafana Cloud 发送指标、日志和 trace 数据而优化的轻量可观测性数据采集器——轻松监控并告警 Kubernetes 集群的核心指标。

**一键式配置**

用户现在可以通过集成向导使用引导式配置，上手更容易，并且包含 Helm chart。针对仍在进行中的数据源，我们还提供了额外说明，以及为指标类型建立白名单的方法。目前这些仍需要手动编辑配置片段来完成，但我们希望将来也能让这一步更简单，敬请期待更多配置改进。

**按你的指标需求提供开箱即用仪表盘**

Kubernetes 集成自带预置的仪表盘和告警——包括来自原 Kubernetes mixin 的六个仪表盘。配置好 Kubernetes 集成后，你会被直接引导到与你相关的内容。

一定要观看我们 Kubernetes 能力的[完整演示](https://grafana.com/go/observabilitycon/2021/metrics-solutions/?pg=blog&plcmt=in-text)，并了解上手时的最佳实践。

### WSO2 Enterprise Integrator

[WSO2 Enterprise Integrator](https://wso2.com/integration/)（WSO2 EI）的集成运行时引擎可以在企业架构中身兼数职：它可以是 ESB、流式数据处理器，也可以是微服务集成器。部署方式包括本地、云上、混合，或任意容器编排平台。

这个集成由五个仪表盘组成，分别提供以下信息：

- **Node Metrics** 展示节点级信息，包括 JMV 相关数据、节点上部署的资源清单，以及请求相关指标。
- **Cluster Metrics** 展示集群概览，包括集群由哪些节点组成、这些节点上部署的资源清单，以及请求相关指标。
- **API Metrics** 深入展示特定 API，这些 API 可以部署在多个节点上。
- **Proxy Service Metrics** 深入展示特定 Proxy Service，它可以部署在多个节点上。
- **Inbound Endpoint Metrics** 深入展示特定 Inbound Endpoint，它可以部署在多个节点上。

你可以参考[文档](https://grafana.com/docs/grafana-cloud/integrations/integrations/integration-wso2-enterprise-integrator/?pg=blog&plcmt=in-text)现在就获取 WSO2 Enterprise Integrator 集成。

如果你还不熟悉：Cloud 集成包含一套精心挑选的默认指标、预配置的 Grafana 仪表盘和告警，由部署进你环境的 Grafana Agent 驱动。因此 Cloud 集成把过去在 Grafana 中监控任何服务所需的配置、安装、连接与维护工作全部抽象掉了。参见[安装与管理集成](https://grafana.com/docs/grafana-cloud/integrations/install-and-manage-integrations/?pg=blog&plcmt=in-text)了解如何使用集成，并查看[当前可用的集成列表](https://grafana.com/docs/grafana-cloud/integrations/integrations/?pg=blog&plcmt=in-text)。

## 针对高基数数据的分析改进

我们从客户那里反复听到的一个痛点是：很难判断自己发送进可观测性系统的数据在成本、基数和有用性上表现如何。这就是我们构建新基数分析工具的原因——它通过预置仪表盘让用户快速下钻 Prometheus 指标数据，回答这类问题：

*「某个指标关联了多少个 series？」*

*「对某个 label 来说，它的取值在所有时间序列上如何分布？」*

*「对某个指标来说，每个 label 的取值数量是多少？」*

结果如何？用户得以优化基数、压低成本。

想进一步了解基数分析，请观看 ObservabilityCON 上的[演示](https://grafana.com/go/observabilitycon/2021/metrics-platform/?pg=blog&plcmt=in-text)。

> 💡 **译注**：为什么「基数」值得单独做一个工具？在 Prometheus 数据模型里，series 由指标名 + 一组 label 唯一确定，而每个 series 都是一条独立的时间线。一个取值域很大的 label（用户 ID、请求 ID、URL 全路径）会让 series 数量爆炸，进而同时抬高内存、磁盘和查询成本——而且往往是无意造成的，因为写埋点的人看不到账单。基数分析工具的「为什么」就在这里：它把「哪个 label 在制造 series」这件事从推测变成可查询的事实，让优化有明确对象。

## 查询分片：查询快 10 倍

查询分片（query sharding）大幅降低执行高基数指标查询所需的时间，让你能更快排查潜在故障，并以过去不可能的方式调查高基数数据。

举个例子，这里我们挑了一个中等基数的查询，六小时内触及 8 万 series。你可以看到耗时从 38 秒改善到 4 秒。

要享受查询分片的好处（尤其在指标数以亿计的场景），你需要使用 Grafana Enterprise Metrics（我们的本地部署版本）或 Grafana Cloud Metrics。想上手可以[免费注册 Grafana Cloud](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)。

要看更多「查询快 10 倍」的例子，请观看 ObservabilityCON 上的[演示视频](https://grafana.com/go/observabilitycon/2021/metrics-platform/?pg=blog&plcmt=in-text)。

## k6 + Grafana，配合更紧密

> 更新：Grafana k6 负载与性能测试现已原生集成进 Grafana Cloud。现有 k6 Cloud 客户不受影响，他们将在稍后迁移到新体验。[开始使用 Grafana Cloud k6 →](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)

2021 年 6 月[收购 k6](https://grafana.com/about/press/2021/06/17/grafana-labs-brings-modern-open-source-load-testing-to-observability-with-acquisition-of-k6/?pg=blog&plcmt=in-text) 之后，我们很高兴宣布 k6 的一些新能力，它们将展示 k6 作为测试工具的灵活性，帮助你提升应用的性能、可靠性与稳定性。

### k6 <3 Prometheus

k6 Cloud 支持 Prometheus 已有一段时间，我们觉得是时候把这份支持扩展到开源方案上了。k6 OSS 一直支持把 k6 指标发送到多个输出，例如 InfluxDB、New Relic、StatsD 等。但直到现在，尽管 Prometheus 在 Kubernetes 等云原生项目里早已是存储指标的标准，它却不在这个列表里。

从今天起，你可以在用 k6 OSS 测试时使用 [xk6-output-prometheus-remote 扩展](https://github.com/grafana/xk6-output-prometheus-remote)，获得对 Prometheus 的官方支持。

### 浏览器自动化与端到端 Web 测试

我们也很兴奋地推出 [xk6-browser](https://github.com/grafana/xk6-browser)：这是 k6 的一个扩展，通过 Chrome DevTools Protocol（CDP）增加对浏览器自动化的支持。xk6-browser 的这个 public beta 版本把可用场景扩展到了既有协议级能力之外。从测试编写和脚本化的角度看，这意味着你可以按用户动作来写脚本（导航、鼠标与键盘操作、截图等），而不是按发起 HTTP 请求、WebSocket 消息等方式来写。在那些用协议级 API 编写脚本既笨重又脆弱、难以维护的场景里，这带来了明显优势和更好的开发者体验。

借助 xk6-browser，你可以与浏览器交互，对 Web 应用做端到端测试，同时仍能使用 k6 的全部核心功能，包括协议级 API 和其他 [k6 扩展](https://k6.io/docs/extensions/)。一个工具同时覆盖协议级测试与浏览器级测试。

想看这些新功能，请收看 ObservabilityCON 上的 [k6 专场](https://grafana.com/go/observabilitycon/2021/k6-load-testing/?pg=blog&plcmt=in-text)。你也可以通过阅读[文档](https://k6.io/docs/javascript-api/k6-x-browser/)和 [GitHub 仓库](https://github.com/grafana/xk6-browser/issues)了解更多。

## 开始用 Grafana 观察

你可以查看 [ObservabilityCON 2021 的全部专场](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text)，了解我们已公布的各项新功能。如果你还没在用 Grafana，[今天就可以免费开始](https://grafana.com/get/?pg=blog&plcmt=in-text)！

---

## 总结

- **这批发布的主线是「把运维复杂度往下压」**：Tempo 1.2 的单二进制、Loki 2.4 的三服务模型、CloudWatch / Kubernetes 等托管集成，方向一致——让中小团队不必先成为平台工程师才能用上这些系统。
- **效率数字要看条件**：Tempo 1.2「约 1.5 倍」是开启搜索时、对比 v1.1 的结果；「接近 2 倍」的前提是不需要搜索功能。两个数字不能混用。
- **付费版本边界要先确认**：查询分片只在 Grafana Enterprise Metrics 与 Grafana Cloud Metrics 提供；recorded queries 属于 Enterprise；OnCall 是 Grafana Cloud 的 beta 预览（Free / Pro / Advanced 均可）。
- **计费口径决定了集成是否值得用**：CloudWatch 集成不加收自定义指标费用、查询免费，成本只与摄入量挂钩——这与「按 series 和查询次数计费」的模式在成本结构上完全不同。
- **k6 的两个扩展解决两类不同问题**：`xk6-output-prometheus-remote` 解决「测试结果流向哪」，`xk6-browser` 解决「测试怎么写」，前者是数据出口，后者是表达能力的上限。
- 一句话：这份清单真正值得记住的不是十个产品名，而是每条能力后面那句限定条件——GA 还是 beta、开源版还是企业版、包含在免费额度里还是要单独购买。
