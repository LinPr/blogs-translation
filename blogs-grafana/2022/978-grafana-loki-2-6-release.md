# Grafana Loki 2.6 新特性：多租户查询与定点日志行删除

> 原文标题：New in Grafana Loki 2.6: multi-tenant queries and targeted log line deletion
> 原文链接：https://grafana.com/blog/grafana-loki-2-6-release/
> 发布日期：2022-07-28

---

## 核心要点

- Grafana Loki 2.6 带来两个关键能力：跨租户查询联邦（cross-tenant query federation）与定点删除（targeted deletes），外加查询性能改进。
- 跨租户查询的实现方式是改 `X-Scope-OrgID` 请求头：把要查的租户名用 `|` 隔开，如 `Tenant1|Tenant2|Tenant3`，Loki 合并结果后返回一个复合结果。
- 定点删除允许用任意 LogQL 查询标记要删的日志行，按时间范围加 `X-Scope-OrgID` 提交；任何能写出来的 LogQL 都能用作删除条件。
- 删除是「前端立即生效、后端异步擦除」：发起请求后 Loki 立刻过滤掉这些行不再返回，但底层存储彻底抹除最长需要 48 小时。
- 对比旧方案：以前只能缩短整个租户的保留期（等于清空重来），或按 label 批量删（会误删无关数据），粒度都不够。
- Grafana Enterprise Logs 1.5 同步具备这两项能力，并与 GEL 的访问控制模型集成：跨租户查询要求 token 对所有目标租户都有读权限，删除要求对指定租户有删权限。

## 导读

Loki 2.6 的两个功能回答的是两个运维中很真实的痛点：一是「管理员要跨团队看全局」，二是「一条 PII 日志混进去了怎么只删它」。前者的答案是复用已有的多租户隔离机制，只在请求头层面做联邦；后者的答案是把删除条件从「租户级 / label 级」细化到「任意 LogQL」。真正决定能不能上生产的是这两个细节：跨租户查询绕过了租户隔离，所以权限校验必须落在上层（GEL 就是这么做的）；删除的物理擦除要等 48 小时，意味着合规场景下你只能承诺「不再可查」，而不是「已彻底销毁」。

---

