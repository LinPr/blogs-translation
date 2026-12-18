# 在生产环境中安全地做 Kubernetes 调试

> 原文标题：Securing Production Debugging in Kubernetes
> 原文链接：https://kubernetes.io/blog/2026/03/18/securing-production-debugging-in-kubernetes/
> 发布日期：2026-03-18
> 原文作者：Shridivya Sharma

---

## 核心要点

- 生产调试的高频反模式是「宽权限 + 共享跳板机 + 长期 SSH 密钥」：当场能解决问题，但审计变得困难，临时例外会固化成常态。
- 三层做法可以几乎不改现有工具链：RBAC 最小权限、短期且绑定身份的凭据、云原生版的「SSH 式握手」——即时（JIT）访问网关。
- 权限只授予 Group 或 ServiceAccount，永不授予个人用户；用户在组里进进出出由身份提供方（IdP）或 access broker 管理，RBAC 只管「这个组能做什么」。
- RBAC 能允许 `pods/exec`，但**无法限制会话里跑哪条命令**；命令级限制必须由 broker 或网关在读 JSON/XML 策略文件后执行，而该策略文件应像生产变更一样走 PR 评审。
- 客户端证书用 `CertificateSigningRequest` API 签发，`expirationSeconds: 1800` 即 30 分钟；私钥必须留在工程师本机（最好是 YubiKey/PIV 这类不可导出的硬件密钥）。
- 会话要绑定到「哪个集群、哪个 namespace，必要时到哪个 Pod/Node」，这样即使凭据被复用也无法越界；网关日志 + Kubernetes 审计日志共同构成「谁在何时做了什么」的证据链。

## 导读

线上出故障时，最快的做法往往是给一个 `cluster-admin`，然后祈祷没人滥用——代价是审计变得困难，临时例外慢慢固化成常态。作者给出的替代方案并不需要引入重型平台，而是用 Kubernetes 已有的三块积木搭出闭环：RBAC 定义「能做什么」，短期身份绑定凭据定义「谁、能多久」，JIT 网关定义「这次会话具体被允许做什么」。文中给出了可直接套用的 Role/RoleBinding、CertificateSigningRequest 与 kubeconfig 片段，也点出了 RBAC 天生的盲区：它能放行 `kubectl exec`，却管不了 exec 里敲的那条 `rm -rf`。

---

在生产调试过程中，最快的路径往往是宽权限，比如 `cluster-admin`（授予管理员级访问的 ClusterRole）、共享的堡垒机/跳板机，或者长期有效的 SSH 密钥。它在当下确实管用，但会带来两个常见问题：审计变得困难，而临时例外总有办法变成日常惯例。

本文给出我对良好实践的建议，适用于现有 Kubernetes 环境且只需极少的工具改动：

- 用 RBAC 实现最小权限
- 短期、绑定身份的凭据
- 云原生调试的「SSH 式握手」模型

一个保护生产调试工作流的好架构，是使用即时（just-in-time）安全 shell 网关（通常以按需创建的 Pod 形式部署在集群内）。它充当 SSH 式的「前门」，让临时访问真的只是临时的。你可以用短期、绑定身份的凭据完成认证，与网关建立会话，网关再借助 Kubernetes API 与 RBAC 控制你能做什么，例如 `pods/log`、`pods/exec` 与 `pods/portforward`。会话会自动过期，网关日志与 Kubernetes 审计日志都会记录谁在何时访问了什么——不需要共享堡垒机账号，也不需要长期密钥。

![JIT 调试访问链路：工程师用短期且绑定身份的凭据打开到按需网关的会话，网关再以 Kubernetes RBAC 为准代为执行动作，会话到期即失效。](/images/posts/kubernetes/713-securing-production-debugging-in-kubernetes/01-jit-flow.svg)

## 1）在 Kubernetes RBAC 之上加一层 access broker

RBAC 控制「谁能在 Kubernetes 里做什么」。许多 Kubernetes 环境主要依赖 RBAC 做授权，尽管 Kubernetes 也支持 Webhook 授权等其他授权模式。你可以直接用 Kubernetes RBAC 施加访问控制，也可以在集群前面放一个底层仍然依赖 Kubernetes 权限的 access broker。无论哪种模型，Kubernetes RBAC 都是「Kubernetes API 允许什么、在什么范围允许」的真相来源。

access broker 提供了 RBAC 无法很好覆盖的控制。例如，它可以决定某个请求是自动批准还是需要人工审批、某个用户能否执行命令、以及一次会话中允许哪些命令。它还可以管理组成员关系，让你把权限授予组而不是个人用户。Kubernetes RBAC 可以允许 `pods/exec` 这类动作，但它无法限制 exec 会话内部运行哪些命令。

在这种模型下，Kubernetes RBAC 定义某个用户或组（例如某个 namespace 里的 on-call 团队）被允许的动作。我建议只定义针对组或 ServiceAccount 的访问规则——**永远不要针对个人用户**。之后由 broker 或身份提供方按需把用户加入或移出该组。

