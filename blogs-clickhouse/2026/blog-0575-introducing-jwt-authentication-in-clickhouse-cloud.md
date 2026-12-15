# 正式发布 ClickHouse Cloud 的 JWT 认证

> 原文标题：Introducing JWT authentication in ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/introducing-jwt-authentication-in-clickhouse-cloud
> 发布日期：2026-10-08
> 原文作者：ClickHouse team

---

## 核心要点

- ClickHouse Cloud 服务（**26.4 及以上**）支持用 OpenID Connect 身份提供方签发的短期 JWT 替代数据库密码，已在 Okta 与 Microsoft Entra 上验证。
- 身份与角色留在身份提供方一侧，ClickHouse 只校验签名与 claim，然后**在内存中创建临时用户**，令牌过期访问即失效。
- 不再需要为每个人或每个工作负载 `CREATE USER`：`CREATE USER ... IDENTIFIED WITH jwt` 会**故意报错**，`ALTER USER` / `DROP USER` 不适用，JWT 用户也不进备份。
- 临时用户有**两个名字**：可见的用户名随令牌里的角色变化而变化，底层的 UUID 由 `iss`/`sub`/`aud` 算出并保持稳定，settings profile、quota、row policy 挂在这个 UUID 上。
- 签名算法：JWKS 接受 RSA（`RS256`）；从 **26.8** 起也支持 P-256/P-384/P-521 的 EC 密钥（`ES256`/`ES384`/`ES512`），JWKS URL 必须是公网 HTTPS 端点。
- 自定义身份提供方仅限 **Enterprise** 计划；内置的 Cloud 认证器（SQL Console、`clickhouse-client --login`）所有计划可用。

## 导读

长期数据库凭据难治理：每个人、每条管道、每个应用都要一个必须存储、轮换、吊销的口令或证书。JWT 认证把这件事翻转过来——由身份提供方签发一个短期的、签过名的身份声明，ClickHouse 只在声明有效期内信任它。这篇文章讲清了令牌如何被校验、临时用户如何建立与销毁、角色与配额这些「用户附属物」在用户本身会消失时如何存活，以及各家客户端该怎么接入。

---

> TL;DR
> 用身份提供方签发的短期令牌连接 ClickHouse Cloud，而不是数据库密码。

长期数据库凭据很难治理。每个人、每条管道、每个应用都需要一个口令或证书，并且必须随着访问权限的变化去存储、轮换、吊销。

面向 ClickHouse Cloud 服务的 JWT 认证（26.4 或更高版本）用来自现有 OpenID Connect 提供方的短期 JWT 令牌取代了这套流程，包括 Okta 与 Microsoft Entra。身份与角色仍然留在提供方，ClickHouse Cloud 接受令牌，而不再需要单独的数据库密码。令牌过期时，它提供的访问权限也随之过期。

这减少了安全与平台团队必须管理的凭据数量，也免去了为每个人或每个工作负载预置一个持久数据库用户的需要。它是我们在 ClickHouse Cloud 上更广泛的安全与治理工作的一部分。

## 工作原理

当客户端出示一个 JWT 令牌时，ClickHouse 会针对已配置的提供方校验其签名与必需的 claim，然后创建一个临时用户，并在服务的权限上限内应用令牌中的角色与授权。

一个令牌携带标准 JWT claim，外加 ClickHouse 可选的角色与授权 claim：

- `iss`，谁签发了令牌
- `aud`，令牌是给哪个服务的
- `sub`，用户是谁
- `iat` 与 `exp`，令牌的签发时间与过期时间
- `clickhouse:roles`，可选，要激活的既有角色名列表

如果你的身份提供方用别的 claim 名来承载角色（例如 `groups`），你可以指定让 ClickHouse 读哪一个。

```json
{
  "iss": "https://your-tenant.okta.com",
  "sub": "jane.doe",
  "aud": "my-clickhouse-service",
  "exp": 1719504000,
  "iat": 1719500400,
  "clickhouse:roles": ["analyst", "reader"]
}
```

