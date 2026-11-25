# Grafana 的 Prometheus 库：我们如何构建出真正厂商中立的数据源

> 原文标题：Grafana's Prometheus libraries: How we built libraries to create a truly vendor-neutral data source
> 原文链接：https://grafana.com/blog/grafanas-prometheus-libraries-how-we-built-libraries-to-create-a-truly-vendor-neutral-data-source/
> 发布日期：2024-10-11

---


## 核心要点

- 还消除了 250 多个导入错误；在这些修复不够的地方做了变通，等代码稳定之后会在接下来的几个月里正式处理
- Grafana 每天有约 70,000 条 Prometheus 查询，而我们本质上是在提议把「内脏」全掏出来换个地方放——同时不能影响每天依赖它的那批高流量用户
- 在这个过程中，Ismail 删掉了超过 3,000 行遗留代码，这提高了可读性、缩小了代码库规模，最终也让它更易维护
- 1. 只给后端代码建一个独立仓库 2. 把前后端所有代码搬进一个全新仓库 3. 创建 workspace
- 好让 Grafana 能为第三方数据源提供更好的可观测性支持，用可复用、且独立于 Grafana 发布节奏的代码

## 导读

这个夏天我们讲过[核心 Prometheus 数据源的一次更新](https://grafana.com/blog/2024/08/06/prometheus-data-source-update-redefining-our-big-tent-philosophy/?pg=grafanas-prometheus-libraries-how-we-built-libraries-to-create-a-truly-vendor-neutral-data-source&plcmt=in-text)，那是我们「到用户所在之处去」这一更大转变的一部分。这个变化让我们非常兴奋，因为它代表我们朝「让 Grafana 能构建真正厂商中立的数据源」迈出的最大一步。（全文分 3 个小节展开。）

---

作为这项工作的一部分，我们从原 Prometheus 数据源中弃用了 AWS 认证，并新建了一个专门的 [Amazon Managed Service for Prometheus 数据源插件](https://grafana.com/grafana/plugins/grafana-amazonprometheus-datasource/?pg=grafanas-prometheus-libraries-how-we-built-libraries-to-create-a-truly-vendor-neutral-data-source&plcmt=in-text)，专门服务 AWS 用例。同时，我们通过构建两者都能消费的库，让两个数据源都保持可用。事实上，我们对核心 Prometheus 数据源做的全部改动，都没有引入任何不稳定性。

我们始终致力于做开源社区的好管家，所以希望过程是透明的。本文回顾这个项目的来龙去脉，希望能启发社区把这些 Prometheus 库代码用于新奇而出色的场景。我们也想鼓励更多工程师——无论内部还是外部——这么做，好让 Grafana 能为第三方数据源提供更好的可观测性支持，用可复用、且独立于 Grafana 发布节奏的代码。

## 重新思考 Grafana 数据源

在展开细节之前，我们先补充一点项目背景，以及它最终如何影响用户。

我们的出发点是：把 Prometheus 数据源与 Grafana 解耦，好让别人能为自己的特定需求开发自定义 Prometheus 数据源。为此我们做了三件事：

- 精简数据源的核心功能
- 修复核心数据源与 Grafana 耦合造成的问题，例如导入代码的问题，以及与 Prometheus 并无直接关系的自定义代码（例如 AWS 认证）
- 创建库，让其他厂商能复用共享代码

在此之前，Grafana 中的 Prometheus 开发与 Grafana 核心应用紧密耦合。如果你想访问这个数据源，就得在 Grafana 内部构建，使用只存在于我们 [GitHub 仓库](https://github.com/grafana/grafana)里的代码。而现在，你可以在外部应用中复用数据源代码，并基于 Prometheus 创建新的 Grafana 数据源。

你还可以创建新的 [Scenes 应用](https://grafana.com/developers/scenes/?pg=grafanas-prometheus-libraries-how-we-built-libraries-to-create-a-truly-vendor-neutral-data-source&plcmt=in-text)，它们与 Prometheus 代码集成但并不专属于 Prometheus。此外，你还能用到一些自定义函数，例如能处理 Grafana 变量的 Prometheus 查询 parser，以及自定义的 rate interval 函数。

归根到底，这项工作应该给更广大的 Grafana 社区带来信心，因为它遵循了良好的工程原则，为我们将来的成长与成功打下基础：

- **DRY（不要重复自己）：** 核心 Prometheus 数据源与 Amazon Managed Service for Prometheus 插件的大部分代码都来自这些库。正因为用了库，我们不必把这段代码复制两份。（目前两个数据源在查询、变量、注解以及大部分配置上的功能都是共享的。今天的主要差异在配置、特别是认证部分：Prometheus 数据源已弃用 AWS SigV4 认证，而 Amazon Managed Service for Prometheus 插件只提供 SigV4 认证。）
- **模块化：** 库允许复用与替换其中的部分，用于其他项目或数据源，这对应用的可扩展性至关重要。
- **CI/CD：** 我们的发布流程已经因此改善，并且会随着迭代继续改善。

## 我们是怎么做到的

本文余下部分聚焦这个项目投入了哪些工作，以及我们对未来的规划。

### 面对的挑战

Prometheus 数据源长期以来以子目录的形式存在于 Grafana 应用内部。它包含了来自 Grafana 的各种代码，随着时间推移，这个数据源渗入了与我们 OSS 项目相关的许多功能，包括 Grafana Loki、Explore 与 Grafana Alerting。

然而这些代码无法在 Grafana 之外复用，于是随着时间的推移，为适配第三方厂商又加上了自定义配置。例如，代码配置里有逻辑让 AWS 用户能在 Grafana 内创建 Prometheus 数据源连接、查询其在 AWS 中的 Prometheus 数据。这段代码与通用的 Prometheus 代码放在一起，尽管 AWS 认证属于 Amazon 托管服务，而非 OSS Prometheus。

但一年多前这个想法最初被提出时，内部是有犹豫的，因为工作量巨大、代码改动繁多。事实上，Grafana Labs 从没做过这个量级的重写。Grafana 每天有约 70,000 条 Prometheus 查询，而我们本质上是在提议把「内脏」全掏出来换个地方放——同时不能影响每天依赖它的那批高流量用户。

### 先做 POC

我们以一次研究性探路和概念验证（POC）开始。对这类工作，POC 至关重要：我们需要向利益相关方证明它确实可行，需要给出合理的工作量估算，也需要让所有人相信这是正确的方向。

我们借助现有的代码脚手架来支撑新外部数据源的创建，比如 Amazon Managed Service for Prometheus 插件。我们把核心前端代码与后端代码复制粘贴进新数据源，还消除了 250 多个导入错误；在这些修复不够的地方做了变通，等代码稳定之后会在接下来的几个月里正式处理。

我们成功配置了数据源，随后成功查询了新数据源，证明这项工作是可行的。

> 如果你想更仔细地看其中的细节，请参考这些链接：
>
> - 我们通过 [`create-plugin`](https://github.com/grafana/grafana-amazonprometheus-datasource) [CLI](https://github.com/grafana/grafana-amazonprometheus-datasource) 用脚手架创建了插件。
> - 我们在这里创建了实际的 AMP 仓库（[链接](https://github.com/grafana/grafana-amazonprometheus-datasource)）。
> - 该仓库的[首个 commit](https://github.com/grafana/grafana-amazonprometheus-datasource/commit/2f929f2f5ce6abca82b8f2ecd4ebd0e320c94602) 始于 2023 年 9 月 21 日。
> - 用于验证「一切都能跑」的分支在[这里](https://github.com/grafana/grafana-amazonprometheus-datasource/tree/bohandley/test-for-everything-works-but-dont-merge-this)，截至 2024 年 10 月 20 日。

我们计划对 Prometheus 与 Microsoft Azure 做同样的更新，并将持续探索如何让 Grafana 生态中的其他数据源随时间推移变得更有针对性。

### 拆分职责与删减代码

在获得组织其他部分的认可后，我们决定把职责拆开以便并行推进。（Brendan 负责前端；Ismail 负责后端。）这个决定至少为我们节省了六个月时间，也因为有两个人交叉检查改动而更有信心。

在这个过程中，Ismail 删掉了**超过 3,000 行遗留代码**，这提高了可读性、缩小了代码库规模，最终也让它更易维护。

我们评估了多种前后端代码分离方式：

1. 只给后端代码建一个独立仓库
2. 把前后端所有代码搬进一个全新仓库
3. 创建 workspace

我们选了第三种，因为前两种会带来更多问题。于是我们第一次把 [GoLang workspaces](https://go.dev/ref/mod#workspaces) 引入 `grafana/grafana` 仓库。我们先做了一个小包作为 module 来试水，然后更新了 Grafana 的构建流水线与 lint 代码。接着把 Prometheus 后端做成一个 module，再由此迭代。

通过引入 Go modules，我们改善了 `grafana/grafana` 仓库，也让其他工程师能在 `grafana/grafana` 内部拥有自己的 module。所以代码虽然仍在一处，但借助 go workspaces 实现了分离，给了我们独立的版本管理和对代码的完全掌控。

下图示意改造前后的结构差异：

```
   改造前（耦合）                        改造后（go workspace 分离）
   ┌───────────────────────────┐        ┌───────────────────────────┐
   │ grafana/grafana           │        │ grafana/grafana (repo)    │
   │  ├─ pkg/...               │        │  ├─ go.work               │
   │  ├─ public/app/plugins/   │        │  ├─ pkg/promlib (module)  │
   │  │   └─ datasource/       │        │  │   └─ 后端库，独立版本   │
   │  │       └─ prometheus/   │        │  └─ @grafana/prometheus   │
   │  │           ├─ 前端        │        │      (npm 包) 前端库      │
   │  │           ├─ 后端        │        └───────────┬───────────────┘
   │  │           └─ AWS 认证    │                    │ 复用
   │  └─ ...                   │        ┌───────────▼───────────────┐
   └───────────────────────────┘        │ 核心 Prometheus 数据源     │
   只能整体发布，外部无法复用             │ AMP 插件（SigV4）          │
                                        │ 未来的 Azure / 其他厂商     │
                                        └───────────────────────────┘
```

### 测试我们的流水线

接下来我们做 CI 测试，以确信切换到前端包与后端库不会破坏任何功能，并确保大家熟悉且喜爱的 Prometheus 数据源仍然可靠。我们还把端到端测试覆盖度扩大了约 5 倍，覆盖查询编辑器、注解与配置编辑器的所有重要部分。切换完成、测试全绿、查询依旧可用之后，我们才确信数据源会继续为用户无缝工作。

我们还把 CI/CD 流水线从自定义 action 改成了 GitHub workflow。这样可以在多个 Grafana 版本上跑测试、提升代码质量、改善与其他插件的兼容性，并让插件更容易跨多个开发环境发布。

### 保持「灯一直亮着」

如前所述，我们在构建这些库的同时让核心 Prometheus 数据源保持运行。但幕后并非完全无缝。例如，我们决定在做这件事期间暂停在代码里开发任何新特性和性能升级。

我们借机把 `match[ ]` 参数 endpoint 的 label values 支持切成了默认，但这暴露出一些必须处理的 bug。我们还发现了一个 bug：某些后端功能在先前对核心 Prometheus 数据源的工作中没有被迁移过来。

不过我们都在对用户没有可感知影响的前提下解决了这些问题，并确保核心 Prometheus 用户不必因为我们的工作而在自己那一侧做任何改动。

### 最终结果

整体来看，这项工作大约花了六个月，需要两名专职工程师，以及与其他利益相关方的定期沟通。当我们确信可以上生产后，就发布了这些库，以便在自己的 Prometheus 数据源和外部 Amazon Managed Service for Prometheus 插件中使用。（关于如何使用 Amazon Managed Service for Prometheus 插件、为什么该用、怎么用以及迁移要做什么，详见我们今夏早些时候的[这篇博客](https://grafana.com/blog/2024/08/06/prometheus-data-source-update-redefining-our-big-tent-philosophy/?pg=grafanas-prometheus-libraries-how-we-built-libraries-to-create-a-truly-vendor-neutral-data-source&plcmt=in-text)。）

> 💡 **译注**：这里的「厂商中立」指的是**代码归属**层面的中立，而不只是「支持多家后端」。过去 AWS SigV4 这类厂商专属认证写在核心数据源里，等于所有 Grafana 用户都在为一个厂商的用法付出维护成本。把这类逻辑赶进独立插件、把公共部分沉到库，才是可持续的做法——这也解释了为什么这次重构值得停掉半年的新特性开发。

## 下一步

走到这一步花了很多功夫，但我们还没完。接下来我们会为前端与后端库制定版本策略，并为其他厂商构建更多 Prometheus 数据源。

最重要的是，我们想听到你的声音！你会怎么用这些库？我们怎样改进它们才能更有用？你希望从库里导出什么？

要反馈意见，你可以直接在 GitHub 对应仓库里提 issue：前端是 [@grafana/prometheus](https://www.npmjs.com/package/@grafana/prometheus)，后端是 [pkg/promlib](https://pkg.go.dev/github.com/grafana/grafana/pkg/promlib)。我们还[整理了用于构建这些库的主要 PR 与 POC PR 列表](https://github.com/grafana/grafana/pulls?q=is%3Apr+label%3Agrafana%2Fprometheus-library+is%3Aclosed)，并用 GitHub label「prometheus-library」把它们组织起来。如果你有兴趣为我们的工作添砖加瓦，请提一个 issue 并打上「prometheus-library」标签。

---

## 总结

**关键结论**

- 还消除了 250 多个导入错误；在这些修复不够的地方做了变通，等代码稳定之后会在接下来的几个月里正式处理
- Grafana 每天有约 70,000 条 Prometheus 查询，而我们本质上是在提议把「内脏」全掏出来换个地方放——同时不能影响每天依赖它的那批高流量用户
- 在这个过程中，Ismail 删掉了超过 3,000 行遗留代码，这提高了可读性、缩小了代码库规模，最终也让它更易维护

**行文脉络**

- 重新思考 Grafana 数据源
- 我们是怎么做到的
- 下一步

*（本段由正文结构与核心要点自动整理。）*
