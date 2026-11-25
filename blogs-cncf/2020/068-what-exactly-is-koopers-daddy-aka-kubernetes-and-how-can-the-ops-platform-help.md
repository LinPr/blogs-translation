# Kubernetes 到底是什么，The Ops Platform 又能帮上什么忙

> 原文标题：What exactly is "Kooper's Daddy" aka Kubernetes and how can The Ops Platform help
> 原文链接：https://www.cncf.io/blog/2020/06/02/what-exactly-is-koopers-daddy-aka-kubernetes-and-how-can-the-ops-platform-help/
> 发布日期：2020-06-02
> 原文作者：Benjamin Slater（CTO.ai 工程副总裁，原文发布于 CTO.ai）

---

## 核心要点

- Kubernetes 的本质是**容器编排器**：它给你一个统一的入口，让你访问集群里散布在多台机器上的所有服务，而不必关心某个服务具体跑在哪台机器上。
- 从「SSH 进 EC2 → `git pull` → 重启进程 → 祈祷」变成一条 `kubectl apply -f deployment.yaml`，最大的变化不是命令变短，而是更新以**滚动方式**逐个替换实例，不再有一次性全停的停机窗口。
- 「要几份实例」是 `deployment` 里的副本数字段；「流量涨了怎么办」交给 autoscaling 设上限，让 Kubernetes 在区间内自行增减。
- 服务数量的上限不是逻辑限制而是**节点容量限制**：集群负责决定 pod 落在哪个 node 上，node 装满了就加节点，所以真正的天花板是预算。
- 建集群这件事，三大云的官方路径都能走通，但都把 VPC、`kubectl`、节点互通这些细节暴露给了用户；`eksctl`、`gcloud`、`az` 各能用一两条命令起一个带合理默认值的托管集群。
- CNCF 生态里的托管方案之外，作者介绍了他所在公司的 The Ops Platform（`eks Op` / `gke Op` / `k8s Op`），把建集群和日常维护做成问答式流程，能在终端和 Slack 里跑。

## 导读

这篇回答的是「Kubernetes 到底解决什么问题，值不值得我在日常开发里用它」。作者没有堆概念，而是先摆出旧的 SSH 部署七步流程，再对照 `kubectl apply` 一条命令的滚动更新，把「编排」这个词落到具体的停机窗口和实例数量上。之后他横向过了一遍 AWS EKS、GCP GKE、Azure AKS 的建集群路径，最后介绍自家平台如何把这些步骤包装成问答。读完你能判断 Kubernetes 在你的场景里对应的是哪几件具体的事，也能知道起一个托管集群最少需要几条命令。

---

很抱歉用了这么荒谬的标题，但每次我们在 Zoom 通话里说出「Kubernetes」这个词，它的文字转录都会变成「Kooper's Daddy」。这样的黄金机会我实在不忍心放过，而且它恰好能顺滑地引到正题——「Kubernetes 到底是什么？」。那就废话少说。

技术黑话大杂烩里最新的成员之一就是 Kubernetes。它被到处乱抛：「Kubernetes 这个、Kubernetes 那个，你到底部署不部署啊兄弟？？？」，但它究竟是什么意思，你该不该在日常软件开发工作中用它？**剧透预警：**你可能不会直接跟它打交道，但你的 DevOps 团队应该会，或者至少该开始考虑它了——除非你很喜欢每周一下午三点开「作战室」做发布。

