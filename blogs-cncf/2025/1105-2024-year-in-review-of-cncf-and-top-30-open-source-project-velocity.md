# 2024 年度回顾：CNCF 与 Top 30 开源项目的活跃度

> 原文标题：2024 year in review of CNCF and top 30 open source project velocity
> 原文链接：https://www.cncf.io/blog/2025/01/29/2024-year-in-review-of-cncf-and-top-30-open-source-project-velocity/
> 发布日期：2025-01-29
> 原文作者：Chris Aniszczyk

---

## 核心要点

- Kubernetes 依旧以**最大且最稳定的贡献者基数**守住第一，成熟度体现在「不靠爆发，靠不掉队」。
- OpenTelemetry 仍是活跃度**第二**的项目，贡献者基数继续增长；它新纳入 **profiling** 作为第四类信号，并在推进 Go 的编译期自动插桩。
- Kubeflow **升至前 15**，印证 CNCF 项目正在支撑大规模 AI 基础设施。
- Backstage 因解决开发者体验痛点而持续增长，已是全球最流行的开源 IdP（内部开发者平台）。
- OpenFeature **首次**进入年度活跃度报告的前 25，反映社区对开源与特性开关（feature flag）互操作性的需求。
- 榜单只看 commits、authors、PR/issue 三个 GitHub 量度，与部署量、生产采用度无关。

## 导读

这是 CNCF 自 2017 年起持续发布的年度「项目活跃度（velocity）」报告，作者 Chris Aniszczyk 用同一套统计口径，把 CNCF 项目、Linux Foundation 项目与全部开源项目的前 30 名放在一起比较。文章本身很短，价值集中在五条结论与三张可交互的 Google Sheets：哪些项目在变重、哪些在变快、哪些刚刚冒头。读完你能拿到 2024 年云原生开源的格局快照——Kubernetes 与 OpenTelemetry 的双核不变，而 AI 基础设施、开发者门户与特性开关标准正在把新名字推进榜单。

---

