# Grafana Cloud k6 正式发布：把性能测试与可观测性合到一处

> 原文标题：Introducing Grafana Cloud k6: unified performance testing and observability
> 原文链接：https://grafana.com/blog/grafana-cloud-k6-performance-testing-announcement/
> 发布日期：2023-03-22

---

## 核心要点

- Grafana Cloud k6 即日起正式可用（GA），面向所有**非** k6 Cloud 存量的 Grafana Cloud 用户；存量 k6 Cloud 用户不受影响，后续再迁移到新体验。
- 支持 20 多个地理区域发起全球分布式压测，单次测试最高 100 万并发虚拟用户或每秒 500 万请求。
- Free 套餐每月含 500 虚拟用户小时（VUh），Pro 套餐 1,000 VUh，Advanced 套餐的 Flexible Spend Commit 默认包含 k6。
- 脚本用 JavaScript 编写，可直接接 CircleCI、GitHub Actions、GitLab、Jenkins、Azure Pipelines，并以 SLO 作为通过/失败判据。
- k6 测试结果进了 Grafana Cloud 就能和服务端 metrics、traces、logs 关联，把「黑盒压测」变成能定位根因的全栈排查。

## 导读

性能测试的价值本来在于「在客户受影响之前发现问题」，但传统压测工具把 Dev、Ops、QA 隔成了三个孤岛：脚本难写、扩容靠自建、结果只有一张响应时间曲线。Grafana Cloud k6 想解决的就是这条链路上的三段断裂——开发能自己写脚本、压测规模交给托管平台、结果直接落进可观测性后端。这篇文章介绍了产品定位、分布式压测的规格上限，以及 k6 结果如何与 metrics、traces、logs 关联来压低 MTTR，并给出了各套餐的 VUh 配额。

---

组织用负载测试与性能测试来避免问题波及客户，这在今天这个「数字化优先」的世界里是保持竞争力的前提。而随着云原生技术和 DevOps 的兴起，软件团队必须把性能测试左移，往开发阶段挪。

然而，传统的负载测试与性能测试工具并没有跟上节奏，反而让开发、运维和 QA 团队彼此割裂。结果就是：发布速度变慢、生产质量下降、客户满意度走低。

基于这一点，我们很高兴推出 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt)——一个完全托管、可弹性伸缩的跨职能负载与性能测试方案。作为 Grafana Cloud 里的新成员，它让开发、运维和 QA 团队能够预防系统故障，稳定交付快速且可靠的应用。

