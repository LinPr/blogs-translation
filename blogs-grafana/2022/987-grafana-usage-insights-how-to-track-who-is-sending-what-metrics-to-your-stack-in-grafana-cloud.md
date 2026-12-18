# Grafana 用量洞察：在 Grafana Cloud 中追踪谁向你的栈发送了哪些指标

> 原文标题：Grafana usage insights: How to track who is sending what metrics to your stack in Grafana Cloud
> 原文链接：https://grafana.com/blog/grafana-usage-insights-how-to-track-who-is-sending-what-metrics-to-your-stack-in-grafana-cloud/
> 发布日期：2022-08-12

---

## 核心要点

- Grafana Cloud 推出 usage groups（用量组）功能，在 Grafana Cloud Advanced 套餐中可用，用于把 metrics 用量归属回同一个共享 Grafana stack 内的各个组。
- 配置方式是在 `grafanacloud_usage_group/` 前缀下写一组键值：组名对应该 label selector，按 selector 统计 active series。
- 组配置生效那一刻才开始计数，此前已写入的指标**不会**被回溯归属到任何组。
- active series 的统计维度可以直接叠加：除了按 `service` 分组，再按 `environment` 分组即可同时看到 dev/prod/staging 的消耗。
- 官方给出的示例结果是：dev 环境的 metrics 消耗约为 prod 的 30%。
- 限额与数据访问都以 Grafana stack 为单位，所以栈的划分方式（全组织共享 / 按团队 / 按环境）会直接决定成本归属的粒度与隔离能力。

## 导读

这篇文章要解决的是集中式可观测性团队最常被追问的一个问题：账单上这堆 active series 到底是谁产生的？Grafana Cloud 给出的答案是 usage groups——用 label selector 把指标切成有业务含义的组，再把组的消耗反映到 Billing and Usage dashboard 上。文中有一个容易被忽略的坑：分组只对配置生效之后的指标有效，历史数据不会被回溯，所以想算清上个月的账，得先把配置好、等一个计费周期。另一个值得记住的点是，分组维度和 stack 划分方式是两件事，前者可以在一个共享栈里补出成本视角，后者则决定了限流和访问控制的作用范围。

---

我们很高兴地宣布 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中的 Grafana usage groups 功能正式发布。这项新功能在 Grafana Cloud Advanced 套餐中提供，帮助集中式可观测性团队和管理员追踪 metrics 用量，并把它归属回同一个共享 Grafana stack 内既有的各个组。

归根结底，Grafana usage groups 有助于治理与成本控制。本文将演示如何在 Grafana Cloud 中把 metrics 归属到不同团队。

## 如何组织和部署 Grafana stack

