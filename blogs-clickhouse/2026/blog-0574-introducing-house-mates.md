# 正式发布 House Mates：ClickHouse 合作伙伴社区与计划

> 原文标题：Introducing House Mates: the ClickHouse partner community and program
> 原文链接：https://clickhouse.com/blog/introducing-house-mates
> 发布日期：2026-07-28
> 原文作者：Abhinav Mehla

---

## 核心要点

- House Mates 是 ClickHouse 的合作伙伴社区与计划，首批已汇聚 **60 多家** ISV、服务、咨询与分销伙伴。
- 首批成员包含 **25 家以上 ISV**（dbt Labs、Fivetran、Confluent、Grafana Labs、Sigma、Temporal 等）提供可上生产的验证过的集成，以及 **35 家以上**咨询与服务伙伴，全部通过 ClickHouse Academy 培训认证。
- 计划分 **Ignite、Accelerate、Prime 三档**，客户由此得到验证过的集成、区域内认证专家，以及通过偏好的渠道与市场采购的路径；伙伴则得到联合 GTM、赋能与联合创新机会。
- 动因是规模问题：ClickHouse Cloud 四年做到 4000 多家客户，生态里已有 **200 多个集成**，而此前没有结构化的方式去管理和支持它们。
- 计划与社区是两件事：计划提供层级、权益、赋能路径等结构，社区负责让伙伴之间也能协作，而不只是各自对接 ClickHouse。

## 导读

六个月前一家拉美金融科技公司来问：能否在当地找个系统集成商帮他们用 ClickHouse 搭实时分析平台。技术没问题，问题是当地没有可信的服务伙伴。这篇公告给出的答案就是 House Mates：把预构建的 ISV 集成、实施专家和分销网络收进一个有层级、有认证、有激励的统一计划。文章讲清了三件事——为什么非做计划不可、三档伙伴各自的定位、以及客户能直接拿到什么。

---

六个月前，一家总部在拉美的金融科技公司找到我们。他们想找一家区域系统集成商，帮忙在 ClickHouse 上搭建实时分析平台。他们需要有人协助数据管道，并帮忙把 ClickHouse 接入整套工具链。当时我没办法给他们答案。不是因为技术不成熟，而是因为我们在那个区域没有可信的服务伙伴能帮他们落地。今天我可以很有把握地说，我们已经有 60 多家服务、咨询、分销和 ISV 伙伴组成的健壮生态，可以帮客户在 ClickHouse 上构建。

我很高兴地宣布 **House Mates：ClickHouse 合作伙伴社区与计划**，它把预构建的 ISV 集成、实施专业能力和不断扩大的分销网络汇聚到一起。它的设计目标是帮客户用 ClickHouse 走得更快，同时给伙伴一条更清晰的路径，与我们一起构建、销售和支持解决方案。

House Mates 的首批成员包括 60 多家伙伴：

**25 家以上 ISV 伙伴**，包括 dbt Labs、Fivetran、Temporal、Grafana Labs、Confluent、Sigma 等，正与 ClickHouse 团队一起交付经过验证、可直接上生产的集成。

以及**35 家以上咨询、服务与渠道伙伴**，包括 TigerData、DoIT、Ciklum、SDG、Megazone、ShellKode 等，随时帮你构建并扩展。House Mates 中每一家服务与咨询伙伴都通过 ClickHouse Academy 完成了培训与认证。

