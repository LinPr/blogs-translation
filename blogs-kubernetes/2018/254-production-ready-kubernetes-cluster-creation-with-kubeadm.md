# 用 kubeadm 创建生产级 Kubernetes 集群

> 原文标题：Production-Ready Kubernetes Cluster Creation with kubeadm
> 原文链接：https://kubernetes.io/blog/2018/12/04/production-ready-kubernetes-cluster-creation-with-kubeadm/
> 发布日期：2018-12-04
> 原文作者：Lucas Käldström（CNCF）、Luc Perkins（CNCF）

---

## 核心要点

- kubeadm 从 beta 毕业到 stable/GA，它自 2016 年起由 SIG Cluster Lifecycle 持续开发，目标是引导**最小可用且符合 Certified Kubernetes 规范**的集群。
- 核心接口只有两条命令：`kubeadm init` 创建控制平面节点，`kubeadm join` 把工作节点接入；此外还提供升级、token 与证书续期等运维工具。
- kubeadm 明确**不负责**四件事：基础设施供给、第三方网络、非关键 add-on（监控/日志/可视化）、特定云厂商集成——基础设施供给交给 Cluster API 等项目。
- GA 体现在六个域：CLI 遵循 Kubernetes 弃用策略的第 5a 条（GA 命令至少保留 12 个月）、控制平面以 Static Pod 运行、**v1beta1** 配置文件 API、`kubeadm init phase` 细粒度步骤、`kubeadm upgrade` 完整支持 minor 版本升级、etcd 默认全链路 TLS。
- 五类典型用户都能受益：想快速试玩的**新用户**（Minikube 内部其实就在跑 kubeadm）、管裸机的**系统管理员**、要自建 Kubernetes 服务的**云厂商**、需要深度定制的**组织**，以及基于 kubeadm 做**更高层工具**的开发者。
- 1.13 周期内，`kubeadm upgrade` 支持在 minor 与 patch 版本间平滑升级，例如 v1.12.2 → v1.13.1、v1.13.1 → v1.13.3。

## 导读

这篇是 kubeadm 进入 GA 时的定位说明，回答的问题很具体：kubeadm 到底管什么、不管什么，以及「GA」对一个集群引导工具意味着什么。作者把范围划分得很清楚——它只覆盖每个 Kubernetes 集群都有的公共部分，也就是控制平面，其余交给基础设施工具、CNI 插件和 add-on。文章随后逐条说明了 GA 级成熟度体现在哪六个方面，并用五类用户画像说明谁会因此受益。读完之后你会明白，为什么 kubeadm 适合作为「底层构建块」而不是一站式安装器，也能判断自己属于哪一类使用者。

---

[kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 是一个让 Kubernetes 管理员能快速、轻松引导出最小可用集群的工具，而且这些集群完全符合 [Certified Kubernetes](https://github.com/cncf/k8s-conformance/blob/master/terms-conditions/Certified_Kubernetes_Terms.md) 的规范要求。它自 2016 年起由 [SIG Cluster Lifecycle](https://github.com/kubernetes/community/tree/master/sig-cluster-lifecycle) 持续开发，现在我们很高兴地宣布：它已经从 beta 毕业到 stable，正式可用（GA）了！

kubeadm 的这个 GA 版本是 Kubernetes 生态演进中的一个重要事件，它为「稳定性至关重要」的这个领域带来了稳定性。

kubeadm 的目标是为 Kubernetes 集群的搭建与管理提供一个基础性实现。kubeadm 自带最佳实践的默认值，但也可以定制，以支持其他生态需求或厂商特有的做法。kubeadm 在设计上很容易被集成进更大的部署系统与工具里。

## kubeadm 的范围

kubeadm 专注于在既有基础设施上引导 Kubernetes 集群，并执行一组必要的维护任务。kubeadm 接口的核心非常简单：运行 [`kubeadm init`](https://kubernetes.io/docs/reference/setup-tools/kubeadm/kubeadm-init/) 创建新的控制平面节点，运行 [`kubeadm join`](https://kubernetes.io/docs/reference/setup-tools/kubeadm/kubeadm-join/) 把工作节点加入控制平面。此外还包含管理已引导集群的工具，例如控制平面升级、token 与证书续期。

为了让 kubeadm 保持精简、专注且与厂商/基础设施无关，以下任务不在它的范围之内：

- 基础设施供给
- 第三方网络
- 非关键 add-on，例如监控、日志与可视化
- 特定云厂商的集成

举例来说，基础设施供给留给 SIG Cluster Lifecycle 的其他项目，比如 [Cluster API](https://github.com/kubernetes-sigs/cluster-api)。kubeadm 只覆盖每个 Kubernetes 集群的公约数：[控制平面](https://kubernetes.io/docs/concepts/overview/components/#control-plane-components)。用户可以在集群创建*之后*，自行安装偏好的网络方案与其他 add-on。

![kubeadm 的职责边界：左侧是它保证的公共骨架（控制平面引导、节点加入、升级与配置 API），右侧是它刻意留给生态的部分，两者之间靠「用户自行安装」衔接。](/images/posts/kubernetes/254-production-ready-kubernetes-cluster-creation-with-kubeadm/01-kubeadm-scope.svg)

> 💡 **译注**：为什么 kubeadm 要刻意「少做事」？因为它想成为一个**可被复用的构建块**，而不是又一个会跟其他工具抢地盘的安装器。基础设施供给在不同环境里差异极大（裸机 PXE、云厂商 API、Cluster API 的 Machine 对象），第三方网络也有多种实现，一旦 kubeadm 内建其中任何一种，就等于替用户做了技术选型，还会把这些组件的发版节奏绑到 Kubernetes 的发版节奏上——这正是 in-tree 存储曾经踩过的坑。把范围收窄到「每个集群都必须有的控制平面」，才换来了「几乎任何环境都能用 kubeadm 起一个合规集群」这个性质。

## kubeadm GA 意味着什么

「正式可用」对不同项目有不同含义。对 kubeadm 来说，GA 不仅意味着「创建一个符合规范的 Kubernetes 集群」这个流程现在稳定了，还意味着 kubeadm 足够灵活，能支撑各种各样的部署选项。

我们认为 kubeadm 在以下几个重要维度上都达到了 GA 级成熟度：

- **稳定的命令行体验** —— kubeadm CLI 遵循 [Kubernetes 弃用策略的第 #5a 条 GA 规则](https://kubernetes.io/docs/reference/using-api/deprecation-policy/#deprecating-a-flag-or-cli)：一个在 GA 版本中存在的命令或参数，在被弃用后至少还要保留 12 个月。
- **稳定的底层实现** —— kubeadm 现在创建新 Kubernetes 集群所用的方法，短期内不应该再变化。例如，控制平面以一组 Static Pod 的形式运行，[`kubeadm join`](https://kubernetes.io/docs/reference/setup-tools/kubeadm/kubeadm-join/) 流程使用 bootstrap token，而 [kubelet](https://kubernetes.io/docs/reference/command-line-tools-reference/kubelet/) 的配置走 [ComponentConfig](https://github.com/kubernetes/enhancements/blob/master/keps/sig-cluster-lifecycle/wgs/115-componentconfig)。
- **配置文件 schema** —— 借助新的 **v1beta1** API 版本，你现在可以用声明式的方式调整集群几乎每一个部分，从而围绕 kubeadm 构建的集群搭出「GitOps」流程。在未来的版本里，我们计划以最小的改动（也许无需任何改动）把该 API 毕业到 **v1**。
- **kubeadm 的「工具箱」接口** —— 也叫 **phases**。如果你不想执行 [`kubeadm init`](https://kubernetes.io/docs/reference/setup-tools/kubeadm/kubeadm-init/) 的全部任务，可以改用 `kubeadm init phase` 命令执行更细粒度的动作（例如生成证书，或生成控制平面 [Static Pod](https://kubernetes.io/docs/tasks/administer-cluster/static-pod/) 的清单）。
- **minor 版本之间的升级** —— [`kubeadm upgrade`](https://kubernetes.io/docs/reference/setup-tools/kubeadm/kubeadm-upgrade/) 命令现在完全 GA。它会替你处理控制平面升级，其中包括 [etcd](https://etcd.io)、[API Server](https://kubernetes.io/docs/reference/using-api/api-overview/)、[Controller Manager](https://kubernetes.io/docs/reference/command-line-tools-reference/kube-controller-manager/) 与 [Scheduler](https://kubernetes.io/docs/reference/command-line-tools-reference/kube-scheduler/) 的升级。你可以在 minor 或 patch 版本之间无缝升级集群（例如 v1.12.2 -> v1.13.1，或 v1.13.1 -> v1.13.3）。
- **etcd 的搭建** —— [etcd](https://etcd.io) 现在的搭建方式默认就是安全的，各处通信都有 TLS，并且可以在需要时扩展为高可用集群。

## 谁会从稳定版 kubeadm 中受益

SIG Cluster Lifecycle 梳理出了几类可能的 kubeadm 用户画像，不过我们也预期 GA 之后的 kubeadm 能满足更多其他场景。

清单如下：

- 你是想试试 Kubernetes 的**新用户**。kubeadm 是在 [Linux 机器](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/)上把集群跑起来最快的方式。如果你在 Mac 或 Windows 工作站上用 [Minikube](https://github.com/kubernetes/minikube)，那你其实已经在 Minikube 虚拟机里跑着 kubeadm 了！
- 你是负责在裸机上搭建 Kubernetes 的**系统管理员**，希望快速创建既安全、又符合最佳实践、同时高度可配置的 Kubernetes 集群。
- 你是**云厂商**，想在自家云服务组合里加上 Kubernetes 产品。kubeadm 是在低层次上创建集群的首选工具。
- 你是**需要高度定制 Kubernetes 集群的组织**。[Amazon EKS](https://aws.amazon.com/eks/) 和 [Google Kubernetes Engine](https://cloud.google.com/kubernetes-engine/) 这类现成的公有云产品满足不了你；你需要针对自己的硬件、安全、策略和其他需求定制的 Kubernetes 集群。
- 你在做一个**比 kubeadm 更高层的集群创建工具**，要从零开始构建集群体验，但又不想重复造轮子。你可以在 kubeadm 之上做「rebase」，复用 kubeadm 提供的通用引导工具。已经有一些社区工具采用了 kubeadm，而它也非常适合 [Cluster API](https://github.com/kubernetes-sigs/cluster-api) 的实现。

以上所有用户都能从 kubeadm 毕业到稳定 GA 状态中受益。

## kubeadm 用户调查

虽然 kubeadm 已经 GA，SIG Cluster Lifecycle 仍会继续致力于改善管理 Kubernetes 集群的用户体验。我们正在发起一项调查，收集社区对 kubeadm 的反馈，用于后续改进。

调查地址是 <https://bit.ly/2FPfRiZ>。非常期待你的参与！

## 感谢社区！

如果没有为这个 SIG 持续贡献的优秀的人们，这个版本不可能实现。SIG Cluster Lifecycle 想特别感谢几位关键的 kubeadm 贡献者：

| **姓名** | **组织** | **角色** |
| --- | --- | --- |
| [Tim St. Clair](https://github.com/timothysc) | Heptio | SIG 联合主席 |
| [Robert Bailey](https://github.com/roberthbailey) | Google | SIG 联合主席 |
| [Fabrizio Pandini](https://github.com/fabriziopandini) | 独立 | Approver |
| [Lubomir Ivanov](https://github.com/neolit123) | VMware | Approver |
| [Mike Danese](https://github.com/mikedanese) | Google | 荣休 Approver |
| [Ilya Dmitrichenko](https://github.com/errordeveloper) | Weaveworks | 荣休 Approver |
| [Peter Zhao](https://github.com/xiangpengzhao) | ZTE | Reviewer |
| [Di Xu](https://github.com/dixudx) | Ant Financial | Reviewer |
| [Chuck Ha](https://github.com/chuckha) | Heptio | Reviewer |
| [Liz Frost](https://github.com/liztio) | Heptio | Reviewer |
| [Jason DeTiberus](https://github.com/detiber) | Heptio | Reviewer |
| [Alexander Kanievsky](https://github.com/kad) | Intel | Reviewer |
| [Ross Georgiev](https://github.com/rosti) | VMware | Reviewer |
| [Yago Nobre](https://github.com/yagonobre) | Nubank | Reviewer |

我们还要感谢所有让自家开发者能参与 Kubernetes 工作的公司，以及所有以各种方式让 kubeadm 达到今天这种稳定程度的人！

## 关于作者

### Lucas Käldström

- kubeadm 子项目负责人、SIG Cluster Lifecycle 联合主席
- Kubernetes 上游合约开发者，最近两年为 [Weaveworks](https://weave.works) 提供合约工作
- CNCF Ambassador
- GitHub：[luxas](https://github.com/luxas)

### Luc Perkins

- [CNCF](https://cncf.io) 开发者布道师
- Kubernetes SIG Docs 贡献者、SIG Docs 工具工作组主席
- GitHub：[lucperkins](https://github.com/lucperkins)

---

## 总结

- **kubeadm 的定位是「公约数」，不是「全家桶」。** 它只保证控制平面这类每个集群都有的部分，网络、add-on、云集成全部外置；这既是它能在裸机、云、边缘通吃的代价，也是它 GA 后不会被生态演进拖垮的原因。
- **GA 的实质是承诺，要看六条具体证据。** 12 个月的 CLI 保留承诺、Static Pod 的运行方式、v1beta1 配置 schema、`phase` 子命令、`upgrade` 覆盖控制平面全套组件、etcd 默认 TLS——任何一条不成立，就不能算真正可依赖。
- **`phase` 加 `v1beta1` 才是可运维性的关键。** 前者把 `init` 拆成可单独执行、可审计的步骤；后者让整个集群定义能进版本库。两者结合，kubeadm 才从一个「安装脚本」变成一个可被上层工具编排的组件。
- **升级路径是明确支持 minor 跨度的。** v1.12.2 → v1.13.1 这种跨 minor 的升级由 `kubeadm upgrade` 负责，包含 etcd 与各控制平面组件；但 etcd 的高可用扩展仍需在搭建阶段就规划好。
- **如果你在用 Minikube，你已经在用 kubeadm 了。** 这条信息很实用：本地开发环境行为与生产引导流程的一致性，能提前暴露不少配置问题。
- **边界之外的坑要自己扛。** CNI 的选择、节点的基础设施准备、监控日志这些 add-on 都不归 kubeadm 管；上线前要把这些工作纳入同一份部署清单，否则「集群起来了但网络不通」是最常见的第一次踩坑。
