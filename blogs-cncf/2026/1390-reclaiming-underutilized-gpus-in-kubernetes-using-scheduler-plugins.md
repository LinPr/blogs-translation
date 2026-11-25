# 用调度器插件回收 Kubernetes 中被闲置的 GPU

> 原文标题：Reclaiming underutilized GPUs in Kubernetes using scheduler plugins
> 原文链接：https://www.cncf.io/blog/2026/01/20/reclaiming-underutilized-gpus-in-kubernetes-using-scheduler-plugins/
> 发布日期：2026-01-20
> 原文作者：Lalit Somavarapha、Gernot Seidler、Srujana Reddy Attunuri（HPE 首席工程师）

---

## 核心要点

- 问题的根源在于调度模型：Kubernetes 认为资源只有「已分配」和「空闲」两态，不知道那块单价可超 1 万美元（NVIDIA A100 级）的 GPU 实际只用了 20%。
- 默认的 DefaultPreemption 只看优先级，同优先级的 Pod 在抢占视角下完全等价，所以「优先级高但闲置」的 Pod 永远抢不动。
- HPE 的方案 ReclaimIdleResource 挂在调度周期的 PostFilter 阶段，替换 DefaultPreemption，用 Prometheus（DCGM 指标）里的利用率历史作为抢占判据。
- 抢占需要同时满足三条：优先级低于抢占者阈值、已运行足够久形成使用模式、监控窗口内 GPU 平均利用率低于阈值；回收策略通过 PriorityClass 的四个 annotation 配置。
- 关键工程细节：30 秒冷却防抢占风暴、30–60 分钟监控窗口对抗 GPU 负载的突发性、MIG 分区大小需额外做兼容性校验。

## 导读

这篇文章讲的是一笔非常具体的账：集群里那些「已分配但闲置」的 GPU。作者从 HPE 的生产实践出发，先解释为什么标准 Kubernetes 调度器对此无能为力——它的模型里没有「利用率」这个维度——然后给出替代方案：一个挂在 PostFilter 阶段、用 Prometheus 里的 DCGM 指标做判据的调度器插件。文中给出了完整的优先级判定逻辑、PriorityClass annotation 配置样例，以及冷却期、监控窗口、MIG 兼容性这几个踩过才知道的设计决策。读完你能判断自己的集群是否值得上这套机制，以及如果上，哪几个参数必须先按业务负载调准。

---

### 没人愿意谈的问题

GPU 很贵，而你的 GPU 现在很可能正闲着。高端 GPU（例如 NVIDIA A100 级设备）单价可以超过 10,000 美元，在一个跑 AI 负载的 Kubernetes 集群里，你可能拥有几十块。令人不安的事实是：大部分时间里它们都在空转。如果你正为 Kubernetes 的 GPU 调度发愁，或者想找办法回收闲置 GPU，你并不孤单。

一位数据科学家起了一个训练任务，申请 4 块 GPU，跑两个小时，然后去吃午饭。这 4 块 GPU 处于已分配但未使用的状态。与此同时，另一个团队的作业在排队，等待那些技术上存在、但实际上拿不到的资源。

标准 Kubernetes 调度在这里帮不上忙。它把已分配的资源视为不可用——到此为止。调度器目前并不考虑实时的 GPU 利用率。

### Kubernetes 面向 GPU 的调度取舍

Kubernetes 是为 CPU 设计的。它的调度模型假设资源要么已分配、要么空闲，中间没有其他状态。对 CPU 来说这大体可行——一个 Pod 只用掉它申请 CPU 的 10%，并不会以同样的方式挡住别人。

GPU 不是这样。它们是离散的、昂贵的，而且经常被大批量申请。一个申请 4 块 GPU 的 Pod 就拿到整整 4 块，哪怕它只有 20% 的时间在真正使用。这就是 Kubernetes 中 GPU 资源管理的核心难题——调度器没有「实际利用率」这个概念。

Kubernetes 默认的抢占机制（DefaultPreemption）可以驱逐低优先级的 Pod，为高优先级的 Pod 腾位置。但它只考虑优先级，不考虑实际利用率。在抢占视角下，同优先级的 Pod 被同等对待，与它们当前的利用率无关。

