# 从 Kubernetes Dashboard 迁移到 Headlamp：分步指南

> 原文标题：Kubernetes Dashboard to Headlamp: A Step-by-Step Guide
> 原文链接：https://kubernetes.io/blog/2026/07/13/kubernetes-dashboard-to-headlamp/
> 发布日期：2026-07-13
> 原文作者：Vincent T.（Microsoft）

---

## 核心要点

- 两者的根本差异在**身份模型**：Kubernetes Dashboard 只能跑在集群内、靠 service account token 登录；Headlamp 读 `kubeconfig`，可以跑在桌面或集群内，跟随用户身份而不跟随集群。
- 迁移前先记录基线：用哪些集群、哪些 namespace、最常做什么操作、现在怎么登录（哪个 service account、哪些 RBAC 绑定），再用 `kubectl config current-context` 与 `kubectl get nodes` 确认 kubeconfig 可用。
- 推荐**并行上线**：先装 Headlamp 让大家试用，Dashboard 保留一段时间，团队适应后再移除；共享集群上这比一次性切换安全。
- 集群内部署用 Helm 三行即可（`helm repo add headlamp ...` → `kubectl create namespace headlamp` → `helm install`），共享访问要配 ingress + OIDC，回调路径固定为 `/oidc-callback`。
- 最常见的两个故障：桌面端「看不到集群」（kubeconfig 不在默认位置，用 `KUBECONFIG` 指定），以及「OIDC 重定向后登录失败」（ingress 未转发 `X-Forwarded-Proto`，导致回调 URL 变成 `http`）。
- 最大的行为变化是**从表单改为 apply YAML**：Headlamp 不提供 Dashboard 那种多步部署向导，而是让你直接贴 manifest，这更贴合 Git + CI/CD + GitOps 的实际流程。

## 导读

Kubernetes Dashboard 已不再是社区推荐的默认 UI，Headlamp 接过了这个位置。但迁移不只是换个地址：登录方式从粘贴 token 变成 kubeconfig（或 SSO），创建资源从填表单变成 apply YAML，多集群从特例变成常态。这篇指南按「先搞清差异 → 迁移前检查 → 选运行形态 → 安装 → 认证与 RBAC → 多集群 → 资源浏览 → YAML 部署 → 调试 → 移除 Dashboard → 验收」的顺序，给出每一步的具体命令与判断标准。读完你能拿到一份可以在共享集群上照着做的清单，包括最容易踩的两个坑的定位方法。

---

## 1. 开始之前：先弄清什么在变

Kubernetes Dashboard 和 Headlamp 都展示集群里跑着什么，但工作方式不同。Headlamp 跑在桌面时，用你现有的 kubeconfig 连接一个或多个集群，并且可以用插件扩展；Headlamp 跑在集群内时，用 Kubernetes ServiceAccount 访问 API 并遵循 RBAC 规则。相比之下，Kubernetes Dashboard 只能跑在集群内，且始终依赖 service account token。早点理解这些模型，有助于选对部署形态和权限。

### 1.1 Kubernetes Dashboard 是怎么工作的

Dashboard 是跑在你集群里的一个 Web 应用。

- 你把它装在集群里，通常用 Helm。
- 通常每个集群跑一个 Dashboard。
- 经常用 `kubectl port-forward` 或 ingress 访问它。
- 你用 Bearer token 登录，这个 token 常常来自 service account。
- 它包含帮你创建资源的表单。
- 导航主要依赖表格与列表。

它给人的感觉是：一个和集群住在一起的 UI。

### 1.2 Headlamp 是怎么工作的

Headlamp 更像一个带 UI 的 Kubernetes 客户端。

- 它既能跑在你的桌面，也能跑在集群里。
- 它像 kubectl 一样读你的 kubeconfig。
- 它可以在一处展示多个集群。
- 创建或修改资源时，它更偏好 YAML。
- 它包含列表视图和一个可视化 map。
- 你可以用插件添加功能。

Headlamp 是一个跟随你身份的 UI，而不是跟随某个集群的 UI。

### 1.3 什么保持不变

很多工作流会让你觉得熟悉：

