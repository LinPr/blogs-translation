# 2024 可观测性趋势与预测：CI/CD 可观测性入选，成本飙升出局

> 原文标题：Observability trends and predictions for 2024: CI/CD observability is in. Spiking costs are out.
> 原文链接：https://grafana.com/blog/observability-trends-and-predictions-for-2024-ci-cd-observability-is-in-spiking-costs-are-out/
> 发布日期：2024-01-09

---


## 核心要点

- 2024 年，我们预期 profiling 会正式成为 OpenTelemetry 中的一个受支持信号，与 traces、metrics、logs 并列
- 虽然我们在开源可观测性方面的进展会成为我们 2024 年持续工作的催化剂，但地平线上还有更多创新
- 例如，如果你的应用因为数据库查询失败而出现 500 错误，你需要快速定位错误发生在哪个数据库、数据库内部是什么失败了、它运行在哪里，以及如何修复
- 从 AI 到 OTel，2023 年对开源可观测性来说是具有变革性的一年
- 2024 年哪些可观测性趋势在他们的「入选」名单上

## 导读

2024 年，我们预期 profiling 会正式成为 OpenTelemetry 中的一个受支持信号，与 traces、metrics、logs 并列；虽然我们在开源可观测性方面的进展会成为我们 2024 年持续工作的催化剂，但地平线上还有更多创新；例如，如果你的应用因为数据库查询失败而出现 500 错误，你需要快速定位错误发生在哪个数据库、数据库内部是什么失败了、它运行在哪里，以及如何修复。全文分 6 个小节展开。

---

