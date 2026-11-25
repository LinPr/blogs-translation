# Prometheus 应该如何处理 OpenTelemetry resource attributes？——一份用户体验研究报告

> 原文标题：How should Prometheus handle OpenTelemetry resource attributes? – A UX Research Report
> 原文链接：https://www.cncf.io/blog/2025/08/25/how-should-prometheus-handle-opentelemetry-resource-attributes-a-ux-research-report/
> 发布日期：2025-08-25

---

## 核心要点

- 调研共回收 134 份问卷，其中 61 份来自「同时使用 OTel 与 Prometheus」的目标人群；78% 的受访者把文档缺口列为使用 resource attributes 的主要障碍。
- 用户的心智模型里 resource attribute 和 Prometheus label 是同一类东西，但当前实现把它们当成两套彼此隔离的元数据，这就是摩擦的根源。
- 三种现行方案——全量映射成 label、手动选择性提升、写成独立的 `target_info` 指标再 join——技术上都不算错，但 join 的复杂查询语法成了采用率的最大拦路虎。
- 短期最划算的动作是改文档：弱化 join 的示范、把 attribute promotion 提到更显眼位置，并补上 OTel resource detection 的「telescoping」模式。
- 长期方向包括 OTel 的 entity framework、给 Prometheus 增加一等公民的 metadata 存储，以及把 Prometheus 的能力边界向探索式遥测延伸。
- 结论的前提是：这些互操作问题不是谁的失误，而是两个社区在不同时间解不同问题留下的历史结果，双方现在都愿意为体验让步。

## 导读

这是一份来自 Linux Foundation Mentorship Program 的用户研究结项报告：2025 年上半年，作者用三个月时间访谈了 6 位 Prometheus / OpenTelemetry 的核心成员、7 位真实用户，并发放问卷，专门回答一个具体问题——OTel 的 resource attributes 进了 Prometheus 之后，用户到底卡在哪。答案有点反直觉：技术方案都不缺，缺的是用户心智与产品表达之间的一致性，以及一份能把两种模型讲清楚的文档。读完你能拿到三样东西：一张用户痛点的真实排序、三种现行方案的取舍边界、以及社区正在推进的短期与长期解法。

---

