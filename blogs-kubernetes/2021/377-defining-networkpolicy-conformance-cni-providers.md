# 为容器网络接口（CNI）提供方定义 NetworkPolicy 一致性

> 原文标题：Defining Network Policy Conformance for Container Network Interface (CNI) providers
> 原文链接：https://kubernetes.io/blog/2021/04/20/defining-networkpolicy-conformance-cni-providers/
> 发布日期：2021-04-20
> 原文作者：Matt Fenwick（Synopsys）、Jay Vyas（VMware）、Ricardo Katz、Amim Knabben（Loadsmart）、Douglas Schilling Landgraf（Red Hat）、Christopher Tomkins（Tigera）

---

## 核心要点

- SIG Network 在 2020 年 4 月成立了 NetworkPolicy 子项目，起因是「node local」策略的一次讨论：不同 CNI 对同一份 NetworkPolicy 的实现差异已经大到影响可移植性。
- Kubernetes e2e 框架新增了 NetworkPolicy 连通性矩阵输出，用 9 个 Pod（3 命名空间 × 3 Pod）的 81 个数据点（9×9）把策略效果变成一张 `.` / `X` 表，一眼看出哪个命名空间被整体阻断。
- 这套工具第一次立功就是定位到 OVN Kubernetes 的 egress 策略处理 bug：某些策略造成状态残留，即使删掉所有策略，流量仍被错误阻断（已修复）。
- Cyclonus 在此之上做模糊测试，单次运行覆盖 112 个用例（ingress 51、egress 51、port 56、protocol 42、named-port 24 等），能发现各家 CNI 在 IPBlock、命名端口、SCTP 上的语义分歧。
- 测试结果显示 Antrea 与 Calico 已支持 Cyclonus 的全部场景（仅有少量小修），Cilium 在除 Pod CIDR 策略等已知未完全支持的特性外也符合大多数策略。
- 1.21 给 NetworkPolicy 补了两项能力：端口**范围**（port range）与「用名字引用命名空间」——后者靠给所有命名空间自动打上 `kubernetes.io/metadata.name` 标签实现，API 本身没有改动。

## 导读

NetworkPolicy 是 Kubernetes 里最容易「配置看起来对、实际不生效」的一块：API 只定义了语义，实现留给各家 CNI，而各家在封装模式、底层技术栈、支持的策略子集上都不一样。这篇文章讲的是社区怎么把「一致性」从口号变成可执行的东西——先把 e2e 连通性测试的输出改造成人能看懂的矩阵，再往上长出一个能穷举策略组合的模糊测试器 Cyclonus。读完之后你会知道该用哪个工具验证自己集群的 NetworkPolicy，也会明白为什么这个子项目最缺的不是代码而是长期维护者。

---

特别感谢 Google 的 Tim Hockin 和 Bowie Du，Red Hat 的 Dan Winship 和 Antonio Ojea，Tigera 的 Casey Davenport 和 Shaun Crampton，以及 VMware 的 Abhishek Raut 和 Antonin Bas，感谢他们对这项工作的支持，并长期与我们一起解决各种容器网络接口（CNI）中的问题。

2020 年 4 月一场围绕「节点本地」（node local）NetworkPolicy 的简短讨论，促成了 SIG Network 下 NetworkPolicy 子项目的诞生。当时已经很清楚：作为一个社区，我们需要一套牢靠的方案来说明如何在 Kubernetes 上做 Pod 网络安全，而这套方案需要一个社区来支撑，才能让企业级安全模式在 K8s 里真正形成文化层面的采纳。

本文会讨论：

- 我们为什么要为 [NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/) 建立子项目
- 我们如何改造 Kubernetes e2e 框架，让它的输出能「可视化」你的 CNI 提供方的 NetworkPolicy 实现
- 我们围绕这些原则构建的全面 NetworkPolicy 一致性验证器 *Cyclonus* 的初步结果
- 子项目贡献者对 NetworkPolicy 用户体验所做的改进

## 我们为什么要为 NetworkPolicy 建立子项目

到 2020 年 4 月，情况已经很明显：大量 CNI 正在涌现，而许多厂商对这些 CNI 的实现方式存在细微差异。用户开始对「不同场景下该怎么写策略」感到困惑，也在要求新特性。显然，我们需要开始统一大家对 Kubernetes 中 NetworkPolicy 的思考方式，以避免 API 碎片化和不必要的复杂性。

例如：

