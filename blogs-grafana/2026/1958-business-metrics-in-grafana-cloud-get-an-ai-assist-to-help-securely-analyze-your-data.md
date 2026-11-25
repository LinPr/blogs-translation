# Grafana Cloud 中的业务指标：用 AI 辅助安全地分析你的数据

> 原文标题：Business metrics in Grafana Cloud: Get an AI assist to help securely analyze your data
> 原文链接：https://grafana.com/blog/business-metrics-in-grafana-cloud-get-an-ai-assist-to-help-securely-analyze-your-data/
> 发布日期：2026-04-08

---


## 核心要点

- 3. 可视化建议与改进：查询运行后，Assistant 分析返回的数据集（例如时间序列数据、分类排名）
- 事实上，根据我们的 2026 Observability Survey，如今有一半的组织使用可观测性工具来跟踪与业务相关的指标，例如安全性、合规、收入、订单跟踪、客户转化等
- 1. 自然语言查询翻译：用户不必手写复杂的 SQL join 与聚合，只需向 assistant 提出 prompt
- 你需要的一切都在这个公开 GitHub 仓库里：<https://github.com/mwimpelberg28/grafana_happiness
- 1. 找到你的 Grafana stack 所部署的 cluster

## 导读

3. 可视化建议与改进：查询运行后，Assistant 分析返回的数据集（例如时间序列数据、分类排名）；事实上，根据我们的 2026 Observability Survey，如今有一半的组织使用可观测性工具来跟踪与业务相关的指标，例如安全性、合规、收入、订单跟踪、客户转化等；1. 自然语言查询翻译：用户不必手写复杂的 SQL join 与聚合，只需向 assistant 提出 prompt。全文分 4 个小节展开。

---

对当今的现代企业而言，数据格局同时要求安全*与*灵活。

你需要把可观测性平台连接到丰富的专有数据集，而这些数据往往位于私有网络中，同时不牺牲安全性、也不去管理复杂的网络基础设施。你可能还要面对另一层复杂性：如何有效地查询和可视化这些数据。幸运的是，现代人工智能工具让这些过去颇为复杂的流程变得简单得多。

这正是 **Grafana Cloud 的 private data source connect（[PDC](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/private-data-source-connect/?pg=business-metrics-in-grafana-cloud-get-an-ai-assist-to-help-securely-analyze-your-data&plcmt=in-text)）** 真正闪光的地方：它提供了一种安全、优雅的方案，把业务指标与分析这类关系型数据直接带进你的 dashboard。这条安全连接还允许 Grafana Assistant 访问数据，借助 AI 的能力来可视化与查询你的数据。

在这篇博客中，我们会演示如何在 Grafana Cloud 中安全地访问这些私有数据，以及如何用我们的 AI assistant 把复杂的数据库查询翻译成人类可读的语言与可视化。

## 用 PDC、Assistant 与 Postgres 让业务分析变简单

