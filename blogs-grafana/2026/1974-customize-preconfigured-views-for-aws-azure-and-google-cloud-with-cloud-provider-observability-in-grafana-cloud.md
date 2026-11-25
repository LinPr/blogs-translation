# 在 Grafana Cloud 中用 Cloud Provider Observability 定制 AWS、Azure 和 Google Cloud 的预配置视图

> 原文标题：Customize preconfigured views for AWS, Azure, and Google Cloud with Cloud Provider Observability in Grafana Cloud
> 原文链接：https://grafana.com/blog/customize-preconfigured-views-for-aws-azure-and-google-cloud-with-cloud-provider-observability-in-grafana-cloud/
> 发布日期：2026-04-27

---


## 核心要点

- 3. 用 Grafana Assistant 在聊天中提供的链接回到 configure 页面
- 4. 把你刚创建的 dashboard 加入应用：在"Select a dashboard"中选中它，点击 Add，可选地设为默认，然后 Save
- 2. 在"Select a dashboard"下，从你的 stack 中选一个 dashboard，点击 Add
- 3. 新 dashboard 出现在表格中
- 1. 在 configure 页面同一个"Customize your quick links…"区域，点击"Generate with AI"

## 导读

Grafana Cloud 中 Cloud Provider Observability 之所以真正好用，部分原因在于它为 AWS、Azure 和 Google Cloud 提供了预置 dashboard 与下钻视图。开箱即得，你就有服务概览、实例级视图，以及探索数据的快速链接。（全文分 2 个小节展开。）

---

然而，你可能已经有自己信任的 dashboard，想要一个贴合团队工作流的视图，或者需要改变下钻到单个实例时显示哪些 panel。好消息是：现在你可以在不离开应用的情况下定制所有这些。

