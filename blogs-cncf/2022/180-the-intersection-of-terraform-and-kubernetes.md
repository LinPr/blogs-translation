# Terraform 与 Kubernetes 的交界地带

> 原文标题：The intersection of Terraform and Kubernetes
> 原文链接：https://www.cncf.io/blog/2022/02/01/the-intersection-of-terraform-and-kubernetes/
> 发布日期：2022-02-01

---

## 核心要点

- Terraform 管云资源与集群的生命周期，Kubernetes 管容器工作负载的生命周期，两者只在「用文件声明期望状态」这一层重叠，谁也不替代谁。
- 三种组合范式：Terraform 只开通集群、应用交给 YAML；用 Terraform Kubernetes provider 连应用一起部署；用 Terraform Kubernetes operator 反过来在集群里管云资源。
- provider 更适合较简单的应用部署场景，因为它并非为 Kubernetes 专门打造；operator 适合已经把 Kubernetes API 当作 IT 环境核心 API 的团队。
- 真正的选型分界线是管理复杂度：每多一种工具与运行模型，就多一批集成点要维护，私有云 + 公有云混合时尤其明显。
- 作者的建议是「可调扳手」式思路——用一种接口覆盖尽量多的任务，而不是给每种任务配一把专用扳手。

## 导读

这篇文章要回答的是：Terraform 和 Kubernetes 都靠「写文件描述想要的状态」来工作，那到底该让谁管谁？作者的结论是两者是分层关系而非竞争关系——Terraform 负责把基础设施和集群本身造出来，Kubernetes 负责让容器化应用在集群里持续运行。文章给出了三种组合范式，并逐一说明边界模糊之后复杂度从哪里来。读完你能为自己的团队挑一条清晰的交接线，也能判断「用 Terraform 一把梭」在什么场景下会变成负担。

---

无论身处哪个行业、哪个市场，全球企业都处在云之旅的某个阶段，终点是数字化转型。使用云计算（私有云与公有云）是加速应用开发、达成业务目标的核心策略之一。

与此同时，IT 组织与从业者在工具层面被轮番轰炸，纠结于如何做出正确选择，以及选完之后如何把这一切都管好。想想那个经典画面：一个人同时转太多盘子，哪个都不能掉。这就是当下的处境。

这正是 Terraform 与 Kubernetes 登场的地方。

我们先看这两个工具各自落在什么能力位置上，再看它们在哪里重叠，以及怎样才能最好地对接。

## 先看一眼 Terraform

