# VictoriaMetrics Cloud 2026 Q1 有哪些新东西？Logs、MCP Server、更好的告警，还有……一个秘密项目

> 原文标题：What's New in VictoriaMetrics Cloud Q1 2026? Logs, MCP Server, Better Alerting, and... a Secret Project
> 原文链接：https://victoriametrics.com/blog/q1-2026-whats-new-victoriametrics-cloud/
> 发布日期：2026-04-21

---


## 核心要点

- 对 VictoriaMetrics Cloud 来说，2026 年 Q1 是我们迄今最忙碌的季度之一
- 对于 VictoriaMetrics Single-Node 部署，节省从最小档位的每月最高 6,000 美元起步，规模越大增长越明显
- 在 2025 年 Q2 上线的 Node Exporter、Kube State Metrics 和 cAdvisor 预设之外，现在的完整清单还包括以下目标的规则
- 在安全与合规方面，我们一直在全力推进 SOC 2 认证，现在已经非常接近了
- 控制台各处的各种 bug 修复

## 导读

**摘要**：2026 年 Q1 为 VictoriaMetrics Cloud 带来了多项重大更新，包括 VictoriaLogs 在 VictoriaMetrics Cloud 中正式可用（GA）、托管版 MCP Server 支持、新的可观测性成本计算器、扩充后的告警规则预设，以及更灵活的 webhook 通知。在这篇回顾中，我们介绍这些云上更新如何让你更轻松地管理日志、用 AI 助手查询指标、估算可观测性成本、配置告警工作流，并把告警接到 Grafana 之类的工具上。我们也会分享一些基础设施改进，比如 PrivateLink 在所有地域可用、分布式集群拓扑、增量备份、更强的安全控制，并展望 SOC 2 进展、Cloud 版 VictoriaTraces、更简单的 VPC 集成，以及未来的定价改进。（全文分 9 个小节展开。）

---

对 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 来说，2026 年 Q1 是我们迄今最忙碌的季度之一。我们交付了一件筹备已久的东西，跨过了几个基础设施里程碑，并开始为这套性能最强的可观测性栈接下来的演进清路。

最重磅的是：**VictoriaLogs 现在在 VictoriaMetrics Cloud 中正式可用（Generally Available）**——快速、高性价比、全托管的日志管理，与 VictoriaMetrics 秉持同一套设计哲学。除此之外，我们还通过**托管版 MCP Server** 让「用自然语言跟指标对话」变得容易得多；用**新的规则编辑器与长得多得预设目录**扩充了告警能力；支持**通过通用 webhook 发送通知**；并上线了一个带**成本计算器**的新产品页——计算器给出的结果连我们自己都吃了一惊。我们还有一些给在场工程师的基础设施说明，以及一个暂时还不方便命名的秘密项目。

如果你错过了我们的**季度直播更新（Quarterly Live Update）**，可以在这里观看完整录像：

让我们开始吧！

## VictoriaMetrics Cloud 中的 VictoriaLogs：正式可用

本季度的大新闻，是我们筹备已久的那件事：**VictoriaLogs 现在在 VictoriaMetrics Cloud 中正式可用**。

