# 为什么应该把 Terraform 拆成多个 stack

> 原文标题：Why you should break down your Terraform into stacks
> 原文链接：https://www.cncf.io/blog/2023/12/18/why-you-should-break-down-your-terraform-into-stacks/
> 发布日期：2023-12-18
> 原文作者：Tim Davis

---

## 核心要点

- **模块（module）解决不了「入口在哪」的问题**：module 是可复用、可版本化的代码单元，但总得有人调用它——那个运行 `terraform apply` 的根模块目录，本文称为 stack。
- **大 state 的核心代价是反馈变慢**：`plan` / `apply` / `refresh` 的耗时随 state 中资源数增长，API rate limit 还会放大这个问题，最终团队转向 ClickOps 修生产问题。
- **协作冲突、plan 噪音、爆炸半径（blast radius）三者互相加剧**：一次 apply 覆盖所有资源，权限只能给得很宽，违反最小权限原则。
- **衡量标准很朴素**：执行 `terraform plan` 的时间不应明显长于在代码里做出这次改动的时间。
- **拆分的目标不是变小，而是在保持系统完整性的前提下变小**：把代码切成可管理的组件，同时不牺牲可靠性与依赖关系。

## 导读

当所有基础设施都塞在一两个大 state 里，Terraform 就从「基础设施即代码」退化成了「基础设施即等待」：plan 慢、冲突多、plan 输出长到没人读、CI 的权限宽到能改一切。这篇文章是 Terramate 系列的第一篇，先不急着给方案，而是把大 state 项目的四类代价——慢、协作受限、危险、复杂——逐条拆开讲清楚。读完你会知道自己的项目是否已经踩进这个坑，以及该用什么指标判断。

---

## 引言

本文介绍 Terramate 致力于解决的最常见的 Terraform 问题之一：如何在保持系统完整性与可靠性的同时，把代码分解成更易管理的组件。

