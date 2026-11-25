# 用 Kubernetes Operator 自动化有状态应用

> 原文标题：Automating stateful apps with Kubernetes Operators
> 原文链接：https://www.cncf.io/blog/2025/10/15/automating-stateful-apps-with-kubernetes-operators/
> 发布日期：2025-10-15
> 原文作者：Keval Bhogayata（Middleware）

---

## 核心要点

- Operator = **Controller + CRD**：CRD 给 Kubernetes 增加一种新对象类型，Controller 带着「这个应用该怎么运维」的领域知识去收敛实际状态。
- 一个 Operator 由五个动作构成：定义 CR、部署 Operator 本身、持续 watch CR、执行调谐循环、失败后自动重试。
- 调谐循环（Reconciliation Loop）是核心：读期望状态 → 读实际状态 → 不一致就修 → 无限重复，没有任何「执行一次就完」的路径。
- 典型场景是有状态负载：Postgres / MySQL Operator 管备份、故障转移与扩缩容；Strimzi Kafka Operator 管 broker 与用户配置；Prometheus Operator 管监控栈自身的升级与配置。
- 内建控制器的边界在于它不认识应用语义：它能保证「副本数对」，但保证不了「数据库主从切换时数据没丢」。
- 自动化不等于有保障：闭环节奏必须靠指标、日志、追踪来验证，否则你只是把不确定的运维动作搬进了代码。

## 导读

这篇是 Middleware 的会员投稿，回答一个具体问题：数据库、消息队列这类有状态应用在 Kubernetes 上为什么难管，Operator 又凭什么能管好。文章的骨架很清晰——先定义 Operator 是 Controller 与 CRD 的组合，再拆成五个步骤（创建 CR、部署 Operator、watch CR、跑调谐循环、处理错误），然后用 Postgres、Strimzi Kafka、Prometheus 三个例子说明落地场景，最后收在「自动化之后还需要可观测性」这个判断上。如果你已经会用 Deployment 但一直不敢把数据库搬上 Kubernetes，这篇能帮你建立 Operator 的心智模型；如果你已经在用 Operator，值得留意最后一节对「自动化 ≠ 有保障」的提醒。

---

