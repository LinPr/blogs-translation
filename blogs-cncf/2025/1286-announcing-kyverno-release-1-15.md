# Kyverno 1.15 发布公告

> 原文标题：Announcing Kyverno Release 1.15!
> 原文链接：https://www.cncf.io/blog/2025/08/30/announcing-kyverno-release-1-15/
> 发布日期：2025-08-30

---

## 核心要点

- Kyverno 1.15.0 新增三种基于 CEL 的策略类型——**MutatingPolicy**、**GeneratingPolicy**、**DeletingPolicy**，与已有的 ValidatingPolicy、ImageValidatingPolicy 一起补全策略生态。
- MutatingPolicy 与 ValidatingPolicy 可以自动**转换成 Kubernetes 原生准入资源**（MutatingAdmissionPolicy / VAP），让变更与校验由 API Server 直接完成，绕过 Kyverno webhook。
- PSS 场景下 ValidatingPolicy 对比传统 ClusterPolicy：重载（500 并发/10,000 迭代）下延迟降低 **44%**，多副本内存占用降低 **59%**，单副本 CPU 最高降低 **80%**，平均延迟改善 **25%**。
- GeneratingPolicy 用 CEL 表达式做资源生成与同步（支持 `generator.Apply()` 与原生 CEL 循环）；DeletingPolicy 补上生命周期最后一环，按 cron 周期扫描已有资源、条件满足即删除，能力对齐旧的 CleanupPolicy。
- PolicyReport 迁移到新的 **OpenReports API group**（`openreports.io`），旧的 `wgpolicyk8s.io` 将在未来版本中弃用。
- 本版本合并了 **850+ 项变更**，来自 **70+ 位贡献者**，其中不少是首次贡献。

## 导读

这是一篇标准的项目发版公告，但信息密度不低：Kyverno 1.15 的意义不在于多了几个 CRD，而在于它把「策略逻辑」和「执行位置」解耦了——同一条 CEL 规则，既可以由 Kyverno 控制器在后台跑，也可以编译成 Kubernetes 原生的 MutatingAdmissionPolicy 交给 API Server 执行。文章给出了三种新策略的完整 YAML 示例、一张 MAP 与 MutatingPolicy 的能力对照表，以及一组 PSS 压测数据。要做集群准入治理选型的读者，重点看那张对照表和性能数字。

---

Kyverno 1.15 让 Kubernetes 的策略管理更强大、更可扩展，也更易用。

我们很高兴地宣布 Kyverno 1.15.0 发布，继续我们让 Kubernetes 环境中的策略管理更模块化、更高性能、更易用的使命。这个版本在多种策略类型上都引入了新能力，增强了测试与 CLI 功能，也带来了大量由活跃社区贡献的改进。

## TL;DR

- 新增 MutatingPolicy：与 Kubernetes 原生集成的动态资源变换
- 新增 GeneratingPolicy：用 CEL 表达式做智能的资源创建与同步
- 新增 DeletingPolicy 资源：受控地清理 Kubernetes 资源
- 高级 CEL 函数与增强的策略例外（policy exception）支持，实现细粒度控制
- 社区里程碑：来自 70+ 位贡献者的 850+ 项变更被合并，其中许多人是第一次贡献！

## 新的策略类型

在之前版本 ValidatingPolicy 和 ImageValidatingPolicy 的基础上，Kyverno 1.15 引入三种新的基于 CEL 的策略类型，补全了我们完整的策略生态。由 Nirmata 创建的 Kyverno 仍保留其传统策略引擎的能力，而这些新策略类型通过自动转换成 Kubernetes 准入控制器来实现原生集成——MutatingPolicy 转换为 MutatingAdmissionPolicy（MAP），ValidatingPolicy 转换为 ValidatingAdmissionPolicy（VAP）。这种混合方式让用户可以在 Kyverno 丰富的策略引擎能力与 Kubernetes 原生性能之间自由选择。

