# 从 Terraform 模块到平台服务：用 Kratix CLI 简化基础设施管理

> 原文标题：From Terraform modules to platform services: simplify infrastructure management with the Kratix CLI
> 原文链接：https://www.cncf.io/blog/2025/08/08/from-terraform-modules-to-platform-services-simplify-infrastructure-management-with-the-kratix-cli/
> 发布日期：2025-08-08

---

## 核心要点

- 直接把 Terraform 模块发给应用开发者，短期上手快，长期会裂变成「每个团队 fork 一份、没人开备份」的失控状态。
- Kratix 用 Promise 把已有 Terraform 模块包装成一个平台服务：`kratix init` 一条命令就能让模块暴露出与原模块相同的入参，变成一个可自助申请的 API。
- 开发者不再碰 Terraform，而是通过 Kubernetes API 或 Backstage 这类开发者门户填表申请，Promise 里的 Workflow 负责生成并协调 Terraform 代码。
- Workflow 可以插入治理逻辑：比如检测到「公开可访问的 S3 桶」就自动开 Jira 工单等人工审批，审批通过才继续下发。
- 改一次 Promise 就能对全量实例做 fleet 级别的滚动更新（例如强制加 FinOps 成本标签），开发者侧零改动、无感知。
- 结果是 Terraform 模块不必重写，平台层以增量方式叠在上面——这是它跟「推倒重来」路线最本质的差别。

## 导读

Terraform 模块封装了最佳实践，但它把一个平台团队变成了「模块供应商」，却没有留下任何约束力：模块一旦被复制走，备份、高可用、安全补丁就全都脱离了控制。这篇文章给出的路径不是重写，而是加一层平台层——Kratix 的 Promise 概念把既有模块转成自助服务 API，把审批、标签、合规这些横切逻辑收进 Workflow，从而在不动 Terraform 代码的前提下拿到平台工程的效果。文中的例子涵盖 AWS S3 桶的自助申请、公开桶的人工审批，以及给全部桶强制打上成本标签的批量更新。

---

### 把 Terraform 模块直接交给开发者的危险

如果你用过一段时间 Terraform，大概经历过把模块直接交给应用开发者这件事。这确实能让团队快速起步，但也可能带来一堆麻烦。比如下面这段来自某大型银行内部开发者平台团队工程师的话，是不是有点耳熟？

> "我把一个可复用的 Terraform 模块交给了我的开发者们，用来创建 Postgres。一周后，三个团队 fork 了它，没有一个开了备份，出问题时责任在我头上……"

如果这说的是你，继续往下读。

乍看之下，把 Terraform 模块交给开发者很直接：模块封装了最佳实践，用户创建基础设施变得容易。但问题很快浮现：

- 各团队独立维护自己的 Terraform 配置，造成配置蔓延，合规追踪和一致的基础设施治理变得困难。
- 这些各自为政的配置让错误配置有了可乘之机，关键应用可能在缺少备份或高可用这类必备特性的情况下被创建出来。
- 打关键安全补丁或做升级变成手工、易错的过程，还牵扯多个团队和多个仓库。

这些挑战会迅速抵消使用 Terraform 模块的初始收益。团队常常因此承受压力，不得不重写或大幅重构自己的 Terraform 代码库——这个过程昂贵、具有破坏性，而且有风险。

但假如有办法在不推倒重来的前提下，拿到你需要的平台工程成果呢？

### 为什么 Terraform 需要一个平台层

Terraform 模块很强大，但它们把沉重的运维负担压在了开发者身上。团队必须深入理解 Terraform、处理状态管理的复杂性，并维护安全且保持最新的配置。

转向标准化、自助式的服务提供与基础设施创建方式（通过一个平台），就能交付你想要的结果，而不要求团队把一切从头重建。

