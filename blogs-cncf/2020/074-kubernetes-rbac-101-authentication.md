# Kubernetes RBAC 101：认证（Authentication）

> 原文标题：Kubernetes RBAC 101: Authentication
> 原文链接：https://www.cncf.io/blog/2020/07/31/kubernetes-rbac-101-authentication/
> 发布日期：2020-07-31
> 原文作者：Oleg Chunikhin（原文发布于 Kublr blog）

---

## 核心要点

- 生产可用的认证方式只有两类：客户端证书与 bearer token（Service Account 或 OIDC），HTTP basic auth 与静态 token 因不安全被排除。
- 客户端证书有两种签发路径：外部签名（管理员/企业 PKI 签）与集群内签名（提交 `CertificateSigningRequest` 由 cluster CA 签），后者的关键差异是 CA 私钥不外泄。
- 证书里的 `CN` 成为 Kubernetes 用户名，`O` 成为用户组——RBAC 的 `User`/`Group` 主体就来自这两个字段，这是后面授权生效的前提。
- Service Account token 的做法是创建 SA、从关联 Secret 里取出 token，再通过 `--token` 或 kubeconfig 使用；用 kubeconfig 承载凭据比在命令行传 token 更安全。
- OIDC 让 kube-apiserver 直接向 IdP 校验 token，靠 `--oidc-client-id` / `--oidc-issuer-url` / `--oidc-username-claim` / `--oidc-groups-claim` 四个参数接上。
- access token 通常短命、refresh token 较长；命令行实测可先用 cURL 走一遍 login / refresh / introspect，再用 kubectl 验证。

## 导读

这是 Kubernetes RBAC 系列的第二篇，回答「apiserver 到底怎么确认你是谁」——也就是授权之前的认证环节。文章按「客户端证书 → bearer token（Service Account）→ OIDC → auth proxy → impersonation」逐条过，每条都给完整的命令序列，而不是只讲概念。作者还特别对比了外部签名与集群内签名两种证书流程的取舍：前者简单但要把 CA 私钥交给外部，后者把私钥留在 control plane 但需要 approver 参与。读完你能为集群选一条合适的认证路径，并且能自己跑一遍从签发凭据到 `kubectl get nodes` 的完整链路。

---

### 用客户端证书与 Bearer Token 在 Kubernetes 中完成认证

