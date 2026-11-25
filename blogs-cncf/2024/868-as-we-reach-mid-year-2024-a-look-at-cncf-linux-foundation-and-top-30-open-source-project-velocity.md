# 2024 年中观察：CNCF、Linux Foundation 与 Top 30 开源项目的开发活跃度

> 原文标题：As we reach mid-year 2024, a look at CNCF, Linux Foundation, and top 30 open source project velocity
> 原文链接：https://www.cncf.io/blog/2024/07/11/as-we-reach-mid-year-2024-a-look-at-cncf-linux-foundation-and-top-30-open-source-project-velocity/
> 发布日期：2024-07-11
> 原文作者：Chris Aniszczyk

---

## 核心要点

- 榜单头部的两层结构已经稳定：Kubernetes 以最大的贡献者基数守住「体量第一」，OpenTelemetry 以持续增长守住「活跃度第二」，其余项目在这两层之下竞争。
- 2024 年云原生开源的新增量集中在三处：开发者体验（Backstage）、持续交付（Argo / Flux）、开源控制面（Crossplane 一年增长超 20%）。
- 可观测性的信号类型在这一年从三类扩到四类，profiling 被 OpenTelemetry 正式纳入，性能归因不必再靠 logs 拼凑。
- Kubeflow 于 2023 年首次进入 CNCF 前 30，说明 AI 基础设施与云原生项目的重叠已经大到能被统计口径捕捉到。
- 这套统计只看 GitHub 上的 commits、authors、PR/issue，用双对数坐标容纳跨数量级的差异；它衡量的是协作强度，不是部署量或生产采用度。

## 导读

这是一份定期发布的「项目活跃度」体检报告，作者用 commits、作者数、PR/issue 数三个维度绘制气泡图，把 CNCF 项目、Linux Foundation 项目以及全部开源项目的前 30 名放在同一套坐标里比较。结论并不意外但值得记录：Kubernetes 依然最大，OpenTelemetry 依然增速最快之一，GitOps 与开发者门户各自守住阵地，而 Crossplane 与 Keycloak 代表的两条新线索正在变粗。读完后你能知道 2024 年中云原生开源的重心落在哪里，以及这套数据是怎么被统计出来的、边界在哪里。

---

