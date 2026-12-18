# 发布 Grafana Cloud Link：从任意本地 Grafana 实例通往 Grafana Cloud 的网关

> 原文标题：Announcing Grafana Cloud Link, a gateway from any local Grafana instance to Grafana Cloud
> 原文链接：https://grafana.com/blog/announcing-grafana-cloud-link-a-gateway-from-any-local-grafana-instance-to-grafana-cloud/
> 发布日期：2022-10-06

---

## 核心要点

- Grafana Cloud Link 让本地 Grafana 实例和 Grafana Cloud 组成**双向混合环境**，不需要在两者之间选边，也不需要为了试用 Cloud 应用额外起一套环境。
- 它只做两件事：**Import** 把 Cloud 产品以 provisioning 文件 + 命令行的形式装到本地实例；**Export** 把本地选中的数据源、dashboard、用户推到 Cloud。
- Export 是**按资源勾选**的，因此不会被迫迁移敏感、陈旧或无关的数据——这是「混合」而不是「全量搬迁」的关键差别。
- 项目起源于一次公司内部 hackathon，由四位工程师／设计师先解决自己「要开多套环境才能试 Cloud 应用」的痛点，之后才产品化。
- 2022 年发布时 Cloud Link 属于 **experimental** 特性，采取申请制早期访问，需要填表申请开通。
- 它把「我现在到底在本地还是 Cloud」这个困扰彻底挪走了：本地实例当门户，Cloud 能力在背后被 provision 进来。

## 导读

本地 Grafana 和 Grafana Cloud 长期是两种不同的产品体验：前者你可以随意调优到顺手，后者是官方高度定制、开箱即用的托管栈。对想尝鲜 Cloud 的人来说，这意味着要先准备一套新环境；对已经在本地投入很多的人来说，迁移又像是全有或全无的赌博。Grafana Cloud Link 试图拆掉这个二选一：用 Import 把 Cloud 的产品按需装进你已有的本地实例，用 Export 把你选中的本地资源单向送上 Cloud。这篇公告交代了它的两个方向、配置方式与当时的可用状态，读完你能判断它适合解决哪一类问题，以及它为后来的 Cloud 集成方式定下了什么基调。

---

如果你已经在本地跑了一段时间 Grafana 实例，它很可能已经被你调成了顺手的样子——这是件好事。

反过来，如果你在 Grafana Cloud 里工作，你用的是一套由我们团队构建、管理和 provisioning 的、高度定制化的体验。我们提供的方案开箱即用，用户可以直接拿它搭建自己的技术栈。

