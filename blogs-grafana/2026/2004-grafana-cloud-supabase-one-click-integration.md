# 如何监控你的 Supabase 项目：一键连接 Grafana Cloud

> 原文标题：How to monitor your Supabase projects: connect Grafana Cloud in one click
> 原文链接：https://grafana.com/blog/grafana-cloud-supabase-one-click-integration/
> 发布日期：2026-07-23

---


## 核心要点

- 永久免费层：Grafana Cloud 免费层包含 1 万条活跃 metrics series 与 14 天保留期，对大多数 Supabase 项目来说足以获得真实价值，且无需信用卡
- 如果你在运营一个开发者平台，并且希望为你的用户提供与 Supabase 用户现在所拥有的同款一键 Grafana Cloud 体验，我们很乐意聊一聊
- 请通过 integrations@grafana.com 联系我们的合作团队，进一步了解如何把原生 Grafana Cloud 集成构建进你的产品
- 有价值的 metrics，无需管道工程：Supabase 性能 metrics 与补充性的 Postgres metrics 直接从 Supabase Metrics API 近实时拉取
- AI 驱动的可观测性：Grafana Cloud 中的 AI agent Grafana Assistant 可以构建与整理 dashboard、创建告警、排查问题等等

## 导读

永久免费层：Grafana Cloud 免费层包含 1 万条活跃 metrics series 与 14 天保留期，对大多数 Supabase 项目来说足以获得真实价值，且无需信用卡；如果你在运营一个开发者平台，并且希望为你的用户提供与 Supabase 用户现在所拥有的同款一键 Grafana Cloud 体验，我们很乐意聊一聊；请通过 integrations@grafana.com 联系我们的合作团队，进一步了解如何把原生 Grafana Cloud 集成构建进你的产品。全文分 2 个小节展开。

---

主要收益包括：

