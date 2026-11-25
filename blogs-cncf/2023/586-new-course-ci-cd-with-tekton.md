# 新课程上线：用 Tekton 做 CI/CD

> 原文标题：New course: CI/CD with Tekton
> 原文链接：https://www.cncf.io/blog/2023/11/03/new-course-ci-cd-with-tekton/
> 发布日期：2023-11-03

---

## 核心要点

- CNCF 与 Linux Foundation 培训与认证部门联合推出新课程 **CI/CD with Tekton（LFS274）**，面向技术与非技术岗位。
- 课程为自定进度在线形式，材料约 **15 小时**，覆盖 Task、Pipeline、Trigger、Dashboard Extensions 与自动化执行。
- 目标人群是 DevOps 工程师、CI/CD 工程师与软件开发人员；前置要求是熟悉容器化概念、YAML 语法与版本控制。
- 完成课程可获得结业证书与数字徽章。
- 课程强调动手实验：学员要自己构建、测试并部署代码，而不是只读文档。

## 导读

这是一则课程发布公告，信息量不大但很具体：谁出的课、给谁上的、多少小时、学完拿到什么。核心卖点是把 Tekton 的几个抽象——Task、Pipeline、Trigger——用 15 小时的动手实验串起来，让学员能自己搭出一条能跑起来的 CI/CD 流水线。

如果你所在的平台团队正在用 Kubernetes 原生方式做 CI/CD，或者你正被 Jenkins 的插件生态和运维成本折磨，这门课给出的路径值得评估。下面把公告内容完整译出，并把课程大纲的每一项对应到 Tekton 里的实际对象，方便你判断是否值得投入这 15 小时。

---

***通过扩充你的 Tekton 技能来更好地管理 CI/CD 流水线***

[Cloud Native Computing Foundation](https://www.cncf.io/) 与 [Linux Foundation Training and Certification](https://training.linuxfoundation.org/) 已推出新课程 [CI/CD with Tekton (LFS274)](https://training.linuxfoundation.org/training/ci-cd-with-tekton-lfs274/)，旨在让技术与非技术岗位的专业人员都具备使用 Tekton 框架有效管理持续集成与持续交付（CI/CD）工作流的技能。

> 「Tekton 是一个强大的资源，它能带来更快的发布周期、更高的软件质量，以及开发与运维团队之间的协作，」Linux Foundation 培训与认证高级副总裁兼总经理 Clyde Seepersad 表示。「Tekton 的知识与技能确实能让候选人在当前和潜在的雇主面前脱颖而出。」

[CI/CD with Tekton (LFS274)](https://training.linuxfoundation.org/training/ci-cd-with-tekton-lfs274/) 面向有志成为以及现职的 DevOps 工程师、CI/CD 工程师和软件开发人员。建议学员熟悉容器化概念、YAML 语法与版本控制系统。对 Kubernetes、软件开发生命周期以及 Linux 命令行操作有基本了解也会有所帮助。

> 「这些课程涉及的都是当下热门的主题，能帮助任何接触现代云原生 CI/CD 技术的人实现职业成长。我们很高兴发布这门聚焦 Tekton 的新课程，也期待看到大家在不久的将来构建出自己的 Tekton 流水线，」CNCF CTO Chris Aniszczyk 表示。

通过动手实验，学员将构建、测试并部署代码，为后续更高级的 CI/CD 自动化技术打下基础，并建立战略视角。这门自定进度的在线课程约有 15 小时的材料，涵盖：

- Tekton 入门
- 安装与配置
- Task
- Pipeline
- Trigger
- Tekton Dashboard Extensions
- 用 Trigger 自动化流水线执行
- 实验练习

成功完成课程的人将获得结业证书与数字徽章。
**用 Tekton 提升你的职业竞争力——CI/CD 的未来** —— [**立即报名！**](https://training.linuxfoundation.org/training/ci-cd-with-tekton-lfs274/)

> 💡 **译注**：课程大纲的顺序其实就是 Tekton 的抽象层次，值得单独说明。`Task` 是最小执行单元（一个 Pod 里跑一组 step），`Pipeline` 把多个 Task 串成有向无环图，`Trigger` 负责把外部事件（比如 Git push）转成 PipelineRun，`Dashboard Extensions` 则是把这些对象可视化。理解这条「Task → Pipeline → Trigger」的链路，比记住任何一条 `kubectl apply` 都重要——因为 Tekton 的全部设计都是把 CI/CD 步骤表达成 Kubernetes CRD，流水线本身就是集群里的资源对象。

## 总结

- **课程定位清晰**：LFS274 是一门口径统一的入门课，15 小时、自定进度、带实验与结业徽章，适合需要快速建立 Tekton 全局认知的人。
- **前置门槛不高但真实存在**：容器、YAML、版本控制是硬要求；Kubernetes 与 Linux 命令行是加分项。没有这些基础，15 小时里大部分时间会耗在环境上。
- **大纲反映的是抽象层次**：Task → Pipeline → Trigger 是 Tekton 的主干，Dashboard Extensions 属于可观测与易用性补充。
- **适合谁**：正在把 CI/CD 迁到 Kubernetes 原生方案的平台团队、需要读懂流水线定义的开发与运维人员。已经在用 Tekton 深度定制的人不必上这门课。
- **一句话**：这是一门把 Tekton 当 Kubernetes 资源来教的课，而不是把它当又一个 CI 工具来教——这个视角差别决定了你学完之后能不能自己扩展它。
