# 用 Helm 掌握 Argo CD Image Updater：一份完整配置指南

> 原文标题：Mastering Argo CD image updater with Helm: a complete configuration guide
> 原文链接：https://www.cncf.io/blog/2024/11/05/mastering-argo-cd-image-updater-with-helm-a-complete-configuration-guide/
> 发布日期：2024-11-05

---

## 核心要点

- Argo CD Image Updater 通过给 `Application` 打注解工作：`image-list` 声明镜像与版本约束，其余注解声明 Helm values 路径与更新策略。
- 支持四种更新策略：`semver`（默认）、`latest`、`digest`、`name`；`latest` 按**镜像构建时间**而非 push 时间排序，`name` 按字典序降序取最后一个。
- 两种 write-back 方式：`argocd`（默认，直接改 Application 资源）与 `git`（提交到应用仓库），生产环境推荐 `git`。
- 镜像仓库凭据有两种来源：`ext:/scripts/login.sh` 脚本（适合 ECR 动态 token）与 `secret:<ns>/<name>#<key>`（适合 GHCR 长期 token）。
- 必须同时开启 `serviceAccount.create` 与 `rbac.enabled`，否则 Image Updater 要么无权改资源、要么权限过宽。
- 上线前可用 `argocd-image-updater test` 子命令单独验证仓库访问、多架构镜像、semver 约束与凭据，不必先动注解。

## 导读

容器镜像更新这件事，手动做是「改一个 tag、提一次 PR、等一次同步」的重复劳动，全自动做又容易踩到「悄悄升到不兼容版本」的坑。Argo CD Image Updater 的定位就是在这两者之间找平衡：用注解声明「哪些镜像、允许多大范围的版本、怎么回写」，剩下的轮询与比对交给它。这篇文章从 Helm chart 的实际配置出发，依次讲清仓库凭据（ECR 脚本 / GHCR Secret）、RBAC 与 ServiceAccount、日志级别和 `test` 子命令，然后逐个演示四种更新策略的注解写法与对应的 Helm values 结构。适合已经跑着 Argo CD、想把「镜像升级」这最后一公里也纳入 GitOps 的团队直接照抄。

---

## 理解 Argo CD Image Updater

在现代 Kubernetes 环境里，管理容器镜像、确保应用始终跑在最新且最安全的版本上，是件相当费力的事。Argo CD Image Updater 简化了这个过程：它自动检查容器镜像的新版本，并相应地更新你的应用。与 Argo CD 无缝集成后，就能对 Kubernetes 工作负载实现完全自动化的更新。

Argo CD Image Updater 的妙处在于简单与灵活。你只需给 Argo CD 的 Application 资源打上注解，列出镜像清单并定义版本约束，剩下的重活就交给 Image Updater。它会定期向容器仓库轮询新的镜像版本，检查是否满足指定的约束，然后自动更新你的应用。

它还提供了一系列进阶能力，例如支持基于 Helm 与 Kustomize 的应用、多种更新策略（semver、latest、name、digest）、与私有容器仓库的无缝集成。此外它支持并行更新、支持用自定义 matcher 过滤 tag，因而高度可定制，既能用于小规模也能用于大规模 Kubernetes 环境。

> 💡 **译注**：Image Updater 不是 Argo CD 的内置组件，而是一个独立部署的控制器进程，通过监听 `Application` 上的注解来决定「管哪些应用」。它自己不改集群里的工作负载，只负责把「镜像该是哪个 tag」这件事写回到 Argo CD 能看见的地方，真正执行 rollout 的仍然是 Argo CD 的 sync 流程——这就是为什么它有 `argocd` 和 `git` 两种回写方式可选。

下图是这个闭环的形状：

{{< figure src="/images/posts/cncf/1009-mastering-argo-cd-image-updater-with-helm-a-complete-configuration-guide/01-flow.svg"
    caption="Argo CD Image Updater 的工作闭环：轮询仓库拿到新 tag，按策略筛选后回写，再由 Argo CD 同步到工作负载。" >}}

## 使用场景与它解决的问题

