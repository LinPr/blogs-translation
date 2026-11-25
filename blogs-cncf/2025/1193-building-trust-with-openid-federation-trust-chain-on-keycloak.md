# 用 OpenID Federation 信任链在 Keycloak 上建立信任

> 原文标题：Building trust with OpenID Federation trust chain on Keycloak
> 原文链接：https://www.cncf.io/blog/2025/04/25/building-trust-with-openid-federation-trust-chain-on-keycloak/
> 发布日期：2025-04-25

---

## 核心要点

- OpenID Federation 1.0 解决的是「两个此前毫无关系的实体如何建立信任」：Relying Party 不必事先在 OpenID Provider 注册，OP 顺着 Trust Chain 上溯校验后就接受它的 OIDC/OAuth 请求。
- 信任链由第三方机构构成：Trust Anchor 是链的起点，Intermediate Authority 由 Trust Anchor 授权，二者用带数字签名的 Subordinate Statement 为下级实体背书。
- 校验过程是逐跳的：OP 从 Relying Party 的 Entity Configuration 出发，沿着 `authority_hints` 一层层取 Entity Configuration 与 Subordinate Statement，直到某个实体的 Entity Configuration 不再包含 `authority_hints`（即 Trust Anchor）。
- 本文选的是 Explicit Client Registration（OIDC Dynamic Client Registration 的扩展），OP 因此能为 Relying Party 分配 Client ID，必要时还分配 Client Secret。
- 教程用两个 mock server（`ia.example.com:9090`、`ta.example.com:9091`）加一个本地 Keycloak（`localhost:8080`）跑通全流程，Keycloak 侧依赖社区提供的 OIDC Federation 插件。
- 这条路径对数字身份钱包特别有价值：Wallet 通常是移动原生应用，在 OIDC 里属于 public client，无法安全保存 client secret，而 federation 让每个实例用自己的密钥证明身份。

## 导读

这篇教程回答一个很具体的问题：Keycloak 作为 OpenID Provider，如何在不预先注册的前提下信任一个陌生的 Relying Party。答案是把信任的判断权交给一条由第三方机构签名的信任链——OP 只要认得链的起点（Trust Anchor），就能顺着 Subordinate Statement 一路验证到眼前的请求方。文章先讲清角色与校验流程，再给出可复现的 PoC：两个 mock server 模拟 Intermediate Authority 与 Trust Anchor，Keycloak 装上社区插件后通过 Explicit Client Registration 动态创建 client。读完之后你能看懂每一段 JWT payload 里哪些 claim 在起作用，以及这套机制为什么对数字身份钱包这类 public client 场景格外重要。

---

