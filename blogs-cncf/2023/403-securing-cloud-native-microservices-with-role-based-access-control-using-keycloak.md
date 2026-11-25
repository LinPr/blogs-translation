# 用 Keycloak 为云原生微服务加固：基于角色的访问控制

> 原文标题：Securing Cloud Native Microservices with Role-Based Access Control using Keycloak
> 原文链接：https://www.cncf.io/blog/2023/05/17/securing-cloud-native-microservices-with-role-based-access-control-using-keycloak/
> 发布日期：2023-05-17
> 原文作者：Daniel Oh

---

## 核心要点

- Keycloak 于 2023 年 4 月作为孵化项目加入 CNCF，本文演示如何把它的 RBAC 能力接入 Quarkus 微服务。
- 全文走的是 OpenID Connect 授权码流程：应用不自己处理密码，只拿 ID token / access token 校验身份与角色。
- 实操路径是 `quarkus create` 建工程 → `quarkus ext add oidc smallrye-openapi` → 由 Quarkus Dev Services 基于 Testcontainers 自动拉起 Keycloak 21.0.2 容器。
- RBAC 的落点是一个注解：`@RolesAllowed("admin")` 与 `@RolesAllowed("user")`，端点权限直接写在 Java 方法上。
- 实测结果：不带 token 访问返回 401；bob（仅 user 角色）访问 `/hello/db` 返回 403；alice（admin + user）两个端点都返回 200。
- 开发期不需要手工配置 Keycloak 地址与账号，Dev Services 会把 `auth-server-url`、client secret 等注入到应用配置里。

## 导读

一篇「照着敲就能跑通」的教程，目标是回答一个很具体的问题：已经有一个 Keycloak（OIDC）身份提供方，怎么让 Kubernetes 上跑的 Java 微服务真正用上它做角色鉴权。作者选了 Quarkus 作为宿主框架，因为它的 OIDC 扩展和 Dev Services 能把「本地起一个 Keycloak、配上 realm/user/role」这段最费时的工作自动化。文章按「建工程 → 起 dev 模式 → 装 OIDC 扩展 → 看 Keycloak 里的 realm、用户、角色 → 给 REST 端点加 `@RolesAllowed` → 用 401/403/200 三种结果验证」的顺序推进，中途穿插了 Dev UI 里查看 token、Swagger UI 里带 token 试调用的操作。读完之后你手里会有一个可复现的最小样例，也能看清 OIDC 授权码流程里「谁负责什么」的分工。

---