本文将介绍三种把服务视图变成你自己的方式：连接一个已有 dashboard、用 AI 创建一个并接上去、以及编辑那些出现在 [Cloud Provider Observability](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/monitor-cloud-provider/?pg=customize-preconfigured-views-for-aws-azure-and-google-cloud-with-cloud-provider-observability-in-grafana-cloud&plcmt=in-text)、[Database Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/database-observability/?pg=customize-preconfigured-views-for-aws-azure-and-google-cloud-with-cloud-provider-observability-in-grafana-cloud&plcmt=in-text)、[entity graph](https://grafana.com/docs/grafana-cloud/knowledge-graph/troubleshoot-infra-apps/explore-entity-graph/?pg=customize-preconfigured-views-for-aws-azure-and-google-cloud-with-cloud-provider-observability-in-grafana-cloud&plcmt=in-text) 等处的云厂商实例下钻视图。

## 定制的好处

有了这个新特性，你获得三项关键能力：

- **快速链接与默认 dashboard**：你在"Configure"页面上设置的任何内容（预配置的，或把自定义 dashboard 设为默认）就是用户从服务 tab、entity graph 或其它入口打开该服务时看到的内容。你添加的自定义 dashboard 会变成额外的快速链接。
- **实例下钻**：你在"Customize the panels…"下配置的 panel 与查询，正是实例级视图在所有用到它的地方（Cloud Provider Observability、Database Observability、entity graph 等）渲染出来的内容。
- **AI 生成的 dashboard**：用正确的变量与方法论创建，然后像任何其它自定义 dashboard 一样添加、并可选地设为默认，因此它们能融入同一套工作流与调试路径。

这些选项合在一起，让你可以在合适的地方继续使用开箱即用的预制视图，在想换一个"正门"的地方插入自己的或 AI 生成的 dashboard，并定制 per-instance 下钻视图，使同一个视图在各个可观测性界面中保持一致。

## 一处定制：configure 页面

针对某个云服务（例如 Amazon RDS、GCP Cloud SQL、Azure Virtual Machines）的定制，就在该服务的 configure 页面上。

在 "Services" tab 上，为你想要编辑的服务点击 **Configure**。在那里你会看到：

- **Preconfigured dashboard**：该服务内置的、开箱即用的视图
- **Custom dashboards**：你作为快速链接添加的 dashboard，其中一个被标记为默认
- **Explore 风格的链接**，用于 metrics 与 [Grafana Metrics Drilldown](https://grafana.com/docs/grafana/latest/visualizations/simplified-exploration/metrics/?pg=customize-preconfigured-views-for-aws-azure-and-google-cloud-with-cloud-provider-observability-in-grafana-cloud&plcmt=in-text)。

你在这里添加或修改的一切都会按服务保存，并在该服务于 Grafana 中出现的任何地方复用（services、entity graph、Database Observability 等）。

### 1. 连接一个已有 dashboard

如果你已经有一个适配某个服务的 dashboard（例如你内部的 RDS 或 Lambda 视图），你可以把它作为一个快速链接挂上去，并可选地把它设为该服务的默认视图。

1. 在该服务的 configure 页面，找到标题为"Customize your quick links and add new ones to your custom dashboards"的区域。
2. 在"Select a dashboard"下，从你的 stack 中选一个 dashboard，点击 **Add**。
3. 新 dashboard 出现在表格中。用"Set as default"把它设为从服务 tab、entity graph 或其它入口打开该服务时使用的那个。
4. 点击 **Save**。

你的自定义 dashboard 随后会出现在服务页面顶部的快速链接中；如果它是默认的，它就成了该服务在整个应用中的主视图。预配置的开箱即用 dashboard 依然可用——你是在增加选项，并选择其中哪个是主视图。

### 2. 用 AI 创建 dashboard 并在应用中使用

如果你没有现成可用的 dashboard、自己也没建过，但又不想从零开始，"Generate with AI"流程可以为该服务创建一个新 dashboard（带正确的变量与 RED/USE 风格的 panel）。在同一个 configure 页面上使用它。

1. 在 configure 页面同一个"Customize your quick links…"区域，点击"Generate with AI"。
2. 你会得到该服务一个现成可用的 dashboard（带正确的变量与 RED/USE 风格 panel）。保存它。
3. 用 [Grafana Assistant](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/?pg=customize-preconfigured-views-for-aws-azure-and-google-cloud-with-cloud-provider-observability-in-grafana-cloud&plcmt=in-text) 在聊天中提供的链接回到 configure 页面。
4. 把你刚创建的 dashboard 加入应用：在"Select a dashboard"中选中它，点击 **Add**，可选地设为默认，然后 **Save**。

这样你就拥有了一个 AI 生成的 dashboard，它成为该服务快速链接的一部分，并可充当该服务在应用各处的默认视图——而且你可以随时更新它。

下图示意定制项如何一处配置、多处生效：

```
   ┌──────────────────────────────────────────────────────────┐
   │  服务的 Configure 页面（单一配置点）                     │
   │  例：Amazon RDS / GCP Cloud SQL / Azure VM               │
   │  ┌────────────────────────────────────────────────────┐  │
   │  │ ① Preconfigured dashboard（内置，始终保留）        │  │
   │  │ ② Custom dashboards（快速链接，其一为 default）    │  │
   │  │     ├─ 连接已有 dashboard                          │  │
   │  │     └─ Generate with AI 生成后 Add                 │  │
   │  │ ③ Customize the panels…（实例级下钻内容）          │  │
   │  └────────────────────────────────────────────────────┘  │
   └───────────────────────────┬──────────────────────────────┘
                               │ 按服务保存、自动复用
             ┌─────────────────┼─────────────────┐
             ▼                 ▼                 ▼
      ┌────────────┐   ┌──────────────┐  ┌──────────────────┐
      │ Services   │   │ Entity graph │  │ Database         │
      │ tab        │   │              │  │ Observability    │
      └────────────┘   └──────────────┘  └──────────────────┘
             同一个 default + 同一套下钻 panel，处处一致
```

> 💡 **译注**：这个特性的设计要点是**"一个配置点，多个消费面"**。以前的问题是：同一个服务的视图在 Services tab、entity graph、Database Observability 里各有一套，你要么忍受不一致，要么在每个地方分别维护。现在配置收拢到服务的 Configure 页面，按服务存储，然后被所有入口复用——"同一台 RDS 实例，从哪个门进去看到的都是同一张图"。三个层次要分清：**Preconfigured** 是保底（不会因为你定制就消失）、**Custom dashboards** 是换"正门"（决定默认视图是哪张）、**Customize the panels…** 是换"里屋"（实例下钻时看到哪些 panel）。还有一点容易被忽略：`Generate with AI` 生成的 dashboard 自带"正确的变量与 RED/USE 风格 panel"——这意味着它不只是随便画几个图，而是按该服务类型的指标体系（RED = Rate/Errors/Duration，USE = Utilization/Saturation/Errors）生成，这是它能直接当默认视图的前提。不过生成后仍需人工过一遍：变量绑定的数据源要对得上，阈值要按自己的 SLO 调整。

---

## 总结

**关键结论**

- 3. 用 Grafana Assistant 在聊天中提供的链接回到 configure 页面
- 4. 把你刚创建的 dashboard 加入应用：在"Select a dashboard"中选中它，点击 Add，可选地设为默认，然后 Save
- 2. 在"Select a dashboard"下，从你的 stack 中选一个 dashboard，点击 Add

**行文脉络**

- 定制的好处
- 一处定制：configure 页面

*（本段由正文结构与核心要点自动整理。）*
