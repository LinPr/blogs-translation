# Wavefront Enterprise 新插件：把高扩展、高速度的 SaaS 接进 Grafana 面板

> 原文标题：The new Wavefront Enterprise plugin brings the high-scale, high-speed SaaS to your Grafana dashboards
> 原文链接：https://grafana.com/blog/the-new-wavefront-enterprise-plugin-brings-the-high-scale-high-speed-saas-to-your-grafana-dashboards/
> 发布日期：2020-10-06

---

## 核心要点

- Grafana 的 Wavefront Enterprise 插件把 VMware Tanzu Observability by Wavefront 接成数据源，Wavefront 的查询能力原样保留，同时能和其它数据源在同一块面板上并排展示。
- 插件自带一套开箱即用的 Kubernetes 面板，按 cluster → node → pod → container 四级下钻；但它只认 Wavefront/Telegraf agent 采集的指标，用 Prometheus 插桩的集群不会自动填充这些面板。
- 另有两块用量面板：一块看 scan rate、ingest（metrics / histograms / distributed tracing）与 proxy 指标，一块按 type、source、account、policy 拆分 ingest。
- 用 `–Mixed–` 查询可以把 Wavefront 与 Prometheus 的公式放进同一个面板（query A / query B），甚至画到同一条时间序列上做交叉验证。
- 模板变量支持 metrics、data sources、sourceTags、matching sourceTags、tagNames、tagValues；`tagValues` 的写法是 `tagValues(<tag_name>): ts("<timeseries>")`。
- 该插件面向 Grafana Cloud 账号与 Grafana Enterprise 授权用户；数据源权限（data source permissions）是 Enterprise 专属能力。

## 导读

这篇是 Grafana Labs 解决方案工程团队对 Wavefront Enterprise 插件的一次功能巡览，回答的是「已经用了 Wavefront 的团队，为什么还要在 Grafana 里再看一遍」。结论是：插件并不取代 Wavefront，而是把 Wavefront 作为一个数据源接进 Grafana，让 Wavefront 的高基数指标、直方图与追踪数据和其它系统的指标落在同一块面板上，从而把排障时的来回切屏省掉。文章用作者自己的 minikube 集群演示了四套开箱即用的 Kubernetes 面板、两块 Wavefront 用量面板，以及最关键的 mixed estate（混合数据源）玩法。读完你能判断这套面板能不能直接套到自己的集群上、变量该怎么配、以及哪些能力要 Enterprise 授权才有。

---

> 本文经过更新，以反映 Wavefront 数据源插件在 Grafana Cloud 用户中可用性的变化。

