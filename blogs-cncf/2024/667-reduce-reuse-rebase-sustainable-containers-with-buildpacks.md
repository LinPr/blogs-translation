# 减少、复用、重挂：用 Buildpacks 做可持续的容器

> 原文标题：Reduce, reuse, rebase: sustainable containers with Buildpacks
> 原文链接：https://www.cncf.io/blog/2024/01/11/reduce-reuse-rebase-sustainable-containers-with-buildpacks/
> 发布日期：2024-01-11

---

## 核心要点

- 用 `Dockerfile` 构建的镜像，在操作系统发布更新时必须**全量 rebuild**——即使应用本身不需要重新编译（即更新是 ABI 兼容的），能耗与时间都白花了。
- Buildpacks 的 **rebase** 机制让这种情况不必重构建：把应用层（SHA 完全不变）直接摞到新的 OS 层上，只需改写 app image 的 layer metadata 指向新 base，本质是编辑一个 JSON，毫秒级、几乎不耗算力。
- `Dockerfile` 强制的层缓存机制还会逼你频繁重建那些根本不需要重建的层；Buildpacks 的缓存层在真正需要重建时也可以保留下来，并支持增量编译。
- 设计取向上的差别在于规模假设：Buildpacks 是按「数千万级镜像」设计的，在那个量级上浪费是有真实成本的，所以 rebase 被设计成极低资源开销。
- 文章立场克制：容器构建并不是软件环境影响的最大污染源（比特币挖矿的耗电超过一些国家），但代码对世界有影响，减少所需资源是一种责任。

## 导读

这是一篇来自 CNCF 环境可持续性 TAG（TAG ENV）的短文，用「reduce, reuse, rebase」三个词概括了 Buildpacks 与 `Dockerfile` 在资源开销上的分歧。它的价值在于指出一件容易被忽略的事：容器交付链路里最大的一块浪费不是构建慢，而是**大量本不需要发生的构建**——OS 打了个补丁，你就把所有镜像重跑了一遍。文章给出 rebase 的具体机制（应用层 SHA 不变，只改元数据指向新 base），并把它放回云原生的语境里：这个生态长期假设云资源无限，而 Buildpacks 假设的是规模大到浪费必须被消除。

---

容器构建可能非常浪费。每一次操作系统更新、每一个新依赖版本、每一次工具链升级，都会导致大量能源被用于构建和重建容器镜像——而且往往是不必要的。在规模上这会很贵，所以 Cloud Native Buildpacks 被设计成「只在真正需要重建时才做完整构建」。

Buildpacks 把应用源码转成容器镜像。它们可以配合 Docker 使用，也可以不用 Docker，从而把跨构建的通用模式封装起来，让应用开发者的容器化过程更容易、更一致。Buildpacks 还提供了进阶的缓存与打补丁机制，使它在容器构建上成为对环境更友好的选择。在某些情况下，Buildpacks 干脆让许多镜像完全不必重建。相较那些默认「云资源无限」的云原生技术，这是一个很大的转向。

## 云原生的环境影响

在云原生生态出现、容器镜像被广泛使用之前，我们把应用部署在由机器镜像构建出来的服务器上——那些机器镜像更新不频繁，而且更新节奏与应用本身是分开的。

今天，许多应用与操作系统及其软件包耦合在一起，因为它们用 `Dockerfile` 定义容器镜像。结果就是，这些镜像经常需要重建，以便给 OS 层组件打补丁，或者仅仅是为了更新应用压根用不到的工具。更糟的是，`Dockerfile` 强加的层缓存机制，逼着我们频繁重建那些根本不需要重建的层。

云原生生态给软件开发带来了巨大的生产力与运维改进，但我们也忽略了其中一些技术有多浪费。而 Buildpacks 从设计上就是要工作在「数千万级镜像」这种规模上的——在那个量级，「浪费」是有真实成本的。这就是为什么 Buildpacks 的 rebase 机制只需要极少的资源。

## 减少、复用、重挂

