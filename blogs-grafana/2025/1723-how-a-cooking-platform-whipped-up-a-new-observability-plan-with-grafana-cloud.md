# 一个烹饪平台如何用 Grafana Cloud 炒出一份全新的可观测性方案

> 原文标题：How a cooking platform whipped up a new observability plan with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-a-cooking-platform-whipped-up-a-new-observability-plan-with-grafana-cloud/
> 发布日期：2025-04-18

---


## 核心要点

- 生产 Thermomix 的德国公司 Vorwerk 在全球为超过 500 万付费订阅者与约 1,000 万台联网设备提供 Cookidoo 服务
- "这至少帮我们把日志量降低了 40%，"Schrumpf 说
- 一年之后，Vorwerk 拥有约 350 个 dashboard、600 条告警、280 万个指标、每天 7.07 TiB 日志、每天 9.90 TiB Trace
- Schrumpf 引用了 2023 年的一张活跃指标序列 dashboard，解释说一开始他们启用了更多集群与更多集成，大约有 240 万条活跃序列
- 2022 年，SRE 团队开始寻找替代 Instana 的工具

## 导读

任何好厨师都知道：想做出顶级的菜，就必须用最好的食材。所以当 Cookidoo——一个为 [Thermomix](https://www.thermomix.com/)（一款一体化厨房小家电）提供 8 万多道引导式菜谱的在线平台与 App——的工程团队意识到，他们用来监控该平台的可观测性工具没能交付所需能力时，他们决定切换到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 与 [OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=blog&plcmt=body-txt)。（全文分 4 个小节展开。）

---

生产 Thermomix 的德国公司 Vorwerk 在全球为超过 500 万付费订阅者与约 1,000 万台联网设备提供 Cookidoo 服务。"你可以把 Cookidoo 想象成类似流媒体服务、类似 Netflix 或 Spotify，但对象是菜谱，"Vorwerk 的首席软件工程师 Dennis Rippinger 在最近的[一次 ObservabilityCON On the Road 演讲](https://grafana.com/events/observabilitycon-on-the-road/2024/berlin/cookidoos-transition-to-grafana-cloud/?pg=blog&plcmt=body-txt)中解释说。每天，Cookidoo 的开发者产出约 3,000 次提交、1,600 条 pipeline 与约 60 次部署，他们面对的基础设施包括 16 个 Kubernetes 集群、600 台 EC2 实例、800 TB 数据与 1,600 个 Lambda。

在这次演讲中，Rippinger 与他的同事、资深站点可靠性工程师 Tim Schrumpf 讨论了迁移到 Grafana Cloud 带来的美味回报，包括自动化 dashboard、改进的事故响应、成本下降，以及充分利用业务指标的能力。

注意：Vorwerk 的 Cookidoo 场次来自 ObservabilityCON on the Road，现已可点播观看。你可以在下方 YouTube 中查看完整场次。

## 一个慢慢熬出来的问题

Cookidoo 与 Grafana 的渊源可以回溯到 2015 年，当时团队用 [Grafana OSS](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 监控 AWS。

尽管他们后来转向 Instana 来满足几乎所有需求，他们仍能把 Instana 数据集成进 Grafana dashboard。

用 Instana，Vorwerk 拥有 Rippinger 所说的"复杂又花哨"的图表，可以用于销售演示，但他指出这些其实并不太有用。他说，把 Instana 与他们从不同厂商使用的其它工具集成也很困难，比如把告警展示在别处，或从 GitLab 获取指标。

尽管公司里有人很喜欢 Instana 那些固定的可观测性 dashboard，Rippinger 说它们并不总是理想。"有时候，如果你真的身处危机情境，就会变得很难。"他说，转折点出现在 2021 年，团队不得不花几个小时处理一个 P1 事故，而事故的起点是一条关于数据库连接不足的错误消息。

他说，他们需要的数据是看得见的，但不容易找到。"真正的问题藏在下面某处，在一个视角的视角的视角里，"他回忆道。"花了一些时间才走到那里、检查那些内容，才发现问题其实是别的东西。"

## 把 Grafana OSS 加入配方

2022 年，SRE 团队开始寻找替代 Instana 的工具。尽管 OpenTelemetry 当时还处于早期阶段，他们认为它看起来很有前景，也觉得开源才是正确方向。毕竟在文档方面，他说，"没有哪个厂商能比开源社区为你的开发者提供更多关于如何解决问题的信息。"

在 2023 年大约六个月的时间里，Vorwerk 开始把十几个团队迁移到 Grafana OSS。他们从平台团队开始，先搞定 Kubernetes 集成与所有默认日志需求。接着是早期采用者，Schrumpf 说他们做了动手工作坊，试着搞清楚如何最大化利用指标、以及 Java 或 Python 可以用哪些 exporter。

"这也帮他们为那些不那么积极迁移的其它团队制作了模板，"他说。与此同时，那些已经熟悉 Grafana、会写 PromQL 的团队成员则在说："现在就给我。我需要它！"

出于对工程师时间的考虑，Vorwerk 团队随后决定迁移到 Grafana Cloud。"我们快成为维护 Loki stack 的专家了，"Schrumpf 说，"但我们不该成为维护 Loki stack 的专家——我们应该成为向客户提供菜谱的专家。"

一年之后，Vorwerk 拥有约 350 个 dashboard、600 条告警、280 万个指标、每天 7.07 TiB 日志、每天 9.90 TiB Trace。

"而现在，我们的可观测性团队可以帮开发者团队最大化利用 Grafana Cloud，而不是去维护 Loki Stack，"Schrumpf 说。

## 做出最诱人的 Grafana dashboard

为了帮助 Cookidoo 的开发者，Rippinger 的团队设计了一套默认 dashboard。他们从 [RED（rate、errors、duration）指标](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?pg=how-a-cooking-platform-whipped-up-a-new-observability-plan-with-grafana-cloud&plcmt=in-text)开始，还创建了一种标准化方式来判断信息来自世界哪个地区。例如，如果错误日志行来自澳大利亚，开发者就会看到旁边有只袋鼠。

### 把业务数据烤进去

Rippinger 建议把业务数据纳入指标，但他指出这并不像"自动魔法增强"那样白来。

在他的用例里，他负责一个销售订阅的组件。"我们成交了，或者没成交。这是你很容易计数的东西。当你开始给它插桩并制作 dashboard，你会随着时间对自己的领域有更好的理解：我们卖了多少？在哪些国家？——诸如此类。"

他解释说，这个 dashboard 可以持续调整，而且它也让"某个东西只是极少发生的微小个例"更容易被看见。

另一个业务数据有用的场景是部署代码时。指标可能显示流量正常、一切看起来都很好，但如果你看到销售变慢，"它就告诉你有什么地方真的不对了"，Rippinger 说。

他还谈到一种常见情形：某个国家的经理那边出了问题，电话开始打进来。最终某位工程师被拉进事故电话会议，而有了业务 dashboard，就很容易看到实际发生了什么、以及这是不是一次局部事故。

### 把 Trace 一层层叠进去

Cookidoo 团队被鼓励把 Trace 放进 dashboard。每周有一位开发者担任"警长"，负责所有与运维一起运行的东西，而拥有 Trace 会邀请他们深入查看并发现问题，比如某次调用为什么慢。

"我以前遇到过这种情况，我们不知为何在发 Kinesis 事件，"Rippinger 回忆道。"有时 Kinesis 初始化要两秒，但这不是客户需要等待的东西。"他们意识到它可以做成异步任务，并且真的改成了异步——这个想法完全来自看 Trace。

"随着时间推移，用 Trace 变得非常顺手，我们也学到：归根结底它就是一个字符串加上某种你可以放进去的类型。如果你的场景里有多个团队在一起做这件事，他们可能得出结论：想往自己的 Trace 里加一些信息——语义相同——却发现名字不一样，"Rippinger 说。

他补充说，Trace 里有多种重要的类型。比如 "true" 可以是一个字符串 true，也可以是布尔类型 true。为解决这个问题，他们开始编写能自我编译成 Java 库的文档。"这让你也能为 Trace 定出标准化的名字，于是你可以写一个 TraceQL 查询、让自动补全发挥作用。所有人都知道这就是搜索某个非常具体内容的那个键。"

他还强调了他们方案中其它几个关键特性：

- **日志标记（Logging markers）**：团队被鼓励使用它们，以了解自己有多少日志、以及预期多少错误是合适的。
- **时钟（Clocks）**：因为 Cookidoo 的团队成员分布在世界各地，在 dashboard 上放时钟很有帮助，能让他们更好判断这是使用高峰时段的重大问题，还是发生在深夜、影响有限。
- **聚合错误标记（Aggregate error markers）**：团队用柱状图与一条简单的 Loki 规则来判断错误是个别、随时间规律出现的，还是值得调查的更大问题。

## 蛋糕上的糖霜：价值优化

拥有大量数据很好，但如果公司按指标付费就不好了。Vorwerk 借助 Grafana Cloud 中的 [Adaptive Metrics](https://grafana.com/blog/2023/05/09/adaptive-metrics-grafana-cloud-announcement/?pg=blog&plcmt=body-txt) 成功管理了成本。

Schrumpf 引用了 2023 年的一张活跃指标序列 dashboard，解释说一开始他们启用了更多集群与更多集成，大约有 240 万条活跃序列。某一刻，他花了一两个小时点击启用 Adaptive Metrics，就显著减少了公司的指标数量——而且没人注意到。

他解释说，有了 Adaptive Metrics，他们不必再去和每个团队谈"我们真的需要那个细节层级吗？你能不能不要？反正你 dashboard 里也没用"。"现在我们可以把这件事从团队肩上拿走，在中心位置统一做。"

2024 年初还没有 [Adaptive Logs](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/adaptive-telemetry/adaptive-logs/?pg=blog&plcmt=body-txt)，所以他们不得不自己做一套。"当然，我们从 showback 开始，又做了一张 Grafana dashboard 来看哪个服务发了多少日志，"他回忆道。有了这些新信息，他们就能去和某个团队谈：为什么你们的日志量也许是另一个团队的两倍，并建议在生产环境关掉 debug 日志。"这至少帮我们把日志量降低了 40%，"Schrumpf 说。"我很期待看看未来用 Adaptive Logs 能做出什么。"

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*！*

---

下图示意 Cookidoo 的迁移历程与规模演进：

```
  2015            2021 转折点          2022–2023            2024 至今
┌─────────┐    ┌──────────────┐   ┌────────────────┐   ┌──────────────────┐
│Grafana  │    │ Instana 让   │   │ 6 个月迁移     │   │ Grafana Cloud    │
│OSS 监控  │───▶│ P1 排障花了  │──▶│ 十几个团队：   │──▶│ 350 dashboard    │
│AWS      │    │ 几小时（"视角 │   │ 平台团队先行   │   │ 600 告警         │
└─────────┘    │ 的视角的视角"│   │ → 早期采用者   │   │ 280 万指标       │
               │ ）           │   │ → 模板复制     │   │ 7.07 TiB 日志/天 │
               └──────────────┘   │ （OTel + OSS） │   │ 9.90 TiB Trace/天│
                                  └────────────────┘   └──────────────────┘
                                                              │
                    ┌─────────────────────────────────────────┘
                    ▼
        ┌───────────────────────────┐
        │ 默认 dashboard（RED）     │  业务数据 + Trace + 标记/时钟
        │ Adaptive Metrics（降基数）│  showback → 日志量 -40%
        └───────────────────────────┘
```

> 💡 **译注**：文中"我们不该成为维护 Loki stack 的专家，而应成为向客户提供菜谱的专家"是典型的**托管服务取舍论证**：自建 LGTM 栈能完全掌控，但要持续投入升级、扩缩容与故障排查的人力；当这套栈本身不是产品差异化来源时，把它交给托管平台、把工程师时间投回业务，ROI 更清晰。

> 💡 **译注**：**showback** 与 **chargeback** 常被混用，差别在于：showback 只是"把各团队的用量与成本展示出来"（不真的扣预算），chargeback 才是"真的把钱记到团队账上"。Cookidoo 从 showback 起步是务实做法——多数情况下，仅仅让团队看到自己发了多少日志，就已能促成"关掉生产 debug 日志"这类自发的成本优化。

---

## 总结

**关键结论**

- 生产 Thermomix 的德国公司 Vorwerk 在全球为超过 500 万付费订阅者与约 1,000 万台联网设备提供 Cookidoo 服务
- "这至少帮我们把日志量降低了 40%，"Schrumpf 说
- 一年之后，Vorwerk 拥有约 350 个 dashboard、600 条告警、280 万个指标、每天 7.07 TiB 日志、每天 9.90 TiB Trace

**行文脉络**

- 一个慢慢熬出来的问题
- 把 Grafana OSS 加入配方
- 做出最诱人的 Grafana dashboard
- 蛋糕上的糖霜：价值优化

*（本段由正文结构与核心要点自动整理。）*