Kubernetes 是由 Google 构建并支持的 DevOps 软件开发工具，让团队能简化分布式系统中更新与服务的部署管理。呼，一堆技术词。简单说：那种为了支撑你所有正在运行的容器而必须有一台巨型 Amazon 计算实例的日子已经过去了（更糟的情况是，因为你多加了几个服务、好让用户 `John_63_xyz` 能看到他的仪表盘，于是你不得不搞好几台一模一样的巨型机器各装一份……但你懂我的意思）。如果你对「容器」是什么还卡着，我强烈建议先读一读 Docker 的[这篇文章](https://www.docker.com/resources/what-container)，然后再回来。

运行容器化代码的好处数不胜数，而且这种做法在业界早已确立，所以我就不展开细节了。回到 Kubernetes 是什么：它是一个用于**容器编排**的工具。也就是说，它是一个统一的参照点，你可以「跟它说话」来访问跑在你 Kubernetes 集群上的**任何**服务——即使那些服务分布在不同机器上。

## Kubernetes 到底为我做了什么？？？

一切，至少对部署与维护需求而言是这样……从历史上看（不是指 ftp），部署流程大致长这样：

1. 代码评审通过，改动合并进 master
2. ssh 进那台放着应用 git 仓库的 Amazon EC2 实例
3. cd 进你的项目目录
4. 按 ^C 停掉应用
5. `git pull origin master`
6. 敲下应用启动命令
7. 祈祷它能跑起来 🤞

这些年，随着 Docker 和 docker-compose 的出现，流程有所改善——现在跑的是应用的镜像容器（如果看懵了，去读[这篇 Docker 文章](https://www.google.com/search?client=firefox-b-d&q=vim+color+schemes)），而不是裸金属上的应用本身，但步骤仍然和上面一样。

另一种做法是：如果用 Kubernetes，你可以执行 `kubectl apply -f {deployment yaml}`，直接作用于 deployment yaml 里指定类型的所有机器上的所有服务，并从你本地机器应用新镜像（取决于你为连接集群所设置的权限）。除了只有一行之外，它还以**滚动（rollout）**方式应用更新——也就是说，它一边应用新改动，一边逐个关停旧服务。

下图对比这两条部署路径的差别：

{{< figure src="/images/posts/cncf/068-what-exactly-is-koopers-daddy-aka-kubernetes-and-how-can-the-ops-platform-help/01-compare.svg" caption="旧做法的停机窗口等于「停掉进程」到「新进程就绪」之间的全部时间；声明式做法把更新拆成逐个实例的替换，任何时刻都有实例在提供服务。" >}}

> 💡 **译注**：为什么一条 `kubectl apply` 就能替代那七个步骤？关键在于 Kubernetes 采用**声明式**模型：你提交的是「我要 N 个副本、镜像是这个 tag」这样的期望状态，而不是「先停、再拉、再起」这样的操作序列。控制面里的 controller 会持续把实际状态朝期望状态收敛，滚动更新正是这个收敛过程的副产物——它先起新 Pod、健康检查通过后再摘掉旧 Pod，所以服务不中断。这也解释了为什么 `kubectl apply` 可以反复执行：幂等性来自「对齐期望状态」这件事本身，而不是命令层面的特殊处理。

### 这挺好，但如果我要加一个这个集群里没定义的新服务呢？

简单，为新服务写一个新的 deployment yaml 文件，然后跑 apply 命令。

### 如果我需要同一个服务的多份实例呢？

更简单。每个服务（称为一个 deployment）都有一个 pod 数量字段，代表正在运行该应用的「服务实例」数。把这个值设成大于 1 就行；更好的做法是设置 autoscaling 上限，即你希望同时运行的最大实例数，然后让 Kubernetes 根据流量自动增减实例。

### 我能运行的服务数量有上限吗？！

有，也没有。你的 Kubernetes 集群负责管理新 pod 被部署到哪些机器（称为 node）上（是的，你可以把需要放在一起的应用配对），这在逻辑上不成问题，直到你分配给集群的某个 node 上没有足够空间为止。你可以通过增加节点来修正这一点，所以上限是天空和你钱包的厚度。

## 怎么为我的应用搭一个 Kubernetes 集群？

为应用搭 Kubernetes 集群有很多方式，从裸金属到云厂商的托管方案都有。本文会为你在各大云厂商上搭托管方案指出正确方向，也会说明如何用 The Ops Platform 把它变简单。

### Amazon Web Services (AWS) EKS

根据 AWS 的[文档](https://docs.aws.amazon.com/eks/latest/userguide/getting-started.html)，创建新的 EKS 托管 Kubernetes 集群有 2 种方式。第一种是 Weaveworks 开发的、官方支持的 CLI，叫 `eksctl`。用 eksctl，只要执行 `eksctl create cluster` 就能用合理的默认值起一个新的托管集群。挺简单吧？如果你知道自己在做什么，还可以通过命令行或配置 yaml 自定义集群设置，这就会增加一些复杂度。从他们的[网站](https://eksctl.io/)看，这个工具在搭建侧承担了繁重工作，但并没有对 `kubectl` 做任何抽象，pod 或 deployment 的维护仍要自己来。

```
$ eksctl create cluster
[ℹ]  using region us-west-2
[ℹ]  setting availability zones to [us-west-2a us-west-2c us-west-2b]
[ℹ]  subnets for us-west-2a - public:192.168.0.0/19 private:192.168.96.0/19
[ℹ]  subnets for us-west-2c - public:192.168.32.0/19 private:192.168.128.0/19
[ℹ]  subnets for us-west-2b - public:192.168.64.0/19 private:192.168.160.0/19
[ℹ]  nodegroup "ng-98b3b83a" will use "ami-05ecac759c81e0b0c" [AmazonLinux2/1.11]
[ℹ]  creating EKS cluster "floral-unicorn-1540567338" in "us-west-2" region
[ℹ]  will create 2 separate CloudFormation stacks for cluster itself and the initial nodegroup
[ℹ]  if you encounter any issues, check CloudFormation console or try 'eksctl utils describe-stacks --region=us-west-2 --cluster=floral-unicorn-1540567338'
[ℹ]  2 sequential tasks: { create cluster control plane "floral-unicorn-1540567338", create nodegroup "ng-98b3b83a" }
[ℹ]  building cluster stack "eksctl-floral-unicorn-1540567338-cluster"
[ℹ]  deploying stack "eksctl-floral-unicorn-1540567338-cluster"
[ℹ]  building nodegroup stack "eksctl-floral-unicorn-1540567338-nodegroup-ng-98b3b83a"
[ℹ]  --nodes-min=2 was set automatically for nodegroup ng-98b3b83a
[ℹ]  --nodes-max=2 was set automatically for nodegroup ng-98b3b83a
[ℹ]  deploying stack "eksctl-floral-unicorn-1540567338-nodegroup-ng-98b3b83a"
[✔]  all EKS cluster resource for "floral-unicorn-1540567338" had been created
[✔]  saved kubeconfig as "~/.kube/config"
[ℹ]  adding role "arn:aws:iam::376248598259:role/eksctl-ridiculous-sculpture-15547-NodeInstanceRole-1F3IHNVD03Z74" to auth ConfigMap
[ℹ]  nodegroup "ng-98b3b83a" has 1 node(s)
[ℹ]  node "ip-192-168-64-220.us-west-2.compute.internal" is not ready
[ℹ]  waiting for at least 2 node(s) to become ready in "ng-98b3b83a"
[ℹ]  nodegroup "ng-98b3b83a" has 2 node(s)
[ℹ]  node "ip-192-168-64-220.us-west-2.compute.internal" is ready
[ℹ]  node "ip-192-168-8-135.us-west-2.compute.internal" is ready
[ℹ]  kubectl command should work with "~/.kube/config", try 'kubectl get nodes'
[✔]  EKS cluster "floral-unicorn-1540567338" in "us-west-2" region is ready
```

示例命令与输出，取自 [https://eksctl.io](https://eksctl.io/)

另一种方式是通过 AWS Management Console 或 AWS CloudFormation 来搭建，但那样你就得面对多得多的技术细节：设置集群 VPC、安装和配置 `kubectl`、配置集群使你能连上它且节点之间能正常通信，*等等等等*。走这条路没什么错，如果你是 AWS 控制台的老手，说不定还乐在其中，但对其他人来说，何必呢？

### Google Cloud Provider (GCP) GKE

和 AWS 类似，Google Cloud 提供 2 条路径来跑起一个新的 GKE 托管 Kubernetes 集群：一条是在线控制台的快速上手[路径](https://cloud.google.com/kubernetes-engine/docs/quickstart)，另一条是全量安装指导[路径](https://cloud.google.com/kubernetes-engine/docs/how-to/creating-a-cluster)。两条路径都可行，但技术性都很强。它们会一步步带你走到目的地，不过你可能还得翻翻 Kubernetes 官方文档，才能完全理解向导里正在放置的那些组件。

```
gcloud beta container clusters create cluster-name \\
    --zone compute-zone \\
    --release-channel channel
```

通过 Google Cloud CLI 创建新集群的示例命令

### Microsoft Azure (AKS)

沿用同样的模式，Azure 也有 2 条路径来搭建新的 AKS 托管 Kubernetes 集群。这次是一份[快速上手指南](https://docs.microsoft.com/en-us/azure/aks/kubernetes-walkthrough)，外加一份完整的[教程](https://docs.microsoft.com/en-ca/azure/aks/tutorial-kubernetes-prepare-app)，带你从测试容器化应用一路走到在 Kubernetes 集群里扩缩应用。与 GKE 类似，Kubernetes 在这里的抽象程度较低，技术理解的责任留给用户。

```
az group create --name myResourceGroup --location eastus
az aks create --resource-group myResourceGroup --name myAKSCluster --node-count 1 --enable-addons monitoring --generate-ssh-keys
```

通过 Azure 在线 CLI 创建新集群的两步示例

### The Ops Platform

在 The Ops Platform 上，我们目前支持在 AWS (EKS) 和 GCP (GKE) 上搭建与拆除托管 Kubernetes 集群。对 Azure 的支持已列入计划，不久之后就会到来。为了实现这一点，我们有两个开源的 Ops：[**eks Op**](https://cto.ai/registry/cto.ai/eks) 和 [**gke Op**](https://cto.ai/registry/cto.ai/gke)，都能从终端和 Slack 里运行。它们通过向你提问「你想怎么配置集群」来提供引导式体验，降低所需的技术知识门槛。目标是在把最强工具交给你的同时，让你的生活更轻松。

要在 CLI 里运行 eks 或 gke Op，你需要先装好 The Ops CLI（在我们网站 [https://cto.ai](https://cto.ai/) 登录后的 Dashboard 里可以找到），然后输入：

`ops run @cto.ai/eks`

或者

`ops run @cto.ai/gke`

取决于你选的云厂商。

另外，装好我们的 Slack App（同样在登录后的 Dashboard 里）之后，也可以在 Slack 里这样运行：

`/ops run cto.ai/eks`

或者

`/ops run cto.ai/gke`

运行 Op 时，它会用友好的话术跟你打招呼，并提示你需要准备好哪些东西（放在本地配置里，或者放在注册到你的 Ops Team 的[密钥库](https://cto.ai/docs/secrets)里）。以 **eks Op** 为例，要能连上你的 AWS 账号来创建或销毁 Kubernetes 集群，你需要：

- AWS Account Number
- AWS Access Key Id
- AWS Secret Access Key
- SSH key pair

运行 `ops run @cto.ai/eks` 的输出

选择「Create a Cluster」之后，Op 会去取必要的配置（如果可用），否则就通过密钥界面询问你，然后继续问你希望集群怎么配置，包括：集群名称、区域、机器规格和 autoscaling 设置。这是一次体验改进，因为你不再需要事后回到已创建的集群上去「追加」那些本该一开始就提供的特性。此外，我们还把监控和日志的搭建一并打包进去，并且可以指定你希望哪些用户能访问集群。

逐步走完新 EKS 集群搭建过程的交互步骤。

在放你去撒欢、真正创建新集群之前，我们会给出一份详细清单，展示即将搭建什么，并给你选择继续或不继续的机会。最坏情况下，如果你对集群不满意、或者不想再用了，可以用同一个 Op 把它销毁，重来一次，或者改天再创建。

创建新集群前的最终输出，供你复核设置。

**gke Op** 提供的体验非常类似，所以我鼓励你自己试试！动手搞起来！

## 在 Slack 里维护你的 Kubernetes 集群

好了，你现在在某个云厂商那里有了一个新的 Kubernetes 集群，那要怎么维护它、怎么检查所有 pod 都跑得开开心心？简单，Kubernetes 提供了一些工具，比如它的 [Kubernetes dashboard](https://kubernetes.io/docs/tasks/access-application-cluster/web-ui-dashboard/)，用来看所有 pod、查看配置与 secret、应用更新。

另外，如果你的集群是用我们的 eks Op 或 gke Op 创建的，可以用我们的 [**k8s Op**](https://cto.ai/registry/cto.ai/k8s?tab=readme)在 CLI 或 Slack 里查看和维护它。

要在 Slack 里运行这个 Op，在任意频道输入：

`/ops run cto.ai/k8s`

（如果是在私有频道里运行，记得邀请机器人用户 `@invite cto.ai`。）

逐步引导你获取集群访问权限的交互步骤。

**k8s Op** 允许你：

- 配置集群（在你的 secrets 里创建 Kubernetes config 文件）
- 列出集群资源：deployments、pods 等
- 安装有用的 k8s 工具，例如 NGINX ingress（允许外部连接）或 grafana（提供可观测性性能指标面板）
- 在集群里部署新应用或更新已有应用

我就不展开太多细节了，这个 Op 的[注册页](https://cto.ai/registry/cto.ai/k8s?tab=readme)提供了额外内容和视频，能更好地展示这些特性。

## 下一步？

希望这篇文章能给你足够的 Kubernetes 理解，帮你起步。如果这篇文章的反响足够热烈，我们一定会发布后续文章，展示让 Kubernetes 的运作与管理更轻松的新扩展，并更详细地说明如何从这个工具里榨出更多能力。想更深入 DevOps 的世界，就加入 The Ops Community 的 Slack：<https://w.cto.ai/community>

## 总结

- Kubernetes 解决的是**编排**问题：把「服务跑在哪台机器上」这件事从你的部署脚本里拿走，交给控制面去决定。
- 声明式更新带来的真正收益是**没有全停窗口**——滚动替换让任何时刻都有实例在服务，这一点在对照旧 SSH 流程时最直观。
- 副本数管「要几份」，autoscaling 管「峰值时最多几份」；两者都写在对象里，而不是写在你脑子里的运维步骤里。
- 容量上限由 node 资源决定，不是集群的逻辑上限；扩容的边界是预算，不是 Kubernetes 本身。
- 托管集群的首次搭建在各云厂商都存在明显的「技术细节税」，`eksctl` 之类的 CLI 是在替你还这部分债，而问答式封装只是在它之上再降一层门槛。
- 作者提到的 Ops Platform 具体工具属于厂商产品介绍，其中的命令与链接在 2020 年之后是否仍然有效需要自行核实。
