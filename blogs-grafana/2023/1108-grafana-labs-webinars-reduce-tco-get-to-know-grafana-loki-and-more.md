# Grafana Labs 网络研讨会：降低 TCO、认识 Grafana Loki，以及更多

> 原文标题：Grafana Labs webinars: Reduce TCO, get to know Grafana Loki, and more
> 原文链接：https://grafana.com/blog/grafana-labs-webinars-reduce-tco-get-to-know-grafana-loki-and-more/
> 发布日期：2023-01-31

---

## 核心要点

- 2023 年 1 月的重磅场次是「用 Grafana Stack 降低可观测性 TCO」，讲解成本构成（基础设施、软件、FTE、停机损失等）以及如何计算选型带来的复杂成本。
- Loki 专题是一个 5 集系列，按学习路径排列：入门日志 → 关键配置项 → 日志的扩展与安全 → 日志数据隐私 → 高级查询。
- 所有场次都提供按需回放，不必卡着直播时间；每场都安排了与 Grafana Labs 专家的现场 Q&A。
- 2–3 月的排期有 5 场：2 月 7 日降低 MTTR、2 月 22 日 dashboard 设计入门、2 月 23 日插件统一数据源（Datadog / Splunk / MongoDB）、2 月 28 日可视化 Azure、3 月 7 日可视化 Google Cloud。
- 按需回放与后续直播的完整清单在官方 Webinars 页面。

## 导读

这是一则活动排期通告，回答的是「接下来几个月能从 Grafana 官方学到什么、什么时候」。内容分两块：1 月已经结束的两组内容（TCO 成本课、Loki 五集系列），以及 2–3 月的五场排期。值得注意的不是日期，而是选题线索——从「算清楚可观测性要花多少钱」到「把已有数据源（Datadog、Splunk、MongoDB、Azure、GCP）接进同一个可视化层」，这条线说明 Grafana 当时主打的是「不替换你的存储，只统一你的看板」。读完你能拿到一张带时间与主题的排期表，以及每个场次适合谁去看。

---

