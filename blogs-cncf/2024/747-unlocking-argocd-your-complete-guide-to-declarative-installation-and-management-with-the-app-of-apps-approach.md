# 解锁 ArgoCD：用 App of Apps 模式实现声明式安装与管理的完整指南

> 原文标题：Unlocking ArgoCD: your complete guide to declarative installation and management with the App of Apps approach
> 原文链接：https://www.cncf.io/blog/2024/03/07/unlocking-argocd-your-complete-guide-to-declarative-installation-and-management-with-the-app-of-apps-approach/
> 发布日期：2024-03-07

---

## 核心要点

- ArgoCD 的安装方案有三条：ArgoCD Autopilot、社区维护的 Helm chart、以及手工 CLI；作者推荐 Helm chart + Kustomize，因为该 chart 已到 6.2.3、贡献者超过 500 人，且能同时管理 ArgoCD 与其他应用。
- Helm chart 本身**不包含**「用 ArgoCD 管理 ArgoCD」的能力，需要额外加一个 `Application` 清单（App of Apps）才能让 ArgoCD 自我收敛。
- 关键实现是：在同一个 `kustomization.yaml` 里同时声明 helmCharts、namespace、repo secret 和 `application-argocd.yaml`，一条 `kubectl kustomize --enable-helm | kubectl apply -f -` 完成引导。
- 想用 Kustomize 渲染 Helm chart，需要两处配合：chart 的 `values.yaml` 里写 `server.config.kustomize.buildOptions: --enable-helm`，命令行侧用 `kubectl kustomize --enable-helm`。
- 仓库注册也能完全声明式：用一个带 `argocd.argoproj.io/secret-type: repository` 标签的 Secret，或用 External Secrets Operator 从 Azure Key Vault 拉取 PAT。

## 导读

这篇文章从一个真实项目的落地经验出发，回答「ArgoCD 怎么装才算真的 GitOps」这个常被含糊带过的问题。作者先把 GitOps、ArgoCD、Kustomize、Helm 四个概念摆清楚，再逐个评估 Autopilot、Helm chart、CLI 三种安装路径的利弊，最后给出自己采用的方案：Helm chart 装、Kustomize 串、App of Apps 自管。读者能拿到的是一份可以直接照抄的目录结构与配置清单，以及每一步为什么这么做的理由。

---

## 概念与术语

### GitOps

