# 如何对受 OAuth 保护的 API 做负载测试

> 原文标题：How to load test OAuth-secured APIs
> 原文链接：https://grafana.com/blog/how-to-load-test-oauth-secured-apis/
> 发布日期：2020-09-18

---

## 核心要点

- 用 k6 压测受 OAuth 保护的接口，难点不在发压，而在「token 怎么来」：Grafana 官方的 MSAL for JS 依赖浏览器 API，在 k6 的 JS 运行时里跑不起来。
- 可行做法是绕开 SDK，直接打 Microsoft identity platform 与 Okta 的 `/token` 端点：`client_credentials` 走 `oauth2/token`，`password` 走 `oauth2/v2.0/token`（AAD）或 `oauth2/<authServerId>/v1/token`（Okta）。
- 认证只应发生在 `setup()` 里一次，返回值由所有 VU 复用；被测系统是你的应用，不是 Azure AD 或 Okta，重复认证只会把身份提供方压垮、并让测试结果失真。
- 有一处极易踩的坑：`client_credentials` 拿到的 `access_token` 不能访问 `https://graph.microsoft.com/v1.0/me` 这类用户级接口，因为该授权模式下没有「用户」。
- Okta 的 `client_credentials` 需要 HTTP Basic 头（`clientId:clientSecret` 做 base64），而 `password` 授权是把 `client_id`、`client_secret` 放进表单体——两者不通用。
- AAD 的 `client_credentials` 必须先由管理员预先授予权限，否则请求会失败；Okta 默认信任第一方应用，通常无需预先授权。

## 导读

这篇文章解决的是一个很具体的工程阻塞：脚本化负载测试一旦碰上 OAuth，往往卡在「拿 token」这一步，而不是卡在压测本身。作者把问题拆成三层——先讲清 authorization code 与 implicit 两种流程、以及 client credentials 与 password 两种授权类型分别适用于什么场景，再用 `curl` 把 AAD 的两个 `/token` 端点打通，最后给出两个可直接粘进 k6 的辅助函数与一份脚本模板。读完你能拿到可运行的代码，也会明白为什么认证必须放在 `setup()` 里、为什么不同授权类型换不来同一个 token，以及为什么 k6 里不能用 MSAL。

---

