# 在 EKS 上部署、运维与迁移生产环境的 n8n

> 原文标题：Deploying, maintaining, and migrating production n8n on EKS
> 原文链接：https://www.cncf.io/blog/2026/10/16/deploying-maintaining-and-migrating-production-n8n-on-eks/
> 发布日期：2026-10-16
> 原文作者：Husne Ozmen（Fairwinds）

---

## 核心要点

- n8n 从 demo 到生产要补的不是一星半点：queue mode、独立 worker、独立 webhook processor、PostgreSQL、Redis、S3、外部密钥、ingress 分流，以及一份能保住 workflow 历史的升级方案。
- 从社区 chart 迁到官方 chart 的动因不是功能缺失，而是「维护不受支持的本地补丁越来越难自证合理」，官方 chart 有持续维护与社区支持。
- 迁移真正的架构冲突只有一处：官方 chart 把 main 当 Deployment + 单一共享 PVC，而 AWS gp3 是 ReadWriteOnce，无法跨节点挂到多个 main pod，所以原地 `helm upgrade` 不可行，只能整机切换。
- 关键决策是「关掉 main 的持久化」：盘上没有任何必须保留的状态——PostgreSQL 存 workflow 与执行数据、Redis 存队列、S3 存文件、Secrets Manager 存加密密钥。
- 切换前做了四件事：非生产环境演练回滚、打数据库快照、密钥另存一份、**不动 n8n 镜像版本**（版本变更可能触发数据库迁移，作者刻意把数据库排除在切换范围之外）。
- 迁移的边界很清楚：Helm release 换了，PostgreSQL、Redis、S3、IAM 角色、密钥全部原地保留。

## 导读

这不是一篇「n8n 入门部署」教程，而是一份很克制的生产迁移记录。作者在 EKS 上跑了一年社区 Helm chart，然后要换到官方 chart，而两者对 main pod 的建模方式不同——这个差异在 AWS 的 EBS 语义下直接让原地升级成为不可能。文章的价值在于它把决策过程摊开了：先确认盘上到底有什么，再据此决定关掉持久化；先确认数据库不在切换范围内，再据此决定不升镜像版本。篇幅很短，但每一步取舍都有可复用的理由。

---

n8n 很容易试用，但在生产流量下运行要难得多。一个带 SQLite 的单容器用于快速演示非常合适。生产完全是另一回事。你需要 worker、webhook processor、PostgreSQL、Redis、对象存储、外部密钥、ingress 路由，以及一份能保住 workflow 历史的升级方案。

工程团队依赖 n8n 连接内部系统、处理 webhook、自动化关键业务数据管道。它也开始出现在 AI 工作负载中，包括自托管的 agent 和 RAG 管道。这些工作负载会给 worker、密钥管理和状态处理带来更大压力。

