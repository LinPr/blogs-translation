# 扩展 GitOps：在 Kubernetes 上实现丝滑的持续集成与持续部署

> 原文标题：Extending GitOps: Effortless continuous integration and deployment on Kubernetes
> 原文链接：https://www.cncf.io/blog/2023/12/26/extending-gitops-effortless-continuous-integration-and-deployment-on-kubernetes/
> 发布日期：2023-12-26

---

## 核心要点

- GitOps 的固有缺口：仓库里存的是某个**静态版本**的期望状态，镜像出了新版之后，没有东西会自动去改这个版本号。
- 补口子的组件是 **Argo CD Image Updater**：它轮询 image registry，发现有更新的镜像后，改写应用的镜像版本（或提交回 Git）。
- `write back` 有两种：`argocd`（默认，伪持久，删除 Application 或重新同步即丢失）与 `git`（持久，写入 `.argocd-source-<application-name>.yaml`，有审计轨迹）。
- `update strategy` 有四种：`semver`（按语义化版本约束）、`latest`（按构建时间）、`digest`（按可变 tag 的 digest 变化）、`name`（按 tag 字典序）；四者都假定 tag 是 **immutable**，仓库允许覆盖 tag 时必须改用 `digest`，否则「新版本」根本发不现。
- 配置全部通过 `Application` 资源的 annotation 完成，不需要改流水线；示例用 GitHub Actions 构建镜像、Helm chart 描述资源、minikube 起测试集群。
- 已知坑：该组件**不尊重 Argo CD 的回滚**，回滚后它会把应用再次拉回 registry 里最新的版本。

## 导读

这篇文章解决的是 GitOps 落地后最常见的那个「最后一公里」问题：镜像已经在 registry 里更新了，但集群配置仓库里的版本号还是旧的，于是要么有人手动改 YAML，要么流水线得往配置仓库提交——两种做法都在破坏 GitOps 的纯粹性。作者的方案是多加一个组件（Argo CD Image Updater）来闭合这个环，然后把它的两维配置空间（写回方式 × 更新策略）讲清楚，再给出完整可跑的实现路径。文中对 `argocd` 与 `git` 两种写回方式的取舍分析最值得读，因为它直接决定你有没有审计轨迹、能不能复现某次部署。

---

## 引言

过去十年间，交付源代码的流程发生了显著变化。其中一个较近的演进，出现在这个流程的部署环节：用声明式、受版本控制的方式来描述应用期望的基础设施状态与配置——这通常被称为「GitOps」。在云原生应用与容器编排平台（例如 Kubernetes）的语境下，这种方法变得流行起来，因为在这类平台上管理复杂的分布式系统本身就很有挑战。

由于这份期望状态是声明式的，它指向应用的某个特定/静态版本。这带来了显著的好处，尤其体现在：可以在变更生效之前审计它、可以回滚到之前的状态、可以保持一套可复现的配置。但如果没有一条流水线去改动应用的状态/配置，我们要怎样才能推进到更新的应用版本，同时又不做手动的版本调整？

这正是 Argo CD Image Updater 的用武之地：它检查容器镜像是否有更新的版本可用，然后触发对应用 Kubernetes 资源的必要更新，或者（可选地）把变更写回关联的版本控制系统。

## 概览

在深入技术实现之前，我们先建立对 GitOps 流程的整体认识，并指出 Argo CD Image Updater 在其中扮演的角色。

#### 默认的 GitOps

流程的第一部分从开发者修改应用源代码开始，他把变更推送回版本控制系统。随后，这个动作触发一条工作流或流水线，由它构建并评估应用。产物是一个容器镜像，接着被推送到镜像仓库。

在流程的第二个、与之解耦的部分里，集群配置仓库是关于应用配置*期望状态（desired state）*的唯一事实来源。Argo CD 周期性监控 Kubernetes 集群，检查*实际状态（live state）*是否与*期望状态*不同。当出现差异时，Argo CD 会根据同步策略尝试回滚到*期望状态*。

#### 扩展的 GitOps

与默认流程相比，这个扩展版本在 Kubernetes 集群里多加了一个 Argo CD 组件。Argo CD Image Updater 组件检查镜像仓库中是否存在更新版本的容器镜像。如果识别到这样的版本，该组件会直接或间接地更新正在运行的应用。下一节我们会深入 Argo CD Image Updater 的配置选项以及该组件的实现。

