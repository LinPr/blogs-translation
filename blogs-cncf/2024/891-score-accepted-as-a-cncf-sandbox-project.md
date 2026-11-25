# Score 正式成为 CNCF Sandbox 项目

> 原文标题：Score accepted as a CNCF Sandbox Project
> 原文链接：https://www.cncf.io/blog/2024/08/08/score-accepted-as-a-cncf-sandbox-project/
> 发布日期：2024-08-08
> 原文作者：Luca Galante（Humanitec）

---

## 核心要点

- Score 于 2024 年 7 月 8 日被云原生计算基金会（CNCF）正式接纳为 Sandbox 项目。
- Score 是一份平台无关的 workload 规范：开发者用同一份 `score.yaml` 描述工作负载，由不同实现翻译成各平台的清单。
- 从上线 GitHub 到进入 Sandbox 只用了约 18 个月，同期已经落地两个参考实现：`score-k8s`（Kubernetes）与 `score-compose`（Docker Compose）。
- `score-k8s` 把 Score 文件转换成可 `kubectl apply` 的 Kubernetes YAML；`score-compose` 主要面向本地开发，并自带一套资源预配系统来生成数据库、队列、存储等依赖的动态配置。
- Humanitec 的 `humctl` 原生支持 Score，适合已经在用该 CLI 的团队。
- 项目接下来的方向是平台工程最佳实践与行业标准，重点是降低 DevOps 倦怠与认知负荷。

## 导读

平台工程的经典矛盾是：开发者想要「一份描述，到处运行」，而每个平台（Kubernetes、Docker Compose、各家 IDP）都有自己的清单格式。Score 的解法是把「工作负载想要什么」和「平台怎么实现」拆开——前者写成一份平台无关的规范，后者交给可替换的实现。这篇文章是 Score 进入 CNCF Sandbox 的公告，交代了时间点、社区致谢、现有三个落地入口（`score-k8s`、`score-compose`、`humctl`），以及项目在 CNCF 生态里的下一步。想判断「要不要在自家 IDP 里引入 Score」的读者，可以从这三个实现的定位差异看起。

---

Humanitec 团队非常高兴地宣布，[Score](https://score.dev/) 已于 2024 年 7 月 8 日正式被[云原生计算基金会（CNCF）接纳为 Sandbox 项目](https://github.com/cncf/sandbox/issues/79)。

对 Humanitec 和 Score 社区而言，这是一个巨大的里程碑，也是对「通过平台无关的 workload 规范来改善开发者体验、提升内部开发者平台（Internal Developer Platform）效能」这一系列努力的认可。[Score 自上线 GitHub 以来成长了很多](https://github.com/score-spec)，而这才仅仅过去了 18 个月。

> 💡 **译注**：为什么「平台无关的 workload 规范」值得单独成立一个项目？因为 IDP 的维护成本大头不在平台本身，而在**同一份应用意图被反复翻译成 N 种格式**：K8s manifest、Compose 文件、各家 PaaS 的 DSL。一旦应用描述与平台描述耦合，换平台就等于重写全部清单，平台团队则要长期承担这些翻译工作——这正是认知负荷与 DevOps 倦怠的来源。Score 把「应用想要什么」抽成一份稳定契约，让平台实现各自去适配，从而把 N×M 的翻译矩阵压成 N+M。

## 感谢我们的社区

首先，我们要向每一位在 Score 项目旅程中给予支持的人致以最诚挚的感谢。出色的 Score 社区，正是你们持续的贡献与反馈，才让项目走到今天。没有你们的投入，Score 不会有现在的样子。

我们也要感谢 CNCF 中参与这一进程的所有人，特别是[技术监督委员会（TOC）](https://www.cncf.io/people/technical-oversight-committee/)成员给予的指导，以及 [TAG App Delivery 团队](https://tag-app-delivery.cncf.io/)允许我们向 CNCF 社区[展示并讨论 Score](https://github.com/cncf/sandbox/issues/79#issuecomment-1969011565)。还要特别感谢所有贡献者，尤其是 Score 产品经理 [Susa Tünker](https://www.linkedin.com/in/susatuenker/)、Humanitec CTO [Chris Stephenson](https://www.linkedin.com/in/chris-stephenson-99ba3628/)、[Ben Meier](https://www.linkedin.com/in/ben-meier-b76224129/)、[Mathieu Benoit](https://www.linkedin.com/in/mathieubenoitqc/)、[Tobias Babin](https://www.linkedin.com/in/tobiasbabin/)（文档），以及更多未一一列出的人。

被 CNCF Sandbox 接纳的时机再好不过。Score 最近推出了面向 Docker Compose 与 Kubernetes 的两个新参考实现，为用户提供了易上手且可伸缩的起步方案。这一势头为我们与 CNCF 社区互动、进一步推动 Score 的开发与采用提供了很好的基础。

## 查看现有实现

- [**score-k8s**](https://github.com/score-spec/score-k8s) 是 Score Workload 规范在 Kubernetes 上的实现，把输入的 Score 文件转换成包含 Kubernetes 清单的 YAML 文件，可打包后通过 `kubectl apply` 安装。
- [**score-compose**](https://github.com/score-spec/score-compose) 是 [Score 规范](https://github.com/score-spec/spec)在 [Docker Compose](https://docs.docker.com/compose/) 上的参考实现，主要用于本地开发。它支持 Score 规范的大部分内容，并提供一套强大的资源预配系统，用于供给和定制所挂载服务（数据库、队列、存储，以及其他网络或存储 API）的动态配置。
- [**humctl**](https://developer.humanitec.com/platform-orchestrator/reference/cli-references/#score-integration) 是 Humanitec 原生支持 Score 的 CLI。它提供了一系列处理 Score 文件的功能，对已经在使用 `humctl` 的团队来说是合适的选择。

你可以在我们的[市场页面](https://humanitec.com/marketplace#score-implementations)上探索这些实现。

## 展望未来

展望未来，我们对能在更广泛的社区中持续产生影响感到兴奋。Score 以开发者为中心、以 workload 为导向的云原生开发方式，为我们参与平台工程最佳实践与行业标准的持续工作提供了很好的机会，尤其是在对抗 DevOps 倦怠与认知负荷的持久战中。

我们也对与 CNCF 生态内其他平台和工具集成协作的潜力感到兴奋。如果你有兴趣为 Score 开发一个实现，我们很想听到你的声音！

想了解更多关于 Score 以及我们参与 CNCF 的信息，请访问 [GitHub 上的 Score](https://github.com/cncf/score)，并[加入 CNCF Slack 的 #score 频道](https://communityinviter.com/apps/cloud-native/cncf)。

感谢你成为我们旅程的一部分！

---

## 总结

- **时间点**：2024 年 7 月 8 日进入 CNCF Sandbox；从 GitHub 上线算起约 18 个月，属于推进较快的项目。
- **核心价值主张**：把工作负载描述与平台实现分离，一份规范由多个实现消费，减少跨平台的清单重写与平台团队的翻译负担。
- **三个可用入口的定位不同**：`score-k8s` 面向生产 Kubernetes（产出可 `kubectl apply` 的 YAML）、`score-compose` 面向本地开发（自带资源预配）、`humctl` 面向已在 Humanitec 体系内的团队。
- **Sandbox 意味着什么**：进入 CNCF 生态并获得中立治理，但不等于毕业或生产就绪承诺，采用方仍需自行评估成熟度。
- **下一步看生态**：项目自身的路线是平台工程最佳实践与行业标准，能否壮大取决于是否有更多平台方愿意写实现。
