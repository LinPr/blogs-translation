# Grafana Labs 如何用 Grafana dashboard 释放招聘数据的价值

> 原文标题：How Grafana Labs unlocks the power of recruitment data with Grafana dashboards
> 原文链接：https://grafana.com/blog/how-grafana-labs-unlocks-the-power-of-recruitment-data-with-grafana-dashboards/
> 发布日期：2023-01-19

---

## 核心要点

- Grafana Labs 的招聘数据原本散落在手工表格、Greenhouse 和 BigQuery 三处，无法形成全局视图，也无法据此做决策。
- 团队用 Fivetran 把 Greenhouse 数据抽到新的、带权限隔离的 BigQuery 数据集，再用 dbt 与 Prefect 做加工，最后通过 Grafana BigQuery 插件可视化。
- 项目从 2022 年 6 月启动，7 月中完成初版，秋季迭代业务逻辑，12 月在全公司上线，整体耗时约几个月。
- 当前公司规模 850 人、分布在 40 多个国家，招聘团队 15 人，dashboard 同时服务招聘团队与所有用人经理。
- 下一步计划引入机器学习做申请量与入职量预测，并把 dashboard 框架开源，供其他招聘团队复用。

## 导读

这是一篇少见的「非运维场景」Grafana 用法记录：把招聘流程当成一条数据管道来观测。文章重点不在图表怎么画，而在数据怎么被安全地归集、建模，以及当 stakeholders 从 15 人扩到全公司时，如何避免每个问题都变成一次人工取数。如果你正在为业务部门搭内部数据看板，这篇的流程与权限处理部分值得直接照搬。

---

作为 Grafana Labs 的招聘团队，我们过去一直很难拿到招聘数据的全景视图。我们有很多信息源，但很难把它们汇总起来看大局，也就难以识别那些能帮我们在高度竞争的市场里招到合适人才的趋势与模式。

我们还希望能自定义数据可视化，把注意力放在对自己最重要的指标上，比如每位招聘专员的入职人数、招到一名候选人所需的时间，以及不同职级和部门的 offer 接受率。

为了解决这些问题，我们最近决定在 Grafana Labs 内部做一个招聘数据 dashboard。还有什么比用 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 更合适的工具呢？本文会深入讲我们做了什么、它如何帮助我们做出更明智的决策并提升招聘流程的效率。由于我们最终计划把 dashboard 框架开源，也希望其他组织能借这些信息改进自己的招聘工作。

## 激进的招聘目标与有价值的招聘洞察