我们评估了几种已有做法。例如设备插件关注的是分配，自动扩缩容解决的是容量而不是回收闲置资源。Cluster Autoscaler 能加节点，但不会回收现有节点上的闲置资源。各种 GPU 共享方案也确实存在，但它们没有触及根本的调度问题。

### 核心思路：利用率感知的抢占

我们需要的是利用率感知的抢占——考虑 GPU 实际在做什么，而不只是它们被分配给了谁。解决方案是：一个自定义的 Kubernetes 调度器插件，用于回收闲置 GPU，它用一套纳入利用率信号的替代逻辑，替换掉默认的抢占逻辑。

这个插件我们命名为 ReclaimIdleResource，它运行在调度周期的 PostFilter 阶段。当 Pod 无法正常调度时，Kubernetes 正是在这个阶段寻找抢占候选。

关键洞察在这里：除了比较优先级，我们还会去 Prometheus 查询 GPU 利用率指标（在我们的场景里来自 DCGM）。一个 Pod 只有在同时满足以下条件时才是可抢占的：

1. 它的优先级低于抢占者的阈值
2. 它已运行足够长的时间，足以形成使用模式
3. 它实际的 GPU 利用率低于配置的阈值

这意味着一个优先级为 1000 的闲置 Pod，可以被优先级为 500 的 Pod 抢占——只要这个闲置 Pod 确实没在用它的 GPU。

### ReclaimIdleResource 在调度周期中的位置

插件在 PostFilter 阶段替换 DefaultPreemption，只在正常调度失败时激活。

下图示意插件介入的时机：

{{< figure src="/images/posts/cncf/1390-reclaiming-underutilized-gpus-in-kubernetes-using-scheduler-plugins/01-postfilter-flow.svg"
    caption="调度链路：Filter 失败后进入 PostFilter，ReclaimIdleResource 取代 DefaultPreemption，用 Prometheus 的利用率数据决定是否驱逐。" >}}

与内置抢占的分工差别在于判据——它不只问「谁优先级低」，还问「谁其实没在用」：

{{< figure src="/images/posts/cncf/1390-reclaiming-underutilized-gpus-in-kubernetes-using-scheduler-plugins/02-preemption-compare.svg"
    caption="DefaultPreemption 与 ReclaimIdleResource 的判定依据对比：前者只看优先级，后者叠加利用率、空闲窗口与容忍期。" >}}

### 它是怎么工作的

插件作为 PostFilter 扩展挂进调度器：

```
profiles:
- schedulerName: default-scheduler
  plugins:
    postFilter:
      enabled:
      - name: ReclaimIdleResource
      disabled:
      - name: DefaultPreemption
```

当一个申请 GPU 的 Pod 无法被调度时，插件会：

**1. 检查冷却时间** —— 这个 Pod 最近是否触发过抢占？如果是，就等待。这可以防止抖动（thrashing）。

**2. 扫描潜在受害者** —— 在带 GPU 的候选节点上找出所有低优先级 Pod。

**3. 逐个评估受害者** —— 解析其 PriorityClass 上的回收策略 annotation，检查它是否仍处于「容忍期」（调度后的宽限期），向 Prometheus 查询监控窗口内的平均 GPU 利用率，并把利用率与空闲阈值比较。

**4. 选出最小受害者集合** —— 按 GPU 数量降序、优先级升序排序，然后选出释放出足够 GPU 所需的最小集合。

**5. 校验决策** —— 运行 filter 插件，确认抢占之后抢占者确实能放得下。

策略通过 annotation 按 PriorityClass 定义：

```yaml
kind: PriorityClass
metadata:
  name: batch-workload
  annotations:
    reclaim-idle-resource.scheduling.x-k8s.io/minimum-preemptable-priority: "10000"
    reclaim-idle-resource.scheduling.x-k8s.io/toleration-seconds: "3600"
    reclaim-idle-resource.scheduling.x-k8s.io/resource-idle-seconds: "3600"
    reclaim-idle-resource.scheduling.x-k8s.io/resource-idle-usage-threshold: "10.0"
value: 8000
```

