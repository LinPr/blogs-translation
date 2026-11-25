# 通过身份提供方访问 Kubernetes：要 public client，不要 confidential

> 原文标题：Kubernetes access via an identity provider: Public client, not confidential
> 原文链接：https://www.cncf.io/blog/2026/09/08/kubernetes-access-via-an-identity-provider-public-client-not-confidential/
> 发布日期：2026-09-08
> 原文作者：Kolawole Olowoporoku（CNCF Ambassador、Senior Platform Engineer）

---

## 核心要点

- 托管云 Kubernetes 自带 IAM 或 SSO 集成，自建集群往往没有：访问权限默认退化成一张静态客户端证书或一个长期 token，签发一次之后再没人复查，人走了、换岗了、设备丢了，证书依然有效。
- 正确姿势是把 Keycloak（或任何 OIDC provider）放在集群前面，访问权限跟随账号与组归属，而不是跟随一个证书文件；加人减人变成改组成员关系，不需要分发任何文件。
- 三个组件必须达成一致：带 `kubelogin` exec 插件的 kubectl、签发带 groups 声明的 ID token 的 IdP、以及配了 `--oidc-issuer-url` / `--oidc-client-id` / `--oidc-groups-claim` 的 kube-apiserver。
- **必须注册成 public client，且开启 PKCE（S256）**，不要 confidential client：client secret 要贴进 kubelogin 配置并分发到每台机器，那已经不是 secret，而是多绕了几步的共享静态凭据，轮换它等于向所有机器做一次协同配置推送。
- Kubernetes 没有一等的“用户”对象，RBAC 只认 token 里断言的用户名与组，所以 IdP 侧必须用 Group Membership 协议映射器把组写进 ID token，否则后面的 `ClusterRoleBinding` 全部落空；另外 API server 只用 IdP 的公开签名密钥校验 token，自签 CA 场景必须补 `--oidc-ca-file`，否则会报一个与登录流程无关、很难定位的 TLS 错误。
- 最大的收益在审计：共享 kubeconfig 会让所有请求都以同一个身份（常常就是 `cluster-admin`）落地，审计日志因此没有区分度；走 OIDC 联邦后，每条 API server 日志都带着真正发起请求的人。

## 导读

几乎所有自建 Kubernetes 集群都在用同一套临时方案处理访问控制：签一张客户端证书，发下去，然后就再也不管了。这篇文章指出，这套方案在最基本的场景下就会失效——人离职、换岗、丢设备之后，证书仍然有效，而撤销它意味着找回散落在各台机器上的每一个副本。作者给出的替代方案是把 Keycloak（或任意 OIDC provider）放在集群前面，让权限跟随身份与组归属，并特别强调客户端必须注册成 **public + PKCE**，而不是带 secret 的 confidential client。文章随后给出一条完整的部署路径：加 groups 映射器、给 API server 加四个 flag、改 kubeconfig 里的 exec credential、把组绑到 RBAC。整个过程是"一个下午"的成本，不是一次平台迁移。

---

访问控制应该和网络、存储一样出现在 day-zero 清单上。

在大多数自建集群上，它从来没进过这份清单。

## 身份的缺口

托管云 Kubernetes 开箱就带 IAM 或 SSO 集成。自建集群没有。访问权限默认退化成一张静态客户端证书或一个长期 token，签发一次，之后很少有人再看它。签发对象早已离职、换岗，或者丢掉了那张证书所在的设备，那张证书依然能用。集群的认证路径里没有任何东西会去检查这个人是否还应该有访问权。撤销它意味着找到这个文件的每一份拷贝，而现实中这件事从来做不到彻底。一旦需要差异化权限的人超过一两个，按人、按文件去管理这件事本身就变成了一份持续的工作。

换一种做法，把身份提供方（Keycloak，或任何符合 OIDC 的 provider）放在集群前面。访问权限应当跟随一个账号及其组归属，而不是跟随一个证书文件。配置时用 public OIDC client 加 PKCE，而不是带 secret 的 confidential client。这样，权限变更就变成身份操作：把人加进某个组，或把人从某个组里移除。不需要分发任何文件。

## 架构：三个活动部件

这项集成有三个组件，它们必须彼此一致：

- kubectl，加上 kubelogin exec 插件。它发起登录，从身份提供方拿到 token，并把它附加到每一个 API 请求上。
- 身份提供方（Keycloak）。它认证用户，并签发一个携带用户名与组归属的 ID token。
- kube-apiserver，配置了 `--oidc-issuer-url`、`--oidc-client-id,` 与 `--oidc-groups-claim`。它校验 token、提取用户名与组，然后让 RBAC 决定这个身份能做什么。

