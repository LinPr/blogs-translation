# 大规模内部开发者平台与 Certified Backstage Associate（CBA）认证

> 原文标题：Internal Developer Platforms at scale with the Certified Backstage Associate (CBA) certification
> 原文链接：https://www.cncf.io/blog/2024/11/15/internal-developer-platforms-at-scale-with-the-certified-backstage-associate-cba-certification/
> 发布日期：2024-11-15

---

## 核心要点

- CNCF 与 Linux Foundation Education 宣布即将推出 **Certified Backstage Associate（CBA）** 认证，目前处于 beta 与正式版发布前的登记阶段。
- Backstage 由 Spotify 创建，**2020 年 9 月 8 日** 被 CNCF 接纳，**2022 年 3 月 15 日** 进入孵化阶段。
- 生态规模：全球 **3000+ 采用方**、**2000+ 贡献者**，截至 2024 年 10 月有 **270 多个**公开采用的组织，包括 CVS Health、Siemens、LinkedIn、REI、Vodafone、Lego。
- 考纲覆盖 **4 个领域**：Backstage 开发工作流、Backstage 基础设施、Backstage 软件目录、Backstage 定制化。
- Backstage 的七个核心能力里，**软件目录（Software Catalog）** 是根基——它解决的是「谁拥有什么、什么依赖什么」的可见性问题，而非界面美观问题。
- 认证由 Frontside 协作构建，Spotify、Rootly、Roadie、Red Hat、Adyen、IBM、Cognizant、SAS、John Deere、Airbus 等公司人员参与。

## 导读

这篇公告讲的是 Backstage 从一个 Spotify 内部工具成长为「内部开发者平台（IDP）事实标准」的过程，以及围绕它新设的 CBA 认证。文章的实质内容在两处：一是 Backstage 七个关键特性构成的平台能力清单，二是它对不同角色的价值差异——开发者要自助服务，工程经理要标准落地，平台工程师要扩展性。如果你正在规划或维护一个 IDP，这份清单可以直接当需求核对表用；如果你在考虑考 CBA，四个考纲领域说明了它考的是「把 Backstage 跑起来并改造成自己需要的样子」。

---

### 宣布 Backstage 的新 CNCF 认证