- 浏览工作负载与资源
- 按 namespace 过滤
- 查看 YAML、事件与状态
- 查看日志
- 执行你的 RBAC 允许的动作

### 1.4 什么变了

有几处会感觉不同：

- 登录从粘贴 token 变成 kubeconfig（有时加上 SSO）。
- 创建资源从填表单变成「apply YAML」。
- 多集群变成常态，而不再是特殊情况。
- map 视图帮你看出资源之间如何连接。

## 2. 迁移前检查清单

这份清单帮你避免切换过程中的意外。它确保 Headlamp 能用上你已经在 Kubernetes 里信任的同一套身份与权限，也让你在关掉 Dashboard 之前，有一个快速验证迁移成功的方法。

### 2.1 写下你现在用的是什么

把这些基本项列出来：

- 你用哪些集群（dev、staging、prod）
- 你最常碰哪些 namespace
- 你最常做什么（查看、编辑、扩缩、删除、调试）
- 你现在怎么访问 Dashboard（port-forward 还是 ingress）
- 你怎么登录（service account token，以及对应的哪些 RBAC 绑定）

这就是你的基线。

### 2.2 确认 kubeconfig 可用

Headlamp 使用 kubeconfig，尤其是在桌面端。安装任何东西之前，先确认你的能用。

运行：

```
kubectl config current-context
```

然后试试：

```
kubectl get nodes
```

如果列不出节点，就在你有权限的 namespace 里测试：

```
kubectl get pods -n <namespace>
```

> 💡 **译注**：伪标签 `<namespace>` 是占位符，实际执行时要替换成真实的 namespace 名，尖括号本身不是 shell 语法。这条检查的意义在于：Headlamp 不引入自己的授权模型，它用的就是 kubeconfig 里的凭据和 API server 的 RBAC 判定。所以 `kubectl` 能读到的，Headlamp 就能读到；`kubectl` 被拒的，Headlamp 也一样被拒——迁移不会带来新的权限面，也不会自动帮你降权。

如果这些命令能跑通，Headlamp 就能使用同一套身份和 RBAC。

### 2.3 挑一个上线方案

不必着急。多数团队从下面两种里选一种：

**并行上线（推荐）**

- 安装 Headlamp
- 让同事们试用
- 短期内继续保留 Dashboard
- 团队准备好之后再移除 Dashboard

**一次性切换**

- 安装 Headlamp
- 切换文档与链接
- 随后不久就移除 Dashboard

对共享集群来说，并行上线更安全。

### 2.4 决定 Headlamp 跑在哪里

两种方式都行，很多团队两个都用。

**桌面**

- 用你的 kubeconfig
- 不占用集群资源
- 不需要 port-forward
- 多集群开箱即用

**集群内**

- 适合共享的浏览器访问
- 可以像其他集群应用一样被管理
- 常常和 ingress 与 SSO 搭配

### 2.5 记下可选依赖

这些很常见，可以之后再处理。

- `metrics-server`（用于 CPU 与内存图表）
- ingress（用于集群内的 URL）
- OIDC / SSO（用于浏览器登录）
- 清理旧的 Dashboard service account 与 RBAC

## 3. 选择 Headlamp 跑在哪里（桌面还是集群内）

Headlamp 既能跑在你的桌面，也能跑在集群里。两种都可用，但适合不同需求。桌面是最快的起步方式，因为它用你的 kubeconfig，且不在集群里运行。当你需要一个共享 URL、并希望平台团队管理升级和访问时，集群内最合适。

### 方案 A：桌面（用户自理）

桌面版 Headlamp 跑在每个用户自己的机器上。它读的就是你配合 kubectl 使用的那份 kubeconfig。这样访问权限就与每个用户的身份和 RBAC 绑定在一起。

**团队为什么选它**

- 没有需要部署或暴露的集群内服务。
- 不占用集群的 CPU 或内存。
- 使用你的 kubeconfig 与 RBAC。
- 一个应用里就能管多个集群。
- 日常使用不需要 port-forward。

### 方案 B：集群内（共享访问最佳）

