# Internal Developer Platform 的 7 个核心组件

> 原文标题：7 core components of an Internal Developer Platform
> 原文链接：https://www.cncf.io/blog/2023/04/28/7-core-components-of-an-internal-developer-platform/
> 发布日期：2023-04-28
> 原文作者：Mia-Platform 团队

---

## 核心要点

- 作者认为，一个 Internal Developer Platform（IDP）在多数场景下不可或缺的是 7 类能力：流水线、制品仓库、运行时、API 网关/服务代理、监控、FinOps 与可持续性、数据管理。
- 这 7 个组件既不是 IDP 能力的全集，排序也不代表重要性——作者是按文章篇幅而非优先级选的。
- 平台的价值在于收敛入口：7 类组件单独使用时每一样都需要专门知识，手工串联耗时且易错，IDP 用一个入口把整个软件生命周期管起来。
- 结论性建议是**模块化建设**：新工具几乎每天出现，平台必须能低成本地接入新服务与新能力，而不是一次性把架构焊死。
- 每个组件都给出了对应的开源/商业工具实例，例如流水线用 GitHub Actions/Jenkins、运行时用 Kubernetes/Cilium/Falco、监控用 Prometheus/Grafana、可持续性用 kube-green。

## 导读

这是一篇「清单式」的经验总结，作者来自 Mia-Platform，回答的是一个很实际的问题：Internal Developer Platform 到底应该包含什么。文章逐个拆开 7 个组件，每个都先讲它要解决的真实问题（为什么需要），再给出市面上常见的工具名（用什么）。读完之后，你可以拿这张清单去对照自己公司已有的能力，找出缺口；也可以反过来判断，自己正在搭的「平台」是不是漏掉了某一段。文章末尾的结论比清单本身更重要：平台要按模块化的思路建，因为工具的变化速度远快于平台的重构周期。

---

