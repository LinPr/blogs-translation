# 走向绿色：如何用 Kepler、Prometheus 与 Grafana 监控云上碳足迹

> 原文标题：Going green: How to monitor your cloud carbon footprint using Kepler, Prometheus, and Grafana
> 原文链接：https://grafana.com/blog/going-green-how-to-monitor-your-cloud-carbon-footprint-using-kepler-prometheus-and-grafana/
> 发布日期：2024-04-23

---


## 核心要点

- KubeCon 2023：CNCF 环境可持续性 TAG 更新与信息
- 下图包含一个运行在 AWS us-east-2 区域的集群的碳排放可视化
- 具体来说，它展示的是每天的 CO2 克数/千瓦时
- 在 2023 年 PromCon 演讲的最后，Ida 与 Niki 梳理了用 Kepler 与 Grafana 监控能耗指标的后续步骤与新兴用例
- 「有时当我们减少资源使用，我们也同时降低了成本，」她在 PromCon 上对与会者说

## 导读

到目前为止，云计算在技术与运营上的优势几乎已无可争议。但整个云产业在一个关键领域仍有很长的路要走：可持续性。（全文分 3 个小节展开。）

---

事实上，说出来可能令人震惊：据估算，云数据中心的碳足迹比*整个航空业*还要大。Grafana Labs 的两位软件工程师 Ida Fürjesová 与 Niki Manoledaki 正热切地希望改变这一现状。

