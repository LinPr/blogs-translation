# 如何拿下 KCNA（Kubernetes and Cloud Native Associate）认证考试

> 原文标题：How to ace (KCNA) Kubernetes and Cloud Native Associate exam
> 原文链接：https://www.cncf.io/blog/2024/10/23/how-to-ace-kcna-kubernetes-and-cloud-native-associate-exam/
> 发布日期：2024-10-23

---

## 核心要点

- KCNA 是 CNCF 首门**纯多选题**认证：**90 分钟 60 题**，及格线 **>75%**，考试费 **250 美元**，黑五或 KubeCon 前后常打折。
- 五大考纲域及权重：Kubernetes 基础 **46%**、容器编排 **22%**、云原生架构 **16%**、云原生可观测性 **8%**、云原生应用交付 **8%**——Kubernetes 基础一门就占了近一半。
- 作者给出的难度排序是 **KCNA / CGOA / CKAD / PCA / KCSA / CKA / CKS**，KCNA 是全链条里最容易的一门，定位是 pre-professional。
- 考务上最关键的一条：**提前 30 分钟进入 PSI 流程**做证件与房间预检；遇到没把握的题先标记复查，因为后一题有时会顺带提示前一题。
- 备考核心是四样东西：本地 Minikube/KinD 集群、`kubectl` 手感、Kubernetes 官方文档、以及 Linux Foundation 的免费入门课。
- 交卷后 **24 小时**出成绩；新考试没有成熟教程，Google 搜出来的题库和速成班多半是骗局。

## 导读

这篇文章解决的问题很具体：一个已经听说过容器、Docker、云原生、Kubernetes 这些词，但不知道从哪里下手的人，该怎样用一门入门级认证把知识体系搭起来。作者 Giorgi Keratishvili 是 KCNA 的首批 beta 测试者，他把考纲五个域的权重、题型与监考流程、以及每个域该补什么知识点全部拆开讲了一遍。读完你能得到一份可执行的备考路线：先装一个本地集群练 `kubectl`，再按 46% 的 Kubernetes 基础优先补课，最后用免费仓库和官方文档收口。

---

## 引言

如果你在 IT 行业干过**过去十年**，大概率听过**容器**、**Docker**、**云原生**这些词，甚至可能听过 **Kubernetes**，然后心里想：这些**流行词**到底是什么意思，我该从哪里开始学？那么亲爱的朋友，系好安全带——我们要借助 CNCF 的**入门级认证**，一头扎进容器与 Kubernetes 的世界。这门认证是个非常好的**切入点**，目标就是对新手上友好，它也是 Linux Foundation 推出的第一门**纯多选题**形式考试。我在这门考试首次亮相时有幸成为第一批 **beta 测试者**，这篇博客会分享备考资料以及考试的整体风格，帮你通过考试并打下基础知识。

## 谁应该考这门认证？

这门认证的目标，是以**厂商中立**（vendor-neutral）的方式，让考生掌握实施容器**最佳实践**的**基础知识**，并给他们一个去探索其他云原生生态的起点——它被定位为进入整个云原生世界的第一步，因此并不打算把它做得特别难。

和其他认证相比，我会说它是最容易的一门，但它仍然属于 pre-professional（专业前）难度，是在挑战 CKAD 或 CKA 之前检验自己知识水平的好方式。就我个人感受，难度顺序是这样的：**KCNA/CGOA/CKAD/PCA/KCSA/CKA/CKS**。需要提醒一点：我考的时候已经通过了好几门 Kubernetes 考试，而且当时备考几乎找不到教程或博客可参考，只有一些看起来就很可疑、很像骗局的题库（dumps），所以千万别上当。下面我会列出目前所有能帮上忙的新课程与资料。

至于哪些人最该考：**SysAdmin / Dev / Ops / SRE / 管理者 / 平台工程师**，或者任何在生产环境上做事的人——懂一点基础安全永远是好事；还有就是想成为 **kubestronaut** 的同学 😉，这个我们下篇博客再聊……

