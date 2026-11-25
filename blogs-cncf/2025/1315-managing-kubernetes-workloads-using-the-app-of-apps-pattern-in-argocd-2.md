# 用 ArgoCD 的 App of Apps 模式管理 Kubernetes 工作负载

> 原文标题：Managing Kubernetes Workloads Using the App of Apps Pattern in ArgoCD-2
> 原文链接：https://www.cncf.io/blog/2025/10/07/managing-kubernetes-workloads-using-the-app-of-apps-pattern-in-argocd-2/
> 发布日期：2025-10-07

---

## 核心要点

- App of Apps 是 ArgoCD 的一种部署策略：**一个父 Application 负责创建和管理多个子 Application**，子应用各自对应一个逻辑单元（微服务、控制器或平台组件）。
- 结构收益是「模块化 + 单视图」：每个子应用独立版本化，环境复制只需重复套用一次 App of Apps，所有变更都通过 Git 留痕可回滚。
- 适用性覆盖开发、预发/UAT 与生产三档；上生产的前提是同步策略、健康检查与 RBAC 都定义清楚。
- 三个已知代价：初始学习曲线与额外清单、同步策略不当导致的 drift、以及嵌套层级过深带来的调试困难。
- 关键工程实践是让每个子应用使用独立的 Helm chart 与专属 `values.yaml`，父应用只声明 `path: apps`，本身不同步任何业务资源。
- 示例中父应用刻意使用 `automated: null`（手动同步），因此首次状态是 `OutOfSync`，需要人工点 Sync 才会把两个子应用创建出来。

## 导读

规模化的云原生基础设施管理，难点很少在「怎么部署一个应用」，而在「怎么组织一堆相互关联的组件并保持它们可版本化、可复制、可审计」。这篇文章用 ArgoCD 的 App of Apps 模式回答这个问题：把 NGINX Ingress Controller 与 Cert-Manager 作为两个子应用，用一个父应用统一声明，再让每个子应用从独立的 Helm chart 与 `values.yaml` 取值。文章给了可直接照抄的目录结构、两份子应用清单和一份父应用清单，也说清了生产环境该注意什么、以及这套模式的三个坑。想给平台仓库找一个清晰的组织方式，这篇是能落地的入门。

---

在规模上管理云原生基础设施，已经不只是部署单个应用的问题——它关乎如何组织环境、定义清晰的边界，并让一切都在简单清晰的生命周期流程里保持版本受控、一致、自动化且易于管理。这正是 GitOps 实践——以及 **ArgoCD** 这类工具——真正闪光的地方。

ArgoCD 最强大的模式之一叫做 **App of Apps**：**单个父 ArgoCD Application** 负责管理并部署多个**子 ArgoCD Application**。它给可能陷入混乱的部署带来秩序，提升可观测性，并且与 GitOps 方法论完美契合。

本文将深入探讨 ArgoCD 中的 **App of Apps** 模式，包括它的概念、结构、优缺点，以及一种生产级的做法——通过专属的 **values 文件** 配置子应用。你会通过部署两个示例应用学到如何构建一个可复用、可扩展的模式：

- **NGINX Ingress Controller**
- **Cert-Manager**

让我们开始。

**ArgoCD 中的 App of Apps 模式是什么？**

概念

**App of Apps** 模式是一种 ArgoCD 部署策略：其中一个中心的 ArgoCD Application（「父」）负责管理和部署若干其他 Application（「子」）。每个子应用对应一个逻辑单元（例如一个微服务、一个控制器或一个平台组件），并由 ArgoCD 完全管理。

这带来模块化、层级化的结构——在基础设施由许多独立但相互关联的组件构成的环境中尤其有用。

下图示意这个父子关系：

{{< figure src="/images/posts/cncf/1315-managing-kubernetes-workloads-using-the-app-of-apps-pattern-in-argocd-2/01-parent-child.svg"
    caption="父应用只指向仓库里的 apps/ 目录，渲染结果就是一份份子 Application 清单；每个子应用再各自指向一个 chart，配置由各自的 values.yaml 提供。" >}}

**现实类比**

把父应用想象成**管弦乐队的指挥**。每件乐器（子应用）有自己的乐谱（Helm chart 或清单），但在指挥的协调下和谐演奏。

| **环境** | **适用性** |
| --- | --- |
| **开发（Development）** | ✅ 非常适合模块化的测试环境 |
| **预发 / UAT** | ✅ 环境复制与管控的理想选择 |
| **生产（Production）** | ✅ 可行——前提是明确定义了同步策略、健康检查与 RBAC |

**收益**

- ✅ **模块化管理**：每个应用独立版本化、独立受控。
- ✅ **可复用**：重新套用一次 App of Apps，就能轻松克隆环境。
- ✅ **集中可见性**：一个视图管理所有应用。
- ✅ **GitOps 驱动**：所有变更都通过 Git 追踪，因此可审计、可回滚。

**代价**

- ⚠️ **复杂度开销**：初始学习曲线，加上额外的清单文件。
- ⚠️ **漂移风险**：同步策略不当可能导致应用脱离同步（out of sync）。
- ⚠️ **层级过多**：避免深度嵌套的 App of Apps，那会带来混乱和调试困难。

**前置条件**

继续之前，请确认已具备以下条件：

- 一个运行中的 Kubernetes 集群。
- 已在集群中安装并配置好 ArgoCD。
- 本地已安装 `kubectl` 与 `helm`。
- 一个用于存放 ArgoCD 应用清单的 Git 仓库。