- 为了适配用户环境，Calico 作为 CNI 提供方可以运行在 IPIP 或 VXLAN 模式下，也可以不带封装开销。Antrea 和 Cilium 这类 CNI 也提供类似的配置选项。
- 一些 CNI 插件用 iptables 实现 NetworkPolicy，也有其他选项；而另一些 CNI 使用完全不同的技术栈（例如 Antrea 项目使用 Open vSwitch 规则）。
- 一些 CNI 插件只实现 Kubernetes NetworkPolicy API 的一个子集，另一些则实现了超集。例如某些插件不支持以命名端口（named port）为目标；另一些在特定 IP 地址类型下不工作；相似策略类型之间的语义也存在分歧。
- 一些 CNI 插件要与其他 CNI 插件组合才能实现 NetworkPolicy（canal），一些 CNI 可能混用多种实现（multus），还有一些云把路由与 NetworkPolicy 实现分开做。

尽管这种复杂性在某种程度上是支撑不同环境所必需的，但最终用户发现自己必须走一个多步骤的流程才能用 NetworkPolicy 保护应用：

- 确认他们的网络插件支持 NetworkPolicy（有些并不支持，例如 Flannel）
- 确认集群的网络插件支持他们关心的具体 NetworkPolicy 特性（还是命名端口或端口范围的例子）
- 确认应用的 NetworkPolicy 定义确实达到了预期效果
- 弄清某家厂商策略实现的细节，并检查该实现是否存在与 CNI 无关的等价实现（对用户来说有时候这样已经够用）

上游 Kubernetes 的 NetworkPolicy 项目旨在提供一个社区，让人们可以了解并贡献于 Kubernetes NetworkPolicy API 及其周边生态。

## 第一步：一个人人都能上手看懂的 NetworkPolicy 验证框架

Kubernetes 的端到端测试套件里一直有 NetworkPolicy 测试，但这些测试没有跑在 CI 里，而且它们的实现方式并不能提供关于「策略在集群里如何生效」的整体、易读的信息。原因是原始测试没有提供任何形式的集群连通性可视化汇总。于是我们最初的目标，是让 e2e 测试（管理员和用户常用它来诊断集群一致性）变得容易解读，从而让「确认 CNI 是否支持 NetworkPolicy」这件事变简单。

