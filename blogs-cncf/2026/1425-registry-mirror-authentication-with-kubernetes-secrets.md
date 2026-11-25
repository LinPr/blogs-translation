# 用 Kubernetes Secret 完成镜像仓库 mirror 的认证

> 原文标题：Registry mirror authentication with Kubernetes secrets
> 原文链接：https://www.cncf.io/blog/2026/03/09/registry-mirror-authentication-with-kubernetes-secrets/
> 发布日期：2026-03-09
> 原文作者：Sascha Grunert（Red Hat）

---

## 核心要点

- 生产集群每天要拉取上千次镜像，但 kubelet 完全不认识 mirror：mirror 只在 CRI-O 的 `/etc/containers/registries.conf` 里配置，因此传统上只能给节点配一份全局凭据，跨 namespace 共享，破坏了租户隔离。
- CRI-O 的 credential provider 用标准 Kubernetes Secret 解决这个问题：凭据存在 Pod 所在 namespace，拉镜像时按需取用，安全边界得以保留。
- 前置条件明确：Kubernetes 1.33+、CRI-O 1.34+、开启 `KubeletServiceAccountTokenForCredentialProviders` 特性门控、所有节点装好插件二进制。
- 插件通过 stdin/stdout 与 kubelet 交互，用 Pod 自己的 service account token 解析出 namespace，再从该 namespace 读取 `dockerconfigjson` 类型的 Secret。
- 认证文件写到 `/etc/crio/auth/<namespace>-<sha256(image)>.json`，CRI-O 按命名约定发现它、用完即删，把凭据落盘的窗口压到一次拉取之内。
- 性能上是热点路径：每次匹配 `matchImages` 的拉取都会执行一次插件，繁忙集群可能每小时数百到数千次调用，因此实现里做了 buffer 池、流式 JSON 解析等优化。

## 导读

镜像 mirror 一直有个尴尬的取舍：用它可以让拉取更快、更省出口流量，代价是凭据只能配在节点上，于是所有 namespace 共用一份身份，隔离性当场失效。Kubernetes 的 `imagePullSecrets` 管不到这条路径，因为 kubelet 根本不知道 mirror 的存在——mirror 是容器运行时的配置，不属于 Kubernetes API。CRI-O 的 credential provider 把这条断链接上了：kubelet 把 Pod 的 service account token 交给插件，插件换出 namespace 范围里的凭据，再写一份短命的 auth 文件给 CRI-O 用。这篇文章是系列的第一部分，从架构讲到可直接照做的配置，包括 kubelet 参数、registries.conf、Secret、两级 RBAC 和完整的运行日志。

---

第一部分：架构与实现

在生产环境的 Kubernetes 集群里，从私有镜像仓库拉取容器镜像每天会发生数千次。主流云厂商的 Kubernetes 发行版都为自家仓库提供了凭据插件，比如 AWS ECR、Google GCR、Azure ACR。但当你需要向私有 mirror registry 或 pull-through cache（穿透式缓存）认证时，问题就出现了。这在隔离网络（air-gapped）环境中尤其常见——这些组织运行自己的 mirror registry，以降低出口成本、改善性能或满足合规要求。

传统的 mirror 认证方案要求做节点级配置，并且需要能直接访问节点。这意味着凭据必须在节点层面全局配置，被所有 namespace 共享。这破坏了租户隔离，也违反最小权限原则。

