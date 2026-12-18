# 认识 PodTopologySpread

> 原文标题：Introducing PodTopologySpread
> 原文链接：https://kubernetes.io/blog/2020/05/Introducing-PodTopologySpread/
> 发布日期：2020-05-05
> 原文作者：Wei Huang（IBM）、Aldo Culquicondor（Google）

---

## 核心要点

- Kubernetes 1.18 把 PodTopologySpread 调度插件（最初叫 EvenPodsSpread）升为 Beta，补上了 Pod affinity/anti-affinity 无法表达的中间态：让 Pod 在各拓扑域之间**均匀但不强制**地分布。
- API 是 Pod spec 里的新字段 `topologySpreadConstraints`，包含 `maxSkew`、`topologyKey`、`whenUnsatisfiable`、`labelSelector` 四个键，因此 Deployment / DaemonSet / StatefulSet 等所有高层 workload API 直接可用。
- `whenUnsatisfiable` 只有两个值：`DoNotSchedule`（默认，硬约束，skew 超限就不调度）与 `ScheduleAnyway`（软约束，照常调度但优先挑能降低 skew 的节点）。
- skew 是**按每个合格节点**逐一计算的，不是全局 skew；只有通过 NodeSelector / NodeAffinity 过滤出来的节点才参与统计，这也正是「缺少 topologyValues 字段」的答案。
- 多个 `topologySpreadConstraints` 各自独立算出合格节点集再取**交集**；若两条约束的 `{topologyKey, whenUnsatisfiable}` 组合相同，Pod 创建会被校验拒绝。
- 集群管理员可以在 kube-scheduler 的 `KubeSchedulerConfiguration` 里配置 `defaultConstraints`，此时 labelSelector 必须留空，由调度器从 Pod 所属的 Service / ReplicationController / ReplicaSet / StatefulSet 推导。

## 导读

调度器要解决的核心矛盾是「Pod 该放哪个节点」，但 affinity/anti-affinity 只覆盖了两个极端：要么允许无限个 Pod 挤进同一个拓扑域，要么禁止两个 Pod 同域。真实世界里更常见的是第三种诉求——按 zone 均匀铺开，既提高集群利用率，又拿到高可用。PodTopologySpread 就是为这个中间地带设计的。原文拆开了 `topologySpreadConstraints` 四个字段的语义与 skew 算法，解释了它和 NodeSelector/NodeAffinity 的先后关系、多条约束叠加时怎么取交集，最后给出集群级默认约束的配置方式。读完之后你应该能判断：什么时候该用它替代 PodAntiAffinity，以及硬/软约束该怎么选。

---

跨集群管理 Pod 的分布是件难事。大家熟知的 Kubernetes 特性 Pod affinity 与 anti-affinity，允许在一定程度上控制 Pod 在不同拓扑中的位置。但这些特性只解决了 Pod 分布需求的一部分：要么把无限个 Pod 放到单一拓扑里，要么禁止两个 Pod 共处同一拓扑。在这两个极端之间，还有一种普遍需求——把 Pod 均匀分布到各拓扑域上，从而获得更好的集群利用率与应用高可用性。

PodTopologySpread 调度插件（最初提案名为 EvenPodsSpread）正是为填补这一空白而设计的。我们在 1.18 中把它提升为 Beta。

## API 变化

Pod 的 spec API 引入了新字段 `topologySpreadConstraints`：

```
spec:
  topologySpreadConstraints:
  - maxSkew: <integer>
    topologyKey: <string>
    whenUnsatisfiable: <string>
    labelSelector: <object>
```

由于该 API 内嵌在 Pod 的 spec 中，你可以在所有高层 workload API 里使用这个特性，例如 Deployment、DaemonSet、StatefulSet 等。

我们用一个集群的例子来理解这个 API。

