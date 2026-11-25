# 如何拿下 Prometheus 认证助理（PCA）考试

> 原文标题：How to ace the Prometheus Certified Associate (PCA) exam
> 原文链接：https://www.cncf.io/blog/2024/11/07/how-to-ace-the-prometheus-certified-associate-pca-exam/
> 发布日期：2024-11-07
> 原文作者：Giorgi Keratishvili

---

## 核心要点

- PCA 是 CNCF 第一门采用**多选题**形式的认证，定位与前专业级（pre-professional）的 KCNA、KCSA 相当，考纲中 **PromQL 占 28%**、Prometheus 基础占 20%、可观测性概念与告警看板各占 18%、埋点与 exporter 占 16%。
- 考试为线上监考（PSI），**90 分钟 60 题**，官方定价 **250 美元**，Black Friday 或 KubeCon、Open Source Summit 等活动前后常有折扣。
- 强烈建议**提前 30 分钟**进入考试流程，因为要完成证件核验与房间环境检查。
- 备考重点不是背 API，而是三件事：PromQL 的选数/速率/聚合/直方图、Alertmanager 的路由与分组、以及 node_exporter 与 blackbox_exporter 这类 exporter 的用法。
- 作者给出的难度排序：**KCNA / CGOA / CKAD / PCA / KCSA / CKA / CKS**；考后 **24 小时内**出成绩。
- 免费备考资源以 GitHub 上的社区笔记为主（walidshaari、edgarpf、Al-HusseinHameedJasim 三个仓库），付费可选 KodeKloud 与 PromLabs 的课程。

## 导读

这是一篇备考经验帖，不是知识点教程。它的价值在于把「考什么、怎么算分、流程上会踩什么坑」讲清楚了：考纲的五块内容与权重、多选题这种新题型意味着什么、PSI 监考的进场时间要求、以及作者自己用过的免费与付费资料清单。文章后半段还顺手把可观测性三大支柱、SLA/SLO/SLI、push 与 pull 的区别这些高频考点做了一遍速记。如果你打算考 PCA，这份材料适合当作复习提纲来对照，而不适合当作唯一教材。

---

## 引言

如果你在过去的 **10 年**里做过 **Kubernetes 生产系统**，需要查看 Pod 或应用的可用性、资源消耗、HTTP 错误率，并且需要在一段时间内持续观测这些指标，那你很可能用过 **Prometheus** 和 **Grafana** 这套组合。如果你想扩展自己在**可观测性**与**监控**方面的知识，这门考试正好适合你——因为它不只考 Prometheus，还考 SLA、SLO、SLI 这类通用概念、如何组织告警，以及可观测性的最佳实践。

除此之外，Prometheus 是继 Kubernetes 之后最早加入 CNCF 的开源项目之一，此后一直是容器化环境中监控与可观测性最受青睐的工具之一。它还与其他开源项目结合，例如用于可视化的 **Grafana** 和用于可观测性的 **OpenTelemetry**，对整个行业影响深远。

## 谁应该考这门认证？

如上所述，我们大多数时候是在 Kubernetes 或容器化环境里见到 Prometheus，但它并不局限于容器场景。总的来说，只要我们有生产系统，就一定需要某种监控工具。**如果没有可观测性，我们就是盲的**——而出问题只是时间问题，真出问题时，你会庆幸自己能看到更多、并且及时看到全部。

至于适合的人群：**系统管理员 / 开发 / 运维 / SRE / 管理者 / 平台工程师**，或者任何在生产环境上做事的人，都应该考虑它。

## 考试形式与 PSI 监考提示

那么，是不是已经热血沸腾、迫不及待想发现系统里的任何性能退化、并且想通过考试了？那在抵达这一步之前，我们还有很长的路要走。首先需要理解它和 **CKAD**、**CKA**、**CKS** 相比是哪种考试。这是 CNCF 第一门采用**多选题**的考试，而与其他多选题考试相比，我得说它并不轻松。不过它仍被归类为前专业级（pre-professional），与 **KCNA** 和 **KCSA** 同级。