集群内版 Headlamp 作为一个 Kubernetes 工作负载安装（通常用 Helm）。这让集群管理员能像管理其他集群内应用一样管理它。

- 集群管理员通过 Helm chart 和标准 Kubernetes 工具管理安装、升级与配置。
- 管理员控制 ingress，并可以为共享访问配置 OIDC 登录。
- 它支持团队环境下的共享使用。

下面的对比概括了这两种形态的取舍：

{{< figure src="/images/posts/kubernetes/748-kubernetes-dashboard-to-headlamp/01-deploy-models.svg" caption="桌面版跟随每个用户的 kubeconfig 与 RBAC，不占集群资源；集群内版以 ServiceAccount 身份运行，需要 ingress + OIDC 才能给多用户共享。" >}}

## 4. 安装 Headlamp（桌面与集群内）

本节让 Headlamp 跑起来。按你在第 3 节选定的路径走。

### 4.1 桌面安装（最快的起步方式）

在你的机器上安装 Headlamp，然后像打开其他应用一样打开它。Headlamp 会读你的 kubeconfig，并使用与 kubectl 相同的身份和 RBAC 规则。

**Windows**

用 WinGet 安装：

```
winget install headlamp
```

或者用 Chocolatey：

```
choco install headlamp
```

**macOS**

用 Homebrew 安装：

```
brew install --cask headlamp
```

**Linux**

用 Flatpak（Flathub）安装：

```
flatpak install flathub io.kinvolk.Headlamp
```

**快速检查**

1. 启动 Headlamp。
2. 确认你能看到一个集群 context。
3. 打开一个你有权限的 namespace，确认能列出工作负载。Headlamp 只会显示你的 RBAC 允许的动作。

### 4.2 集群内安装（共享访问）

当你想要一个由平台团队管理的共享 UI 时，走这条路径。Headlamp 支持用 Helm 或 YAML manifest 做集群内部署。

**用 Helm 安装**

添加仓库并更新：

```
helm repo add headlamp https://kubernetes-sigs.github.io/headlamp/
helm repo update
```

创建 namespace（示例）：

```
kubectl create namespace headlamp
```

安装 chart：

```
helm install headlamp headlamp/headlamp --namespace headlamp
```

**用 YAML manifest 安装（可选）**

Headlamp 也提供了可以直接 apply、再按需调整的 YAML manifest。

**检查安装**

确认 Pod 在运行：

```
kubectl get pods -n headlamp
```

确认 Service 存在：

```
kubectl get svc -n headlamp
```

**访问它（两种常见方式）**

*用 port-forward 快速测试*

这是验证服务是否工作的最快方式：

```
kubectl port-forward -n headlamp svc/headlamp 8080:80
```

然后打开：http://localhost:8080

*用 ingress 做共享访问*

如果你想要一个稳定 URL，就把 Service 通过你的 ingress controller 暴露出去。具体的 ingress YAML 取决于你的环境。Headlamp 的 OIDC 回调 URL 是你的对外 URL 加上 `/oidc-callback`，因此 ingress 与 TLS 配置会直接影响它。

### 4.3 更新 Headlamp

更新方式取决于你怎么装的。包管理器会原地升级；DMG 或 EXE 安装则需要重新安装新版本。

**macOS**

如果你用 Homebrew 安装，运行：

```
brew upgrade headlamp
```

如果你用 DMG 安装，下载最新的 DMG，把 Headlamp 拖进 `/Applications` 覆盖旧版本。DMG 安装不会自动升级。

**Windows**

如果你用 WinGet 安装，运行：

```
winget upgrade headlamp
```

如果你用 Chocolatey 安装，运行：

```
choco upgrade headlamp
```

如果你用 EXE 安装，下载最新的安装程序并重新运行。EXE 安装不会自动升级。

**Linux**

如果你用 Flatpak 安装，运行：

```
flatpak update io.kinvolk.Headlamp
```

如果你用 AppImage 安装，下载最新的 AppImage，改为运行那个文件。

如果你用 tarball 安装，下载最新的 tarball，解压，然后运行新的 headlamp 二进制。

### 4.4 集群内访问的注意事项（保证安全）

