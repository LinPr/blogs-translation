# ClickHouse Terraform Provider 开始支持 ClickStack

> 原文标题：Announcing support for ClickStack in the ClickHouse Terraform provider
> 原文链接：https://clickhouse.com/blog/clickstack-terraform-provider
> 发布日期：2026-08-14
> 原文作者：Jordan Simonovski

---

## 核心要点

- 官方 Terraform Provider `ClickHouse/clickhouse` 从 **v3.25 起以 beta 形式** 支持 ClickStack 资源，自建版与 ClickHouse Cloud 上的 Managed ClickStack 都覆盖。
- 纳入版本管理的是整套可观测性配置：**看板（dashboard）、告警、数据源、已保存查询、连接、webhook**，都可以走 `terraform plan` / `terraform apply`。
- 没有另起炉灶发一个 ClickStack Provider，而是作为 `ClickHouse/clickhouse` 内部的一个**独立 service module**，避免重复的发布、测试、文档与鉴权代码。
- 看板的 `dashboard_json` 在 `terraform plan` 阶段就会调用 ClickStack 校验 API 做语法与结构校验，**非法配置在 apply 之前就被拦下**。
- 计费口径不变：Cloud 侧复用 organization ID + Cloud API key，自建侧改用 `CLICKSTACK_ENDPOINT` 与个人 API access key。
- 已存在的看板可以用 `terraform import` 接管，也可以在 ClickStack UI 里点 Terraform 图标，**导出 import block 和资源配置**。

## 导读

这篇是产品发布公告：ClickHouse 的官方 Terraform Provider 正式把 ClickStack 纳管，让看板、告警、数据源这些可观测性配置也能像基础设施一样进 Git、过代码评审、按环境复制。文章首先解释为什么把它塞进已有的 `ClickHouse/clickhouse` 而不是发布新 Provider，然后讲为了让 Terraform 能用而对 ClickStack API 做的改动（具名类型、整数类型统一、结构化错误、加校验端点），最后给出 Cloud 与自建两条凭证路径的完整配置示例和 import/导出流程。如果你是那种「staging 和 production 各有一份看板，改一次要两边手点」的团队，这篇值得从头到尾读一遍。

---

## 概述

ClickHouse Terraform Provider 现在可以管理自建部署和 ClickHouse Cloud 上的 ClickStack 资源了。看板、告警、数据源、已保存查询、连接和 webhook 都可以存进版本控制系统，并用惯常的 `terraform plan` 与 `terraform apply` 工作流来管理。

为一个服务做的看板，很少只停在一个环境里。它会在 staging 和 production 里被重新做一遍，连带着过滤器、已保存查询和告警一起。这些副本一旦存在，想让它们保持一致，就只能靠反复在 UI 里改，再逐个环境人工核对。

现在 ClickStack 的配置可以跟其余基础设施走同一套流程了。官方 ClickHouse Terraform Provider 已支持自建部署和 ClickHouse Cloud 上的 ClickStack 资源。看板、告警、数据源、已保存查询、连接和 webhook 可以放在版本控制里、经过代码评审，再用 `terraform plan` 和 `terraform apply` 部署。

自建 ClickStack 与 Managed ClickStack 的支持，从 **v3.25 起以 beta 形式** 出现在常规 Provider 发布中。因此随着我们收集到更多生产反馈，它们的行为和配置方式都可能发生变化。

## ClickHouse Terraform Provider

ClickHouse 维护着两个职责不同的官方 Terraform Provider：

- `ClickHouse/clickhouse` 管理 ClickHouse Cloud 控制面里的资源，包括服务、私有端点、ClickPipes、组织权限和 Managed Postgres。
- `ClickHouse/clickhousedbops` 连接到一个 ClickHouse 实例，管理数据库层面的用户、角色、授权和数据库。

ClickStack 的支持属于 `ClickHouse/clickhouse`。在来自 ClickStack 用户的反馈里，无论是自建还是 Cloud 部署，Terraform 都是出现频次最高的需求。我们最初把它当作一个独立的项目在推进，但很快意识到：再发布一个 Provider，等于把发布、测试、文档和鉴权代码全部重做一遍。

