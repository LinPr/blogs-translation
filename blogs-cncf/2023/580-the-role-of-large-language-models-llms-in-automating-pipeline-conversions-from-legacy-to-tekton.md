# 大语言模型（LLM）如何让遗留流水线自动转换为 Tekton

> 原文标题：The role of Large Language Models (LLMs) in automating pipeline conversions from legacy to Tekton
> 原文链接：https://www.cncf.io/blog/2023/10/31/the-role-of-large-language-models-llms-in-automating-pipeline-conversions-from-legacy-to-tekton/
> 发布日期：2023-10-31

---

## 核心要点

- 遗留 CI/CD 平台的八大痛点（资源消耗、配置复杂、插件兼容、规模化、成本、定制难、UI 复杂、原生集成不足）最终收敛为同一个问题：大规模下的流水线管理复杂度。
- Tekton 是 Google 开源的 Kubernetes 原生 CI/CD 框架，现为已毕业的 CDF 项目；其 task/pipeline 可复用、开源且经社区审核，可规避厂商锁定。
- 作者的方案不靠微调模型，而是靠 Prompt Engineering + 聊天上下文 + 角色设定 + 真实样本流水线，把 Jenkins / GitLab / Azure 的 YAML 转成 Tekton YAML。
- 转换能力的来源是「上下文映射」：为真实案例维护示例与最优提示模板的对应关系，让模型的输出稳定落在目标格式上。
- Prompt Engineering 被拆成六步可迭代流程：定义目标 → 起草提示 → 测试 → 分析响应 → 精炼提示 → 循环迭代。

## 导读

企业想从 Jenkins、GitLab、Azure DevOps 迁到 Tekton，最大的阻力往往不是 Tekton 本身，而是成千上万份存量 YAML 的重写工作量。这篇文章给出的思路是：不训练模型，而是用提示工程把「平台到平台的语法转换」变成一次带上下文的文本生成任务。作者先梳理遗留平台的共性局限，再解释 Tekton 的 Kubernetes 原生优势，最后落到一套「上下文 + 角色 + 示例 + 迭代提示」的工作流。读完你能拿到一个可操作的迁移加速思路，也能看清它的边界——它降低的是转写成本，不是验证成本。

---

## 新技术迁移中的挑战

今天市场上的技术进步层出不穷，但主要障碍在于从现有技术/框架切换到新框架的过程过于繁琐。团队和组织正是因此落在了技术曲线的后面。在 DevOps 领域，CI/CD Pipeline 是 DevOps 的骨干，你如何使用它们，很大程度上决定了你的 DevOps 效率。

CI/CD Pipeline 也像过去其他重要技术和框架一样经历了多次演进；其中最新的方向是让它们可复用，以求标准化 CI/CD。但这里同样存在若干缺点：

1. Pipeline 并非终端用户企业专有，而是属于那些并非开源的 DevOps 平台
2. 迁移到这些平台和 Pipeline 是一项巨大的工程
3. 它们可能并不像描述的那样高效