> Grafana Cloud k6 从今天起对所有**不是** k6 Cloud 存量客户的 Grafana Cloud 用户正式可用。存量 k6 Cloud 客户**不会**受到影响——他们会在稍后迁移到新体验。想了解更多产品信息，可以查看[文档](https://grafana.com/docs/grafana-cloud/k6?pg=blog&plcmt=body-txt)和[网站](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt)。

Grafana Cloud k6 建立在 [Grafana Labs 于 2021 年 6 月收购 k6](https://grafana.com/about/press/2021/06/17/grafana-labs-brings-modern-open-source-load-testing-to-observability-with-acquisition-of-k6/?pg=blog&plcmt=body-txt)的基础之上，通过统一的用户体验，把世界级的负载与性能测试能力原生集成进 Grafana Cloud。

在这篇文章里，我们会探讨 Grafana Cloud k6 如何帮助你：

- 把负载与性能测试左移，提升发布信心与发布速度
- 按需运行测试，并轻松扩容以跟上业务需求
- 借助全栈可见性缩短平均修复时间（MTTR）

## 把负载与性能测试左移，提升发布信心与发布速度

开发者最适合测试自己写的代码。代码是他们构建的，意味着他们离代码最近，也最清楚它应该怎样运转。相比把外部角色拉进来的传统测试方式，这条路也更快、更高效。但遗留的负载测试工具并不适合开发团队：有些用晦涩的领域特定语言写脚本，有些干脆是为「发布前才介入的专职 QA 团队」设计的。

当开发者不参与测试，或者开发与 QA 团队之间协作不畅时，代价就是昂贵的发布延期和不必要的软件重写。

Grafana Cloud k6 提供了以开发者为中心、便于协作的测试体验，拆掉了传统 Dev、QA、Ops 之间的墙。k6 的 API 和 CLI 易用、灵活、强大，文档也完善。而且 k6 用 JavaScript 作为脚本语言，开发和 QA 工程师都熟悉。

此外，用户可以把 k6 轻松接入 CI/CD 工具，比如 CircleCI、GitHub Actions、GitLab、Jenkins 和 Microsoft Azure Pipelines，从而自动化测试，并用 SLO 作为通过/失败的判据。

## 按需运行测试，并轻松扩容以跟上业务需求

从一台机器跑一次负载测试是一回事；从多个地理位置并发地生成并编排几十个大测试，完全是另一回事。

服务器同步和数据库瓶颈是可扩展压测架构的主要挑战，但在实现「并发、分布式测试」架构时，还会冒出更多问题。即便是性能最好的时序数据库，也可能在存储一次大规模负载测试的结果时吃力。

> 💡 **译注**：压测结果本身就是高基数时序数据——每个虚拟用户、每个 URL、每个自定义指标标签都会生成独立的 series，百万级并发轻松产生上亿条时间线。这就是为什么原文强调「最好的 TSDB 也可能撑不住」，也是压测平台通常要把原始结果聚合后再写入存储的原因。

除此之外，自建方案通常意味着「组织知识」只存在于某个人或某个小团队脑子里，这对组织本身就是风险。它还意味着公司要专门拉出团队去做一件并非自己核心竞争力的事。对大多数组织来说，负载测试最后只是又一个功能单薄、还需要额外维护负担的内部项目。

因为 Grafana Cloud k6 提供的是完全托管、可弹性伸缩的方案，组织可以跳过自建与维护压测基础设施的麻烦，专注于改进产品。用 k6，用户可以运行全球分布式测试，最高 100 万并发用户或每秒 500 万请求，覆盖 20 多个地理区域。这能保证无论终端客户在哪里，体验都不打折。用户也可以选择从自己的基础设施、专属 IP 或私有负载区（private load zone）发起测试，以获得更好的隐私性或应用安全性。

尽管我们认为 Grafana Cloud k6 是 k6 和 Grafana Cloud 中性能测试能力的一大步，k6 早已用现有用户证明了自身的价值。正如 fuboTV 工程总监 Anton Khabaiev [曾说过的](https://grafana.com/success/k6-fubotv/?pg=blog&plcmt=body-txt)：「Grafana k6 的可靠性和可用性，让我们能把时间花在构建支撑 fuboTV 产品的优秀功能上，而不是整天担心潜在的性能回归问题。」有了这次更深度的集成，我们很期待看到用户在这个领域还能做出什么。

## 用全栈可见性缩短平均修复时间

一次负载测试或性能测试结束之后，用户需要解读结果、快速发现问题。传统压测方案被视作「黑盒测试」，只提供响应时间、流量、错误率这类高层性能指标。这些指标能暴露出「有性能问题」，但用户还得再钻进应用和基础设施内部去找根因。

于是团队只能在多个监控工具和测试工具之间来回切换，MTTR 因此被拉长。所以并不奇怪：根据[最近的一项调研](https://www.mabl.com/reports/testing-in-devops-2022)，27% 的团队表示，最大化测试价值时最大的挑战是「缺少定位根因所需的信息」，另有 22% 表示拖后腿的是缺陷处理流程太慢。

Grafana Cloud k6 在测试运行过程中就提供开箱即用的实时可视化，其智能的 [Performance Insights](https://grafana.com/docs/grafana-cloud/k6/analyze-results/get-performance-insights/?pg=blog&plcmt=body-txt) 算法会自动把测试与应用性能相关的问题浮出水面。更重要的是，因为 Grafana Cloud k6 完整集成在 Grafana Cloud 中，用户可以在 Grafana 仪表盘里直接可视化并查询 k6 测试，把 k6 测试结果与服务端 metrics、traces、logs 关联起来，快速定位根因——全程不用切换平台。

## 从被动响应转向主动预防，就是现在

现有的 Grafana Cloud Free 客户，套餐里已经包含每月 500 虚拟用户小时。对 Grafana Cloud Pro 客户，这个数字提升到 1,000。直接在左侧竖排导航里找到 Grafana Cloud k6 的图标，就可以开始测试了！

对于现有的 Grafana Cloud Advanced 客户：所有 Flexible Spend Commit 默认都包含 k6。定制价格请联系你的客户成功经理。

*还不是 Grafana Cloud 用户？你可以* *[注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=grafana-cloud-k6-announcement)* *，其中包含每月 500 免费虚拟用户小时（VUh），或者* *[在这里联系我们](https://grafana.com/contact?about=k6&pg=blog&plcmt=grafana-cloud-k6-announcement)**。*

---

## 总结

- **定位是「统一体验」，不是新压测引擎**：k6 的 JS 脚本与 CLI 能力原样保留，Grafana Cloud k6 补的是托管编排、结果存储和与可观测性后端的打通。
- **计费单位是 VUh（虚拟用户小时）**：Free 500 / Pro 1,000 / Advanced 走 Flexible Spend Commit。选型时先按「并发用户数 × 测试时长」估算，再对比套餐配额，别只看并发上限。
- **规格上限记住两个数**：100 万并发虚拟用户、500 万 RPS，覆盖 20+ 区域。这类分布式测试的瓶颈通常在结果写入而不是施压端，所以托管形态对大多数团队更划算。
- **真正的差异点在关联分析**：能定位根因的前提是 k6 结果与 metrics/traces/logs 在同一平台、同一时间轴上可查，这也是「黑盒压测 → 全栈排查」的分界线。
- **迁移有边界**：存量 k6 Cloud 客户此阶段不迁移、不受影响，不要按这篇公告去规划他们的切换时间表。