### MutatingPolicy：灵活的资源变换

新的 MutatingPolicy 类型通过 MutatingAdmissionPolicy 提供 Kubernetes 原生集成，附带：

- 完整支持传统策略 mutate 规则所支持的所有函数
- 借助 CEL 的 `map()` 与 `filter()` 函数，让每次循环迭代更简单
- 完整支持用于复杂策略逻辑的高级自定义 CEL 库
- 支持 CLI，可在 CI/CD 流水线中对离线资源做变更

#### 前后对比：ClusterPolicy 的 mutate 与 MutatingPolicy

下面是一个给 Deployment 添加默认标签的例子。

此前的 ClusterPolicy 写法：

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: add-default-labels
spec:
  rules:
    - name: add-labels
      match:
        resources:
          kinds:
            - Deployment
      mutate:
        patchStrategicMerge:
          metadata:
            labels:
              environment: "production"
              managed-by: "kyverno"
```

新的 `MutatingPolicy` 写法：

```
apiVersion: policies.kyverno.io/v1alpha1
kind: MutatingPolicy
metadata:
  name: add-default-labels
spec:
  mutations:
    - patchType: ApplyConfiguration
      applyConfiguration:
        expression: >
          Object{
            metadata: Object.metadata{
              labels: Object.metadata.labels{
                environment: "production",
                managed-by: "kyverno"
              }
            }
          }
  matchConstraints:
    resourceRules:
      - apiGroups: ["apps"]
        apiVersions: ["v1"]
        resources: ["deployments"]
        operations: ["CREATE", "UPDATE"]
```

#### 生成 MutatingAdmissionPolicy

本次发布还通过「从 `MutatingPolicy` 自动生成 Kubernetes `MutatingAdmissionPolicies`」增强了策略灵活性，这让变更可以由 Kubernetes API Server 直接执行，而不必经过 Kyverno 准入控制器。这一能力利用 Kubernetes 原生的变更机制提升性能与韧性，同时保留 Kyverno 提供的丰富功能与易用性。

#### 与 MutatingAdmissionPolicy 的对比

下表对比了 Kubernetes `MutatingAdmissionPolicy` 与 Kyverno `MutatingPolicy` 在主要特性上的差异。

|  |  |  |
| --- | --- | --- |
| **特性** | **MutatingAdmissionPolicy** | **MutatingPolicy** |
| 执行方式 | Admission | Admission、Background、Pipelines 等 |
| 载荷 | Kubernetes | Kubernetes |
| 分发方式 | Kubernetes | Helm、CLI、Web Service、API、SDK |
| CEL 库 | 基础 | 扩展 |
| 绑定 | 手动 | 自动 |
| 自动生成 | – | Pod 控制器、MutatingAdmissionPolicy |
| 外部数据 | – | Kubernetes 资源或 API 调用 |
| 缓存 | – | Global Context、镜像校验结果 |
| 后台扫描 | – | 周期性、策略创建或变更时 |
| 例外 | – | 细粒度例外 |
| 报表 | – | Policy WG Reports API |
| 测试 | – | Kyverno CLI（单元）、Chainsaw（e2e） |
| 已有资源 | – | 支持后台变更 |

下图是四类 CEL 策略与两条执行路径的关系：

{{< figure src="/images/posts/cncf/1286-announcing-kyverno-release-1-15/01-policy-execution-paths.svg"
    caption="MutatingPolicy 与 ValidatingPolicy 可以编译成 Kubernetes 原生准入资源、由 API Server 直接执行；GeneratingPolicy 和 DeletingPolicy 依赖后台循环，仍由 Kyverno 控制器驱动。" >}}

> 💡 **译注**：这张表的右列之所以几乎全是「Kyverno 有、Kubernetes 没有」，是因为 MAP 的设计目标是**最小可用的准入原语**：它只管「请求进来时改一下 / 拦一下」，不管后台扫描、不管报表、不管分发。Kyverno 的定位因此变成一个「策略编译器 + 补位执行器」——把能下沉的交出去换取性能，把原生能力覆盖不到的场景（比如对存量资源做后台变更）自己接住。选型时该问的不是「哪个功能多」，而是「我的策略里有多少比例属于每次请求都要跑的热路径」。

### GeneratingPolicy：智能的资源创建

新的 GeneratingPolicy 类型通过 CEL 表达式提供更强的集成能力，附带：

- **CEL 优先**：用 Common Expression Language 定义生成逻辑，灵活性和表达力更好
- **更强的表达力**：借助 CEL 强大的函数应对复杂的生成场景
- **Kyverno CEL 库**：可访问 Kyverno 大量自定义 CEL 库，用于高级的资源操作与生成
- **内建循环支持**：原生 CEL 循环能力，可跨多个 namespace 或条目生成资源

例如，下面这条策略会自动把 `default` namespace 中的镜像拉取 secret 克隆到任何新建的 Namespace 里：

```
apiVersion: policies.kyverno.io/v1alpha1
kind: GeneratingPolicy
metadata:
  name: clone-image-pull-secret