也正因如此，在 2023 年 9 月的 PromCon 上，Ida 与 Niki（她同时也是 [CNCF 环境可持续性技术咨询组（TAG ENV）](https://tag-env-sustainability.cncf.io/)的贡献者，以及 [Green Reviews 工作组](https://tag-env-sustainability.cncf.io/blog/2024-green-reviews-working-group-measuring-sustainability/#:~:text=The%20main%20goal%20of%20the,can%20be%20lowered%20over%20time.)的联合主席）分享了一套自下而上的方法，用于监控与云应用和基础设施相关的能耗与碳排放。

「我们的重点是在云原生生态中倡导绿色 IT，」Niki 对与会者说。

她们这场演讲——名为[「用绿色指标监控你的碳足迹」](https://promcon.io/2023-berlin/talks/using-green-metrics-to-monitor-your-carbon-footprint/)——的想法源自一个 [Grafana Labs Hackathon 项目](https://grafana.com/blog/2024/03/01/grafana-labs-hackathon-projects-where-are-they-now/?pg=going-green-how-to-monitor-your-cloud-carbon-footprint-using-kepler-prometheus-and-grafana&plcmt=in-text)，该项目聚焦云计算中的绿色指标与可持续性。

今天，为庆祝世界地球日，我们回顾 Niki 与 Ida 的 PromCon 演讲，分享她们的一些经验与最佳实践，好让你也能开始监控自己的云上碳足迹。你也可以在下方 YouTube 观看完整的 PromCon 演讲。

## 为什么以及如何监控能耗

GreenOps——在云相关决策与运营中优先考虑可持续性的实践——当然有重大的环境收益。但 Ida 解释说，GreenOps 的好处其实远远超出可持续性这个概念本身。

「有时当我们减少资源使用，我们也同时降低了成本，」她在 PromCon 上对与会者说。「例如，如果我们清理掉僵尸集群与僵尸 Pod，就能省下一些成本。」

拥抱 GreenOps、追求更可持续计算模式的组织，也能从应用性能优化与市场竞争力中获益。

「让投资者看到你为一家绿色公司工作，对营销很有好处，客户使用你的产品时感受也更好，」Ida 解释道。

但究竟怎样才能降低基础设施与软件的碳足迹？首先，你必须测量你所运行的应用、所构建的工具的能耗与碳强度。

「减少排放的第一步，是真正知道你排放了多少，」Ida 说。

幸运的是，工程师可以用 [Kubernetes Efficient Power Level Exporter（Kepler）](https://github.com/sustainable-computing-io/kepler)搭建简单的监控流程来采集绿色指标——它是一个基于 eBPF 的能耗监控工具，也是 CNCF sandbox 项目。

下图示意从能耗采集到碳足迹可视化的完整链路：

```
  ┌────────────────────┐        ┌──────────────┐      ┌────────────┐      ┌─────────┐
  │ Kubernetes node    │        │              │      │            │      │         │
  │ ┌────────────────┐ │        │  Prometheus  │      │  Grafana   │      │  你     │
  │ │ pod / cgroup   │ │        │              │      │            │      │         │
  │ │  ┌──────────┐  │ │ scrape │  kepler_*    │ PromQL│ 碳足迹面板 │      │ 节能决策│
  │ │  │ process  │  │ │───────▶│  container_* │─────▶│ CO2 g/kWh  │─────▶│         │
  │ │  └──────────┘  │ │        │  node_*      │      │ 按 pod 汇总│      │         │
  │ └────────────────┘ │        │              │      └────────────┘      └─────────┘
  │        ▲           │        └──────────────┘
  │        │ eBPF      │
  │   ┌────────────┐   │
  │   │   Kepler   │   │
  │   │ RAPL / ML  │   │
  │   └────────────┘   │
  └────────────────────┘
```

Kepler 从硬件（或估算模型）拿到能耗数据，用 eBPF 把能耗归因到进程与 Pod，再以 Prometheus 指标形式暴露，最后在 Grafana 里换算成碳排量。

Kepler 通过聚合能耗指标工作，数据来源要么是 RAPL，要么是估算模型。[RAPL](https://sustainable-computing.io/design/kepler-energy-sources/#:~:text=Intel's%20Running%20Average%20Power%20Limit,versions%20of%20Intel's%20processing%20architecture.) 全称 Running Average Power Limit，是 Intel 的一项技术，可聚合并暴露处理器的能耗指标。如果无法使用 RAPL——例如在 VM 环境中，由于 hypervisor 的存在你访问不到 RAPL——Kepler 就改用估算模型，也就是一个训练好的机器学习模型。

Kepler 使用 eBPF 把功耗归因到进程，再归因到 Pod。

「eBPF 会读取能耗指标，并把它们与 cgroup ID、以及与之匹配的容器和 Pod 关联起来，」Niki 说。「这样你既能拿到 Pod 级能耗指标，也能拿到节点级能耗指标。」

随后，Kepler 可以把这些指标导出到 Prometheus。

> 💡 **译注**：RAPL 是 Intel CPU 内建的功率计量接口，通过 MSR 或 powercap 子系统暴露各 power domain（package / core / dram）的累计能量（单位焦耳）。在虚拟化环境中 guest 拿不到 MSR，所以 Kepler 退回到基于 CPU 利用率的机器学习估算模型——这也意味着 VM 场景下的数字只是估算值，不宜当作精确账单依据。

## 在 Grafana 中可视化能耗指标

接着 Niki 讨论了这些 Kepler 能耗指标的 Grafana 可视化，并展示了几个示例。

下图包含一个运行在 AWS us-east-2 区域的集群的碳排放可视化。具体来说，它展示的是每天的 CO2 克数/千瓦时。Niki 解释说，团队特别关注了三个节点，并用 node label selector 在他们想要的 namespace 中定位到目标节点。

在面板下方，你可以看到配套的 PromQL 查询。Niki 指出容器 namespace 是 `"hosted_grafana"`，而 `kepler_container_joules_total` 用于聚合 GPU、CPU、内存及其他相关能耗过程。

「我们用了一个硬编码变量把瓦每秒换算成千瓦时，」Niki 继续说。「这是能耗指标的标准换算。另一个硬编码变量在这里是碳系数。」

Niki 提到，这个具体查询仍在完善中。例如，如果某些千瓦时没有对应的样本，就可能出问题。「我们欢迎大家提出增强与改进，因为肯定还有别的做法，但这套是我们目前在用的。」

接着，Ida 展示了另一个 Kepler 能耗指标 Grafana 面板示例——这次显示的是按 Pod 或租户 ID 划分的功耗。

「如果你决定在集群上部署 Kepler，这个[面板]很适合向客户展示他们的应用消耗了多少电，」Ida 说。「它也能帮工程团队了解功耗是否在不同版本之间发生变化，以及随着新功能开启是升还是降。」

## 下一步——以及如何参与

在 2023 年 PromCon 演讲的最后，Ida 与 Niki 梳理了用 Kepler 与 Grafana 监控能耗指标的后续步骤与新兴用例。

例如，Niki 说，CNCF 环境可持续性 TAG 的 Green Reviews 工作组目前正在使用一套名为 community cluster 的基础设施，其额度由 Equinix 捐赠给 CNCF。他们正在用 Infrastructure as Code、Prometheus、Kepler 与 Grafana 等工具搭建一条 pipeline，用来测量各 CNCF 项目的能耗，先从 [Falco](https://www.cncf.io/projects/falco/) 开始。

Niki 与 Ida 鼓励与会者加入 CNCF 的 #tag-environmental-sustainability Slack 频道，贡献自己的可持续性与绿色计算想法。更多信息也可以查看环境可持续性 TAG 的 [GitHub 仓库](https://github.com/cncf/tag-env-sustainability)。

「非常欢迎你加入并贡献，」Niki 说。「我们也定期开会，对所有人开放，我很乐意多聊聊这个话题。」

*想了解更多云可持续性相关内容？看看 Niki 最近的这几场演讲：*

- *[KubeCon 2023：主题演讲：云中的环境可持续性并非神话生物](https://kccncna2023.sched.com/event/1R4Tl)*
- *[KubeCon 2023：CNCF 环境可持续性 TAG 更新与信息](https://kccncna2023.sched.com/event/1R2mQ)*
- *[KubeCon 2024：闪电演讲：破除关于云中环境可持续性的迷思，构建更绿色的 CNCF 全景](https://kccnceu2024.sched.com/event/1YeLF)*
- *[A RedMonk Conversation：CNCF 的环境可持续性 TAG](https://redmonk.com/videos/a-redmonk-conversation-cncfs-environmental-sustainability-tag/)*

---

## 总结

**关键结论**

- KubeCon 2023：CNCF 环境可持续性 TAG 更新与信息
- 下图包含一个运行在 AWS us-east-2 区域的集群的碳排放可视化
- 具体来说，它展示的是每天的 CO2 克数/千瓦时

**行文脉络**

- 为什么以及如何监控能耗
- 在 Grafana 中可视化能耗指标
- 下一步——以及如何参与

*（本段由正文结构与核心要点自动整理。）*