我们在 Amazon EKS 上部署了 n8n，在真实流量下运行它，后来从社区 Helm chart 迁移到 [n8n 官方 Helm chart](https://github.com/n8n-io/n8n-hosting/blob/main/charts/n8n/README.md)。平台保持原位，我们在切换过程中保住了数据库、队列、对象存储、IAM 角色和密钥。

## 为什么一开始用社区 chart

[社区 chart](https://github.com/community-charts/helm-charts/tree/main/charts/n8n) 把我们带到了生产。它支持 queue mode、额外的 ingress 配置，以及基于 StatefulSet 的 main pod，这符合我们当时的架构要求。

我们用了大约一年。随着时间推移，维护不受支持的特性和本地补丁越来越难以自证合理。我们对比了可选方案，决定迁到官方 chart——持续的维护和活跃的社区支持，为未来的升级提供了更清晰的路径。

## 我们怎么跑 n8n

我们在 EKS 上以 queue mode 运行 n8n。在 queue mode 下，main 实例管理工作流信息与触发器，worker 实例执行来自 Redis 队列的任务。专用的 webhook processor 单独处理生产环境的 webhook 流量。我们按流量类型拆分 ingress：公开 webhook 走面向互联网的负载均衡器，内部 webhook 使用私有主机名。

这种拆分符合我们的流量模式。worker 负责工作流执行。PostgreSQL 存储工作流与执行数据，Redis 负责排队中的任务，S3 存储二进制文件。

由于 main pod 的多副本授权是 Enterprise 能力，我们需要一种安全、一致的方式，在多个 pod 之间处理共享的应用配置和加密密钥。我们把这类密钥存放在 [AWS Secrets Manager](https://aws.amazon.com/secrets-manager/)，并用 [External Secrets Operator](https://external-secrets.io/latest/)（ESO）同步进 Kubernetes。它把应用凭据、API key 和环境变量同步为 Kubernetes Secret。

{{< figure src="/images/posts/cncf/1635-deploying-maintaining-and-migrating-production-n8n-on-eks/01-queue-mode.svg"
    caption="queue mode 的组件与状态归属：公开与内部 webhook 走不同入口，webhook processor 与 worker 通过 Redis 队列解耦，main 不持有磁盘，workflow 数据、队列、文件、密钥分别落在 PostgreSQL、Redis、S3 和 Secrets Manager。" >}}

> 💡 **译注**：这段是全文最容易被忽略但最关键的约束——n8n 的许可证把「多副本 main」划进了 Enterprise。如果你在社区版上把 main 扩到 2 个副本，pod 会各自生成或持有不同的加密密钥，导致一个 pod 加密的凭据另一个 pod 解不开，表现形式是随机的解密失败。所以作者才必须用外部密钥源 + ESO 保证所有副本拿到同一把密钥，而不是只为了解决「配置怎么注入」的便利性问题。

## 官方 chart 改变了什么

社区 chart 把 main pod 作为 StatefulSet 运行，每个副本一个持久卷。worker 和 webhook processor 本来就是 Deployment。当运行多个 main pod 时，这种 StatefulSet 配置避免了 AWS gp3 ReadWriteOnce（RWO）EBS 卷上的多重挂载问题。

在我们的配置里，[官方 chart](https://github.com/n8n-io/n8n-hosting/tree/main/charts/n8n) 使用了不同的工作负载模型：main 作为 Deployment 运行，持久化依赖单个共享 PVC。我们的 gp3 卷无法跨节点挂载到多个 main pod，所以原地 Helm 升级不适合这次部署。我们改为把迁移当作一次完整的切换。

{{< figure src="/images/posts/cncf/1635-deploying-maintaining-and-migrating-production-n8n-on-eks/02-workload-model.svg"
    caption="两个 chart 对 main 的建模不同，直接改变了迁移方式：StatefulSet 每副本一个卷可以原地升级；Deployment 加单个共享 PVC 在 gp3 RWO 上无法跨节点多挂载，只能整机切换，并把 main 的持久化关掉。" >}}

共享持久化这项要求是我们的主要设计决策。在把数据带过去之前，我们核对了磁盘上到底存了什么：

- **PostgreSQL** 存工作流与执行数据。
- **Redis** 存排队任务。
- **S3** 存文件。
- **AWS Secrets Manager** 存加密密钥与应用密钥。

我们发现 main pod 的卷上没有任何需要持久化的东西。既然 PostgreSQL、Redis、S3 和 Secrets Manager 已经承载了所需的应用状态，一个替换用的 main pod 可以启动并重新连接，而不依赖某个 pod 专属的磁盘。于是在官方 chart 的部署中，我们完全关掉了 main 的持久化。

## 安全地切换流量

平台保持原位：我们在整个切换过程中保留了数据库、对象存储、IAM 角色和密钥。其他一切都按新 chart 的 values 重建。

在生产迁移之前，我们：

- 在非生产环境演练了回滚
- 打了数据库快照
- 把密钥保存到第二个位置
- 不改动 n8n 镜像版本。版本提升可能触发数据库迁移，而我们希望把数据库排除在切换这件事之外

我们先在非生产环境用恢复出来的数据库快照做测试：pod 健康、已知工作流能跑完、所需端点可达。在碰真实流量之前，我们在那里验证了回滚。

Helm release 变了。PostgreSQL、Redis、S3、IAM 和密钥保持不动。

关于我们如何为外部 Postgres/Redis、queue mode + HPA、资源、ingress/webhook、可选 task runner 组织官方 chart 的 values，有一个公开示例：

[github.com/husne-fairwinds/n8n-sample](https://github.com/husne-fairwinds/n8n-sample)

**[Fairwinds](https://www.fairwinds.com/eks-managed-services)** 帮助团队管理 Kubernetes 环境，专注于运维可靠性、安全性和可维护性。

---

## 总结

- **先盘清「盘上有什么」，再决定要不要盘。** 作者查到 main pod 卷上没有必须保留的状态（数据都在 PostgreSQL / Redis / S3 / Secrets Manager），才敢完全关掉 main 持久化——这是整个迁移能成立的前提，而不是事后合理化。
- **RWO 的 EBS 限制直接否掉了原地升级。** 官方 chart 的 Deployment + 单一共享 PVC 模型在 gp3 上无法跨节点多挂载，所以只能整机切换；迁移方案是由存储语义决定的，不是由 chart 偏好决定的。
- **不要在迁移里顺手升级镜像。** 版本变更可能触发数据库迁移，把「换部署模型」和「改 schema」两件事混在一次窗口里，回滚路径会立刻失效。
- **外部密钥不是可选项。** 多副本 main 是 Enterprise 能力，但共享加密密钥的诉求在社区版同样存在；用 AWS Secrets Manager + ESO 让所有副本拿到一致的密钥，才能避免随机的解密失败。
- **回滚要先演练。** 作者在非生产环境用恢复的快照验证了 pod 健康、工作流跑通、端点可达，然后才动生产流量——这一步比任何 chart values 都重要。
- **平台原地保留，只重建编排层。** 「Helm release 换了，数据面全部不动」是这次迁移最干净的抽象：可回滚的单位被压缩到一个 release 内。