![house_mates_may2026_image1.png](https://clickhouse.com/uploads/house_mates_may2026_image1_760c9c22fd.png)

> "ClickHouse 承载着我们一些最苛刻的工作负载，每分钟摄入超过一百万条事件、覆盖数千亿条日志，为我们的客户所依赖的实时看板提供动力。Hex 的原生 ClickHouse 连接器在数据之上给了我们一个无缝的分析层，让 Modal 的每个团队都能探索并对洞察采取行动，而不必把大量数据 ETL 到另一个独立数仓。很高兴看到 ClickHouse 与 Hex 的合作进一步加深，因为像我们这样同时跑实时数据与分析数据的团队，两者集成更紧密就意味着更少的取舍、更快的答案。"
>
> Kenny Ning，Modal 数据负责人

## 为什么我们要做 House Mates {#why-we-built-house-mates}

ClickHouse 是世界上增长最快的数据公司之一。这个开源项目过去十年被下载了数亿次。ClickHouse Cloud 在短短四年里增长到 4000 多家客户，而且这种增长是全球性的。Meta、Cursor、Sony、Tesla、Capital One、Lovable、Decagon、Polymarket、Airwallex 等公司都在生产环境运行 ClickHouse，覆盖实时分析、可观测性、AI、数据仓库，以及几乎所有对速度与规模有要求的场景。

伴随这种采用率，集成开始到处出现。有些是我们自己写的，有些是开源社区写的，还有一些是伙伴在没有正式计划的情况下开始做的。生态里已经有 200 多个集成，我们却缺少结构化的方式来管理和支持它们。而客户也很明确地告诉我们他们需要什么：值得信赖的、经过验证的集成，本区域的认证 ClickHouse 专家，以及通过他们已经在用的渠道和市场完成采购的能力。

很清楚的一点是：我们要做的东西必须能规模化。定制化的伙伴关系不行。一次性的交易和握手约定不具备可扩展性。我们需要一种程序化的方式——一个可以在此基础上构建、可以衡量其影响、并且能用来奖励投入的伙伴、让表现突出的伙伴走得更深的基础。这也是我加入 ClickHouse 后把构建伙伴社区与计划列为最高优先级的原因。

> "ClickHouse 的实时分析，结合 Tiger Analytics 在数据科学、AI 工程与数据工程方面的专业能力，为客户现代化其数据平台提供了坚实的基础。我们共同的目标是帮助组织加速创新，并从数据投资中获得更大价值。"
>
> Rajeev Nayar，Tiger Analytics 数据工程副总裁

过去六个月里，我们研究了 ClickHouse 生态与市场信号。我们与全球领先的服务与咨询公司合作，培训并认证 ClickHouse 专家，这一块我们会继续扩大。我们评估了客户需求，与 ISV 建立伙伴关系并对其路线图达成一致，以推出经过验证的集成——这方面还有更多内容要来。我们也在扩展分销网络，尤其是面向拉美、亚太与中东的客户，在这些地区通过分销商采购是更受偏好的采购路径。

结果就是 House Mates，ClickHouse 的合作伙伴社区与计划。对客户而言，这意味着你已经在用的工具开箱即与 ClickHouse 协同工作，关键区域有认证专家可用，并且可以通过你偏好的渠道采购 ClickHouse。对伙伴而言，这意味着联合 GTM、赋能、有吸引力的引荐与分销激励，以及一条结构化的联合创新路径。

> "与 Kainam 合作的过程中，我们亲眼看到他们的平台在 ClickHouse 的速度与规模支撑下，提供了现代绩效管理所需的实时洞察。把 ClickHouse 作为 Kainam 解决方案的核心组件，对 Hackett 推进绩效管理、并将这些能力交付给我们自己的利益相关方而言，是一次根本性的改变。"
>
> Paulo Dominguez，The Hackett Group 首席 AI 创新官

我们把 House Mates 同时称为社区和计划是有原因的。计划提供结构：层级、权益、赋能路径，以及一套清晰的协作框架。社区则是愿景——推动不同伙伴之间的协作，而不只是每家伙伴单独与 ClickHouse 对接，从而为客户带来成功的结果。

数据平台只是等式的一部分。客户的技术栈里有多项技术，他们需要专业能力把这些串起来。客户体验是所有这些关系的总和，而 House Mates 的设计目标就是把这些关系连接起来。

举一个真实的例子。一家领先的数据分析与消费者洞察公司，其遗留数据平台正面临延迟问题。我们动用了过去几个月建立的伙伴关系，把一家 ISV 和一家服务伙伴拉到一起。ISV 提供了 ClickHouse 与遗留平台之间的低延迟数据同步，服务伙伴帮他们设计并现代化了分析架构。这就是社区与计划按预期运作的样子：多个伙伴，一个积极的客户结果。

> "我们很高兴成为 ClickHouse 'House Mates' 计划在印度尼西亚的先锋伙伴。在 All Data International，我们把数据现代化视为通往 AI 未来不可妥协的第一步。我们早期在 ClickHouse 上的投入，让我们今天就能帮助共同客户现代化其数据环境，确保他们为明天 agentic AI 工作负载复杂、实时的要求做好充分准备。"
>
> Indra Gunawan，PT All Data International 副总经理

## 三个层级，一条轨迹 {#three-tiers-one-trajectory}

House Mates 有三个伙伴层级，升级路径很直接。

每一段伙伴关系都从 **Ignite** 开始。对服务伙伴，这一档关注赋能、就绪度，以及交付你的第一批灯塔项目；对 ISV 伙伴，则是让集成上线并推动早期采用。这是打基础的阶段。**Accelerate** 是我们加大力度的阶段：更强的 GTM 支持、更丰富的激励、更深的联合创新。这是势头开始接管的地方。**Prime** 是我们的战略伙伴层级，留给联合 pipeline 最大、投入最显著、野心最大的伙伴。这是我们以规模化方式协同运作的层级。

> "企业 AI 正从批量智能转向实时推理。Agentic 系统需要以决策的速度、而不是报表的速度去查询、学习和作用于实时数据。ClickHouse 给了我们实现这一点的实时分析基础，而且能支撑企业级规模。结合 AWS 基础设施，以及 Langfuse 这类用于可观测性与 LLM 评估的补充层，ShellKode 正在构建生产级 AI 平台，在其中速度、准确性与数据新鲜度不再是取舍。我们加入 House Mates，正是因为下一代企业 AI 恰好就跑在这样的栈上。"
>
> Bhuvanesh R，ShellKode 联合创始人兼 CTO

**我们才刚刚开始。**

今天是 House Mates 的第一天，这个计划会持续演进。我们会加入更多伙伴、拓展到新的区域，并根据客户与伙伴的反馈不断打磨。但目标不会变。对客户：构建得更快，并且构建得有把握。对伙伴：ClickHouse 会持续创新，为你的客户交付价值，而 House Mates 会是与之并行的增长引擎。

> 💡 **译注**：为什么 ClickHouse 要把伙伴关系从「一次性合作」改成「分档计划」？因为集成数量一旦超过生态能人工维护的规模（这里已超过 200 个），瓶颈就不再是技术而是治理——客户无法判断哪个集成可信、哪个伙伴懂行。分档 + 认证把「可信度」变成可查询的元数据，Ignite/Accelerate/Prime 三档则把伙伴的投入换成可预期的权益，替代了靠人情维护的定制合作。这类计划真正的产出不是名单，而是让客户能在目录里直接筛出「在本地做过同类项目且通过认证」的伙伴。

---

## 需要为下一个项目找一位 House Mate？

如果你需要为下一个项目找一位 House Mate，可以在我们的伙伴目录中搜索。

[查找 House Mate](https://clickhouse.com/partners/find-partner?loc=blog-cta-1422-need-a-house-mate-for-your-next-project-find-a-house-mate&utm_blogctaid=1422)

---

## 想成为 House Mate？

如果你想与我们合作并加入 House Mates，可以申请加入该计划。

[成为 House Mate](https://clickhouse.com/partners?loc=blog-cta-1423-want-to-be-a-house-mate-become-a-house-mate&utm_blogctaid=1423)

## 总结

- **House Mates 解决的是生态治理问题，不是技术问题**：200 多个集成已经存在，缺的是验证、认证与采购路径，计划把这三件事结构化。
- **三档是投入换权益的交易所**：Ignite 打基础（首个灯塔项目、集成上线）、Accelerate 加 GTM 与激励、Prime 面向最大联合 pipeline 的战略合作，层级随投入上升而非时间自动升级。
- **对客户最实在的三件事**：开箱即用的验证集成、本区域认证专家（服务与咨询伙伴全部经 ClickHouse Academy 认证）、通过本地偏好的渠道或市场采购。
- **社区与计划是两件事**：计划给结构，社区让伙伴之间横向协作——文中那个 ISV + 服务伙伴联合交付的案例就是社区的产物。
- **首批规模可作为评估基准**：25+ ISV、35+ 服务与咨询/渠道伙伴，覆盖 dbt Labs、Fivetran、Confluent、Grafana Labs、Sigma、Temporal、TigerData、Ciklum、ShellKode 等。
- 计划刚起步，伙伴名单、区域覆盖与权益细节都会继续演进，选型时应以目录里当前的认证状态与案例为准。
