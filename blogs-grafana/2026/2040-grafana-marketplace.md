# 用 Grafana 扩展可能性：Grafana Marketplace 现已正式可用

> 原文标题：Expand what's possible with Grafana: The Grafana Marketplace is now generally available
> 原文链接：https://grafana.com/blog/grafana-marketplace/
> 发布日期：2026-10-20

---


## 核心要点

- 制造质量分析：来自 KensoBI 的完整统计过程控制（SPC）套件与 3D CAD 可视化
- Grafana 插件目录包含 300 多个由 Grafana Labs、我们的合作伙伴与社区构建并维护的插件
- 自我们启动试点以来，Marketplace 已成长到覆盖30 多个高需求的数据源与 app，选项横跨网络、安全、存储、虚拟化、协作、成本管理、工业基础设施等等
- Marketplace 为那些想出售插件、并承担相应支持与维护承诺的开发者提供了另一条路径
- 结果是更多生产就绪的数据源与 app 进入目录，并由用户依赖它们所需的持续支持作为后盾

## 导读

制造质量分析：来自 KensoBI 的完整统计过程控制（SPC）套件与 3D CAD 可视化；Grafana 插件目录包含 300 多个由 Grafana Labs、我们的合作伙伴与社区构建并维护的插件；自我们启动试点以来，Marketplace 已成长到覆盖30 多个高需求的数据源与 app，选项横跨网络、安全、存储、虚拟化、协作、成本管理、工业基础设施等等。全文分 2 个小节展开。

---

## 为什么 Marketplace 重要

