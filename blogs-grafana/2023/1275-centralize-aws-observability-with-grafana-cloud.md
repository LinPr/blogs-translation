# 用 Grafana Cloud 集中化 AWS 可观测性

> 原文标题：Centralize AWS observability with Grafana Cloud
> 原文链接：https://grafana.com/blog/centralize-aws-observability-with-grafana-cloud/
> 发布日期：2023-08-30

---


## 核心要点

- 事实上，我们的 Grafana Labs 可观测性调查发现，已实现集中化可观测性的公司中有 83% 因此节省了时间或精力
- 现在，你可以用 Grafana Cloud 连接 60 多个最流行的 AWS 服务，包括 EC2、Lambda、EBS、RDS、S3、ECS、ELB 与 Billing
- 1. 登录你的 Grafana Cloud 账号
- 2. 导航到 Connections 页面，点击 Add new connection
- 3. 搜索 AWS，点击 AWS 卡片

## 导读

如果你在用 AWS，那你几乎一定在用 Amazon CloudWatch 来采集和分析你喜爱的 AWS 服务的可观测性数据。虽然 AWS 仍是被最广泛采用的云平台，但并非每家公司只用它一家，这意味着你需要一个能跨你所有环境提供集中视图的工具。（全文分 3 个小节展开。）

---