[CRI-O](https://cri-o.io/) 项目提供了一个 [credential provider](https://github.com/cri-o/crio-credential-provider)，它允许用标准的 Kubernetes Secret 为 registry mirror 完成认证，从而解决这个问题。这个方案在保留 mirror 性能收益的同时，守住了安全边界。

**前置条件**

- [Kubernetes 1.33](https://github.com/kubernetes/kubernetes/releases) 或更高版本
- [CRI-O 1.34](https://github.com/cri-o/cri-o/releases) 或更高版本
- 已开启 [`KubeletServiceAccountTokenForCredentialProviders`](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-credential-provider/#service-account-token-for-image-pulls) 特性门控
- [credential provider 二进制](https://github.com/cri-o/crio-credential-provider/releases/latest)已安装在所有节点上

> 💡 **译注**：为什么必须开 `KubeletServiceAccountTokenForCredentialProviders` 这个门控？整个方案的身份来源是「Pod 自己的 service account token」——插件要靠它读出 namespace，再以这个 Pod 的身份去问 API Server 要 Secret。在这个门控之前，kubelet 调用凭据插件时并不传递 Pod 的 token，插件只能拿到镜像名，也就无法知道自己该为哪个租户取凭据，方案就不成立。这类门控通常在若干版本后转正并默认开启，但升级顺序要留意：先升 kubelet 与门控，再装插件。

## 节点级凭据的问题

Kubernetes 传统的容器仓库认证在处理私有 registry mirror 时有一个根本局限。kubelet 本身对 mirror 配置一无所知。mirror 是在容器运行时层面通过 `/etc/containers/registries.conf` 这类文件配置的。目前没有任何 Kubernetes 增强提案（KEP）要改变这个架构，所以 mirror 配置始终在 Kubernetes API 之外。

这就产生了一个技术问题：你可以用带 [`imagePullSecrets`](https://kubernetes.io/docs/concepts/containers/images/#specifying-imagepullsecrets-on-a-pod) 的 namespace 作用域 Secret 从源仓库拉镜像，但当你想用私有 mirror 或 pull-through cache 时，这条路走不通。mirror 需要节点级配置，逼着你使用全局凭据。这带来三个严重问题：

**1. 安全隔离被破坏。** 当凭据在节点层面全局配置时，它们对所有 namespace 都可见。namespace A 里一个被攻陷的 Pod，可能访问到原本属于 namespace B 的凭据。这违反了基本的安全边界。

**2. 运维复杂度上升。** 集群管理员必须集中管理凭据，形成瓶颈。团队失去自主权，每次凭据更新都要和平台团队协调。

**3. 合规风险出现。** 在受监管环境中，跨项目边界共享凭据违反安全策略。当凭据没有限定在特定 namespace 时，审计线索也变得模糊。

在多租户平台上这尤其成问题——不同团队需要彼此隔离地访问各自的私有仓库。「为了性能用 mirror」和「保持安全隔离」之间的伪二选一，在生产环境里是不可接受的。

## 解决方案：kubelet 凭据插件

Kubernetes 在 1.20 版本引入了 [`kubelet image credential provider plugin API`](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-credential-provider/)，并在 1.26 版本转为稳定。这个 API 允许外部可执行程序动态提供仓库凭据，取代静态的节点级配置。

插件模型通过标准输入输出（stdin/stdout）工作。当 kubelet 需要拉取镜像时，它会调用插件二进制，通过 stdin 传入一个 `CredentialProviderRequest`。插件通过 stdout 返回一个 `CredentialProviderResponse`，其中包含认证凭据；对 CRI-O 的 credential provider 而言，则是表示「认证已通过其他方式处理」。

### Kubelet 配置要求

有两个 kubelet 参数用来启用凭据插件：

- `--image-credential-provider-config:` 配置文件的绝对路径。
- `--image-credential-provider-bin-dir:` 存放插件二进制的目录，插件按文件名引用。

配置文件指定哪些插件处理哪些镜像模式。从 Kubernetes 1.33 开始，[`KubeletServiceAccountTokenForCredentialProviders`](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-credential-provider/#service-account-token-for-image-pulls) 特性门控让 kubelet 能够把 [service account token](https://kubernetes.io/docs/concepts/security/service-accounts/) 传给凭据插件。这是 CRI-O credential provider 能工作的前提，因为它需要用这个 token 提取 namespace，并以 Pod 自身的身份向 Kubernetes API 认证。

完整配置如下：

```
apiVersion: kubelet.config.k8s.io/v1
kind: CredentialProviderConfig
providers:
  - name: crio-credential-provider
    matchImages:
      - docker.io
      - quay.io
    defaultCacheDuration: "1s"
    apiVersion: credentialprovider.kubelet.k8s.io/v1
    tokenAttributes:
      serviceAccountTokenAudience: https://kubernetes.default.svc
      cacheType: "Token"
      requireServiceAccount: false
```

`tokenAttributes` 段指定 service account token 的处理方式：

- `serviceAccountTokenAudience:` 指定 token 面向谁（通常是 Kubernetes API server 的 URL）。API server 在接受 token 前会校验这一点是否匹配。
- `cacheType:` 决定缓存范围（`Token` 表示按 token 缓存，`ServiceAccount` 表示按 service account 缓存）。
- `requireServiceAccount:` 插件是否要求 Pod 必须挂载 service account。kubelet 会传入 Pod 显式指定的 service account 的 token，或者该 namespace 的 default service account 的 token。

这个配置让凭据获取限定在 namespace 作用域内，而不需要节点级权限。

## CRI-O credential provider 如何工作

CRI-O credential provider 实现了一套工作流：从 service account token 中提取 namespace 信息，发现 registry mirror，从该 namespace 取回 Secret，并生成供 CRI-O 使用的短期认证文件。

### 简化的流程

1. kubelet 以镜像名和 service account token 调用 credential provider
2. credential provider：
   - 解析 JSON Web Token（JWT），提取 namespace
   - 从本地配置中发现已配置的 mirror
   - 向 Kubernetes API 查询该 namespace 中所有 registry 相关的 Secret
   - 将 Secret 与 mirror 及源镜像进行匹配
   - 为 CRI-O 生成一个短期的 auth 文件
   - 向 kubelet 返回一个空的成功响应
3. CRI-O 使用该 auth 文件完成 mirror 认证，并在镜像拉取后清理它

{{< figure src="/images/posts/cncf/1425-registry-mirror-authentication-with-kubernetes-secrets/01-credential-flow.svg"
    caption="凭据的产生与消费路径：kubelet 只负责把 Pod 身份和镜像名交给插件，插件换取 namespace 范围内的 Secret 后写一份短命 auth 文件，CRI-O 按命名约定发现它并用于 mirror 认证，拉取结束即删除。" >}}

### 完整的组件交互流程

组件之间的交互可以按调用顺序拆开看。当镜像拉取请求到达时，kubelet 以外部可执行程序的方式调用 credential provider，同时传入镜像引用和 Pod 的 service account token。credential provider 充当 Kubernetes（Secret 的存放地）与 CRI-O（mirror 的配置地）之间的桥梁。

#### Token 解析与发现

provider 解析 JWT token，从 `kubernetes.io` claim 中提取 namespace，但不校验 token 签名（校验发生在用该 token 调用 Kubernetes API 的时候）。利用这个 namespace 信息，它向 Kubernetes API 查询所有 [dockerconfigjson](https://kubernetes.io/docs/concepts/configuration/secret/#docker-config-secrets) 类型的 Secret，并从容器运行时的 `/etc/containers/registries.conf` 文件中读取 mirror 配置。

#### Secret 获取与凭据匹配

credential provider 用 Pod 的 service account token 向 Kubernetes API 认证，从 Pod 所在的 namespace 取回 Secret。这要求该 service account 具备 [RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) 权限去 list 和 get Secret，同时还需要节点级权限来使用凭据插件。

它逐个 base64 解码 [dockerconfigjson](https://kubernetes.io/docs/concepts/configuration/secret/#docker-config-secrets) 类型的 Secret，提取其中的仓库凭据，并通过去掉 `http://` 与 `https://` 前缀来规范化仓库 URL。随后用前缀匹配判断哪些凭据适用：`quay.io` 这样的 mirror URL 会同时匹配 `quay.io` 与 `quay.io/myorg` 的 Secret。同一 namespace 里的多个 Secret 会被全部合并。

provider 还会读取全局 kubelet auth 文件 `/var/lib/kubelet/config.json`（如果存在），并将其与 namespace 中的 Secret 合并，其中 namespace 凭据优先于全局凭据。

#### auth 文件的生成与清理

auth 文件写到 `/etc/crio/auth/<namespace>-<sha256(image)>.json`，其中镜像引用的 SHA256 哈希保证文件名唯一，避免不同镜像并发拉取时发生碰撞。CRI-O 通过命名约定发现这个文件，在拉取镜像时用它向 mirror 仓库认证，并在拉取完成后清理掉。provider 向 kubelet 返回空的成功响应，表示认证已另行处理。

这个架构维持了关注点分离：Kubernetes 管理 Secret 与身份，容器运行时管理 mirror 配置，credential provider 在两者之间补上缺失的一环。

实现里还包含若干性能优化：用 buffer 池降低 GC 压力，用流式 JSON 解析避免把全部输入读进内存，预分配数据结构以减少内存分配，以及在找到凭据后提前退出循环。这些优化之所以重要，是因为只要镜像匹配 `matchImages` 中配置的模式，每次拉取都会执行一次 credential provider。在一个繁忙的、从已配置仓库拉镜像的集群里，这意味着每小时数百甚至数千次调用。

### 一个真实示例

我们用真实的配置文件走一遍具体例子。credential provider 二进制可以从 [releases](https://github.com/cri-o/crio-credential-provider/releases/latest) 下载，或从[仓库](https://github.com/cri-o/crio-credential-provider)构建，然后安装到所有节点上由 `--image-credential-provider-bin-dir` 指定的目录中。

#### 配置 kubelet

通过创建以下文件，让 kubelet 使用这个凭据插件：

```
/etc/kubernetes/credential-providers/config.yaml:
apiVersion: kubelet.config.k8s.io/v1
kind: CredentialProviderConfig
providers:
  - name: crio-credential-provider
    matchImages:
      - docker.io
    defaultCacheDuration: "1s"
    apiVersion: credentialprovider.kubelet.k8s.io/v1
    tokenAttributes:
      serviceAccountTokenAudience: https://kubernetes.default.svc
      cacheType: "Token"
      requireServiceAccount: false
```

**注意：** `defaultCacheDuration` 和 `cacheType` 字段是 API 要求必填的，但当前并不影响行为，因为 CRI-O credential provider 不支持凭据缓存。每次镜像拉取都会生成新的 auth 文件。

添加以下 kubelet 参数来引用这份配置：

```
--image-credential-provider-config=/etc/kubernetes/credential-providers/config.yaml
--image-credential-provider-bin-dir=/usr/libexec/kubernetes/credential-providers
--feature-gates=KubeletServiceAccountTokenForCredentialProviders=true
```

#### 搭建 registry mirror

**在节点上**搭建一个私有 registry mirror。在 `localhost:5000` 启动一个带 basic 认证的本地 registry：

```
# Create htpasswd file with credentials (username: myuser, password: mypassword)
mkdir -p /tmp/registry/auth
podman run --rm --entrypoint htpasswd httpd:2 -Bbn myuser mypassword > /tmp/registry/auth/htpasswd
```

```
# Start the registry with authentication
podman run -d -p 5000:5000 \
  --name registry \
  -v /tmp/registry/auth:/auth \
  -e REGISTRY_AUTH=htpasswd \
  -e REGISTRY_AUTH_HTPASSWD_REALM="Registry Realm" \
  -e REGISTRY_AUTH_HTPASSWD_PATH=/auth/htpasswd \
  docker.io/library/registry:2
```

推一个测试镜像到 mirror：

```
# Log in to the local registry
podman login localhost:5000 -u myuser -p mypassword
```

```
# Pull and push a test image
podman pull docker.io/library/nginx:latest
podman tag docker.io/library/nginx:latest localhost:5000/library/nginx:latest
podman push localhost:5000/library/nginx:latest
```

#### 在 CRI-O 中配置 mirror

在 `/etc/containers/registries.conf` 中把这个 registry 配置为 `docker.io` 的 mirror。当 CRI-O 尝试从 docker.io 拉镜像时，会先尝试从 mirror 拉取：

```
unqualified-search-registries = ["docker.io"]

[[registry]]
location = "docker.io"

[[registry.mirror]]
location = "localhost:5000"
insecure = true
```

#### 创建仓库凭据 Secret

创建一个 namespace 内的 Secret，包含用于向 mirror registry 认证的凭据。credential provider 会从 `default` namespace 取回这个 Secret，并用它生成 auth 文件：

```
apiVersion: v1
kind: Secret
type: kubernetes.io/dockerconfigjson
metadata:
  name: my-secret
  namespace: default
data:
  .dockerconfigjson: eyJhdXRocyI6eyJodHRwOi8vbG9jYWxob3N0OjUwMDAiOnsidXNlcm5hbWUiOiJteXVzZXIiLCJwYXNzd29yZCI6Im15cGFzc3dvcmQiLCJhdXRoIjoiYlhsMWMyVnlPbTE1Y0dGemMzZHZjbVE9In19fQo=
```

base64 编码的 [`.dockerconfigjson`](https://kubernetes.io/docs/concepts/configuration/secret/#docker-config-secrets) 数据解码后是：

```
{
  "auths": {
    "http://localhost:5000": {
      "username": "myuser",
      "password": "mypassword",
      "auth": "bXl1c2VyOm15cGFzc3dvcmQ="
    }
  }
}
```

### 配置 RBAC

配置 RBAC，允许 Pod 的 service account 读取其所在 namespace 中的 Secret。credential provider 用 Pod 的 service account token 向 Kubernetes API 认证并取回仓库 Secret。没有这些权限，API 会拒绝 credential provider 的 list 和 get Secret 请求。

#### 集群级 RBAC

创建集群级 RBAC，允许节点使用凭据插件：

```
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: node-credential-providers
rules:
  - apiGroups: [""]
    resources: ["serviceaccounts"]
    verbs: ["get", "list"]
  - apiGroups: [""]
    resources: ["*"]
    verbs: ["request-serviceaccounts-token-audience"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: node-credential-providers-binding
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: node-credential-providers
subjects:
  - apiGroup: rbac.authorization.k8s.io
    kind: User
    name: system:node:your-node-name
```

`system:node:your-node-name` 这个 subject 必须与真实的节点身份完全一致。你需要为集群中每个节点各创建一个 ClusterRoleBinding，或者在一个 binding 里添加多个 subject。

#### namespace 级 RBAC

创建 namespace 级 RBAC，允许 service account 读取 Secret：

```
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: secrets-role
  namespace: default
rules:
  - apiGroups: [""]
    resources: ["secrets"]
    verbs: ["get", "list"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: secrets-role-binding
  namespace: default
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: secrets-role
subjects:
  - apiGroup: rbac.authorization.k8s.io
    kind: User
    name: system:serviceaccount:default:default
```

### 运行这个示例

创建一个名为 `pod.yaml` 的文件，定义一个从 docker.io 拉取 nginx 镜像的 Pod：

```
apiVersion: v1
kind: Pod
metadata:
  name: nginx
  namespace: default
spec:
  containers:
    - name: nginx
      image: docker.io/nginx
```

部署这个 Pod：

```
kubectl apply -f pod.yaml
```

Pod 创建后、kubelet 尝试拉取镜像时，credential provider 会被调用。provider 的日志（可通过 journald 查看）展示了完整流程：

```
Running credential provider
Reading from stdin
Parsed credential provider request for image "docker.io/library/nginx"
Parsing namespace from request
Matching mirrors for registry config: /etc/containers/registries.conf
Got mirror(s) for "docker.io/library/nginx": "localhost:5000"
Getting secrets from namespace: default
Unable to find env file "/etc/kubernetes/apiserver-url.env", using default API server host: localhost:6443
Got 1 secret(s)
Parsing secret: my-secret
Found docker config JSON auth in secret "my-secret" for "http://localhost:5000"
Checking if mirror "localhost:5000" matches registry "localhost:5000"
Using mirror auth "localhost:5000" for registry from secret "localhost:5000"
Wrote auth file to /etc/crio/auth/default-7e59ad64326bc321517fb6fc6586de5ee149178394d9edfa2a877176cdf6fad5.json with 1 number of entries
Auth file path: /etc/crio/auth/default-7e59ad64326bc321517fb6fc6586de5ee149178394d9edfa2a877176cdf6fad5.json
```

**注意：** 关于 `/etc/kubernetes/apiserver-url.env` 文件缺失的警告是预期内的。有些平台会用这个 env 文件指定 API server URL，credential provider 会读取它；否则就回落到 `localhost:6443`。

#### CRI-O 日志

随后 CRI-O 接管这个 auth 文件，成功从 mirror 拉取。CRI-O 的 debug 日志显示它发现并使用了 namespace 作用域的 auth 文件：

```
DEBU[...] Looking for namespaced auth JSON file in /etc/crio/auth for image docker.io/nginx
DEBU[...] Using auth file for namespace default: /etc/crio/auth/default-7e59ad64326bc321517fb6fc6586de5ee149178394d9edfa2a877176cdf6fad5.json
INFO[...] Trying to access "localhost:5000/library/nginx:latest"
INFO[...] Pulled image: docker.io/library/nginx@sha256:5ff65e8820c7fd8398ca8949e7c4191b93ace149f7ff53a2a7965566bd88ad23
```

#### Registry 日志

registry 的日志确认了这次带认证的请求：

```
time="..." level=info msg="authorized request" http.request.host="localhost:5000" http.request.method="GET" http.request.uri="/v2/" http.request.useragent="cri-o/1.34.0" auth.user.name="myuser"
time="..." level=info msg="authorized request" http.request.host="localhost:5000" http.request.method="GET" http.request.uri="/v2/library/nginx/manifests/latest" http.request.useragent="cri-o/1.34.0" auth.user.name="myuser"
time="..." level=info msg="authorized request" http.request.host="localhost:5000" http.request.method="GET" http.request.uri="/v2/library/nginx/blobs/sha256:..." http.request.useragent="cri-o/1.34.0" auth.user.name="myuser"
```

成功了！Pod 启动，镜像是从私有 mirror 拉取的，全程只用 namespace 作用域的凭据，不需要任何全局凭据。

### 安全考量

安全模型依赖 Kubernetes 已有的 RBAC 体系，加上 service account token 的作用域限制。核心安全属性是：每个 Pod 只能访问自己 namespace 中的 Secret。这一点通过多层机制保证：service account token 限定在 namespace 内，credential provider 查询 Secret 时 API server 会执行 RBAC，auth 文件在拉取完成后由 CRI-O 清理。

考虑一个威胁场景：namespace A 中一个被攻陷的 Pod 试图访问 namespace B 的凭据。攻击会失败，因为 Pod 中的 service account token 只授予 namespace A 的访问权，API server 会拒绝在 namespace B 中 list Secret 的尝试。即使攻击者能设法直接调用 credential provider，它也只能取到 namespace A 的 Secret。这构成了纵深防御：凭据从不出现在其他 namespace 可访问的位置。

{{< figure src="/images/posts/cncf/1425-registry-mirror-authentication-with-kubernetes-secrets/02-trust-boundary.svg"
    caption="两种凭据来源的安全边界对比：节点级凭据把身份摊给整个节点，namespace 级凭据把身份收在租户内部，镜像加速的收益可以保留而隔离性不必让位。" >}}

auth 文件本身也是短命的。它们在镜像拉取开始时按需创建，由 CRI-O 在拉取过程中使用，并发拉取时会被原子地移动到临时位置以避免竞态，拉取完成后即被删除。这把凭据存在于磁盘上的时间窗口压到最小。

### 结论

CRI-O credential provider 为私有 registry mirror 实现了 namespace 作用域的认证，在保留 mirror 性能收益的同时守住了安全边界。这个方案复用了 Kubernetes 已有的原语，比如 service account token、Secret 和 RBAC，因此天然适配多租户集群。

在第二部分（即将发布）中，我们将看到 [OKD](https://okd.io/) 与 [OpenShift](https://www.redhat.com/en/technologies/cloud-computing/openshift) 这类平台如何原生集成这一能力，通过声明式 API 简化部署。

---

## 总结

- **问题不在认证本身，而在凭据的作用域位置**：mirror 配置属于容器运行时，kubelet 拿不到；只要凭据只能写在节点上，它就必须被所有租户共享。方案的关键不是「把密码换个地方存」，而是把凭据的检索权交给 Pod 自己的身份。
- **身份链是 `Pod → SA token → namespace → Secret → auth 文件`**：每一跳都有校验，最后一跳由 CRI-O 按文件命名约定完成，插件甚至不需要向 kubelet 返回任何凭据。
- **两级 RBAC 缺一不可**：集群级 `ClusterRole` 让节点有权使用凭据插件（`request-serviceaccounts-token-audience`），namespace 级 `Role` 让 service account 能读取本 namespace 的 Secret。只配一半，日志里就会出现 API 拒绝 list Secret 的报错。
- **常见坑：`system:node:<name>` 必须逐节点写对**，并且 `defaultCacheDuration` / `cacheType` 虽然必填但当前不生效——不要以为配了缓存就能减少插件调用，每次拉取仍会重新生成 auth 文件。
- **这是热点路径，也是信任路径**：插件在每次匹配的拉取上都会执行，因此实现侧重流式解析与零额外分配；同时它拿到的是 Pod 的完整身份，部署时应当把它当作安全组件而非便利工具来对待。

一句话概括：把 mirror 的凭据从「节点配置」搬进「租户 Secret」，镜像加速与租户隔离就不必再做取舍。
