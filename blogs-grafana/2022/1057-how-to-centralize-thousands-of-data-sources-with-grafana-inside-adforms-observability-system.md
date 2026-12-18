# 如何用 Grafana 集中管理数千个数据源：走进 Adform 的可观测性系统

> 原文标题：How to centralize thousands of data sources with Grafana: Inside Adform’s observability system
> 原文链接：https://grafana.com/blog/how-to-centralize-thousands-of-data-sources-with-grafana-inside-adforms-observability-system/
> 发布日期：2022-11-19

---

## 核心要点

- Adform 在 2018 年从「各团队自选工具」的创业模式转向集中式监控，技术底座选了 **Grafana + Prometheus**，把监控当作一项内部服务来运营。
- 目前单实例上运行 **1,400+ 块 dashboard**、连接 **1,300+ 个数据源**，覆盖 **86 个 organization**、近 **200 名活跃用户**。
- 用 Grafana 的 organizations 做多租户隔离：DevOps 掌握实例本身，各团队在自己那一小块空间里有管理员权限，同时仍能看到别人的 dashboard。
- 接通 Prometheus Alertmanager 后，全公司任何人都能看到任意告警，排障效率大幅提升，**CPU 核使用量下降 50%**。
- 下一步是补日志与长期存储：Loki 已在全公司 hackathon 中完成 POC（收集 3,000+ 台 VM 的日志），Mimir 进入试验计划。

## 导读

一家从地窖起家的广告技术公司，二十年后要服务 25,000 多家客户，技术栈却被「每个团队挑自己喜欢的工具」拆成了上百套孤岛。Adform 的 DevOps 团队没有走「一刀切重写」的路，而是把 Grafana 做成一个多租户的监控服务：底层统一接 Prometheus，上层用 organization 隔离团队边界。这篇案例值得看的是两个决定——为什么选择「集中实例 + 逻辑隔离」而不是「每个团队自建一套」，以及为什么一个 86 个组织共用的实例反而降低了成本。文末还给出了它们往 Loki、Mimir 扩展的路径。

---