> 本文为会员投稿，作者 Keval Bhogayata，来自 [Middleware](https://middleware.io)，原文发表于 [Middleware 博客](https://middleware.io/blog/kubernetes-operator/)。

如果你曾被 Kubernetes 里的数据库扩容或升级自动化折磨过，Operator 能帮你省下时间和精力。管理数据库、消息队列、[分布式系统](https://middleware.io/blog/what-is-distributed-tracing/)这类复杂的 Kubernetes 应用确实很难。Kubernetes 把简单负载处理得很好，但大型应用在故障转移、扩容、备份和自动更新上就吃力了。而这些动作往往需要运维专家的经验。

如果你刚接触容器编排，不妨先从理解 [Kubernetes 与 Docker 的区别](https://middleware.io/blog/kubernetes-vs-docker/)开始。

这时你就需要 Kubernetes Operator 了，本文要讲的就是它：Operator 是什么、怎么工作、为什么你需要它。

我们开始吧。

## 什么是 Kubernetes Operator？

Operator 是帮你管理 Kubernetes 中复杂或有状态应用的额外工具。它是 **Controller** 与 **Custom Resource Definition（CRD）** 的组合。

Controller 是「如何部署、配置、扩缩容、自愈和更新资源」的规则。CRD 让你能给 Kubernetes 增加一种新的对象类型，并描述你想管理的对象长什么样；之后你再创建一个 **Custom Resource（CR）**，也就是这个对象类型的一个实例。

Operator 的首要目的是简化复杂 Kubernetes 应用的管理，让升级、故障转移管理、备份、扩缩容这些事情可以自动完成。

下图是 Operator 与集群各部分的连接关系：

{{< figure src="/images/posts/cncf/1322-automating-stateful-apps-with-kubernetes-operators/01-operator-arch.svg"
    caption="Operator 的工作闭环：CR 被写入 apiserver 后，Operator 通过 watch 拿到期望状态，再对照集群里的实际对象做修正，修正不完就再读一遍。" >}}

### 传统 Kubernetes Controller 与 Operator 的区别

下表拆解 Kubernetes Controller 与 Operator 的差异：

| 维度 | Kubernetes Controller | Operator |
|------|----------------------|----------|
| 管什么 | 内建资源，如 Pod、Deployment、Service | 用专门的领域知识去管理和自动化复杂应用 |
| 范围 | 处理 Kubernetes 的通用任务，不包含任何应用专属知识 | 用应用专属知识管理和自动化复杂应用 |
| 例子 | ReplicaSet Controller：保证指定数量的同构 Pod 一直在运行 | MySQL Operator：它知道如何在 Kubernetes 里跑 MySQL |
| 扩展性 | 局限于内建资源（如 Pod） | 能处理应用级扩缩容（如数据库分片） |
| 错误处理 | 对内建资源做基础重试 | 应用级恢复（如 MySQL 故障转移） |

## Kubernetes Operator 如何工作

假设你的应用已经就绪，Kubernetes 基础环境可用，Deployment 也能正常跑。没有 Operator 时，安装和管理应用得你自己手动来；有了 Operator，这些过程可以自动执行。具体是这样：

### 1. 建立一个 Custom Resource

Custom Resource（CR）是你创建的对象，用来控制应用的某个特定方面。创建 CR 之前必须先声明 CRD——CRD 告诉 Kubernetes 你要创建的这种新对象类型是什么。

下面这个 CRD 定义了一个名为「MyApp」的 CR：

```yaml
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: myapps.example.com
spec:
  group: example.com
  versions:
    - name: v1
      served: true
      storage: true
      schema:
        openAPIV3Schema:
          type: object
          properties:
            spec:
              type: object
              properties:
                size:
                  type: integer
                version:
                  type: string
  scope: Namespaced
  names:
    plural: myapps
    singular: myapp
    kind: MyApp
```

这个 CRD 定义了一个名为「MyApp」的自定义资源。它的 `spec` 下有两个主要字段：`size` 和 `version`。

CRD 应用到集群之后，你就可以创建「MyApp」的实例来表达应用配置了：

```yaml
apiVersion: example.com/v1
kind: MyApp
metadata:
  name: example-app
spec:
  size: 3
  version: "1.0.0"
```

这个 CR 声明：你要 3 个副本的 `example-app`（MyApp 的一个实例）以 `1.0.0` 版本运行。接下来 Operator 会 watch 这个资源，确保你的应用与声明一致。

### 2. 把 Operator 部署进 Kubernetes 集群

定义完 CR 之后，下一步是部署 Operator 本身。它会监视 CR 的变化，并确保集群状态与你的声明一致。

通常你会用一组 Kubernetes 配置文件（YAML）让集群把 Operator 作为 Pod 跑起来，其中还包括权限配置，使 Operator 能 watch 和管理资源。

例如：

```bash
kubectl apply -f operator-deployment.yaml
```

### 3. Operator 持续监视 CR

部署之后，Operator 会不断监视它所管理的 CR 的变化。监视通过 Kubernetes API 完成，关注的是这些 CR 的创建、更新和删除事件。

Operator 盯的是实时变化，这样一旦有事情发生就能立刻反应。用 Kubernetes 客户端，你可以这样对一个 CR 建立 watch：

```javascript
const k8s = require('@kubernetes/client-node');

async function watchCustomResources() {
  const kc = new k8s.KubeConfig();
  kc.loadFromDefault();

  const watch = new k8s.Watch(kc);

  const group = 'example.com';
  const version = 'v1';
  const plural = 'myapps';
  const namespace = 'default';

  watch.watch(
    `/apis/${group}/${version}/namespaces/${namespace}/${plural}`,
    {},
    (type, apiObj) => {
      console.log(`Event: ${type}`, apiObj);
      // 在这里处理 add、update、delete 事件
    },
    (err) => {
      console.error('Watch ended with error:', err);
    }
  );
}

watchCustomResources();
```

这段代码监视指定 namespace 里的「MyApp」CR。当你新增、修改或删除一个 CR 时，Operator 会收到带详情的事件，于是它能快速反应，让应用状态保持在声明配置上。

### 4. 调谐循环：Operator 对比期望状态与实际状态

调谐循环（reconciliation loop）是 Operator 的核心思想。它通过「失败就重跑整个流程」的方式，保证应用的实际状态与你定义在 Custom Resource 里的期望状态一致。

下图是这个循环的四个动作：

{{< figure src="/images/posts/cncf/1322-automating-stateful-apps-with-kubernetes-operators/02-reconcile-loop.svg"
    caption="调谐循环：watch 事件只是触发器，真正让状态收敛的是「比对 → 修复 → 重新入队」这个永不终止的循环。" >}}

它的工作方式：

- Operator 读取 CR 的期望状态。
- 然后检查集群的实际状态。
- 如果两者不一致，就动手修正。
- 这个过程持续重复。

这套调谐逻辑可以由前面建立的 watch 事件触发：

```javascript
async function reconcile(customResource) {
  const desiredSize = customResource.spec.size;
  // 获取实际状态
  const actualSize = await getActualReplicasCount();

  if (actualSize !== desiredSize) {
    console.log(`Reconciling: actual size ${actualSize}, desired size ${desiredSize}`);
    // 更新实际状态
    await scaleApplication(desiredSize);
  } else {
    console.log('Actual state matches desired state, no action needed.');
  }
}
```

调谐函数保证你的应用按预期工作。

### 5. 错误处理

无论如何，用 Operator 时你总会遇到问题。问题出现时，Operator 不会就此停下——它会一直重试，直到拿到正确结果。

例如，可以了解如何诊断和修复 [Kubernetes 中的 Exit Code 137](https://middleware.io/blog/exit-code-137-in-kubernetes-causes-diagnosis-fixes/)，这是 Pod 被 OOMKilled 时的常见错误。

思路是这样：

- Operator 试图让实际状态等于期望状态
- 失败就记录错误日志
- 一段时间后调谐循环再次运行
- Operator 继续重试，直到成功

> 💡 **译注**：为什么调谐循环非要「无限重试」而不是「失败一次就报警」？因为分布式系统的实际状态本身就在漂移——Pod 会被驱逐、节点会下线、有人手动改了副本数。把「对齐」定义成持续进行的动作，而不是一次事务，才是 Operator 与「写个脚本 apply 一下」的根本差异：前者可以在任意时刻从任意脏状态收敛回来，后者只在你按下回车的那一刻正确。

## Kubernetes Operator 的用例

Operator 在复杂或有状态应用的场景里最有价值。下面是一些 Operator 提供实际价值的具体场景，以及 Middleware 如何帮团队从中获得更多可见性：

### 处理有状态应用

数据库这类有状态负载难管，因为数据恢复至关重要。Operator 能在容器或 Pod 停止时依然把这些负载管好：自动备份、恢复、扩缩容和升级。Postgres Operator 和 MySQL Operator 是很好的例子。

Postgres Operator 让你可以自动化 PostgreSQL 集群的备份、故障转移与扩缩容。Operator 会自动配置副本或从快照恢复，而不是让 SRE 手动去做。

### 消息系统

Kafka 这类消息平台需要精细调优与扩缩容，在高流量负载下尤其如此。Strimzi Kafka Operator 把这件事简化了：它负责供给 broker、处理配置、管理用户。这免去了 [DevOps](https://middleware.io/blog/what-is-devops/) 团队手动扩缩容和重启的压力。

### 监控与日志栈

[Prometheus](https://middleware.io/blog/what-is-prometheus/) 或 ELK 这类监控与[日志](https://middleware.io/blog/what-is-log-monitoring/)工具必须始终可用且可扩展，才能有效采集数据。Prometheus Operator 自动化升级、扩缩容与配置管理，确保监控管道稳定运行、无需人工介入。

### 自动化基础设施

Operator 并不局限于应用，它也能自动化重复性的基础设施任务，比如供给存储、配置网络策略、管理证书。这有助于保证一致性与安全性，同时降低手工流程带来的出错风险。

同样，Middleware 会把这些「看不见的任务」呈现出来，让 SRE 能审计变更、跟踪自动化工作流，并在基础设施不符合预期状态时[设置告警](https://docs.middleware.io/workflow/alerting/setup-alert)。

### 我们为什么需要 Operator？

在管理简单应用时，Kubernetes 控制器基本够用。但面对复杂或有状态应用，它们有局限。这些原生控制器无法自动化应用专属的操作与工作流，使得数据库供给、升级、故障转移这类任务难以可靠完成。

没有 Operator 时，手动做数据库恢复可能导致数小时的[停机](https://middleware.io/blog/observability-in-action-reducing-downtime-with-middleware/)。Kubernetes Operator 把这些任务自动化，而 Middleware 的实时告警则确保你尽早发现问题。

### 没有 Operator 会遇到的挑战

没有 Operator，你会面临这些困难：

- **手动建库与恢复**：数据库要自己创建、自己修，耗时且容易出错。
- **升级很痛苦**：更新应用需要很多步骤，还要卡准时间窗口，避免搞坏东西。
- **没有应用专属知识**：内建控制器不知道你应用独有的规则，所以无法完全自动化。

*可以再看看团队在没有自动化时会遇到的[常见 Kubernetes 挑战与解决方案](https://middleware.io/blog/kubernetes-challenges-and-solutions/)。*

## Kubernetes Operator 的收益

使用 Operator 有这些好处：

- **自动化应用生命周期**：Operator 把安装、备份、升级、故障转移这些关键操作按应用的具体需求量身自动化。
- **规模化地强制一致性**：Operator 确保期望状态在多个实例或多个集群之间被一致地维持，简化大规模管理。
- **降低人为错误**：Operator 把专家的运维知识固化下来，减少人工介入与人为失误。
- **缩短故障转移停机**：Operator 可以自动恢复有状态应用，从而减少故障转移造成的停机，提高可用性与可靠性。

*Operator 负责自动化管理，但可见性才是关键。可以看看这些[主流 Kubernetes 监控工具](https://middleware.io/blog/kubernetes-monitoring/tools/)，它们能帮你跟踪应用性能、尽早发现问题，并让集群保持稳定。*

## 结论

Operator 是 Kubernetes 的一个强力补充，因为它让有状态与复杂任务——也就是内建控制器明显吃力的那部分——变得容易处理。但 Operator 只是让 Kubernetes 内部的工作变简单了，团队仍然需要一种方式来监控并确认应用正在按预期运行。

通过指标、日志和追踪实现的可观测性，成了「自动化」与「保障」之间的桥梁。把健壮的监控与告警和 Operator 结合起来，团队就能快速发现异常、验证期望状态、确认自愈机制确实在按设计工作。归根到底，Operator 简化的是「怎么跑」应用，而可观测性给出的是对「为什么」和「什么时候」的信心——两者合起来，Kubernetes 才真正成为一个有韧性的平台。

---

## 总结

- **定义**：Operator = CRD（扩展对象类型）+ Controller（把运维知识写成循环），不是一个新的调度器。
- **五步落地**：写 CRD / CR → 部署 Operator 与 RBAC → watch CR → 跑调谐循环 → 出错重试直到收敛。
- **边界**：内建控制器保证通用不变量（副本数、调度），Operator 才保证应用不变量（主从切换、分片、备份一致性）。
- **典型场景**：Postgres / MySQL（备份与故障转移）、Strimzi Kafka（broker 与用户）、Prometheus Operator（监控栈自管理）、以及存储/网络/证书这类基础设施任务。
- **容易忽略的一层**：Operator 把「修复动作」自动化了，但「修复有没有成功」必须靠可观测性来验证；没有退出码、日志和追踪，自愈可能变成反复自欺。
- 一句话：Operator 把 SRE 的判断力编码成循环，但要让它可信，你还得能看见它在做什么。
