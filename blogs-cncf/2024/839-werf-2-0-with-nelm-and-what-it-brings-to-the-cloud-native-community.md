# werf 2.0 与 Nelm：它给云原生社区带来了什么

> 原文标题：werf 2.0 with Nelm, and what it brings to the cloud native community
> 原文链接：https://www.cncf.io/blog/2024/06/05/werf-2-0-with-nelm-and-what-it-brings-to-the-cloud-native-community/
> 发布日期：2024-06-05
> 原文作者：Dmitry Shurupov（Palark 主编）

---

## 核心要点

- werf v2.0 用一个叫 Nelm 的新部署引擎替换了 Helm，保持向后兼容的同时默认对所有用户（包括稳定通道）启用。
- Nelm 用 Server-Side Apply（SSA）替代 Helm 的 3-Way Merge（3WM）；SSA 已是 Kubernetes（v1.22 起稳定）、Flux、Argo CD、kubectl kustomize 的通用选择。
- 换引擎的直接代价是**校验变严**：一部分用户长期潜伏在 Helm chart 里的问题在 Nelm 下过不了校验，必须改 chart；团队选择不弱化校验来迎合它们。
- Nelm 补齐了 Helm 缺失的能力：实时状态 / 日志 / 资源事件展示、出问题自动回滚、类似 `kubectl apply --dry-run` 的变更预览（且没有 `helm-diff` 那些副作用）。
- 定位上 Nelm 首先是库，可嵌入其他 Kubernetes 工具；独立的 `nelm` CLI 随后推出，Flux + Nelm 集成也在路线图上。
- 新产品已经落地：`werf.io/deploy-dependency-<name>` 注解可以比以往更灵活地指定 Kubernetes 资源的部署顺序。

## 导读

Helm 的部署子系统多年没有实质进展，werf 团队用打补丁的 fork 撑了很久，最终决定自己接管。这篇文章讲清了三件事：werf 怎么从 2016 年的一个 Ruby 脚本长成覆盖整条 CI/CD 流水线的工具；为什么「chart 打包」这件事 Helm 做得足够好、而「部署」这件事它做不动了；以及 Nelm 在 2024 年 4 月底随 werf 2.0 成为默认引擎后，用户实际会感知到什么变化。文中最有价值的部分是作者对「SSA 让校验变严、逼用户修 chart」这一取舍的坦率说明——这正是换部署引擎时最先撞上的现实问题。

---

在最近发布的 werf v2.0 中，这套 CI/CD 方案推出了一个名为 Nelm 的新部署引擎。它替换了 Helm，同时保留了向后兼容性，并引入了若干显著的新特性。你现在就可以在 werf 里试用它们，其他工具也会陆续跟上。下面我们来梳理这个项目的历史，看看它走到这次转变经历了怎样的路径。

## werf 极简入门

