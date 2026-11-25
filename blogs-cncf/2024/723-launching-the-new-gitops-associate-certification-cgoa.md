# 全新 GitOps Associate 认证（CGOA）正式发布

> 原文标题：Launching the new GitOps Associate Certification (CGOA)
> 原文链接：https://www.cncf.io/blog/2024/02/21/launching-the-new-gitops-associate-certification-cgoa/
> 发布日期：2024-02-21

---

## 核心要点

- CNCF 联合 Linux Foundation Training and Certification 与 Continuous Delivery Foundation（CDF）发布 **GitOps Associate（CGOA）** 认证。
- 考试形式为 **90 分钟在线选择题**，面向 DevOps 工程师、平台与软件工程师、CI/CD 从业者，以及构建内部开发者平台（IDP）的团队成员。
- 考纲权重：GitOps 原则 30%、术语 20%、模式（patterns）20%、相关实践 16%、工具链 14%。
- 认证验证的是「懂 GitOps 而不是只会某个工具」——包括何时该用某种 GitOps 模式、以及围绕清单格式与打包、状态存储、协调引擎（reconciliation engine）需要哪些注意事项。
- 与 CNCF 托管的 OpenGitOps 工作组及 Argo、Flux 项目形成闭环：标准、实现、认证三层齐备。

## 导读

GitOps 从一种部署手法变成一门有明确原则的工程实践后，行业里缺的其实不是工具——Argo 和 Flux 已经在生产里跑了很久——而是一个能说清「你到底懂不懂 GitOps」的标尺。CGOA 就是这把标尺：90 分钟、五块考纲，重心明显不在背命令，而在原则（30%）与模式（20%），也就是判断力。这篇文章是发布公告，信息密度不高，但把三件事讲清楚了：考给谁、考什么、以及它为什么由 CNCF、Linux Foundation 和 CDF 三方联合推出。如果你在规划平台团队的技能基线，或者想给「GitOps 落地」这件事定一个可衡量的准入门槛，这篇里的考纲比例是最有用的部分。

---

我们与 Linux Foundation Training and Certification 以及 Continuous Delivery Foundation 一起，很高兴地宣布推出 [GitOps Associate（CGOA）认证](https://training.linuxfoundation.org/certification/certified-gitops-associate-cgoa/)，它面向 DevOps 工程师与团队成员、平台与软件工程师、CI/CD 从业者，以及其他将要构建「内建 GitOps」的内部开发者平台（IDP）的团队成员。

> 💡 **译注**：为什么值得为 GitOps 单独设一个认证，而不是并入 CKA/CKAD？因为 GitOps 的核心难点不在 Kubernetes API 操作，而在「期望状态的唯一可信源在哪、由谁调和、如何防止漂移」这套判断——它与具体集群操作是正交的技能。CNCF 把 OpenGitOps 工作组（定原则）与 Argo、Flux（做实现）都收在门下，再补一张认证，等于把「标准—实现—人才」这条链闭合了。

「GitOps 提供了一种以声明式、自动化方式大规模管理基础设施的强大方法。CNCF 托管着 OpenGitOps 工作组，以及 Argo 和 Flux 这样推动 GitOps 前进的项目，」CNCF CTO Chris Aniszczyk 表示。「看到这项专业认证为行业引入 GitOps 设立基准，我们非常兴奋。」

完成该考试后，CGOA 持证人将理解 GitOps 模式（patterns），包括在什么情况下、为什么使用它们。他们还将理解围绕清单格式与打包、状态存储系统以及协调引擎（reconciliation engine）等工具链需要采取哪些注意事项，以便遵循并扩展 GitOps 原则。

该认证用于验证持证人对 GitOps 原则、术语与最佳实践的理解——包括如何搭建一套由 GitOps 管理的软件系统，以及配置即代码（Configuration as Code）、基础设施即代码（Infrastructure as Code）、DevOps 与 DevSecOps、CI 与 CD 等相关实践，并理解如何把它们映射到 GitOps。

[**CGOA**](https://training.linuxfoundation.org/certification/certified-gitops-associate-cgoa/) 为 90 分钟在线选择题考试，考纲域包括：

- 20% – GitOps 术语
- 30% – GitOps 原则
- 16% – 相关实践
- 20% – GitOps 模式
- 14% – 工具链

今天就报名 [**GitOps Associate（CGOA）**](https://training.linuxfoundation.org/certification/certified-gitops-associate-cgoa/) 认证考试！

## 总结

- **考纲即立场**：原则 30% + 模式 20% 占了半壁江山，术语 20%，而具体工具只占 14%。这说明认证要考的是「会不会做取舍」，而不是「记不记得某个 CRD 的字段」。
- **目标人群偏「建平台的人」**：明确点名要构建内建 GitOps 的 IDP 的团队成员，而不只是运维执行者。
- **「相关实践」这 16% 是接口层**：Configuration as Code、IaC、DevOps/DevSecOps、CI/CD 如何映射到 GitOps——这块是把既有经验迁移过来的关键，也是老手最容易失分的地方。
- **工具链只占 14%，但不可忽略**：清单格式与打包、状态存储、协调引擎的「注意事项」是实战中最容易踩坑的三处（例如 Helm 渲染位置、状态存在集群还是 Git、reconcile 的粒度与频率）。
- **组织背书**：CNCF + Linux Foundation Training + CDF 三方联合，意味着考纲与 OpenGitOps 原则、Argo/Flux 生态是对齐的，不是某家厂商的私货。
- 一句话：CGOA 不证明你会用 Argo CD，它证明你知道什么时候不该用 GitOps、以及用了之后要防哪些坑。
