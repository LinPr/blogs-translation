# 2025 年中观察：CNCF、Linux 基金会与 Top 30 开源项目

> 原文标题：A mid-year 2025 look at CNCF, Linux Foundation, and the top 30 open source projects
> 原文链接：https://www.cncf.io/blog/2025/07/18/a-mid-year-2025-look-at-cncf-linux-foundation-and-the-top-30-open-source-projects/
> 发布日期：2025-07-18

---

## 核心要点

- 统计区间为 **2024-07-01 至 2025-07-01**；Kubernetes 仍是贡献者基数最大的项目，成熟度与采用广度没有被后来者撼动。
- **OpenTelemetry** 贡献者继续增长，稳居 CNCF 项目活跃度（velocity）**第二**，作者称它已成为可观测性领域的"Kubernetes"。
- **Backstage** 解决了开发者体验的核心痛点，成为全球最流行的开源 IdP（内部开发者平台）。
- **Crossplane** 过去一年贡献者基数增长**超过 20%**，反映开源控制面与多云管理的需求上升。
- **Kubeflow** 首次进入 CNCF Top 30 项目榜，说明 CNCF 项目正在支撑大规模 AI 基础设施。
- GitOps 依旧是云原生生态的支柱，**Argo** 与 **Flux** 各自养出了大社区。

## 导读

这是 CNCF CTO Chris Aniszczyk 的例行"半年一更"项目活跃度报告，数据来自 `cncf/velocity` 仓库的脚本，指标是提交数、作者数、PR/issue 数这三个维度。文章本身很短，真正的价值在于两张榜单的变化趋势：谁在稳、谁在涨、谁刚挤进榜。对做技术选型的人来说，这份榜单几乎是唯一一份"跨项目、同口径、可复现"的社区健康度快照——它衡量不了代码质量，但能告诉你一个项目背后到底有没有人在持续投入。

---