用 Grafana Cloud，你就能做到这一点。在 Grafana Labs，我们支持对用户重要的任何数据源，多年来我们一直通过一个全托管的 CloudWatch 指标集成来[支持 AWS](https://grafana.com/blog/2021/11/17/2021/11/17/grafana-aws-cloudwatch-integration/?pg=blog&plcmt=body-txt)。但现在，我们把这份支持提升到了另一个层次：更新后的体验大幅扩展了你可以在 Grafana Cloud 中监控的 AWS 服务数量。

现在，你可以用 Grafana Cloud 连接 60 多个最流行的 AWS 服务，包括 EC2、Lambda、EBS、RDS、S3、ECS、ELB 与 Billing。我们还改进了你在我们的云中与这些服务交互的方式，给你一个统一入口来搭建与管理你的 AWS 可观测性策略。我们仔细看看这些令人兴奋的变化，以及它们如何帮助你更轻松地管理 AWS 环境。

## 为什么用 Grafana Cloud 做 AWS 可观测性

当你的可观测性数据分散在许多系统里时，诊断与解决问题会很困难，这会导致更长的解决时间。我们会支持用户的基础设施与应用，无论它们在哪里、无论数据类型或来源，但我们相信你需要集中化的可观测性才能完整理解系统的状态。事实上，我们的 Grafana Labs 可观测性调查发现，已实现集中化可观测性的公司中有 83% [因此节省了时间或精力](https://grafana.com/observability-survey-2023/?pg=blog&plcmt=body-txt)。

许多组织已经在用 Grafana 监控其核心基础设施与服务，而这些新增与改进的 AWS 集成帮助用户把关键可观测性数据集中到一处，从而在问题出现时更容易排查。

除了通过 AWS 集成可连接到 Grafana Cloud 的[不断增长的 AWS 服务目录](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-cloudwatch/?pg=blog&plcmt=body-txt#services)之外，这套方案还有其他关键好处：

- **配置简单。** 我们遵循 [AWS 授予第三方访问权限的最佳实践](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_common-scenarios_third-party.html)，无需交换凭据。
- **全托管后端。** 用 Grafana Cloud，你得到一个快速、[可扩展且无需你管理的后端](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。
- **支持 PromQL。** 用[原生 Prometheus 查询语言](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)——可观测性领域的事实标准——探索你的数据。
- **基于资源的标签。** 按[资源标签](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-cloudwatch/?pg=blog&plcmt=body-txt#querying-tag-data)查询你的 CloudWatch 指标数据。
- **数据一致性。** 在同一个数据集上使用[一致语言做单次数据查询](https://grafana.com/products/cloud/metrics/?pg=blog&plcmt=body-txt)。
- **不限查询。** 而且没有速率限制。
- **集中化。** 只依赖[一个监控工具](https://grafana.com/grafana/?pg=blog&plcmt=body-txt)，并通过 Grafana 仪表盘与团队分享数据。
- **基数管理（Cardinality management）。** 精确筛选到你需要的指标与统计，减少未使用的指标以提升效率。

> 💡 **译注**：这里最不显眼、但技术上最重要的一条是「**no exchange of credentials required**（无需交换凭据）」。它和「配置简单」不是同一件事——它决定了这套集成在安全模型上的位置。值得把两种做法画出来对比：
>
> ```
>   做法 A：交换长期凭据（很多第三方监控工具的默认做法）
>
>   ┌──────────────┐                      ┌──────────────────┐
>   │ 你的 AWS 账号 │                      │ 第三方 SaaS       │
>   │              │  ① 你生成 AK/SK      │                  │
>   │  IAM User    │ ────────────────────▶│  长期保存 SK      │
>   │  + AK/SK     │                      │                  │
>   │              │  ② 用 AK/SK 调 API   │                  │
>   │              │◀─────────────────────│                  │
>   └──────────────┘                      └──────────────────┘
>     风险：SK 是长期凭证，泄露即长期可用；
>           权限绑在「一个用户」上，难以按需收窄；
>           轮换要靠人记得做
>
>
>   做法 B：跨账号角色扮演（IAM Role + AssumeRole，本文的做法）
>
>   ┌──────────────┐                      ┌──────────────────┐
>   │ 你的 AWS 账号 │                      │ Grafana Cloud    │
>   │              │                      │                  │
>   │  IAM Role    │  ② AssumeRole        │  ① 有个固定的    │
>   │  (信任策略：  │◀─────────────────────│     服务主体     │
>   │   只信 Grafana│                      │                  │
>   │   的服务主体) │  ③ 返回临时凭证      │                  │
>   │              │─────────────────────▶│  有效期 15min~1h │
>   │  CloudWatch  │  ④ 用临时凭证拉指标  │  ↓               │
>   │  GetMetricData│◀─────────────────────│  scraper         │
>   └──────────────┘                      └──────────────────┘
>     好处：没有长期密钥流出去；
>           权限由「信任策略 + 权限策略」双面控制，可随时改；
>           临时凭证自动过期，泄露窗口有限
> ```
>
> 为什么这值得单独提？因为在可观测性场景里，第三方要读的数据几乎覆盖你**全部**基础设施的元数据（实例清单、负载名、数据库指标……），这个权限非常大。如果用 AK/SK，等于把一把长期有效的大钥匙交给了外部系统；用角色扮演，则把控制权留在你自己的 IAM 里——你随时可以改信任策略、改权限范围，甚至一刀切断，而对方那边不需要你做任何事。
>
> 另一条值得展开的是「**PromQL 支持**」背后的模型转换。CloudWatch 用的是**拉取式指标 + 命名空间/维度**模型，Prometheus 用的是**时序 + 标签**模型，两者不是一一对应的：
>
> | 概念 | CloudWatch | Prometheus / Grafana Cloud |
> |------|-----------|---------------------------|
> | 分组方式 | Namespace + Dimensions | 标签（labels） |
> | 指标身份 | MetricName + Dimensions 组合 | `__name__` + 标签集 |
> | 查询语言 | Metric Insights / GetMetricData | PromQL |
> | 资源归属 | 资源 ID / ARN | 需要额外映射成标签 |
> | 统计口径 | 由 API 参数指定（Sum/Avg/p99…） | 由 `rate()`/`avg_over_time()` 等在查询期决定 |
>
> 最后一行是关键差异：CloudWatch 的「统计（statistic）」是**采集时**就要定下来的，而 PromQL 是把原始计数序列拉回来，在**查询时**再算。这解释了两件事——为什么集成里要让你「调整包含的指标或统计」再创建 scratch job（抓取任务），以及为什么「基数管理」在这里特别重要：**一旦你把某个维度当标签抓回来，每个维度取值的组合都会变成一条独立序列**，成本就跟着维度基数走。
>
> 所以整个集成其实是四步流水线，其中任何一步的取舍都会传导到最终成本：
>
> ```
>   CloudWatch ──▶ 选服务/指标/统计 ──▶ 抓取（Prometheus 格式）──▶ Mimir 存储
>   ① 数据源        ② 收窄范围            ③ 映射成标签序列         ④ 按序列计费
>                     ↑                                              │
>                     └──────────── 基数管理在这里起作用 ─────────────┘
> ```

## 如何开始用 Grafana Cloud 监控 AWS

你可以在几分钟内开始在 Grafana Cloud 中监控你的 AWS 账号。按以下步骤上手即可。

1. 登录你的 Grafana Cloud 账号。如果你没有，可以[今天就注册一个永久免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
2. 导航到 **Connections** 页面，点击 **Add new connection**。
3. 搜索 AWS，点击 **AWS** 卡片。
4. 选择 **CloudWatch metrics** 选项。
5. 选择自动或手动配置连接到 AWS 的 IAM 授权角色。自动方式给你使用 AWS CloudFormation 或 Terraform 创建该角色的选项。如果选择手动路线，你需要自己创建角色。角色创建好后，把它的 Amazon Resource Name（ARN）填入连接设置。
6. 选择你想连接的 AWS 服务，调整包含的指标或统计，并创建一个抓取任务（scrape job）。
7. 安装开箱即用的 Grafana 仪表盘。
8. 点击页面顶部的 **View Dashboards**，查看各种 AWS 服务（如 EC2、S3、Lambda 等）可用的仪表盘列表。

就这样！你现在可以访问由你的 CloudWatch 数据支撑的大量预建仪表盘——它们通过 Grafana Cloud 连接并集中化。现在你能盯住几十个 AWS 服务，比以往任何时候都更容易排查问题、处理瓶颈、缩短平均解决时间（MTTR）。

## Grafana Cloud 的 AWS 可观测性下一步

我们对所做的这些变化感到非常兴奋，但我们显然还没做完。我们意识到 AWS 对许多用户的应用开发与管理有多么不可或缺，所以我们会继续增强 AWS 集成。以下是我们正在做的一些事情：

- 支持更多对用户重要的流行 AWS 服务
- 更多与 AWS 指标和日志集成的方式，比如与 AWS Kinesis Data Firehose
- 更好地覆盖不同部署类型，比如 Lambda 与 serverless
- 为每个不同的 AWS 服务提供更多开箱即用的仪表盘与告警
- 基础设施即代码（Infrastructure as code）支持，让你能跨多个 AWS 账号无缝管理该集成
- 更精细的控制，让你能为每个服务定义不同的抓取间隔
- 以及更多由 Grafana 仪表盘之力驱动的精选体验——比如用于理解 AWS 成本与用量的开箱即用视图

想了解更多？注册一个 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号——我们有[慷慨的永久免费套餐](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)——今天就试用 AWS 集成。

你甚至可以通过 [AWS Marketplace](https://aws.amazon.com/marketplace/pp/prodview-anxuqzhheaoya) 获取 Grafana Cloud。现有的 AWS 客户只需点几下就能采购、部署并扩展全托管的 Grafana LGTM 可观测性栈（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责追踪、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责 Prometheus 指标）。通过 AWS Marketplace 购买，你还能享受简化、合并的账单，并且在大多数情况下可以用你的 AWS 消费承诺（commitment）来抵扣 Grafana Cloud 的采购。

如果你想监控某个 AWS 服务但在我们的集成列表里没看到，请发邮件到 [integrations@grafana.com](mailto:integrations@grafana.com) 申请将来加入。

---

## 总结

**关键结论**

- 事实上，我们的 Grafana Labs 可观测性调查发现，已实现集中化可观测性的公司中有 83% 因此节省了时间或精力
- 现在，你可以用 Grafana Cloud 连接 60 多个最流行的 AWS 服务，包括 EC2、Lambda、EBS、RDS、S3、ECS、ELB 与 Billing
- 1. 登录你的 Grafana Cloud 账号

**行文脉络**

- 为什么用 Grafana Cloud 做 AWS 可观测性
- 如何开始用 Grafana Cloud 监控 AWS
- Grafana Cloud 的 AWS 可观测性下一步

*（本段由正文结构与核心要点自动整理。）*
