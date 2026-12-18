# Grafana Cloud 推出 Prometheus 风格告警

> 原文标题：Introducing Prometheus-style alerting for Grafana Cloud
> 原文链接：https://grafana.com/blog/introducing-prometheus-style-alerting-for-grafana-cloud/
> 发布日期：2020-09-16

---

## 核心要点

- Grafana Cloud 新增侧边栏入口 **Grafana Cloud Alerting**，把 Prometheus 风格的 alerting rules 与 recording rules 搬进 Web UI，不必再装 cortextool 或自己维护本地 Prometheus。
- 之前的做法要么在本地 Prometheus 上操作，要么下载 cortextool 推规则；已有的 Alertmanager UI 在配置第一条告警之前根本进不去。
- 规则可以在页面上增删改查，也能直接改 Alertmanager 配置，全程不需要碰配置文件——但想用文件的方式依然可以。
- 规则保存后最长需要约一分钟才生效，因为 Prometheus 在后台轮询规则更新。
- 首个公开版本还不支持静默（silence），只能回 Alertmanager 界面操作，官方表示后续补上。

## 导读

这篇是 Grafana Cloud 告警能力的一次产品更新，回答的是「在托管 Prometheus 上写告警，为什么还得回到命令行」。旧路径的痛点是规则散落在各自的本地文件里，写告警的人和能登 Prometheus 服务器的人往往不是同一批。新路径把规则编辑、Alertmanager 配置都收进 Grafana 侧边栏，用标准 Prometheus 配置格式，不需要额外工具链。读完你能知道入口在哪、添加一条规则要走哪几步、以及这一版明确还缺什么。

---