这正是 Kratix 提供的——它是一个用于构建[内部开发者平台](https://www.syntasso.io/internal-developer-platforms)的开源框架：在既有 Terraform 模块之上，以增量的方式引入平台工程 API 与最佳实践。

### 把 Terraform 模块引导成 Kratix Promise

Kratix 提供了 Promise 这一概念。Promise 就是「你想在平台上提供的某个服务」的定义。借助 Kratix，把一个既有的 Terraform 模块转成受管的自助能力变得非常轻松。例如，一个用于创建 AWS S3 桶的示例 Terraform 模块，可以通过一条简单的 `kratix init` CLI 命令快速转换成一个受管服务。

这条命令为我们生成了一个 Promise。这个 Promise 实际上为 Terraform 模块提供了一个 API，暴露的输入值与模块本身完全相同。

我们现在可以安装这个 Promise，让这个服务在平台上可用：

在这个例子里，我运行的是 Syntasso Kratix Enterprise（SKE），它内建对 Backstage 门户的支持，所以默认情况下我所有的 Promise 也会被加进我配置好的 Backstage 实例：

下图示意这条链路上的分工：

{{< figure src="/images/posts/cncf/1265-from-terraform-modules-to-platform-services-simplify-infrastructure-management-with-the-kratix-cli/01-promise-flow.svg" caption="开发者只面对 Kubernetes API 或 Backstage 表单；Promise 承担 API 契约，Workflow 负责把请求翻译成 Terraform 代码并协调落地，原来的 Terraform 模块本身不需要改写。" >}}

### 给开发者一个无缝的自助体验

有了 Kratix Promise，开发者不再直接与 Terraform 打交道，也不管理由此产生的基础设施。他们改用自己熟悉的界面——Kubernetes API，或者 Backstage 这类开发者门户——来创建和管理基础设施、服务以及其他平台组件。这种自助模式大幅降低了复杂度，让开发者保持专注于构建应用。

因为我用的是 SKE，我可以直接进 Backstage 浏览已安装的 Promise，立刻开始填表申请一个 AWS S3 桶。

我在 Backstage 里提交请求之后，Kratix 会触发 Promise 中定义的 Workflow，由它生成所需的 Terraform 代码，把模块与用户的输入协调起来。

在这个例子里，我用的是一个配置了 GitHub Actions 的 GitHub 仓库来协调这些请求：

### 自定义 Workflow：审批与治理

有些服务配置需要额外的监管。比如，你可能希望对使用特定敏感设置创建的 AWS S3 桶加上人工审批。Kratix 让往工作流里插入额外逻辑变得很直接。在这个例子里，我们为「用户想创建公开可访问的 S3 桶」加一个手动审批步骤。这段代码会检测桶 Promise 的 `public` 配置属性是否被设为 `true`，并创建一个 Jira 工单用于人工审批。Kratix 会等这个工单被关闭之后，才继续创建 S3 桶：

这个审批步骤会在用户每次发起请求时运行。我们发一个新请求，把 `public` 设为 `true`，可以看到工作流会在把 Terraform 输出到 GitHub 之前等待审批：

### Fleet 管理：更新而不中断

设想你的公司决定：所有桶默认必须带上描述性的成本追踪 FinOps 标签。没有 Kratix 的话，推行这样一条策略需要大量手工工作，还要和每一个自行管理桶的团队逐一协调。用 Kratix，更新 Promise 来强制标签就是简单且自动的：

- 更新 Promise 定义，把标签配置为默认值。
- Kratix 自动把这个变更应用到所有现有和未来的桶实例上。

开发者看不到任何中断或额外工作量；平台悄无声息地完成了这次更新。

由于每个请求需要唯一的标签，我们再往工作流里加一个容器，把标签注入 Terraform 文件：

应用更新后的 Promise 之后，Kratix 会用新定义重新协调工作流，从而把变更滚动到整个 fleet：

结果是每个单独的请求都被更新，带上了所需的标签。

### 结语：用 Terraform 与 Kratix 赋能你的平台

只有 Terraform 模块，不足以支撑可持续的基础设施管理。借助 Kratix Promise，你能得到一致、安全、高效的自助式基础设施。此外，你还能获得与开发者门户的强力集成，把平台的交付和持续管理简化为一种无缝、直观的服务。

开发者拿到了不含复杂度的精简工具，你的组织则获得了可扩展、可维护的基础设施管理能力。如果你想把 Terraform 模块转成 API 驱动的平台能力，今天就可以用 Kratix 的[引导式 quickstart](https://docs.kratix.io/main/quick-start) 试一试。

> 💡 **译注**：Promise 之所以能「包装」而不「重写」Terraform 模块，关键在于它把模块降级成了一个实现细节：对外的契约是 Promise 声明的 CRD（也就是一组输入字段），对内的实现是 Workflow 里跑的一个或多个容器。Workflow 拿到的输入来自用户提交的 CR，输出则是写进目标仓库的 Terraform 代码或直接调用的 apply。这样升级模块版本、改 Generator 逻辑，都只是改 Promise 定义，而不是让每个使用方去改自己的仓库——这也是它与「发一个模块让业务团队自己调」的根本分界。

---

## 总结

- **模块是分发物，Promise 是产品**：前者把知识交出去，后者把知识留在平台侧、只把输入表单交出去。
- **治理逻辑应该长在工作流里，而不是文档里**：「公开桶必须审批」这类规则如果写在 wiki 上，就永远有人漏；写成 Workflow 的一个步骤，才真正跑在每一次请求上。
- **fleet 级更新是平台层最值钱的能力**：改一次定义、全量实例重新协调，这在「人手一份模块」的世界里做不到。
- **留出逃生通道很重要**：Promise 生成的仍是标准的 Terraform 代码，落在你自己的 Git 仓库里，必要时可以接手，不必被平台锁死。
- 一句话概括：Kratix 不是替换 Terraform，而是给 Terraform 补上它天生缺的那一层——受控的、自助的服务目录。
