# 美国国防部正式授权 Grafana、Grafana Enterprise 与 Loki 供其 10 万名开发者使用

> 原文标题：The U.S. Department of Defense formally authorizes Grafana, Grafana Enterprise, and Loki for its 100,000 developers
> 原文链接：https://grafana.com/blog/the-u-s-department-of-defense-formally-authorizes-grafana-grafana-enterprise-and-loki-for-its-100000-developers/
> 发布日期：2021-09-30

---

## 核心要点

- Grafana、Grafana Enterprise、Grafana Loki 同时获得美国国防部 Iron Bank 的正式授权，覆盖约 10 万名涉密与非涉密软件项目的员工与承包商。
- 授权后，DoD 团队可以「直接选用并立即部署」，不需要再走额外的审批与安全认证流程。
- Prometheus 同样通过了 Iron Bank 授权；Grafana Labs 是该 CNCF 监控项目的主要贡献方之一。
- 背景是 2018 年启动的 Enterprise DevSecOps Initiative，目标是把过去 3–10 年的软件交付周期压到「相关性的速度」。
- Iron Bank 提供的是经过严格审查、数字签名并加固的容器镜像仓库，是 DoD 内部分发开源组件的唯一合规入口。

## 导读

这篇公告回答的是一个很具体的问题：一个开源可观测性项目要进美国国防部的采购白名单，需要跨过哪道门。答案是 Iron Bank —— DoD 的加固镜像仓库。文章同时给出了授权带来的实际收益（10 万人免审部署）、DoD 自身的现代化背景（2018 年的 DevSecOps 倡议），以及美国空军首席软件官对「为什么要 Grafana」的一段解释。读完你会明白，在受监管环境里，可观测性工具能否被采用的决定因素往往不是功能，而是供应链合规。

---

就在不久之前，为美国国防部（U.S. Department of Defense，DoD）工作的开发团队交付软件可能需要三到十年。美国空军首席软件官 Nicolas M. Chaillan 在[一份 CNCF 案例研究](https://www.cncf.io/case-studies/dod/)中表示：「当时大多数团队都在用瀑布式开发，没有最小可行产品，没有增量交付，也没有来自终端用户的反馈回路。尤其在涉及 AI、机器学习和网络安全时，所有人都意识到我们必须跑得更快。」

于是在 2018 年，DoD 启动了 [Enterprise DevSecOps Initiative](https://software.af.mil/dsop/documents/)，以现代化 DoD 的软件开发方式，从而「以相关性的速度」（at the speed of relevance）交付安全、有韧性的应用。该倡议包含一项强制要求：使用 Kubernetes 容器编排以及其他开源技术；同时建立了 Iron Bank —— 一个经过严格审查的仓库，存放为各类优秀开发工具与软件能力提供的、带数字签名的加固容器镜像。

今天，我们很高兴地宣布，[Grafana](https://grafana.com/oss/grafana/?pg=the-u-s-department-of-defense-formally-authorizes-grafana-grafana-enterprise-and-loki-for-its-100000-developers&plcmt=in-text)、[Grafana Enterprise](https://grafana.com/products/enterprise/?pg=the-u-s-department-of-defense-formally-authorizes-grafana-grafana-enterprise-and-loki-for-its-100000-developers&plcmt=in-text) 和 [Grafana Loki](https://grafana.com/oss/loki/?pg=the-u-s-department-of-defense-formally-authorizes-grafana-grafana-enterprise-and-loki-for-its-100000-developers&plcmt=in-text) 已获得 Iron Bank 的正式授权。这意味着，参与 DoD 涉密与非涉密软件项目的 10 万名员工与承包商，可以轻松选用并立即部署我们的软件，而无需额外的审批与安全认证。[Prometheus](https://grafana.com/oss/prometheus/?pg=the-u-s-department-of-defense-formally-authorizes-grafana-grafana-enterprise-and-loki-for-its-100000-developers&plcmt=in-text) —— 这个 Grafana Labs 深度参与贡献的 CNCF 监控项目 —— 同样获得了 Iron Bank 的授权。

> 💡 **译注**：这里的「授权」不是指商业许可，而是指**供应链合规**。在 DoD 这类环境里，任何进入生产环境的容器镜像都必须先被 Iron Bank 收录：镜像要经过漏洞扫描、加固、数字签名，之后才允许被拉取部署。因此「进 Iron Bank」相当于同时完成了安全评估与采购准入两件事 —— 一次审查，全组织通行。这也解释了为什么公告强调「无需额外审批」：在此之前，每个团队想用 Grafana，都得自己再走一遍认证流程。对开源项目而言，这道门通常是进入政府市场的真正门槛，比功能对比更决定性。

「DoD 的团队需要最好的工具，才能更好、更快地构建关键应用，」Chaillan 说。「对开发者来说，Grafana 是一个关键选项 —— 它提供了独一无二的可视化与仪表盘能力。它与众多数据源的互操作性对 DoD 至关重要；我们是这个星球上最大的组织之一，深知一套方案无法适配所有人。Grafana、Prometheus 和 Loki 获得 Iron Bank 授权，让我们的团队能立即用上强大的可观测性工具 —— 这些工具对于保持 DoD 软件可靠运行、拿到正确的洞察不可或缺。」

---

## 总结

- **授权的实际含义是「免审部署」**：10 万名 DoD 员工与承包商可以直接拉取 Grafana、Grafana Enterprise、Loki 的镜像，不必再走单独的安全认证。
- **Iron Bank 是准入闸门，不是应用商店**：它是 DoD 自建的、经过加固与签名的容器镜像仓库，通过了它就等于同时通过了安全评估与采购准入。
- **这次是成套通过而非单点**：可视化（Grafana / Grafana Enterprise）、日志（Loki）、指标（Prometheus）三条线一起进入白名单，可观测性栈的拼图才算完整。
- **推动力来自交付速度的硬约束**：从 3–10 年压缩到「相关性的速度」，是 2018 年 Enterprise DevSecOps Initiative 的原始动机，工具选型服务于这个目标。
- **互操作性被当作一等需求**：Chaillan 把「对接多种数据源」放在功能之前强调，因为它对应的是「一个巨型组织不可能只用一种方案」这个现实。
- 一句话：在受监管市场里，可观测性工具能不能被用起来，往往取决于它有没有先过供应链合规这一关。