大家好！我是 Richard Lam，[Grafana Cloud](https://grafana.com/products/cloud/?pg=introducing-prometheus-style-alerting-for-grafana-cloud&plcmt=in-text) 的新任产品经理。很高兴能第一次为这个社区贡献内容，既向大家介绍我自己，也重点介绍一个即将到来的 Grafana Cloud 新功能！祝你阅读愉快，希望这只是我后续众多沟通的开始。

## 今天的 [Prometheus](https://grafana.com/oss/prometheus/?pg=introducing-prometheus-style-alerting-for-grafana-cloud&plcmt=in-text) 告警

如今想在 Grafana Cloud 里加上 Prometheus 告警，需要一点功夫和魔法。你得先搭好并操作自己的本地 Prometheus，或者下载安装额外的 [cortextool](https://grafana.com/docs/grafana-cloud/metrics/prometheus/alerts_rules/?pg=introducing-prometheus-style-alerting-for-grafana-cloud&plcmt=in-text#download-and-install-cortextool) 才能把告警发给我们。两种方案都能用，但都远谈不上理想。而且虽然 Grafana Cloud 里已经有 [Alertmanager UI](https://grafana.com/docs/grafana-cloud/alerts/alerts-rules/?pg=introducing-prometheus-style-alerting-for-grafana-cloud&plcmt=in-text#ui-access) 可以查看和静默活跃告警，遗憾的是，在你真正配置出第一条告警之前，这个界面根本进不去！不过这些我们都要改，用 Grafana Cloud 做告警会变得愉快得多。

## 新在哪里

集中式告警是 Grafana Cloud 用户呼声最高的功能之一。在很多组织里，写告警的人和能改 Prometheus 服务器本地文件系统的人并不是同一批，于是「告警散落在互不相干的孤立位置、难以阅读和理解」这个问题就越来越突出。最近我们发布了[文档](https://grafana.com/docs/grafana-cloud/alerts/alerts-rules/?pg=introducing-prometheus-style-alerting-for-grafana-cloud&plcmt=in-text)，作为早期访问预览，介绍如何用 cortextool 起步使用 Grafana Cloud 集中式告警；现在我们准备宣布一个令人兴奋的更新，将在接下来几周内逐步推送给用户。

侧边导航里出现了一个全新图标：[Grafana Cloud Alerting](https://grafana.com/docs/grafana-cloud/alerts/grafana-cloud-alerting/?pg=introducing-prometheus-style-alerting-for-grafana-cloud&plcmt=in-text)。也就是说，只要你的 Grafana Cloud 已经跑起来，Prometheus 风格告警与 recording rules 的全部能力就触手可及：不需要额外工具、不需要下载、不需要命令行花活。你可以在一个地方查看所有规则；如果你以前用过这类告警，界面会相当眼熟。更好的是，你还能在同一个页面上创建、更新、删除所有这些规则，完全不用碰任何配置文件（当然，如果你愿意，仍然可以用文件的方式），因此永远不必担心上下文切换。你甚至可以在这里更新 Alertmanager 配置。就这么简单。

> 💡 **译注**：这一段的实际含义是「控制面搬家」，而不是「告警引擎换了」。规则最终仍由托管 Prometheus 求值、由 Alertmanager 负责路由与通知，变的只是规则的写入路径——从「谁有服务器权限谁改文件」变成「谁有 Grafana 权限谁在 UI 里改」。这也解释了两点：为什么规则保存后要等一分钟才生效（写的是被轮询的规则文件，不是运行时 API），以及为什么第一版做不出 silence（silence 属于 Alertmanager 运行时状态，不在规则文件这一层）。

## 它是怎么工作的

首先，你熟悉并喜爱的 Grafana 面板告警不会消失。我们只是让 Prometheus 风格规则更好管理，并给你更多方式了解系统运行状况。

下面是在 Grafana Cloud 里添加第一条 Prometheus 风格规则的步骤：

1. 在 Grafana 里选中新的 **Grafana Cloud Alerting** 图标，进入 **Alerts and rules** 标签页。
2. 如果你有多个 Prometheus 数据源，会出现一个下拉框供你选择要为哪个数据源创建告警与 recording 规则。
3. 点击 **Edit rules** 按钮，开启页面编辑能力。
4. 点击 **Add rules** 按钮。
5. 使用标准 [Prometheus 配置格式](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/)填写配置详情。示例如下：

   ```yaml
   alert: HighRequestLatency
   expr: job:request_latency_seconds:mean5m{job="myjob"} > 0.5
   for: 10m
   labels:
     severity: page
   annotations:
     summary: High request latency
   ```

6. 点击 **Save** 按钮。
7. 点击 **Finish editing** 按钮退出编辑模式。
8. 现在你的告警应该可见了！注意这可能需要最多一分钟，因为 Prometheus 在后台查找新的规则更新。
9. 最后，选择 **Alertmanager** 标签页，添加用于管理规则通知的 [Alertmanager 配置](https://prometheus.io/docs/alerting/latest/configuration/)。

就这样！想更深入了解如何使用 Grafana Cloud Alerting，请参阅我们的[产品文档](https://grafana.com/docs/grafana-cloud/alerts/?pg=introducing-prometheus-style-alerting-for-grafana-cloud&plcmt=in-text)。

![规则的三段落点：Grafana 页面写入规则 → 托管 Prometheus 后台轮询求值 → Alertmanager 按配置路由通知；前两段可等约一分钟，第三段决定告警送到哪里。](/images/posts/grafana/499-introducing-prometheus-style-alerting-for-grafana-cloud/01-rule-path.svg)

## 就这些了吗？

不！这只是第一步。我们知道还能做很多来让它更好。请相信我们并没有做完，但我们希望尽早发布、频繁迭代。所以，尽管这远不是最终产品，我们仍认为它会显著改善你的体验。

例如，这个首个公开版本缺少的一个能力是静默告警。目前你仍可以在 Alertmanager 界面里做这件事，但请放心，它很快就会来到 Grafana Cloud Alerting——敬请期待！

最后，作为 Grafana Cloud 的新任产品经理，我很期待大家上手这个功能，更期待听到你们的反馈。如果你还没在用 Grafana Cloud，[今天就可以注册免费试用](https://grafana.com/auth/sign-up/create-user?cta=prod-cloud-hero-btn-1&pg=introducing-prometheus-style-alerting-for-grafana-cloud&plcmt=in-text)试一试！我很想听它会在哪些方面让你的日常工作更轻松，更重要的是，我想知道我们怎样才能继续改进这个功能以及整体产品。

祝大家告警愉快！

Firing，

Richard

---

## 总结

- **改的是写入路径，不是告警引擎**：规则仍由托管 Prometheus 求值、Alertmanager 通知，Grafana Cloud Alerting 只是把编辑权从服务器文件系统搬到了 Grafana UI。
- **一分钟的延迟是设计使然**：规则靠后台轮询生效，所以「保存后没立刻看到」不是失败；把这一步写进操作手册，能省掉大量误报工单。
- **第一个版本有明确缺口**：silence 还没进 UI，需要静默时仍要回 Alertmanager 界面，做值班流程时要为这条留出说明。
- **面板告警与 Prometheus 规则并存**：这次发布不做替代，两套告警的边界要自己划清楚，否则同一个故障可能触发两次通知。
- **集中化的真实收益是权限解耦**：写告警的人不必再拥有 Prometheus 服务器访问权，这才是「规则不再散落各处」能成立的前提。