在[这个 Kubernetes RBAC 系列的第一篇](https://kublr.com/blog/kubernetes-rbac-101-overview/)中，我们介绍了认证（authentication）与授权（authorization）的方法。本文会更深入地讲认证——它是 RBAC 的前置条件。

如我们所见，认证方式有几种：客户端证书、bearer token、HTTP basic auth、auth proxy 与 impersonation。由于 HTTP basic auth 与静态配置的 bearer token 被认为不安全，这里不展开。我们会聚焦于生产部署中真正可行的认证机制。

> 💡 **译注**：为什么要把认证和授权分清楚？因为 RBAC 只解决「你能做什么」，它假定「你是谁」已经确定。Kubernetes 里认证的产物是一组身份信息——用户名、UID、用户组、额外字段（extra）——apiserver 把它放进 `user.Info`，之后 RBAC 才拿它去匹配 `RoleBinding` 的 `subjects`。所以认证环节一旦配错（比如证书的 `CN` 写成了服务名而不是人），后面的 RBAC 规则会全部对不上，而且错误信息通常只报 403 `Forbidden`，很难一眼看出是认证的问题。

### 客户端证书

通过客户端证书认证时，客户端必须先获得一个有效的 x509 客户端证书，Kubernetes API server 会接受它作为认证凭据。这通常意味着该客户端证书必须由集群的 CA 证书签名。

#### 外部签名证书

客户端证书既可以由 Kubernetes API server 自己签名，也可以由外部的管理员或企业 PKI 签名。我们先看证书如何在 Kubernetes API server 之外被签名。

1. 客户端（用户）用自己的私钥生成一个 CSR（certificate signing request，证书签名请求）
2. 客户端（用户）把 CSR 发送给签名机构（管理员或企业 PKI）
3. 签名机构基于该 CSR 与 Kubernetes API server 的 CA 私钥，签发出客户端证书
4. 签名机构把签好的证书发回给客户端
5. 客户端现在可以用「客户端证书 + 私钥」来认证发往 API server 的请求

不过这里有个缺点：server CA 私钥会暴露给外部系统或管理员。在企业 PKI 场景下这或许可以接受，但手工签名场景下大概不行。

下面是一组签名证书的命令序列。

用户：生成用户私钥（若不存在）：

```
openssl genrsa -out user1.key 2048
```

用户：生成用户 CSR：

```
openssl req -new -key user1.key -out user1.csr -subj "/CN=user1/O=group1/O=group2"
```

管理员：签发用户客户端证书：

```
openssl x509 -req -in user1.csr -CA cluster-ca.crt -CAkey cluster-ca.key \
    -set_serial 101 -extensions client -days 365 -outform PEM -out user1.crt
```

用户：通过命令行参数或 kubeconfig 与 kubectl 配合使用：

```
kubectl --client-key=user1.key --client-certificate=user1.crt get nodes

kubectl config set-credentials user1 --client-key user1.key --client-certificate user1.crt --embed-certs
kubectl config set-context user1 --cluster demo-rbac --user user1
kubectl --context=user1 get nodes

kubectl config use-context user1
kubectl config get-contexts
kubectl get nodes
```

#### 集群内部签名证书

另一种做法是直接使用集群签发的客户端证书认证。作为客户端，你可以创建证书签名请求。此时不由系统管理员或外部系统签名，而是把它提交给 Kubernetes 集群，由集群签名后返回给管理员，管理员再从 Kubernetes API 里取出签名后的证书发回给客户端。这是通过 Kubernetes API 里一个特殊对象 `CertificateSigningRequest` 完成的。

*认证方式：X509 客户端证书 + Kubernetes CSR*

下面是一组命令。

用户：生成用户私钥（若不存在）：

```
openssl genrsa -out user2.key 2048
```

用户：生成用户 CSR：

```
openssl req -new -key user2.key -out user2.csr -subj "/CN=user2/O=group1/O=group2"
```

管理员：使用 Kubernetes API server 对 CSR 签名：

```
kubectl apply -f - <<EOF
apiVersion: certificates.k8s.io/v1beta1
kind: CertificateSigningRequest
metadata:
  name: user2
spec:
  request: $(cat user2.csr | base64 | tr -d '\n')
  usages: ['digital signature', 'key encipherment',
    'client auth']
EOF
```

管理员（审批人）：在 Kubernetes API 中批准或拒绝该 CSR：

```
kubectl certificate approve user2
kubectl certificate deny user2
```

管理员：从 Kubernetes API 里取出已批准且已签名的证书：

```
kubectl get csr user2 -o jsonpath='{.status.certificate}' | \
base64 --decode > user2.crt
```

用户：通过命令行参数或 kubeconfig 与 kubectl 配合使用：

```
kubectl --client-key=user2.key --client-certificate=user2.crt get nodes

kubectl config set-credentials user2 --client-key user2.key --client-certificate user2.crt --embed-certs
kubectl config set-context user2 --cluster demo-rbac --user user2
```

两条路径的差别只有一处，就是 CA 私钥有没有离开集群：

{{< figure src="/images/posts/cncf/074-kubernetes-rbac-101-authentication/01-compare.svg" caption="外部签名流程短，但要求把 cluster CA 私钥交给管理员或企业 PKI；集群内签名把私钥留在 control plane，用户只提交 CSR，代价是多了一个 approve 环节——也正因为这一步，发放行为可以被审计。" >}}

### Bearer Token

#### Service Account

除客户端证书外，你也可以用 bearer token 在 Kubernetes 中认证主体（subject）。拿到 token 最简便的方式是在 Kubernetes API 里创建一个 service account。Kubernetes server 会自动签发一个与该 service account 关联的 token，任何使用该 token 的请求都会被识别为「以这个 service account 的身份访问集群」。

*认证方式：Service Account*

下面是一组命令，用于创建 service account、从中取出 token，并用该 token 访问 Kubernetes API。

创建 service account：

```
kubectl create serviceaccount sa1
```

获取 service account 的 token：

```
kubectl get -o yaml sa sa1
SA_SECRET="$(kubectl get sa sa1 -o jsonpath='{.secrets[0].name}')"

kubectl get -o yaml secret "${SA_SECRET}"
SA_TOKEN="$(kubectl get secret "${SA_SECRET}" -o jsonpath='{.data.token}' | base64 -d)"
```

发送请求：

```
kubectl "--token=${SA_TOKEN}" get nodes

kubectl config set-credentials sa1 "--token=${SA_TOKEN}"
kubectl config set-context sa1 --cluster demo-rbac --user sa1
```

#### 旁注

请注意，通常使用 kubectl 时你不会在命令行里指定 secret 与凭据，而是使用 kubectl 配置文件。你可以用 kubectl 命令修改该配置文件。这样就能把 token 作为额外的一组凭据加进 kubeconfig 文件，并通过其中的一个新 context 使用它。关于如何用 kubeconfig 文件组织对多个不同集群、多组凭据的访问，可以查阅 Kubernetes 文档中关于这一主题的说明。

使用 kubeconfig 文件让你在运行 kubectl 时不必在命令行里指定任何敏感信息，而是依赖该配置文件中设置的当前 context。

注意，你随时可以用各种命令行选项来操作你的配置文件。

#### OIDC Token

另一种做法是利用外部身份提供方（如 OIDC）通过 token 进行认证。在 Kublr，我们用的是 Keycloak。我们很喜欢这个身份提供方，因为它是一个强大、可扩展的开源工具，支持 SAML、OIDC、XACML 等所有现代标准。它还能与大多数身份管理系统集成。Kublr 默认把它用作 Kublr 自身与受管 Kubernetes 集群的用户管理系统，但它也能在与企业身份管理工具集成时充当身份代理，甚至可以通过其强大的「realm」机制用作用户应用的身份管理器。Realm 是用户、组、认证、联邦等方面的完全独立域。

##### OIDC 认证是怎么工作的？

首先，你的 Kubernetes API server 必须被配置为能与某个 OIDC endpoint / OIDC provider 通信。这是通过 Kubernetes API server 的配置参数完成的。下面的片段展示了在 Kublr 集群规格中为配置 Kubernetes API server 所需添加的内容：

```
spec:
  master:
    kublrAgentConfig:
      kublr:
        kube_api_server_flag:
          oidc_client_id: '--oidc-client-id=kubernetes'
          oidc_groups_claim: '--oidc-groups-claim=user_groups'
          oidc_issuer_url: '--oidc-issuer-url=https://***'
          oidc_username_claim: '--oidc-username-claim=preferred_username'
```

当客户端连接 Kubernetes API 时，它会用 OIDC 协议中定义的某种流程与身份提供方通信，取得认证用的 access token 与 refresh token。身份提供方把 token 发回给客户端，客户端再用它向 Kubernetes API 认证。

Kubernetes API server 会通过 OIDC API 直接与 OIDC 身份提供方通信，验证客户端提供的 token 是否有效。token 中包含 Kubernetes API server 识别客户端所需的全部信息。反过来，客户端也可以用「refresh token」刷新该 token。

*认证方式：OIDC*

我们看看这在命令行世界里是什么样子。我们会用 cURL 与身份提供方通信，用 kubectl 与 Kubernetes server 通信。尽管在真实场景中，这些大多会被你所选框架或客户端库隐藏在底层。

客户端的登录请求，并展示响应：

```
curl \
  -d "grant_type=password" \
  -d "scope=openid" \
  -d "client_id=kubernetes" \
  -d "client_secret=${CLIENT_SECRET}" \
  -d "username=da-admin" \
  -d "password=${USER_PASSWORD}" \
  https://kcp.kublr-demo.com/auth/realms/demo-app/protocol/openid-connect/token | jq .
```

登录——同样的请求，但把响应中的 token 存入环境变量，供后续命令使用：

```
eval "$(curl -d "grant_type=refresh_token" -d "client_id=kubernetes" \
  -d "client_secret=${CLIENT_SECRET}" -d "refresh_token=${REFRESH_TOKEN}" \
  https://kcp.kublr-demo.com/auth/realms/demo-app/protocol/openid-connect/token | \
  jq -r '"REFRESH_TOKEN="+.refresh_token,"TOKEN="+.access_token,"ID_TOKEN="+.id_token')" ; \
  echo ; echo "TOKEN=${TOKEN}" ; echo ; echo "ID_TOKEN=${ID_TOKEN}" ; echo ; \
  echo "REFRESH_TOKEN=${REFRESH_TOKEN}"
```

刷新 token 的请求，并展示响应：

```
curl \
  -d "grant_type=refresh_token" \
  -d "client_id=kubernetes" \
  -d "client_secret=${CLIENT_SECRET}" \
  -d "refresh_token=${REFRESH_TOKEN}" \
  https://kcp.kublr-demo.com/auth/realms/demo-app/protocol/openid-connect/token | jq -r .
```

刷新——同样的请求，但把响应中的 token 存入环境变量：

```
eval "$(curl -d "grant_type=refresh_token" -d "client_id=kubernetes" \
-d "client_secret=${CLIENT_SECRET}" -d "refresh_token=${REFRESH_TOKEN}" \
https://kcp.kublr-demo.com/auth/realms/demo-app/protocol/openid-connect/token | \
jq -r '"REFRESH_TOKEN="+.refresh_token,"TOKEN="+.access_token,"ID_TOKEN="+.id_token')" ; \
echo ; echo "TOKEN=${TOKEN}" ; echo ; echo "ID_TOKEN=${ID_TOKEN}" ; echo ; \
echo "REFRESH_TOKEN=${REFRESH_TOKEN}"
```

Token introspection（令牌自省）请求：

```
curl \
  --user "kubernetes:${CLIENT_SECRET}" \
  -d "token=${TOKEN}" \
  https://kcp.kublr-demo.com/auth/realms/demo-app/protocol/openid-connect/token/introspect | jq .
```

kubectl 的 kubeconfig 配置与请求：

```
kubectl config set-credentials da-admin \
   "--auth-provider=oidc" \
   "--auth-provider-arg=idp-issuer-url=https://kcp.kublr-demo.com/auth/realms/demo-app" \
   "--auth-provider-arg=client-id=kubernetes" \
   "--auth-provider-arg=client-secret=${CLIENT_SECRET}" \
   "--auth-provider-arg=refresh-token=${REFRESH_TOKEN}" \
   "--auth-provider-arg=id-token=${ID_TOKEN}"

kubectl config set-context da-admin --cluster=demo-rbac --user=da-admin

kubectl --context=da-admin get nodes
```

access token 通常生命周期很短，而 refresh token 的保质期更长。你可以在命令行上把 ID token 与 refresh token 发给身份提供方来刷新 token，从而得到一组刷新后的 token。

你也可以用身份提供方的 endpoint 对 token 做 introspection。这本质上是一个 API，Kubernetes API server 可以用它来检查是谁在发送某个请求。

{{< figure src="/images/posts/cncf/074-kubernetes-rbac-101-authentication/02-flow.svg" caption="OIDC 模式下 apiserver 不保存用户密码：客户端先去 IdP 换 token，apiserver 只拿 token 去问 IdP「这个 token 有效吗、它是谁」，然后把 claim 里的用户名与组交给 RBAC 去匹配 RoleBinding。" >}}

如上所述，还有另外两种向 Kubernetes 集群提供访问的方式。一种是使用 auth proxy，主要由厂商用于搭建不同的 Kubernetes 架构。它假定你启动一个代理服务器，由它负责认证用户请求并转发到 Kubernetes API。该代理可以用任何它喜欢的方式认证用户与客户端，并把用户标识写进发往 Kubernetes API 的请求头里。

*认证方式：Authenticating Proxy*

这让 Kubernetes API 能够知道自己在与谁打交道。例如 Kublr 就用这种认证方式来代理 dashboard 请求、Web 控制台请求，并提供代理的 Kubernetes API endpoint。

最后一种是通过 impersonation（身份模拟）认证。如果你已经有某些能访问 Kubernetes API 的凭据，这些凭据可以在遵守授权规则的前提下用来「模拟」其他用户。这允许用户发送 impersonation 请求头，于是 Kubernetes API 会把你的认证上下文切换为被模拟的用户。

*认证方式：Impersonation*

对于普通客户端与生产用途，你其实只有两个选项：客户端证书或 bearer token。

### 撸起袖子动手

如果你想亲自实践，有一些工具可以用来分析和调试连接 Kubernetes API 的应用。[cURL](https://github.com/curl/curl) 非常适合做 REST API 实验。当然还有 [kubectl](https://kubernetes.io/docs/reference/kubectl/kubectl/)——Kubernetes 的 CLI。[jq 命令行](https://stedolan.github.io/jq/) JSON 处理器能帮助可视化与处理 JSON 数据。如你所知，JSON 与 YAML 是 Kubernetes 与 Kubernetes API 常用的文件格式。

#### cURL

下面是在 Linux 上用 cURL 调用 Kubernetes API 的例子：

```
curl -k -v -XGET -H 'Authorization: Bearer ***' \
  'https://52.44.121.181:443/api/v1/nodes?limit=50' | jq -C . | less -R
```

- `-k` 开关禁用服务器证书校验
- `-v` 开启详细输出
- `-H 'Authorization: …'` 添加 token 授权头
- 把 curl 输出通过 `jq -C` 管道处理，可格式化并给服务器返回的 JSON 上色
- `less -R` 让你能上下滚动输出

#### kubectl

使用 kubectl 的示例：

```
kubectl --kubeconfig=kc.yaml get nodes

export KUBECONFIG="$(pwd)/config.yaml"
kubectl get nodes

kubectl get nodes --v=9
```

- `--kubeconfig` 选项让你指定 kubeconfig 文件的位置，其中包含定位 Kubernetes API server 并与之认证所需的信息与凭据。
- `KUBECONFIG` 环境变量可用于指定默认的 kubeconfig 文件位置
- 如果既没有指定 `--kubeconfig` 选项，也没有指定 `KUBECONFIG` 环境变量，kubectl 会去默认位置 `$HOME/.kube/config` 找 kubeconfig 文件

一个 kubeconfig 文件的示例：

```
apiVersion: v1
kind: Config
clusters:
- name: demo-rbac
  cluster:
    certificate-authority-data: ***
    server: https://52.44.121.181:443
users:
- name: demo-rbac-admin-token
  user:
    token: ***
contexts:
- name: demo-rbac
  context:
    cluster: demo-rbac
    user: demo-rbac-admin-token
current-context: demo-rbac
```

### 结论

Kubernetes 中的认证可以用不同方式处理。对于生产级部署，你有几个选项。你可以使用客户端证书，它既可以由外部签名，也可以由 Kubernetes 通过 Kubernetes API 签名。或者，你可以在 Kubernetes 中通过创建 service account 来使用 bearer token，也可以利用 OIDC 这样的外部身份提供方。这些都是可行方案。最终走哪条路，取决于你的系统与应用的架构和需求。

如果你想拿 RBAC 做实验，可以[下载 Kublr](https://kublr.com/deploy/)，把它的 RBAC 功能玩一玩。直观的 UI 能帮助你在应对 Kubernetes 部署与 RBAC YAML 文件的复杂性时，更快跨过那条陡峭的学习曲线。

## 总结

- 生产环境的选择其实只有两条主线：证书（人/机器都能用，无状态、无需外部依赖）与 token（SA 用于集群内部负载，OIDC 用于对接企业身份体系）。auth proxy 与 impersonation 是厂商/Debug 场景的补充手段。
- 证书方案的隐含契约是 `CN` → user、`O` → group。`-subj "/CN=user1/O=group1/O=group2"` 里的两个 `O` 会让这个用户同时属于两个组，之后 `RoleBinding` 绑 `group1` 即可授一批权限——写错 `CN` 会导致 403 而看不出原因。
- 集群内签名的安全收益来自「CA 私钥不出集群」，但它不是自动的：没有 approver 批准（`kubectl certificate approve`）CSR 就不会被签，这一点在多团队共享集群时必须配合准入策略限制谁能创建 CSR。
- Service Account token 在 2020 年的做法是读关联 Secret 的 `data.token`；这条路径后来被 TokenRequest API 与投射卷取代，因此照抄这套命令在现代集群上可能拿不到长期 token——这是版本边界，不是错译。
- OIDC 的坑集中在 claim 映射：`--oidc-username-claim` 与 `--oidc-groups-claim` 必须与 IdP 实际下发的 claim 名一致（如 Keycloak 的 `preferred_username`、`user_groups`），配错时 token 有效但身份为空，表现同样是 403。
- 调试顺序建议：先用 `--v=9` 看请求头里到底带了什么凭据 → 用 `kubectl auth whoami` 一类的自省确认 apiserver 认到的身份 → 最后才去查 RBAC 规则。