在二十年的时间里，[Adform](https://site.adform.com) 从几个朋友挤在地窖里畅想的梦想，成长为服务全球 25,000 多家客户的领先广告技术平台。成功带来了外部的赞誉，但也带来了内部创新的需求，以支撑公司继续增长。

2018 年时，Adform 仍以创业公司的方式运作，这意味着开发者和各个团队各自挑选最适合自己的工具。结果是一套彼此割裂的系统：效率低下，且不可能维护。DevOps 团队仔细审视了不断扩张的技术栈与数据源，得出结论：他们需要转向一个集中式系统。

「我们甚至没办法让所有东西保持最新，」Adform 的 DevOps 技术负责人 Linas Daneliukas 说。「我们想在我们真正信任的产品之上，把监控做成一种服务。」

他们最终决定在 [Grafana](https://grafana.com/grafana/?pg=blog&plcmt=body-txt) 上构建新的集中式系统，[并与 Prometheus 搭档](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt)。今天，Adform 运行着 1,400 多块 Grafana dashboard，它们连接了 1,300 多个数据源，覆盖 86 个 organization、近 200 名活跃用户。

Adform 的开发者仍然可以选用自己偏好的工具，但 DevOps 团队如今拥有了所需的全局视角。「作为运维方，我们可以掌控实例本身，而团队可以掌控自己那小块空间，并按自己认为合适的方式发展，」Daneliukas 说。「所以这对我们和他们都是双赢。」

DevOps 团队还把 Grafana 的[在线社区](https://community.grafana.com/?pg=blog&plcmt=body-txt)当作优化技术栈的资源，而 Grafana 的功能与特性路线图也让他们确信自己选对了。「一切都很简单。我们在 Grafana 上没撞到过墙，」Daneliukas 说。「它一直在持续开发。它是最容易的一条路，也是最好的一条路。」

下图示意这套「数据源汇聚到单一实例、再用 organization 切分团队边界」的结构：

![Adform 的集中式监控结构：1,300+ 个 Prometheus 数据源与 Alertmanager 汇入同一个 Grafana 实例，实例内部按 86 个 organization 做逻辑隔离，DevOps 保留实例级管理权，各团队只管理自己的空间。](/images/posts/grafana/1057-how-to-centralize-thousands-of-data-sources-with-grafana-inside-adforms-observability-system/01-org-topology.svg)

## 用 Grafana 把混乱变成协同

日志与监控数据汇聚到一处之后，DevOps 团队用 Grafana 的 [organizations](https://grafana.com/docs/grafana/latest/administration/organization-management/?pg=blog&plcmt=body-txt) 功能，让每个内部团队在 Adform 的 Grafana 实例里拥有彼此隔离的监控体验。借助这种精简而低成本的方式，用户现在既能查看其他 organization 的数据，又对自己所属的组织保有管理员权限。

「这是把团队分开、但仍然给他们可见性的好办法，这样他们能找到彼此的 dashboard 和可视化，」Daneliukas 说。

借助 Grafana 对 [Prometheus Alertmanager](https://grafana.com/docs/grafana/latest/datasources/alertmanager/?pg=blog&plcmt=body-txt) 的内置支持，Adform 的集中监控系统让公司里任何人都能看到并访问任意告警。这种透明度带来了更充分的沟通与更紧密的跨团队协作。

「排障的容易程度是成倍提升的，」Daneliukas 说，并补充道 Adform 把 CPU 核使用量降低了 50%。

## 为下一阶段的增长做准备

Adform 最近在一次全公司规模的 hackathon 中成功完成了 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 的 POC：DevOps 团队用 Loki 收集了 3,000 多台虚拟机上的全部日志。完整落地现已列入他们的路线图。接下来则是试验 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)，以进一步深化统一可观测性能力。

「我们的开发者也想这么做，」Daneliukas 说。「我们从没决定过要把一切都建在 Grafana 之上。它就是自然而然地发生了。我们并不偏爱 Grafana，但不知怎么的，它一次又一次地出现在清单最前面。」

想进一步了解 Adform 的 DevOps 团队如何构建这套集中式可观测性系统，可以查看[完整成功案例](https://grafana.com/success/adform/?pg=blog&plcmt=body-txt)，也可以看看他们接下来要在 Grafana 上做什么。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)** 是上手 metrics、logs、traces 和 dashboard 最省事的方式。我们提供有诚意的永久免费套餐，也有适配各种场景的付费方案。* *[现在即可免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

## 总结

- **集中实例 + 逻辑隔离**，而不是「每个团队自建一套」，是 Adform 这个案例最可复用的判断：Grafana 的 organization 提供了实例级的统一治理与团队级的自治边界，两者不必二选一。
- 迁移的阻力往往不在技术，而在「收走别人的工具」。Adform 的处理方式是保留开发者选择权，同时在监控这一层给出公司标准的默认答案——先统一观测面，再谈统一工具链。
- 告警可见性本身就是协作基础设施：当任何人的告警都能被任何人看到，跨团队的沟通成本会自然下降，这比单纯减少告警数量更有效。
- 「CPU 核使用量下降 50%」这类收益来自削减重复的自建监控组件与数据抓取，而不是 Grafana 本身的某个功能——集中化的收益主要体现在重叠工作的消除上。
- 扩展顺序值得参考：先把 metrics 收敛（Prometheus + Alertmanager），再补 logs（Loki）、再补长期存储（Mimir），每步都能独立验证价值。

> 💡 **译注**：为什么这里要强调 organization 而不是给每个团队单独部署一套 Grafana？因为可观测性系统的成本大头不在查询，而在「运维这套系统本身」——升级、插件、告警通道、证书、权限。N 套实例就是 N 份这类工作，而且跨团队的 dashboard 互访还要额外打通网络与认证。organization 把「数据与配置的隔离」和「实例的运维」解耦：隔离在逻辑层完成，运维只做一次。代价是共享同一个数据库与资源池，所以容量规划、单个租户的查询打爆实例这类风险需要额外关注。
