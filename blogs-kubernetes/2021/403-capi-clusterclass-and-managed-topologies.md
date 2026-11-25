# Cluster API 引入 ClusterClass 与托管拓扑

> 原文标题：Introducing ClusterClass and Managed Topologies in Cluster API
> 原文链接：https://kubernetes.io/blog/2021/10/08/capi-clusterclass-and-managed-topologies/
> 发布日期：2021-10-08
> 原文作者：Fabrizio Pandini (VMware)

---

## 核心要点

- Cluster API 社区发布 **ClusterClass + Managed Topologies**，把「声明式创建集群」的粒度从单台机器提升到整套集群拓扑。
- `ClusterClass` 是 Cluster 与 Machine **模板的集合**，一份类可以被无限次复用，相当于集群的「印章」。
- 使用托管拓扑后，用户**只提交一个 `Cluster` 资源**，在 `spec.topology` 里填 `class`、`version`、各节点池 `replicas`，其余对象由控制器派生。
- 这个 `Cluster` 成为**整条拓扑的唯一控制点**：扩容、升级 Kubernetes 版本都在这一处完成，不再逐个改下层对象。
- `ClusterClass` 支持三种来源：社区默认类、厂商「开箱即用」类、公司平台管理员的「认证」类，也可以自建以满足高级场景。
- 后续规划是让托管拓扑支持**按 Cluster 动态覆盖 ClusterClass 的片段**，例如按区域或版本选镜像、注入代理配置。

## 导读

在 Cluster API 之前的历史里，「创建集群」意味着逐个拼装 Cluster、控制面、MachineDeployment、基础设施模板等一堆对象——灵活但重复。这篇文章介绍的是 Cluster API 面向 UX 的下一轮迭代：把集群的形状抽象成可复用的 `ClusterClass`，再用托管拓扑让用户只维护一个 `Cluster` 资源。读者能从中了解这两个 CRD 的分工、声明清单长什么样，以及社区对「类可以被子类化」这步后续演进的方向。

---

