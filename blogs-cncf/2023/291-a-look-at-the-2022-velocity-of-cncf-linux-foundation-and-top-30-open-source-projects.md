# 2022 年 CNCF、Linux Foundation 与 30 个顶级开源项目的活跃度一览

> 原文标题：A look at the 2022 velocity of CNCF, Linux Foundation, and top 30 open source projects
> 原文链接：https://www.cncf.io/blog/2023/01/11/a-look-at-the-2022-velocity-of-cncf-linux-foundation-and-top-30-open-source-projects/
> 发布日期：2023-01-11

---

## 核心要点

- 这是 CNCF 每半年一次的 velocity 更新：用 commits、authors、PR/issues 三个维度给开源项目排名，2022 年全年数据已公开。
- 结论一：Kubernetes 持续成熟，仍是贡献者基数最大的项目。
- 结论二：OpenTelemetry 贡献者数量继续增长，已成为 CNCF 生态中活跃度第二高的项目。
- 结论三：Backstage 一年前几乎进不了榜，2022 年进入孵化阶段后继续增长，切的是云原生开发者体验这个痛点。
- 结论四：Argo（2022-12-06）与 Flux（2022-11-30）相继毕业，GitOps 已成为云原生生态的重要技术路线。
- 结论五：随着 Kubernetes 走向成熟，Envoy、Cilium、Istio 等服务网格项目持续培育大规模贡献者社区。

## 导读

开源项目的「活跃度」很难用单一数字表达，CNCF 的做法是把提交数、作者数、PR/issue 数三个量压进一张双对数气泡图，每半年更新一次。这篇文章就是 2022 年全年的成绩单：谁是第一、谁在上升、谁刚刚毕业。它本身篇幅很短，价值在于五条结论加三张可交互的原始数据表——想深挖某个项目的趋势，得顺着链接去看 Google Sheets 与 GitHub 上的脚本。

---

按照我们大约每半年提供一次活跃度更新的目标，下面是 2022 年全年开源项目活跃度的图表。得益于这些图表带来的洞察，我们能够持续跟踪那些真正引起开发者与终端用户共鸣的趋势与技术。

以下是我从这些图表中看到的主要结论：

