# 新的 Terraform provider：用代码管理 ClickHouse 数据库用户、角色与权限

> 原文标题：New Terraform provider: Manage ClickHouse database users, roles, and privileges with code
> 原文链接：https://clickhouse.com/blog/new-terraform-provider-manage-clickhouse-database-users-roles-and-privileges-with-code
> 发布日期：2025-06-20
> 原文作者：Ryan Sickles

---

## 核心要点

- **clickhousedbops** 这个新 Terraform provider 正式 GA，专门管理 ClickHouse 的数据库、用户、角色以及角色与权限的授予；Cloud 与自建实例都支持。
- 它与已有的 **clickhouse** provider 分工明确：后者管服务、私有端点、TDE 密钥这些云资源，前者管库内对象；两者写在同一个 `main.tf` 里。
- 典型场景一颗配置即可满足：3 个用户、2 个角色，让 Ryan 只读 `email_logs`、Jill 与 Carol 只读 `phone_logs`，`terraform apply` 后共创建 **12 个资源**，示例中服务创建耗时约 **6 分 36 秒**。
- 自建多副本集群要显式设置 **`cluster_name`**，资源才会在所有副本上创建；Cloud 集群必须把它留空。
- 官方明确不建议把凭据写进 terraform 文件，应改用单独的 variables 文件。
- 验证手段：连上库执行 `SELECT * FROM system.role_grants`，即可核对每个用户与角色的对应关系。

## 导读

ClickHouse 早就有官方的 Terraform provider，但它管的是「云上的服务」——建实例、开私有端点、配 TDE 密钥。库里面的数据库、用户、角色、权限一直得手工敲 SQL，或者写脚本调 CLI。这篇公告介绍的新 provider `clickhousedbops` 把这一层也纳入了声明式管理，于是同一份 `main.tf` 里就能同时描述「要一台什么样的服务」和「这台服务里有哪些库、哪些人、各能看哪张表」。文章用一个三人小团队的例子从头走了一遍：建服务、建库与角色、按表粒度授权、`terraform apply` 验证。对于已经用 Terraform 管其它基础设施的团队，这补上了最后一块手工环节；对于自建集群的用户，文中关于 `cluster_name` 的那条注意事项尤其值得先看。

---

