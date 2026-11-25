# 2023 年 10 月：CNCF、Linux Foundation 与 Top 30 开源项目的开发活跃度现状

> 原文标题：October 2023: where we are with velocity of CNCF, LF, and top 30 open source projects
> 原文链接：https://www.cncf.io/blog/2023/10/27/october-2023-where-we-are-with-velocity-of-cncf-lf-and-top-30-open-source-projects/
> 发布日期：2023-10-27
> 原文作者：Chris Aniszczyk

---

## 核心要点

- 统计窗口为 2022 年 10 月至 2023 年 10 月的 12 个月，覆盖全部 CNCF 项目、全部 Linux Foundation 项目，以及跨基金会的 Top 30 开源项目。
- Kubernetes 的贡献者基数仍是最大的一档，但重心已从「规模增长」转向「成熟化」。
- OpenTelemetry 的贡献者基数继续扩大，稳居 CNCF 生态内活跃度第二。
- CNCF Top 30 名单出现两个新面孔：OpenCost（云成本管理）与 Kubeflow（AI 基础设施），前者对应 FinOps 运动，后者对应 AI 负载对云原生底座的需求。
- Backstage（开发者体验）、Argo 与 Flux（GitOps）、Envoy / Cilium / Istio（服务网格）继续维持大社区，Cilium 在 CNCF 毕业并在 Top 30 中上升数位。
- 图表的三根轴分别是提交数、PR/issue 数与作者数，采用对数坐标，因此适合看数量级差异而非绝对值排名。

## 导读

这是 Chris Aniszczyk 每半年左右发布一次的「项目活跃度」例行更新，回答的问题是：过去 12 个月里，哪些开源项目的开发活动真正在增长、哪些只是名声在外。文章本身很短，主体是三份可交互的表格与图表，外加七条作者自己的判断。对读者的实际价值有两层：一是给出了一个可复核的度量口径（提交 / PR 与 issue / 作者数三轴），二是通过 Top 30 名单的进出，能看出云原生生态在这一年把注意力挪到了哪里——成本（OpenCost）与 AI（Kubeflow）是新增的两个方向。

---