*kubectl 先向身份提供方认证，然后把拿到的 token 提交给 kube-apiserver，后者校验它并交给 RBAC。*

{{< figure src="/images/posts/cncf/1599-kubernetes-access-via-an-identity-provider-public-client-not-confidential/01-three-parts.svg"
    caption="三个组件的交互顺序：kubectl 通过 exec 插件完成浏览器登录，IdP 签发带 groups 的 ID token，API server 校验签名后把身份交给 RBAC。" >}}

kubectl 从不先和 API server 说话。一个 kubectl 的 exec credential 插件（kubelogin，也以 `kubectl oidc-login` 的名字分发）会拦截请求，驱动针对 IdP 的浏览器登录，然后把得到的 ID token 作为 bearer 凭据交回给 kubectl。API server 直接拿 IdP 的公开签名密钥校验这个 token。除了一次性拉取这些密钥，它根本不需要对 IdP 有网络访问。

### 真正要紧的那个客户端配置决定

把这个客户端配置成 public，而不是 confidential。confidential client 会签发一个 client secret，这个 secret 随后会被贴进 kubelogin 插件配置，并被分发到每一台需要访问集群的机器上。

一个必须分发给每个使用者的 secret 已经不再履行 secret 的职能。它只是一个多绕了几步的共享静态凭据，而轮换它意味着向每台机器做一次协同的配置推送，而不是禁用一个已泄漏的身份。

OAuth 2.1 已经为原生应用和命令行应用解决了这个问题：把客户端设为 public，完全不签发 secret，改用 PKCE（Proof Key for Code Exchange），它可以阻止任何截获了授权码的人去兑换它。PKCE 的机制是：客户端在本地生成一个随机值，在初始登录请求里发送它的哈希，然后在用授权码换 token 时证明自己持有原始值。只拿到授权码的拦截者无法完成这个证明。

{{< figure src="/images/posts/cncf/1599-kubernetes-access-via-an-identity-provider-public-client-not-confidential/02-public-vs-confidential.svg"
    caption="两种客户端类型的实际差别：confidential client 的 secret 必须分发到每台机器，本质上仍是共享静态凭据；public client + PKCE 不签发任何可泄漏的东西。" >}}

在 Keycloak 管理控制台里，这个客户端最终配置成：

- Client ID：`kubernetes`
- Client authentication：Off（public client，不签发 secret）
- Standard flow：On
- Direct access grants：Off
- Require PKCE：On，method S256
- Valid redirect URIs：`http://127.0.0.1:*` 与 `http://localhost:*`（仅 loopback，不含任何外部地址）
- Web origins：`http://127.0.0.1:*` 与 `http://localhost:*`
- Client scopes：`openid, profile, email, groups`

*General settings：Kubernetes 客户端，注册为 OpenID Connect*

*Access settings：redirect URI 与 web origin 都锁定在 loopback*

*Capability config：Client authentication Off、Standard flow、Require PKCE On（S256）*

> 💡 **译注**：为什么必须用 public client，而不是"把 secret 保护得更好"？因为 kubelogin 跑在开发者自己的笔记本上，属于**不可信终端**——任何落在终端上的 secret 都等价于已泄漏，只是泄漏时间未知。confidential client 的设计前提是"客户端能安全保存 secret"，这个前提在 CLI 场景根本不成立。PKCE 换掉了这个前提：不再依赖客户端保守秘密，而是依赖一个一次性、绑定在单次授权流程上的 `code_verifier`，即使授权码被截获也无法兑换。这也是 OAuth 2.1 把 PKCE 对 native app 定为强制的原因。

## 部署演练

### 1. 添加 groups 声明映射器

Kubernetes 没有把"用户"当作一等的对象。RBAC 绑定的是 token 所断言的用户名和组，所以 IdP 必须真的把组归属写进 ID token。在 Keycloak 里，这是 client scope 上的一个协议映射器（protocol mapper），类型选 Group Membership，映射到声明名 `groups`。

*realm 级 `groups` client scope 上的 Group Membership 映射器：Token Claim Name 为 `groups`，Add to ID token 为 On*

**2. 让 kube-apiserver 指向 issuer**

```
--oidc-issuer-url=https://<your-keycloak-host>/realms/<realm>
 --oidc-client-id=kubernetes
 --oidc-username-claim=preferred_username
 --oidc-groups-claim=groups
```