把集群内的 UI 当作任何其他面向集群的服务来对待。启用 TLS、限制谁能访问它，并依靠 Kubernetes 的认证与 RBAC 控制用户能做什么。

## 5. 认证与 RBAC

Headlamp 和 kubectl 一样使用 Kubernetes API。谁可以做什么仍然由你的集群决定。Headlamp 只显示你的身份被允许执行的动作。

本节覆盖两种形态：桌面与集群内。

### 5.1 桌面：使用 kubeconfig

在桌面端，Headlamp 读你的 kubeconfig，使用你配合 kubectl 使用的同一套凭据。没有单独需要管理的 token 登录流程。

**第 1 步：确认你的 kubeconfig 可用**

运行：

```
kubectl config current-context
```

然后测试访问：

```
kubectl get nodes
```

如果列不出节点，就测试一个有权限的 namespace：

```
kubectl get pods -n <namespace>
```

如果这些命令能跑通，你的 kubeconfig 和凭据对 Headlamp 同样有效。

**第 2 步：（如有需要）把 Headlamp 指向正确的 kubeconfig**

Headlamp 可以使用默认的 kubeconfig 路径，也可以使用自定义文件路径。你可以设置 `KUBECONFIG` 来指定某个文件。

示例：

```
KUBECONFIG=/path/to/config headlamp
```

你也可以同时使用多个 kubeconfig 文件。在 Unix 系统上用 `:` 分隔路径，在 Windows 上用 `;` 分隔。

**UI 里会怎样**

Headlamp 会适应你的 RBAC 权限。如果你没有编辑或删除某个资源的权限，Headlamp 就不会提供这些动作。

### 5.2 集群内：共享访问需要登录方案

集群内的 Headlamp 由许多用户共享，你需要一个清晰的登录与访问方案。Headlamp 支持 OpenID Connect（OIDC）来做「Sign in」流程。

你通常会从以下模式中选一个：

- **A.** 给 Headlamp 配置 OIDC（内置）。
- **B.** 在 Headlamp 前面放一层认证（企业中常见）。

**A. 内置 OIDC（Headlamp）**

要使用 OIDC，Headlamp 需要：

- Client ID
- Client secret
- Issuer URL
- （可选）scopes

你的 OIDC provider 还必须允许 Headlamp 的回调 URL。回调地址是你的 Headlamp URL 加上：

- `/oidc-callback`

示例：

- `https://headlamp.example.com/oidc-callback`

**ingress 注意事项**

如果 Headlamp 在 ingress 或负载均衡器后面，确保它们转发 `X-Forwarded-Proto`。如果不转发，Headlamp 可能生成 `http` 而不是 `https` 的回调 URL，这会破坏登录。

**B. 在 Headlamp 前面加认证层**

有些团队用 identity-aware proxy 或平台认证系统保护 Headlamp。这样能让登录体验在各工具之间保持一致。Headlamp 文档里有一个使用 OpenUnison 的示例，它可以用加固过的默认配置部署 Headlamp，并与身份提供方集成。

### 5.3 RBAC：坚持最小权限

Kubernetes 的安全起点是 API 认证与授权（RBAC）。Headlamp 遵守这些规则。

实务建议：

- 从仍能让用户完成工作的最低权限开始。
- 如果 Dashboard 原来用的是高权限 service account token，计划在迁移后移除或收紧那个访问。
- 对集群内形态，把 UI 当作任何其他端点对待：用 TLS，并限制网络访问。

### 5.4 快速排障

**桌面：「我看不到我的集群」**

你的 kubeconfig 可能不在默认位置。用 `KUBECONFIG` 或文件路径把 Headlamp 指向那个文件。

**集群内：「重定向后 OIDC 登录失败」**

确认你的 provider 允许 `https://YOUR_URL/oidc-callback`。如果用了 ingress，确认它转发 `X-Forwarded-Proto`。

## 6. 管理多个集群

Kubernetes Dashboard 通常一次绑定一个集群。Headlamp 则是为多集群工作而设计的。它是一个跟随你 kubeconfig 的客户端，而不是某个集群内的安装。也就是说，你可以一直开着一个 UI，工作过程中随时切集群。