当有效令牌到达时，ClickHouse 在内存中创建一个临时用户，赋予令牌所请求的访问权限，然后执行查询。用户名遵循固定模式，其中哈希覆盖签发者、主体、受众以及角色 claim：

```text
JWT::<subject>::<claims_hash>
```

同一个人若持有两个角色不同的令牌，就会产生两个不同的用户，因此在 `system.users` 里你可以把这两个会话区分开，尽管它们属于同一个身份。在多副本服务中，令牌会随转发的查询一起传递，每个节点独立完成校验。

{{< figure src="/images/posts/clickhouse/blog-0575-introducing-jwt-authentication-in-clickhouse-cloud/01-flow.svg" caption="JWT 登录链路：身份提供方签发带角色 claim 的短期令牌，客户端出示给 ClickHouse，服务校验 JWKS 签名后在内存建临时用户并执行查询，令牌过期后后台任务回收该用户。" >}}

## 不再需要预置用户

临时用户改变了「管理用户」在数据库侧的含义。使用密码或证书用户时，每来一位新同事，都要有人执行 `CREATE USER` 和一组 `GRANT` 语句，保持它与身份提供方同步，并在其离职时记得 `DROP USER`。多数团队最终会把它脚本化，而脚本会逐渐漂移。

使用 JWT 认证时，没有任何东西需要脚本化。第一次出示有效令牌时内存中会出现一个用户，它携带该令牌中的角色，并在令牌的 `exp` 过去后由后台任务移除。用户本身从不写入磁盘。没有 `CREATE USER` 这一步，而且 `CREATE USER ... IDENTIFIED WITH jwt` 会故意抛出异常，因为令牌的生命周期就是用户的生命周期。`ALTER USER` 与 `DROP USER` 同样不适用，JWT 用户也不包含在备份中，因为没有东西可恢复。

> 💡 **译注**：为什么 `CREATE USER ... IDENTIFIED WITH jwt` 要故意报错，而不是悄悄创建一个用户？因为一旦允许持久用户持有 JWT 认证方式，就会出现「用户活得比令牌久」的状态，而 JWT 的全部价值恰恰在于「没有令牌就没有访问权」。故意失败是一种设计护栏：它强迫你把授权来源留在身份提供方，避免有人用 `CREATE USER` 绕开这条不变量，让本该消失的访问权限在数据库里留下一个永久入口。

你在 ClickHouse 里管理的是角色。把 `analyst`、`pipeline_writer` 或团队需要的任何角色创建一次，然后让身份提供方通过把角色名放进令牌来决定谁获得它们。入职是提供方里的一次组分配，离职是把它移除。而 `system.users` 显示的是当前活跃的用户，而不是所有曾经被授予过访问权限的人。

## 带上你自己的身份提供方

如果你的身份提供方支持 OpenID Connect，那么它已经具备 ClickHouse 所要求的一切。OIDC 提供方会在其 discovery 文档中发布 issuer 与 `jwks_uri`，并签发已经携带 `iss`、`aud`、`sub`、`exp` 与 `iat` 的令牌。这些正是 ClickHouse 要校验的值。我们已在 Okta 与 Microsoft Entra 上验证过配置，任何遵循标准的提供方都以同样方式工作。对于自定义提供方，ClickHouse 自身不运行登录流程：你的提供方签发令牌，你的客户端出示令牌，ClickHouse 校验令牌。

在 Enterprise 计划上，服务运行 26.4 或更高版本时，在 Cloud console 中打开你的服务，进入 Settings → Security → JWT authentication。每个提供方需要一个名字、你的提供方放进令牌的 issuer 与 audience 值，以及它发布 JSON Web Key Set（JWKS）的 HTTPS URL。如果你的提供方把组成员关系放在 `clickhouse:roles` 之外的 claim 里（例如 `groups` claim），就把 Roles claim 字段设为那个名字。这些值必须匹配服务上已存在的角色名。ClickHouse 会在你保存时抓取 JWKS URL，因此拼写错误会在配置阶段失败，而不是等到某个人第一次登录时才发现。

