# 我们如何让 Kubernetes 的安装变得极其简单

> 原文标题：How we made Kubernetes insanely easy to install
> 原文链接：https://kubernetes.io/blog/2016/09/how-we-made-kubernetes-easy-to-install/
> 发布日期：2016-09-28
> 原文作者：Luke Marsden（Weaveworks）

---

## 核心要点

- SIG-cluster-lifecycle 把「搭一个 Kubernetes 集群」拆成三个阶段：**provisioning**（准备机器）、**bootstrapping**（装 Kubernetes 与配证书）、**add-ons**（DNS、监控、pod 网络）；kubeadm 只做后两个。
- kubeadm 刻意**不做机器供给**：用户可能用公有云、私有云、裸金属甚至树莓派，且各有偏好的自动化工具（Terraform、CloudFormation、Chef、Puppet、Ansible、PXE），统一供给是不现实的。
- 它唯一的假设是「你手上有若干台跑 Linux 的机器」，因此没有基础设施依赖，也可被任何工具自动化。
- 用法收敛到两条命令：master 上 `kubeadm init` 启动控制面并输出带安全 token 的 `kubeadm join [...]`，worker 上执行该命令；再 `kubectl apply -f https://git.io/weave-kube` 装 pod 网络即可。
- 设计上拒绝「从外部把各个部件戳到位」的旁路工具路线，转而**改进 Kubernetes 核心本身**（新的证书 API、kubelet TLS bootstrap、发现 API）来让安装变简单。
- 发布时 kubeadm 仍处于 **alpha**，但思路是「手工装得足够简单，用任何工具自动化就显而易见」。

## 导读

这篇是 kubeadm 诞生之初的一手说明，回答的是一个看似朴素却长期折磨用户的问题：为什么装个 Kubernetes 这么麻烦？作者的答案不是再写一个安装脚本，而是先做**职责切分**——把「准备机器」从「启动集群」里摘出去，然后只把后者的手工流程打磨到极致。这个决定影响深远：直到今天，kubeadm 的定位依然是「假设你有 Linux 机器」，机器供给留给云厂商的托管服务或你自己的 IaC 工具。读完你能理解 kubeadm 的三阶段模型从何而来，也能看清「改进核心而不是外部打补丁」这一选择为什么能让安装流程最终可被自动化。

---