### 集群来自你的 kubeconfig

Headlamp 从你的 kubeconfig 文件里读取集群。这意味着你能用 kubectl 访问的集群，也能出现在 Headlamp 里。

### 在 UI 里切换集群

Headlamp 载入你的 kubeconfig 之后，你可以用集群选择器切换集群。这样在 dev、staging、prod 之间移动时不必换工具。

### 可选：使用多个 kubeconfig 文件

如果你把 kubeconfig 分开存放，可以把它们一起载入。Headlamp 支持 `KUBECONFIG` 里的多个路径。

Unix/macOS/Linux（用 `:` 分隔）：

```
KUBECONFIG=~/.kube/dev:~/.kube/prod headlamp
```

Windows（用 `;` 分隔）：

```
$env:KUBECONFIG="$HOME\.kube\dev;$HOME\.kube\prod"
```

### 可选：在 Headlamp 内部添加集群

你也可以在 UI 里载入额外的 kubeconfig 文件来添加集群。

### 权限保持不变

多集群不会改变安全规则。每个集群仍然执行自己的 RBAC。Headlamp 只显示你的身份在所选集群里能做的事。

## 7. 浏览与理解资源

如果你用过 Kubernetes Dashboard，这部分会觉得很熟悉。Headlamp 保留了同样的核心资源视图，但让你更容易移动和理解连接关系。

### 在熟悉的位置找到资源

Headlamp 的资源分组与 Dashboard 高度对应：

- **Workloads** 对应 Pod、Deployment、StatefulSet、Job
- **Network** 对应 Service 与 Ingress
- **Storage** 对应 PersistentVolume 与 Claim
- **Configuration** 对应 ConfigMap 与 Secret
- **Nodes** 对应集群基础设施

你可以在 UI 顶部按 namespace 过滤，就像在 Dashboard 里一样。

### 查看与编辑资源

从任何列表点进一个资源，就能看到详情：

- 状态与 condition
- 事件
- 标签与注解
- 完整的 YAML 定义

如果你的 RBAC 允许，可以直接在 UI 里编辑 YAML；如果不允许，Headlamp 会把这个资源显示为只读。这与 kubectl 的行为一致。

### 用搜索与过滤提速

Headlamp 在各列表上增加了更快的搜索与过滤。当集群或 namespace 变大时这很有用，你不必在页面之间跳转就能缩小视图。

### 用 Map View 理解关系

Dashboard 基本只以列表展示资源，Headlamp 还提供了 Map View。

Map View 展示资源之间的关联：

- Deployment
- ReplicaSet
- Pod
- Service

这在排障时很有帮助。你不必点过好几层页面，可以一次看到连接关系，更快发现缺失的环节或断掉的引用。

### 什么时候用列表、什么时候用 Map View

- 当你知道自己在找什么资源时，用**列表**。
- 当你要弄清某样东西为什么不工作时，用 **Map View**。

两种视图操作的是同一份数据，你只是在选择此刻想要多少上下文。

## 8. 用 YAML 部署应用

对多数 Kubernetes Dashboard 用户来说，这是最大的变化。Dashboard 依赖表单，Headlamp 依赖 manifest。目的不是让你变慢，而是让 UI 与 Kubernetes 在实践中的常见运行方式对齐。

### 从表单到 manifest

在 Kubernetes Dashboard 里，你常常靠填表来部署应用：

- 容器镜像
- 副本数
- Service 类型

Headlamp 不包含同样的向导，而是让你直接在 UI 里 apply YAML。

这与今天多数团队的部署方式一致：

- manifest 放在 Git 里
- CI/CD 来 apply 它们
- Helm 或 GitOps 工具管理变更

Headlamp 融进这个流程，而不是取代它。

### 用 YAML 创建资源

在 Headlamp 里部署一个应用：

1. 选择集群与 namespace。
2. 点击 **Create**。
3. 粘贴或上传 YAML manifest。
4. 检查一下。
5. 点击 **Apply**。

资源会立即出现在 UI 里。

