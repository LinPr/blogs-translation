# Grafana Enterprise Logs 1.1 新特性：基于标签的访问控制

> 原文标题：What’s new in Grafana Enterprise Logs 1.1: Label-based access control
> 原文链接：https://grafana.com/blog/whats-new-in-grafana-enterprise-logs-1-1-label-based-access-control/
> 发布日期：2021-08-04

---

## 核心要点

- GEL 1.1 的核心特性是 label-based access control（LBAC）：通过标签选择器限制某个用户或令牌能查到哪些日志行，而不只是能进哪个租户。
- 配置方式是「在已有的 access policy 上追加 label policy」，与 Grafana Enterprise Metrics（GEM）里的 LBAC 用法一致，GEM 用户可以直接迁移心智模型。
- 过滤发生在 storage engine 层：不匹配的 chunk 在查询时被整体跳过，因此授权收紧反而让查询变快、所需硬件变少。
- 这个「概念很简单」的特性花了约五个月开发，主要成本在保证 label matcher 能沿 query path 完整传到每一个组件——任何一环把过滤丢掉，都会导致越权返回日志。
- 标签选择器的表达力强于 Loki 查询里的 stream selector：支持复杂逻辑表达式和正则，例如用 `secret!="true"` 排除敏感日志，或组合多个 selector 实现「可读 prod+dev，但 prod 里排除 secret=true」。
- Grafana Labs 自己的 billing 集群已在用这套过滤：同一份日志里按客户切分，展示 Customer 1 的账单时看不到 Customer 2 的数据。

## 导读

多租户日志系统里，租户边界往往划得太粗：同一家公司里，HR 的日志和支付的日志可能落在同一个 tenant 下，而 PII 就在里面。GEL 1.1 的 LBAC 把权限粒度从「租户」下沉到「标签」，用一组 label selector 决定一条日志行该不该被返回。本文交代了三件事：配置方式（access policy 上加 label policy）、实现位置（storage engine 层预先过滤 chunk，顺带省了 I/O），以及为什么这么「简单」的功能要写五个月——答案全在「过滤必须穿透每一跳」这个工程细节上。读完你能判断它是否适合你的合规场景，也知道配置时该盯住哪些地方。

---

