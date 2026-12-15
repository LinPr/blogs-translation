# ClickStack API 进入 ClickHouse Cloud OpenAPI

> 原文标题：ClickStack APIs arrive in the ClickHouse Cloud OpenAPI
> 原文链接：https://clickhouse.com/blog/clickstack-api
> 发布日期：2026-03-03
> 原文作者：Alex Fedotyev

---

## 核心要点

- ClickStack 的资源现在可以通过 **ClickHouse Cloud API** 管理，端点挂在 `https://api.clickhouse.cloud/v1/organizations/{organizationId}/services/{serviceId}/clickstack/...` 之下。
- **不需要单独的凭证**：已经在用 ClickHouse Cloud API key 的团队可以直接发 ClickStack 请求，唯一要求是 key 具备 **Org Admin** 或 **Service Admin** 权限。
- 首批覆盖四类资源：**看板（Dashboards，完整 CRUD）、告警（Alerts，可绑到 tile 或已保存检索，走 webhook 通知）、Sources、Webhooks**——后两者主要用来查 ID，免去手工翻 UI。
- API 建出来的看板在 ClickStack UI 里**渲染完全一致**，布局与行为跟交互式搭建的没有区别；这意味着可以「UI 里搭、代码里管」。
- 为工具链做了专门投入：inline schema 换成命名类型、数字字段用 `integer` 而非 `number`、校验错误返回结构化详情而非不透明的 400——这些都是生成 SDK、写 Terraform provider 时会直接受益的细节。

## 导读

可观测性配置的漂移是个老问题：一套看板在 dev 建好，到了 staging 和 prod 就得手工重建一遍，环境越多、手工活越多、漏配告警的概率越大。这篇文章宣布的正是这件事的解药——把 ClickStack 的看板、告警、source、webhook 纳入 ClickHouse Cloud 的 OpenAPI，于是它们可以进版本控制、进 CI/CD、进 IaC 流水线。文章还花了不少篇幅讲 spec 本身的整洁度：为什么要用命名类型、为什么数字字段要用 `integer`，这些选择只有在真的去生成 SDK 或写 provider 时才会显出价值。

---

随着团队用 ClickStack 在更多服务和环境中扩展可观测性，保持配置一致本身就成了一种挑战。为一个服务做的看板，需要为下一个服务复制一遍；开发环境里配好的告警，需要在 staging 和 production 重新建一次。你运维的环境越多，手工工作量就越大，随之而来的漂移、漏配告警和不一致的风险也越高。

现在 ClickStack 资源已经进入 ClickHouse Cloud API，可观测性配置就可以活在你们的部署流水线、版本控制和 infrastructure-as-code 工作流里。看板跟着一个服务从 dev 一路走到 staging、再走到 production；告警与被监控的应用一起发布；配置在 pull request 里被评审，并通过 CI/CD 部署。

再加上路线图上的基于角色的访问控制等能力，这为生产级可观测性工作流打下了基础，让团队能用上管理应用代码时已有的那套控制手段。

