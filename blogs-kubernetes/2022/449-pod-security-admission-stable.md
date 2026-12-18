# Kubernetes v1.25：Pod Security Admission 控制器转为 Stable

> 原文标题：Kubernetes v1.25: Pod Security Admission Controller in Stable
> 原文链接：https://kubernetes.io/blog/2022/08/25/pod-security-admission-stable/
> 发布日期：2022-08-25
> 原文作者：Tim Allclair (Google), Sam Stoelinga (Google)

---

## 核心要点

- 随 Kubernetes v1.25 发布，Pod Security Admission（PSA）转为 Stable，PodSecurityPolicy（PSP）被移除，v1.25 及之后不再提供 PSP 功能。
- PSA 用「给命名空间打标签」的方式落实预定义的 Pod Security Standards，策略由 K8s 社区维护，新的安全特性发布会自动反映到标准里。
- 自 v1.23 Beta 以来没有 API 变化，改动集中在体验：违规消息去重（同一能力不再被 Baseline 与 Restricted 各报一遍）、命名空间改动时的 warning 按相同违规聚合。
- Pod Security Standards 增加了对 Pod OS 字段的支持：显式把 `.spec.os.name` 设为 `windows` 时，Restricted 策略不再强制 Seccomp、`allowPrivilegeEscalation` 与丢弃 `ALL` capabilities 这三项 Linux 专属限制。
- 若集群里还有 v1.23 或更早的 kubelet（不识别 Pod OS 字段），应把 Restricted 策略的版本显式钉在 v1.25 之前，否则 Windows Pod 可能被误判。
- 配套迁移工具 `pspmigrator` 正在开发中，用于自动化部分迁移工作。

## 导读

这篇公告回答的是一个很实际的问题：PSP 被删掉之后，原来靠它兜底的那些约束该怎么继续生效。PSA 的思路是把"策略"从一堆可定制的对象换成三档社区维护的标准，绑定方式则从 RBAC 换成命名空间标签——代价是灵活性，收益是可用性。文章按"变与不变"组织：先说 Beta 到 Stable 之间只改了用户体验（消息去重、warning 聚合），再说标准本身因 Pod OS 字段而做了调整，最后给迁移路径。正在做 PSP 迁移的读者，注意第二节末尾那条关于 kubelet 版本的坑。

---