- **labelSelector** 用于找出匹配的 Pod。对每个拓扑域，我们统计符合该 label selector 的 Pod 数量。在上面的例子里，labelSelector 给定为 "app: foo"，"zone1" 中匹配的数量是 2，"zone2" 中的数量是 0。
- **topologyKey** 是节点标签中用来定义拓扑的键。在上面的例子里，带有 "zone=zone1" 标签的节点被归入 "zone1"，另一些节点则被归入 "zone2"。
- **maxSkew** 描述 Pod 可以被不均匀分布的**最大程度**。在上面的例子里：
  - 如果把要调度的 Pod 放进 "zone1"，"zone1" 上的 skew 会变成 3（"zone1" 中有 3 个匹配的 Pod；而所有域中的全局最小匹配数是 "zone2" 的 0），这违反了 "maxSkew: 1" 的约束。
  - 如果把要调度的 Pod 放到 "zone2"，"zone2" 上的 skew 是 0（"zone2" 中有 1 个匹配的 Pod；全局最小就是 "zone2" 自身的 1），满足 "maxSkew: 1" 的约束。注意 skew 是按**每个**合格节点分别计算的，而不是一个全局 skew。
- **whenUnsatisfiable** 规定当 "maxSkew" 无法满足时该如何处理：
  - `DoNotSchedule`（默认）告诉调度器不要调度它。这是硬约束。
  - `ScheduleAnyway` 告诉调度器仍然调度它，但会优先选择能降低 skew 的节点。这是软约束。

![同一个待调度 Pod 放到 zone1 与 zone2 时各自的 skew：skew = 该域匹配数 − 所有合格域中的最小匹配数，前者违反 maxSkew=1，后者满足。](/images/posts/kubernetes/332-Introducing-PodTopologySpread/01-skew.svg)

> 💡 **译注**：为什么 skew 的定义是「本域计数 − 全局最小」而不是「最大值减最小值」？因为调度是逐个 Pod 决策的，调度器并不需要一个描述整体不均衡度的数字，它只需要回答「把这个 Pod 放到某个节点后，那个域会偏离最稀疏的域多远」。减掉全局最小值，让最稀疏的域恒为 0、其他域为相对超出量，于是「skew ≤ maxSkew」直接翻译成「别让这个域超过最稀疏域 N 个」。这也解释了为什么结果是成批的节点而不是单个节点：同一域内所有节点的 skew 完全相同。

## 进阶用法