[Backstage](https://backstage.io/) 是一个用于构建开发者门户的开源框架，由 [Spotify](https://www.spotify.com/) 创建，旨在简化软件与数字产品的构建过程。Backstage 为微服务重新建立秩序，把基础设施工具、服务和文档统一起来，创造更好、更高效的开发者体验与环境，让开发者能更快、更自主地交付高质量代码。

Backstage 于 2020 年 9 月 8 日[被 CNCF 接纳](https://www.cncf.io/projects/backstage/)，2022 年 3 月 15 日进入孵化成熟度级别。Backstage 在全球拥有[超过 3000 家采用方和 2000 名贡献者](https://thenewstack.io/new-spotify-portal-for-backstage-eases-platform-engineering/#:~:text=the%20open%20source%20framework%20has,contributors)，其中包括 CVS Health、Siemens、LinkedIn、REI、Vodafone 和 Lego 等公司；截至 2024 年 10 月，Backstage 已有 270 多个[公开采用方](https://github.com/backstage/backstage/blob/master/ADOPTERS.md)。

CNCF CTO Chris Aniszczyk 表示：「Backstage 是领先的开源内部开发者门户（IDP），它简化了开发流程、提升了开发者效率、促进了更深度的协作，并增强了服务的可见性。通过活跃的插件生态与各类工具无缝集成，Backstage 让团队得以维持高标准并推动创新。」

> 💡 **译注**：Backstage 常被误解为「一个好看的门户网站」，但它真正的价值是**软件目录**（Software Catalog）——一份把服务、库、API、网站及其 owner、依赖关系、文档位置登记在一起的活清单。没有它，一个上千微服务的组织会陷入典型的「谁知道这个服务是谁维护的」困境；有了它，on-call 轮值、变更影响面分析、合规审计才有了可查询的依据。插件体系之所以重要，是因为它让目录里的每一条记录都能挂上实时信息（CI 状态、告警、SLO），而不只是一个静态条目。

**Backstage 作为平台开发的基石**

Backstage.io 提供了一个统一且可定制的界面，把组织内开发工具、服务与文档的管理集中到一处。作为开发者门户，它把开发者需要的一切汇集在一个地方，简化复杂工作流、降低认知负担、加速高质量软件的交付。Backstage 让平台团队能够构建内聚的内部生态，提升各项目的生产力、标准化程度与治理水平，因此成为希望在这些方面改进的组织的一块基石。

驱动平台开发的关键特性包括：

1. **集中式软件目录**：为所有内部服务、库、API、网站及其他软件组件提供全面的集中视图，确保透明性。这避免了重复劳动，也简化了归属关系与依赖关系的追踪。
2. **标准化服务模板**：让平台团队能够定义并强制执行创建新微服务或组件时的标准工作流。借助这些模板，开发者可以快速用标准化模板起一个新服务或项目。
3. **基于插件的架构**：让团队可以把 Backstage 与 CI/CD 工具、监控系统、云环境、Kubernetes 集群及其他 DevOps 基础设施集成，从而扩展其功能。
4. **开发者自助服务**：以自助模式赋能开发者，让他们能便捷获取基础设施、服务和内部工具等资源，加速开发周期并减少对平台团队的依赖。
5. **增强 DevOps 与 DevSecOps**：通过内置的监控、安全与合规工具自动化标准的执行，鼓励团队间协作，使其成为 DevOps 与 DevSecOps 工作流的关键组成部分。
6. **改善协作**：通过提供对其他团队在构建什么、服务之间如何互连的透明度与可见性，促进跨团队协作，打破信息孤岛、加强协调。
7. **技术文档生成**：内置对使用 Markdown 文件创建与维护技术文档的支持，确保文档保持最新且易于获取，提升整体开发效率。

**为什么开发者喜欢用 Backstage**

开发者喜欢 Backstage，是因为它提供了一个中心平台，用来以标准化方式管理项目、文档和构建软件组件的工具，从而简化软件开发，使其成为 DevOps 与平台工程中的重要工具。Backstage 在设计上以开发者为出发点，契合了当下「可定制、以开发者为中心、与各类工具和服务无缝集成」的趋势。

Backstage 的开发者自助服务功能改善了工具的可获取性、自动化了例行任务、减少了开发者对平台团队的依赖，从而加速开发周期。它基于插件的模块化设计使其成为开发者高效构建、测试与部署应用所需全部工具的枢纽，简化了工作流、提升了整体生产力。

Spotify 平台开发者体验负责人 Pia Nilsson 表示：「我们看到越来越多公司把 Backstage 开源框架选为它们的内部开发者门户。这个框架的可定制性、可扩展性与可伸缩性，使 Backstage 成为各种规模组织的首选 IDP——从金融、政府、医疗、制造业，到成长期公司、初创企业和其他数字原生企业。随着 Backstage 插件、特性和服务提供方生态持续增长，对 Backstage 专家的需求也在增长。借助 CNCF 的 Certified Backstage Associate 项目，企业现在有了识别并获取这类专业能力的途径，同时也能为不断壮大的 Backstage 社区回馈贡献。」

**Backstage 对组织中多个角色都有价值**

Backstage 的价值不止于开发者，它也让组织内的多种角色受益。对工程经理而言，它有助于在各团队间维持标准与最佳实践，让整个技术生态的管理更轻松——从迁移到测试认证。平台工程师则受益于 Backstage 的可扩展性与可伸缩性：既能通过插件无缝集成新工具与新服务，也能增强现有工具与服务。归根结底，对所有人来说，Backstage 提供了一致、统一的体验，把全部基础设施工具、资源、标准、归属关系、贡献者与管理员汇集到同一个内聚的平台中。

**宣布 Certified Backstage Associate（CBA）认证**

有了上述这些好处，Backstage 知识正成为平台开发的必备能力。认证将验证你在平台工程、服务目录管理与 DevOps 集成方面的专业度，让你在竞争平台工程师、DevOps 专家或站点可靠性工程师（SRE）等岗位时更具优势。

[云原生计算基金会](https://www.cncf.io/)与 [Linux Foundation](https://training.linuxfoundation.org/) Education 很高兴宣布即将推出 [**Certified Backstage Associate（CBA）**](https://training.linuxfoundation.org/certification/certified-backstage-associate-cba/) 认证。开发者、工程师及其他对该认证感兴趣的人，可以在[**这里**](https://training.linuxfoundation.org/certification/certified-backstage-associate-cba/)登记，以便在 beta 与正式发布时收到通知。

该认证覆盖的主要领域与能力如下：

- Backstage 开发工作流（Backstage Development Workflow）
- Backstage 基础设施（Backstage Infrastructure）
- Backstage 软件目录（Backstage Catalog）
- Backstage 定制化（Customizing Backstage）

CBA 认证由 Frontside 协作构建，并有来自 Spotify、Rootly、Roadie、Red Hat、Adaptavist、Anuclei、Agile Lab、Adyen、IBM、Cognizant、SAS、Roboautal Pte Ltd、John Deere 和 Airbus 的人员参与。

---

## 总结

- **认证状态**：CBA 尚未正式开放，处于登记通知阶段；考纲四个领域围绕「跑起来（基础设施）→ 用起来（工作流、目录）→ 改起来（定制化）」。
- **项目成熟度**：2020 年 9 月入 CNCF、2022 年 3 月入孵化、270 多个公开采用方，是判断其生态稳定性的实证。
- **真正的核心是软件目录**：七个特性里只有目录解决「可见性」这个根本问题，其余六项都建立在目录之上或与之联动。
- **角色差异**：开发者拿到的是自助服务，工程经理拿到的是标准落地，平台工程师拿到的是可扩展的集成点——同一套系统，收益视角不同。
- **容易踩的坑**：插件生态丰富意味着集成容易，但维护成本也会随插件数量线性上升；定制化程度越高，与上游版本的同步成本越高。