参与 Grafana 和我们的开源社区有很多方式：去 [Grafana sandbox](https://play.grafana.org/d/000000012/grafana-play-home?orgId=1) 里玩一玩，参加我们的[本地活动或线上会议](https://grafana.com/about/events/?pg=blog&plcmt=body-txt)，等等。不过，想看现场演示、了解当前版本、提前一窥你可能想加进项目里的产品，最省事的方式还是看我们的[网络研讨会](https://grafana.com/videos/?pg=blog&plcmt=body-txt)。

我们的直播研讨会覆盖各类主题，适合所有人：无论你刚开始接触 Grafana LGTM 栈（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 管日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 管可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 管 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 管指标），还是需要[收敛高基数指标](https://grafana.com/go/webinar/high-cardinality-metrics-in-prometheus-environment/?pg=blog&plcmt=body-txt)、想更清楚地掌握可观测性栈的[总拥有成本（TCO）](https://grafana.com/go/webinar/tco-of-observability-apac/?pg=blog&plcmt=body-txt)，都能找到对应的场次。而且每场我们都安排了与 Grafana Labs 专家的现场 Q&A，用来解答你的可观测性问题。

> 💡 **译注**：LGTM 是 Grafana 对自家四个开源项目的合称——Loki（日志）、Grafana（可视化）、Tempo（trace）、Mimir（指标）。它常被拿来与「Prometheus + ELK + Jaeger」这类组合对比，卖点不是单个组件更强，而是四者共用同一套标签模型和同一个查询入口，从而省掉「为了关联一次排障而在四个系统之间反复跳转」的成本。理解这一点，才能理解为什么这里把 TCO 和 LGTM 放在同一段讲。

我们在各个时区都办研讨会，以覆盖[不断增长的全球社区](https://grafana.com/blog/2022/11/23/grafana-crosses-1-million-mark-for-active-instances/?pg=grafana-labs-webinars-reduce-tco-get-to-know-grafana-loki-and-more&plcmt=in-text)，同时所有场次也都提供按需回放，以防计划有变，或者你更想在自己方便的时间看。

下面回顾一下你可能错过的 1 月按需场次，以及值得记进日历的后续研讨会。

## 用 Grafana Stack 降低总拥有成本（TCO）

我们用[如何借助 Grafana Stack 降低可观测性 TCO（总拥有成本）](https://grafana.com/go/webinar/tco-of-observability-apac/?pg=blog&plcmt=body-txt)开启了 2023 年。Grafana Labs 解决方案工程高级经理 Cyril Amsellem 讲解了需要考虑的要素（例如基础设施、软件、FTE、停机损失等），以及如何计算因选择某个可观测性平台而产生的复杂成本。

## Grafana Loki：你需要知道的一切

我们办了一个五集的研讨会系列，专门讲 Grafana Loki 以及如何在大规模场景下开展日志工作。你可以按顺序连续观看，也可以只挑与当前项目和兴趣最相关的几集：

1. [日志入门](https://grafana.com/go/webinar/loki-getting-started-emea/?pg=blog&plcmt=body-txt)
2. [Loki 的关键配置项](https://grafana.com/go/webinar/logging-with-loki-essential-configuration-settings/?pg=blog&plcmt=body-txt)
3. [日志的扩展与安全](https://grafana.com/go/webinar/scaling-and-securing-your-logs-with-grafana-loki/?pg=blog&plcmt=body-txt)
4. [管理日志数据中的隐私](https://grafana.com/go/webinar/managing-log-privacy-with-loki/?pg=blog&plcmt=body-txt)
5. [高级查询](https://grafana.com/go/webinar/advanced-querying-with-grafana-loki-emea/?pg=blog&plcmt=body-txt)

## Grafana 研讨会：即将开始……

接下来几个月，我们有针对热门主题的研讨会，例如降低 MTTI/MTTR、构建动态 dashboard、以及深入了解 Grafana 庞大的插件目录。以下是最新排期：

- [用 Grafana LGTM 栈与 on-call 管理缩短解决时间（MTTR）](https://grafana.com/go/webinar/reducing-mttr-with-the-grafana-stack-and-on-call-management/?pg=blog&plcmt=body-txt) 2 月 7 日 | 09:30 PST、12:30 EST、17:30 UTC。这是 TCO 研讨会很好的下一步，深入讲解选择可观测性栈时还应考虑的进一步省钱措施。
- [Grafana dashboard 设计入门](https://grafana.com/go/webinar/getting-started-with-grafana-dashboard-design-amer/?pg=grafana-labs-webinars-reduce-tco-get-to-know-grafana-loki-and-more&plcmt=in-text) 2 月 22 日 | 09:30 PST、12:30 EST、17:30 UTC。进一步了解如何最好地确定受众与场景，从而构建有明确目的的 dashboard。
- [用 Grafana 插件统一你的数据：Datadog、Splunk、MongoDB 等](https://grafana.com/go/webinar/unify-your-data-with-grafana-plugins-datadog-splunk-mongodb-emea/?pg=blog&plcmt=body-txt) 2 月 23 日 | 10:00 CET、14:30 IST、09:00 UTC。学习如何利用我们丰富的插件生态，对各种不同的数据源做可视化与分析。
- [用 Grafana 可视化 Microsoft Azure](https://grafana.com/go/webinar/visualize-microsoft-azure-with-grafana/?pg=blog&plcmt=body-txt) 2 月 28 日 | 09:30 PST、18:30 CET、17:30 UTC。完整走一遍如何使用开源的 Azure Monitor 插件，并用 Grafana dashboard 可视化你的 Azure 数据。
- [用 Grafana 可视化 Google Cloud](https://grafana.com/go/webinar/google-cloud-visualization-with-grafana/?pg=blog&plcmt=body-txt) 3 月 7 日 | 09:30 PST、18:30 CET、17:30 UTC。看看开源的 Google Cloud Monitoring（Stackdriver）插件，以及如何用 Grafana dashboard 可视化你的 Google Cloud 数据。

*完整的按需场次清单与即将开始的直播研讨会，请见我们的* *[Webinars 页面](https://grafana.com/videos/?pg=blog&plcmt=body-txt)**。*

---

## 总结

- **按目标选场次，别按时间顺序刷**：关心成本核算就看 TCO 那场，它把基础设施、软件、FTE、停机损失拆成可计算项；关心运维效率就看 2 月 7 日的 MTTR 场。
- **Loki 五集是一条完整的学习路径**，不是五场独立分享：入门 → 关键配置 → 扩展与安全 → 隐私 → 高级查询。想搭日志平台的话，按这个顺序看比跳着看省时间。
- **2–3 月的五场实际指向同一个主题**：把已经在用的数据源（Datadog、Splunk、MongoDB、Azure Monitor、Google Cloud Monitoring）接进 Grafana 统一可视化。这对应的是「保留既有存储与采集，只换展示层」的落地路径，迁移成本最低。
- **回放是默认选项**：所有场次都有按需版本，且分布在多个时区，不必为了一场研讨会调作息。
- 一句话：这是一份排期通告，真正的信息量在于选题顺序透露的产品重心——先算清成本，再谈统一入口。
