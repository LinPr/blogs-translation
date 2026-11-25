# Grafana Labs：2024 年十大时刻

> 原文标题：Grafana Labs: Top 10 moments of 2024
> 原文链接：https://grafana.com/blog/grafana-labs-top-10-moments-of-2024/
> 发布日期：2024-12-14

---


## 核心要点

- CRN 出品的 2024 年最酷的 10 个开源软件工具，以及 Big Data 100
- 都看到日志总摄入量下降了 40% 到 60%
- 截至目前，已有超过 100 万美元的 Grafana Cloud 额度发放给早期创业公司，后续还会更多
- ）我们还一起庆祝了 Grafana 11 的发布、第二届 Golden Grot Awards 的获奖者，以及终于能与开源社区重逢的机会
- 这也是 Loki 采用量大幅增长的一年：安装数从 2023 年的 64,000 上升到 2024 年的 132,000

## 导读

CRN 出品的 2024 年最酷的 10 个开源软件工具，以及 Big Data 100；都看到日志总摄入量下降了 40% 到 60%；截至目前，已有超过 100 万美元的 Grafana Cloud 额度发放给早期创业公司，后续还会更多。全文分 10 个小节展开。

---

2024 年是建立连接的一年。

开源社区五年来第一次为 GrafanaCON 线下聚首——在阿姆斯特丹共同庆祝 Grafana 11、Loki 3.0、一个新开源项目（说的是 Grafana Alloy）等等。专注自适应 trace 采样的早期公司 TailCtrl 加入 Grafana Labs，推进我们的 Adaptive Telemetry 故事（欢迎创始人 Sean Porter！）。我们还找到了令人兴奋的方式，让用户更容易与自己的数据连接，从无查询的数据分析，到推出帮助监控多个 collector 的新工具（你好，Fleet Management）。

最重要的是，今年我们非常喜欢探索触达开源社区的新方式——无论是通过「Grafana's Big Tent」播客的新讨论、在第二届年度可观测性调查中听取 300 多位实践者的意见，还是通过 Grafana Labs Startup Program 与新兴可观测性公司合作。

「我们真的相信大帐篷，把其他项目、其他生态、其他厂商都聚在 Grafana 之下，帮你分析数据，无论数据在哪里，」Grafana Labs 联合创始人兼 CEO Raj Dutt 在 GrafanaCON 2024 上说，「而我们非常荣幸能处在这个充满活力的社区与生态的中心。」

下面是 Grafana Labs 2024 年的一些亮点。

## 1. GrafanaCON 线下回归，就在阿姆斯特丹

Grafana 社区上一次为 GrafanaCON 线下聚首是什么时候？2019 年的洛杉矶。「我得说，经过三四年的线上 GrafanaCON，我有点线上疲劳了，」Grafana Labs CEO 兼联合创始人 Raj Dutt 说。但无论是在线下还是线上，「我在每届 GrafanaCON 上最强烈的情感都是兴奋与感恩。」