- *Kubernetes 持续成熟，并拥有最大的贡献者基数*
- *OpenTelemetry 的贡献者基数继续增长，已成为 CNCF 生态中活跃度第二高的项目。*
- *Backstage 一年前几乎上不了这个榜单，如今仍在增长，它解决的是云原生开发者体验这一重要痛点。Backstage 已于* [*2022 年进入孵化阶段*](https://www.cncf.io/blog/2022/03/15/backstage-project-joins-the-cncf-incubator/) *，并将继续培育开发者门户生态。*
- *GitOps 仍然是云原生生态中的一项重要技术，*[*Argo*](https://www.cncf.io/announcements/2022/12/06/the-cloud-native-computing-foundation-announces-argo-has-graduated/) *与* [*Flux*](https://www.cncf.io/announcements/2022/11/30/flux-graduates-from-cncf-incubator/) *这类项目持续培育大型社区，并且最近都已从 CNCF 毕业。*
- *随着 Kubernetes 日益成熟，许多组织转向服务网格技术，而 CNCF 中的 Envoy、Cilium、Istio 等项目持续培育大规模贡献者社区以满足需求。*

**CNCF 项目——最近 12 个月**（[交互式地图](https://docs.google.com/spreadsheets/d/1NifFdE45BlscO6j7vlDspccQ-i9Ksgip6yx2bmhmCCs/edit#gid=976519966)）

**Linux Foundation 项目——最近 12 个月**（[交互式地图](https://docs.google.com/spreadsheets/d/1tAGKvM8sbHnP6borE2mrdOs0bA4HJDNl8XmdVnpoAvs/edit#gid=134798507)）

**30 个顶级开源项目——最近 12 个月**（[交互式地图](https://docs.google.com/spreadsheets/d/1WNncbRD3isbFsuIj3n65Qr4OyzNQJthrSx2-RqRqavk/edit#gid=134798507)）

***注意***：我们用气泡图展示三个数据轴——commits、authors 与 comments/pull requests，并绘制在双对数图上，以便在很大的量级范围内呈现数据。

- *气泡面积与作者数成正比*
- *y 轴是 pull request 与 issue 的总数*
- *x 轴是 commits 数量*

下图把这套编码规则摊开来看：

{{< figure src="/images/posts/cncf/291-a-look-at-the-2022-velocity-of-cncf-linux-foundation-and-top-30-open-source-projects/01-bubble-axes.svg"
    caption="velocity 气泡图的三个维度：横向是提交量、纵向是 PR/issue 量、圈的面积是作者数。因为跨项目差着好几个数量级，两个轴都取对数，所以位置只表示量级，位移方向才是趋势信号。" >}}

当前与过往的[所有报告](https://github.com/cncf/velocity#current-reports)都在 GitHub 上，其中包括下面这些 Google Sheets 里的清单与图表：

- [2022 年全部 CNCF 项目](https://docs.google.com/spreadsheets/d/1NifFdE45BlscO6j7vlDspccQ-i9Ksgip6yx2bmhmCCs/edit?usp=sharing)
- [2022 年全部 Linux Foundation 项目](https://docs.google.com/spreadsheets/d/1tAGKvM8sbHnP6borE2mrdOs0bA4HJDNl8XmdVnpoAvs/edit?usp=sharing)
- [2022 年 30 个顶级开源项目](https://docs.google.com/spreadsheets/d/1WNncbRD3isbFsuIj3n65Qr4OyzNQJthrSx2-RqRqavk/edit?usp=sharing)

生成这些数据所用的脚本都在 <https://github.com/cncf/velocity>（Apache 2.0 [许可](https://www.cncf.io/blog/2017/02/01/cncf-recommends-aslv2/)）。如果你发现任何错误，请在那里提 issue。

过往关于项目活跃度的博客文章：

- [2022 年 CNCF、Linux Foundation 与开源活跃度的年中更新](https://www.cncf.io/blog/2022/08/23/mid-year-update-on-2022-cncf-linux-foundation-and-open-source-velocity/)
- [2021 年 CNCF 与开源活跃度的年终更新](https://www.cncf.io/blog/2021/12/15/end-of-year-update-on-cncf-and-open-source-velocity-in-2021/)
- [2020 年 CNCF 与开源项目活跃度更新](https://www.cncf.io/blog/2021/08/02/update-on-cncf-and-open-source-project-velocity-2020/)
- [30 个最高活跃度的开源项目](https://www.cncf.io/blog/2017/06/05/30-highest-velocity-open-source-projects/)

> 💡 **译注**：为什么用「提交数 × PR/issue 数 × 作者数」而不是直接看 GitHub star 或下载量？因为 star 只反映「有多少人感兴趣」，下载量反映「有多少人在用」，两者都不反映「有多少人在往里投入」。而这三个量分别对应代码产出、协作讨论强度与人力规模，正好覆盖一个开源项目健康度的三个侧面。要注意的是它衡量的是**活跃度不是质量**——一个项目可以提交很多但方向混乱，也可以提交很少但极其稳定（成熟项目往往提交量下降，因为接口已经收敛）。所以这份榜单的正确用法是对比同一项目的逐年位移，而不是跨项目比大小。

---

## 总结

- **Kubernetes 仍是体量之王**：贡献者基数第一，说明生态的广度而非增长速度；成熟期项目的提交结构通常以维护与边缘能力为主。
- **OpenTelemetry 是 2022 年最明显的结构性上升**：从可观测性新标准走到 CNCF 活跃度第二，与当时各厂商集体转向 OTLP 的时间点吻合。
- **Backstage 代表一个新品类**：它解决的是「云原生开发者体验」这一组织级痛点，2022 年进入孵化后继续增长，说明内部开发者门户已从可选变为基础设施。
- **GitOps 完成名义上的收束**：Argo（2022-12-06）与 Flux（2022-11-30）在一个月内相继毕业，两条主要实现路线同时获得 CNCF 最高成熟度定级。
- **服务网格的社区重心没变**：Envoy、Cilium、Istio 继续承载大规模贡献者社区——Kubernetes 越成熟，流量治理、安全与可观测这些「上层问题」就越成为主战场。
- **读法提醒**：活跃度是流量指标不是质量指标，跨项目横比意义有限，纵向看同一项目的位移方向才可靠。