今年 2 月，我们把 [Grafana Enterprise Logs（GEL）](https://grafana.com/products/enterprise/logs?pg=whats-new-in-grafana-enterprise-logs-1-1-label-based-access-control&plcmt=in-text)引入到 [Grafana Enterprise Stack](https://grafana.com/products/enterprise/?pg=whats-new-in-grafana-enterprise-logs-1-1-label-based-access-control&plcmt=in-text)（[介绍文章见此](https://grafana.com/blog/2021/02/17/introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution/?pg=whats-new-in-grafana-enterprise-logs-1-1-label-based-access-control&plcmt=in-text)）。GEL 为大型组织提供了一种新方式，用来摄取并查询其全量日志，同时避开其他方案带来的成本和运维复杂度。（演示视频见[这里](https://grafana.com/blog/2021/02/23/video-watch-this-first-look-demo-of-the-new-grafana-enterprise-logs/?pg=whats-new-in-grafana-enterprise-logs-1-1-label-based-access-control&plcmt=in-text)。）

我们刚刚发布了 GEL 1.1，其中一个关键特性就是[label-based access control](https://grafana.com/docs/enterprise-logs/latest/instance/lbac/?pg=whats-new-in-grafana-enterprise-logs-1-1-label-based-access-control&plcmt=in-text)（LBAC，基于标签的访问控制）。它属于 Grafana Labs 的一项更大努力——在我们所有产品中提供细粒度访问控制，让运维人员有多种手段来实现权限约束。

设想你有两个团队在用 GEL，你想把「谁能访问什么」区分开。有了 LBAC，就可以通过特定的标签要求，限制特定的人能查询哪些日志。当你有些日志文件不希望公司里所有人都能访问时（比如里面含个人身份信息 PII），这一点非常有用。

## 熟悉的配置方式

LBAC 是[我们在 Grafana Enterprise Metrics（GEM）里已经提供的特性](https://grafana.com/blog/2021/03/15/whats-new-in-grafana-enterprise-metrics-for-scaling-prometheus-enhanced-access-control-and-a-compactor-that-supports-650-million-active-series-and-beyond/?pg=whats-new-in-grafana-enterprise-logs-1-1-label-based-access-control&plcmt=in-text)，GEL 里的配置方式与之类似。配置一条基于标签的访问策略，只是在「给用户授予某个租户读权限」的 access policy 之上做扩展。

[GEL 插件](https://grafana.com/grafana/plugins/grafana-enterprise-logs-app/?pg=whats-new-in-grafana-enterprise-logs-1-1-label-based-access-control&plcmt=in-text)让配置变得简单，但对偏好 API 的客户，我们也提供了 API。

关于 LBAC 的使用方法，请看[文档页面](https://grafana.com/docs/enterprise-logs/latest/instance/lbac/?pg=whats-new-in-grafana-enterprise-logs-1-1-label-based-access-control&plcmt=in-text)。

## 底层是怎么实现的

当用户用 token 登录时，系统会取出该 token 对应 access policy 上的 label policy。这些策略规定了「带有某组特定标签的日志行是否应被包含」。随后 label policy 会被逐级传递给系统的所有组件——无论部署形态是微服务模式、单二进制，还是带 query frontend 的单二进制——直到抵达 storage engine。

在查询时，GEL 会把不匹配模式的日志 chunk 过滤掉，这样用户只能看到自己被授权查看的日志行。

下图是策略在这条链路上的传播位置：

![LBAC 查询路径：label policy 从 token 解析出来，穿透 query frontend / querier 抵达 storage engine，在那里按 chunk 粒度跳过不匹配的数据。](/images/posts/grafana/715-whats-new-in-grafana-enterprise-logs-1-1-label-based-access-control/01-lbac-query-path.svg)

LBAC 的一大好处是：因为加上了这层过滤，你要处理的数据比之前更少。用户不必遍历每一个 chunk，只遍历自己有权限访问的那些，剩下的额外过滤再放到 [Loki](https://grafana.com/oss/loki/?pg=whats-new-in-grafana-enterprise-logs-1-1-label-based-access-control&plcmt=in-text) 查询内部去做。

处理的数据更少，也意味着查询结果更快、执行查询所需的硬件更少。

## 克服的挑战

LBAC 的概念也许很好理解——它只是返回「某个标签匹配某个值」的那些数据——但这个特性花了大约五个月来开发。我们投入这些时间，是为了做严格的测试，确保 GEL 用户能够完全确信：当他们希望查询返回「某个标签等于某个值」的日志时，结果真的会那样。

我们遇到的最大挑战之一，是确保 label matcher 被正确地传递到 GEL 的每一个组件。如果过滤器在查询路径的任何一点被丢掉，就有返回你本想隐藏的日志行的风险。

> 💡 **译注**：这正是 LBAC 与「在 Loki 查询里加 stream selector」的本质区别。后者是**查询者自己写的**过滤条件，查询者可以随时改写；LBAC 是由**鉴权层解析出来、随请求强加下去**的约束，必须由每一个中间组件自愿携带。所以它的安全性不取决于查询语句长什么样，而取决于传播链路上有没有漏洞——这也是为什么五个月主要花在测试而不是编码上。

使用 LBAC 时有一点要记住：你指定「选择哪些标签」的方式非常灵活，这反过来也让理解它变得稍有难度。例如你可以写出复杂的逻辑表达式和正则表达式，来精确圈定要包含和排除的日志集合。这种事在 Loki 查询的 stream selector 里是做不到的。

要排除带有某个特定标签的日志，你可以创建一条 label policy，在创建 access policy 时加上 `secret!="true"` 选择器，从而排除所有 `secret=true` 的日志行。

你也可以用多个 selector 组合出一条策略：允许某人访问生产和开发环境，同时排除生产环境中 `secret=true` 的日志。

## 最后几点

Grafana Labs 已经在自己的 billing 集群里使用这类精细过滤。可以想见，账单信息是敏感的，所以我们用多个日志选择器来确保取到正确的数据集合——给 Customer 1 展示账单信息时，不会让他们看到属于 Customer 2 的信息。

这次就到这里——请期待下一次 GEL 更新的消息。在此期间，你可以[在文档里进一步了解 Grafana Enterprise Logs](https://grafana.com/docs/enterprise-logs/latest/?pg=whats-new-in-grafana-enterprise-logs-1-1-label-based-access-control&plcmt=in-text)，如果想试用，欢迎[联系我们](https://grafana.com/contact?about=grafana-enterprise-logs&pg=whats-new-in-grafana-enterprise-logs-1-1-label-based-access-control&plcmt=in-text)。

---

## 总结

- **权限粒度下沉是这类系统的必然演进**：先有租户隔离，再有标签级过滤，原因很现实——同租户内的 PII 无法靠租户边界保护。
- **LBAC 的收益是双向的**：既收紧了可见范围，又因为跳过无关 chunk 而降低了扫描量，安全与性能在这里不冲突。
- **适用边界**：LBAC 作用于日志行的标签集合，对「日志内容」本身不做内容级脱敏；如果一条日志行同时含可公开和不可公开的字段，需要先在设计上把它拆成不同标签或不同流。
- **配置上最需要小心的是选择器的语义**：支持正则和复杂逻辑表达式意味着表达力强，但也更容易写出与预期相反的策略，建议先用测试租户验证「该看见的看见了、不该看见的确实没返回」。
- **不要用查询语句兜底鉴权**：真正的隔离必须发生在 storage engine，靠 Loki 查询里的 selector 只是便利，不是安全边界。
- 一句话概括：LBAC 把「能不能看某条日志」从租户级的粗判断，变成了随请求一路携带到存储层的细过滤。