我们很高兴宣布新的 Terraform provider [clickhousedbops](https://registry.terraform.io/providers/ClickHouse/clickhousedbops/latest) 正式可用（GA），它帮助客户管理数据库用户、角色，以及授予角色与权限。这个新 provider 同时支持运行在 [ClickHouse Cloud](https://clickhouse.com/) 上的实例和自建实例。

我们已经看到许多 ClickHouse Cloud 客户采用 Terraform 来以编程方式自动化其 ClickHouse 服务的配置与管理。这些客户发现，用 Terraform 管理跨不同环境的所有 ClickHouse 服务状态，能带来非常明显的易用性收益。此前这部分 Terraform 能力由我们已有的 [Clickhouse Terraform provider](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest) 提供，用于管理并部署服务、私有端点以及服务的 Transparent Data Encryption 密钥。现在客户可以用 [clickhousedbops](https://registry.terraform.io/providers/ClickHouse/clickhousedbops/latest) provider 扩展自己的 Terraform 使用场景。在定义好与 ClickHouse 实例的直接连接之后，客户就可以创建数据库，然后为该数据库中的表或列定义用户与角色，并授予相应权限。

![Terraform provider 示意图](https://cms.clickhouse-dev.com:1337/uploads/Terraform_5c3b11375a.png)

{{< figure src="/images/posts/clickhouse/blog-0680-new-terraform-provider-manage-clickhouse-database-users-roles-and-privileges-wit/01-flow.svg" caption="两个 provider 的分工：clickhouse 走 Cloud OpenAPI 管控制平面，clickhousedbops 用 native 协议连库、以 SQL 在数据平面里落成数据库/用户/角色/授权。" >}}

## Terraform provider 上手指南

### 第 1 步：开通一个 ClickHouse Cloud 服务

设想你是一个工程团队的负责人，想新建一个 ClickHouse 数据库，让团队可以存储并分析本业务线的邮件与电话日志数据。你已经在用 Terraform 以编程方式管理其它所有基础设施，所以也希望用同样的方式管理 ClickHouse。

你首先要登录 ClickHouse Cloud 账号。登录后，从 ClickHouse Cloud 组织里创建一个 [API token 与 secret](https://clickhouse.com/docs/cloud/manage/openapi)，让 Terraform 能够连接。

接下来你要用 Terraform 定义一个名为 "Log Analytics" 的新 ClickHouse Cloud 服务。可以创建一个 `main.tf` 文件来配置 [Clickhouse provider](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest/docs#example-usage)。在同一个文件里，你还要在 AWS `us-east-1` 区域定义新的 ClickHouse Cloud [service 资源](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest/docs/resources/service#example-usage)，命名为 "Log Analytics"。

> **Note**：我们不建议把凭据存放在 terraform 文件里，关于如何创建单独的 variables 文件，请参阅[文档](https://developer.hashicorp.com/terraform/language/values/variables)。

`main.tf` 文件：

```hcl
terraform {
  required_providers {
    clickhouse = {
      source  = "ClickHouse/clickhouse"
    }
   }
}

locals {
  # Please don't do this :)
  password = "test"
}

# Configuration-based authentication, replace with your own values
provider "clickhouse" {
  organization_id = "<organization_id>"
  token_key       = "<token_key>"
  token_secret    = "<token_secret>"
}

resource "clickhouse_service" "service" {
  name           = "Log Analytics"
  cloud_provider = "aws"
  region         = "us-east-1"
  idle_scaling   = true
  min_replica_memory_gb  = 8
  max_replica_memory_gb  = 16
  num_replicas = 3
  idle_timeout_minutes = 5

  # for this example this service will be open to all internet connections
  ip_access = [
    {
      source      = "0.0.0.0/0"
      description = "Test IP"
    }
  ]
  password_hash = sha256(local.password)
}
```

### 第 2 步：管理用户、角色与权限

现在新服务已经定义好了，你希望把团队加到刚创建的 "Log Analytics" 服务里一个名为 `logs` 的新数据库上。以下是需要在 Terraform 里为团队定义的需求：

1. 你的团队有 3 个用户——Ryan、Jill 和 Carol。
2. Ryan 只负责对数据库中的 `email_logs` 表运行分析查询，不需要读取其它任何表。
3. Jill 和 Carol 只负责对数据库中的 `phone_logs` 表运行分析查询，不需要读取其它任何表。

为了满足这些需求，你决定使用 Terraform 和新的 [Clickhousedbops provider](https://registry.terraform.io/providers/ClickHouse/clickhousedbops/latest/docs#example-usage) 来配置这些用户、角色并授予权限。首先，你要把该 terraform provider 加到同一个 `main.tf` 文件顶部的 `required_providers` 块中。

```hcl
terraform {
  required_providers {
    clickhouse = {
      source  = "ClickHouse/clickhouse"
    }
    clickhousedbops = {
      source  = "ClickHouse/clickhousedbops"
    }
   }
}
...
```

接着，按照这些需求配置 provider，以及 [database](https://registry.terraform.io/providers/ClickHouse/clickhousedbops/latest/docs/resources/database)、[users](https://registry.terraform.io/providers/ClickHouse/clickhousedbops/latest/docs/resources/user)、[roles](https://registry.terraform.io/providers/ClickHouse/clickhousedbops/latest/docs/resources/role) 和 [grant privileges](https://registry.terraform.io/providers/ClickHouse/clickhousedbops/latest/docs/resources/grant_privilege) 这几类资源。这些资源追加在同一个 `main.tf` 文件的末尾。

```hcl
provider "clickhousedbops" {
  protocol = "nativesecure"
  host = clickhouse_service.service.endpoints.nativesecure.host
  port = clickhouse_service.service.endpoints.nativesecure.port
  auth_config = {
    strategy = "password"
    username = "default"
    password = local.password
  }
}
resource "clickhousedbops_database" "logs" {
  name = "logs"
  comment = "Database for logs"
}

resource "clickhousedbops_user" "ryan" {
  name = "ryan"
  # You'll want to generate the password and feed it here instead of hardcoding.
  password_sha256_hash_wo = sha256("test1")
  password_sha256_hash_wo_version = 1
}


resource "clickhousedbops_user" "jill" {
  name = "jill"
  # You'll want to generate the password and feed it here instead of hardcoding.
  password_sha256_hash_wo = sha256("test2")
  password_sha256_hash_wo_version = 1
}

resource "clickhousedbops_user" "carol" {
  name = "carol"
  # You'll want to generate the password and feed it here instead of hardcoding.
  password_sha256_hash_wo = sha256("test3")
  password_sha256_hash_wo_version = 1
}

resource "clickhousedbops_role" "reader_email_logs" {
  name = "reader_email_logs"
}

resource "clickhousedbops_role" "reader_phone_logs" {
  name = "reader_phone_logs"
}

resource "clickhousedbops_grant_privilege" "grant_select_on_email_logs_to_user" {
  privilege_name    = "SELECT"
  database_name     = "logs"
  table_name        = "email_logs"
  grantee_role_name = clickhousedbops_role.reader_email_logs.name
  grant_option      = true
}

resource "clickhousedbops_grant_privilege" "grant_select_on_phone_logs_to_user" {
  privilege_name    = "SELECT"
  database_name     = "logs"
  table_name        = "phone_logs"
  grantee_role_name = clickhousedbops_role.reader_phone_logs.name
  grant_option      = true
}

resource "clickhousedbops_grant_role" "role_to_user_ryan" {
  role_name         = clickhousedbops_role.reader_email_logs.name
  grantee_user_name = clickhousedbops_user.ryan.name
}

resource "clickhousedbops_grant_role" "role_to_user_jill" {
  role_name         = clickhousedbops_role.reader_phone_logs.name
  grantee_user_name = clickhousedbops_user.jill.name
}

resource "clickhousedbops_grant_role" "role_to_user_carol" {
  role_name         = clickhousedbops_role.reader_phone_logs.name
  grantee_user_name = clickhousedbops_user.carol.name
}
```

> 💡 **译注**：为什么这里的权限要挂到「角色」上、再把「角色」授予用户，而不是直接给用户授权？因为直接授权（`GRANT SELECT ON logs.email_logs TO ryan`）在团队规模变化时会迅速失控：每来一个新人就要重写一遍相同的权限清单，改一张表的可见范围则要遍历所有相关用户，而且很难回答「谁有这张表的读权限」这类审计问题。先建 `reader_email_logs` 这类语义化角色、把权限一次性授予角色，再让用户与角色解耦，权限就变成了可复用的对象——加人只是 `grant_role`，调权限只改一处，审计也只需查 `system.role_grants`。这也是为什么示例里 `grant_option = true` 值得留意：它让被授予者可以继续转授，方便但会扩大权限传播面，生产环境通常只在明确需要委派时才打开。

### 第 3 步：部署到 ClickHouse Cloud

最后，要把这份 terraform 配置部署到你的 ClickHouse Cloud 组织，先运行 `terraform init` 下载 provider，然后运行 `terraform apply`。几分钟之后，ClickHouse 服务与数据库相关资源就创建好了。

```text
% terraform apply
Terraform used the selected providers to generate the following execution plan. Resource actions are indicated with the following symbols:
  + create

Terraform will perform the following actions:

  # clickhouse_service.service will be created
  + resource "clickhouse_service" "service" {
      + backup_configuration        = (known after apply)
      + cloud_provider              = "aws"
      + endpoints                   = (known after apply)
      + iam_role                    = (known after apply)
      + id                          = (known after apply)
      + idle_scaling                = true
      + idle_timeout_minutes        = 5
...
clickhouse_service.service: Creating...
clickhouse_service.service: Still creating... [10s elapsed]
...
clickhouse_service.service: Creation complete after 6m36s
...
clickhousedbops_role.reader_email_logs: Creating...
clickhousedbops_role.reader_phone_logs: Creating...
clickhousedbops_database.logs: Creating...
clickhousedbops_user.ryan: Creating...
clickhousedbops_user.carol: Creating...
clickhousedbops_user.jill: Creating...
...
Apply complete! Resources: 12 added, 0 changed, 0 destroyed.
```

之后你可以用 [ClickHouse Client CLI](https://clickhouse.com/docs/interfaces/cli) 以 `default` 用户登录，在这个 `logs` 数据库里创建 `email_logs` 与 `phone_logs` 两张表，把预期的数据分别加载进去，然后确认用户创建正确、且每个用户都拥有正确的角色与数据库权限。

提示：连上数据库执行 SQL 命令 `SELECT * FROM system.role_grants`，即可查看所有数据库用户与角色，以及各自的对应关系。

恭喜！你已经成功用两个官方支持的 ClickHouse Terraform provider 配置好了 ClickHouse Cloud 服务、数据库、用户、角色与数据库权限。

### 用 Terraform 管理自建的 ClickHouse

现在假设你不是 ClickHouse Cloud 客户（[这里](https://clickhouse.com/)提供免费试用！）。这个新的 clickhousedbops provider 同样支持那些希望用 Terraform 管理自建 ClickHouse 数据库用户、角色与权限授予的客户，无论这些实例跑在自己的云环境还是本地环境。

为了支持这些开源 ClickHouse 部署，如果用户拥有多个副本，可以在每个 clickhousedbops 资源定义里定义一个 `cluster_name` 变量（database 资源[示例](https://registry.terraform.io/providers/ClickHouse/clickhousedbops/latest/docs/resources/role#optional)）。这样资源会在该集群的所有副本上创建。如果省略它，资源只会创建在承载该查询的那个副本上。我们建议在访问多副本集群时始终设置这个字段。

> **Note**：使用 ClickHouse Cloud 集群时，该字段必须保持为 null。使用自建 ClickHouse 实例时，只有在副本数大于一、且你**没有**为 [user_directory](https://clickhouse.com/docs/operations/server-configuration-parameters/settings#user_directories) 使用 'replicated' 存储的情况下，才应为非 database 资源设置该字段。

你的 clickhousedbops database 资源应当这样定义：

```hcl
resource "clickhousedbops_database" "logs" {
  name = "logs"
  cluster_name = "cluster1"
  comment = "Database for logs"
}
```

> 💡 **译注**：`cluster_name` 这条注意事项之所以容易踩坑，是因为 ClickHouse 的 DDL 默认只落在「收到查询的那一个节点」上——它不像某些系统那样有全局元数据服务自动同步。对 `database` 资源，如果 `user_directories` 已经配成 replicated 存储，元数据本身走 keeper 同步，再手动指定 cluster_name 反而可能重复执行；而对 user / role / grant 这类资源，权限信息默认存在本地 `access` 目录，不显式指定集群就只能在一个副本上生效，于是出现「同一个用户在这个节点能登录、换个节点就报没权限」的诡异现象。所以判据是：**对象元数据是否已经通过 replicated 存储共享**——共享了就不必（也不该）再指定，没共享就必须指定，否则声明式配置的实际生效范围会小于你的预期。

## 试用并给我们反馈

希望这套新的 Terraform 支持能让 ClickHouse 基础设施的管理更简单、更可靠。我们鼓励感兴趣的用户试用我们的 terraform provider，并直接在任一 GitHub 仓库里开 issue 给我们反馈——[ClickHouse](https://github.com/ClickHouse/terraform-provider-clickhouse) 或 [Clickhousedops](https://github.com/ClickHouse/terraform-provider-clickhousedbops)。

---

## 总结

- **两个 provider 是两层，不是二选一**：`clickhouse` 面向云控制平面（服务、私有端点、TDE 密钥），`clickhousedbops` 面向库内数据平面（库、用户、角色、权限），同一个 `main.tf` 里协作。
- **权限建模建议走「角色」而不是「直接授权」**：角色可复用、可审计，用户与权限解耦后，加人只加一次 `grant_role`。
- **`cluster_name` 是自建集群的必要开关**：多副本且未对 `user_directory` 使用 replicated 存储时必须显式指定，否则资源只落在单副本；Cloud 环境必须留空。
- **凭据绝不写进 terraform 文件**：官方在文中两次提醒，应使用独立的 variables 文件或外部密钥管理，示例里的明文 `password = "test"` 只是演示。
- **落地节奏要有预期**：示例中仅服务创建就花了 6 分 36 秒，整体 `apply` 创建 12 个资源；把库表 DDL 留在 Terraform 之外、apply 之后用 CLI 完成，是文中推荐的分工。
- 一句话：这次补齐的是「基础设施即代码」里最后一段手工路径——现在连「谁能查哪张表」也是 review 得到的 diff 了。