- **让镜像自动保持最新**：对于频繁发布新镜像的团队，人工跟踪和更新镜像会造成效率损失与停机。Argo CD Image Updater 通过自动化整个镜像更新流程来解决这个问题。
- **版本控制与稳定性**：有时团队希望坚持某种版本模式（比如 semver），或者确保只接受稳定版。借助 Argo CD Image Updater 可配置的策略，这类规则很容易落地，应用始终跑在期望的版本上。
- **高效的 GitOps 工作流**：通过与 Argo CD 集成，变更可以被写回 Git，维持 GitOps 赖以成立的声明式模型，确保应用状态与版本始终和事实源一致。

无论你跑的是简单工作负载，还是在多个环境里管理复杂部署，Argo CD Image Updater 都提供了一条精简的路径来自动化镜像更新、降低运维开销，并确保应用始终运行在最新、最安全的版本上。

## 配置与安装

在这个示例实现里，我们使用官方的 argocd-image-updater Helm chart，地址是：<https://github.com/argoproj/argo-helm/tree/main/charts/argocd-image-updater>

它作为一个 Argo CD 应用，部署在与 Argo CD 相同的集群和命名空间中：

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: argocd-image-updater
  namespace: argocd
spec:
  destination:
    namespace: argocd
    server: https://kubernetes.default.svc
  project: 'applications'
  source:
    helm:
      valueFiles:
      - ../argocd-image-updater/values.yaml
    path: helm/argocd-image-updater
    repoURL: https://gitlab.org.com/demo.git
    targetRevision: HEAD
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
      allowEmpty: false
    syncOptions:
  revisionHistoryLimit: 3
```

接下来看 values 文件，我们会逐一讨论其中一些必需的配置项。这些选项对服务的正常功能与部署至关重要。

**镜像仓库（Registries）**

这里配置我们要用的容器仓库。Argo CD Image Updater 支持绝大多数实现了 Docker Registry v2 API 的容器仓库（公有与私有），并已在 Docker Hub、Docker Registry v2 参考实现（本地部署）、Red Hat Quay、JFrog Artifactory、GitHub Container Registry、GitHub Packages Registry、GitLab Container Registry 和 Google Container Registry 上测试过。

下面的示例里，我们配置两个使用最广的容器仓库——Amazon Elastic Container Registry (ECR) 与 GitHub Container Registry (GHCR)。在我们的场景中用的是私有仓库，以确保镜像存储与访问控制的安全性。

Amazon Elastic Container Registry (ECR) 的配置：

```
registries:
  - name: ECR
    api_url: https://000000000000.dkr.ecr.eu-west-1.amazonaws.com
    prefix: 000000000000.dkr.ecr.eu-west-1.amazonaws.com
    ping: yes
    insecure: false
    credentials: ext:/scripts/login.sh
    credsexpire: 10h
```

对于 Amazon Elastic Container Registry，可以通过一个执行 API 调用、获取所需凭据的脚本来完成认证。在 values 文件里，我们可以把这个脚本放进 `authScripts` 段：

```
authScripts:
  # -- Whether to mount the defined scripts that can be used to authenticate with a registry, the scripts will be mounted at `/scripts`
  enabled: true
  # -- Map of key-value pairs where the key consists of the name of the script and the value the contents
  scripts:
    login.sh: |
      #!/bin/sh
      aws ecr --region "eu-west-1" get-authorization-token --output text --query 'authorizationData[].authorizationToken' | base64 -d
```

这个脚本由 Pod 执行，负责获取 ECR 的授权 token。我们用的是挂在 EKS 节点组上的一个 role，其中包含 AWS 托管策略 `AmazonEC2ContainerRegistryReadOnly`。该策略允许调用 `GetAuthorizationToken` API：

```
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "ecr:GetAuthorizationToken",
                "ecr:BatchCheckLayerAvailability",
                "ecr:GetDownloadUrlForLayer",
                "ecr:GetRepositoryPolicy",
                "ecr:DescribeRepositories",
                "ecr:ListImages",
                "ecr:DescribeImages",
                "ecr:BatchGetImage",
                "ecr:GetLifecyclePolicy",
                "ecr:GetLifecyclePolicyPreview",
                "ecr:ListTagsForResource",
                "ecr:DescribeImageScanFindings"
            ],
            "Resource": "*"
        }