可观测性诞生于让工程师对工作负载有更深可见性的需求，但它的用途范围正在迅速扩张。事实上，根据我们的 [2026 Observability Survey](https://grafana.com/observability-survey/?pg=business-metrics-in-grafana-cloud-get-an-ai-assist-to-help-securely-analyze-your-data&plcmt=in-text)，如今有一半的组织使用可观测性工具来跟踪与业务相关的指标，例如安全性、合规、收入、订单跟踪、客户转化等。

所以，虽然 Grafana Cloud 是由工程师为工程师打造的，它也足够强大、足够灵活，能满足广泛的需求，包括业务分析。本节我们会简要介绍上手所需的工具，并介绍一下我们将用来演示该功能的数据源。

### PDC 的能力

PDC 是企业级可观测性的关键特性。它在你的 Grafana Cloud 实例与托管在你私有网络内的数据源之间建立**安全、加密的私有连接**。

它的工作方式如下：一个轻量的 PDC agent 部署在你的私有网络中。该 agent 建立一条由客户自己掌控的、回到 Grafana Cloud 的 SSH 隧道，安全地路由所有查询。这个关键设计选择意味着：

- **安全优先**：你的数据库永远不会暴露到公网。流量端到端加密。
- **简单**：你无需应对管理 VPN、NAT 网关或复杂的网络层访问控制的复杂性。
- **可扩展**：该 agent 可部署为高可用，并可轻松扩展以满足查询需求。
- **本地体验**：你在 Grafana 中配置数据源，就像它运行在你私有网络的本地一样。

### PostgreSQL：超越 metrics 的分析

虽然像 [Prometheus](https://grafana.com/docs/grafana/latest/fundamentals/getting-started/first-dashboards/get-started-grafana-prometheus/?pg=business-metrics-in-grafana-cloud-get-an-ai-assist-to-help-securely-analyze-your-data&plcmt=in-text) 这样的工具对于抓取和查询来自基础设施与应用的时间序列 metric 不可或缺，但许多关键的业务洞察存在于关系型数据库中。PostgreSQL 对复杂查询、join 以及丰富数据集的强力支持，使它成为纯 metrics 可观测性的完美补充。

以 **World Happiness Report** 为例，这是一份[基于研究的全球报告](https://www.worldhappiness.report/)，按各国民众自述的幸福感对国家排序，并探究这些差异背后的社会与经济因素。这个数据集充满关系型上下文：国家、年份、人均 GDP、预期寿命、社会支持。可视化这些数据需要复杂的查询，而这些查询用针对 metrics 优化的传统数据源并不容易完成。

通过 PDC 连接 PostgreSQL，你可以：

- 查询关系型数据，例如业务指标、客户调研结果或丰富的时间序列数据
- 执行复杂的 join，用上下文数据丰富时间序列 metric
- 在 Grafana dashboard 中直接释放深度分析能力

### Grafana Assistant：用自然语言查询数据

[Grafana Assistant](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/?pg=business-metrics-in-grafana-cloud-get-an-ai-assist-to-help-securely-analyze-your-data&plcmt=in-text) 是我们专为 Grafana Cloud 打造的 LLM。它是一个极有价值的 AI 驱动特性，能显著加速 dashboard 创建过程，因为它让你可以借助自然语言 prompt 快速生成复杂查询并改进可视化。

在本次演示中，Grafana Assistant 被用来快速构建和微调预置 dashboard，展示了它如何把原始 PostgreSQL 数据迅速转变为有意义的、以幸福感为主题的可视化。

## 从 PostgreSQL 生成 AI 驱动的 dashboard

当通过 PDC 连接像 PostgreSQL 这样丰富的数据源时，Assistant 充当你的分析目标与所需 SQL 之间的智能翻译器。

Assistant 与 PostgreSQL 数据源协作的方式如下：

1. **自然语言查询翻译**：用户不必手写复杂的 SQL join 与聚合，只需向 assistant 提出 prompt。例如：*"Show me the trend of 'Life Ladder' score over time for the top 5 happiest countries in 2024."*
2. **SQL 生成**：AI 处理该 prompt，理解所连接 PostgreSQL schema 的结构（例如表名、`Life Ladder`、`country_name, year` 之类的列名），并自动生成获取数据所需的精确 SQL 查询。
3. **可视化建议与改进**：查询运行后，Assistant 分析返回的数据集（例如时间序列数据、分类排名）。随后它建议最合适的可视化类型（例如趋势用[时间序列面板](https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/visualizations/time-series/?pg=business-metrics-in-grafana-cloud-get-an-ai-assist-to-help-securely-analyze-your-data&plcmt=in-text)，排名用[柱状图](https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/visualizations/bar-chart/?pg=business-metrics-in-grafana-cloud-get-an-ai-assist-to-help-securely-analyze-your-data&plcmt=in-text)），并生成面板配置，包括坐标轴标签与图例。

这项能力大幅降低了可能并非 SQL 专家的用户的上手门槛，让他们能基于自己的私有关系型数据快速原型并部署复杂的分析型 dashboard。

## 自动化安装：面向安全可观测性的 Terraform 蓝图

为了演示这种现代可观测性模式，我们创建了一个完整的 Terraform 仓库，自动化整个安装过程。这份蓝图体现了为你的安全数据连接践行"[infrastructure as code](https://en.wikipedia.org/wiki/Infrastructure_as_code)"的原则。

你需要的一切都在这个公开 GitHub 仓库里：<https://github.com/mwimpelberg28/grafana_happiness>

该蓝图包含以下组件：

- **Amazon RDS PostgreSQL 实例**：在私有 Amazon VPC 内安全地供给，预加载了 World Happiness Report 数据集
- **PDC agent 部署**：PDC agent 部署在同一个私有 VPC 内，用于建立安全隧道并落实网络限制
- **Grafana Terraform provider**：用于以程序方式创建安全的 PostgreSQL 数据源，专门配置为通过 PDC 隧道路由查询
- **预置 Grafana dashboard**：一个开箱即用的 dashboard，包含用于可视化幸福感数据的 PostgreSQL 查询，其中包括：

  - 跟踪幸福感分数随时间变化的时间序列面板
  - 按关键指标为国家排名的柱状图
  - 把幸福感指标与人均 GDP、预期寿命等因素关联起来的表格

## PDC 与 PostgreSQL 上手

在开始部署 Terraform 配置之前，你需要在 Grafana Cloud 中配置连接凭据。这涉及创建一个 access policy 和一个 service account 来对 PDC agent 做认证。

### 安装说明

1. 找到你的 Grafana stack 所部署的 cluster。你将把它作为 Terraform 变量 `pdc_cluster` 的值。

下图示意 PDC 的连接拓扑：

```
      私有网络（你的 VPC）                     Grafana Cloud
   ┌───────────────────────────────┐      ┌──────────────────────┐
   │  ┌─────────────────────────┐  │      │                      │
   │  │ Amazon RDS PostgreSQL   │  │      │  Grafana             │
   │  │ World Happiness 数据集  │  │      │  ┌────────────────┐  │
   │  └───────────┬─────────────┘  │      │  │ dashboard      │  │
   │              │                │      │  └───────┬────────┘  │
   │              ▼                │      │          │           │
   │  ┌─────────────────────────┐  │ SSH  │  ┌───────▼────────┐  │
   │  │ PDC agent               │──┼─────▶│  │ Assistant      │  │
   │  │ （客户掌控的隧道端点）  │  │ 隧道 │  │ 自然语言→SQL   │  │
   │  └─────────────────────────┘  │      │  └────────────────┘  │
   └───────────────────────────────┘      └──────────────────────┘
        数据库不出公网，流量端到端加密        查询经隧道回源到私有网络
```

> 💡 **译注**：PDC 的设计取向值得留意——它把"连接"的方向反过来做了：不是让 Grafana Cloud 去访问你的网络（那需要开放入向端口、配 VPN/NAT），而是让**你的网络里跑一个 agent，主动向 Grafana Cloud 建立出向隧道**。这样安全边界完全收在你这一侧，Grafana 侧不需要任何关于你内网的入向规则，也就不用把数据库暴露到公网。这个模式在 SaaS 产品里很常见（Tailscale、ngrok、各类 data connector 都是这个思路），好处是防火墙配置极简、合规审查容易过。第二个值得注意的点是这篇博客的选题：**用 PDC + Assistant 做"业务指标"分析**，而不是传统的 CPU/内存监控。这与它引用的调查数据相呼应——一半组织已经在用可观测性工具看收入、转化、合规这类业务数据。技术上没有新东西（Grafana 一直能连 Postgres），真正变化的是"谁来写查询"：Assistant 让不懂 SQL 的业务人员也能拿到图表。但要清楚它的能力边界——它生成的是**基于 schema 的 SQL**，schema 设计得差（没有合适索引、命名含糊），AI 也救不回来。

---

## 总结

**关键结论**

- 3. 可视化建议与改进：查询运行后，Assistant 分析返回的数据集（例如时间序列数据、分类排名）
- 事实上，根据我们的 2026 Observability Survey，如今有一半的组织使用可观测性工具来跟踪与业务相关的指标，例如安全性、合规、收入、订单跟踪、客户转化等
- 1. 自然语言查询翻译：用户不必手写复杂的 SQL join 与聚合，只需向 assistant 提出 prompt

**行文脉络**

- 用 PDC、Assistant 与 Postgres 让业务分析变简单
- 从 PostgreSQL 生成 AI 驱动的 dashboard
- 自动化安装：面向安全可观测性的 Terraform 蓝图
- PDC 与 PostgreSQL 上手

*（本段由正文结构与核心要点自动整理。）*
