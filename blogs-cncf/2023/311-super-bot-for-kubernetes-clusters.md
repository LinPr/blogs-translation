# 面向 Kubernetes 集群的超级机器人

> 原文标题：Super bot for Kubernetes clusters
> 原文链接：https://www.cncf.io/blog/2023/02/14/super-bot-for-kubernetes-clusters/
> 发布日期：2023-02-14

---

## 核心要点

- 现有机器人大多只是「入站 Webhook 的接收器」，只做单向通知；作者要的是一台同时具备事件监控、实时通知、命令调试与健康检查的「一站式」机器人。
- 该机器人的后端以开源方式实现并部署在 Kubernetes 集群内，通过 Kubernetes API Server 监听事件，转推到 Slack 或 Mattermost，同时读取用户命令并回传执行结果。
- 支持 18 类 Kubernetes 资源（含 secret、configmap、clusterrole 等）与 11 个调试命令（get、top、describe、logs、version、auth、diff 等），另有通知开关、多集群 ping、过滤器开关等自有命令。
- 实测场景：Helm 安装后端、ping 返回 pong、检查控制面组件状态与 Pod CPU/内存、跟踪 deployment 与 statefulset 的自动更新通知。
- 用 ChaosMonkey 随机杀掉某命名空间的 MySQL Pod，机器人在 2 秒内推送了 Pod 被删除并重建的通知，顺带验证了 MySQL 服务的韧性。
- 作者判断这类能力的下一步是「闭环自动化」：不只通知与排障，还能对告警自动执行纠正动作。

## 导读

这是一篇来自 IBM 团队的使用手记，主角不是某个新项目，而是一类常被低估的工具：把 Kubernetes 的运维界面搬进聊天窗口的机器人。作者从 SRE/DevOps 的日常痛点出发——通知要单独接一套、排障要另外开一个终端、多个集群要来回切上下文——然后逐条验证一台机器人能不能把这些事合并成一件。文中给了完整的资源与命令支持清单、一次真实的混沌工程演练，以及一份相当满意的实测结论：它确实让「随时随地排障」变成了日常。读完你会知道这类工具适合放在运维体系的哪个位置，以及把运维入口搬进聊天窗口会引入哪些新的风险。

---

## 一站式消息机器人：随时随地的监控、通知与排障

机器人已经陪伴人类有一段时间了，用途五花八门。最常见的是通过 Incoming Webhooks 做通知接收方——而这种方式已经过时了。

然而，我们需要一台专为 Kubernetes 设计的「超级机器人」，作为满足所有需求的一站式入口。它应当现代、基于开源技术（机器人的后端就是），而且不只用于通知。它也不应该是多个机器人，一个任务一个机器人、分散在不同的地方（频道）里。

在考虑了几个选项之后，我们遇到了某知名消息平台上某个应用提供的机器人。当我们熟悉了它的能力后，它直接把我们折服了（后面你会看到原因），于是我们称它为「超级机器人」。这台机器人能监控 Kubernetes 集群上的事件并实时通知用户。它还允许调试 Kubernetes 集群，并支持健康检查，例如集群健康、连通性等——并且可以跨多个 Kubernetes 集群（公有云与私有云皆有）。

作为 SRE/DevOps 角色，我们考察了这台机器人到底意味着什么。

### 架构

先快速看一下它的架构，以及它支持哪些 Kubernetes 资源和命令。

下图（高层架构）展示了这条链路：它把监控、通知与执行所需的技术集成在了一起——这正是我们称它为「超级机器人」的原因。它可以同时支持多个 Kubernetes 集群，公有云和私有云都行。

后端与 Kubernetes API Server 通信以监控 Kubernetes 事件（注意，它关注的是 events），并把它们转发到 Slack（或 Mattermost）这类通信媒介。它同时读取用户的消息（命令），并据此发送响应（输出）。后端安装在 Kubernetes 集群上。

{{< figure src="/images/posts/cncf/311-super-bot-for-kubernetes-clusters/01-architecture.svg"
    caption="Super Bot 的消息与命令闭环：① 后端 watch 集群事件 → ② 推送到聊天频道；③ 人在频道里发命令 → ④ 后端代为执行调试命令并回传输出。" >}}

- **它支持以下 Kubernetes 资源**：Pod、node、service、namespace、replicationcontroller、persistentvolume、persistentvolumeclaim、secret、configmap、deployment、daemonset、replicaset、ingress、job、role、rolebinding、clusterrole、clusterrolebinding。