正如特性名 "PodTopologySpread" 所暗示的，它的基本用法是让你的 workload 以绝对均匀（maxSkew=1）或相对均匀（maxSkew>=2）的方式运行。更多细节见[官方文档](https://kubernetes.io/docs/concepts/scheduling-eviction/topology-spread-constraints/)。

除了基本用法，还有一些进阶用法能让你的 workload 在高可用与集群利用率上受益。

### 与 NodeSelector / NodeAffinity 搭配使用

你也许已经注意到，我们没有 "topologyValues" 字段来限制 Pod 会被调度到哪些拓扑。默认情况下，它会搜索所有节点并按 "topologyKey" 分组。有时这并非理想情况。例如，假设一个集群里的节点分别打了 "env=prod"、"env=staging" 和 "env=qa" 标签，现在你想把 Pod 在跨 zone 的前提下均匀放进 "qa" 环境，这可能吗？

答案是肯定的。你可以借助 NodeSelector 或 NodeAffinity API spec。在底层，PodTopologySpread 特性会**尊重**该设置，只在满足选择器的节点之间计算分布约束。

如上所述，你可以指定 `spec.affinity.nodeAffinity` 把「搜索范围」限制在 "qa" 环境，并在该范围内把 Pod 调度到满足 topologySpreadConstraints 的某个 zone。在这个例子里，就是 "zone2"。

### 多条 TopologySpreadConstraints

理解单条 TopologySpreadConstraint 如何工作很直观。那多条呢？在内部，每条 TopologySpreadConstraint 都是独立计算的，结果集会合并生成最终结果集——也就是合适的节点。

在下面的例子里，我们想同时满足两个要求地把一个 Pod 调度进集群：

- 让该 Pod 与现有 Pod 在各 zone 之间均匀分布
- 让该 Pod 与现有 Pod 在各节点之间均匀分布

对第一条约束，zone1 有 3 个 Pod，zone2 有 2 个 Pod，所以待调度的 Pod 只能放到 zone2 才满足 "maxSkew=1"。换句话说，结果集是 nodeX 和 nodeY。

对第二条约束，nodeB 和 nodeX 上的 Pod 太多，所以待调度的 Pod 只能放到 nodeA 和 nodeY。

于是可以得出结论：唯一合格的节点是 nodeY——它来自 {nodeX, nodeY}（第一条约束）与 {nodeA, nodeY}（第二条约束）的交集。

多条 TopologySpreadConstraints 很强大，但务必理解它与前面 "NodeSelector/NodeAffinity" 例子的区别：一种是各自独立算出结果集再求交；另一种是先按节点约束过滤，再在过滤结果上计算 topologySpreadConstraints。

除了在所有 topologySpreadConstraints 里都用「硬」约束，你也可以把「硬」约束与「软」约束组合使用，以适应更多样的集群状况。

#### 注意：

如果有两条 TopologySpreadConstraint 作用于相同的 {topologyKey, whenUnsatisfiable} 组合，Pod 创建会被阻塞并返回校验错误。

## PodTopologySpread 的默认值

PodTopologySpread 是 Pod 级别的 API。因此，要使用这个特性，workload 作者需要了解集群底层的拓扑结构，然后为每个 workload 在 Pod spec 中指定合适的 `topologySpreadConstraints`。Pod 级 API 提供了最大的灵活性，但同时也支持指定集群级默认值。

默认的 PodTopologySpread 约束允许你为集群中所有 workload 指定分布规则，并针对集群自身的拓扑做定制。这些约束可以由运维/管理员在启动 kube-scheduler 时，通过[调度配置（scheduling profile）API](https://kubernetes.io/docs/reference/scheduling/profiles/) 里的 PodTopologySpread 插件参数来指定。

一个示例配置大致如下：

```
apiVersion: kubescheduler.config.k8s.io/v1alpha2
kind: KubeSchedulerConfiguration
profiles:
  pluginConfig:
  - name: PodTopologySpread
    args:
      defaultConstraints:
      - maxSkew: 1
        topologyKey: example.com/rack
        whenUnsatisfiable: ScheduleAnyway
```

配置默认约束时，label selector 必须留空。kube-scheduler 会从 Pod 对 Service、ReplicationController、ReplicaSet 或 StatefulSet 的归属关系中推导出 label selector。Pod 始终可以通过 PodSpec 提供自己的约束来覆盖默认值。

#### 注意：

使用默认 PodTopologySpread 约束时，建议禁用旧的 DefaultTopologySpread 插件。

## 小结

PodTopologySpread 让你通过一个灵活、表达力强的 Pod 级 API 为 workload 定义分布约束。过去，workload 作者用 Pod AntiAffinity 规则来强制或暗示调度器在每个拓扑域中只运行一个 Pod。相比之下，新的 PodTopologySpread 约束允许 Pod 指定 skew 水平，既可以是必须的（硬），也可以是期望的（软）。该特性可以与节点选择器、节点亲和性配合，把分布范围限制在特定域内。Pod 分布约束可以针对不同拓扑定义，例如 hostname、zone、region、rack 等。

最后，集群运维者可以定义应用于所有 Pod 的默认约束。这样一来，Pod 就不必感知集群底层的拓扑结构了。

---

## 总结

- **它填的是 affinity 规则的空白，不是替代它。** PodAntiAffinity 只能表达「同域最多一个 Pod」（隐式 maxSkew=1 且不允许任何同域）；PodTopologySpread 把「最多差几个」变成可调的 `maxSkew`，从硬性互斥变成可控的不均衡度。
- **硬软之分决定了失败语义。** `DoNotSchedule` 下 Pod 会进入 `Pending` 等调度器重试，`ScheduleAnyway` 下一定调度成功但只按 skew 打分排序。做高可用时通常需要硬约束；做集群利用率优化时软约束更安全，因为它不会把 workload 卡死。
- **skew 的判定单位是节点，统计单位是拓扑域。** 每个合格节点都用它所属域的计数来计算 skew，这也是为什么结果往往是「一整批落在同一个稀疏域里的节点」，而不是单个节点。
- **和 NodeAffinity 是过滤先后关系，不是同一层。** NodeAffinity 先缩小参与统计的节点集合，PodTopologySpread 在这个集合内部做均衡；多条 topologySpreadConstraints 则是各自算完再取交集。两者混用时要清楚自己在哪一层施加影响。
- **默认约束要配 `ScheduleAnyway` 才稳妥。** 管理员在 `KubeSchedulerConfiguration` 里设置的全局默认约束对所有 Pod 生效，用硬约束很容易让不关心拓扑的普通应用因为调度不上去而挂起；同时别忘了禁用旧的 DefaultTopologySpread 插件，避免两套逻辑打架。