这门考试在线进行，监考方式与其他 Kubernetes 认证类似，由 **PSI** 承办。作为一个在 PSI 上考过 15 次以上的人，我可以告诉你，每次都是一段新的旅程。我**强烈建议提前 30 分钟**进入考试，因为要做证件预检，还要检查你所在的房间是否符合考试要求。请查阅这两个链接：[**考试规则**](https://docs.linuxfoundation.org/tc-docs/certification/lf-handbook2/exam-rules-and-policies)与 [**PSI 门户指南**](https://docs.linuxfoundation.org/tc-docs/certification/lf-handbook2/taking-the-exam)。

你有 **90 分钟**回答 **60 道题**，一般来说时间够用。要做好遇到一些相当刁钻题目的准备。我标记了几道题留待复查，也建议你这么做，因为有时候你能在下一道题里找到提示或部分答案，这样就能回头参考那些题。关于价格，考试费用是 **250 美元**，但在 Black Friday 促销期间，或者 KubeCon、Open Source Summit 这类 CNCF 活动临近的日期，**经常**能碰到**折扣**。

## 学习路径

到这里，我们已经明白自己报名的是什么，也准备好投入时间训练了，但该从哪里开始？在考这门认证之前，我在 Kubernetes 及其生态方面有不错的经验，也用过 Prometheus，但只限于自己需要的部分。我没有深入钻研，不过仍然从这门考试里学到了很多。

我们来拆解一下**考试领域与能力要求**：

```
**Observability Concepts 18%**
    Metrics
    Understand logs and events
    Tracing and Spans
    Push vs Pull
    Service Discovery
    Basics of SLOs, SLAs, and SLIs

**Prometheus Fundamentals 20%**
    System Architecture
    Configuration and Scraping
    Understanding Prometheus Limitations
    Data Model and Labels
    Exposition Format

**PromQL 28%**
    Selecting Data
    Rates and Derivatives
    Aggregating over time
    Aggregating over dimensions
    Binary operators
    Histograms
    Timestamp Metrics

**Instrumentation and Exporters 16%**
    Client Libraries
    Instrumentation
    Exporters
    Structuring and naming metrics

**Alerting & Dashboarding 18%**
    Dashboarding basics
    Configuring Alerting rules
    Understand and Use Alertmanager
    Alerting basics (when, what, and why)
```

乍看之下这份清单可能显得太简单、太容易；但要理解更高层的概念，我们必须先打好可观测性的基础。

> 💡 **译注**：注意考纲里 PromQL 只占 28%，但它是唯一一块「必须动手写」的内容——选数、`rate()`、按时间与按维度聚合、直方图、二元运算符，这些不是记住定义就能答对的。其余四块偏概念理解，复习时容易产生「都看过」的错觉，实际答题却卡在细节（比如 push 与 pull 的适用边界、SLO 与 SLA 的因果关系）。所以 28% 的权重大概率对应着最高的失分率。

## 理解可观测性

可观测性是衡量「能从系统的外部输出推断出多少内部状态」的尺度。在系统工程与 IT 运维的语境里，可观测性对诊断问题、确保系统各部分按预期工作至关重要。

## 可观测性的支柱

- 日志（Logs）：不可变的记录，描述一段时间内发生过的离散事件。日志适合在事件发生后理解系统里到底发生了什么。
- 指标（Metrics）：在一段时间区间内度量系统某个方面的一些数值。指标对理解系统性能、以及做跨时间的对比至关重要。
- 链路（Traces）：请求流经系统时完整路径或事件序列的记录。链路追踪有助于弄清请求如何在系统中传播，以及延迟或问题出在哪里。

## 需要记住的一些关键概念

- **SLA（Service Level Agreement，服务等级协议）**：SLA 是你与客户或用户之间建立的约定，定义了他们可以期待的服务水平。
- **SLO（Service Level Objective，服务等级目标）**：SLO 是你的团队为满足 SLA 必须达成的具体、可度量的目标。它们代表你力求达到的性能指标。
- **SLI（Service Level Indicator，服务等级指标）**：SLI 是反映系统实时性能的实际指标或测量值。它们用来评估对 SLO 的符合程度。
- **Pull（拉取）**：指标抓取由 Prometheus 发起。Prometheus 按固定间隔查询目标端点来采集指标。
- **Push（推送）**：指标由应用发布到某个端点（例如 Pushgateway）。这种方式允许应用在指标产生时就推出去。
- **Trace（链路）**：一条 trace 表示一系列操作，它们共同构成一个由应用及其各组成服务处理的唯一事务。Trace 有助于理解请求的流向，并定位瓶颈或问题。
- **Span（跨度）**：在链路追踪的语境里，span 表示一条 trace 中的单个操作，它提供该操作的时长与上下文等详细信息。
- **规则类型**：Prometheus 里有两类规则。**记录规则（recording rules）**用于预计算那些经常用到或计算代价高昂的表达式；**告警规则（alerting rules）**让你用 PromQL 查询来定义告警条件。
- **元监控（Meta-Monitoring）**：理解元监控的概念，即监控 Prometheus 实例自身。

{{< figure src="/images/posts/cncf/1015-how-to-ace-the-prometheus-certified-associate-pca-exam/01-push-vs-pull.svg"
    caption="Push 与 Pull 的取舍：拉取模式下由 Prometheus 主动轮询目标，抓取失败本身就是目标失活的信号；推送模式下应用把指标送到接收端，适合短生命周期与批量任务，但「没收到」不再等于「目标挂了」。" >}}

## 关键学习目标

- **PromQL**：PromQL 是核心。你可以[在这里](https://prometheus.io/docs/prometheus/latest/querying/examples/)用指标检验自己的技能，并[在这里](https://prometheus.io/docs/introduction/overview/#architecture)深入了解 Prometheus 的基本系统架构。此外，在[这里](https://prometheus.io/docs/prometheus/latest/querying/functions/)掌握 Prometheus 基本函数。
- **AlertManager**：你需要理解 AlertManager 及其功能，这很关键。在[这里](https://prometheus.io/docs/alerting/latest/alertmanager/)了解 AlertManager 的特性，在[这里](https://prometheus.io/webtools/alerting/routing-tree-editor/)可视化你的 AlertManager 路由。
- **Exporters**：熟悉 node\_exporter 与 blackbox\_exporter 这类 exporter。

你可以通过下面这些 GitHub 仓库自由探索与学习 PCA 认证及相关主题，这些也是我用过的：

- [walidshaari/PrometheusCertifiedAssociate](https://github.com/walidshaari/PrometheusCertifiedAssociate)
- [edgarpf/prometheus-certified-associate](https://github.com/edgarpf/prometheus-certified-associate)
- [Al-HusseinHameedJasim/prometheus-certified-associate](https://github.com/Al-HusseinHameedJasim/prometheus-certified-associate)
- <https://github.com/edgarpf/prometheus-certified-associate>

如果你想要结构化、体系化的 PCA 备考，可以考虑投入 KodeKloud 的付费课程，他们提供练习环境，我在备考时用过，帮助很大：

- [KodeKloud PCA Certification Course](https://kodekloud.com/courses/prometheus-certified-associate-pca)
- <https://training.promlabs.com/trainings/>
- <https://robustperception.teachable.com/p/introduction-to-prometheus>

## 结论

与其他认证相比，这门考试并不简单。我会这样排序：**KCNA/CGOA/CKAD/PCA/KCSA/CKA/CKS**。考完试后，你会在 24 小时内收到评分，通过之后的感觉相当不错。总的来说，希望这些内容对你有帮助 🚀

---

## 总结

- **把它当作「概念 + PromQL」的考试，而不是「Prometheus 操作」的考试。** 60 道多选题里没有集群可操作，能写对 PromQL 与理解 Alertmanager 路由是硬功夫，其余靠概念辨析。
- **权重决定时间分配。** PromQL 28% 是最大单块，其次是 Prometheus 基础 20%、可观测性概念与告警看板各 18%、埋点与 exporter 16%。按比例分配复习时间，比平均用力更划算。
- **流程上的坑比知识点更容易踩。** 提前 30 分钟进场做证件与房间检查、遇到不确定的题先标记留待复查——这两条是作者用 15 次 PSI 经验换来的。
- **免费资源够用，付费资源买的是练习环境。** 三个社区 GitHub 仓库覆盖考纲，KodeKloud 与 PromLabs 的价值主要在于能动手练 PromQL 和实验场景。
- **考试只是起点。** 文中列出的 SLA/SLO/SLI、push 与 pull、recording rule 与 alerting rule，这些概念在真实生产里比在考卷上更重要；考完还记得它们，才算真的学到了。
