# 回顾 2023：CNCF、Linux Foundation 与 Top 30 开源项目的开发活跃度

> 原文标题：A look back at CNCF, Linux Foundation, and top 30 open source project velocity in 2023
> 原文链接：https://www.cncf.io/blog/2024/01/17/a-look-back-at-cncf-linux-foundation-and-top-30-open-source-project-velocity-in-2023/
> 发布日期：2024-01-17

---

## 核心要点

- Kubernetes 继续成熟，仍拥有全生态最大的贡献者基数。
- OpenTelemetry 的贡献者规模持续增长，稳居 CNCF 生态内活跃度第二高的项目。
- Cilium 在 2023 年从 CNCF 毕业，在 CNCF Top 30 榜单上前进数位，把 eBPF 推向更广泛的用户。
- Backstage 的增长来自开发者体验这一真实痛点；GitOps 方向则由 Argo 与 Flux 继续培育出大社区。
- Keycloak 于 2023 年以孵化项目身份加入 CNCF，其社区正在推进开源身份与访问管理。
- Kubeflow 首次进入 CNCF Top 30 榜单，体现 CNCF 项目在超大规模 AI 基础设施中的底座作用。

## 导读

这是一份按年度例行发布的「项目活跃度」体检报告，作者用 commit、作者数、PR/issue 数三个维度给 CNCF、Linux Foundation 以及全生态 Top 30 项目排了座次。结论并不意外但值得对照：Kubernetes 依然是体量最大的那一个，OpenTelemetry 是增速最稳的第二个，Kubeflow 则第一次挤进 CNCF 榜单。读完之后你能拿到的不是一张排行榜，而是「哪些技术方向正在被真实的人投入时间」这一层判断——它比 Star 数可靠得多。

---

