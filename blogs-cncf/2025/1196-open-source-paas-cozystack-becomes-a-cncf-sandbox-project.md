# 开源 PaaS 项目 Cozystack 成为 CNCF 沙箱项目

> 原文标题：Open Source PaaS Cozystack Becomes a CNCF Sandbox Project
> 原文链接：https://www.cncf.io/blog/2025/04/28/open-source-paas-cozystack-becomes-a-cncf-sandbox-project/
> 发布日期：2025-04-28

---

## 核心要点

- 2025 年 2 月 28 日，CNCF 技术监督委员会（TOC）投票**全票通过**，接纳用于构建私有云与 PaaS 的平台 Cozystack 进入 CNCF Sandbox，项目目前已进入 onboarding 流程。
- Cozystack 以 Apache 2.0 许可运行在裸金属之上，把 Talos Linux 装配成「裸金属上的云」，对外提供托管 Kubernetes 集群、DBaaS、AppaaS 与基于 KubeVirt 的虚拟机。
- 项目自带一套可观测性与告警栈：VictoriaMetrics、VictoriaLogs、Grafana、Alerta，用户开箱即用，无需自建。
- 项目由 Ænix 开发维护，核心作者 Andrey Kvapil（社区昵称 kvaps）同时是 Linstor、KubeVirt、Kamaji、Kubernetes、Cilium 等项目的活跃贡献者。
- 捐给 CNCF 的核心意义是**许可承诺**：Cozystack 将永久保持 Apache 2.0，不会重演 MongoDB、Redis、Terraform、Vault 改协议闭源的路径。
- 团队计划在 2025 年秋季申请进入 CNCF Incubating；当前开发重点是虚拟机的 GPU 支持，用于直接在平台上跑 AI/ML 负载。

## 导读

这是一篇项目晋级公告兼产品介绍：Cozystack 从 Ænix 公司的开源项目变成 CNCF Sandbox 项目，官方需要同时回答三个问题——它是什么、这对用户意味着什么、接下来做什么。文章的答案相当直白：它是一个把裸金属服务器变成私有云的 PaaS，卖点是「托管 Kubernetes + 数据库 + 虚拟机 + 可观测性」一体交付，且性能不被虚拟化层吃掉。真正值得关注的是它对「开源许可不可撤回」的强调，作者把 MongoDB、Redis、Terraform、Vault 的改协议历史当作反面案例，这也是不少基础设施项目选择把商标与版权交给基金会的原因。文末三条客户与维护者的引语，提供了外部视角的佐证。

---

2025 年 2 月 28 日，CNCF 技术监督委员会（TOC）成员完成投票，一致同意接纳 Cozystack 进入 CNCF Sandbox。Cozystack 是一个用于构建私有云与 PaaS 的平台，项目目前正在走 onboarding 流程。下面我们拆解这件事在实践中意味着什么、Cozystack 是什么，以及 CNCF Sandbox 代表什么。

### Cozystack 是什么？

Cozystack 是一个开源平台，让你能在裸金属上创建一朵云，用来部署久经验证的云原生与开源工具：托管 Kubernetes 集群、数据库即服务（DBaaS）、应用即服务（AppaaS），以及基于 KubeVirt 的虚拟机（完整组件列表见项目文档）。Cozystack 还提供了一套现成的可观测性与告警栈，基于 VictoriaMetrics、VictoriaLogs、Grafana 与 Alerta 构建。

服务提供商与托管商、银行、SaaS 方案厂商、医疗科技、金融科技、AI/ML 服务等各类公司都在用 Cozystack 向客户交付托管服务、托管 Kubernetes 与数据库——这些负载直接跑在硬件上，从而保证最大性能与服务稳定性。此外，Cozystack 也可以用来构建跨地域（geo-distributed）集群。

该平台由 Ænix 开发与维护。Cozystack 的核心开发者与创建者是 Andrey Kvapil，他在工程社区里的昵称是「kvaps」，是 Linstor、KubeVirt、Kamaji、Kubernetes、Cilium 等项目的活跃贡献者。

下图示意 Cozystack 的分层结构：

{{< figure src="/images/posts/cncf/1196-open-source-paas-cozystack-becomes-a-cncf-sandbox-project/01-stack.svg"
    caption="Cozystack 自下而上分四层：裸金属、Talos Linux 之上的平台层、开箱即用的可观测性栈，最上面才是托管 Kubernetes / DBaaS / AppaaS / 虚拟机等对外服务。" >}}