```

（原文的这段 IAM 策略代码块在 `Resource` 之后即结束，省略了 JSON 收尾的 `]` 与 `}`，译文保持原样未做补全。）

GitHub Container Registry 的配置：

```
registries:
  - name: GitHub Container Registry
    api_url: https://ghcr.io
    prefix: ghcr.io
    ping: yes
    credentials: secret:argocd/ghcr-secret#token
```

在仓库认证上，我们在 `credentials` 段使用了一个 Kubernetes Secret。`#token` 部分指的是 Secret 里具体的 key（通常存放个人访问令牌或认证令牌）。该 token 至少需要 `read:packages` 权限。下面是需要在 argocd 命名空间中应用的 Secret 清单：

```
apiVersion: v1
kind: Secret
metadata:
  name: ghcr-secret3
  namespace: argocd
stringData:
  token: user_name:access_token
```

**启用 ServiceAccount 与 RBAC 创建：**

```
rbac:
  # -- Enable RBAC creation
  enabled: true

serviceAccount:
  # -- Specifies whether a service account should be created
  create: true
  # -- Annotations to add to the service account
  annotations: {}
  # -- Labels to add to the service account
  labels: {}
  # -- The name of the service account to use.
  # If not set and create is true, a name is generated using the fullname template
  name: ""
```

ServiceAccount 为 Argo CD Image Updater 提供了必要的身份，使其能通过认证与 Kubernetes API 交互，从而修改 Deployment 清单或 Helm chart（例如修改容器镜像 tag）。

RBAC 确保 Argo CD Image Updater 只被授予它需要的权限，通过限制其访问范围、缩小攻击面来帮助保护集群。

如果两者都未启用，Argo CD Image Updater 要么缺少修改 Kubernetes 资源的权限（无法更新你的应用），要么权限过宽（构成安全风险）。

在默认安装场景下，即 Argo CD Image Updater 安装到 `argocd` 命名空间时，无需为它访问 Kubernetes API 做额外配置。如果你的 Argo CD 安装在 `argocd` 之外的命名空间，则需要调整 RoleBinding，把它绑定到正确命名空间里的 ServiceAccount。

**日志级别：**

```
# -- Argo CD Image Update log level
  logLevel: "debug"
```

把 Argo CD Image Updater 的 values 文件里日志级别从 `info` 改成 `debug`，在你需要更深入了解系统行为的场景下是有益的。

**Argo CD Image Updater 二进制：**

`argocd-image-updater` 二进制（尤其是 `test` 子命令）提供了一系列测试能力，包括在给 Argo CD 应用配置注解之前，先测试仓库访问、多架构镜像、semver 约束、更新策略与凭据。它存在于 `argocd-image-updater` Pod 内，也可以在本地安装。以下是 `argocd-image-updater test` 命令的选项：

```
Flags:
      --allow-tags string             only consider tags in registry that satisfy the match function
      --credentials string            the credentials definition for the test (overrides registry config)
      --disable-kubernetes            whether to disable the Kubernetes client
      --disable-kubernetes-events     Disable kubernetes events
  -h, --help                          help for test
      --ignore-tags stringArray       ignore tags in registry that match given glob pattern
      --kubeconfig string             path to your Kubernetes client configuration
      --loglevel string               log level to use (one of trace, debug, info, warn, error) (default "debug")
      --platforms strings             limit images to given platforms (default [linux/amd64])
      --rate-limit int                specificy registry rate limit (overrides registry.conf) (default 20)
      --registries-conf-path string   path to registries configuration
      --semver-constraint string      only consider tags matching semantic version constraint
      --update-strategy string        update strategy to use, one of: semver, latest) (default "semver")
```

## 更新方法

Argo CD Image Updater 支持两种把新镜像版本传递给 Argo CD 的回写方式：

- `argocd`：视配置而定，通过 Kubernetes 或 Argo CD API 直接修改 Argo CD 的 Application 资源。
- `git`：在应用仓库中创建一个 Git commit，写入更新后的镜像信息。