- **它支持以下 Kubernetes（调试）命令**：get、top、cluster-info、describe、explain、logs、version、auth、api-resources、api-versions、diff。

- **它还支持以下机器人自有命令，以满足用户的选择**：notifier [stop/start/status/showconfig]、ping –clustername <clustername>、filters list [enable/disable] <filtername>。

> 💡 **译注**：注意这份支持清单里同时出现了 `secret` 和 `clusterrolebinding`。这意味着机器人的 ServiceAccount 必须被授予**读全部命名空间的敏感资源**的权限，而它的「认证边界」其实是聊天频道的成员列表——谁能进这个频道，谁就能读集群里的 Secret。这是把运维入口搬进 IM 时最需要想清楚的一件事：机器人不该用 cluster-admin，应当按最小权限单独建 Role/RoleBinding，并把频道访问控制与集群 RBAC 对齐；否则零信任的另一端就出现了一个用人名和邀请链接做验证的后门。

### 使用场景

现在我们来搭起这台机器人，考察几个用例以理解它的能力。

- 首先是安装与配置：机器人在测试用消息平台上安装配置，其后端通过 Helm 装在 OpenShift 集群上。

- 执行一条命令检查机器人与 OpenShift 集群的连通性。它对 ping 回应了 pong。
- 执行若干调试命令检查 OpenShift 集群状态，例如组件状态，控制面中 scheduler、controller-manager、etcd 等组件的状态，以及给定命名空间里 Pod 的状态。
- 检查每个 Pod 的 CPU、内存消耗。
- 检查某个 deployment 的详情（例如 Apache httpd）。
- 当集群里的某个 deployment 被自动、内部地更新时，以及 statefulset 被自动更新时，机器人都实时给出了通知。
- 接下来，我们做了一点混沌工程（属于 SRE 实践的一部分）：运行我们自己设计的某个 ChaosMonkey，只针对（某命名空间内的）MySQL Pod 进行打击或杀死。虽然它们的设计目的是随机制造混乱以测试/提升可靠性，我们触发这次 Chaos 是为了测试超级机器人的响应。
- 为 OpenShift 集群触发 ChaosMonkey 后，机器人通知了 MySQL Pod 在 OpenShift 集群的 chaos 命名空间中被删除并重建——全程只用了极短时间（实测 2 秒）。
- 这样一来，我们也顺带测试了 MySQL 服务的韧性与可靠性。当然，机器人本身「按预期发出通知」这项能力也得到了检验。

## 使用小结

作为 DevOps 与 SRE 角色，我们对这次体验相当满意。这台机器人可以跑在多个 Kubernetes 集群上（我们试了两个 OpenShift 集群）。机器人的后端是开源的，有社区的力量支撑——这很棒。

确实，有了这台机器人，我们可以在任何地方、任何时间排障。它在多个意义上确实是一站式的机器人，能照看 Kubernetes 集群的各种需求：事件监控、通知、调试、执行健康检查、测试可靠性，全都在极短时间内、实时完成。它的能力还可以进一步扩展，为任何纠正动作实现闭环自动化。我们也可以按自己的选择停止/启动通知。

最重要的是，它带来了新的工作方式。

*免责声明：本文所表达的观点仅代表个人。*

---

## 总结

- **它解决的是「入口分散」而不是「能力缺失」**：通知、排障、健康检查原本各有一套工具与终端，合并进聊天窗口的价值在于把「切换上下文的成本」压掉，尤其在值班时手机上没有 kubeconfig 的场景。
- **事件监控 + 命令执行合在一处，才叫一站式**：单向通知机器人只能告诉你「出事了」，能回一条 `describe`/`logs` 才能让你当场判断「要不要现在起来处理」。
- **2 秒的通知延迟是这类工具的水位线**：它靠订阅事件流而不是轮询来获知变化，所以 Pod 被杀、重建能在秒级推送到人眼前；一旦延迟掉到分钟级，值班体验会完全不同。
- **混沌演练顺手验证了两件事**：MySQL 服务的韧性，以及机器人的通知链路。把通知能力也当作被测对象，是 SRE 实践中常被忽略的一环。
- **权限是这个方案最大的风险面**：支持 `secret` 与 `clusterrolebinding` 意味着后端 ServiceAccount 权限很高，而真正的准入控制退化成了「谁在频道里」。上线前必须做 RBAC 最小化与频道成员治理。
- **它的下一站是闭环自动化**：从「通知 + 人工执行」走向「告警 → 自动纠正动作」，这也是所有聊天运维机器人共同的演进方向。