如果 Keycloak 的证书不是由公共受信 CA 签发的（对自建本地部署的身份提供方来说是常见情况），再加一个 flag 指向该 CA 的证书：

```
--oidc-ca-file=/etc/kubernetes/pki/oidc-ca.crt
```

API server 需要信任这条连接，才能拉取 issuer 的签名密钥。少了它，OIDC 认证会以一个 TLS 校验错误失败——而这个错误与登录流程本身毫无关系，所以第一次遇到时非常难查。

**3. 配置 kubectl 侧**

kubeconfig 里放一个 exec credential 条目，而不是内嵌证书或静态 token：

```
users:
 - name: oidc
   user:
  	exec:
    	apiVersion: client.authentication.k8s.io/v1
    	command: kubectl
    	args:
      	- oidc-login
      	- get-token
      	- --oidc-issuer-url=https://<your-keycloak-host>/realms/<realm>
      	- --oidc-client-id=kubernetes
```

没有 secret 字段。那里也没有东西可放。

**4. 把组绑到 RBAC**

```
apiVersion: rbac.authorization.k8s.io/v1
 kind: ClusterRoleBinding
 metadata:
   name: platform-viewers
 subjects:
   - kind: Group
 	name: platform-viewer
 	apiGroup: rbac.authorization.k8s.io
 roleRef:
   kind: ClusterRole
   name: view
   apiGroup: rbac.authorization.k8s.io
```

现在权限变更完全发生在 IdP 里。把某人加入 platform-viewer 组，他下一次换取的 token 就会带上这个组。上面的绑定立即生效。集群侧不用改任何东西，也不需要分发新的 kubeconfig。

## 试一试

用 kubelogin 作为 exec 插件，第一次登录在终端里长这样：

```
$ kubectl get pods
 Opening in existing browser session.
 NAME                    	READY   STATUS    RESTARTS   AGE
 web-7f9c9c4d8-2xk9p     	1/1 	Running   0      	3d
```

第一次调用会针对 IdP 打开一个浏览器窗口；之后每次调用都复用缓存中的 token，直到它过期——届时 kubelogin 会静默地用 refresh token 换一个新的，不需要再走一次浏览器往返。

要确认最终落进 token 的身份和组到底是什么：

```
$ kubectl auth whoami
ATTRIBUTE   VALUE
 Username	jane.doe@example.com
 Groups  	[platform-viewer system:authenticated]
```

## 底线

这一切都不需要改造集群的运行方式。它只是一个 public OIDC client、一个组成员映射器、几个 RBAC 绑定，以及一个很多工程师早就为其他集群装好的 kubectl 插件。搭建成本是一个下午，不是一次平台迁移。

改变的是集群换回来的东西。访问权限跟随身份提供方里的组归属，而不是跟随一个证书文件，于是授予或撤销某一级权限变成一次组变更，而不是去每台笔记本上搜一个文件的每一份拷贝。还有一个更深远的好处。Kubernetes 能记录每一个打到 API server 的请求，但这份审计轨迹的价值，取决于每条记录上附着的是什么身份。一个共享的 kubeconfig 会让所有人以同一个泛化身份（往往字面上就是 `cluster-admin`）通过认证，这意味着不管命令实际上是谁执行的，每条审计日志说的都是同一件事。改用 OIDC provider 联邦身份之后，API server 记录的每个请求都带着真正发起它的人。审计轨迹不再是一串匿名动作的清单，而成为"谁做了什么"的真实记录——而它的搭建成本远低于大多数团队的预估。

---

## 总结

- **默认方案的问题不是不安全，是不可撤销。** 静态证书/长期 token 签发后没有复查机制，"撤销"依赖找到所有副本，这在多机多人的环境里几乎必然不彻底。
- **把授权对象从文件换成身份。** 权限跟随 IdP 里的组归属，加人减人就是改组成员关系，不需要重新分发 kubeconfig，也不需要重启任何组件。
- **客户端类型是唯一的实质分歧点。** public + PKCE 是 CLI 场景的正确选择；confidential client 在不可信终端上等价于把静态凭据撒给所有人。
- **两个容易踩的坑：** 忘了加 groups 映射器，会让 RBAC 绑定静默失效（token 里根本没有组）；忘了 `--oidc-ca-file`，会得到一个和登录流程无关的 TLS 错误。
- **审计是长期收益。** 共享凭据把审计日志压缩成同一个身份，OIDC 联邦才让每条记录指向具体的人——这也是自建集群从"能用"走向"可运营"的分水岭。
- 一句话：把证书换成身份，把"发文件"换成"改组"。