这段配置的意思是：属于该优先级类的 Pod，在调度后的一小时内可以容忍被抢占；如果它的 GPU 使用率在一小时内持续低于 10%，就可以被抢占——但只能被优先级 10000 或更高的 Pod 抢占。

## **关键设计决策**

**为什么用 PriorityClass 的 annotation？**

我们考虑过自定义 CRD，但 PriorityClass 已经存在于调度的思维模型里。团队在设计负载时本来就在考虑优先级。把回收策略作为 annotation 加上去，能让配置留在人们预期的位置附近。

**为什么用监控窗口而不是瞬时利用率？**

GPU 负载是突发的。一个训练任务可能在前向/反向传播期间飙到 100% 利用率，然后在数据加载阶段跌到接近零。瞬时测量会产生误判。我们用一个可配置的窗口（通常是 30–60 分钟）来捕捉真实的使用模式。

**为什么查 Prometheus 而不用内存内指标？**

调度器以单副本运行。我们需要能扛住调度器重启、并且可以查询历史数据的利用率信息。DCGM 本来就导出到 Prometheus，而且多数 GPU 集群已经有这条管道。

> 💡 **译注**：这里的「单副本」是个容易被忽略的约束。Kubernetes 调度器默认只跑一个 active 实例（多副本需要 leader election，另外几个是 standby），所以插件不能把利用率状态存在进程内存里——一旦重启就全丢，抢占决策会退化成「谁先被看到谁倒霉」。把判据放到 Prometheus 上，实际是把「状态」外置成了可审计、可回放的时间序列，代价是每次评估都要多一次查询，以及 Prometheus 本身成为调度路径上的依赖。

**为什么要冷却期？**

没有它的话，一个抢占者 Pod 可能触发抢占，然后因为无关原因调度失败，又立刻发起另一次抢占。30 秒冷却可以阻止高频抢占风暴。

## **我们学到了什么**

**调参比我们预期的更重要。** 空闲阈值和监控窗口必须匹配你的负载模式。太激进，你会在训练中途把作业抢掉；太保守，你就回收不到多少东西。

**可观测性是必需的。** 我们加了大量日志和 Kubernetes 事件，让运维能理解抢占决策是怎么做出来的。当某人的作业被抢占时，他们想知道原因。

**多实例 GPU（MIG）带来了额外的调度考量。** NVIDIA 的 Multi-Instance GPU 特性意味着单块物理 GPU 可以被分区。我们必须加上分区大小兼容性检查，避免在抢占者根本跑不了的节点上驱逐 Pod。

### 相关链接

• Kubernetes Scheduler Plugins：https://github.com/kubernetes-sigs/scheduler-plugins

• NVIDIA DCGM Exporter：https://github.com/NVIDIA/dcgm-exporter

*原发表于 Medium。经许可在 CNCF 博客上重新发布。*

---

## 总结

- **这是调度模型的缺口，不是配置问题**：Kubernetes 的资源模型只有「分配/空闲」两态，任何调参都无法让它感知 GPU 利用率；要么换抢占逻辑，要么就接受闲置。
- **PostFilter 是正确的位置**：抢占本来就发生在正常调度失败之后，把回收逻辑放在这里，对不需要抢占的调度路径零影响，落地风险最小。
- **判据必须用历史窗口而非瞬时值**：GPU 负载在前向/反向传播与数据加载之间大幅波动，瞬时采样会误杀；30–60 分钟窗口是文中给出的经验区间。
- **三个参数决定成败**：空闲利用率阈值（样例 10%）、空闲判定窗口（样例 3600 秒）、容忍期（样例 3600 秒）。调激进会杀掉正在训练的作业，调保守则回收不到东西。
- **代价与依赖要说清**：Prometheus 进入调度关键路径，插件必须处理查询失败与延迟；调度器单副本意味着状态不能放内存；MIG 节点还要额外做分区大小兼容性校验。
- 一句话概括：让抢占逻辑从「谁优先级低」变成「谁优先级低且确实没在用」，闲置 GPU 才回得来。
