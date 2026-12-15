# ClickPipes 的 Terraform 与 OpenAPI 支持正式可用

> 原文标题：Terraform & OpenAPI for ClickPipes is now Generally Available
> 原文链接：https://clickhouse.com/blog/terraform-ga
> 发布日期：2026-04-23
> 原文作者：Marta Paes

---

## 核心要点

- ClickPipes 的 **Terraform 资源与 OpenAPI 端点正式可用（GA）**，Terraform provider 从 **v3.14.0** 起提供稳定版本支持，OpenAPI 端点也同时脱离 beta。
- 补齐了 beta 期间最大的缺口：现在 **CDC ClickPipes（Postgres、MySQL、MongoDB）也能用代码创建**，此外新增 BigQuery 与 Azure Blob Storage 连接器、S3 与 GCS 的 unordered 模式，以及 reverse private endpoint 的创建与管理。
- 十个操作全部一一映射到 Terraform 资源或 OpenAPI 端点：List、Create、Read、Update、Stop、Resume、Update settings、Scale、Trigger resync、Delete，UI 里能做的事基本都能用代码做。
- 唯一还没有程序化接口的是 **SSH tunneling**，官方正在做；这是目前 UI 与 API 之间唯一的功能落差点。
- 已有 ClickPipes 可以用 `import` 块加 `terraform plan -generate-config-out=generated.tf` 纳管，但 Postgres CDC 场景有一个已知限制：必须先把 `stopped` 设为 `true` 才能在一次 apply 里写入凭证。

## 导读

这是一则 GA 公告，但它的实质内容比「某个功能正式发布」更多：文章给出了「ClickOps 转向 infrastructure-as-code」这一判断的完整理由，然后用两张表和一整套可复制的示例说明了 ClickPipes 在代码里到底怎么用。最值得带走的是三点：第一，CDC 类 Pipe（Postgres/MySQL/MongoDB）现在可以纯代码创建，这是 beta 阶段拿不下的硬缺口；第二，从「列 Pipe、建 Pipe、改配置、暂停恢复、扩缩容、触发重同步、删除」到 OpenAPI 的具体动词有一张完整映射表，可以照着写 CI 流程；第三，纳管存量 Pipe 的 import 工作流有一个反直觉的前置条件——Postgres CDC 要先置 `stopped = true`，否则凭证写不进 state。用过 Terraform 的团队读完可以直接落地，不用再回查 UI。

---

> **TL;DR**
>
> 用 Terraform 和 OpenAPI 以「代码」方式创建与管理 ClickPipes 资源，现在已覆盖全部连接器，可用性也更好了。

ClickOps（*也就是*在用户界面里点按钮）用在新产品上手阶段很有效，但随着你迈向生产环境，通常会切换到另一种方式，让资源可以更自动化、带版本控制地管理：也就是「基础设施即代码」。

在建设 ClickHouse Cloud 的过程中，我们的目标之一是把它做成 API-first：**你在用户界面上能做的每一个动作，都应该也能通过程序化接口完成**，从而融入你现有的部署流程（也能被 agent 调用 🤖）。ClickPipes 是 ClickHouse Cloud 的托管数据摄取平台，自然也不例外。

---

## 今天就开始

现在就注册 ClickHouse Cloud，试用 ClickPipes 无缝的数据摄取！

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-475-get-started-today-sign-up&utm_blogctaid=475)

---

