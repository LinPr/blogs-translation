# Kubernetes 1.23：Pod Security 准入控制晋级 Beta

> 原文标题：Kubernetes 1.23: Pod Security Graduates to Beta
> 原文链接：https://kubernetes.io/blog/2021/12/09/pod-security-admission-beta/
> 发布日期：2021-12-09
> 原文作者：Jim Angel (Google), Lachlan Evenson (Microsoft)

---

## 核心要点

- Kubernetes v1.23 中 Pod Security admission 进入 Beta，它是 v1.21 起被弃用、将在 v1.25 移除的 PodSecurityPolicy（PSP）的官方继任者。
- 三个预置级别 `privileged`、`baseline`、`restricted` 从宽到严覆盖不同安全姿态，三种模式 `enforce`、`audit`、`warn` 通过 Namespace 上的 label 按命名空间组合生效，策略还可锁定到具体版本（如 `v1.23`）以防标准更新导致行为漂移。
- 不要把 `warn` 与 `enforce` 设成完全相同的 level+version：准入序列中 `enforce` 一旦失败就整体终止，`warn` 根本轮不到。
- Pod Security 做不到 PSP 的全部能力：**不会修改（mutate）资源**来自动修复违规，也不提供逐字段的细粒度控制；需要这两种能力就得引入第三方策略引擎。
- 集群级默认策略走 API server 的 `--admission-control-config-file`（`AdmissionConfiguration`），该文件无法在运行时热更新；命名空间 label 的优先级高于集群默认值。
- 可用 `pod_security_evaluations_total` 指标按 `decision`、`mode`、`policy_level`、`policy_version` 维度观测实际放行与拒绝情况。

## 导读

PSP 被弃用的核心原因不是「功能不够」，而是「太难用」：它和 RBAC 授权模型耦合、切换时没有 dry-run 与审计、API 表面又过于庞杂。Pod Security 换了个思路——不再让你逐字段配策略，而是给出三个经过设计的标准级别，用命名空间标签声明「这里应该按哪一档来管」。这篇文章既解释了设计取舍，也给了一条能完整跑通的命令序列：从 kind 集群启动、确认准入插件已默认启用，到逐级放宽策略观察 `Forbidden` 与 `Warning` 的差别，最后用 `AdmissionConfiguration` 设置集群级默认值并用指标验证效果。如果你正在规划从 PSP 迁移，文末的四步迁移路径可以直接照抄。

---