Kubernetes v1.25 的发布，标志着 Kubernetes 开箱即用的 Pod 安全控制迈过一个重要里程碑：Pod Security admission（PSA）转为 stable，而 Pod Security Policy（PSP）已被移除。
[PSP 在 Kubernetes v1.21 被弃用](https://kubernetes.io/blog/2021/04/06/podsecuritypolicy-deprecation-past-present-and-future/)，在 Kubernetes v1.25 及之后的版本中不再可用。

Pod Security admission 控制器取代 PodSecurityPolicy，只要给命名空间加一个标签，就能更轻松地强制执行预定义的 [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)。Pod Security Standards 由 K8s 社区维护，这意味着只要有新的、影响安全的 Kubernetes 特性引入，你就能自动获得更新后的安全策略。

下图是从创建请求到准入结果的判定链路：

![PSA 在准入阶段读取命名空间上的 pod-security 标签选定档位，再按 enforce / audit / warn 三种模式分别拒绝、记审计或返回 warning。](/images/posts/kubernetes/449-pod-security-admission-stable/01-admission-path.svg)

## 相比 Beta 有哪些新变化？

自 Kubernetes v1.23 进入 Beta 以来，Pod Security Admission 没有太大变化。重点一直放在改善用户体验上，同时继续保持较高的质量水位。

### 改进违规消息

我们改进了违规消息，让你看到[更少的重复消息](https://github.com/kubernetes/kubernetes/pull/107698)。例如，当 Baseline 与 Restricted 策略检查同一项 capability 时，你不再会收到下面这样的消息：

```
pods "admin-pod" is forbidden: violates PodSecurity "restricted:latest": non-default capabilities (container "admin" must not include "SYS_ADMIN" in securityContext.capabilities.add), unrestricted capabilities (container "admin" must not include "SYS_ADMIN" in securityContext.capabilities.add)
```

而是收到这样的消息：

```
pods "admin-pod" is forbidden: violates PodSecurity "restricted:latest": unrestricted capabilities (container "admin" must not include "SYS_ADMIN" in securityContext.capabilities.add)
```

> 💡 **译注**：这条改动的意义比看起来大。PSA 的 Restricted 档位是 Baseline 的**超集**，一次拒绝往往同时触发两档的检查，于是同一条违规被两个检查器各报一遍——报错里出现两段几乎一样的文字。对单个 Pod 来说只是看着啰嗦，但在 CI 里失败任务上千、或在对大量现有 Pod 做批量评估时，重复项会让"到底有几类问题"变得难以统计。去重之后，一条消息对应一个真实的违规类别，你才可能用日志聚合做趋势分析。这也是 PSA 从 Beta 转 Stable 时少数**会影响脚本解析**的改动之一。

### 改进命名空间警告

当你修改命名空间上的 `enforce` Pod Security 标签时，Pod Security admission 控制器会检查所有已存在的 Pod 是否有违规，并对不符合要求的 Pod 给出[警告](https://kubernetes.io/blog/2020/09/03/warnings/)。这些[警告现在会按相同的违规聚合](https://github.com/kubernetes/kubernetes/pull/105889)，让副本数很多的大型命名空间变得好管理得多。例如：

```
Warning: frontend-h23gf2: allowPrivilegeEscalation != false
Warning: myjob-g342hj (and 6 other pods): host namespaces, allowPrivilegeEscalation != false Warning: backend-j23h42 (and 1 other pod): non-default capabilities, unrestricted capabilities
```

此外，当你给一个[被配置为豁免](https://kubernetes.io/docs/concepts/security/pod-security-admission/#exemptions)的命名空间打上非 privileged 的标签时，现在会收到一条提醒：

```
Warning: namespace 'kube-system' is exempt from Pod Security, and the policy (enforce=baseline:latest) will be ignored
```

### Pod Security Standards 的变更

Pod Security admission 所强制执行的 [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)，已更新为支持新的 Pod OS 字段。在 v1.25 及之后，如果你使用 Restricted 策略，并且显式把 Pod 的 `.spec.os.name` 字段设为 `windows`，那么以下 Linux 专属限制将不再被要求：

- Seccomp——Pod 与容器安全上下文中的 `seccompProfile.type` 字段
- 提权——容器安全上下文中的 `allowPrivilegeEscalation` 字段
- Capabilities——容器 `capabilities` 字段中必须丢弃 `ALL` 的要求

在 Kubernetes v1.23 及更早版本中，kubelet 不会强制执行 Pod OS 字段。如果你的集群里包含运行 v1.23 或更早版本 kubelet 的节点，你应当显式地把 [Restricted 策略钉在](https://kubernetes.io/docs/concepts/security/pod-security-admission/#pod-security-admission-labels-for-namespaces) v1.25 之前的版本上。

> 💡 **译注**：这里是个容易踩的坑，成因是"检查方"和"执行方"版本不一致。准入控制器（在 API server 侧）已经理解 `.spec.os.name: windows`，会据此放宽三项 Linux 限制；但真正落实这些限制的是**节点上的 kubelet**。旧 kubelet 不认识这个字段，仍然按 Linux 的那套去校验 Windows Pod，结果就是 Pod 在准入阶段通过、却在节点上被拒绝调度或运行异常。所以钉版本号（例如 `restricted:v1.24`）实际上是在告诉准入控制器"按老规矩来，别替我放宽"，让两侧的判断保持一致。

## 从 PodSecurityPolicy 迁移到 Pod Security admission 控制器

关于如何从 PodSecurityPolicy 迁移到 Pod Security admission 控制器，以及如何选择迁移策略，请参阅[迁移指南](https://kubernetes.io/docs/tasks/configure-pod-container/migrate-from-psp/)。
我们还在开发一个名为 [pspmigrator](https://github.com/kubernetes-sigs/pspmigrator) 的工具，用来自动化迁移过程中的一部分工作。

在即将举行的 KubeCon 2022 NA 上，我们会在演讲 [*Migrating from Pod Security Policy*](https://sched.co/182Jx) 中更详细地讨论 PSP 迁移。可以用 [KubeCon NA 日程](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/program/schedule/)了解更多。

---

## 总结

- **PSA 的核心是把策略标准化**：不是让每个集群自己设计策略对象，而是提供 Privileged / Baseline / Restricted 三档由社区维护的标准，绑定粒度是命名空间标签（`pod-security.kubernetes.io/enforce` 等）。
- **Beta → Stable 无 API 变化**，但违规消息去重与 warning 聚合这两项改动会影响日志解析和批量评估脚本，升级时要重跑一次相关工具。
- **`enforce` / `audit` / `warn` 三种模式可以并存**：这是 PSA 相比 PSP 最实质的改进——先在 `warn` 或 `audit` 下观察一段时间，确认没有意外拒绝，再切到 `enforce`，不必一次性全量上线。
- **Pod OS 字段让 Windows 工作负载不再被误伤**：显式声明 `windows` 后，三项 Linux 专属限制自动豁免；但前提是节点 kubelet 也认识这个字段。
- **版本钉定是跨版本集群的必备动作**：混合版本集群里，把策略版本钉到 v1.25 之前，能避免准入侧放宽、执行侧收紧的不一致。
- 一句话：PSP 的教训是"能渐进收紧比能精细表达更重要"，PSA 的设计正是围绕这一点重做的。
