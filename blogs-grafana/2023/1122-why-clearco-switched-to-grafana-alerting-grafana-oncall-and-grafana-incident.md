# Clearco 为什么转向 Grafana Alerting、Grafana OnCall 和 Grafana Incident

> 原文标题：Why Clearco switched to Grafana Alerting, Grafana OnCall, and Grafana Incident
> 原文链接：https://grafana.com/blog/why-clearco-switched-to-grafana-alerting-grafana-oncall-and-grafana-incident/
> 发布日期：2023-02-17

---

## 核心要点

- Clearco 原来的告警系统存在致命时延：客户成功团队往往在告警通知发出**之前**就已经从客户那里知道了故障。
- 2022 年夏末，Clearco 把可观测性整体迁到 Grafana Cloud，成为最早使用 IRM 套件（Alerting + OnCall + Incident）的客户之一。
- 迁移 6 个月后，全公司 40 人的工程团队全部登录 Grafana Cloud，其中约 50% 在日常使用 Alerting、OnCall 和 metrics。
- 团队用 Kubernetes 标签给微服务打上 team/service 标记，再写进指标标签，实现了「任意指标都能按团队路由告警」——Shahid 认为这是竞品做不到的能力。
- 最大的意外收获是流程确定性：发起一个 Grafana Incident 会自动建 Slack 频道、Google Meet 并生成 postmortem 模板，把高压时刻的混乱压到最低。

## 导读

Clearco 的可观测性团队在 2022 年遇到一个尴尬问题：告警系统还没响，客户已经先来投诉了。这篇访谈记录了 Senior Infrastructure Engineer Paul Shahid 如何主导从 Grafana OSS 仪表盘 + 旧告警体系，迁移到 Grafana Cloud 的 IRM 套件。文中讨论了选型理由、迁移成本、用 Kubernetes 标签做告警路由的具体做法，以及 Grafana Incident 如何把事故响应流程标准化。对正在评估「告警、值班、事故管理要不要放在一个平台上」的团队，这篇提供了一个真实的一线视角。

---

处理技术工作就意味着时不时要面对事故或故障，所以时刻掌握问题是必需的。2022 年春天，全球最大的电商投资机构 Clearco 已经有一套告警系统来捕捉问题，但只有一个毛病：Clearco 的客户成功团队会在通知发出**之前**就知道出了问题。

「作为一家成长中的技术公司，故障在行业里太常见了，」Clearco 的 Senior Infrastructure Engineer Paul Shahid 说，他属于可观测性团队。「事故应该被尽早发现，而且要用我们可衡量的东西去发现，因为它会直接影响客户。」

