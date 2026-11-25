# 用 AWS DMS 配合 Terraform IaC 做数据迁移

> 原文标题：Data migration using AWS DMS with Terraform IAC
> 原文链接：https://www.cncf.io/blog/2024/02/07/data-migration-using-aws-dms-with-terraform-iac/
> 发布日期：2024-02-07

---

## 核心要点

- AWS DMS 的本质是「一台在云上跑复制软件的服务器」：源端与目标端各一个 endpoint 描述连接方式，复制任务跑在 replication instance 上，靠这三件套完成数据搬运。
- 复制任务有四种类型（Full Load、Full Load + CDC、CDC Only、Validation Only），其中 Full Load + CDC 会经历「搬存量 → 应用缓存变更 → 持续追平日志」三个阶段，最后才收敛到源端与目标端的稳态。
- 端点不是无限的：默认每个账号 1000 个 endpoint、每个复制实例 100 个 endpoint、每个账号 600 个任务、每个复制实例 200 个任务、每账号 60 个复制实例；按「每库 2 个端点、1 个任务」算，单实例上限是 50 个库，100 个库需要 2 个复制实例。
- 异构迁移（如 Oracle → PostgreSQL）必须先把 schema 和代码用 AWS Schema Conversion Tool 转过一遍，因此是两步流程；同构迁移则一步到位。
- 用 Terraform / Terragrunt 一次 apply 即可建齐 subnet group、端点、复制实例与任务，凭证从 AWS Secrets Manager 取；CloudWatch EventBridge 触发 Lambda，让任务在 Ready 状态自动开跑。
- DMS 自带的数据校验会在全量结束后逐行比对源端与目标端，CDC-only 任务则先校验存量数据、再校验增量。

## 导读

「把数据迁到云上」听起来像一条命令的事，真做起来要协调网络、凭证、端点、实例容量、任务编排、校验与切换窗口。这篇白皮书讲的正是后半段：用 Terraform / Terragrunt 把 AWS DMS 的整套资源声明式地建起来，再用 CloudWatch + Lambda 把「任务建好之后谁来点启动」这一步自动化。文中给出的配额算式和 17 步流水线可以直接当作实施清单用，陷阱则在异构迁移和切换窗口那两处。

---

**摘要**

*所以，人人都爱用「迁移」这个词。迁移这个，自动化那个。把它一股脑倒出来，自动迁到那个 `<insert-cool-new-cloud-acronym>` 上就行了。真有这么简单吗？在这份白皮书里我们来找答案——它讨论的是用 Amazon Web Services（AWS）Database Migration Service（DMS）配合通过 Terraform 实现的 Infrastructure as Code（IaC）原则来完成数据迁移这一关键任务。*

*白皮书阐述了自动化数据迁移流程的重要性，说明了 AWS DMS 与 Terraform 的核心特性，并逐步拆解如何落地一套自动化迁移工作流。文章聚焦最佳实践、测试方法与真实实施场景，帮助组织顺畅、高效地把数据迁移到 AWS Cloud。*

## 1. 认识基于 AWS Database Migration Service（AWS DMS）的数据迁移

AWS Database Migration Service（AWS DMS）是一项用于迁移关系型数据库、NoSQL 数据库以及其他类型数据存储的云服务。在最基本的层面上，AWS DMS 就是 AWS Cloud 里的一台服务器，上面跑着复制软件。你创建源端连接和目标端连接，告诉 AWS DMS 从哪里抽取数据、往哪里加载数据；然后你在这台服务器上调度一个任务来搬运数据。该服务还支持持续数据捕获（CDC）功能，可以持续把数据从源端复制到目标端。

下图示意 AWS DMS 的复制通路——端点只负责描述「连哪里、连什么」，真正干活的是中间的复制实例：

{{< figure src="/images/posts/cncf/701-data-migration-using-aws-dms-with-terraform-iac/01-replication-path.svg"
    caption="AWS DMS 的复制通路：任务运行在 EC2 上的复制实例里，从源端 endpoint 读取，全量与增量变更一并写入目标端 endpoint。" >}}

