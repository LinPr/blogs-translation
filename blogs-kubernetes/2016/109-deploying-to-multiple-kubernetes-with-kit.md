# 用 kit 向多个 Kubernetes 集群部署

> 原文标题：Deploying to Multiple Kubernetes Clusters with kit
> 原文链接：https://kubernetes.io/blog/2016/09/deploying-to-multiple-kubernetes-with-kit/
> 发布日期：2016-09-06
> 原文作者：Chesley Brown（InVision）

---

## 核心要点

- InVision 面对的是「多套近乎重复的 Kubernetes 集群 + 一套 CI/CD」：环境配置不同，但清单 95% 相同，复制粘贴式的清单管理不可扩展。
- kit（Kubernetes + git 的缩写）的解法是把清单抽象成模板：服务文件只写一次，各集群只提供自己的差异化配置。
- 整个链路是三个组件接力：`kit-image-deployer` 把新镜像名与 tag 提交回清单仓库，`kit-deploymentizer` 渲染模板生成各集群的原始清单，`kit-deployer` 按 kubeconfig 目录异步把清单推到对应集群。
- 关键收益是审计轨迹：镜像更新、环境变量、配置变更全部发生在 git 仓库里，每个集群的每次变更都有历史记录。
- 部署不需要托管任何外部服务，纯靠 GitHub 与 CI/CD 已有的 webhook 触发，接入成本低。
- 作者对「要不要用」的判断标准很明确：只有在多个集群或 namespace 都需要持续部署时才值得，单集群场景是过度设计。

## 导读

这是一篇工具型博文，回答的是「同一个服务要部署到多套 Kubernetes 集群，怎么避免把 YAML 复制 N 遍」。InVision 的做法是把 Kubernetes 清单变成模板 + 变量，再让三个职责单一的小组件分别负责「改镜像」「渲染」「下发」。读完你能理解这套流水线的分工边界——为什么镜像更新要回写到 git 而不是直接 `kubectl set image`，以及为什么渲染与下发必须分成两个阶段。文末列出的 Kubernetes 常规链接属于当年博文的固定尾部，与技术内容无关。

---

我们在 InVision 的 Docker 之旅听起来可能很耳熟。我们从开发环境开始用 Docker，先在那里争取一致性。我们把遗留的单体应用塞进 Docker 镜像，并精简 Dockerfile 以缩小体积、提升效率。一切看起来都不错。我们一路上学到了很多？当然。但最终的结果是，整个工程团队都在本地的开发环境里用上了 Docker。任务完成！嗯，还不够。开发是一回事，上生产完全是另一回事。

**然后是 Kubernetes**

去年十二月，在评估编排器与调度器时，Kubernetes 走进了我们的生活。当时 AWS ECS 还很新，Docker 刚发布 1.9（带网络 overlay 的那个版本）。我们花了一个月评估各种选择，候选范围缩小到原生 Docker 工具链（Machine、Swarm、Compose）、ECS 和 Kubernetes。不用说，Kubernetes 是明显的赢家，新年一开始我们就一头扎进去，借助 Kubernetes 冲上生产。但没过多久我们就撞上了一个小小的麻烦……

**自动部署，但有个前提**

