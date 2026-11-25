# 用 Backstage 开启平台工程之旅

> 原文标题：Starting the Platform Engineering journey with Backstage
> 原文链接：https://www.cncf.io/blog/2023/12/07/starting-the-platform-engineering-journey-with-backstage/
> 发布日期：2023-12-07
> 原文作者：Vaibhav Gupta

---

## 核心要点

- **内部开发者门户解决的是「找不到东西」**：把散落在多个看板里的 API、文档、工具收进一个入口，直接压缩查找时间与出错概率。
- **Backstage 由 Spotify 开发、2020 年捐赠给 CNCF**，是当前最主流的开源内部开发者门户；Port、Kratix、Cortex 是它的商业替代或相邻方案。
- **五个关键组件**：Software Catalog（软件目录）、Software templates（模板）、CI/CD 集成、文档管理、分析指标。
- **一条 `npx @backstage/create-app@latest` 就能跑起来**：本地 `yarn dev` 起在 3000 端口，用 Node.js + Yarn 即可完成安装。
- **服务通过仓库里的 `config.yaml`（`backstage.io/v1alpha1` 的 `Component`）自助注册**，`dependsOn` 与 `providesApis` 决定了目录里依赖关系的可视化。
- **价值集中在三点**：统一的开发者体验、可扩展的插件生态、以及新人上手速度——不是自动帮你把平台建好。

## 导读

平台工程要从概念落到开发者每天打开的界面，内部开发者门户就是那个界面。这篇文章以 Backstage 为主线，先用四个理由说明门户为什么必要（可及性、文档、协作、加速开发），再拆解 Backstage 的软件目录、模板、CI/CD 集成、文档与分析五项能力，最后给出可复现的安装与注册流程：`npx` 建应用、`yarn dev` 起服务、在仓库里写一份 `config.yaml` 注册进目录。适合正要选型，或刚拿到 Backstage 却不知道从哪下手的人。

---

在不断扩张的平台工程版图里——平台工程从 DevOps 实践中演化而来，目标是给软件开发团队提供自助服务能力——内部开发者门户正在扮演越来越重要的角色。通过改善协作、提升可见性与控制力，内部开发者门户帮助组织快速、高效地交付高质量软件。

在市场上众多内部开发者门户中，最流行的工具之一是 Backstage。Backstage 的目标是显著提升开发者体验，为开发者提供一个发现和使用服务的中心位置。这篇文章会探讨它的关键特性与收益，说明它如何帮助开发过程。但首先，让我们简要理解什么是内部开发者门户，以及它为什么在软件行业中至关重要。

## 什么是内部开发者门户（IDP）？

