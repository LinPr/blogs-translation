# Karmada v1.15 发布：增强多模板工作负载的资源感知

> 原文标题：Karmada v1.15 Released! Enhanced Resource Awareness for Multi-Template Workloads
> 原文链接：https://www.cncf.io/blog/2025/10/07/karmada-v1-15-released-enhanced-resource-awareness-for-multi-template-workloads/
> 发布日期：2025-10-07

---

## 核心要点

- Karmada 是 CNCF 的多云多集群编排引擎，v1.15 带来四项主要变化：多模板工作负载的精确资源感知、增强的集群级故障转移、结构化日志、以及控制器与调度器的显著性能提升。
- 多模板资源感知把资源解释器扩展到「按 component 分别解析」，FlinkDeployment 的 jobManager（1C/1Gi）与 taskManager（2C/2Gi）现在能被正确汇总为 `cpu: 3`、`memory: 3072m`（Alpha，需开 `MultiplePodTemplatesScheduling`）。
- 集群级故障转移新增 `StatePreservation` 字段，用 JSONPath 从旧资源里抽出状态（如 Flink 的 `jobID`），经 AliasLabelName 传给新集群，配合 Kyverno 改 `initialSavepointPath`，实现从 checkpoint 续跑而不重复处理数据（Alpha，需开 `StatefulFailoverInjection`）。
- 结构化日志通过 `--logging-format=json` 启用，可与 Elastic、Loki、Splunk 直接集成，不再依赖正则解析。
- 性能方面：控制器引入 controller-runtime 优先级队列，重启/主备切换后优先处理用户触发的变更；调度器 QPS 从约 15 提升到约 22（+46%），gRPC 请求数从约 10000 降到约 5000（-50%）。
- v1.15 含来自 39 位贡献者的 269 次代码提交。

## 导读

每个 Karmada 版本都会把「多集群调度」这块能力再往里推一层，v1.15 的主线是**资源账算得更准**。随着 AI 与大数据负载（FlinkDeployment、PyTorchJob、RayJob）大量上云原生，一个工作负载里往往有多个 Pod 模板、每个模板的资源需求完全不同；旧版资源解释器只读单个模板，算出来的需求偏差会直接传导到联邦配额和调度决策上。这个版本把解释器扩展到按组件解析，同时给集群级故障转移补上了「保住状态」的能力——对有 checkpoint 的流式作业，这是能否真正接管流量的分水岭。此外还有结构化日志和两组可量化的性能数字。下面逐项说明。

---

