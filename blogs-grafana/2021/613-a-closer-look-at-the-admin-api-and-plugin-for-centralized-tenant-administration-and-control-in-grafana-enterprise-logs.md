# 深入 Grafana Enterprise Logs 的 admin API 与插件：集中式租户管理与控制

> 原文标题：A closer look at the admin API and plugin for centralized tenant administration and control in Grafana Enterprise Logs
> 原文链接：https://grafana.com/blog/a-closer-look-at-the-admin-api-and-plugin-for-centralized-tenant-administration-and-control-in-grafana-enterprise-logs/
> 发布日期：2021-03-10

---

## 核心要点

- GEL（Grafana Enterprise Logs）的租户管理是**三层对象模型**：instance（租户）→ access policy（权限范围）→ token（凭据），三者依次创建、无法跳步。
- 三个对象各有独立端点：`POST /admin/api/v1/instances`、`/accesspolicies`、`/tokens`，全部可以用 Puppet、Chef、Ansible 之类的现有工具做声明式下发。
- token 本身不带权限，权限来自它绑定的 access policy；policy 用 `scopes` 表达 `logs:read` / `logs:write`，用 `realms` 指定它作用于哪个 instance。
- 同一套 token 既能让 Grafana 读日志，也能让 Grafana Agent 或 promtail 写日志——前提是关联 policy 同时具备读写 scope。
- 官方插件只是 API 的图形外壳，底层调用完全相同；不想自己拼 curl 又不想上自动化工具时，用插件即可。

## 导读

这篇是 Grafana Enterprise Logs 发布之后的第二篇，专门讲「怎么把租户、权限、凭据批量管起来」这件事。它回答的是一个很具体的运维问题：当日志平台按团队切分成多个隔离单元之后，管理员怎样在不自研控制面的情况下，用 API 把 instance、access policy、token 三层对象创建出来并接到现有的配置管理工具里。读完你会拿到三条可直接照抄的 API 调用、一条从 token 到 instance 的完整授权链，以及一个关键判断：token 与权限是解耦的，轮换凭据不需要动权限定义。

---