回写方式及其配置是按应用逐个设置的，不同方式还有各自额外的配置项。本文的示例都使用 `argocd` 更新方式，它是默认方式，无需进一步配置。在生产环境中，建议使用 `git` 更新方式，把 Argo CD Image Updater 所做的变更持久化到 Git 仓库里。

{{< figure src="/images/posts/cncf/1009-mastering-argo-cd-image-updater-with-helm-a-complete-configuration-guide/02-write-back.svg"
    caption="两种 write-back 方式对比：argocd 直接改 Application 资源（快但不持久），git 提交到应用仓库（可审计、符合 GitOps）。" >}}

## 更新策略

更新策略规定了 Argo CD Image Updater 如何识别可用于更新的新镜像版本。它支持多种跟踪与更新已配置镜像的策略。每个镜像可以有自己的更新策略，默认是 `semver`。

当前支持的更新策略有：

- `semver`：基于语义化版本（semantic versioning）更新。
- `latest`：更新到仓库中最近构建的镜像。
- `digest`：按 tag 的 SHA digest 更新到该 tag 的最新版本。
- `name`：按字典序对 tag 排序，更新到「最大」的那一个。

下面的示例展示如何给 Argo CD 应用打注解以启用 Argo CD Image Updater，并覆盖全部更新策略。我们用一个 umbrella Helm chart 来部署示例应用。对于 manifest 中含多个镜像、或使用 `image.name`、`image.tag` 之外的参数来定义镜像的 Helm 应用，你需要先在镜像声明里配置一个 `<image_alias>`。这个别名用于标识镜像，让 Argo CD Image Updater 能识别它：

```
argocd-image-updater.argoproj.io/image-list: "<image_alias>=<some/image>"
```

> 💡 **译注**：`<image_alias>` 之所以必要，是因为 Helm chart 里的 values 路径是任意的——同一个 chart 可能把镜像写成 `app.image.repository`，也可能拆成 `backend.image` 加 `frontend.image`。Image Updater 无法自动猜出哪个字段对应哪个镜像，所以要求你用别名做一层间接映射，再用 `<alias>.helm.image-name` 和 `<alias>.helm.image-tag` 两个注解把别名指向具体的 values 路径。

**semver 更新策略：**

这是默认的更新策略。通过 semver 策略，Argo CD Image Updater 处理的是按语义化版本格式打 tag 的镜像。tag 应包含符合 semver 的标识符，结构为 `X.Y.Z`，其中 X、Y、Z 都是整数。可以带可选的 `v` 前缀（例如 `vX.Y.Z`），两种格式被视为等价。在第一个示例中我们逐条解释了每个注解，因为后面所有示例都会复用其中一部分 semver 策略的注解。

示例注解：

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: sampleapp
  namespace: argocd
  annotations:
    argocd-image-updater.argoproj.io/image-list: "sampleapp=0.dkr.ecr.eu-west-1.amazonaws.com/sampleapp:v1.2.x"
    argocd-image-updater.argoproj.io/sampleapp.helm.image-name: "sampleapp.deployment.image.repository"
    argocd-image-updater.argoproj.io/sampleapp.helm.image-tag: "sampleapp.deployment.image.tag"
    argocd-image-updater.argoproj.io/sampleapp.update-strategy: "semver"
    argocd-image-updater.argoproj.io/pull-policy: Always
    argocd-image-updater.argoproj.io/write-back-method: argocd
```

`image-list`——如前所述，这个注解让 Argo CD Image Updater 接管该应用；值里我们用 `sampleapp` 作为别名，并指定镜像及其 tag。

`image-name`——通过 Helm values 路径指定镜像名，这里指向镜像仓库地址。

`image-tag`——通过 Helm values 路径指定镜像 tag。

`update-strategy`——声明期望的更新策略。

`pull-policy`——指定拉取策略，本例中我们总是取最新版本。

> 💡 **译注**：本文示例里的 `pull-policy: Always` 容易被误读成「每次都重新拉镜像」，其实它与 `update-strategy` 是两件事：`pull-policy` 只影响 Pod 启动时是否忽略本地缓存去仓库取，而「要不要换 tag」是 `update-strategy` 决定的。真正让更新生效的，是 Image Updater 把新 tag 写回 manifest 后触发的滚动更新。

`write-back-method`——指定 Argo CD Image Updater 的回写方式。

在这个场景里，我们用了语义化版本约束 `v1.2.x`。这意味着 Argo CD Image Updater 会查找所有匹配 `v1.2.x` 模式的镜像 tag。语义化版本里的 `x` 起通配符作用，因此更新器会接受 `v1.2` 系列中任意补丁级版本（例如 `v1.2.1`、`v1.2.5`、`v1.2.9` 等）。

下面是我们为 sampleapp 使用的 Helm values 文件的一部分，它与上面的注解相呼应：

```
sampleapp:
  appId: sampleapp
  deployment:
    enabled: true
    image:
      repository: "000000000000.dkr.ecr.eu-west-1.amazonaws.com/sampleapp"
      tag: "v1.2"
      digest: true
      pullPolicy: "Always"