> 💡 **译注**：为什么强调「DMS 是一台服务器」？因为它把迁移做成了**长驻进程**而不是一次性脚本：任务启动后复制实例会一直读源端的 redo log / binlog（取决于引擎），把变更流式搬到目标端。这也解释了两件事——第一，复制实例的规格和数量直接决定迁移吞吐，它不像无服务器作业那样随负载伸缩；第二，DMS Serverless 的出现之所以重要，正是把「选实例规格 + 留冗余」这件手工活换成了自动伸缩。

总之，AWS DMS 帮助客户把数据从任意受支持的源端复制到任意受支持的目标端，从而快速、安全地完成数据库上云。

### 1.1 AWS DMS 的前置条件：确保平稳过渡

数据迁移要求周密的规划与准备。使用 AWS Database Migration Service（AWS DMS）配合 Terraform Infrastructure as Code（IaC）时，需要先满足若干前置条件，为一次成功的迁移搭好舞台。这些前置条件就是基石，保证上云过程顺畅且安全。

以下是组织在开始数据迁移之旅前必须满足的要求：

- 源端或目标端 endpoint 可通过防火墙与安全组访问。
- 源端 endpoint 连接。
- 目标端 endpoint 连接。
- 复制实例。
- 目标 schema 或数据库。
- 触发 Lambda 函数的 CloudWatch event。
- 用于启动复制任务的 Lambda 函数。
- 提升资源配额。

### 1.2 AWS DMS 的使用场景

AWS Database Migration Service（AWS DMS）覆盖的场景很多，从同构迁移到更复杂的跨平台迁移都有。接下来我们讨论这些场景，看看 AWS DMS 如何帮助组织高效迁移数据，从而支撑版本升级、技术栈切换以及不同环境之间的集成。

1. **同构数据库迁移**

同构数据库迁移指的是在相同或一致的目标库与源库之间迁移数据，例如 Oracle 迁移到 Amazon RDS for Oracle、MySQL 迁移到 Amazon Aurora、MySQL 迁移到 Amazon RDS for MySQL，或者 Microsoft SQL Server 迁移到 Amazon RDS for SQL Server。由于目标库与源库的 schema 结构和数据类型一致，这是一步到位的方法。

2. **异构数据库迁移**

异构数据库迁移指的是在并不相同的目标端与数据源之间迁移数据，例如 Oracle 迁移到 Amazon Aurora、Oracle 迁移到 PostgreSQL，或者 Microsoft SQL Server 迁移到 MySQL。这类场景下，必须先把源端 schema 和代码转换成目标库的结构。我们使用 AWS Schema Conversion Tool（桌面应用）来转换源端 schema 和代码，因此这次迁移是两步流程。

源端 schema 与代码的转换涵盖表、视图、存储过程、函数、数据类型、同义词等。凡是 DMS Schema Conversion 无法自动转换的对象都会被明确标记出来，之后可以手工转换这些对象以完成迁移。

### 1.3 AWS 中 Database Migration Service 的组件

以下是在启动迁移前需要了解的 AWS DMS 组件。

1. **复制实例（Replication Instance）**

复制实例是 Amazon Elastic Compute Cloud（EC2）的托管实例，用来承载复制作业。它连接源端数据存储、读取源端数据，并把它格式化以供目标端数据存储消费；复制实例同时也负责把数据加载进目标端。选择 Multi-AZ 选项时，组织可以通过 Multi-AZ 部署获得高可用与故障转移支持。

2. **源端与目标端 endpoint**

AWS DMS 用 endpoint 来连接目标库与源库。这些 endpoint 提供数据存储的连接信息、类型和位置信息。AWS DMS 用这些信息连接数据存储，并把数据从源端 endpoint 迁移到目标端 endpoint。

以下是源端与目标端分别支持的 endpoint 列表。

1. **源端 endpoint**

