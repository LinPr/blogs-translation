# 即将发布！Certified Argo Project Associate（CAPA）认证

> 原文标题：Coming soon! Certified Argo Project Associate
> 原文链接：https://www.cncf.io/blog/2023/11/06/coming-soon-certified-argo-project-associate/
> 发布日期：2023-11-06

---

## 核心要点

- CNCF 与 Linux Foundation 培训与认证部门联合推出 **CAPA（Certified Argo Project Associate）**认证，考试范围按四个子项目划分：Argo Workflows 36%、Argo CD 34%、Argo Rollouts 18%、Argo Events 12%。
- 官方把 Argo 称为「CNCF 旗下第三大项目」，并判断随着 GitOps 持续升温，这张证书对想「官方证明自己懂声明式 GitOps 持续交付」的人会越来越有价值。
- 考核重点不是背命令，而是**工具选型判断**：什么时候该用哪个工具、为什么、以及如何与其他工具集成。
- 目标人群是 DevOps 工程师、平台工程师、CI/CD 从业者、软件工程师与数据科学家。
- 发布时考试仍在开发中，可先登记，正式开放（GA）时收到通知；认证由 Argo Project 创建者创办的公司 Akuity 协作共建。

## 导读

这是一则认证发布公告：CNCF 和 Linux Foundation 把 Argo 生态拆成四个考试域，做成了入门级的关联认证 CAPA。Argo 被定位为「容器原生的 Kubernetes 并行作业编排引擎」，四个子项目各管一段交付链路，因此考试的重心落在「知道该用哪个组件」而不是「会敲哪条命令」。本文的价值不在技术深度，而在给出一条可验证的学习路径：先弄清四个子项目的分工与边界，再考虑报名。读完后你至少能判断自己是否属于目标人群，以及四个考试域的权重意味着复习时间该怎么分配。

---

[云原生计算基金会（CNCF）](https://www.cncf.io/)与 [Linux Foundation 培训与认证](https://training.linuxfoundation.org/)今日宣布推出新的 [**Certified Argo Project Associate（CAPA）**](https://training.linuxfoundation.org/certification/certified-argo-project-associate-capa/) 认证。Argo Project 是一个开源的、容器原生的工作流引擎，用于在 Kubernetes 上编排并行作业；随着全球对云原生的拥抱不断扩展，这套技能正变得越来越抢手。

> 💡 **译注**：为什么四个考试域的权重是 36% / 34% / 18% / 12% 这样一个递减结构？因为 Argo 的四个子项目在交付链路上覆盖的是不同环节——Argo Workflows 负责「跑作业」（CI 式的批处理与并行任务编排），Argo CD 负责「把 Git 里的声明同步到集群」（GitOps 持续部署），Argo Rollouts 负责「怎么把新版本放出去」（金丝雀、蓝绿等渐进式发布），Argo Events 负责「什么事件触发上面这些动作」。前两者构成主干，权重自然最高；后两者是增强件，占比就小。理解了这层分工，四个百分比就不必死记，也能明白官方为什么强调「知道何时用哪个工具」。

“Argo 是 CNCF 旗下第三大项目，而随着 GitOps 持续获得动力，这张认证对任何想要正式展示自己对声明式、GitOps 持续交付理解程度的人，都会越来越有好处。”CNCF CTO Chris Aniszczyk 表示。

获得 [CAPA 认证](https://training.linuxfoundation.org/certification/certified-argo-project-associate-capa/) 的人，可以向现任与潜在雇主证明自己能够在 Argo Project 生态中自如穿行，包括：

- 何时使用每个工具，以及为什么
- 理解每一套工具的基础原理
- 解释什么场景该用哪个工具，以及原因
- 把每个工具与其他工具集成起来

该 [CAPA 认证](https://training.linuxfoundation.org/certification/certified-argo-project-associate-capa/) 面向 DevOps 工程师、平台工程师、CI/CD 从业者、软件工程师与数据科学家设计，考试域为：

- Argo Workflows：36%
- Argo CD：34%
- Argo Rollouts：18%
- Argo Events：12%

该认证考试目前仍在开发中。有兴趣的 IT 从业者可以在[**这里**](https://training.linuxfoundation.org/certification/certified-argo-project-associate-capa/)登记，以便考试正式开放（generally available）时收到通知。

CAPA 认证是与 [Akuity](https://akuity.io/) 合作构建的，后者是由 Argo Project 创建者创办的公司。

[**立即登记**](https://training.linuxfoundation.org/certification/certified-argo-project-associate-capa/)**，第一时间获知 CAPA 开放消息！**

---

## 总结

- CAPA 是**入门级关联认证**（Associate），考的是 Argo 生态的全局认知与工具选型，不是单个工具的运维深度；想要深挖某一环，还得靠项目文档和实操。
- 四个考试域权重与交付链路的主次一致：Workflows（36%）与 CD（34%）是主干，Rollouts（18%）与 Events（12%）是增强件，复习时间可按这个比例分配。
- 公告本身不含考纲细则、题目数量、通过分数与费用，这些信息需以 Linux Foundation 认证页面为准，别拿本文当报名依据。
- 「何时用哪个工具、为什么」被反复强调，说明容易踩的坑是**工具混用**：把 Workflows 当 CD 用、或把 CD 当通用编排用，都是典型的边界误判。
- 一句话概括：这张证书衡量的是「Argo 生态地图是否装进了脑子」，而不是「命令是否背熟了」。