过去几年我们一直在追踪开源项目的活跃度，这里分享最新一期，聚焦最近 12 个月的数据。借助这些图表，我们可以持续观察哪些趋势与技术正在与开发者和最终用户产生共鸣。作为对比，可以回看 2022 年的[洞察](https://www.cncf.io/blog/2023/01/11/a-look-at-the-2022-velocity-of-cncf-linux-foundation-and-top-30-open-source-projects/)。

以下是我从这些图表中看到的主要结论：

- Kubernetes 继续成熟，拥有最大的贡献者基数
- OpenTelemetry 的贡献者基数持续增长，仍然是 CNCF 生态中活跃度第二高的项目
- Backstage 在成长，它解决的是开发者体验这一重要痛点
- GitOps 在云原生生态中依然重要，Argo 和 Flux 这类项目持续培育出庞大的社区
- Keycloak 去年以孵化项目身份加入 CNCF，它拥有一个庞大的社区，正在推动开源身份与访问管理向前发展
- 随着 Kubernetes 走向成熟，许多组织转向服务网格技术，CNCF 中的 Envoy、Cilium 和 Istio 等持续培育大型贡献者社区来满足这一需求。Cilium 最近在 CNCF 内毕业，在 CNCF Top 30 项目榜单上前进数位，正在把 eBPF 带给所有人
- 在很多场景下，CNCF 项目[支撑着超大规模的 AI 基础设施](https://www.cncf.io/case-studies/openai/)，而 Kubeflow 在 2023 年首次出现在 CNCF Top 30 项目榜单上

## CNCF 项目——最近 12 个月（[交互式图表](https://docs.google.com/spreadsheets/d/1wEnJ9OD_M4J3guZOccIVy_8OOQCX-tsgZOefK0TQ5bY/edit#gid=976519966)）

## Linux Foundation 项目——最近 12 个月（[交互式图表](https://docs.google.com/spreadsheets/d/1cMkr_0ikbjgJci7eOa3yLgJab31i5NmloJxEXuSlkro/edit#gid=134798507)）

## Top 30 开源项目——最近 12 个月（[交互式图表](https://docs.google.com/spreadsheets/d/1WhaELR_ijVGG53S_7Na8hXmOgNzuetF83cpXH4IVK2o/edit#gid=1381312348)）

***注意****：我们用气泡图展示三个维度的数据：commit、作者、评论/PR 数，并绘制在 log-log 坐标上，以便跨越多个数量级展示数据。*

- *气泡的面积与作者数量成正比*
- *y 轴是 PR 与 issue 的总数*
- *x 轴是 commit 的数量*

这三条读法值得单独展开——它的作用不是「排名」，而是把「改了多少代码」「讨论有多热」「多少人在参与」三个正交的信号压进一个点里：

{{< figure src="/images/posts/cncf/672-a-look-back-at-cncf-linux-foundation-and-top-30-open-source-project-velocity-in-2023/01-bubble-axes.svg"
    caption="气泡图的三个编码维度：面积代表作者数、横轴是 commit 数、纵轴是 PR+issue 总数；两轴都取对数，才能在跨三四个数量级的项目之间保持可比（示意，非真实排名）。" >}}

> 💡 **译注**：为什么活跃度要同时用 commit、作者、PR/issue 三个轴，还要画在 log-log 坐标上？因为单看 commit 会被巨型 monorepo 和格式化提交污染，单看作者会被「一次性提交」污染，三者合起来才能区分「一家公司在推」和「一群人在用」。而开源项目的规模横跨三四个数量级，线性坐标会把中小项目全压成一个点——取双对数之后，小项目才重新变得可读。

所有[当前](https://github.com/cncf/velocity#current-reports)和[历史](https://github.com/cncf/velocity#past-reports)报告都在 GitHub 上提供，下方 Google Sheets 中也有清单与图表：

- [2023 年全部 CNCF 项目](https://docs.google.com/spreadsheets/d/1wEnJ9OD_M4J3guZOccIVy_8OOQCX-tsgZOefK0TQ5bY/edit#gid=976519966)
- [2023 年全部 Linux Foundation 项目](https://docs.google.com/spreadsheets/d/1cMkr_0ikbjgJci7eOa3yLgJab31i5NmloJxEXuSlkro/edit#gid=134798507)
- [2023 年 Top 30 开源项目](https://docs.google.com/spreadsheets/d/1WhaELR_ijVGG53S_7Na8hXmOgNzuetF83cpXH4IVK2o/edit#gid=1381312348)

用于生成这些数据的全部脚本在 <https://github.com/cncf/velocity>（采用 Apache 2.0 [许可证](https://www.cncf.io/blog/2017/02/01/cncf-recommends-aslv2/)）。如果你发现任何错误，请在那里开一个 issue。

### 过往关于项目活跃度的文章：

- [2023 年 10 月：CNCF、LF 与 Top 30 开源项目的活跃度现状](https://www.cncf.io/blog/2023/10/27/october-2023-where-we-are-with-velocity-of-cncf-lf-and-top-30-open-source-projects/)
- [回顾 2022 年 CNCF、Linux Foundation 与 Top 30 开源项目的活跃度](https://www.cncf.io/blog/2023/01/11/a-look-at-the-2022-velocity-of-cncf-linux-foundation-and-top-30-open-source-projects/)
- [2022 年 CNCF、Linux Foundation 与开源项目活跃度的年中更新](https://www.cncf.io/blog/2022/08/23/mid-year-update-on-2022-cncf-linux-foundation-and-open-source-velocity/)
- [2021 年 CNCF 与开源项目活跃度的年终更新](https://www.cncf.io/blog/2021/12/15/end-of-year-update-on-cncf-and-open-source-velocity-in-2021/)
- [2020 年 CNCF 与开源项目活跃度更新](https://www.cncf.io/blog/2021/08/02/update-on-cncf-and-open-source-project-velocity-2020/)
- [30 个活跃度最高的开源项目](https://www.cncf.io/blog/2017/06/05/30-highest-velocity-open-source-projects/)

---

## 总结

- **贡献者基数 > 代码行数**。Kubernetes 的领先不体现在某个功能上，而体现在「有最多的人在持续改它」，这是它作为平台型项目最难被替代的部分。
- **OpenTelemetry 的位置值得单独记住**：在 CNCF 生态里它是活跃度第二高的项目，说明可观测性已经从「加个 agent」变成了需要标准与协议层长期共建的基础设施。
- **两条增长曲线来自不同动力**：Backstage 源于开发者体验的组织内需求，Kubeflow 源于 AI 基础设施对编排的依赖——它们上榜说明云原生的边界正在向「开发者效率」和「AI」两侧扩张。
- **毕业与排名会互相印证**：Cilium 毕业、Istio 与 Argo 等成熟项目的社区规模，都在同一份数据里体现为贡献者数量的抬升。
- 一句话：这份榜单衡量的是「注意力流向」，用它判断技术方向比用它判断项目优劣更合适。