通过持续跟踪开源项目的活跃度，我们能看到哪些趋势和技术正在与开发者、最终用户产生共鸣。我们从 2017 年就开始跟踪这些趋势，往期博客可以在[这里](https://www.cncf.io/?s=Velocity)查看。

以下是我从这些图表中看到的主要结论：

- Kubernetes 继续走向成熟，其贡献者基数始终一致且规模最大
- OpenTelemetry 的贡献者基数持续增长，依然是活跃度第二高的项目；他们最近把 [profiling](https://opentelemetry.io/blog/2024/profiling/) 加入为一种新的信号类型，并正在推进 Golang 的编译期[插桩](https://opentelemetry.io/blog/2025/go-compile-time-instrumentation/)
- CNCF 项目[支撑着大规模 AI 基础设施](https://www.cncf.io/case-studies/openai/)，而 Kubeflow 正缓步升至榜单前 15
- Backstage 因解决了开发者体验方面的一个重要痛点而增长，并成为全球最流行的开源 IdP
- OpenFeature 首次出现在年度活跃度报告的前 25 名，反映出社区对开源与特性开关（feature flag）互操作性的期待

下图是这些榜单的数据链路：

{{< figure src="/images/posts/cncf/1105-2024-year-in-review-of-cncf-and-top-30-open-source-project-velocity/01-data-pipeline.svg"
    caption="cncf/velocity 的脚本从 GitHub 拉取 commits、authors、PR 与 issue，汇总成当期报告，最后渲染成可交互的气泡图与明细表。" >}}

**CNCF 项目 —— 最近 12 个月**（[交互式图表](https://docs.google.com/spreadsheets/d/1Lh4rdlOFHyz8lDoiHRYGlR_yNkqvJsz2ld808lVubig/edit?usp=sharing)）

**Linux Foundation 项目 —— 最近 12 个月**（[交互式图表](https://docs.google.com/spreadsheets/d/13t1OOHi-r-kVUSfd3t40bjlfP-i91IM_jAXW92YgrEc/edit?gid=134798507#gid=134798507)）

**前 30 个开源项目 —— 最近 12 个月**（[交互式图表](https://docs.google.com/spreadsheets/d/1IJIh0E8S1mp2Qr9eA6z38oEl6IRgVGpS5w9uICLQUk4/edit?gid=134798507#gid=134798507)）

***注意***：我们用气泡图展示三个维度的数据：commits、authors 和 comments/pull requests，并画在双对数（log-log）坐标系上，以便展示跨越多个数量级的数据。

- *气泡的面积与作者数量成正比*
- *y 轴是 pull request 与 issue 的总数*
- *x 轴是 commit 的数量*

所有[当期](https://github.com/cncf/velocity#current-reports)与[历史](https://github.com/cncf/velocity#past-reports)报告都在 GitHub 上可查，下面这些 Google Sheets 里也有对应的列表与图表：

- [2024 年 1 月 – 2025 年 1 月全部 CNCF 项目](https://docs.google.com/spreadsheets/d/1Lh4rdlOFHyz8lDoiHRYGlR_yNkqvJsz2ld808lVubig/edit?usp=sharing)
- [2024 年 1 月 – 2025 年 1 月全部 Linux Foundation 项目](https://docs.google.com/spreadsheets/d/13t1OOHi-r-kVUSfd3t40bjlfP-i91IM_jAXW92YgrEc/edit?usp=sharing)
- [2024 年 1 月 – 2025 年 1 月前 30 个开源项目](https://docs.google.com/spreadsheets/d/1IJIh0E8S1mp2Qr9eA6z38oEl6IRgVGpS5w9uICLQUk4/edit?usp=sharing)

生成这些数据所用的全部脚本都在 <https://github.com/cncf/velocity>（采用 Apache 2.0 [许可](https://www.cncf.io/blog/2017/02/01/cncf-recommends-aslv2/)）。如果你发现任何错误，请在那里提 issue。

> 💡 **译注**：为什么这份榜单要同时看 commits、authors 和 PR/issue 三个轴，还要用双对数坐标？单看 commit 数会奖励「机器刷量」式的仓库（比如批量改版本号），单看作者数会把大型企业内部的日常提交算得过高，而 PR/issue 数量才更接近「社区里有多少真实协作在发生」。三者放在一张气泡图上——气泡面积代表作者数、横轴 commit、纵轴 PR+issue——就能区分「少数人高强度提交」和「大量人轻量参与」这两类完全不同的项目形态。用 log-log 的原因同样实际：Kubernetes 的 commit 量比小项目高出三到四个数量级，线性坐标会把其余所有项目全挤在原点附近，什么也看不出来。也正是因为口径只覆盖 GitHub，它衡量的是协作强度，而不是部署量或生产采用度。

往期关于项目活跃度的博客：

- [2024 年中观察：CNCF、Linux Foundation 与前 30 开源项目的活跃度](https://www.cncf.io/blog/2024/07/11/as-we-reach-mid-year-2024-a-look-at-cncf-linux-foundation-and-top-30-open-source-project-velocity/)
- [回看 2023 年 CNCF、Linux Foundation 与前 30 开源项目的活跃度](https://www.cncf.io/blog/2024/01/17/a-look-back-at-cncf-linux-foundation-and-top-30-open-source-project-velocity-in-2023/)
- [2023 年 10 月：CNCF、LF 与前 30 开源项目的活跃度进展](https://www.cncf.io/blog/2023/10/27/october-2023-where-we-are-with-velocity-of-cncf-lf-and-top-30-open-source-projects/)
- [2022 年 CNCF、Linux Foundation 与前 30 开源项目的活跃度](https://www.cncf.io/blog/2023/01/11/a-look-at-the-2022-velocity-of-cncf-linux-foundation-and-top-30-open-source-projects/)
- [2022 年 CNCF、Linux Foundation 与开源活跃度中期更新](https://www.cncf.io/blog/2022/08/23/mid-year-update-on-2022-cncf-linux-foundation-and-open-source-velocity/)
- [2021 年 CNCF 与开源项目活跃度年终更新](https://www.cncf.io/blog/2021/12/15/end-of-year-update-on-cncf-and-open-source-velocity-in-2021/)
- [2020 年 CNCF 与开源项目活跃度更新](https://www.cncf.io/blog/2021/08/02/update-on-cncf-and-open-source-project-velocity-2020/)
- [30 个活跃度最高的开源项目](https://www.cncf.io/blog/2017/06/05/30-highest-velocity-open-source-projects/)

---

## 总结

- **双核格局没变**：Kubernetes 守「体量第一」，OpenTelemetry 守「增速最快之一」，两者的组合基本定义了云原生的技术底座。
- **可观测性仍在扩信号**：profiling 被纳入第四类信号、Go 编译期插桩在推进，说明 OTel 的下一步是把「性能归因」从 logs 拼凑变成一等公民。
- **AI 基础设施已经能被统计口径捕捉到**：Kubeflow 升到前 15，是被榜单「看见」的 AI 需求，而不是营销话术。
- **新增量在开发者体验与标准化两个方向**：Backstage 解决「开发者怎么找到东西」，OpenFeature 解决「特性开关别各搞一套」，二者都不属于传统的编排层。
- **读这份榜单要带着方法论**：commits / authors / PR+issue 只反映 GitHub 上的协作强度，不反映部署量、生产采用度或商业支持，不能当成「项目好不好用」的唯一依据。
