# 在 Kubernetes 上给数据库做 RBAC：来自真实环境的实践示例

> 原文标题：Applying RBAC to databases on Kubernetes: Practical, real-world examples
> 原文链接：https://www.cncf.io/blog/2025/10/21/applying-rbac-to-databases-on-kubernetes-practical-real-world-examples/
> 发布日期：2025-10-21

---

## 核心要点

- Kubernetes 原生 RBAC 只管到 Pod、Node、CRD 这类集群资源，像「创建数据库集群」「删除备份」这种业务动作需要在应用层再加一层 RBAC；Percona Everest 和 ArgoCD 都是这个模式。
- Everest 把策略存在系统命名空间的 `everest-rbac` ConfigMap 里，用 CSV 表达：`p` 行是「某角色对某资源能做某动作」，`g` 行是「把某个用户绑到某个角色」。
- 一条 `p` 行由四个字段组成：角色、资源类型、动作（`read` / `create` / `update` / `delete` / `*`）、作用域（`namespace-a`、`namespace-a/*`、`*/*`）。
- 文章给出三类典型角色：命名空间管理员（在自己 namespace 内全权）、只读用户（跨全部 namespace 可见，但看不到敏感凭据）、受限 DBA（数据库与备份可写，备份存储和监控只读）。
- 策略上线前先 `everestctl settings rbac validate` 校验语法，再用 `everestctl settings rbac can` 以某个用户的视角试算具体动作，避免「配了但没生效」。
- 授权检查发生在**每一次**受保护操作上，而不是登录时算一次，因此改完策略立即生效。

## 导读

数据库是有状态工作负载里最敏感的一类：它同时握着业务数据、备份和连接凭据，一旦权限给宽了，误删一个集群或者泄露一份凭据都不是「重启一下」能解决的。这篇文章以开源数据库管理平台 Percona Everest 为例，把 Kubernetes 上的「平台层 RBAC」拆开讲清楚——它和 Kubernetes 原生 RBAC 是什么关系、策略文件长什么样、怎么给开发者 / DBA / 运维分配恰到好处的权限。文中的策略示例可以直接改名字套用，验证与试算命令也能马上在手头的 Everest 环境里跑。

---

## 引言

[基于角色的访问控制](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)（Role-Based Access Control，RBAC）是云原生平台上最重要的安全能力之一。它决定了**在 Kubernetes 集群里谁能做什么**，帮助团队把正确的权限交给正确的人，让系统更安全，也让权限本身易于维护。

本文讲的是如何用 RBAC 安全、有效地管理 Kubernetes 上的数据库工作负载。以 Percona Everest 为例，演示怎么为开发者、DBA 和运维分别设计角色，并给出逐条的策略写法和最佳实践。