如果 manifest 不合法，Headlamp 显示的错误与 Kubernetes API 返回的一致。

### 用更省力的方式生成 YAML

如果你怀念 Dashboard 的向导，仍然可以快速生成 YAML。

例如：

```
kubectl create deployment nginx \
  --image=nginx \
  --dry-run=client \
  -o yaml > nginx.yaml
```

你可以按需编辑文件，然后把它粘进 Headlamp 并 apply。

这样你得到的是一份可重复使用的 manifest，而不是一个只通过 UI 创建出来的对象。

### 如果你用 Helm 或 GitOps 呢？

那和 Headlamp 配合得很好。

- 照常通过 Helm 安装。
- 照常通过 GitOps 流水线部署。
- 用 Headlamp 查看、检查、调试正在运行的东西。

Headlamp 不取代那些工具，它让你看见那些工具创建出来的东西。

### 与 Dashboard 相比会怎样

- 你不会看到多步部署表单。
- 你会更多地与 YAML 打交道。
- 你会更清楚集群里实际被 apply 的是什么。
- 同一份 manifest 可以在 CI、Git 或其他工具里复用。

## 9. 部署与调试工作负载

人们使用 Kubernetes Dashboard 的主要原因之一就是日常调试。Headlamp 覆盖同样的任务，并带来几处有用的升级。

### 查看日志

你可以直接在 UI 里查看 Pod 日志。

查看日志：

1. 打开 **Workloads**。
2. 选择 **Pods**。
3. 点击一个 Pod。
4. 打开 **Logs** 标签页。

如果 Pod 有多个容器，你可以切换容器。日志是实时流式的，这在滚动发布或事故处理过程中很有用。

### 进入运行中的 Pod

Headlamp 也允许你在容器里开一个 shell。

从 Pod 视图：

- 打开 Pod 操作菜单。
- 选择 **Terminal** 或 **Exec**。

这会在容器里打开一个交互会话，省去了为快速排查而切回终端的麻烦。

这个动作遵循 RBAC 规则。如果你不能执行 `kubectl exec`，Headlamp 也不会允许。

### 查看指标与资源用量

Headlamp 可以展示 Pod 和节点的 CPU、内存用量，工作方式与 Dashboard 相同。

几点需要注意：

- 指标需要集群里安装了 `metrics-server`。
- 指标缺失时，Headlamp 会给出明确的提示。
- 指标可用后，用量会出现在 Pod 和节点视图里。

这让回答一些简单问题变得容易：

- 这个 Pod 是不是用了太多内存？
- 某个节点是否承压？

### 出问题时查看事件

事件常常是理解失败原因最快的方式。

在 Headlamp 里你可以：

- 在资源详情页查看事件。
- 看到与 Pod、节点或 Deployment 相关的警告与错误。

当工作负载卡住或崩溃时，这里通常是第一个该看的地方。

### 与 Dashboard 的对比

**保持不变：**

- 查看日志
- 检查事件
- RBAC 感知的动作

**有所改进：**

- 内置 exec 会话
- 更清晰的布局与过滤
- UI 与命令行之间更少的上下文切换

## 10. 移除 Kubernetes Dashboard

在 Headlamp 正常工作、团队用顺手之后，你就可以移除 Kubernetes Dashboard 了。这是最后的清理步骤。

移除 Dashboard 能减少杂乱，也避免留下不再使用的访问路径。

### 确认 Headlamp 满足你的需求

卸载任何东西之前，先确认：

- 用户能在 Headlamp 里访问他们需要的集群。
- 常见任务可用：
  - 浏览资源
  - 用 YAML 部署
  - 查看日志与事件
  - 进入 Pod（如被允许）
- RBAC 对不同角色的行为符合预期。

这些检查通过后，就可以移除 Dashboard 了。

### 卸载 Dashboard

如果你用 Helm 安装的 Kubernetes Dashboard，用这个命令移除：

```
helm uninstall kubernetes-dashboard -n kubernetes-dashboard
```

如果 Dashboard 是通过 manifest 或 addon 安装的，就用当初安装的同样方式移除。

移除之后，确认资源已消失：