在真实环境中，我们看到用户以几种方式[维护自己的 Grafana stack](https://grafana.com/docs/grafana-cloud/fundamentals/cloud-portal/?pg=blog&plcmt=body-txt#your-grafana-cloud-stack)：

- **全组织共用一个 Grafana stack：** 很多客户把所有团队的指标都放进同一个托管 metrics 实例。这种做法的好处是透明和简单——默认情况下每个用户都能访问全部数据。
- **每个团队一个 Grafana stack：** 一些管理员按团队、部门或业务单元分别部署 stack。这样管理员可以向对应团队做成本分摊（chargeback）或追踪归属用量。它把管理成本的责任交回给这些团队，让它们能独立、自主地管理自己的开销。
- **每个环境一个 Grafana stack：** 一些管理员按环境分别建栈，比如 development、staging 和 production。把用量归属到环境，有助于财务团队正确划分直接成本与间接成本。

此外，在组织内部规划和部署 Grafana stack 之前，还有几个因素需要考虑：

- **限额是按 Grafana stack 配置的。** 如果某个团队或环境的用量突增并触到上限，其他 stack 不会受影响。
- **数据访问。** 默认情况下，当你新建一个 Grafana Cloud stack 时，托管 metrics 后端里的数据是通过托管 Grafana 实例访问的，因为该后端在那里已经被配置成数据源。如果你想把团队限制为只能看自己的数据，这很方便；但如果你希望团队之间能互相查看数据（例如在一个中心化共享的托管 Grafana 实例上），管理员就需要为每个 metrics 后端手动添加数据源。

不管你偏好哪种做法，上述所有 stack 模型都能从 usage groups 中受益。

下图对比了三种 stack 划分方式，以及 usage groups 在其中扮演的角色：

![三种常见的 Grafana stack 划分：全组织共享一个栈追求透明与简单，按团队分栈便于成本分摊，按环境分栈便于财务划分直接与间接成本。usage groups 在任一模型里都能在栈内部再切出成本视角，但它不改变限额与数据访问的边界——那两项仍以 stack 为单位。](/images/posts/grafana/987-grafana-usage-insights-how-to-track-who-is-sending-what-metrics-to-your-stack-in-grafana-cloud/01-stack-models.svg)

## Grafana Cloud 中的 Grafana 用量洞察

无论你用的是多个 stack 还是一个 stack，实施 **usage groups** 多半都会有收益。usage groups 提供了额外的分析维度，帮助你更好地理解自己的 metrics 用量。

来看一个例子。我们先分析不同 service 的 metrics 用量，从配置 usage groups 开始，基于 `service` 这个 label 建立若干独立的组。

```
'grafanacloud_usage_group/service_ambassador': '{service=ambassador}'
'grafanacloud_usage_group/service_consul': '{service=consul}'
'grafanacloud_usage_group/service_ingress-ambassador': '{service=ingress-ambassador}'
'grafanacloud_usage_group/service_ingress-nginx': '{service=ingress-nginx}'
```

配置条目被组织成一个 map：键是期望的组名（带 `grafanacloud_usage_group` 前缀），值是一个 label [selector](https://pkg.go.dev/github.com/prometheus/alertmanager@v0.24.0/pkg/labels#ParseMatchers)，用于统计 active series。

在测试账号上添加这段配置后，我们的 usage groups 会出现在 **Billing and Usage** dashboard 的 **Metrics Instance Usage Group Stats** 一行下面。

再仔细看，可以确认这个例子里用量最大的 service 是 ingress-nginx。要进一步下钻了解这些用量是怎么累积起来的，可以去看 [cardinality dashboard](https://grafana.com/blog/2022/02/28/how-to-manage-cardinality-with-out-of-the-box-dashboards-in-grafana-cloud/?pg=blog&plcmt=body-txt)。

注意：每个 usage group 的 active series 计数只从该 usage group 配置生效的那一刻起可用。在此前写入的指标不会被回溯分析，也不会被归属到任何 usage group。

接下来，我们引入另一个统计 active series 的维度。我们的数据来自多个环境（dev、prod、staging）。假设我们的工程副总裁或云财务团队想了解我们在 dev 环境上花了多少钱，并决定是否应该让那里的 metrics 更高效一些。

为此，我们把 usage groups 配置改成下面这样：

```
'grafanacloud_usage_group/service_ambassador': '{service=ambassador}'
'grafanacloud_usage_group/service_consul': '{service=consul}'
'grafanacloud_usage_group/service_ingress-ambassador': '{service=ingress-ambassador}'
'grafanacloud_usage_group/service_ingress-nginx': '{service=ingress-nginx}'
...
#nothing changed until here
'grafanacloud_usage_group/environment_dev': '{environment=dev}'
'grafanacloud_usage_group/environment_prod': '{environment=prod}'
'grafanacloud_usage_group/environment_staging': '{environment=staging}'
```

改完之后，每个环境的 metrics 用量也会出现在同一个 panel 上。

应用新配置后我们看到，dev 约占 prod metrics 消耗的 30%。

> 💡 **译注**：为什么 usage groups 要用 label selector 而不是让用户直接指定「哪台机器属于哪个组」？因为 Grafana Cloud 的托管 metrics 后端（由 Grafana Mimir 驱动）本身就用 label 来索引所有 series，selector 是这套体系里唯一「零额外采集成本」的切分手段——它只是在查询/统计时对已有 series 做过滤与分组，不需要在写入侧打新标签，也不需要运维去维护一张机器归属清单。代价是分组的准确性完全取决于标签纪律：如果 `environment` 标签在部分采集配置里漏打或取值不统一（`prod` 与 `production` 混用），这组统计就会静默漏算，而账单不会提醒你。

## 进一步了解 Grafana Cloud 中的 usage groups

我们很高兴展示 Grafana Cloud Advanced 中的 usage groups 功能，为你提供一种新方式，根据对团队或公司最合理的划分来搭建和维护 Grafana stack。

如果你有兴趣为自己的 Grafana stack 配置 usage groups 并分享反馈，或者想进一步了解 Grafana Cloud Advanced，请联系[客户支持](https://grafana.com/contact?about=grafana-cloud&topic=volume-pricing&value=volume%2Bbased%2Bpricing%2Binquiry&pg=grafana-usage-insights-how-to-track-who-is-sending-what-metrics-to-your-stack-in-grafana-cloud&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 与 dashboard 最省事的方式。我们提供慷慨的永久免费层，以及适配各种使用场景的套餐。[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **usage groups 解决的是「归属」而非「限流」**：它把 active series 按 label selector 切组并统计，用于治理与成本分摊；限额仍然按 stack 配置，两者不在同一层。
- **不可能回溯**：计数只从配置生效时刻开始，历史用量无法事后归组。想让某个季度的账可解释，必须在季度开始前就把 selector 定义好。
- **维度可以叠加**：先按 `service` 分组看谁最贵，再按 `environment` 分组看哪个环境最贵，两组配置可以并存，同一 panel 上并列呈现。官方示例里 dev 约为 prod 的 30%。
- **分组准确度取决于标签纪律**：selector 只是对已有 series 做过滤，标签缺失或取值不统一会导致静默漏算，因此分组上线前应先检查标签覆盖率。
- **栈的划分方式决定成本粒度**：全组织共享栈靠 usage groups 补成本视角；按团队/环境分栈则天然具备归属能力，还能顺带获得限流隔离。选哪种取决于你想要的是「透明优先」还是「隔离优先」。
