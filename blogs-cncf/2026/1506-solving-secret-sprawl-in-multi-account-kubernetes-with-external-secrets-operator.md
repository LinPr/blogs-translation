# 用 External Secrets Operator 解决多账号 Kubernetes 的密钥散乱问题

> 原文标题：Solving secret sprawl in multi-account Kubernetes with External Secrets Operator
> 原文链接：https://www.cncf.io/blog/2026/06/09/solving-secret-sprawl-in-multi-account-kubernetes-with-external-secrets-operator/
> 发布日期：2026-06-09
> 原文作者：Viktoria Bisova（Itigix DevOps 工程师）

---

## 核心要点

- 问题不是「怎么在 Kubernetes 里放密钥」，而是「同一份共享凭据如何跨多个独立 AWS 账号、命名空间、集群一致地分发与轮换」。
- 解法是把**存储**与**消费**解耦：Bitwarden Secrets Manager 作为唯一事实来源，每个集群里的 ESO 负责把它同步成本地 Kubernetes `Secret`。
- 轮换从「逐个账号手动改」变成「在 Bitwarden 改一次，`refreshInterval` 到期后各集群自动跟上」——文中设为 **15 分钟**。
- 密钥后端是可替换的：ESO 支持 HashiCorp Vault、AWS Secrets Manager、Azure Key Vault、Google Secret Manager、Bitwarden 等，链路形态完全一致。
- Bitwarden 后端需要 ESO 的 SDK server 走 HTTPS，因此要先用 cert-manager 造一套自签 CA 与证书，再以 `bitwarden-sdk-server.enabled=true` 安装。
- 用 `ClusterSecretStore`（集群级）而非 `SecretStore`（命名空间级），让任意命名空间的开发者都能引用同一份认证配置。

## 导读

几乎所有把 dev / staging / prod 拆到不同账号或集群的团队，都会在设计「新环境自动化」时撞上同一堵墙：非生产环境共用一套第三方 sandbox 凭据，而这些凭据散落在每个账号各自的 AWS Secrets Manager 里，一换 key 就要逐个账号手动改。Itigix 在为 AWS EKS 客户做环境自动化时遇到了这个问题，方案是 External Secrets Operator（ESO）+ Bitwarden Secrets Manager。这篇文章既讲架构判断，也给了从 cert-manager、ClusterSecretStore 到 ExternalSecret 的完整可复制步骤——即便你不用 Bitwarden，这套形态也能平移到任何 ESO 支持的密钥后端。

---

Kubernetes 里的基础设施供给已经越来越自动化，但随着环境增长，密钥管理往往仍是难点。组织通常会把 dev、staging、prod 工作负载拆到不同集群、命名空间或云账号里，以提升安全性并缩小爆炸半径。这种隔离是有益的，但它带来一个反复出现的运维问题：共享凭据应该如何在那些边界之间一致地分发与轮换？我们团队最近为一位运行在 AWS EKS 上的客户设计可扩展环境时就撞上了这个问题。

我们要解决的这个问题并不只属于 AWS，也不只属于云基础设施。无论你跑在 Azure、Google Cloud、多云环境、本地基础设施上，还是用 KIND、Minikube 这类工具自动化本地开发环境，痛点完全一样：如何在隔离边界之间无缝复制密钥。每个环境（Dev、Staging、Prod）都位于各自独立的账号、命名空间或集群中。这种隔离对安全和爆炸半径控制非常理想，却引入了可观的运维复杂度。你如何在不手工复制粘贴的前提下，把这些共享密钥复制到各个隔离环境？

