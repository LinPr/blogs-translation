# 工作坊回顾：用 Vault 管理 Linkerd 证书

> 原文标题：Workshop recap: Linkerd certificate management with Vault
> 原文链接：https://www.cncf.io/blog/2024/03/05/workshop-recap-linkerd-certificate-management-with-vault/
> 发布日期：2024-03-05

---

## 核心要点

- 真实环境里 trust anchor 的私钥绝不能存进集群，因此 Linkerd 至少需要一个**集群外**的 CA 来签发根证书。
- 该方案的三件套：Vault 跑在集群外（Docker）存密钥并签发、cert-manager 跑在集群内取证书、trust-manager 负责把公钥部分同步给 Linkerd。
- 关键参数只有两个：`identity.issuer.scheme=kubernetes.io/tls` 与 `identity.externalCA=true`，它们告诉 Helm 不要再自建证书。
- identity issuer 有效期设为 `48h`、`renewBefore` 为 `25h`，因此 `linkerd check` 会出现「有效期不足 60 天」的警告——这是预期行为。
- 全流程在笔记本上即可复现：`k3d` 集群 + Vault 容器共用一个 `pki-network`，无需任何外部依赖。
- 最终 trust anchor 私钥从未离开 Vault，这是这套方案相对 `linkerd install` 自签证书的核心安全收益。

## 导读

Linkerd 的 mTLS 一直是个卖点，但证书从哪来、私钥放哪、怎么轮换，到了生产环境就全是麻烦。这篇文章是一个工作坊的复盘：把 Vault 放在集群外当外部 CA，让 cert-manager 在集群内跨网络申请证书，再由 trust-manager 把公钥分发给 Linkerd。整条链路可以在一台笔记本上跑通，全部命令都给了。读完你能拿到完整可复现的步骤，也能理解为什么「外部 CA」比 `linkerd install` 自签证书安全得多。

---