如果你还不了解 [werf](https://werf.io/)，它是一个 CNCF Sandbox 项目，也是一个用 Kubernetes 实现 CI/CD 的 CLI 工具。它被称为「你的 CI/CD 系统所缺失的那一块」，是一个有明确主张的一体化方案，覆盖整条 CI/CD 流水线——从构建容器镜像一直到部署它们。

werf **并不**替换你的 CI 系统，而是与你偏好的 CI **集成**。例如，它自带可直接使用的 GitLab CI/CD 与 GitHub Actions 集成。当你把 CI 与 werf 集成后，由 werf 来构建和部署镜像，并协助调试、测试与发布你的软件。

如果把你的 CI/CD 看作一条装配线——就像真实的制造流程那样——那么 **werf 就是你那台通用工业机器人**，它能在每一个工位*（即 CI/CD 的每一步）*上完成所需的一切，让产品*（你的软件）*一步步走过去，直到最终成型*（在 Kubernetes 中跑起来）*。

***注**：[这篇文章](https://blog.palark.com/introduction-to-werf/)对 werf 是什么有更详细的介绍。*

## werf 是如何演进的

werf 诞生于一家 DevOps 服务公司，该公司希望把它为各类客户使用的通用 CI/CD 实践自动化。早在 2016 年，它只是一个简单的 Ruby 程序，通过执行 `docker build` 并加上一些「魔法」来帮你构建 Docker 镜像。

在随后的几年里，它不断加入更多开箱即用、易于使用的特性。最初这些特性只专注于构建容器镜像，但后来也逐渐覆盖了其他 CI/CD 步骤。

继续阅读

- [werf 中部署方式的演进](https://www.cncf.io/online-programs/cncf-on-demand-webinar-from-improving-helm-to-developing-nelm-the-evolution-of-deployments-in-werf/)
- 为什么在 [Kubernetes 中做 CI/CD](https://www.cncf.io/online-programs/cncf-on-demand-webinar-why-werf-for-ci-cd-in-kubernetes/) 要选 werf？
- 用 werf 把[云原生应用](https://www.cncf.io/online-programs/delivering-cloud-native-apps-to-kubernetes-using-werf/)交付到 K8s
- 立即报名 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

如果你不使用 werf，那么实现基于容器的 CI/CD 的一种常见做法，是挑选并集成一堆知名工具来满足你的全部需求。这有点像把那些优秀的 Unix CLI 命令统统塞进一条满是管道的巨型一行命令里。

werf 做的正是这件事——**成为各类工具的「胶水」**，而这些工具可以配合你选择的 CI 系统使用。然而，它远不止是「胶水」，因为它在云原生生态提供的坚实基础上额外叠加了一系列特性。werf 中的 Helm 就是一个极好的例证。

## 那 Helm 呢？

通过 werf 把应用部署到 Kubernetes，是这个项目历史上的一个重要里程碑。也正是在这时 Helm 登场，确立了自己作为该工具支柱之一的地位。这早在 2017 年就发生了，远早于 Helm [成为](https://helm.sh/blog/celebrating-helms-cncf-graduation/) CNCF 毕业项目。但即便在当时，这个选择也是显而易见的。Helm 已经相当成熟，更重要的是，只要你要往 Kubernetes 部署点东西，它就是云原生生态中事实上的标准。

[PR #245](https://github.com/werf/werf/pull/245)，2017 年实现了 werf 的部署功能

然而，尽管 Helm 是个了不起的工具，它的开发节奏在随后几年明显停滞了。为什么？需要指出的是，Helm 负责两件事：打包你的软件（模板与 chart），以及把它部署到集群（`helm install` 及与之相关的一切）。虽然有些 Kubernetes 用户对 Helm 模板的便利性与功能丰富度并不满意\*，但它的 chart 已经成为为你把应用打包给 Kubernetes 最常见的方式，是一个被社区采纳的标准。这对 2024 年依然成立：你想在 K8s 里运行的绝大多数软件，都是用 Helm chart 描述的。

*\* 顺便说一句，我们的*[《充分利用 Helm 模板》](https://blog.palark.com/advanced-helm-templating/)*一文，对那些想让自己的 Helm 模板更灵活、更动态的读者或许很有用。*

但这并不是 Helm 唯一的用途。如上所述，Helm 不仅帮你*描述*软件的 Kubernetes 资源，也被用来*部署*到 K8s。虽然许多用户完全依赖 Helm 来部署应用，但如今这些大多属于基础场景，缺少其他工具能提供的诸多附加特性。

我们中的许多人更偏好 GitOps 方式以及实现它的相应技术——Argo 和 Flux。难怪这两个 CNCF 项目几乎同时在 2022 年毕业（[Flux](https://www.cncf.io/announcements/2022/11/30/flux-graduates-from-cncf-incubator/) 对 [Argo](https://www.cncf.io/announcements/2022/12/06/the-cloud-native-computing-foundation-announces-argo-has-graduated/)）。

与此同时，Helm 的部署功能近来并没有多少改进。

GitHub 上 [helm/helm](https://github.com/helm/helm/) 的代码频率图

由于 Helm 在 werf 中同时承担了描述软件和部署软件两项职责，这种停滞影响到了 werf 及其在众多场景中的潜力。很长一段时间里，werf 使用的是 Helm 的[打补丁版本](https://github.com/werf/helm)，但这不可能永远持续下去。

在看到 Helm 多年都无法跨过这道坎之后，werf 背后的团队决定推进自己的 fork，并把 Nelm 作为一个替代项目启动。

## Nelm 登场

[Nelm](https://github.com/werf/nelm) 是一个诞生于 werf 内部的 Open Source 项目。它是对 Helm 的部分重新实现：部署子系统完全重写，chart 管理子系统得到改进。它在保持向后兼容的同时继续发展 Helm，不断加入新特性。

### 特性

Nelm 已经提供了 Helm 所缺失的一些有用特性，涵盖用户体验的多个方面。例如，Nelm 依靠 Server-Side Apply（SSA）来更新 Kubernetes 资源，这大大提升了致性与健壮性。Helm 依靠的是 3-Way Merge（3WM），而 Nelm 采用的 SSA 是业界流行的选择，Kubernetes（自 v1.22 起稳定）、Flux、Argo CD 和 kubectl kustomize 也都采用它。

另一个例子是高级的资源状态追踪，这让 Nelm 在部署过程中成为一个更透明、更友好的工具。它会显示实时状态、日志和资源事件，甚至在出现问题时执行自动回滚。此外，有了 Nelm，你可以像 `kubectl apply --dry-run` 那样预览变更，而且没有 [helm-diff](https://github.com/databus23/helm-diff) 强加的那些缺点。

使用 Nelm 部署过程中显示的进度状态示例

想了解 Nelm 各项特性的细节，请观看这期最近由 CNCF 主办的 webinar：[「从改进 Helm 到开发 Nelm：werf 中部署方式的演进」](https://www.cncf.io/online-programs/cncf-on-demand-webinar-from-improving-helm-to-developing-nelm-the-evolution-of-deployments-in-werf/)。

Nelm 规划中的特性同样令人兴奋。还记得前面提到的对 Helm 模板的那些抱怨吗？采用另一种模板机制——无论是 CUE 还是像 TypeScript 这样的全功能语言——已在 Nelm 的待办清单上。喜欢 Kustomize 那种定义应用资源的方式？更高级的资源补丁实现也在路上。GitOps 爱好者或许会乐于看到备受期待的 Flux + Nelm 集成。

### 库与 CLI 工具

作为 werf 的基石而开发，Nelm 首先是一个库。这也是项目当前投入的重点。好消息是，这个库可以用在任何其他软件里。如果某个基于 Kubernetes 的工具或方案能从 Nelm 的特性中获益，把它嵌进去应该很容易，就像 werf 里已经做到的那样。

不过，Nelm 作为一个 CLI 工具——某种 Helm 的 drop-in replacement——的潜力看起来同样巨大。因此，一个独立的 `nelm` 命令将在未来几个月内推出，把库的能力扩展到终端用户。

现在，让我们回到 werf 的故事。

## werf 2.0

Nelm 取代了 werf 蹄下的 Helm fork，并经历了 werf 的各个发布通道逐步成熟：从 alpha 到 beta，再到 early access，最后到 stable……然而到了这个阶段，Nelm 与 Helm 之间的差异已经变得很刺眼。由于 SSA 施加了更严格的校验，一些 werf 用户不得不修复他们 Helm chart 中长期存在的问题。这些问题在 Helm 下从未被发现，却过不了 Nelm 渲染时的校验。

尽管这只影响了一小部分用户和 chart，但强迫 werf 稳定版本的用户去修改他们的 chart 并不合理。同时，削弱 Nelm 的校验机制同样不合理——那字面意思就是「人为地往里面加入若干缺陷」[以完整复现所有 Helm 3WM 特有的问题]。

因此，werf 的下一个大版本——v2.0——在 4 月底[执行](https://github.com/werf/werf/discussions/6100)，并于 5 月正式[公布](https://blog.werf.io/werf-2-nelm-replacing-helm-a11980c2bdda)。这个版本为所有 werf 用户默认启用了 Nelm，包括那些坚持使用稳定发布通道的用户。这为 werf 八年的生命开启了新的篇章。

以 Nelm 作为默认部署引擎，werf 可以按自己的节奏接纳并提供新特性。这个过程已经随着最近[引入](https://github.com/werf/werf/discussions/6128)的 `werf.io/deploy-dependency-<name>` 注解开始了，它提供了一种比以往更灵活地指定 Kubernetes 资源部署顺序的方式。

> 💡 **译注**：SSA 与 3WM 的差别不只是「谁更现代」，而是**冲突判定的依据不同**。3WM 拿「旧 chart 渲染结果」当基线，判断某字段是否被第三方改动；SSA 则由 API server 持有 field manager 记录，每个字段归属哪个管理者一目了然。代价是：凡是靠「渲染结果与集群现状差异」蒙混过去的 chart（比如同一字段被多个资源同时写、或模板输出与 CRD schema 不完全对齐），在 SSA 下都会被拒。这正是文中「用户不得不修 chart」的机制性原因，也是任何从 3WM 迁到 SSA 的工具都会经历的阵痛。

这次替换的关键取舍是：宁可让少数用户改 chart，也不放弃更严格的校验：

{{< figure src="/images/posts/cncf/839-werf-2-0-with-nelm-and-what-it-brings-to-the-cloud-native-community/01-3wm-vs-ssa.svg"
    caption="3WM 与 SSA 的判定依据差异：前者以「上次渲染结果」为基线做三方比较，后者由 API server 记录字段归属；判定依据越精确，能容忍的历史脏数据就越少。" >}}

## 原文小结

[werf](https://werf.io/) 走过了一段漫长的旅程，从简单的脚本发展为把知名工具粘合到你偏好的 CI 系统上的完整 CI/CD 方案。Helm 在其中扮演了至关重要的角色，是最核心的组件之一。然而随着 werf v2.0 的发布，它如今已被 Nelm 取代。

[Nelm](https://github.com/werf/nelm) 由 werf 团队基于多年来使用和改进 Helm 的经验、并跟随众多生产用户的需求打造而成。它与 Helm 向后兼容、可用于生产、带来了各种改进与新增特性，并且对未来有雄心勃勃的规划。

至于今天如何使用 Nelm：它以库的形式提供，你可以运行 werf 看它实际工作。也非常欢迎你在其他工具中采用它。独立的 CLI 工具很快就会跟上，让你无需 werf 也能试用 Nelm 的能力。你可能还会期待即将到来的 Flux 集成，以便在基于 GitOps 的工作流中受益于 Nelm。敬请关注！

---

## 总结

- **换引擎的动机不是「Helm 不好」，而是「Helm 的部署子系统停了」**。chart 作为打包标准依然是社区事实标准，Nelm 完整继承了这一层，只重写部署层——这是它敢于宣称向后兼容的前提。
- **SSA 是这次升级的实质内容**。它带来更好的致性与健壮性（也带来实时状态、自动回滚、dry-run 预览这些下游能力），同时必然收紧校验：迁移前应当把「在 Helm 下能跑但 schema 不干净」的 chart 先清一遍。
- **面对「改 chart」与「降校验」的二选一，团队选了前者**，并把它作为 v2.0 这个主版本号的理由——这也解释了为什么不能让稳定通道用户「无感」升级。
- **Nelm 的形态是库优先**。这决定了它的采用路径与 Helm 不同：先是 werf 内部引擎，再是可嵌入的库，最后才是独立 CLI 与 Flux 集成；想现在就评估的话，只能通过 werf。
- **部署顺序已经可以显式声明**。`werf.io/deploy-dependency-<name>` 注解是引擎自主后的第一个可见红利，对应 Helm 长期依赖 hook 与权重来表达顺序的痛点。