过去几年我们一直在跟踪开源项目的活跃度，这里分享最新一期更新，回顾过去 12 个月的开源项目活跃度。通过这些图表，我们可以持续跟踪那些真正引起开发者与最终用户共鸣的趋势与技术。作为对照，可以看看 [2022 年](https://www.cncf.io/blog/2023/01/11/a-look-at-the-2022-velocity-of-cncf-linux-foundation-and-top-30-open-source-projects/) 的洞察。

以下是我从这些图表中看到的主要结论：

- *Kubernetes 继续成熟，同时保持最大的贡献者基数*
- *OpenTelemetry 的贡献者基数继续增长，仍然是 CNCF 生态中活跃度第二高的项目*
- *Backstage 继续成长，解决的是云原生开发者体验（DevEx）这个重要痛点*
- *GitOps 在云原生生态中依然重要，Argo 和 Flux 这类项目持续培育出庞大的社区。*
- *在经济紧缩时期，成本管理的重要性使得 OpenCost 首次出现在 CNCF Top 30 项目名单中。随着 FinOps 运动在全球兴起，我预计 OpenCost 会继续增长。*
- *随着 Kubernetes 走向成熟，许多组织转向服务网格技术，CNCF 中的 Envoy、Cilium 和 Istio 等项目建设起庞大的贡献者社区来满足需求。Cilium 最近在 CNCF 内毕业，并在 Top 30 CNCF 项目名单中上升了几个位次。*
- *在很多情况下，CNCF 项目* [*支撑着大规模 AI 基础设施*](https://www.cncf.io/case-studies/openai/)，而 Kubeflow 首次出现在 Top 30 CNCF 项目名单中。

**CNCF 项目——过去 12 个月**（[可交互图表](https://docs.google.com/spreadsheets/d/1uDIQywu3itQEkxN3rEzvJgydl1Q5gTw5YFOdSMWSc30/edit#gid=976519966)）

**Linux Foundation 项目——过去 12 个月**（[可交互图表](https://docs.google.com/spreadsheets/d/1aiHuku3_DZZCjcdm9FLftIVjSWsSdcoBrhOp37Jwi5g/edit#gid=134798507)）

**Top 30 开源项目——过去 12 个月**（[可交互图表](https://docs.google.com/spreadsheets/d/1HO6ZO7T3noU2CfafsmyCHmsfURs7Ah01Wrs2tcyBEs0/edit#gid=134798507)）

**注**：我们用气泡图展示三个维度的数据：提交数（commits）、作者数（authors）、评论数与 pull request 数（comments/pull requests），并画在双对数（log-log）坐标系上，以便跨数量级比较。

- *气泡的面积与作者数成正比*
- *y 轴是 pull request 与 issue 的总数*
- *x 轴是提交数*

三根轴的含义可以这样对照着看：

```
         PR + issue 总数（对数轴，越高越"忙"）
              ▲
              │        ○ 大社区、高频协作
              │     ○     （气泡越大 = 作者越多）
              │  ○
              │        ○
              │  ○
              └──────────────────────────▶  提交数（对数轴，越右越"重"）

   每个气泡 = 一个项目；横轴看代码改动体量，纵轴看评审与讨论负荷，
   面积看参与人数。三者背离时最有信息量：提交多而 PR 少 = 少数人持续推送，
   作者多而提交少 = 讨论热烈但产出分散。
```

所有[当前](https://github.com/cncf/velocity#current-reports)与[历史](https://github.com/cncf/velocity#past-reports)报告都在 GitHub 上，下面这些 Google Sheet 里也有清单与图表：

- [2022 年 10 月 – 2023 年 10 月：全部 CNCF 项目](https://docs.google.com/spreadsheets/d/1uDIQywu3itQEkxN3rEzvJgydl1Q5gTw5YFOdSMWSc30/edit#gid=976519966)
- [2022 年 10 月 – 2023 年 10 月：全部 Linux Foundation 项目](https://docs.google.com/spreadsheets/d/1aiHuku3_DZZCjcdm9FLftIVjSWsSdcoBrhOp37Jwi5g/edit#gid=1169691230)
- [2022 年 10 月 – 2023 年 10 月：Top 30 开源项目](https://docs.google.com/spreadsheets/d/1HO6ZO7T3noU2CfafsmyCHmsfURs7Ah01Wrs2tcyBEs0/edit#gid=1169691230)

生成这些数据所用的全部脚本都在 [github.com/cncf/velocity](https://github.com/cncf/velocity)（Apache 2.0 [许可证](https://www.cncf.io/blog/2017/02/01/cncf-recommends-aslv2/)）。如果发现错误，请在那里开 issue。

> 💡 **译注**：为什么用「提交 / PR / 作者」三轴而不是直接用 star 数或下载量？因为星标衡量的是「关注」，活跃度衡量的是「维护成本」——一个项目真正的健康度，取决于有多少人持续提交改动、这些改动要经过多少评审讨论、以及参与的人是否集中在少数几个账号上。三轴同时看，才能区分「健康的多人协作」和「一个人扛着的项目」；用双对数坐标，是因为这些量在不同项目之间相差好几个数量级，线性坐标会把所有小项目压成一条线。代价也很明确：它衡量不了代码质量、用户规模，也不区分「提交」是一次 typo 修复还是一次重构。

关于项目活跃度的历史博客：

- [2022 年 CNCF、Linux Foundation 与 Top 30 开源项目活跃度回顾](https://www.cncf.io/blog/2023/01/11/a-look-at-the-2022-velocity-of-cncf-linux-foundation-and-top-30-open-source-projects/)
- [2022 年 CNCF、Linux Foundation 与开源项目活跃度年中更新](https://www.cncf.io/blog/2022/08/23/mid-year-update-on-2022-cncf-linux-foundation-and-open-source-velocity/)
- [2021 年 CNCF 与开源项目活跃度年终更新](https://www.cncf.io/blog/2021/12/15/end-of-year-update-on-cncf-and-open-source-velocity-in-2021/)
- [2020 年 CNCF 与开源项目活跃度更新](https://www.cncf.io/blog/2021/08/02/update-on-cncf-and-open-source-project-velocity-2020/)
- [活跃度最高的 30 个开源项目](https://www.cncf.io/blog/2017/06/05/30-highest-velocity-open-source-projects/)

---

## 总结

- 这份报告是「例行体检」，不是「排名榜单」：它的口径固定、可复现（脚本开源），价值在于跨年份对比同一批项目的走势，而不是给项目排个高下。
- 名单变化比名次变化更有信息量。OpenCost 与 Kubeflow 首次进入 Top 30，对应的是 FinOps 与 AI 基础设施这两个外部趋势，而不是这两个项目自身做了什么营销。
- Kubernetes 的「成熟」体现在贡献者基数见顶但协作结构稳定；这类项目后续的活跃度增长，主要来自子项目与生态工具，而不是核心仓库。
- OpenTelemetry 稳居第二，说明可观测性已经从「三件套选型」变成「统一协议 + 统一 SDK」的工程共识，贡献者集中到了协议与 Collector 层。
- 读图时要注意三轴背离：单一指标（尤其提交数）很容易被大仓库的机械性改动（依赖升级、生成代码）抬高，必须和作者数、PR 数一起看。
- 一句话概括：活跃度图表能告诉你「谁在持续投入」，但判断一个项目是否适合生产，还得看它的治理、发布节奏和向后兼容承诺。
