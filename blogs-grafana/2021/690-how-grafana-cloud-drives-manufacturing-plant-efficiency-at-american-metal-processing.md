# Grafana Cloud 如何帮助 American Metal Processing 提升工厂效率

> 原文标题：How Grafana Cloud drives manufacturing plant efficiency at American Metal Processing
> 原文链接：https://grafana.com/blog/how-grafana-cloud-drives-manufacturing-plant-efficiency-at-american-metal-processing/
> 发布日期：2021-06-30

---

## 核心要点

- 拥有 75 年历史的热处理企业 American Metal Processing（AMP）只有 18 名员工，却运营着全美最大的旋转式热处理车间，全天 24 小时不停机。
- 数据链路是「各类传感器 → 时序数据库（Influx 与 Microsoft SQL）→ Grafana Cloud」，同一份数据既在车间大屏展示，也推到每个员工的手机上。
- 零件在炉内旋转 30 分钟到 9 小时不等，随后进入淬火槽；温度与气体气氛必须全程严密监控，否则整炉报废。
- 工厂有 16 个小时无人值守，实时可观测性让员工不必守在设备旁也能及时发现异常，这是它取代「天花板挂大面板」这套传统做法的关键。
- 最常用的面板类型是 stat panel、time graph，以及带告警的 process variable；需求变化时改 dashboard 即可，不必重做采集端。

## 导读

这篇是一则用户故事，回答的问题是「一家 18 人的传统制造厂，为什么要用托管版 Grafana Cloud，而不是继续挂墙上的状态大屏」。结论是：真正的收益不在于把数字画得更好看，而在于把「事后一个月的复盘」变成「异常发生当时的反应」——工厂 24 小时运转、其中 16 小时无人值守，这段空窗期只能靠自动化监控填上。读完你能看到一条典型的工业遥测链路长什么样（传感器 → 时序库 → 可视化），以及小团队在不增加人力的前提下扩大监控覆盖面时，托管服务省下的到底是哪部分工作。

---

一家制造工厂的效率由什么决定？

“总的来说，它意味着没有浪费的物料、没有浪费的时间、没有浪费的能源，”American Metal Processing 总裁 Grant Pinkos 说。“非计划停机被压到最低，甚至不存在。而把销售、运营、质量和财务的目标对齐的那些流程，也全都串在了一起。”

在 [GrafanaCONline 演讲](https://grafana.com/go/grafanaconline/2021/plant-efficiency-grafana-cloud/?pg=how-grafana-cloud-drives-manufacturing-plant-efficiency-at-american-metal-processing&plcmt=in-text)中，Pinkos 介绍了全托管的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-grafana-cloud-drives-manufacturing-plant-efficiency-at-american-metal-processing&plcmt=in-text) 平台如何帮助这家 75 年历史的热处理企业实现这个目标：简化数据采集、识别数据模式，并在故障真正发生之前预测到它。

在 AMP 的旋转式热处理车间——全美最大的一个——客户的零件被送进炉子，在里面旋转 30 分钟到 9 个小时不等，之后被送进淬火槽。整个过程的条件、温度和气体气氛都必须被密切监视、严格控制。

“我们搭起来的这条信号链路，基本上就是把各类传感器的数据收上来，”Pinkos 说。“它可以很方便地写进时序数据库；我们用 Influx 和 Microsoft SQL。从那里开始，我们用 Grafana Cloud 把数据在整个工厂里展示，也展示在每个人的手机上。”

下图就是这条链路：

![AMP 的信号链路：传感器先把温度、气氛等工艺参数写入 Influx 与 Microsoft SQL，Grafana Cloud 负责查询与渲染，同一份 dashboard 既上车间大屏，也推到员工手机。](/images/posts/grafana/690-how-grafana-cloud-drives-manufacturing-plant-efficiency-at-american-metal-processing/01-signal-chain.svg)

工厂 24 小时运转。如果在无人值守的那 16 个小时里出了问题，这种级别的可观测性让员工能够实时做出反应。“我们只有 18 个人，”Pinkos 解释说。“这（套方案）对我们来说真的再合适不过。”

把 Grafana Cloud 引入工厂，相比过去那些更老旧的数据采集与共享方式，是一次巨大的跨越。“在传统制造环境里，你会看到天花板上吊着很大的面板，上面显示着工厂在那个时刻的状态，”Pinkos 说。他们最常用的一些 Grafana dashboard 功能包括 stat panel、time graph，以及带告警的 process variable。

在 AMP，Pinkos 的团队发现 Grafana Cloud 是一个灵活且性价比高的方案。随着工厂需求变化，团队可以更新 dashboard，或者调整各个数据点被强调的程度。“我们采集能采集的每一个参数，把数据展示在方便的、会被人看到和使用的地方，”Pinkos 说。“然后我们在这些数据里找问题，持续改进业务。”

最终，他补充道：“当我们考虑用 Grafana 的时候，我们问自己：‘如果问题能在发生当时就被可视化，而不是一个月之后，会怎样？如果趋势能被检测、记录、聚合，那么当某个指标在飙升或者跳水时，我们能自动看见它，会怎样？而当这真的发生时，把它当作一次改进的机会？’”

*想进一步了解 Grafana Cloud 如何改变了 AMP 的工厂管理，请看完整的 [GrafanaCONline 演讲](https://grafana.com/go/grafanaconline/2021/plant-efficiency-grafana-cloud/?pg=blog&plcmt=in-text)。所有 GrafanaCONline 2021 的场次现在都可以点播回看。*

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=how-grafana-cloud-drives-manufacturing-plant-efficiency-at-american-metal-processing&plcmt=in-text) 是上手 dashboard、metrics、logs 和 traces 最省事的方式。你可以[在这里注册免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。*

> 💡 **译注**：这篇的关键词是「16 个小时没人」。热处理是典型的连续工艺：炉子一旦升温就不能随便停，零件在炉内旋转 30 分钟到 9 小时，温度曲线或气氛偏一点，整炉零件就报废——而报废发生在夜里，人是不知道的。所以这里的 Grafana 并不承担「分析」职能，它承担的是**值班**职能：把异常在发生的当时推到手机上，等价于给一个 18 人的团队凭空加了一双不下班的眼睛。也是同一个原因，他们选了托管版 Grafana Cloud 而不是自建：小厂没有闲人维护 Prometheus/存储集群，托管把运维成本换成了订阅费。

---

## 总结

- **场景决定价值**：连续运转、长时间无人值守的工厂，最稀缺的不是图表而是「及时的告警」；这篇文章里所有收益都可以回溯到这一点。
- **数据链路很朴素**：传感器 → Influx / Microsoft SQL → Grafana Cloud，没有复杂的数据管道。工业场景里，先把参数采全、把时序库存对，比追求花哨的处理链路更重要。
- **托管服务买的是人力**：18 人的团队不可能再分出一个人维护监控后端，Grafana Cloud 把这块成本外置了。
- **不要低估「改 dashboard」的自由度**：产线需求会变，能随手调整面板强调的重点，意味着同一套采集端可以服务很多轮不同的关注点。
- 一句话：这套方案的本质是把「一个月后才被发现的问题」提前到「发生当时就被看见」。
