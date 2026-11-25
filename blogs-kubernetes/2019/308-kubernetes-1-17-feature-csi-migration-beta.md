# Kubernetes 1.17 特性：Kubernetes in-tree 到 CSI 的卷迁移晋升 Beta

> 原文标题：Kubernetes 1.17 Feature: Kubernetes In-Tree to CSI Volume Migration Moves to Beta
> 原文链接：https://kubernetes.io/blog/2019/12/09/kubernetes-1-17-feature-csi-migration-beta/
> 发布日期：2019-12-09

---

## 核心要点

- CSI migration 在 **v1.17 晋升 Beta**（v1.14 引入 alpha）：用户继续使用 `kubernetes.io/gce-pd`、`kubernetes.io/aws-ebs` 这类 in-tree API，Kubernetes 在背后把存储管理操作全部转交给 CSI driver。
- **总体 Beta 不等于全插件 Beta**：只有 **GCE PD 与 AWS EBS** 在 1.17 达到 Beta，Azure File/Disk 与 OpenStack Cinder 仍是 alpha，vSphere 排在 1.18（目标）。
- Beta 仍**默认关闭**，需要同时打开 `CSIMigration`（1.17 默认开）与 `CSIMigration{provider}`（默认关），且必须先装好对应的 CSI driver。
- 升级细节：改 kubelet 配置前必须 **drain 每个节点**；可选开启 `CSIMigration{provider}Complete`（前提是所有节点都已启用迁移）。
- 官方目标是 **v1.19 GA、v1.21 移除 in-tree 插件代码**，整体节奏由 cloud provider extraction 项目决定。
- 对新建集群或需要新存储特性（如卷快照）的用户，官方建议**直接使用 CSI driver 原生接口**，而不是继续用 legacy in-tree API。

## 导读

这篇文章回答的是「CSI migration 到底在做什么、我该不该现在打开它」。它先解释动机：in-tree 插件把第三方存储代码编进了 Kubernetes 核心二进制，让发版、测试、安全性都变成负担；再说清 migration 的手法——不改用户可见的 API，只把 API 的后端替换成外部 CSI driver，作者把它比作「在赛道上飞驰的赛车换轮子」。然后是实操部分：怎么开 feature flag、怎么用 `CSINode` 和容器日志确认迁移真的生效，最后给出每个云厂商驱动的 Alpha/Beta/GA 时间表。读完你能判断自己该等哪个版本，以及为什么「迁移已开」和「迁移已生效」是两件需要分别验证的事。

---