> *KCNA 是一门 pre-professional 认证，面向有兴趣通过展示对 Kubernetes 基础知识和技能的掌握、进而迈向专业级别的考生。这门认证非常适合正在学习云原生技术的学生，或有意从事云原生技术工作的考生。*
>
> *获得 KCNA 认证意味着你确认了对整个云原生生态的概念性理解，尤其是围绕 Kubernetes 的部分。KCNA 考试旨在让考生具备使用云原生技术工作的能力，并继续考取其他 CNCF 认证，包括 KCSA、CKA、CKAD 和 CKS。*
>
> *KCNA 将检验考生对 Kubernetes 与云原生技术的基础知识，包括如何用基础 kubectl 命令部署应用、Kubernetes 的架构（容器、Pod、节点、集群）、对云原生全景与各项目（存储、网络、GitOps、Service Mesh）的理解，以及云原生安全原则。*

另见 CNCF 的 [Cloud Native Trail Map](https://github.com/cncf/landscape#trail-map)。

## 考试形式与 PSI 监考注意事项

所以我们已经准备好部署 vanilla 集群、搭出高可用环境、并在快速交付的世界里大干一场了？先别急，走到那一步还有很长的路。首先得弄清楚：和 **CKAD**、**CKA**、**CKS** 等相比，这是一门什么样的考试。这是 CNCF 首次采用多选题形式，而与其他**多选题**考试相比，我认为它处于容易的水平，并被划为 pre-professional 级别，与 **KCSA/PCA/CGOA** 同级。

考试在线进行，监考方式与其他 Kubernetes 认证类似，由 PSI 承办。作为一个在 PSI 上考过 15 场以上考试的人，我可以说每次都是一段新旅程。**我强烈建议提前 30 分钟进入考场流程**，因为要先做证件预检，还要检查你所在的房间是否符合考试要求。请务必看这两份材料：[**考试规则**](https://docs.linuxfoundation.org/tc-docs/certification/lf-handbook2/exam-rules-and-policies) 和 [**PSI 门户使用指南**](https://docs.linuxfoundation.org/tc-docs/certification/lf-handbook2/taking-the-exam)。

你有 **90 分钟**回答 **60 道题**，这个时间量通常被认为足够，**及格线**是 **>75%**。要做好遇到一些相当刁钻题目的准备。我标记了好几道题留待复查，也建议你这么做，因为有时下一道题里能发现上一道题的提示或部分答案，这样你就能回头参考。价格方面，考试费 **250 美元**，但**经常**能碰到**折扣**，比如**黑五**促销，或者 KubeCon、Open Source Summit 等 CNCF 活动临近的日期。

{{< figure src="/images/posts/cncf/985-how-to-ace-kcna-kubernetes-and-cloud-native-associate-exam/01-exam-flow.svg"
    caption="KCNA 考务节奏：真正容易踩坑的不是答题本身，而是开考前的证件与房间预检窗口，以及「先标记、后复查」的答题习惯。" >}}

上图把考务环节按时间顺序串了起来，可以看出真正的风险点集中在开考前那半小时。

## 学习路径

到这里我们已经清楚自己报了名、准备好投入时间训练了，但该从哪里开始？考这门之前，我已有不错的 Kubernetes 与生态经验，也考过 CKA，但备考过程依然学到了不少东西。

乍看之下这份清单可能显得太简单太容易，但我们必须先学 Kubernetes 的基础，才能理解架构、核心组件、4C 这类更高层的概念。

### 拆解考试域与能力项

```
**Kubernetes Fundamentals 46%**
    Kubernetes Resources
    Kubernetes Architecture
    Kubernetes API
    Containers
    Scheduling

**Container Orchestration 22%**
    Container Orchestration Fundamentals
    Runtime
    Security
    Networking
    Service Mesh
    Storage

**Cloud Native Architecture 16%**
    Autoscaling
    Serverless
    Community and Governance
    Roles and Personas
    Open Standards

**Cloud Native Observability 8%**
    Telemetry & Observability
    Prometheus
    Cost Management

**Cloud Native Application Delivery 8%**
    Application Delivery Fundamentals
    GitOps
    CI/CD
```

## 云原生与 Kubernetes

一共有 5 个关键**支柱**（关键考试域见[这里](https://training.linuxfoundation.org/certification/kubernetes-cloud-native-associate/)）。下面展开一些细节，帮你的学习找到方向：

> 💡 **译注**：权重表的用处不只是「知道考什么」，而是决定时间分配。Kubernetes 基础 46% 意味着它单独一门就接近一半分数，所以复习顺序应该是先吃透 Pod/Deployment/Service/`kubectl`，再去看 Service Mesh、Serverless 这些只占个位数的边缘域——顺序反了，边际收益会非常低。

## 五个关键支柱

- **Kubernetes 基础**——考试默认你摸过 Kubernetes，并对所有活动部件有较好的理解。这意味着复习 Kubernetes 架构、以及那些协同起来才让容器编排如此强大的组件，极其重要。控制面侧的关键是 CoreDNS、Kube-API、Kube-Scheduler 和 Kube-controller；工作节点侧的关键是 Kube-proxy、Kubelet 和一个 CRI。考试还默认你在**非生产**的 K8S 集群上玩过。
  到这一步你可能会问：怎么才能做到？大多数家用 PC 都能用 [Minikube](https://minikube.sigs.k8s.io/docs/start/) 或 [KinD](https://kind.sigs.k8s.io/) 在本地跑 Kubernetes。我强烈建议二选一玩起来，并熟悉 **kubectl** 命令行。
  在一个 Kubernetes 集群里，有 *Pod、Deployment、DaemonSet、StatefulSet* 和 *Service* 等一批资源，让应用能跑起来并可被访问。[例如 ZooKeeper 就是一个使用 StatefulSet 运行的无头 Service](https://kubernetes.io/docs/tutorials/stateful-application/zookeeper/)。
  你可能想深入看看一个 Pod 的 YAML 由哪些构造组成，也想弄清楚 Pod 为什么是*不可变*的。再看看现在有哪些 Deployment 策略，比如 *RollingUpdate*。Service 是集群内南北向或东西向通信的入口，主要有 *NodePort*、*ClusterIP*、*LoadBalancer* 和 *ExternalName* 几种类型，值得逐一弄清它们各自做什么、以及几个典型用例。
  这里动手环节特别有用，因为考试会检验你操作这些东西的知识。注意，这不是一门面向生产的考试。
  既然这一域在考试里权重这么高，建议过一遍 Kubernetes 快速入门课程（我在下面会给出链接）。
  记住，Kubernetes 可以用 *Custom Resource Definition* 扩展。虽然安全不是这门考试的主线，但要掌握 ***4C：Code、Container、Cluster、Cloud***。
- **容器编排**——这一节比上一节更通用一些，因为 K8S 并不是唯一的容器编排平台。话虽如此，本节更关注那些协同起来让容器编排成为可能的部件。应用平台会具备容器运行时、网络、安全、存储，以及扩展的代理与可观测能力，以提升管理、维护和扩缩应用的体验。想想 CNI（Container Networking Interface）、CSI（Container Storage Interface）或 CRI（Container Runtime Interface）这些东西。去看看 Istio 和 LinkerD 这类 Service Mesh 技术——它们给应用容器加一个 sidecar 代理，代替应用处理连接请求。
  花时间研究 [*Containerd*](https://containerd.io/) 和 CRI-O 这类 CRI 实现。
  认证与授权是另外两个值得复习的领域，因为 *OpenID-Connect* 和 *Open Policy Agent（OPA）* 用得越来越频繁。
- **云原生架构**——这部分聚焦于 *Autoscaling* 和 *Serverless* 这类技术如何提供控制成本的机制，以及如何为应用的部署与管理提供更灵活的方式。此外，值得深入了解 CNCF 是如何构建的：从社区到工作组再到 SIG。还要提一句：各种岗位都会用到云原生技术，也都要做决策。例如 *Site Reliability Engineer* 常常负责确立 ***SLI/SLO/SLA***。
  最后，CNCF 里有一批开放标准，Open Container Initiative（OCI）就是其中之一。
- **云原生可观测性**——这一节篇幅不大，但有一批可观测性与日志工具，用来精准定位 K8S 集群中应用的问题。大多数使用 K8S 的环境可能会用 *Prometheus* 和 *Grafana* 做指标、数据可视化和热力图。另外 *Jaeger* 和 *Zipkin* 可能被用于*链路追踪*，以及查看某条 trace 里的 *Span*。
  此外，管理 Kubernetes 与云原生的成本已成为重要的业务问题。这可能关乎计算资源的有效利用（扩容、以及缩到零），以及用 *CronJob* 为工作负载设定运行时间表。
- **云原生应用交付**——这一小节的焦点是应用交付原则，更具体地说，是 GitOps、蓝绿发布、金丝雀发布这类主题，以及你在云原生环境里可能用到的工具。花时间复习 ArgoCD 和 FluxCD，理解它们如何帮助在 Kubernetes 中实现持续集成与持续交付（CICD）。

## 关键学习资料

你可以通过以下 GitHub 仓库自由探索和学习 KCNA 认证及相关主题——这些是我用过的；当然，Kubernetes **官方文档**是我们最好的朋友，Linux Foundation 也有很好的课程。

- <https://training.linuxfoundation.org/training/introduction-to-kubernetes/>
- <https://github.com/walidshaari/Kubernetes-and-Cloud-Native-Associate>
- <https://github.com/moabukar/Kubernetes-and-Cloud-Native-Associate-KCNA/tree/main>
- <https://kube.academy/>
- <https://kubernetes.io/docs/home/>
- <https://www.edx.org/learn/linux/the-linux-foundation-introduction-to-linux>
- <https://www.edx.org/learn/cloud-computing/the-linux-foundation-introduction-to-cloud-infrastructure-technologies>

如果想要结构化、体系化的 KCNA 备考，可以考虑投入这些付费课程：Kodekloud、Exam PRO、Oreilly；另外多用 Kim Wüstkamp 的 Kubernetes playground（killercoda）练手——他的内容我在备考 CKS/CKAD/CKA/LFCS 时用得很多，确实有用，我推荐。另外**我强烈建议不要点开 Google 搜索结果里弹出的每一门课**，因为这是新考试，骗局特别多。

- [Kubernetes and Cloud-Native Associate (KCNA)](https://kodekloud.com/courses/kubernetes-and-cloud-native-associate-kcna/)——来自 KodeKloud
- [Kubernetes and Cloud Native Associate (KCNA)](https://app.exampro.co/student/journey/kcna)——来自 Exam Pro，或[其 YouTube 频道](https://www.youtube.com/watch?v=AplluksKvzI&t=23521s)，两边都免费

## 结论

这门考试在其他认证中并不算容易，我会这样排序：KCNA/CGOA/CKAD/PCA/KCSA/CKA/CKS。考完之后，**24 小时内**你会收到评分，通过后整体感觉相当满足。希望这篇内容对你有帮助 🚀

---

## 总结

- **权重决定顺序**：46% 在 Kubernetes 基础，22% 在容器编排，两者合计 68%；把时间按这个比例分配，比平均用力有效得多。
- **动手比背书重要**：KCNA 是纯多选题，但考点围绕「你在集群上做过什么」，Minikube/KinD + `kubectl` 手感是底层支撑。
- **考务细节别忽略**：提前 30 分钟进 PSI、备好证件与房间环境；90 分钟 60 题时间充裕，留出标记复查的时间。
- **难度定位要想清楚**：KCNA 是 pre-professional，适合作为 CKAD/CKA 之前的体检；若目标是 CKS 这类生产向认证，KCNA 只是起点不是终点。
- **资料只认官方与开源**：Kubernetes 官方文档 + Linux Foundation 免费课 + 两个 GitHub 仓库已足够覆盖考纲，付费课是加分项，题库类站点基本是陷阱。