[Cluster API 社区](https://cluster-api.sigs.k8s.io/)很高兴宣布 *ClusterClass 与托管拓扑（Managed Topologies）* 的实现——这个新特性将极大地简化你以声明式方式创建、升级和运维多个 Kubernetes 集群的工作。

## 一点背景

在深入细节之前，先退一步看看 Cluster API 的历史。

[Cluster API 项目](https://github.com/kubernetes-sigs/cluster-api/)起步于三年前，最初几个版本聚焦在可扩展性，实现一套声明式 API，让跨基础设施 Provider 的体验保持一致。这一步在众多云厂商那里取得了成功：AWS、Azure、Digital Ocean、GCP、Metal3、vSphere，而且名单还在增加。

可扩展性解决之后，重心转向功能：控制面与 etcd 的自动管理、基于健康状态的机器修复（remediation）、机器滚动升级策略等等。

快进到 2021 年，大量公司已经在用 Cluster API 管理跑生产负载的 Kubernetes 集群舰队，社区便把精力放在代码、API、文档的稳定化，以及为 Kubernetes 发布提供信号的广泛测试上。

地基已经打牢，社区也依然活跃、友好并且持续壮大，是时候为新用户与高级用户再规划一轮 UX 迭代了。

于是有了 ClusterClass 与托管拓扑，登场！

## ClusterClass

顾名思义，ClusterClass 与托管拓扑由两部分组成。

ClusterClass 背后的想法很简单：**把集群的形状定义一次，然后反复复用**，从而把 Kubernetes 集群的复杂度和内部细节抽象掉。

ClusterClass 的核心是一组 Cluster 与 Machine 模板。你可以把它当作一枚「印章」，用来盖出许多形状相似的集群。

```
---
apiVersion: cluster.x-k8s.io/v1beta1
kind: ClusterClass
metadata:
  name: my-amazing-cluster-class
spec:
  controlPlane:
    ref:
      apiVersion: controlplane.cluster.x-k8s.io/v1beta1
      kind: KubeadmControlPlaneTemplate
      name: high-availability-control-plane
    machineInfrastructure:
      ref:
        apiVersion: infrastructure.cluster.x-k8s.io/v1beta1
        kind: DockerMachineTemplate
        name: control-plane-machine
  workers:
    machineDeployments:
      - class: type1-workers
        template:
          bootstrap:
            ref:
              apiVersion: bootstrap.cluster.x-k8s.io/v1beta1
              kind: KubeadmConfigTemplate
              name: type1-bootstrap
          infrastructure:
            ref:
              apiVersion: infrastructure.cluster.x-k8s.io/v1beta1
              kind: DockerMachineTemplate
              name: type1-machine
      - class: type2-workers
        template:
          bootstrap:
            ref:
              apiVersion: bootstrap.cluster.x-k8s.io/v1beta1
              kind: KubeadmConfigTemplate
              name: type2-bootstrap
          infrastructure:
            ref:
              kind: DockerMachineTemplate
              apiVersion: infrastructure.cluster.x-k8s.io/v1beta1
              name: type2-machine
  infrastructure:
    ref:
      apiVersion: infrastructure.cluster.x-k8s.io/v1beta1
      kind: DockerClusterTemplate
      name: cluster-infrastructure
```

可能性是无限的：你可以用社区提供的默认 ClusterClass，用所选厂商的「开箱即用」类，用公司平台管理员提供的「认证」类，或者为高级场景自己写。

下图示意一份 ClusterClass 如何被多个 Cluster 复用：

{{< figure src="/images/posts/kubernetes/403-capi-clusterclass-and-managed-topologies/01-class-to-clusters.svg"
    caption="ClusterClass 只定义形状，Cluster 通过 topology.class 引用它并给出自己的副本数与版本。" >}}

## 托管拓扑（Managed Topologies）

托管拓扑让 ClusterClass 的力量真正落地。

给定一个 ClusterClass，你可以只提供一个资源——`Cluster`——就创建出许多形状相似的集群。

示例如下：

```
---
apiVersion: cluster.x-k8s.io/v1beta1
kind: Cluster
metadata:
  name: my-amazing-cluster
  namespace: bar
spec:
  topology: # define a managed topology
    class: my-amazing-cluster-class # use the ClusterClass mentioned earlier
    version: v1.21.2
    controlPlane:
      replicas: 3
    workers:
      machineDeployments:
      - class: type1-workers
        name: big-pool-of-machines
        replicas: 5
      - class: type2-workers
        name: small-pool-of-machines
        replicas: 1
```

但这不只是简化了集群创建。现在，这个 `Cluster` 成为你整条拓扑的**单一控制点**。

Cluster API 的全部能力——可扩展性、生命周期自动化、稳定性，以及在所选基础设施 Provider 上管理企业级 Kubernetes 集群所需的全部特性——现在都触手可及：创建集群、增加机器、升级到下一个 Kubernetes 版本，全部在一个地方完成。

用起来就和看上去一样简单。

控制器如何把单个 `Cluster` 展开成一组下层对象：

{{< figure src="/images/posts/kubernetes/403-capi-clusterclass-and-managed-topologies/02-managed-topology.svg"
    caption="托管拓扑的 reconcile 链路：Cluster 只写意图，CAPI 控制器读取 ClusterClass 模板后创建并持续对齐控制面、工作节点与基础设施对象。" >}}

> 💡 **译注**：为什么要把「形状」和「实例」拆成两个对象？因为集群配置的真正痛点是**配置漂移**——每个集群各自一份 YAML，改一处就要改 N 份，时间一长谁也不知道哪个集群是最新模板。ClusterClass 把模板集中成一份只读的「类」，Cluster 只保留差异化参数（副本数、版本、节点池大小），于是升级模板只改一处、所有引用它的集群在下一次 reconcile 时被拉回一致状态。这也是后来 Cluster API 引入「类继承 / 变量覆盖」的动机所在。

## 下一步

虽然出色的 Cluster API 社区正在努力在今年晚些时候交付 ClusterClass 与托管拓扑的第一个版本，我们已经在展望项目及其生态的下一步了。

前方有大量好点子和机会！

我们想让托管拓扑更强大、更灵活，允许用户根据某个 Cluster 的具体需求**动态改动 ClusterClass 的片段**；这将保证在解决复杂问题时仍然保持简单直观的 UX——例如为特定 Kubernetes 版本、特定基础设施 Provider 区域选择机器镜像，或者向整个 Cluster 注入代理配置，等等。

请继续关注后续进展。如果有问题、意见或建议：

- 在 Kubernetes [Slack](http://slack.k8s.io/) 上和我们聊：[#cluster-api](https://kubernetes.slack.com/archives/C8TSNPY4T)
- 加入 SIG Cluster Lifecycle 的 [Google Group](https://groups.google.com/g/kubernetes-sig-cluster-lifecycle)，获取日历邀请与文档访问权限
- 参加我们的 [Zoom 会议](https://zoom.us/j/861487554)，每周三太平洋时间 10:00
- 查看 Cluster API 书中 Docker Provider（CAPD）的 [ClusterClass 快速入门](https://cluster-api.sigs.k8s.io/user/quick-start.html)
- *更新*：查看 Cluster API 书中的 [ClusterClass 实验性特性](https://cluster-api.sigs.k8s.io/tasks/experimental-features/cluster-class/index.html)文档

---

## 总结

- **抽象层级上移了一格**：在此之前 Cluster API 的复用单位是 Machine 模板与 MachineDeployment，ClusterClass 把复用单位变成「整套集群形状」。
- **`ClusterClass` 管模板，`Cluster` 管实例**：前者是不可变（或低频变更）的类，后者携带 `topology.class`、`version`、各池 `replicas` 等差异参数。
- **单一控制点带来运维简化**：升级版本、扩缩节点池都改 `Cluster` 一处，不必再逐个操作 `KubeadmControlPlane` 与 `MachineDeployment`。
- **落地时间点要看清**：文章发表于 2021-10，当时 ClusterClass 仍处于首个版本交付前的阶段，生产使用应确认所用 Cluster API 版本是否已 GA。
- **遗留主题**：类片段覆盖（按区域/版本选镜像、注入代理配置）以及 user namespace 与设备等安全相关能力，都在后续路线图中。
