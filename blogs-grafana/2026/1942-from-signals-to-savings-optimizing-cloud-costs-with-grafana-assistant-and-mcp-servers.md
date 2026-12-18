# 从信号到节省：用 Grafana Assistant 与 MCP server 优化云成本

> 原文标题：From signals to savings: Optimizing cloud costs with Grafana Assistant and MCP servers
> 原文链接：https://grafana.com/blog/from-signals-to-savings-optimizing-cloud-costs-with-grafana-assistant-and-mcp-servers/
> 发布日期：2026-03-13

---


## 核心要点

- 基于查看过去 30 天真实生产用量后发现的浪费，Assistant 自动更新了我的 values.yaml 文件
- 1. 部署 Grafana Kubernetes Monitoring Helm chart，采集 Kubernetes 成本优化所需的遥测数据
- 2. 可选地启用 Cloud Provider Observability，以便在你希望优化云成本时采集云基础设施与服务的指标
- 3. 把源码控制系统（例如 GitHub 或 GitLab）与 Grafana Assistant 通过 MCP 集成
- 4. 提示 Assistant 分析你的环境并识别节省成本的机会

## 导读

基于查看过去 30 天真实生产用量后发现的浪费，Assistant 自动更新了我的 `values.yaml` 文件。这个单一的自动化动作立刻应用了一项优化，实现了已识别出的数千美元级别的节省。（全文分 1 个小节展开。）

---

### 如何自己试一遍

上手上面这套方案只需要几步：

1. **部署 [Grafana Kubernetes Monitoring Helm chart](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/kubernetes-monitoring/configuration/helm-chart-config/helm-chart/?pg=from-signals-to-savings-optimizing-cloud-costs-with-grafana-assistant-and-mcp-servers&plcmt=in-text)**，采集 Kubernetes 成本优化所需的遥测数据。
2. **可选地启用 [Cloud Provider Observability](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/?pg=from-signals-to-savings-optimizing-cloud-costs-with-grafana-assistant-and-mcp-servers&plcmt=in-text)**，以便在你希望优化云成本时采集云基础设施与服务的指标。
3. **把源码控制系统**（例如 GitHub 或 GitLab）**与 [Grafana Assistant 通过 MCP 集成](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/configure/mcp-servers/?pg=from-signals-to-savings-optimizing-cloud-costs-with-grafana-assistant-and-mcp-servers&plcmt=in-text)**。
4. **提示 Assistant** 分析你的环境并识别节省成本的机会。

从那里开始，Assistant 可以帮你从原始遥测自动走向真实的成本节省。

### 把成本优化扩展到整个环境

在上面的示例中，我们聚焦于 Kubernetes 工作负载，但同样的工作流可以应用到你更广泛的基础设施上。你可以用 Grafana Assistant 分析并优化以下方面的成本：

- AWS、GCP 或 Azure 服务
- 云虚拟机
- 托管数据库
- 任何产生遥测并按用量计费的资源

只要有遥测的地方，Assistant 就能帮助识别低效之处，并把数据转化为可执行的改进。

## 下一步

Grafana Assistant 可以帮你在云原生环境中快速识别成本优化机会，而通过 MCP server 集成，它甚至可以直接在你的工具与代码中应用这些优化。但这只是可能性中的一个例子。

由于 MCP 是一个开放协议，Assistant 可以连接到范围广泛的外部系统。例如，你可以接入以下工具的 MCP server：

- **Cloudflare**：向 Assistant 提问类似"我的应用防护得怎么样？"，即可快速浮现关于安全与流量模式的洞察。
- **Jenkins**：提问"最新的 Jenkins pipeline 错误是什么？"，以排查近期的 CI/CD 失败。
- **LaunchDarkly**：提问"最近哪些 feature flag 有变化？"，以了解近期的功能发布或配置更新。

想更深入了解 Assistant 以及如何配置 MCP 集成，请查看我们的 [Assistant 文档](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/?pg=from-signals-to-savings-optimizing-cloud-costs-with-grafana-assistant-and-mcp-servers&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)** 是上手 metrics、logs、traces、dashboard 等能力最简单的方式。我们提供慷慨的永久免费套餐以及适配各种场景的付费方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

下图示意从遥测数据到成本节省的闭环：

```
   ① 采集                     ② 分析
   ┌────────────────────┐    ┌──────────────────────────────┐
   │ Kubernetes          │    │ Grafana Assistant            │
   │ Monitoring Helm     │───▶│ · 关联 30 天实际用量 vs 请求 │
   │ chart               │    │ · 定位浪费（request ≫ usage）│
   │ (+ Cloud Provider   │    └──────────────┬───────────────┘
   │   Observability)    │                   │
   └────────────────────┘                    │ ③ 通过 MCP 读取/改代码
                                             ▼
                              ┌──────────────────────────────┐
                              │ GitHub / GitLab (MCP server) │
                              │ 自动更新 values.yaml         │
                              └──────────────┬───────────────┘
                                             │ ④ 重新部署
                                             ▼
                              ┌──────────────────────────────┐
                              │ 实付账单下降 → 回到 ① 再观测 │
                              └──────────────────────────────┘
```

> 💡 **译注**：这个例子的关键在于"消费端不只读不写"。传统的可观测性工具止步于"告诉你哪里浪费了"——生成一份报告、一个 dashboard，然后等人去改配置。MCP（Model Context Protocol）让 Assistant 能调用外部系统，于是链路延伸到了"改 `values.yaml` 并提交"，把发现与修复之间的手工步骤压缩掉。同样的模式可以泛化：凡是"观测到问题 → 需要在另一个系统里做改动"的场景，都可以走 MCP。实务上需要注意的是**这类写操作必须有人工把关**：Assistant 生成的是配置变更，应走正常的 PR 评审流程，而不是直接落到生产集群，否则节省成本的自动化也可能变成一次事故的来源。

---

## 总结

**关键结论**

- 基于查看过去 30 天真实生产用量后发现的浪费，Assistant 自动更新了我的 values.yaml 文件
- 1. 部署 Grafana Kubernetes Monitoring Helm chart，采集 Kubernetes 成本优化所需的遥测数据
- 2. 可选地启用 Cloud Provider Observability，以便在你希望优化云成本时采集云基础设施与服务的指标

**行文脉络**

- 下一步

*（本段由正文结构与核心要点自动整理。）*