[Terraform](https://www.terraform.io/) 是一款开源的基础设施即代码软件工具，它提供一致的命令行界面（CLI）工作流，可管理数百种云服务。Terraform 用来开通和管理云资源，无论是公有云（如 AWS、Azure、Google Cloud Platform）还是本地环境（如 VMware vSphere、Nutanix、OpenStack）。它帮助开发者与 IT 运维团队管理自己的资源，无论是虚拟机、database-as-a-service 还是 serverless 应用。

通过使用声明式语言与庞大的第三方技术提供方生态，Terraform 能从代码角度获得软件开发流程的全部好处。采用 GitOps 这类实践——用基础设施即代码加软件开发最佳实践来自动化 IT 基础设施——可以让云资源管理更顺畅，而不必由管理员手动打开用户界面或敲一条 CLI 命令。

## 再看一眼 Kubernetes

[Kubernetes](https://kubernetes.io/docs/concepts/overview/what-is-kubernetes/) 是一个可移植、可扩展的开源平台，用于管理容器化工作负载与服务，支持声明式配置与自动化。它主要被视为容器编排平台，设计目标是帮助应用开发团队加速开发、提升应用弹性。

Kubernetes 通常使用所谓的 manifest 来配置资源或把应用部署进集群，这些 manifest 用 YAML（*yet another markup language* 的缩写）文件定义。正是这一点让开发者与运维团队能把容器化应用部署到一个健壮的平台上，由平台负责容器化应用的调度与弹性。

## Terraform 与 Kubernetes 的交界处

两者都用配置文件或代码来做编排。它们在范围上有所重叠，但一个并不是另一个的替代品。它们可以协同工作，构成一套全栈部署方案。下面看几种不同的范式。

### 范式一：用 Terraform 开通 Kubernetes 集群，再跑容器化工作负载

Terraform 可以用来开通 Kubernetes 集群，无论是本地、公有云，还是公有云厂商的托管 Kubernetes 服务。这个场景发挥的正是 Terraform 管理云资源的价值，只是它擅长之事的一次自然延伸。

从应用视角看，这里存在一次交接：集群已就绪，接下来该从交互与管理的角度使用 Kubernetes 的各种构造了。YAML manifest 就在这里登场——把应用部署到由 Terraform 开通好的集群里。

### 范式二：用 Terraform Kubernetes provider 做管理与应用部署

当你用 Terraform 与 Kubernetes 集群交互、把应用部署到该集群里时，边界开始模糊，复杂度随之上升。这种做法意味着你在用 Terraform 既管云资源、又开通集群、还部署 Kubernetes 应用。Terraform Kubernetes provider 通常用于较基础的应用部署场景，因为它的设计目标更偏向另一组能力，而不是一件纯粹的 Kubernetes 专用工具。

### 范式三：用 Terraform Kubernetes operator 从 Kubernetes 侧开通和管理云资源

Terraform Kubernetes operator 让边界更加模糊：它让开发者与 IT 运维团队用 Kubernetes manifest 通过 Terraform 部署云基础设施。与 provider 模式类似，这种做法同样意在收敛交互点，把 Kubernetes manifest 当作主要接口。对于已经开始把 Kubernetes API 当作自身 IT 环境核心 API 的团队或组织，这个模式是合理的。

{{< figure src="/images/posts/cncf/180-the-intersection-of-terraform-and-kubernetes/01-control-plane-direction.svg" caption="两种范式差在控制面方向：provider 是 Terraform 向下伸手进集群，operator 是把 Terraform 搬进集群、由 Kubernetes API 统一入口。" >}}

> 💡 **译注**：之所以会有上面这条边界，是因为两个工具的执行模型根本不同。Terraform 是「apply 一次」的 push 模型：它算出一份 diff，调 API 把资源改到位，然后退出；状态记在 state 文件里，没人 apply 就不会自己收敛。Kubernetes 的控制器是常驻的 reconcile 循环，它盯着实际状态，一有偏离就自己纠回来。所以把应用交付交给 Kubernetes 是顺理成章的——它本来就是干这个的；反过来让 Terraform 管集群里的应用，等于用一把一次性的推子去追一个持续变化的目标。

## 简化管理决定了工具选择

多数组织一直在寻找简化管理的办法，而不是扎进去学 50 种工具。可以用挑工具的思路类比：选一把可调扳手，足够高效地应付一堆不同任务；而不是从一大堆扳手里挑，每一把都为某个特定任务或尺寸定制。

这种「简化工具箱」的比喻，正是用 Terraform 与 Kubernetes 集群对接时的思路。只不过在实践中，组织往往不得不混合使用多种工具与运行模型才能达成目标。如果再把承载工作负载的目标端点叠加上去——通常是私有云与公有云的混合——这场讨论会更复杂。

## 让复杂变简单

数字化转型这个词到现在最好别提了；但它真正的含义是：用软件开发的实践与流程，帮助企业在新的方向上竞争并增长收入。达成这个结果可能是个复杂话题，会引发 IT 组织一些复杂的讨论与选择。

Morpheus 的强项在于能与各种应用部署工具、模型和范式交互对接，包括把 Terraform 与 Kubernetes 用到最优。

**CTA**

想看看 [Morpheus](http://www.morpheusdata.com/) 如何把复杂变简单，[现在就预约演示](https://morpheusdata.com/demo-morpheus)。

---

## 总结

- **分层而非替代**：Terraform 的职责终止于「集群存在且可用」，Kubernetes 的职责开始于「应用在集群里持续运行」。把这条交接线画清楚，两边的工具都能各用其所长。
- **范式一最稳**：Terraform 开通集群 + YAML/manifest 交付应用，是三者中边界最清晰、工具链最成熟的组合，也是大多数团队的默认答案。
- **范式二适合轻量场景**：Terraform Kubernetes provider 能做基础部署，但它不是 Kubernetes 专用工具，复杂的工作负载编排、滚动策略、健康检查容易撞到抽象层的能力天花板。
- **范式三需要前提**：Terraform Kubernetes operator 把 Kubernetes API 当作唯一入口，收益是团队只需学一套接口，代价是云资源的变更要经过集群里的控制器，集群本身成了关键路径。
- **容易踩的坑**：把「能不能做」当成「该不该做」。三种范式在技术上都可行，选择依据是团队要维护多少套运行模型；工具越少，出错面越小。
- 一句话：让 Terraform 造房子，让 Kubernetes 管住在房子里的人。
