# 新的 Splunk Infrastructure Monitoring 插件，把那个曾叫 SignalFx 的 SaaS 带进 Grafana dashboard

> 原文标题：The new Splunk Infrastructure Monitoring plugin brings the SaaS formerly known as SignalFx to your Grafana dashboards
> 原文链接：https://grafana.com/blog/the-new-splunk-infrastructure-monitoring-plugin-brings-the-saas-formerly-known-as-signalfx-to-your-grafana-dashboards/
> 发布日期：2021-02-23

---

## 核心要点

- 插件只改了名字，数据源还是那个 SignalFx：2019 年 8 月 Splunk 收购 SignalFx 后，它并入 Splunk Observability 套件，产品名改为 Splunk Infrastructure Monitoring。
- 该插件属于 Grafana Enterprise plugin，只有 Grafana Cloud 账号或 Grafana Enterprise 授权用户能用。
- 配置只需要两个值：realm 名（从 SignalFx URL 里取，如 `us1`、`eu0`）和 access token（在 **Organization Settings > Access Tokens** 里 Show Token）。
- 指标精度最低到 1 秒，配合 SignalFlow 可以定义复合指标并对其实时告警，这是它区别于常规拉模式 TSDB 的地方。
- 把已有 SignalFlow 查询搬进 Grafana 的路径是：在 SignalFx 的 **Plot Editor** 里点 **View SignalFlow**，复制整段查询贴到 Grafana 面板。
- 变量无需手写正则：点 **Dimensions** 按钮即可拿到包括 `kubernetes_name` 在内的可用维度。

## 导读

这篇是一位 Grafana Labs 解决方案工程师的使用记录，回答的是「SignalFx 改名成 Splunk Infrastructure Monitoring 之后，在 Grafana 里怎么用、值不值得接」。文章前半段交代收购与改名的来龙去脉，后半段是实操：拿 realm 和 token 建数据源、用一行命令装 collectd 灌数据、把 SignalFlow 查询从 Plot Editor 复制到 Grafana 面板、以及用 Dimensions 按钮配模板变量。读完你能完整复现这条链路，也会明白这个插件的定位——它不搬数据，只把 SaaS 侧的查询能力接进 Grafana 的统一视图里，方便和 Prometheus 等其他数据源并排对照。

---

> *本文已更新，以反映 Splunk Infrastructure Monitoring 数据源插件对 Grafana Cloud 用户可用性方面的变化。*