在我们此前的分析基础上，我们继续跟踪那些与开发者和最终用户产生共鸣的趋势与技术。可以看看我们过往各期的时间范围，见[博客](https://www.cncf.io/?s=Velocity)。

以下是我从这些图表中看到的主要结论。

- **Kubernetes** 保持了贡献者基数最大项目的地位，反映出它持续的成熟度与广泛的采用。
- **OpenTelemetry** 的贡献者基数继续增长，仍然是 CNCF 中活跃度第二高的项目，并且已经成为可观测性世界的"Kubernetes"。
- **Backstage** 解决了开发者体验方面的痛点，已成为全球最流行的开源 IdP。
- **GitOps** 仍然是云原生生态不可或缺的一部分，Argo 和 Flux 这类项目各自养出了庞大的社区。
- **Crossplane** 在过去一年里贡献者基数增长超过 20%，凸显了对开源控制面与多云管理的需求。
- **Kubeflow** 进入了 CNCF Top 30 项目榜单，说明 CNCF 项目在支撑大规模 AI 基础设施方面扮演着重要角色。

***注：** 我们用气泡图展示三个维度的数据：提交数、作者数、评论/PR 数，并画在 log-log 图上，以便在同一张图里呈现跨越多个数量级的数据。*

- *气泡面积与作者数量成正比*
- *纵轴是 PR 与 issue 的总数*
- *横轴是提交数*

{{< figure src="/images/posts/cncf/1243-a-mid-year-2025-look-at-cncf-linux-foundation-and-the-top-30-open-source-projects/01-bubble-chart-axes.svg" caption="velocity 气泡图的读法：横轴看提交量、纵轴看 PR/issue 讨论量、气泡面积看作者数；三点叠加才是「活跃度」的完整定义（示意图，非实际数据）。" >}}

> 💡 **译注**：为什么一定要用 log-log 坐标？因为开源项目的提交数、PR 数常常横跨三到四个数量级——Kubernetes 一年几十万次提交，而一个刚毕业的项目可能只有几百次。在线性坐标下，小项目会被全部压在原点附近变成一团无法分辨的点；取对数之后，每个数量级占用相同宽度，"小而活跃"的项目才看得见。代价是读图不能靠视觉直觉：气泡在图上平移一小段，背后的真实差距可能是一个数量级，所以这份榜单更适合看**排序与趋势**，而不是精确倍数。

所有[**当期**](https://github.com/cncf/velocity#current-reports)与[**历史**](https://github.com/cncf/velocity#past-reports)报告都可以在 GitHub 上获取。

生成这些数据所用的全部脚本位于 [**https://github.com/cncf/velocity**](https://github.com/cncf/velocity)（采用 Apache 2.0 [**许可**](https://www.cncf.io/blog/2017/02/01/cncf-recommends-aslv2/)）。如果你发现任何错误，请在那里开一个 issue。

**过往关于项目活跃度的博客文章：**

- [**2024 年 CNCF 与 Top 30 开源项目活跃度年度回顾**](https://www.cncf.io/blog/2025/01/29/2024-year-in-review-of-cncf-and-top-30-open-source-project-velocity/)
- [**wasmCloud 在工厂车间：高效、安全地处理高速机器数据**](https://www.cncf.io/blog/2024/08/23/wasmcloud-on-the-factory-floor-efficient-and-secure-processing-of-high-velocity-machine-data/)
- [**2024 年年中：CNCF、Linux 基金会与 Top 30 开源项目活跃度观察**](https://www.cncf.io/blog/2024/07/11/as-we-reach-mid-year-2024-a-look-at-cncf-linux-foundation-and-top-30-open-source-project-velocity/)
- [**回顾 2023 年 CNCF、Linux 基金会与 Top 30 开源项目的活跃度**](https://www.cncf.io/blog/2024/01/17/a-look-back-at-cncf-linux-foundation-and-top-30-open-source-project-velocity-in-2023/)
- [**2023 年 10 月：CNCF、LF 与 Top 30 开源项目活跃度现状**](https://www.cncf.io/blog/2023/10/27/october-2023-where-we-are-with-velocity-of-cncf-lf-and-top-30-open-source-projects/)
- [**2022 年 CNCF、Linux 基金会与 Top 30 开源项目活跃度观察**](https://www.cncf.io/blog/2023/01/11/a-look-at-the-2022-velocity-of-cncf-linux-foundation-and-top-30-open-source-projects/)
- [**2022 年 CNCF、Linux 基金会与开源活跃度年中更新**](https://www.cncf.io/blog/2022/08/23/mid-year-update-on-2022-cncf-linux-foundation-and-open-source-velocity/)
- [**2021 年 CNCF 与开源活跃度年终更新**](https://www.cncf.io/blog/2021/12/15/end-of-year-update-on-cncf-and-open-source-velocity-in-2021/)
- [**2020 年 CNCF 与开源项目活跃度更新**](https://www.cncf.io/blog/2021/08/02/update-on-cncf-and-open-source-project-velocity-2020/)
- [**30 个活跃度最高的开源项目**](https://www.cncf.io/blog/2017/06/05/30-highest-velocity-open-source-projects/)

---

## 总结

- **榜单的口径**：三个指标（commits / authors / PR+issues）画在一张 log-log 气泡图上，它衡量的是"社区投入强度"，不是代码质量、生产就绪度或性能——把 velocity 当质量排名来读是最常见的误用。
- **稳的那一层**：Kubernetes 的贡献者基数仍然最大，说明它已经进入"平台期但依然巨大"的状态：增量不再是新功能，而是稳定性和周边生态。
- **涨的那一层**：OpenTelemetry 稳居第二并继续扩作者盘，Backstage 拿下"最流行开源 IdP"，Crossplane 作者数一年涨超 20%——这三个方向分别对应可观测性、开发者体验、控制面/多云，是 2025 年云原生投入的三个明确重心。
- **新进榜的信号**：Kubeflow 首次进入 Top 30，是"AI 基础设施正在被云原生项目承载"最直接的一个数据点，而不是一句预测。
- **怎么用这份榜单**：选型时把它当"有没有人在持续维护"的第一道筛子，再去看发布节奏、安全审计与生产案例；如果某个项目在榜单上缓慢下滑，往往比一次失败的发布更早预示维护风险。
- 一句话概括：这份半年度报告看的不是谁最热，而是云原生的投入正在从"编排"扩散到"可观测性、开发者体验、控制面与 AI 基础设施"这四个方向。
