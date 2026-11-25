# TOC 投票通过，Keptn 晋级 CNCF 孵化器

> 原文标题：TOC votes to advance Keptn to the CNCF Incubator
> 原文链接：https://www.cncf.io/blog/2022/07/13/toc-votes-to-advance-keptn-to-the-cncf-incubator/
> 发布日期：2022-07-13

---

## 核心要点

- 2022 年 7 月，CNCF 技术监督委员会（TOC）投票通过 Keptn 从 Sandbox 晋级为孵化项目，加入另外 37 个孵化技术之列。
- Keptn 是事件驱动的编排引擎，用声明式方式把可观测性接到运维动作上：评估 SLO/SLI，并据此触发告警、仪表盘与自动修复。
- 项目 2019 年在 Dynatrace 内部创建，2020 年进入 CNCF Sandbox；进入 CNCF 后采用者数量增长十倍，超过 100 个生产实例、40+ 家公司使用。
- 关键里程碑：1,400+ GitHub Stars、7,500+ PR、3,000+ Issue、200+ 独立贡献者、60+ 个版本、Slack 1,000 名成员、ArtifactHub 上 30+ 集成。
- 下一步路线图包括 Keptn & GitOps（与 Flux、ArgoCD 深度集成）、KEP-60 的 RBAC、Execution Plane 远程管理，以及采纳 CDEvents 标准并发布 Keptn 1.0。

## 导读

这条消息回答的是「Keptn 为什么值得从 Sandbox 晋级」：TOC 看重的是它把 SLO 从「事后看板」变成「投递决策的输入」，并以此串起 CI/CD、GitOps、APM 与监控系统。文章除了投票结论，还给出了项目定位、社区数据、路线图以及赞助人、维护者与业界人士的判断，读者可以从中看清 Keptn 在 2022 年这个时间点的真实成熟度与下一步方向。

---