[OpenID Federation 1.0](https://openid.net/specs/openid-federation-1_0.html) 提供了一个框架，让两个没有直接关系的 Relying Party 与 OpenID Provider 之间也能建立信任，从而使 Relying Party 无需事先获得授权，就能向 OpenID Provider 发送 OIDC/OAuth 请求。

[一个主要用例](https://openid.net/specs/openid-federation-wallet-1_0.html) 是 W3C [Verifiable Credential（VC）Data Model](https://www.w3.org/TR/vc-overview/) 中 Issuer 与 Holder 之间的信任。作为一种实现数字身份钱包生态的路径，这个方向近来备受关注。（在这个语境下，人们用「Wallet」而不是「Holder」。）

OpenID Foundation 基于广泛使用的 OIDC/OAuth 提供了一系列规范，例如 [OpenID for Verifiable Credentials Issuance（OID4VCI）](https://openid.net/specs/openid-4-verifiable-credential-issuance-1_0.html)：其中作为 Issuer 的 OpenID Provider 把 Verifiable Credentials（VC，在 OAuth 术语里属于受保护资源）发放给作为 Holder（Wallet）的 Relying Party。

![角色与信息流：Issuer、Holder（Wallet）、Verifier 与信任框架之间的关系，构成 VC Data Model 的基础](https://www.cncf.io/wp-content/uploads/2025/04/Screenshot-2025-04-25-at-8.24.07%20AM.jpg)

但在数字身份钱包生态里，Holder（Wallet）通常以移动原生应用的形式提供，按 OIDC/OAuth 的分类属于「public」client。原因在于：它们通过各移动平台的应用商店分发，无法以安全的方式为自己的 client secret 保密。

因此官方推荐用 [Dynamic Client Registration](https://openid.net/specs/openid-connect-registration-1_0.html) 为每个实例单独下发 secret，以降低这一风险。

而 OpenID Federation 可以提供一种更安全的下发方式，让「向 Wallet 签发 VC」这件事更容易实现，在访问敏感数据的用例中尤其如此。

身份与访问管理开源项目 [Keycloak](https://www.keycloak.org/) 正在推进 OpenID Federation 的实现，也因此被视为数字身份钱包生态中的核心组件而备受关注。

本文将一步步说明如何用 OpenID Federation Trust Chain，借助 Keycloak 与第三方建立信任。

### OpenID Federation 信任框架概览

在 OIDC/OAuth 中，Relying Party 与 OpenID Provider 之间存在直接关系，也就是说 Relying Party 事先已在 OpenID Provider 注册。当 OpenID Provider 收到 Relying Party 的注册请求时，它必须先确认这个 Relying Party 足够可信。为此，OpenID Provider 通常提供管理控制台这类 GUI 工具，让管理员注册应用，或获取调用 client registration endpoint 所需的凭证。

OpenID Federation 则是一个在注册之前、甚至完全不注册的前提下，让 Relying Party 与 OpenID Provider 建立信任的框架。

它可以用下图来描述：

{{< figure src="/images/posts/cncf/1193-building-trust-with-openid-federation-trust-chain-on-keycloak/01-trust-chain.svg"
    caption="信任链的三层结构：Trust Anchor 签发下级的 Subordinate Statement，Intermediate Authority 再为 Relying Party 背书；校验时 OP 逆着这个方向逐跳取 Entity Configuration。" >}}

OpenID Provider A 与 Relying Party A-1/A-2 之间存在直接关系。而 Relying Party B 与 OpenID Provider A 之间没有直接关系。基于 OpenID Federation Trust Chain，OpenID Provider A 会信任 Relying Party B，因此 OpenID Provider A 接受 Relying Party B 发来的 OIDC/OAuth 请求，既不需要事先注册，也不需要共享注册用的凭证。

Relying Party B 由 Trust Chain 授权，而这条链由第三方机构构建：一个是 Trust Anchor，即信任链的起点；另一个是 Intermediate Authority，由 Trust Anchor 授权。

> 💡 **译注**：为什么这个模型能成立？传统注册制里，OP 的信任是「点对点」的——它在自己的数据库里存一条 Relying Party 的记录，信任范围就是这个数据库。OpenID Federation 把信任改成「可传递」的：OP 只维护一份 Trust Anchor 的配置，任何能沿 `authority_hints` 回溯到这个锚点、且每一跳签名都验得过的实体，就自动获得信任。代价是引入了一个新的信任中心（Trust Anchor），好处是新增 Relying Party 时 OP 侧零配置——这正是移动端 Wallet 场景需要的：几十万个钱包实例不可能逐个预注册。

本文用 Keycloak 作为 OpenID Provider，演示如何借助 OpenID Federation Trust Chain 动态注册一个 client。

关于 client 注册，OpenID Federation 定义了两种方式，我们选的是 [Explicit Client Registration](https://openid.net/specs/openid-federation-1_0.html#name-explicit-registration)，它适合实现在 OpenID Provider 既有的 [OpenID Connect Dynamic Client Registration 1.0](https://openid.net/specs/openid-connect-registration-1_0.html) endpoint 之上。这种方式让 OpenID Provider 能分配 Client ID、可能的 Client Secret，以及其他 metadata 参数。

Explicit Client Registration 的流程细节大致如下图所示：

![Explicit Client Registration 的时序：Relying Party 把 Entity Configuration 随注册请求发给 OpenID Provider；OP 依次向 Intermediate Authority、Trust Anchor 取 Entity Configuration 与 Subordinate Statement；校验通过后把 client 凭证返回给 Relying Party](https://www.cncf.io/wp-content/uploads/2025/04/Screenshot-2025-04-25-at-8.28.56%20AM.jpg)

这里，OpenID Provider 收到的 Dynamic Client Registration 请求里带着 Relying Party 的 Entity Configuration。这份配置包含 Relying Party 自身的信息，其中就包括那些可以授权它的机构的 endpoint。

接着，OpenID Provider 向其中一个机构（通常称为 Intermediate Authority）发请求，取回它的 Entity Configuration，以及关于其下级实体（此处即 Relying Party）的、带 Intermediate Authority 数字签名的 Subordinate Statement。

如果这份 Entity Configuration 里又包含可以授权 Intermediate Authority 的机构 endpoint，OpenID Provider 就会以几乎相同的方式，继续向其中一个机构请求 Entity Configuration 与 Subordinate Statement，直到拿到 Trust Anchor 的 Entity Configuration——而 Trust Anchor 的 Entity Configuration 中不再包含任何机构 endpoint。

在下面的教程中，我们演示如何搭建一个用于验证 OpenID Federation Trust Chain 的 PoC 环境。我们用 Keycloak 作为 OpenID Provider，通过 OpenID Federation 插件提供一个定制化的 dynamic client registration endpoint。它接受带 OpenID Federation Trust Chain 的请求，用 Intermediate Authority/Trust Anchor 完成校验，然后创建 client。

### 关于 PoC 环境

下表列出 PoC 环境各组件的系统配置。

| | Relying Party | OpenID Provider | Intermediate Authority | Trust Anchor |
|---|---|---|---|---|
| Application type | HTTP Client Application | Keycloak | Web Application | Web Application |
| Host name | rp.node.io | localhost | ia.example.com | ta.example.com |
| port | - | 8080 | 9090 | 9091 |

下面的清单是准备这些组件并执行 Explicit Client Registration 的步骤：

- 为 Trust Anchor 搭建一个 mock server
- 为 Intermediate Authority 搭建一个 mock server
- 把 Keycloak 配成 OpenID Provider
- 用 OpenID Federation Trust Chain 执行 Explicit Client Registration

从下一节开始，我们逐步说明每个步骤的细节。

### 为 Trust Anchor 搭建 mock server

首先，准备一个作为 Trust Anchor 的 mock server，它有两个 endpoint。

**1. Federation Entity Configuration endpoint**

对路径 `/.well-known/openid-configuration` 发起 HTTP GET 请求，形如：

```http
GET /.well-known/openid-configuration HTTP/1.1
Host: ta.example.com:9091
```

GET 返回一个 JWT，其 payload 大致如下（原文以截图给出，此处省略 `jwks` 中的密钥材料）：

```json
{
  "exp": 1730322632,
  "iat": 1729322632,
  "iss": "http://ta.example.com",
  "sub": "http://ta.example.com",
  "jwks": {
    "keys": [
      {
        "alg": "RS256",
        "e": "AQAB",
        "kid": "9b26df1-595d-48ef-9f56-a47716849255",
        "kty": "RSA",
        "use": "sig",
        "n": "……"
      }
    ]
  },
  "metadata": {
    "federation_entity": {
      "contacts": ["ops@ta.example.com"],
      "federation_api_endpoint": "http://ta.example.com:9091/oidc/fedapi",
      "homepage_uri": "https://www.ta.example.com"
    }
  }
}
```

这个 statement 描述的是 Trust Anchor 自身，所以 `iss` 与 `sub` 都是 Trust Anchor 本身。`metadata` 也是关于这个 Trust Anchor 的，其中最重要的 claim 是 `federation_api_endpoint`——它负责签发下一节要讲的 Subordinate Statement。

**2. Subordinate Statement Endpoint**

对路径 `/oidc/fedapi(*)` 发起 HTTP GET 请求，形如：

```http
GET /oidc/fedapi?sub=http%3A%2F%2Fia.example.com&iss=http%3A%2F%2Fta.example.com HTTP/1.1
Host: ta.example.com:9091
```

(*) Entity Configuration 中的 `federation_api_endpoint` 会告诉你这里该用哪条路径。

查询参数 `iss` 指定由谁签发所请求的 Subordinate Statement，这里就是 Trust Anchor，它同时为该 statement 签名。查询参数 `sub` 指定该 statement 的主体，这里就是 Intermediate Authority，它凭这个签名获得 Issuer 的授权。

GET 返回一个 JWT，其 payload 大致如下：

```json
{
  "iss": "http://ta.example.com",
  "sub": "http://ia.example.com",
  "jwks": {
    "keys": [
      {
        "alg": "RS256",
        "e": "AQAB",
        "kty": "RSA",
        "use": "sig",
        "kid": "78e94429-8454-4088-8f60-0210de4278d9",
        "n": "……"
      }
    ]
  },
  "metadata_policy": {
    "openid_provider": {
      "id_token_signing_alg_values_supported": {
        "subset_of": ["RS256", "ES256", "ES384", "ES512"]
      },
      "token_endpoint_auth_methods_supported": {
        "subset_of": ["client_secret_jwt", "private_key_jwt"]
      },
      "userinfo_signing_alg_values_supported": {
        "subset_of": ["ES256", "ES384", "ES512"]
      }
    }
  }
}
```

这个 statement 描述的是 `sub` 中的 Intermediate Authority，由 `iss` 中的 Trust Anchor 签名。statement 里的公钥属于 Intermediate Authority，由 Trust Anchor 的私钥签名——就像 X.509 证书那样。

这里提到的 Intermediate Authority 在下一步搭建。

### 为 Intermediate Authority 搭建 mock server

然后准备一个作为 Intermediate Authority 的 mock server，同样有两个 endpoint。

**1. Federation Entity Configuration endpoint**

对路径 `/.well-known/openid-configuration` 发起 HTTP GET 请求，形如：

```http
GET /.well-known/openid-configuration HTTP/1.1
Host: ia.example.com:9090
```

GET 返回一个 JWT，其 payload 大致如下：

```json
{
  "authority_hints": ["http://ta.example.com:9091"],
  "exp": 1730322632,
  "iat": 1729322632,
  "iss": "http://ia.example.com",
  "sub": "http://ia.example.com",
  "jwks": {
    "keys": [
      {
        "alg": "RS256",
        "e": "AQAB",
        "kid": "78e94429-8454-4088-8f60-0210de4278d9",
        "kty": "RSA",
        "use": "sig",
        "n": "……"
      }
    ]
  },
  "metadata": {
    "federation_entity": {
      "contacts": ["ops@ia.example.com"],
      "federation_api_endpoint": "http://ia.example.com:9090/oidc/fedapi",
      "homepage_uri": "https://www.ia.example.com"
    }
  }
}
```

这里 `authority_hints` 是一个列表，列出可以授权该 Intermediate Authority 的机构，其中应当包含上一步描述的 Trust Anchor。这个 statement 和 Trust Anchor 的那份一样，描述的是 Intermediate Authority 自身。

**2. Subordinate Statement Endpoint**

对路径 `/oidc/fedapi(*)` 发起 HTTP GET 请求，形如：

```http
GET /oidc/fedapi?sub=http%3A%2F%2Frp.node.io&iss=http%3A%2F%2Fia.example.com HTTP/1.1
Host: ia.example.com:9090
```

(*) Entity Configuration 中的 `federation_api_endpoint` 会告诉你这里该用哪条路径。

查询参数 `iss` 指定由谁签发所请求的 Subordinate Statement，这里就是 Intermediate Authority，它同时为该 statement 签名。查询参数 `sub` 指定该 statement 的主体，这里就是 Relying Party，它凭这个签名获得 Issuer 的授权。

GET 返回一个 JWT，其 payload 大致如下：

```json
{
  "iss": "http://ia.example.com",
  "sub": "http://rp.node.io",
  "jwks": {
    "keys": [
      {
        "alg": "RS256",
        "e": "AQAB",
        "kty": "RSA",
        "use": "sig",
        "kid": "47145cad-4d1a-4494-9f17-8de6af81a966",
        "n": "……"
      }
    ]
  },
  "metadata_policy": {
    "openid_provider": {
      "contacts": {
        "add": ["ops@rp.node.io"]
      },
      "organization_name": {
        "value": "University of Umeå"
      },
      "subject_types_supported": {
        "value": ["pairwise"]
      },
      "token_endpoint_auth_methods_supported": {
        "default": ["private_key_jwt"],
        "subset_of": ["private_key_jwt", "client_secret_jwt"],
        "superset_of": ["private_key_jwt"]
      }
    }
  }
}
```

这个 statement 描述的是 `sub` 中的 Relying Party，由 `iss` 中的 Intermediate Authority 签名。statement 里的公钥属于 Relying Party，由 Intermediate Authority 的私钥签名——同样类似 X.509 证书。

### 把 Keycloak 配成 OpenID Provider

最后准备作为 OpenID Provider 的 Keycloak。

首先安装 Keycloak：下载并解压。

```bash
wget https://github.com/keycloak/keycloak/releases/download/25.0.5/keycloak-25.0.5.tar.gz
tar zxf keycloak-25.0.5.tar.gz
```

接下来安装 Keycloak OpenID Federation 插件。用下面的命令构建出 jar 文件后，把它复制到 Keycloak 的 providers 目录。

```bash
git clone -b update/keycloak-25.0.x https://github.com/thomasdarimont/keycloak-oidc-federation.git
cd keycloak-oidc-federation
mvn clean package
```

然后启动 Keycloak：

```bash
/kc.sh start-dev
```

访问 Keycloak 主机的 8080 端口，用管理员用户名/密码登录管理控制台。

![Keycloak 的 master realm 页面，登录后从这里进入管理控制台](https://www.cncf.io/wp-content/uploads/2025/04/Screenshot-2025-04-25-at-8.52.27%20AM.jpg)

创建一个名为 `fed01` 的 realm。

![在 Keycloak 中创建 realm `fed01`（Realm settings 页面）](https://www.cncf.io/wp-content/uploads/2025/04/Screenshot-2025-04-25-at-8.53.16%20AM.jpg)

为这个新 realm 注册一个 trust anchor：

```http
POST /realms/fed01/oidc-federation/configuration HTTP/1.1
Host: localhost:8080
Content-Type: application/json

{"authorityHints":["http://ia.example.com:9090"],"expirationTime":3600,"trustAnchor":["http://ta.example.com"]}
```

### 用 OpenID Federation 信任链执行 explicit client registration

现在 Keycloak 已经准备好接受 Explicit Client Registration 了。

接下来，为 Explicit Client Registration 请求准备一个 JWT，其 payload 大致如下：

```json
{
  "exp": 1730322632,
  "iat": 1729322632,
  "jwks": {
    "keys": [
      {
        "kid": "47145cad-4d1a-4494-9f17-8de6af81a966",
        "n": "……",
        "kty": "RSA",
        "alg": "RS256",
        "use": "sig",
        "e": "AQAB"
      }
    ]
  },
  "aud": "http://localhost:8080/realms/fed01",
  "iss": "http://rp.node.io",
  "sub": "http://rp.node.io",
  "authority_hints": ["http://ia.example.com:9090"],
  "metadata": {
    "openid_relying_party": {
      "application_type": "web",
      "contacts": ["ops@rp.node.io"],
      "grant_types": ["authorization_code"],
      "jwks_uri": "https://rp.node.io/jwks.jose",
      "redirect_uris": ["https://rp.node.io/openid/callback"],
      "subject_type": "public"
    }
  }
}
```

这个 statement 描述的是 Relying Party，所以 `iss` 与 `sub` 都是 Relying Party 自己。而 `aud` 是接收这次注册请求的 OpenID Provider。`metadata` 描述这个 Relying Party，包含 `jwks_uri`、`redirect_uris` 等 OIDC/OAuth 相关项。最重要的是 `authority_hints`——它是一个可以授权该 Relying Party 的机构列表，通常是 Intermediate Authority 列表。

然后带着上面的 JWT 发送 HTTP POST 请求：

```http
POST /realms/fed01/oidc-federation/op/fedreg HTTP/1.1
Host: localhost:8080
```

最后，在管理控制台确认新 client 已被创建，如下所示：

![在 Keycloak 管理控制台的 clients 页面可以看到刚刚通过 Explicit Client Registration 创建的 client](https://www.cncf.io/wp-content/uploads/2025/04/Screenshot-2025-04-25-at-8.57.53%20AM.jpg)

![展开该 client 的详情，可以核对它的 redirect URI 等注册信息](https://www.cncf.io/wp-content/uploads/2025/04/Screenshot-2025-04-25-at-8.58.29%20AM.jpg)

结果就是，你在这里看到了刚刚通过 Explicit Client Registration 创建的 client。

### 结论

本文说明了如何用 OpenID Federation Trust Chain，在第三方 Relying Party 与作为 OpenID Provider 的 Keycloak 之间建立信任。

目前在 Keycloak 社区中，[OAuth-SIG](https://github.com/keycloak/kc-sig-fapi)（一个主要致力于为 Keycloak 提供 OIDC/OAuth 及其相关安全特性支持的小组）正在讨论如何增强 Keycloak 以构建数字身份钱包生态。我们认为 OpenID Federation 在其中起关键作用，并正在牵头把 OpenID Federation 功能引入 Keycloak。

---

## 总结

- **信任链的本质是「把信任委托给一个你能认得的起点」**。OP 不需要认识每一个 Relying Party，只需要配置自己认可的 Trust Anchor；中间隔了几层 Intermediate Authority 都不影响，因为每一跳都有签名可验。
- **校验方向与授权方向相反**。授权是自上而下（Trust Anchor 授权 Intermediate Authority，后者再授权 Relying Party），而校验是自下而上：OP 从请求方带来的 Entity Configuration 出发，顺着 `authority_hints` 逐跳往上取配置与 statement，直到 `authority_hints` 消失的那一层。
- **`authority_hints` 与 `federation_api_endpoint` 是两个关键 claim**：前者告诉校验方「下一步该问谁」，后者告诉校验方「该去哪个路径要 statement」。缺任何一个，链就断了。
- **这套机制对 Wallet 这类 public client 特别合适**。移动应用无法安全保存 client secret，而 federation 让每个实例用自己生成的密钥对证明身份，再由信任链背书，比共享 secret 或静态注册更可控。
- **实践提醒**：文中 PoC 用的是社区插件与 Keycloak 25.0.5，且两个 mock server 是自建的；生产落地前要确认插件版本与你的 Keycloak 版本匹配，并且想清楚 Trust Anchor 由谁运营——它一旦失守，整条链上的信任都失效。
- **注意文中路径写法**：正文文字写的是 `/.well-known/openid-configuration`，但示例截图里用的是 `/.well-known/openid-federation`。后者才是 OpenID Federation 规范定义的 Entity Configuration 路径（`openid-configuration` 是 OIDC Discovery 的路径），照着实现时以截图与规范为准。
