# 用 HashiCorp Vault 保护 Kubernetes Secret

> 原文标题：Securing Kubernetes secrets with HashiCorp Vault
> 原文链接：https://www.cncf.io/blog/2022/08/16/securing-kubernetes-secrets-with-hashicorp-vault/
> 发布日期：2022-08-16

---

## 核心要点

- Kubernetes 原生 Secret 只是 base64 编码而非加密，任何能读到 etcd 或能 `kubectl get secret` 的人都能还原明文，因此它不能作为生产环境的密钥保管方案。
- Vault 用 Raft 集成存储跑 3 副本 HA，省掉 Consul/MySQL 这类外部后端，代价是引入 Raft 运维复杂度；实测 `vault-0` 为 active，删掉后 `vault-1` 在数秒内接管。
- Auto Unseal 把「谁来解封」外包给 Azure Key Vault、AWS KMS、AliCloud KMS、Google Cloud KMS，解决 Pod 重启后必须人工执行 `vault operator unseal` 的问题。
- external-secrets 通过 `ExternalSecret` CRD 从 Vault 拉取值并生成原生 Secret，应用侧完全不用改：删除旧 Secret、apply 一份 `ExternalSecret` 即可，实测同步耗时 10 秒。
- Vault 的 Kubernetes auth 用 ServiceAccount token 换 Vault token，配 `policies=readonly`、`ttl=1h` 的角色即可让 Pod 免密访问；但示例里 `bound_service_account_names=*` 等于放开了全集群，生产必须收窄。

## 导读

这篇文章回答的是：Kubernetes 原生 Secret 已经能用了，为什么还要引入 HashiCorp Vault，以及从零搭一套生产可用的方案具体要敲哪些命令。作者的路径很具体——先证明 base64 不是加密，再用 Helm 部署三副本 Raft HA + Azure Key Vault auto unseal 的 Vault，最后用 external-secrets 把 Vault 里的值变成 Pod 能直接消费的 Secret。读完你能拿到完整的 `values.yaml`、初始化与 join Raft 的命令、Kubernetes auth 的配置方式，以及一份可直接套用的 `ExternalSecret` 清单。

---

随着越来越多的组织转向云原生技术，Kubernetes 已成为编排容器化应用事实上的选择。应用规模增长，微服务数量随之增加，它们处理的数据也在增长。因此，数据处理——尤其是敏感数据处理——变得至关重要。开箱即用的情况下，Kubernetes 支持用 Secret 对象来安全地存储密码、token、ssh key 等敏感信息。

Kubernetes Secret 免去了在应用代码中硬编码敏感数据的需要。Secret 可以把这些敏感信息以数据卷挂载的方式提供，也可以把它们暴露为环境变量。

我们快速看一个 Secret 对象在 Kubernetes 集群里被使用的例子。

创建一个 Secret 对象：

```
apiVersion: v1
kind: Secret
metadata:
 name: rabbitmq
 namespace: default
type: Opaque
data:
 RABBITMQ_PASSWORD: cmFiYml0bXE=
```

接下来，我们来了解如何通过环境变量把这个 Secret 对象注入 Pod 内部。

```
apiVersion: apps/v1
kind: Pod
metadata:
 name: nginx
spec:
  containers:
  - name: nginx
    image: nginx:latest
    env:
      - name: RABBITMQ_PASSWORD
        valueFrom:
          secretKeyRef:
            name: rabbitmq
            key: RABBITMQ_PASSWORD
```

这就是我们如何轻松地把 Secret 注入 Pod 并保护敏感信息的方式。然而，这种做法有一个问题。我们的敏感信息仍然没有完全安全，因为 Secret 的 YAML 定义只是 base64 编码的，而任何人都可以轻松解码 base64 编码的 Secret。