Oracle Database、Microsoft SQL Server、MySQL、MariaDB、PostgreSQL、MongoDB、SAP Adaptive Server Enterprise（ASE）、IBM DB2、Microsoft Azure SQL Database、Google Cloud for MySQL、Amazon RDS for Oracle、Microsoft SQL Server、MySQL、PostgreSQL、MariaDB、兼容 MySQL 的 Amazon Aurora、兼容 PostgreSQL 的 Amazon Aurora、Amazon S3 以及 Amazon DocumentDB。

2. **目标端 endpoint**

Oracle Database、Microsoft SQL Server、MySQL、MariaDB、PostgreSQL、SAP Adaptive Server Enterprise（ASE）、Redis、Amazon RDS for Oracle、Microsoft SQL Server、MySQL、PostgreSQL、MariaDB、兼容 MySQL 的 Amazon Aurora、兼容 PostgreSQL 的 Amazon Aurora、Amazon Aurora Serverless v2、Amazon Redshift、Amazon Redshift Serverless、Amazon S3、Amazon DynamoDB、Amazon OpenSearch Service、Amazon ElastiCache for Redis、Amazon Kinesis Data Streams、兼容 MongoDB 的 Amazon DocumentDB、Amazon Neptune、Apache Kafka 以及 Babelfish for Aurora PostgreSQL。

### III. 复制任务

复制作业的根本目的是把数据从源端 endpoint 顺畅地搬到目标端 endpoint。这个关键环节需要指定迁移涉及的表（或视图）和 schema，以及任何特殊处理要求，例如日志规范、控制表数据、错误处理协议。值得注意的是，创建这个复制任务是开始迁移前至关重要的前提；此外还要定义迁移类型、源端与目标端 endpoint，以及为流程预留的复制实例。

一个复制任务涵盖三种核心迁移类型：

- *Full Load（全量加载）*：仅迁移现存数据。
- *Full Load with CDC（全量加载 + 变更数据捕获）*：在迁移现存数据的同时持续复制变更。
- *CDC Only（仅变更数据捕获）*：只复制数据变更。
- *Validation Only（仅校验）*：只做数据校验。

这些类型带来三个显著阶段：

- *存量数据迁移（Full Load）*：在这个阶段，AWS DMS 把数据从源端数据存储的表转置到目标端对应的表中。
- *缓存变更的应用*：全量加载进行期间，被加载表上的变更会缓存在复制服务器上。一旦某张表的全量加载结束，AWS DMS 会立即开始应用该表相关的缓存变更。
- *持续复制（Change Data Capture）*：在这个阶段开始时，通常会有一批事务积压，造成源库与目标库之间的延迟。随着迁移逐步处理完这批事务积压，会达到一个平衡点，从而形成协调、稳定的迁移流。

下图是这三个阶段的顺次关系：

{{< figure src="/images/posts/cncf/701-data-migration-using-aws-dms-with-terraform-iac/03-migration-phases.svg"
    caption="full-load-and-cdc 任务的三个阶段：全量搬运存量数据期间变更先缓存，全量结束后应用缓存，再持续追平日志积压进入稳态。" >}}

这套精巧的编排说明了 AWS DMS 如何有条不紊地引导数据迁移走完各个阶段，并在整个过程中保证数据的完整性与一致性。

### IV. CloudWatch Events

数据迁移流程使用 AWS CloudWatch EventBridge 及时投递各类 AWS DMS 事件的通知，包括复制任务的创建与删除、复制实例的建立与移除。EventBridge 作为这些事件的接收方，按预定义的事件规则把通知有效分发出去。

### V. Lambda 函数

我们实现了一个 AWS Lambda 函数来启动复制任务。每当 AWS DMS 内出现表示任务已创建的事件，Lambda 函数就会通过精心配置的 EventBridge 规则被自动触发。

### VI. 资源配额

在管理 AWS Database Migration Service 时，我们遵循默认的资源配额，它们作为软限制存在。不过我们有能力提升这些上限，以便按迁移流程的具体需求保证最优性能，这通过 AWS 支持工单完成。

