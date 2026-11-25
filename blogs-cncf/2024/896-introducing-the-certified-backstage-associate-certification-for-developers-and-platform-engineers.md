# 即将推出：面向开发者与平台工程师的 Certified Backstage Associate 认证

> 原文标题：Coming soon: the Certified Backstage Associate certification for developers and platform engineers
> 原文链接：https://www.cncf.io/blog/2024/08/15/introducing-the-certified-backstage-associate-certification-for-developers-and-platform-engineers/
> 发布日期：2024-08-15

---

## 核心要点

- CNCF 与 Linux Foundation Training & Certification 联合宣布将推出 **Certified Backstage Associate（CBA）** 认证，面向开发者、工程师以及从事 IDP 与平台工程的专业人员。
- Backstage 已有 **超过 270 家组织**公开采用，在 CNCF 项目中的开发活跃度（velocity）排名**前 5**。
- 早在 2022 年底，免费入门课程「Introduction to Backstage」就已上线，目标人群正是开发者生产力 / 开发者体验团队。
- 通过考试者会获得证书与数字徽章，认证考察的是「在 Backstage 上工作并构建工具」所需的心态与技能，而非单纯的 API 记忆。
- 目前认证仍处于预告阶段，感兴趣的读者可在 Linux Foundation 页面登记，等待 beta 与正式版（GA）发布通知。

## 导读

这是一篇很短的产品公告：CNCF 与 Linux Foundation 培训业务线要把 Backstage 纳入官方认证体系。它没有技术细节，价值在于三个信号——平台工程与服务目录已经成为云原生讨论的主线之一；Backstage 的社区规模（270+ 组织）和开发活跃度（CNCF 前 5）足以支撑一门独立认证；认证的定位是「会用 Backstage 做 IDP」，而不是「会写 Backstage 插件」的深度开发考试。如果你正在评估团队要不要把内部开发者门户押在 Backstage 上，这篇公告可以当作一个社区成熟度的旁证。文中还引用了 CNCF CTO Chris Aniszczyk 的判断：开发者体验对所有规模的组织的关键性正在上升。

---

随着平台工程与服务目录（service catalog）走到云原生开发者体验讨论的中心，IT 从业者需要理解支撑这些趋势的开源工具。这正是 [Cloud Native Computing Foundation](https://www.cncf.io/) 与 [Linux Foundation Training & Certification](https://training.linuxfoundation.org/) 宣布即将推出 [Certified Backstage Associate（CBA）](https://training.linuxfoundation.org/certification/certified-backstage-associate-cba/) 认证的原因。

Backstage 是一个用于构建开发者门户的开源框架。它提供集中式的软件目录（software catalog），让产品团队能借助内部开发者平台（internal developer platform，IDP）快速交付高质量代码，同时不必牺牲自主性。

> 💡 **译注**：为什么是「不必牺牲自主性」？传统上「统一门户」往往意味着平台团队收权、业务团队失去对自己服务的掌控。Backstage 的做法是反过来的：软件目录里的每一条记录来自各团队自己仓库里的 `catalog-info.yaml`，平台团队只提供渲染与聚合机制，所有权仍留在业务团队手里。这也是 Service Catalog 类产品成败的关键区别——是「平台团队替你登记」，还是「你自己声明、平台来读」。

CNCF CTO Chris Aniszczyk 表示：「随着现代软件开发的复杂度不断上升，开发者体验对所有规模的组织都变得至关重要。Backstage 认证能提升那些构建在最流行开源 IDP 之上的团队的整体技能，确保每个人都具备利用该平台的能力——提升个人生产力、增强协作、提高组织效率。」

Backstage 已被超过 270 家组织公开采用，在开发活跃度（velocity）上位居 CNCF 项目**前 5**。2022 年底，一门面向 DevOps 工程师、以及正在从事或希望从事开发者生产力 / 开发者体验工作的专业人员的免费 Backstage 入门课程已经上线。

[CBA](https://training.linuxfoundation.org/certification/certified-backstage-associate-cba/) 认证面向希望打磨自己在 IDP 与平台工程方面技能的工程师、开发者和其他专业人员。成功通过认证考试的人将获得一张证书和一枚数字徽章，用以证明其具备在 Backstage 上工作、并构建出提升性能、驱动创新的工具所需的心态与技能——这既有利于个人职业发展，也有利于团队与组织。

有意向的读者可以[在此登记](https://training.linuxfoundation.org/certification/certified-backstage-associate-cba/)，以便在 beta 版与正式版（GA）发布时收到通知；关于认证的更多信息见[这里](https://training.linuxfoundation.org/blog/cba-coming-soon/)。

## 总结

- **这是公告，不是技术文章。** 全文只传递一个信息：Backstage 要进官方认证体系了，考试代号 CBA，目前处于预告阶段。
- **两个数字值得记住。** 270+ 家组织公开采用、CNCF 项目开发活跃度前 5——这两个指标是判断「一个开源项目值不值得投入学习成本」最省事的两个代理变量。
- **认证定位要看清。** CBA 的表述是「在 Backstage 上工作并构建工具」，对应的是平台工程师 / IDP 建设者的日常，而不是 Backstage 插件源码级开发；如果你的目标是后者，入门课程加官方文档的收益更直接。
- **时间线要自己确认。** 原文只说了「即将推出」，没有给出考试上线日期；报名页才是唯一可靠的信息源，不要从二手转述里推断日期。
- **一句话概括：** 平台工程从「一种实践」走向「一套可认证的技能」，Backstage 是这条路上第一个拿到独立认证的开源 IDP 框架。