> 💡 **译注**：base64 是一种编码而非加密，它没有密钥，解码只需要一行命令。真正的风险面其实不只是 YAML 文件：任何拥有 `get secret` 权限的人、任何能读 etcd 备份或快照的人、任何开启了 etcd 明文通信的集群，都等于拿到了明文。之所以要换成 Vault，本质上是要把「密钥的存放位置」和「密钥的访问审计」从集群控制面里挪出去，而不只是换个更花的编码方式。

为了克服在 Kubernetes 集群内管理 Secret 的这一挑战，我们需要一套更好的密钥管理系统，提供凭据、密钥、安全策略等的单一来源。开源世界里已经有很多方案，比如 Bank-Vaults、AWS Secrets Manager 和 Cloud KMS，但本文会聚焦 HashiCorp Vault，因为它在当前云原生生态中被广泛采用。在本文中，我们将讨论如何用 HashiCorp Vault 搭建一套生产级的密钥管理系统。

## 什么是 HashiCorp Vault？

HashiCorp Vault 是一个密钥管理工具，用于存储敏感值并安全地访问它们。密钥可以是任何东西，例如 API 加密密钥、密码或证书。Vault 提供加密服务，并支持认证与授权。

我们可以用高可用（HA）模式和单机模式运行 Vault。单机模式运行单个 Vault server，安全性和韧性都较差，不推荐用于生产级部署。

### 用 Raft 跑 HA 的 HashiCorp Vault 有什么好处

Vault 可以以多 server 模式运行以实现高可用，抵御故障。为了持久化加密数据，Vault 支持多种存储后端，如 Consul、MySQL、DynamoDB 等。

但使用这些标准后端存储存在一些挑战，例如：

- 增加存储后端带来的复杂度上升。
- 需要额外的配置才能让 Vault 作为客户端运行。
- 需要配置 Vault 以客户端身份连接该提供方。

