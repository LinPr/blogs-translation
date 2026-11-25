# 现场博客：KubeCon + CloudNativeCon North America 2021

> 原文标题：Liveblog: KubeCon + CloudNativeCon North America 2021
> 原文链接：https://www.cncf.io/blog/2021/11/03/liveblog-kubecon-cloudnativecon-north-america-2021/
> 发布日期：2021-11-03
> 原文作者：Amanda Mitchell

---

## 核心要点

- 这是 Chronosphere 团队在 KubeCon NA 2021 现场的连续报道：线上约 1.5 万人、线下数千人，是近两年全虚拟会议之后首次线下重聚。
- Rob Skillington 用一道乘法说明时序基数为何失控：50 个微服务 × 每服务 200 个 pod × 20 个 HTTP/gRPC 端点 × 5 个状态码 × 30 个直方图桶 = 3000 万条唯一时间序列，且只监控了几百个 pod。
- OpenTelemetry 在会上的状态是：Traces GA、Metrics 为 beta（兼容 Prometheus remote-write）、Logs 为 beta。
- Kaslin Fields 给出的多集群理由是三条：多地域部署实现 HA/DR、更简单的成本管理、隔离多租户负载。
- Constance Caramanolis 指出 CNCF 已有 130+ 个项目，而项目普遍难用、对用户施加很多负担、要求深度专业知识，且「采用一个项目并不会让另一个项目变容易」。
- SIG 更新中两条最值得记的时间点：Storage 的 CSI Windows 与 API Expression 的 Server-side Apply 均在 1.22 转为 GA；Naming SIG 已解散，工作由 Inclusive Naming Initiative 接手。

## 导读

这是一份会议现场流水账，但它记录的不是议程，而是 2021 年云原生生态的几个真实拐点：可观测性从「采集更多数据」开始转向「数据太多怎么办」，CNCF 从「项目数量增长」开始转向「项目可用性」，OpenTelemetry 从 traces 单点走向三信号齐备，社区议题从技术扩展到包容性与非代码贡献。文中既有可直接引用的数字（3000 万时序的推导、1.5 万线上参会者、130+ 项目），也有几场值得回看的演讲要点：流式聚合 vs 批量聚合、Kubernetes 操作自动化的声明式与命令式之争、以及可观测性圆桌对「unknown-unknowns」的讨论。读完你能快速补齐那三天的主线，并知道哪几场值得去找录像。

---