[Grafana 插件目录](https://grafana.com/grafana/plugins/?pg=grafana-marketplace-pilot&plcmt=in-text)包含 300 多个由 Grafana Labs、我们的合作伙伴与社区构建并维护的插件。这个生态给用户更多方式把 Grafana 连到他们所依赖的工具与数据源，同时给开发者自由去扩展 Grafana 以应对新的用例。

我们希望开发者受到鼓舞持续在 Grafana 上构建，同时让我们的用户在监控基础设施与管理 Grafana 实例方面拥有更多选择，包括面向专门用例的 app 与数据源。

但构建并维护一个生产级插件需要大量工作。直到最近，独立开发者与系统集成商都没有直接的方式通过 Grafana 插件生态来为这项工作获得资金。

Marketplace 引入了那个商业模式。通过给合作伙伴一条从插件获得收入的路，他们就能投入持续开发与支持，同时把更多专门的方案带给 Grafana Cloud 与 Grafana Enterprise 用户，覆盖可观测性、安全、IoT 等领域。结果是更多生产就绪的数据源与 app 进入目录，并由用户依赖它们所需的持续支持作为后盾。

重要的是，Marketplace 是在我们现有插件生态之上做加法；它并不替代它。社区与开源插件仍然是 Grafana 的核心部分，开发者可以像今天一样继续构建并发布免费插件。Marketplace 为那些想出售插件、并承担相应支持与维护承诺的开发者提供了另一条路径。

## 探索不断成长的 Grafana Marketplace

自我们[启动试点](https://grafana.com/blog/grafana-marketplace-pilot/?pg=grafana-marketplace&plcmt=in-text)以来，Marketplace 已成长到覆盖[30 多个高需求的数据源与 app](https://grafana.com/grafana/plugins/search/?distribution=marketplace&pg=grafana-marketplace&plcmt=in-text)，选项横跨网络、安全、存储、虚拟化、协作、成本管理、工业基础设施等等。

下面是今天可用的 Marketplace 插件的一些例子：

- **网络与安全**：来自 Crest Data 的 Cisco Meraki、Rubrik Security Cloud、Zscaler ZIA 与 ZPA，以及 Akamai 数据源。
- **存储与虚拟化**：来自 Crest Data 的 NetApp ONTAP、Dell PowerScale 与 VMware vSphere，以及来自 Ridgeline Technologies 的 Proxmox VE。
- **生产力与协作**：来自 Crest Data 的 SharePoint、Citrix Cloud、Tableau 与 Zoom，以及来自 Phenisys 的端到端 Microsoft Teams 可观测性。
- **成本与算力**：来自 Integration Plumbers 的 Kubecost 与 Nutanix。
- **工业基础设施**：来自 Helin Data 的 HelinConnect Data Hub 数据源。
- **制造质量分析**：来自 KensoBI 的完整统计过程控制（SPC）套件与 3D CAD 可视化。

下图示意 Marketplace 在 Grafana 插件生态中的位置：

```
   ┌──────────────────────────────────────────────────────────────┐
   │ Grafana 插件目录（300+ 插件）                                │
   │                                                              │
   │  ┌────────────────────┐  ┌──────────────────────────────┐    │
   │  │ 社区 / 开源插件    │  │ Grafana Labs 与合作伙伴插件  │    │
   │  │ 免费               │  │                              │    │
   │  │ 开发者自行发布     │  │ ┌──────────────────────────┐ │    │
   │  │ 无商业支持承诺     │  │ │ Grafana Marketplace      │ │    │
   │  │                    │  │ │ （商业化路径，新引入）   │ │    │
   │  │ 仍是 Grafana 的    │  │ │ · 合作伙伴可获得收入     │ │    │
   │  │ 核心部分，不替代   │  │ │ · 带来持续开发与支持投入 │ │    │
   │  │                    │  │ │ · 生产就绪 + 有支持承诺  │ │    │
   │  └────────────────────┘  │ └──────────────────────────┘ │    │
   │                          └──────────────────────────────┘    │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼
   用户侧收益：更多生产就绪的数据源与 app
   覆盖领域：网络 / 安全 / 存储 / 虚拟化 / 协作 /
             成本管理 / 工业基础设施 / 制造质量分析 / IoT
```

> 💡 **译注**：这篇文章表面是发布公告，实质讲的是**开源生态的商业可持续性问题**，这一点比插件数量更值得思考。① 核心矛盾被一句话点明："**构建并维护一个生产级插件需要大量工作。直到最近，独立开发者与系统集成商都没有直接的方式通过 Grafana 插件生态来为这项工作获得资金。**" 这是所有开源插件生态的共性困境：一个插件能进入目录、能被几千家公司用上，但作者拿不到一分钱，于是只能靠热情维护。结果就是**大量插件在发布一两年后失去维护**——用户装上后遇到 bug 无人修，最终对整个目录的信任度下降。② Marketplace 的解法不是"平台补贴"，而是**建立交易机制**：让合作伙伴能从插件获得收入，从而有动力投入"持续开发与支持"。这里的关键词是**支持（support）**——文章反复强调 "production-ready" 和 "backed by the ongoing support users need"，说明它真正想解决的不是"插件不够多"，而是"**企业不敢用没人支持的插件**"。③ **"它是在做加法，不是替代"** 这段声明有实际意义，不是客套话。如果 Marketplace 变成唯一渠道，会伤害开源社区（那些不愿收费的开发者被边缘化）。明确保留"免费插件的另一条路径"，是在维护生态的多样性。④ 从领域列表能读出 Grafana 的用户画像在变化：**Cisco Meraki、Zscaler、Akamai** 是网络安全；**NetApp、Dell PowerScale、VMware vSphere、Proxmox VE** 是存储与虚拟化；**Kubecost、Nutanix** 是成本与算力；**HelinConnect、KensoBI（SPC + 3D CAD）** 是工业与制造。这些不是典型的"云原生可观测性"场景，而是**传统企业 IT 与工业场景**。这说明 Grafana 的扩张方向是从"互联网公司的监控面板"变成"任何有数据要看的组织的可视化层"。⑤ 一个值得注意的细节：**同一家厂商（Crest Data）贡献了多个领域的插件**（网络、存储、协作合计 11 个）。这揭示了 Marketplace 的实际运作方式——不是几十个独立开发者各卖一个插件，而是**少数系统集成商批量提供插件组合**。这有好处（质量与支持相对统一），也有隐忧（生态多样性依赖少数供应商）。⑥ 对使用者的实际建议：Marketplace 插件的价值主张是"**生产就绪 + 有支持**"，所以在选型时，如果某个插件是你生产环境的依赖，那么为它付费换取支持承诺，通常比用一个免费但半年没更新的插件更划算——后者的隐性成本（自己修 bug、自己跟上游 API 变更）往往远高于插件本身的价格。

---

## 总结

**关键结论**

- 制造质量分析：来自 KensoBI 的完整统计过程控制（SPC）套件与 3D CAD 可视化
- Grafana 插件目录包含 300 多个由 Grafana Labs、我们的合作伙伴与社区构建并维护的插件
- 自我们启动试点以来，Marketplace 已成长到覆盖30 多个高需求的数据源与 app，选项横跨网络、安全、存储、虚拟化、协作、成本管理、工业基础设施等等

**行文脉络**

- 为什么 Marketplace 重要
- 探索不断成长的 Grafana Marketplace

*（本段由正文结构与核心要点自动整理。）*