> 💡 **译注**：Cozystack 之所以强调「跑在裸金属上」，是因为它把 Talos Linux（一个不可变、API 驱动的 Kubernetes 专用操作系统）直接装在物理机上，而不是先铺一层 VMware/KVM 再叠 Kubernetes。少了一层虚拟化，数据库这类对 I/O 延迟敏感的工作负载能拿到接近物理机的性能；代价是集群的伸缩粒度变成「整台机器」，不适合弹性要求极高的场景。至于「Bare Metal Cloud」这个词，指的正是这种「用云的交付方式管理自有硬件」的形态。

### 这对用户意味着什么？

把项目转交给 CNCF，等于向所有 Cozystack 用户承诺：平台将始终以 Apache 2.0 许可提供，不会重演 Mongo、Redis、Terraform、Vault 这类项目的命运——它们的许可被改成闭源，不再符合 Open Source Initiative 的判定标准。从此以后，Cozystack 的权利归属于非营利行业组织 CNCF。

更进一步，加入 CNCF 也意味着有机会把广泛的工程社区拉进 Cozystack 的开发与使用，让项目管理更透明。贡献者与用户基数的扩大，反过来会显著加快平台的发展，并探索出更丰富的使用场景。

Ænix CEO、Cozystack 创建者 Andrey Kvapil：

> *「我相信诚实而纯粹的 open source，也相信我们用来构建平台的那些工具；我很高兴我们能对社区有所贡献。短短一年时间里，我们这支由优秀工程师组成的小团队，在客户与开源社区的支持下，做出了一个配得上进入 CNCF 的项目。这确实是一项重要成就。感谢每一位在这段时间里相信并支持我们的人。我们会继续改进平台，并计划今年秋天申请 CNCF Incubating 状态。从工程角度看，我们已经是成熟项目，也为此做好了准备。现在的首要任务是打磨项目管理流程与社区互动方式。」*

Hidora CEO 兼创始人 Matthew Robin：

> 「*Cozystack 在简化复杂云基础设施部署方面是一次实质性进步。它进入 CNCF Sandbox 是一个重要里程碑，会加速它的采用，并通过社区协作丰富其生态。我们相信 Cozystack 将在为各种规模的企业普及云原生技术方面扮演关键角色。*」

FluxCD 与 Cozystack 维护者 Kingdon Barrett：

> *「Cozystack 把最前沿的开源云原生技术组合在一起——如果让我自己动手、走那条艰难的路，大概要花 6 个月才能搞清楚它们怎么拼在一起。它就是 Talos Linux，被配置成裸金属上的一朵云，半小时左右就能跑起来！」*

Ænix 将继续积极开发平台，并为客户与社区用户提供支持。

### 接下来做什么？

我们的开发团队目前正在完成虚拟机的 GPU 支持，并在积极测试这项新功能。它将让 AI 与 ML 工作负载可以直接跑在平台上。

其他正在做的事情，可以看我们的[公开路线图](https://cozystack.io/docs/roadmap)。

### 相关链接

- [Cozystack 官网](https://cozystack.io)
- [GitHub](https://github.com/cozystack)
- [Telegram 社区](https://t.me/cozystack)
- [Slack 社区](https://slack.k8s.io)（需要先在 Kubernetes Slack 工作区注册）
- [社区会议日历](https://calendar.google.com/calendar/embed?src=cozystack.io)
- [Cozystack 社区会议录像](https://youtube.com/cozystack)
- [CNCF Landscape 上的 Cozystack](https://landscape.cncf.io)
- [CNCF Sandbox 项目列表中的 Cozystack](https://www.cncf.io/sandbox-projects/)
- [Devstat 上的 Cozystack](https://devstats.cncf.io)

---

## 总结

- **晋级路径**：2025-02-28 TOC 全票通过进入 Sandbox，目标是 2025 年秋季申请 Incubating。Sandbox 只代表「值得培养」，不代表生产成熟度背书。
- **产品定位**：把裸金属服务器变成私有云 PaaS，交付四类服务——托管 Kubernetes、DBaaS、AppaaS、KubeVirt 虚拟机，外加一套 VictoriaMetrics / VictoriaLogs / Grafana / Alerta 的可观测性栈。
- **真正的价值主张是许可**：Apache 2.0 永久有效、权利归属 CNCF，直接对冲「开源项目改协议」的风险。评估这类基础设施时，许可证归属比功能列表更值得先看一眼。
- **适用边界**：适合有自有硬件、需要一体化交付托管服务的服务商与企业；如果只需要托管数据库，直接用云厂商的 DBaaS 更省事。
- **下一步看 GPU**：虚拟机的 GPU 支持一旦落地，Cozystack 才能承接 AI/ML 推理这类负载，这也是它从「托管 Kubernetes 平台」向「AI 基础设施」延伸的关键一步。