说到新技术，多数人可能已经熟悉[用于 CI/CD Pipeline 的 Tekton](https://www.ozone.one/what-is-tekton-a-kubernetes-native-solution-to-pipeline-challenges/)：它是 Google 的开源框架，如今是已毕业的 CDF 项目。它重新定义了 Pipeline 的构建方式（通过可复用的 task），这些 task 是开源且经社区审核的。它们支持 Pipeline 的编写，企业可以在与 Tekton 兼容的平台上复用它们，从而避免厂商锁定。

这在很大程度上缓解了第一个挑战——Pipeline 的所有权与迁移问题；但同一个问题依然困扰着 DevOps 团队：如何从现有的遗留技术/框架，过渡到像 Tekton 这样能力更强的新框架。

***不过，假如有一种办法能无痛地、无缝地把你的遗留 Pipeline 自动转换为最前沿、可复用的 Tekton Pipeline 呢？这正是本文想要探索的——把现有 Pipeline 的 YAML 脚本自动转换为 Tekton YAML 脚本。***

我们在这个用例中考虑三个最流行的 CI/CD 平台：Jenkins、GitLab 和 Azure DevOps。在进入本文后半部分详述的方案之前，先看看 Jenkins、GitLab 和 Azure Pipelines 的局限，以及为什么应该转换：

> 💡 **译注**：Tekton 属于 CDF（Continuous Delivery Foundation）而不是 CNCF，这一点常被混淆。CDF 与 CNCF 同属 Linux Foundation 旗下，专管持续交付领域，Tekton、Jenkins、Jenkins X、Spinnaker、Argo 等都在其项目中。区分这两个基金会并不只是分类癖好——它决定了项目的治理方式、毕业标准与生态边界，也解释了为什么本文讨论的迁移是「跨基金会」的：源端 Jenkins 和目标端 Tekton 都在 CDF 之下，迁移路径上的社区支持是一致的。

## Jenkins、Azure 与 GitLab 流水线的常见局限

**资源消耗大**：遗留流水线可能非常消耗资源，对大型组织或大型项目尤其如此。管理服务器资源、优化配置、确保足够的硬件都是挑战。

**配置复杂**：安装和配置 Jenkins、GitLab 和 Azure DevOps 可能很复杂，尤其是自托管实例。这种复杂度可能需要有经验的管理员和大量时间投入。

**插件与集成兼容性**：这三个平台都可能在某些插件或集成上遇到兼容性问题。

**扩展困难**：组织扩展时，尤其面对多个微服务时，必须从「逐个定制」转向「基于模板」的方式。做不到这一点，Pipeline 数量就会混乱增长，侵蚀标准与组织流程。

**成本**：虽然 Jenkins 和 GitLab 都提供免费开源版本，但某些高级功能可能只在更高价位的付费方案中提供。规模化时这会带来成本考量。

**定制复杂**：在这些平台上定制工作流、集成自定义脚本可能很复杂，需要高级脚本知识。

**用户界面复杂**：尽管它们的功能界面很丰富，新用户在其中导航、找到特定设置或选项时有时会不知所措。

**原生集成与插件有限**：Jenkins、GitLab 和 Azure 的原生集成可能无法覆盖团队所需的全部工具与服务。可能需要额外的集成工作或第三方工具来弥补开发工作流中的缺口。

从上述局限可以看出，很多问题是共通的，包括扩展性挑战、资源消耗大、集成受限等。所有挑战最终都归结为同一个共同点：***大规模下的流水线管理复杂度。***

这正是像 Tekton 这样的框架能一次性应对所有挑战的地方——只需[简化流水线管理](https://www.ozone.one/cicd-pipelines-evolution-with-time/)：它的 Pipeline 是 K8s 原生的、可复用的、开源的，task 经社区审核。

## Tekton Pipelines：用 Kubernetes 原生自动化推进 CI/CD

Tekton 是一个开源项目，正迅速成为 CI/CD Pipeline 领域的游戏规则改变者。它的 Kubernetes 原生设计是一大亮点，能与 Kubernetes 集群无缝集成，从而利用其可扩展性与资源效率。

***此外，Tekton 的云原生根基确保它能在轻量、短命的容器中执行 task，优化资源利用率。把 CI/CD Pipeline 以代码方式声明，再配合 GitOps 实践，能提升自动化程度与可复现性。***

### Tekton Pipelines 有何不同？

**Kubernetes 原生自动化**：Tekton Pipeline 与 Kubernetes 深度集成，使用 Custom Resource 与 Operator 来定义和执行 CI/CD 工作流。

**声明式与模块化**：这些 Pipeline 用 YAML manifest 声明式定义，便于版本控制、协作与代码评审。task 与 pipeline 的模块化设计让团队可以构建可复用的组件，用于构建、测试和部署应用。

**容器化与隔离**：Tekton Pipeline 中的每个 task 都在专属容器中运行，保证构建与部署环境的隔离性和可复现性。

**事件驱动架构**：Tekton Pipeline 可以由各种事件触发，例如代码提交、pull request 或外部事件，从而提供响应式、事件驱动的 CI/CD 流程。

**可扩展性与效率**：Tekton Pipeline 利用 Kubernetes 固有的可扩展能力，让 task 能在一组动态的工作节点上高效执行。

**可见性与可观测性**：它们提供内置的监控与日志，让团队能洞察流水线执行、跟踪进度并诊断问题。

**集成与可扩展能力**：Tekton Pipeline 可以通过自定义 task 与集成轻松扩展，让团队能连接各种工具、服务和云平台。

**云原生最佳实践**：采用 Tekton Pipeline，组织就与云原生最佳实践对齐，推动使用 Kubernetes 与容器化来实现精简的应用交付。

## 为什么要从 Jenkins、GitLab 和 Azure Pipelines 迁移到 Tekton Pipelines？

***从 Jenkins、GitLab 或 Azure Pipelines 迁移到 Tekton Pipelines 可以是一个战略性选择，对深度依赖 Kubernetes 与云原生方法论的组织尤其如此。***

**优化以 Kubernetes 为中心的工作流**：与 Kubernetes 紧密集成的项目可能会发现 Tekton Pipeline 更契合自己的生态。

**加速云原生 DevOps**：适合希望采用云原生方法、利用 Kubernetes 基础设施的组织。

**性能与扩展性**：Tekton Pipeline 运行在可按需动态创建和销毁的集群上，把资源优化提升到新的水平。

**云原生最佳实践**：容器化、声明式配置、基础设施即代码等最佳实践，因其 Kubernetes 原生设计而天然契合。

## 大规模自动化流水线转换的拟议工作流

这个工作流的总目标是借助大语言模型（LLM）促成顺畅的转换过程，而不深陷微调的复杂性——转而利用 Prompt Engineering 的好处。方案的核心是使用聊天上下文，并策略性地为 LLM 设定角色以建立上下文。与此同时，用样本流水线来训练和调优模型，让它知道对于任意给定流水线，各平台的 YAML 分别长什么样。

***针对「生成贴合上下文的流水线 YAML」和「把 Jenkins / GitLab 流水线转换为 Tekton 流水线」这两个用例定制的提示与指令，是这套工作流得以成立的原因。我们维护一份上下文，以及真实案例与最合适提示设计之间的上下文映射，从而产出最准确的回答。*** 在这个语境下，用户的角色为结果增加权重，并进一步精炼收到的回答。

不过在深入细节与示例之前，先为「生成式 AI 究竟意味着什么」以及它在我们的用例中的位置打个底：

## 用生成式 AI 与 LLM 自动化 YAML 脚本转换

像 LLM 这样的生成式 AI 会创造文本之类的内容，其能力来自大型数据集中的模式。拥有数十亿参数的大语言模型（LLM）通过理解语言结构，擅长生成接近人类水平的文本。它们应用广泛，包括自然语言理解、摘要、翻译和内容生成，承诺带来自动化以及与 AI 的自然交互。

下图示意这条转换链路：

{{< figure src="/images/posts/cncf/580-the-role-of-large-language-models-llms-in-automating-pipeline-conversions-from-legacy-to-tekton/01-conversion-flow.svg"
    caption="遗留流水线 YAML 经「上下文 + 角色 + 提示模板」注入后由 LLM 生成 Tekton YAML，再经人工评审补回上下文库。" >}}

### 让模型适配真实用例

微调（fine-tuning）与提示工程（prompt engineering）是训练 GPT-3、BERT 等大语言模型时两种常用方法。这些方法帮助把预训练模型适配到特定任务，或产出与上下文相关的回答。两者都扮演着关键角色：微调帮助模型理解复杂用例，提示工程则提供详细需求，从模型身上榨出最佳结果。

### 为什么选 Prompt Engineering

在精度、控制力与对 AI 模型行为的定制化至关重要的特定用例中，提示工程显得格外有优势。这种方法让开发者和用户能精心设计输入提示，有效引导 AI 模型产出与上下文相关、符合期望的回答。

提示工程既是一种 AI 工程技巧——用特定提示和推荐输出来精炼大语言模型（LLM），也是「精炼对各类生成式 AI 服务的输入以生成文本或图像」这一过程的统称。

> 💡 **译注**：为什么要选提示工程而不是微调？因为 CI/CD 转换的约束几乎全是「本次特有」的：目标集群的镜像仓库地址、凭据的 secret 名、Tekton 版本对应的 API 字段、团队对 task 粒度的偏好。微调只能把「YAML 长什么样」的格式规律烧进权重，无法在每次调用时注入这些变量；而提示工程把格式规律交给预训练知识、把变量放在调用时注入，既不需要标注数据集，也不需要训练成本。代价是它对提示质量极度敏感——这也是后文强调「维护上下文映射」的原因。

针对我们用例的提示工程流程包括：

1. **定义目标**：AI 提示工程流程的第一步是设定清晰的目标。
2. **起草初始提示**：目标明确后，起草初始提示。它可以是一个问题、一条命令，甚至一个场景，取决于目标。
3. **测试提示**：把初始提示输入语言模型，并分析响应。
4. **分析响应**
5. **精炼提示**：根据测试与分析得到的洞察修订提示。这可能包括让它更具体、补充更多上下文，或改变措辞。
6. **迭代该流程**：重复测试、分析、精炼这几步，直到我们确信提示能稳定引导模型产出期望的回答。

最后，下面是来自 Jenkins、GitLab 和 Azure DevOps 的典型 YAML 示例，以及同一份 YAML 转换为 Tekton YAML 后的样子。这对团队最终从现有流水线跃迁到最前沿的可复用流水线框架大有帮助：

- *Jenkins YAML*
- *GitLab YAML*
- *Azure YAML*
- *Converted Tekton YAML*

---

## 总结

- 遗留平台的痛点清单看着很长，但根因只有一个：规模化之后，流水线的复制与定制变成手工劳动，标准和流程随之失控。Tekton 的 task 复用模型正对着这一点。
- 迁移的真正成本在存量资产，不在目标平台。本文的价值主张是把这个成本从「人工重写」压到「生成 + 评审」，而生成部分的输入是上下文，不是训练数据。
- 选择 Prompt Engineering 而非微调是一个务实的工程折中：不需要数据集与训练流水线，能快速迭代，并且每次调用都能带入本次特有的参数。
- 这套方法的隐含前提是「有人能判断输出对不对」。LLM 生成的 Tekton YAML 语法可能合法、语义却错位——task 顺序、workspace 挂载、凭据引用这几处尤其容易出错，评审环节不能省。
- 上下文映射库是这套方案真正的资产：示例与提示模板的对应关系越准确，输出越稳定；反之，提示的漂移会直接体现在产物上。
- 一句话概括：LLM 在这里做的不是「理解你的流水线」，而是「按给定格式重写文本」——把它当成一个高速但需要复核的转写器，预期就对了。