JWKS 提供方接受 RSA 密钥（`RS256`）。从 26.8 版本起，P-256、P-384、P-521 曲线上的 EC 密钥（`ES256`、`ES384`、`ES512`）同样可用。JWKS URL 必须是公网 HTTPS 端点。

## 连接

客户端可以持有两种令牌之一，它们值得区分开：由你自己的身份提供方签发的令牌，或由 ClickHouse Cloud 为你的 Cloud 账号签发的令牌。

### 来自你身份提供方的令牌

使用自定义提供方时，你的身份提供方签发令牌，ClickHouse 驱动出示它。获取令牌最简单的方式是用你已经为该提供方使用的 OAuth 客户端库。对于服务或管道，这通常意味着通过提供方 SDK 的 client credentials 流程；对于个人，则意味着提供方所能提供的任意登录流程。一旦你拿到令牌字符串，官方客户端就用它替代用户名和密码。

```typescript
// clickhouse-js
import { createClient } from '@clickhouse/client'

const client = createClient({
  url: 'https://your-instance.clickhouse.cloud:8443',
  access_token: token,
})
```

```python
# clickhouse-connect
import clickhouse_connect

client = clickhouse_connect.get_client(
    host='your-instance.clickhouse.cloud',
    port=443,
    secure=True,
    access_token=token,
)
```

令牌会过期，所以多数客户端也允许你插入自己的刷新逻辑。`clickhouse-connect` 接受一个 `token_provider` 可调用对象，它在首次取令牌时被调用，之后每当服务器拒绝一个过期令牌时再次被调用。Go 客户端在其 options 中接受 `GetJWT` 回调。Java 客户端在 builder 上有 `useBearerTokenAuth`，并用 `updateBearerToken` 在活跃客户端上换令牌。对于临时查询，`clickhouse-client` 与纯 HTTP 也可以：

```bash
clickhouse-client --host your-instance.clickhouse.cloud --secure --jwt "$TOKEN"

curl -H "Authorization: Bearer $TOKEN" \
    'https://your-instance.clickhouse.cloud:8443/?query=SELECT+currentUser()'
```

在所有客户端中，令牌都是替代用户名与密码，而不是追加。同时传入两者会报错。

### 来自 ClickHouse Cloud 的令牌

每个 Cloud 服务也有一个内置认证器，其令牌由 ClickHouse Cloud 为你的 Cloud 账号签发。你永远不需要自己处理这些令牌。SQL Console 会自动使用它们；`clickhouse-client --login` 则针对你的 Cloud 登录运行 OAuth2 设备码流程，把结果换成 ClickHouse 令牌，在后台刷新，并在新令牌到达时重新连接。

```bash
clickhouse-client --host your-instance.clickhouse.cloud --login
```

## 会来会走的用户上的配额与行策略

如果一个 JWT 用户只在其令牌有效期内存在，那么 ClickHouse 通常挂在用户上的那些东西会怎样？常规用户锚定着大量配置。一个 settings profile 限制某位分析师的查询能用多少内存；一个 quota 限制某块看板每小时能跑多少查询；一条 row policy 确保某个区域团队只看到本区域的行。这些都按名字分配给用户，而如果用户每隔几小时就消失，你会以为这些分配也跟着消失。

它们不会，因为 JWT 用户有两个名字。你前面看到的那个可见用户名，会随令牌中角色的变化而变化。在它之下，ClickHouse 为每个身份给出一个由 issuer、subject 与 audience claim 算出的 UUID。只要同一个人通过同一个提供方登录，这个 UUID 每次都相同，无论令牌携带哪些角色、也无论用户已经过期并被重建了多少次。

Settings profile、quota、row policy 与列掩码策略都挂在这个 UUID 上。你用与常规用户相同的语句来分配它们，在用户活跃时引用 `system.users` 中的当前用户名：