过去几年我们一直在跟踪开源项目的活跃度（velocity），它让我们能够观察哪些趋势和技术真正引起了开发者与最终用户的共鸣。作为对照，可以翻看我们[博客](https://www.cncf.io/?s=Velocity)里过往时段的报告。

以下是我从这些图表中看到的主要结论：

- Kubernetes 继续走向成熟，其贡献者基数始终保持一致且规模最大
- OpenTelemetry 的贡献者基数持续增长，依然是活跃度第二高的项目；他们最近把 [profiling](https://opentelemetry.io/blog/2024/profiling/) 加入了信号类型
- Backstage 在解决开发者体验这一重要痛点，因此持续增长
- GitOps 在云原生生态中依然重要，Argo 和 Flux 这类项目继续培育着庞大的社区
- Crossplane 过去一年贡献者基数增长超过 20%，反映出在开源重授权（relicensing）问题频发的时代，人们对开源控制面的渴求
- Keycloak 去年以孵化项目身份加入 CNCF，它有一个庞大的社区在推动开源的身份与访问管理向前走
- 在很多场景下，CNCF 项目[支撑着大规模 AI 基础设施](https://www.cncf.io/case-studies/openai/)，而 Kubeflow 已于 2023 年首次出现在 CNCF 前 30 项目榜单上

下图说明这套活跃度数据是怎么从仓库变成图表的：

{{< figure src="/images/posts/cncf/868-as-we-reach-mid-year-2024-a-look-at-cncf-linux-foundation-and-top-30-open-source-project-velocity/01-pipeline.svg"
    caption="活跃度报告的生成链路：cncf/velocity 的脚本抓取 GitHub 上的提交、作者、PR 与 issue 数据，汇总成当期报告，并画成可交互的 Google Sheets 气泡图。" >}}

**CNCF 项目 —— 最近 12 个月**（[交互式图表](https://docs.google.com/spreadsheets/d/1FyVjdO9kMnz4hmEkyYLpl101cBDg_ZGHMkR5j_ce5JU/edit?gid=976519966#gid=976519966)）

**Linux Foundation 项目 —— 最近 12 个月**（[交互式图表](https://docs.google.com/spreadsheets/d/1Aiyb2qoQ-vgTXkP3F5OdSB8nrVI43Al0EJfkkZjRqqY/edit?gid=134798507#gid=134798507)）

**前 30 个开源项目 —— 最近 12 个月**（[交互式图表](https://docs.google.com/spreadsheets/d/1N4DCm7vtYNYY2iPglQWBZRWuoZeksXtV6DWkpcPL_kY/edit?gid=134798507#gid=134798507)）

***说明***：我们用气泡图展示三个维度的数据：commits、authors 和 comments/pull requests，并画在双对数（log-log）坐标系上，以便在同一张图里覆盖多个数量级。

- *气泡面积与作者数量成正比*
- *y 轴是 pull request 与 issue 的总数*
- *x 轴是 commit 的数量*

所有[当期](https://github.com/cncf/velocity#current-reports)与[历史](https://github.com/cncf/velocity#past-reports)报告都在 GitHub 上可查，下面这些 Google Sheets 里也有对应的列表与图表：

- [2023 年 7 月–2024 年 7 月全部 CNCF 项目](https://docs.google.com/spreadsheets/d/1FyVjdO9kMnz4hmEkyYLpl101cBDg_ZGHMkR5j_ce5JU/edit?gid=976519966#gid=976519966)
- [2023 年 7 月–2024 年 7 月全部 Linux Foundation 项目](https://docs.google.com/spreadsheets/d/1Aiyb2qoQ-vgTXkP3F5OdSB8nrVI43Al0EJfkkZjRqqY/edit?gid=134798507#gid=134798507)
- [2023 年 7 月–2024 年 7 月前 30 个开源项目](https://docs.google.com/spreadsheets/d/1N4DCm7vtYNYY2iPglQWBZRWuoZeksXtV6DWkpcPL_kY/edit?gid=134798507#gid=134798507)

生成这些数据所用的全部脚本都在 <https://github.com/cncf/velocity>（采用 Apache 2.0 [许可](https://www.cncf.io/blog/2017/02/01/cncf-recommends-aslv2/)）。如果你发现任何错误，请在那里提 issue。

> 💡 **译注**：为什么这份榜单要同时看 commits、authors 和 PR/issue 三个轴，还要用双对数坐标？单看 commit 数会奖励「机器刷量」式的仓库（比如批量改版本号），单看作者数会把大型企业内部的日常提交算得过高，而 PR/issue 数量才更接近「社区有多少真实协作在发生」。三者放在一张气泡图上，气泡面积代表作者数、横轴 commit、纵轴 PR+issue，就能区分「少数人高强度提交」和「大量人轻量参与」这两类完全不同的项目形态。用 log-log 的原因同样实际：Kubernetes 的 commit 量比小项目高出三到四个数量级，线性坐标会把其余所有项目全挤在原点附近，什么也看不出来。

往期关于项目活跃度的博客：

- [回看 2023 年 CNCF、Linux Foundation 与前 30 开源项目的活跃度](https://www.cncf.io/blog/2024/01/17/a-look-back-at-cncf-linux-foundation-and-top-30-open-source-project-velocity-in-2023/)
- [2023 年 10 月：CNCF、LF 与前 30 开源项目的活跃度进展](https://www.cncf.io/blog/2023/10/27/october-2023-where-we-are-with-velocity-of-cncf-lf-and-top-30-open-source-projects/)
- [2022 年 CNCF、Linux Foundation 与前 30 开源项目的活跃度](https://www.cncf.io/blog/2023/01/11/a-look-at-the-2022-velocity-of-cncf-linux-foundation-and-top-30-open-source-projects/)
- [2022 年 CNCF、Linux Foundation 与开源活跃度中期更新](https://www.cncf.io/blog/2022/08/23/mid-year-update-on-2022-cncf-linux-foundation-and-open-source-velocity/)
- [2021 年 CNCF 与开源项目活跃度年终更新](https://www.cncf.io/blog/2021/12/15/end-of-year-update-on-cncf-and-open-source-velocity-in-2021/)
- [2020 年 CNCF 与开源项目活跃度更新](https://www.cncf.io/blog/2021/08/02/update-on-cncf-and-open-source-project-velocity-2020/)
- [30 个活跃度最高的开源项目](https://www.cncf.io/blog/2017/06/05/30-highest-velocity-open-source-projects/)

---

## 总结

- **头部格局没有变化**：Kubernetes 与 OpenTelemetry 分别占据「体量最大」与「增速最快」两个位置，二者的组合基本定义了云原生的技术底座。
- **可观测性的信号模型还在扩张**：OpenTelemetry 把 profiling 纳入信号类型，意味着 traces / metrics / logs 之外又多了一条按代码级性能归因的通道。
- **平台工程与 GitOps 是两条独立的主线**：Backstage 解决「开发者怎么找到东西」，Argo 与 Flux 解决「东西怎么被持续部署」，二者并不互相替代。
- **控制面正在被开源化**：Crossplane 20% 以上的贡献者增长，与厂商重授权带来的不确定性直接相关。
- **数据本身要带着方法读**：这份榜单只统计 GitHub 上的 commits / authors / PR+issue，不反映部署量、生产采用度或商业支持，不能当作「项目好不好用」的唯一依据。
- 一句话：2024 年中的云原生开源，重心仍在 Kubernetes 与 OpenTelemetry，增量则在平台工程、GitOps 与开源控制面上。