你好，阳光明媚的洛杉矶，*KubeCon + CloudNativeCon North America 2021* 前夜快乐！Chronosphere 团队已经在 [KubeCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 展区就位，我们非常激动能来到这里——现场、面对面！——在将近两年百分之百虚拟的聚会之后。

预计有 1.5 万人线上参会，另有几千人在现场，大多数参会者没法亲自感受这场活动的氛围。别担心：我们会在展区做现场博客，回顾每天的一些亮点，把一点现场感带到你的家庭办公室。

我们会旁听并报道连场主题演讲和分会场的亮点，同时留意关键趋势。

## 到目前为止发生了什么

### PromCon North America 2021 — 周一

以下是两场 PromCon 分会场的亮点。我们先放一些现场照片供你消遣，等视频回放上线后也会分享。

第一场，Chronosphere 联合创始人兼 CTO Rob Skillington 做了主题演讲，题为 *Aggregating, Alerting and Graphing on Millions of Prometheus Timeseries*（在数百万条 Prometheus 时间序列上做聚合、告警和绘图）。

开场时 Rob 向听众解释，他首页幻灯片上的标题「Millions of timeseries? Why*?*」看起来像是夸张，但其实不是。接着他描绘了一幅图景：在云原生世界里，仅仅监控几百个 pod，你就能轻易达到数百万条时间序列。

#### 他举了一个时序数量如何迅速膨胀的例子：

- 50 个微服务
- 每个服务平均 200 个 pod
- 每个服务平均有 20 个 HTTP 端点与 GRPC 方法
- 5 个常见状态码
- 30 个直方图桶
- 于是：你很快就得到 3000 万条唯一时间序列

结果就是仪表盘和查询加载可能非常慢；他在剩余时间里讨论了可以缓解这一问题的策略。

#### 接下来往哪走：

- Rob 梳理了几种解法，包括 Recording Rules 与 M3 Aggregation，并分别指出了它们的挑战。
- 结尾他预告了自己与 Gibbs Cullen 的下一场 PromCon 分会场——一场演示，讲解如何用 M3 做流式聚合，从而在几乎任意规模下查询指标，而不必加重 recording rules 的负载。

周一另一场 PromCon 分会场由 Chronosphere 开发者关系工程师 Gibbs Cullen 主讲，Rob Skillington 特别出场：*Streaming Recording Rules for Prometheus, Thanos, and Cortex Using the M3 Coordinator*（[幻灯片在此](https://static.sched.com/hosted_files/promconna21/51/PromConNA_Streaming_Recording_Rules_Prometheus_Thanos_Cortex.pdf)）。

在这场演讲中，Rob 和 Gibbs 涵盖了：

- 使用 Prometheus recording rules 做聚合
- 在 M3 coordinator 中用 Prometheus 做流式聚合
- Rob 演示 M3 如何完成流式聚合
- 问答

## KubeCon 第一天 — 周三

许多虚拟参会者从家庭办公室接入 KubeCon 的第一天，但我们中也有不少人现场观看了周三上午的主题演讲。能再次安全地聚在一起、彼此交流，感觉真好。

### 以下是 KubeCon 周三主题演讲的几个亮点：

- CNCF 总经理 Priyanka Sharma 表示，过去六个月 CNCF 经历了惊人的增长。同时，加入基金会的公司类型和个人类型也在变化。

- CNCF Ambassador、技术漫画家 Kaslin Fields 阐述了为什么你需要多个 Kubernetes 集群：
  - 在多地域运行以实现 HA/DR
  - 更简单的成本管理
  - 隔离多租户负载

#### OpenTelemetry 更新：

- ✅ Tracing 已 GA
- ✅ Metrics 处于 beta（兼容 Prometheus remote-write）
- ✅ Logs 处于 beta

#### 关于包容性：

我们需要继续推进多元化、平等与包容的努力，因为正如主题演讲嘉宾 [Tim Pepper](https://twitter.com/pythomit) 所分享的：多元化是被邀请参加派对；包容是被邀请跳舞。想完整理解他的演讲，请读他这篇把 KubeCon 与「原住民日」联系起来的博客——[*A Native Welcome to KubeCon*](https://blogs.vmware.com/opensource/2021/10/11/a-native-welcome-to-kubecon-cloudnativecon/)。

Tim 还邀请两位嘉宾上台，分享 Tongva 人（洛杉矶的原住民）用来表达「我看见你」的短语 Huutokre。

> 💡 **译注**：KubeCon 主题演讲里出现这类内容，常被技术读者当作「与工程无关的环节」跳过。但从 2020 到 2021 年 CNCF 的议程看，包容性与命名问题实际上是同一件事的两面：命名 SIG 在这一年被解散、交由 Inclusive Naming Initiative 接手（见下文 SIG 更新），说明「语言如何影响谁能进入这个社区」已经被当成可执行的工程治理议题，而不是公关话术。理解这条线索，才能理解为什么同一场大会既在讲 3000 万时序，也在讲 Huutokre。

### theCube 回到线下

Chronosphere 联合创始人兼 CEO Martin Mao 与重要投资人、来自 [Greylock Partners](https://greylock.com/) 的 Jerry Chen 在周三与 theCube 对谈，拆解 Chronosphere 与可观测性市场其他玩家的区别，并讨论了公司新的 [2 亿美元 C 轮融资](https://chronosphere.io/learn/200m-in-funding-and-unicorn-status/)和[新的分布式追踪](https://chronosphere.io/learn/chronosphere-adds-tracing-data-to-its-observability-platform/)能力。对话的几个亮点：

- 是什么让 Chronosphere 成为一个真正的可观测性平台
- 为云原生环境而生的意义
- Martin 与联合创始人 Rob Skillington（Uber 开源可观测性平台 [M3](https://m3db.io/) 的创造者）在 Uber 已经解决过可观测性问题，因此 Chronosphere 已经走在云原生监控趋势之前
- 为什么 Chronosphere 的扩展能力是独特的
- 云原生的采用浪潮才刚开始

亮点永远不够——去看这段 10 分钟的短视频[这里](https://video.cube365.net/c/933922)。

## KubeCon 上的圆桌

### 云原生与 Kubernetes 可观测性圆桌：现状综述

这场圆桌由来自 [Datastax](https://www.datastax.com/resources/ebook/getting-started-nosql-and-apache-cassandra)/InfoQ 的 Rags Srinivas 主持，汇集了可观测性领域的一些顶尖思考者，讨论的话题包括：

- 在可观测性的语境下，取证（forensics）意味着什么？你如何为 unknown-unknowns 做准备？
- Kubernetes 的普及是在帮助 OpenTelemetry 的努力，还是让它更复杂？
- 可观测性技术如何融入文化？
- OpenTelemetry 如何应对边缘场景和不同的开发平台？
- 对那些认为「可观测性数据越多越好」的人，你会说什么？是否存在数据过多的临界点？
- 未来五年必须解决、目前最难的可观测性未解问题是什么？

#### 圆桌嘉宾给出了很有洞见的回答，例如：

- **可操作的可观测性**：可观测性洞察必须导向「你」去做某件事，让某件事变得更好。你需要问自己：我真的需要高级取证吗？你需要知道一切，还是可以为每个组件定义一组模式/方法论（比如 RED 指标）？
- **先插桩，再问问题**：数据不会凭空出现，是有人插了桩；但现在你可以调出那些你当时没预料到会有用的数据。
- **Kubernetes 既是助力也是阻力**：Kubernetes 让复杂系统更容易搭建，这也给可观测性带来更大压力。servicemesh 与 sidecar 在 Kubernetes 旁边的采用，也加速了分布式追踪的普及。
- **可观测性采用的障碍**：未来五年可观测性需要解决的最大挑战是文化性的。许多公司至今没有做任何监控（尽管[他们可能以为自己做了](https://twitter.com/dnsmichi/status/1448387537156911111)）。

## 圆桌：技术领域的女性——如何获得影响力

周三的 EmpowerUs 圆桌上，有一场热烈的讨论，谈女性在技术职场中面临的诸多挑战——她们在其中只占很小的比例。根据 [*The NewStack*](https://thenewstack.io/empowerus-at-kubecon-how-can-women-gain-influence-in-tech/) 的数据，技术岗位中女性的比例在 20% 出头到 30% 出头之间徘徊，而在专业开发者中女性占比不足 5%。

*The New Stack* 特稿编辑 Heather Joslyn 主持了这场会议，向圆桌嘉宾抛出了一些很好的启发式问题，目标是弄清女性如何在技术领域获得影响力。

- 在你工作过的组织里，你发现发挥影响力的最大障碍是什么？
- 你是否经历过「冒名顶替综合征」，对于避免那种感觉你有什么建议？
- 你如何在其他女性之间、以及组织内的盟友之间找到支持？
- 你们中有多少人觉得自己在职场遇到过无意识偏见？如果是，你如何决定何时指出它，以及在这种情形下你会怎么做？
- 你如何平衡「说出自己的感受」与「保持专业」？

### 圆桌嘉宾给出的一些建议包括：

- 在同事中培养盟友。
- 清楚自己能为一场对话带来什么优势（去掉自我怀疑）。
- 当被分派到超出你职责范围的任务时，重新调整对话的优先级（比如一位高级经理被要求替老板订午餐）。
- 参加 meetup 和其他场合，在那里你可以分享策略、扩大盟友的圈子。
- 如果你刚进入某个领域，尤其是技术领域，拥抱它，而不是觉得自己「不如别人」——我们一直都在学习。
- 知道在被弄得不适时你可以发声，但也知道你没有责任去教育那些说出「他者化」言论的人。

（*[圆桌嘉宾包括](https://chronosphere.io/learn/kubecon-cloudnativecon-north-america-2021-sneak-peek/)：Chronosphere 工程经理 [Elenore Bastian](https://chronosphere.io/learn/meet-the-chronosphere-team-elenore-bastian-engineering-manager/)；Google 研究分析师 Sophia Vargas；The New Stack 数字营销经理 Colleen Coll；以及 Arize AI 产品营销经理 Krystal Kirkland。）

回放链接可用时我们会分享。

## KubeCon 第二天 — 周四

### 周四主题演讲的亮点

能再次聚在一起……面对面，即使与新冠疫情前相比人数少一些，也感觉很好。谁知道这样一个曾经毫不起眼的概念会让人如此满足。

关于如何让 CNCF 保持新鲜与相关性，KubeCon 2020 联合主席、主题演讲嘉宾 Constance Caramanolis 讲了一些关于当下 CNCF 的尖锐但有建设性的事实：

- 今天 CNCF 里有非常多的项目（130 个以上！）。
- 项目通常很难用，给用户施加了很多负担，要求你成为深度专家。
- 当你采用一个项目后，再采用另一个项目时并不会得到多少「顺带的好处」。
- 是时候重新组织我们谈论「采用新 CNCF 项目」的方式了：与其简单问「我该不该采用项目 X？」，不如问那个信息量更大的问题——「我现在面临的最大问题是什么？」

另一位演讲嘉宾、Kasten 联合创始人兼 CTO Vaibhav Kamra 延续了类似的思路，他说，KubeCon 活动的增长本身（周三主题演讲中也提到）意味着云原生社区里的大多数人是新手。

他说，解法就是参与进来！

### SIG 更新！

- Security：加固指南（hardening guide）、pod security admission
- Release：新的 release managers、软件供应链安全（SLSA，对我来说这是个新缩写！）
- Storage：CSI Windows 在 1.22 转为 GA
- API expression：Server-side Apply 在 1.22 转为 GA
- Naming：已解散！由 [Inclusive Naming Initiative](https://inclusivenaming.org/) 接手（顺便说一句，包容性命名是我们非常关心的话题。如果你也感兴趣，可以看看 Chronosphere 的 Chris Ward 在 [All Things Open](https://2021.allthingsopen.org/sessions/reducing-negative-and-biased-language-in-documentation/?utm_campaign=meetedgar&utm_medium=social&utm_source=meetedgar.com) 的演讲）

## 分会场 — 第二天

### 分会场：指标的流式聚合 vs 批量聚合

Chronosphere 开发者关系工程师 Gibbs Cullen 做了一场演讲，题为「[Stream vs. Batch: Leveraging M3 and Thanos for Real-Time Aggregation](https://sched.co/lV29)」，其中她梳理了两种方式的优缺点。大约 45 人到场——按 2021 年的标准算相当可观。

这场分会场太好了，一位参会者专门走到展台说这是「我见过的关于可观测性的最好的演讲」。干得好，Gibbs！绝对值得一看。同时，这里有一些亮点：

Gibbs 通过两个知名的 Prometheus 远程存储方案 M3 与 Thanos 的视角，总结了「流式 vs 批量」之争。除概述流式与批量聚合之外，她还分享了：

- M3 通过 roll-up rules，借助 M3 Coordinator 与 M3 Aggregator 在内存中完成聚合。
- Thanos 通过 Prometheus recording rules，借助 Thanos Query 与 Thanos Ruler 完成批量聚合。
- 两个方案都用聚合来提升在规模下查询高基数指标的性能。
- 每种方式的优缺点。

{{< figure src="/images/posts/cncf/163-liveblog-kubecon-cloudnativecon-north-america-2021/01-stream-vs-batch.svg"
    caption="流式与批量聚合的差别不在目标，而在聚合成本落在哪一段：M3 把它前移到写入路径的内存聚合，Thanos 把它压在 recording rules 的周期性计算窗口上。" >}}

## KubeCon 第三天 — 周五

### 分会场：用 Temporal 与 M3 做 Kubernetes 运维

最后但同样重要，在 KubeCon 最后一天、最后几个时段之一（太平洋时间下午 3:25），Chronosphere 的 Matt Schallert 与 Temporal 的 Dominik Tornow 做了一场演讲，题为[用 Temporal 与 M3 做声明式与命令式的 Kubernetes 运维](https://kccncna2021.sched.com/event/lV5d/declarative-and-imperative-kubernetes-operations-with-temporal-and-m3-matt-schallert-chronosphere-dominik-tornow-temporal?iframe=no)。演讲中，两人从 Kubernetes 基础一路讲到如何为你的 Kubernetes 应用与集群打造可扩展、可靠的运维自动化。

你可以在 MeetingPlay 应用里看这场分会场的回放，这里先给一些亮点。

Dominik 讲的部分：

- 回答了「什么是 Kubernetes？」这个问题。结论：一个运维自动化平台。
- 定义了 controller 与 resource。
- 解释了 Temporal——一个用于可靠工作流执行的开源平台——如何保证你的工作流执行不会失败。
- 把场交给 Matt 来展示 Temporal 的实际运行。

Matt 的部分讲的是 Chronosphere 如何使用 Temporal，他解释了：

- [Chronosphere 的 Kubernetes Operator](https://chronosphere.io/learn/what-end-users-want-out-of-prometheus-remote-storage-a-comparison-of-m3-and-thanos/)如何让管理 [M3DB](https://m3db.io/)（Chronosphere 依赖的开源时间序列数据库）变得更容易。
- 关于检测与缓解：与其把自己限制在声明式模型里，不如把 operator 与 Temporal 工作流结合，从而兼得两者之长：
  - 你的检测循环仍然是声明式的，而实际的缓解步骤可以作为工作流以命令式方式执行。
- Matt 说：「这就是我们在自己的 Operator 里做的事，我们对它非常满意。」

去看我们关于 KubeCon 2021 的最后一篇帖子，它（配图）总结了[这场线下活动的六个关键收获](https://chronosphere.io/learn/kubecon-2021-top-takeaways/)。

---

## 总结

- **时序爆炸是乘法而不是加法**：50 × 200 × 20 × 5 × 30 得到 3000 万。这意味着控制基数不能靠「少采一点」，而要动乘数里的某一项——减少端点维度、合并状态码、压缩直方图桶，或改用流式聚合把聚合从查询时前移到写入时。
- **OpenTelemetry 在 2021 年底已三信号齐备但不齐级**：Traces 是 GA，Metrics 与 Logs 仍是 beta，且 Metrics 明确对齐 Prometheus remote-write——这条兼容性决定了迁移期能否与既有 Prometheus 生态并存。
- **CNCF 的叙事重心从「项目数量」转向「项目可用性」**：130+ 个项目、难用、要求深度专家、项目之间不互相赋能，这是官方在主题演讲里承认的问题；「我现在最大的问题是什么」这个提问方式，是对「该采用哪个项目」的直接替代。
- **声明式与命令式不是二选一**：Chronosphere 的做法是把检测（应当持续收敛、天然适合声明式）与缓解（步骤明确、天然适合命令式工作流）拆开，用 Temporal 承载后者。这个划分比「全都声明式」更贴近真实运维。
- **两个 1.22 的 GA 时间点值得记**：CSI Windows 与 Server-side Apply 都在 1.22 转 GA；Naming SIG 在同一时期解散，工作移交 Inclusive Naming Initiative。
- 适用边界：这是厂商视角的现场报道，Chronosphere 相关段落（融资、产品、theCube 采访）带有明显的自家宣传色彩；技术要点（基数推导、流式 vs 批量、Temporal 用法）可以独立采信。