2025 年 5 月 29 日，我通过 [Linux Foundation Mentorship Program](https://mentorship.lfx.linuxfoundation.org/project/36e3f336-ce78-4074-b833-012015eb59be) 完成了在 Prometheus 社区的导师项目。我的课题是搞清楚 Prometheus 目前如何处理 OpenTelemetry 的 resource attributes，以及这段体验还有哪些改进空间。我的职责是做用户研究，从用户视角看清这个挑战。三个月里，我完成了用户与利益相关者访谈、跑了一轮问卷，并对结果做了分析。

本文会讲我怎么做这项研究、发现了什么，以及相关社区接下来可以往哪里走。

## 项目背景

OpenTelemetry（OTel）里有个东西叫 [resource](https://opentelemetry.io/docs/concepts/resources/) attribute，它描述的是指标来源的额外信息，比如产生这条指标的服务、主机或环境。Prometheus 作为时序数据库，用 label 来标识和查询指标。如果把 resource attributes 转成 label，就可能引发所谓的「cardinality 爆炸」——本质上就是造出太多唯一组合，把系统压垮。属性变化频繁、或者取值高度离散（比如 user ID、pod 名）时，这种情况尤其容易出现。

目前应对这个挑战主要有三条路径：

- 把所有 resource attributes 映射成 label：会造成 cardinality 爆炸，属性数量大或取值频繁变化的应用尤其严重。
- 选择性提升：由用户手动挑出哪些 resource attributes 重要到值得转成 Prometheus 的 label。
- target info 模式：把所有 resource attributes 塞进一个叫 `target_info` 的独立指标。用户要查询涉及特定 resource attributes 的指标时，必须先把 target info 和真正的指标做一次「join」。

这些方案在技术上都不差，但它们没有提供最好的用户体验。所以我做了这项研究，想弄清 Prometheus 维护者们可能忽略了哪些体验层面的东西。

下图把这两类路线的成本位置摊开来对比：

{{< figure src="/images/posts/cncf/1280-how-should-prometheus-handle-opentelemetry-resource-attributes-a-ux-research-report/01-three-approaches.svg"
    caption="提升属性把成本压在写入侧（全量映射是 cardinality，手动提升是人力），target_info + join 把成本压在查询侧——三种方案都没有消除成本，只是换了个位置。" >}}

研究目标有三个：

- 了解工程师目前如何把 OpenTelemetry resource attributes 和 Prometheus 一起用
- 找出当前集成方式里的痛点
- 弄清用户期望 resource attributes 以什么形式呈现

## 研究方法

我的方法是定性加定量混合。我先从利益相关者访谈入手，了解历史脉络，同时评估他们对「研究可能带来的改动」的开放程度。受访者覆盖了多种角色：项目创始人、联合创始人、掌握历史背景的长期维护者，以及更直接卷入 resource attribute 处理难题的人。

接着我做用户访谈，直接听真正在用这些工具的人怎么说。最后用问卷触达更广的人群，验证访谈里听到的结论。

### 利益相关者访谈的洞见

我一共访谈了 6 位利益相关者，两个项目各 3 位：

Prometheus 侧：

- [Julius Volz](https://github.com/juliusv) —— Prometheus 联合创始人
- [Beorn Rabenstein](https://github.com/beorn7) —— Prometheus 长期维护者
- [Richard Hartmann](https://github.com/RichiH) —— OpenMetrics 联合创始人、Prometheus 维护者

OpenTelemetry 侧：

- [Juraci Paixão Kröhling](https://github.com/jpkrohling) —— OpenTelemetry 治理委员会成员
- [Josh Suereth](https://github.com/jsuereth) —— OpenTelemetry 技术委员会成员
- [Austin Parker](https://github.com/austinlparker) —— OpenTelemetry 联合创始人、治理委员会成员

这些对话带出了几个有意思的发现：

- Prometheus 和 OpenTelemetry 两个社区过去沟通并不总是顺畅，这导致他们没能在早期就展开协作。
- 现在存在的很多互操作问题，根源在于两个项目赖以建立的技术与理念基础不同。

> *「如果考虑探索性的场景或用例，那么 OpenTelemetry 背后的很多设计决策都是合理的。而如果考虑指标、规模化、大规模基础设施监控，那么 Prometheus 的设计决策同样合理。所以两边的论证都很站得住。」—— Juraci Paixão Kröhling*
>
> *「我认为最大的互操作问题之一是 push 和 pull 的差别。」—— Julius Volz*

Julius 随后进一步说明，他关心的不只是投递机制本身。按他的说法：

> *「用 OTLP 向 Prometheus 推送指标，最大的缺点之一是你丢掉了 Prometheus 作为监控系统的核心特性：基于动态服务发现信息的 pull 式指标采集模型（因此 Prometheus 始终清楚当前应该存在哪些 target），以及由此得到的、通过每次抓取自动生成的合成 `up` 指标实现的 target 健康自动监控。」*

- 双方都认同应当把用户需求放在第一位，同时也各自守着一些不可让渡的底线（例如 Prometheus 保留 pull 模型、不疏远现有用户）。

对我而言，访谈里最重要的一条认知是：当前的互操作问题不是「失败」，而是不同社区在不同时间解决不同问题所自然产生的结果。而且令人欣慰的是，两个项目现在已经在合作，一起把用户体验做得更好。

## 用户访谈的洞见

用户访谈的收获不亚于利益相关者访谈。我原本计划访谈约 10 位用户（说实话有点野心），最终完成了 7 位，他们给出的视角都非常有价值。

用户提到最集中的痛点是：在当前集成方式下做 join 太复杂。另一个被提到的问题是字符集限制导致的指标名不匹配，不过据我所知这个问题后来已经解决——最近的 Prometheus 版本已经支持 UTF-8 字符（代价是 PromQL 里要写更繁琐的带引号选择器语法）。

关于心智模型，很多用户（受访者和问卷填写者都算）并不区分 resource attributes 和 Prometheus label，他们倾向于把两者当成同一件事。

> *「按我的预期，resource attributes 应该和挂在 tracer、metric 上的属性被完全同样对待……我不会在它们之间划一条界线。」—— 访谈参与者 1*

我还了解到人们在各自用例里处理 resource attribute 问题的各种绕路做法：有人把选定的 resource attributes 提升为 label；有人在 OpenTelemetry Collector 层面完成转换，免得在 Prometheus 里折腾；少数人转换全部属性，不过通常只在属性数量很少时才这么做。

## 问卷洞见

问卷帮我把访谈里听到的内容量化，也触达了更广的人群。截至撰写本文时，我们收到了 134 份回复，其中 61 份来自目标人群——把 OTel 和 Prometheus 一起用的人。

关键发现如下：

- 用户并不认为 resource attributes 与普通 label 有什么区别，但当前实现把它们当成彼此独立的元数据。
- 复杂的 join 语法是采用的一大障碍，普通水平的开发者写不出访问 resource attributes 的基础查询。
- 手动提升属性带来了运维开销，而且这种开销随团队规模和复杂度增长而恶化，扩展性很差。
- 78% 的受访者认为文档缺口是使用 resource attributes 时的一项挑战。

问卷呈现的模式与定性研究的结论一致。完整结果见[匿名化的问卷原始数据](https://github.com/prometheus-community/ux-research/blob/main/prom-otel-research/survey-results.csv)。

## 我没料到会学到的东西

我启动这项研究是为了弄清用户在 resource attribute 处理上的痛点，但过程中发现了一些意外且重要的东西。

最令人意外的发现之一是：[OpenTelemetry 的 Resource Detection 特性](https://opentelemetry.io/docs/specs/otel/resource/#telescoping)允许用户按相关性有选择地保留或丢弃 resource attributes，所用的概念模式有时被称为「telescoping」（望远镜式逐层收窄）。尽管潜力很大，但很多用户、甚至 Prometheus 社区的部分成员似乎都不知道它的存在。这种认知缺失，可能正是「join」模式被采纳的原因之一——而 join 后来被证明是有问题的。

> 💡 **译注**：为什么「不知道有 telescoping」这件事会造成实际损失？因为 join 模式的成本不是一次性写配置的成本，而是每一次查询都要付的成本：每个想按 service、环境、集群筛指标的人，都得在 PromQL 里把业务指标和 `target_info` 拼起来，还要记住 `on(...)`、`group_left(...)` 这类聚合语义。如果属性在进入 Prometheus 之前就能在 Collector 里按需保留或裁掉，就根本不需要这一步——所以文档缺口在这里等价于架构债，而不只是「说明书写得不好」。

这指向一个更宏观的问题：文档与教育缺口是一道主要门槛。在我们的问卷里，78% 的受访者把文档缺口列为挑战。

另一个关键认知是：早期的一些集成决策（比如依赖 join）是在没有充分理解两套工具各自能力的前提下做出的，而这又是两个社区早期缺乏协作与沟通的必然结果。

## 建议的解决方案

基于与利益相关者和最终用户的对话，以下是提出的一些方案，按「短期内可行」与「长期愿景」分组：

### 短期方案

- **改进属性处理的文档**

既然用户觉得提升属性比 join target info 更容易，那就值得淡化（甚至逐步淘汰）讲 join 的文档，同时把[属性提升的文档](https://prometheus.io/docs/guides/opentelemetry/#promoting-resource-attributes)放到更显眼的位置，让还不知道有这个选项的人能看到。OpenTelemetry 里 resource detection 的 telescoping 模式同样值得更多曝光和正式文档。此外，用户建议编写一份合并的 Prometheus–OpenTelemetry 文档，清楚说明两套系统各自如何处理 resource attributes。

### 长期愿景

- **Entity framework**

OpenTelemetry 正在成形的 entity 概念可以帮助 Prometheus 区分「标识性属性」与「描述性属性」。这会指导哪些属性该变成 label、哪些只存储或被过滤掉。

- **Metadata 存储**

利益相关者还讨论过给 Prometheus 本身增加一等公民的 metadata 支持。这样一来，某些 resource attributes 可以作为 metadata（而不是 label）存储，既避开 cardinality 成本，又能让信息继续可用于查询或 join。

- **向探索式遥测扩展**

这可能有点超前，但 Prometheus 可以考虑扩展自己的边界，更好地支持探索式遥测用例。利益相关者表现出了对改变的开放态度，前提是 Prometheus 的核心架构保持不变、现有用户不被疏远。这说明演进空间是存在的，尤其是当新能力是补充而不是取代现有行为时。

> *「在我看来，OTel 和 Prometheus 对遥测应该怎么工作有着非常不同的出发点。Prometheus 在时序存储上非常有主见……而 OTel 来自 tracing 背景，意味着它比 Prometheus 更具探索性。用 Prometheus 时，我大概事先就知道我需要什么；用 OpenTelemetry 时，我不知道我将来会需要什么，所以我把一切都存下来。」—— Juraci Paixão Kröhling*

- **跨信号关联**

用户提到会使用能把所有遥测类型都收进来、并在单一系统内关联 metrics、traces、logs 的平台。Prometheus 很可能仍会聚焦于 metrics，但它可以支持把指标与其他数据库中存储的遥测关联起来的工具。Prometheus 目前支持 [exemplars](https://prometheus.io/docs/specs/om/open_metrics_spec/#exemplars)，可以把指标链接到 trace，但其能力范围大致就到这儿。exemplars 依赖 trace 的存在，因此在没有 trace、或没有做 tracing 插桩的环境里价值有限。

> *「OpenCensus 里最有创新性的一点是……你可以把 CPU 使用量按哪些请求在消耗 CPU 拆开，得到一个指标说『这是按请求拆分的 CPU 使用量』。这在 OpenCensus 里能做到，因为它全是基于上下文的指标。」—— Josh Suereth*

还有很多工作要做。两个社区需要时间来开发和测试方案。但我很自豪的是，这项研究为这些工作提供了一个以用户为中心的基础。

如果你对这些想法的持续讨论、提案和反馈感兴趣，可以看记录一切的 GitHub 仓库：[OpenTelemetry Resource Attributes in Prometheus UX Research](https://github.com/prometheus-community/ux-research/tree/main/prom-otel-research)。

## 致谢

如果不感谢我出色的导师们，这篇文章就不完整：[Amy Super](https://github.com/amy-super)、[Andrej Kiripolsky](https://github.com/AndrejKiri) 和 [Arthur Silva Sens](https://github.com/ArthurSens)——谢谢你们把这个有挑战的项目交给我，也谢谢你们如此在意我的职业成长。你们才是真正的明星。

也感谢所有抽出时间的利益相关者与用户：谢谢你们参与这项工作，并愿意把真实的反馈交给我。你们的洞见让这项研究有了意义。

## 我的下一步

我很期待继续在 UX 与云原生系统的交叉地带工作。如果你知道与这次导师项目类似的机会，欢迎联系我！我是个肯下功夫的人——可以问我的导师们。

---

## 总结

- **摩擦来自模型不一致，而非方案缺失**：全量映射、选择性提升、`target_info` join 三条路都能跑通，但用户脑子里只有一套「属性」概念，产品却给了两套元数据体系——任何方案都没法把这个认知裂缝补上。
- **join 是最大的采用门槛，也是最大的设计债**：把一个属性变成可查询条件需要每次都写 PromQL join，等于向普通开发者收「查询税」；78% 的人抱怨文档，其实是在抱怨没人告诉他们还有 attribute promotion 这条更便宜的路。
- **Telescoping 是最被低估的机制**：在 Collector 侧按相关性保留或丢弃 resource attributes，可以把过滤前置到写入之前，从源头消除 cardinality 与 join 的双重成本；它没有被广泛使用，纯粹是因为没有写进显眼文档。
- **短期收益在文档，长期收益在元数据模型**：短期内重排文档优先级（弱化 join、突出 promotion）成本极低；长期要看 OTel 的 entity framework 能否区分标识性属性与描述性属性，以及 Prometheus 是否引入一等公民的 metadata 存储。
- **适用边界**：报告本身没有给出实现方案，也没有承诺某个特性一定会做——它是一份用户证据，用来给后续设计讨论设定优先级；把它当成「Prometheus 即将支持 X」来引用会超出原文。

一句话：这份研究的价值不在于提出新功能，而在于用 134 份问卷和 13 次访谈证明了「用户不区分 resource attributes 与 label」这件事，从此以后任何互操作设计都得先把这条约束摆到桌面上。
