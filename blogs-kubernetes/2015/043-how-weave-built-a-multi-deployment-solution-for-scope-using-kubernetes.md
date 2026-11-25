# Weave 如何用 Kubernetes 为 Scope 搭出多环境部署方案

> 原文标题：How Weave built a multi-deployment solution for Scope using Kubernetes
> 原文链接：https://kubernetes.io/blog/2015/12/how-weave-built-a-multi-deployment-solution-for-scope-using-kubernetes/
> 发布日期：2015-12-12
> 原文作者：Peter Bourgon（Weaveworks）

---

## 核心要点

- Scope 沿着「数据采集 / 用户交互」这条现成的内部分界线切开：探针下发到客户侧，前端托管在云上，云端由 users、provisioning、ui、frontend、monitoring 五个 12-factor 微服务组成。
- 第一版原型是 EC2 + RDS + Docker Swarm + Consul + Weave Net + Terraform，几天内就跑通了，但 Terraform 驱动 Swarm 有 bug、无法做零停机发布、Swarm 对节点故障没有任何容错，注定上不了生产。
- 最贵的一课在设计而非选型：构建期就把目标环境写进镜像标签，等于把版本管理的责任从调度器挪到了镜像仓库，后果是每次发布都要把 artifact 推到所有主机，一次上线全流程约 30 分钟，回滚更难受。
- 2015 年年中 Kubernetes 1.0 发布后重新选型，与 Nomad 做了小规模对比测试；Nomad 口碑不错但当时太早期，最终因为 Kubernetes 在 GitHub 上对 issue 响应最快、又背靠成熟生态而选定它。
- 本地开发环境的真正门槛不是「能不能跑起来」，而是容器化的 Kubernetes 天生缺证书和 DNS：官方 Docker 指南给出的是裸集群，作者只能自己写 provisioning 脚本生成 PKI 并部署 DNS add-on，同时给上游提了 patch。
- AWS 上的坑集中在 VPC：kube-up 默认把 master/minion 放进独立 VPC，而 RDS 在默认 VPC 里，跨 VPC 解析 RDS 主机名只会拿到公网 IP；试过把集群装进 RDS 的 VPC，结果 ELB 集成和 kube-down 双双坏掉，最后退回默认值、在 RDS VPC 上开洞。

## 导读

这是一篇 2015 年底的选型复盘：一家创业公司要给托管版 Scope 找一个能撑住生产、又能同时覆盖「笔记本 / staging / 生产」三套环境的部署底座，他们先在 Swarm 上做了原型，踩完坑之后重选到 Kubernetes。文章的价值不在结论「该用 Kubernetes」，而在那些具体的失败细节——为什么用 Terraform 管应用部署是错位的、为什么构建期打环境标签会让发布变慢、为什么容器化 Kubernetes 在 2015 年还缺证书与 DNS。读完你能看到一套 12-factor 微服务从「能跑」到「敢上生产」之间隔着哪些工程问题，也能理解当年 Kubernetes 的成熟度边界（provisioning 是短板，domain model 是长板）。

---

