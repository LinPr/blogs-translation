# 用 Keycloak 签发可验证凭证

> 原文标题：Issuing a verifiable credential with Keycloak
> 原文链接：https://www.cncf.io/blog/2024/03/15/issuing-a-verifiable-credential-with-keycloak/
> 发布日期：2024-03-15
> 原文作者：Yoshiyuki Tabata

---

## 核心要点

- OID4VCI 是 OIDC 面向「凭证签发」的扩展，它复用 OAuth 2.0 的授权码流程：授权端点拿 code，令牌端点换 access_token，再拿 access_token 去凭证端点换 VC。
- 本文用 **Keycloak 21.1.2 + walt.id SSI Kit + Hitachi keycloak-vc-issuer 插件**搭出一套能跑通的最小 Issuer，全程用 curl 与浏览器完成。
- 授权请求里声明「要哪种凭证、什么格式」有两条路：`authorization_details`（RFC 9396）或 `scope` 参数，本文选了后者（`format_jwt_vc_json` + `types_basic4information`）。
- 签发结果是签名为 `jwt_vc_json` 格式的 JWT，`iss` 为 Issuer DID（`did:key:xxxx`），声明体里放的是用户在 Keycloak 里的属性（givenName / gender / birthDate / address 等）。
- Keycloak 社区当时尚未原生支持 OID4VCI，需要靠外部插件把凭证的签发与签名委托给 walt.id；OAuth-SIG 正在推进「只用 Keycloak」的实现路线。

## 导读

Web 3.0 常被描述成一份「身份主权移交」的承诺：不再由大平台保管你的身份信息，改由你自己持有并按需出示——这就是 SSI（Self-Sovereign Identity）。要把这个抽象的承诺落成能跑的代码，中间缺的其实是「凭证怎么发到你手上」这一步，而 OID4VCI 正试图用现有的 OAuth 2.0 / OIDC 部署来补齐它。本文作者把这套流程拆成了可以照着敲的步骤：装 walt.id、装 Keycloak 插件、建 realm 与用户、注册客户端，最后四步 curl 走完授权码流程，拿到一份签好的 JWT 凭证。读完你能得到的不只是「SSI 是什么」，而是一条能亲手跑通的最小链路，以及它当时还卡在哪儿。

---

Web 3.0 的时代正在到来，随之而来的可能是数字身份管理方式的变化。过去是大型平台方保管 ID 信息，再把它提供给各个服务；从今往后，用户自己管理这些信息，想提供什么、提供给谁、什么时候提供，都由自己决定。这就是「自主主权身份（Self-Sovereign Identity，SSI）」。