本文讲我们如何用 [External Secrets Operator](https://external-secrets.io/latest/)（ESO）和 [Bitwarden Secrets Manager](https://bitwarden.com/products/secrets-manager/) 解决多账号密钥同步问题。

### 挑战：跨隔离环境管理共享密钥

我们的客户运行着两个应用，都重度依赖第三方集成。在为「供给新环境」设计自动化时，我们撞了墙：

1. **共享凭据：** 在非生产环境中，这些应用共用同一套第三方工具的「sandbox」凭据。
2. **存储碎片化：** 每个 EKS 集群位于独立的 AWS 账号。若每个账号各用一份 AWS Secrets Manager，那么当某个第三方 API key 轮换时，我们必须在每一个 AWS 账号里手动更新它。

**集中管理：** 我们想要共享凭据的单一事实来源，好让密钥轮换只在一个地方发生，并自动传播到消费它的环境。最根本的需求是把密钥存储与密钥消费分离开。

### 解法：用 External Secrets Operator 当桥

我们选择 External Secrets Operator（ESO），因为它提供了一套 Kubernetes 原生的调节（reconciliation）模型，可以把外部密钥管理系统里的密钥同步进 Kubernetes 的 [Secret](https://kubernetes.io/docs/concepts/configuration/secret/) API。这样应用可以继续消费标准的 Kubernetes Secret，而事实来源留在集群之外。

后端存储我们选了 Bitwarden Secrets Manager。理由很务实：客户在全组织范围内已经在用 Bitwarden 的 Password Manager，因此推荐他们的 Secrets Manager 很自然，也让我们能在一个地方维护整个组织的访问控制。

ESO 的优势之一是它的 provider 无关设计。该 operator 支持众多密钥后端，包括 HashiCorp Vault、AWS Secrets Manager、Azure Key Vault、Google Secret Manager、Bitwarden Secrets Manager 等。在本实现中我们选择 Bitwarden，是因为它契合客户既有的凭据管理实践。无论用哪个 provider，形态都一样：密钥集中存储，让 ESO 把它们同步到所有账号下每个集群的 Kubernetes Secret。

> 💡 **译注**：为什么这一步是关键？如果继续用「每个账号一份 AWS Secrets Manager」，那么密钥数量会随环境数线性增长，轮换成本也线性增长——而轮换失败通常不会立刻报错，只会表现为某天某个环境突然 401。把存储收敛成一个事实来源、把分发交给带 `refreshInterval` 的控制器，本质上是把「N 处状态」降成「1 处状态 + N 个派生副本」，这才让「2 个集群还是 200 个集群」变成同一件事。

### 架构如何运作

从高层看，这套架构由三个组件构成：

1. 一个集中式密钥管理系统，充当事实来源。
2. 运行在每个 Kubernetes 集群内的 External Secrets Operator。
3. 由 ESO 生成并维护、供应用消费的 Kubernetes Secret。

下图是这条同步链路：

{{< figure src="/images/posts/cncf/1506-solving-secret-sprawl-in-multi-account-kubernetes-with-external-secrets-operator/01-eso-sync.svg"
    caption="跨账号同步模型：Bitwarden 里只维护一份共享密钥，每个独立 AWS 账号下的 ESO 按 refreshInterval 拉取并生成同名的本地 Secret，轮换只在源头发生一次。" >}}

当创建一个 `ExternalSecret` 资源时，ESO 会从外部 provider 取回被引用的密钥，并创建或更新对应的 Kubernetes Secret。调节循环会持续检查更新，并按配置的刷新间隔同步变更。

这种做法把密钥存储与密钥消费解耦，同时让应用继续使用标准的 Kubernetes 原生机制。

### 具体实现

下面是在 Kubernetes 环境中配置它的分步指南。虽然我们用 Terraform 自动化了所有这些资源，但为了清晰，本指南给出的是直接命令。自动化代码见这个 [GitHub 仓库](https://github.com/vdimitrova03/automation-bitwarden-eso-k8s)。

**前置条件**

- 一个 Kubernetes 集群（EKS、AKS、GKE 或其他）。
- 本地已安装 kubectl 与 helm。
- 对某个受支持的**密钥管理 provider** 有访问权限。本示例使用 Bitwarden Secrets Manager，但同一套流程可以适配 ESO 支持的其他 provider。

**步骤 1：为 ESO 与 Bitwarden SDK 之间的通信加固**

ESO 与 Bitwarden SDK 的集成需要安全的 HTTPS 通信。

1. 为了在集群内动态处理 TLS 证书，我们先安装 [**Cert Manager**](https://cert-manager.io/docs/installation/helm/)。

```
helm repo add jetstack https://charts.jetstack.io 
helm repo update 

helm install cert-manager jetstack/cert-manager \
  --namespace cert-manager \
  --create-namespace \
  --set installCRDs=true
```

2. 创建一个自签名的 ClusterIssuer：

```
cat <<EOF | kubectl apply -f -
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: bitwarden-bootstrap-issuer
spec:
  selfSigned: {}
EOF
```

3. 创建 external-secrets 命名空间，并在该命名空间内生成根 CA 证书：

```
kubectl create namespace external-secrets

cat <<EOF | kubectl apply -f -
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: bitwarden-bootstrap-certificate
  namespace: external-secrets
spec:
  commonName: bitwarden-tls-ca
  isCA: true
  secretName: bitwarden-ca-certs
  issuerRef:
    name: bitwarden-bootstrap-issuer
    kind: ClusterIssuer
EOF
```

4. 创建本地 Issuer，以及 Bitwarden SDK server 将用于其 HTTPS 端点的最终 TLS 证书。

```
cat <<EOF | kubectl apply -f -
apiVersion: cert-manager.io/v1
kind: Issuer
metadata:
  name: bitwarden-certificate-issuer
  namespace: external-secrets
spec:
  ca:
    secretName: bitwarden-ca-certs
---
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: bitwarden-tls-certs
  namespace: external-secrets
spec:
  secretName: bitwarden-tls-certs
  dnsNames:
    - bitwarden-sdk-server.external-secrets.svc.cluster.local
    - external-secrets-bitwarden-sdk-server.external-secrets.svc.cluster.local
    - localhost
  issuerRef:
    name: bitwarden-certificate-issuer
    kind: Issuer
EOF
```

**步骤 2：安装带 Bitwarden 支持的 External Secrets Operator**

接下来安装 ESO。这里关键是显式启用 Bitwarden SDK，因为它会拉起与 Bitwarden API 通信所需的 service。

```
helm repo add external-secrets https://charts.external-secrets.io 

helm install external-secrets external-secrets/external-secrets \
  --namespace external-secrets \
  --set installCRDs=true \
  --set "bitwarden-sdk-server.enabled=true"
```

**步骤 3：认证**

我们在 Bitwarden 门户中生成了一个 [**Machine Account Access Token**](https://bitwarden.com/help/access-tokens/)。这个 token 授予对存放应用密钥的特定项目的只读访问权限。密钥 provider 需要凭据，让 ESO 能代表工作负载取回密钥。本示例使用的 machine account token 具有只读权限，作用域限定在存放应用密钥的项目上。按照最小权限原则，这个账号只应被授予同步所需的权限。

我们把该 token 存成一个标准的 Kubernetes Secret，供 ESO 认证使用：

```
cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: Secret
metadata:
  name: bitwarden-access-token
  namespace: external-secrets
type: Opaque
stringData:
  token: <YOUR_BITWARDEN_ACCESS_TOKEN>
EOF
```

*注：你也可以给访问 token 授予写权限。可以通过 ESO 的 PushSecret API 配置 External Secrets Operator，把密钥反向创建到 Bitwarden 里。*

**步骤 4：创建 ClusterSecretStore**

在 ESO 里，SecretStore 定义了如何与 provider 对话。我们选择了 ClusterSecretStore（全局作用域），这样任意命名空间的开发者都能引用这个中心 store，而不必各自重新配置认证。

```
cat <<EOF | kubectl apply -f -
apiVersion: external-secrets.io/v1
kind: ClusterSecretStore
metadata:
  name: bitwarden-global-store
spec:
  provider:
    bitwardensecretsmanager:
      apiURL: https://vault.bitwarden.eu./api
      identityURL: https://vault.bitwarden.eu./identity
      auth:
        secretRef:
          credentials:
            key: token
            name: bitwarden-access-token
            namespace: external-secrets
      bitwardenServerSDKURL: https://bitwarden-sdk-server.external-secrets.svc.cluster.local:9998
      caProvider:
        type: Secret
        name: bitwarden-ca-certs
        key: ca.crt
        namespace: external-secrets
      organizationID: <YOUR_ORGANIZATION_ID>
      projectID: <YOUR_PROJECT_ID>
EOF
```

**步骤 5：同步（ExternalSecret）**

最后创建 ExternalSecret。这个资源告诉 operator：「去 Bitwarden 取名为 `stripe-api-key` 的密钥，然后创建一个名为 `payment-creds` 的 Kubernetes Secret。」

```
cat <<EOF | kubectl apply -f -
apiVersion: external-secrets.io/v1
kind: ExternalSecret
metadata:
  name: app-payment-creds
  namespace: app-backend
spec:
  refreshInterval: 15m   # Automatically rotate every 15 minutes
  secretStoreRef:
    name: bitwarden-global-store
    kind: ClusterSecretStore
  target:
    name: payment-creds     # The name of the resulting K8s Secret
    creationPolicy: Owner
  data:
  - secretKey: api_key      # Key inside the K8s Secret
    remoteRef:
      key: "<YOUR_NAME_OR_ID_SECRET_HERE"    # Name/ID of the secret in Bitwarden
EOF
```

### 结果：规模化的集中式密钥管理

通过采用 External Secrets Operator 与集中式密钥 provider，我们把密钥管理从环境供给中解耦了出来。新集群可以直接消费已有密钥而无需手动复制，凭据轮换在单一位置发生，而不是横跨多个账号或环境。

现在，当我们供给一个新环境时——无论是落在已有云账号还是新账号——只需要安装 ESO 和 ClusterSecretStore。Operator 会自动从 Bitwarden 取回最新的密钥。如果我们轮换某个 key，只需在 Bitwarden 更新一次，15 分钟内所有集群就会自动收到更新。

无论你管理的是两个集群还是两百个，目标始终不变：消除部署瓶颈。External Secrets Operator 提供了一套一致的机制，在保持凭据管理集中可控的同时，把密钥同步到隔离的 Kubernetes 环境。尽管本文的实现使用 Bitwarden Secrets Manager，同样的形态也可应用于众多受支持的 provider。对于运行多个集群或云账号的团队，这种做法能降低运维开销、简化密钥轮换，并提升环境间的一致性。

---

## 总结

- **先分清「存储」和「消费」。** 应用继续读普通 Kubernetes `Secret`，事实来源留在集群外，这是整篇文章唯一不可妥协的结构性决定；其余都是它的实现细节。
- **同步的粒度是 `ExternalSecret`，不是"同步整个 vault"。** 按需声明「哪个远端键 → 哪个本地键」，既缩小权限面，也让代码评审时能看出应用依赖了哪些密钥。
- **`ClusterSecretStore` 省掉的是重复配置，不是安全边界。** 它把认证信息收敛到一处，但配合最小权限的只读 token 才有意义；否则任意命名空间都能读到全组织密钥。
- **轮换的 SLA 由 `refreshInterval` 决定。** 15 分钟意味着一次 key 轮换最长 15 分钟才在所有集群生效——下游如果对时间敏感，需要把它和对端系统的宽限期对齐。
- **这套形态与 provider 无关。** Vault、AWS Secrets Manager、Azure Key Vault、Google Secret Manager 都能替换，代价是要处理各自的认证与证书链路（Bitwarden 额外多一个 SDK server 的 TLS 需求）。
- 一句话：把「N 个环境的密钥副本」换成「1 个事实来源 + N 个自动派生副本」，就是这类问题的通用解法。