在着手构建招聘数据 dashboard 时，我们需要解决多个挑战。首先，我们的招聘目标很有野心——Grafana Labs 目前有 850 名员工[并且还在增长](https://grafana.com/about/careers/open-positions/?pg=blog&plcmt=body-txt)，分布在 40 多个国家——这要求我们的招聘工作必须高效且有效。同时我们还要服务一支快速扩张到 15 人的 talent 团队，以及业务侧所有会用这个 dashboard 做数据驱动决策的用人经理。我们需要一种方式，让所有利益相关者都能快速、轻松地拿到这些信息。

我们想要一个能提供招聘流程洞察的工具。尽管我们积累了所有这些有价值的招聘数据，但由于它们分散在多个来源——手工跟踪表、SaaS 平台 [Greenhouse Recruiting](https://www.greenhouse.com/recruiting)，以及存在 Google BigQuery 里的内部数据——我们缺乏一个综合视图。这负面影响到了我们的工作，因为我们既无法做数据驱动决策，也无法优化招聘流程。

最后，我们希望把这个 dashboard 设计成一个开源框架，让其他外部 talent 团队也能用它可视化来自 Greenhouse 的数据，并做出更明智的决策。

下图示意这条数据链路：源系统到安全数据集，再到建模与可视化。

![招聘数据链路：Greenhouse 经 Fivetran 抽取到权限隔离的 BigQuery 数据集，再由 dbt 与 Prefect 加工建模，最终由 Grafana BigQuery 插件读取并渲染 dashboard。](/images/posts/grafana/1099-how-grafana-labs-unlocks-the-power-of-recruitment-data-with-grafana-dashboards/01-data-pipeline.svg)

## 为更好的招聘设计 Grafana dashboard

为了构建招聘数据 dashboard，我们遵循了一个包含若干关键步骤的明确流程。首先，我们制定了一份项目计划，界定项目范围与想要达成的关键成功指标。这包括拉入关键利益相关者与领域专家参与计划，确保 dashboard 满足招聘团队的需求。

我们与 Grafana Labs 的数据分析团队和 IT 团队紧密合作，打造出一个强大、易用的 dashboard，它整合了多种工具与技术。他们专注于构建用于取数的自定义查询，我们则负责定义查询背后的业务逻辑。

我们的主要数据来源是申请人跟踪系统 Greenhouse，我们用它跟踪和管理所有招聘数据。我们还用 BigQuery 作为数据存储，把来自 Greenhouse 和其他来源的数据汇总进去。

由于涉及个人身份信息（PII），我们需要确保数据在存储中是安全的。为解决这一点，数据分析团队和 IT 团队新建了一个 BigQuery 数据集，配置了相应的安全协议与权限，确保只有获授权的用户才能访问。我们用 Fivetran 把数据从 Greenhouse 抽取到这个新的、受保护的 BigQuery 数据集。随后我们通过 dbt 和 Prefect 构建的标准数据管道对数据做富化与转换。

一旦数据被安全地存放并建模完成，我们就用 [Grafana BigQuery 插件](https://grafana.com/grafana/plugins/grafana-bigquery-datasource/?pg=blog&plcmt=body-txt)开始在 Grafana dashboard 中可视化数据。这让我们能够编写自定义查询、构建交互式可视化，从而更清楚地理解招聘数据。查询设置好之后，Grafana 让创建交互式可视化和搭建 dashboard 变得很简单。

> 💡 **译注**：为什么 PII 要单独建一个 BigQuery 数据集，而不是在原数据集上加个视图？因为访问控制的边界在数据集这一层最可靠——Grafana、dbt、Fivetran 这些下游工具拿到的凭据只需要能读这一个数据集，泄露风险被限制在最小范围；而视图继承的是底层表的权限，边界会随底层表变化而漂移。

## 开源 dashboard 与未来改进

总的来说，把 dashboard 搭起来花了几个月时间。我们去年 6 月启动，7 月中完成了初版。整个秋季我们迭代业务逻辑与可视化，以贴合需求。12 月，我们在全公司范围上线了这些 dashboard。

今天，我们从申请人跟踪系统（Greenhouse）和数据存储（BigQuery）取数，用 Grafana 做交互式可视化。我们跟踪入职人数、申请人数、内推等关键指标，并观察它们随时间的变化。这帮助我们做出更明智的决策，提升招聘流程效率。

例如，我们最近用这些 dashboard 按入职者的来源和地点做数据关联，然后观察趋势，找出如何为 GTM 部门推动特定地点的招聘。我们还看到了一些正向影响：在面向 talent 与 people 团队举办了一期关于薪资谈判与异议处理的新工作坊之后，我们用 dashboard 监控了 offer 接受率的变化。

展望未来，我们计划扩展并改进这个 dashboard。我们尤其有兴趣应用机器学习和人工智能技术来分析数据，做出更准确的预测。例如，我们想用 dashboard 预测申请量和入职率，从而识别招聘流程中的潜在瓶颈或机会点。

我们还计划把岗位规划 scorecard 纳入 dashboard，帮助我们理解对成功最重要的那些指标。这需要与利益相关者和领域专家一起定义合适的指标，并开发能长期跟踪它们的自定义查询。

最后，我们计划开源这个 dashboard，让面临类似挑战的其他团队可以把它当作构建自己数据看板的起点。通过把我们的工作与经验分享给社区，我们希望帮助其他人从我们对招聘流程所做的洞察和改进中受益。

*想了解更多关于 [Grafana Labs 团队](https://grafana.com/about/team/?pg=blog&plcmt=body-txt)与我们 [remote-first 文化](https://grafana.com/categories/culture/?pg=blog&plcmt=body-txt)的信息，请访问我们的[招聘页面](https://grafana.com/about/careers/?pg=blog&plcmt=body-txt)，了解如何成为一名正式的 Grafanista。*

---

## 总结

- **「数据散落」比「没有数据」更麻烦。** 三个来源各有一套口径时，讨论会退化成对口径的争论，dashboard 的第一个价值是把口径固定下来。
- **业务逻辑与查询实现要分层负责。** 招聘团队定义业务逻辑，数据团队写查询，这样指标含义变化时不需要重写 SQL 的所有细节。
- **PII 的边界要画在存储层。** 新建独立数据集比在共享数据集上加视图更可控，下游工具的凭据权限可以收到最窄。
- **上线节奏值得参考。** 1 个月出初版、3 个月迭代、第 6 个月全公司推广——先跑通再求全，比一次做完美更可行。
- **开源前先把内部跑顺。** 计划开源框架的前提是这套东西在自己的流程里已被验证过，否则只是把一次性脚本包装成产品。
- 一句话：招聘 dashboard 的本质是把「凭感觉招人」换成「凭数据校准流程」。
