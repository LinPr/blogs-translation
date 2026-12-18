# Grafana Cloud Access Policies：认识一下新版 Cloud API key

> 原文标题：Grafana Cloud Access Policies: Say hi to the new Cloud API keys
> 原文链接：https://grafana.com/blog/grafana-cloud-access-policies-say-hi-to-the-new-cloud-api-keys/
> 发布日期：2022-11-23

---

## 核心要点

- Grafana Cloud 用 **Access Policies** 替代旧的 API key，权限模型从「粗粒度角色」改为「显式细粒度 scope 加 realm」。
- 旧模型只有 `Viewer`、`Editor`、`Admin` 三个角色，且作用域永远是整个 organization，无法做到「只往某一个 stack 写指标」。
- 新模型里 scope 形如 `metrics:read`、`logs:write`，realm 决定策略作用于整个 organization 还是单个 stack，可精确到「某个 stack 的某个信号」。
- 额外能力：基于 Prometheus label selector 的 label 级访问控制、一个策略挂多个 token、token 可设置过期时间。
- Access Policies 当日已 **GA**，可用范围当时仍限于「查询与发送数据」相关 scope，未来会覆盖 Grafana Cloud 全部能力并最终完全取代 API key。

## 导读

这是一次授权模型的重新设计，而不是给旧 API key 加几个开关。旧模型的问题很具体：角色与权限的对应关系是隐式的，作用域又固定为整个组织，于是「只让某个服务往 dev stack 写指标」这种再普通不过的需求都无法表达，管理员只能被迫给过大的权限。新模型把「能做什么」（scope）和「对谁做」（realm）拆成两个正交维度，再用 label selector 做第三层过滤。文章用同一个双 stack 组织的例子前后对比，能直观看出表达力的差距。

---

