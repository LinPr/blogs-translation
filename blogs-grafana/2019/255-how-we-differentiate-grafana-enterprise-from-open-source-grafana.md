# 我们如何划分 Grafana Enterprise 与开源版 Grafana 的边界

> 原文标题：How We Differentiate Grafana Enterprise from Open Source Grafana
> 原文链接：https://grafana.com/blog/how-we-differentiate-grafana-enterprise-from-open-source-grafana/
> 发布日期：2019-09-05

---

## 核心要点

- Grafana Enterprise 的付费内容由三块组成：Datadog、Splunk、New Relic、AppDynamics、Oracle、Dynatrace 等商业监控工具的官方维护插件；LDAP 后台同步、团队同步、数据源权限、SAML 等企业认证与权限能力；以及 24x7x365 follow-the-sun 支持。
- 插件按「打包」而非「单点」售卖：订阅 Enterprise 即可一次性拿到全部商业数据源集成，前提是你本来就是这些工具的付费客户。
- 划线的判据不是「功能是否高级」，而是「是否只在生产、大规模、需要长期运行后台任务的管理场景下才有意义」。
- 同一个 v6.4 里，LDAP 的持续同步进企业版，LDAP 配置的「同步效果预览」放回开源版——两条决定用的是同一把尺子。
- 企业支持范围可以延伸到自建的 Prometheus、Loki、Cortex，并不只覆盖 Grafana 本身。

## 导读

这篇短文回答的是一个所有 open core 公司都会被追问的问题：到底哪条线该划在开源版之外。作者没有列功能对比表，而是给出了判据本身——功能是否只在大规模生产环境、需要长期后台运行和明确责任边界时才产生价值。两个 LDAP 相关的决定是最好的样本：持续同步因为涉及「一直跑着的后台行为」进企业版，而配置预览因为对所有用户都立刻有用而放回开源版。读完你能理解这套划线逻辑，也能预判后续 Grafana Enterprise 会往哪儿长。

---