> *注：如果你想进一步了解可观测性行业今天在哪里、将往哪里去，请查看* *[Grafana Labs 2024 可观测性调研](https://grafana.com/observability-survey/?pg=blog&plcmt=body-txt) 的最终结果**。*

从 AI 到 OTel，2023 年对开源可观测性来说是具有变革性的一年。虽然[我们在开源可观测性方面的进展](https://grafana.com/blog/2023/12/21/open-source-at-grafana-labs-in-2023-year-in-review/?pg=observability-trends-and-predictions-for-2024-ci-cd-observability-is-in-spiking-costs-are-out&plcmt=in-text)会成为我们 2024 年持续工作的催化剂，但地平线上还有更多创新。

我们请七位 Grafanista 分享他们的预测：2024 年哪些可观测性趋势在他们的「入选」名单上。以下是他们的说法：

## 可观测性中的 AI：对用在哪、什么时候用、怎么用更加审慎

AI 在 2023 年无处不在。但炒作带来承诺，而承诺必然会带来失望。以现实的视角看待[可观测性中的 AI](https://grafana.com/blog/2023/08/28/generative-ai-at-grafana-labs-whats-new-whats-next-and-our-vision-for-the-open-source-community/?pg=observability-trends-and-predictions-for-2024-ci-cd-observability-is-in-spiking-costs-are-out&plcmt=in-text)至关重要 —— 要理解 AI 虽有潜力彻底改变这个领域，但它并非万能药。这就是为什么 2024 年会是可观测性从业者学会在人类专业判断与 AI 驱动自动化之间取得恰当平衡的一年。

今年，可观测性中的 AI 将由时间与成本节约驱动。用户会寻找更审慎的解决方案，通过自动化例行流程来抽象掉耗时任务。我们不会看到 AI 抢走 SRE、DevOps 专家或工程师的工作。相反，AI 会更像一件可信的工具，通过信号关联、异常检测、根因分析和性能优化来快速理解系统。AI 驱动的工具会释放宝贵的人力资源，让团队专注于系统管理中更具战略性与创造性的方面。

*—— Marc Chipouras，Grafana Labs 工程高级总监/CTO 办公室*

## 降低可观测性成本：更好的预算管理，更少的意外

在公司仍面临经济逆风 —— 以及不确定性 —— 的情况下，CIO 和 IT 领导者会继续[收紧支出](https://grafana.com/blog/2023/11/14/grafana-cloud-cost-management-tools-for-metrics-logs-and-more/?pg=observability-trends-and-predictions-for-2024-ci-cd-observability-is-in-spiking-costs-are-out&plcmt=in-text)。这段旅程充满挑战，尤其是与衡量成本、把成本归因到团队与服务、然后排定成本优化工作的优先级有关的部分。对提供 SaaS 服务的公司来说，建立足以随时间跟踪的合适指标（通常依赖于服务本身）会越来越重要 —— 例如按服务计算的「单位成本」（也就是一个「服务单位」要花多少钱，而单位可以是例如「qps」）。

*—— JuanJo Ciarlante，Grafana Labs Principal Engineer*

## FinOps：内建更多财务可观测性能力

随着公司继续为影响力与效率优化 IT 预算，我们会在 FinOps 领域看到更数据驱动的方法。与运维的其他方面一样，数据采集、组织与分析是关键。利用现代可观测性工具的能力，会让早期采用者在管理与优化支出上获得关键优势。

额外的好处是，这也会让公司能把成本中心与利润中心更紧密地关联起来。通过使用来自实际生产系统的实时数据，公司最终会构建起「是什么让公司和业务运转」的整体理解。成功的企业将能理解自己为什么、在哪里花钱（云上和本地），从而做出深思熟虑、信息充分的选择与取舍，避免在那些创造收入的领域省得过头这样的陷阱。

*—— Richard "RichiH" Hartmann，Grafana Labs 社区总监/CTO 办公室*

## 应用与基础设施可观测性在开源领域走向融合

随着分布式架构与基础设施层次（EC2、Kubernetes、Lambda 等）日益复杂，把来自应用和基础设施两边的洞察结合起来，对识别并解决性能问题至关重要。例如，如果你的应用因为数据库查询失败而出现 500 错误，你需要快速定位错误发生在哪个数据库、数据库内部是什么失败了、它运行在哪里，以及如何修复。这是靠彼此孤立的「基础设施可观测性」和「应用可观测性」做不到的。

OpenTelemetry 正在应用可观测性领域引领方向，而 Prometheus 是基础设施可观测性领域无可争议的领导者。我们会看到两个项目紧密协作，把两个世界带到一起，为「运行可靠应用所涉及的一切」提供统一概览。Prometheus 项目已经在成为 OpenTelemetry 最佳指标后端的路上，未来我们会看到 OpenTelemetry 采纳[结合 OTel 与 Prometheus 二者之长](https://grafana.com/blog/2023/07/20/a-practical-guide-to-data-collection-with-opentelemetry-and-prometheus/?pg=observability-trends-and-predictions-for-2024-ci-cd-observability-is-in-spiking-costs-are-out&plcmt=in-text)的语义约定。现在，根据 Grafana Labs 2024 可观测性调研的早期结果，34% 的开发者以某种方式同时使用 OpenTelemetry 和 Prometheus —— 随着这两个项目继续交汇，这个比例还会上升。

*—— Goutham Veeramachaneni，Grafana Labs 产品经理*

## OpenTelemetry：持续 profiling 获得正式支持

OpenTelemetry 于去年 11 月达到 GA，这意味着我们已有三种信号被标记为稳定：traces、metrics，以及现在的 logs。2024 年，随着我们继续让更多工具稳定下来（例如语义约定、跨组件的一致配置），我们有望在云原生计算基金会（CNCF）启动毕业流程。

但我们将看到的最令人兴奋的创新领域之一是持续 profiling，我相信它会演变为 [OpenTelemetry 能力](https://grafana.com/blog/2023/12/18/opentelemetry-best-practices-a-users-guide-to-getting-started-with-opentelemetry/?pg=observability-trends-and-predictions-for-2024-ci-cd-observability-is-in-spiking-costs-are-out&plcmt=in-text)中一个关键方面。Profiling 即将迎来变革性进展，增强我们深入洞察应用性能的能力。2024 年，我们预期 profiling 会正式成为 OpenTelemetry 中的一个受支持信号，与 traces、metrics、logs 并列。这将为代码执行与资源利用提供粒度极细的视图。

*—— Juraci Paixão Kröhling，Grafana Labs Principal Software Engineer、OpenTelemetry maintainer*

## CI/CD 可观测性：用 OpenTelemetry 监控流水线

可靠的 CI/CD 流水线是每个现代项目的骨干，但对其过程的可视性很有限，往往需要人工检查和分析构建输出。这就是为什么 2024 年会有更多组织利用 OpenTelemetry 标准把可观测性带入 CI/CD 流水线，让软件交付过程完全可观测。重新定义 [CI/CD 可观测性](https://grafana.com/blog/2023/11/20/ci-cd-observability-via-opentelemetry-at-grafana-labs/?pg=observability-trends-and-predictions-for-2024-ci-cd-observability-is-in-spiking-costs-are-out&plcmt=in-text)的这一转变，将确保 CI/CD 流水线更可靠、长期保持良好性能、帮助识别 flakiness，并构建这样一个未来 —— 无论你的系统或可观测性方案是什么，你都能毫不费力地获得对软件交付过程的全景可见性。

*—— Dimitris Sotirakis，Grafana Labs Senior Software Engineer 与 Giordano Ricci，Grafana Labs Senior Software Engineer*

下图把七位 Grafanista 的预测按主题归类，可以看到它们大体围绕「成本」与「信号融合」两条主线：

```
  ┌─────────────────────────────────────────────────────────────┐
  │                    2024 可观测性趋势                          │
  └───────────┬─────────────────────────────────┬───────────────┘
              │                                 │
    ┌─────────▼─────────┐            ┌──────────▼───────────┐
    │   成本可控化        │            │    信号与工具融合       │
    ├───────────────────┤            ├──────────────────────┤
    │ · AI 只用在省时省工 │            │ · OTel × Prometheus   │
    │   的环节            │            │   应用 + 基础设施合一  │
    │ · 单位成本可跟踪    │            │ · profiling 成为       │
    │   (per-service)     │            │   OTel 第四类信号      │
    │ · FinOps 数据驱动   │            │ · CI/CD 流水线可观测   │
    │ · 成本归因到团队     │            │ · 语义约定走向统一      │
    └───────────────────┘            └──────────────────────┘
```

两条主线其实是同一件事的两面：信号越统一，越容易算清成本；成本越可算，越有动力统一信号。

> 💡 **译注**：文中「In / Out」是英语媒体年底常用的榜单式表达 —— 「In」指流行、值得投入的方向，「Out」指不再受追捧的做法。这里标题的意思是「CI/CD 可观测性成为新宠，而成本失控不再是可接受的状态」。另外注意 GA（General Availability）在 OTel 语境中特指某个信号或组件从实验状态转为稳定契约，一旦 GA，语义和 API 就受兼容性承诺约束，这与产品发布意义上的「正式版」含义接近但不完全相同。

*想进一步了解 Grafana Labs 在* *[开源](https://grafana.com/blog/2023/12/21/open-source-at-grafana-labs-in-2023-year-in-review/?pg=observability-trends-and-predictions-for-2024-ci-cd-observability-is-in-spiking-costs-are-out&plcmt=in-text)* *和* *[Grafana Cloud](https://grafana.com/blog/2023/12/26/grafana-cloud-2023-year-in-review/?pg=observability-trends-and-predictions-for-2024-ci-cd-observability-is-in-spiking-costs-are-out&plcmt=in-text)（我们全托管的可观测性平台）上的最新创新，请查看相关文章**。*

---

## 总结

**关键结论**

- 2024 年，我们预期 profiling 会正式成为 OpenTelemetry 中的一个受支持信号，与 traces、metrics、logs 并列
- 虽然我们在开源可观测性方面的进展会成为我们 2024 年持续工作的催化剂，但地平线上还有更多创新
- 例如，如果你的应用因为数据库查询失败而出现 500 错误，你需要快速定位错误发生在哪个数据库、数据库内部是什么失败了、它运行在哪里，以及如何修复

**行文脉络**

- 可观测性中的 AI：对用在哪、什么时候用、怎么用更加审慎
- 降低可观测性成本：更好的预算管理，更少的意外
- FinOps：内建更多财务可观测性能力
- 应用与基础设施可观测性在开源领域走向融合
- OpenTelemetry：持续 profiling 获得正式支持
- CI/CD 可观测性：用 OpenTelemetry 监控流水线

*（本段由正文结构与核心要点自动整理。）*