AWS DMS 有几项关键资源限制，下面列出其中一部分：

- 每个用户账号的 endpoint 数（默认 1000）
- 每个复制实例的 endpoint 数（默认 100）
- 每个用户账号的任务数（默认 600）
- 每个复制实例的任务数（默认 200）
- 每个用户账号的复制实例数（默认 60）

为便于说明，考虑一个场景：我们需要把 100 个数据库从本地 MySQL 源迁移到 RDS MySQL。利用上述限制，我们可以这样推算迁移方案：

- 每个数据库的任务数 = 1
- 每个数据库的 endpoint 数 = 2
- 每个复制实例的 endpoint 数 = 100

因此，总任务数 = 每个复制实例的 endpoint 数 / 每个数据库的 endpoint 数 = 100/2 = 50。

这个计算表明，每个复制实例最多可以迁移 50 个数据库。使用两个复制实例，我们就能一次性完成整批迁移。这体现了对资源配额的战略性利用，以实现高效、有效的数据库迁移。

## 2. 用 Terraform IaC 自动化数据迁移：流程总览

在数据迁移的世界里，把 Terraform 或 Terragrunt 与 AWS Database Migration Service（DMS）结合，能把自动化和安全性提到最前面。这种组合在简化数据迁移的同时，也以强安全措施管理 AWS 基础设施的创建与销毁。

下面我们来逐步展开这套顺畅且安全的数据迁移流程：

**Step 1：** *获取待迁移数据库清单*：旅程从取出迁移数据库列表开始，为后续动作铺好舞台。

**Step 2：** *创建目标 schema / 数据库（同构迁移）*：对于同构迁移，这一步涉及创建目标 schema 或数据库结构，为数据转换打下坚实基础。

**Step 3：** *创建复制子网组*：为了实现顺畅的网络通信，创建复制子网组是促成数据流动的关键一步。

**Step 4：** *源端 / 目标端连接 endpoint*：每一个被指定迁移的数据库都会配上源端与目标端连接 endpoint，为快速、安全的数据传输加固架构。

**Step 5：** *创建复制实例*：为了执行实际的数据迁移，流程需要创建复制实例，由它来处理复杂的数据转换。

**Step 6：** *CloudWatch Event 与 Lambda 集成*：CloudWatch event 与 Lambda 函数登场，被编排用来触发复制任务的启动——这是迁移流程中的基础一步。

**Step 7：** *创建并指派复制任务*：为每个数据库量身定制的复制任务被精心创建，并指派给指定的复制实例，让迁移格局协调统一。

**Step 8：** *启动迁移任务*：作为这套完整流程的终点，每个数据库的迁移任务被启动，标志着数据迁移旅程的开始。

### 2.1 数据迁移自动化：理解配合 Terraform IaC 的 AWS DMS 流水线架构

AWS Database Migration Service（DMS）配合 Terraform Infrastructure as Code（IaC），不仅让迁移旅程更顺畅，还用自动化和效率为其加值。本节深入拆解由 Terraform IaC 编排的 AWS DMS 架构细节，逐一说明通向顺畅、安全数据转换的各个关键步骤。

**配合 Terraform IaC 的 AWS DMS 架构**

数据迁移自动化的架构是由 Jenkins pipeline 这一动态框架发起的。该框架使用一整套输入参数来裁剪迁移过程，提供灵活性与可定制性。

以下是完整架构的总览：

下图是 Terraform 模块实际创建出来的 DMS 资源及其依赖关系：

{{< figure src="/images/posts/cncf/701-data-migration-using-aws-dms-with-terraform-iac/02-terraform-resources.svg"
    caption="Terraform / Terragrunt 一次 apply 建齐复制子网组、源/目标端点、复制实例与复制任务；凭证从 AWS Secrets Manager 读取，销毁时按依赖逆序回收。" >}}

#### Step 1. Jenkins Pipeline 参数