Karmada 是一个开放的多云、多集群容器编排引擎，用于帮助用户在多云环境中部署和运维业务应用。凭借与 Kubernetes 原生 API 的兼容性，[Karmada](https://karmada.io/) 可以平滑迁移单集群工作负载，同时保持与周边 Kubernetes 生态工具的协同。

[Karmada v1.15](https://github.com/karmada-io/karmada/releases/tag/v1.15.0) 已经发布，本版本包含以下新特性：

- 多模板工作负载的精确资源感知
- 增强的集群级故障转移能力
- 结构化日志
- Karmada 控制器与调度器的显著性能提升

## **新特性概览**

### **多模板工作负载的精确资源感知**

Karmada 通过资源解释器（resource interpreter）获取工作负载的副本数与资源请求，据此计算工作负载的总资源需求，从而支撑资源感知调度、联邦配额管理等高级能力。这套机制对传统的单模板工作负载运行良好。然而，许多 AI 与大数据应用工作负载（例如 FlinkDeployment、PyTorchJob、RayJob）由多个 Pod 模板或多个组件构成，各自的资源需求并不相同。由于资源解释器只能处理单个模板的资源请求，无法准确反映多模板之间的差异，多模板工作负载的资源计算就不够精确。

在本版本中，Karmada 强化了对多模板工作负载的资源感知。通过扩展资源解释器，Karmada 现在可以获取同一个工作负载内不同模板的副本数与资源请求，从而保证数据准确性。这一改进也为多模板工作负载的联邦配额管理提供了更可靠、更细粒度的数据支撑。

下图示意这条解析路径的变化：

{{< figure src="/images/posts/cncf/1314-karmada-v1-15-released-enhanced-resource-awareness-for-multi-template-workloads/01-multi-template-resource.svg"
    caption="资源解释器从「只读一个模板」变为「按 component 逐个解析」，ResourceBinding 里因此多出 components 列表，FederatedResourceQuota 的 overallUsed 才是各模板之和。" >}}

假设你部署了一个 FlinkDeployment，其资源配置如下：

```yaml
spec:
  jobManager:
    replicas: 1
    resource:
      cpu: 1
      memory: 1024m
  taskManager:
    replicas: 1
    resource:
      cpu: 2
      memory: 2048m
```

通过 ResourceBinding，你可以看到资源解释器解析出的 FlinkDeployment 中每个模板的副本数与资源请求：

```yaml
spec:
  components:
  - name: jobmanager
    replicaRequirements:
      resourceRequest:
        cpu: "1"
        memory: "1.024"
    replicas: 1
  - name: taskmanager
    replicaRequirements:
      resourceRequest:
        cpu: "2"
        memory: "2.048"
    replicas: 1
```

此时，FederatedResourceQuota 计算出的 FlinkDeployment 资源用量如下：

```yaml
status:
  overallUsed:
    cpu: "3"
    memory: 3072m
```

**注意：** 该特性当前处于 Alpha 阶段，需要启用 `MultiplePodTemplatesScheduling` 特性门控才能使用。

随着多模板工作负载在云原生环境中被广泛采用，Karmada 致力于为它们提供更强的支持。在后续版本中，我们将基于该特性进一步加强对多模板工作负载的调度支持，并提供更细粒度的资源感知调度——敬请期待！

关于该特性的更多信息，请参考：[Multi-Pod Template Support](https://github.com/karmada-io/karmada/tree/master/docs/proposals/scheduling/multi-podtemplate-support)。

> 💡 **译注**：为什么「按模板解析」这么关键？因为联邦配额（FederatedResourceQuota）本质上是在做减法：配额总量减去已用量，剩下多少才允许新工作负载进来。如果解释器只读 `jobManager` 那 1 核，一个实际要 3 核的 Flink 作业就会被记成 1 核——配额看起来还很宽裕，实际集群早就超卖了。这类误差不会立刻炸，但会让配额失去意义，调度器也会持续做出错误决策。所以这看着像是一处「数据更准了」的小改动，实际是多集群配额体系能否成立的前提。

### **增强的集群级故障转移功能**

在此前的版本中，Karmada 提供了基础的集群级故障转移能力，允许通过自定义的故障条件触发集群级应用迁移。为满足「集群故障转移期间保持有状态应用运行状态」的需求，Karmada v1.15 支持面向集群故障转移的应用状态保留策略。对大数据处理应用（例如 Flink）而言，这项能力使应用可以从故障前的 checkpoint 重启，并无缝恢复到重启前的数据处理状态，从而避免数据被重复处理。

社区在 PropagationPolicy/ClusterPropagationPolicy API 的 `.spec.failover.cluster` 下引入了新字段 `StatePreservation`。该字段用于定义故障转移期间保留与恢复有状态应用状态数据的策略。配合该策略，当应用从故障集群迁移到另一个集群时，关键数据可以从原始资源配置中被提取出来。

状态保留策略 `StatePreservation` 包含一系列 `StatePreservationRule` 配置。它使用 JSONPath 指定需要保留的状态数据片段，并借助关联的 AliasLabelName 把这些数据传递到迁移后的集群。

以 Flink 应用为例：在 Flink 应用中，`jobID` 是用于区分和管理不同 Flink 作业的唯一标识。当集群发生故障时，Flink 应用可以利用 `jobID` 恢复作业故障前的状态，并从故障点继续执行。具体配置与步骤如下：

```yaml
apiVersion: policy.karmada.io/v1alpha1
kind: PropagationPolicy
metadata:
  name: foo
spec:
  #...
  failover:
    cluster:
      purgeMode: Directly
      statePreservation:
        rules:
          - aliasLabelName: application.karmada.io/cluster-failover-jobid
            jsonPath: "{ .jobStatus.jobID }"
```

1. 迁移之前，Karmada 控制器按照用户配置的路径提取 job ID。
2. 迁移过程中，Karmada 控制器把提取到的 job ID 以标签形式注入 Flink 应用配置，例如 `application.karmada.io/cluster-failover-jobid: <jobID>`。
3. 运行在成员集群中的 Kyverno 拦截 Flink 应用的创建请求，根据 jobID 获取该作业的 checkpoint 数据存储路径（例如 `/<shared-path>/<job-namespace>/<jobId>/checkpoints/xxx`），然后配置 `initialSavepointPath` 以指明从该 savepoint 启动。
4. Flink 应用基于 `initialSavepointPath` 下的 checkpoint 数据启动，从而继承迁移前保存的最终状态。

这条链路可以画成四个阶段：

{{< figure src="/images/posts/cncf/1314-karmada-v1-15-released-enhanced-resource-awareness-for-multi-template-workloads/02-state-preservation.svg"
    caption="状态保留的四个阶段：控制器按 JSONPath 抽出 jobID → 以别名标签注入 → 成员集群的 Kyverno 据此改写 initialSavepointPath → Flink 从 checkpoint 恢复。" >}}

该能力广泛适用于能够从特定 savepoint 启动的有状态应用。这些应用可以沿用上述流程，实现集群级故障转移中的状态持久化与恢复。

注意：该特性当前处于 Alpha 阶段，需要启用 `StatefulFailoverInjection` 特性门控才能使用。

**功能约束**：

1. 应用必须被限制在单个集群内运行。
2. 迁移清理策略（PurgeMode）仅限 `Directly`——这意味着必须先确保故障应用已从旧集群删除，再在新集群中恢复，以保证数据一致性。

### **结构化日志**

日志是记录系统运行期间事件、状态与行为的关键工具，广泛用于故障排查、性能监控和安全审计。Karmada 各组件提供丰富的运行时日志，帮助用户快速定位问题、追溯执行场景。在此前的版本中，Karmada 只支持非结构化文本日志，难以高效解析和查询，限制了它在现代可观测性体系中的集成能力。

Karmada v1.15 引入了对结构化日志的支持，可以通过 `--logging-format=json` 启动参数配置为 JSON 格式输出。结构化日志示例如下：

```json
{
  "ts": "<日志时间戳>",
  "logger": "cluster_status_controller",
  "level": "info",
  "msg": "Syncing cluster status",
  "clusterName": "member1"
}
```

结构化日志的引入显著提升了日志的可用性与可观测性：

- **高效集成**：可与 Elastic、Loki、Splunk 等主流日志系统集成，无需依赖复杂的正则表达式或日志解析器。
- **高效查询**：结构化字段支持快速检索与分析，显著提升故障排查效率。
- **增强可观测性**：关键上下文信息（例如集群名、日志级别）以结构化字段呈现，便于跨组件、跨时间关联事件，准确定位问题。
- **可维护性**：结构化日志让开发者和运维人员更容易在系统演进过程中维护、解析和升级日志格式。

### **Karmada 控制器与调度器的显著性能提升**

在本版本中，Karmada 性能优化团队继续聚焦于关键组件的性能改进，在控制器和调度器两方面都取得了明显进展。

**在控制器方面**，通过引入 [controller-runtime 优先级队列](https://github.com/kubernetes-sigs/controller-runtime/issues/2374)，控制器可以在重启或主备切换之后优先响应用户触发的资源变更，从而显著缩短服务重启与故障转移过程中的不可用时间。

测试环境包含 5000 个 Deployment、2500 个 Policy 和 5000 个 ResourceBinding。在控制器重启、工作队列中仍积压大量待处理事件时，对 Deployment 与 Policy 进行了更新。测试结果显示，**控制器能够立即响应并优先处理这些更新事件，验证了优化的有效性**。

**注意：** 该特性当前处于 Alpha 阶段，需要启用 `ControllerPriorityQueue` 特性门控才能使用。

**在调度器方面**，通过减少调度过程中的冗余计算、降低远程调用请求数量，Karmada 调度器的调度效率得到显著提升。

测试记录了在启用精确调度组件 karmada-scheduler-estimator 的情况下，调度 5000 个 ResourceBinding 所花费的时间。结果如下：

- 调度器吞吐 QPS 从约 15 提升到约 22，性能提升 46%。
- gRPC 请求数从约 10000 降到约 5000，减少 50%。

这些测试确认，Karmada 控制器与调度器的性能在 1.15 版本中得到了大幅改善。未来我们将继续对控制器和调度器开展系统性的性能优化。

详细测试报告请参考 [[Performance] Overview of performance improvements for v1.15](https://github.com/karmada-io/karmada/issues/6516)。

> 💡 **译注**：优先级队列解决的是一个很具体的痛点：控制器重启后，工作队列里往往堆着几千条待处理事件，FIFO 顺序意味着你刚改的那条可能要等很久才被处理，表现出来就是「刚重启完，日志里先刷一堆旧事件」。controller-runtime 的优先级队列让新入队的事件（通常对应用户的真实操作）插到前面，等于把「恢复期间的响应性」从排队长度中解耦出来。这也是为什么测试特意在重启瞬间做更新——那正是旧实现最难看的时候。

## **致谢贡献者**

Karmada v1.15 版本包含来自 39 位贡献者的 269 次代码提交。我们向所有贡献者致以诚挚感谢：

|  |  |  |
| --- | --- | --- |
| @abhi0324 | @abhinav-1305 | @Arhell |
| @Bhaumik10 | @CaesarTY | @cbaenziger |
| @deefreak | @dekaihu | @devarsh10 |
| @greenmoon55 | @iawia002 | @jabellard |
| @jennryaz | @liaolecheng | @linyao22 |
| @LivingCcj | @liwang0513 | @mohamedawnallah |
| @mohit-nagaraj | @mszacillo | @RainbowMango |
| @ritzdevp | @ryanwuer | @samzong |
| @seanlaii | @SunsetB612 | @tessapham |
| @wangbowen1401 | @warjiang | @wenhuwang |
| @whitewindmills | @whosefriendA | @XiShanYongYe-Chang |
| @zach593 | @zclyne | @zhangsquared |
| @zhuyulicfc49 | @zhzhuang-zju | @zzklachlan |

## 参考资料：

[1] Karmada：[*https://karmada.io/*](https://karmada.io/)

[2] Karmada v1.15：[*https://github.com/karmada-io/karmada/releases/tag/v1.15.0*](https://github.com/karmada-io/karmada/releases/tag/v1.15.0)

[3] Multi-Pod Template Support：[*https://github.com/karmada-io/karmada/tree/master/docs/proposals/scheduling/multi-podtemplate-support*](https://github.com/karmada-io/karmada/tree/master/docs/proposals/scheduling/multi-podtemplate-support)

[4] [Performance] Overview of performance improvements for v1.15：[*https://github.com/karmada-io/karmada/issues/6516*](https://github.com/karmada-io/karmada/issues/6516)

[5] Karmada GitHub：[*https://github.com/karmada-io/karmada*](https://github.com/karmada-io/karmada)

---

## 总结

- **资源感知变准是多模板时代的前提**：Flink、PyTorch、Ray 这类负载天然是多组件的，按单模板算账会让联邦配额失真；v1.15 把解释器扩到按 component 解析，`overallUsed` 才可信。
- **故障转移的关键是「状态跟得上」**：新一代能力把 `jobID` 之类的状态从旧集群抽出来传给新集群，让 Flink 从 checkpoint 续跑；没有这一步，集群迁移只能算「重建」，大数据作业要重跑。
- **代价是约束**：StatePreservation 要求应用只跑在单集群、且 PurgeMode 必须是 `Directly`（先删旧再建新），这两个前提不满足就用不了。
- **结构化日志的收益是集成成本**：`--logging-format=json` 让日志直接进 Elastic/Loki/Splunk，省掉写正则解析器的活儿；这是可观测性体系能对接上的最低门槛。
- **性能数字值得记住**：调度器 QPS 15→22（+46%）、gRPC 请求 10000→5000（-50%），前者来自减少冗余计算，后者来自合并远程调用。
- 一句话：v1.15 里两个 Alpha 特性（多模板资源感知、状态保留故障转移）指向同一个方向——让 Karmada 敢接真正重要的有状态负载。