在 [InVision](https://www.invisionapp.com/)，我们有一个独特的挑战。我们并不只有一套跑着 Kubernetes 的生产环境，而是好几套，它们都需要通过我们的 CI/CD 流程自动更新。虽然这些环境上运行的代码相似，但配置并不相同。这些事必须顺畅、自动地完成，因为我们既不能给部署流程增加摩擦，也不能拖累工程团队。

拥有多个几乎重复的集群，很容易演变成 Kubernetes 清单的噩梦。各种反模式齐上阵：为了得到一个新集群，我们复制粘贴 95% 的清单。可扩展？不。头疼？是的。让这些清单保持最新且准确，会是一项艰巨（且容易出错）的任务。我们需要更简单的办法，一种允许复用、把维护量压住、并且能塞进我们 CI/CD 系统的办法。

在找了一圈能契合需求的现成项目或工具之后，我们空手而归。在 InVision，我们喜欢造工具来解决自己的问题，而且想到可能不止我们一个团队处于这种处境，于是我们挽起袖子自己造了一个。成果就是我们的开源工具 kit！（Kubernetes + git 的缩写）

**Hello kit！**

[kit](https://github.com/InVisionApp/kit) 是一套组件，把它们接入你的 CI/CD 系统和源码管理之后，就能把更新（甚至是全新的服务！）持续部署到任意多个集群，全程依赖 webhook，不需要托管任何外部服务。

使用 kit 的模板格式，你可以只定义一次服务文件，然后在多个集群间复用。它的做法是构建在你惯用的 Kubernetes 清单文件之上，让这些文件只需定义一次，之后仅通过定义某个集群所需的差异化配置，就能在多个集群间复用。这样你就能轻松地为应用搭好编排，并部署到任意多个集群。它还允许你把应用的不同变体分组，于是可以让一些集群运行应用的「development」版本，另一些运行「production」版本，依此类推。

开发者只需像平常一样把代码提交到分支，kit 就会部署到所有运行该服务的集群。接着 kit 会管理某个服务所用镜像与 tag 的更新，并直接写回存放全部 kit 清单模板的那个仓库。这意味着你对集群做的一切变更——环境变量、配置，或镜像更新——都被记录在源码管理的历史里，为你拥有的每个集群提供一条审计轨迹。

我们把这一切都做成了开源，你可以[看看 kit 仓库](https://github.com/InVisionApp/kit)！

**kit 适合我们吗？**

如果你在多个集群（或 namespace）上运行 Kubernetes，并且都需要持续部署，那当然适合！因为使用 kit 不需要托管任何外部服务器，你的团队可以直接利用 GitHub 与 CI/CD 系统上大概率已经配置好的 webhook 来起步。接下来你创建一个仓库来存放 Kubernetes 清单文件，这些文件声明哪些服务部署到哪些集群。得益于 kit 的模板引擎，这些文件的复杂度被大大简化。`kit-image-deployer` 组件被纳入 CI/CD 流程，每当开发者把代码提交到 master 且构建通过，就会自动部署到所有已配置的集群。

下图示意 kit 三个组件的接力关系：

{{< figure src="/images/posts/kubernetes/109-deploying-to-multiple-kubernetes-with-kit/01-loop.svg" caption="开发者提交代码触发构建，kit-image-deployer 把新镜像与 tag 回写到清单仓库，kit-deploymentizer 依据各集群的差异化配置渲染出原始清单，最终由 kit-deployer 按 kubeconfig 目录把清单异步下发到每个集群，形成一个由 git 提交驱动的闭环。" >}}

关键点在于「回写」这一步：镜像更新是**写进 git** 的，而不是就地执行 `kubectl set image`，因此「集群现在跑的是什么」始终可以从仓库历史里重建出来。

**那么有哪些组件？**

kit 由若干组件构成，后一个建立在前一个之上。整体流程是：开发者把代码提交到自己的仓库，镜像被构建出来，然后 `kit-image-deployer` 把新镜像与 tag 提交到你的清单仓库。接着 `kit-deploymentizer` 运行，解析你所有的清单模板，生成原始的 Kubernetes 清单文件。最后 `kit-deployer` 运行，拿到所有生成好的清单文件，把它们部署到所有相应集群。以下是各组件的摘要与流程说明：

**[kit-image-deployer](https://github.com/InVisionApp/kit-image-deployer)**
这是一个服务，用于在 git 仓库里把指定的 yaml 文件更新为新的 Docker 镜像路径。它可以与 `kit-deploymentizer`、`kit-deployer` 配合使用，自动更新某个服务在多个集群上所用的镜像。

**[kit-deploymentizer](https://github.com/InVisionApp/kit-deploymentizer)**
这个服务会智能地构建部署文件，从而让环境变量和其他形式的配置可以复用。它还支持把这些部署聚合到多个集群。最终，它会生成一个集群列表，以及每个集群对应的一组部署文件。最好与 `kit-deployer`、`kit-image-deployer` 配合使用，以实现持续部署工作流。

**[kit-deployer](https://github.com/InVisionApp/kit-deployer)**
用这个服务把文件部署到多个 Kubernetes 集群。只要把你的清单文件按集群名称（也就是你 kubeconfig 文件里定义的名称）组织到对应目录中，然后提供一个存放 kubeconfig 文件的目录，`kit-deployer` 就会异步地把所有清单推送到各自对应的集群。

> 💡 **译注**：三个组件刻意不合并、且以「提交回 git」作为串联点，本质是把部署状态外化成了版本化的数据。这样做的代价是多了一次 git 提交往返、镜像更新与真正下发之间存在时间差；收益是幂等与可回滚——任何一次下发的结果都能由「仓库某个 commit + 渲染规则」完全确定，而直接 `kubectl apply` 的现场状态是不可复现的。这正是当年「GitOps」思路的雏形。

**下一步是什么？**

在不久的将来，我们希望让部署更智能，以便处理 mongo replicaset 之类的更新。我们还希望加入智能监控，进一步强化 Kubernetes 的自愈特性。我们也在增加更多集成（比如 Slack）与通知方式。最重要的是，我们正努力把更多控制权交给各个服务的开发者——让 kit 清单模板可以存在于各个服务自己的仓库里，而不是集中在一个主清单仓库中。这样一来，他们就能在从开发到生产的全流程、在所有集群上完整地管理自己的服务。

我们希望你去仔细看看 [kit](https://github.com/InVisionApp/kit)，并告诉我们你的想法！想了解更多 InVision 在做的好玩事情，请看我们的 [InVision Engineering](http://engineering.invisionapp.com/) 博客。如果你想参与 kit 或其他类似的有趣项目，点进[我们的招聘页面](https://www.invisionapp.com/company#jobs)。我们很期待听到你的声音！

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 通过 [Slack](http://slack.k8s.io/) 与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- 多集群部署的痛点不是「怎么 apply」，而是「清单怎么复用」；模板 + 差异化变量是唯一能让 N 个集群的维护成本不随 N 线性增长的路径。
- 把镜像 tag 回写到 git（而不是直接改集群）是这套设计的地基：它让部署变成一次可审阅的提交，而不是一次不可追溯的副作用。
- 三个阶段拆开是有必要的：deployer 只关心「把文件送到哪个集群」，不知道渲染规则；deploymentizer 只关心渲染，不碰集群凭据。职责清晰才能各自独立演进。
- 适用边界很窄也很明确——单集群、或各集群配置完全一致时，引入 kit 只会增加一层抽象和一次 git 往返，得不偿失。
- 这套「清单进仓库 + 渲染 + 按 kubeconfig 下发」的形态，就是后来 GitOps 工具（Argo CD、Flux）的核心思路；区别在于当年的触发靠 webhook，而现代工具靠集群内控制器持续 reconcile。
