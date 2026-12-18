# kubeadm 七岁生日快乐！

> 原文标题：Happy 7th Birthday kubeadm!
> 原文链接：https://kubernetes.io/blog/2023/09/26/happy-7th-birthday-kubeadm/
> 发布日期：2023-09-26
> 原文作者：Fabrizio Pandini (VMware)

---

## 核心要点

- kubeadm 的故事从 2016 年 9 月的博客《How we made Kubernetes insanely easy to install》开始，两年后（2018 年 12 月）达到 GA 并宣布可用于生产环境，此后是持续的小步改进。
- 接口只有两个动词：`kubeadm init` 建控制平面、`kubeadm join` 加入节点；此外还包含集群升级、token 与证书续期等维护工具。
- 为保持精简与厂商中立，kubeadm 明确不负责基础设施准备、第三方网络、非关键 add-on 和特定云厂商集成——基础设施准备交给 Cluster API 等 SIG Cluster Lifecycle 项目。
- kubeadm 只覆盖每个 Kubernetes 集群都有的公共部分（控制平面），用户可在集群创建**之后**自行安装网络方案和其他 add-on。
- 站在 kubeadm 之上的项目已成规模：minikube、kind、Cluster API、Kubespray，以及更多未被点名的项目。

## 导读

这是一篇生日祝文，没有新特性也没有弃用公告，但它把 kubeadm 的边界讲得很清楚：什么该做、什么坚决不做。对于需要判断「这个需求该提给 kubeadm 还是该自己解决」的运维者来说，这份边界声明比任何 changelog 都有用。文章回顾了从 2016 年那条「让 Kubernetes 装起来简单得离谱」的博客，到 2018 年 GA，再到今天这条平稳的改进曲线，并解释了为什么 kubeadm 坚持只做 `init` 和 `join` 两件事。最后作者把功劳归给了社区——包括那些在 kubeadm 之上构建发行版和本地环境的项目。

---

这一路走来真是漫长！

起点是 2016 年 9 月的最初那篇博客[《How we made Kubernetes insanely easy to install》](https://kubernetes.io/blog/2016/09/how-we-made-kubernetes-easy-to-install/)，随后是一段激动人心的成长，并在两年后达到正式可用（GA）——[《Production-Ready Kubernetes Cluster Creation with kubeadm》](https://kubernetes.io/blog/2018/12/04/production-ready-kubernetes-cluster-creation-with-kubeadm/)。

再之后，是一股持续、稳定、可靠的小改进之流，直到今天仍在继续。

## kubeadm 是什么？（快速回顾）

kubeadm 专注于在既有基础设施上引导 Kubernetes 集群，并执行一组不可或缺的维护任务。kubeadm 接口的核心相当简单：新的控制平面节点通过运行 [`kubeadm init`](https://kubernetes.io/docs/reference/setup-tools/kubeadm/kubeadm-init/) 创建，
工作节点则通过运行 [`kubeadm join`](https://kubernetes.io/docs/reference/setup-tools/kubeadm/kubeadm-join/) 加入控制平面。
此外还包含管理已引导集群的工具，例如控制平面升级、token 与证书续期。

为了让 kubeadm 保持精简、专注且不绑定厂商与基础设施，以下任务不在其范围内：

- 基础设施准备
- 第三方网络
- 非关键 add-on，例如监控、日志与可视化
- 特定云厂商的集成

举例来说，基础设施准备被留给 SIG Cluster Lifecycle 的其他项目，例如
[Cluster API](https://cluster-api.sigs.k8s.io/)。kubeadm 只覆盖每个 Kubernetes 集群共有的那部分：
[控制平面](https://kubernetes.io/docs/concepts/architecture/#control-plane-components)。
用户可以在集群创建**之后**，在自己的 Kubernetes 之上安装偏好的网络方案和其他 add-on。

在幕后，kubeadm 做的事情很多。这个工具确保你拥有全部关键组件：
etcd、API server、scheduler、controller manager。你可以加入更多控制平面节点以提升韧性，
也可以加入工作节点来运行你的负载。集群 DNS 与 kube-proxy 会为你配置好。
组件之间的 TLS 会被启用，并用于传输加密。

> 💡 **译注**：为什么 kubeadm 要主动划出这条「不做」的清单？因为一旦它开始管网络或云厂商集成，就会立刻陷入两难：内建一套默认实现，等于替用户做了技术选型，且要长期背负兼容性；为每家云写适配，则违背厂商中立，并且永远追不上云 API 的变化。划清边界之后，kubeadm 的契约变得可测试、可承诺——「`init` 加 `join` 就能得到一个符合规范的、可被任何 CNI 和 add-on 接管的最小集群」。这也解释了它在 2018 年就能宣布 GA：范围小到可以真正说完。

## 一起庆祝！kubeadm 的过去、现在与未来

总的来说，kubeadm 的故事与 Kubernetes 的故事紧紧交织在一起，也与这个了不起的社区紧紧交织在一起。

因此，庆祝 kubeadm，首先是在庆祝这个社区——一群人汇聚力量，为引导 Kubernetes 集群寻找共识，寻找一个最小可用的工具。

这个工具在过去和现在都对 Kubernetes 的成功起到了关键作用，而 kubeadm 价值主张的主线可以归纳为两点：

- 对「让绝大多数用户的事情简单到极致」的执念：`kubeadm init` 与 `kubeadm join`，你要的就这些！
- 对清晰界定的问题范围的锐利聚焦：在既有基础设施上引导 Kubernetes 集群。正如我们的口号所说：*keep it simple, keep it extensible!*（保持简单，保持可扩展）

这条主线、这份清晰的契约，是整个 kubeadm 用户群所依赖的基础，而本文也是为 kubeadm 的用户们而写的庆祝。

我们对用户的任何反馈深表感谢，感谢他们通过 Slack、GitHub、社交媒体、博客、每一次 KubeCon 现场以及世界各地的各种 meetup 持续展现对这个工具的热情。请继续！

这么多年过去，依然让我惊叹的是人们基于 kubeadm 构建出的东西，而到今天，已经有一份很长、非常活跃的项目清单在做这件事：

- [minikube](https://minikube.sigs.k8s.io/)
- [kind](https://kind.sigs.k8s.io/)
- [Cluster API](https://cluster-api.sigs.k8s.io/)
- [Kubespray](https://kubespray.io/)
- 以及更多；如果你今天在用 Kubernetes，很有可能你正在用 kubeadm，只是自己不知道 😜

这个社区、kubeadm 的用户、基于 kubeadm 构建的项目，是 kubeadm 七岁生日庆祝中的亮点，也是接下来一切的基础！

保持关注，也随时欢迎联系我们！

- 今天就用 [kubeadm](https://kubernetes.io/docs/setup/) 安装 Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

---

## 总结

- **这份边界清单本身就是最重要的信息。** 想做基础设施准备、CNI 选型、监控栈落地，这些都不该提给 kubeadm；对应的归属是 Cluster API、CNI 项目和你自己的 add-on 管理流程。
- **「最小可用」是一种长期设计选择，不是早期妥协。** 七年后 kubeadm 仍然只有 `init` 和 `join` 两个主动词，其余都是围绕已建集群的维护动作，这个克制是它能跨版本稳定演进的原因。
- **生态位比功能列表更能说明一个项目的价值。** minikube、kind、Cluster API、Kubespray 都把 kubeadm 当作底层引导器，这说明它提供的恰好是那一层不会随上层变化而失效的公共能力。
- **读这篇文章不必期待技术细节。** 它没有新特性、没有弃用公告，适合用来理解项目的自我定位；要判断具体行为请查对应版本的 kubeadm 文档。
