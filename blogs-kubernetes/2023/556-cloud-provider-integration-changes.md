# Kubernetes 1.29：云厂商集成现在已是独立组件

> 原文标题：Kubernetes 1.29: Cloud Provider Integrations Are Now Separate Components
> 原文链接：https://kubernetes.io/blog/2023/12/14/cloud-provider-integration-changes/
> 发布日期：2023-12-14
> 原文作者：Michael McCune (Red Hat), Andrew Sy Kim (Google)

---

## 核心要点

- v1.29 起，Kubernetes 与云基础设施的集成**必须**通过额外组件完成；默认情况下，只要 `--cloud-provider` 指定了任何遗留的内置 provider，组件会直接 **abort**。
- 变化的实质是两个 feature gate 的默认值翻转：`DisableCloudProviders` 与 `DisableKubeletCloudCredentialProviders` 从 `false` 改为 `true`，此后 `--cloud-provider` 唯一合法的值是 `external`。
- 受影响的是 **Azure、GCE、vSphere** 用户；AWS 与 OpenStack 的内置代码已分别在 1.27 和 1.26 移除，早已无法回退。
- 推荐路径是迁移到外部 cloud controller manager：为 kube-apiserver、kube-controller-manager、kubelet 全部加上 `--cloud-provider=external`，并部署对应 provider 的 CCM。
- 回退只需在三个组件上追加 `--feature-gates=DisableCloudProviders=false,DisableKubeletCloudCredentialProviders=false`，但这条路最早会在 **v1.31** 被彻底关死。

## 导读

这是一次典型的「默认值变更型」破坏性改动：代码还在，行为却反过来了。KEP-2395 从 2019 年立项起，目标就是把所有云厂商相关代码搬出 Kubernetes 主仓库；v1.29 是这条路上第一个会让未迁移集群起不来的版本。文章把读者分成三类——停在 1.28 以上且不在 Azure/GCE/vSphere 的、在这三家云上的、从 1.26 之前升级的——各自给出该做什么。读完你能判断自己属于哪一类，以及迁移到 external CCM 和暂时关掉 feature gate 这两条路的代价差在哪。

---

对 Kubernetes v1.29 来说，你需要额外的组件才能把 Kubernetes 集群与云基础设施提供商集成起来。默认情况下，如果你试图用任何一个遗留的、编译进二进制的云厂商集成来指定云厂商，v1.29 的组件会直接 **abort**。如果你想用遗留集成，必须显式重新开启——而未来的版本会连这个选项也一并移除。