GitOps 的定义，按 [gitops.tech](https://www.gitops.tech/) 的表述如下：

> *GitOps 是一种为云原生应用实现持续部署的方式。它专注于开发者在运维基础设施时的体验，使用的都是开发者已经熟悉的工具，包括 Git 与持续部署工具。*
>
> *GitOps 的核心思想是：有一个 Git 仓库，始终包含生产环境当前期望的基础设施声明式描述，以及一个自动化流程，让生产环境与仓库中描述的状态保持一致。如果你想部署新应用或更新已有应用，只需更新仓库——剩下的都交给自动化流程。这就像给生产环境的应用程序装上了定速巡航。*
>
> *GitOps：跑在声明式基础设施之上的、带版本管理的 CI/CD。别再写脚本了，开始交付吧。*
>
> *——*[*Kelsey Hightower*](https://twitter.com/kelseyhightower/status/953638870888849408)

下面这段 Kelsey Hightower 的引文点出了 GitOps 的变革力量，强调了声明式配置在有效管理基础设施——尤其是在规模化场景下——的重要性。

### ArgoCD

本质上，Argo CD 是一个开源的、Kubernetes 原生的持续交付工具，围绕 GitOps 方法论构建。

按 [ArgoCD 文档](https://argo-cd.readthedocs.io/en/stable/)的说法：

> *Argo CD 是面向 Kubernetes 的声明式、GitOps 持续交付工具。Argo CD 遵循 **GitOps** 模式，把 Git 仓库作为定义期望应用状态的唯一事实来源。它会自动化地把期望的应用状态部署到指定的目标环境中。*

### Kustomize

[Kustomize](https://kustomize.io/) 是一个定制 Kubernetes 对象配置的工具。它让用户可以用简单、声明式的方式定义和管理 Kubernetes 清单，无需复杂的模板化，也不必复制配置。借助 Kustomize，用户可以对基础配置施加 overlay 和 patch，从而针对不同环境、应用或用例高效地定制 Kubernetes 资源。这使 Kubernetes 部署的管理更容易，也推动了配置管理的最佳实践。

### Helm

[Helm](https://helm.sh/) 是 Kubernetes 的包管理器，简化了在 Kubernetes 集群上部署、管理和升级应用的过程。它让用户可以把 Kubernetes 资源——例如 Deployment、Service 和各类配置——定义并打包成可复用、可共享的包，即 Helm chart。有了 Helm，用户可以轻松安装和管理带依赖的复杂应用、回滚到之前的版本，并通过模板化定制配置。Helm chart 可以通过集中式仓库分发和共享，这使它成为 Kubernetes 环境中应用打包与部署的常用工具。

## 声明式安装 ArgoCD

本节我们探讨声明式安装 ArgoCD 的几种不同路径。我们会深入每种方法的优缺点，帮助你在了解各自特性的基础上做出知情决策。

### ArgoCD Autopilot

摘自 [ArgoCD Autopilot](https://argocd-autopilot.readthedocs.io/en/stable/) 文档：

> *autopilot bootstrap 命令会把一份 Argo CD 清单部署到目标 K8s 集群，并在你的 GitOps 仓库的某个特定目录下提交一份 Argo CD Application 清单。这个 Application 会管理 Argo CD 安装本身——所以执行完这条命令后，你就拥有了一套通过 GitOps 自我管理的 Argo CD 部署。*

<https://argocd-autopilot.readthedocs.io/en/stable/>

**安装与使用说明**

下面是 macOS 的安装命令，其他安装方式可查阅 Autopilot [文档](https://argocd-autopilot.readthedocs.io/en/stable/Installation-Guide/)。

```
brew install argocd-autopilot
```

然后，你需要导出 [Git 访问令牌](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)和 Git 仓库 URL，如下所示：

```
export GIT_TOKEN=ghp_PcZ...IP0
export GIT_REPO=https://github.com/owner/name
```

最后一步是在你打算安装 ArgoCD 的集群上执行 bootstrap 命令（需要有该集群的 context 访问权限）：

```
argocd-autopilot repo bootstrap
```

**优点与缺点**

**优点**

- 安装和使用都很直接、快速。
- 采用这种方式，ArgoCD 会自动由自己管理，从而让未来的变更也能通过 GitOps 施加到 ArgoCD 安装本身上。

**缺点**

- 最初[添加要由 ArgoCD 管理的应用](https://argocd-autopilot.readthedocs.io/en/stable/Getting-Started/#add-an-application)时，必须通过命令行与 Autopilot 交互（并且需要集群 context 访问权限），这缺乏声明式能力。你需要运行这样的命令：

```
argocd-autopilot app create workflows --app "github.com/argoproj/argo-workflows/manifests/cluster-install?ref=v3.0.7" --project prod
```

- 截至本文写作时，Autopilot 项目仍停留在版本 [v0.4.17](https://github.com/argoproj-labs/argocd-autopilot/releases/tag/v0.4.17)，贡献者数量有限，这可能会影响它在生产用例中的适用性。
- Autopilot 会自动定义仓库结构，并在初始阶段安装[三个不同的 ArgoCD 应用](https://argocd-autopilot.readthedocs.io/en/stable/Getting-Started/#bootstrap-argo-cd)，这可能不符合你对项目结构的偏好。

### ArgoCD Helm Chart

[ArgoCD Helm chart](https://github.com/argoproj/argo-helm/tree/main/charts/argo-cd) 是一个**社区维护**的 chart，一份预先配置好的包，简化了用 Helm 在 Kubernetes 上部署和管理 ArgoCD 的过程。它包含了在 Kubernetes 集群中搭建 ArgoCD 所需的全部配置与资源。

**安装与使用说明**

下面是用 Kustomization 文件安装该 Helm chart 的配置。注意 `argocd` 命名空间必须预先创建，并在 Kustomization 文件中引用。

```
## namespace.yaml
#### ArgoCD Namespace ####
apiVersion: v1
kind: Namespace
metadata:
  name: argocd
```

```
## kustomization.yaml
#### ArgoCD Helm Chart####
namespace: argocd
helmCharts:
- name: argo-cd
  repo: <https://argoproj.github.io/argo-helm>
  version: 5.53.5
  releaseName: argocd
  namespace: argocd
  valuesFile: base/values.yaml

resources:
- base/namespace.yaml         # ArgoCD Namespace
```

另外注意，要用 Kustomize 安装该 Helm chart，你需要在 chart 的 **values.yaml** 文件中加入以下配置：

```
server:
  config:
    kustomize.buildOptions: --enable-helm
```

要安装这个 chart，在包含 **kustomization.yaml** 的目录下执行以下命令：

```
kubectl kustomize --enable-helm | kubectl apply -f -
```

**优点与缺点**

**优点**

- 安装很直接。
- Helm chart 项目目前是 [6.2.3](https://github.com/argoproj/argo-helm/releases/tag/argo-cd-6.2.3) 版本，拥有超过 500 名贡献者的大型社区。这使它成为生产级部署的可靠选择，能保证稳定性与持续支持。
- 借助 **App of Apps** 的概念，你可以用 [ArgoCD Application](https://argo-cd.readthedocs.io/en/stable/user-guide/application-specification/) 来管理 ArgoCD 自身。配合 [Kustomize](https://kustomize.io/)，你能处理 ArgoCD Helm chart 的安装，并同时管理 ArgoCD 与其他应用。这种架构只在最初需要一次集群 context 与命令行访问。搭建完成后，一切都可用 GitOps 方式声明式管理。

**缺点**

- 用 ArgoCD 管理 ArgoCD 这件事并不包含在 Helm chart 的安装流程里，必须作为一个独立任务处理。

下图对比了「一次性引导」与「引导之后的持续收敛」这两个阶段：

{{< figure src="/images/posts/cncf/747-unlocking-argocd-your-complete-guide-to-declarative-installation-and-management-with-the-app-of-apps-approach/01-bootstrap.svg"
    caption="引导阶段：Kustomize 渲染 Helm chart 与配套清单，一次 apply 落地，之后集群状态由 Git 中的声明持续收敛。" >}}

## ArgoCD CLI

ArgoCD 命令行界面（CLI）是一个强大的工具，让你在终端里与 ArgoCD 交互。通过 ArgoCD CLI，你可以完成管理应用、同步资源、查看部署详情等各种任务。

你可以用下面的命令在 macOS 上轻松安装。更详细的安装说明见 [CLI 安装文档](https://argo-cd.readthedocs.io/en/stable/cli_installation/)。

```
brew install argocd
```

## ArgoCD UI

### 首次登录（通过 CLI）

这部分基于 [ArgoCD 文档](https://argo-cd.readthedocs.io/en/stable/getting_started/)：

`admin` 账户的初始密码是自动生成的，以明文形式存放在 `password` 字段中，该字段位于 Argo CD 安装命名空间下名为 `argocd-initial-admin-secret` 的 Secret 里。你可以直接用 `argocd` CLI 取出这个密码：

```
argocd admin initial-password -n argocd
```

用用户名 `admin` 和上面取到的密码，登录 Argo CD 的 IP 或主机名：

```
argocd login <ARGOCD_SERVER>
```

必须先用 CLI 完成一次初始登录，才能修改默认密码。要获取默认密码，运行：

```
argocd admin initial-password -n argocd
```

执行登录并修改密码：

```
argocd login <ARGOCD_SERVER>
argocd account update-password
```

### 通过 Ingress 访问 ArgoCD UI

ArgoCD 关于 Ingress 的文档在[这里](https://argo-cd.readthedocs.io/en/stable/operator-manual/ingress/)。

用 Helm chart 安装 ArgoCD 时，只需在 chart 的 **values.yaml** 文件中配置所需的 ingress 设置。

```
## values.yaml
#### ArgoCD Helm Chart values ####
server:
  ingress:
    enabled: true
    annotations:
      cert-manager.io/cluster-issuer: letsencrypt-production
      ingress.kubernetes.io/force-ssl-redirect: "true"
      nginx.ingress.kubernetes.io/backend-protocol: "HTTPS"
    ingressClassName: "nginx"
    hosts:
      - argocd.somehost.com # To be changed according to the cluster
    paths:
      - /
    pathType: Prefix
    tls:
      - secretName: argocd-tls-certificate
        hosts:
          - argocd.somehost.com # To be changed according to the cluster
  config:
    kustomize.buildOptions: --enable-helm
```

配置完成后，你就可以用自己设置的 admin 用户名和密码访问 UI 了。

## 注册 GitHub 仓库

要授予 ArgoCD 访问仓库的权限，你必须使用 Git 访问令牌[注册该仓库](https://argo-cd.readthedocs.io/en/stable/operator-manual/declarative-setup/#repositories)。

举例来说，如果你用的是 GitHub，就在 GitHub 上生成一个[个人访问令牌（PAT）](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)，然后在 ArgoCD UI 的 Registries 区域添加仓库。

要以声明式方式做到这一点，可以按如下方式创建一个 Kubernetes Secret，确保它带上正确的标签 **argocd.argoproj.io/secret-type: repository**。

```
## repository-registration.yaml
#### Repository Registration for ArgoCD ####
 apiVersion: v1
 kind: Secret
 metadata:
   name: private-repo
   namespace: argocd
   labels:
     argocd.argoproj.io/secret-type: repository
 stringData:
   type: git
   url: hhttps://github.com/MaryamTavakkoli/argocd.git
   password: <PASSWORD> # Equivalents to the PAT
   username: "admin"
```

如果你选择用 [External Secret Operator](https://external-secrets.io/latest/) 这类密钥管理方案，走更稳健、更贴近生产的方式，可以把访问密钥安全地存放在例如 Azure Key Vault 中，再通过 ESO 取用：

```
## repository-registration.yaml
#### Repository Registration for ArgoCD ####
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: argocd-configuration-repo-token
  namespace: argocd
  labels:
    argocd.argoproj.io/secret-type: repository
spec:
  refreshInterval: 1h
  secretStoreRef:
    kind: ClusterSecretStore
    name: cluster-secret-store
  target:
    name: argocd-configuration-repo-token
    creationPolicy: Owner
    template:
      data:
        type: git
        url: <https://github.com/MaryamTavakkoli/argocd.git>
        username: "admin"
        password: "{{ .password }}"
  data:
  - secretKey: password
    remoteRef:
      key: github-personal-access-token # Name of AKV secret for password
```

接下来，把这个应用清单的文件名加入前面提到的初始 Kustomization 文件（kustomization.yaml）的 resources 列表中。

## ArgoCD 核心概念

本节我们深入 ArgoCD 的基础概念。要在 ArgoCD 中有效管理和部署应用，理解这些概念是必要的。

### Application

[ArgoCD 中的 Application](https://argo-cd.readthedocs.io/en/stable/operator-manual/declarative-setup/#applications) 表示一个由 ArgoCD 管理和部署的 Kubernetes 清单。它定义应用的期望状态，包括应用清单的来源、应部署到的目标集群，以及各种同步策略。

### Source

ArgoCD 中的 Source 指定应用清单存放的位置。这可以是 Git 仓库、Helm 仓库，或本地文件系统中的目录。ArgoCD 持续监控来源的变化，并据此自动同步应用状态。

### Destination

Destination 定义应用应部署到的目标 Kubernetes 集群。它包含集群 API server URL、认证凭据，以及应用应所在的命名空间等细节。

### ApplicationSet

[ApplicationSet](https://argo-cd.readthedocs.io/en/stable/operator-manual/security/#applicationsets) 是 ArgoCD 中更高层的抽象，让你基于模板定义和管理多个应用。它使你能用一组参数动态生成并管理多个相似的实例。

### SyncPolicy

[SyncPolicy](https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/) 决定 ArgoCD 如何把应用的期望状态与目标集群中的实际状态同步。它包含同步频率、冲突处理策略，以及同步操作前后要执行的 hook 等参数。

## 用 ArgoCD 管理 ArgoCD（App of Apps 模式）

用 Helm chart 安装 ArgoCD 时，并没有内建的「用 ArgoCD 管理 ArgoCD」自动化。这意味着对 ArgoCD 安装的任何变更，都需要更新 Git 仓库并手工部署。不过，采用 GitOps 方式、用 ArgoCD 管理 ArgoCD Helm chart，我们就可以把这套流程理顺。

为了做到这一点并尽量减少手工命令行操作，我们可以利用 [ArgoCD 文档](https://argo-cd.readthedocs.io/en/stable/operator-manual/declarative-setup/#app-of-apps)中描述的「App of Apps」概念：

> *你可以创建一个应用，由它创建其他应用，而那些应用又可以创建更多应用。这让你能声明式地管理一组可以协同部署和配置的应用。*

为此，你需要一份给 ArgoCD 用的应用定义，如下面的 **application-argocd.yaml** 所示：

```
## application-argocd.yaml
#### Managing Argo with Argo (App of Apps concept) using ArgoCD Application definition ####
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: argo-cd
spec:
  project: default
  sources:
    - repoURL: <https://github.com/MaryamTavakkoli/argocd.git>
      targetRevision: main
      path: environments/env1/argo-cd
  destination:
    server: <https://kubernetes.default.svc>
    namespace: argocd
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
    - Prune=false
```

接下来，把这个应用清单的文件名加入前面提到的初始 Kustomization 文件（kustomization.yaml）的 resources 列表中。

```
## kustomization.yaml
#### ArgoCD Helm Chart####
namespace: argocd
helmCharts:
- name: argo-cd
  repo: <https://argoproj.github.io/argo-helm>
  version: 5.53.5
  releaseName: argocd
  namespace: argocd
  valuesFile: base/values.yaml

resources:
- base/namespace.yaml                    # ArgoCD Namespace
- base/repository-registration.yaml      # GitHub Repository Registration
- base/application-argocd.yaml           # Managing Argo with Argo (App of Apps concept) using ArgoCD Application definition
```

{{< figure src="/images/posts/cncf/747-unlocking-argocd-your-complete-guide-to-declarative-installation-and-management-with-the-app-of-apps-approach/02-app-of-apps.svg"
    caption="App of Apps 的收敛关系：root 应用指向 Git 里的一个目录，由它派生出的子应用反过来管理 ArgoCD 自身的 Helm chart、仓库凭据与业务应用。" >}}

> 💡 **译注**：为什么要费这个劲让 ArgoCD 管自己？因为「安装 ArgoCD」这一步如果只能手工 `kubectl apply`，那 ArgoCD 的版本、values、ingress 配置就成了集群里唯一不受 Git 管辖的部分——而这个部分恰恰是最不该漂移的。App of Apps 的做法是把 ArgoCD 自己的 Helm chart 也变成 Git 里的一个路径，让 root Application 去同步它。代价是引导阶段存在一个「鸡生蛋」的窗口：root Application 本身必须先用 `kubectl apply` 落地一次，之后所有变更才走 Git。这一点在原文的流程里体现得很清楚，也是所有自托管 GitOps 工具的共性。

## 小结

下面的内容展示了你仓库的目录结构及其配置：

```
environments/
        └── env1/
            └── argocd/
                ├── base/
                │   ├── application-argocd.yaml
                │   ├── namespace.yaml
                │   ├── repository-registeration.yaml
                │   └── values.yaml
                └── kustomization.yaml
```

在所有配置文件就位、并在 `environments/env1/argocd/` 目录下执行下面的命令之后，你就能用指定的主机名访问 ArgoCD 用户界面，同时会有一个名为 `argo-cd` 的 Argo 应用可用。

```
kubectl kustomize –enable-helm | kubectl apply -f –
```

## 延伸阅读

- <https://www.arthurkoziel.com/setting-up-argocd-with-helm/>
- <https://tech.aabouzaid.com/2020/09/3-ways-to-customize-off-the-shelf-helm-charts-with-kustomize-kubernetes.html>
- <https://medium.com/dzerolabs/turbocharge-argocd-with-app-of-apps-pattern-and-kustomized-helm-ea4993190e7c>
- <https://windsock.io/bootstrapping-argocd/>

我很想听听你对这篇文章的看法与反馈。
**让我们一起继续学习、分享、演进！**
下次见！

---

## 总结

- **三种安装路径的取舍很清楚**：Autopilot 快但应用注册仍依赖 CLI、项目版本停在 v0.4.17；Helm chart 生态成熟、可被 App of Apps 接管；纯 CLI 只适合临时验证。
- **App of Apps 的关键不是概念，而是把 root Application 一起写进 Kustomize**：漏掉 `base/application-argocd.yaml`，ArgoCD 就永远只能手工升级。
- **两个容易踩的坑**：`helmCharts` 段要生效，chart 的 `values.yaml` 与命令行都得带 `--enable-helm`；`argocd` 命名空间必须事先创建并在 Kustomization 里引用。
- **凭据也别留在 UI 里**：用带 `argocd.argoproj.io/secret-type: repository` 标签的 Secret 注册仓库，进一步可用 ESO 把 PAT 从 Key Vault 拉进来，做到全链路声明式。
- **一句话**：判断一套 GitOps 是否闭环，只要问一句「ArgoCD 自己能不能被 ArgoCD 升级」就够。