我们这里不讨论 Terraform 模块。虽然模块确实让我们可以把代码拆成可复用、可版本化、可独立维护的单元，但模块总得从某处被调用：Terraform 的「根模块」——也就是你运行 `terraform apply` 的那个目录，本文中我们称之为 [stack](https://terramate.io/docs/cli/about-stacks)。

## 关于大 state 的 Terraform 项目

Terraform state 是 Terraform 架构中的关键组件。它是一个 JSON 文件，保存着 Terraform 所知道的当前基础设施状态。state 文件包含你的 Terraform 配置中的资源与云提供商中真实资源之间的映射。它让 Terraform 能够跟踪自己管理的基础设施，从而检测期望状态（你代码中定义的状态）与基础设施实际状态之间的漂移（drift）。

关于 Terraform state 的几个事实：

1. **同步**：state 帮助 Terraform 把基础设施与配置同步，确保真实资源与代码中定义的期望状态一致。
2. **依赖解析**：state 文件包含资源之间的依赖信息，Terraform 用它来决定创建、更新或删除资源的顺序。
3. **输出值**：Terraform state 也保存输出值（output），可以查询这些值来提取基础设施信息，例如 IP 地址或 DNS 名称。
4. **资源映射**：state 把代码中的资源映射到云提供商中对应的真实资源。

当我们把全部基础设施都放在单个、或多个巨大的 Terraform state 文件中管理时，我们就认为这个 Terraform 项目是 **大 state（large-state）** 的。

下图对比了两种组织方式的差异：

{{< figure src="/images/posts/cncf/642-why-you-should-break-down-your-terraform-into-stacks/01-large-state-vs-stacks.svg"
    caption="大 state 与 stack 化拆分：前者一次 plan/apply 覆盖全部资源、权限只能给到很宽；后者按边界切成多个小 state，每次变更只触及其中一个。" >}}

## 大 state 项目的缺点

### 执行缓慢

大 state 文件加载和处理都很耗时，这会拖慢 `plan`、`apply` 和 `refresh` 等 Terraform 操作。state 文件里的资源越多，刷新 state 和执行计算所需的时间就越长。API rate limit 会让问题进一步恶化，如果处理不当，有时会把事情搞得很糟。

开发速度依赖于短反馈回路——让开发者能立刻看到改动的效果，而这在大 state 项目中是不可能的。此外，多数团队还有严格的 SLA，通过代码「正确地」修复问题的速度太慢，意味着他们会退而用「ClickOps」去解决生产问题，而这些改动可能永远不会回流到代码库。一条好的经验法则是：执行 `terraform plan` 的时间，绝不应该显著长于在代码中做出这次改动的时间。

### 协作受限

在大 state 项目中，多个团队成员同时工作会很困难，因为他们可能遇到冲突和 state 锁问题。变更更难隔离，容易对基础设施的其他部分造成非预期影响。执行缓慢的问题往往还会叠加——开发者必须等其他 apply 结束，时间就这样被浪费。大 state 项目的另一个常见问题是：开发者跑了一次 plan，发现自己没有改动的某些资源却有计划中的变更，于是开始一串令人沮丧且耗时的讨论，试图找出是谁改了什么、以及继续 apply 是否安全。

### 危险

大 state 项目之所以危险，原因有很多。其一，即使是微不足道的改动，`plan` 的输出也常常大到无法阅读。「抖动」的资源（那些计划中的变更可以安全忽略，通常是 provider 的 bug 导致）会进一步增加噪音。如果开发者没有仔细读 plan，只是相信自己在代码里做的改动是对的，那么生产环境就可能发生危险且不想要的变更。更糟的是，大 state 项目无法做职责分离，也无法落实[最小权限原则](https://en.wikipedia.org/wiki/Principle_of_least_privilege)。一旦某人被允许批准 PR 并执行 apply，他就有可能改动自己几乎不了解、而且可能由其他团队开发者维护的东西。同样，CI/CD 运行所需的权限在大 state 项目里必然非常宽泛，因为它需要能修改几乎任何东西。最后，state 越大，爆炸半径（blast radius）越大。错误的变更可能是灾难性的，而 state 损坏或冲突也更难解决。

### 复杂

随着资源数量和依赖关系增长，大 state 项目会变得复杂且难以管理。这种复杂度会让人难以理解整体基础设施，并导致错误。

### 测试与调试困难

由于资源的庞大规模和相互关联，在大 state 项目中进行测试和调试会更加困难。

## 结论

所以你看，把一个大部署塞进单个 state 文件会带来很多劣势和挑战。请期待下一篇，我们会帮你缓解这些问题。另外，如果你喜欢这篇文章、并对类似内容感兴趣，欢迎在 [X（原 Twitter）](https://twitter.com/terramateio) 上关注我们，并加入我们的 [Discord](http://terramate.io/discord) 频道。

> 💡 **译注**：为什么 state 大小会直接变成「安全问题」？因为 Terraform 的权限边界是**按 state 划的**：CI 用的凭据要能覆盖这个 state 里的所有资源，apply 的影响范围也等于整个 state。所以 state 规模其实同时决定了三件事——执行耗时、CI 凭据的权限宽度、以及一次误操作的最大损失。把 state 拆小，本质上是在给这三个量同时设上限，而不是单纯为了「代码好看」。

---

## 总结

- **先分清 module 与 stack**：module 是复用单元，stack 是执行单元（根模块目录 + 它自己的 state）。拆分 stack 是在拆分「变更的边界」，不是拆分代码风格。
- **用 plan 耗时当健康指标**：如果 `terraform plan` 比改代码还慢，说明 state 已经太大，反馈回路被破坏，团队迟早会退回手工操作。
- **plan 噪音是危险信号而非小麻烦**：当开发者开始「信任」plan 而不逐条阅读时，状态漂移与 provider bug 就会变成生产事故。
- **权限与爆炸半径同源**：state 越大，CI 凭据越宽、apply 影响面越大，最小权限与职责分离就越无从谈起。
- **拆分要保住完整性**：目标是「更小的可管理组件」而不是「彼此无关的碎块」，跨 stack 的依赖与顺序仍需显式表达（这是该系列下一篇的主题）。