[Grafana Loki 2.6](https://github.com/grafana/loki) 来了！

除了[查询性能方面的改进](https://grafana.com/docs/loki/latest/release-notes/v2-6/?pg=grafana-loki-2-6-release&plcmt=in-text)，我们很高兴在 [Grafana Loki](https://grafana.com/oss/loki/?pg=grafana-loki-2-6-release&plcmt=in-text) 中引入两个关键特性：跨租户查询联邦和定点删除。

## Grafana Loki 中的多租户查询是什么？

自从我们在开源 TSDB [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 和 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=blog&plcmt=body-txt) 中引入同时查询多个租户的能力之后，Grafana Loki 社区就一直在问同一个问题：我们什么时候也能这么干？

随着 Grafana Loki 2.6 的发布，答案是：现在。[跨租户查询联邦](https://grafana.com/docs/loki/latest/operations/multi-tenancy/?pg=grafana-loki-2-6-release&plcmt=in-text)已在 Loki 中可用，用户可以一次查询访问多个租户的数据，返回单一、合并后的结果。

Grafana Loki 天生支持多租户，也就是说一个数据库可以同时服务组织内许多不同的团队或业务线。每个租户拥有数据库的一部分，彼此不受影响，共享同一套 Loki 基础设施。所以如果要支持五个不同的团队，管理员不必运行五个数据库，而是可以把这些团队的日志汇总到一个 Loki 数据库里，每个团队各占一个租户，从而保证各组数据在集群内部是隔离的。这不仅降低了开销成本；维护单一数据库也简化了组织内运维人员的工作流。

虽然为每个客户或团队提供独立的体验很重要，但有些场景下管理员或运维人员需要更全局的视角，看所有系统的运行情况。举例来说，A 团队能访问自己租户的日志，B 团队能访问自己租户的日志，但管理员可能需要查询并分析 A 团队和 B 团队的日志数据。

这就是跨租户查询联邦发挥作用的地方。

### 多租户查询的工作方式

标准模型是「一个查询对应一个租户」；跨租户查询则不同，用户可以一次访问多个租户，Loki 数据库会合并结果并返回一个复合结果。

下面是一条发往 Tenant1 的标准 LogQL 查询：

```
curl -H 'X-Scope-OrgID:Tenant1 -G -s  "http://localhost:3100/loki/api/v1/query" \
  --data-urlencode \
  'query=sum(rate({job="varlogs"}[10m])) by (level)' | jq
```

迈入多租户查询很简单！只需对 `X-Scope-OrgID` 头做一点小改动，这个头用来标识你要查询的租户。按需指定任意多个租户，用 `|` 字符分隔名称即可。

在这个例子里，这条跨租户查询被写成同时面向 Tenant1、Tenant2 和 Tenant3 请求数据：

```
curl -H 'X-Scope-OrgID:Tenant1|Tenant2|Tenant3' \
  -G -s "http://localhost:3100/loki/api/v1/query" \
  --data-urlencode \
  'query=sum(rate({job="varlogs"}[10m])) by (level)' | jq
```

> 💡 **译注**：为什么改一个请求头就能做到跨租户？因为 Loki 的多租户实现本质上不是「多个数据库」，而是一个共享存储上加一层 `tenant_id` 维度的逻辑分区——同一份索引和 chunk 里混着所有租户的数据，靠 `X-Scope-OrgID` 在查询入口注入租户过滤条件。所以「跨租户」在实现上就是把那个 `tenant_id = X` 的过滤条件从「等于」放宽成「属于集合」，几乎不需要改查询引擎。这也顺带解释了安全边界在哪：既然隔离是靠这个头实现的，那么谁能伪造这个头，谁就能越权读别人的日志——所以 GEL 才必须把校验做在认证层。

下图对比单租户与跨租户两种查询路径：差别只在入口处租户过滤条件的构造，下游的索引扫描、chunk 解码和结果合并完全复用。

![单租户查询与跨租户联邦：前者注入等值过滤，后者注入集合过滤，结果在查询前端合并成单一响应。](/images/posts/grafana/978-grafana-loki-2-6-release/01-query-federation.svg)

Grafana Loki 的多租户查询对运维人员或管理员尤其有用——他们可能需要在一个数据库的所有租户中找出包含重要或敏感数据的日志行。以前要在每个租户里分别跑一次查询去搜某个字符串，现在只需一条查询就能搜遍集群内所有租户。另外，对于那些需要从日志构建指标的场景，你现在可以用一条查询轻松算出需要跨多个租户数据的指标，比如所有服务的全局错误率。

但这件事不只是「在多个地方访问信息」。跨租户查询联邦还减少了用户的上下文切换——过去用户必须在「查询 A 对租户 A」「查询 B 对租户 B」之间来回翻，才能比较或汇总信息。有了多租户查询，用户现在默认就能在一个地方搜索两个租户的全部数据。

> ### Grafana Enterprise Logs 中的跨租户查询联邦
>
> 一次查询多个租户的能力在 [Grafana Enterprise Logs 1.5](https://grafana.com/products/enterprise/logs/?pg=grafana-loki-2-6-release&plcmt=in-text) 中同样可用。对企业用户而言最大的区别在于，该功能与 GEL 的访问控制模型集成，因此用户没有相应权限就无法执行跨租户查询。在 GEL 中执行这类查询时，用户必须提供用户名（由要查询的租户组成）和密码（API token 形式）。GEL 会校验给定的 token 是否赋予用户对查询中所有相应租户的读权限。如果有，GEL 就返回查询结果；如果没有，数据库会拒绝该查询。

## 在 Grafana Loki 中删除指定日志行

许多组织都有相应的防护措施，确保敏感或不需要的信息不会漏进日志行。我们有一场很棒的按需网络研讨会，讲[如何用 Grafana Loki 管理日志数据中的隐私](https://grafana.com/go/webinar/apac-managing-log-privacy-with-loki/?pg=grafana-loki-2-6-release&plcmt=in-text)，其中介绍了一些你可以用 Promtail（我们为 Grafana Loki 首选的日志采集器）落地的最佳实践。

但再周密的计划也可能失手：不需要的日志行——比如包含个人身份信息（PII）或受保护健康信息（PHI）的日志——还是可能进入你的日志数据库。另一些时候，重点不在数据泄露，而在于要有办法响应客户或最终用户提出的「把我的数据从你们系统中删掉」的请求。例如 GDPR 就要求企业在特定情形下按请求删除个人数据。

### 以前删除日志行的做法

无论哪种情况，你都需要一种方式清除这些不需要的日志行。在本版本之前，Grafana Loki 能做的有限。一种处置方式是重置集群中特定租户的保留期。用户可以为每个租户设置不同的日志数据保留期，所以办法就是缩短那些含有不需要日志行的租户的保留时间。举例来说，如果 TenantA 里有三个月的数据可能存在问题，你可以把 TenantA 的保留期改成一天，把更早的一切都删掉——不管那些日志行是好是坏。本质上，你得从头开始。

用户也可以选择性地删除给定时间范围内匹配某个 label 或某组 label 的所有日志行。所以如果某个客户因为 GDPR 请求要求你删除关于「话题 X」的所有信息，而你知道所有与话题 X 相关的数据都打了 label `{application=app123}`，你就可以删掉两周内带该 label 的每一条日志行。这同样不是最优解，因为你删的是带该 label 的*所有*数据，其中可能有些行跟话题 X 毫无关系。

### 如何在 Grafana Loki 中删除特定日志行

在 Grafana Loki 2.6 中，我们引入了执行更[定点删除](https://grafana.com/docs/loki/latest/operations/storage/logs-deletion/?pg=grafana-loki-2-6-release&plcmt=in-text)的能力。用户现在可以自己写 LogQL 查询（也可以利用 [Grafana 9.0](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=grafana-loki-2-6-release&plcmt=in-text) 中引入的新 [Grafana Loki query builder](https://grafana.com/blog/2022/07/05/new-in-grafana-9-the-grafana-loki-query-builder-makes-writing-logql-queries-easier/?pg=grafana-loki-2-6-release&plcmt=in-text)！）来找出要删除的具体日志行。

一旦用户写好了一条能匹配所有想删日志行的查询，就可以发起删除这些行的请求。下面的例子会删除 Tenant1 中带 label `{foo=bar}`、且时间戳落在 `1591616227` 与 `1591619692` 之间、内容包含字符串 "other" 的所有日志行：

```
curl -g -X POST \
'http://127.0.0.1:3100/loki/api/v1/delete?query={foo="bar"}|= “other”&start=1591616227&end=1591619692' \
  -H 'X-Scope-OrgID: Tenant1'
```

你现在能用 LogQL 写出的任何查询，都可以用来标记待删除的日志行。额外的好处是：在后端，数据真正从存储中抹除最多需要 48 小时；但在前端，你一发删除请求，Grafana Loki 会立刻把这些被标记的日志行过滤掉，使它们不再可查。这让删除请求对任何查询 Loki 的最终用户来说几乎是瞬时生效的——相比我们此前的删除能力是改进，因为以前只有在数据真正从存储删掉之后才会停止返回。

下图展示这条「立即不可见、异步真删除」的时序：读路径上的过滤是同步的，物理擦除则交给后台任务分批推进。

![定点删除的两条时间线：查询侧在请求返回后立即过滤，存储侧在最长 48 小时内完成物理擦除。](/images/posts/grafana/978-grafana-loki-2-6-release/02-delete-timeline.svg)

> ### Grafana Enterprise Logs 中的定点删除
>
> 与跨租户查询一样，GEL 中的定点删除也原生集成了数据库的认证鉴权（authNZ）能力。发起删除请求时，用户必须提供正确的凭据，形式为用户名和密码。用户名是你要执行删除的目标租户，密码是 API token。GEL 会校验该 API token 是否授予了对用户名所指定租户的删除权限。这些企业级访问控制消除了任何人误删某个租户信息的可能性。

## 进一步了解 Grafana Loki

感谢所有持续帮助项目成长的 Grafana Loki 用户和贡献者。我们的团队正在快速扩张以跟上需求，我们对 Loki 的未来无比兴奋。

如果你在运行 Grafana Loki，务必查看[发布说明](https://grafana.com/docs/loki/latest/release-notes/v2-6/?pg=grafana-loki-2-6-release&plcmt=in-text)和[升级指南](https://grafana.com/docs/loki/latest/upgrading/?pg=grafana-loki-2-6-release&plcmt=in-text#260)，了解今天上手 Grafana Loki 2.6 的更多细节！

如果你在运行 Grafana Enterprise Logs，务必查看 [GEL 1.5 的发布说明](https://grafana.com/docs/enterprise-logs/latest/release-notes/v1-5/?pg=grafana-loki-2-6-release&plcmt=in-text)和[文档](https://grafana.com/docs/enterprise-logs/latest/?pg=blog&plcmt=body-txt)——GEL 1.5 基于 Loki 2.6，因此你可以享受上游开源项目的所有出色改动！如果你有兴趣进一步了解 [Grafana Enterprise Logs](https://grafana.com/products/enterprise/logs/?pg=grafana-loki-2-6-release&plcmt=in-text)，请[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise-logs&pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、追踪和 dashboard 最简单的方式。我们提供慷慨的永久免费额度和适配各种场景的方案。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

## 总结

- **跨租户查询是「放宽过滤条件」，不是「合并多个数据库」**：实现上只是把入口处 `X-Scope-OrgID` 注入的租户等值条件变成一个集合，索引扫描和结果合并完全复用原有路径。理解这一点，你就知道它为什么几乎零额外开销。
- **安全责任随之上移**：既然隔离靠请求头表达，能控制这个头的人就能跨租户读数据。开源 Loki 不校验这一点，所以生产环境必须由网关或反向代理确保 `X-Scope-OrgID` 由可信层注入；GEL 则把这层校验内置进了认证流程。
- **定点删除的粒度是「任意 LogQL」，这是质变**：从「缩短租户保留期」到「按 label 批量删」再到「按查询删」，误删范围一次比一次小。删 PII 时能精确到具体行，而不是牺牲整段历史。
- **但删除不等于立刻销毁**：前端过滤是同步的，底层物理擦除最长要 48 小时。做合规承诺时应当说「不再可查」，不能对外声称「数据已从存储中彻底移除」。
- **GEL 的两处增强都指向同一件事**：把这两个能力接入既有的 authNZ 模型——跨租户查询要求对每个目标租户都有读权限，删除要求对目标租户有删权限，从而避免「一次误操作删掉别人的数据」。