在 [SIG-cluster-lifecycle](https://github.com/kubernetes/community/blob/master/sig-cluster-lifecycle/README.md)，过去几个月我们一直在努力做 kubeadm——一个让 Kubernetes 安装难度大幅下降的工具。我们不断从用户那里听到：安装 Kubernetes 比它本该有的难度要大得多；我们希望大家把精力放在写优秀的分布式应用上，而不是跟基础设施较劲！

搭建一个 Kubernetes 集群有三个阶段，我们决定（先）聚焦后两个：

1. **Provisioning（准备机器）**：搞到一些机器
2. **Bootstrapping（引导）**：在上面安装 Kubernetes 并配置证书
3. **Add-ons（附加组件）**：安装必要的集群附加组件，如 DNS 与监控服务、pod 网络等

我们很早就意识到，用户**供给**机器的方式极其多样。

他们使用各种各样的公有云、私有云、裸金属，甚至树莓派，而且几乎总有自己的偏好工具来自动化机器供给：Terraform 或 CloudFormation、Chef、Puppet 或 Ansible，甚至是裸金属的 PXE 启动。于是我们做了一个重要决定：**kubeadm 不做机器供给**。它唯一的假设是，用户手上已有一些[运行 Linux 的计算机](https://kubernetes.io/docs/getting-started-guides/kubeadm/#prerequisites)。

另一个重要约束是，我们不想只是再造一个「从外部把各个部件戳到位、从而配置 Kubernetes」的工具。外面已经有很多这类外部项目，但我们想要更高的目标：我们选择真正去改进 Kubernetes 核心本身，让它更容易安装。幸运的是，实现这一点所需的许多基础工作已经有人开始了。

我们意识到，如果我们能让 Kubernetes 的手工安装简单到极致，那么用户用任何工具把它自动化，都应该是显而易见的事。

于是，[kubeadm](https://kubernetes.io/docs/getting-started-guides/kubeadm/) 登场了。它没有任何基础设施依赖，满足上面的要求。它易于使用，也应该易于自动化。它仍处于 **alpha** 阶段，但工作方式是这样的：

- 你安装 Docker，以及适用于你的发行版的官方 Kubernetes 软件包。
- 选择一台 master 主机，运行 `kubeadm init`。
- 这会搭起控制面，并输出一条 `kubeadm join [...]` 命令，其中包含一个安全 token。
- 在每一台被选为 worker 节点的主机上，运行上面那条 `kubeadm join [...]` 命令。
- 安装一个 pod 网络。[Weave Net](https://github.com/weaveworks/weave-kube) 在这里是个很好的起点，只需用 `kubectl apply -f <https://git.io/weave-kube>` 安装。

Presto！你就有了一个能工作的 Kubernetes 集群！[今天就来试试 kubeadm](https://kubernetes.io/docs/getting-started-guides/kubeadm/)。

上面这条链路的分工可以画成这样：

![kubeadm 明确不碰 provisioning：机器从哪来由你已有的工具（Terraform、Ansible、PXE 等）决定；它只负责在既有 Linux 机器上 bootstrap 控制面与节点，并把 add-on 收敛成一条 kubectl apply。](/images/posts/kubernetes/112-how-we-made-kubernetes-easy-to-install/01-flow.svg)

> 💡 **译注**：为什么 kubeadm 宁可不做机器供给？因为供给这一层的抽象成本极高——不同云的 API 完全不同，裸金属甚至连 API 都没有，而幂等、重试、回滚这些语义在每家环境里表现都不同。一旦 kubeadm 试图覆盖供给，它就必须维护 N 套云适配器，任何一套出问题都会让「装不上」的责任落到它头上。把边界划在「已有 Linux 机器」这个共同的收敛点上，kubeadm 就只需要面对一个同构的输入，这也是它后来能和 Cluster API、各云厂商的托管方案并存而不冲突的原因。

想看作视频演示，可以看这里：

按 [kubeadm 入门指南](https://kubernetes.io/docs/getting-started-guides/kubeadm/) 自己试一次，并请在 [GitHub 上给我们反馈](https://github.com/kubernetes/kubernetes/issues/new)，记得提到 **@kubernetes/sig-cluster-lifecycle**！

最后，我想向 SIG-cluster-lifecycle 中的许多人致以巨大的谢意，没有他们这一切不可能实现。这里我只提几位：

- [Joe Beda](https://twitter.com/jbeda) 让我们始终专注在「为用户保持简单」这件事上。
- Google 的 [Mike Danese](https://twitter.com/errordeveloper) 是一位了不起的技术负责人，永远清楚正在发生什么。Mike 还不辞辛劳地跟进了大量必要的代码评审。
- [Ilya Dmitrichenko](https://twitter.com/errordeveloper)，我在 Weaveworks 的同事，写了 kubeadm 的大部分代码，还热心地帮助其他人贡献代码。
- 来自芬兰的 [Lucas Käldström](https://twitter.com/kubernetesonarm) 大概是组里最年轻的贡献者，在他学校数学考试前的周日晚上还在合并最后的 pull request。
- [Brandon Philips](https://twitter.com/brandonphilips) 和他在 CoreOS 的团队主导了 TLS bootstrapping 的开发，这是一个不可或缺的组件，没有它我们做不到。
- 来自 Red Hat 的 [Devan Goodwin](https://twitter.com/dgood) 构建了 Joe 设想中的 JWS 发现服务，并理顺了我们的 RPM 包。
- 来自葡萄牙的 [Paulo Pires](https://twitter.com/el_ppires) 加入进来帮助支持外部 etcd，还接手了许多其他零散工作。
- 以及许多其他贡献者！

这真是一项出色的跨公司、跨时区成就，参与者是一群可爱的人。SIG-cluster-lifecycle 还有很多工作要做，如果你对这些挑战感兴趣，欢迎加入我们的 SIG。期待与大家协作！

- 今天就用 [kubeadm](https://kubernetes.io/docs/getting-started-guides/kubeadm/) 安装 Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- 三阶段模型（provisioning / bootstrapping / add-ons）是理解一切 Kubernetes 安装工具的地图。托管服务（EKS、GKE、AKS）把三段全包了，kubeadm 只包后两段，kops、Cluster API 主要解决第一段加第二段——判断某个工具能不能用在你的环境里，先看它覆盖到哪一段。
- 「不做供给」不是能力缺失而是**抽象边界的取舍**：只假设「有 Linux 机器」这一个同构输入，才能避免为每家云维护一套适配器；这也解释了为什么 kubeadm 到今天仍然没有内置云厂商驱动。
- `kubeadm init` 输出的 `join` 命令里带着 bootstrap token，这既是便利也是需要看管的凭据——token 有效期与可用范围决定了集群在初始化窗口期的暴露面。
- kubeadm 的简化不是靠外部脚本打补丁，而是靠核心侧的新能力支撑：证书 API、kubelet TLS bootstrap、发现 API。缺了这些，「两条命令建集群」就只能是脆弱的脚本拼装。
- 读这篇要注意时代边界：文中提到 `kubectl apply -f https://git.io/weave-kube` 装 Weave Net，这在 2016 年是标准做法，如今 CNI 插件与安装方式都已更换；不要照抄命令到现代集群。
- 作者强调「手工简单 → 自动化自然就简单」，这是工具设计的一般原则：如果一个流程无法被人在文档指引下手动走通，那么它的自动化脚本只会把不确定性藏起来，而不是消除它。
