# Loki 小技巧：用 Loki 与 Prometheus 做一个可搜索日志的 Grafana 面板

> 原文标题：Loki quick tip: How to create a Grafana dashboard for searching logs using Loki and Prometheus
> 原文链接：https://grafana.com/blog/loki-quick-tip-how-to-create-a-grafana-dashboard-for-searching-logs-using-loki-and-prometheus/
> 发布日期：2020-04-09

---

## 核心要点

- 目标不是取代 Explore，而是给「半夜被叫醒、不会写 LogQL」的人一个只需点选的下拉式日志搜索入口：一个 logs panel + 三个模板变量。
- 三个变量串成一条链：`$namespace` 取 `label_values(kube_pod_info, namespace)`，`$pod` 用 `container_network_receive_bytes_total{namespace=~"$namespace"}` 收窄，最后 `$search` 是 text box 类型，直接当关键字用。
- 日志面板的查询就一句：`{namespace="$namespace", instance=~"$pod"} |~ "$search"`，用户全程不写 LogQL。
- 用 Prometheus 指标里的 label 值生成下拉选项、再拿这些值去拼 Loki 的 label selector，是这套做法的关键取巧点——前提是两边 label 命名对得上。
- 文章中提到的面板 JSON 已发布在 grafana.com dashboards（编号 12019）；Loki v1.4.0 还为此场景补了增强（issue #1792）。

## 导读

这篇是 Solutions Engineering 团队的一个实操小技巧，回答的是「怎么让不熟悉 LogQL 的人也能在 Grafana 里查日志」。做法是把 Prometheus 的 label 值当作导航菜单，逐级收窄到 namespace 和 pod，最后用一个自由文本输入框拼进 Loki 的行过滤条件。读完你能自己复刻这个面板，也能看清它的两个前提——集群里必须有 kube-state-metrics 这类指标源，且 Prometheus 与 Loki 的 label 命名要一致——以及它为什么在 2020 年是一招刚需：那时候还没有今天这种日志与指标的深度联动。

---