*大家好，我是 Grafana Labs 解决方案工程团队的 Eldin。之前的文章里你可能读到过 [ObservabilityCON](https://grafana.com/about/events/observabilitycon/2020/) 的发布消息，或者 [ServiceNow 插件](https://grafana.com/blog/2020/10/01/new-features-in-the-servicenow-plugin-for-grafana-table-query-annotations-and-more/) 最新更新的速览。本周的文章由 Mike 来写，他负责我们的 Wavefront 插件。——Eldin*

大家好！我是 Mike J.，Grafana Labs 解决方案工程团队里比较新的成员。今天我要展示我们最新的心头好之一：Enterprise 插件 [Wavefront](https://grafana.com/grafana/plugins/grafana-wavefront-datasource)。

## Wavefront 特别在哪里

2020 年初，Wavefront 团队被并入 VMware 现代应用业务单元下新组建的「Tanzu」产品组合。虽然它的正式名字是「[VMware Tanzu Observability by Wavefront](https://www.wavefront.com/)」，但大多数人还是简单叫它 Wavefront——一个高扩展、高查询速度的指标可观测性 SaaS，拥有一流的直方图支持、一流的查询语言，以及为消费 Spring Boot 应用分布式追踪数据而做的易用性设计。对需要规模和速度的组织来说，它确实很擅长自己该做的事。而成为 Tanzu 产品组合的一部分之后，它能与 TMC（Tanzu Mission Control）集成，用来管理你的 Kubernetes 集群。总而言之，非常酷的技术。

借助 Grafana 的 Wavefront 插件，你既能用上 Wavefront 里你喜欢的一切，又能把其它数据源集中在一起并排可视化。结果是什么？就是那种灵活的[单窗格视图](https://grafana.com/blog/2019/06/17/how-grafana-labs-is-democratizing-metrics-now/)——衡量系统与应用健康状况的底层指标摆在一起，可以快速做关联和排障，缩短 [MTTR](https://grafana.com/blog/2019/07/02/pro-tips-how-to-decrease-mttr-and-increase-uptime-with-grafana-and-victorops/)。

## 开箱即用的 Kubernetes 面板

随这次发布一起提供的，还有开箱即用的 Kubernetes 面板。需要注意的是，这些面板是为 Wavefront/Telegraf agent 设计的，并不支持 [Prometheus](https://grafana.com/oss/prometheus/) 或其它 Kubernetes 插桩方式（下面「混合环境」用例里会细说）。下图是我个人 minikube Kubernetes 集群上的 Wavefront 数据在 Grafana 里的样子。首先是集群、节点、Pod 与容器的总览：

*（原文此处是一张截图：Grafana 中的 Kubernetes 总览面板。）*

接下来下钻到「Nodes」，可以看到某个集群的节点平均值，以及每个节点随时间变化的指标：

*（原文此处是一张截图：Nodes 面板。）*

继续下钻到「Pods」，看到的是类似的东西：所有 Pod 的平均值，然后是单个 Pod 的细节。

*（原文此处是一张截图：Pods 面板。）*

最后下钻到容器层，看到基于容器的指标（为了省版面，每个容器的运行时长被裁掉了）。

*（原文此处是一张截图：容器层面的面板。）*

## Wavefront 用量面板

插件还附带了若干用量（usage）面板。第一块展示 scan rate、ingest 与 proxy 指标。其中 ingest 覆盖 metrics、histograms 和 distributed tracing。

*（原文此处是一张截图：第一块 usage 面板。）*

第二块按 *type*、*source*、*account* 追踪具体的 ingest，而最重要的可能是按 *policy* 追踪。如果你恰好有某个特别喜欢「放开跑」、恨不得把自家一亩三分地里所有会吐指标的东西都观测起来的团队，这块面板会很有用。

*（原文此处是一张截图：第二块 usage 面板，按 policy 拆分的 ingest。）*

## 用例：混合环境

这篇面向那些既爱 Wavefront 又爱 Grafana 的客户：也许 Wavefront 并没有覆盖你的全部环境，但你仍然想要一个统一视图。那这个用例就是为你准备的。

下面我展示了一个同时包含 Wavefront 与开源 Prometheus 的「混合环境」视图。在这个视图里，我展示的是同一个 Kubernetes 集群（因为我只有一个），但不妨假设数据来自两个不同的集群。

右侧面板里，我们容器的 CPU 有三张图：一张来自 Wavefront 数据源，一张来自 Prometheus 数据源，还有一张把两者画在同一条时间序列图上。虽然两者的数据采集频率开箱就不同，但可以看到数值彼此跟得非常紧。

*（原文此处是一张截图：混合环境面板整体视图。）*

接下来这张图演示如何从两个不同数据源配置两条不同的 formula：先在 Query 下拉框里选 `–Mixed–`，然后用 Query Builder 在 query A 里写一条 Wavefront formula，在 query B 里写一条 Prometheus formula。

*（原文此处是一张截图：查询编辑器里 query A / query B 的配置。）*

最后这张图从两个数据源展示容器内存 working set。由于两边返回的值完全相同，我让 Wavefront 采集 *kube-system* 命名空间，让 Prometheus 采集 *production* 命名空间。

*（原文此处是一张截图：两个数据源的内存 working set 对比。）*

> 💡 **译注**：为什么需要在同一张图上「对齐两个数据源」？因为迁移期的团队往往处在两套监控并存的状态——老系统还在 Wavefront，新上的集群用 Prometheus Operator 采集，两边对同一批容器的 CPU 用量口径不同（采样间隔、聚合窗口、是否含 sidecar）。把两条序列画在同一坐标系里，差异会立刻变成可见的曲线分叉，这比对着两块面板用肉眼换算可靠得多。也正因如此，插件把「Mixed 查询」列为关键能力，而不是可有可无的装饰。

## 开始使用

上手很简单。把 Wavefront 插件[安装](https://grafana.com/docs/grafana/latest/plugins/installation/)到 Grafana 之后，进入 **Configuration > Data Sources > Add data source** 把 Wavefront 配置成数据源，填好认证信息，数据源就可以查询了。

和 Wavefront 本身很像，Grafana 的查询编辑器支持两种模式：Raw Queries 和点选式的 Query Builder。如果你不熟悉 Wavefront，Query Builder 绝对是更好的选择；如果你是 Wavefront 老手，raw 模式会让你倍感亲切，因为它提供的正是你早已习惯的那套语法。

## 面板变量

Wavefront 插件的模板变量配置非常强大。使用变量能让最终用户获得动态的导航体验。Wavefront 插件支持多种变量类型，包括 metrics、data sources、sourceTags、matching sourceTags、tagNames 和 tagValues。在 Kubernetes 面板里，变量类型 `tagValues` 被用来让用户选择 cluster、node、namespace 和 pod 的组合，具体取决于哪一块 Kubernetes 面板。

配置面板变量同样简单。tagValue 使用的语法是 `tagValues(<your_tag_name>): ts("<your_timeseries_of_interest>")`。在 Kubernetes 例子里，要把 nodename 加成一个变量，语法就是：`tagValues(nodename): ts("kubernetes.pod.filesystem.usage")`。

> 💡 **译注**：模板变量之所以要绑定一个具体的 timeseries，是因为 Wavefront 的 tag 值不是全局字典，而是跟着时间序列走的——同一个 `nodename` 在不同的 metric 上可能有完全不同的取值集合。先指定 `ts(...)` 相当于把「可选值」限定在这条序列的标签域内，查询生成时才不会拼出一个在 Wavefront 里根本不存在的组合。

## 几个小技巧

- 点开 **Permissions** 标签页可以启用[数据源权限](https://grafana.com/docs/grafana/latest/permissions/datasource_permissions/)。这是 Enterprise 特性，能控制谁能看到、谁能查询你特定的 Wavefront 数据源。
- 如果构造 Wavefront 查询时记不住指标名和它的分支，用插件的**自动补全**。
- 一定要用上插件对 [annotations](https://grafana.com/grafana/plugins/grafana-wavefront-datasource#using-annotations) 的支持。annotation 是时间序列图上的告警浮层，以弹窗形式显示，包含告警名称和一个直达 Wavefront 中该告警的链接。

![混合数据源查询：面板选 –Mixed– 后，query A 用 Wavefront 的 formula、query B 用 PromQL，两条结果回到同一张时间序列图上。](/images/posts/grafana/516-the-new-wavefront-enterprise-plugin-brings-the-high-scale-high-speed-saas-to-your-grafana-dashboards/01-mixed-estate.svg)

Wavefront Enterprise 插件对拥有 [Grafana Cloud](https://grafana.com/products/cloud/) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/) 授权的用户开放。想了解更多或开始使用，请看 [Wavefront 解决方案页](https://grafana.com/solutions/wavefront/visualize/) 或[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=Wavefront)。

*如果你还没有在用 Grafana Cloud——上手可观测性最省事的方式——*[*现在注册，免费试用 Grafana Cloud Pro 14 天*](https://grafana.com/auth/sign-up/create-user?cta=Wavefront)*，不限指标、日志、追踪与用户数，长期保留，并且可以使用一个 Enterprise 插件。*

---

## 总结

- **插件是「接入」，不是「替代」**：Wavefront 依然是数据与查询的执行方，Grafana 负责把它的结果和其它数据源摆在一起。选型时不要指望用它省掉 Wavefront 的许可成本。
- **Kubernetes 面板有前提**：那四块下钻面板只对 Wavefront/Telegraf agent 的指标命名生效。用 Prometheus 采集的集群要么另建面板，要么接受「面板套不上去」这件事——原文把它明确写在「混合环境」用例里。
- **mixed estate 是这次发布真正的卖点**：`–Mixed–` 查询让两个后端在同一张图上对账，这在迁移期比任何单点功能都实用；代价是两边的采集口径要自己对齐。
- **变量是可用性的分界线**：`tagValues(...): ts(...)` 这套语法决定了终端用户能不能在 cluster / node / namespace / pod 之间自由下钻，配错变量名会让面板看起来「没数据」。
- **留意 Enterprise 边界**：数据源权限属于 Enterprise 能力，Grafana OSS 用户看不到这一层管控。
- 一句话：这篇讲的是如何让 Wavefront 不再是一座孤岛，而 mixed estate 视图就是它给出的答案。
