# GitOps 与变更型策略：两个控制循环的故事

> 原文标题：GitOps and mutating policies: the tale of two loops
> 原文链接：https://www.cncf.io/blog/2024/01/18/gitops-and-mutating-policies-the-tale-of-two-loops/
> 发布日期：2024-01-18

---

## 核心要点

- 会 mutate 或 generate 资源的策略并不违反 GitOps 原则：Kubernetes 本来就不要求把所有生成的资源写进 Git（例如 Pod 就由 Deployment 管理）。
- GitOps 循环与策略循环都是控制循环，只是期望状态的来源不同——前者在 Git，后者是 `ClusterPolicy`。
- 两个循环叠加时，必须用 Server Side Apply（SSA）让控制器与准入 webhook 共享字段所有权，否则 webhook 改过的字段会被控制器判成持续的 diff。
- Flux 默认启用 SSA，无需额外配置；Argo CD 从 2.10 起支持服务端 diff，需要在 Application 上显式加注解。
- 文中给出三个可直接用的 Kyverno 策略：镜像 tag 转 digest、为含 emptyDir 的 Pod 加 `safe-to-evict` 注解、关闭 service account token 自动挂载。
- 三个策略都通过 `exclude` 排除了 `argocd` namespace，避免改写到 GitOps 控制器自身。

## 导读

这篇文章要回答的是一个在 GitOps 落地时反复被提出的质疑：如果策略会在对象落盘前改写它，那 Git 还是「唯一可信源」吗？作者的立场是肯定的，理由也很扎实——Kubernetes 从来就没有要求每个运行时对象都出现在 Git 里，Deployment 管 Pod 就是先例。真正的工程问题是两个循环叠加后的字段争抢，而解法是 Server Side Apply。文章后半段是一份完整可复现的 demo：kind 建集群、装 Kyverno、装三个策略、装 Argo CD 2.10，然后逐项验证改动是否生效。

---

会修改（mutate）或生成（generate）资源的策略，是否违反了 GitOps 原则？

在这篇文章里，我会说明基于策略的资源管理如何与 GitOps 形成互补、它能带来哪些收益，以及如何用 Kyverno 配合 Flux、ArgoCD 这类主流 GitOps 工具来编写 mutate 与 generate 规则。

## Kubernetes 的控制循环

