# kpt v1.0.0 正式发布

> 原文标题：kpt v1.0.0 is released
> 原文链接：https://www.cncf.io/blog/2026/11/05/kpt-v1-0-0-is-released/
> 发布日期：2026-11-05

---

## 核心要点

- kpt 工具链在经历多年预发布状态后发布 **v1.0.0**，社区宣布其所有组件已达到稳定、可广泛采用的程度。
- 过去 12 个月的工作重点是：稳定 API、废弃未使用的特性，并把 **Porch**（Package ORCHestration）服务重新整合回 kpt 组织。
- 独立 kpt 基于 **config as data** 原则，为 Kubernetes 上的应用提供轻量配置包管理，用 KRM 表达一切，能做声明式操作与校验。
- Porch 提供在零接触 GitOps 工作流中大规模编排 kpt 包的框架——kpt 管包，Porch 管"包的大规模分发与发布"。
- 社区每周三 **14:00 CET** 开会，协作渠道是 GitHub 的 issue / discussion 与 Kubernetes Slack 的 `#kpt` 频道。

## 导读

kpt 是一个长期"技术上成熟、版本号上没底气"的项目——它的用法在很多平台团队的 GitOps 流水线里已经跑了几年，但一直停在预发布状态，这让"要不要在生产采用"变成一个需要解释的问题。v1.0.0 解决的正是这个信任问题：API 稳定、废弃项清完、Porch 回归同一治理之下。这篇文章本身很短，信息点集中在"过去一年做了什么"和"这套东西到底是什么定位"，后者尤其值得读——它解释清楚了 kpt 与 Helm、Kustomize 的分工边界。

---

经过多年和大量开发工作，[kpt](https://kpt.dev/) 社区发布了 kpt 工具链的 v1.0.0。对于在预发布状态下停留了数年的 kpt 项目来说，这是走向成熟的一大步。在过去十二个月里，社区的工作重点是稳定 API、废弃未使用的特性，以及把 [Porch](https://porch.kpt.dev/docs/)（Package ORCHestration）服务重新整合回 kpt 组织。随着完整工具链归入共同治理，社区交付了一套完整的、基于 GitOps 的包管理系统，其模块化程度足以集成到任何工作流中并为其增值。

独立的 kpt 基于 config as data 原则，为运行在 Kubernetes 上的应用提供轻量配置包管理。这些原则允许对云原生应用、集群，乃至任何通过 Kubernetes API 管理的资源进行声明式的操作与验证。在 kpt 中，一切皆用 KRM 表达，kpt 提供了一套框架来描述包内 KRM 资源的操作与校验步骤，并自主地把通用 KRM 转换为面向特定站点或应用的可部署模型。这使得 KRM 资源的操作可复现，同时不受模板化的局限。Porch 提供的框架则支持在零接触 GitOps 工作流中大规模编排 kpt 包。

随着 1.0.0 版本的发布，kpt 社区宣布 kpt 已准备好被广泛采用——项目所有组件均已证明稳定，社区正在积极构建一个简单、全面、轻量且模块化的框架，用于任何 Kubernetes 资源的生命周期管理。

> 💡 **译注**：kpt 与 Helm、Kustomize 的根本差别在于"配置是什么"。Helm 把配置当模板——用 Go template 渲染出 YAML，值是参数；Kustomize 把配置当可叠加的补丁——用 overlay 改写 base。kpt 把配置当作**数据**：包里的 YAML 就是最终要下发的 KRM 资源本身，所有变换（设置镜像、注入 label、校验必填字段）都通过 `Kptfile` 里声明的 function pipeline 作用在这份数据上，过程可复现、结果可 diff。代价是它要求你的团队接受"配置不是模板"这一前提——这也是 kpt 学习曲线偏陡的真正原因，而不是命令多。

### **加入我们！**

kpt 项目每周开会，时间为周三 14:00 CET。我们使用 [GitHub](https://github.com/kptdev/) 协作处理 [issue](https://github.com/kptdev/kpt/issues) 和 [discussion](https://github.com/kptdev/kpt/discussions)，日常沟通则使用 Kubernetes Slack 上的 [kpt 频道](https://kubernetes.slack.com/archives/C0155NSPJSZ)。

如果你看到的内容让你感兴趣、想了解更多，请联系我们。如果你已经在使用 kpt 并希望看到某个新特性，或者想帮忙改进它，也请联系我们——我们会非常高兴见到你。

---

## 总结

- **v1.0.0 的意义是承诺，不是功能。** 它宣告 API 进入稳定期、废弃项清理完成，把"能不能上生产"的讨论从"项目成熟度"转回到具体场景适不适合。
- **过去一年的三件事：** 稳定 API、废弃无用特性、把 Porch 收回 kpt 组织统一治理——最后一项尤其关键，因为工具链分散在两个治理实体下时，版本与兼容性承诺无法统一。
- **分工要记住：** 独立 kpt 做单包内的 KRM 操作与校验；Porch 做跨包、跨集群的大规模编排与 GitOps 发布。两者不是替代关系。
- **适用边界：** config as data 适合需要可复现、可审计、无模板逻辑的配置管理；如果你的团队重度依赖模板参数化，迁移成本主要在观念而非工具。
- **参与方式很轻：** 周三 14:00 CET 的例会 + GitHub issue/discussion + Slack `#kpt`，没有复杂的贡献流程。