自从 [Keycloak 于 2023 年 4 月作为孵化项目加入 CNCF](https://www.cncf.io/blog/2023/04/11/keycloak-joins-cncf-as-an-incubating-project/) 之后，我问过很多企业 Java 开发者：你们打算怎么把这个云原生单点登录服务器 [Keycloak](https://www.keycloak.org/) 接进自己的应用技术栈？尤其是怎么处理基于角色的访问控制（RBAC）——毕竟应用运行环境正从物理服务器变得越来越复杂多样，云上的 Kubernetes 与 Linux 容器在可扩展性、灵活性和可移植性上都与以往不同。

本文用一份分步教程，带开发者把 Keycloak 的 RBAC 能力集成进云原生微服务，以提升安全性。

## OpenID Connect 授权码流程概览

OpenID Connect（OIDC）是一个用于保护应用安全的标准协议，提供认证与授权能力。它构建在 OAuth 2.0 框架之上，为认证补充了额外特性，例如用户信息交换和会话管理。

在 OIDC 中，用户使用身份提供方（IDP）的凭据（例如用户名和密码）登录应用。IDP 随后向应用发送一个 ID token，其中包含用户身份信息，例如姓名和邮箱地址。这个 token 接着被用于认证用户，并授予对受保护资源的访问权限，如下图所示。

{{< figure src="/images/posts/cncf/403-securing-cloud-native-microservices-with-role-based-access-control-using-keycloak/01-oidc-flow.svg"
    caption="OIDC 授权码流程：浏览器只与应用和 Keycloak 对话，应用拿到 code 后到后端换 token，密码始终不经过应用。" >}}

OIDC 还能通过单点登录（SSO）简化用户体验：用户认证一次之后，就能访问多个应用而无需反复登录。

在本教程中，我们将使用 Kubernetes 原生的 Java 框架 [Quarkus](https://quarkus.io/) 配合 Keycloak 来实现上述 OpenID Connect 授权码流程。因为 Quarkus 提供了开箱即用的 [OpenID Connect（OIDC）扩展](https://quarkus.io/extensions/io.quarkus/quarkus-oidc)，可以校验 bearer access token，并配合授权码流程完成用户凭据认证。

## 创建一个受保护的 API 工程

我们用 Quarkus 命令创建一个新工程，它简化了工程生成与 Quarkus 扩展的程序化管理。关于 Quarkus 命令的更多信息见[这里](https://quarkus.io/guides/cli-tooling)。执行下面的命令：

```
quarkus create secured-apis-keycloak-quarkus
```

输出应当如下所示：

```
Creating an app (default project type, see --help).
Looking for the newly published extensions in registry.quarkus.io
-----------

applying codestarts...
📚 java
🔨 maven
📦 quarkus
📝 config-properties
🔧 dockerfiles
🔧 maven-wrapper
🚀 resteasy-reactive-codestart

-----------
[SUCCESS] ✅  quarkus project has been successfully generated in:
--> /Users/danieloh/Downloads/demo/secured-apis-keycloak-quarkus
-----------
Navigate into this directory and get started: quarkus dev
```

进入该目录后，用 `quarkus dev` 开始。

注意，完整解法可以在[这里](https://github.com/danieloh30/secured-apis-keycloak-quarkus)找到。

## 用 Quarkus Dev 模式开始实时编码

Quarkus 提供了出色的开发者体验，可以缩短内循环（inner loop）的时间，也就是编写、编译、反复测试代码这些环节；这样一来，开发者就能腾出时间去处理外循环（outer loop）的事情，例如把镜像容器化、部署到 Kubernetes 并在上面验证。

要体验这种开发者体验，我们启动 Quarkus 开发模式，也就是所谓的实时编码（live coding）。执行下面的 Quarkus 命令：

```
quarkus dev
```

输出应当如下所示：

```
 --/ __ \/ / / / _ | / _ \/ //_/ / / / __/ 
 -/ /_/ / /_/ / __ |/ , _/ ,< / /_/ /\ \   
--\___\_\____/_/ |_/_/|_/_/|_|\____/___/ 
  
INFO  [io.quarkus] (Quarkus Main Thread) secured-apis-keycloak-quarkus 1.0.0-SNAPSHOT on JVM (powered by Quarkus xx.xx.xx.Final) started in 1.066s. Listening on: http://localhost:8080

INFO  [io.quarkus] (Quarkus Main Thread) Profile dev activated. Live Coding activated.
INFO  [io.quarkus] (Quarkus Main Thread) Installed features: [cdi, resteasy-reactive, smallrye-context-propagation, vertx]

--
Tests paused
Press [r] to resume testing, [o] Toggle test output, [:] for the terminal, [h] for more options>
```

用 curl 命令访问生成的 REST API：

```
curl http://localhost:8080/hello
```

输出应当如下所示：

```
Hello from RESTEasy Reactive
```

## 让 Quarkus 集成 Keycloak

添加下面两个扩展，以便把 Keycloak 服务器与 OIDC 认证集成起来，并启用 Swagger UI 来访问受保护的 REST API：

```
quarkus ext add oidc smallrye-openapi
```

输出应当如下所示：

```
SUCCESS] ✅  Extension io.quarkus:quarkus-oidc has been installed
```

```
[SUCCESS] ✅  Extension io.quarkus:quarkus-smallrye-openapi has been installed
```

这里还有一个「为什么该用 Quarkus 做 Keycloak 集成」的理由。只要你在本地运行了容器运行时（例如 [Docker](https://github.com/docker) 或 [Podman](https://podman.io/)），当你把 oidc 扩展加到 Quarkus dev 模式后，[Quarkus Dev Services](https://quarkus.io/guides/dev-services) 会基于 [Testcontainers](https://www.testcontainers.org/) 自动把 Keycloak 容器镜像跑起来。

在运行 Quarkus dev 模式的终端里按 **c**，就能看到 Keycloak dev service 的详情：

```
== Dev Services

keycloak
  Container:        c09e6f966760/angry_jones  quay.io/keycloak/keycloak:21.0.2
  Network:          bridge - 0.0.0.0:64266->8080/tcp
  Exec command:     docker exec -it c09e6f966760 /bin/bash
  Injected config:  - client.quarkus.oidc.auth-server-url=http://localhost:64266/realms/quarkus
                    - keycloak.realms=quarkus
                    - keycloak.url=http://localhost:64266
                    - oidc.users=alice=alice,bob=bob
                    - quarkus.oidc.application-type=service
                    - quarkus.oidc.auth-server-url=http://localhost:64266/realms/quarkus
                    - quarkus.oidc.client-id=quarkus-app
                    - quarkus.oidc.credentials.secret=secret
```

你也可以在运行 Quarkus dev 模式的终端里按 **d** 打开 Quarkus Dev UI，或者直接访问 http://localhost:8080/q/dev-ui/dev-services。

开发者不需要手工填写 OIDC 与 Keycloak 配置的键值。Keycloak 的 Quarkus Dev Service 会替开发者自动设置这些内容，从而提升开发效率。

我们来探索一下 Keycloak 服务器里预定义的 Realm、Users 和 Groups。回到 Quarkus Dev UI，在右上角选择 "Back to the previous Dev UI"。你也可以直接访问 http://localhost:8080/q/dev-v1/。

选择 "Provider: keycloak" 进入 Keycloak 管理后台，以及面向应用的统一登录页。

你会看到下面这个页面。在右上角选择 "Keycloak Admin"。你也可以直接访问 http://localhost:64266/。

你会看到 Keycloak Admin 的落地页。选择 Administration Console，或者直接访问 http://localhost:64266/admin/master/console/。

输入下面的凭据：

- Username: admin
- Password: admin

在左上角选择 "quarkus" realm，然后在左侧菜单进入 "Users"。你应该能看到 "alice" 和 "bob" 两个用户。

选中 "alice" 可以看到更多信息。例如打开 "Role mapping" 标签页，你会看到 "alice" 属于两个角色："admin" 和 "user"。

选中 "bob" 用户，则可以看到 bob 只被分配了 "user" 角色。

## 为 REST API 添加 RBAC 安全性

打开 `src/main/java/org/acme` 目录下的 `GreetingResource.java` 文件，把现有代码替换为下面的代码：

```java
package org.acme;

import org.eclipse.microprofile.config.inject.ConfigProperty;

import jakarta.annotation.security.RolesAllowed;
import jakarta.ws.rs.GET;
import jakarta.ws.rs.Path;
import jakarta.ws.rs.Produces;
import jakarta.ws.rs.core.MediaType;

@Path("/hello")
public class GreetingResource {

    @ConfigProperty(name = "db.username")
    String username;

    @ConfigProperty(name = "db.password")
    String password;

    @GET
    @Produces(MediaType.TEXT_PLAIN)
    @Path("db")
    @RolesAllowed("admin")
    public String db() {
        return "db.username: " + username + " / db.password: " + password;
    }

    @GET
    @Produces(MediaType.TEXT_PLAIN)
    @RolesAllowed("user")
    public String hello() {
        return "Getting started to secure Cloud Native Microservices with Role-Based Access Control using Keycloak!";
    }
}
```

现在你有两个 REST 服务：一个返回数据库凭据（`/hello/db`），一个返回欢迎信息（`/hello`）。两者要求不同的角色才能访问资源。`/hello/db` 端点只能由 admin 角色访问，而另一个端点（`/hello`）可以由 admin 和 user 角色访问。

Quarkus 带来的第二个好处：在 Java 应用上启用 RBAC 安全。`@RolesAllowed` 注解把 Keycloak 所管理的角色设置以编程方式简化到了 Java 方法上。

{{< figure src="/images/posts/cncf/403-securing-cloud-native-microservices-with-role-based-access-control-using-keycloak/02-role-matrix.svg"
    caption="两个端点、两个角色的实测矩阵：区别只在 alice 多一个 admin 角色，而 401 与 403 的差别在于「有没有带上有效 token」。" >}}

> 💡 **译注**：这里 401 与 403 的区分常被混淆。401 Unauthorized 的真实含义是「未认证」——请求压根没带有效凭据，所以响应里会有 `www-authenticate: Bearer`；403 Forbidden 是「已认证但没权限」——bob 的 token 是合法的，只是他的角色不满足 `@RolesAllowed("admin")`。把这两者混用会让客户端无法判断该去重新登录还是该去找管理员要权限。

## 测试受保护的 REST API

我们来验证这些 REST API 是否已经通过 Keycloak 的基于角色的访问控制得到了保护。打开一个新终端，执行下面的 curl 命令：

```
curl -v http://localhost:8080/hello
```

输出应当如下所示：

```
*   Trying 127.0.0.1:8080...
* Connected to localhost (127.0.0.1) port 8080 (#0)
> GET /hello HTTP/1.1
> Host: localhost:8080
> User-Agent: curl/7.87.0
> Accept: */*
> 
* Mark bundle as not supporting multiuse
< HTTP/1.1 401 Unauthorized
< www-authenticate: Bearer
< content-length: 0
< 
* Connection #0 to host localhost left intact
```

你最终会得到 "401 Unauthorized" 错误，因为请求没有经过有效的认证与授权流程。要拿到正确结果，调用 REST API 时应当带上有效的 access token。当你调用另一个 REST API（`/hello/db`）时，也会看到同样的授权错误信息。

一般来说，你需要先调用一个 REST API 获取请求 token，再用请求 token 换取 access token，正如前面流程图所示。这对开发者是个挑战，因为他们得记住这些 API 和规范。Quarkus 提供了一个单页界面来验证应用的安全性。

回到 Quarkus Dev UI，然后选择 "Log into Single Page Application"。

在 Keycloak 登录页输入下面的凭据：

- Username: bob
- Password: bob

选择 "View Access Token"，你就能看到 access token——这意味着开发者不需要记住 API 与规范，也不需要去读 Keycloak 的文档。

接下来，在输入框里填入服务路径来验证端点。例如填入 `/hello`，你应该看到 "200" 结果。而访问 `/hello/db` 时应当显示 403，因为 "bob" 没有 admin 权限。

我们退出后用 "alice" 用户重新登录，此时两个端点都应该返回 "200"。

不过你可能还想知道：带着有效 access token 真正调用 REST 端点时，返回内容到底是什么？

在页面上选择 "Swagger UI"，展开 "/hello/db" 端点，选择 "Try it out > Execute"。

你应该会在响应体部分看到如下结果：

```
db.username: admin / db.password: superSecret
```

干得不错！你已经用一个由 Keycloak 签发的有效 access token 验证了这些端点。

## 结语

你已经了解了 Keycloak 服务器如何让开发者用基于角色的访问控制来保护云原生微服务。你也理解了 Quarkus 如何在本地开发云原生应用时，让开发者与 Keycloak 服务器交互完成认证与授权。祝你在新的 CNCF 项目 Keycloak 上玩得开心。

更多资源：

- [在 Kubernetes 上开始使用 Keycloak](https://www.keycloak.org/getting-started/getting-started-kube)
- [了解如何在 Keycloak 中使用 Kubernetes/OpenShift secrets](https://www.keycloak.org/server/vault)
- [如何调优 Keycloak CR 的高级配置](https://www.keycloak.org/operator/advanced-configuration)
- [Keycloak 授权服务指南](https://www.keycloak.org/docs/latest/authorization_services/index.html)

---

## 总结

- **分工是这套方案的核心**：Keycloak 负责登录、会话与角色存储，应用只校验 token 并依据角色放行；密码永远不经过业务应用，这是 OIDC 相对自建登录的最大收益。
- **开发期的摩擦被 Dev Services 抹平了**：`quarkus ext add oidc` 之后，Testcontainers 会自动拉起 Keycloak 21.0.2 并注入 `auth-server-url`、`client-id`、client secret，realm 里还预置了 alice（admin+user）与 bob（user）。
- **RBAC 的声明点极小**：一个方法一个 `@RolesAllowed`，角色名直接对应 Keycloak 里的 role，不需要在应用侧维护权限表。代价是角色模型变化要改代码。
- **验证要看三种返回码**：401 表示没带有效凭据，403 表示凭据有效但角色不足，200 才是通过；用 alice 与 bob 两个用户对两个端点做交叉验证，是最小但完整的测试矩阵。
- **适用边界**：这套做法适合已有 IdP、且以 HTTP API 为主的微服务；如果面临多集群、多租户或非 HTTP 协议场景，还需要额外考虑 token 传播与策略下沉（例如服务网格层的 AuthorizationPolicy）。

一句话概括：Keycloak 把「谁能登录」和「谁能访问哪个端点」这两件事从业务代码里抽走，留下的只是一个注解和一次 token 校验。
