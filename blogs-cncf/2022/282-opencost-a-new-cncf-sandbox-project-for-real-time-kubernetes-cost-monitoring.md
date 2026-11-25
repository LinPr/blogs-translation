# OpenCost：面向实时 Kubernetes 成本监控的新 CNCF 沙箱项目

> 原文标题：OpenCost: A new CNCF Sandbox Project for real-time Kubernetes cost monitoring
> 原文链接：https://www.cncf.io/blog/2022/12/06/opencost-a-new-cncf-sandbox-project-for-real-time-kubernetes-cost-monitoring/
> 发布日期：2022-12-06
> 原文作者：Matt Ray（Kubecost 高级技术成功经理）

---

## 核心要点

- OpenCost 已进入 CNCF 沙箱，目标是把 Kubernetes 与云成本监控做成所有人可用的开源标准和项目，而不只是某家厂商的功能。
- 它提供一份厂商中立的[规范](https://github.com/opencost/opencost/blob/develop/spec/opencost-specv01.md)，用于在 Kubernetes 环境中实现成本监控；目前支持 GCP、AWS、Azure 与本地环境，后续计划覆盖更多云厂商。
- 规范最初由 Kubecost 开发，Adobe、AWS、Google、Mindcurv、New Relic、Red Hat 等组织共同参与定义了这家厂商中立方案的要求与预期。
- 能力范围：按不同聚合维度跟踪工作负载分摊成本的时间趋势，并把底层云资产拆到节点、persistent volume、load balancer 三个粒度；全部通过 API、CLI 与 Web 界面暴露。
- 已被 Kubecost、Amazon EKS（与 Kubecost 合作）、Prometheus、Vantage 等方案采纳或集成。
- 社区入口：CNCF Slack 的 `#opencost` 频道、OpenCost 邮件列表与社区日历；API 与安装文档正在改进中。

## 导读

Kubernetes 的成本之所以难管，是因为账单按云资源结算，而资源由调度器决定归属——中间隔着一层没人显式表达过的映射。OpenCost 想做的就是把「谁花了多少钱」变成一份公开、厂商中立的规范，而它刚被 CNCF 接纳为沙箱项目。这篇文章是项目方的公告，篇幅很短，但点出了三件关键事：规范由多家公司共同定义、支持哪些环境、以及生态里谁已经在用。对正在被 K8s 账单困扰的团队，这是一个值得先了解再决定是否自建的选项。

---

随着越来越多的团队扩大 Kubernetes 部署规模，更好地理解和管理相关基础设施开销变得越来越重要。[OpenCost](https://opencost.io) 现在是一个 [CNCF 沙箱项目](https://www.cncf.io/projects/opencost/)，它正以开源标准和开源项目的形式，把 Kubernetes 与云成本监控带给所有人。许多使用 Kubernetes 的团队至今仍没有成本监控能力，不知道自己花了多少钱，更不知道这些钱花在了哪里。成本监控是理解 Kubernetes 开销、并最终提升基础设施效率这条路上的第一步。

OpenCost 提供了一份厂商中立的[规范](https://github.com/opencost/opencost/blob/develop/spec/opencost-specv01.md)，用于在 Kubernetes 环境中实现成本监控。目前它支持 GCP、AWS、Azure 以及本地环境，预计还会支持更多云厂商。该规范最初由 Kubecost 开发，Adobe、Amazon Web Services、Google、Mindcurv、New Relic、Red Hat 等众多组织共同参与，描述了在 Kubernetes 环境中实现 OpenCost 监控所需的厂商中立要求与预期。

你可以通过我们的 [GitHub 仓库](https://github.com/opencost/opencost) 开始使用 OpenCost。这款开源成本监控工具的采用正在快速扩大。借助 OpenCost，你可以跨不同聚合维度，跟踪 Kubernetes 工作负载分摊成本随时间变化的效率。OpenCost 还允许你度量 Kubernetes 部署所依赖的云资产成本，并按节点、persistent volume、load balancer 等概念拆解。所有这些都可以通过 API、CLI 以及 Web 界面获得。

下图是这条成本归属链路的形状：

{{< figure src="/images/posts/cncf/282-opencost-a-new-cncf-sandbox-project-for-real-time-kubernetes-cost-monitoring/01-attribution.svg"
    caption="OpenCost 的成本归属链路：把云资产账单按节点、persistent volume、load balancer 拆解，再结合 Kubernetes 侧的实际用量分摊到工作负载，同一套成本模型通过 API、CLI 与 Web 界面三种方式对外提供。" >}}

> 💡 **译注**：为什么「厂商中立的规范」这件事比工具本身更值得关注？Kubernetes 的成本归属本质上是一次分摊计算：云账单是资源粒度的（VM、磁盘、LB），而使用者关心的是工作负载、namespace、团队粒度的数字，两者之间那层映射从来没人标准化过。没有标准时，每家用不同的算法得出不同结论，同一笔账在财务、平台团队和业务方那里对不上，讨论就只能停在「谁的数字对」。把规范公开，等于先把「怎么算」这件事定下来——工具可以换，算法口径不能各说各话。这也是它必须先由多家公司共同定义、再交给基金会托管的现实原因。

OpenCost 让把开源 Kubernetes 成本监控引入你的应用与基础设施变得容易，而且它已经在被越来越多的方案采纳和集成：

- [Kubecost](https://www.kubecost.com/)
- [Amazon Elastic Kubernetes Service (Kubecost)](https://aws.amazon.com/blogs/containers/aws-and-kubecost-collaborate-to-deliver-cost-monitoring-for-eks-customers/)
- [Prometheus](https://www.opencost.io/docs/integrations/prometheus)
- [Vantage](https://www.vantage.sh/blog/vantage-launches-opencost-kubernetes-monitoring-support)

欢迎加入 [CNCF Slack](https://slack.cncf.io/) 的 `#opencost` 频道、订阅 [OpenCost 邮件列表](https://groups.google.com/g/opencost-community)，或者把 [OpenCost 社区日历](https://calendar.google.com/calendar/embed?src=c_c0f7q56e5eeod3j89bb320fvjg%40group.calendar.google.com&ctz=America%2FLos_Angeles) 加进自己的日程，来参加我们的工作组会议。API 与安装文档的改进都在进行中，欢迎反馈。规范与代码现在就可以在 <https://github.com/opencost> 获取。期待与你、与更广泛的 CNCF 社区一起合作！

## 总结

- **定位是标准而非产品**：OpenCost 交付的核心是 `opencost-spec` 这份规范，代码是规范的参考实现；这意味着你可以换实现，但成本口径不必重谈。
- **覆盖范围先解决「看得见」**：按工作负载、namespace 等维度看分摊成本的趋势，再把底层资产拆成节点、PV、LB——这正是从「账单总额」走到「谁该为哪一部分负责」所需的最小闭环。
- **接入方式有三种形态**：API 便于接入自己的平台与财务系统，CLI 适合排查单个工作负载，Web 界面适合非工程角色查看；三者共用同一套成本模型。
- **沙箱阶段意味着接口还会动**：文档中明确 API 与安装文档仍在改进，早期采用者应当把版本与 schema 变化纳入自己的维护成本。
- **它不替代云厂商的账单**：OpenCost 输出的是基于公开定价与用量的估算与分摊，用于优化决策；与云厂商最终账单对账时，折扣、预留实例、spot 等因素仍需单独校准。
