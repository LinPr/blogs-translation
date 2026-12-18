# 数字政府云服务商 PayIt 如何用 Grafana 与 Prometheus 支撑云原生规模的可观测性

> 原文标题：How PayIt, a secure cloud service provider for digital government, uses Grafana and Prometheus for observability at cloud native scale
> 原文链接：https://grafana.com/blog/how-payit-a-secure-cloud-service-provider-for-digital-government-uses-grafana-and-prometheus-for-observability-at-cloud-native-scale/
> 发布日期：2021-04-27

---

## 核心要点

- PayIt 自 2015 年起用 Grafana 做告警与可观测性，同年就开始用 Kubernetes 做容器编排，属于极早期采用者。
- 当前共有 36 个 Grafana dashboard、数百个 panel，其中约一半是 Kubernetes 相关（集群、pod、工作流、工作负载、控制面监控），其余覆盖 Java 服务、node 服务与指标。
- 起步方式是复用社区 dashboard，而不是从零设计；此后才按业务需要自建定制面板。
- 关键收益不是「图好看」，而是可见性下沉：任何有 PayIt 邮箱的人都能通过认证查看 dashboard，支持团队不必再等维护团队，削减了一个面向客户体验的瓶颈。
- 转折点是意识到「可以把已有数据可视化，并让它对非工程人员可读」——这个「啊哈」时刻改变了内部处理问题的方式。

## 导读

这是一篇客户案例，回答的问题是「服务数量和集群数量涨上去之后，小团队怎么还能说清楚系统在发生什么」。PayIt 的路径有代表性：先用社区 dashboard 快速建立可见性，再让 Grafana 的认证体系把这份可见性扩散到非工程角色，最后才谈定制化。读完你会看到一个 36 个 dashboard 的真实规模是怎么长出来的、为什么「不要求专门技能就能做 dashboard」这件事对业务团队很重要，以及可观测性平台的价值为什么会落在「谁能在几分钟内看到数据」而不是「有多少块面板」。

---

一趟去 DMV（美国车辆管理局）的经历——以及「这个系统一定存在更好、更现代的做法」这个念头——催生了 [PayIt](https://payitgov.com/)，一家 2013 年上线的、面向数字政府的安全云服务商。公司的使命是帮助州、地方与政府机构更好、更有效地触达公民，把依赖线下柜台缴费的方式转向[数字缴费](https://payitgov.com/payit-express-online-payment-processing/)。

自 2015 年起，PayIt 就依赖 [Grafana](https://grafana.com/grafana/) 满足其告警与可观测性需求。Grafana 帮助这家公司成功地向外部客户交付了一款获奖产品，同时也为内部团队提供了监控复杂系统、快速定位问题所需的数据。

PayIt 采用基于微服务的架构，并且是 Kubernetes 的极早期采用者——从 2015 年起就用它做容器编排。

在创业初期——也就是开始使用 Grafana 之前——PayIt 只有一个 Kubernetes 集群，基础设施团队手工就能把一切盯住。日志里的杂讯也很少，服务日志和文件都容易找。

但随着业务规模扩大、公司推出更多服务，他们再也没有简单的办法判断：某个下游服务是否正在影响上游的另一个服务，或者该查什么才能弄清楚。排查面向用户的问题也变得越来越困难。

PayIt 一直在寻找云原生方案，最终在 Grafana 和 [Prometheus](https://grafana.com/oss/prometheus/) 上找到了答案。

## 接入社区 dashboard 生态

PayIt 目前有 36 个 Grafana dashboard，由数百个 panel 组成。其中约一半是基于 Kubernetes 的（集群监控、pod 监控、工作流、工作负载、控制面监控）。其余覆盖 Java 服务、node 服务以及各类指标。

团队借助现成的[社区 dashboard](https://grafana.com/grafana/dashboards)，很快就上手了 Grafana。「有了 Grafana dashboard，我们不需要去推断任何东西，一切都明确摆在那里。」PayIt 维护团队的软件工程经理 Matt Menzenski 说。由于创建 Grafana dashboard 并不需要专门技能，PayIt 也得以构建一些针对业务特定需求量身定制的 dashboard。

下图是 PayIt 这套可观测性链路的形态：

![PayIt 的指标链路：Kubernetes 上的微服务与 windows/node 收集器被 Prometheus 抓取，Grafana 在其上渲染 36 个 dashboard，并通过邮箱认证把同一份可见性开放给工程与非工程角色。](/images/posts/grafana/647-how-payit-a-secure-cloud-service-provider-for-digital-government-uses-grafana-and-prometheus-for-observability-at-cloud-native-scale/01-observability-flow.svg)

*PayIt 的生产 Node 服务 dashboard*

Menzenski 说，当他们意识到可以把已有数据可视化、并让它对非工程人员更易理解时，那是一个真正的「啊哈」时刻。

借助 Grafana，PayIt 能够发现并阻止影响客户的问题，也改变了许多问题在内部的处理方式。任何拥有 PayIt 邮箱的人都能通过认证查看 dashboard，因此包括支持团队在内的非工程人员也能拿到数据。于是在处理支持问题时，不再需要等维护团队——那原本是一个潜在的客户体验瓶颈。

> 💡 **译注**：这里的机制值得说透。Grafana 的认证默认走 `auth.proxy`（或同类的邮箱头透传）——反向代理把登录邮箱塞进请求头，Grafana 据此自动建用户并按组织角色授权，于是「谁能看图」这件事从「发账号」变成了「有没有公司邮箱」。这个看似很小的设计，把 dashboard 从工程团队的私有工具变成了跨部门的共享事实来源：支持人员不必再向维护团队索要截图或口头结论，问题从「上报—转述—确认」变成「直接看」。代价是仪表盘的受众扩大了，panel 的命名与单位必须对非工程读者可读，这反过来要求团队把 dashboard 当成产品来维护。

既然已经知道 Grafana 能为他们做什么，PayIt 正在考虑更广泛的用法。

「有很多潜力我们才刚刚开始想。」Menzenski 说，「我个人觉得，我在这个工具上能做的事，我才刚刚摸到表面。」

想进一步了解 PayIt 如何使用 Grafana，可以看他们的完整成功案例[点这里](https://grafana.com/success/payit/)。

*上手 Grafana、[Prometheus](https://grafana.com/oss/prometheus)、[Loki 日志](https://grafana.com/oss/loki)与 [Tempo 链路追踪](https://grafana.com/oss/tempo) 最省力的方式就是 Grafana Cloud，我们最近新增了免费套餐并升级了付费套餐。如果你还没在用 Grafana Cloud，[今天就免费注册](https://grafana.com/signup/cloud/connect-account/)看看哪个套餐适合你的用例。*

---

## 总结

- **规模不是障碍，「看不见」才是**：单集群时代手工监控够用，多服务之后真正的缺口是「下游影响上游」这条链路上没有查询入口，Grafana + Prometheus 填的正是这个洞。
- **先用社区 dashboard，再谈自建**：36 个 dashboard 里一半来自 Kubernetes 生态的现成模板，这是小团队在指标爆发期最省力的起手式。
- **认证方式决定了价值的扩散半径**：邮箱认证让支持团队直接看到数据，把「等维护团队确认」这一步从流程里删掉了，收益直接体现在客户体验上。
- **对 dashboard 的要求会随受众变化**：一旦非工程人员也在看，panel 的命名、单位、阈值就必须自解释，仪表盘要从「工程师临时画的图」升级成「产品」。
- 一句话：这个案例的关键结论是——可观测性的回报取决于数据能被多少角色在多久之内看到，而不是取决于建了多少块面板。