继我们[推出 Grafana Enterprise Logs](https://grafana.com/blog/2021/02/17/introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution/)之后——它是 [Grafana Enterprise Stack](https://grafana.com/products/enterprise/) 的最新成员——这次我们来深入看看它的一个关键特性：admin API 与 admin 插件。

[Grafana Loki](https://grafana.com/oss/loki/) 是 Grafana Labs 的日志聚合项目，也是 Grafana Enterprise Logs（GEL）的地基。Loki 支持多租户的方式，是让客户端通过请求头传入 tenant ID，从而把进来的数据或查询路由到该租户的数据、并且只路由到该租户的数据。Loki 之所以这样设计，是为了灵活，这与它的姊妹项目 [Cortex](https://grafana.com/oss/cortex/) 一脉相承。

和 Loki 一样，Grafana Enterprise Logs 开箱即支持多租户，而且我们把集中式的租户管理与控制直接做进了软件里，让你可以创建租户（在 GEL 里我们称之为 instance），以及控制数据进出这些 instance 的 access policy 与 token。这一切都通过 GEL 暴露的 admin API 完成。这是关键特性之一，能让你免于自己去实现并维护这些防护和能力。很多组织都需要限制或控制对日志数据的访问，而用 API 来做这件事被认为是业界最佳实践。

在 GEL 里，管理员有两种方式配置这些资源：一是直接使用 admin API，配合你所在组织当前用于资源编排的系统（例如 Puppet、Chef、Ansible）；二是使用官方提供的 [Grafana Enterprise Logs 管理插件](https://grafana.com/grafana/plugins/grafana-enterprise-logs-app)，它提供接近 GUI 的体验，但底层调用的仍是同一套 API。

如果你用过 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/) 的 admin API，这套 API 会让你觉得非常熟悉。Grafana 插件暴露的 HTTP 端点可以创建 **instance**（租户）、**access policy** 和 **token**，此外还有其它能力。下面看看这三者分别怎么创建。

## Instance

要创建一个 instance（比如用来存放 Team A 的全部日志），发一个 POST 请求即可：

```
POST /admin/api/v1/instances

{
    "name": "team-a",
    "display_name": "Team A",
    "cluster": "enterprise-logs-cluster"
}
```

也可以直接用 UI 创建。

## Access policy

现在有了 Team A 的 instance，接下来要创建一个 access policy，把数据读进、读出这个新 instance。这条 access policy 会带一个可选的过期时间（这里设成一年后），并且由于配置了相应的 scope，它具备读写数据的能力。

可以用 POST 请求创建这条 access policy：

```
POST /admin/api/v1/accesspolicies

{
    "name": "team-a-read-and-write-ap",
    "display_name": "Team A Read and Write AP",
    "created_at": "2021-03-05T17:37:59.341728283Z",
    "expiration": "2022-03-05T17:37:59.341728283Z",
    "realms": [
        {
            "instance": "team-a",
            "cluster": "enterprise-logs-cluster"
        }
    ],
    "scopes": [
        "logs:read",
        "logs:write"
    ]
}
```

或者，继续用 UI 轻松搞定。

## Token

有了 instance 和 access policy，终于可以创建 token 了。用这条 `team-a-read-and-write-ap` access policy 创建的 token，可以在 Grafana 里读取这个 instance 的数据，因为它带有 `logs:read` scope。同样的 token 也可以用来把数据写进这个 instance——借助 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/) 或 [promtail](https://grafana.com/docs/loki/latest/clients/promtail/)（独立的 Loki 客户端），因为关联的 access policy 同时具备 `logs:write` scope。

```
POST /admin/api/v1/tokens

{
    "name": "team-a-read-and-write-token",
    "display_name": "Team A Read and Write Token",
    "created_at": "2021-03-05T17:37:59.341728283Z",
    "expiration": "2022-03-05T17:37:59.341728283Z",
    "access_policy": "team-a-read-and-write-ap"
}
```

返回的是同一个对象，只是多追加了一个 token 字段：

```
{
    "name": "team-a-read-and-write-ap-another",
    "display_name": "Another",
    "created_at": "2021-03-05T21:25:27.679Z",
    "access_policy": "team-a-read-and-write-ap",
    "expiration": "0001-01-01T00:00:00Z",
    "token": "dGVhbS1hLXJlYWQtYW5kLXdyaXRlLWFwLWFub3RoZXI6fUoxcSkiNC02NXk1cGB8Ny4rNCwyMDgk"
}
```

或者在 UI 里完成这一步。

![GEL 的授权链：token 只是凭据，它绑定到某条 access policy，policy 的 realms 指向具体 instance、scopes 决定能读还是能写，客户端自始至终只持有 token。](/images/posts/grafana/613-a-closer-look-at-the-admin-api-and-plugin-for-centralized-tenant-administration-and-control-in-grafana-enterprise-logs/01-tenant-chain.svg)

> 💡 **译注**：为什么要把 token 和 access policy 拆成两层，而不是直接给 token 配权限？因为两者的变化频率完全不同。权限定义（能读哪些 instance、读还是写、什么时候过期）属于策略，改动要走变更评审、要能审计；而凭据属于消耗品，会随 CI 流水线重建、随人员流动轮换、随泄露嫌疑作废。分成两层之后，轮换 token 只要重新 POST 一次 tokens 端点，权限一行都不用动；反过来调整权限，也不必去追查哪些客户端手里还攥着旧凭据。这也是所有成熟权限系统的共同形状——AWS 的 IAM policy 与 access key、Kubernetes 的 Role 与 ServiceAccount 的 token，都是同一个思路。

## Agent

拿到 token 之后，把日志发送到 GEL 就很简单了。用下面这份示例配置运行 Grafana Agent，把 `<token>` 换成你创建的 token、把 `<cluster-dns-name>` 换成 GEL 集群的主机名。注意 `team-a` 是 URL 里出现的用户名。一条 access policy 可以拥有对多个 instance 的访问权，因此必须指明要写入哪一个。

```
loki:
  positions_directory: /tmp/loki-positions
  configs:
    - name: pi
      clients:
        - url: 'http://team-a:<token>@<cluster-dns-name>/api/prom/push'
      scrape_configs:
        - job_name: system
          static_configs:
            - targets:
                - localhost
              labels:
                job: varlogs
                __path__: /var/log/*log
```

## Grafana

现在日志已经在往 GEL 实例里流了，接下来配置 Grafana 来查看它们。新建一个 Loki 数据源，把 URL 设成你的集群名（如下所示），并指定 **Basic auth**。注意 `team-a` 是用户名，token 作为密码填入，然后保存数据源。

现在就可以查询你的 instance，查看并分析日志了。

## 了解更多

想更深入地了解 Grafana Enterprise Logs，记得报名 3 月 18 日的网络研讨会[「Grafana Enterprise Logs: Logging with security and scale」](https://grafana.com/go/webinar/grafana-enterprise-logs-logging-with-security-and-scale/)。你也可以[在文档里读到更多关于 GEL 的内容](https://grafana.com/docs/enterprise-logs/latest/)，如果想试用，欢迎[联系我们](https://grafana.com/contact?about=grafana-enterprise-logs)。

---

## 总结

- **创建顺序是硬约束。** token 必须指向一条已存在的 access policy，policy 的 `realms` 又必须指向一个已存在的 instance，所以自动化脚本里三个调用是有依赖的串行步骤，不能并发下发。
- **scope 决定能力，realm 决定范围。** `logs:read` / `logs:write` 回答「能做什么」，`realms` 里的 instance + cluster 回答「对谁做」；两者都不在 token 上，token 只是它们的载体。
- **一个 policy 可以覆盖多个 instance。** 正因如此，写入端必须在 URL 里显式带上 `team-a` 这样的实例名——服务端无法从凭据反推出客户端这次想写哪一个。
- **always-on 的边界在 token 上。** 给 access policy 设过期时间（示例是一年）比给 token 设更省事：到期时所有由它派生的凭据一并失效，不会遗漏某个角落里的旧 token。
- **插件和 API 不是两套东西。** 管理插件只是把同样的 HTTP 端点包装成表单，因此先用 UI 点一遍、再用 `curl` 复现，是上手这套 API 最快的路径。
- 一句话：GEL 把「多租户」拆成了可以被配置管理工具声明式描述的三个对象，而不是一堆只能点鼠标的设置项。