我们希望把 Grafana Labs 建成一家可持续的开源公司。为了同时支撑开源项目本身与 [Grafana](https://github.com/grafana/grafana) 社区的活跃，我们提供了一整套付费产品与服务。[Grafana Enterprise](https://grafana.com/products/enterprise?pg=how-we-differentiate-grafana-enterprise-from-open-source-grafana&plcmt=in-text) 上线一年多，它为已经成熟或正在走向成熟、有企业级要求的组织补上了若干关键能力，扩展了 Grafana 的功能范围。

本文会讲其中一部分功能，以及我们依据什么决定某个功能该进 Grafana Enterprise。

## Grafana Enterprise 的差异

***高级插件（Premium Plugins）***：Grafana Enterprise 的核心组件之一，是一批与其他商业监控工具的集成，包括 Datadog、Splunk、New Relic、AppDynamics、Oracle 和 Dynatrace，这些集成由 Grafana Labs 团队开发、维护并提供支持。我们还在不断增加新的数据源。

我们的判断是：如果你已经在为这些公司付费，并且因为能在 Grafana 里看到这些数据而获得价值，那你同样可以成为 Grafana Labs 的付费客户。

由于我们发现很多客户同时使用其中好几种工具，只要订阅 Grafana Enterprise，就能一次性拿到全部集成。这样公司里各个团队都能从 Grafana 获得价值，整条业务链也能更接近「Grafana 作为单一窗格」的集中式可观测性。

***认证与安全***：对企业而言，在全公司推广一个工具时最大的挑战之一，是管理既有用户的访问控制，并减少新老用户的管理摩擦。为帮助跨越这些障碍，Grafana Enterprise 提供了 [LDAP 后台同步](https://grafana.com/docs/auth/enhanced_ldap/?pg=how-we-differentiate-grafana-enterprise-from-open-source-grafana&plcmt=in-text)、[数据源权限](https://grafana.com/docs/permissions/datasource_permissions/?pg=how-we-differentiate-grafana-enterprise-from-open-source-grafana&plcmt=in-text)和[团队同步](https://grafana.com/docs/auth/team-sync/?pg=how-we-differentiate-grafana-enterprise-from-open-source-grafana&plcmt=in-text)能力。

把这些能力组合起来用，Grafana Enterprise 的管理员就能快速把访问权限开放给所有相关干系人，同时锁住敏感的数据源与仪表盘，而且不必把 Grafana 实例完全拆开。从 v6.4 起，我们还发布了 SAML 集成，以便适配客户现有的身份体系。

> 💡 **译注**：为什么「后台同步」值得单独做成企业版？开源版 Grafana 的 LDAP 是在用户**登录那一刻**把属性映射进来，之后目录里改了组、删了人，Grafana 并不知道。企业版的 enhanced/background LDAP 会周期性把整份目录拉回来对齐，所以「人离职 → 下一次同步就被登出」这种承诺才成立。这类能力的特点是：它是一个**长期运行的后台任务**，一旦出错就是安全事件，供应商必须承担运维责任——这正是我们把线划在企业版的典型判据，而不是「功能看起来更高级」。

***企业级支持***：我们相信让工程师通过 GitHub Issues 和社区站点分享经验很重要，但企业用户要求更多。因此在 Grafana Enterprise 中，我们提供 24x7x365 follow-the-sun 支持、更激进的升级（escalation）路径、响应 SLA，以及专属客户管理团队。

因为我们希望所有客户和项目都能在生产环境中成功，这项支持甚至可以覆盖到使用 Prometheus、Loki 和 Cortex 的自建（on-premises）客户。

关于这些以及其他 Grafana Enterprise 功能，可以在文档里读到更多。下一篇我会更详细地展开。

## 我们如何决定哪些功能进入 Enterprise？

我们的目标是做出优秀的企业级产品，同时绝不削弱开源版 Grafana。为 Grafana Enterprise 开发哪些功能，内部要经过反复讨论；我们瞄准的是那些对企业需求特别有价值、在生产环境和大规模场景下尤其重要的能力。

一个很好的例子是最近的 LDAP 支持工作，它让用户和权限可以在 Grafana 之外管理。

开源版 Grafana 里已经有一版 LDAP 支持，但企业版把它扩展成了持续同步。这带来更快的反馈闭环：LDAP 里的变更一发生，用户的访问权就会被授予（或收回）。考虑到典型企业里的用户数量以及持续的用户管理需求，我们希望控制力度比开源版能提供的更紧。比如，从 LDAP 中移除的用户（例如一位离职的同事）会在同步发生时自动被登出。

与此同时，在 Grafana v6.4 中我们努力让所有人都能更好地使用 LDAP：增加了预览「从 LDAP 同步到 Grafana 会是什么样子」的能力，让安装和修改 LDAP 配置容易了许多。很多厂商会立刻把它划成企业版专属，但我们认为它对任何用 Grafana + LDAP 的人都有明显正面作用，所以把它放回了开源版。

在继续壮大开源项目以及支撑它的付费产品的过程中，我们会坚持这样的决策方式。

[进一步了解 Grafana Enterprise](https://grafana.com/contact)

## 总结

- 划线判据是「场景」而非「功能强弱」：只有在大规模、生产环境、长期后台运行、需要供应商兜底时才发力的能力，进企业版；对所有用户立刻有用的能力，回开源版。
- 付费打包的逻辑建立在客户已有的支出上——你既然在为 Datadog、Splunk、New Relic 付费，把数据接进 Grafana 的集成就有独立的付费价值。
- 企业版的认证能力是一组互相咬合的能力（后台同步 + 团队同步 + 数据源权限 + SAML），单拆任何一个价值都会打折，这也是它按订阅而非按功能售卖的原因。
- 深度定制与开源共享并不冲突：v6.4 同时把 LDAP 持续同步放进企业版、把 LDAP 配置预览放进开源版，说明内部会主动为每个功能找「该去哪边」的答案。
- 容易踩的坑是把「企业版」理解成「功能阉割版」——本文的口径恰恰相反：企业版扩展的是运维与管理边界，而不是把开源功能藏起来。