直到不久前，[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 用户还需要依赖 API key 来向这个可组合的可观测性平台读写数据。这些 API key 功能非常有限，限制了管理员细粒度管理账户访问的能力。

我们清楚地意识到这些短板，也一直在努力改造并替换这些 API key，做出更灵活、更可靠、更安全的东西。正因如此，我们非常高兴地告诉你：[Grafana Cloud Access Policies](https://grafana.com/docs/grafana-cloud/authentication-and-permissions/access-policies?pg=grafana-cloud-access-policies-say-hi-to-the-new-cloud-api-keys&plcmt=in-text) 已加入 Grafana Cloud。

## 为什么要告别 API key？

我们的 API key 陪伴我们走了很远。它们帮助成千上万的用户在 Grafana Cloud 上读写数 TB 的数据，但它们也有局限。这些 [API key](https://grafana.com/docs/grafana-cloud/reference/create-api-key/?pg=blog&plcmt=body-txt) 的权限级别完全由一个粗粒度的角色定义（例如 `Viewer`、`Editor`、`Admin`）。这些角色带有隐式权限，并且作用于 Grafana Cloud organization 内的所有东西。在规模较小时这足够好用，但当你增加彼此隔离的环境时，问题就出现了。

为了说明，我们来看一个包含两个 stack 的 Grafana Cloud organization：

```
Organization: my-org
Stacks: dev-stack, prod-stack
API key:
 - Name: editor-api-key
   Role: Editor
```

在这个场景里，我们的 `editor-api-key` 可以读写同时属于 `dev-stack` 和 `prod-stack` 的服务（例如 Grafana Mimir、Grafana Loki 和 Grafana Tempo）。

你无法创建一个「只往单个 Grafana Cloud stack 写指标」的 API key。这意味着任何持有 Editor API key 的人，都能向 organization 内所有 stack 读写指标。一般来说，这不符合[最小权限原则](https://en.wikipedia.org/wiki/Principle_of_least_privilege)，在某些情况下也达不到安全要求。

此外，你很难判断 Admin 角色能做到什么而 Editor 角色做不到。用户需要翻文档才能确定该用哪个角色，结果很可能是他们选了 Admin，而总体上他们其实只需要 Editor。以牺牲可用性为代价换来的安全性，最终会反过来牺牲安全性。

## 认识 Grafana Cloud Access Policies

Cloud Access Policies 没有这些短板。访问策略不再使用粗粒度角色，而是拥有一组显式的细粒度 scope（例如 `metrics:read`、`logs:write`）。而且，它不再能访问 Grafana Cloud organization 内的所有东西，而是有一个 realm，用来决定这条访问策略提供的是对 organization 的访问，还是对某个 stack 的访问。

为了说明，我们重新考虑上面的场景，但这次改为创建 Cloud Access Policies：

```
Organization: my-org
Stacks: dev-stack, prod-stack
Access Policies:
 - Name: metrics-write-policy
   Scopes: [metrics:write]
   Realms: [dev-stack]
 - Name: logs-read-policy
   Scopes: [logs:read]
   Realms: [prod-stack]
 - Name: editor-policy
   Scopes: [metrics:write, logs:read]
   Realms: [dev-stack, prod-stack]
```

在这个场景里，`metrics-write-policy` 只能向 `dev-stack` 中的 [Mimir](https://grafana.com/oss/mimir/?pg=grafana-cloud-access-policies-say-hi-to-the-new-cloud-api-keys&plcmt=in-text) 写指标，`logs-read-policy` 只能从 `prod-stack` 中的 [Loki](https://grafana.com/oss/loki/?pg=grafana-cloud-access-policies-say-hi-to-the-new-cloud-api-keys&plcmt=in-text) 读日志，而 `editor-policy` 可以在 `dev-stack` 和 `prod-stack` 中向 Mimir 写指标、从 Loki 读日志。

![两种授权模型的对比：旧 API key 用一个粗粒度角色覆盖整个 organization；Access Policy 把权限拆成显式 scope（做什么）与 realm（对哪个 stack 生效）两个维度，因此可以精确表达「只往 dev-stack 写指标」。](/images/posts/grafana/1060-grafana-cloud-access-policies-say-hi-to-the-new-cloud-api-keys/01-compare.svg)

如你所见，用访问策略替代 API key，我们在定义权限时有了更多选择。这意味着一旦密钥泄漏，暴露面更小。此外，scope 和 realm 形成了护栏，有助于避免开发者误操作带来的影响。最后，这些访问策略的用途与能力因为显式的 scope 而简单清晰。

## 利用更多特性获得更高安全性

除了已经讨论的收益，Cloud Access Policies 还有几个你可能会觉得有用的新特性。

**按 label 过滤（label 级访问控制）。** 这让你可以[进一步细化访问策略的权限](https://grafana.com/docs/grafana-cloud/authentication-and-permissions/access-policies/label-access-policies/?pg=grafana-cloud-access-policies-say-hi-to-the-new-cloud-api-keys&plcmt=in-text)。除了 realm 和 scope，访问策略还可以带上 Prometheus label selector，用来决定哪些指标和日志可以被查询。

这是把数据隔离到单个 stack 内特定团队的好办法。你不必像上面那样创建多个 stack，而是可以创建多个带不同过滤条件的 Grafana 数据源。

**一条访问策略可挂多个 token。** token 与访问策略是多对一关系，因此你可以为一条访问策略创建多个 token。删除 token 不会移除关联的访问策略，也就是说轮换 token 时不需要重新创建访问策略。

**自定义 token 过期时间。** token 可以选择性地设置过期日期，超过该日期后 token 将失效。这有助于用自动化方式控制短期访问。

## Grafana Cloud Access Policies 的下一步

Cloud Access Policies 今天已对所有 Grafana Cloud 用户正式可用（GA），我们计划在未来某个时点用访问策略完全取代 API key。在撰写本文时，访问策略的 [scope 集合仍然有限](https://grafana.com/docs/grafana-cloud/authentication-and-permissions/access-policies/?pg=grafana-cloud-access-policies-say-hi-to-the-new-cloud-api-keys&plcmt=in-text#scopes?pg=blog&plcmt=body-txt)，主要用于查询和发送数据。不过最终，与 Grafana Cloud 相关的所有能力都会有对应 scope。这将让组织能为用户定义更细粒度的权限，从而获得更好的安全性。

*想进一步了解 Cloud Access Policies，请[查阅文档](https://grafana.com/docs/grafana-cloud/authentication-and-permissions/access-policies?pg=grafana-cloud-access-policies-say-hi-to-the-new-cloud-api-keys&plcmt=in-text)，其中有更详细的说明，并展示了如何使用 API 与插件。如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——* *[现在注册即可获得 Grafana Cloud Pro 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**，包含不限量的指标、日志、链路追踪和用户，长期保留，以及一个 Enterprise 插件的使用权。*

## 总结

- 这次变更的实质是把权限模型从「角色 → 隐式权限」改成「scope × realm → 显式权限」。判断一条策略能做什么，不再需要查文档推测，读它的 scope 列表即可。
- realm 是解决多环境问题的关键：它让「organization 级」和「stack 级」成为两种明确的授权范围，而不再是从角色推导出来的副作用。
- label selector 提供了第三层过滤（数据维度），使得「同一个 stack 内按团队隔离数据」成为可能，避免为了隔离而复制 stack。
- token 与策略解耦、token 可过期，这两点直接影响运维实践：密钥轮换不再意味着重建权限，短期凭证可以交给自动化流程签发。
- 迁移时机要看清 scope 覆盖范围。文章明确说当时 scope 主要覆盖查询与发送数据，如果依赖的管理类操作还没有对应 scope，就需要保留旧 API key 直到覆盖完整。

> 💡 **译注**：为什么「粗粒度角色」最终会伤害安全性？因为角色把「权限集合」和「资源范围」捆在一起，管理员想要更小的范围时，只能退而选择更大的角色——典型的权衡反转。更隐蔽的代价是可审计性：当出现一个 `editor-api-key` 时，你无法从名字或角色判断它到底能碰哪些 stack，事后追查泄漏影响面只能靠猜。显式 scope 加 realm 的价值正在于此，它把权限从「隐含在角色定义里」变成「写在策略上」，让最小权限从原则变成可执行、可检查的配置。