目前 SSI 有各种标准规范。其中，[*OpenID Connect for Verifiable Credentials Issuance（OID4VCI）*](https://openid.net/specs/openid-4-verifiable-credential-issuance-1_0.html) 最近颇受关注——它是对 OpenID Connect（OIDC）的扩展，用于处理可验证凭证（Verifiable Credential，VC，即 SSI 中流转的凭证）。它之所以受关注，是因为从既有的 OAuth 2.0 / OIDC 部署迁移过来的门槛很低。

身份与访问管理领域的开源项目 [*Keycloak*](https://www.keycloak.org/) 正在推进 OID4VCI 的实现，也因此被视为 SSI 中的核心组件——它属于 CNCF 家族，不隶属于任何特定平台方。

本文一步步演示如何用 Keycloak 签发一份 VC。

## 凭证签发流程概览

描述 SSI 时常常用下面这类图：三个重要角色分别是签发 VC 的「Issuer」、管理已签发 VC 并以自主主权方式将其作为 VP（Verifiable Presentation）出示的「Holder」，以及校验 VP 的「Verifier」。

{{< figure src="/images/posts/cncf/760-issuing-a-verifiable-credential-with-keycloak/01-ssi-roles.svg"
    caption="SSI 的三个角色：Issuer 签发 VC 交给 Holder，Holder 自主决定何时向 Verifier 出示 VP，Verifier 只负责校验签名与声明（角色划分出自 W3C Verifiable Credentials Data Model v2.0）。" >}}

这里我们把 Keycloak 当作 Issuer，聚焦在「怎么签发一份凭证」上。

OID4VCI 定义了两种凭证签发流程，这里采用 OAuth 2.0 / OIDC 部署中常用的 [*Authorization Code Flow*](https://openid.net/specs/openid-4-verifiable-credential-issuance-1_0.html#name-authorization-code-flow)。

与 [*RFC6749*](https://www.rfc-editor.org/info/rfc6749) 定义的授权码流程类似：先与授权端点、令牌端点交互，再用从令牌端点拿到的 access token 去凭证端点取 VC。

{{< figure src="/images/posts/cncf/760-issuing-a-verifiable-credential-with-keycloak/02-oid4vci-flow.svg"
    caption="OID4VCI 授权码流程：授权请求里用 scope 声明想要的凭证格式与类型，拿到 code 换 access_token，最后带 format 与 types 去凭证端点换 VC。" >}}

在下面的教程里，我们把 Keycloak 和 walt.id server 组合起来充当 Issuer，用的是以开源方式发布的 [*walt.id 的 SSI Kit*](https://github.com/walt-id/waltid-ssikit)。至于 Holder，我们按情况用 bash 或浏览器，只为确认 Issuer 确实能签发出一份 VC。

## 搭建教程环境

首先安装 walt.id server。克隆 GitHub 仓库：

```
git clone https://github.com/walt-id/waltid-ssikit.git
```

构建项目之后，为 walt.id server 创建一个 DID，供它与 Keycloak 协作时使用。

```
cd waltid-ssikit  
./ssikit.sh build  
./ssikit.sh did create
```

记下这里创建的 DID，后面为 walt.id server 创建 Keycloak 客户端时要用到。

接着导入一份 VC 模板。

```
./ssikit.sh vc templates import - name Basic4Information basic4information.json
```

这里用到的 VC 模板 `basic4information.json` 长这样。

```
{
  "type": [
    "Basic4Information",
    "VerifiableCredential"
  ],
  "@context": [
    "https://www.w3.org/2018/credentials/v1",
    {
      "Basic4Information": "https://example.org/basic4info/v1",
      "givenName": "https://schema.org/givenName",
      "familyName": "https://schema.org/familyName",
      "gender": "https://schema.org/gender",
      "address": "https://schema.org/address",
      "birthDate": "https://schema.org/birthdate"
    }
  ],
  "id": "https://issuer.oidp.uscis.gov/credentials/83627465",
  "issuer": "did:example:489398593",
  "issuanceDate": "2019–12–03T12:19:52Z",
  "expirationDate": "2029–12–03T12:19:52Z",
  "credentialSubject": {
    "id": "did:example:b34ca6cd37bbf23",
    "givenName": "TARO",
    "familyName": "YAMADA",
    "gender": "Male",
    "birthDate": "1980–01–01",
    "address": "Minato-ku Tokyo"
  }
}
```

随后启动 walt.id server。

```
./ssikit.sh serve
```

接下来安装 Keycloak。

```
Download and unzip the Keycloak.wget https://github.com/keycloak/keycloak/releases/download/21.1.2/keycloak-21.1.2.tar.gz  
tar zxvf keycloak-21.1.2.tar.gz
```

安装 Keycloak VC-Issuer 插件，让 Keycloak 能与 walt.id server 配合。把下面命令在 `target` 目录里生成的 jar 文件复制到 Keycloak 的 `providers` 目录下。

```
git clone -b authz-code-flow https://github.com/Hitachi/keycloak-vc-issuer.git  
cd keycloak-vc-issuer  
mvn clean package
```

设置若干环境变量后启动 Keycloak。

```
export VCISSUER_WALTID_ADDRESS=http://localhost  
export VCISSUER_WALTID_CORE_PORT=7000  
export VCISSUER_WALTID_SIGNATORY_PORT=7001  
export KEYCLOAK_ADMIN=admin  
export KEYCLOAK_ADMIN_PASSWORD=admin  
./kc.sh start-dev
```

Keycloak 启动时会把一个 Issuer DID 输出到服务端日志里，记得记下来。

访问 Keycloak 主机的 8080 端口，用管理员用户名/密码（admin/admin）登录管理控制台。

创建一个名为 `vc-issuer` 的 realm。

再创建一个用户。

- Username：test-user
- First name：Hanako
- Last name：Watanabe

为该用户设置属性。

- gender：Female
- birthDate：1989–03–17
- address：Yokohama

为该用户设置密码。

给用户分配 **create-client** 角色。这个角色只用于为 walt.id server 创建客户端。

用 curl 命令为 walt.id server 创建客户端。

```
token=$(curl http://localhost:8080/realms/vc-issuer/protocol/openid-connect/token -d "client_id=admin-cli&username=test-user&password=$password&grant_type=password" | jq -r '.access_token')
curl http://localhost:8080/realms/vc-issuer/clients-registrations/SIOP-2 -H "Content-Type:application/json" -H "Authorization: Bearer $token" -d @- <<EOS
{
  "name": "siop-client",
  "clientDid": "$client_did",
  "supportedVCTypes": [
    {
      "type": "Basic4Information",
      "format": "jwt_vc_json"
    }
  ],
  "description": "Client to receive Verifiable Credentials.",
  "expiryInMin": 3600,
  "additionalClaims": {
    "Basic4Information_claims": "givenName,familyName,gender,birthDate,address"
  }
}
EOS
```

把该用户的密码填到 **$password**，把 walt.id server 的客户端 DID 填到 **$client_did**。

创建名为 `format_jwt_vc_json` 和 `types_basic4information` 的两个客户端 scope。

- Name：format_jwt_vc_json
- Type：Optional
- Protocol：OpenID Connect
- Name：types_basic4information
- Type：Optional
- Protocol：OpenID Connect

为 Holder 创建一个客户端 `sample-wallet`。

- Client ID：sample-wallet
- Valid redirect URIs：<https://localhost/cb>
- Client authentication：On
- Authentication flow：Standard flow
- Client Authenticator：ClientId and Secret
- Client Secret：`<自动生成>`

## 签发一份 VC

让我们沿授权码流程签发一份 VC。

第一步，用 curl 命令请求凭证签发方元数据（credential issuer metadata）。

```
curl http://$keycloak_host:8080/realms/vc-issuer/verifiable-credential/$issuer_did/.well-known/openid-configuration
```

把 Keycloak 的主机名填到 **$keycloak_host**，把 Issuer DID 填到 **$issuer_did**。

你会拿到这样的凭证签发方元数据。

```
{
  "issuer": "http://sample.keycloak.server:8080/realms/vc-issuer",
  "authorization_endpoint": "http://sample.keycloak.server:8080/realms/vc-issuer/protocol/openid-connect/auth",
  "token_endpoint": "http://sample.keycloak.server:8080/realms/vc-issuer/verifiable-credential/did:key:xxxx/token",
  ...
  "credential_endpoint": "http://sample.keycloak.server:8080/realms/vc-issuer/verifiable-credential/did:key:xxxx/credential",
  "credential_issuer": {
    "display": [
      {
        "name": "Keycloak-Credentials Issuer - did:key:xxxx",
        "locale": "en_US"
      }
    ]
  },
  "credentials_supported": {
    "VerifiableCredential": {
      "formats": {
        "ldp_vc": {
          "types": []
        },
        "jwt_vc_json": {
          "types": [
            "Basic4Information"
          ]
        }
      },
      "display": [
        {
          "name": "Verifiable Credential"
        }
      ]
    }
  }
}
```

从这里就能看出后续步骤该调哪些端点。

第二步，用浏览器发起授权请求。

```
http://$keycloak_host:8080/realms/vc-issuer/protocol/openid-connect/auth?client_id=sample-wallet&redirect_uri=https://localhost/cb&state=abc&response_type=code&scope=openid format_jwt_vc_json types_basic4information&nonce=xyz
```

在授权请求里指明「要哪种凭证类型、哪种凭证格式」，有两种方式：一是用 [*OAuth 2.0 Rich Authorization Requests*](https://www.rfc-editor.org/info/rfc9396) 定义的 **authorization_details** 参数，二是用 **scope** 参数。这里用的是后者。

用浏览器访问上面的 URL 后会显示登录界面。

登录成功后，就能从授权响应里拿到授权码（authorization code）。

第三步，用 curl 命令发起令牌请求。

```
curl http://$keycloak_host:8080/realms/vc-issuer/verifiable-credential/$issuer_did/token -H "Authorization: Basic $client_credential" -d "grant_type=authorization_code&code=$code&redirect_uri=https://localhost/cb"
```

把「client ID 与 client secret 用单个冒号（`:`）拼接后再 base64 编码」的字符串填到 **$client_credential**，把授权响应里拿到的授权码填到 **$code**。

你会拿到这样的令牌响应。

```
{
  "access_token": "eyJhbG…",
  "token_type": "bearer",
  "expires_in": 300
}
```

最后，用 curl 命令发起凭证请求。

```
curl http://$keycloak_host:8080/realms/vc-issuer/verifiable-credential/$issuer_did/credential -H "Authorization: Bearer $token" -H "Content-Type: application/json" -d '{"format": "jwt_vc_json", "types": ["VerifiableCredential", "Basic4Information"]}'
```

把令牌响应里拿到的 access token 填到 **$token**。

你会拿到这样的凭证响应。

```
{
  "format": "jwt_vc_json",
  "credential": "eyJra…"
}
```

```
{
  "sub": "75f81424–1b65–4fb0-a011–09c3da814831",
  "nbf": 1708083637,
  "iss": "did:key:xxxx",
  "iat": 1708083637,
  "vc": {
    "type": [
      "Basic4Information",
      "VerifiableCredential"
    ],
    "@context": [
      "https://www.w3.org/2018/credentials/v1",
      {
        "Basic4Information": "https://example.org/basic4info/v1",
        "givenName": "https://schema.org/givenName",
        "familyName": "https://schema.org/familyName",
        "gender": "https://schema.org/gender",
        "address": "https://schema.org/address",
        "birthDate": "https://schema.org/birthdate"
      }
    ],
    "id": "urn:uuid:ce7601a3–2079–4283-b519–5e9420ed3cbe",
    "issuer": "did:key:xxxx",
    "issuanceDate": "2024–02–16T11:40:37Z",
    "issued": "2024–02–16T11:40:37Z",
    "validFrom": "2024–02–16T11:40:37Z",
    "expirationDate": "2029–12–03T12:19:52Z",
    "credentialSubject": {
      "id": "75f81424–1b65–4fb0-a011–09c3da814831",
      "givenName": "Hanako",
      "familyName": "Watanabe",
      "gender": "Female",
      "birthDate": "1989–03–17",
      "address": "Yokohama"
    }
  },
  "jti": "urn:uuid:ce7601a3–2079–4283-b519–5e9420ed3cbe"
}
```

> 💡 **译注**：这里出现的 `format` 与 `types` 两个字段，是 OID4VCI 相比 OIDC 多出来的「凭证协商」语义。OIDC 只回答「你是谁」，返回一个 ID Token 就结束；而要发一份 VC，签发方必须知道两件事——**用什么格式编码**（`jwt_vc_json` 还是 `ldp_vc`，前者是 JWT 包装的 JSON，后者是 JSON-LD 加链接数据证明）和**要哪些声明**（由 `types` 里的类型名间接决定）。这也解释了为什么元数据里 `ldp_vc` 的 `types` 是空数组：这套插件只实现了 JWT 格式，所以 scopes 才要拆成 `format_*` 与 `types_*` 两组，本质上是在用 scope 字符串模拟结构化参数。

## 结论

本文讲解了如何用 Keycloak 和 walt.id server 签发一份 VC。不过在当时的 Keycloak 社区里，[*OAuth-SIG*](https://github.com/keycloak/kc-sig-fapi)（一个主要职责是为 Keycloak 提供 OAuth/OIDC 及其相关安全特性支持的工作组）正在讨论如何只靠 Keycloak 就完成 VC 的签发，我们也在按顺序推进实现。

Keycloak 实现 OID4VC 的当前进展（出自 OAuth-SIG 第 8 次会议（2024 年 2 月 7 日）议程）

如果你想进一步了解 Keycloak 这方面的动向，欢迎参加 Keycloak 维护者 Norimatsu 在 KubeCon + CloudNativeCon Europe 2024 上的演讲 [*The Leading Edge of AuthN and AuthZ by Keycloak*](https://sched.co/1YhiQ)，他会在那里略微展开介绍这项工作。

---

## 总结

- **OID4VCI 是 OIDC 的增量，不是新协议**。授权码流程、令牌端点、client authentication 全部沿用 OAuth 2.0 既有机制，只在最后多一个「凭证端点」，用 `format` + `types` 换取 VC——这正是它比其它 SSI 规范更容易被现有部署接受的原因。
- **Issuer 的拆分方式决定了改造成本**。本文的 Keycloak 只负责身份认证与授权，凭证的组装与密码学签名被委托给 walt.id server；好处是不用碰 Keycloak 核心，代价是多一个进程、多一份 DID 要维护。
- **scope 是当时的权宜之计**。用 `format_jwt_vc_json`、`types_basic4information` 这样的 scope 字符串表达「要什么凭证」，可读性差且无法表达参数；RFC 9396 的 `authorization_details` 才是规范推荐的结构化方式。
- **DID 是这套流程的信任锚**。Issuer DID 出现三处：Keycloak 日志、walt.id 客户端注册的 `clientDid`、凭证的 `iss` 字段；三者对不上，Verifier 就无法建立信任链。
- **当时的实现仍是半成品**。`ldp_vc` 格式未实现、签发依赖外部插件、OID4VC 原生支持还在 OAuth-SIG 议程上——按这篇教程跑通很容易，但把它当作生产方案还早。