```
kubectl get pods -n kubernetes-dashboard
```

### 清理访问相关的遗留物（推荐）

许多 Dashboard 部署都用了专用 service account 和集群级角色。

检查并移除那些只为 Dashboard 访问而创建的东西，例如：

- service account
- role binding 或 cluster role binding
- 指向 Dashboard URL 或 port-forward 命令的旧文档

这能减少长期存活的凭据和不再使用的权限。

### 把变更告知团队

确保团队知道：

- Headlamp 现在是主要的 Kubernetes UI。
- 如何访问它（桌面应用或 URL）。
- 如果感觉哪里不一样，该去哪里寻求帮助。

## 11. 迁移后检查清单

这份最终清单帮你确认迁移已经完成。它让你确信 Headlamp 按预期工作，而且没有遗漏重要事项。

### 访问与可见性

- Headlamp 能无报错地打开。
- 用户能访问正确的集群。
- namespace 过滤按预期工作。
- 多集群切换行为正确。

### 认证与 RBAC

- 桌面用户通过 kubeconfig 访问集群。
- 集群内用户能用选定的认证方式登录。
- 用户只看到其 RBAC 允许的动作。
- 日常使用中没有出现意外的权限错误。

### 核心工作流

- 资源能在 Workloads、Network、Configuration 下正常载入。
- 在权限允许的地方，YAML 可查看、可编辑。
- 应用可以通过 Create 与 YAML 部署。
- 运行中的 Pod 日志能正确载入。
- 对被允许的用户，exec 可用。
- 如果装了 `metrics-server`，指标能显示。

### 运维信心

- 团队排障时不需要切换工具。
- Map View 在调试中能解释资源关系。
- 平台或 DevOps 团队清楚 Headlamp 是如何安装和管理的。

### 清理确认

- Kubernetes Dashboard 已不再运行。
- 只为 Dashboard 使用的 service account 与 RBAC 绑定已移除。
- 内部文档不再引用 Dashboard URL 或 port-forward 命令。

### 团队对齐

- 团队知道 Headlamp 是默认的 Kubernetes UI。
- 新人引导文档指向 Headlamp。
- 有清晰的反馈与提问渠道。

你现在已经完成了从 Kubernetes Dashboard 到 Headlamp 的迁移。团队可以沿用同一套 Kubernetes 访问模型、跨集群工作，并使用与当下 Kubernetes 使用方式相匹配的工作流。从此 Headlamp 就是你的默认 UI，无论跑在桌面还是共享环境里。随着需求增长，你可以原样继续用它，也可以用插件和新视图逐步扩展它。

如果你想参与塑造接下来的方向，加入 Headlamp 社区并在 [headlamp.dev](https://headlamp.dev) 贡献。

本文镜像自[原文](https://headlamp.dev/blog/2026/05/15/kubernetes-dashboard-migration/)。

---

## 总结

- **先对齐身份模型，再动手安装**：迁移的核心不是 UI 长得像不像，而是 Dashboard 的「集群内 + service account token」与 Headlamp 的「kubeconfig / 集群内 ServiceAccount + RBAC」之间的差别。搞清楚这一点，权限和访问方式的问题大半会自己消失。
- **并行上线胜过一次性切换**：共享集群上尤其如此。Dashboard 多留几周的成本很低，而回滚成本很高。
- **两个高频故障都有明确病因**：桌面端看不到集群几乎总是 kubeconfig 路径问题；集群内 OIDC 回调失败几乎总是 ingress 没转发 `X-Forwarded-Proto`，导致回调 scheme 变成 `http`。
- **表单换成 YAML 是特性，不是退步**：多步向导生成的对象无法复用，而 manifest 能进 Git、进 CI、进 GitOps。用 `kubectl create ... --dry-run=client -o yaml` 补上「快速生成」的体验。
- **别忘了收尾**：只卸载 Dashboard 的 workload 而留着它的 service account 与 cluster role binding，等于把旧的提权路径留在原地。第 10、11 节列的清理项才是迁移真正的终点。
- 一句话：把「集群内的一次性 UI」换成「跟随身份的客户端」，然后按清单逐项验收。