大家好，我是 Eldin，和我一起的是 Ronald，我们来自 Grafana Labs 的 Solutions Engineering 团队。你可能看过[我们同事 Christine 和 Aengus 的往期文章](https://grafana.com/blog/2020/03/24/how-to-pull-oracle-data-and-stats-directly-into-grafana-dashboards-with-the-oracle-enterprise-plugin/?pg=loki-quick-tip-how-to-create-a-grafana-dashboard-for-searching-logs-using-loki-and-prometheus&plcmt=in-text)，或者看过 [Ward 放在 YouTube 上那些精彩的 Loki 视频](https://www.youtube.com/watch?v=WzlHH_ZGDAU&list=PLplnm7IbC8Qva6o9RiNRjKY0q6pcOQHyn)。这周，Ronald 和我会带你走一遍：如何把 Prometheus 和 Loki 当作数据源，做出一个简单但好用的 Grafana 面板，用来快速搜索日志。

我们俩都很爱 Loki！它的设计参考了大规模部署和管理 Cortex 得到的经验，所以天生就是高可用、水平可扩展的。此外，它复用了与 Prometheus 非常相似的查询语言，让你能用同一套变量和查询同时处理日志与 Prometheus 指标。最后这一点，在你凌晨 3 点被叫起来、想搞清楚该去哪儿找故障根因的时候，真的能救命！

Loki 在很小的空间里塞进了惊人的搜索能力。但并不是每个人都懂 LogQL，有时候你只是想要一个尽量不用动脑子的方式来访问日志数据。

> 💡 **译注**：为什么「同一套变量」这件事值得强调？Grafana 的模板变量是与数据源无关的字符串，但 Loki 的 label selector 和 Prometheus 的 label matcher 语法几乎一一对应（都是 `{label="value"}` 风格），所以从 Prometheus 指标里取出来的 `namespace` / `pod` 值可以直接塞进 LogQL。这个巧合来自 Loki 当初刻意对齐 Prometheus 的数据模型，省下的正是「为日志单独维护一份维度清单」的成本。

## 我们为什么要做这个面板

在深入讲怎么做之前，先说说它背后的故事。

去年的 GrafanaCon L.A. 上，我们发布了 Grafana 6.0。这个版本最受关注的功能之一叫 [Explore](https://grafana.com/docs/grafana/latest/features/explore/?pg=loki-quick-tip-how-to-create-a-grafana-dashboard-for-searching-logs-using-loki-and-prometheus&plcmt=in-text)。它非常适合做临时查询、测试、排障，以及在你隐约觉得有问题但还不知道怎么找的时候到处戳一戳。

有位客户问我们：能不能做一个带简单搜索、label 已经预设好的面板，帮一些团队在排障时快速找到想要的东西？Explore 确实完美契合这个用例，但对第一次使用的人、或者半夜被叫醒的人来说，它还是有点让人发怵。

于是我们想：能不能利用新的 logs panel，加上一些模板变量？

试了几次之后……答案是能！

## 分步操作

我们来拆解这个面板，走一遍我们是怎么把它做出来的。

首先你会注意到，它只有一个 panel 和几个模板变量。魔法在最后一个叫「text box」的变量上。它让我们选定要搜索的日志子集（基于 Prometheus 指标 label），然后提供一个简单的方式来对日志执行搜索（经由 Loki）。

要做出来，第一步是把几个 [Prometheus](https://grafana.com/oss/prometheus/?pg=loki-quick-tip-how-to-create-a-grafana-dashboard-for-searching-logs-using-loki-and-prometheus&plcmt=in-text) 变量串联起来：

我们一共用了三个变量。

第一个变量是 `$namespace`，内容是：`label_values(kube_pod_info, namespace)`。它用来选择要搜索的集群。

接下来是 `$pod`，内容是：`label_values(container_network_receive_bytes_total{namespace=~"$namespace"},pod)`。它用于选出具体的 pod，从而收窄日志搜索空间。（注意我们是用 `container_network_receive_bytes_total` 这个指标名来找可用 pod 的，但你可以换成任何能代表你环境中全部 pod 的指标。）

最后一个是一个名为 search 的 [text box](https://grafana.com/docs/grafana/latest/reference/templating/?pg=loki-quick-tip-how-to-create-a-grafana-dashboard-for-searching-logs-using-loki-and-prometheus&plcmt=in-text#variable-types) 类型变量。如你所猜，它用来真正执行搜索。

呼！变量串好了，现在加上 logs panel，并把 `{namespace="$namespace", instance=~"$pod"} |~ "$search"` 作为查询发给 Loki 数据源。

![三个变量的串联方式：Prometheus 逐级收窄出 namespace 与 pod，text box 提供关键字，最后拼成一条 LogQL 交给 Loki。](/images/posts/grafana/386-loki-quick-tip-how-to-create-a-grafana-dashboard-for-searching-logs-using-loki-and-prometheus/01-variable-chain.svg)

注意 `$pod` 在 Prometheus 那边是 pod 名，在 Loki 这边填进的是 `instance` label 的位置——这两者能对上，前提是你的日志采集器（当时是 Promtail）把 pod 名写进了 `instance`。这也是这类面板最容易翻车的地方：变量能取到值，但 Loki 里一个日志都查不出来。

全部拼起来，就得到一个好看又简单的日志搜索界面——而你的用户甚至不用写一行 LogQL！

想看看的话，[这里是面板 JSON](https://grafana.com/grafana/dashboards/12019?pg=loki-quick-tip-how-to-create-a-grafana-dashboard-for-searching-logs-using-loki-and-prometheus&plcmt=in-text)。

最后是个小彩蛋！Loki 团队为这个用例做了一些进一步的[增强](https://github.com/grafana/loki/issues/1792)，已经包含在最近发布的 Loki v1.4.0 里。记得升级！

今天就到这里，欢迎在 Twitter 上告诉我们你想让我们写什么！下次见，happy dashboarding！

## 想进一步了解 Loki？

报名参加我们 4 月 22 日 9:30am PT / 16:30 UTC 的 Intro to Loki 网络研讨会。议程包括：Loki 如何工作的概览、运行并测试 Loki 的基础配置与安装、如何从 Grafana 使用 Loki、查询入门，以及与 Loki 团队成员 Ed Welch 和 Cyril Tovena 的问答。 [报名 Loki 网络研讨会](https://grafana.zoom.us/webinar/register/7215857536772/WN_jPoX1vgzTK2P65f9L949NA)

---

## 总结

- **这套面板买的是「可用性」而非「能力」**：Explore 能做的事它都能做、还更弱，但它把「会写 LogQL」这个门槛从值班人身上挪到了建面板的人身上。
- **变量链的顺序就是数据流的顺序**：namespace → pod → 关键字，每一级都靠上一级收窄，所以 `$pod` 的查询里必须带 `{namespace=~"$namespace"}`，否则下拉框会把全集群的 pod 都列出来。
- **最容易踩的坑是 label 对不上**：Prometheus 的 label 叫 `pod`，Loki 的 label 未必叫 `instance`；采集器配置不同就会变成「有值、无日志」，先拿一条确定的查询验证再往下做。
- **选指标只是找 pod 的手段**：`container_network_receive_bytes_total` 并无特殊性，任何覆盖全环境 pod 的指标都行；用一个稳定存在、不会因采集器关闭而消失的指标更稳妥。
- 一句话：这是把 Prometheus 的 label 体系当成一张菜单，喂给 Loki 的 selector——取巧但有效，前提是两边维度命名一致。