*本文为项目投稿，原载于 [Linkerd 博客](https://linkerd.io/2024/02/06/linkerd-certificates-with-vault/)，作者 Flynn；内容基于 2023 年 9 月在 Buoyant [Service Mesh Academy](https://buoyant.io/service-mesh-academy) 做的一场工作坊。*

## 用 Vault 管理 Linkerd 证书

Linkerd 靠 mTLS 自动加密通信的能力，一直是它的招牌特性之一。当然，mTLS 需要证书，而管理证书可能非常棘手：你需要生成它们、轮换它们、把它们分发到所有需要的地方……同时还得小心不要暴露任何私钥。

在我们做的很多演示里，我们绕过这一切：让 `linkerd install` 静默地生成所需证书，然后就不再管它。对演示来说这勉强还行，但在真实世界里完全不可接受。在真实世界里：

- Linkerd trust anchor 的私钥**根本不应该**存储在集群上。
- 然而你需要能访问该私钥来轮换 identity issuer 证书，而这件事应该频繁进行。
- 最后，你的组织可能要求 trust anchor 证书必须由企业级证书颁发机构（CA）签发，而不是某个自签的怪物。（他们可能对 identity issuer 证书也有同样要求：在很多情况下，企业安全团队出于各种原因并不喜欢把签发权限下放。）

归根到底，解决所有这些问题的办法是使用一个**外部 CA** 来至少签发 trust anchor 证书。设置方式有好几种；本文会走一遍一个相当贴近真实世界的场景：

- 我们安装 Linkerd 时既不用手工生成任何证书，也不让 Linkerd 自己生成证书；
- 我们让 Vault 跑在集群**之外**，负责保存密钥并生成证书；
- 我们让 cert-manager 跑在集群**之内**，从 Vault 拿到 Linkerd 所需的东西，并存到 Linkerd 能找到的位置。

注意，我们的目标**不是**教你如何使用 Vault，而是展示一种实用、相对省力的方式，真正把外部 PKI 用在 Linkerd 上，从而在 Kubernetes 里引导出零信任环境。很多公司已经有现成的外部 PKI（不论是用 Vault 还是别的东西）；能不费太大力气就用上它，是巨大的收益。

下图是这套方案的整体拓扑。

{{< figure src="/images/posts/cncf/742-workshop-recap-linkerd-certificate-management-with-vault/01-topology.svg"
    caption="Linkerd + Vault 的外部 CA 拓扑：Vault 在集群外持有根私钥并签发中间 CA，cert-manager 在集群内发起 CSR 取回 identity issuer，trust-manager 只把公钥部分同步给 Linkerd。" >}}

## 环境搭建

为了简单演示这一切，我们会把 Kubernetes 跑在一个 `k3d` 集群里。为了方便演示，我们会用 Docker 运行 Vault，但我们**不会**在 Kubernetes 里跑 Docker：Vault 会作为独立的 Docker 容器运行，只是恰好连在与 `k3d` 集群相同的 Docker 网络上。

这个设置最大的好处是：你可以完全在一台笔记本上跑起来，没有任何外部依赖。如果你想在云上的集群里复现，那也没问题：只要在集群外找一个合理的位置跑你的 Vault 实例，并确保你的 Kubernetes 集群和本地机器都能通过 IP 访问到它。其余部分基本一样。

这里各组件拼装的方式比平常更复杂一些：

- 先创建 `k3d` 集群。它命名为 `pki-cluster`，并告诉 `k3d` 把它连到一个名为 `pki-network` 的网络。
- 然后在一个同样连到 `pki-network` 的 Docker 容器里启动 Vault。（是的，我们让 Vault 以 dev 模式运行来省事，但这是本方案里唯一作弊的地方。）
- 接着用**运行在本地机器上**的 `vault` CLI 来配置 Docker 里的 Vault。

综合起来，这意味着我们必须确保既能从 Docker 网络内部、也能从宿主机访问 Vault 实例。这与很多真实场景相呼应：你的 Kubernetes 集群在一个网络上，而你从另一个网络做管理操作。

### 工具清单

你需要几个 CLI 工具：

- `linkerd`，来自 `https://linkerd.io/2/getting-started/`；
- `kubectl`，来自 `https://kubernetes.io/docs/tasks/tools/`；
- `helm`，来自 `https://helm.sh/docs/intro/quickstart/`；
- `jq`，来自 `https://jqlang.github.io/jq/download/`；
- `vault`，来自 `https://developer.hashicorp.com/vault/docs/install`；
- `step`，来自 `https://smallstep.com/docs/step-cli/installation`。

当然你还需要 Docker。可以从 `https://docs.docker.com/engine/install/` 获取，或者改用 `https://github.com/abiosoft/colima` 上的 Colima。

### 启动 `k3d` 集群

创建 `k3d` 集群的命令看起来吓人，其实没那么糟：

```
k3d cluster create pki-cluster \
    -p "80:80@loadbalancer" -p "443:443@loadbalancer" \
    --network=pki-network \
    --k3s-arg '--disable=local-storage,traefik,metrics-server@server:*;agents:*'
```

（如果你已经有一个名为 `pki-cluster` 的集群，需要先删掉它，或者改掉上面的名字。）

这条命令看起来复杂，其实没你想的那么可怕——大部分内容只是关掉我们不需要的东西（traefik、local-storage、metrics-server），另外我们把 80 和 443 端口暴露给本地系统，方便试跑服务。

到这一步，你应该能运行 `kubectl get ns` 或 `kubectl cluster-info` 来验证能否与集群通信。如果不行，你得先查出问题并修好。

### 启动 Vault

集群跑起来了，现在让 Vault 起来。这又是一条看起来复杂的命令：

```
docker run \
       --detach \
       --rm --name vault \
       -p 8200:8200 \
       --network=pki-network \
       --cap-add=IPC_LOCK \
       hashicorp/vault \
       server \
       -dev -dev-listen-address 0.0.0.0:8200 \
       -dev-root-token-id my-token
```

拆开看，我们从 `docker run` 开始，因为要启动一个容器，然后给出一堆参数：

- `--detach`：基本上就是把容器放到后台运行；
- `--rm --name vault`：容器结束时删除它，并命名为 "vault" 以便之后容易找到；
- `-p 8200:8200`：把 Vault 的 API 端口暴露给本地系统；
- `--network=pki-network`：连到与 `k3d` 集群相同的网络；
- `--cap-add=IPC_LOCK`：给容器 `IPC_LOCK` 能力，Vault 需要它。

接下来是镜像名（`hashicorp/vault`），然后是 Vault 本身的命令行参数：

- `server`：要运行的（名字很有创意的）子命令；
- `-dev`：以开发者模式运行 Vault；
- `-dev-listen-address 0.0.0.0:8200`：绑定所有接口的 8200 端口，而不只是 `localhost`；
- `-dev-root-token-id my-token`：把 dev 模式的 root「密码」设为 `my-token`，之后我们用它轻松登录。

执行完之后，你就有一个 Docker 容器里的 Vault，接在我们刚才启动的 `pki-cluster` 同一网络上。（同样，如果你已经有一个名为 `vault` 的容器，需要先杀掉它或改掉上面的名字。）

接下来我们要用本地主机上的 `vault` CLI 来配置 Vault。先设置 `VAULT_ADDR` 环境变量，这样就不用每条命令都带上它。记住，我们是在本地系统上运行 `vault` CLI，所以直接用本地 shell 做这些事就行。

```
export VAULT_ADDR=http://0.0.0.0:8200/
```

到这一步，你应该能运行 `vault status` 确认一切正常。

### 配置 Vault

虽然这不是一篇讲如何运维 Vault 的文章，但我们仍需把 Vault 配置成 Linkerd 需要的样子。这里不会深挖细节，但会在过程中聊几句。

首先，用启动服务器时传入的 `dev-root-token-id` 让 `vault` CLI 通过认证。

```
vault login my-token
```

接着要启用 Vault 的 PKI 引擎（否则根本无法处理 X.509 证书），并配置证书允许的最长有效期。这里我们用的是 90 天（2160 小时）。

```
vault secrets enable pki
vault secrets tune -max-lease-ttl=2160h pki
```

之后，我们需要让 Vault 启用 cert-manager 与 Vault 通信时预期使用的那些 URL。

```
vault write pki/config/urls \
   issuing_certificates="http://127.0.0.1:8200/v1/pki/ca" \
   crl_distribution_points="http://127.0.0.1:8200/v1/pki/crl"
```

最后，在 Vault 真正执行 cert-manager 需要的操作之前，cert-manager 必须向 Vault 出示一个 token。Vault 把 token 与**策略**（policy）关联，策略大致相当于其他系统里的角色，所以先创建一个允许做任何事的策略……

```
cat <<EOF | vault policy write pki_policy -
path "pki*" {
    capabilities = ["create", "read", "update", "delete", "list", "sudo"]
}
EOF
```

……然后为这个策略取一个 token。稍后我们会把这个 token 交给 cert-manager。

```
VAULT_TOKEN=$(vault write -field=token /auth/token/create \
                          policies="pki_policy" \
                          no_parent=true no_default_policy=true \
                          renewable=true ttl=767h num_uses=0)
```

## 创建 Trust Anchor

做完上面这些，就可以让 Vault 真正创建 Linkerd 的 trust anchor 了。注意：

- 这个证书只存在于 Vault 内；
- 我们显式把它的 common name 设为 `root.linkerd.cluster.local`；
- 把 TTL 设为最大值 2160 小时；
- 让 Vault 用椭圆曲线密码学生成它（`key_type=ec`）。

我们让 `vault write` 只输出证书，并把它保存下来以便检查。注意证书里不含任何私密信息，所以这完全安全。

```
CERT=$(vault write -field=certificate pki/root/generate/internal \
      common_name=root.linkerd.cluster.local \
      ttl=2160h key_type=ec)
echo "$CERT" | step certificate inspect -
```

你应该会看到类似这样的输出：

```
Certificate:
    Data:
        Version: 3 (0x2)
        Serial Number: 362108562520865298482690188008268341812601922978 (0x3f6d827011b333be6e509a3b13377282ed25a5a2)
    Signature Algorithm: ECDSA-SHA256
        Issuer: CN=root.linkerd.cluster.local
        Validity
            Not Before: Feb 7 23:09:21 2024 UTC
            Not After : May 7 23:09:51 2024 UTC
        Subject: CN=root.linkerd.cluster.local
        Subject Public Key Info:
            Public Key Algorithm: ECDSA
                Public-Key: (256 bit)
                X:
                    1f:ae:48:c9:29:0f:ce:58:43:9d:9a:1a:ba:a9:71:
                    4f:24:e3:31:fc:df:ae:da:ad:b9:04:b6:40:27:29:
                    e8:3e
                Y:
                    f6:01:86:cf:54:57:b0:d7:84:ee:e5:7d:64:6b:28:
                    21:99:7e:5a:bc:a3:92:17:01:51:0e:05:ba:69:97:
                    4f:57
                Curve: P-256
        X509v3 extensions:
            X509v3 Key Usage: critical
                Certificate Sign, CRL Sign
            X509v3 Basic Constraints: critical
                CA:TRUE
            X509v3 Subject Key Identifier:
                84:9A:D1:67:5F:24:53:22:A2:1D:A5:8A:D9:B1:F9:C8:2D:3F:59:12
            X509v3 Authority Key Identifier:
                keyid:84:9A:D1:67:5F:24:53:22:A2:1D:A5:8A:D9:B1:F9:C8:2D:3F:59:12
            Authority Information Access:
                CA Issuers - URI:http://127.0.0.1:8200/v1/pki/ca
            X509v3 Subject Alternative Name:
                DNS:root.linkerd.cluster.local
            X509v3 CRL Distribution Points:
                Full Name:
                  URI:http://127.0.0.1:8200/v1/pki/crl
    Signature Algorithm: ECDSA-SHA256
         30:44:02:20:46:35:54:a2:48:1e:56:04:7a:26:11:38:95:b3:
         72:e7:b2:08:f8:62:a0:46:3a:cc:5c:dd:ff:66:99:26:4e:84:
         02:20:22:2e:b8:78:7a:47:96:94:b7:db:cc:c7:57:22:d2:c2:
         89:55:bf:42:5e:23:ee:2e:c1:a8:b9:cf:cf:c5:50:a0
```

特别留意 `Subject` 与 `Issuer`，两者都应该是 `CN=root.linkerd.cluster.local`。同理，`X509v3 Subject Key Identifier` 与 `X509v3 Authority Key Identifier` 应该具有相同的 key ID。

到这里其实就都齐了！接下来安装 cert-manager。

## 安装 cert-manager

先用 Helm 安装 cert-manager 与 trust-manager。

```
helm repo add --force-update jetstack https://charts.jetstack.io
helm repo update
```

安装 cert-manager 时，我们让它创建 `cert-manager` 命名空间，同时装上 cert-manager 的 CRD。

```
helm install cert-manager jetstack/cert-manager \
             -n cert-manager --create-namespace \
             --set installCRDs=true --wait
```

trust-manager 会装在 `cert-manager` 命名空间，但我们会显式告诉它把 `linkerd` 命名空间作为「信任命名空间」（trust namespace）。信任命名空间是 trust-manager 唯一被允许读取信息的命名空间，我们需要它读取 Linkerd 的 identity issuer。

这里不需要创建 `cert-manager` 命名空间（它已存在），但我们**必须**手工创建 `linkerd` 命名空间，才能把它用作信任命名空间。

```
kubectl create namespace linkerd
helm install trust-manager jetstack/trust-manager \
             -n cert-manager \
             --set app.trust.namespace=linkerd \
             --wait
```

到这一步，如果你运行 `kubectl get pods -n cert-manager`，应该能看到 cert-manager 与 trust-manager 都在运行：

```
NAME                                      READY   STATUS    RESTARTS   AGE
cert-manager-cainjector-768dc45f6-6zkvn   1/1     Running   0          47s
cert-manager-845bf45b88-g94ls             1/1     Running   0          47s
cert-manager-webhook-7d9dddbf74-tkrht     1/1     Running   0          47s
trust-manager-76fc8cbb64-szwch            1/1     Running   0          25s
```

## 配置 cert-manager：访问 token 的 Secret

好，cert-manager 跑起来了！下一步要把它配置成能产出我们需要的证书。这要从保存前面拿到的 Vault token 开始，供 cert-manager 使用。

```
kubectl create secret generic \
               my-secret-token \
               --namespace=cert-manager \
               --from-literal=token="$VAULT_TOKEN"
```

我们不想真的去看那个 Secret 的内容，但可以 describe 它，至少确认里面有数据。`kubectl describe secret -n cert-manager my-secret-token` 应该显示一个名为 `token` 的键，带有一些数据：

```
Name:         my-secret-token
Namespace:    cert-manager
Labels:       <none>
Annotations:  <none>

Type:  Opaque

Data
====
token:  95 bytes
```

## 配置 cert-manager：Vault issuer

回忆一下，Linkerd 需要两个证书：

- **trust anchor** 是 Linkerd 的层级结构之根；
- **identity issuer** 是一个中间 CA 证书，必须由 trust anchor 签名。

我们已经让 Vault 创建了 trust anchor；接下来需要配置 cert-manager 来创建 identity issuer 证书。为此，cert-manager 会产出一个**证书签名请求**（CSR），然后交给 Vault。Vault 会用该 CSR 为 cert-manager 产出一个已签名的 identity issuer。

要让这一切发生，我们用一个 cert-manager 的 ClusterIssuer 资源告诉 cert-manager 如何与 Vault 通信。这个 ClusterIssuer 需要三项关键信息：

1. 访问 token，也就是我们刚存进 Secret 的那个。
2. Vault 服务器的地址。
3. 向 Vault 申请新证书所用的 URL 路径。对 Vault 而言这是 `pki/root/sign-intermediate`。

所以目前缺的就是 Vault 服务器的地址：我们不能像在本地主机上那样用 `0.0.0.0`，因为 cert-manager 需要从 Docker 网络内部与 Vault 通信。这意味着我们得找出 `vault` 容器在该网络里的地址。

幸运的是这并不难：`docker inspect pki-network` 会以 JSON 展示 `pki-network` 上所有附着对象的细节，于是我们可以用 `jq` 抽出唯一需要的那一位：位于 `Name` 为 `vault` 那个块里的 `IPv4Address`：

```
VAULT_DOCKER_ADDRESS=$(
  docker inspect pki-network \
     | jq -r '.[0].Containers | .[] | select(.Name == "vault") | .IPv4Address' \
     | cut -d/ -f1
  )
```

拿到 Vault 的正确地址后，就能拼出正确的 YAML：

```
sed -e "s/%VAULT_DOCKER_ADDRESS%/${VAULT_DOCKER_ADDRESS}/g" \
    <<EOF > /tmp/vault-issuer.yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: vault-issuer
  namespace: cert-manager
spec:
  vault:
    path: pki/root/sign-intermediate
    server: http://%VAULT_DOCKER_ADDRESS%:8200
    auth:
      tokenSecretRef:
         name: my-secret-token
         key: token
EOF
```

（如果看一下 `/tmp/vault-issuer.yaml`，你会看到 `server` 元素里已经是正确的 IP 地址。）我们把它 apply 上去，然后确认状态正常。

```
kubectl apply -f /tmp/vault-issuer.yaml
kubectl get clusterissuers -o wide
```

你应该看到 `vault-issuer` 的 `READY` 为 true、`STATUS` 为 "Vault verified"，这说明 cert-manager 能成功与 Vault 通信。

```
NAME           READY   STATUS           AGE
vault-issuer   True    Vault verified   6s
```

现在 cert-manager 能替我们签证书了，接着告诉它如何为 Linkerd 布置一切。首先用一个 Certificate 资源告诉 cert-manager 如何用 Vault issuer 签发我们的 identity issuer 证书：

```
kubectl apply -f - <<EOF
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: linkerd-identity-issuer
  namespace: linkerd
spec:
  secretName: linkerd-identity-issuer
  duration: 48h
  renewBefore: 25h
  issuerRef:
    name: vault-issuer
    kind: ClusterIssuer
  commonName: identity.linkerd.cluster.local
  dnsNames:
  - identity.linkerd.cluster.local
  isCA: true
  privateKey:
    algorithm: ECDSA
  usages:
  - cert sign
  - crl sign
  - server auth
  - client auth
EOF
```

**注意**，这个 Certificate 放在 `linkerd` 命名空间，**不是** `cert-manager` 命名空间！因为 Linkerd 实际上需要访问 identity issuer，所以我们让 cert-manager 把它创建在将来要用它的地方。

此时运行 `kubectl get certificate -n linkerd`，应该看到 Certificate 的 `READY` 为 true：

```
NAME                      READY   SECRET                    AGE
linkerd-identity-issuer   True    linkerd-identity-issuer   11s
```

如果我们 `kubectl describe secret -n linkerd linkerd-identity-issuer`，应该看到一个 `kubernetes.io/tls` 类型的 Secret，包含 `ca.crt`、`tls.crt`、`tls.key` 三个键：

```
Name:         linkerd-identity-issuer
Namespace:    linkerd
Labels:       controller.cert-manager.io/fao=true
Annotations:  cert-manager.io/alt-names: identity.linkerd.cluster.local
              cert-manager.io/certificate-name: linkerd-identity-issuer
              cert-manager.io/common-name: identity.linkerd.cluster.local
              cert-manager.io/ip-sans:
              cert-manager.io/issuer-group:
              cert-manager.io/issuer-kind: ClusterIssuer
              cert-manager.io/issuer-name: vault-issuer
              cert-manager.io/uri-sans:

Type:  kubernetes.io/tls

Data
====
ca.crt:   851 bytes
tls.crt:  863 bytes
tls.key:  227 bytes
```

最后，我们用一个 Bundle 资源告诉 trust-manager，只把 trust anchor 的公钥部分复制进一个 ConfigMap 供 Linkerd 使用。注意 Bundle 始终是集群级（cluster-scoped）的——但也要注意，我们不必为源和目标指定命名空间，因为 trust-manager 只能从它的信任命名空间（此处是 `linkerd`）读取，并且默认也写在那里。

```
kubectl apply -f - <<EOF
apiVersion: trust.cert-manager.io/v1alpha1
kind: Bundle
metadata:
  name: linkerd-identity-trust-roots
spec:
  sources:
  - secret:
      name: "linkerd-identity-issuer"
      key: "ca.crt"
  target:
    configMap:
      key: "ca-bundle.crt"
EOF
```

此时 `kubectl get bundle`（记住，它是集群级的！）应该显示一个名为 `linkerd-identity-trust-roots` 的 Bundle，`SYNCED` 为 true：

```
NAME                           TARGET   SYNCED   REASON   AGE
linkerd-identity-trust-roots            True     Synced   4s
```

下图把这两个证书在信任链中的位置画了出来。

{{< figure src="/images/posts/cncf/742-workshop-recap-linkerd-certificate-management-with-vault/02-trust-chain.svg"
    caption="Linkerd 的两级证书体系：trust anchor 是链的根、私钥留在 Vault；identity issuer 是可频繁轮换的中间 CA，签发各 proxy 的短期证书。" >}}

## 安装 Linkerd

**终于**可以部署 Linkerd 了！我们干脆也用 Helm。先设置 Helm 仓库：

```
helm repo add --force-update linkerd https://helm.linkerd.io/stable
helm repo update
```

……然后安装 Linkerd 的 CRD。

```
helm install linkerd-crds -n linkerd linkerd/linkerd-crds
```

之后就能真正安装 Linkerd 了！注意我们传的这些 `--set` 参数：

- `identity.issuer.scheme=kubernetes.io/tls` 告诉 Helm 它应该预期 identity issuer 已存在，所以别试图自己创建一个；
- `identity.externalCA=true` 告诉 Helm 它应该预期 trust bundle 也已存在。

当然，这些东西都由 cert-manager 与 trust-manager 负责。

```
helm install linkerd-control-plane linkerd/linkerd-control-plane \
     -n linkerd \
     --set identity.issuer.scheme=kubernetes.io/tls \
     --set identity.externalCA=true
```

做完之后，我们可以用 `linkerd check` 验证一切是否正常：

```
linkerd check
```

注意我们会看到一条警告：identity issuer 证书的有效期不足 60 天。这是预期之中的，因为我们创建它时只给了 48 小时寿命！

> 💡 **译注**：为什么 `linkerd check` 会对「证书有效期太短」报警？因为 Linkerd 的默认假设是 identity issuer 至少还有 60 天可用性才算「健康」，这条检查是为「证书即将过期导致整网格 mTLS 中断」兜底。本文把 duration 设成 48 小时是为了让工作坊里能观察到轮换过程——cert-manager 会在 `renewBefore`（25 小时）时自动续期，所以功能上没问题，只是健康检查会一直红着。生产上如果照抄这个值，务必把这条检查的预期调整过来，否则告警会变成噪音。

## 小结

至此，Vault 生成我们所有的证书，cert-manager 与 trust-manager 按需负责轮换与分发，Linkerd 则在所有地方把它们用于 mTLS。

关键在于，Vault **并不运行在我们的集群里**；回看整个过程，trust anchor 的私钥从未在 Vault 之外暴露过。用外部 CA 隔离密钥生成，能让我们大幅提升整个系统的安全性。

当然，Vault 并不是唯一可用的外部 CA：cert-manager 支持很多不同的 issuer，包括 ACME、Vault、Venafi 等等（更多内容见 [cert-manager 文档](https://cert-manager.io/docs/configuration/external/)）。这个工作坊里我们用 Vault，是因为它免费、且比较容易在 Docker 里搭起来，但我们鼓励你尝试其他类型的外部 CA——归根到底，关键不在于你用哪一个，而在于你始终让私钥保持私密。

---

*如果你觉得有意思，可以看看 Service Mesh Academy 的 [Linkerd with external CAs using Vault](https://buoyant.io/service-mesh-academy/linkerd-with-external-cas-using-vault) 工作坊，那里能看到本文所讲内容的手把手演示！另外一如既往欢迎反馈——你可以在 [Linkerd Slack](https://slack.linkerd.io/) 上找到 `@flynn`。*

---

## 总结

- **核心动机是私钥隔离**：`linkerd install` 自签证书会把 trust anchor 私钥留在集群里，而生产环境要求这个私钥永不落到 etcd 或 Secret 上。
- **职责划分清晰**：Vault 管密钥与签发（集群外）、cert-manager 管申请与轮换（集群内）、trust-manager 管公钥分发（只读信任命名空间）、Linkerd 只消费结果。
- **两个 `--set` 是整套方案的开关**：`identity.issuer.scheme=kubernetes.io/tls` 与 `identity.externalCA=true`，漏掉任何一个 Helm 都会尝试自建证书，前功尽弃。
- **网络连通性是唯一的硬约束**：cert-manager 必须能从 Pod 网络访问到 Vault，因此要取容器在网络里的 IP，而不是本地主机的 `0.0.0.0`。
- **48 小时证书配 25 小时续期是刻意的**：为了在工作坊里观察到轮换；生产照抄会让 `linkerd check` 长期告警。
- 一句话概括：把「签发」与「持有私钥」移出信任边界，Linkerd 的零信任才真正立得住。