大多数系统都会根据用户身份区别对待，因此用户要通过各种机制做认证，而测试匿名端点与已认证端点的性能往往同等重要。当今应用使用最广泛的认证标准之一就是 [OAuth](https://www.oauth.com/)。

在 OAuth 中，我们借助一个可信第三方来验证用户身份。流程从把你的网站上的用户重定向到该可信方的网站开始，第三方随后允许用户通过传统的登录表单或其他方式（例如通过 API）登录。

认证与授权成功后，用户会被重定向回你的网站，并携带一个有效的 OAuth token；这个 token 会被传给系统上的每个其他端点，让被测系统（SUT）能够校验认证状态。

本文探讨两种用 OAuth 认证用户的简单方式，分别基于 Microsoft **Azure Active Directory**（AAD）配合 Microsoft Identity Platform，以及 **Okta**。

虽然通过 OAuth 平台认证的方式很多，我们这里只讨论客户端凭证（client credentials）与用户名/密码（username/password）两种。随文给出的认证代码与用例模板也有助于揭开 OAuth 认证流程的面纱。

这就是本文要探讨的[负载测试](https://grafana.com/load-testing/)场景：

1. 你想用 Grafana k6 对系统做负载测试。
2. 你的端点由 OAuth 协议保护。
3. OAuth 让负载测试变复杂了，这正是我下面要解释的。

## 概念

### OAuth 2.0 认证流程

使用 Microsoft AAD 或 Okta，有两种方式通过 OAuth 协议认证：

- **Authorization code flow（授权码流程）**是推荐做法。这种情况下，用户被送到登录页完成认证，并对应用申请的权限表示同意，然后用 Microsoft AAD 或 Okta 上的 `/authorize` 端点取回授权码。拿到授权码后，用户通过 Microsoft AAD 或 Okta 上的 `/token` 端点申请 access token 与 refresh token。更多信息请参阅 [Microsoft](https://docs.microsoft.com/en-us/azure/active-directory/develop/v2-oauth2-auth-code-flow) 或 [Okta](https://developer.okta.com/docs/guides/implement-auth-code/overview/) 关于 OAuth 2.0 授权码流程的指南。
- **Implicit flow（隐式流程）**跳过了授权步骤，直接通过 Microsoft AAD 或 Okta 上的 `/token` 端点认证用户。这不安全，绝不推荐，但为简化与测试起见，我们仍会说明这种方法。更多信息请参阅 [Microsoft](https://docs.microsoft.com/en-us/azure/active-directory/develop/v2-oauth2-implicit-grant-flow) 或 [Okta](https://developer.okta.com/docs/guides/implement-implicit/overview/) 关于 OAuth 2.0 隐式授权流程的指南。

### OAuth 2.0 授权类型

授予用户访问权限的方式很多，但在这个[负载测试示例](https://grafana.com/load-testing/load-testing-examples/)里，我们聚焦隐式流程下的两种主要做法：

**1. Client credentials grant（客户端凭证授权）**用于服务器、微服务或守护进程之间的认证：

在 Microsoft AAD 上，参阅其[客户端凭证流程](https://docs.microsoft.com/en-us/azure/active-directory/develop/v2-oauth2-client-creds-grant-flow)。管理员必须预先对申请的权限表示同意。这可以通过向目录管理员[申请权限](https://docs.microsoft.com/en-us/azure/active-directory/develop/v2-oauth2-client-creds-grant-flow#request-the-permissions-from-a-directory-admin)，或者由管理员在应用的 API permissions 中授予同意来完成。

在 Okta 上，参阅其[客户端凭证流程](https://developer.okta.com/docs/guides/implement-client-creds/overview/)。同意方式默认即为受信，因此通常无需预先同意。更多信息请参阅其关于如何为 scope 启用[同意](https://developer.okta.com/docs/guides/request-user-consent/require-consent/)以及如何在认证中[请求用户同意](https://developer.okta.com/docs/guides/request-user-consent/overview/)的文档。此授权流程在 Microsoft 文档的下列流程图中有所展示。

**2. Resource owner password credentials grant（资源所有者密码凭证授权）**通过直接用用户凭证申请 token 来认证用户。各自的实现请参阅 [Microsoft](https://docs.microsoft.com/en-us/azure/active-directory/develop/v2-oauth-ropc) 或 [Okta](https://developer.okta.com/docs/guides/implement-password/overview/) 的密码流程。此授权流程在 Microsoft 文档的下列流程图中有所展示。

> 💡 **译注**：这两种授权类型最容易被误当成「同一个 token 的两种取法」，其实它们代表两种完全不同的主体。`client_credentials` 里没有最终用户，token 代表应用自身，因此只能访问应用级资源（如 `User.ReadBasic.All` 这类需要租户内读权限的接口），打 `/me` 一定失败；`password` 里用户凭证直接参与换取 token，token 代表那个用户，才能拿到个人资料。压测时选错类型，表现出来往往不是 401，而是 200 里带着权限不足的空结果或者一串 403——排查时先确认授权类型，再看代码。

## Microsoft Azure Active Directory 的示例 OAuth 2.0 应用

我在 Microsoft AAD 上创建了一个用于测试的应用，参照的是如何用 Azure Active Directory [注册应用](https://docs.microsoft.com/en-us/powerapps/developer/common-data-service/walkthrough-register-app-azure-active-directory)的教程。随后我按照为应用[授予](https://docs.microsoft.com/en-us/azure/active-directory/manage-apps/grant-admin-consent)租户级管理员同意，以及[配置](https://docs.microsoft.com/en-us/azure/active-directory/manage-apps/configure-admin-consent-workflow)管理员同意工作流的文章，对该应用授予了管理员同意。我还定义了一些默认权限，即 `email`、`openid`、`profile`、`https://graph.microsoft.com/User.Read` 与 `https://graph.microsoft.com/User.ReadBasic.All`。

创建应用时，Azure 给了我一个[示例应用](https://github.com/Azure-Samples/ms-identity-python-webapp)，它使用了 [MSAL Python](https://github.com/AzureAD/microsoft-authentication-library-for-python) 库，是一些实现认证的样板代码。我针对自己的应用配置测试了它，运行良好。

## 用 curl 测试 OAuth 认证

先来用 curl 测试认证端点。

### Client credentials 授权

端点参数记录在关于使用客户端凭证（共享密钥或证书）做服务间调用的[指南](https://docs.microsoft.com/en-us/azure/active-directory/azuread-dev/v1-oauth2-client-creds-grant-flow#first-case-access-token-request-with-a-shared-secret)里。

```
$ curl --location --request POST 'https://login.microsoftonline.com/<tenant-id>/oauth2/token' \
    --header 'Content-Type: application/x-www-form-urlencoded' \
    --data-urlencode 'grant_type=client_credentials' \
    --data-urlencode 'client_id=<client-id>' \
    --data-urlencode 'client_secret=<client-secret>' \
    --data-urlencode 'resource=<resource>' \
    --data-urlencode 'scope=email openid profile https://graph.microsoft.com/User.Read https://graph.microsoft.com/User.ReadBasic.All'
```

### Password 授权

端点参数记录在关于 Microsoft identity platform 上 OAuth 2.0 资源所有者密码凭证的[指南](https://docs.microsoft.com/en-us/azure/active-directory/develop/v2-oauth-ropc#authorization-request)里。

```
$ curl --location --request POST 'https://login.microsoftonline.com/<tenant-id>/oauth2/v2.0/token' \
    --header 'Content-Type: application/x-www-form-urlencoded' \
    --data-urlencode 'grant_type=password' \
    --data-urlencode 'client_id=<client-id>' \
    --data-urlencode 'client_secret=<client-secret>' \
    --data-urlencode 'username=<username>' \
    --data-urlencode 'password=<password>' \
    --data-urlencode 'scope=email openid profile https://graph.microsoft.com/User.Read https://graph.microsoft.com/User.ReadBasic.All'
```

## k6 脚本中用于 OAuth 认证的 JavaScript 函数

话说到这里，现在该用下面这些函数把 OAuth 认证接进你的 k6 负载测试脚本了。把其中任意一个文件保存到名为 `oauth` 的目录里。

```javascript
import http from 'k6/http';

/**
 * Authenticate using OAuth against Azure Active Directory
 * @function
 * @param  {string} tenantId - Directory ID in Azure
 * @param  {string} clientId - Application ID in Azure
 * @param  {string} clientSecret - Can be obtained from https://docs.microsoft.com/en-us/azure/storage/common/storage-auth-aad-app#create-a-client-secret
 * @param  {string} scope - Space-separated list of scopes (permissions) that are already given consent to by admin
 * @param  {string} resource - Either a resource ID (as string) or an object containing username and password
 */
export function authenticateUsingAzure(tenantId, clientId, clientSecret, scope, resource) {
  let url;
  const requestBody = {
    client_id: clientId,
    client_secret: clientSecret,
    scope: scope,
  };

  if (typeof resource == 'string') {
    url = `https://login.microsoftonline.com/${tenantId}/oauth2/token`;
    requestBody['grant_type'] = 'client_credentials';
    requestBody['resource'] = resource;
  } else if (
    typeof resource == 'object' &&
    resource.hasOwnProperty('username') &&
    resource.hasOwnProperty('password')
  ) {
    url = `https://login.microsoftonline.com/${tenantId}/oauth2/v2.0/token`;
    requestBody['grant_type'] = 'password';
    requestBody['username'] = resource.username;
    requestBody['password'] = resource.password;
  } else {
    throw 'resource should be either a string or an object containing username and password';
  }

  const response = http.post(url, requestBody);

  return response.json();
}
```

```javascript
import http from 'k6/http';
import encoding from 'k6/encoding';

/**
 * Authenticate using OAuth against Okta
 * @function
 * @param  {string} oktaDomain - Okta domain to authenticate against (e.g. 'k6.okta.com')
 * @param  {string} authServerId - Authentication server identifier (default is 'default')
 * @param  {string} clientId - Generated by Okta automatically
 * @param  {string} clientSecret - Generated by Okta automatically
 * @param  {string} scope - Space-separated list of scopes
 * @param  {string|object} resource - Either a resource ID (as string) or an object containing username and password
 */
export function authenticateUsingOkta(
  oktaDomain,
  authServerId,
  clientId,
  clientSecret,
  scope,
  resource
) {
  if (authServerId === 'undefined' || authServerId == '') {
    authServerId = 'default';
  }
  const url = `https://${oktaDomain}/oauth2/${authServerId}/v1/token`;
  const requestBody = { scope: scope };
  let response;

  if (typeof resource == 'string') {
    requestBody['grant_type'] = 'client_credentials';

    const encodedCredentials = encoding.b64encode(`${clientId}:${clientSecret}`);
    const params = {
      auth: 'basic',
      headers: {
        Authorization: `Basic ${encodedCredentials}`,
      },
    };

    response = http.post(url, requestBody, params);
  } else if (
    typeof resource == 'object' &&
    resource.hasOwnProperty('username') &&
    resource.hasOwnProperty('password')
  ) {
    requestBody['grant_type'] = 'password';
    requestBody['username'] = resource.username;
    requestBody['password'] = resource.password;
    requestBody['client_id'] = clientId;
    requestBody['client_secret'] = clientSecret;

    response = http.post(url, requestBody);
  } else {
    throw 'resource should be either a string or an object containing username and password';
  }

  return response.json();
}
```

## 带 OAuth 认证的测试脚本模板

下面这份模板脚本是使用上述认证函数的示例。脚本用 `setup` 函数认证*一次*，返回的值在 VU 代码（`export default function`）里复用，用来访问另一个端点。要点是：你通常不需要反复认证，因为你压的不是 Azure 或任何其他身份提供方——除非你特意想压它。

```javascript
import http from 'k6/http';
import { authenticateUsingAzure } from './oauth/azure.js';
import { authenticateUsingOkta } from './oauth/okta.js';

const AZURE_TENANT_ID = 'AZURE_APP_DIRECTORY_ID';
const AZURE_CLIENT_ID = 'AZURE_APP_APPLICATION_ID';
const AZURE_CLIENT_SECRET = 'AZURE_APP_CLIENT_SECRET';
const USERNAME = 'USERNAME';
const PASSWORD = 'PASSWORD';
const RESOURCE = 'RESOURCE_ID_URI';
const AZURE_SCOPES =
  'email openid profile https://graph.microsoft.com/User.Read https://graph.microsoft.com/User.ReadBasic.All';

const OKTA_CLIENT_ID = 'OKTA_CLIENT_ID';
const OKTA_CLIENT_SECRET = 'OKTA_CLIENT_SECRET';
const OKTA_DOMAIN = 'youcompanyaccount.okta.com';
const OKTA_SCOPES = 'profile email openid';

export function setup() {
  // Use either password authentication flow
  const passwordAuthResp = authenticateUsingAzure(
    AZURE_TENANT_ID,
    AZURE_CLIENT_ID,
    AZURE_CLIENT_SECRET,
    AZURE_SCOPES,
    {
      username: USERNAME,
      password: PASSWORD,
    }
  );

  return passwordAuthResp;

  // Or client credentials authentication flow
  // let clientAuthResp = authenticateUsingAzure(
  //     AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, AZURE_SCOPES, RESOURCE
  // );
  // return clientAuthResp;

  // // Example of Okta OAuth password authentication flow
  // let oktaPassAuth = authenticateUsingOkta(OKTA_DOMAIN, 'default', OKTA_CLIENT_ID, OKTA_CLIENT_SECRET, OKTA_SCOPES,
  // {
  //     username: USERNAME,
  //     password: PASSWORD
  // });
  // // This should print the authentication tokens
  // console.log(JSON.stringify(oktaPassAuth));
  // return oktaPassAuth;
}

export default function (data) {
  // Then, use the access_token to access a protected resource (user profile)
  // NOTE: access_token from client credentials flow cannot be used to access the user profile
  const params = {
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${data.access_token}`, // or `Bearer ${clientAuthResp.access_token}`
    },
  };
  const userProfileUrl = 'https://graph.microsoft.com/v1.0/me';
  const res = http.get(userProfileUrl, params);

  // Do something with the response
  // For example, this should print the user profile
  console.log(JSON.stringify(res.json()));
}
```

![k6 里 OAuth 的执行时序：setup 阶段只换一次 token，之后每个 VU 都复用这份 token 去打被测系统的业务端点。](/images/posts/grafana/501-how-to-load-test-oauth-secured-apis/01-setup-lifecycle.svg)

## 结论

本文讲解了如何通过 OAuth 对 Microsoft Azure AAD 与 Okta 做认证。JS 有一个 Microsoft Authentication Library（MSAL），但它用到各种 k6 不支持的浏览器 API；也有其他库，但存在类似问题。因此我改用 Microsoft identity platform 的 API。

我也讲了 OAuth 在不同认证流程下的工作方式，然后用 curl 在 Microsoft AAD 上测试了 OAuth。之后展示了两个可在 k6 负载测试脚本中使用的辅助函数，以及它们的使用示例。

希望你喜欢这篇文章。欢迎反馈意见与可改进之处。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 Grafana k6 与性能测试最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **先确认压的是谁**：认证只放在 `setup()` 里做一次，token 由所有 VU 复用；把认证塞进默认函数会让身份提供方成为瓶颈，测出来的数是 OAuth 服务的延迟，不是你的系统。
- **绕开 SDK 直打端点**：k6 的 JS 运行时没有浏览器 API，MSAL for JS 用不了；直接用 `http.post` 打 `/token` 是当下最短的路径，AAD 与 Okta 的端点路径、参数位置各不相同，不能照抄。
- **授权类型决定能访问什么**：`client_credentials` 的 token 代表应用，打 `/me` 必定失败；要访问用户级资源必须用 `password` 授权。这一点在 k6 脚本里最容易以「接口不报错但数据为空」的形式误导人。
- **AAD 与 Okta 的差异集中在「同意」与「凭证传递」**：AAD 的 `client_credentials` 需要管理员预先同意，Okta 默认受信；Okta 的 `client_credentials` 用 HTTP Basic 头，`password` 则把凭证放进表单体。
- 一句话：OAuth 给压测带来的复杂度几乎全在认证的获取与复用方式上，把这一步钉死在一个函数里、在 `setup()` 里执行一次，剩下的就是普通的 k6 脚本。