大家好！我是 Grafana Labs 解决方案工程团队的 Mike Johnson。在之前的文章里，你可能读过我们的[分布式追踪入门指南](https://grafana.com/blog/2021/01/25/a-beginners-guide-to-distributed-tracing-and-how-it-can-increase-an-applications-performance/?pg=the-new-splunk-infrastructure-monitoring-plugin-brings-the-saas-formerly-known-as-signalfx-to-your-grafana-dashboards&plcmt=in-text)，以及它如何帮助提升应用性能。

这次我们回到指标的话题，介绍我们最新的 Enterprise 插件之一：[Splunk Infrastructure Monitoring](https://grafana.com/grafana/plugins/grafana-splunk-monitoring-datasource/?pg=blog&plcmt=body-txt)（曾用名 SignalFx）！

如果你的业务关键应用要求「四个九」的 SLA，时间就是一切。要支撑 99.99% 的可用性目标，意味着每月只有 4.38 分钟的停机额度。更糟的是，当应用跑在 Kubernetes 上，这个 SLA 更难维持——那里的工作负载可能只存活几分钟，应用微服务之间的交互也很复杂。再加上你的关键业务应用甚至可能依赖第三方 API！从可观测性的角度，指标与分析数据的时效性至关重要，自动化的分诊与修复也是必须的。这正是 SignalFx 发挥作用的地方。

SignalFx 为云基础设施、微服务和应用程序提供实时监控与指标。

为了缩短平均解决时间，SignalFx 主推两点：

- 高分辨率指标，最低到一秒粒度。
- 实时分析，使你可以创建复合指标（composite metrics）来建模 KPI，并对这些复合指标实时告警。

2019 年 8 月，[Splunk 收购了 SignalFx](https://www.splunk.com/en_us/newsroom/press-releases/2019/splunk-to-acquire-cloud-monitoring-leader-signalfx.html)，如今 SignalFx 已是 Splunk Observability 套件不可分割的一部分，并入了 Splunk Infrastructure Monitoring 这个产品。我们已正式给插件改名以反映这一点，但请注意产品和本文中仍会保留一些对 SignalFx 的引用。:-)

通过适用于 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 的 Splunk Infrastructure Monitoring 插件（拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 授权的用户可用），你可以在集中可视化其他数据源的同时，继续使用你喜欢的 SignalFx/Splunk Infrastructure Monitoring 的一切能力。结果是什么？就是那个灵活的、[单面板视图（single-pane view）](https://grafana.com/go/grafanaconline/2021/plugins/single-pane-of-glass-observability/?pg=blog&plcmt=body-txt)：把衡量系统和应用健康状况的底层指标摆在一起，[快速关联与定位问题以降低 MTTR](https://grafana.com/go/webinar/opinionated-observability-stack-prometheus-loki-tempo/?pg=blog&plcmt=body-txt)。

## 上手 Splunk Infrastructure Monitoring

安装过程非常简单直接。首先，你需要从我们的[插件页面](https://grafana.com/grafana/plugins?type=datasource&enterprise=1&pg=the-new-splunk-infrastructure-monitoring-plugin-brings-the-saas-formerly-known-as-signalfx-to-your-grafana-dashboards&plcmt=in-text)下载并安装插件。

接下来，在 Grafana 里依次进入 **Configuration > Data Sources > Add data source** 创建 Splunk Infrastructure Monitoring 数据源。配置数据源需要两样东西：realm 名和你的 SignalFx access token。realm 可以从你的 SignalFx URL 里看出来。由于我的 URL 是 <https://app.us1.signalfx.com/>，我的 realm 名就是 `us1`。也有别的，比如 `eu0`。要找到 SignalFx access token，点击 SignalFx UI 右上角的头像，依次进入 **Organization Settings** 和 **Access Tokens**。在 **Default** 这个 token 下，你会看到一个 **Show Token** 链接。

最后，你的插件配置应该就这么简单：

![Splunk Infrastructure Monitoring 数据源的插件配置：只需 realm 与 access token 两项](https://a-us.storyblok.com/f/1022730/88387911f3/signalfx1.png)

现在就可以开干了！

## SignalFx 示例 dashboard

为了入门了解 SignalFlow 在这个插件里是怎么实现的，我先看了示例 dashboard 里的 SignalFlow 查询。

要在示例 dashboard 上出数据，你需要监控一台或多台主机。在我的测试里，我用了 SignalFx 的一行安装（realm `us1` 上安装页的 URL 在[这里](https://app.us1.signalfx.com/#/integrations?selectedKeyValue=plugin:collectd&tab=Setup)）。这条命令会自动识别你的操作系统、安装 collectd agent，并使用你的 SFx access token，让指标自动开始流向 SFx 的 SaaS 服务。我的 dashboard 长这样：

![SignalFx 示例 dashboard：主机内存、CPU 等指标已自动出图](https://a-us.storyblok.com/f/1022730/58aeba4482/signalfx2.png)

打开 **Total Memory** 这张图，我看到查询是一段传统的多行 SignalFlow 查询。

![Total Memory 面板里的多行 SignalFlow 查询](https://a-us.storyblok.com/f/1022730/9984a3e384/signalfx3.png)

## 把面向 Kubernetes 的 SignalFlow 查询带进 Grafana

今天早些时候，我想用 SignalFx 看看 Kubernetes 集群上的一些指标，于是照着 SignalFx helm chart 的说明操作（在 realm `us1` 上，说明在[这里](https://app.us1.signalfx.com/#/integrations?selectedKeyValue=custom:kubernetes&tab=Setup)）。过程相当直接，几步就完成了。

现在我想在 Grafana 里看这些指标。与其去翻 SignalFx 的指标搜索功能，我选择走省事的路：直接复制 SignalFx 团队已经写好的 SignalFlow 查询。要在 SignalFx UI 里查看某个图表面板的 SignalFlow 查询，我点一下图的标题，就会进入 **Plot Editor**——在那里选指标、为图表加过滤条件。Plot Editor 最右侧有一个 **View SignalFlow** 按钮。我把这些查询逐条复制下来，分别粘进独立的 Grafana 面板。

接着我想加一个变量，以便按某个 namespace 过滤。我发现变量的定义简单到不能再简单：只要点一下 **Dimensions** 按钮，插件就会返回可用的数据维度，包括 `kubernetes_name`。最终 dashboard 长这样：

![Grafana 中并排展示的 Kubernetes 指标，以及基于 kubernetes_name 维度的变量过滤](https://a-us.storyblok.com/f/1022730/9379a32274/signalfx4.png)

接下来，我打算做一个「混合资产（mixed estate）」dashboard，把来自 Kubernetes 集群的 Prometheus 指标和 SignalFx 指标并排放——甚至画进同一张图，就像我在 [Wavefront 插件那篇博客](https://grafana.com/blog/2020/10/05/the-new-wavefront-enterprise-plugin-brings-the-high-scale-high-speed-saas-to-your-grafana-dashboards/?pg=the-new-splunk-infrastructure-monitoring-plugin-brings-the-saas-formerly-known-as-signalfx-to-your-grafana-dashboards&plcmt=in-text)里讲的那样。但我觉得那样就重复了。（也就是说，如果你感兴趣可以去看那篇 Wavefront 博客，技巧完全相同，只要把数据源从 `Wavefront` 换成 `Splunk Infrastructure Monitoring` 就行。）

今天就到这里，不过请[发推](https://twitter.com/grafana/)告诉我们，你希望我们接下来写或支持哪个插件。下次见！

Splunk Infrastructure Monitoring Enterprise 插件对拥有 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号或 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 授权的用户可用。想了解更多或开始使用，请看 [Splunk Infrastructure Monitoring 解决方案页](https://grafana.com/solutions/splunk-infrastructure-monitoring/visualize/?pg=blog&plcmt=body-txt)或[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=SplunkInfrastructureMonitoring&pg=blog&plcmt=body-txt)。

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=SplunkInfrastructureMonitoring)，包含不限量的指标、日志、追踪和用户，长期保留，以及一个 Enterprise 插件的使用权。*

> 💡 **译注**：理解这个插件的关键，是分清「数据在哪」和「查询在哪」。SignalFx 是推模式 SaaS，collectd agent 把指标直接推给 Splunk 的云端，Grafana 侧这个插件只是个**查询代理**——面板渲染时把 SignalFlow 发给 SaaS，拿回时序点。所以安装插件既不需要在本地部署存储，也不会把数据搬到你的 Grafana 实例里；这也解释了为什么它必须是 Enterprise 插件（查询要带 token 走对方的 API），以及为什么「精度到 1 秒」这类特性是 SaaS 侧能力的直接透出，而不是 Grafana 自己算出来的。

下图示意这条链路：

![SignalFx 链路：collectd agent 把指标推到 SaaS，Grafana 面板只携带 realm 与 token 发起 SignalFlow 查询，结果渲染成图。](/images/posts/grafana/602-the-new-splunk-infrastructure-monitoring-plugin-brings-the-saas-formerly-known-as-signalfx-to-your-grafana-dashboards/01-plugin-flow.svg)

---

## 总结

- **改名不改内核**：Splunk Infrastructure Monitoring 就是 SignalFx，2019 年 8 月被收购后并入 Splunk Observability 套件；文档与 UI 里残留的 SignalFx 字样属于历史痕迹，不是另一个产品。
- **两个凭证就够**：realm 从 SignalFx 的 URL 里取（`us1`、`eu0` 等），access token 在 **Organization Settings > Access Tokens** 里 Show Token 拿到，除此之外没有别的必填项。
- **它不搬数据**：Grafana 只是查询代理，指标仍留在 SaaS 侧，本地无需部署存储；换来的是能把 SaaS 指标和 Prometheus 指标放进同一个 dashboard 对照。
- **复用比重建便宜**：SignalFlow 查询可以直接从 Plot Editor 的 **View SignalFlow** 复制出来，模板变量也能由 **Dimensions** 按钮直接枚举，不必手写指标名或正则。
- **边界要清楚**：这是 Enterprise 插件，需要 Grafana Cloud 账号或 Grafana Enterprise 授权；SignalFlow 是 SignalFx 专有查询语言，与 PromQL 各写各的，所谓「同一张图」是把两条查询的结果叠在同一张图上画。
