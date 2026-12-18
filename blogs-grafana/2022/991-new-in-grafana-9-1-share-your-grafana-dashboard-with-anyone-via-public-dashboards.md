# Grafana 9.1 新特性：用 public dashboards 把 Grafana 仪表盘分享给任何人

> 原文标题：New in Grafana 9.1: Share your Grafana dashboard with anyone via public dashboards
> 原文链接：https://grafana.com/blog/new-in-grafana-9-1-share-your-grafana-dashboard-with-anyone-via-public-dashboards/
> 发布日期：2022-08-18

---

## 核心要点

- Grafana 9.1 引入 **public dashboards**：可以把仪表盘分享给不属于你 Grafana 组织的外部人员，对方打开的是一个只读 kiosk 视图。
- 它填补的是旧方案的空缺：此前只能发**一次性 snapshot**，或者干脆**关掉整个实例的鉴权**——两者都拿不到「安全 + 数据实时」的组合。
- 9.1 里该功能是 **alpha**，需要在配置文件里打开 feature toggle；**Grafana Cloud** 上则要联系 support 开启。
- 安全模型的关键差异在查询侧：常规路径下查询由**前端构造**，public dashboards 只用数据库里存的原始查询并在**后端执行**，因此外部用户无法对数据源注入任意查询。
- 性能风险是反过来的：热门仪表盘会给数据源带来超出预期的流量，可用 **Grafana Enterprise / Grafana Cloud Pro 及以上**的 query caching 与限流来缓解。
- 已知限制包括不能使用模板变量、不能按邮箱定向分享、每个仪表盘只能有一份公开配置；官方规划中的能力还包括统一的公开仪表盘管理页。

## 导读

这是一篇产品发布说明，讲的是一个被压抑很久的需求：把 Grafana 仪表盘给外部人看。过去的两种变通都很糟糕——snapshot 是死的，关鉴权则是把整个实例的门打开。public dashboards 的做法是把「查询从哪来、在哪执行」这件事重新定了一次：前端不再为外部访问者拼查询，改用库里存的原始查询在后端跑。理解了这条，你就同时理解了它为什么算「安全」以及它的限制从哪来：不支持模板变量、不支持按邮箱分享，都是这个模型的直接后果。部署在 Grafana Cloud 上的话，还要额外留意 query caching 与限流，因为公开意味着流量不再受登录约束。

---

我们很高兴地宣布 Grafana 9.1 里一项一直在做的新特性正式上线：public dashboards 🎉。[public dashboards 特性](https://grafana.com/docs/grafana/next/dashboards/dashboard-public/?pg=blog&plcmt=body-txt)允许你把 Grafana 仪表盘分享给任何人，即使对方不属于你的 Grafana 组织。

从历史上看，要把仪表盘分享到外部，只有两种方式：拍一张一次性快照 📸，或者关掉整个 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt) 实例的所有鉴权 😬。两种方式都能用，但它们在分享与协作能力上留下了一个很大的缺口：缺少一种既安全、数据又是最新的仪表盘分享方式。

从 [Grafana 9.1](https://grafana.com/blog/2022/08/16/grafana-9.1-release/?pg=blog&plcmt=body-txt) 开始，public dashboards 是一个 alpha 特性，必须通过 feature toggle 打开。（在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 上，你需要联系 support 来启用该特性。）

启用之后，仪表盘的分享菜单（位于任意仪表盘左上角）里会多出一个选项，让你把仪表盘设为公开。这会给你一个链接，你可以分享给任何人；对方打开后看到的是你仪表盘当前实时版本的只读 kiosk 视图。

## 安全地分享你的 Grafana 仪表盘

把 [Grafana 仪表盘](https://grafana.com/blog/2022/06/06/grafana-dashboards-a-complete-guide-to-all-the-different-types-you-can-build/?pg=blog&plcmt=body-txt)分享给全世界时，有一些安全和性能上的考量。默认情况下，Grafana 会先在**前端**构造查询，再把查询发给数据源。这意味着这些查询在浏览器里是可以被修改的。对已认证用户来说，这个风险很小，因为查的是你自己的数据。而在 public dashboards 里，我们只使用数据库里存放的、来自原始仪表盘的查询，并在**后端**执行它们。这就防止了 Grafana 实例之外的恶意用户对你的数据源执行任意查询。

下图对比两条路径在「查询由谁构造、在哪执行」上的差别：

![公开分享的安全性来自把查询的构造与执行收回后端：外部访问者只能触发仪表盘里已存好的查询，而不能自己拼一条。](/images/posts/grafana/991-new-in-grafana-9-1-share-your-grafana-dashboard-with-anyone-via-public-dashboards/01-query-execution.svg)

> 💡 **译注**：为什么「后端执行存好的查询」这一条能同时解释功能和安全边界？因为仪表盘里的查询是面板配置的一部分，本身就存在数据库里；常规路径之所以要在前端拼装，是为了支持模板变量、时间范围等运行时输入——这些值必须由浏览器提交。public dashboards 干脆放弃这类输入，只跑原样查询，于是外部用户能影响的东西只剩时间范围之类有限参数。代价也很直接：模板变量暂不支持、不能按邮箱定向分享、每个仪表盘只能有一份公开配置，这些都是「不接受前端输入」换来的。

也许你做了一个非常受欢迎的仪表盘？那很好！但要记住，这可能给你的数据源带来超出预期的流量。为缓解这一点，public dashboards 可以受益于 [query caching](https://grafana.com/docs/grafana/latest/enterprise/query-caching/?pg=blog&plcmt=body-txt) 和限流特性，这两项在 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 以及 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 的 Pro 和 Advanced 账号中可用。

## 公开 Grafana 仪表盘：alpha 之后

public dashboards 目前是 alpha 特性。这意味着什么？意味着我们相信现在提供的东西已经达到了用户「最低可爱产品」的水准 🧡，但我们仍在探索哪些额外特性对用户真正有意义。如果你觉得某些特性会有帮助，我们很想听。请在 public dashboards 的 [GitHub discussion](https://github.com/grafana/grafana/discussions/49253) 里告诉我们。

好消息是，我们已经计划加入很多有用的特性。坏消息是，任何 alpha 特性在初期都可能有些磕绊。我们正在考虑的未来附加能力包括：

- 允许使用模板变量
- 按指定邮箱分享
- 每个仪表盘可以有多份公开仪表盘配置
- 新增管理页，统一管理所有公开仪表盘

关于如何启用该特性以及它当前的限制，详见 [public dashboards 文档](https://grafana.com/docs/grafana/next/dashboards/dashboard-public/?pg=blog&plcmt=body-txt)。

我们很期待看到你把哪些 Grafana 仪表盘分享给世界！

---

## 总结

- **它解决的是「安全 + 实时」这个组合**：snapshot 实时性差、关鉴权不安全，public dashboards 给的是随时反映当前数据、但对外只读的链接。
- **9.1 的门槛是 feature toggle**：自建实例改配置文件打开；Grafana Cloud 用户必须联系 support，不能自助开启。
- **安全性建立在查询模型上，而不是权限系统上**：外部访问者触发的是库里存的原始查询、在后端执行，因此没有拼装任意 PromQL/LogQL 的入口。
- **公开就等于承受不受控流量**：一旦链接流出，请求量不再受登录约束；热门仪表盘要配 query caching 和限流，而这两项属于 Enterprise 或 Cloud Pro/Advanced。
- **alpha 的限制值得提前知道**：模板变量暂不支持、每个仪表盘只有一份公开配置、没有统一的公开仪表盘管理页——如果你的分享方案依赖模板变量，现在还不合适。