[查看完整 API 参考](https://clickhouse.com/docs/cloud/manage/api/swagger#tag/ClickStack)

## 快速上手 {#getting_started}

如果你已经有 Managed ClickStack 服务和 ClickHouse Cloud API key，上手只需要几分钟。

**前置条件：** 一个包含 Managed ClickStack 服务的 ClickHouse Cloud 组织，以及一个具备 Service Admin 或 Org Admin 权限的 API key。

完整端点参考——包括所有受支持资源的请求与响应 schema——见 [ClickStack API 文档](https://clickhouse.com/docs/use-cases/observability/clickstack/api-reference)。OpenAPI spec 也可以[直接下载](https://api.clickhouse.cloud/v1)，用于生成 SDK，或导入 [Postman](https://www.postman.com/) 之类的工具做交互式探索。

## 现在能做什么 {#what_you_can_do_now}

API 覆盖了团队以编程方式管理 ClickStack 所需要的核心资源：

**看板（Dashboards）**可以通过 API 创建、读取、更新和删除，包括图表配置和看板级过滤器。通过 API 建出来的看板在 ClickStack UI 里渲染完全一致，布局和行为与你交互式搭建时得到的相同。

**告警（Alerts）**可以定义成绑定到看板 tile 或已保存检索上的规则，并通过 webhook 投递通知。

**Sources** 和 **Webhooks** 补齐了受支持的资源——列出已配置的数据源和 webhook 目标，以获取看板与告警配置所需的 ID，无需手工查找。

本次发布是 config-as-code 改进的第一批。我们会继续扩大覆盖面——面向 ClickStack 的 Terraform provider 正在积极开发中，更多资源类型也在路上。

## 工作原理 {#how_it_works}

ClickStack 端点与 ClickHouse Cloud API 的其余部分位于同一个基础路径之下：

```shell
https://api.clickhouse.cloud/v1/organizations/{organizationId}/services/{serviceId}/clickstack/...
```

**如果你已经在使用 ClickHouse Cloud API key，可以立即开始发起 ClickStack API 调用——不需要单独的凭证，也不需要 token 交换。**唯一的要求是该 API key 具备 Org Admin 或 Service Admin 权限。限定到特定服务的 API key 将能访问那些服务所对应的 ClickStack 团队，而 Org Admin 的 key 可以访问所有服务。

一个专门的 "Manage ClickStack API" 权限默认分配给 Org Admin 与 Service Admin 角色，更细粒度的访问控制计划在后续版本提供。

我们还在让 API spec 对工具链消费者更干净、更可预测上做了投入：inline schema 被替换为命名类型，数字字段使用 `integer` 而不是 `number`，校验错误返回结构化详情而不是不透明的 400 响应。当你生成 SDK、编写 Terraform provider，或与直接消费 OpenAPI spec 的 CI/CD 工具链集成时，这些选择都很重要。

## 示例 {#examples}

下面是几个常见示例，用来展示 API 在实践中的用法。

**列出某个 ClickStack 服务的所有看板：**

```bash
curl -X GET \
  'https://api.clickhouse.cloud/v1/organizations/{organizationId}/services/{serviceId}/clickstack/dashboards' \
  --user '<keyId>:<keySecret>' \
  -H 'Content-Type: application/json'
```

**创建一个带「按服务名过滤的请求量时序图」的看板：**

```bash
curl -X POST \
  'https://api.clickhouse.cloud/v1/organizations/{organizationId}/services/{serviceId}/clickstack/dashboards' \
  --user '<keyId>:<keySecret>' \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "API Monitoring Dashboard",
    "tiles": [
      {
        "x": 0,
        "y": 0,
        "w": 24,
        "h": 12,
        "name": "Request Volume",
        "config": {
          "displayType": "line",
          "sourceId": "<sourceId>",
          "asRatio": false,
          "alignDateRangeToGranularity": true,
          "fillNulls": true,
          "select": [
            {
              "valueExpression": "",
              "aggFn": "count",
              "where": "ServiceName:\"api\"",
              "whereLanguage": "lucene"
            }
          ]
        }
      }
    ],
    "tags": ["monitoring"]
  }'
```

**在一个看板图表上创建告警，并通过 webhook 通知 Slack：**

```bash
curl -X POST \
  'https://api.clickhouse.cloud/v1/organizations/{organizationId}/services/{serviceId}/clickstack/alerts' \
  --user '<keyId>:<keySecret>' \
  -H 'Content-Type: application/json' \
  -d '{
        "name": "Alert SREs when request rate is high",
        "message": "API request rate exceeded expected volume",
        "threshold": 1000,
        "interval": "1m",
        "thresholdType": "above",
        "source": "tile",
        "channel": {
        	"type": "webhook",
        	"webhookId": "<webhookId>",
        	"webhookService": "slack_api",
        	"slackChannelId": "#prod-api-alerts"
        	},
        "tileId": "<tileId>",
        "dashboardId": "<dashboardId>"
}'
```

响应会包含创建出来的资源及其分配的 `id`，你可以随后用它做更新。校验错误会返回结构化详情，因此问题会立刻暴露出来，而不是悄悄产出一个配置错误的资源。

**提示：** OpenAPI spec 可以[下载](https://api.clickhouse.cloud/v1)，并且与你已经在用的工具兼容。把它导入 [Postman](https://www.postman.com/) 或 [Insomnia](https://insomnia.rest/) 生成一份即用集合，在 [Swagger Editor](https://editor.swagger.io/) 里打开以便在浏览器中探索端点，或者配合 [REST Client](https://marketplace.visualstudio.com/items?itemName=humao.rest-client)、[Thunder Client](https://marketplace.visualstudio.com/items?itemName=rangav.vscode-thunder-client) 这类 VS Code 扩展使用，获得不离开编辑器的轻量工作流。

{{< figure src="/images/posts/clickhouse/blog-0403-clickstack-api/01-flow.svg" caption="配置的流向：版本控制里的看板与告警定义经 Cloud API 打到 /clickstack 端点，复用同一套 API key，创建出的资源在 ClickStack UI 中渲染一致。" >}}

> 💡 **译注**：为什么「复用同一套 API key、不引入单独凭证」比多一套鉴权更值得强调？可观测性配置的自动化往往发生在 CI/CD 里，而 CI 的凭证管理是最容易出事的环节：多一套凭证就多一处轮换、多一处泄露面、多一处权限错配。把 ClickStack 端点挂在 ClickHouse Cloud API 的同一 base path 下，意味着团队已有的 key 轮换流程、权限模型、审计链路全部直接生效，接入成本从「再建一套 service account」降到「改一下 URL 前缀」。代价是权限粒度只能先跟着 Org Admin / Service Admin 走，细粒度控制要等后续版本——这是一个典型的「先把路打通，再收紧权限」的取舍。

## 接下来 {#what_comes_next}

ClickStack API 是若干个让 ClickStack 更易集成、更易规模化运维的能力中的第一个。Terraform provider 正在积极开发中，更细粒度的访问控制在路线图上，我们也计划随着产品成熟扩展 API 的资源覆盖面。

我们很想听听哪些资源和哪些工作流对你们团队最重要。加入 ClickHouse Slack，进 [#olly-clickstack 频道](https://clickhouse.com/slack)分享反馈、提问，或帮助塑造接下来的方向。

---

## 今天就上手 ClickStack

想看看 ClickStack 在你的可观测性数据上表现如何？几分钟就能开始，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-91-get-started-today-with-clickstack-sign-up&utm_blogctaid=91)

---

## 总结

- **解决的是配置漂移，不是「提供 API」**：真正的收益在于看板与告警可以进 Git、进 PR、进 CI/CD，环境复制从手工重建变成流水线执行。
- **接入成本被压到近乎零**：同一 base path、同一套 API key、无需 token 交换，只要 key 有 Org Admin 或 Service Admin 权限即可开跑。
- **UI 与 API 等价**：API 创建的看板在 UI 中渲染一致，所以「交互式搭建 + 代码化管理」可以混用，不必二选一，也不会出现两套语义。
- **spec 的整洁度是刻意的工程投入**：命名类型、`integer` 而非 `number`、结构化校验错误，这些细节在生成 SDK、写 Terraform provider、对接 CI/CD 时直接决定可用性。
- **现阶段边界**：资源仅覆盖看板、告警、Sources、Webhooks；Terraform provider 与细粒度权限尚未 GA，需要更复杂编排的团队还要等后续版本。