今天，我们宣布 ClickPipes 的 Terraform 资源与 OpenAPI 端点**正式可用**！虽然我们[去年就为这两个接口引入了 beta 支持](https://clickhouse.com/blog/evolution-of-clickpipes)，但当时还有一些功能与易用性上的缺口，导致**并非所有**用户都能把 ClickPipes 当作代码来管理。其中最突出的是连接器覆盖不全——而现在，你也可以用代码创建 CDC ClickPipes（Postgres、MySQL、MongoDB）了！

## **支持哪些能力？** {#what_is_supported}

除了支持 CDC ClickPipes，我们还在这两个接口发布时补上了新的 ClickPipes 连接器与功能（*例如* BigQuery 与 Azure Blob Storage 连接器、S3 与 GCS 的 unordered 模式），并回填了一些重要缺口，比如创建与管理 reverse private endpoint 的支持。这意味着你在 ClickPipes UI 里很难找到某个能力是 OpenAPI 或 Terraform 没有暴露的。除非那个能力是 SSH tunneling——不过我们正在做！

现在每个操作都清晰地映射到 [ClickHouse Terraform provider](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest/docs) 的一个资源，或一个 [OpenAPI 端点](https://clickhouse.com/docs/cloud/manage/api/swagger)：

| 操作 | Terraform | OpenAPI |
| :---- | :---- | :---- |
| 列出 | `terraform state list` | `GET /clickpipes` |
| 创建 | 添加资源 + `terraform apply` | `POST /clickpipes` |
| 读取 | `terraform show / refresh` | `GET /clickpipes/{id}` |
| 更新 | 改配置 + `terraform apply` | `PATCH /clickpipes/{id}` |
| 停止 | `stopped = true` + `terraform apply` | `PATCH /clickpipes/{id}/state {"action": "stop"}` |
| 恢复 | `stopped = false` + `terraform apply` | `PATCH /clickpipes/{id}/state {"action": "start"}` |
| 更新设置 | 改 `settings` 块 + `terraform apply` | `PUT /clickpipes/{id}/settings` |
| 扩缩容 | 改 `scaling` 块 + `terraform apply` | `PATCH /clickpipes/{id}/scaling` |
| 触发重同步 | `trigger_resync = true` + `terraform apply` | `PATCH /clickpipes/{id}` |
| 删除 | `terraform destroy` | `DELETE /clickpipes/{id}` |

如果你要从零开始创建 ClickPipe，请从下文*操作指南：配置一个新的 ClickPipe*读起。如果你已经有 Pipe 在跑、想把它们纳入版本控制，请参阅下文*操作指南：导入现有 ClickPipes*。

> 💡 **译注**：这张表里「Terraform 一列都是 `terraform apply`」这件事值得单独解释一下，因为它正是 Terraform 与裸调 REST API 的本质区别。OpenAPI 把每个动作拆成不同的动词与路径（`PATCH /state` 停、`PUT /settings` 改设置、`PATCH /scaling` 扩缩容），调用方必须知道当前想改哪一个子资源；而 Terraform 只让你声明「最终状态应该是什么」，由 provider 自己算差异、挑出该发哪个请求。所以表格左列看起来重复，其实是把「声明式」这件事压平了——真正的价值在于幂等：CI 里重复跑 `terraform apply` 不会把已经停掉的 Pipe 再停一次，也不会漏掉某个字段。

## 操作指南：配置一个新的 ClickPipe

#### 创建 Cloud API key

**1\.** ClickHouse Terraform provider 通过 [Cloud API](https://clickhouse.com/docs/cloud/manage/cloud-api) 与你 ClickHouse Cloud 服务交互，因此你需要一个有效的 API key 用于认证。如果你第一次用这个 provider，第一步就是新建一个 API key。进入 **Organization > API keys > New API key**，记下（或下载）系统给出的 **Key ID** 与 **Key Secret** 这一对凭证。

![](https://clickhouse.com/uploads/terraform_clickpipes_apr2026_image2_c51c42d023.png)

**2\.** 接下来配置 provider。为了让凭证不进入源码仓库，我们建议使用 [Terraform 变量](https://developer.hashicorp.com/terraform/language/values/variables) 加一个 `terraform.tfvars` 文件，并把后者加进 `.gitignore`：

**variables.tf**

```bash
variable "organization_id" {
  description = "ClickHouse Cloud organization ID"
  type        = string
}

variable "service_id" {
  description = "ClickHouse Cloud service ID"
  type        = string
}

variable "token_key" {
  description = "ClickHouse Cloud API key ID"
  type        = string
  sensitive   = true
}

variable "token_secret" {
  description = "ClickHouse Cloud API key secret"
  type        = string
  sensitive   = true
}
...
```

**terraform.tfvars**

```bash
organization_id   = "" # your org ID from cloud.clickhouse.com
service_id        = "" # target ClickHouse service ID
token_key         = "" # API key ID
token_secret      = "" # API key secret
...
```

#### 配置一个 ClickPipes 资源

在这个例子里，我们为一个 [Postgres CDC ClickPipe](https://clickhouse.com/docs/integrations/clickpipes/postgres) 配置资源，用来把 Postgres 数据库里的变更以接近实时的方式持续摄取进 ClickHouse。请注意：创建 CDC ClickPipe 之前，务必先按照数据源的[配置指南](https://clickhouse.com/docs/integrations/clickpipes/postgres#prerequisites)操作，那里会带你完成在上游打开复制的前提配置。

**1\.** 准备好创建 ClickPipe 之后，往 Terraform 配置里加一个新的 [`clickhouse_clickpipe` 资源](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest/docs/resources/clickpipe)，把 `postgres` 作为 source 属性。下面是一个基础配置示例：它创建一个 ClickPipe，同步 Postgres 的一张表（`public.firenibble`），并用 `cdc` 把 `source_table` 上的任何新变更（*也就是* insert、update、delete）传播到 ClickHouse Cloud 里的 `target_table`。

**main.tf**

```bash
terraform {
 required_providers {
   clickhouse = {
     source  = "ClickHouse/clickhouse"
     version = ">= 3.14.0"
   }
 }
}

provider "clickhouse" {
 organization_id = var.organization_id
 token_key       = var.token_key
 token_secret    = var.token_secret
}

resource "clickhouse_clickpipe" "pg_pipe" {
 name       = "tf-postgres-clickpipe"
 service_id = var.service_id

 source = {
   postgres = {
     host     = var.postgres_host
     port     = 5432
     database = var.postgres_database

     credentials = {
       username = var.postgres_user
       password = var.postgres_password
     }

     settings = {
       replication_mode = "cdc"
     }

     table_mappings = [
       {
         source_schema_name = "public"
         source_table       = "firenibble"
         target_table       = "public_firenibble"
       }
     ]
   }
 }

 destination = {
   database = "default"
 }
}
```

**2\.** 现在你已经把 Cloud API 凭证与资源配置交给 Terraform 了，可以开始部署。先跑 `terraform init` 安装 ClickHouse provider，再跑 `terraform apply` 创建 Pipe。Terraform 会输出执行计划，并在真正动手前提示你确认：

```bash
terraform apply

...
Plan: 1 to add, 0 to change, 0 to destroy.

Do you want to perform these actions?
  Terraform will perform the actions described above.
  Only 'yes' will be accepted to approve.

  Enter a value: yes

clickhouse_clickpipe.pg_pipe: Creating...
clickhouse_clickpipe.pg_pipe: Still creating... [00m10s elapsed]
clickhouse_clickpipe.pg_pipe: Creation complete after 11s [id=10128f88-100c-4830-b480-e242fa89570f]

```

大功告成！你用程序化方式创建的第一个 CDC ClickPipe 已经跑起来了。去 ClickHouse Cloud 控制台确认一下它确实在那儿（在 **Data sources > ClickPipes** 下面），正在持续摄取数据。

![](https://clickhouse.com/uploads/terraform_clickpipes_apr2026_image1_1ac36961ee.png)

不同 Pipe 类型、摄取模式与网络配置下的 Terraform 配置示例，都可以在 [provider 仓库](https://github.com/ClickHouse/terraform-provider-clickhouse)里找到。

## **操作指南：导入现有 ClickPipes**

*以下步骤在 HashiCorp Terraform v1.5+ 上测试过。这套导入流程应该与替代实现（例如 OpenTofu）大体兼容，但最低版本与基础方法可能有差异。*

如果你已经有一个使用 ClickHouse Terraform provider 的项目，可以把现有 ClickPipes 导入 Terraform state，然后开始把它们当代码管理，而不是手工配置。

**1\.** 用 Cloud API 取回目标组织与服务下已有的 ClickPipes：

```shell
curl -s \
  "https://api.clickhouse.cloud/v1/organizations/$ORG_ID/services/$SERVICE_ID/clickpipes" \
  -u "$KEY_ID:$KEY_SECRET" | jq -r '.result[] | "\(.id)\t\(.name)"'

1667855d-1646-4693-8cac-60e1c386ccb1    existing_pg_pipe
2e4c3974-025e-47a0-861b-4c200b6c0249    existing_mysql_pipe
76a42195-ef25-40fc-ae3d-31733d377f77    existing_mongo_pipe
```

**2\.** 编辑配置文件，为你想要导入 Terraform 的每个 ClickPipe 加上 import 块：

```bash
...
import {
  to = clickhouse_clickpipe.existing_pg_pipe
  id = "<service_id>:1667855d-1646-4693-8cac-60e1c386ccb1"
}
...
```

**3\.** 从现有资源生成 Terraform 资源定义：

```shell
terraform plan -generate-config-out=generated.tf
```

检查 `generated.tf`，把 Terraform 无法从 state 里取回的那些敏感字段（比如凭证）补上。

```bash
# __generated__ by Terraform
# Please review these resources and move them into your main configuration files.

# __generated__ by Terraform
resource "clickhouse_clickpipe" "pg_pipe" {
…
credentials    = {
username = var.postgres_user
password = var.postgres_password
}
…}
```

**4\.** 跑 `terraform plan` 确认没有意料之外的 diff，再跑 `terraform apply` 收尾。

*注意：对于 Postgres CDC ClickPipes，你需要在跑 `terraform apply` 之前，先在资源定义里把 `stopped` 设为 `true`。这样 Terraform 会在一次执行里暂停这个 Pipe 并把凭证写进 state。完成之后，把 `stopped` 改回 `false` 再 apply 一次即可恢复运行。这是一个[已知限制](https://github.com/ClickHouse/terraform-provider-clickhouse/issues/497)。*

> 💡 **译注**：这条「先停再启」的限制看起来像是 provider 的偷懒，实际原因是凭证的敏感性碰上 Terraform 的 plan/apply 两阶段模型。Terraform 在 apply 时只写「有变化的字段」，而暂停中的 Pipe 才会接受凭证更新——运行中的 Pipe 拿不到写入窗口，于是凭证进不了 state。把 `stopped` 置真，等于强制制造一个可写窗口；写完之后 state 里有了凭证，第二次 apply 才有内容可提交。所以这不是绕路，而是必须记住的落地顺序：顺序错了，state 会缺字段，后续每次 plan 都会显示无意义的 diff。

## 接下来做什么？

ClickPipes 资源从 [v3.14.0](https://github.com/ClickHouse/terraform-provider-clickhouse/releases/tag/v3.14.0) 起，已在 ClickHouse Terraform provider 的稳定版本中提供；OpenAPI 端点也已从 beta 毕业（[spec](https://clickhouse.com/docs/cloud/manage/api/swagger)）。随着 ClickPipes 演进，我们会继续把 Terraform 与 OpenAPI 当作一等接口，纳入我们的「完成定义」之中。我们正在积极处理上面提到的这类复杂的易用性限制，以及呼声很高的 **SSH tunneling** 配置支持！

如果你在用 Terraform 与 OpenAPI 配置和管理 ClickPipes 时遇到问题或有反馈，请联系我们的团队。很快我们也会让 ClickPipes 出现在[最近发布的 ClickHouse CLI](https://clickhouse.com/blog/introducing-clickhousectl-official-cli-for-clickhouse-local-and-cloud)里；几周后再详聊！

---

## 今天就试试 ClickPipes

想摆脱 ETL 的复杂度、降低数据搬运成本吗？现在就试试 ClickPipes，在 ClickHouse Cloud——世界上最快的分析数据库——上体验完全托管的原生集成。

[试试 ClickPipes](https://clickhouse.com/cloud/clickpipes?loc=blog-cta-476-try-clickpipes-today-try-clickpipes&utm_blogctaid=476)

---

## 总结

- **这次 GA 的实质是「补齐覆盖」**：beta 阶段缺的不是接口本身，而是连接器与功能是否齐全。CDC 类 Pipe（Postgres/MySQL/MongoDB）、BigQuery、Azure Blob Storage、S3/GCS unordered 模式、reverse private endpoint 都在这次补齐，才让「UI 能做的代码也能做」这句话成立。
- **版本与边界要记清**：Terraform provider 从 v3.14.0 起稳定支持；唯一仍无程序化接口的是 SSH tunneling，也正因如此，纯 Terraform 方案目前还覆盖不了需要跳板机的网络拓扑。
- **十个操作一一映射到资源或端点**，可以按那张表直接写 CI：声明式（Terraform）负责幂等收敛，命令式（OpenAPI）负责精确动作，两者在 Stop/Resume、触发重同步、扩缩容这些「动作型」操作上的语义差别最值得体会。
- **存量纳管走 import 流程**：先 `curl` 列出 Pipe 拿 id，再写 `import` 块，用 `terraform plan -generate-config-out=generated.tf` 生成定义，补上敏感字段后 plan/apply。
- **最容易踩的坑在 Postgres CDC**：导入时必须先置 `stopped = true` 才能在一次 apply 中写入凭证，写完再置回 `false`。这是 provider 的已知限制，不按顺序做会在 state 里留下缺字段，之后每次 plan 都报无意义的 diff。
