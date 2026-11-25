# 创建和管理 Kubernetes 集群的更坚实基础

> 原文标题：A Stronger Foundation for Creating and Managing Kubernetes Clusters
> 原文链接：https://kubernetes.io/blog/2017/01/stronger-foundation-for-creating-and-managing-kubernetes-clusters/
> 发布日期：2017-01-12
> 原文作者：Lucas Käldström（independent）

---

## 核心要点

- 2017 年初，SIG-Cluster-Lifecycle 把三件事的边界说清楚了：**kubeadm** 只提供「安全地 bootstrap 一个集群」的公共构件，**kops** 负责完整集群运维（安装、改配置、升级、最终删除），**SIG 本身**负责改 Kubernetes 自身、抽掉重复劳动。
- kubeadm 明确**不做机器 provisioning**，且从第一天就内置[多架构支持](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/multi-platform.md)；目标是把每个阶段都做成可单独调用的，用户能只跳过其中一步。
- v1.6 的三个方向是重构、稳定化、安全：kubeadm 与其可组合配置进 Beta，TLS Bootstrap API、Certificates API、ComponentConfig API 进 Beta，并让 kops 等工具用上它们。
- 现有的 token discovery（`gcr.io/google_containers/kube-discovery:1.0` 镜像）将被 controller manager 里新增的 **BootstrapSigner** 取代：用 Secret 里的 token 给新 `kube-public` Namespace 中一个约定 ConfigMap 里的 kubeconfig 签名，未认证用户也能读，从而用短 token 完成安全 bootstrap。
- v1.6 还会新增 **self-hosted 控制面**阶段（源自 CoreOS 的 bootkube）：先用静态 Pod 起临时控制面，把控制面自身作为 Deployment/ConfigMap/DaemonSet 注入，再关掉临时控制面；这是为了让 kubeadm 能直接做 patch 版本升级（如 v1.6.2 → v1.6.4）。
- 云厂商集成要从 in-tree 迁到 out-of-tree：v1.6 先让 out-of-core 的 cloud provider controller 成为可能，并随版本发布临时的 `cloud-controller-manager` 二进制；提案中的 v1.9 会让 `--cloud-provider` 参数失效。

## 导读

这篇是 2017 年 1 月 SIG-Cluster-Lifecycle 的路线梳理，作者是 kubeadm 的主要维护者之一。它回答的是一个很多团队都困惑过的问题：kubeadm、kops、SIG 各自的职责边界在哪，什么该由工具做、什么该由你手做。文中的关键判断是——kubeadm 只做「所有部署方式都有的公共阶段」，其余阶段留给你自己；kops 则把整条生命周期连同云上资源一起接管，长远会复用 kubeadm 做 bootstrap。后半部分讲 v1.6 的具体计划：可组合配置进 Beta、BootstrapSigner、self-hosted 控制面、RBAC 加固，以及把云厂商插件从核心里搬出去。看得出来，「更坚实的基础」指的是把集群生命周期拆成可组合、可替换的块，而不是再造一个大一统的安装器。

---