但假如你能兼得两者之长，造出一个自定义的「本地 + 云」混合环境呢？这个问题起源于最近一次[全公司 hackathon](https://grafana.com/blog/2022/01/14/all-about-the-grafana-labs-hackathon-2.0/)：软件工程师 Russ DuBrock、Stephanie Hingtgen、Victor Cinaglia 和 UX 设计师 Teddy Bartha 一起动手，想解决他们自己的困扰——为了试用各种 Grafana Cloud 应用，不得不反复起多套环境。

之后我与 Russ 合作，把这个 hackathon 项目演进成 Grafana Cloud Link：一个新的网关，让你只用点几下，就能免费搭出理想的「本地 ⇔ Cloud」混合环境。你可以用 Cloud Link 从一个新工作负载采集 metrics 和日志数据，并全部送到 Grafana Cloud 后端；也可以把 Kubernetes 集群监控这件重活，交给跑在本地实例上的 [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/) 方案。或者，你只是想用 [Synthetic Monitoring](https://grafana.com/blog/2021/01/27/how-to-get-started-quickly-with-the-new-synthetic-monitoring-feature-in-grafana-cloud/) 监控某个 URL/API 的可用性。

Cloud Link 也支持反方向：把若干本地数据源和 dashboard 推到 Grafana Cloud，看看「用你的数据驱动一个托管 Grafana 实例」是什么感觉。

最终，Grafana Cloud Link——它当时还是 experimental 特性，需要[填表申请](https://docs.google.com/forms/d/e/1FAIpQLScRHcoVzxOzGhoaB1POCit_wztF4PCvzM4p5gJ4YLXDFQGDSg/viewform?usp=sharing)才能早期访问——给了你更多按自己方式使用 Grafana 与 Grafana Cloud 的选择。

## Grafana Cloud Link 如何工作？

Cloud Link 由两个动作组成：**Import** 和 **Export**。

### 从 Grafana Cloud Import

有了 Import，Grafana 会替你完成重活：生成搭建混合环境所需的 provisioning 文件，让你在**自己本地实例的掌舵下**试用 Grafana Cloud 的各种方案。你只需勾选想试的 Cloud 产品，Cloud Link 就会给出全部需要的说明和文件。

这省掉了「好奇 Cloud 就先新建一套 Grafana 实例」的额外步骤，也减轻了本地部署用户考虑切换到 Grafana Cloud 时常见的负担。「我现在到底在本地还是 Cloud？」这类问题不再悬在头上，用户可以更自由地在自己已有的本地 Grafana 里试驾 Grafana Cloud。

> 💡 **译注**：为什么这里强调「provisioning 文件」而不是「一键跳转」？因为本地实例和 Cloud 实例是两个独立进程、两套独立配置。Cloud Link 实际上是把你勾选的 Cloud 产品翻译成本地能执行的 provisioning 描述（插件清单、数据源、命令脚本），让本地 Grafana 以「本地身份」去对接 Cloud 后端。好处是全部可版本化、可重复执行、可删除；代价是这套能力天然带着 experimental 的粗糙边角，比如你得自己确认 CLI 版本和目录权限。

### Export 到 Grafana Cloud

装好 Cloud Link、使用 Export 功能，你就能挑选任意数量的本地 on-prem 资源（例如数据源、dashboard、用户）发送到 Grafana Cloud，而**不必迁移任何敏感、陈旧或无关的数据**。

Export 还允许你邀请本地用户加入同一个 Grafana Cloud org，这样你就能自由探索这些混合环境，并在组织内共享，从而判断 Grafana Cloud 是否真的适合你。

## 如何配置 Grafana Cloud Link

在 Cloud Link 首页，你会看到文档链接，以及每个功能做什么的说明。

### Import 工作流

对于 Import，你可以从下面这份清单里选择想试用的功能：

- [Machine Learning](https://grafana.com/blog/2021/10/13/introducing-grafana-machine-learning-for-grafana-cloud-with-metrics-forecasting/)
- [Synthetic Monitoring](https://grafana.com/products/cloud/features/#synthetic-monitoring)
- [Kubernetes Monitoring](https://grafana.com/solutions/kubernetes/)
- [Integrations](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/)
- [Hosted metrics、logs 与 traces](https://grafana.com/products/cloud/features/)

接下来，Cloud Link 会生成把这些应用 provisioning 并安装到你本机所需的命令行脚本与文件。你可以通过 Grafana CLI 执行，也可以通过环境变量配置。

### Export 工作流

对于 Export，你要选择想发送到 Grafana Cloud 的资源。

勾选所有想导出的资源，就完成了！用 Grafana Cloud Link 在 Grafana Cloud 里利用本地 on-prem 资源，就这么多步骤。

## 我们想听听你的反馈

如果你想在自己的应用工作流里试用 Grafana Cloud Link，或想进一步探索与了解，请填写[这份 Grafana Cloud Link 申请表](https://docs.google.com/forms/d/e/1FAIpQLScRHcoVzxOzGhoaB1POCit_wztF4PCvzM4p5gJ4YLXDFQGDSg/viewform?usp=sharing)申请访问权限。我们需要你的洞察，让每一位 Grafana 用户的体验都更好。

*[Grafana Cloud](https://grafana.com/products/cloud/) 是上手 metrics、logs、traces 与 dashboard 最省事的方式。我们提供慷慨的永久免费额度和覆盖各种场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user)。*

---

## 总结

- **Cloud Link 的定位是网关，不是迁移工具。** 它解决的是「试用成本」和「迁移恐惧」两个具体问题，而不是要你把本地部署整体搬上云。
- **两个方向的心智模型很清晰。** Import = Cloud 产品按需落到本地；Export = 本地资产按需送到 Cloud。判断自己该用哪个，只看「我想在谁的界面上工作」。
- **按资源勾选是它最重要的设计选择。** 全量迁移之所以让人犹豫，往往不是技术问题而是数据合规与噪声问题；能只挑 dashboard 和数据源过去，试用门槛立刻降一个量级。
- **experimental 标签要当真。** 当时它需要申请开通，且依赖生成的 CLI 脚本与 provisioning 文件，意味着版本演进期行为可能变化，不适合放在关键生产路径上。
- **它是后续 Cloud 集成体验的先行版本。** hackathon 出身、解决内部真实痛点、再逐步产品化，这条路径在 Grafana Labs 的产品线上反复出现。
