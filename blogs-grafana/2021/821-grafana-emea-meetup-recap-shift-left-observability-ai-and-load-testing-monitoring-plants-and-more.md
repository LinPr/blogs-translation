# Grafana EMEA meetup 回顾：左移可观测性、AI 与负载测试、监控植物，还有更多

> 原文标题：Grafana EMEA meetup recap: shift left observability, AI and load testing, monitoring plants, and more
> 原文链接：https://grafana.com/blog/grafana-emea-meetup-recap-shift-left-observability-ai-and-load-testing-monitoring-plants-and-more/
> 发布日期：2021-12-23

---

## 核心要点

- 12 月 8 日的 EMEA 线上 meetup 有 5 场分享，覆盖从「用 Grafana Cloud 免费版监控家里的植物」到 AWS 微服务监控。
- 最实用的结论来自 AWS：要在故障发生时快速定位根因，必须在构建微服务之前就左移考虑可观测性，而不是上线后补。
- GitHub Copilot 被用来写 k6 负载测试脚本：在 technical preview 阶段，它对 JavaScript 这类常见框架的补全效果最好，能补整行乃至整个函数。
- RichiH 的入门分享提醒：云原生技术热度很高，但真正支撑它们的那些基础概念容易被忽略，需要一套在云上和传统环境都成立的默认工具集。
- 下一场 EMEA meetup 定在 1 月 26 日；客座演讲时长 8–15 分钟，另加 5 分钟问答。

## 导读

这是一篇社区活动回顾，价值不在于新技术发布，而在于它能让你看到 2021 年底可观测性实践者关心什么：默认指标之外该看什么、负载测试能不能用 AI 提速、以及概念基础为何比工具清单更重要。每段都附了对应场次的要点，适合按兴趣挑选回看。如果你打算在团队内做一次可观测性分享，这几场的选题结构可以直接借用。

---

12 月 8 日，我们把 Grafana EMEA 社区聚在一起，办了又一场充满活力的 meetup。

来自 Grafana Labs 和 k6 团队的专家，以及来自不同组织的可观测性从业者，覆盖了从「左移」可观测性实践，到用 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=in-text) 监控你家里的绿植园艺等话题。

如果你错过了这次线上聚会，下面是每场分享的回顾以及场次视频。

## 播下可观测性的种子

第一位是 Grafana Labs 软件工程师 Giordano Ricci。Gio 说服了我们：监控家里的盆栽并不需要一堆线缆，也不必花很多钱。他反而向社区展示了如何用[免费的 Grafana Cloud](https://grafana.com/auth/sign-up/?pg=blog&plcmt=in-text) 套餐，为你的家庭温室搭一套监控系统。

虽然 Gio 还有很多可以继续实验的地方——比如针对不同季节微调传感器——但你可以按他给出的分步说明完成 [broadcaster](https://github.com/Elfo404/greenskeeper-broadcaster) 与 [observer](https://github.com/Elfo404/greenskeeper-observer) 的基础搭建。

## 左移可观测性

在题为「Monitoring microservices on AWS」的分享中，Amazon Web Services 高级解决方案架构师 Sara Gerion 展示了如何把数据点在 [Amazon Managed Grafana](https://aws.amazon.com/grafana/) 仪表盘中加以利用和展示，从而更好地评估微服务——以及整个系统——的健康状况。

最大的收获是什么？能够一眼看懂系统当前的行为、并快速定位宕机的根因，这要求团队左移，甚至在构建微服务之前就开始思考可观测性。

## AI + 负载测试

[OpenPayd](https://www.openpayd.com/uk) 的高级软件 QA 工程师 Yusuf Tayman 演示了 VS Code 的 [GitHub Copilot](https://copilot.github.com/) 扩展如何帮他编写负载测试。Copilot 当时处于 technical preview 阶段，对 JavaScript 这类更常用的框架效果特别好——而 [k6](https://k6.io) 正是用 JavaScript 编写场景的。

去看看 Yusaf 的 10 分钟演示吧，其中 GitHub Copilot 能建议整行代码，乃至整个函数。

## 云原生可观测性 101

Grafana Labs 社区总监、Prometheus 团队成员、OpenMetrics 创始人、CNCF TAG Observability 主席 Richard “RichiH” Hartmann，讲了这么一件事：一些近年来被炒得极热的云原生技术，其背后真正有价值的概念很容易被忽略。

在这场入门分享中，RichiH 从喧嚣中退后一步，定义了一套在云上与更传统的环境中同样好用的默认工具集。

> 💡 **译注**：为什么「默认工具集」比「最新工具集」更值得讲？因为可观测性的成本大头往往不是采集，而是长期的维护与迁移：每引入一个新后端，都要重做仪表盘、告警规则和查询语义。先定下一套在两类环境都能跑通的基线与数据模型（指标、日志、追踪各自的最小集），再谈要不要换工具，才能避免团队把精力耗在搬家上。这也是 RichiH 从「概念」而不是「产品」切入的原因。

## 来参加下一场 EMEA meetup！

我们的下一场 EMEA meetup 计划在 1 月 26 日举行。前往 Grafana Labs 的[活动页面](https://grafana.com/about/events/?pg=blog&plcmt=in-text)，了解更多关于我们即将举办的 meetup、网络研讨会、社区会议等信息。

有兴趣在我们未来的某场 meetup 上演讲吗？客座演讲者有 8 到 15 分钟的时间做展示，另有 5 分钟用于观众问答。如果你想参加未来的 Grafana meetup，请填写我们的[演讲者申请表](https://grafana-labs.typeform.com/to/VG7Zhmqp)。

## 总结

- **五场分享可归为三条主轴**：观念（左移与概念基础）、工具（Grafana Cloud / Amazon Managed Grafana）、以及新手段（GitHub Copilot 写 k6 脚本）。
- **最可迁移的一条结论是「左移」**：可观测性要在微服务设计阶段就进入，否则故障时只能靠事后猜测根因，定位时间不可控。
- **AI 辅助写测试脚本在 2021 年底已经可用，但有前提**：依赖主流语言与主流框架（JavaScript + k6），且当时 Copilot 仍是 technical preview。
- **不要把 Gio 的植物监控当噱头**：它用免费套餐走通了「传感器 → Grafana Cloud → 面板/告警」的完整链路，是最低成本的端到端练习。
- 适用边界：这是一篇活动回顾，各场次的具体实现细节需回看视频；文中没有给出代码或配置。