上一次你听到我们的消息是九月，当时我们宣布了 [kubeadm](https://kubernetes.io/blog/2016/09/how-we-made-kubernetes-easy-to-install)。此后，让 kubeadm 成为 Kubernetes 生态里一等公民的工作一直在继续和演进。我们中的一些人在 KubeCon 之前也碰了面，开了一个很有成效的会，讨论了我们的 SIG、kubeadm 和 kops 各自的职责范围。

**继续界定 SIG-Cluster-Lifecycle**

**kubeadm 的职责范围是什么？**
我们希望 kubeadm 成为所有 Kubernetes 部署方式共用的构件集合——那个提供安全、推荐方式去 bootstrap Kubernetes 的部分。既然不存在唯一正确的 Kubernetes 搭建方式，kubeadm 会对每个阶段支持不止一种方法。我们想找出每一次 Kubernetes 部署都共有的那些阶段，并为这些阶段做出可配置、易用的 kubeadm 命令。举例来说，如果你的组织要求集群证书必须手工分发或以自定义方式分发，那就只跳过 kubeadm 的这一个阶段；我们希望在这种情况下 kubeadm 对其余阶段依然可用。我们想让你能挑选希望 kubeadm 做哪些事，剩下的自己动手。

因此，kubeadm 的范围是易扩展、模块化、非常好用。目前在我们手上的 v1.5 版本里，kubeadm 还只能给你来一套「全餐」。未来的版本会改变这一点：kubeadm 会变得更加组件化，同时仍然保留「一次全做完」的可能。但 kubeadm 始终只处理 Kubernetes 的 bootstrapping，它永远不会替你做机器 provisioning，因为那件事的做法多得多。此外，我们希望 kubeadm 到处都能用，包括多种架构，所以从最开始就内置了[多架构支持](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/multi-platform.md)。

**kops 的职责范围是什么？**
[kops](https://github.com/kubernetes/kops) 的范围是自动化完整的集群运维：安装、重新配置集群、升级 Kubernetes，以及最终的集群删除。kops 有一套基于 Kubernetes API Machinery 的丰富配置模型，所以你可以轻松地把某些参数改成自己需要的样子。kops 会替你处理资源 provisioning（这一点与 kubeadm 不同）。kops 的目标是在 AWS（也许未来还有其他 provider）上做到终极的开箱即用体验。未来 kops 会在已有的 bootstrap 阶段上越来越多地采用 kubeadm，这就把 kops 内部的一部分复杂度搬到了 kubeadm 这个中心位置。

分工可以用一张图概括：

{{< figure src="/images/posts/kubernetes/140-stronger-foundation-for-creating-and-managing-kubernetes-clusters/02-kubeadm-vs-kops.svg" caption="kubeadm 只覆盖所有部署方式共有的 bootstrap 阶段，不碰机器 provisioning；kops 覆盖从安装到删除的整条生命周期，包括云上资源。两者是分层复用关系，不是竞品。" >}}

**SIG-Cluster-Lifecycle 的职责范围是什么？**
[SIG-Cluster-Lifecycle](https://github.com/kubernetes/community/tree/master/sig-cluster-lifecycle) 在积极尝试简化 Kubernetes 的安装与管理叙事。这件事在很多情况下是通过修改 Kubernetes 自身、并把公共任务抽取出来完成的。我们也在试图解决集群生命周期中的常见问题（就像这个名字说的那样！）。我们维护并负责 kubeadm 和 kops。我们会讨论当前在 AWS（以及其他平台）上 bootstrap 集群的方式存在什么问题，并设法让它更简单。我们在 Slack 上的 [#sig-cluster-lifecycle](https://kubernetes.slack.com/messages/sig-cluster-lifecycle/) 和 #kubeadm 频道。我们每周在 Zoom 上[碰面讨论](https://github.com/kubernetes/community/tree/master/sig-cluster-lifecycle)当前议题。欢迎过来打个招呼！另外，也请不要害羞，来[贡献](https://github.com/kubernetes/kubeadm/issues)吧；我们很想要你的评论和洞见。

**展望 v1.6**

我们在 v1.6 的目标围绕重构、稳定化和安全。

首先也是最重要的，我们想让 kubeadm 和它的可组合配置体验进入 Beta。我们会重构 kubeadm，使 bootstrap 过程中的每个阶段都能被单独调用。我们想让 TLS Bootstrap API、Certificates API 和 ComponentConfig API 进入 Beta，并让 kops（以及其他工具）用上它们。

我们还会把目前使用的 token discovery（也就是 `gcr.io/google_containers/kube-discovery:1.0` 镜像）推进到 Beta：在 controller manager 里新增一个 controller，即 [BootstrapSigner](https://github.com/kubernetes/kubernetes/pull/36101)。使用以 Secret 管理的 token，这个 controller 会为新的 `kube-public` Namespace 中某个约定好的 ConfigMap 的内容（一个 kubeconfig 文件）签名。这个对象会对未认证用户开放，从而用一个简单而短的共享 token 完成安全 bootstrap。完整提案可以在[这里](https://github.com/kubernetes/community/blob/master/contributors/design-proposals/cluster-lifecycle/bootstrap-discovery.md)读到。

> 💡 **译注**：新节点加入集群时的根本矛盾是——它还没有任何凭据，却需要一个可信的 apiserver 地址和一份能通过认证的 kubeconfig。Bootstrapping 的做法是把这份 kubeconfig 公开放进 `kube-public`（谁都能读，因此不怕泄露），但用 token 对它做 HMAC 签名。节点只要持有那个短 token，就能验证内容没被篡改，然后据此申请正式证书、走完 TLS Bootstrap。这样「可读」与「可信」被拆成两件事，不再需要把凭据预先塞进镜像或手工分发。

除了让各阶段可以分别调用之外，我们还会新增一个阶段，用 self-hosted 模式（相对于当前的静态 Pod 技术）把控制面跑起来。self-hosted 技术由 CoreOS 在 [bootkube](https://github.com/kubernetes-incubator/bootkube) 中开发，现在会作为一种备选方案并入官方 Kubernetes 产品。感谢 CoreOS 把这个范式向前推进！具体做法是：先用静态 Pod 搭一个临时控制面，把必要的 Deployment、ConfigMap 和 DaemonSet 注入进去，最后关掉临时控制面。目前 etcd 默认仍会是一个静态 Pod。

我们最初支持 self hosting，是因为想支持用 kubeadm 做 patch 版本升级。比如从 v1.6.2 升到 v1.6.4 应该很简单。我们认为内置的升级支持是一个真正的集群生命周期工具的关键能力。不用 self-hosting 也依然可以升级，但那需要更多手工操作。

下图是这一阶段要做的事——控制面自身先被注入成 API 对象，再由 kubelet 接管：

{{< figure src="/images/posts/kubernetes/140-stronger-foundation-for-creating-and-managing-kubernetes-clusters/01-self-hosting.svg" caption="self-hosting 的本质是一次自举：临时控制面只用来把控制面自身写成 Deployment / ConfigMap / DaemonSet，之后由 kubelet 按普通 API 对象来维持它，因此可以直接用 kubectl 和 kubeadm 打补丁升级。" >}}

在稳定化方面，我们想开始跑 kubeadm 的 e2e 测试。在这个 v1.5 周期里我们加了单元测试，接下来会继续提高覆盖率。我们想把它扩展成 per-PR 的 e2e 测试：用 *kubeadm init* 和 *kubeadm join* 起一个集群，跑一些 kubeadm 特有的测试，并可选地跑 Conformance 测试套件。

最后，在安全方面，我们希望 kubeadm 默认就尽可能安全。我们打算在 v1.6 启用 RBAC，收紧 kubelet 以及 kube-dns、kube-proxy 这类内置服务能做的事，也许还会创建拥有不同权限的专用用户账号。

关于发布，我们希望官方的 kubeadm v1.6 二进制出现在 Kubernetes v1.6 的 tarball 里。这意味着我们的发布要与官方发布同步。更多关于我们目前所做工作的细节可以在[这里](https://groups.google.com/d/msg/kubernetes-sig-cluster-lifecycle/P2oh5iHWBsA/ePeoil78BAAJ)找到。一旦可行，我们的目标是把 kubeadm 代码搬到 kubernetes/kubeadm 仓库（这件事目前卡在一些 Kubernetes 代码相关的基础设施问题上，可能需要一段时间才能解决）。

对 v1.6 而言，锦上添花的东西包括一个官方的 CoreOS Container Linux 安装器容器，做的是 debs/rpms 在 Ubuntu/CentOS 上做的那些事。总的来说，扩展发行版支持会是件好事。我们还想采用 [Kubelet Dynamic Settings](https://github.com/kubernetes/kubernetes/pull/29459)，让传给 kubeadm init 的配置自动下发到节点（目前还需要手工配置）。我们希望可以用 kubeadm 测试 HEAD 上的 Kubernetes。

**贯穿 2017 及更远**

除了上面提到的所有事情，我们希望 kubeadm 就是一个生产级（GA）的工具，你可以用它 bootstrap 一个 Kubernetes 集群。我们希望 HA/multi-master 在各平台上都比现在容易得多（尽管 kops 今天已经在 AWS 上把这件事变简单了！）。我们希望云厂商是 out-of-tree、可单独安装的。*kubectl apply -f my-cloud-provider-here.yaml* 就应该直接生效。文档应该更健壮、更深入。Container Runtime Interface（CRI）和 Federation 应该能与 kubeadm 良好配合。过时的入门指南应该被删掉，免得误导新用户。

**重构云厂商集成插件**

现在，云厂商集成是被编译进 controller-manager、kubelet 和 API Server 里的。这一点，加上围绕 Kubernetes 不断增长的兴趣，使得把云厂商集成编译进核心变得不可维护。明显是厂商特有的特性不应该属于 Kubernetes 核心项目，而应该作为第三方厂商的 addon 提供。所有云相关的东西都应该被搬进一个 controller，如果有需要就搬进几个。这个 controller 由第三方（通常就是做这个集成的公司）维护，并实现云特有的功能。这次从 in-core 到 out-of-core 的迁移确实是有破坏性的，但它有非常好的副作用：核心更精简、让现有七家云之外的更多云也能与 Kubernetes 集成、安装也容易得多。举例来说，你可以把 cloud controller 二进制跑在一个 Deployment 里，然后用 *kubectl apply* 轻松安装。

v1.6 的计划是让下面这些成为可能：

- 创建并运行 out-of-core 的云厂商集成 controller
- 在 Kubernetes 发布里附带一个新的临时二进制：`cloud-controller-manager`。这个二进制会包含现有的七家云厂商，用作验证、测试和迁移到新流程的手段。
  在未来的版本里（提议是 v1.9），`--cloud-provider` 参数会停止生效，临时的 cloud-controller-manager 二进制也不再随版本发布。取而代之的是一个类似 kubernetes/cloud-providers 的仓库，作为官方验证过的云厂商演进与存在的地方，但那里面的所有 provider 彼此独立。（issue [#2770](https://github.com/kubernetes/kubernetes/issues/2770)；提案 [#128](https://github.com/kubernetes/community/pull/128)；代码 [#3473](https://github.com/kubernetes/kubernetes/pull/34273)。）

**v1.4 到 v1.5 的变更日志**

**kubeadm**

v1.5 是 kubeadm 的一个稳定化版本。我们花了力气让 kubeadm 更友好、更透明、更稳定。也加了一些让它更可配置的新特性。

下面是变更的一小段摘录：

- 让 kubeadm 的*控制台输出*更干净、更*友好* [#37568](https://github.com/kubernetes/kubernetes/pull/37568)
- 实现了 *kubeadm reset*，以及 drain 并清理一个节点 [#34807](https://github.com/kubernetes/kubernetes/pull/34807) 和 [#37831](https://github.com/kubernetes/kubernetes/pull/37831)
- 实现了*预检（preflight checks）*，环境不合法就快速失败 [#34341](https://github.com/kubernetes/kubernetes/pull/34341) 和 [#36334](https://github.com/kubernetes/kubernetes/pull/36334)
- *kubectl logs* 和 *kubectl exec* 现在可以与 kubeadm 一起使用 [#37568](https://github.com/kubernetes/kubernetes/pull/37568)
- 以及很多其他改进，请阅读完整的[变更日志](https://github.com/kubernetes/kubeadm/blob/master/CHANGELOG.md)。

**kops**

下面是变更的一小段摘录：

- 支持 CNI 网络插件（Weave、Calico、Kope.io）
- 完全私有化部署，节点和 master 都没有公网 IP
- 改进集群的滚动更新，尤其是 HA 集群
- 除 Debian 外支持 CentOS / RHEL / Ubuntu 操作系统，并支持 sysdig 与 perf 工具

去看看 [kops 发布页](https://github.com/kubernetes/kops/releases)，了解最新最好的 kops 版本信息。

**小结**

简而言之，我们对前方的路线图感到兴奋，会在接下来的版本中把这些改进带给你。我们希望这会让上手体验容易得多，并带来 Kubernetes 采用率的提升。

感谢所有的反馈和贡献。希望这让你对我们正在做的事有所了解，也鼓励你来参加我们的会议打个招呼！

## 总结

- **边界比功能更重要。** kubeadm 只负责所有部署方式共有的 bootstrap 阶段，并明确不碰机器 provisioning；kops 负责从安装到删除的整条生命周期，长远会把 bootstrap 阶段交回给 kubeadm。这种分工是「更坚实基础」的实际含义。
- **可组合是 kubeadm 的设计主线。** 每个阶段可单独调用，意味着组织可以只替换自己需要定制的那一步（比如证书分发），其余继续用 kubeadm，而不是整包弃用。
- **self-hosting 是为了升级，不是为了好看。** 把控制面变成普通 API 对象之后，patch 版本升级才能用 kubeadm 直接完成；不用 self-hosting 也能升，但要更多手工。
- **BootstrapSigner 解决了「怎么安全地信任一个新节点」。** 用 Secret 里的 token 为 `kube-public` 中约定的 ConfigMap 签名，未认证用户可读但可校验，于是不再需要 kube-discovery 那种额外镜像来做发现。
- **把云厂商插件搬出核心是破坏性变更，但收益明确。** 核心更精简、接入的云更多、安装更简单；代价是过渡期要同时维护 `--cloud-provider` 与 `cloud-controller-manager` 两条路径，且提案中的 v1.9 会真正断掉旧参数。
- 一句话：好的集群生命周期工具应该把「所有部署都一样的部分」和「每个环境都不一样」的部分切开，而不是替你把后者也决定掉。
