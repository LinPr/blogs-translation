# 容器即服务：下一代 PaaS 的基础

> 原文标题：Containers as a Service, the foundation for next generation PaaS
> 原文链接：https://kubernetes.io/blog/2017/02/caas-the-foundation-for-next-gen-paas/
> 发布日期：2017-02-21
> 原文作者：Brendan Burns（Microsoft）

---

## 核心要点

- 传统 PaaS 的三项核心职责——源码与可执行产物的打包分发、可靠且零停机的版本发布、自愈与自动扩缩容与负载均衡——如今都被容器接走了：镜像与 registry 负责打包分发，Deployment 负责滚动发布，ReplicaSet 与 Service 负责自愈、扩缩容与负载均衡。
- 所以 PaaS 不会被 CaaS 取代，剩下的那一半恰恰是它最重要的部分：**有主张的开发者体验**——在平台的边界内把开发者生产力拉满，让他们一小时内从笔记本上的源码走到全球可扩展的服务。
- 过去 PaaS 之所以只做成通用基础设施，是因为做 PaaS 本身需要很强的分布式系统能力，掌握这些能力的人往往是分布式系统工程师而非某个垂直领域的专家。
- 在 CaaS 之上搭 PaaS 已经简单到「可以当作本科生的计算机作业」，于是垂直领域的专家会自己做出贴合该场景的 PaaS，而通用平台做不到这种贴合度。
- 分层带来的是**可混搭**：naming、discovery、打包由 CaaS 统一提供，多个 PaaS 可以部署在同一套容器基础设施上，每个应用挑选最合适的 PaaS，必要时直接落回原生 CaaS。
- 同一天 Azure Container Service 上的 Kubernetes 正式 GA；Windows 集群进入预览，ACS-Engine 还在做混合集群。

## 导读

这是一篇观点文，作者是 Kubernetes 的联合创始人之一，讨论的是 PaaS 与容器编排之间的关系会怎么演化。它的论证很干净：先列出传统 PaaS 承诺的三件事，再指出这三件事今天都已经由容器镜像、Deployment、ReplicaSet 和 Service 完成，那 PaaS 还剩下什么？答案是「有主张的开发者体验」——而这部分之所以一直被做得很通用，是因为会做 PaaS 的人往往不是垂直领域的专家。现在 CaaS 把基础设施那一层吃掉了，做 PaaS 的门槛降到很低，垂直专家就能做出真正贴合场景的平台。文章最后回到产品消息：Azure Container Service 上的 Kubernetes GA、Windows 集群预览。读完你能说清楚 PaaS 和 CaaS 各自该负责什么，以及为什么它们不是替代关系。

---

