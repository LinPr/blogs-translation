# Kubernetes v1.35：Toleration 运算符扩展出数值比较能力（Alpha）

> 原文标题：Kubernetes v1.35: Extended Toleration Operators to Support Numeric Comparisons (Alpha)
> 原文链接：https://kubernetes.io/blog/2026/01/05/kubernetes-v1-35-numeric-toleration-operators/
> 发布日期：2026-01-05
> 原文作者：Heba Elayoty（Microsoft）

---

## 核心要点

- Kubernetes 1.35 给 `spec.tolerations` 新增 `Gt`（大于）与 `Lt`（小于）两个运算符，让 toleration 能按数值阈值匹配 taint（Alpha，门控 `TaintTolerationComparisonOperators`）。
- 比较的对象是节点上 **taint 的数值**，不是 Pod 的值：`operator: Lt, value: "5"` 表示「我能耐受该指标小于 5 的节点」。
- 数值必须是**正整数形式的 64 位整数，不能有前导零，也不能是 0**；`"100"` 合法，`"0100"` 与 `"0"` 不合法。
- 新增运算符支持全部三种 taint 效果：`NoSchedule`、`NoExecute`、`PreferNoSchedule`。
- 相比 NodeAffinity，taints/tolerations 的价值在于**默认拦截**（节点声明风险、Pod 主动 opt-in）与**驱逐语义**（`NoExecute` + `tolerationSeconds`）。
- 后续计划是引入 [CEL 表达式](https://github.com/kubernetes/enhancements/issues/5500)，把版本号比较这类更复杂的逻辑也搬进调度层。

## 导读

混合使用按需节点与 spot/抢占式节点的集群，一直缺一种优雅表达「我能耐受多差」的方式：taint 只能是离散等级，想表达「失败率 5% 以下」就得自己造一堆 taint 值，或者上准入控制器。1.35 把 `Gt` / `Lt` 加进了 toleration，让阈值直接成为调度条件。本文解释这两个运算符的匹配方向（最容易搞反的地方）、为什么选择扩展 toleration 而不是用已经支持数值比较的 NodeAffinity，以及四个贴近生产的用法示例。

---

许多生产环境的 Kubernetes 集群会混用按需节点（更高 SLA）与 spot/抢占式节点（更低 SLA），在优化成本的同时为关键负载保住可靠性。平台团队需要一个安全的默认值，让大多数负载远离有风险的容量，同时允许特定负载带着显式阈值 opt-in，比如「我可以耐受失败概率最高 5% 的节点」。

今天，Kubernetes 的 taint 与 toleration 可以匹配精确值或检查存在性，但无法比较数值阈值。你要么得造出离散的 taint 类别，要么使用外部准入控制器，要么接受不那么理想的调度决策。

在 Kubernetes v1.35 中，我们以 Alpha 特性引入 **Extended Toleration Operators**。这项增强为 `spec.tolerations` 增加了 `Gt`（Greater Than）与 `Lt`（Less Than）运算符，让基于阈值的调度决策成为可能，为基于 SLA 的放置、成本优化和感知性能的负载分布打开了新的空间。

## toleration 的演进

历史上，Kubernetes 支持两种主要的 toleration 运算符：

- **`Equal`**：当 key 与 value 完全相等时，该 toleration 匹配某个 taint
- **`Exists`**：只要 key 存在，该 toleration 就匹配某个 taint，不看 value

这些运算符在处理分类式场景时工作得很好，但在数值比较上就不够用了。从 v1.35 开始，我们补上了这个缺口。

看看下面这些真实场景：

- **SLA 要求**：只把高可用负载调度到失败概率低于某个阈值的节点上
- **成本优化**：允许对成本敏感的批处理任务跑在每小时成本高于某个值的便宜节点上
- **性能保证**：确保延迟敏感的应用只跑在磁盘 IOPS 或网络带宽高于最低阈值的节点上

在没有数值比较运算符的情况下，集群运维者不得不退而使用一些变通手段，比如造出多个离散的 taint 值，或者使用外部准入控制器——这两种做法都不好扩展，也无法提供动态阈值调度所需的灵活性。

## 为什么扩展 toleration，而不是直接用 NodeAffinity？

你可能会想：NodeAffinity 已经支持数值比较运算符了，为什么还要扩展 toleration？虽然 NodeAffinity 在表达 Pod 偏好方面很强大，但 taint 与 toleration 提供了关键的操作性优势：

- **策略方向性**：NodeAffinity 是逐 Pod 的，要求每个负载都显式地回避风险节点。taint 反转了控制方向——节点自己声明风险等级，只有持有匹配 toleration 的 Pod 才能落在那里。这提供了一个更安全的默认值：除非显式 opt-in，大多数 Pod 不会靠近 spot/抢占式节点。
- **驱逐语义**：NodeAffinity 没有驱逐能力。taint 支持带 `tolerationSeconds` 的 `NoExecute` 效果，让运维者能在节点 SLA 下降、或 spot 实例收到终止通知时排空并驱逐 Pod。
- **运维人体工学**：集中在节点侧的策略与其他安全类 taint（如磁盘压力、内存压力）保持一致，让集群管理更直观。

这项增强在保留 taint 与 toleration 那套广为人知的安全模型的同时，为感知 SLA 的调度启用了基于阈值的放置。

下图对比两种表达方式的默认行为差异：

{{< figure src="/images/posts/kubernetes/697-kubernetes-v1-35-numeric-toleration-operators/02-taints-vs-affinity.svg" caption="NodeAffinity 逐 Pod 表达、默认放行且无驱逐能力；taints/tolerations 在节点侧声明、默认拦截，并可借 NoExecute 驱逐。" >}}

## 引入 Gt 与 Lt 运算符

Kubernetes v1.35 为 toleration 引入了两个新运算符：

- **`Gt`（Greater Than）**：当 taint 的数值**大于** toleration 的值时匹配
- **`Lt`（Less Than）**：当 taint 的数值**小于** toleration 的值时匹配

当 Pod 用 `Lt` 容忍某个 taint 时，它的意思是「我能容忍这个指标*小于*我阈值的节点」。由于 toleration 是允许调度，因此 Pod 可以跑在 taint 值大于 toleration 值的节点上。可以这样理解：「我容忍那些高于我最低要求的节点」。

> 💡 **译注**：这一段是全文最容易读反的地方，值得停一下。`operator: Lt, value: "5"` 匹配的是 **taint 值 < 5** 的节点——判据在节点上，不在 Pod 上。所以 toleration 写 `Lt: 5` 的含义是「我只接受这个指标低于 5 的节点」，本质是在**收紧**可选范围，而不是「值小于 5 就不许调度」。原文那句「Pod 可以跑在 taint 值大于 toleration 值的节点上」容易让人误以为方向相反，根因是英文 `tolerate` 在日常语境里读作「忍受坏的」，而在这里它是纯逻辑谓词：谓词成立即放行。记一个等式就够了——`Lt` 成立 ⟺ `taint.value < toleration.value`，`Gt` 成立 ⟺ `taint.value > toleration.value`，成立即允许。之所以绕，是因为这套 API 复用了 taint 的语法（`key` / `operator` / `value`），但比较方向是相反的：taint 的 `value` 是「节点自己的属性值」，toleration 的 `value` 是「Pod 愿意接受的边界」。

这两个运算符作用于数值型的 taint 值，让调度器可以基于连续指标而非离散类别做出更精细的放置决策。

{{< figure src="/images/posts/kubernetes/697-kubernetes-v1-35-numeric-toleration-operators/01-gt-lt-semantics.svg" caption="toleration 里写的是阈值，比较对象是节点上 taint 的数值：Lt 5 只放过失败率低于 5 的节点，Gt 800 只放过算力分高于 800 的节点。" >}}

#### 注意

`Gt` 与 `Lt` 运算符的数值必须是**正整数形式的 64 位整数，且不能有前导零**。例如 `"100"` 合法，但 `"0100"`（带前导零）与 `"0"`（零值）都不被允许。

`Gt` 与 `Lt` 运算符支持所有 taint 效果：`NoSchedule`、`NoExecute` 与 `PreferNoSchedule`。

## 用例与示例

下面我们看看 Extended Toleration Operators 如何解决真实的调度难题。

### 示例 1：用 SLA 阈值保护 spot 实例

许多集群混用按需节点与 spot/抢占式节点来优化成本。spot 节点能带来可观的节省，但失败率更高。你希望大多数负载默认避开 spot 节点，同时允许特定负载以清晰的 SLA 边界 opt-in。

首先，给 spot 节点打上失败概率的 taint（例如年失败率 15%）：

```
apiVersion: v1
kind: Node
metadata:
  name: spot-node-1
spec:
  taints:
  - key: "failure-probability"
    value: "15"
    effect: "NoExecute"
```

按需节点的失败率要低得多：

```
apiVersion: v1
kind: Node
metadata:
  name: ondemand-node-1
spec:
  taints:
  - key: "failure-probability"
    value: "2"
    effect: "NoExecute"
```

关键负载可以指定严格的 SLA 要求：

```
apiVersion: v1
kind: Pod
metadata:
  name: payment-processor
spec:
  tolerations:
  - key: "failure-probability"
    operator: "Lt"
    value: "5"
    effect: "NoExecute"
    tolerationSeconds: 30
  containers:
  - name: app
    image: payment-app:v1
```

这个 Pod 将**只**被调度到 `failure-probability` 小于 5 的节点上（也就是 `ondemand-node-1` 的 2%，而不包括 `spot-node-1` 的 15%）。带 `tolerationSeconds: 30` 的 `NoExecute` 效果意味着：如果某个节点的 SLA 下降（例如云厂商修改了 taint 值），该 Pod 会得到 30 秒做优雅终止，然后才被强制驱逐。

与此同时，一个容错能力强的批处理任务可以显式 opt-in 到 spot 实例：

```
apiVersion: v1
kind: Pod
metadata:
  name: batch-job
spec:
  tolerations:
  - key: "failure-probability"
    operator: "Lt"
    value: "20"
    effect: "NoExecute"
  containers:
  - name: worker
    image: batch-worker:v1
```

这个批处理任务可耐受失败概率最高 20% 的节点，因此既能跑在按需节点上，也能跑在 spot 节点上，在承担更高风险的同时把成本节省最大化。

### 示例 2：用 GPU 档位放置 AI 负载

AI 与机器学习负载往往有特定的硬件要求。借助 Extended Toleration Operators，你可以划分 GPU 节点档位，并确保负载落在算力合适的硬件上。

给 GPU 节点打上算力分数的 taint：

```
apiVersion: v1
kind: Node
metadata:
  name: gpu-node-a100
spec:
  taints:
  - key: "gpu-compute-score"
    value: "1000"
    effect: "NoSchedule"
---
apiVersion: v1
kind: Node
metadata:
  name: gpu-node-t4
spec:
  taints:
  - key: "gpu-compute-score"
    value: "500"
    effect: "NoSchedule"
```

重训练负载可以要求高性能 GPU：

```
apiVersion: v1
kind: Pod
metadata:
  name: model-training
spec:
  tolerations:
  - key: "gpu-compute-score"
    operator: "Gt"
    value: "800"
    effect: "NoSchedule"
  containers:
  - name: trainer
    image: ml-trainer:v1
    resources:
      limits:
        nvidia.com/gpu: 1
```

这确保训练 Pod 只被调度到算力分大于 800 的节点上（比如 A100 节点），避免被放到会拖慢训练的低档 GPU 上。

与此同时，要求不那么高的推理负载可以使用任何可用的 GPU：

```
apiVersion: v1
kind: Pod
metadata:
  name: model-inference
spec:
  tolerations:
  - key: "gpu-compute-score"
    operator: "Gt"
    value: "400"
    effect: "NoSchedule"
  containers:
  - name: inference
    image: ml-inference:v1
    resources:
      limits:
        nvidia.com/gpu: 1
```

### 示例 3：成本优化的负载放置

对于批处理或非关键负载，你可能希望通过跑在更便宜的节点上来最小化成本，即便这些节点的性能特征更差。

节点可以被 taint 上自身的成本等级：

```
spec:
  taints:
  - key: "cost-per-hour"
    value: "50"
    effect: "NoSchedule"
```

一个对成本敏感的批处理任务可以表达它对昂贵节点的容忍度：

```
tolerations:
- key: "cost-per-hour"
  operator: "Lt"
  value: "100"
  effect: "NoSchedule"
```

这个批处理任务会被调度到每小时成本低于 100 美元的节点上，而避开更贵的节点。结合 Kubernetes 的调度优先级，这就实现了精细的成本分层策略：关键负载拿到高端节点，批处理负载高效使用预算友好的资源。

### 示例 4：基于性能的放置

存储密集型应用往往要求最低的磁盘性能保证。借助 Extended Toleration Operators，你可以在调度层面强制这些要求。

```
tolerations:
- key: "disk-iops"
  operator: "Gt"
  value: "3000"
  effect: "NoSchedule"
```

这个 toleration 确保 Pod 只被调度到 `disk-iops` 超过 3000 的节点上。`Gt` 运算符的意思是「我需要高于这个下限的节点」。

## 如何使用该特性

Extended Toleration Operators 在 Kubernetes v1.35 中是 **Alpha 特性**。要试用它：

1. **开启特性门控**（API server 与 scheduler 都要开）：

   ```
   --feature-gates=TaintTolerationComparisonOperators=true
   ```
2. **给节点打上数值 taint**，数值代表与你的调度需求相关的指标：

   ```
     kubectl taint nodes node-1 failure-probability=5:NoSchedule
     kubectl taint nodes node-2 disk-iops=5000:NoSchedule
   ```
3. **在 Pod 规约中使用新运算符**：

   ```
     spec:
       tolerations:
       - key: "failure-probability"
         operator: "Lt"
         value: "1"
         effect: "NoSchedule"
   ```

#### 注意

作为 Alpha 特性，Extended Toleration Operators 在后续版本中可能变化，在生产环境中使用应当谨慎。请始终先在不用于生产的集群里充分测试。

## 下一步是什么？

这次 Alpha 发布只是开始。随着我们从社区收集反馈，我们计划：

- 在 toleration 与 node affinity 中增加对 [CEL（Common Expression Language）表达式](https://github.com/kubernetes/enhancements/issues/5500)的支持，以实现更灵活的调度逻辑，包括语义化版本号比较
- 改进与集群自动扩缩容的集成，实现感知阈值的容量规划
- 把该特性推进到 Beta，最终以生产可用的稳定性达到 GA

我们特别想了解你的用例！你是否有场景可以用基于阈值的调度来解决？你希望看到更多的运算符或能力吗？

## 参与进来

该特性由 [SIG Scheduling](https://github.com/kubernetes/community/tree/master/sig-scheduling) 社区推动。欢迎加入我们，围绕该特性及更多话题与社区交流、分享你的想法与反馈。

你可以通过这些渠道联系该特性的维护者：

- Slack：Kubernetes Slack 上的 [#sig-scheduling](https://kubernetes.slack.com/messages/sig-scheduling)
- 邮件列表：[kubernetes-sig-scheduling@googlegroups.com](https://groups.google.com/g/kubernetes-sig-scheduling)

如果你有与 Extended Toleration Operators 相关的问题或具体咨询，请联系 SIG Scheduling 社区。我们期待你的消息！

## 如何了解更多？

- [Taints and Tolerations](/docs/concepts/scheduling-eviction/taint-and-toleration/)，了解基础概念
- [Numeric comparison operators](/docs/concepts/scheduling-eviction/taint-and-toleration/#numeric-comparison-operators)，了解 `Gt` 与 `Lt` 运算符的细节
- [KEP-5471: Extended Toleration Operators for Threshold-Based Placement](https://kep.k8s.io/5471)

---

## 总结

- **匹配方向只有一个真相**：判据永远是「节点上 taint 的数值」，`Lt` 匹配更小的 taint 值、`Gt` 匹配更大的。写 toleration 时把它读成「我对这个指标的期望区间」，比读成「拒绝条件」可靠得多。
- **它换的是默认值的符号**：NodeAffinity 默认放行、需要每个 Pod 自己回避风险节点；taint 默认拦截、只有 opt-in 才放行。混部按需与 spot 的场景里，这个默认值差异就是安全边界。
- **驱逐是 NodeAffinity 给不了的**：`NoExecute` 配 `tolerationSeconds` 让「节点 SLA 变差」变成一个可执行的运维动作，而不仅仅是一个调度时刻的判断。
- **数值格式是个容易踩的坑**：必须正整数、64 位、无前导零、非 0。用 Helm 模板拼 taint 值时尤其要注意——JSON/YAML 里带引号的 `"0100"` 不会报错，而是在调度时静默不匹配。
- **Alpha 阶段别把关键路径押上去**：门控要在 API server 和 scheduler 两侧同时打开，版本可能变化。真正的长期方案是等 CEL 集成，届时连语义化版本比较都能表达。