因此 ClickStack Provider 最终作为 `ClickHouse/clickhouse` 内部一个专门的 service module 加入，其资源与数据源和 ClickHouse Cloud、Postgres 的实现保持隔离。用户依旧只装一个 Provider，走同一条发布路径。

这同时让 ClickHouse Cloud 上的鉴权保持一致。ClickStack 资源使用与 Provider 其余部分相同的 organization ID 和 Cloud API 凭证，再用一个 ClickStack service ID 指定目标部署。自建的开源 ClickStack 则用自己的 endpoint 和个人 API access key。两种配置后面都会演示。

![terraform_aug2026_image6.png](https://clickhouse.com/uploads/terraform_aug2026_image6_a281dd9a9c.png)

## 构建在 ClickStack API 之上

Terraform 资源需要一个可预测的 API 契约。资源标识符必须在读取和更新之间保持稳定；create、update、delete、import 的行为必须明确；错误也要有足够的结构，好让规划阶段失败时能把用户指回具体出错的字段。

今年早些时候的 [ClickStack API 工作](https://clickhouse.com/blog/clickstack-api)，把可观测性资源通过既有的 ClickHouse Cloud 服务路径暴露出来：

`/v1/organizations/{organizationId}/services/{serviceId}/clickstack/…`

为了支撑基础设施工具，API 定义本身也需要改动：内联 schema 换成具名类型，数值字段统一声明为 integer，校验失败则带上结构化的错误详情。这些改动让 OpenAPI 契约可以被生成式客户端消费，也给 Terraform 提供了足够的信息去清晰地报告配置错误。

管理看板还带来一个额外要求：看板定义是以 JSON 提供的，必须在应用之前先做校验。在 `terraform plan` 期间，只要校验端点可用，Provider 就会把定义发给 ClickStack 的校验 API。于是非法配置在 `terraform apply` 真正改动任何东西之前就被发现。

![terraform_aug2026_image5.png](https://clickhouse.com/uploads/terraform_aug2026_image5_11f153da5f.png)

> **Note**
> 如果校验端点不可用（例如 ClickStack 版本较旧），Provider 会发出警告而不是阻塞 `terraform plan`，校验随后推迟到 `terraform apply` 时进行。

有了这些改动，用户就能通过 ClickHouse Terraform Provider，在开源自建和 Managed ClickStack 两种部署上管理 ClickStack 资源。

## 使用 ClickStack 资源

下面的示例用 Provider 配置 ClickHouse Cloud 上的 Managed ClickStack，但同一个 [clickhouse\_clickstack\_dashboard](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest/docs/resources/clickstack_dashboard) 资源在开源自建的 ClickStack 上同样可用。资源定义完全一样，差别在于两种部署的鉴权方式和 team 作用域。

你需要 Terraform 1.5 或更高版本、至少 `3.25` 版的 ClickHouse Provider，以及一个已经存在的 Managed ClickStack 服务。下面这个看板还假设你已经配好了 OpenTelemetry logs 数据源和 ClickHouse 连接。

### 创建 ClickHouse Cloud API key

Provider 会代表你调用 ClickHouse Cloud API。在 ClickHouse Cloud 控制台打开 `Organization → API keys`，选择 `New API key`，创建一个具备 Service Admin 或 Org Admin 权限的 key。把 key ID 和 secret 存到安全的地方。

[secret.mp4 演示视频](https://clickhouse.com/uploads/secret_e3632d8692.mp4)

你还需要两个非机密标识符：

* 该 ClickHouse Cloud 组织的 organization ID。
* 你想让 Terraform 管理的那个 Managed ClickStack 服务的 service ID。

两者都可以从 Cloud 控制台复制。注意 service ID 必须是你在其中打开 ClickStack 的那个服务，而不是同一组织下的其他 ClickHouse 服务。

[ids.mp4 演示视频](https://clickhouse.com/uploads/ids_29adf3a37d.mp4)

> **Note**
> **Cloud 与自建的凭证差异** —— ClickHouse Cloud 使用 organization ID、Cloud API key ID、Cloud API secret 和 ClickStack service ID。一个 Managed ClickStack 服务对应一个 team，所以不要在 Cloud 资源上再设置 team。反过来，自建 ClickStack 用的是 `CLICKSTACK_ENDPOINT` 和 `CLICKSTACK_API_KEY`，其中的 key 必须是在 [ClickStack UI 里创建的](https://clickhouse.com/docs/clickstack/api-reference#open-source-clickstack-2)个人 API access key。要操作非默认 team 时，把资源的 team 属性设为对应的 team ID。不要在同一个未加别名的 provider block 里同时配置 Cloud 和自建凭证。

### 导出 Cloud 凭证

Provider 从环境变量读取凭证。这样凭证不会出现在 Terraform 文件里，也不会被误提交进 `terraform.tfvars`。

```
export CLICKHOUSE_ORG_ID="<organization-id>"
export CLICKSTACK_SERVICE_ID="<managed-clickstack-service-id>"
export CLICKHOUSE_CLOUD_API_KEY="<api-key-id>"
export CLICKHOUSE_CLOUD_API_SECRET="<api-key-secret>"
```

自建部署则把上面这些 Cloud 环境变量换成：

```
export CLICKSTACK_ENDPOINT="https://clickstack.example.com"
export CLICKSTACK_API_KEY="<personal-api-access-key>"
```

在部署流水线里跑 Terraform 时，请使用 CI 系统自带的密钥存储，变量名可以保持不变。

在这个示例里我们要导入看板对象。看板通过 ID 引用 ClickStack 的数据源和连接。你可以用上面导出的凭证，从 ClickStack API 取出可用的取值。

```
curl --silent \
  --user "${CLICKHOUSE_CLOUD_API_KEY}:${CLICKHOUSE_CLOUD_API_SECRET}" \
"https://api.clickhouse.cloud/v1/organizations/${CLICKHOUSE_ORG_ID}/services/${CLICKSTACK_SERVICE_ID}/clickstack/sources" \
| jq -r '["SOURCE_ID","KIND","CONNECTION_ID","NAME"], (.result[] | [.id, .kind, .connection, .name]) | @tsv' \
| column -t -s $'\t'
```

复制你想让看板查询的那个日志数据源及其对应连接的 ID，作为输入变量传给 Terraform：

```
export TF_VAR_logs_source_id="68d20d409bc8769c8984585f"
export TF_VAR_connection_id="68b6b6dd5d2cada7d1c593ac"
```

### 配置 Provider

为这个示例建一个空目录，然后把下面这段 Provider 配置加进 `main.tf`：

```
terraform {
  required_version = ">= 1.5.0"

  required_providers {
    clickhouse = {
      source  = "ClickHouse/clickhouse"
      version = "~> 3.24.0"
    }
  }
}

provider "clickhouse" {}

variable "logs_source_id" {
  type = string
}

variable "connection_id" {
  type = string
}
```

> **Note**
> 这里 provider block 是空的，因为上面四个环境变量已经提供了它的 Cloud 配置。只有在自建部署里操作非默认 team 时，才需要给看板资源加上 `team = var.team_id`。

### 定义看板

把看板资源加进 `main.tf`。这个示例创建一张日志图表，按服务统计随时间的日志条数：

```
variable "logs_source_id" {
  description = "ID of the ClickStack logs source used by the dashboard"
  type        = string
}

resource "clickhouse_clickstack_dashboard" "simple_logs" {
  dashboard_json = jsonencode({
    name    = "simple logs dashboard"

    tiles = [
      {
        name = "Log count over time by service",
        id = "9kcn995dbkdxjlw3jj28k"
        x  = 0
        y  = 0
        w  = 24
        h  = 11

        config = {
          name                        = "Logs over time"
          sourceId                    = var.logs_source_id
          displayType                 = "line"
          granularity                 = "auto"
          alignDateRangeToGranularity = true

          select = [
            {
              aggFn                = "count"
              aggCondition         = ""
              aggConditionLanguage = "lucene"
              valueExpression      = ""
            }
          ]

          where         = ""
          whereLanguage = "lucene"
          groupBy       = "ServiceName"
        }
      }
    ]

    filters    = []
    containers = []
  })
}

output "dashboard_id" {
  value = clickhouse_clickstack_dashboard.simple_logs.id
}
```

`dashboard_json` 的值对应 ClickStack v2 看板 API。把它放在 `jsonencode` 里，你就能直接用 Terraform 变量，而不必手工拼 JSON 字符串。

### 规划并应用改动

初始化目录，格式化并校验配置，然后查看 plan：

```
terraform init
terraform fmt
terraform validate
terraform plan
```

ClickStack 资源目前是 beta。Terraform 在校验和规划时会打印一条 beta 警告，这是预期行为。确认 plan 里有一条待新增的 `clickhouse_clickstack_dashboard` 资源，然后 apply：

```
dalemcdiarmid@Mac clickstack_terraform % terraform apply

Terraform used the selected providers to generate the following execution plan. Resource actions are indicated with the following symbols:
  + create

Terraform will perform the following actions:

  # clickhouse_clickstack_dashboard.simple_logs will be created
  + resource "clickhouse_clickstack_dashboard" "simple_logs" {
      + dashboard_json  = jsonencode(
            {
              + containers = []
              + filters    = []
              + name       = "simple logs dashboard"
              + tiles      = [
                  + {
                      + config = {
                          + alignDateRangeToGranularity = true
                          + displayType                 = "line"
                          + granularity                 = "auto"
                          + groupBy                     = "ServiceName"
                          + name                        = "Logs over time"
                          + select                      = [
                              + {
                                  + aggCondition         = ""
                                  + aggConditionLanguage = "lucene"
                                  + aggFn                = "count"
                                  + valueExpression      = ""
                                },
                            ]
                          + sourceId                    = "68d20d409bc8769c8984585f"
                          + where                       = ""
                          + whereLanguage               = "lucene"
                        }
                      + h      = 11
                      + id     = "9kcn995dbkdxjlw3jj28k"
                      + name   = "Log count over time by service"
                      + w      = 24
                      + x      = 0
                      + y      = 0
                    },
                ]
            }
        )
      + id              = (known after apply)
      + normalized_json = (known after apply)
    }

Plan: 1 to add, 0 to change, 0 to destroy.

Do you want to perform these actions?
  Terraform will perform the actions described above.
  Only 'yes' will be accepted to approve.

  Enter a value: yes

Apply complete! Resources: 1 added, 0 changed, 0 destroyed.

Outputs:

dashboard_id = "6a7daffaecf5dee21ed130c6"
```

apply 完成后，打开该服务的 **ClickStack → Dashboards**。新看板里应该包含上面的 tile，Terraform 也会把看板 ID 作为 output 打印出来。

![terraform_aug2026_image4.png](https://clickhouse.com/uploads/terraform_aug2026_image4_64cd2106c4.png)

> **Warning**
> **保持单一事实来源。** 一张看板要么交给 Terraform 管，要么在 ClickStack UI 里改。这个资源不会把 UI 上的改动识别为漂移（drift）。这些改动会一直留着，直到 `dashboard_json` 发生变化——那一刻 Terraform 会替换整份看板定义，把这些改动覆盖掉。

想改看板名称、标签或 tile 配置，改完再跑一次 `terraform plan` 就能在应用前看到变更。如果是临时的测试部署，用完可以直接删掉看板：

```
terraform destroy
```

> 💡 **译注**：为什么 Provider 不把 UI 上的修改报成 drift？因为 Terraform 的漂移检测依赖 refresh：它把远端对象的当前状态读回来，再与 state 和配置比对。ClickStack 看板的读取接口返回的是服务端规范化之后的定义，而不是「谁改过哪里」，所以 UI 上的编辑与 state 之间的差异无法被区分成「用户改的」还是「服务端规范化的」。结果是：手工改的东西会静默存活，直到下一次 `dashboard_json` 变化触发整份替换才被抹掉。这决定了看板的所有权必须二选一，不能两边都改。

### 管理已有看板

已有的看板可以通过 `terraform import` 纳入 Terraform 管理。先加一个与之匹配的资源块，再按 ID 导入：

```
terraform import clickhouse_clickstack_dashboard.collectors <dashboard-id>
```

对于自建部署里属于非默认 team 的看板，import ID 要用 `<team-id>/<dashboard-id>`。完整的 schema 与 import 行为见 [ClickStack dashboard 资源文档](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest/docs/resources/clickstack_dashboard)。

考虑到大家过去都是手工创建资源的，我们也让「把已有 ClickHouse 资源导入 Terraform 配置」变得容易了很多。在 ClickStack 里打开你想纳管的资源（比如下面这张看板），点 Terraform 图标，把生成的 import block 复制进 `.tf` 文件，然后运行 `terraform plan -generate-config-out=generated-dashboard.tf`。这条工作流需要 Terraform 1.5 或更高版本。

[terraform_export.mp4 演示视频](https://clickhouse.com/uploads/terraform_export_2c790b0cbf.mp4)

你也可以批量导出所有已有资源并生成资源配置。

![terraform_aug2026_image3.png](https://clickhouse.com/uploads/terraform_aug2026_image3_60eaf0e2c4.png)

导出的文件随后可以用来把整个 ClickStack 部署纳入 Terraform 管理。例如：

```
cp ~/Downloads/hyperdx-import.tf .
terraform init
terraform plan -generate-config-out=generated-dashboard.tf
```

## 结论

ClickStack 资源现在可以跟随与其余基础设施相同的评审与部署流程。团队能跨环境复现可观测性配置、在应用前检查变更，并通过 import 把已有资源纳入 Terraform 管理。

把这项工作并进 `ClickHouse/clickhouse`，也意味着一个 Provider、一条发布路径，以及 Managed ClickStack 上一致的鉴权方式。同一批资源用 endpoint 加个人 API access key，也能作用于开源自建的 ClickStack。

ClickStack 支持已在 Provider 的 3.25.0 版本中提供。可以先从 [Provider 文档](https://registry.terraform.io/providers/ClickHouse/clickhouse/latest/docs#clickstack-alpha)看起，拿一张已有的看板试一试，遇到的问题或异常行为可以通过 Provider 的 [GitHub 仓库](https://github.com/ClickHouse/terraform-provider-clickhouse)反馈。

## 总结

- **它解决的是「配置漂移靠人肉对齐」**：看板、告警、数据源、已保存查询、连接、webhook 六类对象进了 Terraform，环境复制从「UI 里点一遍」变成 `terraform apply`。
- **只有一个 Provider**：ClickStack 是 `ClickHouse/clickhouse` 里的独立 service module，不引入第二个 Provider，因此凭证与发布路径都不变；自建侧只是把环境变量换成 `CLICKSTACK_ENDPOINT` + `CLICKSTACK_API_KEY`。
- **校验前移是这套集成的关键价值**：`dashboard_json` 在 plan 阶段就打到 ClickStack 校验 API，配置写错不会等到 apply 才发现；端点不可用时只是降级为警告，不阻塞。
- **所有权必须二选一**：UI 上的手工编辑不会被识别为 drift，会一直留着直到 `dashboard_json` 变化触发整份替换。要么全走 Terraform，要么就别在 UI 里改。
- **容易踩的坑**：正文说 ClickStack 支持从 v3.25 开始，但示例里的 `required_providers` 写的是 `~> 3.24.0`——实际应以 3.25 为准，否则资源类型根本不存在。另外 service ID 必须是你在其中打开 ClickStack 的那个 Managed ClickStack 服务，不能是同组织下别的 ClickHouse 服务。
- **beta 意味着还会变**：v3.25 提供的是 beta，行为与配置都可能随生产反馈调整，投入生产前留意 CHANGELOG。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1554-get-started-today-sign-up&utm_blogctaid=1554)