broker 还可以在其之上施加额外策略，比如交互式会话中允许哪些命令、哪些请求可以自动批准、哪些需要人工审批。这些策略可以放在 JSON 或 XML 文件里，并通过代码评审来维护，因此每次更新都走正式的 PR，像其他生产变更一样被评审。

> 💡 **译注**：为什么反复强调「授权给组」而不是「授权给个人」？因为 RBAC 里一旦出现 `subjects: [{kind: User, name: alice}]`，人员流动、转岗、离职时就必然出现「权限该删但没人记得删」的残留，而这类残留是审计时最难解释的。把 RBAC 绑到组、把组的成员关系交给 IdP 或 broker，可以让「谁有权限」这个问题始终只有一个自动化答案。同理，命令级管控之所以必须放到 broker，是因为 RBAC 的粒度只到 API 动词（`get`/`create`），而 `exec` 是一个「隧道」——隧道建起来之后，里面跑什么，apiserver 根本看不见。

### 示例：namespace 级的 on-call 调试 Role

```
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: oncall-debug
  namespace: <namespace>
rules:
  # Discover what’s running
  - apiGroups: [""]
    resources: ["pods", "events"]
    verbs: ["get", "list", "watch"]

  # Read logs
  - apiGroups: [""]
    resources: ["pods/log"]
    verbs: ["get"]

  # Interactive debugging actions
  - apiGroups: [""]
    resources: ["pods/exec", "pods/portforward"]
    verbs: ["create"]

  # Understand rollout/controller state
  - apiGroups: ["apps"]
    resources: ["deployments", "replicasets"]
    verbs: ["get", "list", "watch"]

  # Optional: allow kubectl debug ephemeral containers
  - apiGroups: [""]
    resources: ["pods/ephemeralcontainers"]
    verbs: ["update"]
```

把 Role 绑定到组（而不是个人用户），这样成员关系可以通过身份提供方管理：

```
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: oncall-debug
  namespace: <namespace>
subjects:
  - kind: Group
    name: oncall-<team-name>
    apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: Role
  name: oncall-debug
  apiGroup: rbac.authorization.k8s.io
```

## 2）短期、绑定身份的凭据

目标是使用短期、绑定身份的凭据，把一次会话明确地关联到一个真实的人，并且很快过期。这类凭据可以包含用户身份以及被允许做什么的范围。它们通常用留在工程师手上的私钥签名，例如硬件支持的密钥（如 YubiKey），因此在没有该密钥的情况下无法伪造。

你可以用 Kubernetes 原生认证实现这一点（例如客户端证书或基于 OIDC 的流程），也可以让上一节的 access broker 代表用户签发短期凭据。在很多部署中，Kubernetes 仍然基于已认证的身份与组/claims 用 RBAC 施加权限。如果你使用 access broker，它还可以在凭据里编码额外的范围约束，并在会话期间强制执行，例如该会话适用于哪个集群或 namespace、针对 Pod 或 Node 允许哪些动作（或已批准的命令）。无论哪种方式，凭据都应由证书颁发机构（CA）签发，并且该 CA 应定期轮换（例如每季度），以限制长期风险。

### 方案 A：短期 OIDC token

许多托管 Kubernetes 集群已经提供短期 token。关键是要确保 kubeconfig 会自动刷新它们，而不是把一个长期 token 拷进文件。

例如：

```
users:
- name: oncall
  user:
    exec:
      apiVersion: client.authentication.k8s.io/v1
      command: cred-helper
      args: ["--cluster=prod", "--ttl=30m"]
```

### 方案 B：短期客户端证书（X.509）

如果你的 API server（或上一节的 access broker）被配置为信任某个客户端 CA，你就可以用短期客户端证书来做调试访问。思路是：