今年早些时候，我们在 Weaveworks 发布了 [Weave Scope](http://weave.works/product/scope/index.html)，这是一个用于可视化和监控容器化应用与服务的开源方案。最近我们把托管版 Scope 放进了[早期访问计划（Early Access Program）](http://blog.weave.works/2015/10/08/weave-the-fastest-path-to-docker-on-amazon-ec2-container-service/)。今天我们想带你走一遍：这个服务最初是怎么做原型的，以及我们最终为什么选了 Kubernetes、又是怎么把它部署起来的。

### 云原生架构

Scope 内部本来就有一条干净的分界线，把数据采集和用户交互分开。因此沿着这条线拆分应用、把探针分发给客户、把前端托管在云上，都是顺理成章的事。我们按 [12-factor 模型](http://12factor.net/)搭了一小组微服务：

- 一个 users 服务，负责用户账号的管理与认证
- 一个 provisioning 服务，负责管理客户 Scope 实例的生命周期
- 一个 ui 服务，承载所有花哨的 HTML 和 JavaScript 内容
- 一个 frontend 服务，按请求自身的属性做路由
- 一个 monitoring 服务，用于自省系统其余部分的状态

所有服务都构建成 Docker 镜像，尽可能做到 [FROM scratch](https://medium.com/@kelseyhightower/optimizing-docker-images-for-static-binaries-b5696e26eb07#.qqjkud6i0)。

> 💡 **译注**：`FROM scratch` 指的是以空镜像作为基础镜像——里面没有 shell、没有 libc、没有任何发行版文件，只有静态编译出来的二进制。这样做镜像最小、攻击面最小，但也意味着容器里没有调试工具，出问题只能靠外部手段。2015 年 Go 的静态链接让这种做法在容器场景里特别流行。

我们很确定要提供至少 3 套部署环境，并且它们之间要尽可能一致：

- 一套「飞行模式（Airplane Mode）」本地环境，跑在每个开发者自己的笔记本上
- 一套 development 或 staging 环境，跑在承载生产的那套基础设施上，只是用不同的用户凭证
- 生产环境本身

这些是我们的应用不变量（invariants）。接下来，我们要选平台和部署模型。

### 第一个原型

可选方案看起来有无穷多，组合方式也是无穷多。2015 年年中扫了一遍市场之后，我们决定用下面这套东西做原型：

- [Amazon EC2](https://aws.amazon.com/ec2/) 作为云平台，持久化用 RDS
- [Docker Swarm](https://docs.docker.com/swarm/) 作为我们的「调度器」
- [Consul](https://consul.io/) 在引导 Swarm 时提供服务发现
- [Weave Net](https://www.weave.works/oss/net/) 提供网络，并为应用本身提供服务发现
- [Terraform](https://terraform.io/) 作为 provisioner

这套东西定义起来快、部署起来也快，所以是验证想法可行性的好办法。但我们很快就撞上了问题。

- Terraform 对 [Docker 作为 provisioner](https://terraform.io/docs/providers/docker) 的支持非常简陋，我们想用它驱动 Swarm 时还挖出了[几个 bug](https://github.com/hashicorp/terraform/issues/3526)。
- 很大程度上正是因为上一条，用 Terraform 管理 Docker 容器的零停机发布变得极其困难。
- Swarm 存在的*理由*（raison d'être）就是把多节点容器调度背后的细节，藏到大家熟悉的 Docker CLI/API 命令后面。但我们得出结论：这套 API 的表达力不足以支撑生产规模下必需的那些操作。
- 在节点故障这类场景里，Swarm 不提供任何容错。

在设计工作流的时候，我们也犯了不少错。

- 我们在构建期就给每个容器打上目标环境的标签。这让 Terraform 定义简单了不少，但实际上等于强迫我们通过镜像仓库来管理版本。这份责任属于调度器，不属于 artifact 仓库。
- 由此带来的后果是：每次发布都要把 artifact 推到所有主机上。部署因此变慢，回滚更是难以忍受。
- Terraform 是为「provision 基础设施」设计的，不是为「provision 云上应用」设计的。它的流程比我们希望的更慢、更瞻前顾后。往生产推一个新版本，全流程大约要 30 分钟。

当这个服务明显有潜力之后，我们带着长期的眼光重新评估了部署模型。

> 💡 **译注**：Building 期打环境标签之所以是反模式，是因为它把「某个 artifact 该跑在哪个环境」这件事固化进了不可变的镜像里。一旦环境信息进了镜像，同一份代码在 dev 和 prod 就成了两个不同的 artifact，版本晋升（promotion）只能靠重新构建或搬镜像，而调度器再也无法用「同一份镜像 + 不同配置」的方式做灰度。12-factor 里「config 放环境变量」讲的就是这件事。

### 换到底座上：Kubernetes

前后只隔了几个月，但格局变了很多。

- HashiCorp 发布了 [Nomad](https://nomadproject.io/)
- [Kubernetes](https://kubernetes.io/) 发布了 1.0
- Swarm 也即将发布 1.0

我们的很多问题其实不做根本性的架构改动也能修好，但我们想借上行业进步的势：加入一个已经存在的生态，站在它的贡献者们的经验和苦功之上。

内部讨论之后，我们对 Nomad 和 Kubernetes 做了一次小规模试镜（audition）。我们很喜欢 Nomad，但觉得把生产服务托付给它还太早。另外，我们发现 Kubernetes 的开发者是 GitHub 上对 issue 响应最快的一群人。于是我们决定用 Kubernetes。

下图是最终落地的分层结构——探针在客户侧采集，云端前端接收请求，支撑服务负责账号、实例生命周期与自省，状态最终落在 RDS：

{{< figure src="/images/posts/kubernetes/043-how-weave-built-a-multi-deployment-solution-for-scope-using-kubernetes/01-layers.svg" caption="托管版 Scope 的四层结构：探针在客户环境采集，云端 frontend 按请求属性路由，支撑微服务处理账号与实例生命周期，持久化交给 RDS。" >}}

### 本地 Kubernetes

第一步，用 Kubernetes 复刻我们「飞行模式」的本地环境。因为团队里既有 Mac 也有 Linux 笔记本，本地环境必须是容器化的。所以我们希望 Kubernetes 自己的组件（kubelet、API server 等等）也跑在容器里。

我们遇到两个主要问题。第一，也是最普遍的：从零创建一个 Kubernetes 集群很难，它要求你对 Kubernetes 的内部机制有深入理解，而且要花不少时间才能让各个部件严丝合缝地拼上。[local-cluster-up.sh](http://local-cluster-up.sh/) 看起来是给 Kubernetes 开发者自己用的工具，并没有利用容器；我们找到的第三方方案如 [Kubernetes Solo](https://github.com/rimusz/coreos-osx-kubernetes-solo)，要么需要一台专属 VM，要么绑死某个平台。

第二，容器化的 Kubernetes 当时还缺好几块重要拼图。照着[官方 Kubernetes Docker 指南](https://github.com/kubernetes/kubernetes/blob/master/docs/getting-started-guides/docker.md) 做，得到的是一个没有证书、没有服务发现的裸集群。我们还碰到几个易用性问题（[#16586](https://github.com/kubernetes/kubernetes/issues/16586)、[#17157](https://github.com/kubernetes/kubernetes/issues/17157)），最后的解决办法是[提交一个 patch](https://github.com/kubernetes/kubernetes/pull/17159)，并从 master 分支自己构建 [hyperkube 镜像](https://hub.docker.com/r/2opremio/hyperkube/)。

> 💡 **译注**：hyperkube 是把 kube-apiserver、kube-controller-manager、kube-scheduler、kubelet、kube-proxy 等所有组件编译进同一个二进制，通过 `hyperkube <组件名>` 分发。它的动机正是「容器化部署 Kubernetes」——一个镜像就能扮演集群里的任意角色，不必为每个组件单独做镜像。

最后，我们靠自己写 provisioning 脚本让一切跑通了。这个脚本要做的事包括[生成 PKI 密钥和证书](https://github.com/kubernetes/kubernetes/blob/master/docs/admin/authentication.md#creating-certificates)、[部署 DNS add-on](https://github.com/kubernetes/kubernetes/tree/master/cluster/addons/dns)，这些我们试了几次才弄对。后来我们得知有一个[把证书生成加进 Docker 构建的 commit](https://github.com/kubernetes/kubernetes/commit/ce90b83689f08cb5ebb6b632dab7f95a48060425)，所以短期内这件事应该会变简单。

### AWS 上的 Kubernetes

下一步是把 Kubernetes 部署到 AWS，并和 AWS 的其他组件接起来。我们想尽快把服务在生产跑起来，而且只需要支持 Amazon，所以决定先不用 Weave Net，直接采用一个现成的 provisioning 方案。但这个决定我们近期一定会重新审视，届时会通过 Kubernetes 插件的方式把 Weave Net 接进来。

理想情况下我们会用 Terraform 资源，也确实找到几个：[kraken](https://github.com/Samsung-AG/kraken)（用 Ansible）、[kubestack](https://github.com/kelseyhightower/kubestack)（绑死 GCE）、[kubernetes-coreos-terraform](https://github.com/bakins/kubernetes-coreos-terraform)（Kubernetes 版本已过时）以及 [coreos-kubernetes](https://github.com/coreos/coreos-kubernetes)。但它们全都构建在 CoreOS 之上，而 CoreOS 是我们一开始想避开的额外活动部件。（下一轮迭代我们大概会试试 CoreOS。）如果你用 Ansible，主仓库里就有[现成的 playbook](https://github.com/kubernetes/contrib/tree/master/ansible)。社区还驱动出了 [Chef cookbook](https://github.com/evilmartians/chef-kubernetes) 和 [Puppet 模块](https://forge.puppetlabs.com/cristifalcas/kubernetes)。我预期这块的社区会很快壮大。

看起来唯一可行的另一个选项是 kube-up，它是一组脚本，能把 Kubernetes provision 到多种云平台上。默认情况下，kube-up 到 AWS 会把 master 和 minion 节点放进它们自己的 VPC。但我们的 RDS 实例是在区域默认的那个 VPC 里创建的，这意味着从 Kubernetes minion 到数据库的通信，只能通过 [VPC peering](http://ben.straub.cc/2015/08/19/kubernetes-aws-vpc-peering/) 或者手工打开 RDS VPC 的防火墙规则来实现。

> 💡 **译注**：VPC peering 是在两个 VPC 之间建一条私有路由，但它只对「对端 VPC 私有网段内的 IP」生效。所以真正的坑不在链路本身，而在 DNS 解析结果：从 VPC 外部解析 RDS 主机名会拿到公网 IP，流量就会绕过 peering 走到公网上去，这在安全组层面通常直接被拒。

要让流量走 VPC 对等链路，你的目标 IP 必须落在目标 VPC 的私有地址段里。但[事实证明](https://forums.aws.amazon.com/thread.jspa?messageID=681125)，只要在同一个 VPC 之外解析 RDS 实例的主机名，拿到的就是公网 IP。而解析这一步又非做不可，因为 RDS 保留在维护时更换 IP 的权利。之前的架构里这从来不是问题，因为我们的 Terraform 脚本把所有东西都塞进同一个 VPC。所以我想，对 Kubernetes 也照做一次吧：kube-up 脚本表面上支持通过指定 `VPC_ID` 环境变量安装到已有的 VPC 里，于是我就试着把 Kubernetes 装进 RDS 那个 VPC。kube-up 看起来成功了，但[通过 ELB 的服务集成坏了](https://github.com/kubernetes/kubernetes/issues/17647)，[用 kube-down 拆集群也不好使了](https://github.com/kubernetes/kubernetes/issues/17219)。折腾一阵之后，我们判断最好还是让 kube-up 保持默认，然后在 RDS 的 VPC 上开个洞。

这只是我们碰到的若干磕绊之一。每一个都可以单独修好，但用 shell 脚本去 provision 远端状态这件事本身固有的脆弱，看来才是真正的病根。我们完全预期 Terraform、Ansible、Chef、Puppet 这些封装会继续成熟，也希望很快能切过去。

撇开 provisioning 不谈，Kubernetes 与 AWS 的集成有很多很棒的地方。比如类型正确的 Kubernetes [service](http://kubernetes.io/v1.1/docs/user-guide/services.html) 会自动创建 ELB，而 Kubernetes 在 ELB 的生命周期管理上做得非常好。更进一步，Kubernetes 的领域模型——service、[pod](http://kubernetes.io/v1.1/docs/user-guide/pods.html)、[replication controller](http://kubernetes.io/v1.1/docs/user-guide/replication-controller.html)、[label 与 selector 模型](http://kubernetes.io/v1.1/docs/user-guide/labels.html)等等——是自洽的，给用户的表达力看起来不多不少恰到好处，尽管这些定义文件确实[倾向于无谓地重复啰嗦](https://github.com/kubernetes/kubernetes/blob/643cb7a1c7499df4e569f4f0fbd3b18c0c4e63ce/examples/guestbook/redis-master-controller.yaml)。kubectl 这个工具很好，尽管[第一眼看上去让人发怵](http://i.imgur.com/nEyTWej.png)。尤其是 [rolling-update](http://kubernetes.io/v1.1/docs/user-guide/update-demo/README.html) 命令，非常漂亮：正是我期待一个这样的系统该有的语义和行为。事实上，Kubernetes 一旦跑起来，*它就是能工作*，而且完全符合我的预期。这一点极其重要。

### 结论

和机器搏斗了几周之后，我们解决了所有集成问题，把一个相当健壮的、基于 Kubernetes 的系统推上了生产。

- **provision Kubernetes 很难**，原因是架构复杂，而 provisioning 这块的故事太年轻。各种迹象都表明它会变好。
- Kubernetes 那个不可省略的**安全模型需要花时间去搞对**。
- Kubernetes 的**领域语言与问题域高度匹配**。
- 我们对运维自家应用**更有信心了**（速度也快了很多）。
- 我们**很高兴成为一个不断壮大的 Kubernetes 用户群体的一员**，尽我们所能提交 issue 和 patch，并从开源开发的良性循环中获益——正是这个循环驱动着当今最令人兴奋的那些软件。

*Weave Scope 是一个用于可视化和监控容器化应用与服务的开源方案。想用托管版 Scope，可以在 scope.weave.works 申请早期访问计划的邀请。*

## 总结

- 选型的分水岭不是「哪个调度器功能多」，而是「哪个系统的失败模式我能接受」。Swarm 的 API 表达力不足和节点故障零容错，是原型阶段就能判死刑的硬伤。
- Terraform 管基础设施是对的，管应用发布是错位的。把「推 artifact 到所有主机」当成发布手段，会同时吃掉发布速度和回滚能力——30 分钟一次的发布节奏就是代价。
- 构建期打环境标签这条捷径，本质上是把调度器的职责挪给了镜像仓库。它的成本要到第二次发布、第一次回滚时才会显形。
- 2015 年容器化 Kubernetes 的主要缺口是安全与发现（证书、DNS），而不是调度本身；补这些缺口的工作最终沉淀成了上游的 patch，这也是早期用户参与开源的实际形态。
- AWS 上「装到已有 VPC」看起来可行，实际会连带打断 ELB 集成与 kube-down。跨 VPC 访问 RDS 时，DNS 解析拿到公网 IP 是个隐蔽陷阱，比防火墙规则更容易忽略。