```sql
ALTER SETTINGS PROFILE readonly_profile ADD TO 'JWT::jane.doe::<claims_hash>';
```

该分配记录在 profile、quota 或 policy 自身上，存放在与你的角色及其他 SQL 创建对象相同的复制访问存储中，在 ClickHouse Cloud 上由 Keeper 支撑。不会向临时用户写入任何东西，它始终留在内存里。因此该分配能在令牌过期、用户被移除、以及下次登录创建新用户之后依然存活。实际上多数团队根本不会按用户做任何分配。Profile、quota 与 row policy 也可以挂到角色上，而由于角色正是令牌所携带的东西，把控制项挂到 `analyst` 角色上就自动覆盖了每一位分析师。

同样的问题也适用于视图。以 `SQL SECURITY DEFINER` 创建的视图，以创建者的权限运行，而不是查询者的权限。如果创建者是一个临时用户，那么该用户的令牌一过期，视图就会失效。因此当 JWT 用户创建 definer 视图时，ClickHouse 会为该用户写一份持久化的影子副本，命名是在原名后加 `:definer` 后缀，其中保存创建者当时的权限，且无法用来登录。视图从此以这个影子用户运行，并在原令牌消失后继续工作。

## 可用性

|  | 内置 ClickHouse 认证器 | 自定义身份提供方 |
| --- | --- | --- |
| 使用者 | SQL Console、`clickhouse-client --login` | 任何持有你 OIDC 提供方令牌的客户端 |
| 计划 | 全部 | Enterprise |
| 最低版本 | 任意 | 26.4（EC 密钥为 26.8） |
| 配置 | 无，随服务预置 | Cloud console，Settings → Security |

## 一个可以继续构建的基础

JWT 认证归根到底只有一个想法：ClickHouse 信任一份关于你是谁、你持有哪些角色的签名声明，只要这份声明有效。你的身份提供方决定访问权限。数据库用户不再是你创建和删除的东西。一个令牌可以窄到只含一个角色、短到只服务一项任务——无论面对的是终端前的人、一条管道，还是一个只活几分钟的 agent。

我们把 JWT 认证看作一个可以持续构建的基础。签名 claim 是一种通用方式，把经过验证的身份交给 ClickHouse，而我们可以继续扩展令牌携带什么、它来自哪里、以及这个身份能做什么。

[JWT 认证参考文档](https://clickhouse.com/docs/concepts/features/security/external-authenticators/jwt)详细介绍了 claim、临时用户与客户端用法。

## 总结

- **核心转变是「不预置用户」**：身份提供方是唯一权威，ClickHouse 只在令牌有效期内信任它；`IDENTIFIED WITH jwt` 不可创建持久用户，是因为用户生命周期必须与令牌生命周期绑定。
- **可见用户名 ≠ 身份**：`JWT::<subject>::<claims_hash>` 因角色不同而不同，但底层 UUID 由 `iss`/`sub`/`aud` 稳定算出，配额、行策略、settings profile 都应挂在 UUID 或角色上。
- **推荐把控制项挂到角色**，而不是逐个临时用户：令牌携带什么角色，就自动继承该角色上的 profile、quota 与 row policy，避免每次登录都要重新分配。
- **definer 视图是唯一的例外处理**：创建者失效会导致视图失效，因此 ClickHouse 为其写一份不能登录的 `:definer` 影子用户来保持权限。
- **接入方式统一**：官方客户端用 `access_token` / `GetJWT` / `useBearerTokenAuth` 替代用户名密码，令牌与密码不能同时传；`clickhouse-client --jwt` 与纯 HTTP `Authorization: Bearer` 覆盖临时调试。
- **版本与计划边界要记牢**：自定义 IdP 需 Enterprise 且服务 ≥ 26.4；EC 密钥（`ES256`/`ES384`/`ES512`）需 ≥ 26.8；JWKS URL 必须公网 HTTPS。