- 私钥在工程师的机器上生成并保存（理想情况下是硬件支持的，比如 YubiKey/PIV token 中不可导出的密钥）
- 签发一张短期证书（通常通过 [CertificateSigningRequest](https://kubernetes.io/docs/reference/access-authn-authz/certificate-signing-requests/#certificate-signing-requests) API，或上一节的 access broker，并带上 TTL）
- RBAC 把已认证的身份映射到一个最小 Role

用 Kubernetes 的 CertificateSigningRequest API 可以很直接地把它运作起来。

在本地生成密钥与 CSR：

```
# Generate a private key.
# This could instead be generated within a hardware token;
# OpenSSL and several similar tools include support for that.
openssl genpkey -algorithm Ed25519 -out oncall.key

openssl req -new -key oncall.key -out oncall.csr \
  -subj "/CN=user/O=oncall-payments"
```

创建一个带短过期时间的 CertificateSigningRequest：

```
apiVersion: certificates.k8s.io/v1
kind: CertificateSigningRequest
metadata:
  name: oncall-<user>-20260218
spec:
  request: <base64-encoded oncall.csr>
  signerName: kubernetes.io/kube-apiserver-client
  expirationSeconds: 1800  # 30 minutes
  usages:
    - client auth
```

CSR 被批准并签发之后，你取出签好的证书，与私钥一起用于认证，例如通过 kubectl。

## 3）用即时访问网关执行调试命令

拿到短期凭据之后，你可以用它们向即时访问网关打开一个安全 shell 会话——该网关通常通过 SSH 暴露、按需创建。如果网关通过 SSH 暴露，一个常见模式是为该会话给工程师签发短期 OpenSSH 用户证书。网关信任你的 SSH 用户 CA，在连接时对工程师做认证，然后在代表用户调用 Kubernetes API 之前应用已批准的会话策略。OpenSSH 证书与 Kubernetes 的 X.509 客户端证书是两套东西，因此通常被视为两个独立的层。

建立起来的会话还应当被限定范围，使其无法在批准范围之外被复用。例如，网关或 broker 可以把它限制在特定的集群与 namespace，并可选地进一步缩小到某个 Pod 或 Node。这样一来，即使有人试图复用这份访问权限，也无法在预期范围之外生效。会话建立之后，网关只执行被允许的动作，并记录发生了什么以供审计。

### 示例：namespace 范围的 role binding

```
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: jit-debug
  namespace: <namespace>
  annotations:
    kubernetes.io/description: >
      Colleagues performing semi-privileged debugging, with access provided
      just in time and on demand.
rules:
  - apiGroups: [""]
    resources: ["pods", "pods/log"]
    verbs: ["get", "list", "watch"]
  - apiGroups: [""]
    resources: ["pods/exec"]
    verbs: ["create"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: jit-debug
  namespace: <namespace>
subjects:
  - kind: Group
    name: jit:oncall:<namespace>   # mapped from the short-lived credential (cert/OIDC)
    apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: Role
  name: jit-debug
  apiGroup: rbac.authorization.k8s.io
```

这些 RBAC 对象及其定义的规则，只允许在指定 namespace 内调试；访问其他 namespace 的尝试会被拒绝。

### 示例：集群范围的 role binding

```
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: jit-cluster-read
rules:
  - apiGroups: [""]
    resources: ["nodes", "namespaces"]
    verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: jit-cluster-read
subjects:
  - kind: Group
    name: jit:oncall:cluster
    apiGroup: rbac.authorization.k8s.io
roleRef:
  kind: ClusterRole
  name: jit-cluster-read
  apiGroup: rbac.authorization.k8s.io
```

这些 RBAC 规则授予集群范围的只读访问（例如对节点与 namespace），只应用于确实需要集群级资源的工作流。

像「只允许这个 Pod/Node」或「只允许这些命令」这类更细的限制，通常由访问网关/broker 在会话期间执行；不过 Kubernetes 也提供了其他选项，例如用 ValidatingAdmissionPolicy 限制写操作、用 webhook 授权实现跨 verb 的自定义授权。

在访问控制更严格的环境里，你可以再加一层短期的会话中介层，把「建立会话」与「执行特权动作」分开。两层都是临时的、都使用绑定身份的过期凭据，并各自产生独立的审计轨迹。中介层负责会话建立与转发，执行层只执行经 RBAC 授权的 Kubernetes 动作。这种分离通过收窄职责、按步骤限定凭据范围、端到端强制会话过期，可以降低暴露面。

## 参考

- [Authorization](https://kubernetes.io/docs/reference/access-authn-authz/authorization/)
- [Using RBAC Authorization](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)
- [Authenticating](https://kubernetes.io/docs/reference/access-authn-authz/authentication/)
- [Certificates and Certificate Signing Requests](https://kubernetes.io/docs/reference/access-authn-authz/certificate-signing-requests/)
- [Issue a Certificate for a Kubernetes API Client Using a CertificateSigningRequest](https://kubernetes.io/docs/tasks/tls/certificate-issue-client-csr/)
- [Role Based Access Control Good Practices](https://kubernetes.io/docs/concepts/security/rbac-good-practices/)

*免责声明：本文所述观点仅代表作者本人，不代表其雇主或任何其他组织的观点。*

---

## 总结

- **三层各管一段**：RBAC 管「这个身份允许调用哪些 API 动词」，短期凭据管「这个身份能维持多久」，JIT 网关管「这次会话具体能做哪些动作、限定在哪个范围」。三者缺一，就会出现「权限对但能跑任意命令」或「审计有日志但没人能解释」的漏洞。
- **最容易忽略的盲区是命令级控制**：`pods/exec` 一旦授予就是一条隧道，RBAC 看不见隧道里的内容；需要命令白名单时，必须靠 broker/网关，且策略文件要走 PR 评审。
- **凭据绑定的核心是私钥不出本机**：硬件密钥 + 短 TTL 客户端证书（示例里是 1800 秒）让「凭据泄露」的窗口从年缩短到分钟，同时 CA 要定期轮换。
- **范围限定是最后一道闸**：把会话固定到集群 + namespace（必要时到 Pod/Node），即使凭据被复用也无法越界；`jit:oncall:<namespace>` 这种命名把范围直接编码进组名，便于审计时一眼看清。
- **审计靠两条独立日志**：网关日志记录「谁通过网关做了什么」，Kubernetes 审计日志记录「apiserver 收到了什么请求」，两者交叉印证才有说服力。
- 一句话：把「临时权限」做成一条有开始、有结束、全程留痕的会话，而不是一张长期有效、永远没人回收的门禁卡。