CNCF [技术监督委员会（TOC）](https://github.com/cncf/toc)已投票通过，接受 Keptn 成为 CNCF 孵化项目。

Keptn 是一个事件驱动的编排引擎，它把可观测性与云原生应用的运维连接起来。项目采用声明式方法为交付与运维构建可扩展的自动化，评估服务等级指标（SLO），并为其提供仪表盘、告警和自动修复能力。

> 💡 **译注**：为什么这件事的意义不在「又一个项目晋级」？因为 Keptn 把自己放在「CD 控制面」这个位置上——它不负责部署（那是 ArgoCD/Flux 的事），也不负责采集指标（那是 Prometheus 的事），而是订阅这些系统发出的事件，用 SLO 判定结果，再决定下一步动作。这种「只做决策、不做执行」的定位，正是它能同时对接几十种工具、而不被绑在某一套流水线上的原因；也是 TOC 会关注它的核心：它补的是工具链之间那段没人管的判定逻辑。

Keptn 与云原生生态有大量集成，包括 ArgoCD、Backstage、CloudEvents、LitmusChaos、Prometheus 以及数十个其他项目。一些用户这样描述 Keptn：

- Keptn 感觉像是 Google《Site Reliability Engineering》和《The Site Reliability Workbook》两本书的参考实现
- Keptn 为云原生应用实现了声明式运维，并让可观测性坐上了现代运维的驾驶位
- Keptn 通过自动化运维与修复，把开放可观测性提升到了下一个层次

Keptn 于 2019 年在 Dynatrace 内部创建，2020 年成为 CNCF Sandbox 项目。加入 CNCF 以来，项目的采用者数量增长了十倍，拥有 100 多个生产实例、40 多家公司使用 Keptn，包括 Citrix、Dynatrace、T-Systems 以及[更多](https://www.youtube.com/playlist?list=PL6i801Rjt9DZJ4fqPNW_jcHT_lJymo2Xu)。项目也迎来了更多贡献者，采用者与最终用户创造了数十个新集成。社区为应用生命周期云事件制定了一份[规范](https://github.com/keptn/spec)，并向持续交付基金会（CDF）的 [CDEvents](https://cdevents.dev/) 标准做出了贡献。

「当我们开始从可观测性转向自动化时，我们对现状并不满意，于是创造了 Keptn 来填补这些空白，」Dynatrace 首席产品官、Keptn 创建者 Alois Reitbauer 说。「自动化平台没有把策略或工作流与任务的实际实现很好地分离。这导致脚本冗长、难以管理，也让工具集成变得困难，因为应用生命周期事件没有统一定义。看到云原生社区采纳 Keptn、项目成熟为 CNCF 孵化项目，说明它满足了 DevOps 与 SRE 团队的真实需求。」

**重要里程碑：**

- 1,400+ GitHub Stars
- 7,500+ 个 pull request
- 3,000+ 个 issue
- 200+ 位独立贡献者
- 60+ 个版本
- Keptn Slack 上 1,000 名成员
- ArtifactHub 上 30+ 个集成

「随着更多组织采纳云原生技术，利用最新的 SRE 最佳实践对组织规模化变得至关重要，」CNCF CTO Chris Aniszczyk 说。「Keptn 把可扩展的集成生态与 GitOps 实践、SLO 驱动的自动化结合在一起。我们很高兴 Keptn 进入孵化器，并期待把它的社区培育到下一个层次。」

Keptn 社区期待继续演进项目：增加更多集成、通过标准接口实现互操作，并采纳云原生计算的最佳实践。项目有一份[公开路线图](https://v1.keptn.sh/docs/roadmap/)，展示了社区即将推进的举措，包括：

- **Keptn & GitOps** —— 支持通过 GitOps 与控制仓库管理 Keptn，包括与 Flux 和 ArgoCD 的深度集成。
- **KEP-60 —— 基于角色的访问控制（RBAC）** —— 允许对与 Keptn 的交互做细粒度访问控制与用户授权。
- **Execution Plane 的远程管理** —— 支持多个执行平面，包括位于目标环境边缘的那些。
- **在 Keptn 中采纳 [CDEvents 标准](https://github.com/cdfoundation/sig-events)**。
- **Keptn 1.0 发布**，敬请期待！

作为 CNCF 托管的项目，Keptn 加入了另外 37 个孵化技术，成为一个与自身技术利益一致的、与 Linux 基金会保持一致的中立基金会的一部分；后者提供治理、市场支持与社区推广。关于各成熟度等级的要求，请参阅 [CNCF 毕业标准](https://github.com/cncf/toc/blob/master/process/graduation_criteria.adoc)。

想试用 Keptn、分享反馈或参与其生态的开发，请访问：<https://keptn.sh/latest/docs/contribute/>。

## 维护者寄语

「2019 年最初启动 Keptn 时，我们的目标是把它深度集成进云原生生态，为用户提供价值，」微软奥地利开发者关系负责人、Keptn 维护者 Jürgen Etzlstorfer 说。「新获得的 CNCF 孵化地位证明了这一点。这是一段激动人心的旅程，非常感谢每一位为 Keptn 做出贡献、帮助解锁这个重大里程碑的人。」

「SLO 驱动着 Keptn 的编排决策，我认为这是我们快速被采纳并最终进入孵化的原因之一，」Dynatrace 的 DevOps 活动家、Keptn 联合创始人 Andreas Grabner 说。「Keptn 把『SRE in a Box』带给用户现有的工具链——让他们在不必更换部署、测试、可观测性、通知或变更管理工具的前提下，按照自己的 SLO 部署和运营关键服务。」

「多么精彩的一段 Keptn 旅程，前方还有光明的未来，」Keptn 联合创始人 Johannes Brauer 说。「在 Keptn 愿景的引领下——让 DevOps 平台工程师和 SRE 掌握云原生环境中的应用交付与运维——很高兴看到 Keptn 被广泛采纳。能参与塑造这个愿景、从第一天起推动 Keptn 项目，是莫大的荣幸。看到 Keptn 如今以孵化级别加入 CNCF，更是值得骄傲的成就，而这离不开了不起的 Keptn 社区！」

## 业界寄语

「Keptn 让我们得以扩展 GitOps 范式，通过现代的事件驱动 CI/CD 编排为工具集之间提供互操作能力，从而释放业务价值、加速软件的安全交付，」CNCF Ambassador、Ortelius 项目成员、Keptn 用户与贡献者 Brad McCoy 说。

「我很激动看到 Keptn 从 Sandbox 项目走向孵化，」Lightstep 资深开发者布道师、Keptn 顾问委员会成员 Ana Margarita Medina 说。「看着 Keptn 生态成长是很有成就感的事。我喜欢听用户故事，也迫不及待想看到 Keptn 会教会许多 SRE 和基础设施工程团队什么。我们终于可以专注于真正的工作，因为 Keptn 使用真实数据和 SLO/SLI 这类指标来推动应用进入下一阶段。非常感谢能与这么优秀的维护者、社区和顾问委员会团队共事。」

「Keptn 是一种围绕可观测性与事件自动化的新思维方式，」Canonical Kubernetes 总监、CNCF TAG AppDelivery 技术负责人 Alex Jones 说。「我们现在能够构建智能的、信号驱动的系统，帮助我们以可靠、确定性的方式扩展。我很兴奋看到管理云原生生命周期的人们终于得到了他们呼唤的完整方案。」

## 总结

- **晋级看的是「填补了什么空缺」，不是「有多少 Star」。** Keptn 的差异化在于把 SLO 作为交付决策的输入，而不是又一个部署工具；理解这一点，才能理解它为什么和 ArgoCD、Flux 是互补而非竞争。
- **1,400+ Star 与 100+ 生产实例这组数字要一起看。** Star 反映关注度，生产实例数才反映真实可用性；对 2022 年这个时间点来说，后者的量级说明它已过早期尝鲜期，但尚未到「默认选择」的成熟度。
- **Sandbox → Incubating 不等于 API 稳定。** 从路线图看，RBAC（KEP-60）与 Execution Plane 远程管理都还在路上，Keptn 1.0 尚未发布；此时基于它构建的平台要预留升级成本，别把内部约定绑死在 0.x 语义上。
- **它的强项是「事件驱动 + 声明式」的组合，同时也意味着依赖面很宽。** 集成越多，排障时越需要先确认是事件没发出、还是判定规则不匹配——这是采用 Keptn 后最常见的定位路径。
