# Grafana Cloud 中的全栈可观测性：更多连接、更丰富的上下文，面向人与 agent 的更快调查

> 原文标题：Full-stack observability in Grafana Cloud: More connections, richer context, and faster investigations for users and agents
> 原文链接：https://grafana.com/blog/full-stack-observability-with-knowledge-graph/
> 发布日期：2026-10-20

---


## 核心要点

- 把两者连起来，就给一次调查提供了从已部署组件到它所属服务、到负责它的团队、再到他们维护的指引的路线
- 你应该能把那些关系通过 Knowledge Graph 提供给你组织中的每个人
- 前端应用（正式可用）：Frontend Observability 把前端应用与面向用户的信号映射到它们背后的服务与基础设施
- Synthetic check（公开预览）：来自 Synthetic Monitoring check 的告警现在与服务健康并列出现，让你能发现问题并更快调查
- AI agent（公开预览）：Agent Observability 把你的 AI agent 与其依赖一并映射，让你看到它们如何与系统其余部分连接

## 导读

我们正在让 Knowledge Graph 演进成一项平台能力，在每一个 stack 中都可用，让你可以在整个 Grafana Cloud 上养护（curate）上下文。（全文分 1 个小节展开。）

---

传统上，Knowledge Graph 支持 [Grafana Cloud Application Observability](https://grafana.com/docs/grafana-cloud/observe-and-act/monitor-applications/application-observability-kg/introduction/?pg=full-stack-observability-with-knowledge-graph&plcmt=in-text)、[Kubernetes Monitoring](https://grafana.com/docs/grafana-cloud/observe-and-act/monitor-infrastructure/kubernetes-monitoring/?pg=full-stack-observability-with-knowledge-graph&plcmt=in-text)、Database Observability 与 Cloud Provider Observability。这些方案自动发现各自的实体（例如服务、pod 与 node），把这些实体及其关系映射到 Knowledge Graph 上。它们随后监控实体健康，并把这些[洞察](https://grafana.com/docs/grafana-cloud/platform/knowledge-graph/reference/insights-categories/?pg=full-stack-observability-with-knowledge-graph&plcmt=in-text)加到图上，从偏离动态基线到配置变更，全都标出来。

现在我们正在扩展这幅全栈图景，把你环境中的更多部分带进 Knowledge Graph：

- **前端应用**（正式可用）：[Frontend Observability](https://grafana.com/docs/grafana-cloud/observe-and-act/monitor-applications/frontend-observability/?pg=full-stack-observability-with-knowledge-graph&plcmt=in-text) 把前端应用与面向用户的信号映射到它们背后的服务与基础设施。
- **Synthetic check**（公开预览）：来自 [Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/observe-and-act/testing/synthetic-monitoring/?pg=full-stack-observability-with-knowledge-graph&plcmt=in-text) check 的告警现在与服务健康并列出现，让你能发现问题并更快调查。
- **更多 Google Cloud、AWS 与 Azure 云资源**（正式可用）：[Cloud Provider Observability](https://grafana.com/docs/grafana-cloud/observe-and-act/monitor-infrastructure/monitor-cloud-provider/?pg=full-stack-observability-with-knowledge-graph&plcmt=in-text) 现在映射你更多的 Google Cloud、AWS 与 Azure 资源，给出更完整的云基础设施图景。
- **AI agent**（公开预览）：[Agent Observability](https://grafana.com/docs/grafana-cloud/observe-and-act/agent-observability/?pg=full-stack-observability-with-knowledge-graph&plcmt=in-text) 把你的 AI agent 与其依赖一并映射，让你看到它们如何与系统其余部分连接。
- **Microsoft SQL Server 数据库**（私有预览）：[Database Observability](https://grafana.com/docs/grafana-cloud/observe-and-act/monitor-applications/database-observability/introduction/?pg=full-stack-observability-with-knowledge-graph&plcmt=in-text) 现在会发现 SQL Server 数据库并自动映射它们。

有了这些更新，你可以跨你技术栈的更多部分调查问题，从面向用户的应用一直到它背后的服务、数据库与基础设施。

## 超越遥测：在 Knowledge Graph 中获得更丰富的上下文

知道你的系统如何拼在一起很重要，但要有效地调查问题，你还需要你组织独有的上下文，包括哪些团队负责哪些服务、这些服务如何支撑你的产品与业务流程，以及你从过去的事故中学到了什么。

我们正在把更多这类上下文带进 Knowledge Graph，并让它对工程团队以及他们每天共事的 AI agent 都可用。

### 服务上下文：用 Grafana Cloud Service Center 把服务连接到它们的所有者

你的遥测描述的是实际在跑什么，而服务目录（service catalog）则用**你**组织理解的方式描述你的系统。把两者连起来，就给一次调查提供了从已部署组件到它所属服务、到负责它的团队、再到他们维护的指引的路线。

Knowledge Graph 与 [Grafana Cloud Service Center](https://grafana.com/docs/grafana-cloud/observe-and-act/alert-and-measure-reliability/service-center/?pg=full-stack-observability-with-knowledge-graph&plcmt=in-text) 的新集成（目前为私有预览）把这些连接带到图上，让你能在它们支撑的组件旁边看到服务归属、on-call 排班与 runbook。

例如，让我们看 Everyday Checking，一个由账户管理与卡片支付服务驱动的虚构银行应用。如果账户创建变慢了，你需要知道哪个部署受影响、哪个团队拥有它、谁在值班、以及在哪里能找到账户创建的 runbook。把所有这些信息连接在 Knowledge Graph 里，就给了工程师或 agent 一个有用得多的起点。

### 团队上下文：用 Grafana Assistant 添加自定义实体

你的团队知道一些任何自动发现过程都无法推断的事情。账户管理与卡片支付可能属于 Everyday Checking 应用。一组服务可能支撑某个特定的线上产品或业务流程。你应该能把那些关系通过 Knowledge Graph 提供给你组织中的每个人。

这就是我们构建[自定义实体与关系](https://grafana.com/docs/grafana-cloud/platform/knowledge-graph/configure/manage-entities-relations/?pg=full-stack-observability-with-knowledge-graph&plcmt=in-text#define-custom-entities-and-relations)的原因，它现在已正式可用。它们让你基于你的遥测定义规则、创建你需要的实体、把它们连接到 Knowledge Graph 的其余部分、并附上健康洞察。例如，如果多个服务共享标签 `product_line="everyday-checking"`，你可以用这个标签把它们归到一个新的 Everyday Checking 产品实体之下。

下图示意 Knowledge Graph 的扩展方向：自动发现 + 人工养护的上下文：

```
   ┌──────────────────────────────────────────────────────────────┐
   │ Knowledge Graph（平台能力，每个 stack 都可用）               │
   └───────▲──────────────────────▲───────────────────▲──────────┘
           │                      │                   │
   ┌───────┴───────────┐  ┌───────┴──────────┐  ┌─────┴────────────┐
   │ 自动发现（原有）  │  │ 自动发现（新增） │  │ 人工养护的上下文 │
   ├───────────────────┤  ├──────────────────┤  ├──────────────────┤
   │ Application Obs.  │  │ Frontend apps    │  │ Service Catalog  │
   │ Kubernetes Mon.   │  │  （GA）          │  │ （Service Center │
   │ Database Obs.     │  │ Synthetic checks │  │   集成，私有预览）│
   │ Cloud Provider    │  │  （公开预览）    │  │ · 服务归属        │
   │  Obs.             │  │ AI agents        │  │ · on-call 排班    │
   │                   │  │  （公开预览）    │  │ · runbook         │
   │                   │  │ 更多 GCP/AWS/    │  │                  │
   │                   │  │  Azure 资源（GA）│  │ 自定义实体与关系 │
   │                   │  │ SQL Server       │  │ （GA，用 Assistant│
   │                   │  │  （私有预览）    │  │  定义规则创建）   │
   └───────────────────┘  └──────────────────┘  └──────────────────┘
           │                      │                   │
           └──────────────────────┴───────────────────┘
                                  ▼
   ┌──────────────────────────────────────────────────────────────┐
   │ 每个实体上的 insights（从偏离动态基线到配置变更）            │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼
   调查路径示例（Everyday Checking 银行应用）
   账户创建变慢
     → 哪个部署受影响？（组件）
     → 属于哪个服务？（服务目录）
     → 哪个团队拥有？谁值班？（归属 + on-call）
     → runbook 在哪？（指引）
     → 工程师或 agent 的起点，而非猜测
```

> 💡 **译注**：这篇文章讲的是 Knowledge Graph 从"某个产品的附属功能"升级为"平台级能力"的过程，其中真正的技术洞见在最后一段：**遥测能描述"实际在跑什么"，但描述不了"这对我们组织意味着什么"**。展开几个点：① 这个区分非常关键。自动发现能推断出"有一个服务叫 account-service，它调用了 payment-gateway"——这是**物理事实**。但它推断不出"account-service 属于 Account Management 团队，是 Everyday Checking 这个产品的组成部分，`@alice` 在值班，runbook 在这个链接"。这些是**组织事实**，只存在于人脑和文档里。传统上这些知识的归宿是 wiki 和口口相传，结果就是每次事故都要重新问一遍"这是谁负责的"。② **Service Center 集成**把服务目录接进图里，这一步的价值是"**把调查从组件视角拉到业务视角**"。注意原文举的例子很具体：账户创建变慢 → 哪个部署 → 哪个团队 → 谁值班 → runbook 在哪。这条链条回答了 on-call 最消耗时间的五个问题，而且**每一个都不是遥测能回答的**。③ **自定义实体与关系**的设计很有意思——它基于**遥测中的标签**来构造实体，例如用 `product_line="everyday-checking"` 这个标签把多个服务归到一个产品实体下。这个选择很务实：它不要求你手工维护一份"哪些服务属于哪个产品"的清单（那必然腐化），而是**复用你已经在遥测里打的标签**作为单一事实来源。标签会随部署自动更新，所以这个映射关系也自动保持新鲜。④ 值得注意的**成熟度差异**：Frontend apps 与云资源是 GA，Synthetic checks 与 AI agents 是公开预览，SQL Server 与 Service Center 是私有预览。这个阶梯反映的是各数据源"实体识别"的难度——前端应用和服务之间有清晰的路由/域名关联，容易映射；而 SQL Server 这类数据库需要专门发现机制，还在早期。⑤ 一个贯穿全文的措辞值得留意：**"available to both engineering teams and the AI agents they work with"**。这句话点出了 Knowledge Graph 在当前时点的双重用途——它既是给人的导航结构，也是给 agent 的**上下文供给源**。回想 2015 篇（用 KG 做 RCA 的实验：有 KG 时 15/16 命中，无 KG 时 1/16），就能理解为什么 KG 的覆盖面扩大这件事，对 AI 调查能力的提升是**乘数级**的：agent 的推理能力不变，但可用的连接多了，能走的推理路径就多了。

---

## 总结

**关键结论**

- 把两者连起来，就给一次调查提供了从已部署组件到它所属服务、到负责它的团队、再到他们维护的指引的路线
- 你应该能把那些关系通过 Knowledge Graph 提供给你组织中的每个人
- 前端应用（正式可用）：Frontend Observability 把前端应用与面向用户的信号映射到它们背后的服务与基础设施

**行文脉络**

- 超越遥测：在 Knowledge Graph 中获得更丰富的上下文

*（本段由正文结构与核心要点自动整理。）*