- **一键开通**：此前把 Supabase 与 Grafana Cloud 连起来是一个多步骤流程。现在这个集成让你可以只按一个按钮，直接从 Supabase Dashboard 启用 Grafana Cloud。凭证由系统代为处理，metrics 即刻开始流入：没有 scrape job、没有 agent、没有任何要配置的东西。
- **开箱即用的 dashboard**：dashboard 会自动安装到你的 Grafana Cloud workspace 中，在一份预构建视图里同时包含项目性能信号与 Postgres metrics，不需要自己拼装面板。
- **有价值的 metrics，无需管道工程**：Supabase 性能 metrics 与补充性的 Postgres metrics 直接从 Supabase Metrics API 近实时拉取。
- **永久免费层**：[Grafana Cloud 免费层](https://grafana.com/products/cloud/free-tier/?pg=grafana-cloud-supabase-one-click-integration&plcmt=in-text)包含 1 万条活跃 metrics series 与 14 天保留期，对大多数 Supabase 项目来说足以获得真实价值，且无需信用卡。
- **AI 驱动的可观测性**：Grafana Cloud 中的 AI agent [Grafana Assistant](https://grafana.com/products/cloud/ai-observability/?pg=grafana-cloud-supabase-one-click-integration&plcmt=in-text) 可以构建与整理 dashboard、创建告警、排查问题等等。
- **可成长到完整的 Grafana Cloud stack**：随着项目增长，同一个 Grafana Cloud workspace 会随你一起扩展：告警、SLO、traces、frontend observability 与性能测试等方案都在同一个平台上可用。

对已经在运行 Grafana Cloud 的开发者来说，Supabase 现在加入了你用来监控应用、Kubernetes 以及其余基础设施的同一块"单一窗格（single pane of glass）"。对刚接触 Grafana Cloud 的 Supabase 用户来说，这个集成是通往生产级可观测性的最快路径。

## 如何开始用 Grafana Cloud 监控你的项目

搭好这个集成只需要不到一分钟：

1. 打开你的 Supabase 项目，进入项目 dashboard 的 **Integrations** 区域。
2. 选择 **Grafana Cloud Observability Platform**，然后点击 **Install**。
3. 选择一个已有的 Grafana Cloud workspace，或创建一个新的。新账号默认落在免费层。
4. 授权连接。Supabase 与 Grafana Cloud 会安全地交换凭证；没有需要到处复制的密钥。
5. 就这样——你已经进入 Grafana Cloud。metrics 立刻开始流入，你到达时 Supabase 项目 dashboard 已经装好了。

集成搭好之后，一段简短教程会带你走过新的 dashboard，指出关键 metrics，并展示如何邀请队友、配置告警以及使用 Grafana Assistant。从这里开始，你可以用 assistant 处理大部分任务，包括定制 dashboard，以及基于对团队最重要的 metrics 构建告警。

想进一步了解 Grafana Cloud 与 Supabase 集成，请查看我们的 [Supabase 集成页面](https://grafana.com/integrations/supabase/monitor/?pg=grafana-cloud-supabase-one-click-integration&plcmt=in-text)以及 [Supabase 的博客](https://supabase.com/blog/observability-for-every-supabase-project-with-grafana-cloud?utm_source=grafana_cloud_announcement&utm_medium=blog&utm_campaign=supabase_grafana_cloud_one_click_integration_launch)。

我们会持续改进这个体验。如果你有任何反馈，欢迎发送到 [integrations@grafana.com](mailto:integrations@grafana.com)。

## 把 Grafana Cloud 带进你的平台

如果你在运营一个开发者平台，并且希望为你的用户提供与 Supabase 用户现在所拥有的同款一键 Grafana Cloud 体验，我们很乐意聊一聊。请通过 [integrations@grafana.com](mailto:integrations@grafana.com) 联系我们的合作团队，进一步了解如何把原生 Grafana Cloud 集成构建进你的产品。

下图示意一键集成的数据路径（对比"以前"要自己搭的那条路）：

```
  以前（自建采集链路）
  ┌─────────────┐   scrape/agent   ┌──────────┐  remote_write  ┌──────────────┐
  │ Supabase    │─────────────────▶│Collector │───────────────▶│ Grafana Cloud│
  │ Postgres    │   需配置 job     │ /Agent   │                │ 手动建dashboard│
  └─────────────┘   需管凭证       └──────────┘                └──────────────┘

  现在（一键集成）
  ┌──────────────────────┐                         ┌──────────────────────────┐
  │ Supabase Dashboard   │   Install + 授权        │ Grafana Cloud workspace  │
  │  Integrations        │────────────────────────▶│                          │
  │  → Grafana Cloud     │  凭证由平台安全交换     │  ① metrics 近实时流入    │
  │    Observability     │                         │     来源：Supabase       │
  │    Platform          │                         │     Metrics API          │
  └──────────────────────┘                         │  ② dashboard 已预装      │
                                                    │  ③ 教程引导 + Assistant  │
                                                    └──────────────────────────┘
```

> 💡 **译注**：这类"一键集成"的价值点不在省了多少配置步骤，而在它**改变了数据获取的方向**。传统做法是"你把数据推过来"——需要 scrape job、agent、凭证管理，每一步都是运维负担和潜在的失效点；这个集成是 Grafana Cloud **主动去 Supabase Metrics API 拉**，所以文章强调 "no scrape jobs, no agents, and nothing to configure"。这也解释了为什么它是"近实时"而不是实时推送。实用信息里有两条值得记住的数字边界：免费层 **1 万条活跃 metrics series、14 天保留期**——对多数 Supabase 项目够用，但如果你的 Postgres 表多、索引多，series 数会很快上去（每个表/索引都可能贡献若干 series），需要留意额度而不是等项目突然停止上报才发现。另外要注意这条链路只覆盖 **Supabase 侧的项目与 Postgres 指标**，你自己的应用、Kubernetes、前端不在这条链路里，它们仍然要走各自的方式接入同一个 workspace——文章末尾"room to grow into the full Grafana Cloud stack"说的就是这个意思。

---

## 总结

**关键结论**

- 永久免费层：Grafana Cloud 免费层包含 1 万条活跃 metrics series 与 14 天保留期，对大多数 Supabase 项目来说足以获得真实价值，且无需信用卡
- 如果你在运营一个开发者平台，并且希望为你的用户提供与 Supabase 用户现在所拥有的同款一键 Grafana Cloud 体验，我们很乐意聊一聊
- 请通过 integrations@grafana.com 联系我们的合作团队，进一步了解如何把原生 Grafana Cloud 集成构建进你的产品

**行文脉络**

- 如何开始用 Grafana Cloud 监控你的项目
- 把 Grafana Cloud 带进你的平台

*（本段由正文结构与核心要点自动整理。）*