**第 1 步：创建目录结构**

我们搭一个结构，其中包含一个 App of Apps 的主 YAML 定义。我只把它保留作为参考，因为主应用我会在 ArgoCD 中手动创建。每个子应用使用专属的 Helm Chart，并通过 `values.yaml` 文件做配置。`apps` 文件夹会存放我在 ArgoCD 中定义的所有应用。作为参考，你可以查看我的仓库：<https://github.com/mariano-italiano/argocd-apps.git>。

**第 2 步：定义子应用**

创建好结构之后，需要为子应用创建清单。每个 Application 指向我们 Git 仓库中的 Helm chart。就我而言，如前所述，我会创建 NGINX Ingress 与 Cert-Manager 两个应用。两个文件如下：

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: nginx-ingress
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/mariano-italiano/argocd-apps
    targetRevision: HEAD
    path: charts/nginx-ingress
    helm:
      valueFiles:
        - values.yaml
  destination:
    server: https://kubernetes.default.svc
    namespace: ingress-nginx
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
---
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: cert-manager
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/mariano-italiano/argocd-apps
    targetRevision: HEAD
    path: charts/cert-manager
    helm:
      valueFiles:
        - values.yaml
  destination:
    server: https://kubernetes.default.svc
    namespace: cert-manager
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
```

**第 3 步：定义父应用（App of Apps）**

现在创建主应用。登录 ArgoCD，点击 **Create Application** 按钮。接着点击右侧的 **Edit as YAML**，粘贴如下内容的父应用：

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: app-of-apps
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/mariano-italiano/argocd-apps
    targetRevision: HEAD
    path: apps
  destination:
    server: https://kubernetes.default.svc
    namespace: argocd
  syncPolicy:
    automated: null
```

点击 **Save**，然后点击顶部的 **Create** 来创建主应用。

完成之后，你应该会看到与下图中类似的状态。

出现 `OutOfSync` 状态是正常的，因为我们在定义中有意选择了手动同步策略。这是一个安全的选择，让你可以完全掌控集群中部署或更新了什么。

点击这一项并进入 apps，你会看到两个缺失应用的定义。这正好是我们 `apps` 目录的镜像——两个尚未存在于集群中的应用。

点击 **Sync** 按钮，选中所有不同步的应用，最后点击 **Synchronize**。

缺失的应用应该会开始创建过程。几秒钟后，你会看到应用已同步，并多出两个新建的条目。

一次完整的同步链路是这样的：

{{< figure src="/images/posts/cncf/1315-managing-kubernetes-workloads-using-the-app-of-apps-pattern-in-argocd-2/02-sync-chain.svg"
    caption="父应用只把 apps/*.yaml 渲染成 Application 对象，本身不产生业务资源；子应用被创建后各自同步自己的 chart，最终才落到 namespace 里的工作负载。" >}}

**第 4 步：验证部署**

为了再次确认一切就绪、部署无误，登录你的 Kubernetes 集群并验证所有应用。

```
$ kubectl get all -n ingress-nginx
```

```
$ kubectl get all -n cert-manager
```

看起来都不错，应用的 Pod 正在运行，最后的检查也完成了。

> 💡 **译注**：为什么父应用要用 `automated: null`？这里有个容易被忽略的因果链：父应用的内容是「子应用的清单」，一旦自动同步并开启 `prune`，任何一次误改 `apps/` 目录都会直接删掉子应用对象——而 ArgoCD 删除 Application 时默认还会按级联删掉它管理的资源。手动同步相当于在「目录内容」和「集群里实际存在哪些应用」之间加了一道人工确认，代价是首次部署多一次点击。等结构稳定、RBAC 与 AppProject 边界清晰后再改回自动同步，是更稳的顺序。

**结论**

ArgoCD 中的 **App of Apps** 模式是一种生产可用、可扩展且模块化的方法，用于管理由多个组件构成的 Kubernetes 环境。通过这种方式组织部署，并使用专属的 `values.yaml` 文件，你能在各类环境之间获得灵活性、可复用性与清晰度。你可以监控存放在 Git 中的 YAML 文件的任何变化，并追踪对其所做的全部修改。对平台团队、GitOps 拥趸，以及任何在 Kubernetes 中管理不止一个服务的人来说，这都是理想方案。

了解 [Software Mind 面向电信行业的服务](https://softwaremind.com/services/telecom-software-development/?utm_source=cncf&utm_medium=social&utm_campaign=cncf-blogs)。

---

## 总结

- **模式本质**：父应用管理的是「应用对象」而不是业务资源，它把 `apps/` 目录渲染成一批子 Application，真正的部署由子应用完成。
- **和单一大应用的差别**：把所有清单塞进一个 Application 也能跑，但它没有边界——改一个组件要动整份清单；App of Apps 让每个组件有独立的同步状态、健康状态与回滚点。
- **生产化的关键在 values 分离**：父应用只管「有哪些子应用」，子应用只管「我这份 chart 用什么 values」，环境差异落在 values 文件上，克隆环境就是复制一份 values。
- **三个坑要提前防**：`prune: true` 配合自动同步会在改目录时删应用、嵌套过深会让 Sync 失败难以定位、同步策略不一致会造成 drift。
- **第一次部署会看到 `OutOfSync`**：这是手动同步策略的预期行为，不是故障；点 Sync 后子应用才会被创建。
- 一句话：App of Apps 不是更花哨的部署方式，而是把「一个应用的部署」升级成「一组应用的生命周期治理」。