对 Clearco 来说，答案是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。这家公司此前已经在用 Grafana 做 dashboard，但他们意识到 Grafana Cloud 的 [Incident Response and Management（IRM）套件](https://grafana.com/irm/?pg=why-clearco-switched-to-grafana-alerting-grafana-oncall-and-grafana-incident&plcmt=in-text)——包含 [Grafana Alerting](https://grafana.com/products/alerting/?pg=why-clearco-switched-to-grafana-alerting-grafana-oncall-and-grafana-incident&plcmt=in-text)、[Grafana OnCall](https://grafana.com/products/oncall/?pg=why-clearco-switched-to-grafana-alerting-grafana-oncall-and-grafana-incident&plcmt=in-text) 和 [Grafana Incident](https://grafana.com/products/incident/?pg=why-clearco-switched-to-grafana-alerting-grafana-oncall-and-grafana-incident&plcmt=in-text)——还能给告警与事故管理提供一条新路径。Shahid 和他的团队推动了这次迁移，让 Clearco 从 2022 年夏末起成为最早使用 [IRM 套件](https://grafana.com/irm/?pg=why-clearco-switched-to-grafana-alerting-grafana-oncall-and-grafana-incident&plcmt=in-text)的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 客户之一。六个月后，整个 40 人的工程团队都已登录 Grafana Cloud，其中约 50% 在用 Alerting、OnCall 和 metrics 等功能。

在 ObservabilityCON 2022 的演讲[《用 Grafana Alerting、OnCall 和 Incident 简化事故响应》](https://grafana.com/go/observabilitycon/2022/incident-response-made-easier-with-grafana-alerting-oncall-and-incident/?pg=why-clearco-switched-to-grafana-alerting-grafana-oncall-and-grafana-incident&plcmt=in-text)（现已可点播观看）中，Clearco 分享了团队到目前为止使用 Grafana Cloud IRM 套件取得的成果。我们想了解更多关于这次切换的细节，于是和 Shahid 聊了他的决策过程以及这些 IRM 工具带来的收益。以下是对话中的一些亮点。

*为篇幅与清晰度考虑，本访谈经过编辑。*

> 💡 **译注**：Grafana 把「告警 → 值班 → 事故」拆成 Alerting、OnCall、Incident 三个产品，看似零碎，但合起来才是一条闭环：Alerting 负责判断「该不该叫人」，OnCall 负责决定「叫谁、怎么叫」，Incident 负责「人醒了以后用什么流程协作」。分开采购常见的问题是三者之间的交接靠人肉和聊天记录，事故结束后复盘数据也拼不起来——这正是 Clearco 说的「告警发了但没人知道该干什么」。

### 你在 2022 年 3 月加入 Clearco。当时公司的可观测性处于什么状态？

公司在用 [Grafana 的开源仪表盘平台](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)，但没有用它做告警。当时我们和 Grafana Labs 还处在早期沟通阶段，我被交付的任务是：确认 Grafana 是不是对的工具，或者找出替代方案。我研究得越深，就越觉得「对，绝对是」。Grafana 做得非常出色——尤其是在 [Grafana Incident](https://grafana.com/docs/grafana-cloud/incident/?pg=why-clearco-switched-to-grafana-alerting-grafana-oncall-and-grafana-incident&plcmt=in-text) 和 [Grafana OnCall](https://grafana.com/docs/oncall/latest/?pg=why-clearco-switched-to-grafana-alerting-grafana-oncall-and-grafana-incident&plcmt=in-text) 上——它能把你需要的信息集中到一个地方。

### 为什么决定迁到 Grafana Cloud？

最初我们用 Grafana OSS 做仪表盘和绘图，所以迁到 Grafana Cloud 的动机是一样的：把它当作唯一的事实来源。除了这些功能，我们还能用到 Grafana Cloud 的企业能力，比如 Alerting 和 OnCall。后来我们和 Grafana Labs 的人聊了 OnCall 和 Incident，越来越清楚地意识到，基于这些内置能力，它就是我们需要的方案。此外从投入和复杂度上看也说得通：迁到 Grafana Cloud 让我们能把精力放在「从指标里榨出更多价值」上，而不是维护平台。

### 这几个月只用 Grafana Cloud 的体验如何？

我们不得不用过几次 Grafana Incident，但在技术团队里这很正常。我们喜欢它，也从工程团队那里收到了很多正面反馈。我们通过 OnCall 扩充了自动化告警，通过 Incident 完善了事故响应流程，而且还在继续扩展。业务的其他部分仍有一些问题靠人工发现。这是我们一直在改进的地方。OnCall 和 Grafana Alerting 会在这方面帮上忙。另外，我们不该告警太多——那会造成告警疲劳、拉低开发者满意度，也不该在没必要的时候把人叫醒。Grafana 有很多功能能帮我们避免这些情况。

### 到目前为止，你们的告警是怎么演进的？

我们能做到的最重要的一件事之一，是通过 Kubernetes 标签把日志和指标综合起来。这是个很小的功能，但在 Explore 标签页里，你可以把日志和指标拆成两个视图，然后在时间轴上把它们对齐。这对我们是必需功能，对调试很有帮助。另一件大事是基于标签和 Kubernetes 的团队级告警路由。我们给一批微服务打上了团队名和服务名的标签，再把它转换到指标后端的实际标签里。这样你就可以对任意指标做查询，并把告警路由到某个特定团队。这是个杀手级功能。我不知道还有哪个工具能在单一统一平台上基于 Kubernetes 标签路由告警——连 Grafana 的竞争对手都做不到——所以这真的很棒。

### 在事故响应时间、事后复盘时间以及整体性能指标上，现在是不是更好了？

当然。我觉得意料之外的一点是，Grafana Incident 让事故响应流程变得非常清晰。在用 Grafana Cloud 和 Grafana Incident 之前，当有人发现确实出了问题，接下来该做什么是不清楚的。现在通常是这样：故障或事故开始发生，马上有人去创建一个 Grafana Incident 页面。它会创建 Slack 频道、Google Meet，并自动生成 postmortem。流程变得清晰，去哪儿、做什么都很明确。在压力水平可能很高的时候，它减少了混乱，并且给大家一个清晰、共同的流程去收集信息、推进解决。

下图是 Clearco 描述的响应链路：

![Clearco 的事故响应链路：Alerting 判定规则、OnCall 按值班表分派、Incident 自动开好 Slack 频道与 Google Meet，并同步生成 postmortem 模板。](/images/posts/grafana/1122-why-clearco-switched-to-grafana-alerting-grafana-oncall-and-grafana-incident/01-incident-flow.svg)

关键点在于每一步都是系统自动搭好的，值班工程师不需要在高压下临时决定「该拉谁、在哪儿聊、怎么记录」。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 和 dashboards 最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **先修可见性，再谈流程**：Clearco 的原始问题是「客户比告警先知道」，本质是告警覆盖与时延问题，而不是工具不够多。
- **统一平台的价值在于减少交接损耗**：仪表盘、Alerting、OnCall、Incident 共用一个事实来源，才可能把「发现 → 叫人 → 协作 → 复盘」串成一条链路。
- **标签是告警路由的杠杆**：给微服务打 team/service 标签并同步到指标标签，就能用一条 PromQL 把告警精准投递到负责团队，这比维护一份名单式的路由配置可持续得多。
- **告警数量是成本项**：Shahid 明确把「告警疲劳」和「开发者满意度」作为约束条件，能自动化不等于应该自动化。
- **流程确定性本身就是可靠性收益**：Incident 页面自动创建沟通渠道与复盘模板，把高压时刻的决策成本转移给了系统。