随着 Kubernetes v1.23 发布，[Pod Security 准入控制](https://kubernetes.io/docs/concepts/security/pod-security-admission/)已进入 beta。Pod Security 是一个[内置的](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/)准入控制器，它依据一组预定义的 [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/) 评估 pod spec，并决定是 `admit` 还是 `deny` 该 Pod 运行。

Pod Security 是 [PodSecurityPolicy](https://kubernetes.io/docs/concepts/security/pod-security-policy/) 的继任者，后者在 v1.21 中被弃用，并将在 Kubernetes v1.25 中被移除。本文介绍 Pod Security 的关键概念以及如何使用它。我们希望集群管理员和开发者都能用这套新机制为工作负载落实安全的默认值。

## 为什么需要 Pod Security

Pod Security 的总目标是让你能隔离工作负载。你可以在同一个集群里运行不同的工作负载，并且不引入额外的第三方工具，就实现「要求某个工作负载的 Pod 把自身权限限制在一个有界的集合内」这样的管控。

Pod Security 克服了 Kubernetes 现有但已弃用的 PodSecurityPolicy（PSP）机制的关键缺陷：

- 策略授权模型——与控制器配合部署很困难。
- 切换风险——缺少 dry-run/审计能力，使得启用 PodSecurityPolicy 变得很难。
- API 不一致且没有边界——庞大的配置面和不断演进的约束，导致 API 复杂且令人困惑。

PSP 的缺陷让它非常难用，这促使社区重新思考：是否有更好的实现能达到同样的目标。其中一个目标是提供开箱即用的方案来落实安全最佳实践。Pod Security 自带预定义的 Pod Security 级别，集群管理员可以按期望的安全姿态进行配置。

需要注意的是，Pod Security 与已弃用的 PodSecurityPolicy **并不完全对等**。具体来说，它没有能力修改或变更 Kubernetes 资源，替用户自动修复策略违规。此外，它也不提供对 pod spec（或你想评估的其他任何 Kubernetes 资源）中每个允许字段与取值的细粒度控制。如果你需要更细粒度的策略控制，可以看看这些[其他](https://kubernetes.io/docs/concepts/security/pod-security-standards/#faq)支持此类用例的项目。

Pod Security 也遵循 Kubernetes 声明式对象管理的最佳实践：拒绝违规的资源。这要求资源先在源码仓库中更新，工具链也要先更新，然后才能部署到 Kubernetes。

## Pod Security 如何工作

从 Kubernetes v1.22 起，Pod Security 是一个内置的[准入控制器](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/)，但它也可以作为独立的 [webhook](https://kubernetes.io/docs/concepts/security/pod-security-admission/#webhook) 运行。准入控制器的工作方式是在请求持久化到存储之前，于 Kubernetes API server 中拦截请求。它们可以 `admit` 或 `deny` 一个请求。对 Pod Security 而言，pod spec 会依据以 Pod Security Standard 形式配置的策略接受评估。这意味着 pod spec 中与安全相关的字段只允许取[特定](https://kubernetes.io/docs/concepts/security/pod-security-standards/#profile-details)值。

下图是请求进入 apiserver 后经过准入链的路径，以及三种模式在其中的位置：

![Pod Security 位于 API server 内置准入链中，在对象写入 etcd 之前按级别评估 pod：enforce 直接拒绝请求，warn 只回警告，audit 只写审计注解，三者互不影响。](/images/posts/kubernetes/412-pod-security-admission-beta/01-admission-chain.svg)

## 配置 Pod Security

### Pod Security Standards

要使用 Pod Security，首先需要理解 [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)。这些标准定义了三个从宽松到严格的策略级别：

- `privileged`——开放、不受限制
- `baseline`——覆盖已知的权限提升途径，同时把限制降到最少
- `restricted`——高度受限，针对已知与未知的权限提升做加固。可能引发兼容性问题

每个策略级别都规定了 pod spec 中哪些字段受限、允许取什么值。这些策略限制的字段包括：

- `spec.securityContext.sysctls`
- `spec.hostNetwork`
- `spec.volumes[*].hostPath`
- `spec.containers[*].securityContext.privileged`

策略级别通过 Namespace 资源上的 label 应用，因此可以做到按命名空间细粒度选择策略。API server 中的 AdmissionConfiguration 也可以配置集群范围的默认级别与豁免。

### 策略模式

策略以特定模式生效。同一个命名空间上可以设置多个模式（配不同的策略级别）。模式列表如下：

- `enforce`——任何违反策略的 Pod 都会被拒绝
- `audit`——违规会被记录为审计日志中的 annotation，但不影响 Pod 是否被放行
- `warn`——违规会向用户返回一条警告消息，但不影响 Pod 是否被放行

除了模式，你还可以把策略钉到某个具体版本（例如 v1.22）。钉住版本可以在未来 Kubernetes 版本改动策略定义时保持行为一致。

## 动手演示

### 前置条件

- [KinD](https://kind.sigs.k8s.io/docs/user/quick-start/#installation)
- [kubectl](https://kubernetes.io/docs/tasks/tools/)
- [Docker](https://docs.docker.com/get-docker/) 或 [Podman](https://podman.io/getting-started/installation) 容器运行时与 CLI

### 部署 kind 集群

```
kind create cluster --image kindest/node:v1.23.0
```

启动可能要花一会儿，启动之后节点进入 ready 状态也可能还要一分钟左右。

```
kubectl cluster-info --context kind-kind
```

等到节点的 STATUS 变为 ready。

```
kubectl get nodes
```

输出类似这样：

```
NAME                 STATUS   ROLES                  AGE   VERSION
kind-control-plane   Ready    control-plane,master   54m   v1.23.0
```

### 确认 Pod Security 已启用

[确认 API 默认启用哪些插件](https://kubernetes.io/docs/reference/access-authn-authz/admission-controllers/#which-plugins-are-enabled-by-default)的最好办法，是查看 Kubernetes API 容器的 help 参数。

```
kubectl -n kube-system exec kube-apiserver-kind-control-plane -it -- kube-apiserver -h | grep "default enabled ones"
```

输出类似这样：

```
...
      --enable-admission-plugins strings
admission plugins that should be enabled in addition
to default enabled ones (NamespaceLifecycle, LimitRanger,
ServiceAccount, TaintNodesByCondition, PodSecurity, Priority,
DefaultTolerationSeconds, DefaultStorageClass,
StorageObjectInUseProtection, PersistentVolumeClaimResize,
RuntimeClass, CertificateApproval, CertificateSigning,
CertificateSubjectRestriction, DefaultIngressClass,
MutatingAdmissionWebhook, ValidatingAdmissionWebhook,
ResourceQuota).
...
```

`PodSecurity` 就在默认启用的准入插件之列。

如果用的是云厂商，或者你无法访问 API server，最好的确认方式是跑一个快速的端到端测试：

```
kubectl create namespace verify-pod-security
kubectl label namespace verify-pod-security pod-security.kubernetes.io/enforce=restricted
# The following command does NOT create a workload (--dry-run=server)
kubectl -n verify-pod-security run test --dry-run=server --image=busybox --privileged
kubectl delete namespace verify-pod-security
```

输出类似这样：

```
Error from server (Forbidden): pods "test" is forbidden: violates PodSecurity "restricted:latest": privileged (container "test" must not set securityContext.privileged=true), allowPrivilegeEscalation != false (container "test" must set securityContext.allowPrivilegeEscalation=false), unrestricted capabilities (container "test" must set securityContext.capabilities.drop=["ALL"]), runAsNonRoot != true (pod or container "test" must set securityContext.runAsNonRoot=true), seccompProfile (pod or container "test" must set securityContext.seccompProfile.type to "RuntimeDefault" or "Localhost")
```

### 配置 Pod Security

策略通过 label 应用到命名空间。这些 label 是：

- `pod-security.kubernetes.io/<MODE>: <LEVEL>`（启用 pod security 所必需）
- `pod-security.kubernetes.io/<MODE>-version: <VERSION>`（*可选*，默认 latest）

每个执行模式都可以单独指定版本。版本会把策略钉到随某个 Kubernetes 发行版发布的定义上。钉住具体 Kubernetes 版本既能获得确定的行为，又保留了未来标准更新的灵活性。可用的 `<MODE>` 为 `enforce`、`audit` 和 `warn`。

### 何时使用 `warn`？

`warn` 的典型用途是为将来某个想要强制执行的策略变化提前做准备。最常见的两种情况是：

- 同一级别但不同版本（例如把 `enforce` 钉到 *restricted+v1.23*，而 `warn` 用 *restricted+latest*）
- `warn` 用更严格的级别（例如 `enforce` 用 baseline，`warn` 用 restricted）

如果把 `warn` 与 `enforce` 设成完全相同的 level+version，并不推荐。在准入序列中，如果 `enforce` 失败，整个序列会在评估 `warn` 之前就已失败。

首先，如果之前没建过，创建一个名为 `verify-pod-security` 的命名空间。演示中打 label 时用了 `--overwrite`，以便复用同一个命名空间跑多个例子。

```
kubectl create namespace verify-pod-security
```

### 部署演示工作负载

每个工作负载代表一个更高的安全级别，它无法通过紧随其后的那个 profile。

在下面的示例中，`busybox` 容器运行一条 `sleep` 命令，持续 100 万个秒（约合 11 天）或直到 Pod 被删除。Pod Security 并不关心你选了哪个容器镜像，它关注的是 Pod 级别的设置及其安全含义。

### privileged 级别与工作负载

对 privileged Pod，我们使用 [privileged 策略](https://kubernetes.io/docs/concepts/security/pod-security-standards/#privileged)。它允许容器内的进程获得新进程（也就是所谓的「权限提升」），在不可信的情况下可能很危险。

首先，我们先应用一个 restricted 的 Pod Security 级别来做测试。

```
# enforces a "restricted" security policy and audits on restricted
kubectl label --overwrite ns verify-pod-security \
  pod-security.kubernetes.io/enforce=restricted \
  pod-security.kubernetes.io/audit=restricted
```

接着，尝试在这个命名空间里部署一个 privileged 工作负载。

```
cat <<EOF | kubectl -n verify-pod-security apply -f -
apiVersion: v1
kind: Pod
metadata:
  name: busybox-privileged
spec:
  containers:
  - name: busybox
    image: busybox
    args:
    - sleep
    - "1000000"
    securityContext:
      allowPrivilegeEscalation: true
EOF
```

输出类似这样：

```
Error from server (Forbidden): error when creating "STDIN": pods "busybox-privileged" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "busybox" must set securityContext.allowPrivilegeEscalation=false), unrestricted capabilities (container "busybox" must set securityContext.capabilities.drop=["ALL"]), runAsNonRoot != true (pod or container "busybox" must set securityContext.runAsNonRoot=true), seccompProfile (pod or container "busybox" must set securityContext.seccompProfile.type to "RuntimeDefault" or "Localhost")
```

现在我们把 Pod Security 级别改成 privileged，再试一次。

```
# enforces a "privileged" security policy and warns / audits on baseline
kubectl label --overwrite ns verify-pod-security \
  pod-security.kubernetes.io/enforce=privileged \
  pod-security.kubernetes.io/warn=baseline \
  pod-security.kubernetes.io/audit=baseline
```

```
cat <<EOF | kubectl -n verify-pod-security apply -f -
apiVersion: v1
kind: Pod
metadata:
  name: busybox-privileged
spec:
  containers:
  - name: busybox
    image: busybox
    args:
    - sleep
    - "1000000"
    securityContext:
      allowPrivilegeEscalation: true
EOF
```

输出类似这样：

```
pod/busybox-privileged created
```

我们可以运行 `kubectl -n verify-pod-security get pods` 确认它在运行。清理用：

```
kubectl -n verify-pod-security delete pod busybox-privileged
```

### baseline 级别与工作负载

[baseline 策略](https://kubernetes.io/docs/concepts/security/pod-security-standards/#baseline)展示了合理的默认值，同时防止常见的容器攻击手法。

我们把策略改回 restricted 级别做个快速测试。

```
# enforces a "restricted" security policy and audits on restricted
kubectl label --overwrite ns verify-pod-security \
  pod-security.kubernetes.io/enforce=restricted \
  pod-security.kubernetes.io/audit=restricted
```

应用该工作负载。

```
cat <<EOF | kubectl -n verify-pod-security apply -f -
apiVersion: v1
kind: Pod
metadata:
  name: busybox-baseline
spec:
  containers:
  - name: busybox
    image: busybox
    args:
    - sleep
    - "1000000"
    securityContext:
      allowPrivilegeEscalation: false
      capabilities:
        add:
          - NET_BIND_SERVICE
          - CHOWN
EOF
```

输出类似这样：

```
Error from server (Forbidden): error when creating "STDIN": pods "busybox-baseline" is forbidden: violates PodSecurity "restricted:latest": unrestricted capabilities (container "busybox" must set securityContext.capabilities.drop=["ALL"]; container "busybox" must not include "CHOWN" in securityContext.capabilities.add), runAsNonRoot != true (pod or container "busybox" must set securityContext.runAsNonRoot=true), seccompProfile (pod or container "busybox" must set securityContext.seccompProfile.type to "RuntimeDefault" or "Localhost")
```

我们把 Pod Security 级别改成 baseline，再试一次。

```
# enforces a "baseline" security policy and warns / audits on restricted
kubectl label --overwrite ns verify-pod-security \
  pod-security.kubernetes.io/enforce=baseline \
  pod-security.kubernetes.io/warn=restricted \
  pod-security.kubernetes.io/audit=restricted
```

```
cat <<EOF | kubectl -n verify-pod-security apply -f -
apiVersion: v1
kind: Pod
metadata:
  name: busybox-baseline
spec:
  containers:
  - name: busybox
    image: busybox
    args:
    - sleep
    - "1000000"
    securityContext:
      allowPrivilegeEscalation: false
      capabilities:
        add:
          - NET_BIND_SERVICE
          - CHOWN
EOF
```

输出类似下面这样。注意警告内容与上面测试里的错误消息一致，但 Pod 仍然被成功创建了。

```
Warning: would violate PodSecurity "restricted:latest": unrestricted capabilities (container "busybox" must set securityContext.capabilities.drop=["ALL"]; container "busybox" must not include "CHOWN" in securityContext.capabilities.add), runAsNonRoot != true (pod or container "busybox" must set securityContext.runAsNonRoot=true), seccompProfile (pod or container "busybox" must set securityContext.seccompProfile.type to "RuntimeDefault" or "Localhost")
pod/busybox-baseline created
```

记住，我们把 `verify-pod-security` 命名空间的 `warn` 设成了 restricted profile。可以运行 `kubectl -n verify-pod-security get pods` 确认它在运行。清理用：

```
kubectl -n verify-pod-security delete pod busybox-baseline
```

### restricted 级别与工作负载

[restricted 策略](https://kubernetes.io/docs/concepts/security/pod-security-standards/#restricted)要求拒绝一切特权参数。它最安全，代价是复杂度。restricted 策略只允许容器添加 `NET_BIND_SERVICE` 这一个 capability。

我们前面已经测过 restricted 作为阻断函数的效果，现在试着让某个工作负载满足它的全部条件。

首先，最后一次重新应用 restricted profile。

```
# enforces a "restricted" security policy and audits on restricted
kubectl label --overwrite ns verify-pod-security \
  pod-security.kubernetes.io/enforce=restricted \
  pod-security.kubernetes.io/audit=restricted
```

```
cat <<EOF | kubectl -n verify-pod-security apply -f -
apiVersion: v1
kind: Pod
metadata:
  name: busybox-restricted
spec:
  containers:
  - name: busybox
    image: busybox
    args:
    - sleep
    - "1000000"
    securityContext:
      allowPrivilegeEscalation: false
      capabilities:
        add:
          - NET_BIND_SERVICE
EOF
```

输出类似这样：

```
Error from server (Forbidden): error when creating "STDIN": pods "busybox-restricted" is forbidden: violates PodSecurity "restricted:latest": unrestricted capabilities (container "busybox" must set securityContext.capabilities.drop=["ALL"]), runAsNonRoot != true (pod or container "busybox" must set securityContext.runAsNonRoot=true), seccompProfile (pod or container "busybox" must set securityContext.seccompProfile.type to "RuntimeDefault" or "Localhost")
```

这是因为 restricted profile 明确要求某些字段必须设为最安全的取值。

通过强制显式取值，manifest 变得更具声明性，你的整个安全模型也能向左移。在 `restricted` 执行级别下，企业可以基于被允许的 manifest 来审计集群的合规性。

我们逐个修正每条警告，得到下面这个文件：

```
cat <<EOF | kubectl -n verify-pod-security apply -f -
apiVersion: v1
kind: Pod
metadata:
  name: busybox-restricted
spec:
  containers:
  - name: busybox
    image: busybox
    args:
    - sleep
    - "1000000"
    securityContext:
      seccompProfile:
        type: RuntimeDefault
      runAsNonRoot: true
      allowPrivilegeEscalation: false
      capabilities:
        drop:
          - ALL
        add:
          - NET_BIND_SERVICE
EOF
```

输出类似这样：

```
pod/busybox-restricted created
```

运行 `kubectl -n verify-pod-security get pods` 确认它在运行。输出类似这样：

```
NAME               READY   STATUS                       RESTARTS   AGE
busybox-restricted   0/1     CreateContainerConfigError   0          2m26s
```

我们用 `kubectl -n verify-pod-security describe pod busybox-restricted` 看看容器为什么起不来。输出类似这样：

```
Events:
  Type     Reason     Age                    From               Message
  ----     ------     ----                   ----               -------
  Warning  Failed     2m29s (x8 over 3m55s)  kubelet            Error: container has runAsNonRoot and image will run as root (pod: "busybox-restricted_verify-pod-security(a4c6a62d-2166-41a9-b288-20df17cf5c90)", container: busybox)
```

要解决这个问题，把运行时有效 UID（`runAsUser`）设为一个非零（非 root）值，或者使用 `nobody` 的 UID（65534）。

```
# delete the original pod
kubectl -n verify-pod-security delete pod busybox-restricted

# create the pod again with new runAsUser
cat <<EOF | kubectl -n verify-pod-security apply -f -
apiVersion: v1
kind: Pod
metadata:
  name: busybox-restricted
spec:
  securityContext:
    runAsUser: 65534
  containers:
  - name: busybox
    image: busybox
    args:
    - sleep
    - "1000000"
    securityContext:
      seccompProfile:
        type: RuntimeDefault
      runAsNonRoot: true
      allowPrivilegeEscalation: false
      capabilities:
        drop:
          - ALL
        add:
          - NET_BIND_SERVICE
EOF
```

运行 `kubectl -n verify-pod-security get pods` 确认它在运行。输出类似这样：

```
NAME                 READY   STATUS    RESTARTS   AGE
busybox-restricted   1/1     Running   0          25s
```

清理演示环境（restricted Pod 与命名空间）：

```
kubectl delete namespace verify-pod-security
```

> 💡 **译注**：为什么 `runAsNonRoot: true` 会变成 `CreateContainerConfigError` 而不是被准入拒绝？因为准入控制器只能看 manifest——它确认你声明了「必须以非 root 运行」，就放行了。而镜像是否真的以非 root 用户运行，要等 kubelet 拉起容器、读到镜像的 `USER` 指令时才知道。busybox 镜像默认用户是 root，于是 kubelet 在最后一步拒绝启动。这也是 Pod Security 的一个重要边界：它校验的是声明，不是镜像的实际行为，所以还需要 `runAsUser` 这类显式约束把声明和现实对齐。

此时，如果你想深入了解 Linux 权限或者某个容器具体被允许做什么，可以 exec 进入控制平面，用 `containerd` 和 `crictl inspect` 玩一玩。

```
# if using docker, shell into the control plane
docker exec -it kind-control-plane bash

# list running containers
crictl ps

# inspect each one by container ID
crictl inspect <CONTAINER ID>
```

### 应用集群级策略

除了给命名空间打 label 配置策略，你还可以用 AdmissionConfiguration 资源配置集群范围的策略与豁免。

使用该资源时，策略定义默认在整个集群生效，而任何通过命名空间 label 应用的策略都会优先生效。

`AdmissionConfiguration` 配置文件没有运行时可配置的 API，所以集群管理员需要通过 API server 上的 `--admission-control-config-file` 参数指定该文件的路径。

在下面这个资源里，我们强制执行 baseline 策略，同时用 baseline 做 warn 和 audit，并让 kube-system 命名空间豁免于该策略。

不建议在安装之后再改动控制平面/集群，所以我们新建一个集群，并在所有命名空间上应用默认策略。

首先，删除当前集群。

```
kind delete cluster
```

创建一个 Pod Security 配置：`enforce` 与 `audit` 用 baseline 策略，同时用 restricted profile 给最终用户 `warn`。

```
cat <<EOF > pod-security.yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: PodSecurity
  configuration:
    apiVersion: pod-security.admission.config.k8s.io/v1beta1
    kind: PodSecurityConfiguration
    defaults:
      enforce: "baseline"
      enforce-version: "latest"
      audit: "baseline"
      audit-version: "latest"
      warn: "restricted"
      warn-version: "latest"
    exemptions:
      # Array of authenticated usernames to exempt.
      usernames: []
      # Array of runtime class names to exempt.
      runtimeClasses: []
      # Array of namespaces to exempt.
      namespaces: [kube-system]
EOF
```

更多可选配置项，请参考官方的[*standards admission controller*](https://kubernetes.io/docs/tasks/configure-pod-container/enforce-standards-admission-controller/#configure-the-admission-controller) 文档。

现在我们有了默认的 baseline 策略。接下来把它传给 kind 配置，以启用 API server 参数 `--admission-control-config-file` 并传入策略文件。要给 kind 集群传文件，得用配置文件传递额外的安装指令。Kind 使用 `kubeadm` 来供给集群，该配置文件可以通过 `kubeadmConfigPatches` 做进一步定制。在我们的例子里，本地文件被挂载到控制平面节点的 `/etc/kubernetes/policies/pod-security.yaml`，然后再挂载进 `apiServer` 容器。同时我们传入指向策略位置的 `--admission-control-config-file` 参数。

```
cat <<EOF > kind-config.yaml
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
- role: control-plane
  kubeadmConfigPatches:
  - |
    kind: ClusterConfiguration
    apiServer:
        # enable admission-control-config flag on the API server
        extraArgs:
          admission-control-config-file: /etc/kubernetes/policies/pod-security.yaml
        # mount new file / directories on the control plane
        extraVolumes:
          - name: policies
            hostPath: /etc/kubernetes/policies
            mountPath: /etc/kubernetes/policies
            readOnly: true
            pathType: "DirectoryOrCreate"
  # mount the local file on the control plane
  extraMounts:
  - hostPath: ./pod-security.yaml
    containerPath: /etc/kubernetes/policies/pod-security.yaml
    readOnly: true
EOF
```

用上面定义的 kind 配置文件创建一个新集群。

```
kind create cluster --image kindest/node:v1.23.0 --config kind-config.yaml
```

我们看看 default 命名空间。

```
kubectl describe namespace default
```

输出类似这样：

```
Name:         default
Labels:       kubernetes.io/metadata.name=default
Annotations:  <none>
Status:       Active

No resource quota.

No LimitRange resource.
```

我们新建一个命名空间，看 label 是否在那里生效。

```
kubectl create namespace test-defaults
kubectl describe namespace test-defaults
```

结果一样。

```
Name:         test-defaults
Labels:       kubernetes.io/metadata.name=test-defaults
Annotations:  <none>
Status:       Active

No resource quota.

No LimitRange resource.
```

那 privileged 工作负载能部署吗？

```
cat <<EOF | kubectl -n test-defaults apply -f -
apiVersion: v1
kind: Pod
metadata:
  name: busybox-privileged
spec:
  containers:
  - name: busybox
    image: busybox
    args:
    - sleep
    - "1000000"
    securityContext:
      allowPrivilegeEscalation: true
EOF
```

嗯……能。至少默认的 `warn` 级别是在生效的。

```
Warning: would violate PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "busybox" must set securityContext.allowPrivilegeEscalation=false), unrestricted capabilities (container "busybox" must set securityContext.capabilities.drop=["ALL"]), runAsNonRoot != true (pod or container "busybox" must set securityContext.runAsNonRoot=true), seccompProfile (pod or container "busybox" must set securityContext.seccompProfile.type to "RuntimeDefault" or "Localhost")
pod/busybox-privileged created
```

用 `kubectl -n test-defaults delete pod/busybox-privileged` 删掉这个 Pod。

我的配置到底生效了吗？

```
# if using docker, shell into the control plane
docker exec -it kind-control-plane bash

# cat out the file we mounted
cat /etc/kubernetes/policies/pod-security.yaml

# check the api server logs
cat /var/log/containers/kube-apiserver*.log

# check the api server config
cat /etc/kubernetes/manifests/kube-apiserver.yaml
```

**更新：**baseline 策略是允许 `allowPrivilegeEscalation` 的。虽然我在这里看不到 Pod Security 的默认执行级别，但它们确实是生效的。我们换一个违反 baseline 的 manifest，申请 hostNetwork 访问试试。

```
# delete the original pod
kubectl -n test-defaults delete pod busybox-privileged

cat <<EOF | kubectl -n test-defaults apply -f -
apiVersion: v1
kind: Pod
metadata:
  name: busybox-privileged
spec:
  containers:
  - name: busybox
    image: busybox
    args:
    - sleep
    - "1000000"
  hostNetwork: true
EOF
```

输出类似这样：

```
Error from server (Forbidden): error when creating "STDIN": pods "busybox-privileged" is forbidden: violates PodSecurity "baseline:latest": host namespaces (hostNetwork=true)
```

#### 成功了！🎉🎉🎉

后来我发现，另一种检查机制是否按预期工作的方法，是查看 API server 的原始指标端点。

运行下面的命令：

```
kubectl get --raw /metrics | grep pod_security_evaluations_total
```

输出类似这样：

```
# HELP pod_security_evaluations_total [ALPHA] Number of policy evaluations that occurred, not counting ignored or exempt requests.
# TYPE pod_security_evaluations_total counter
pod_security_evaluations_total{decision="allow",mode="enforce",policy_level="baseline",policy_version="latest",request_operation="create",resource="pod",subresource=""} 2
pod_security_evaluations_total{decision="allow",mode="enforce",policy_level="privileged",policy_version="latest",request_operation="create",resource="pod",subresource=""} 0
pod_security_evaluations_total{decision="allow",mode="enforce",policy_level="privileged",policy_version="latest",request_operation="update",resource="pod",subresource=""} 0
pod_security_evaluations_total{decision="deny",mode="audit",policy_level="baseline",policy_version="latest",request_operation="create",resource="pod",subresource=""} 1
pod_security_evaluations_total{decision="deny",mode="enforce",policy_level="baseline",policy_version="latest",request_operation="create",resource="pod",subresource=""} 1
pod_security_evaluations_total{decision="deny",mode="warn",policy_level="restricted",policy_version="latest",request_operation="create",resource="controller",subresource=""} 2
pod_security_evaluations_total{decision="deny",mode="warn",policy_level="restricted",policy_version="latest",request_operation="create",resource="pod",subresource=""} 2
```

监控工具也可以采集这些指标，用于报表、评估或度量趋势。

## 清理

完成后，删除 kind 集群。

```
kind delete cluster
```

## 审计

审计是跟踪集群中哪些策略正在被执行的另一种方式。要基于 kind 配置审计，请查阅官方文档中关于[启用审计](https://kind.sigs.k8s.io/docs/user/auditing/)的说明。从[1.11 版本](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG/CHANGELOG-1.11.md#sig-auth)起，Kubernetes 审计日志包含两个 annotation，分别表示请求是否被授权（`authorization.k8s.io/decision`）以及该决定的原因（`authorization.k8s.io/reason`）。审计事件可以流式发送到 webhook，用于监控、跟踪或告警。

审计事件大致如下：

```
{"authorization.k8s.io/decision":"allow","authorization.k8s.io/reason":"","pod-security.kubernetes.io/audit":"allowPrivilegeEscalation != false (container \"busybox\" must set securityContext.allowPrivilegeEscalation=false), unrestricted capabilities (container \"busybox\" must set securityContext.capabilities.drop=[\"ALL\"]), runAsNonRoot != true (pod or container \"busybox\" must set securityContext.runAsNonRoot=true), seccompProfile (pod or container \"busybox\" must set securityContext.seccompProfile.type to \"RuntimeDefault\" or \"Localhost\")"}}
```

审计也是评估集群当前是否符合 Pod Security 的良好第一步。Kubernetes Enhancement Proposal（KEP）提示了这样一个未来：`baseline` [可能成为未打标签命名空间的默认值](https://github.com/kubernetes/enhancements/blob/master/keps/sig-auth/2579-psp-replacement/README.md#rollout-of-baseline-by-default-for-unlabeled-namespaces)。

下面是一个为 Pod Security 事件调优的 `audit-policy.yaml` 配置示例：

```
apiVersion: audit.k8s.io/v1
kind: Policy
rules:
- level: RequestResponse
  resources:
    - group: "" # core API group
      resources: ["pods", "pods/ephemeralcontainers", "podtemplates", "replicationcontrollers"]
    - group: "apps"
      resources: ["daemonsets", "deployments", "replicasets", "statefulsets"]
    - group: "batch"
      resources: ["cronjobs", "jobs"]
  verbs: ["create", "update"]
  omitStages:
    - "RequestReceived"
    - "ResponseStarted"
    - "Panic"
```

启用审计之后，如果用的是 `--audit-log-path` 就去看配置的本地文件，如果用的是 `--audit-webhook-config-file` 就去看 webhook 的目的地。

如果使用文件（`--audit-log-path`），运行 `cat /PATH/TO/API/AUDIT.log | grep "is forbidden:"` 就能看到所有被拒绝工作负载的审计记录。

## 从 PSP 迁移

如果你已经在用 PSP，SIG Auth 编写了指南并[公布了脱离 PSP 的迁移步骤](https://kubernetes.io/docs/tasks/configure-pod-container/migrate-from-psp/)。

概括一下这个过程：

- 把所有现有 PSP 更新为不修改（non-mutating）的
- 以 `warn` 或 `audit` 模式应用 Pod Security 策略
- 把 Pod Security 策略升级到 `enforce` 模式
- 从 `--enable-admission-plugins` 中移除 `PodSecurityPolicy`

SIG Auth 曾讨论过提供工具来辅助迁移，但它被列为「可选的未来扩展」且目前不在范围内。更多[细节见 KEP](https://github.com/kubernetes/enhancements/blob/master/keps/sig-auth/2579-psp-replacement/README.md#automated-psp-migration-tooling)。

## 收尾

Pod Security 是一个很有前景的新特性，它提供了开箱即用的方式，让用户改善其工作负载的安全姿态。像任何走向 beta 的新增强特性一样，我们希望你去试用它、提供反馈，或者通过提交 GitHub issue、参加 SIG Auth 社区会议来分享经验。我们希望 Pod Security 能被部署到每个集群上——这是我们作为一个社区持续把 Kubernetes 安全放在心上的努力。

关于如何用 Pod Security Admission 特性启用「baseline」Pod Security Standards 的分步指南，请参考这些专门的[教程](https://kubernetes.io/docs/tutorials/security/)，它们涵盖了集群级与命名空间级所需的配置。

## 更多资源

- [官方 Pod Security 文档](https://kubernetes.io/docs/concepts/security/pod-security-admission/)
- [用命名空间标签强制执行 Pod Security Standards](https://kubernetes.io/docs/tasks/configure-pod-container/enforce-standards-namespace-labels/)
- [通过配置内置准入控制器强制执行 Pod Security Standards](https://kubernetes.io/docs/tasks/configure-pod-container/enforce-standards-admission-controller/)
- [官方 Kubernetes Enhancement Proposal](https://github.com/kubernetes/enhancements/blob/master/keps/sig-auth/2579-psp-replacement/README.md)（KEP）
- [PodSecurityPolicy 弃用：过去、现在与未来](https://kubernetes.io/blog/2021/04/06/podsecuritypolicy-deprecation-past-present-and-future/)
- [Hands on with Kubernetes Pod Security](https://medium.com/@LachlanEvenson/hands-on-with-kubernetes-pod-security-admission-b6cac495cd11)

---

## 总结

- **先分清「级别」和「模式」**：level（privileged/baseline/restricted）决定查什么，mode（enforce/audit/warn）决定查出来怎么处理。跨度最大的坑是把同一 level+version 同时配给 `warn` 和 `enforce`——`enforce` 先失败，`warn` 永远看不到。
- **迁移按四步走**：PSP 改成 non-mutating → `warn`/`audit` 观察 → 切 `enforce` → 从 `--enable-admission-plugins` 摘掉 `PodSecurityPolicy`。这个顺序的意义是先收集违规清单，再收紧，不会一夜之间把线上工作负载全拒绝。
- **准入只校验声明**：`runAsNonRoot: true` 通过准入不代表能跑起来，镜像默认用户是 root 时会在 kubelet 侧报 `CreateContainerConfigError`，必须用 `runAsUser` 把有效 UID 真正落定。
- **集群级配置无法热更新**：`AdmissionConfiguration` 通过 `--admission-control-config-file` 指定，改完必须重启 API server；命名空间 label 优先级更高，适合做例外。
- **上线前先用指标验收**：`pod_security_evaluations_total` 的 `decision`/`mode`/`policy_level` 标签能直接回答「策略到底生效了没有」，比猜默认值可靠。
- **它不替代策略引擎**：需要 mutate 自动修复、或需要逐字段白名单时，Pod Security 不是答案，得配合 Kyverno、Gatekeeper 一类工具。