如果你还没看过完整的发布公告，可以[在这里](https://victoriametrics.com/blog/announcing-victorialogs-in-cloud/)阅读。
简单概括：VictoriaLogs 把让 VictoriaMetrics 广受欢迎的那套理念，这一次用到了日志管理上——性能、成本效率与易用性。在 VictoriaMetrics Cloud 中，这意味着你可以在几秒内就部署一个全托管的 VictoriaLogs 实例，自动备份、自动升级，所有运维细节都已由我们打理。

部署跑起来之后，**Explore** 区域提供你挖掘日志所需的一切：把日志随时间的分布可视化、按 [stream](https://docs.victoriametrics.com/victorialogs/keyconcepts/#stream-fields) 分组，并用 [LogsQL](https://docs.victoriametrics.com/victorialogs/logsql/) 直观地过滤、变换与聚合。UI 会用自动补全和查询美化来帮你，查询历史也会自动保存。

[](https://victoriametrics.com/blog/q1-2026-whats-new-victoriametrics-cloud/logs_overview.webp)VictoriaMetrics Cloud 中的 VictoriaLogs Explore 视图

你可以[注册 VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp?utm_source=blog&utm_medium=blog_post&utm_campaign=q1-2026-whats-new&utm_content=vlogs-free-trial)，用一个月免费试用亲自体验，无需信用卡。

现在，聊聊公告发出之后这几周我们新加的几样东西。

### 删除日志

我们新增的一个实用能力是**删除日志**。
这在若干真实场景中很有用：清除误写入的敏感数据，或者清理嘈杂、格式错误的日志条目。具体怎么用可以在 [VictoriaLogs 文档](https://docs.victoriametrics.com/victorialogs/#how-to-delete-logs)查看。

当然，请始终记住：删除操作可能耗时相当长，尤其是当 VictoriaLogs 里存有非常多的日志时。因此不建议频繁删除日志。这更多是应对那些例外情况，比如移除误写入的安全敏感数据。

### VictoriaLogs 的 Integrations

就像我们在[集成那篇文章](https://victoriametrics.com/blog/integrations-made-easy-with-victoriametrics-cloud/)里描述的，Integrations 给用户提供了一条快速、简单了解如何把不同技术接起来的路径。

**什么是 integrations？**

思路很简单：与其翻文档去琢磨怎么把工具拼起来，不如在控制台里直接拿到一步一步的引导。

现在这也覆盖了 VictoriaLogs。无论你是想通过 [OpenTelemetry](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/opentelemetry/) 发送日志，还是在 [Grafana](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/grafana/) 或 [Perses](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/perses/) 里可视化，集成向导都会用几次点击带你走完。

[](https://victoriametrics.com/blog/q1-2026-whats-new-victoriametrics-cloud/vlogs-integrations.webp)VictoriaMetrics Cloud 中的 VictoriaLogs 集成

除了上面提到的 OpenTelemetry、Grafana 与 Perses 集成，VictoriaMetrics Cloud 现在还包含易跟的指南，教你通过以下方式发送数据：

- [vlagent](https://docs.victoriametrics.com/victorialogs/vlagent/)
- [fluentbit](https://docs.victoriametrics.com/victorialogs/data-ingestion/fluentbit/)
- [Vector](https://docs.victoriametrics.com/victorialogs/data-ingestion/vector/)
- [Logstash](https://docs.victoriametrics.com/victorialogs/data-ingestion/logstash/)
- [Promtail](https://docs.victoriametrics.com/victorialogs/data-ingestion/promtail/)

[](https://victoriametrics.com/blog/q1-2026-whats-new-victoriametrics-cloud/vlagent.webp)VictoriaMetrics Cloud 中的 vlagent 集成

VictoriaLogs 部署支持多种发送数据的方式。

如果你在这些或其它 agent、格式上需要帮助，请不要犹豫，[告诉我们](https://docs.victoriametrics.com/victoriametrics-cloud/support/)！

### 文档

也许不那么炫，但始终重要：我们也确保 VictoriaLogs 有完善的文档。从[快速上手指南](https://docs.victoriametrics.com/victoriametrics-cloud/get-started/quickstart/)到[部署章节](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/victorialogs-tiers/)，我们的文档覆盖了日志入门所需的一切，并为各种场景给出了清晰的路径。

## 无需自行搭建：MCP Server 进入云端

说到把好方案搬到 VictoriaMetrics Cloud 上、让用户不必自己跑……那就来聊聊大家最近都在谈论的东西：`MCP`！

早在 2025 年 Q2，我们就[引入了 MCP Server 集成](https://victoriametrics.com/blog/q2-2025-whats-new-victoriametrics-cloud/#talk-to-the-cloud-mcp-server-integration)，让你可以通过任何支持 MCP 插件的 AI 助手（比如 Claude Desktop、Cursor 或 Visual Studio Code）用自然语言与指标交互。反馈很好，但当时的配置仍然需要你自己运行 MCP server。

现在这变了：我们部署了 **VictoriaMetrics Cloud 的托管版 MCP Server**，意味着你不再需要在本地或自己的基础设施里启动任何东西。只要拿到 Access Token，按控制台里 [AI Assistants](https://console.victoriametrics.cloud/integrations/ai-assistants?utm_source=blog&utm_medium=blog_post&utm_campaign=q1-2026-whats-new&utm_content=mcp-ai-assistants) 下的指南操作，几分钟内你就能跟自己的指标对话。

例如，如果你用的是 [Cursor](https://www.cursor.com/)，在 `Settings` -> `Cursor Settings` -> `MCP` -> `Add new global MCP server` 里，往 `~/.cursor/mcp.json` 文件加上这样的内容：

```
{
  "mcpServers": {
    "victoriametrics": {
      "url": "https://mcp-vm.victoriametrics.cloud/mcp",
      "headers": {
        "X-VM-Cloud-Access": "<YOUR_TOKEN>"
      }
    }
  }
}
```

你就不用再跟 dashboard 搏斗才能搞懂服务在怎么表现。就我而言，我是用 [Claude](https://claude.ai/download) 做的：

[](https://victoriametrics.com/blog/q1-2026-whats-new-victoriametrics-cloud/mcp.webp)VictoriaMetrics Cloud 中 MCP Server 的交互示例

这个 server 现在已开放，可以与你的 ~~token 吞噬者~~ AI 助手通信，负责查询指标、探索 label 与 time series、检查告警规则、分析 cardinality 等等。你在 VMUI 里能做的一切，现在都能通过自然语言完成。完整的能力清单可以在 [mcp-victoriametrics 仓库](https://github.com/VictoriaMetrics/mcp-victoriametrics)里查看。

我们也正在把同样的托管体验带到 **VictoriaLogs**，所以你很快就能用同样的方式向日志提问。敬请期待！

## 新产品门户：为性能而来，为省钱而留

我们上线了新的 [VictoriaMetrics Cloud 产品页](https://victoriametrics.cloud/?utm_source=blog&utm_medium=blog_post&utm_campaign=q1-2026-whats-new&utm_content=product-page)，它提供关键信息，帮助新用户做出明智决策、顺利上手 VictoriaMetrics Cloud。FAQ、集成、部署选项，以及一份关于 VictoriaMetrics Cloud 究竟哪里不同的正经拆解。我们注意到很多人是因为性能而来到 VictoriaMetrics——那是我们的立身之本。**但当我们开始做对比时，才发现成本效益也很惊人**。新页面想把这整个故事讲清楚。

于是我们加了一个新的**成本计算器**。

[](https://victoriametrics.com/blog/q1-2026-whats-new-victoriametrics-cloud/calculator.webp)VictoriaMetrics Cloud 成本计算器

### 我们是怎么做的（以及为什么它比看上去更难）

计算器建立在我们上个季度随[新的容量档位（Capacity Tiers）](https://victoriametrics.com/blog/new-tiers-in-victoriametrics-cloud-2025/)一起发布的基准测试之上，完整数字可以在[档位文档](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/victoriametrics-tiers/)里找到。这些基准给了我们一个扎实、可复现的对比基础。

从其它厂商那里拿到可比的数字就是另一回事了。定价页非常难写，难免会有不完整之处。
除此之外，读取成本会随查询模式剧烈变化，而有些厂商干脆没有公布足够的细节，无法做公平比较。

这就是为什么计算器是用我们做过的基准测试，对其它方案套用同样的参数来比较。

[](https://victoriametrics.com/blog/q1-2026-whats-new-victoriametrics-cloud/compare.webp)VictoriaMetrics Cloud 成本对比

有一点需要事先说明：**对比中涉及的每个可观测性平台，其功能集、SLA 与权衡取舍都各不相同**。这个计算器并不打算成为「哪个工具适合你」的最终结论。它的目的是帮你理解成本上的数量级差异，让你在做评估时拥有更好的背景信息。

> 💡 **译注**：这里说的「成本对比」指的是**在同等负载参数下的运行成本量级**，而不是「功能逐项打分」。可观测性平台的账单通常由活跃 time series 数、采样频率、保留期、查询量（尤其是大范围高基数查询）共同决定，计费维度各不相同；直接拿两家的月费比大小往往得出错误结论。所以文中强调「同样的参数」和「数量级（order of magnitude）」——先确认便宜/贵一个数量级，再谈细节。

### 数字说明了什么

说实话，结果连我们自己都吃惊。**对于 VictoriaMetrics Single-Node 部署，节省从最小档位的每月最高 6,000 美元起步**，规模越大增长越明显。这也正是我们一贯推荐把 Single-Node 作为多数用户的起点的原因：它更易运维，而且事实证明它极其省钱。

VictoriaMetrics Cluster [则是另一回事](https://victoriametrics.com/blog/new-tiers-in-victoriametrics-cloud-2025/#what-about-the-victoriametrics-cluster-version)。在规模化场景下它可能是正确选择，但它也更贵，而我们目前还没有对它有同等深度的基准测试。我们不想放入自己无法背书的数字，所以 Cluster 的对比暂未纳入计算器。将来也许会。

与此同时，如果你想看你这类工作负载的具体数字，计算器已经在产品页上线了。如果你想更深入，[注册免费试用](https://console.victoriametrics.cloud/signUp?utm_source=blog&utm_medium=blog_post&utm_campaign=q1-2026-whats-new&utm_content=calculator-free-trial)自己看看，无需信用卡。

## Access Token 的限额与用量更透明

如果你用 VictoriaMetrics Cloud 有一段时间了，大概同时接触过 **Access Tokens** 和 **API Keys**，也许还疑惑过两者到底有什么区别。简版回答是：

- `Access Tokens` 用于基于 token 的认证，让应用访问 VictoriaMetrics API，作用域限定在某个具体部署，权限为读、写或读写。
- 而 `API Keys` 用于对 [VictoriaMetrics Cloud API](https://docs.victoriametrics.com/victoriametrics-cloud/api/) 本身做认证，以编程方式管理你的账号与部署。

关于 Access Tokens 的更多内容可以看[文档](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/access-tokens/)。

现有功能已经提供了扎实的基础：创建带细粒度权限的 token、引导式集成示例，以及诸如 token 所有者和最后使用时间之类的元数据。最后这一点对审计陈旧 token 或发现被过度使用的凭证尤其方便。

本季度，我们在 `Access Tokens` 区域顶部加了一个**状态总览**，于是你现在一眼就能看到自己有多少 token、多少在用、套餐限额里还剩几个名额。

[](https://victoriametrics.com/blog/q1-2026-whats-new-victoriametrics-cloud/tokens.webp)Access Token 限额与用量总览

如果你快撞到 token 上限、需要更多，那个视图里就有直达[联系我们](https://victoriametrics.com/contact-us/?utm_source=blog&utm_medium=blog_post&utm_campaign=q1-2026-whats-new&utm_content=contact-us)的链接，下一步永远不会没人管。

我们相信这个小补充能消除一个出人意料地常见的困惑源——尤其是在跨团队、跨部署管理 token 的时候。

## 告警！新的规则编辑器与新预设

我们一直在告警能力上大力投入，还有一件更大的事情正在路上，只是现在还不方便公布。在它慢慢炖着的同时，本季度我们交付了几项值得一谈的实质改进。

### 预设现在就在你的部署里

之前，告警与 recording rule 预设是通过 Integrations 区域提供的，这意味着为某个具体部署做配置时要来回跳转。现在它们**直接从每个部署内的 Alerting Rules 菜单访问**，你可以在需要的地方就地浏览、挑选并应用预设，不必丢失上下文。

[](https://victoriametrics.com/blog/q1-2026-whats-new-victoriametrics-cloud/presets-in-deployment.webp)部署区域内的告警规则预设

### 通过 UI 创建、编辑与删除规则

你现在可以**通过 UI 里的新向导手动创建、更新与删除告警规则和 recording rule**。如果你曾手写过 Prometheus 规则 YAML，就知道那有多痛苦。这个向导尚未解决所有边界情况，但它是朝着「不必离开控制台、不必碰配置文件就能管理规则」迈出的有意义的第一步。我们知道这里还有很多工作要做，也真心希望听到你关于下一步改进什么的反馈。

### 通过 webhook 实现通用告警集成

我们还把 `System alerts` 的通知选项从邮件和 Slack 扩展到了通用 webhook。如果你的告警链路终点是任何能接受 HTTP POST 请求的东西，现在只要加上 webhook URL 就能直接接上。简单而灵活。更多关于通知的内容见[文档](https://docs.victoriametrics.com/victoriametrics-cloud/setup-notifications/)。

这样把 `System alerts` 路由到 [Grafana](https://grafana.com/docs/grafana/latest/alerting/configure-notifications/manage-contact-points/integrations/webhook-notifier/) 之类的系统就变得很容易。

### 长得多的预设清单

我们也大幅扩充了预设目录。在 2025 年 Q2 上线的 Node Exporter、Kube State Metrics 和 cAdvisor 预设之外，现在的完整清单还包括以下目标的规则：

Prometheus、Thanos、Cilium、HAProxy、Traefik、Mimir、Envoy、Loki、Tempo、Cortex、Vault、MinIO、Jaeger、Linkerd、cert-manager、Alloy、Promtail、Nomad、Caddy、Spinnaker、JVM 应用、Go 应用和 Python 应用。

以上这些都由 [Awesome Prometheus Alerts](https://samber.github.io/awesome-prometheus-alerts/) 驱动——这是 [samber](https://github.com/samber) 的一个出色开源项目，已经成为 Prometheus 生态里生产级告警规则的参考标准。它背后的社区完成了梳理、测试与维护这些规则的苦活，覆盖数十种技术。我们很自豪能站在他们的成果之上，只需几次点击就把它带进 VictoriaMetrics Cloud 控制台。

## 工程与基础设施说明

值得分享的并不都是新的 UI 功能。下面汇总本季度发生的基础设施与工程工作，给那些喜欢知道「底下在跑什么」的人。

毕竟……**VictoriaMetrics 是 `Made by Engineers for Engineers` TM**

### PrivateLink 现已在所有地域可用

AWS PrivateLink 现在在我们的**法兰克福地域**可用，从而完成了在所有 VictoriaMetrics Cloud 地域的铺开。如果你还不熟悉，[PrivateLink](https://aws.amazon.com/privatelink/) 让你通过私有的 AWS 网络连接访问 VictoriaMetrics Cloud，流量永远不会经过公网。这是安全意识强的团队与受监管环境的常见要求。

提醒一下：如果你需要我们尚未覆盖的地域，请[告诉我们](https://victoriametrics.com/contact-us/?utm_source=blog&utm_medium=blog_post&utm_campaign=q1-2026-whats-new&utm_content=contact-us)。
我们还计划在下个季度改进配置流程，让通过 VPC endpoint 的配置更加自动化。

> 💡 **译注**：PrivateLink 与「公网访问 + 白名单」的关键区别在于**控制面与数据面都不离开云厂商骨干网**：连接通过 VPC endpoint 建立，源 IP 落在你的私有网段内，因此既不需要开公网入口，也不依赖 TLS 之外的额外加固。对受监管场景（金融、医疗）来说，「数据不经过公网」本身就是一条可审计的合规证据，而不只是性能优化。

### 我们试了 Graviton（然后决定暂时不用……）

我们对迁移到 AWS Graviton 实例做了一轮深入评估，主要动机是降本。结果很有意思：Graviton 确实带来了我们预期的性能提升，但实例定价几乎完全抵消了这些收益，使得当下切换很难说得通。我们会持续关注这件事的演进，因为我们的目标始终是尽可能把节省让利给用户。

### 集群迁移到分布式拓扑

所有 VictoriaMetrics 集群现在都已迁移到[分布式（distributed）](https://docs.victoriametrics.com/helm/victoria-metrics-distributed/)版本，它以**蓝绿拓扑**运行。实践上，这意味着部署对滚动更新和基础设施变更的韧性显著更强：一侧保持在线，另一侧被更新，全程无停机。这是一项有意义的运维改进，让我们的集群日常更健壮。

下图示意蓝绿拓扑在一次滚动更新中的切换过程：

```
   ┌──────────────────────────────────────────────┐
   │ blue   承载全部流量 · 版本 vN                │
   └──────────────────────────────────────────────┘
                           │ ① 同步数据，green 追平到最新
                           ▼
   ┌──────────────────────────────────────────────┐
   │ green  只读同步中 · 已升级到 vN+1            │
   └──────────────────────────────────────────────┘
                           │ ② 切流：流量全部指向 green
                           ▼
   ┌──────────────────────────────────────────────┐
   │ green  承载全部流量 · 版本 vN+1              │
   └──────────────────────────────────────────────┘
                           │ ③ blue 排空后重建为 vN+1，转为备用
                           ▼
   ┌──────────────────────────────────────────────┐
   │ blue   转为备用 · 等待下一次更新             │
   └──────────────────────────────────────────────┘
```

### 增量备份

我们改变了所有部署的备份方式，从全量备份转向**增量备份**。我们不再每个周期都对全部数据做快照，而只存储自上次备份以来发生变化的部分。这减少了每次运行要搬运和存储的数据量。我们会在接下来几个月监控成本影响；如果数字像我们预期的那样好，它将直接反哺未来的定价改进。

## 其它更新

- **告警邮件现在把状态放在最前面。** 是 firing 还是 resolved，你不用打开邮件就能知道。再也不会因为一封把重要信息埋在后面的标题而心跳骤停。
- **更严格的密码要求。** 作为持续进行的安全加固工作的一部分，我们收紧了密码策略。你那边不需要做什么大动作，但值得了解。
- **PoC 效果非常好。** 衷心感谢本季度每一位与我们走过引导式 Cluster PoC 的用户。反馈非常棒，事实证明这是让团队正确上手、并确保方案真正贴合你工作负载的最佳方式之一。
  如果你还没申请，可以在 [victoriametrics.com/products/cloud/](https://victoriametrics.com/products/cloud/?utm_source=blog&utm_medium=blog_post&utm_campaign=q1-2026-whats-new&utm_content=poc-request) 申请。
- **文档改进。** 我们扩充了计费文档，并为实例的升级与降级补上了更清晰的说明——这两块我们已知是大家常有疑问的地方。
- 控制台各处的**各种 bug 修复**。

## 接下来

在安全与合规方面，我们一直在全力推进 **SOC 2 认证**，现在已经非常接近了。最后冲刺。我们也在继续简化把 VictoriaMetrics Cloud 接入你私有基础设施的方式，作为本季度 PrivateLink 工作的后续，会有更简单的 VPC 集成。

可观测性栈也在变大。我们正在启动 **VictoriaMetrics Cloud 版 VictoriaTraces** 的工作，把分布式追踪作为 metrics 与 logs 之后的最后一根支柱带进来。我们还在做一个秘密项目——事后看来，那显然是我们不能错过的。猜猜是什么，欢迎留言！

在平台方面，我们正在重新思考 Cluster 部署的规格与定价方式，转向**基于计算的模型**：你按贴合工作负载的方式使用资源，而不是被活跃 time series 数或摄取速率的上限所束缚。这会与控制台里对计算消耗更好的可见性一起落地，让扩缩容决策变得显而易见。我们也在改进计费，提供**透明的额度（credits）追踪**，让你可以在控制台里直接看到余额、消耗并追加购买。

一如既往，感谢你成为 VictoriaMetrics 社区的一员。你的反馈、bug 报告和功能请求，是我们持续朝正确方向前进的动力。

准备好试试我们本季度交付的一切了吗？
[注册 VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp?utm_source=blog&utm_medium=blog_post&utm_campaign=q1-2026-whats-new&utm_content=closing-free-trial)，首月免费，无需信用卡！

## 常见问题

**2026 年 Q1 VictoriaMetrics Cloud 最大的更新有哪些？** 2026 年 Q1 的 VictoriaMetrics Cloud 重大更新包括：VictoriaLogs 在 VictoriaMetrics Cloud 中正式可用、用于通过 AI 助手查询指标的托管版 MCP Server、新的可观测性成本计算器、改进的告警规则预设、新的告警规则编辑器、通用 webhook 通知、扩展的 access token 可见性，以及若干基础设施改进。

**VictoriaMetrics Cloud 中的 VictoriaLogs 是什么？** VictoriaMetrics Cloud 中的 VictoriaLogs 是一个全托管日志管理选项，围绕与 VictoriaMetrics 相同的性能、成本效率与易用性原则构建。在 2026 年 Q1，VictoriaLogs 在 VictoriaMetrics Cloud 中正式可用，支持日志探索、LogsQL、集成、文档，以及备份与升级等托管部署特性。

**MCP Server 如何改善 VictoriaMetrics Cloud 中的可观测性？** 托管版 MCP Server 让用户可以通过支持 MCP 的 AI 助手与指标交互，而无需在本地运行 server，从而改善 VictoriaMetrics Cloud 中的可观测性。团队可以用自然语言查询指标、探索 label 与 time series、检查告警规则、分析 cardinality，并更快地理解系统行为。

**可观测性成本计算器展示了什么？** 可观测性成本计算器帮助团队基于基准测试的假设，估算并比较运行 VictoriaMetrics Cloud 与其它可观测性选项的成本。它的目的是让团队更清楚地感知成本的数量级差异，尤其是在不同规模下评估高性价比的托管可观测性时。

**告警规则预设与告警规则编辑器有什么变化？** VictoriaMetrics Cloud 扩充了告警规则预设，并把它们直接移入每个部署的 Alerting Rules 菜单，使得在生产上下文中应用现成规则更容易。新的告警规则编辑器还让用户可以从 UI 创建、编辑与删除告警规则和 recording rule，减少了常见工作流中手写 Prometheus 规则 YAML 的需要。

---

## 总结

**关键结论**

- 对 VictoriaMetrics Cloud 来说，2026 年 Q1 是我们迄今最忙碌的季度之一
- 对于 VictoriaMetrics Single-Node 部署，节省从最小档位的每月最高 6,000 美元起步，规模越大增长越明显
- 在 2025 年 Q2 上线的 Node Exporter、Kube State Metrics 和 cAdvisor 预设之外，现在的完整清单还包括以下目标的规则

**行文脉络**

- VictoriaMetrics Cloud 中的 VictoriaLogs：正式可用
- 无需自行搭建：MCP Server 进入云端
- 新产品门户：为性能而来，为省钱而留
- Access Token 的限额与用量更透明
- 告警！新的规则编辑器与新预设
- 工程与基础设施说明
- 其它更新
- 接下来

*（本段由正文结构与核心要点自动整理。）*