2018 年，[Kubernetes 社区同意成立 Cloud Provider 特别兴趣小组（SIG）](https://kubernetes.io/blog/2019/04/17/the-future-of-cloud-providers-in-kubernetes/)，使命是把所有云厂商集成外置，并移除所有已有的 in-tree 云厂商集成。2019 年 1 月，Kubernetes 社区批准了 [KEP-2395：移除 in-tree 云厂商代码](https://github.com/kubernetes/enhancements/tree/master/keps/sig-cloud-provider/2395-removing-in-tree-cloud-providers)的初稿。该 KEP 定义了一套流程，用于把云厂商相关代码从 Kubernetes 核心源码树中移除。KEP 原文写道：

> 这项工作的动机（原文拼写为 Motiviation）是让云厂商能够独立于 Kubernetes 核心发布周期来开发和发布。云厂商代码的解耦使得「Kubernetes 核心」与生态中的云厂商之间可以分离关注点。此外，这还确保生态中所有云厂商都以一致且可扩展的方式与 Kubernetes 集成。

经过多年开发和众多贡献者的协作，遗留云厂商集成的默认行为正在改变。这意味着用户需要确认自己的 Kubernetes 配置，某些情况下还要运行外部 cloud controller manager。这些变化在 Kubernetes 1.29 生效；继续往下读，判断你是否受影响、需要做哪些改动。

更新后的默认设置影响很大一部分 Kubernetes 用户，并且对之前使用 in-tree provider 集成的人来说**需要做出改动**。遗留集成曾提供对 Azure、AWS、GCE、OpenStack 和 vSphere 的兼容；不过 AWS 和 OpenStack 的编译内置集成已分别在 Kubernetes 1.27 和 1.26 中移除。

## 变化是什么？

最基础的一层变化，是两个 [feature gate](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)的默认值从 false 变为 true。这两个 gate——`DisableCloudProviders` 和 `DisableKubeletCloudCredentialProviders`——控制着 [kube-apiserver](https://kubernetes.io/docs/reference/command-line-tools-reference/kube-apiserver/)、[kube-controller-manager](https://kubernetes.io/docs/reference/command-line-tools-reference/kube-controller-manager/) 和 [kubelet](https://kubernetes.io/docs/reference/command-line-tools-reference/kubelet/) 如何调用这些组件中内置的云厂商相关代码。当这两个 gate 为 true（也就是默认值）时，`--cloud-provider` 命令行参数唯一被识别的值是 `external`。

来看[官方 Kubernetes 文档](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/)对这两个 gate 的说明：

> `DisableCloudProviders`：禁用 `kube-apiserver`、`kube-controller-manager` 和 `kubelet` 中与 `--cloud-provider` 组件参数相关的任何功能。

> `DisableKubeletCloudCredentialProviders`：禁用 kubelet 中用于向云厂商容器镜像仓库认证以获取镜像拉取凭证的 in-tree 功能。

beta 之后的下一阶段是完全移除；从那个版本开始，你将无法再把这两个 gate 覆盖回 false。

下图是变化前后的控制流对比：

{{< figure src="/images/posts/kubernetes/556-cloud-provider-integration-changes/01-ccm-split.svg"
    caption="v1.29 默认把云厂商逻辑从 kube-apiserver / kube-controller-manager / kubelet 中剥离，改由独立的 cloud controller manager 承担；内置 provider 只有在把两个 feature gate 显式设回 false 时才恢复。" >}}

## 你需要做什么？

如果你是从 Kubernetes 1.28 及以上升级，且不在 Azure、GCE 或 vSphere 上，那么无需任何改动。如果你**确实**在 Azure、GCE 或 vSphere 上，或者从 1.28 之前的版本升级，请继续往下读。

历史上，Kubernetes 内置了包括 AWS、Azure、GCE、OpenStack 和 vSphere 在内的一组云厂商代码。自 [KEP-2395](https://github.com/kubernetes/enhancements/tree/master/keps/sig-cloud-provider/2395-removing-in-tree-cloud-providers) 提出以来，社区一直在推进移除这些云厂商代码。OpenStack 的 provider 代码在 1.26 移除，AWS 的在 1.27 移除。这意味着从受影响云厂商与版本升级的用户，需要修改自己的部署。

### 在 Azure、GCE 或 vSphere 上升级

这种配置下升级有两个选项：迁移到外部 cloud controller manager，或者继续使用 in-tree provider 代码。虽然推荐迁移到外部 cloud controller manager，但在某些场景下继续当前行为也是合理的。请按你的需求选择最合适的方案。

> 💡 **译注**：为什么「关掉 feature gate」不能当长期方案？因为 feature gate 的默认值翻转只是第一步，按 KEP-2395 的路线图，紧随 beta 之后是彻底移除代码——届时 `--feature-gates` 里写 `false` 不会有任何效果，组件会忽略这个已不存在的开关。也就是说，回退动作买到的只是「再拖一两个版本」的时间，而迁移到外部 CCM 才是唯一有未来的路径。先把 CCM 部署起来、再切 `--cloud-provider=external`，比反过来安全得多：后者会让节点在没有 CCM 的情况下缺少 providerID 而无法正常调度。

#### 迁移到外部 cloud controller manager

在情况允许时，迁移到外部 cloud controller manager 是推荐的升级路径。为此，你需要为 `kube-apiserver`、`kube-controller-manager` 和 `kubelet` 组件启用 `--cloud-provider=external` 命令行参数；此外还要为你的 provider 部署一个 cloud controller manager。

安装和运行 cloud controller manager 是个比本文篇幅更大的话题；如果你想了解更多，请阅读 [Cloud Controller Manager 管理](https://kubernetes.io/docs/tasks/administer-cluster/running-cloud-controller/)和[把复制的控制面迁移到 Cloud Controller Manager](https://kubernetes.io/docs/tasks/administer-cluster/controller-manager-leader-migration/)的文档。具体云厂商实现的链接见下文「Kubernetes 项目提供的云厂商集成」。

#### 继续使用 in-tree provider 代码

如果你希望继续使用 Kubernetes 的 in-tree 云厂商代码，需要修改 `kube-apiserver`、`kube-controller-manager` 和 `kubelet` 的命令行参数，关闭 `DisableCloudProviders` 和 `DisableKubeletCloudCredentialProviders` 这两个 feature gate。做法是在上述命令的参数里加上：

```
--feature-gates=DisableCloudProviders=false,DisableKubeletCloudCredentialProviders=false
```

*请注意，如果你在命令行上还有其他 feature gate 改动，需要把它们和这两个 gate 写在一起。*

**注意**：这些 feature gate 会在即将到来的版本中被锁定为 `true`。把这两个 gate 设为 `false` 应作为最后手段。强烈建议迁移到外部 cloud controller manager，因为 in-tree provider 最早计划在 Kubernetes 1.31 中移除。

### 在其他 provider 上升级

对于 Azure、GCE、vSphere 之外的 provider，好消息是外部 cloud controller manager 应该已经启用了。你可以通过检查集群中各 kubelet 的 `--cloud-provider` 参数来确认：如果使用外部 provider，它的值会是 `external`。AWS 和 OpenStack 的 provider 代码在 1.27 发布之前就已从 Kubernetes 中移除。AWS、Azure、GCE、OpenStack 和 vSphere 之外的 provider 从未被包含进 Kubernetes，因此它们从一开始就是作为外部 cloud controller manager 存在的。

### 从更早的 Kubernetes 版本升级

如果你从 1.26 之前的 Kubernetes 版本升级，并且使用的是 AWS、Azure、GCE、OpenStack 或 vSphere，那么你需要启用 `--cloud-provider=external` 参数，并按建议为你的 provider 安装和运行 cloud controller manager。

请阅读 [Cloud Controller Manager 管理](https://kubernetes.io/docs/tasks/administer-cluster/running-cloud-controller/)和[把复制的控制面迁移到 Cloud Controller Manager](https://kubernetes.io/docs/tasks/administer-cluster/controller-manager-leader-migration/)的文档。具体云厂商实现见下文链接。

## 去哪里找 cloud controller manager？

归根结底，这份公告讲的是过去被包含在 Kubernetes 里的那些云厂商集成。随着这些组件走出 Kubernetes 核心代码、进入各自的仓库，有几点值得注意：

第一，SIG Cloud Provider 为希望为任意 provider 编写 cloud controller manager 的开发者提供了参考框架。这些控制器的运行方式以及如何开始构建自己的实现，见 [cloud-provider 仓库](https://github.com/kubernetes/cloud-provider)。

第二，Kubernetes 可用的 cloud controller manager 有很多。本文讨论的是历史上随 Kubernetes 一起提供、现在正被移除的那些 provider 集成。如果你需要自己 provider 的 cloud controller manager 而这里没有列出，请联系你要集成的云厂商，或向 [Kubernetes SIG Cloud Provider 社区](https://github.com/kubernetes/community/tree/master/sig-cloud-provider)寻求帮助和建议。值得一提的是，虽然目前大多数 cloud controller manager 是开源的，但情况未必永远如此。用户应始终联系自己的云厂商，了解在其基础设施上是否有更受推荐的做法。

### Kubernetes 项目提供的云厂商集成

- AWS - <https://github.com/kubernetes/cloud-provider-aws>
- Azure - <https://github.com/kubernetes-sigs/cloud-provider-azure>
- GCE - <https://github.com/kubernetes/cloud-provider-gcp>
- OpenStack - <https://github.com/kubernetes/cloud-provider-openstack>
- vSphere - <https://github.com/kubernetes/cloud-provider-vsphere>

如果你在寻找在集群中自动安装 cloud controller manager 的方式，[kOps](https://github.com/kubernetes/kops) 项目提供了一个管理生产级集群的便捷方案。

## 想了解更多？

云厂商与 cloud controller manager 在 Kubernetes 中承担核心功能。云厂商常常是 Kubernetes 运行其上的基底，而 cloud controller manager 提供了 Kubernetes 集群与其物理基础设施之间的关键生命线。

本文只涵盖了 Kubernetes 社区与云基础设施厂商世界交互的一个侧面。如果你对这个话题好奇并想了解更多，Cloud Provider 特别兴趣小组（SIG）是应该去的地方。SIG Cloud Provider 每两周开一次会，讨论与 Kubernetes 中云厂商和 cloud controller manager 相关的各类话题。

### SIG Cloud Provider

- 例会：[太平洋时间每周三 9:00](https://zoom.us/j/508079177?pwd=ZmEvMksxdTFTc0N1eXFLRm91QUlyUT09)（每两周一次）。[转换到你的时区](http://www.thetimezoneconverter.com/?t=9:00&tz=PT%20%28Pacific%20Time%29)。
- [Kubernetes slack](https://kubernetes.slack.com) 频道 `#sig-cloud-provider`
- [SIG 社区页面](https://github.com/kubernetes/community/tree/master/sig-cloud-provider)

## 总结

- **改的是默认值，不是接口**：`DisableCloudProviders` 与 `DisableKubeletCloudCredentialProviders` 翻成 true 之后，`--cloud-provider` 只剩 `external` 一个合法取值，二进制里的 in-tree 代码即刻失效。
- **先看自己在哪朵云**：Azure/GCE/vSphere 是这次唯一需要动手的三家；AWS 与 OpenStack 的内置代码早在 1.26/1.27 就被删除，其他 provider 本来就是外部 CCM。
- **推荐路径的顺序很重要**：先部署好对应 provider 的 cloud controller manager，再给 apiserver、controller-manager、kubelet 统一加 `--cloud-provider=external`；顺序反了会缺少 providerID、节点无法正常调度。
- **回退开关有保质期**：`--feature-gates=...=false` 只是临时手段，且一旦命令行上已有其他 gate，必须把这两个一起写进同一个参数。
- **最早 v1.31 彻底关门**：把这次改动当成迁移的起点而不是一次可以绕过的升级，才不会在下个版本被同样的问题再绊一次。