```

**latest 更新策略：**

Argo CD Image Updater 可以更新到构建日期最新的镜像，即使 tag 是任意的（比如 Git commit SHA 或随机字符串）。它关注的是**构建日期**，而不是镜像被打 tag 或推送到仓库的时间。如果多个 tag 的构建日期相同，更新器会按字典序降序排列这些 tag，并选中最后一个。

示例注解：

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: sampleapp
  namespace: argocd
  annotations:
    argocd-image-updater.argoproj.io/image-list: "sampleapp=0.dkr.ecr.eu-west-1.amazonaws.com/sampleapp"
    argocd-image-updater.argoproj.io/sampleapp.helm.image-name: "sampleapp.deployment.image.repository"
    argocd-image-updater.argoproj.io/sampleapp.update-strategy: "latest"
    argocd-image-updater.argoproj.io/pull-policy: Always
    argocd-image-updater.argoproj.io/write-back-method: argocd
```

在这个场景里不需要指定 `image-tag`。但如果我们只想允许特定 tag 参与更新，可以用 `argocd-image-updater.argoproj.io/myimage.allow-tags:` 注解，例如只允许 `latest` 和 `master`：

```
argocd-image-updater.argoproj.io/myimage.allow-tags: latest, master
```

也可以用 `ignore-tags` 注解忽略它们：

```
argocd-image-updater.argoproj.io/myimage.ignore-tags: latest, master
```

下面是我们为 sampleapp 使用的 Helm values 文件的一部分，它与上面的注解相呼应：

```
sampleapp:
  appId: sampleapp
  deployment:
    enabled: true
    image:
      repository: "000000000000.dkr.ecr.eu-west-1.amazonaws.com/sampleapp"
      tag: "latest" #in this case tag will be ignored
      digest: true
      pullPolicy: "Always"
```

**digest 更新策略：**

这种更新策略监视仓库中指定的 tag 是否发生变化，并在检测到与上一状态不同时，用镜像的 SHA digest 来更新。该 tag 必须在镜像清单里定义为版本约束。它适合跟踪可变 tag，例如 CI 系统生成的 `latest` 或环境专属 tag（`dev`、`stage`、`prod` 等）。

示例注解：

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: sampleapp
  namespace: argocd
  annotations:
    argocd-image-updater.argoproj.io/image-list: "sampleapp=0.dkr.ecr.eu-west-1.amazonaws.com/sampleapp:latest"
    argocd-image-updater.argoproj.io/sampleapp.helm.image-name: "sampleapp.deployment.image.repository"
    argocd-image-updater.argoproj.io/sampleapp.helm.image-tag: "sampleapp.deployment.image.tag"
    argocd-image-updater.argoproj.io/sampleapp.update-strategy: "digest"
    argocd-image-updater.argoproj.io/pull-policy: Always
    argocd-image-updater.argoproj.io/write-back-method: argocd
```

下面是我们为 sampleapp 使用的 Helm values 文件的一部分，与上面的注解相呼应——这里的关键是 tag 要写成如下格式：

`tag: "tag_name@sha256"`：

```
sampleapp:
  appId: sampleapp
  deployment:
    enabled: true
    image:
      repository: "000000000000.dkr.ecr.eu-west-1.amazonaws.com/sampleapp"
      tag: "latest@sha256:ef8049179764ee395542a9895dbc3e326b6526116672aea568cfb0a33c0912af"
      digest: true
      pullPolicy: "Always"