spec:
  matchConstraints:
    resourceRules:
    - apiGroups:   [""]
      apiVersions: ["v1"]
      operations:  ["CREATE"]
      resources:   ["namespaces"]
  variables:
    - name: targetNs
      expression: "object.metadata.name"
    - name: sourceSecret
      expression: resource.Get("v1", "secrets", "default", "regcred")
  generate:
    - expression: generator.Apply(variables.targetNs, [variables.sourceSecret])
```

这条策略展示了 GeneratingPolicy 如何提供与 Kyverno generate 规则相同的核心功能，但采用 CEL 优先的方式，以获得更好的灵活性，并与其他 Kyverno 策略类型保持一致。

### DeletingPolicy：让受控清理变简单

随着 Kyverno 演进，通过策略管理 Kubernetes 资源的完整生命周期变得至关重要。新的 DeletingPolicy CRD 让管理员能够以声明式的方式控制资源在不再需要时如何被清理或级联删除。它与已有的 Mutating 和 Validating 策略互补，用安全的、策略驱动的删除把资源生命周期闭环补上。

DeletingPolicy 提供与 CleanupPolicy 相同的功能，但它被设计为使用 CEL 表达式，以兼容 Kubernetes。

与响应 API 请求的准入策略不同，DeletingPolicy：

- 按调度时间周期性运行
- 评估集群中已有的资源
- 在匹配规则与条件满足时删除资源

下面这个例子会自动删除旧的测试 Pod：

```
apiVersion: policies.kyverno.io/v1alpha1
kind: DeletingPolicy
metadata:
  name: cleanup-old-test-pods
spec:
  schedule: "0 1 * * *"  # Run daily at 1 AM
  matchConstraints:
    resourceRules:
      - apiGroups: [""]
        apiVersions: ["v1"]
        operations: ["*"]
        resources: ["pods"]
        scope: "Namespaced"
    namespaceSelector:
      matchLabels:
        environment: test
  conditions:
    - name: isOld
      expression: "now() - object.metadata.creationTimestamp > duration('72h')"
  variables:
    - name: isEphemeral
      expression: "has(object.metadata.labels.ephemermal) && object.metadata.labels.ephemeral == 'true'"