[控制器模式](https://kubernetes.io/docs/concepts/architecture/controller/)是 Kubernetes 的基础概念。控制器由声明式配置驱动，这些配置定义系统的期望状态，控制器运行一个控制循环，把当前状态调谐到与期望状态一致。

Kubernetes 内置了若干控制器，例如 Pod 控制器。Kubernetes 是可扩展的，支持运行在 Kubernetes 内部的自定义控制器。

## GitOps 控制循环

GitOps 模式是控制器模式的另一种形式：期望状态被版本化地存放在 Git 中，GitOps 控制器负责把集群里的资源调谐成与 Git 中声明的资源一致。

控制循环的尺度很重要，循环越紧、越自包含越好。更紧的控制循环更少出错、更高效，涉及的组件也更少。它同时还能带来更高的安全性——当对外部系统的依赖更少时，攻击面也随之缩小。

## 策略控制循环

Kubernetes 提供多种形式的策略，包括 API 资源。像 [Kyverno](https://kyverno.io/) 和 [OPA/Gatekeeper](https://github.com/open-policy-agent/gatekeeper) 这类策略管理方案，使用动态准入控制来拦截 API 请求。

Kubernetes 的策略控制器同样是一种控制循环，只不过期望状态被定义为声明式策略。策略控制器近乎实时地把策略施加到资源配置上。策略可以用于校验并阻断或标记不安全、配置错误的资源；也可以基于可定制的条件去 mutate、generate 和 delete（清理）资源。

下图把两个循环并排放在一起——它们的差别不在「是不是循环」，而在期望状态存放在哪里、在哪个时刻介入：

{{< figure src="/images/posts/cncf/674-gitops-and-mutating-policies-the-tale-of-two-loops/01-two-loops.svg"
    caption="两个控制循环：GitOps 循环以 Git 中的 YAML 为期望状态、作用于整个集群；策略循环以 ClusterPolicy 为期望状态、以准入 webhook 的形式在请求落盘前介入。" >}}

> 💡 **译注**：为什么「循环越紧越好」值得单独强调？GitOps 循环的边界跨了 Git 托管平台、网络、API server 三层，任何一层抖动都会让循环停在中间状态；而策略循环完全发生在 API server 内部，一次请求内就完成判定与改写，不依赖外部系统。这意味着把「镜像 tag 转 digest」「加安全注解」这类确定性变换交给策略，比让 CI 去改 YAML 再推回 Git 更可靠——后者要等一轮 GitOps 调谐才能生效，前者在对象创建的那一刻就已经生效了。

## 在 Git 中维护状态

「我想把集群的所有状态都存进 Git」常常被当作不使用 mutation 或 generation 策略的理由。

GitOps 的目标是让集群状态可以从 Git 完整复现，并只存储「足以完整恢复和追踪状态」的那部分内容。

举个例子：把每个 Pod 的声明都存进 Git 是没有意义的，因为集群里 Pod 的生命周期是由 Deployment 这类 Pod 控制器管理的。因此 Git 里只存 Pod 控制器的声明。

同理，策略也可以存进 Git 并应用到集群。控制器随后 watch 策略状态，动态地强制执行所需策略并管理配置。

## 使用策略的优势

用策略管理配置可以带来诸多好处。例如，策略能简化配置管理流程、落实安全措施、推广最佳实践。除此之外，用策略做配置管理还有下面这些优势：

**1. 即时（Just in Time）的资源管理**：策略可以补上缺失的默认值，为安全、隔离、多租户等诉求生成完整的资源。由于这一切直接发生在集群内部，它对 kubectl 或任何其它 Kubernetes 客户端工具都同样生效。

**2. 更紧的安全控制**：像 Kyverno 这样的策略控制器会注册为动态准入控制器，监控每一个 API 请求。攻击者会直接利用集群内部的安全弱点、绕过 CI/CD 流水线，因此准入控制器是一道必不可少的防线。

**3. 关注点分离**：策略让开发、运维、安全三种角色的关注点得以清晰分开。例如，有些策略可能由安全团队强制要求，而运维团队可能管理另一些策略。策略控制器则统一地把策略应用到所有地方。

## 用 Server Side Apply（SSA）避免同步错误

[Kubernetes Server Side Apply](https://kubernetes.io/docs/reference/using-api/server-side-apply/)（SSA）是一项允许多个控制器协作修改同一个资源的特性。

FluxCD 与 ArgoCD 都能借助 SSA 与策略引擎及其它变更型准入控制器协同变更。

下图展示改写发生在链路中的哪一步——注意 SSA 的字段所有权是让两个循环不互相「打回」的关键：

{{< figure src="/images/posts/cncf/674-gitops-and-mutating-policies-the-tale-of-two-loops/02-admission-path.svg"
    caption="GitOps 控制器把 Git 中的内容 apply 到 API server，Kyverno 作为准入 webhook 在落盘前改写；SSA 记录字段所有权，让 webhook 改过的字段不会被控制器判为漂移。" >}}

## Kyverno 与 Flux

Flux 默认启用 SSA，因此无需任何特殊配置。

Stefan Prodan 的这个 Git 仓库包含一份详细 demo，演示如何用 Kyverno 策略修改 Pod 的 security context：

<https://github.com/stefanprodan/gitops-kyverno>

## Kyverno 与 ArgoCD

ArgoCD 从 2.10 版本开始支持服务端 diff。细节见：

<https://argo-cd.readthedocs.io/en/latest/user-guide/diff-strategies/#server-side-diff>

要启用基于 SSA 的 diff，必须在 Application 上指定一个注解，或通过 `argocd-cmd-params-cm` 配置在全局启用：

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  annotations:
    argocd.argoproj.io/compare-options: ServerSideDiff=true,IncludeMutationWebhook=true 
...
```

## 演示

下面完整演示如何把 ArgoCD 与 Kyverno 结合起来，用策略改写资源配置：

**创建一个 kind 集群**

[安装 kind](https://kind.sigs.k8s.io/) 并创建集群：

```
kind create cluster --name=kyverno-argocd
```

**安装 Kyverno**

```
kubectl create -f https://github.com/kyverno/kyverno/raw/main/config/install-latest-testing.yaml
```

**安装 Kyverno 策略**

这条命令会安装下面介绍的三条 Kyverno 策略：

```
kubectl apply -f https://raw.githubusercontent.com/nirmata/demo-argocd-kyverno/main/config/kyverno-policies.yaml
```

这条策略把所有镜像 tag 替换为 digest，digest 不可变，因而更安全。注意该策略不执行其它形式的镜像校验，例如检查签名或证明：

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
 name: image-digest
 annotations:
   policies.kyverno.io/title: Convert tags to digests
   policies.kyverno.io/category: Supply Chain Security
   policies.kyverno.io/subject: Pod
   policies.kyverno.io/minversion: 1.11.0
   policies.kyverno.io/description: >-
     Image tags are mutable and can be spoofed. This policy resolves
     image tags to digests which are immutable.
spec:
 validationFailureAction: Enforce
 rules:
   - name: replace-tag
     match:
       any:
       - resources:
           kinds:
             - Pod
     exclude:
       all:
       - resources:
           namespaces:
             - argocd     
     verifyImages:
     - imageReferences:
       - "*"
       required: false
       verifyDigest: true
       mutateDigest: true
```

这条策略允许 Kubernetes 集群自动扩缩器驱逐使用了 emptyDir 的 Pod：只要 Pod 含有 emptyDir 卷，就为它加上注解 `cluster-autoscaler.kubernetes.io/safe-to-evict: true`。

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
 name: add-safe-to-evict
 annotations:
   policies.kyverno.io/title: Add Safe To Evict
   policies.kyverno.io/category: Other
   policies.kyverno.io/subject: Pod
   policies.kyverno.io/minversion: 1.6.0
   policies.kyverno.io/description: >-
     The Kubernetes cluster autoscaler does not evict pods that
     use hostPath or emptyDir volumes. To allow eviction of these
     pods the annotation cluster-autoscaler.kubernetes.io/safe-to-evict
     must be set to `true`.    
spec:
 rules:
 - name: annotate-empty-dir
   match:
     any:
     - resources:
         kinds:
         - Pod
   exclude:
     all:
     - resources:
         namespaces:
         - argocd
   mutate:
     patchStrategicMerge:
       metadata:
         annotations:
           +(cluster-autoscaler.kubernetes.io/safe-to-evict): "true"
       spec:         
         volumes:
         - <(emptyDir): {}
```

这条策略关闭 service account token 的自动挂载：

```
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
 name: service-account
 annotations:
   policies.kyverno.io/title: Disable Auto-Mount of Service Accounts
   policies.kyverno.io/category: Other
   policies.kyverno.io/subject: Pod
   policies.kyverno.io/minversion: 1.6.0
   policies.kyverno.io/description: >-
     Kubernetes automatically mounts ServiceAccount credentials in each Pod.
     The ServiceAccount may be assigned roles allowing Pods to access API resources.
     Blocking this ability is an extension of the least privilege best practice and should
     be followed if pods do not need to speak to the API server to function.
     This policy ensures that mounting of these ServiceAccount tokens is blocked.
spec:
 rules:
   - name: disable-automount-sa
     match:
       any:
         resources:
           kinds:
           - Pod
     exclude:
       all:
       - resources:
           namespaces:
           - argocd
     mutate:
       patchStrategicMerge:
         spec:
           +(automountServiceAccountToken): false
```

**安装 ArgoCD**

注意需要 2.10 以上的版本：

```
kubectl create ns argocd
```

```
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/v2.10.0-rc1/manifests/install.yaml
```

**创建 ArgoCD Application**

安装 ArgoCD 应用：

```
kubectl apply -f https://raw.githubusercontent.com/nirmata/demo-argocd-kyverno/main/config/argocd-app/application.yaml
```

Application 清单如下——注意那个必需的注解：

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  annotations:
    argocd.argoproj.io/compare-options: ServerSideDiff=true,IncludeMutationWebhook=true
  name: demo-app
  namespace: argocd
spec:
  destination:
    namespace: demo
    server: https://kubernetes.default.svc
  project: default
  source:
    path: config/kubernetes/
    repoURL: https://github.com/nirmata/demo-argocd
    targetRevision: HEAD
  syncPolicy:
    automated: {}
    syncOptions:
    - CreateNamespace=true
```

应用部署完成后，我们可以检查策略是否已生效。

**检查运行中的应用的镜像 tag：**

```
kubectl -n demo get pod -o yaml | grep "image:"
```

输出应当显示镜像已通过 digest 引用：

```
   - image: ghcr.io/nirmata/demo-argocd:v1@sha256:b31bfb4d0213f254d361e0079deaaebefa4f82ba7aa76ef82e90b4935ad5b105
      image: sha256:f9d5de0795395db6c50cb1ac82ebed1bd8eb3eefcebb1aa724e01239594e937b
```

**检查运行中的应用的 service account：**

这条命令会检查所有卷，以及 `automountServiceAccountToken` 是否已被关闭。

```
kubectl -n demo get pod -o yaml | grep -i "serviceAccountToken"
```

输出应当只包含关闭 service account token 自动挂载的指令：

```
   automountServiceAccountToken: false
```

**检查运行中的应用的 cluster autoscaler 注解：**

这条命令会检查 Pod 注解：

```
kubectl -n demo get pod -o yaml | grep -i "annotations" -A1
```

输出应当显示 `cluster-autoscaler.kubernetes.io/safe-to-evict: true` 注解：

```
   annotations:
      cluster-autoscaler.kubernetes.io/safe-to-evict: "true"
```

你也可以用 ArgoCD 查看 Pod 与 Deployment 的详情：

由于 Kyverno 的策略报告是有命名空间的 Kubernetes 资源，你还可以直接在 ArgoCD UI 里检查每个资源的合规情况！

> 💡 **译注**：为什么三个策略都要 `exclude` 掉 `argocd` namespace？因为 Kyverno 的 mutate 会作用到所有 Pod，包括 Argo CD 自己的 controller 和 repo-server；一旦这些组件被改写（例如镜像被换成 digest 而刚好拉了私有仓库、或 service account token 被禁掉），GitOps 循环本身就断了——而它是你恢复一切的唯一手段。这条看似不起眼的 exclude，实际是在保护「回滚通道」。

## 结语

这篇文章强调了变更型策略在集群安全与运维中的重要性，并给出了一份把 Kyverno 策略与 FluxCD、ArgoCD 配合使用的教程。文中提供了实用示例，例如补上 Pod security context 的默认值、加上必要注解、在准入控制阶段把镜像 tag 转成 digest——这些都很适合用策略集中管理。如果你想探索其它 mutation 策略，可以看 <https://kyverno.io/policies/?policytypes=mutate>。

此外，Kyverno 还支持生成资源的策略，可以简化多租户与应用隔离场景下的自助服务流程。这类策略的示例见 <https://kyverno.io/policies/?policytypes=generate>。

用策略管理配置可以带来诸多优势。例如策略能简化配置管理流程、落实安全措施、推广最佳实践，同时在开发、运维与安全团队之间保持关注点分离。

如果你希望把生产环境中的 Kyverno 价值最大化，Nirmata 的[策略与治理平台](https://nirmata.com/nirmata-cloud-native-policy-manager/)提供了成熟的方案，并支持免费试用！访问 <https://try.nirmata.io/> 即可开始。

---

## 总结

- **「Git 是唯一可信源」不等于「所有对象都写进 Git」**。Git 存的是控制器的声明，运行时的 Pod 由控制器生成；同理，被策略补全的默认值、被生成的资源也不需要回写 Git。判断标准是「能否从 Git 完整复现」，而不是「Git 里是否有每一个对象」。
- **两个循环的冲突点在字段所有权**。GitOps 控制器会把集群状态与 Git 比对，webhook 改过的字段看起来就是漂移；SSA 通过记录字段的 manager 解决这个问题，Argo CD 则需要 `ServerSideDiff=true,IncludeMutationWebhook=true` 才能把 webhook 的改动纳入 diff 计算。
- **版本门槛要记住**：Argo CD 需 ≥ 2.10，Kyverno 的 `verifyImages` mutateDigest 需 ≥ 1.11.0，`patchStrategicMerge` 的写法在 ≥ 1.6.0 可用。
- **变更型策略最适合放三类东西**：安全默认值（关 automount、security context）、不可变性的强制（tag → digest）、与平台耦合的注解（`safe-to-evict`）。它们共同的特征是「确定性变换」，用策略做比用 CI 改 YAML 更可靠。
- **一定要保护 GitOps 自身**：所有策略都 exclude 掉 `argocd` namespace，否则你可能把自己唯一的恢复通道改坏。
- 一句话：GitOps 定义「应该是什么」，策略定义「落盘前必须满足什么」，两者是串联而非互斥。