容器正在彻底改变人们构建、打包和部署软件的方式。但常被忽略的是，它们也在彻底改变人们构建「用来构建、打包和部署软件的那些软件」的方式。（这句话读两遍也没关系……）今天，以及在明天 [Container World](https://tmt.knect365.com/container-world/) 的一场演讲中，我要看一看 Kubernetes 这样的容器编排器如何构成下一代平台即服务（PaaS）的基础。我特别感兴趣的是，[Azure Container Service](https://azure.microsoft.com/en-us/services/container-service/)、[Google Container Engine](https://cloud.google.com/container-engine/) 以及其他[托管方案](https://kubernetes.io/docs/getting-started-guides/#hosted-solutions)这样的云上容器即服务（CaaS）平台，如何正在成为 PaaS 所依赖的新基础设施层。

要看清这一点，重要的是先想想传统上由 PaaS 平台提供的那组服务：

- 源码与可执行产物的打包与分发
- 可靠、零停机的软件版本发布
- 自愈、自动扩缩容、负载均衡

看这份清单就会发现，这些传统「PaaS」角色中的大部分现在已经被容器接手了。容器镜像和镜像构建工具成了打包应用的方式。[容器 registry](https://kubernetes.io/docs/user-guide/images/#using-a-private-registry) 成了把应用分发到世界各地的方式。可靠的软件发布通过编排器概念实现，比如 Kubernetes 里的 [Deployment](https://kubernetes.io/docs/user-guide/deployments/#what-is-a-deployment)；而服务自愈、自动扩缩容和负载均衡，都是应用在 Kubernetes 中通过 [ReplicaSet](https://kubernetes.io/docs/user-guide/replicasets/#what-is-a-replicaset) 和 [Service](https://kubernetes.io/docs/user-guide/services/) 部署后天然具备的性质。

那么 PaaS 还剩下什么？PaaS 会被容器即服务取代吗？我认为答案是「不会」。留给 PaaS 的那一块，恰恰从一开始就是 PaaS 最重要的部分，也就是**有主张的开发者体验**。

> 💡 **译注**：opinionated（有主张的）在这里不是贬义，而是指「平台替你做决定」。通用基础设施把选择权全部交给用户，代价是每个团队都要自己拼装约定；而一个「有主张」的平台会规定目录结构、构建方式、配置模型，用约束换取开箱即用的效率。文章的核心论点正是：这类约束无法被 CaaS 通用化，所以它才是 PaaS 真正的护城河。

除了我上面列出的那些通用能力之外，PaaS 最重要的部分一直是：它的开发者体验与应用框架如何让开发者在平台边界之内变得更高产。PaaS 让开发者能在一小时之内，从笔记本上的源码走到一个全球可扩展的服务。这非常强大。

然而在传统 PaaS 的世界里，构建 PaaS 基础设施本身——也就是用户软件所运行其上的那层软件——需要很强的分布式系统技能与经验。因此，PaaS 往往是由分布式系统工程师而不是某个垂直开发者体验的专家来构建的。这意味着 PaaS 平台倾向于做成通用基础设施，而不是瞄准特定垂直场景。最近我们看到这种情况开始变化：先是有瞄准移动 API 后端的 PaaS，后来有瞄准「函数即服务」的 PaaS。但这些产品仍然是直接构建在裸基础设施之上的。

更近一些，我们开始看到这类平台构建在容器基础设施之上。以「函数即服务」为例，至少有两个（很可能更多）运行在 Kubernetes 之上的开源实现（[fission](https://github.com/fission/fission) 和 [funktion](https://github.com/funktionio/funktion/)）。这个趋势只会继续。在容器即服务之上构建一个平台即服务已经简单到你可以把它当作本科计算机课程作业布置出去。这种开发上的容易，意味着在某个垂直领域（比如跑三维仿真的软件）有专门知识的个人开发者能够、也将会构建面向该垂直体验的 PaaS 平台。反过来，通过瞄准这样狭窄的体验，他们会做出与该垂直场景完美契合的体验，让自己的方案在那个目标市场里极具吸引力。

这就引出了下一代 PaaS 构建在容器即服务之上的另一个好处：它把开发者从「必须对某个 PaaS 平台 all-in」的选择中解放出来。当 PaaS 叠在容器即服务之上时，基础功能（naming、discovery、打包等）都由 CaaS 提供，因此对部署在该 CaaS 之上的多个 PaaS 而言是共通的。这意味着开发者可以混搭：把多个 PaaS 部署到同一套容器基础设施上，为每个应用挑选最适合它的那个 PaaS 平台。同样重要的是，如果原生 CaaS 基础设施更适合某个应用，他们也可以选择「下沉」到那一层。把基础设施层从 PaaS 身上卸下来，让 PaaS 得以多样化、瞄准特定体验而不必担心太窄。体验变得更聚焦、更有力，而由于构建在容器即服务之上，同时也更灵活。

下图是这套分层关系——CaaS 吃掉的是通用基础设施职责，PaaS 留下的是垂直化的开发者体验：

![PaaS 与 CaaS 不是替代关系：打包分发、可靠滚更、自愈扩缩容与负载均衡下沉到 CaaS 成为共通能力，PaaS 专注于某个垂直场景的开发者体验，多个 PaaS 可共享同一套 CaaS。](/images/posts/kubernetes/141-caas-the-foundation-for-next-gen-paas/01-paas-on-caas.svg)

Kubernetes 是下一代应用、PaaS 以及更多东西的基础设施。正因如此，我对我们今天的[公告](https://azure.microsoft.com/en-us/blog/kubernetes-now-generally-available-on-azure-container-service/)感到非常兴奋：Azure Container Service 上的 Kubernetes 已经正式可用。当你把下一代应用部署到 Azure 时，无论是在 PaaS 上还是直接部署在 Kubernetes 上（或者两者都有），你都可以把它部署到一个受管、受支持的 Kubernetes 集群上。

此外，因为我们知道 PaaS 和软件开发的世界本身是混合的，我们也很高兴宣布 [Azure Container Service 中的 Windows 集群](https://learn.microsoft.com/en-us/azure/container-service/container-service-kubernetes-walkthrough)进入预览。[ACS-Engine](https://github.com/Azure/acs-engine) 中的[混合集群](https://github.com/Azure/acs-engine/blob/master/docs/kubernetes/windows.md)也正在开发中，我们期望在未来几个月内让它正式可用。

看到容器和容器即服务如何改变计算的世界，我非常激动；我确信，对于未来数月乃至数年将要发生的这场变革，我们现在才只是刚刚触及表面。

- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- [下载](http://get.k8s.io/) Kubernetes
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- **判断一个平台该不该存在，看它是否还提供别人提供不了的东西。** 打包分发、滚动发布、自愈扩缩容这些能力被容器生态标准化之后，PaaS 的价值只剩「有主张的开发者体验」——而这一块无法被通用化。
- **CaaS 不是 PaaS 的替代品，是它的地基。** naming、discovery、打包这些基础能力上移到 CaaS 之后，多个 PaaS 可以并存于同一套集群，应用按需选择层级，必要时直接落回原生 Kubernetes。
- **门槛下降会带来垂直化。** 过去做 PaaS 需要分布式系统专长，做出来的平台只能通用；现在做 PaaS 的成本低到可以在教学里当作业，垂直领域专家就能做出贴合自己场景的平台。
- **「有主张」本身就有代价。** 面向特定体验的 PaaS 一定会在某些维度上限制你的选择；分层方案的意义在于，这种限制是可退出的——你可以只用一个 PaaS 的一部分，或者干脆绕过它。
- 一句话：容器把「怎么跑」变成了公共品，于是平台竞争的焦点回到了「为谁而做、做什么取舍」。
