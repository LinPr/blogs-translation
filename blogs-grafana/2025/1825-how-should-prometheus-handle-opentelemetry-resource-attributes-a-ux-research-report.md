# Prometheus 应该如何处理 OpenTelemetry 的 resource attributes？

> 原文标题：How should Prometheus handle OpenTelemetry resource attributes?
> 原文链接：https://grafana.com/blog/how-should-prometheus-handle-opentelemetry-resource-attributes-a-ux-research-report/
> 发布日期：2025-08-28

---


## 核心要点

- 78% 的受访者认为文档缺口是他们使用 resource attribute 时的一个挑战
- 在我们的问卷中，78% 的受访者提到文档缺口是一个挑战
- 1. 把所有 resource attribute 都映射成 label：这是 Prometheus 社区最初的实现
- 2. 选择性提升（selective promotion）：用户手动挑出哪些 resource attribute 足够重要，值得转换成 Prometheus 中的 label
- 1. Prometheus 与 OpenTelemetry 社区之间的沟通并不总是很好，这导致他们没能早期协作

## 导读

5 月 29 日，我通过 [Linux Foundation mentorship program](https://mentorship.lfx.linuxfoundation.org/project/36e3f336-ce78-4074-b833-012015eb59be) 完成了面向 Prometheus 项目的导师制实习。我的项目聚焦于理解 Prometheus 如何处理 OpenTelemetry 的 resource attribute，以及这一体验如何能为用户改进。我的工作是做研究，从用户视角理解这个挑战。在三个月里，我进行了用户与利益相关方访谈、做了一次问卷调研，并分析了这些发现。（全文分 5 个小节展开。）

---

本文中，我会分享我们如何开展这项研究、发现了什么，以及相关社区接下来可以往哪走。

## 项目背景

OpenTelemetry（OTel）有一个概念叫 [resource attributes](https://opentelemetry.io/docs/concepts/resources/)，它是关于指标来源的额外信息，比如产生这个指标的服务、主机或环境。

Prometheus 作为时序数据库，用 label 来标识和查询指标。如果 resource attribute 被转换成 label，就可能引发所谓的「基数爆炸（cardinality explosion）」——本质上就是造出太多唯一组合，把系统压垮。这通常发生在属性经常变化、或包含大量唯一值（比如 user ID 或 pod 名）的时候。

目前处理这个挑战主要有三种方式：

1. **把所有 resource attribute 都映射成 label**：这是 Prometheus 社区最初的实现。但它实际上会造成基数爆炸问题，尤其是对那些属性数量大、或属性值频繁变化的应用。
2. **选择性提升（selective promotion）**：用户手动挑出哪些 resource attribute 足够重要，值得转换成 Prometheus 中的 label。
3. **target info 模式**：把所有 resource attribute 放进一个单独的指标里，叫 `target_info`。当用户需要查询涉及特定 resource attribute 的指标时，必须在 target info 和他们的实际指标之间做一次「join」。

从技术上说这些方案都不差，但它们并没有带来最好的用户体验。所以我们做了这项研究，去弄明白 Prometheus 维护者们可能在用户体验上漏掉了什么。

研究目标是：

1. 理解工程师当前如何把 OpenTelemetry resource attribute 与 Prometheus 一起使用
2. 找出当前集成方式中的痛点
3. 发现用户对 resource attribute 应当如何被表示的期望

## 研究方法

我的研究方法混合了定性研究与定量研究。我先做利益相关方访谈，理解历史脉络，并评估各方对我们研究可能带来的变化有多开放。我们访谈的利益相关方涵盖了多种角色，从项目创始人、联合创始人，到拥有历史上下文的老维护者，以及更直接参与 resource attribute 处理这一持续挑战的其他人。

接着，我做用户访谈，直接听那些真正在用这些工具的人说。之后，我跟进了一次问卷调研，触达更广的人群，并验证我们在访谈中听到的东西。

### 利益相关方访谈的洞察

我们访谈了六位利益相关方——两个项目各三位：

**Prometheus 方面：**

- Julius Volz (<https://github.com/juliusv>)：Prometheus 联合创始人
- Beorn Rabenstein (<https://github.com/beorn7>)：长期 Prometheus 维护者
- Richard Hartmann (<https://github.com/RichiH>)：OpenMetrics 联合创始人、Prometheus 维护者

**OpenTelemetry 方面：**

- Juraci Paixão Kröhling (<https://github.com/jpkrohling>)：OpenTelemetry 治理委员会成员
- Josh Suereth (<https://github.com/jsuereth>)：OpenTelemetry 技术委员会成员
- Austin Parker (<https://github.com/austinlparker>)：OpenTelemetry 治理委员会成员、联合创始人

与利益相关方的对话揭示了几项有意思的发现：

1. Prometheus 与 OpenTelemetry 社区之间的沟通并不总是很好，这导致他们没能早期协作。
2. 现在存在的很多互操作问题，源于两个项目建立在不同的哲学与技术基础之上。*「如果我们考虑探索性场景或用例，那么 OpenTelemetry 背后的许多设计决策都是合理的。而如果我们考虑指标与扩展、监控、大规模基础设施，那么 Prometheus 的设计决策也同样合理。所以两边都有非常好的理由。」—— Juraci Paixão Kröhling*

   *「我认为最大的（互操作问题）之一，是 push 与 pull 之间的差异。」—— Julius Volz*

   Julius 后来进一步说明，他的顾虑不只在于投递机制本身。用他的话说：

   *「用 OTLP 把指标 push 到 Prometheus 的最大缺点之一，是你抛弃了 Prometheus 作为监控系统的核心特性之一：它基于动态服务发现信息（所以 Prometheus 始终知道当前应该存在哪些 target）的 pull 式指标采集模型，以及由此得到的自动 target 健康监控——即为每个 target 的每次 scrape 生成一个合成的 `up` 指标。」*
3. 双方都认同把用户需求放在首位很重要，同时也都坚持一些不可让步的前提（例如 Prometheus 保持其 pull 模型，且不疏远既有用户）。

对我来说，访谈中的一个关键收获是意识到：当前的互操作问题不是「失败」，而是不同社区在不同时间解决不同问题所必然产生的结果。而且很高兴看到两个项目现在正在合作为改善用户体验努力。

### 用户访谈的洞察

用户访谈和利益相关方对话一样富有启发性。我们原计划访谈约 10 位用户（说实话有点雄心），最终访谈了 7 位，他们都分享了极有帮助的观点。

用户提到最突出的痛点是：在当前集成方式下做 join 的复杂度。另一个被提到的问题是字符集限制导致的指标名不一致，但我了解到这个问题后来已经解决了，因为最近的 Prometheus 版本[已支持 UTF-8 字符](https://grafana.com/blog/2024/11/06/prometheus-3.0-and-opentelemetry-a-practical-guide-to-storing-and-querying-otel-data/?pg=how-should-prometheus-handle-opentelemetry-resource-attributes-a-ux-research-report&plcmt=in-text#utf-8)（不过这又引入了在 PromQL 中使用更繁琐的带引号 selector 语法的需求）。

关于心智模型，很多用户（受访者和问卷受访者都包括）并不区分 resource attribute 与 Prometheus label，他们倾向于把它们当作同一回事。

*「按规则，我会期望 resource attribute 被完全同样地对待，就像附着在 tracer、metric 上的那些属性一样……我不会在它们之间划一条界线。」—— 访谈参与者 1*

我也了解到人们在其具体用例中处理 resource attribute 问题的各种变通做法。有些人把选中的 resource attribute 提升为 label；有些人在 OpenTelemetry 层就完成转换，以避免在 Prometheus 里处理它；还有少数人转换所有属性，但通常只在属性数量较少时这么做。

### 问卷调研的洞察

问卷帮我量化了在访谈中听到的东西，并触达了更广的人群。截至撰稿时，我们收到了 134 份回复，其中 61 份来自我们的目标群体——那些同时使用 OTel 与 Prometheus 的人。

关键发现如下：

- 用户并不把 resource attribute 概念化为与普通 label 不同的东西，但当前实现把它们当作独立的元数据处理。
- 复杂的 join 语法是采用上的一大障碍，普通水平的开发者写不出访问 resource attribute 的基础查询。
- 手动提升属性会带来运维开销，而且这种开销会随团队规模与复杂度增长而恶化。
- 78% 的受访者认为文档缺口是他们使用 resource attribute 时的一个挑战。

问卷呈现的模式与我从定性研究中得到的结果一致。

### 我们没料到（但确实）学到的东西

我们做这项研究本是为了理解用户在 resource attribute 处理上的痛点，但也发现了一些意料之外且重要的东西。最令人意外的发现之一是：**OpenTelemetry 的 resource detection 特性**允许用户基于相关性选择性地保留或丢弃 resource attribute，通过一种概念模式实现，有时被称为「telescoping（望远镜式收敛）」。

尽管它有潜力，但很多用户、甚至 Prometheus 社区的一些成员似乎都不知道它。这种认知缺失，可能促成了「join」模式的采用，而该模式后来被证明是有问题的。

这也凸显了一个更宽泛的问题：**文档与教育方面的缺口**是主要障碍。在我们的问卷中，78% 的受访者提到文档缺口是一个挑战。

另一个关键认识是：早期的集成决策（比如依赖 join）是在没有充分理解各工具能力的情况下做出的。这是 Prometheus 与 OpenTelemetry 社区早期缺乏协作与沟通的一个不可避免的后果。

## 建议的解决方案

基于与利益相关方和最终用户的对话，以下是一些建议方案，按「短期内可行」与「长期愿景」分组。

### 短期方案

**改进属性处理的文档。** 既然用户觉得提升属性比在 target info 上做 join 更容易，那么或许值得弱化（甚至下线）关于 join 的文档，同时把[属性提升文档](https://prometheus.io/docs/prometheus/latest/feature_flags/#otlp-receiver)放到更显眼的位置，让还不知道这个选项的人看到。OpenTelemetry 中 resource detection 的 telescoping 模式也值得更多曝光与恰当的文档。此外，用户建议制作一份统一的 Prometheus-OpenTelemetry 文档，清楚解释两个系统各自如何处理 resource attribute。

### 长期愿景

**Entity framework。** OpenTelemetry 正在发展的 [entities](https://opentelemetry.io/docs/specs/otel/entities/) 概念，可以帮助 Prometheus 区分「标识性属性」与「描述性属性」。这会指导哪些属性成为 label、哪些被存储、哪些被过滤掉。

**元数据存储。** 利益相关方也讨论了给 Prometheus 本身加上一等公民式元数据支持的想法。这将允许某些 resource attribute 作为元数据（而非 label）存储，从而避免基数成本，同时让信息仍可用于查询或 join。

**向探索性遥测扩展。** 这可能有点超前，但 Prometheus 可以考虑扩大范围，更好地支持探索性遥测用例。利益相关方表现出对变化的开放态度，只要 Prometheus 的核心架构保持完整、既有用户不被疏远。这意味着可能存在演进空间，尤其是当新能力能补充而非替代当前行为时。

**跨信号关联。** 用户提到会使用能摄取所有遥测类型、并在单一系统内关联 metrics、traces、logs 的平台。虽然 Prometheus 很可能仍会聚焦于 metrics，但它可以支撑一些工具，把 metrics 与存储在其他数据库中的遥测关联起来。Prometheus 目前支持 [exemplars](https://prometheus.io/docs/prometheus/latest/feature_flags/#exemplars-storage)，它允许把 metrics 链接到 traces，但这基本就是其能力边界了。而且 exemplar 依赖 trace 的存在，这使得在没有 trace、或未被插桩的环境里，它的用处大打折扣。

这种跨信号关联，是 Prometheus 在不改变其指标存储核心定位的前提下，扩展其在现代可观测性工作流中价值的一个机会。

*「OpenCensus 里的一项关键创新是……你可以按哪些请求在使用 CPU 来划分 CPU 用量，得到一个说『这是按请求划分的 CPU 用量』的指标。这在 OpenCensus 里能做到，因为它是基于上下文的指标。」—— Josh Suereth*

还有工作要做。社区需要时间来开发和测试方案。但我很自豪这项研究为那些工作提供了一个以用户为中心的基础。

如果你对围绕这些想法的持续讨论、提案与反馈感兴趣，可以看这个 GitHub 仓库，所有内容都有记录：[OpenTelemetry resource attributes in Prometheus UX research](https://github.com/prometheus/prometheus/issues/16088)。

## 致谢

如果我不感谢来自 Grafana Labs 的、了不起的导师们，这篇文章就不完整：Amy Super、Andrej Kiripolsky 与 Arthur Silva Sens。感谢你们信任我承担这个有挑战的项目，也感谢你们如此深切地关心我的职业成长。你们才是真正的超级明星。

对每一位贡献了时间与观点的利益相关方和用户，谢谢你们参与这项研究，并把诚实的反馈托付给我。你们的故事与挫败感，才让这项研究有意义。

还有几句来自 Grafanista 的话：

「谢谢你，Victoria，把这项研究推进到终点。在整个导师期里，你展现了面对恐惧的勇气与令人难以置信的投入。」

「我们也要感谢 Grafana Labs 的文化，它始终鼓励我们对 OpenTelemetry、Prometheus 及其他开源社区做出有意义的贡献！」—— Andrej、Amy 与 Arthur

## 我接下来做什么

我期待继续在 UX 与云原生系统的交叉领域工作。如果你有类似这次导师制的机会，请通过 [LinkedIn](https://www.linkedin.com/in/victoria-nduka/) 或[邮件](mailto:victoria.nduka@grafana.com)联系我。我是个很努力的人——问我的导师们就知道。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图示意三种处理方案各自的数据落点与查询代价：

```
             OTel SDK/Collector 产生的 resource attributes
             ┌──────────────────────────────────────────────┐
             │ service.name=checkout  host.name=ip-10-0-1-7 │
             │ k8s.pod.name=checkout-6f9-abc  user.id=u8812 │
             └───────────────────┬──────────────────────────┘
                                 │
        ┌────────────────────────┼─────────────────────────┐
        ▼                        ▼                         ▼
 ┌──────────────┐        ┌──────────────┐          ┌─────────────────┐
 │ ①全量映射     │        │ ②选择性提升   │          │ ③target_info    │
 │ 全部→label    │        │ 挑几个→label  │          │ 全部→单独指标    │
 └──────┬───────┘        └──────┬───────┘          └────────┬────────┘
        ▼                       ▼                           ▼
 ┌──────────────┐        ┌──────────────┐          ┌─────────────────┐
 │ 查询：直接可用 │        │ 查询：直接可用 │          │ 查询：必须 join  │
 │              │        │              │          │                 │
 │ 基数：💥 爆炸 │        │ 基数：可控    │          │ 基数：可控       │
 │ 4 属性 × 组合 │        │ 但需人工决策  │          │ 但语法复杂       │
 │ = 不可控增长  │        │ 团队膨胀即失控 │          │ 普通开发者写不出 │
 └──────────────┘        └──────────────┘          └─────────────────┘
        │                       │                           │
        └───────────┬───────────┴───────────────┬───────────┘
                    ▼                           ▼
        ┌────────────────────────┐   ┌──────────────────────────┐
        │ 用户心智：两者就是一回事 │   │ 调查结论：78% 说文档不够   │
        │ 实现却把它们分开处理     │   │ join 是采用的最大障碍     │
        └────────────────────────┘   └──────────────────────────┘
```

三种方案在「可控性」与「可用性」之间存在一条无法同时满足的边：要么基数失控，要么查询变难，要么靠人肉维护。

> 💡 **译注**：**先弄清「基数爆炸」到底是怎么发生的，这是理解全文的前提**。Prometheus 的每个唯一 label 组合构成一条独立的 time series，而 time series 是要占内存、占索引的。假设你的指标有 4 个 resource attribute：`service.name`（10 个取值）、`host.name`（500 个）、`k8s.pod.name`（5000 个，因为 pod 会不断重建）、`user.id`（100 万）。**全量映射时，理论组合数是 10 × 500 × 5000 × 1000000 —— 天文数字**。但真正的杀手不是组合数，而是**`k8s.pod.name` 和 `user.id` 这种"高频变化"的属性**：pod 每次重启就换名字，user.id 每个用户都不同，它们会让 time series 数量随时间**持续增长而永不收敛**。这就是为什么文中特别点名「user ID 或 pod 名」——**判断一个属性该不该变成 label，核心不是"它有多少值"，而是"它的值会不会随时间不断新增"**。

> 💡 **译注**：**Julius Volz 关于 pull 与 push 的那段话，是整篇文章里技术分量最重的部分，值得拆开读**。他说的不是"push 不好"这么简单，而是 **push 会连带丢掉一整套机制**。具体是三层：**第一，动态服务发现**——pull 模型下 Prometheus 从服务发现拿到"当前应该存在哪些 target"这个**期望状态的清单**；push 模型下它只知道"谁给我发了数据"，**不知道谁本该发但没发**。**第二，`up` 指标**——Prometheus 每次 scrape 都会生成 `up{job=...}` 这个合成指标，1 表示成功、0 表示失败。这是**免费的、覆盖所有 target 的、自动的健康信号**。**第三，由此得到的"沉默即告警"能力**——如果一个服务挂了，pull 模型下你看到 `up=0`；push 模型下**你什么都看不到**，因为没人发数据了，而"没有数据"和"服务不存在"无法区分。**这就是为什么说这属于"哲学分歧"而不是"实现分歧"**：两种模型对"监控系统应该知道什么"的根本假设不同。**实践含义**：如果你的 OTel 数据通过 OTLP push 进 Prometheus，你需要**自行补齐"目标存活"这一层**——比如从服务发现侧单独生成 `up` 类指标，否则你会失去一类最重要的告警。

> 💡 **译注**：**「telescoping」这个发现是全文最实用的一段，但文中没有解释清楚它是什么，这里补上**。OpenTelemetry 的 resource detection 支持一套**收敛链**：不同来源的 resource attribute 按优先级层层叠加——比如 `OTEL_RESOURCE_ATTRIBUTES` 环境变量 < `OTEL_SERVICE_NAME` < 资源 detector 探测到的值 < SDK 显式设置的值。**所谓 telescoping（望远镜式），就是像望远镜一节节收拢那样，让粗粒度的默认值被细粒度的具体值逐步覆盖**，而**不需要的、高基数的属性可以在某一层就被 drop 掉**（`OTEL_RESOURCE_ATTRIBUTES` 支持带删除语义的写法）。**这意味着"哪些属性进入 Prometheus"这个问题，本可以在 OTel 侧就解决掉**——用一个声明式的过滤配置，而不是靠 Prometheus 侧的 join 或人工提升。**这解释了文中那句略显遗憾的判断**：「这种认知缺失，可能促成了 join 模式的采用」。**对你的实践含义很直接**：如果你的痛点是"高基数属性污染了 Prometheus"，先去看 resource detection 的过滤能力，而不是急着上 join。

> 💡 **译注**：**「用户不区分 resource attribute 与 label，但实现把它们分开」这个心智模型错配，是本文最有洞察力的一句，也解释了为什么三种技术方案都不好用**。**从用户视角看**，一个 metric 就是"一个带一堆标签的数值"——`http_requests_total{service="checkout", host="ip-10-0-1-7"}`，他不在乎 `service` 来自 resource 而 `host` 来自别处，**他只想 `sum by (service)`**。**但从实现视角看**，resource attribute 属于"这条数据是谁产生的"（在 OTLP 协议里是独立的 Resource 层），label 属于"这个指标自己是什么"（在 OTLP 里是 DataPoint 的属性）——**两者在协议层面就是不同的东西**。**这个错配的代价直接落在查询语法上**：用户想要的 `sum by (service) (http_requests_total)` 变成了 `sum by (service) (http_requests_total * on(job, instance) group_left(service) target_info)`——这就是文中说的"普通开发者写不出基础查询"。**任何做数据模型设计的人都该记住这个教训**：你的协议分层有充分的技术理由，但**用户不会按你的分层去思考**，抽象漏出来的那一刻，就是可用性崩塌的那一刻。

> 💡 **译注**：**「entity framework」被列为长期方案，值得单独解释它想解决什么**。前面说过，核心难题是判断一个属性该变成 label 还是该丢弃。而判断依据其实是**这个属性是不是"标识性"的**。OpenTelemetry 的 entities 概念做的正是这件事：把一个实体（service、host、k8s.pod、process）的**标识性属性**（`service.name`、`host.name`——它们唯一确定"是哪一个"）与**描述性属性**（`service.version`、`deployment.environment`——它们描述这个实体的特征，但不用于区分）分开。**一旦这个区分被标准化，label 决策就从"人工判断"变成了"按规则推导"**：标识性的 → 可以当 label（因为它们的取值集合相对稳定且有界）；描述性的 → 作为元数据存储（因为它们通常取值少但不需要用于索引）。**这正是文中提到的"元数据存储"方案能奏效的前提**——你得先知道哪些属性不该当 label，才谈得上"把它们存成元数据"。**这两条其实是同一个方案的两半**，只是文中按时间线分开了。

> 💡 **译注**：**最后关于「跨信号关联」的一段，其实是在讨论 Prometheus 的战略定位问题，值得看清它的分寸**。注意文中那句限定：「Prometheus 很可能仍会聚焦于 metrics」——这不是客套，而是划边界。**为什么跨信号关联对 Prometheus 是个真问题**：现代排障流程几乎总是"从指标发现异常 → 跳到 trace 看哪一步慢 → 跳到日志看具体报错"。如果 Prometheus 只能存指标，那这个流程必然要跨系统，用户就得在 Grafana、Tempo、Loki 之间来回跳（**这正是 Grafana 这类平台存在的价值**）。**Prometheus 已有的 exemplar 就是这个方向的雏形，但文中点出了它的两个硬限制**：一是它只能链接 metrics→traces，别的方向不行；二是**它要求 trace 确实存在**，在没有插桩的环境里 exemplar 等于没有。**Josh Suereth 引用的 OpenCensus 那段话是个很好的对照**——OpenCensus 因为是"基于上下文的指标（contextual metrics）"，天生能把 CPU 用量按请求维度切分，而 Prometheus 的 pull 模型天然拿不到这种请求级上下文。**这其实又回到了文章开头那个主题**：两个项目的分歧不是谁对谁错，而是它们各自的设计选择决定了"哪些事做起来容易、哪些事做起来别扭"。

---

## 总结

**关键结论**

- 78% 的受访者认为文档缺口是他们使用 resource attribute 时的一个挑战
- 在我们的问卷中，78% 的受访者提到文档缺口是一个挑战
- 1. 把所有 resource attribute 都映射成 label：这是 Prometheus 社区最初的实现

**行文脉络**

- 项目背景
- 研究方法
- 建议的解决方案
- 致谢
- 我接下来做什么

*（本段由正文结构与核心要点自动整理。）*