软件开发的世界一直在快速变化。每天都有新技术涌现，用来解决那些拖慢 IT 部门日常工作的痛点。创新本身是好事，它让工作变简单；但与此同时，需要开发者去管理的新工具和新服务也在不断增殖，于是开发与发布软件所需的认知负担反而上升了。[**Internal Developer Platform**](https://blog.mia-platform.eu/en/the-internal-developer-platform-revolution)（IDP）正是为了解决这个问题——它**通过提供单一的访问与交互入口，来简化工具和服务的使用**。熟悉 [Platform Engineering](https://blog.mia-platform.eu/en/platform-engineering-101-all-you-need-to-know-to-get-started) 话题的人应该听过这个说法，但 IDP 究竟编排了哪些工具，往往并不清楚。

本文想回答这个问题，用的是 Mia-Platform 这些年积累的经验。我们希望能为已经在做 Platform Engineering 的团队提供一个可对照的参照物。文章会梳理**我们认为 IDP 中不可或缺的 7 个组件**，每一个都会先说明它背后的真实问题，再说明这个组件如何回应这个问题。

## IDP 的 7 个组件

不过在开始之前，先做几点简要说明。第一，这 7 个组件并不覆盖 IDP 能提供的全部能力，我们列举的顺序也不一定代表它们的重要性。第二，出于文章篇幅的考虑，我们只挑了 7 个，而不是说这 7 个在每个 IDP 里都最重要。这 7 个组件的选择未必适用于所有情况，某些组织（比如面向特定业务或特定组织结构）可能需要别的组件更合适。

不过从我们的经验看，这 7 个组件在大多数场景下都被证明是关键的。

{{< figure src="/images/posts/cncf/390-7-core-components-of-an-internal-developer-platform/01-seven-components.svg"
    caption="7 个核心组件大致沿着软件生命周期排列：从代码流水线，到制品、运行时、对外网关，再到监控与成本/数据治理。箭头只表示常见的先后关系，并非严格的数据流。" >}}

### Pipelines（流水线）

既然谈的是软件开发，注意力首先应指向代码。代码版本化如今已是事实标准，可以当作前提；接下来的问题是**流水线管理**。代码写完之后，**开发者需要自动化地校验代码本身，并尽可能自动化它的发布**。流水线首先满足的就是这个需求。

流水线管理的工具不少，仅列举使用最广的几款：Azure Pipeline、GitHub Actions、GitLab CI Runner、Jenkins。

### Artifact Repository（制品仓库）

另一个重要问题是**制品管理**。手边随时有已编译、已容器化、开箱即用且带版本号的镜像，**对治理和安全都很重要**，出故障时也能快速回滚。

用于容器制品版本化与保存的工具，例如 containerd、CRI-O、Docker Engine、Dragonfly、Harbor、Nexus。

### Runtime（运行时）

再往软件生命周期的下游走——这里先不展开 Continuous Deployment 这类非常重要的主题——就来到它的核心，也就是运行时阶段。本文把**运行时阶段**当作一个整体来看，因此安全、权限管理、网络等等都包含在内。

因为范围很广，运行时阶段的工具数量也很多，每个工具负责其中一个侧面。**容器化应用的编排绕不开 [Kubernetes](https://resources.mia-platform.eu/white-paper-kubernetes-101-the-guide-to-the-operating-system-of-the-future)**，它现在可以算是事实标准。它的自动扩缩容、自愈和负载均衡能力（更不用说还有许多其他能力）让 Kubernetes 成为扩展运行时的最佳工具之一。

**在安全方面，值得一提的工具是 [Rönd](https://rond-authz.io/)**，这是 Mia-Platform 开发并维护的开源项目。Rönd 是一个容器 sidecar，通过简单的安全策略来保护 API；它还允许用 [RBAC/ABAC](https://blog.mia-platform.eu/en/how-why-adopted-role-based-access-control-rbac) 的方式创建和管理角色与权限。

除了这两个工具，网络方面还可以提 Cilium，安全方面可以提 Falco。

### API Gateway / Service Proxy（API 网关 / 服务代理）

另一个必不可少的组件，是保证产品和服务**能与外部世界通信的 API Gateway**。视产品类型和使用方式而定，我们也把出于类似目的实现的 Service Proxy 归入这一类。

想深入了解这个主题，可以看这个[视频](https://blog.mia-platform.eu/en/fantastic-api-gateways-and-where-to-find-them-watch-the-video)。Service Proxy 与 API Gateway 类别中比较常用的工具包括 Gloo Edge、Emissary Ingress、Envoy、NGINX 和 Traefik。

### Monitoring（监控）

软件生命周期中最重要的方面之一，与**监控和日志追踪**相关。监控之所以关键，是因为只有知道系统的状态，才能提前采取行动去**解决问题、保证服务连续性**。通过采集指标、在专用看板上展示、并触发告警，监控工具帮助研发团队发现并解决严重问题。在[微服务](https://blog.mia-platform.eu/en/microservices-the-architectural-style-for-modern-applications)和分布式应用的语境下，日志采集可能很复杂，但仍然是项目成功的关键一环。

在保证软件[可观测性](https://glossary.cncf.io/observability/)方面最常用的工具包括 Elasticsearch、Fluentd、Grafana、Kibana 和 Prometheus。

### FinOps 与可持续性

超出狭义开发范畴之外，还有两个非常重要且紧密相关的主题：FinOps 和可持续性。[FinOps](https://blog.mia-platform.eu/en/finops-what-it-is-why-it-is-necessary-to-manage-cloud-costs) 这门实践兴起的主要动因，是**从财务视角管理云相关的运营**。控制并优化云成本，同时也带来可持续性上的收益。

[可持续性](https://blog.mia-platform.eu/en/cloud-sustainability-path-to-green-software)首先是环境层面的，但不限于环境，它不应只是其他优化活动顺带产生的副产品，而应被视为一个要主动达成的目标。这个问题越来越重要，按 [Thoughtworks](https://www.thoughtworks.com/radar/techniques?blipid=202210030) 的说法，**能效正在成为一项真正的架构约束**。Platform Engineering 可以帮助软件变得更可持续，Mia-Platform 的 Developer Advocate Michel Murabito 在[这篇文章](https://devops.com/how-platform-engineering-makes-software-sustainable/)里做了说明。

这一类里最相关的工具之一是 [kube-green](https://kube-green.dev/)，这是 Mia-Platform 高级技术负责人 Davide Bianchi 开发的开源项目。**kube-green 按预定计划自动关停部分闲置资源，从而显著降低能耗**，同时也带来可观的成本节省。

### Data Management（数据管理）

最后但同样重要的一点是**数据管理**，因为应用需要数据才能运行。**数据存储需要数据库**：视应用类型不同，数据库可以是关系型的，也可以是文档型的（SQL 与 NoSQL）。关系型数据库的例子有 MySQL、Oracle、PostgreSQL，而最流行的 NoSQL 数据库之一是 MongoDB。

但数据管理不止于数据库。数据可以先从它所在的各个系统中采集出来，再实时提供出去——这个任务由**数据流系统**承担，例如 Confluent 或 Kafka。

最后，还有一点很重要：按数据的[温度](https://blog.mia-platform.eu/en/data-temperature-and-bucket-storage-optimizing-data-storage-costs)（也就是被使用的频率）区别对待。这样就能借助 **storage bucket**（如 Amazon S3、Oracle Object Storage）的存储能力来优化成本。

## 为了更好的开发者体验而建 IDP

上面列举的组件对应用软件开发来说是基础性的，而正如前文所说，每一个都需要理解和管理许多不同的服务。**独立完成各个环节、手工把所有组件连起来，既耗时又困难，还容易出错**。

正因如此，Internal Developer Platform 才出现并迅速扩散。借助 IDP，**开发者只有一个访问入口，也就是平台本身，由平台负责管理整个软件生命周期，从而简化和加速他们的工作**。使用 IDP 后，[开发者体验](https://blog.mia-platform.eu/en/how-a-frictionless-developer-experience-improves-software-development)会显著改善：**交付的软件质量更高，生产力也大幅提升，因为开发者可以专注于代码和新功能**。至于次要活动，也就是与开发工具管理相关的那部分工作，会被平台自动化和简化，从而减轻开发者的认知负担。

> 💡 **译注**：为什么「一个入口」比「一套更好的工具」更重要？因为前文列出的 7 个组件各自都是成熟品类，工具本身并不缺；真正消耗团队的是**组件之间的衔接**——镜像推到哪里、部署用哪套凭据、告警发到哪个频道、成本算到哪个团队。这些知识散落在各工具里，每人每次都要重新拼一遍，这就是「认知负担」的实际来源。IDP 的价值不在替换工具，而在把跨工具的胶水固化下来，让开发者只需要描述「我要什么」，而不是「我要依次操作哪 7 个系统」。

## 结论

本文梳理了应用软件开发中的一部分组件。基于我们在 Mia-Platform 的经验，这些组件对大多数 IDP 都是关键的，但它们肯定不覆盖平台能提供的全部能力。此外，考虑到几乎每天都有新工具出现，用来简化开发或扩展功能，**平台必须以模块化的视角来构建，这样才能方便地接入新的服务和能力**。

下载我们的免费白皮书，了解如何把公司演进为一家[平台型公司](https://resources.mia-platform.eu/en/white-paper-why-and-how-to-evolve-into-a-platform-company)。

---

## 总结

- **7 个组件对应 7 类真实痛点**：代码要自动校验与发布、制品要可回滚、运行时要有编排与安全、对外要有统一入口、系统状态要可见、云账单要可控、数据要能存能流。
- **清单的用法是对照表，不是标准答案**。作者明确说了排序不代表重要性、也未覆盖 IDP 的全部能力；不同组织可能需要替换其中几项。
- **平台的核心价值是「一个入口」**：不是把 7 个工具换成 1 个工具，而是让开发者不必分别理解这 7 个工具的运维细节。
- **模块化是硬约束**：工具生态变化太快，平台的架构必须允许「加一个组件」而不是「重构一次平台」。
- **容易忽略的两项**：FinOps/可持续性和数据管理经常被当成「基础设施团队的事」，但它们同样决定开发者能否自助完成一次完整的交付。