同感，Raj，同感。正因如此，能在阿姆斯特丹的 GrafanaCON 2024 聚起约 400 位参会者，共度两天由社区主导的演讲、live demo 和动手工作坊，实在令人激动。（[演讲现在可以点播](https://grafana.com/events/grafanacon/2024/?pg=blog&plcmt=body-txt#sessions)！）我们还一起庆祝了 [Grafana 11 的发布](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text)、第二届 [Golden Grot Awards](https://grafana.com/golden-grot-awards/?pg=blog&plcmt=body-txt) 的获奖者，以及终于能与开源社区重逢的机会。

想明年参加？5 月 6 日至 8 日在西雅图加入我们的 [GrafanaCON 2025](https://grafana.com/events/grafanacon/?pg=blog&plcmt=body-txt)。[CFP 已开放](https://grafana.com/events/grafanacon/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text#cfp)，[Golden Grot Awards](https://grafana.com/golden-grot-awards/?pg=blog&plcmt=body-txt) 也在接受投稿。

## 2. Loki 3.0 发布

欢迎来到 Grafana Loki 的新篇章！在 Loki 项目[庆祝五周年](https://grafana.com/blog/2023/12/11/open-source-log-monitoring-the-concise-guide-to-grafana-loki/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text)成长与发展之后，我们四月在 GrafanaCON 上推出了 [Grafana Loki 3.0](https://github.com/grafana/loki)。

我们这个开源日志聚合系统的最新大版本引入了：

- **加速查询结果。** Bloom filter 是一个实验性功能，旨在更快返回「大海捞针」式查询。在与早期采用者合作、观察 Bloom filter 在规模化下的表现后，我们在 Loki 3.3 中调整了做法，[改为利用结构化元数据](https://grafana.com/blog/2024/11/21/grafana-loki-3.3-release-faster-query-results-via-blooms-for-structured-metadata/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text#query-acceleration-via-bloom-filters)，使构建、下载和查询都更快。
- **原生 OpenTelemetry 支持。** 和 Loki Exporter 说再见吧！Loki 现在有了[原生 OTel 支持](https://grafana.com/blog/2024/04/09/grafana-loki-3.0-release-all-the-new-features/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text#native-opentelemetry-support)，摄入流水线更简单，查询体验也更好：你可以在查询时直接使用所有 OpenTelemetry 属性和日志事件元数据，无需任何反序列化。

这也是 Loki 采用量大幅增长的一年：安装数从 2023 年的 64,000 上升到 2024 年的 132,000。

P.S. 今年还剩几周，如果你想[自己装一个 Loki](https://github.com/grafana/loki)，还来得及！

## 3. Grafana Alloy 发布

我们欢迎一个新开源项目加入大家庭，并且自豪地宣布：它是一个 collector！

等等，*又一个* collector？

听我们说完：Grafana Alloy 是我们对 OpenTelemetry Collector 的开源发行版。它 100% 兼容 OTLP，为 OpenTelemetry 与 Prometheus 两种遥测格式提供原生 pipeline，支持 metrics、logs、traces 和 profiles。（对于熟悉 Grafana Agent Flow 的人来说，Alloy 会让你宾至如归，因为它用的是同一套组件、代码和概念。）

这个开源工具把运行规模化「基础设施 + 应用」混合监控工作负载所需的所有可观测性 signal 都整合起来。此外，它还开箱即用地包含企业级特性——例如用于规模化生产的原生集群（clustering）、以及用于增强安全性的内置 Vault 支持。

想了解更多，请看我们[专门讲 Alloy 的 GrafanaCON 演讲](https://grafana.com/events/observabilitycon/2024/opentelemetry-grafana-alloy-beyla-demo-of-instrumentation-ingestion/?pg=blog&plcmt=body-txt)。

## 4. Adaptive Telemetry 扩张

想象一个可观测性栈：所有噪声都被剪掉，团队只保留真正重要的信号，确保你存储的每一个字节都物有所值。

这正是 Adaptive Telemetry 的目标——这组工具用 AI/ML 识别你真正需要的信号，并从你维护的可观测性数据洪流中把它们提取出来。

今年我们推出了 [Adaptive Logs](https://grafana.com/blog/2024/09/24/introducing-adaptive-logs/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text)，它会分析你的入站数据并与使用模式对比，生成一套定制化建议，帮你削减不必要的日志量、降低可观测性成本。我们的客户、早期采用者、甚至我们公司自己，都看到日志总摄入量下降了 40% 到 60%。

Adaptive Logs 加入了 [Adaptive Metrics](https://grafana.com/blog/2024/08/12/why-companies-choose-adaptive-metrics-and-how-they-save-time-and-a-lot-of-money/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text) 的行列（后者把未使用和部分使用的指标聚合为更低基数的版本），共同组成了我们不断壮大的 Adaptive Telemetry 工具套件。很快 [Adaptive Traces](https://grafana.com/blog/2024/09/24/grafana-labs-acquires-tailctrl/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text)也会加入，这要归功于今年加入 Grafana Labs 的 Sean Porter——TailCtrl 和 Sensu 两家创业公司的创始人。TailCtrl 专注自适应 trace 采样，与我们的 Adaptive Traces 目标一致。在 Sean 的帮助下，我们希望把 Adaptive Telemetry 的能力扩展到整个 LGTM Stack，让你能更轻松、更经济地大规模分析可观测性数据。

## 5. 十届 hackathon，还在继续

在 Grafana Labs，全公司 hackathon 的规则很简单：鼓励 Grafanista 组成跨团队小组，构建任何东西——只要能帮公司解决一个问题，或让社区受益。而且你只有一周时间。「这些 Hackathon 非常重要，」Grafana Labs 联合创始人 Anthony Woods 说。「我们要确保公司上下——不只是研发部门——有才华的人始终有创新的途径。」

十届 hackathon 激发的想法既有启发性又好玩，项目从 [candlestick panel](https://grafana.com/blog/2021/12/01/grafana-8.3-released-recorded-queries-panel-suggestions-new-panels-added-security-and-more/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text#new-candlestick-panel-enterprise-and-oss) 这类新可视化，到回答我们这个时代最紧迫的问题：[Grafana 能跑 Doom 吗？](https://grafana.com/blog/2022/03/31/can-grafana-run-doom/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text)（剧透：能！）

我们的 hackathon 项目几乎有 50% 已经发布、进入了路线图，或正在推进。例如 Explore Logs——一个让你不用 LogQL 就能浏览日志的应用——起初是 hackathon 项目，后来在 GrafanaCON 上被重点展示。它现在加入了[强大的 Explore 应用套件](https://grafana.com/blog/2024/10/22/from-multi-line-queries-to-no-code-investigations-meeting-grafana-users-where-they-are/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text)，在 OSS 和 Grafana Cloud 中可用，包含 Explore Metrics、Explore Traces 和 Explore Profiles。

> **更新：** 自 2025 年 2 月 20 日起，*Explore 应用*（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）已更名为 *Drilldown 应用*（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

## 6. 「Grafana's Big Tent」播客第二季

Grafana Labs 屡获殊荣的播客「[Grafana's Big Tent](https://bigtent.fm/episodes)」讲的是可观测性周边的人、社区、工具与技术。它回归了新一季，带来更多特别嘉宾、更多可观测性洞见，以及一段你从不知道自己需要的、关于餐厅订座与资源利用率的超长比喻。

第二季至今已有近 6,000 次下载，听众遍布全球，从印度到南非到巴西乃至更远；话题也非常广泛，例如[缓存](https://grafana.com/blog/2024/08/23/grafanas-big-tent-podcast-season-2-is-here/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text)、[优化](https://grafana.com/blog/2024/12/06/kubernetes-kepler-and-carbon-footprints-the-latest-tools-and-strategies-to-optimize-observability/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text)和 [DDoS 防护](https://grafana.com/blog/2024/09/20/ddos-protection-observability-automation-and-curiosity/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text)。「在 Grafana Labs，这远不只是我们构建的技术，」Grafana Labs CTO Tom Wilkie 在开篇一集中说。「Grafana 是世界上少数能触达数百个不同项目的软件之一。我们想用手里这个平台，为其中一些项目打一束聚光灯。」

## 7. 扩展 Grafana Cloud 栈

我们持续为 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 交付新功能，努力让这个云托管可观测性平台更高效、更智能、更易用——尤其是对刚踏上可观测性之旅的人。

今年也不例外，我们推出或更新了以下工具，让你更容易优化和排障基础设施与应用：

- [Synthetic Monitoring](https://grafana.com/blog/2024/12/02/the-evolution-of-grafana-cloud-synthetic-monitoring-new-features-pricing-updates-and-more/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text)：从用户视角管理 API 与 Web 应用。
- [Cloud Provider Observability](https://grafana.com/blog/2024/08/22/multi-cloud-monitoring-made-easy-monitor-aws-microsoft-azure-and-google-cloud-services-all-in-one-app/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text)：监控多云环境。
- [Fleet Management](https://grafana.com/blog/2024/11/20/easily-control-observability-collectors-at-scale-with-fleet-management-in-grafana-cloud/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text)：监控基础设施中的 collector。
- [Asserts 与 Application Observability](https://grafana.com/blog/2024/09/24/contextual-root-cause-analysis-grafana-cloud/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text)：为后端服务提供 AI/ML 驱动的根因分析。

## 8. 行业认可

能被提名已是荣誉，但我们发现被认可的感觉也很棒。Grafana Labs 在 Gartner® 可观测性平台魔力象限（Magic Quadrant™）中被评为领导者——这是一系列认可中的一项，显示出我们公司与社区在现代软件开发管理领域正发挥着关键作用。

我们也很荣幸被列入：

- [Forbes Cloud 100 榜单](https://www.forbes.com/lists/cloud100/)，该榜单表彰最佳私有云计算公司；Grafana Labs 在 2024 年排名第 23。
- Silicon Valley Defense Group 的 NATSEC100，Grafana Labs 在「聚焦国家安全与两用技术的创业公司」中[排名第 23](https://natsec100.org/#list)。
- [InfraRed 100](https://www.redpoint.com/infrared/100/)，一份不排名、表彰云基础设施领域变革型公司的榜单。
- CRN 出品的 2024 年[最酷的 10 个开源软件工具](https://www.crn.com/news/software/2024/the-10-coolest-open-source-software-tools-of-2024-so-far?page=7)，以及 [Big Data 100](https://www.crn.com/news/software/2024/the-coolest-data-observability-and-dataops-companies-of-the-2024-big-data-100?page=6)。

但即便有这么多闪亮的新荣誉，我们过去、将来也始终把你们的成功视为对我们产品的终极验证。「我们有大小客户，从全球前十的大公司，到使用 Grafana Cloud 免费层的创业公司和爱好者，」Raj 在 GrafanaCON 期间指出。「看到这种增长非常棒。」

*更新：说到客户，我们也很自豪 Grafana Labs 在 2024 年 12 月的 Gartner Peer Insights「Voice of the Customer」：可观测性平台中被评为 Customers' Choice。*

## 9. 2024 年可观测性调查

根据 Grafana Labs 呈现的[第二届年度可观测性调查](https://grafana.com/observability-survey/2024/?pg=blog&plcmt=body-txt)，无论身处哪个行业、雇了多少人，拥有成熟可观测性实践的企业都能更快响应事件——并在这个过程中省下时间与金钱。

300 多位可观测性实践者参与了由 Grafana Labs 呈现的第二届年度可观测性调查。他们分享了关于广泛话题的看法，包括成熟度的差异、在用工具的数量之巨、对费用的持续担忧，以及开源工具在这个仍在兴起的市场中的普遍性。结果是对当下行业状况——以及实践者对未来期待——的一次深入观察。

我们很想听听你的意见！现在就参加[第三届年度可观测性调查](https://grafana.com/observability-survey/?pg=blog&plcmt=body-txt)。大约只需五分钟，所有回答都会匿名处理。

## 10. Grafana Labs Startup Program

创业公司面临一系列特有挑战，尤其是在需要快速扩张时。为缓解创始人既要跟上需求、又要保证公司运转的压力，我们推出了 [Grafana Labs Startup Program](https://grafana-labs.typeform.com/to/cSI7ohks/?pg=blog&plcmt=body-txt)，符合条件的创业公司可获得最高 10 万美元的 Grafana Cloud 额度，为期 12 个月或直到其下一轮融资。

截至目前，已有超过 100 万美元的 Grafana Cloud 额度发放给早期创业公司，后续还会更多。「Grafana Cloud 的各类方案与开源方式给了我们极大的灵活性，而创业公司计划让我们能专注于执行，不必为监控栈操心，」遥测管理平台 [Datable.io](https://www.datable.io/) CEO Julian Giuca 说——该公司是首批入选该计划的企业之一。

有兴趣申请？了解 [Grafana Labs Startup Program](https://grafana.com/blog/2024/09/24/grafana-labs-startup-program/?pg=grafana-labs-top-10-moments-of-2024&plcmt=in-text)的更多信息。

呼！说了这么多，离年底还有两周。我们所有的成功都离不开了不起的开源社区——我们每天都庆幸自己是其中一员。我们迫不及待想开始新的一年，找到*更多*与你们连接的方式。

下图按时间顺序串起 2024 年的十个时刻：

```
  Q1            Q2                          Q3                  Q4
   │             │                           │                   │
   ▼             ▼                           ▼                   ▼
 ┌───────────┐ ┌─────────────────────────┐ ┌───────────────┐ ┌──────────────┐
 │ 调查发布  │ │ 4 月 GrafanaCON 阿姆斯特│ │ Adaptive Logs │ │ Fleet Mgmt   │
 │ Startup   │ │ 丹（Grafana 11、Loki   │ │ Asserts 根因  │ │ 11.4 发布    │
 │ Program   │ │ 3.0、Alloy、Golden Grot│ │ 分析          │ │ 年度回顾系列 │
 │           │ │ ）、Scenes 迁移         │ │ 多云端点      │ │              │
 └───────────┘ └─────────────────────────┘ └───────────────┘ └──────────────┘
      ▲                    ▲                       ▲                  ▲
   10 届 hackathon 贯穿全年 ── Big Tent 第二季贯穿全年 ── 行业认可贯穿全年
```

> 💡 **译注**：这份榜单里最值得一读的其实是第 5 条 hackathon 的数据——接近 50% 的 hackathon 项目最终发布、进入路线图或正在推进。这个比例在业内相当高，说明它不是公关活动，而是真的产品孵化通道：Explore Logs 从一个一周项目长成了正式功能套件的一部分。另外第 4 条值得注意的细节是 Adaptive Logs 号称能把摄入量降低 40%–60%，但它是通过「定制化采样建议」而不是自动丢弃实现的——建议由人确认，这既是安全设计，也意味着收益需要运维真正去执行。

*Gartner® 与 Peer Insights™ 是 Gartner, Inc. 和/或其关联公司的商标。保留所有权利。Gartner Peer Insights 内容由各最终用户基于自身经验发表意见构成，不应被理解为事实陈述，也不代表 Gartner 或其关联公司的观点。Gartner 不对本内容中描绘的任何厂商、产品或服务背书，也不对本内容的准确性或完整性作出任何明示或暗示担保，包括对适销性或特定用途适用性的担保。*

---

## 总结

**关键结论**

- CRN 出品的 2024 年最酷的 10 个开源软件工具，以及 Big Data 100
- 都看到日志总摄入量下降了 40% 到 60%
- 截至目前，已有超过 100 万美元的 Grafana Cloud 额度发放给早期创业公司，后续还会更多

**行文脉络**

- 1. GrafanaCON 线下回归，就在阿姆斯特丹
- 2. Loki 3.0 发布
- 3. Grafana Alloy 发布
- 4. Adaptive Telemetry 扩张
- 5. 十届 hackathon，还在继续
- 6. 「Grafana's Big Tent」播客第二季
- 7. 扩展 Grafana Cloud 栈
- 8. 行业认可

*（本段由正文结构与核心要点自动整理。）*