```

这条策略会自动删除满足以下条件的 Pod：

- 位于标记了 `environment: test` 的 namespace 中
- 存在时间超过 72 小时
- 按 cron 调度，每天凌晨 1 点运行

## Pod Security Standard（PSS）策略性能：ClusterPolicy vs ValidatingPolicy

我们的性能测试显示，在执行 Pod Security Standards（PSS）时，用 ValidatingPolicy（vpol）替代传统 ClusterPolicy（cpol）能带来显著提升。

|  |  |  |  |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 副本数 | 策略数 | 规则类型 | 模式 | 对象 | 虚拟用户/迭代 | 延迟（平均/最大） | 内存（最大） | CPU（最大） | 内存上限 |
| 1 | 17 | Validate | Enforce | Pods | 100/1,000 | 37.71ms / 110.53ms | 152Mi | 548m | 384Mi（默认） |
| 1 | 17 | Validate | Enforce | Pods | 200/5,000 | 80.74ms / 409.35ms | 182Mi | 2885m | 384Mi（默认） |
| 1 | 17 | Validate | Enforce | Pods | 500/10,000 | 92.73ms / 3.15s | 143Mi | 3033m | 512Mi |
| 3 | 17 | Validate | Enforce | Pods | 100/1,000 | 32.89ms / 121.19ms | 104Mi | 262m | 384Mi（默认） |
| 3 | 17 | Validate | Enforce | Pods | 200/5,000 | 60.06ms / 1.01s | 117Mi | 1067m | 384Mi（默认） |
| 3 | 17 | Validate | Enforce | Pods | 500/10,000 | 151.97ms / 3.17s | 107Mi | 1182m | 512Mi |
| 1 | 16 | ValidatingPolicy | Deny | Pods | 100/1,000 | 28.3ms / 108.36ms | 142Mi | 108m | 384Mi（默认） |
| 1 | 16 | ValidatingPolicy | Deny | Pods | 200/5,000 | 54.87ms / 346.74ms | 211Mi | 2339m | 384Mi（默认） |
| 1 | 16 | ValidatingPolicy | Deny | Pods | 500/10,000 | 133.67ms / 1.63s | 163Mi | 4123m | 512Mi |
| 3 | 16 | ValidatingPolicy | Deny | Pods | 100/1,000 | 24.87ms / 59.37ms | 129Mi | 135m | 384Mi（默认） |
| 3 | 16 | ValidatingPolicy | Deny | Pods | 200/5,000 | 45.97ms / 1.12s | 159Mi | 554m | 384Mi（默认） |
| 3 | 16 | ValidatingPolicy | Deny | Pods | 500/10,000 | 114.01ms / 3.28s | 170Mi | 810m | 512Mi |

### 关键性能改进

**重负载下（500 虚拟用户 / 10,000 次迭代）：**

- 单副本部署下延迟快 **44%**
- 多副本部署下内存占用少 **59%**
- 中等负载场景下 CPU 消耗低 **48%**

**在所有负载条件下：**

- 平均延迟改善 **25%**
- 单副本部署下 CPU 最多降低 **80%**
- 所有测试场景均有一致的性能收益

### 为什么这很重要

ValidatingPolicy 的 Kubernetes 原生集成在保持同等安全水位的同时带来了更优性能。这些改进在重负载条件下最为明显，因此它非常适合频繁执行策略的生产环境。

**对于标准部署**：即使在典型负载下，ValidatingPolicy 也表现出 25% 的平均延迟改善和最高 80% 的 CPU 降低，对大多数 Kubernetes 环境都能立即带来收益。

**对于大规模集群**：性能收益在重负载下显著放大，延迟快 44%、内存占用少 59%，对高流量生产环境价值很高。

性能收益可以直接转化为基础设施成本的降低与集群稳定性的提升，为从传统 ClusterPolicy 实现迁移提供了一条清晰的升级路径。

> 💡 **译注**：这组数字里最值得注意的是「CPU 从 3033m 降到 810m」这一项，超过了 80%，而延迟只降了 44%。原因在于传统 ClusterPolicy 的执行要经过 Kyverno 自己的 admission webhook：Webhook 多一跳网络往返、要反序列化 AdmissionReview 对象、还要用 Kyverno 的 JMESPath/overlay 引擎解释策略；而 ValidatingPolicy 转成的 VAP 在 API Server 内进程内求值，省掉了整条链路。所以 CPU 下降幅度远大于延迟——省下的主要是编解码与进程间通信的开销。这也解释了为什么「策略数量多、命中率高」的集群收益最大。

## 支持新的 OpenReports API Group

Kyverno 1.15 引入了对新的 OpenReports API group（`openreports.io`）的支持，用于 PolicyReport 资源。这一标准化与更广泛的 Kubernetes 策略生态对齐，为社区范围内的策略报表提供了更健壮的基础。

新变化：

- Kyverno：现在使用新的 API group 生成 PolicyReports
- Reports Server：已更新以消费并提供来自新 API group 的报表
- Policy Reporter：增强了对新 API group 报表的可视化与管理

迁移路径：旧的 API group（`wgpolicyk8s.io`）将在未来版本中弃用。建议用户更新工具链与集成，改用新的 API group，以获得持续支持与增强功能。

收益：

- 改善与更广泛的 Kubernetes 策略生态的集成
- 长期支持与社区一致性

## 社区与贡献

本次发布是我们社区成长的证明。我们持续看到来自开源社区贡献者的更多变更——其中许多人是在这个周期里第一次为 Kyverno 做贡献！我们想感谢每一位分享反馈、提交 bug 报告和代码贡献、帮助 Kyverno 茁壮成长的人。

## 快速开始

用 Helm 升级：

```
helm repo update
helm upgrade kyverno kyverno/kyverno -n kyverno --version v1.15.0
```

Kyverno 1.15 与已有的 ClusterPolicy 资源完全向后兼容。你可以按自己的节奏采纳新的策略类型，同时继续从既有策略中获益。

## 下一步

我们的路线图还在继续，计划：

- 扩展事件日志、指标等横切功能
- 支持所有基于 CEL 的策略类型的 namespace 级版本
- 实现细粒度的策略例外，增强控制力
- 发布 Kyverno 引擎 API 与 SDK，以支持更广泛的生态集成

## 结语

Kyverno 1.15.0 是策略管理的一个重大里程碑，引入了三种有分量的、基于 CEL 的新策略类型，在提供更强集成的同时保留了 Kyverno 丰富的功能集。凭借增强的 CLI 能力和活跃的贡献者社区，Kyverno 现在比以往任何时候都更强大、更灵活、更易用。

在 GitHub 上查看完整发布说明，试用新功能，并加入我们的社区一起塑造策略执行的未来！更多细节请访问 [kyverno.io](https://kyverno.io)。

感谢每一位为本次发布做出贡献和支持的人。我们正在一起构建一个更安全、更易管理的生态。

—— Kyverno 团队

---

## 总结

- **核心变化是执行位置的下沉，不是功能堆叠。** 策略依然用 CEL 写，但热路径上的变更与校验被编译成 MAP/VAP 交给 API Server，Kyverno 只保留原生覆盖不到的部分。
- **性能收益主要来自省掉 webhook 这一跳。** 压测中 CPU 降幅（最高 80%）远大于延迟降幅（44%），说明省下的是编解码与进程间通信，而非规则求值本身——策略越密、命中率越高的集群收益越大。
- **DeletingPolicy 补齐了生命周期的最后一段。** 之前的 mutate/validate/generate 都在管资源「怎么来」，只有 CleanupPolicy 管「怎么走」，现在它换成了 CEL 版本，与其余策略类型语言统一。
- **报表格式的迁移要提前排期。** `wgpolicyk8s.io` → `openreports.io` 是 breaking 变更，Policy Reporter 和自建的报表消费方都需要跟着改，别等到旧 group 被真正移除。
- **升级路径是平滑的。** ClusterPolicy 完全向后兼容，新策略类型可以逐个试点，不必一次性迁移——这也是评估性能收益的最低成本方式。
- 一句话：Kyverno 1.15 把自己从「准入 webhook」重新定位成「策略编译器 + 后台执行器」，代价是要理解两种执行路径的边界。