用 `Dockerfile` 构建的容器镜像，在有新的操作系统更新时就需要完整构建——即使你的应用并不需要重新编译或重新安装就能与该更新一起工作（也就是该更新是 [ABI 兼容](https://en.wikipedia.org/wiki/Application_binary_interface)的）。用 Buildpacks 就不是这样。

当由 buildpack 生成的镜像有了新的操作系统基础镜像时，位于操作系统之上的现有层可以被复用。这个过程（下图所示）叫做 rebase。应用层带着完全相同的 SHA，被抬升到新的操作系统镜像层之上。

下图是 rebase 的四个步骤——请注意整个过程没有任何一次重新构建：

{{< figure src="/images/posts/cncf/667-reduce-reuse-rebase-sustainable-containers-with-buildpacks/01-rebase-flow.svg"
    caption="rebase 的路径：检查是否存在更新的 base image，用新的 OS 层替换旧的，改写 app image 的 layer metadata，产物直接是新镜像而无须构建。" >}}

Buildpacks 的 rebase 过程最终用既有层加上新的操作系统层构造出一个新容器镜像，全程不需要 build。核心上，镜像 rebase 是个简单流程：通过检查 app image，rebase 能判断该应用的 base image 是否存在更新版本（本地或 registry 中）。如果存在更新版本，rebase 就更新 app image 的 layer metadata，指向新的 base image 版本。这本质上是一次编辑 JSON 文件的操作，耗时毫秒级，消耗的计算资源极少。

rebase 让应用开发者或运维者可以在 run image 变化时快速更新 app image。利用镜像层重挂，这条命令避免了完整重建应用。

你可以在 [Buildpacks 文档中进一步了解 rebase](https://buildpacks.io/docs/concepts/operations/rebase/)。但 rebase 并不是 Buildpacks 唯一比 `Dockerfile` 构建更可持续的机制。Buildpacks 还可以缓存构建产物以支持增量编译，以及采用其他节省资源的技术。当你确实需要重建时，这些缓存层不会总是被丢弃——而在 `Dockerfile` 构建里它们会被丢弃。

> 💡 **译注**：为什么「rebase 不重建」在可持续性上比「构建更快」更重要？因为碳排放与成本大致正比于**构建次数 × 单次构建的算力**，而 rebase 直接把前一个因子砍到 0——它不是把同一件事做得更快，是把这件事取消了。同理，OS 打一次安全补丁会牵动成千上万个镜像，此时「每镜像秒级 vs 每镜像数分钟」的差距会被规模放大成两三个数量级的能耗差。这也是为什么这个机制必须是「编辑 JSON」这么轻，而不能是「重新打包一遍」。

下图把同一次 OS 安全更新在两种构建方式下的代价并排放在一起：

{{< figure src="/images/posts/cncf/667-reduce-reuse-rebase-sustainable-containers-with-buildpacks/02-rebuild-vs-rebase.svg"
    caption="同一个 OS 补丁：Dockerfile 路线要为每个镜像重跑依赖安装与编译，Buildpacks 路线只需重挂 OS 层。" >}}

## 像对待单元测试一样对待「绿色」

就软件的环境影响而言，容器构建并不是最大的污染源。挖比特币所需的电力[比一些国家全年的用电还多](https://www.theguardian.com/technology/2021/feb/27/bitcoin-mining-electricity-use-environmental-impact)，但使用密码学技术的软件的增长，让人们对「我们的代码如何影响周围的世界」有了新的意识。这是好事。

我们有责任去思考如何最小化所生产软件所需的资源。我们写的代码对世界有影响，我们的选择是有分量的。

想进一步了解开源软件开发与环境之间的关系，请访问[环境可持续性技术咨询组（TAG）](https://tag-env-sustainability.cncf.io/)。

---

## 总结

- **该优化的是「要不要构建」，而不是「构建得多快」。** rebase 的价值在于把整次构建取消掉，而不是把它加速；后者只能带来常数级改善，前者直接消掉一个因子。
- **ABI 兼容是 rebase 成立的前提。** 只有当 OS 更新不需要应用重新编译或重新安装时，才能只换 OS 层；一旦涉及 ABI 变化，仍然必须重建。
- **层缓存的好坏取决于谁来决定失效。** `Dockerfile` 的缓存策略是被动的，OS 一变就牵连大段重建；Buildpacks 把缓存层做成可跨构建保留的产物，才能在真正需要重建时仍然省下工作。
- **规模假设决定了设计取向。** 「数千万镜像」的假设让浪费变成必须消除的成本项，于是 rebase 被压到「编辑一个 JSON」这么轻；在小规模下你感受不到这种压力，也就容易低估它的价值。
- **立场是克制的。** 作者没有把容器构建说成头号环境问题，只主张一件事：软件所需资源应当被当作一项设计指标来对待，而不是默认云资源无限。
- 一句话：`Dockerfile` 让你每次都重新造一遍镜像，Buildpacks 让你只在必要时造——省下来的是电、时间和账单。