Kubernetes in-tree 存储插件到[容器存储接口（CSI）](https://kubernetes.io/blog/2019/01/15/container-storage-interface-ga/)的迁移基础设施已在 Kubernetes v1.17 中进入 Beta。CSI migration 最初以 alpha 形式随 Kubernetes v1.14 引入。

Kubernetes 特性通常先以 alpha 引入，再在后续版本中晋升 beta（最终到 stable/GA）。这个过程让 Kubernetes 开发者可以收集反馈、发现并修复问题、迭代设计，最终交付高质量、生产级的特性。

## 为什么要把 in-tree 插件迁移到 CSI？

在 CSI 之前，Kubernetes 已经提供了一套强大的卷插件系统。这些卷插件是「in-tree」的，意思是它们的代码是 Kubernetes 核心代码的一部分，随核心 Kubernetes 二进制一起发布。然而，给 Kubernetes 增加新卷插件支持是件难事。想让 Kubernetes 支持自家存储系统的厂商（哪怕只是修一个已有卷插件的 bug），都被迫去对齐 Kubernetes 的发版流程。此外，第三方存储代码给核心 Kubernetes 二进制带来了可靠性与安全问题，而这些代码对 Kubernetes 维护者来说往往难以测试和维护，某些情况下甚至完全无法测试和维护。在 Kubernetes 中使用容器存储接口解决了这些重大问题。

随着越来越多的 CSI driver 被创建出来并达到生产可用，我们希望所有 Kubernetes 用户都能享受到 CSI 模型的好处。但我们不想通过破坏已有的、已 GA 的存储 API 来强迫用户改动工作负载或配置。前进的道路很清楚——把「in-tree 插件」API 的后端替换成 CSI。

## 什么是 CSI migration？

CSI migration 这项工作让你可以把已有的 in-tree 存储插件（例如 `kubernetes.io/gce-pd` 或 `kubernetes.io/aws-ebs`）替换成对应的 [CSI driver](https://kubernetes-csi.github.io/docs/introduction.html)。如果 CSI migration 工作正常，Kubernetes 终端用户不应该察觉到任何差异。迁移之后，Kubernetes 用户仍可以继续通过现有接口使用 in-tree 存储插件的全部功能。

当 Kubernetes 集群管理员升级集群并启用 CSI migration 时，已有的有状态部署与工作负载会像往常一样继续运行；但在背后，Kubernetes 把所有存储管理操作（此前指向 in-tree driver）的控制权交给了 CSI driver。

Kubernetes 团队为确保存储 API 的稳定性、以及兑现平滑升级体验的承诺付出了很多努力。这包括细致地梳理所有现有特性与行为，以保证向后兼容和 API 稳定。你可以把它想象成在赛道上飞驰的赛车换轮子。

下图是迁移前后的结构对比：

{{< figure src="/images/posts/kubernetes/308-kubernetes-1-17-feature-csi-migration-beta/01-migration-architecture.svg"
    caption="CSI migration 的结构：legacy API 与用户清单保持不变，中间多出一层把请求翻译成 CSI 调用，真正的存储逻辑交给集群外部的 CSI driver。" >}}

## 如何试用已有插件的 CSI migration？

如果你是把 Kubernetes 部署在下列环境之一的发行版提供方，现在正是开始测试 CSI migration、并弄清如何部署/管理相应 CSI driver 的好时机。

要试用已有插件的 CSI migration Beta，你必须使用 Kubernetes v1.17 或更高版本。首先，你必须在所有 Kubernetes 组件（master 与 node）上启用 feature flag `CSIMigration`（1.17 中默认开启）与 `CSIMigration{provider}`（默认关闭），以此更新或创建一个 Kubernetes 集群。其中 `{provider}` 是你集群中使用的 in-tree 云厂商存储类型。请注意，集群升级期间，在更新或更改 Kubelet 配置之前必须 drain 每个节点（移除正在运行的工作负载）。你可能还会看到一个可选的 `CSIMigration{provider}Complete` flag，如果所有节点都已启用 CSI migration，你 *可以* 启用它。

你还必须在集群上安装所需的 CSI driver——安装说明一般可以在你选定的厂商处找到。CSI migration 对 GCE Persistent Disk 与 AWS Elastic Block Store 在 Beta 可用，对 Azure File/Disk 与 Openstack Cinder 在 alpha 可用。Kubernetes 发行版应着手把所依赖 CSI driver 的部署与管理（升级、降级等）自动化。

要验证某个节点上 feature flag 已启用、driver 已安装，你可以获取 CSINode 对象。你应该能在 drivers 列表里看到被迁移插件的 in-tree 插件名，以及你[已安装]的 driver。

```
kubectl get csinodes -o yaml
```

```
- apiVersion: storage.k8s.io/v1
  kind: CSINode
  metadata:
    annotations:
      storage.alpha.kubernetes.io/migrated-plugins: kubernetes.io/gce-pd
    name: test-node
    ...
  spec:
    drivers:
      name: pd.csi.storage.gke.io
      ...
```

完成上述设置后，你可以用 legacy API 部署一个有状态工作负载，来确认集群的 CSI migration 工作正常。

```
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: test-disk
spec:
  storageClassName: standard
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 10Gi
---
apiVersion: v1
kind: Pod
metadata:
  name: web-server
spec:
  containers:
   - name: web-server
     image: nginx
     volumeMounts:
       - mountPath: /var/lib/www/html
         name: mypvc
  volumes:
   - name: mypvc
     persistentVolumeClaim:
       claimName: test-disk
```

过一段时间后确认该 pod 处于 RUNNING

```
kubectl get pods web-server
```

```
NAME         READY   STATUS    RESTARTS   AGE
web-server   1/1     Running   0          39s
```

要确认确实是 CSI driver 在服务你的请求，在执行过存储管理操作之后检查 CSI Driver 的容器日志会比较稳妥。注意，视使用的厂商不同，容器日志可能长得不一样。

```
kubectl logs {CSIdriverPodName} --container={CSIdriverContainerName}
```

```
/csi.v1.Controller/ControllerPublishVolume called with request: ...
Attaching disk ... to ...
ControllerPublishVolume succeeded for disk ... to instance ...
```

> 💡 **译注**：为什么「打开了 feature flag」不等于「迁移已生效」？`CSIMigration{provider}` 只是一个允许条件，真正的前提是节点上装好了对应的 CSI driver，否则迁移路径上没有可用的实现，存储操作自然无法转交。这就是为什么官方给的验证手段同时看两处：`CSINode` 的 `migrated-plugins` annotation（说明 node 已进入迁移模式）与 `spec.drivers`（说明真有一个驱动能接活），再加上 CSI driver 容器日志里确实出现了 `ControllerPublishVolume` 这类调用。少了任何一处，都只能证明配置写了，不能证明流量真的走了 CSI。

## 当前局限

尽管 CSI migration 已经是 Beta，仍有一个主要局限让我们无法把它默认打开：开启迁移后，仍需集群管理员先安装 CSI driver，存储功能才能无缝交接。我们正在与 SIG-CloudProvider 合作，让云厂商发行版把所需 CSI Driver 打包进去，从而提供无摩擦的体验。

## 时间线/状态如何？

CSI migration 的时间线实际上由 cloud provider extraction（云厂商代码抽取）项目决定。它属于把全部云厂商代码从 Kubernetes 中移除这项工作的一部分。通过把云存储插件迁移到外部 CSI driver，我们得以抽离所有云厂商依赖。

尽管整体特性是 Beta 且未默认开启，仍有许多按插件推进的工作要做。目前只有 GCE PD 与 AWS EBS 把迁移推进到了 Beta，而且两者仍默认关闭，因为它们依赖各自 CSI Driver 的手工安装。Azure File/Disk、OpenStack 与 VMWare 插件目前处于较不成熟的阶段，而 NFS、Portworx、RBD 等非云插件仍在规划阶段。

各云厂商驱动当前及目标版本如下表：

| Driver | Alpha | Beta（in-tree 弃用） | GA | 目标「in-tree 插件」移除版本 |
| --- | --- | --- | --- | --- |
| AWS EBS | 1.14 | 1.17 | 1.19（目标） | 1.21 |
| GCE PD | 1.14 | 1.17 | 1.19（目标） | 1.21 |
| OpenStack Cinder | 1.14 | 1.18（目标） | 1.19（目标） | 1.21 |
| Azure Disk + File | 1.15 | 1.18（目标） | 1.19（目标） | 1.21 |
| VSphere | 1.18（目标） | 1.19（目标） | 1.20（目标） | 1.22 |

## 下一步是什么？

接下来的主要工作包括：为其余 in-tree 插件实现并加固 CSI migration、在发行版中默认安装 CSI Driver、默认开启 CSI migration，最后作为 cloud provider extraction 的一部分移除所有 in-tree 插件代码。我们预期在 Kubernetes v1.21 之前完成这个项目，包括全面切换到「默认开启」的迁移。

## 作为用户我该做什么？

请注意，Kubernetes 存储系统的所有新特性（例如卷快照）只会加到 CSI 接口上。因此，如果你正在新建集群、第一次创建有状态应用，或者需要这些新特性，我们建议直接原生使用 CSI driver（而不是 in-tree 卷插件 API）。请遵循[更新后的 CSI driver 用户指南](https://kubernetes-csi.github.io/docs/drivers.html)，使用新的 CSI API。

不过，如果你选择滚动升级现有集群，或继续使用 legacy 卷 API 的配置，CSI migration 会确保我们继续用新的 CSI driver 支持这些部署。

## 如何参与？

Kubernetes Slack 的 csi-migration 频道，以及任意标准 [SIG Storage 沟通渠道](https://github.com/kubernetes/community/blob/master/sig-storage/README.md#contact)，都是联系 SIG Storage 与迁移工作组团队的好途径。

这个项目与 Kubernetes 的所有部分一样，是众多背景各异的贡献者共同努力的结果。我们要特别感谢在过去几个季度里挺身而出、帮助项目达到 Beta 的贡献者：

- David Zhu
- Deep Debroy
- Cheng Pan
- Jan Šafránek

特别感谢：

- Michelle Au
- Saad Ali
- Jonathan Basseri
- Fabio Bertinatto
- Ben Elder
- Andrew Sy Kim
- Hemant Kumar

感谢他们在其他特性中就 CSI migration 展开的充分对话、深刻评审与周全考虑。

---

## 总结

- **这是一次「换后端不换 API」的改造**。用户清单、StorageClass、PVC 全部照旧，变的只是谁在背后执行；判断迁移是否成功，标准是「终端用户察觉不到差异」，而不是日志里多了几行 CSI 字样。
- **两个 flag 缺一不可**：`CSIMigration` 管总开关（1.17 默认开），`CSIMigration{provider}` 管具体云厂商（默认关）。只开前者不会产生任何迁移行为，这也是最常见的「我开了怎么没反应」的原因。
- **drain 是硬要求，不是建议**。升级过程中要改 kubelet 配置，必须先移除节点上的工作负载；跳这一步在生产环境里会直接表现为挂载失败。
- **按插件看进度，不要按版本看进度**。同一句「1.17 CSI migration Beta」对不同云厂商含义完全不同：AWS/GCE 是 Beta，Azure/OpenStack 还是 alpha，vSphere 连 alpha 都排在 1.18。
- **新建集群优先走原生 CSI**。既然新特性（快照、扩容等）只进 CSI 接口，legacy in-tree API 只是被「兼容」而非「发展」，从一开始就用 CSI 能省掉未来一次迁移。
- **真正的终点是 1.21**：不是打开迁移，而是把 in-tree 代码整个删掉。在那之前，in-tree 代码仍会作为迁移路径的实现保留。
