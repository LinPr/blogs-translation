# Worldline 如何用 Grafana Enterprise 与 Grafana Mimir 在全球范围内运行其平台即服务

> 原文标题：How Worldline uses Grafana Enterprise and Grafana Mimir to run its platform-as-a-service at a global scale
> 原文链接：https://grafana.com/blog/how-worldline-uses-grafana-enterprise-and-grafana-mimir-to-run-its-platform-as-a-service-at-a-global-scale/
> 发布日期：2023-07-22

---


## 核心要点

- 这家全球支付服务提供商（PSP）是欧洲领先的支付处理商与支付服务商，2022 年完成了约 34 亿笔电商交易
- 结果是，我们不再有 15 或 20 个不同的数据中心，而是三个数据中心，使用同一套技术栈、同一批团队、同一套工具、同一条工具链
- Worldline 主要面向企业对企业（B2B）客户，处理在线支付、门店支付，也直接与银行合作
- 随着 Worldline 扩展到全球更多新兴市场，SRE 团队有 70 人，负责构建与维护这个平台即服务
- 其中负责可观测性与监控（Grafana Mimir 与 Grafana）的团队由 7 名 SRE 组成，其中两名工程师主要专注这套技术栈

## 导读

据世界银行统计，目前全球三分之二的成年人会进行或接收数字支付。企业已经习惯快速、可靠的处理能力，而站在这一前沿的一家公司就是 [Worldline](https://worldline.com/)。

---

这家全球支付服务提供商（PSP）是欧洲领先的支付处理商与支付服务商，2022 年完成了约 34 亿笔电商交易。Worldline 主要面向企业对企业（B2B）客户，处理在线支付、门店支付，也直接与银行合作。

公司的主要目标或许是确保钱进入对的人手中，但为了让这件事发生，其运营中涉及的内容非常多。「Worldline 所处的环境高度安全、关联多项监管要求，而且是 7×24 小时高度关键的环境，所以监控绝对是关键，」该公司比利时与澳大利亚高级基础设施（Advanced Infrastructure）负责人 [Julien Scotté](https://www.linkedin.com/in/jscotte/) 解释道。随着公司业务扩展到世界不同地区，它需要一个全球化的基础设施，让交易更敏捷、更快速。

高级基础设施团队通过构建一套以平台即服务（platform-as-a-service）模式大规模交付的可观测性技术栈，满足了这一需求。「它基本上就是一个内部云服务商，具备基础设施中你能想到的所有砖块：数据库、服务器、自动化、虚拟化，以及所有能让我们的内部客户——基本上就是研发与 DevOps 团队——以自助方式部署其资产的生态，」他说。

这套平台的分层大致如下：

```
  ┌──────────────────────────────────────────────────────────┐
  │  消费方：R&D / DevOps / 基础设施 / 产品 / 销售 / 运营      │
  │  以自服务方式申请资源与仪表盘                              │
  └───────────────────────────┬──────────────────────────────┘
                              │ 自助入口（基础设施即代码）
  ┌───────────────────────────▼──────────────────────────────┐
  │  Grafana Enterprise（多租户）                             │
  │   · 租户隔离：看得到别家，消费不到别家                     │
  │   · GUI 改设置被关闭，配置只走代码                         │
  │   · 可观测性即服务：容量、内存、仪表盘统一入口             │
  └───────────────────────────┬──────────────────────────────┘
                              │ 查询
  ┌───────────────────────────▼──────────────────────────────┐
  │  指标后端：Prometheus + Grafana Mimir（每秒数百万指标）    │
  │  日志后端：Elasticsearch（拟迁 Loki）                      │
  └───────────────────────────┬──────────────────────────────┘
                              │ 同一套技术栈复制到各区域
  ┌───────────────────────────▼──────────────────────────────┐
  │  资源池：数据库 / 服务器 / 自动化 / 虚拟化                 │
  │  数据中心：3 个（欧洲 2 + 澳大利亚 1，同一套工具链）       │
  └──────────────────────────────────────────────────────────┘
```

「[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 帮助我们在这一旅程中确保既能监控技术流程，也能监控生态中应用的全部支付流程，从而为我们的内部干系人——那些能使用「可观测性即服务」的团队——提供端到端服务，」Scotté 补充道。「他们大多数来自研发——DevOps 团队、基础设施团队、产品、销售与运营团队——他们更多把它用于基础设施监控，有时也用于业务监控，产品销售的同事也会用。」（Worldline 也有一些 Grafana 实例是公开给其终端客户的，但那是另一项服务。）

随着 Worldline 扩展到全球更多新兴市场，SRE 团队有 70 人，负责构建与维护这个平台即服务。其中负责可观测性与监控（[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 与 Grafana）的团队由 7 名 SRE 组成，其中两名工程师主要专注这套技术栈。

我们请 Scotté 多谈谈 Worldline 对自动化的使用，以及 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 在让可观测性集中化、更快速方面扮演的角色。我们还聊了他如何部署 Grafana Mimir 与 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)，以及如何扩展到 Grafana LGTM 技术栈的其他部分（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 做日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 做可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 做追踪、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 做指标）。

*本访谈经过删减与润色。*

### 提供「基础设施即产品」对 Worldline 的业务有什么影响？

Grafana Enterprise 让公司能够以自动化的方式扩展，在「可观测性即服务」的语境下——并且得益于 Grafana 的多租户能力。我们的团队使用内部云部署资产的方式，与他们使用 AWS、Azure 或 Google Cloud 这类公有云时完全一样，而且他们拥有由 Grafana 支撑的「可观测性即服务」。他们可以查看自己的资产、容量、内存使用、仪表盘等，这部分就是 Grafana 作为一项服务所提供的。

它让我们在规模与容量上得以增长，因为相对于我们基础设施的整体生态规模，我们只是一支小团队。自动化是我们的强项，它帮助了我们的工作方式、成本，以及所有工具链的协调统一。结果是，我们不再有 15 或 20 个不同的数据中心，而是三个数据中心，使用同一套技术栈、同一批团队、同一套工具、同一条工具链。现在我正在澳大利亚用我们在欧洲用过的那套技术栈建一个数据中心。

> 💡 **译注**：文中反复出现的「基础设施即产品 / 平台即服务 / 可观测性即服务」是同一个组织模式的三种说法，值得把它们的关系理清：
>
> | 说法 | 提供者视角 | 使用者视角 |
> |------|-----------|-----------|
> | infrastructure-as-a-product | 平台团队把内部能力包装成有「产品」语义的东西（有 SLA、有文档、有自助入口） | 像用公有云一样申请资源，不关心底下是谁 |
> | platform-as-a-service | 数据库、服务器、虚拟化、自动化都打包成可自助消费的服务 | R&D / DevOps 团队自助部署自己的资产 |
> | observability-as-a-service | 监控能力本身也是这套平台的一项服务 | 团队只看自己那一份数据，彼此隔离 |
>
> 这三层能成立的技术前提，是文中提到的 **多租户（multi-tenancy）** 与 **基础设施即代码（infrastructure as code）**。多租户解决「看到但不越界」——共享一套 Grafana 实例，各业务线互不干扰；基础设施即代码解决「大规模下仍可控」——7 名 SRE 要服务几百个团队，不可能靠点击配置，于是他们甚至**关闭了 GUI 修改设置的能力**，只允许真正的管理员手动改。这是平台工程里一个很典型的取舍：自助 ≠ 自由，把可变更面收窄，才能把「一致」作为产品的一部分交付出去。

### 开源软件对 Worldline 有多重要？

我们大量使用开源产品，这也是选择 [Grafana Enterprise](https://grafana.com/docs/grafana/latest/introduction/grafana-enterprise/?pg=blog&plcmt=body-txt)（它由 [Grafana OSS](https://grafana.com/oss/?pg=blog&plcmt=body-txt) 驱动）的原因之一。但同样重要的还有 Grafana 的开放性与灵活性。市场上同类的工具限制性很强：你在机器上部署一个 agent，但你会被它的标签等限制住，一旦你的需求不符合它的框框，那就没辙了。用 Grafana 则灵活、敏捷得多，你也更有能力把其他生态接入进来。

### 除了灵活性，你还喜欢 Grafana 的什么？

当然还有成本。我们从[开源社区版](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)起步，它是免费的。当我们成长起来，需要从更大规模、更多用户与冗余的角度来考虑，于是我们升级到了 Grafana Enterprise。

与我们过去使用的可视化工具相比，Grafana 最强的方面之一是多租户方式。我们真的能把业务线分隔开——一个团队可以在属于自己的那块派上操作，而不会碰到别人。因为我们为所有人提供同一套基础设施，团队可以看到别人在做什么，但无法消费别人的东西。这对安全、隔离等非常重要。Grafana 给了我们这种多租户方式，而且它完全是开箱即用的，可以用代码配置，可以接入我们的大量脚本，还能以某种方式部署——我们甚至可以限制用户使用图形界面（GUI）的能力，等等。所以不是让我们的客户进入 Grafana 实例、进入设置点几下就改东西，而是去掉这个能力，一切以「基础设施即代码」的方式提供。除了真正的管理员群体，我们不允许任何人手动在设置里改东西。这样做，我们用基础设施即代码保证了质量。Grafana 真的契合这个模型。

### 你也开始使用 [Grafana Mimir](https://grafana.com/docs/mimir/latest/?pg=blog&plcmt=body-txt) 了。是什么让你走到这一步？

我们最初用 Thanos 来替换基于指标的产品 Sensu，后者无法按我们的需求扩展，但八个月后我们决定改用 Mimir。我们在 Thanos 上积累了技能，也碰到了一些限制，同时我们对自身预期的认识也更成熟了。现在我们在以生产参数部署 Mimir。我们最初的基础设施规模较小，而现在是每秒数百万个指标。由于我们已经在遥测部分使用 Grafana，我们开始考察 Grafana 产品用于监控部分。我们做了一个 POC，非常成功，于是决定用 Mimir 与 Prometheus 在我们的全球工具链上部署，以替换 Sensu。

我们还在积极研究的另一个新工具是开源的 [Loki](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt)。今天我们使用 Elasticsearch 作为日志基础设施，对于在线存储而言日志这块还可以，但当我们要看长期保留存储时，就非常复杂。Loki 将带来更可扩展的日志能力，以及应对长期保留存储的现代新方式。

### 你在不断演进 Worldline 内部提供的服务。你认为 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 如何契合公司可观测性的未来？

作为一款产品，我们对 Grafana Enterprise 非常满意。它稳定、运行良好、能做我们想做的事，而且可以按我们的需求定制。看到它能反映市场趋势也挺好，而且它总能自我革新。我们非常讨厌那种五年停滞不前、什么都不做的产品。每六个月我们可以按需调整自己的产品，因为我们敏捷，希望始终跟上节奏——当然这是很大的挑战。在这个背景下，Grafana 真的在帮我们。

想了解更多 Julien 在 Worldline 的工作，可以在[这里](https://be.linkedin.com/in/jscotte)联系他。

---

## 总结

**关键结论**

- 这家全球支付服务提供商（PSP）是欧洲领先的支付处理商与支付服务商，2022 年完成了约 34 亿笔电商交易
- 结果是，我们不再有 15 或 20 个不同的数据中心，而是三个数据中心，使用同一套技术栈、同一批团队、同一套工具、同一条工具链
- Worldline 主要面向企业对企业（B2B）客户，处理在线支付、门店支付，也直接与银行合作

*（本段由正文结构与核心要点自动整理。）*