AWS DMS 的 Jenkins pipeline 从设置关键输入参数开始，范围从区域与环境细节，到 Terragrunt 模块细节和迁移偏好。

以下是构成可定制、可受控迁移流程基础的部分输入参数：

- `AWS_REGION` —— 从仓库填充区域列表。
- `APP_ENVIRONMENT` —— 从仓库填充应用环境列表。
- `TG_MODULE` —— 从仓库填充 terragrunt 模块文件夹列表。
- `TG_ACTION` —— 允许用户选择 terragrunt 动作 [`validate`、`plan`、`apply`]。
- `TG_EXTRA_FLAGS` —— 允许用户传入额外的 terragrunt 参数。
- `FETCH_DBLIST` —— 迁移数据库列表的生成方式 [`AUTOMATIC`、`MANUAL`]。
- `CUSTOM_DBLIST` —— 当 `FETCH_DBLIST` 为 `MANUAL` 时，用于迁移的 SQL Server 自定义数据库列表。
- `MIGRATION_TYPE` —— 允许用户选择 DMS 迁移类型 [`full-load`、`full-load-and-cdc`、`cdc`]。
- `START_TASKS` —— 允许用户启用 / 禁用迁移任务的执行。
- `TEAMS` —— 用于构建通知的 MS Teams 频道。

#### Step 2：执行阶段

基于输入参数，pipeline 依次推进到不同的执行阶段：

*检出 IaC 源代码*：pipeline 从检出 Infrastructure as Code（IaC）源代码开始，为后续步骤确保一致的基础。

*迁移数据库列表*：根据所选迁移类型，pipeline 要么自动从源实例获取迁移数据库列表，要么使用手工提供的列表。

*创建 Schema / 数据库*：为目标实例准备好数据迁移所需的 schema 或数据库结构。

*执行 Terraform / Terragrunt*：AWS DMS 迁移旅程通过执行 Terraform 或 Terragrunt 模块来推进，编排实际的数据迁移。

*通知*：通过 MS Teams 或邮件发送通知，保证迁移过程中的沟通透明。

#### Step 3：自动与手工获取列表

如果 `FETCH_DBLIST` 为 `automatic`，可以用 shell 脚本从源实例自动获取迁移数据库列表。反之，如果想要手工控制，用户可以提供一份选择性的迁移列表。

#### Step 4：迁移类型

根据 `MIGRATION_TYPE` 中指定的迁移类型，Terraform / Terragrunt 模块会发起 full-load、full-load-and-cdc 或 cdc 迁移。

#### Step 5：自动化控制

迁移任务的启动方式可以在 `START_TASKS` 中配置为自动或手工，让你对迁移过程拥有控制权。

#### Step 6：凭证管理

在执行 DMS 的 Terraform / Terragrunt 模块期间，源实例与目标实例的数据库凭证都从 AWS Secrets Manager 获取，确保安全与隐私。

#### Step 7：创建 endpoint

为源实例和目标实例分别建立 AWS DMS endpoint，为每个数据库的顺畅连接与数据传输提供支撑。

#### Step 8：复制实例

复制实例按数据库数量或配额上限来创建，提升数据复制的效率。

#### Step 9：CloudWatch 集成

AWS CloudWatch event 配置为在 AWS DMS 复制任务创建时触发 Lambda 函数。

#### Step 10：创建复制任务

为各个数据库创建复制任务，并指派到可用的复制实例上，优化数据传输。

#### Step 11：任务自动化

当复制任务处于 `Ready` 状态时，借助 Lambda 函数自动开始运行。

#### Step 12：监控迁移

AWS DMS 控制台提供数据迁移进度的实时监控，让你看到迁移旅程的进展。

#### Step 13：持续变更

全量迁移之后，持续产生的变更会被顺畅地复制到目标实例，保证数据一致性。

#### Step 14：自动校验

依据提供的校验配置，迁移后的数据会自动与源实例、目标实例比对，加固数据完整性。

#### Step 15：完成与配置

校验之后，必须确保用户迁移与数据库配置已经完成。