{{< figure src="/images/posts/cncf/651-extending-gitops-effortless-continuous-integration-and-deployment-on-kubernetes/01-default-vs-extended.svg"
    caption="默认 GitOps 与扩展 GitOps 的差异：扩展方案并没有替换任何环节，只在比对 loop 上多加了一个「镜像是否有新版」的输入。" >}}

## 配置

在讲技术实现之前，我们先熟悉 Argo CD Image Updater 提供的配置选项。这些配置可以归为两个概念：`write back method`（写回方式）与 `update strategy`（更新策略）。两者都有面向特定场景的选项，因此理解这些选项是什么、又如何对应到具体实现是很有必要的。

本次配置/演示可以参考以下仓库：

- [bookstore-application](https://github.com/amplication/bookstore-application)
- [bookstore-cluster-configuration](https://github.com/amplication/bookstore-cluster-configuration)

#### 写回方式（Write Back Method）

在撰写本文时，Argo CD Image Updater 支持两种把镜像新版本传递给 Argo CD 的方式。这些方式也被称为*写回*方式，即 `argocd` 与 `git`。

- `argocd`：这个默认的*写回*方式是伪持久的——当删除应用、或在版本控制中同步配置时，Argo CD Image Updater 对应用所做的任何改动都会丢失——因此它最适合以命令式方式创建的资源。这个默认方式不需要额外配置。
- `git`：另一种*写回*方式是持久/声明式的。当识别到更新版本的容器镜像时，Argo CD Image Updater 会把参数覆盖（parameter override）与应用资源清单存放在一起。它把覆盖写入一个名为 `.argocd-source-<application-name>.yaml` 的文件，从而降低应用资源清单出现合并冲突的风险。要切换*写回*方式，需要在 Argo CD 的 `Application` 资源上设置一个 annotation。此外，还可以选择性地把要提交回去的分支从应用默认的 `.spec.source.targetRevision` 改成别的值。从审计轨迹与可复现性的角度看，这是更理想的选项：它让我们既能拥有自动化的持续部署，又保留 GitOps 为人熟知的那些特性。

```
argocd-image-updater.argoproj.io/write-back-method: git
```

> **注意**
> 使用 `git` 写回方式时，会复用为 Argo CD 配置的凭据。也可以提供一套专用凭据，这一点以及更多配置可在[文档](https://argocd-image-updater.readthedocs.io/en/stable/basics/update-methods)中找到。

> 💡 **译注**：为什么默认的 `argocd` 方式被称为「伪持久」？因为它只改 Argo CD 在内存/自身状态里的参数覆盖，不落到任何持久化位置。下次 Argo CD 从 Git 重新读取应用定义时，这份覆盖就被冲掉了——于是「自动更新」在重启或重同步后会悄悄退化回旧版本。这也解释了为什么追求可复现与审计的团队几乎都会切到 `git` 方式：只有提交本身才是不可否认的记录。

#### 更新策略（Update Strategies）

除了选择使用哪种写回方式，我们还需要决定更新策略。这个策略定义了 Argo CD Image Updater 如何发现待更新镜像的新版本。目前支持四种：`semver`、`latest`、`digest`、`name`。

在比较它们之间的差异之前，我们需要知道什么是 `mutable` 与 `immutable` 镜像 tag。可变仓库的 tag 可以被更新的镜像覆盖；而当仓库配置声明 tag 必须不可变时，它就不能被更新的镜像覆盖。下面的每个选项都假定使用*不可变*的 tag；如果用的是*可变* tag，就应该改用 `digest` 策略。

- `semver`：把应用更新到镜像仓库中镜像的最新版本，同时考虑语义化版本约束——格式为 `X.Y.Z`，其中 `X` 是主版本号、`Y` 是次版本号、`Z` 是补丁号。该选项可以配置为只在补丁或次版本上递增，也支持通过额外配置启用预发布版本。在下面的示例中，应用会更新到更新的补丁版本，但当存在更新的次版本或主版本时不会升级。

```
argocd-image-updater.argoproj.io/<alias>.update-strategy: semver
argocd-image-updater.argoproj.io/image-list: <alias>=<repository-name>/<image-name>[:<version_constraint>]
```

- `latest`：用构建日期最新的镜像来更新应用。当同一个构建有多个 tag 时，Argo CD Image Updater 选择列表中按字典序降序排列的最后一个 tag。可选地，如果你只想考虑特定 tag，可以用一个带正则表达式的 annotation 来限定；类似地，也可以用 annotation 忽略一批 tag。

```
argocd-image-updater.argoproj.io/<alias>.update-strategy: latest
argocd-image-updater.argoproj.io/image-list: <alias>=<repository-name>/<image-name>
```

- `digest`：基于仓库中可变 tag 的变化来更新应用。使用该策略时，镜像 digest 会被用于更新应用，因此集群上原本为 `<repository-name>/<image-name>:<tag_name>` 的镜像会表现为 `<repository-name>/<image-name>@sha256:<hash>`。

```
argocd-image-updater.argoproj.io/<alias>.update-strategy: digest
argocd-image-updater.argoproj.io/image-list: <alias>=<repository-name>/<image-name>:<tag_name>
```

- `name`：基于镜像 tag 的字典序排序来更新应用，使用排序后的最后一个 tag。这适用于用日期/时间给镜像打 tag 的场景。与 `latest` 策略类似，可以用正则表达式只考虑特定 tag。

```
argocd-image-updater.argoproj.io/<alias>.update-strategy: name
argocd-image-updater.argoproj.io/image-list: <alias>=<repository-name>/<image-name>
```

## 实现

我们先创建两个仓库，如概览中所示：一个 `源代码` 仓库和一个 `集群配置` 仓库。理论上两者可以放在同一个仓库里，但建议分离关注点。

下一步是设置持续集成流水线，产出制品（也就是容器镜像），它将作为持续部署过程的起点。在这个走查中，我们用 GitHub 作为仓库，用 GitHub Actions 作为流水线。不过这套设置也可以在大多数流行的版本控制/流水线方案中完成。

#### 持续集成工作流

在源代码仓库的 `.github/worksflows/` 目录下，我们创建一个 GitHub Actions 工作流，命名为 `continuous-integration.yaml`。这个工作流包括检出源代码、构建容器镜像，以及把它推送到 GitHub Packages 镜像仓库。

```
name: continuous-integration

on:
  push:
    branches: ["main"]
    tags: ["*"]
  pull_request:
    branches: ["main"]

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  build-and-push:
    name: build and push container image
    runs-on: ubuntu-latest

    permissions:
      contents: read
      packages: write

    steps:
      - name: checkout source code
        uses: actions/checkout@v4

      - name: authenticate with repository
        uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}

      - name: image metadata
        uses: docker/metadata-action@v4
        id: meta
        with:
          images: "${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}"
          tags: |
            type=sha,prefix=sha-
            type=ref,event=pr,prefix=pr-
            type=ref,event=tag,prefix=tag-
            type=raw,value=${{ github.run_id }},prefix=gh-
            type=raw,value=${{ github.ref_name }}
            type=raw,value=latest,enable=${{ github.ref_name == 'main' }}

      - name: build and push
        uses: docker/build-push-action@v5
        with:
          context: .
          push: true
          tags: ${{ steps.meta.outputs.tags }}
          labels: ${{ steps.meta.outputs.labels }}
```

为简化起见，镜像仓库被设为公开，这样集群内部就不需要额外的认证。如何把 GitHub Package 设为公开，可以看[这篇详细教程](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility)。如果你更愿意使用私有仓库，请参考[这份](https://kubernetes.io/docs/tasks/configure-pod-container/pull-image-private-registry/)指南，以在集群内启用从私有仓库拉取镜像。

可以看到，在我们向 `main` 分支提交之后，包会被自动推送到 GitHub Packages 镜像仓库。

如果现在我们用语义化版本 `v1.0.0` 发布 main 分支中的所有内容，就能看到更新版本的应用镜像；由于在之前推送到 `main` 与打 tag 之间没有产生新提交，`sha-<number>` 也会落在更新的镜像上。

#### 集群配置

对于应用的 Kubernetes 资源，我们创建一个 Helm chart。在集群配置仓库的 charts 目录下，运行以下命令：

```
helm create <application-name>
```

```
  charts/<application-name>
    ├── .helmignore   # patterns to ignore when packaging Helm charts.
    ├── Chart.yaml    # information about your chart
    ├── values.yaml   # default values for your templates
    ├── charts/       # chart dependencies
    └── templates/    # template files
        └── tests/    # test files
```

#### 安装 Argo CD 与 Argo CD Image Updater

先搭建一个 Kubernetes 集群。本演示使用本地集群，通过 minikube 创建——也可以使用 `kind` 或 `k3s` 等其他工具。安装 minikube 之后，可以运行以下命令启动集群：

```
minikube start
```

下一步是在集群内搭建 Argo CD，可以通过运行以下命令完成：

```
kubectl create namespace argocd
```

```
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
```

为了访问运行中的 Argo CD 实例，我们可以使用端口转发连接到 API server，而无需暴露服务：

```
kubectl port-forward svc/argocd-server -n argocd 8080:443
```

系统会为 admin 账号生成一个初始密码，存储在名为 `argocd-initial-admin-secret` 的 secret 的 `password` 字段中。用它配合 `username` 值 `admin` 登录，并在「User Info」里修改该用户的密码。另一个更安全的选择是使用 SSO。

```
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d
```

此外，我们还要把 Argo CD Image Updater 安装到集群里；这也可以声明式地完成，我们会在接下来的段落中看到。

```
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj-labs/argocd-image-updater/stable/manifests/install.yaml
```

既然我们已经能访问 Argo CD 的界面，接下来看看 Argo CD Application 的配置。

#### Argo CD 认证

在配置 Argo CD 开始管理应用的 Kubernetes 资源之前，我们需要确保 Argo CD 能访问集群配置仓库。仓库信息存储在 secret 资源中。认证可以有不同的处理方式，但本演示使用 HTTPS。

`syntax`

```
apiVersion: v1
kind: Secret
metadata:
  name: <repository-name>
  namespace: argocd
  labels:
    argocd.argoproj.io/secret-type: repository
stringData:
  type: git
  url: https://github.com/<organization-or-username>/<repository-name>
  password: <github-pat>
  username: <github-username>
```

在声明式创建用于认证的 secret 之前，我们需要先创建 GitHub 个人访问令牌（PAT），它会被用在 secret 的 `password` 字段里。在个人资料导航栏进入 `Settings`。点击 `Developer settings` > `Personal access tokens` > `Fine-grained token` 与 `Generate new token`。设置一个 `token name`，例如 `argocd-repository-cluster-configuration`，并设置 `expiration`——我建议设为一年。

把 `Resource owner` 设为集群配置仓库所在的用户或组织。把 `Repository access` 设为『only select repositories』，并让它只访问集群配置仓库。最后，我们需要给令牌限定作用域的权限，为了让集成工作，需要以下权限：`Contents - Access: Read and write` 与 `Metadata - Access: Read-only`。

`./secret/cluster-configuration-repository.yaml`

```
apiVersion: v1
kind: Secret
metadata:
  name: blog-cluster-configuration
  namespace: argocd
  labels:
    argocd.argoproj.io/secret-type: repository
stringData:
  type: git
  url: https://github.com/amplication/bookstore-cluster-configuration
  password: <github-pat>
  username: levivannoort
```

用以下命令把这个 secret 应用到集群：

```
kubectl apply -f ./secret/cluster-configuration-repository.yaml
```

在 Argo CD 界面中查看 settings > repositories，可以看到对 GitHub 仓库的认证是否成功。现在我们应当可以在 Argo CD application 里使用这个仓库定义了。

#### Argo CD 配置

现在我们已能通过认证从 GitHub 获取集群配置仓库的内容。我们可以开始定义 Argo CD application，并开始管理应用的 Kubernetes 资源。这可以用命令式或声明式的方式完成。本演示用声明式配置 Argo CD application。来看下面这个清单：

`syntax`

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: <application-name>
  namespace: argocd
  finalizers:
    - resources-finalizer.argocd.argoproj.io
spec:
  project: default
  source:
    repoURL: https://github.com/<organization-name>/<repository-name>.git
    targetRevision: main
    path: charts/<application-name>
  destination:
    server: https://kubernetes.default.svc
    namespace: <application-name>
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
      allowEmpty: false
    syncOptions:
      - CreateNamespace=true
```

为了接入 Argo CD Image Updater，我们需要加上前面提到的那些 annotation。我们选择 `semver` 更新策略与 `argocd` 写回方式。由于所选的更新策略与写回方式都是默认值，我们不需要显式指定这两个 annotation。

添加以下 annotation：

```
argocd-image-updater.argoproj.io/image-list: bookstore=ghcr.io/amplication/bookstore-application
```

`example-application.yaml`

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: bookstore
  namespace: argocd
  annotations:
    argocd-image-updater.argoproj.io/write-back-method: argocd
    argocd-image-updater.argoproj.io/bookstore.update-strategy: semver
    argocd-image-updater.argoproj.io/image-list: bookstore=ghcr.io/amplication/bookstore-application
  finalizers:
    - resources-finalizer.argocd.argoproj.io
spec:
  project: default
  source:
    repoURL: https://github.com/amplication/bookstore-cluster-configuration.git
    targetRevision: main
    path: charts/bookstore
  destination:
    server: https://kubernetes.default.svc
    namespace: bookstore
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
      allowEmpty: false
    syncOptions:
      - CreateNamespace=true
```

用以下命令把这份配置应用到集群：

```
kubectl apply -f <manifest-name>.yaml
```

## 演示

创建 Argo CD application 之后，我们可以看到应用状态健康、正在集群中运行。由于我们的应用需要一个数据库才能运行，我们还为 postgresql 的 Helm chart 添加了一个依赖，以便在集群中运行数据库——因此在默认 Helm chart 的 Kubernetes 资源之外，还能看到一些额外的资源。

如果深入查看 `deployment` 对象，会看到该 deployment 当前使用的镜像 tag，也就是仓库中当前最新的发布版本——`v1.0.0`。

查看 Argo CD Image Updater 的日志，可以看到它已经识别出我们希望持续更新到最新语义化版本这件事。把 `log.level` 从默认的 `info` 设为 `debug`，就能获得更多信息，了解哪些镜像被纳入考虑、哪些不满足约束。

接着我们用一些改动更新应用，并以递增后的版本 `1.0.1` 再次发布组件：

工作流结束之后，这个更新的版本应当已经出现在镜像仓库里：

ArgoCD Image Updater 会按约束周期性检查镜像仓库是否有更新版本，并找到了 `v1.0.1` 镜像。

为了演示，我决定禁用自动同步策略。如你所见，Argo CD Image Updater 把镜像 tag 从 `v1.0.0` 改成了 `v1.0.1`。

{{< figure src="/images/posts/cncf/651-extending-gitops-effortless-continuous-integration-and-deployment-on-kubernetes/02-update-loop.svg"
    caption="扩展后的部署闭环：updater 只在「发现新版本 → 改写版本号」这一段介入，同步与收敛仍由 Argo CD 完成。" >}}

## 结论

我们成功配置好了这套扩展的 GitOps 设置。应用侧的任何改动，都应当通过向制品仓库输出一个容器镜像来体现，持续集成这一侧就此完成。之后，持续部署过程以解耦的方式启动：Argo CD Image Updater 在镜像仓库中发现更新的容器镜像，并更新应用中声明式定义的镜像 tag。这反过来触发 Argo CD 更新应用的 Kubernetes 资源，通过用新镜像 tag 更新 deployment 来提供更新版本的应用。

对这套演示设置的一个可行改进，是切换到 `git` 写回方式：它让整套设置更具可复现性，并有清晰的审计轨迹。

本演示中使用的应用是通过 [Amplication](https://amplication.com) 生成的，它让你可以可靠、安全且一致地生成生产就绪的后端服务。

> **注意**
> 在撰写本文时，Argo CD Image Updater 项目并不尊重 Argo CD 的回滚功能，因此它会把应用自动更新回镜像仓库中发现的最新版本。解决方案是临时关闭该应用的 Argo CD Image Updater 索引，并把 Helm chart 中的 `image.tag` 设为期望的版本。

## 总结

- **GitOps 缺的是「版本推进」这一环**：desired state 指向静态版本，镜像更新是仓库之外的事件，需要一个组件把它翻译成配置变更。
- **写回方式决定可审计性**：`argocd` 方式简单但伪持久，重同步即丢失；`git` 方式写入 `.argocd-source-<application-name>.yaml`，把变更变成可审计的提交。
- **策略选择的判据是 tag 语义**：`semver` 用于版本号有意义的镜像，`latest`/`name` 依赖构建时间或 tag 排序，只有 `digest` 才适用于可变 tag 的仓库。
- **配置面很小**：全部通过 `Application` 的 annotation 完成，流水线、镜像构建都不需要改动，这也是它容易接入的原因。
- **回滚是已知短板**：该组件不感知 Argo CD 的回滚，会自动把应用拉回最新镜像；绕法是暂停该应用的索引并把 `image.tag` 固定住。