```

**name 更新策略：**

这种更新策略按字典序降序排列镜像 tag，选出最后一个用于更新。它适合用 calver 版本号（例如 `YYYY-MM-DD`）或类似 tag 跟踪镜像的场景。默认会考虑仓库中所有 tag，但你可以配置它来限制哪些 tag 有资格参与更新。

示例注解：

```
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: sampleapp
  namespace: argocd
  annotations:
    argocd-image-updater.argoproj.io/image-list: "sampleapp=0.dkr.ecr.eu-west-1.amazonaws.com/sampleapp:latest"
    argocd-image-updater.argoproj.io/sampleapp.helm.image-name: "sampleapp.deployment.image.repository"
    argocd-image-updater.argoproj.io/sampleapp.update-strategy: "name"
    argocd-image-updater.argoproj.io/myapp.allow-tags: regexp:^[0-9]{4}-[0-9]{2}-[0-9]{2}-stable$
    argocd-image-updater.argoproj.io/pull-policy: "Always"
    argocd-image-updater.argoproj.io/write-back-method: "argocd"
```

在这个例子中，假设我们有这些 tag：`2024-09-30-stable`、`2024-09-30-beta`、`2024-10-01-beta`、`2024-10-01-stable`、`master`、`latest`——Argo CD Image Updater 只会考虑以 `-stable` 结尾的 tag，按字典序排序后选中 `2024-10-01-stable` 用于更新。

下面是我们为 sampleapp 使用的 Helm values 文件的一部分，与上面的注解相呼应：

```
sampleapp:
  appId: sampleapp
  deployment:
    enabled: true
    image:
      repository: "000000000000.dkr.ecr.eu-west-1.amazonaws.com/sampleapp"
      tag: "2024-09-30-stable" #will be ignored in this case
      digest: true
      pullPolicy: "Always"
```

完成上述配置、选定最合适的更新策略之后，我们可以在 UI 里查看 Argo CD 应用的参数。

可以看到，新镜像版本被推送到 ECR 之后，镜像 tag 的原值被 Argo CD Image Updater 改掉了，新镜像也完成了部署！

总之，Argo CD Image Updater 是一个强大的工具，能增强 Kubernetes 环境中的持续交付流程。自动化容器镜像更新不仅让部署更顺畅，也降低了手动更新带来的人为错误风险。

此外，它的灵活性允许开发者按自己的工作流定制更新规则，确保只应用必要的更新。这最终带来更高的应用可靠性与性能。

参考：<https://argocd-image-updater.readthedocs.io/en/stable/>

---

## 总结

- **注解就是全部配置面**：`image-list` + `<alias>.helm.image-name` / `image-tag` + `update-strategy` + `write-back-method`，四类注解决定了某个应用的更新行为；少写 `helm.image-tag` 就是让 Image Updater 自己挑 tag。
- **策略选择取决于发布习惯**：跟着 release 线走的团队用 `semver`（`v1.2.x` 这类约束最实用）；tag 是 SHA 或随机串用 `latest`；CI 用环境名打可变 tag 用 `digest`；calver 或日期式 tag 用 `name` 并配 `allow-tags` 正则收窄范围。
- **凭据两种形态别混用**：ECR 这类短期 token 走 `ext:/scripts/login.sh` 加 `credsexpire`（示例里是 `10h`），GHCR 这类长期 PAT 走 `secret:argocd/ghcr-secret#token`，且 token 至少要有 `read:packages`。
- **RBAC 开一半等于没开**：只建 ServiceAccount 不建 RBAC 会因缺权限而更新失败，只建 RBAC 不建 ServiceAccount 则绑定不上；Argo CD 不在 `argocd` 命名空间时还要手工改 RoleBinding。
- **先 `test` 再打注解**：`argocd-image-updater test` 可以独立验证仓库连通性、多架构与 semver 约束，把「策略配错才发现」的成本前移。
- **生产用 `git` 回写**：`argocd` 方式改的是集群内对象，Git 里看不到痕迹；一旦 Argo CD 重新从 Git sync，这次更新就可能被覆盖回去。