在 Kubernetes 生态里，RBAC 通常是在 Pod、Node 或集群级资源的语境下被讨论的，而**一旦涉及有状态工作负载、尤其是数据库，RBAC 就变得更加关键**。数据库承载着敏感数据、备份和凭据，所以你会希望开发者、DBA 和运维各自拥有恰当的访问级别——不多也不少。本文拿**一个跑在 Kubernetes 上的数据库管理平台**作案例，串讲 RBAC 的概念。具体来说，我用的是 [Percona Everest](https://github.com/percona/everest)，一个在 Kubernetes 上运行和管理数据库的开源平台。Everest 提供 UI、CLI 和 API 来创建和管理 **PostgreSQL**、**MongoDB** 与 **MySQL** 集群。示例用的是 Everest 的 RBAC，但其中的原则适用于任何 Kubernetes 数据库平台。

> 说明：Kubernetes 本身已经内置 RBAC，用来管理对 Pod、Node 等集群资源的访问。像 Percona Everest 这样的平台会在此基础上再叠一层自己的 RBAC，专门管数据库相关的动作（集群、备份、恢复），本文关注的是后面这一层。

> 💡 **译注**：为什么要多这一层？因为 Kubernetes 眼里的「创建 PostgreSQL 集群」只是「在 namespace 里创建一个自定义资源」，它没有「备份」「恢复」「查看凭据」这些业务语义，也无法表达「能建集群、能备份、但不能改备份存储」这种粒度。更关键的是，平台的普通用户不该拿到 kubeconfig——他们只应通过 UI/API 触达一组被明确允许的业务动作。

## 为什么管理数据库需要 RBAC

数据库跑在 Kubernetes 上时，RBAC 让访问控制既安全又简单。具体体现在：

- 只有被授权的用户才能做创建集群、删除备份这类变更操作。
- 开发者可以看日志，但不会顺手把数据库 drop 掉。
- 权限只需定义一次，就能在所有工作负载上一致地套用。

## 基于 Kubernetes 的平台里 RBAC 如何工作

大多数平台遵循同一条工作流：

1. 用户发起请求（例如创建一个 PostgreSQL 集群）。
2. 平台拿这个请求去比对 **RBAC 策略文件**（通常放在 ConfigMap 或数据库里）。
3. 如果角色允许该动作，请求继续；否则请求被拦下，返回一个授权错误。

这些检查在*每一次*有人尝试执行受保护动作时都会发生，而不只是在登录时。这样一旦 RBAC 规则变了，变更立刻生效。

下图就是这个校验流程：

{{< figure src="/images/posts/cncf/1328-applying-rbac-to-databases-on-kubernetes-practical-real-world-examples/01-request-check.svg"
    caption="平台层 RBAC 的请求校验：用户动作先与 CSV 策略比对，命中即放行，否则返回授权错误；检查发生在每次请求，而非登录时。" >}}

## 启用 RBAC

策略要生效，通常得先在平台层面打开 RBAC。多数跑在 Kubernetes 上的数据库平台都提供了简单的方式。

以 Percona Everest 为例，可以这样启用 RBAC：

```yaml
rbac:
  enabled: true
```

一旦 RBAC 被启用，平台就开始按策略文件里的规则执行。

## 为什么 Everest 要自带一层 RBAC？

这里回答很多人会问的问题：为什么还要再加一层 RBAC？

Kubernetes 已经提供了[原生 RBAC 系统](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)来控制对集群资源的访问，但许多**构建在 Kubernetes 之上的平台**会在应用层再加一层 RBAC。这一层管的是用户通过平台的界面、API 或 CLI 能做什么——创建、备份、删除数据库集群——而不需要把 Kubernetes 集群本身的直接访问权授予用户。

这种做法更安全，用户只拿到真正需要的那部分权限。它在云原生项目里是个常见模式：[Percona Everest](https://docs.percona.com/everest/administer/rbac.html?h=rbac) 和 [ArgoCD](https://argo-cd.readthedocs.io/en/stable/operator-manual/rbac/) 都用额外一层 RBAC 在应用层管理用户动作，而 Kubernetes RBAC 继续保护集群及其资源。

{{< figure src="/images/posts/cncf/1328-applying-rbac-to-databases-on-kubernetes-practical-real-world-examples/02-two-layers.svg"
    caption="两层 RBAC 的分工：平台层决定用户能通过 UI/CLI/API 做哪些业务动作，Kubernetes 原生 RBAC 决定平台自身的 ServiceAccount 能碰哪些集群资源。" >}}

## 拆开 RBAC 策略（Everest 示例）

在 **Percona Everest** 里，RBAC 规则存在系统命名空间的 ConfigMap（`everest-rbac`）中。策略用简单的 CSV 格式定义：

```csv
p, role:readonly, database-clusters, read, */*
g, alice, role:readonly
```

- **p** → 策略规则（某个角色能对某个资源做什么）。
- **g** → 分组规则（把某个用户绑到某个角色）。

这个例子里，`role:readonly` 角色可以读取所有命名空间里的数据库集群，用户 Alice 被绑到了这个角色上。

一条典型的 RBAC 策略包含四个部分：

```csv
p, <role>, <resource-type>, <action>, <resource-scope>
```

- **角色（Role）→** 例如 `role:readonly`、`role:dbadmin`。
- **资源类型（Resource type）→** 例如 `namespaces`、`database-clusters`、`backups`。
- **动作（Action）→** `read`、`create`、`update`、`delete`（`*` 表示全部）。
- **作用域（Scope）→** 单个命名空间、所有命名空间，或某个具体对象。

例子：

```csv
p, role:dbadmin, backup-storages, delete, */*
```

意思是 `dbadmin` 角色可以跨所有命名空间删除备份存储。

## 实践中常见的几类 RBAC 角色

不同团队需要不同的访问级别。下面是 Kubernetes 数据库环境里几个简单的 **RBAC 示例**。

### 示例 1：命名空间管理员

下面是一个名为 `namespace-a` 的命名空间的策略：

```csv
p, role:namespace-a-admin, namespaces, *, namespace-a
p, role:namespace-a-admin, database-engines, *, namespace-a/*
p, role:namespace-a-admin, database-clusters, *, namespace-a/*
p, role:namespace-a-admin, database-cluster-backups, *, namespace-a/*
p, role:namespace-a-admin, database-cluster-restores, *, namespace-a/*
p, role:namespace-a-admin, database-cluster-credentials, *, namespace-a/*
p, role:namespace-a-admin, backup-storages, *, namespace-a/*
p, role:namespace-a-admin, monitoring-instances, *, namespace-a/*
```

合起来看，这个角色可以：

- 创建和管理数据库集群
- 处理备份与恢复
- 管理凭据和存储
- 配置监控

……但**只在 `namespace-a` 内**。现在把这个角色分配给一个叫 Alice 的用户：

```csv
g, alice, role:namespace-a-admin
```

这意味着 Alice 可以完全管理她自己命名空间里的所有东西，而不会影响其他命名空间。

![Percona Everest 界面：alice 用户，角色 namespace-a-admin](https://www.cncf.io/wp-content/uploads/2025/10/Screenshot-2025-10-17-at-3.12.54-PM.jpg)

这张 Everest UI 截图里，Alice 持有 `namespace-a-admin` 角色。她可以在 `namespace-a` 里创建、恢复、删除数据库，但碰不到其他命名空间的资源。

### 示例 2：只读用户

不是每个团队成员都需要完整控制权。有时候人只需要看现在发生了什么，而不必承担改坏东西的风险。只读角色就是干这个的。

只读用户可以：

- 查看集群、备份和监控设置。
- 安全地浏览资源。
- 界面上永远看不到编辑和删除按钮。

这个角色特别适合：

- 需要为合规审计保留可见性的审计员。
- 只需要看日志或集群状态的开发者。
- 需要了解情况但不做变更的团队成员。

```csv
p, role:readonly, namespaces, read, *
p, role:readonly, database-engines, read, */*
p, role:readonly, database-clusters, read, */*
p, role:readonly, database-cluster-backups, read, */*
p, role:readonly, database-cluster-restores, read, */*
p, role:readonly, backup-storages, read, */*
p, role:readonly, monitoring-instances, read, */*
```

现在把这个角色分配给一个叫 Bob 的用户：

```csv
g, bob, role:readonly
```

Bob 登录后可以浏览所有命名空间下的集群、备份和监控设置，但是：

- 编辑和删除按钮不会对他显示。
- 他也看不到敏感的数据库凭据。

这样 Bob 拿到了需要的可见性，又不至于把东西弄坏。

![Percona Everest 界面：bob 用户，只读角色](https://www.cncf.io/wp-content/uploads/2025/10/Screenshot-2025-10-17-at-3.14.43-PM.jpg)

### 示例 3：带约束的数据库管理员

最后一个例子关于数据库管理员（DBA）。有时候我们需要比较强的控制权，但又不能太强。在这个角色里，DBA 可以：

- 完全控制集群和凭据。
- 对备份存储和监控只有查看（只读）权限。

这样 DBA 能安全管理数据库，又不会误改基础设施。策略长这样：

```csv
p, role:dbadmin, namespaces, *, *
p, role:dbadmin, database-engines, read, */*
p, role:dbadmin, database-clusters, *, */*
p, role:dbadmin, database-cluster-backups, *, */*
p, role:dbadmin, database-cluster-restores, *, */*
p, role:dbadmin, database-cluster-credentials, read, */*
p, role:dbadmin, backup-storages, read, */*
p, role:dbadmin, monitoring-instances, read, */*
```

现在把这个角色分配给一个叫 Carol 的用户：

```csv
g, carol, role:dbadmin
```

Carol 登录后可以：

- 创建或删除数据库集群
- 管理备份、恢复
- 查看凭据

……但如果她尝试编辑备份存储或监控设置，那些选项是灰的。

## 校验与测试策略

在正式应用 RBAC 规则之前，先确认它们确实按预期工作，这一点很重要。有两个关键步骤：

- 确认语法正确 **→** 资源名和动作必须存在且合法。
- 测试用户能做什么 **→** 问出这类问题：「这个用户能创建集群吗？能删除备份吗？」

在我们示例平台 Percona Everest 里，可以在应用之前先用一条简单命令校验 RBAC 策略：

```bash
everestctl settings rbac validate --policy-file ./policy-good.csv
```

合法策略示例：

```csv
p, role:readonly, namespaces, read, *
p, role:readonly, database-clusters, read, */*
g, alice, role:readonly
g, admin, role:admin
```

非法策略示例：

```csv
p, role:badrole, non-existent-resource, read, *
g, alice, role:badrole
```

先校验能避免踩到拼写错误、资源不存在、角色不存在这类坑。

我们也可以测试权限，确认用户拿到了正确的访问级别。比如 Alice 如果只有只读权限，她就不应该能创建数据库集群。

```bash
everestctl settings rbac can alice create database-clusters '*'
# Output: No

everestctl settings rbac can admin create database-clusters '*'
# Output: Yes
```

在这个例子里：

- 只读权限的 Alice 无法创建集群。
- admin 用户按预期可以创建集群。

## 有状态工作负载的 RBAC 最佳实践

1. 只给用户需要的权限，确有需要再扩。
2. 有些动作互相依赖：例如授予 `create` 通常还需要 `read`。
3. 用命名空间级角色，让错误的影响范围被限制在某个团队的命名空间内。
4. 用校验工具抓住拼写错误和缺失的资源，参见 [Pod 校验示例](https://docs.percona.com/everest/administer/rbac.html#validate-your-rbac-policy)。
5. 以用户身份模拟动作来测试角色，确认策略确实按预期生效。

## 结论

[RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/) 不只是一个常见的 Kubernetes 特性，它还是云原生团队的一种**责任共担模型**。认真设计角色和作用域，才能搭出对生产负载更安全、在规模上更易运维、对误操作和恶意行为更有韧性的平台。Kubernetes 已经内置了 RBAC；关键在于把它有效地用到数据库和其他有状态工作负载上。想深入的话，可以看 CNCF 关于 [Kubernetes RBAC](https://www.cncf.io/?s=RBAC) 的资料，或者到 [CNCF 最终用户社区](https://www.cncf.io/enduser/)分享你的做法，向别人学习。这些分享会反过来塑造整个云原生生态的安全与访问模式。

---

## 总结

- **两层，而不是一层。** Kubernetes RBAC 保护集群资源，平台层 RBAC 描述业务动作。把两者混为一谈，要么给用户发了不该发的 kubeconfig，要么造出「什么都能干」的超级角色。
- **策略就是四元组。** 角色、资源类型、动作、作用域，缺一不可。作用域写 `namespace-a/*` 而不是 `*/*`，是把爆炸半径限制在单个团队的最低成本手段。
- **默认最小权限，按需扩张。** 文中三个角色（namespace 管理员、只读、受限 DBA）覆盖了大多数团队形态；先给只读，等出现明确的变更需求再升级，比事后收权容易得多。
- **上线前校验、上线后试算。** `validate` 抓语法与不存在的资源，`can` 抓语义——「策略看起来对」和「这个用户真的能做这件事」是两回事，尤其当 `create` 依赖 `read` 时。
- **边界在哪。** 这套示例来自 Everest，字段名（`database-clusters`、`backup-storages`）是它自己的资源模型；换平台时要按对方暴露的资源与动作重新映射，但「每次请求都校验、角色绑定与策略分离」的设计可以照搬。

一句话：RBAC 的难点从来不是记住 `p` 和 `g` 两行的区别，而是想清楚每个角色「不该」拥有什么。