因此我们需要一个能最小化这些挑战、同时又能让我们[高效实施和管理安全](https://www.infracloud.io/cloud-native-security-services/)的方案。

本文聚焦集成存储（Integrated Storage）来持久化数据，它有以下好处：

- 内建于 Vault（减少总体管理工作量）。
- 所有配置都留在 Vault 内部。
- 支持故障切换与多集群复制。
- 省去对后端的额外网络请求。

在 Kubernetes 集群中，要以高可用模式部署 Vault，它会以一组 Pod 的形式部署。以 HA 模式部署时，Vault 集群中所有节点都会持有 Vault 数据的副本。底层使用 [Raft 共识算法](https://raft.github.io/)在所有节点间复制数据（原文配图见 [HashiCorp Learn](https://learn.hashicorp.com/tutorials/vault/raft-storage)）。

### 以 HA 部署 Vault 与 Vault Auto Unseal

在开始部署 Vault 之前，先理解部署一个 Vault Pod 时会发生什么很重要。部署完成后，Vault Pod 会以 sealed（封存）状态启动。这意味着在我们解封 Vault server 之前，几乎所有操作都不被允许。这里的解封（unsealing）是指解密 Vault 内部数据、并允许其他服务访问它的过程。

通常存放在 Vault 中的数据是加密的，需要一个加密密钥来解密。如下图所示，要解密数据，Vault 必须先解密加密密钥，而这又需要 master key。解封就是获得这个 master key 访问权的过程。master key 也和其他所有 Vault 数据存放在一起，但它由另一种机制加密：**unseal key**。默认情况下 Vault 配置使用 [Shamir seal](https://www.vaultproject.io/docs/concepts/seal)。

下图展示了这条解封链：每一层都被上一层加密，只有最外层的 unseal key 被打开，Vault 才允许读写。

{{< figure src="/images/posts/cncf/241-securing-kubernetes-secrets-with-hashicorp-vault/01-unseal-chain.svg"
    caption="Vault 的解封链：unseal key 解开 master key，master key 解开 encryption key，才能读到业务数据；所以「谁持有 unseal key」直接决定谁能启动 Vault。" >}}

### Vault Auto Unseal

为了让 Vault server 安全，还有一个 API 可以把它重新封存。这个过程会把 master key 从内存中清除，需要再做一次解封才能恢复。所以一旦 Pod 重启，每次都需要有人用 **vault operator unseal** 命令手动解封 Vault。

为了避免手动解封这一步，Vault 支持通过基于云的密钥管理服务自动解封，例如 Azure Key Vault、Amazon KMS、AliCloud KMS 和 Google Cloud KMS，这让我们可以交给可信的云厂商来处理解封过程（原文此处配有示意图，来源：[HashiCorp](https://www.hashicorp.com/resources/vault-auto-unseal-using-aws-key-management-service)）。

接下来我们将在 Kubernetes 上用 Azure Key Vault 搭建一套自动解封的 Vault。先来准备所需的 Azure 服务：
前置条件：你需要一个 Azure 云账号。如果没有，可以免费[创建试用账号](https://azure.microsoft.com/en-in/free/)。

- [按官方文档](https://docs.microsoft.com/en-us/azure/key-vault/general/quick-create-portal)创建一个 Azure Key Vault，并记下 **Subscription ID** 和 **Directory ID**，后面步骤会用到。

- 下一步是[按官方文档](https://docs.microsoft.com/en-us/azure/active-directory/develop/quickstart-register-app)注册一个应用，这会**在我们的应用与 Microsoft identity platform 之间建立信任关系**。这个信任是单向的：你的应用信任 Microsoft identity platform，反之不成立。这里我们会创建一个 Service Principal，它将作为我们访问 Azure Key Vault 的接入层。

***从上面「注册应用」一节复制 Application (client ID) 和 client secret 的值非常重要。***

- 完成之后，回到 Azure Key Vault，在 IAM 下为我们新建的 Service Principal 添加一个新的角色分配：Key Vault Contributor：

- 一旦 Service Principal 被分配到 Azure Key Vault，我们需要给它指定具体的访问权限。Vault 需要 key 级别的 **Get** 权限，以及 Cryptographic 级别的 Unwrap Key 和 Wrap Key 权限，因此在 access policy 下新建一条策略并勾选这些权限：

- 在列表中选择该 Service Principal，点击 Add 并保存配置

- Azure 门户上的最后一步是在 Key Vault 上创建一个 key，它将作为 Vault 的解封密钥：

完成上述步骤后，就该安装 HashiCorp Vault 了。在 Kubernetes 集群中部署 Vault 的推荐方式是使用 Vault 的[官方 Helm chart](https://github.com/hashicorp/vault-helm)。要以自动解封方式部署 HA 的 Vault，请使用下面提到的 `values.yml` 文件。

```
injector:
  enabled: false
server:
  image:
    repository: "hashicorp/vault"
    tag: "1.9.0"
    # Overrides the default Image Pull Policy
    pullPolicy: IfNotPresent
 
  # Configure the Update Strategy Type for the StatefulSet
  updateStrategyType: "OnDelete"
  resources:
    requests:
      memory: 256Mi
      cpu: 250m
    limits:
      memory: 256Mi
      cpu: 250m
  ha:
    enabled: true
    replicas: 3
    raft:
      enabled: true
      config: |
        ui = true
        listener "tcp" {
          tls_disable = 1
          address = "[::]:8200"
          cluster_address = "[::]:8201"
        }
        seal "azurekeyvault" {
          tenant_id       = "0fd16XXX-xxxx-xxxx-xxxx-xxxx"
          client_id       = "ab509eca-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
          client_secret   = "UTb7Q~xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
          vault_name      = "vault-k8s-data"
          key_name        = "vault-k8s-unsealer-key"
          subscription_id = "c83a96b1-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
        }
        storage "raft" {
          path = "/vault/data"
        }
        service_registration "kubernetes" {}
  dataStorage:
    enabled: true
    size: 500Mi
```

上面配置中 `seal "azurekeyvault"` 下的值，都来自搭建 Azure 服务时在 Azure 门户上取得的参数。

说明：

| 配置项 | 说明 |
| --- | --- |
| `tenant_id` | Key Vault 的 Directory ID |
| `client_id` | Service Principal 的 Application ID |
| `client_secret` | Service Principal 生成的 secret（那个无法再次取回的值） |
| `vault_name` | Azure Key Vault 实例的名称 |
| `key_name` | 在 Azure Key Vault 上生成的 key 名称 |
| `subscription_id` | Azure Subscription 的 ID |

按下面的步骤进行安装：

```
$ helm repo add hashicorp https://helm.releases.hashicorp.com
"hashicorp" has been added to your repositories

$ helm install vault hashicorp/vault -f values.yaml
NAME: vault
LAST DEPLOYED: Sat Mar  5 22:14:51 2022
NAMESPACE: default
STATUS: deployed
REVISION: 1
NOTES:
Thank you for installing HashiCorp Vault!
 
Now that you have deployed Vault, you should look over the docs on using
Vault with Kubernetes available here:
 
https://www.vaultproject.io/docs/
 
 
Your release is named vault. To learn more about the release, try:
 
$ helm status vault
$ helm get manifest vault
```

我们通过运行下面的命令来验证安装：

```
$ kubectl get pods -n vault
NAME                                           READY   STATUS    RESTARTS 
vault-0                                        0/1     Running   0      
vault-1                                        0/1     Running   0     
vault-2                                        0/1     Running   0
```

如前所述，Vault 以封存状态启动，这就是为什么所有 Vault Pod 都是 running 状态，但没有一个是「ready」的。要解封 Vault，我们需要初始化它。exec 进入 `vault-0` Pod 并初始化你的 Vault 实例（并妥善保存生成的密钥），如下所示：

```
$ kubectl exec -it vault-0 vault operator init

Recovery Key 1: FKjt5wkzN5bUBIuR52KrPP1c2Il/f7RZdn5E+ipfNF8s
Recovery Key 2: FCzUyduESPyavh6QtqWZpdnUDKa3bEEpBHbX3NgTrCiU
Recovery Key 3: Tf7FVEpj5tdJLqQqNw/Jt0OytRI5FAZYig/yafSVz3Xg
Recovery Key 4: duLpa/6IozTOR0mkO7sp0CwmnI+1DsC6d2+oZG/A1CIZ
Recovery Key 5: pyVFs/rRFEk9rSn57Ru+KeuAQzW6eurl3j0/pS/JRpXD
Initial Root Token: s.d0LAlSnAerb4a7d6ibkfxrZy
Success! Vault is initialized
Recovery key initialized with 5 key shares and a key threshold of 3. Please
securely distribute the key shares printed above.
```

现在我们可以看到 Vault 解封器起作用了：

```
$ kubectl get pods -n vault
NAME                                           READY   STATUS    RESTARTS
vault-0                                        1/1     Running   0      
vault-1                                        0/1     Running   0     
vault-2                                        0/1     Running   0
```

不过，我们的副本 `vault-1` 和 `vault-2` 仍未就绪。它们是 leader `vault-0` 的 follower Pod。为了让 vault-0 可见，我们需要用 `Initial Root Token` 登录。

```
$ kubectl exec -it vault-0 -- vault login s.d0LAlSnAerb4a7d6ibkfxrZy

Success! You are now authenticated. The token information displayed below
is already stored in the token helper. You do NOT need to run "vault login"
again. Future Vault requests will automatically use this token.
Key                  Value
---                  -----
token                s.d0LAlSnAerb4a7d6ibkfxrZy
token_accessor       hJEFibLTbUP4sgA8X4tMBqZ8
token_duration       ∞
token_renewable      false
token_policies       ["root"]
identity_policies    []
policies             ["root"]
```

接下来，我们把 vault-1 和 vault-2 加入 vault-0，使 Vault 部署变成高可用，命令如下：

```
$ kubectl exec -it vault-1 -- vault operator raft join http://vault-0.vault-internal:8200

Key       Value
---       -----
Joined    true
 
$ kubectl exec -it vault-2 -- vault operator raft join http://vault-0.vault-internal:8200

Key       Value
---       -----
Joined    true
```

再检查一下 Pod 状态，这次你会看到它们同时处于 running 和 Ready 状态：

```
$ kubectl get pods -n vault
NAME                                           READY   STATUS    RESTARTS   
vault-0                                        1/1     Running   0     
vault-1                                        1/1     Running   0     
vault-2                                        1/1     Running   0
```

最后但同样重要的一步，是验证 HA 配置是否正确：对每个 Vault Pod 运行下面的命令，确认 `HA Enabled` 参数的值为 true。

```
$ kubectl exec -it -n vault vault-0 -- vault status
Key                      Value
---                      -----
Recovery Seal Type       shamir
Initialized              true
Sealed                   false
Total Recovery Shares    5
Threshold                3
Version                  1.9.0
Storage Type             raft
Cluster Name             vault-cluster-30882e80
Cluster ID               1afbe13a-e951-482d-266b-e31693d17e20
HA Enabled               true
HA Cluster               https://vault-0.vault-internal:8201
HA Mode                  active
Active Since             2022-01-19T04:39:37.586622342Z
Raft Committed Index     61
Raft Applied Index       61
 
$ kubectl exec -it -n vault vault-1 -- vault status
Key                      Value
---                      -----
…
HA Enabled               true
HA Cluster               https://vault-0.vault-internal:8201
HA Mode                  standby
Active Node Address      http://10.244.0.17:8200
Raft Committed Index     61
Raft Applied Index       61
 
$ kubectl exec -it -n vault vault-2 -- vault status
Key                      Value
---                      -----
…
HA Enabled               true
HA Cluster               https://vault-0.vault-internal:8201
HA Mode                  standby
Active Node Address      http://10.244.0.17:8200
Raft Committed Index     61
Raft Applied Index       61
```

如你所见，`vault-0` 是 `active`，`vault-1` 和 `vault-2` 是 `standby`。现在，我们试着删掉 vault-0 并再次运行同样的命令，你会注意到 vault-1 变成了 active，而 vault-0 变成 standby。

```
kubectl -n vault delete pod vault-0
```

```
$ kubectl exec -it -n vault vault-1 -- vault status
Key                      Value
---                      -----
…
HA Enabled               true
HA Cluster               https://vault-1.vault-internal:8201
HA Mode                  active
Active Node Address      http://10.244.0.18:8200
Raft Committed Index     61
Raft Applied Index       61

$ kubectl exec -it -n vault vault-0 -- vault status
Key                      Value
---                      -----
…
HA Enabled               true
HA Cluster               https://vault-1.vault-internal:8201
HA Mode                  standby
Active Since             2022-01-19T04:39:37.586622342Z
Raft Committed Index     61
Raft Applied Index       61
```

### Vault Web UI

最后，为了能访问 Vault 的 Web 界面，我们把 Service 做端口转发。

```
$ kubectl port-forward -n vault svc/vault 8200:8200`
```

Vault UI 将可通过 `http://localhost:8200` 访问。

要登录 Vault，请输入我们第一次初始化 Vault 时生成的 token（即 `Initial Root Token`）。

Secrets Engine 是 Vault 中用于存储或生成密钥的组件。Vault 支持不同类型的 Secrets Engine，如 key-value、ssh key、证书等。

先从 KV secrets engine 开始：点击 **Enable New Engine+** 按钮，选择 KV 引擎并点击 **Next**。

给一个路径名，然后点击 **Enable Engine**。

现在来创建一个密钥，点击 Create secret 并按下图填入信息。

一旦点击保存，我们应该能看到这个密钥已被成功创建并存储在 Vault 中。

由于 Vault 集中存储、保护并控制对密钥的访问，因此在任何人获得访问权之前控制权限就很重要。Vault 支持基于角色的访问控制（RBAC）来限制访问。参阅 [Vault 官方策略文档](https://learn.hashicorp.com/tutorials/vault/policies)了解更多关于策略与角色的内容。

到这里，我们已经成功用 Helm 部署了 HA 的 Vault，了解了如何配置基于角色的访问并创建了一个 Secret 对象。现在让我们把这个密钥注入到 Pod 里。

### 把 Vault 密钥注入 Pod

Vault 已经部署成功，现在来看看如何把 Vault 中的密钥注入 Pod/应用。Pod 使用 Secret 对象主要有两种方式：

- 作为挂载到卷中的文件。
- 作为容器环境变量。密钥可以通过 Vault Agent 注入应用，但这引入了一个新要求：部署时要在应用旁边以 sidecar 形式安装并配置 Vault Agent。

接下来，我们将聚焦用 **External Secrets** 把 Vault 密钥注入应用。Kubernetes External Secrets 的好处是它可以与 Vault、AWS Secret Manager、Azure Key Vault 等外部密钥管理系统一起使用，从而安全地添加密钥。Kubernetes External Secrets 通过 Custom Resource Definition 增加 `ExternalSecrets` 对象，扩展了 Kubernetes API。

`ExternalSecret` 对象声明如何获取密钥数据，而控制器负责把所有 `ExternalSecrets` 转换成 `Secret`。

下图是这条链路：控制面只认 `ExternalSecret` 这个自定义资源，真正的取值动作由 external-secrets controller 拿着 Vault 凭据去完成，产出的仍是原生 `Secret`，所以应用侧完全无感。

{{< figure src="/images/posts/cncf/241-securing-kubernetes-secrets-with-hashicorp-vault/02-external-secrets.svg"
    caption="external-secrets 的取值链路：控制器 watch ExternalSecret，用 ServiceAccount token 换 Vault token 后读取 kv 引擎，再把结果写成原生 Secret 供 Pod 消费。" >}}

和 HashiCorp Vault 一样，部署 Kubernetes-External-Secrets 的推荐方式是使用官方 Helm chart，并使用下面提到的 `values.yaml` 文件。

```
env:
  VAULT_ADDR: http://vault:8200
  METRICS_PORT: 3001
  POLLER_INTERVAL_MILLISECONDS: 10000  
  WATCH_TIMEOUT: 60000
  WATCHED_NAMESPACES: ""  # Comma separated list of namespaces, empty or unset means ALL namespaces.
  LOG_LEVEL: info
  LOG_MESSAGE_KEY: "msg"
rbac:
  # Specifies whether RBAC resources should be created
  create: true

serviceAccount:
  # Specifies whether a service account should be created
  create: true
  # Specifies annotations for this service account
  annotations: {}
  # The name of the service account to use.
  # If not set and create is true, a name is generated using the fullname template
  name: kubernetes-external-secrets
replicaCount: 1
image:
  repository: ghcr.io/external-secrets/kubernetes-external-secrets
  tag: 8.5.1
  pullPolicy: IfNotPresent
resources: {}
```

运行以下命令来部署 external secrets。

```
$ helm repo add external-secrets 
https://external-secrets.github.io/kubernetes-external-secrets/
"external-secrets" has been added to your repositories

$ helm install k8s-external-secrets external-secrets/kubernetes-external-secrets -f values.yaml
NAME: k8s-external-secrets
LAST DEPLOYED: Wed Mar 23 22:50:35 2022
NAMESPACE: default
STATUS: deployed
REVISION: 1
TEST SUITE: None
NOTES:
The kubernetes external secrets has been installed. Check its status by running:
$ kubectl --namespace default get pods -l "app.kubernetes.io/name=kubernetes-external-secrets,app.kubernetes.io/instance=k8s-external-secrets"
 
Visit https://github.com/external-secrets/kubernetes-external-secrets for instructions on how to use kubernetes external secrets
```

至此，kubernetes-external-secret 已部署成功，借助 `ExternalSecrets` 对象，我们现在可以把存放在 Vault 中的密钥注入到 Pod 里了。

但 external-secrets 控制器在发出任何取值请求之前，必须先通过 Vault 的认证，因此我们需要启用 Kubernetes 认证方法并给它挂上策略。

**启用 Kubernetes Auth Method**

我们进入 Vault Pod 的终端并启用 kubernetes auth method：

```
$ kubectl exec -it vault-0 sh
$ vault login s.d0LAlSnAerb4a7d6ibkfxrZy
$ vault auth enable kubernetes

Success! Enabled kubernetes auth method at: kubernetes/
```

Kubernetes Auth Method 可用于使用 Kubernetes Service Account Token 向 Vault 认证，因为 Vault 接受集群内任何客户端提供的该 token。

在 active Vault Pod 内运行下面的命令来配置 kubernetes 认证方法：

```
$ vault write auth/kubernetes/config \
    token_reviewer_jwt="$(cat /var/run/secrets/kubernetes.io/serviceaccount/token)" \
    kubernetes_host=https://${KUBERNETES_PORT_443_TCP_ADDR}:443 \
    kubernetes_ca_cert=@/var/run/secrets/kubernetes.io/serviceaccount/ca.crt

Success! Data written to: auth/kubernetes/config
```

`token_reviewer_jwt` 和 `kubernetes_ca_cert` 是 Pod 启动时由 Kubernetes 为它生成的。环境变量 `KUBERNETES_PORT_443_TCP_ADDR` 已定义，指向 Kubernetes API Server 的内部网络地址。当应用尝试用它的 Service Account Token 向 Vault 认证时，Vault 使用上述配置向 Kubernetes API Server 验证客户端应用的身份。

**为 Kubernetes auth method 挂上策略**

由于我们已经创建了 **readonly** 策略，现在为 kubernetes 创建一个角色并挂上该策略。在下面提到的角色中，任意 namespace 中的所有 service account 都被允许认证。我们也可以把认证限制到特定的 service account 和 namespace。

```
$ vault write auth/kubernetes/role/k8s-role \
    bound_service_account_names=* \
    bound_service_account_namespaces=* \
    policies=readonly \
    ttl=1h

Success! Data written to: auth/kubernetes/role/k8s-role
```

> 💡 **译注**：`bound_service_account_names=*` 与 `bound_service_account_namespaces=*` 意味着集群里任何一个 Pod 只要拿到自己的 SA token，就能换一张拥有 `readonly` 策略的 Vault token 去读该策略覆盖的所有路径。示例这样写是为了跑通流程；生产环境必须收窄到 `bound_service_account_names=app-sa` 加具体 namespace，并让策略只覆盖该应用自己的 `secret/<app>` 路径——这正是 Vault 相比「把密钥塞进 Secret」真正多出来的那层隔离能力，配错了就等于没有。

现在把 Vault 密钥注入 Pod。我们将使用本文开头用过的同一个例子。如前所述，我们只需要创建一个 `ExternalSecret` 对象，控制器会把它转换成 `Secret` 对象。删除我们之前创建的 Secret 对象，并应用下面的文件。

```
apiVersion: 'kubernetes-client.io/v1'
kind: ExternalSecret
metadata:
 name: rabbitmq
 namespace: default
spec:
 kvVersion: 1
 backendType: vault
 vaultMountPoint: kubernetes
 vaultRole: k8s-role
 data:
 - name: RABBITMQ_USERNAME
   key: secret/Rabbitmq
   property: username
```

把这个文件保存为 `rabbitmq-external-secret.yaml` 并运行：

```
$ kubectl delete secret rabbitmq
secret "rabbitmq" deleted

$ kubectl apply -f rabbitmq-external-secret.yaml
```

运行下面的命令检查 external-secret 的状态。

```
$ kubectl get externalsecrets.kubernetes-client.io
NAME       LAST SYNC   STATUS    AGE
rabbitmq   10s         SUCCESS   15s

$ kubectl get secrets
NAME       TYPE     DATA    AGE
rabbitmq   Opaque   1       15s
```

所以在这里，External Secret 已成功创建，External Secrets 从 Vault 取到了正确的值，并为我们创建了 Secret 对象。这个 Secret 对象就像文章开头看到的那样被我们的应用使用。

## 小结

由于 Kubernetes 被广泛使用，要让一个 Kubernetes 集群达到生产级，确保 Secret 对象被谨慎处理非常重要。在本文中，我们了解了为什么因为原生 Secret 对象的局限而不应使用它，以及使用像 HashiCorp Vault 这样的密钥管理工具的重要性。

我们还了解了 External Secrets，它帮助我们把密钥注入 Pod。借助 external secrets，我们可以轻松地在任何现有部署中把 Kubernetes Secret 替换为 Vault 密钥。

就到这里，各位！希望这篇文章既有信息量又引人入胜。我很想听听你对这篇文章的看法，欢迎在 [LinkedIn](https://www.linkedin.com/in/nikhil-purva-a1b1b320/) 上联系我、开始交流。

需要云原生安全方面的帮助？看看我们作为 [DevSecOps 咨询服务提供方](https://www.infracloud.io/cloud-native-security-services/)如何帮助初创公司和企业的能力。

---

## 总结

- **原生 Secret 的问题不是「存得不够隐蔽」，而是「没有独立的信任边界」**：base64 只是编码，且任何 `get secret` 权限、etcd 备份、明文 etcd 通信都直通明文。引入 Vault 的真正收益是审计、动态凭据、细粒度策略这三点，而不是「换了个保险箱」。
- **Raft 集成存储是为省掉外部依赖，不是为省掉运维**：3 副本 + Raft 让 Vault 自带高可用与故障切换，删掉 active 节点后 follower 会接管；但你同时接管了 Raft 的选主、快照与恢复，集群规模超过三副本后要按 Raft 的共识开销重新评估。
- **Auto Unseal 是把「启动即停止服务」这个坑填上**：默认 Shamir 方案下，每次 Pod 重启都需要 M 份 unseal key 人工介入，滚动升级就等于反复停摆。接 Key Vault / KMS 后无人值守重启才成立；代价是云 KMS 成为新的硬依赖，断网或密钥被删时集群同样起不来。
- **external-secrets 的迁移成本很低，因为它不改变应用契约**：产出物仍是原生 `Secret`，应用照旧用 `envFrom`/`secretKeyRef` 消费，只需把手工创建的 Secret 换成一份 `ExternalSecret`。示例中 `POLLER_INTERVAL_MILLISECONDS: 10000` 的轮询意味着轮换延迟下限约 10 秒，对「立即吊销」敏感的场景要靠主动触发而非等轮询。
- **两个默认值必须改**：示例的 Vault 监听写了 `tls_disable = 1`，且 auth role 的绑定是 `*`/`*`。前者只适合本地验证，后者等于给全集群发放 `readonly` 凭据；上生产前这两处若不收窄，前面所有安全收益都会被抵消。
- 版本层面：文中方案基于 Vault 1.9.0、external-secrets chart 8.5.1（`kubernetes-client.io/v1` API）。这一 API 组在项目演进中已被 `external-secrets.io` 取代，照抄清单前需先确认所用版本支持的 CRD 版本。

一句话概括：Vault 负责「密钥存在哪、谁能取、取过几次」，external-secrets 负责「让 Pod 不用改代码就能拿到」，两者之间靠一次 Kubernetes auth 握手连起来——而这次握手的绑定范围，才是安全与否的真正开关。