#### Step 16：目标端测试与验证

一切就绪后，更新应用配置改为使用目标实例进行测试，确认功能正常。

#### Step 17：切换复制

经过充分测试后，执行从源实例的切换复制。最后对源实例做一次快照，流程就此收尾。

由 Terraform IaC 编排的 AWS DMS 架构，是自动化、精确性与安全性的集成典范，引导数据迁移从起点顺畅走到终点。

## 3. 应对关键挑战：数据校验、敏捷性与成本优化

在数据迁移领域，维护数据完整性与优化成本是两项关键基准。幸运的是，AWS DMS 提供的策略路径与这些要求精准吻合。

### I. AWS DMS 对数据校验的支持

AWS DMS 提供健壮的数据校验支持，确保迁移数据的准确性。校验在某张表完成全量加载后立即启动，并延伸到启用了 CDC 的任务里的增量变更。在校验过程中，AWS DMS 会细致地把源端每一行与目标端对应行比对，逐项核实数据一致性，并即时标记任何不一致之处。对于 CDC-only 任务，现存表数据会在新数据校验开始之前先完成校验。

#### 支持的源端 endpoint

Oracle、兼容 PostgreSQL 的数据库（PostgreSQL、Aurora PostgreSQL 或 Aurora Serverless for PostgreSQL）、兼容 MySQL 的数据库（MySQL、MariaDB、Aurora MySQL 或 Aurora Serverless for MySQL）、Microsoft SQL Server 以及 IBM DB2。

#### 表级统计

启用数据校验后，AWS DMS 会提供全面的表级统计。这些有价值的洞察可以通过控制台、AWS CLI 或 AWS DMS API 获取。使用 CloudWatch 的用户，可以通过既有指标实现包含表统计数据的任务监控。

### II. 无服务器复制：运维敏捷性与成本优化

AWS DMS Serverless 是一项出色的功能，旨在提升运维敏捷性并优化成本效益。它提供自动供给、动态伸缩、内建高可用以及按用量计费的账单模式，彻底改写了数据迁移的格局。

与当前 AWS DMS（本文中称为 AWS DMS Standard）的功能类似，AWS DMS Serverless 允许你用 endpoint 建立源端与目标端连接。

连接建立之后，下一步是创建复制配置。这涵盖了针对具体复制任务量身定制的配置项。复制的管理是直观的，包括启动、停止、修改、删除等能力。每一个复制都可以精细调优，确保与数据库迁移工作的需求保持一致。

## 4. AWS DMS 配合 Terraform 的关键特性与收益

本节揭示 AWS DMS 与 Terraform IaC 融合后产生的出色特性，通过覆盖成本效率、易用性、停机时间最小化与健壮复制等收益，改写数据迁移的图景。

让我们深入这些变革性属性，看看它们如何放大数据迁移体验。

1. **成本优化**

迁移数据不该让预算爆掉。AWS DMS 迁移提供低成本或最优的成本模型。你只需为迁移期间使用的计算资源以及额外的日志存储付费，保证成本高效的过渡。

2. **易用性**

迁移过程被简化为简单操作。无需安装特定的驱动或应用，往往也不需要改动源数据库。一键创建资源即可驱动整段迁移旅程，提升易用性。

3. **持续复制与极短停机**

即使源数据库仍在运行，AWS DMS 也能保证持续复制。这一特性促成极短的停机时间，并让你可以按自己的节奏无缝切换数据库。

4. **可靠性与高可用**

Multi-AZ 能力为数据库迁移带来高可用。冗余的复制实例增强持续数据复制能力。AWS DMS 会根据数据库大小或数量自动伸缩复制服务器，进一步提升可靠性。

5. **持续复制任务**

采用持续运行的复制任务来保持源库与目标库同步，保证数据随时间保持一致。

6. **丰富的源端 / 目标端支持**

AWS DMS 支持的迁移涵盖同构场景（如 MySQL 到 MySQL），也涵盖跨平台的异构场景（如 Oracle 到 Amazon Aurora）。它支持 SQL、NoSQL 与基于文本的目标端之间的传输。