内部开发者门户是一个网站或 Web 应用，为在公司平台之上构建应用的开发者提供信息与工具。[平台工程](https://www.infracloud.io/blogs/platform-engineering-101/)关注的是让开发者能够快速、高效地构建和部署软件。内部开发者门户是实现平台工程目标的关键工具。它们为开发者提供单一入口，用来访问所需的全部资源，包括 API、文档、工具和服务。

### 软件行业为什么需要内部开发者门户

开发团队在传统软件开发流程中通常会遇到种种挑战，例如文档缺失、要为了不同类别的需求在多个看板之间来回跳转等等，这让理解与落地技术变得困难。缺少中心化工具会带来混乱、拉长开发时间、提高出错概率。内部开发者门户把这一流程理顺，为文档、API 详情和工具提供集中位置。它们填补了开发者与技术之间的缝隙，减少摩擦、提升软件开发流程的整体效率。

内部开发者门户成为必需品，原因有几个：

- **简化可及性**：随着 API 和服务数量增长，开发者需要一个中心位置来聚合这些资源，让它们易于访问和检索。内部开发者门户充当一站式目的地，开发者可以在其中探索并挑选适合自己项目的工具。
- **有效的文档**：清晰简洁的文档对顺畅的 API 集成与产品开发非常重要。内部开发者门户承载完整的指南、教程与示例，帮助开发者理解每个 API 的功能、方法和最佳实践。
- **增强协作**：开发者常常在团队中工作或与他人协作，此时有效的沟通与知识共享很重要。内部开发者门户营造社区感，开发者可以在其中分享经验、寻求建议、协作解决难题。
- **加速开发**：把预构建的代码样例和 SDK 集成到内部开发者门户能加快开发流程。开发者可以利用这些样板资源为项目起步，节省宝贵的时间与精力。

市场上还有不少其他内部开发者门户，例如 Port、Kratix 和 Cortex。这些门户提供软件目录、文档管理、用户管理等多种功能。不过本文聚焦 Backstage——一个被 Spotify 和 Netflix 等公司使用的开源内部开发者门户平台。

## 什么是 Backstage？

[Backstage](https://github.com/backstage/backstage) 是 Spotify 开发的开源平台，随后于[2020 年捐赠给云原生计算基金会（CNCF）](https://backstage.io/blog/2020/09/23/backstage-cncf-sandbox/)。它的定位是「内部开发者门户」，通过提供一个统一、中心化的平台来管理软件开发生命周期的方方面面，从而理顺开发者体验。

### Backstage 的关键组件

Backstage 的一些关键组件如下：

#### Software Catalog（软件目录）

Software Catalog 是 Backstage 的基础特性之一。它充当集中式仓库，提供组织软件生态内所有服务、API 和组件的完整视图。目录中每个服务条目都包含关键信息，例如用途、负责人（owner）、文档、依赖关系和健康指标。

#### Software templates（软件模板）

Backstage 提供软件模板，用来加快新服务与新项目的创建过程。这些模板为不同类型的应用提供标准化的起点，从最开始就保证一致的最佳实践、编码约定与集成方式。这个特性不仅加速开发，也在项目之间强制了一致性，从而带来更高质量的代码库。

#### CI/CD 集成

持续集成与持续交付（CI/CD）是现代软件开发中的关键实践。Backstage 与 CI/CD 流水线无缝集成，让开发者可以直接从平台上触发构建、运行测试、部署代码。这种集成理顺了开发工作流、减少了人工干预，并提升了[交付软件更新](https://www.infracloud.io/progressive-delivery-consulting/)的速度与可靠性。

#### 文档管理

高效的文档管理对有效的软件开发至关重要。Backstage 提供工具来管理、版本化并发布与服务及 API 相关的文档。这确保开发者始终能访问到最新且相关的文档，减少困惑并促进准确的实现。

#### 分析与指标

理解服务的运行状况对维持健康的软件生态必不可少。Backstage 可以扩展以纳入与服务健康度、性能和使用情况相关的分析与指标。这些数据让团队能够做出有依据的决策、优化资源分配、主动处理问题。

### Backstage 的收益

使用 Backstage 的一些关键优势如下：

- **开源**：Backstage 是一个开源项目，这意味着它可以免费使用和修改。这让组织对内部开发者门户拥有更大的灵活性与控制力。
- **可扩展性**：得益于庞大的插件生态，Backstage 高度可扩展，可以轻松与组织已在使用的其他工具和服务集成。这有助于消除孤岛，创造更顺畅的开发者体验。
- **社区支持**：Backstage 拥有庞大活跃的用户与贡献者社区。这意味着网上有大量信息与支持可用。
- **增强协作**：通过提供中心化平台，Backstage 鼓励开发者、基础设施团队和其他利益相关者之间更好地协作。它把不同团队聚到一起，培养社区感与共同责任感。
- **提升开发者生产力**：Backstage 为各种工具和资源提供统一界面，从而简化开发者体验。开发者花在查找信息上的时间更少，写代码的时间更多，最终提升生产力。
- **一致的开发实践**：借助 Backstage，团队可以跨项目强制推行标准化的开发实践。这种一致性确保代码质量、安全与合规，带来更健壮可靠的软件。
- **高效入职**：让新成员上手可能很有挑战，但 Backstage 通过提供清晰易得的文档理顺了这件事。新人能快速掌握项目要点并开始有效贡献。

{{< figure src="/images/posts/cncf/629-starting-the-platform-engineering-journey-with-backstage/01-portal-model.svg"
    caption="门户的心智模型：开发者只面对一个入口，Backstage 用 Software Catalog 把服务、API、文档与流水线串起来，每个条目背后仍是仓库里的 YAML 元数据。" >}}

## 开始使用 Backstage

[Backstage 官方文档](https://backstage.io/)是上手 Backstage 的最佳资源。它全面、及时、易读。文档覆盖从安装配置 Backstage 到创建与管理软件组件的全部内容，也包含帮助你快速起步的教程与示例。

Backstage 可以作为独立应用安装并运行在本地或远程服务器上，你可以用其丰富的插件生态在其之上定制和构建门户，以满足开发团队的需求。下面我们会安装一个 Backstage 应用。

### Backstage 的安装步骤

#### 前置条件

在开始使用 Backstage 之前，我们先确认[必要的前置条件](https://backstage.io/docs/getting-started/#prerequisites)到位，以保证安装过程顺畅。以下是上手所需的工具清单：

- 类 Unix 操作系统（Linux、macOS、WSL）
- 配合 NVM 使用的 NodeJs
- Yarn
- Git
- 系统二进制工具，例如 curl 或 wget

#### 安装 Backstage 应用

我们用 [npx](https://www.npmjs.com/package/npx)——一个直接从 registry 运行 Node 可执行文件的工具——来安装 Backstage 独立应用。该工具随 Node.js 安装一起提供。下面的命令会安装 Backstage：

```
npx @backstage/create-app@latest
```

向导会询问应用名称，这个名称同时也会是目录名：

```
Need to install the following packages:
  @backstage/create-app@0.5.5
Ok to proceed? (y) y
? Enter a name for the app [required] backstage-blog
```

#### 运行 Backstage 应用

安装完成后，会创建一个以安装时选择的应用名命名的目录。进入该目录并启动 Backstage 应用。

```
cd backstage-blog 
yarn dev
```

Backstage 应用会在 3000 端口启动。在本地浏览器中打开 `http://localhost:3000` 即可访问 Backstage 应用。

（Backstage UI 运行在 localhost）

### Backstage 的 Software Catalog

Backstage 的 Software Catalog 围绕「与代码存放在一起的元数据 YAML 文件」这一概念构建，这些文件随后被采集并在 Backstage 中可视化。下面我们理解一下如何把服务导入目录，以及如何可视化它们之间的关系。

#### 创建 config.yaml

要把任何服务导入 Software Catalog，先在 GitHub 仓库的根目录创建一个 **config.yaml** 文件，内容如下：

```
apiVersion: backstage.io/v1alpha1
kind: Component
metadata:
  name: boutique-carts
  annotations:
    github.com/project-slug: infracloudio/backstage-msvc-app/src/cartservice     
spec:
  type: service
  lifecycle: production
  owner: user:guest
  dependsOn:
    - component:boutique-frontend
    - component:boutique-products
  providesApis:
    - boutique-carts-api
```

上面的 config.yaml 对应 **boutique-carts** 服务，其 GitHub 位置是 infracloudio/backstage-msvc-app/src/cartservice。**dependsOn** 与 **providesApi** 声明有助于可视化各个服务之间的关系。这里提到的所有组件都可以仿照 boutique-carts 服务创建。

> 💡 **译注**：这份 YAML 就是「catalog as code」的全部机制——目录里的节点不是有人在 UI 上手工录入的，而是从仓库里 `well-known` 位置或指定路径抓取的。好处是元数据跟着代码一起评审、一起回滚，owner 变更不会漏；代价是每个服务都得自己维护一份描述文件，一旦 YAML 里的 `dependsOn` 写错，你在图上看到的依赖关系就是错的。所以落地时通常要把这份文件纳入 PR 检查。

#### 把 config.yaml 导入 Software Catalog

1. 在浏览器中打开 Backstage UI，进入 **Home**，选择 **Create**。
2. 选择 **Register existing components**。
3. 填入该服务 config.yaml 文件的绝对路径。选择 **Analyze**，然后 **Import** 进目录。

#### 在 Software Catalog 中浏览服务

1. **Overview** 标签页下可用的选项
2. **CI/CD** 标签页会自动导入所导入仓库中的所有 GitHub Actions 工作流
3. **API** 与 **Dependencies** 可以在各自的标签页中可视化

总结一下，在上面的简短演示中，我们学会了如何把服务加入目录并可视化它们之间的关系。这有助于构建一个高效且对用户友好的目录。你可以探索 Backstage 的更多用例，以满足开发者的需求。

## 结论

总之，技术的演进以及对互联数字服务日益增长的需求，凸显了内部开发者门户的关键必要性。在这一图景中，Backstage 提供了一个全面的解决方案，不仅满足现代软件开发的需求，还带来大量优势。

Backstage 将简化的开发者体验与丰富的组件和工具结合在一起，这一独有的组合让它站到了内部开发者门户生态的最前沿。它用清晰的文档、API 与自助服务能力武装开发者，减少摩擦、加速创新。

随着组织在数字世界中持续适应与扩张，拥有一个强大且多才多艺的内部开发者门户如 Backstage 已不再是奢侈品，而是必需品。联系我们的[平台工程咨询](https://www.infracloud.io/platform-engineering-consulting/)团队，开启你的 Backstage 之旅，让你的开发团队更好地协作、高效地交付。

在探索平台工程？可以读读我们平台工程系列的其他博客：

- [DevOps to Platform Engineering: How We Got Here?](https://www.infracloud.io/blogs/devops-to-platform-engineering-how-we-got-here/)
- [Platform Engineering 101: Get Started with Platforms](https://www.infracloud.io/blogs/platform-engineering-101/)
- [Decoding Workload Specification for Effective Platform Engineering](https://www.infracloud.io/blogs/decoding-workload-specification-for-effective-platform-engineering/)
- [Mastering Platform Engineering with Kratix](https://www.infracloud.io/blogs/mastering-platform-engineering-with-kratix/)
- [How to Fail at Platform Engineering?](https://www.infracloud.io/blogs/how-to-fail-at-platform-engineering/)
- [Unlocking the Basics of Port](https://www.infracloud.io/blogs/unlocking-basics-of-port/)

正在建设平台？下载我们免费的 [Platform Engineering OSS Reference Architecture 电子书](https://www.infracloud.io/platform-engineering-reference-architecture-ebook/)！

另外，欢迎就这篇博文与我分享你的想法。在 [LinkedIn](https://www.linkedin.com/in/vaibhavgupta07/) 上与我联系。

---

## 总结

- **先有目录，才有门户**：Backstage 的起点是 Software Catalog，其余能力（模板、CI/CD 标签页、依赖图）都建立在「每个服务都有一份 YAML 描述」这个前提上。跳过目录直接装插件，门户会变成一个空壳。
- **元数据必须跟代码同仓**：`config.yaml` 放在服务仓库里而不是平台仓库里，意味着 owner、依赖、API 的变化会随代码一起被评审，不会在平台侧悄悄腐烂。
- **模板是标准化的抓手**：Software templates 的价值不在省几行脚手架，而在让新服务从第一行代码就带上既定的 CI、目录描述与约定。
- **能快速跑起来不等于能直接用**：`npx` + `yarn dev` 十分钟就能看到 UI，但真正的工作量在插件选型、catalog 治理和把 CI/CD 接上——这是「demo 与生产」之间最容易低估的距离。
- **适用边界**：Backstage 面向的是服务数量多、团队多、平台已具备相当自动化能力的组织；如果只有几个服务，靠一个 README 加几条流水线就够，门户反而增加维护面。