为了解决「确认 CNI 支持用户最关心的基础策略特性」这个问题，我们在 Kubernetes e2e 框架里构建了一个新的 NetworkPolicy 验证工具，它允许对策略及其在一组标准 Pod 上的效果做可视化检查。举个例，看下面这段测试输出。我们在 [OVN Kubernetes](https://github.com/ovn-org/ovn-kubernetes/issues/1782) 里发现了一个 bug（现已修复）。有了这个工具，这个 bug 变得非常容易刻画：某些策略造成了一次状态修改，而这次修改后来导致流量被错误阻断，即使集群里所有 NetworkPolicy 都已被删除。

这是该测试所用的 NetworkPolicy：

```
metadata:
  creationTimestamp: null
  name: allow-ingress-port-80
spec:
  ingress:
  - ports:
    - port: serve-80-tcp
  podSelector: {}
```

下面是预期的连通性结果。测试环境是 9 个 Pod（3 个命名空间：x、y、z；每个命名空间 3 个 Pod：a、b、c）；每个 Pod 在同一端口和协议上运行一个服务，在没有网络策略的情况下可以通过 HTTP 调用访问到。连通性通过 [agnhost](https://github.com/kubernetes/kubernetes/tree/master/test/images/agnhost) 网络工具来验证：它向其他 Pod 应当提供服务的端口和协议发起 HTTP 调用。一个测试场景会先做一次连通性检查，确认每个 Pod 都能访问其他每个 Pod，共 81（= 9 x 9）个数据点。这是「对照组」。然后根据场景施加扰动：创建、更新、删除策略；给 Pod 和命名空间添加、移除标签，等等。每次变更之后重新采集连通性矩阵，并与预期连通性对比。

这些结果用一张简单的矩阵直观展示连通性。最左一列是「源」Pod，也就是发起请求的 Pod；最上一行是「目标」Pod，也就是接收请求的 Pod。`.` 表示连接被允许；`X` 表示连接被阻断。例如：

```
Nov  4 16:58:43.449: INFO: expected:

-   x/a x/b x/c y/a y/b y/c z/a z/b z/c
x/a .   .   .   .   .   .   .   .   .
x/b .   .   .   .   .   .   .   .   .
x/c .   .   .   .   .   .   .   .   .
y/a .   .   .   .   .   .   .   .   .
y/b .   .   .   .   .   .   .   .   .
y/c .   .   .   .   .   .   .   .   .
z/a .   .   .   .   .   .   .   .   .
z/b .   .   .   .   .   .   .   .   .
z/c .   .   .   .   .   .   .   .   .
```

下面是在 OVN Kubernetes 那个 bug 情况下观测到的连通性结果。注意最上面三行表明：来自命名空间 x 的所有请求，无论 Pod 和目标是什么，都被阻断了。由于实验结果与预期不符，测试会报失败。注意这个具体的失败模式如何清晰地揭示了问题的性质——既然来自某个特定命名空间的所有请求都失败，我们就有了一条明确的调查线索。

```
Nov  4 16:58:43.449: INFO: observed:

-   x/a x/b x/c y/a y/b y/c z/a z/b z/c
x/a X   X   X   X   X   X   X   X   X
x/b X   X   X   X   X   X   X   X   X
x/c X   X   X   X   X   X   X   X   X
y/a .   .   .   .   .   .   .   .   .
y/b .   .   .   .   .   .   .   .   .
y/c .   .   .   .   .   .   .   .   .
z/a .   .   .   .   .   .   .   .   .
z/b .   .   .   .   .   .   .   .   .
z/c .   .   .   .   .   .   .   .   .
```

这是 NetworkPolicy 小组最早的战果之一：我们得以定位并与 OVN Kubernetes 团队合作，修掉了一个 egress 策略处理中的 bug。

然而，尽管这个工具让大约 30 个常见场景的验证变得简单，它并不验证**所有** NetworkPolicy 场景——因为人们可能创造出的排列组合数量极其庞大（严格说，考虑到命名空间、Pod、端口、协议的组合是无穷的，这个数字可以说是无限的）。

这些测试到位之后，我们与上游 SIG Network 和 SIG Testing 社区合作（感谢 Antonio Ojea 和 Ben Elder），在 testgrid 上落地了一个 Network Policy 任务。这个任务持续针对 [GCE 上以 Calico 作为 Network Policy 提供方](https://testgrid.k8s.io/sig-network-gce#presubmit-network-policies,%20google-gce)的环境运行整批 Network Policy 测试。

作为子项目，我们的部分职责就是确保这些测试出问题时，我们能有效地帮助分诊。

下图是这套验证回路：

![先跑一次全通的控制组拿到 81 个基线数据点，再施加策略 / 标签扰动并重采矩阵，最后与预期比对：差异模式本身就是 bug 的定位线索。](/images/posts/kubernetes/377-defining-networkpolicy-conformance-cni-providers/01-conformance-loop.svg)

## Cyclonus：迈向 NetworkPolicy 一致性的下一步

就在我们快要完成验证工作时，社区普遍反映：我们需要解决「测试所有可能的 NetworkPolicy 实现」这个整体问题。例如 Dan Winship 最近写了一份 KEP，为 NetworkPolicy 引入微版本化（micro versioning）的概念，以便[在 API 层面描述这件事](https://github.com/kubernetes/enhancements/pull/2137/files)。

面对这种越来越明显的、全面评估所有厂商 NetworkPolicy 实现的需求，Matt Fenwick 决定再次演进我们的 NetworkPolicy 验证方式，于是创造了 Cyclonus。

Cyclonus 是一个全面的 NetworkPolicy 模糊测试工具，它通过定义与端到端测试中类似的真值表/策略组合，针对数百种不同的 NetworkPolicy 场景验证某个 CNI 提供方，同时提供策略「类别」的层级化表示。到目前为止我们测试过的几乎每个 CNI 里都发现了有趣的细节和问题，有些修复还回馈给了上游。

要执行一次 Cyclonus 验证，你需要创建一个类似下面的 Job 清单：

```
apiVersion: batch/v1
kind: Job
metadata:
  name: cyclonus
spec:
  template:
    spec:
      restartPolicy: Never
      containers:
        - command:
            - ./cyclonus
            - generate
            - --perturbation-wait-seconds=15
            - --server-protocol=tcp,udp
          name: cyclonus
          imagePullPolicy: IfNotPresent
          image: mfenwick100/cyclonus:latest
      serviceAccount: cyclonus
```

Cyclonus 会输出一份它将要运行的所有测试用例的报告：

```
test cases to run by tag:
- target: 6
- peer-ipblock: 4
- udp: 16
- delete-pod: 1
- conflict: 16
- multi-port/protocol: 14
- ingress: 51
- all-pods: 14
- egress: 51
- all-namespaces: 10
- sctp: 10
- port: 56
- miscellaneous: 22
- direction: 100
- multi-peer: 0
- any-port-protocol: 2
- set-namespace-labels: 1
- upstream-e2e: 0
- allow-all: 6
- namespaces-by-label: 6
- deny-all: 10
- pathological: 6
- action: 6
- rule: 30
- policy-namespace: 4
- example: 0
- tcp: 16
- target-namespace: 3
- named-port: 24
- update-policy: 1
- any-peer: 2
- target-pod-selector: 3
- IP-block-with-except: 2
- pods-by-label: 6
- numbered-port: 28
- protocol: 42
- peer-pods: 20
- create-policy: 2
- policy-stack: 0
- any-port: 14
- delete-namespace: 1
- delete-policy: 1
- create-pod: 1
- IP-block-no-except: 2
- create-namespace: 1
- set-pod-labels: 1
testing 112 cases
```

注意，Cyclonus 按所创建策略的类型给测试打标签，因为策略本身是自动生成的，没有可供识别的有意义名字。

对每个测试，Cyclonus 都会输出一张真值表，仍然与 e2e 测试类似，同时给出被验证的策略：

```
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  creationTimestamp: null
  name: base
  namespace: x
spec:
  egress:
  - ports:
    - port: 81
    to:
    - namespaceSelector:
        matchExpressions:
        - key: ns
          operator: In
          values:
          - "y"
          - z
      podSelector:
        matchExpressions:
        - key: pod
          operator: In
          values:
          - a
          - b
  - ports:
    - port: 53
      protocol: UDP
  ingress:
  - from:
    - namespaceSelector:
        matchExpressions:
        - key: ns
          operator: In
          values:
          - x
          - "y"
      podSelector:
        matchExpressions:
        - key: pod
          operator: In
          values:
          - b
          - c
    ports:
    - port: 80
      protocol: TCP
  podSelector:
    matchLabels:
      pod: a
  policyTypes:
  - Ingress
  - Egress

0 wrong, 0 ignored, 81 correct
+--------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
| TCP/80 | X/A | X/B | X/C | Y/A | Y/B | Y/C | Z/A | Z/B | Z/C |
| TCP/81 |     |     |     |     |     |     |     |     |     |
| UDP/80 |     |     |     |     |     |     |     |     |     |
| UDP/81 |     |     |     |     |     |     |     |     |     |
+--------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
| x/a    | X   | X   | X   | X   | X   | X   | X   | X   | X   |
|        | X   | X   | X   | .   | .   | X   | .   | .   | X   |
|        | X   | X   | X   | X   | X   | X   | X   | X   | X   |
|        | X   | X   | X   | X   | X   | X   | X   | X   | X   |
+--------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
| x/b    | .   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
+--------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
| x/c    | .   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
+--------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
| y/a    | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
+--------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
| y/b    | .   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
+--------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
| y/c    | .   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
+--------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
| z/a    | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
+--------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
| z/b    | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
+--------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
| z/c    | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
|        | X   | .   | .   | .   | .   | .   | .   | .   | .   |
+--------+-----+-----+-----+-----+-----+-----+-----+-----+-----+
```

Cyclonus 与 e2e 测试用同一套策略来验证 NetworkPolicy——通过 TCP 或 UDP 探测 Pod，对支持的 CNI（如 Calico）也提供 SCTP 支持。

> 💡 **译注**：为什么矩阵比「PASS/FAIL」有用？因为单个失败只告诉你「有东西不对」，而 9×9 的差异模式告诉你「哪一类维度不对」。上例里三整行全 `X`，立刻把嫌疑范围从「某个 Pod 的配置」收窄到「整个命名空间维度的策略求值」——这正是 e2e 输出被设计成矩阵、而不是断言的深层原因。

下面是几个我们用 Cyclonus 帮助改进 CNI 实现的例子：

- [Antrea: NetworkPolicy: unable to allow ingress by CIDR](https://github.com/vmware-tanzu/antrea/issues/1764)
- [Calico: default missing protocol to TCP; don't let single port overwrite all ports](https://github.com/projectcalico/libcalico-go/pull/1373)
- [Cilium: Egress Network Policy allows traffic that should be denied](https://github.com/cilium/cilium/issues/14678)

好消息是，Antrea 和 Calico 已经合并了所有已发现问题的修复，其他 CNI 提供方也在 SIG Network 与 NetworkPolicy 子项目的支持下推进中。

你有兴趣验证自己集群上的 NetworkPolicy 功能吗？（如果你在意安全，或者提供多租户 SaaS，你应当有兴趣。）如果有，你可以运行上游端到端测试，或者 Cyclonus，或者两者都跑。

- 如果你刚接触 NetworkPolicy，只想用便于快速诊断的方式验证大多数 CNI 都应正确实现的「常见」场景，那你只跑 e2e 测试更合适。
- 如果你对自家 CNI 提供方的 NetworkPolicy 实现非常好奇并想验证它，用 Cyclonus。
- 如果你想测试**数百**条策略、全面评估 CNI 插件的功能、深度发掘潜在的安全漏洞，用 Cyclonus，并考虑同时运行端到端集群测试。
- 如果你想参与上游 NetworkPolicy 的工作，用 Cyclonus，并至少读一遍哪些 e2e 测试是相关的提纲。

## 从哪儿开始做 NetworkPolicy 测试？

- Cyclonus 在集群上很容易运行，看 [GitHub 上的说明](https://github.com/mattfenwick/cyclonus#run-as-a-kubernetes-job)，判断**你的**特定 CNI 配置是否完全符合数百种不同的 Kubernetes Network Policy API 构造。
- 另一种选择是用 [sonobuoy](https://github.com/vmware-tanzu/sonobuoy) 这类工具，加上 `--ginkgo.focus=NetworkPolicy` 参数来运行 Kubernetes 中已有的 E2E 测试。注意要使用 1.21 或更高版本的 K8s conformance 镜像（例如通过 `--kube-conformance-image-version v1.21.0` 参数），因为更旧的镜像里没有**新的** Network Policy 测试。

## NetworkPolicy API 与用户体验的改进

除了把实现了 NetworkPolicy 的 CNI 插件的一致性验证方案理清，子项目贡献者还花了一些时间，为几个常见需求改进 Kubernetes NetworkPolicy API。经过数月讨论，我们最终确定了几处核心改进方向：

- 端口范围策略：我们现在允许为策略指定一个**范围**的端口。这让对 FTP 或虚拟化等场景感兴趣的用户可以启用更高级的策略。NetworkPolicy 的端口范围选项将在 Kubernetes 1.21 中可用。详情见[以端口范围为目标](https://kubernetes.io/docs/concepts/services-networking/network-policies/#targeting-a-range-of-ports)。
- 用名字引用命名空间的策略：从 Kubernetes 1.21 起，用户在构造 Network Policy 对象时可以用名字作为命名空间的目标。这是与 API Machinery 侧的 Jordan Liggitt 和 Tim Hockin 合作完成的。这个改动让我们在不真正改动 API 的前提下改善了 Network Policy 的用户体验！更多细节可阅读 Namespace 页面中的[自动打标签](https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/#automatic-labelling)。简而言之，对于 Kubernetes 1.21 及之后版本，**所有命名空间**默认都会带上下面这个标签：

  ```
  kubernetes.io/metadata.name: <name-of-namespace>
  ```

这意味着你可以针对这个命名空间写命名空间策略，即使你无权编辑它的标签。例如，下面这条策略会「直接生效」，不需要执行 `kubectl edit namespace` 之类的命令。事实上，即便你完全无法编辑或查看这个命名空间的数据，它也能工作——这就是 API server 默认值填充的魔力。

```
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: test-network-policy
  namespace: default
spec:
  podSelector:
    matchLabels:
      role: db
  policyTypes:
  - Ingress
  # Allow inbound traffic to Pods labelled role=db, in the namespace 'default'
  # provided that the source is a Pod in the namespace 'my-namespace'
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: my-namespace
```

> 💡 **译注**：为什么要绕一圈用「自动打标签」而不是给 API 加一个 `namespaceName` 字段？因为 NetworkPolicy 的选人逻辑（selector）在语义上必须是统一的：一旦引入「按名字选」和「按标签选」两套机制，list/watch 的缓存、策略求值、RBAC 的可见性模型都要分叉。把名字降格成标签，等于用已有机制表达新语义——代价是所有命名空间都被写入一个额外标签，收益是 API 与所有 CNI 实现零改动。

## 结果

在我们的测试中发现：

- Antrea 和 Calico 已经达到支持 Cyclonus 全部场景的程度，仅有少数极小的调整由我们提交。
- Cilium 也符合大多数策略，例外是一些已知未完全支持的特性（例如与 Cilium 处理 Pod CIDR 策略方式相关的部分）。

如果你是 CNI 提供方，并且有兴趣帮我们更好地整理大规模网络策略测试，请联系我们！我们正在[这里](https://raw.githubusercontent.com/K8sbykeshed/cyclonus-artifacts/)持续整理 Cyclonus 的 NetworkPolicy 一致性结果，但我们没有能力独自维护 NetworkPolicy 测试数据里的所有细节。目前我们用 GitHub Actions 和 Kind 在 CI 中测试。

## 未来

我们还在为 NetworkPolicy 的未来做一些改进，包括：

- 全限定域名策略：Google Cloud 团队做了一个 [FQDN 策略](https://github.com/GoogleCloudPlatform/gke-fqdnnetworkpolicies-golang)的原型（我们对此非常兴奋）。这个工具用 Network Policy API 对 L7 URL 施加策略：解析出它们的 IP，并在请求发生时主动阻断。
- 集群管理级策略：我们正在努力为未来实现**管理级**或**集群范围**的 Network Policy。这些方案正迭代地提交给 NetworkPolicy 子项目。可以在这里了解它们：[Cluster Scoped Network Policy](https://docs.google.com/presentation/d/1Jk86jtS3TcGAugVSM_I4Yds5ukXFJ4F1ZCvxN5v2BaY/)。

Network Policy 子项目每周一美国东部时间下午 4 点开会。详情见 [SIG Network 社区仓库](https://github.com/kubernetes/community/tree/master/sig-network)。我们很乐意和你一起待着、一起写点东西，并尽可能帮助你在自己的集群上采纳 K8s Network Policy。

### 关于用户反馈的一点说明

我们从用户那里收到了很多关于 Network Policy 的想法和反馈。很多人对 Network Policy 有很有意思的设想，但我们发现，作为子项目，真正有兴趣把这些设想完整实现出来的人非常少。

几乎每一处对 NetworkPolicy API 的改动都包含数周乃至数月的讨论，以覆盖不同场景并确保不会引入 CVE。因此，对我们来说，长期的所有权是随时间推移改进 NetworkPolicy 用户体验的最大障碍。

- 我们[在这里](https://github.com/jayunit100/network-policy-subproject/blob/master/history.md)记录了很多 Network Policy 对话的历史。
- 我们还[在这里](https://github.com/jayunit100/network-policy-subproject/blob/master/p0_user_stories.md)对用户做过一次调查，了解他们希望在 Network Policy API 中看到什么。

我们鼓励任何人给我们反馈，但目前最紧迫的问题是找到**长期的所有者来推动变更**。

这不需要很多技术知识，需要的只是长期投入，帮我们保持组织有序、处理文书工作，并走完 K8s 特性流程的诸多阶段。如果你想帮忙、想参与，请在 SIG Network 邮件列表或 k8s.io Slack 的 SIG Network 频道联系我们！

任何人都可以下水划一桨，让 NetworkPolicy 变得更好！

## 总结

- **一致性问题的根源是语义开放性**：NetworkPolicy API 只定义「应该怎样」，实现留给 CNI；封装模式、底层技术栈、支持子集各不相同，用户因此要跨多道门槛才能确认策略真的生效。
- **先让人看懂，再谈穷举**：e2e 的 81 点连通性矩阵把「PASS/FAIL」换成了「哪一维度错了」，这是后续所有自动化验证的基础。
- **工具会反过来推动修复**：Cyclonus 在几乎每个被测 CNI 里都发现了分歧，Antrea、Calico 的修复已合并——模糊测试的价值不只是打分，而是给厂商一份可复现的缺陷清单。
- **怎么选工具**：只想知道常见场景是否正常，跑 e2e；想深挖自家 CNI 的策略实现或找安全洞，跑 Cyclonus；两者都跑则覆盖最全。
- **1.21 的两个顺手改进**：端口范围策略，以及给所有命名空间自动打上 `kubernetes.io/metadata.name` 标签，让「按名字引用命名空间」在不改 API 的前提下成为可能。
- **瓶颈在人不在代码**：每次 API 改动都要数周讨论与 CVE 审查，子项目最缺的是长期维护者，而不是新想法。