7. **数据库整合**

毫不费力地把多个源数据库统一到一个目标数据库中。该特性适用于所有受支持数据库引擎上的同构与异构迁移。

8. **schema 转换与迁移的效率**

除了数据迁移之外，AWS DMS 在迁移用户、存储过程、触发器、异构迁移中的 schema 转换，以及对照应用功能验证目标数据库等任务上，所需的人工投入都很少。

9. **用 Terraform IaC 自动供给**

借助 Terraform / terragrunt 的潜力实现 AWS DMS 复制任务的自动创建与销毁。这非常适合涉及多个数据库的迁移，能简化管理并提升可扩展性。

10. **流水线自动集成**

与 CI/CD pipeline 无缝集成，实现跨阶段的完整迁移管理。这种集成提供高效的监控与进度跟踪，简化迁移流程。

把 AWS DMS 与 Terraform IaC 融合起来，这些特性重新定义了数据迁移的图景，为数据转换之旅注入敏捷性、成本效益与健壮性。

## 5. 结论

AWS Database Migration Service（AWS DMS）与 Terraform Infrastructure as Code（IaC）的结合，成为一种改变游戏规则的力量，本文也细致揭示了这些技术的协同效应。

这份白皮书充当指南针，探索 AWS DMS 与 Terraform IaC 之间的协同。从理解核心概念到驾驭复杂性，这些洞察为你配备了开启迁移之旅的工具——顺畅、安全、且注定成功。

随着企业推进数字化转型，这种协作承诺了一个数据迁移成为优化与增长通道的未来，以精确和效率重塑数据格局。

## 6. 参考资料

- <https://docs.aws.amazon.com/dms/latest/userguide/Welcome.html>
- <https://docs.aws.amazon.com/SchemaConversionTool/latest/userguide/CHAP_Welcome.html>
- <https://docs.aws.amazon.com/dms/latest/userguide/schema-conversion.html>
- <https://docs.aws.amazon.com/dms/latest/userguide/CHAP_BestPractices.html>
- <https://docs.aws.amazon.com/prescriptive-guidance/latest/migration-sql-server/homogeneous-migration.html>
- <https://docs.aws.amazon.com/prescriptive-guidance/latest/migration-sql-server/heterogeneous-migration.html>
- <https://docs.aws.amazon.com/prescriptive-guidance/latest/migration-sql-server/hybrid-migration.html>
- <https://registry.terraform.io/providers/hashicorp/aws/latest/docs>
- <https://terragrunt.gruntwork.io/docs/getting-started/quick-start/>
- <https://aws.amazon.com/dms/testimonials/>

---

## 总结

- **DMS 的三件套是 endpoint + 复制实例 + 任务**：端点描述「连哪里」，实例是真正干活的机器，任务是搬运计划；把这三者的关系理清，后面所有自动化都只是给它们套上代码。
- **配额是最容易被低估的规划约束**：单实例 100 个端点的上限，按「每库 2 端点、1 任务」折算就是 50 个库；100 个库要 2 个复制实例，这个算式应该在写 Terraform 变量之前就算出来。
- **同构一步、异构两步**：异构迁移的 schema 与存储过程必须先用 AWS Schema Conversion Tool 转换，自动转不了的对象会被标记出来需要人工处理，这部分工作量不该按「一步迁移」估。
- **自动化真正解决的是「最后一公里」**：Terraform 负责建资源，CloudWatch EventBridge + Lambda 负责在任务进入 `Ready` 后自动启动——少了这一环，批量迁移就会卡在「谁去点启动」上。
- **校验不是可选项**：DMS 在每张表全量结束后立即开始逐行比对，CDC-only 任务则先校验存量再校验增量；把它当作切换前的强制关卡，而不是事后补的检查。
- **一句话**：把迁移当代码管——声明式建资源、事件驱动启动、逐行校验兜底，才是可重复的迁移。
