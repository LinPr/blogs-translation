# 上手 Grafana OnCall 与 Terraform

> 原文标题：Get started with Grafana OnCall and Terraform
> 原文链接：https://grafana.com/blog/get-started-with-grafana-oncall-and-terraform/
> 发布日期：2022-08-30

---

## 核心要点

- Grafana 发布 **Terraform provider**，可同时管理 Grafana OnCall OSS 与 Grafana Cloud 中的 Grafana OnCall，覆盖 integration、route、escalation chain、escalation、schedule、on-call shift 六类资源。
- OSS 与 Cloud 的唯一关键差异：**OSS 必须额外配置 `oncall_url`**（指向 OnCall 实例的 API 地址），Cloud 不需要。
- 一套最小可用配置只需三个资源：`grafana_oncall_integration`（告警入口，注意 `default_route` 块是所有告警的默认去向）、`grafana_oncall_escalation_chain`、`grafana_oncall_escalation`；provider 需 `grafana >= 1.22.0`，token 在 OnCall 的 **Settings → API Tokens** 中创建且**只显示一次**。
- 值班轮换用 `grafana_oncall_on_call_shift` 的 `rolling_users` 类型 + `frequency = "weekly"` + `by_day` 覆盖整周，再把 shift 挂进 `grafana_oncall_schedule`。
- 差异化响应靠 `grafana_oncall_route` 的 `routing_regex` 匹配告警 payload：`"severity": "critical"` 直连 critical 链，其余默认链先 `wait` 5 分钟（`duration = 60 * 5`）再通知，减少误报打扰。

## 导读

OnCall 的排班和升级链长期只能在 UI 里点，跨团队维护时既容易出错也无法 review。这篇文章是官方上手教程：先讲清 OSS 与 Cloud 在 provider 配置上的唯一差异，再用「建 integration → 建升级链 → 建 route」这条最短路径跑通一套可用配置，最后补上排班（shift + schedule）和按 severity 分流的完整例子。读完之后你应该能照着写出自己的 `.tf` 文件，并理解 route、escalation chain、schedule 三者之间谁引用谁。

---

管理 on-call 排班和升级链，尤其是在多个团队之间，会变得繁琐且容易出错。如果没有 as-code 的工作流，这件事会格外困难。

在 Grafana OnCall 团队，我们专注于让 Grafana OnCall 尽可能好用。我们希望帮你更轻松地减少 on-call 排班中的错误、快速创建排班与升级模板，并让 on-call 管理融入你已有的 as-code 模式。

这就是我们兴奋地宣布 [Grafana OnCall OSS](https://grafana.com/oss/oncall/) 和 [Grafana Cloud 中的 Grafana OnCall](https://grafana.com/products/oncall/) 的 Terraform provider 正式发布的原因。（还没有 Grafana Cloud 账号？[今天就注册一个免费账号](https://grafana.com/auth/sign-up/create-user/)！）这个 Terraform provider 让你可以把 Grafana OnCall 里的 integration、schedule 和 escalation 当作代码来管理。

这篇上手教程会帮你快速开始使用 Grafana OnCall 与 Terraform。我们开始吧。

## 连接到 Grafana OnCall

### Grafana OnCall OSS 与 Grafana Cloud 中的 Grafana OnCall：Terraform 配置差异

大部分情况下，Grafana OnCall OSS 与 Grafana Cloud 中的 Grafana OnCall 所需的步骤和 Terraform 配置完全相同。关键差异在于：使用 OnCall OSS 的 Terraform provider 时，你需要在 provider 块中提供 `oncall_url` 参数，它应当是你的 OnCall OSS 实例的 API 地址。Grafana Cloud 中的 Grafana OnCall **不需要**这个参数。

```hcl
provider "grafana" {

  oncall_access_token = "<YOUR_TOKEN>"

  oncall_url          =  "your_oss_instance_url"

}
```

### 创建 API token

首先，你需要创建一个 API token，才能开始用 Terraform 管理 Grafana OnCall 配置。无论你用的是 Grafana OnCall OSS 还是 Grafana Cloud 中的 Grafana OnCall，这些步骤都一样：

1. 打开 Grafana OnCall 的 **Settings** 标签页
2. 找到 **API Tokens** 区域，点击 Create 按钮。
3. 别忘了保存 token，因为之后你无法再次查看它。

### 配置 Terraform provider

下一步是配置 provider。

Grafana OnCall 已经包含在 [Grafana Terraform provider](https://registry.terraform.io/providers/grafana/grafana/latest/docs) 中，所以你只需要在其中提供 Grafana OnCall 的 API token。

如果你想用 Grafana Terraform provider 对接 Grafana OnCall OSS，则需要提供 `oncall_url` 参数，它应当是你的 OnCall 实例的 API 地址。

下面是一个示例：

```hcl
terraform {
  required_providers {
    grafana = {
      source  = "grafana/grafana"
      version = ">= 1.22.0"
    }
  }
}

provider "grafana" {
  // I’m using an alias for convenience because the Grafana provider includes parts for managing Grafana Cloud, Synthetic monitoring, etc.
  alias = "oncall"
  oncall_access_token = <YOUR_ONCALL_API_TOKEN>
}
```

> 💡 **译注**：为什么示例里要给 provider 起 `alias = "oncall"`？因为 `grafana` provider 同时管着 Grafana Cloud 的 stack、Synthetic Monitoring、OnCall 等多个域，认证凭据来源并不相同——管理 Cloud 资源用 Cloud API key，管理 OnCall 用 OnCall 的 token。用 alias 把「面向 OnCall 的 provider 实例」单独命名，就能在同一份 Terraform 配置里同时声明 `provider = grafana` 和 `provider = grafana.oncall` 两类资源，且每个资源明确指定走哪个凭据。这也解释了下面每个资源都要写 `provider = grafana.oncall` 的原因：不加就会落到默认 provider 上，用错 token。

## 与 Grafana OnCall 交互

### 创建 integration

现在你有了 API token，我们来创建一个 integration。Grafana OnCall 的 integration 用来连接你选择的监控系统——包括 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/)——把告警发送到 Grafana OnCall。Grafana Cloud 用户还可以把 Grafana OnCall 接到 Datadog 和 New Relic。

我们来建一个！下面是示例：

```hcl
resource "grafana_oncall_integration" "prod_alertmanager" {
  provider = grafana.oncall
  name     = "Prod AM"
  type     = "alertmanager"
  default_route {
  }
}
```

应用 Terraform 配置，检查是否一切正确。你应该能在 UI 中看到它，就像下面这样。

请注意：留意 `default_route` 块。这里是默认情况下所有告警的去处。

### 配置 escalation

下一步是配置 escalation。escalation 规定了当一条告警通知被创建时，如何通知用户和群组。一条告警 escalation 有三个主要部分：

1. **用户设置（user settings）**，在这里配置你偏好或必需的 notification 方式。
2. **升级链（escalation chain）**，它可以包含一个或多个步骤，通知触发时按顺序执行。
3. **路由（route）**，让管理员可以基于告警 payload 中的元数据来路由通知。

#### 用户设置

OnCall 用户可以在 Grafana OnCall 内的用户设置页控制自己如何被通知。（这个页面与 Grafana 的用户设置页是分开的。）下图展示了这样一个配置：一位 Grafana Cloud 用户对默认通知先通过 Microsoft Teams 收到消息，对重要通知则通过电话呼叫。

*注意：Microsoft Teams 仅在 Grafana Cloud 中的 Grafana OnCall 可用。*

### 创建 escalation chain

接下来创建一条 escalation chain。我把它命名为 `default`，因为我要把它接到默认路由上。

```hcl
resource "grafana_oncall_escalation_chain" "default" {
  provider = grafana.oncall
  name = "default"
}
```

然后给这条链添加一条 escalation policy。第一次迭代，我只通知我自己。

```hcl
data "grafana_oncall_user" "ikonstantinov" {
 provider = grafana.oncall
 username = "ikonstantinov"
}

resource "grafana_oncall_escalation" "notify_me" {
 provider            = grafana.oncall
 escalation_chain_id = grafana_oncall_escalation_chain.default.id
 type                = "notify_persons"
 persons_to_notify   = [
  data.grafana_oncall_user.ikonstantinov.id
 ]
 position = 0
}
```

### 设置 route

最后一步是把 escalation chain 接到 route 上。修改上面创建的 integration 的 `default_route` 块：

```hcl
resource "grafana_oncall_integration" "prod_alertmanager" {
 provider = grafana.oncall
 name     = "Prod AM"
 type     = "alertmanager"
 default_route {
  escalation_chain_id = grafana_oncall_escalation_chain.default.id
 }
}
```

完成后，应用这份更新后的配置。运行之后，你应该能在 OnCall Web UI 的 integrations 页面看到类似下图的内容，并且多出一个新建的 Prod AM integration。

现在，我们有了一个非常简单但可用的 Grafana OnCall 配置。

本文描述的完整配置可以在[这个 tf 文件](https://github.com/grafana/oncall/blob/dev/examples/terraform/basic.tf)里看到。

下图把这四个资源的引用关系画成了一条链——告警从左端进入，最终落到某个人身上：

![integration 是告警入口，route 按 payload 正则分流，escalation chain 按 position 顺序执行通知步骤，schedule 决定此刻该通知谁。](/images/posts/grafana/999-get-started-with-grafana-oncall-and-terraform/01-oncall-model.svg)

## 在 Grafana OnCall 中设置排班

排班是任何 on-call 工具的核心。Grafana OnCall 通过与你的 iCal 日历集成来简化排班管理，现在还支持 Terraform。

### 用 Terraform 设置 on-call 轮换

我们用 Terraform 建一个 on-call 轮换。我想把同事 Matvey Kukuy 加进来，我们俩各值一周，轮流来。

首先，导入一个新用户：

```hcl
data "grafana_oncall_user" "mkukuy"{
  provider = grafana.oncall
  username = "mkukuy"
}
```

一个 schedule 由若干 on-call shift 组成。shift 是一个人处于 on-call 状态的时间段。我们先创建一个 on-call shift。我用了 **rolling_users** 类型，它允许我根据 `frequency` 参数轮换这个 shift 里的值班人。因为我希望负责 on-call 的工程师每周换一次，所以选了 **weekly** 频率，并把一周的所有天都传给 `by_day` 参数，让这个 shift 覆盖整周的每一天。

```hcl
resource "grafana_oncall_on_call_shift" "week_shift" {
  provider = grafana.oncall
  name       = "Week shift"
  type       = "rolling_users"
  start      = "2022-06-01T00:00:00"
  duration   = 60 * 60 * 24 // 24 hours
  frequency  = "weekly"
  by_day     = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
  week_start = "MO"
  rolling_users = [
    [data.grafana_oncall_user.ikonstantinov.id],
    [data.grafana_oncall_user.mkukuy.id]
  ]
  time_zone = "UTC"
}
```

最后一步是创建一个 schedule，并把我的 shift 接上去：

```hcl
resource "grafana_oncall_schedule" "primary" {
 provider  = grafana.oncall
 name      = "Primary"
 type      = "calendar"
 time_zone = "UTC"
 shifts    = [
   grafana_oncall_on_call_shift.week_shift.id
 ]
}
```

要把这个 schedule 纳入 escalation，我们得修改默认的 escalation chain。我删掉 `grafana_oncall_escalation.example_notify_step`，新建一条来通知我们的排班：

```hcl
resource "grafana_oncall_escalation" "notify_schedule" {
 provider                     = grafana.oncall
 escalation_chain_id          = grafana_oncall_escalation_chain.default.id
 type                         = "notify_on_call_from_schedule"
 notify_on_call_from_schedule = grafana_oncall_schedule.primary.id
 position                     = 0
}
```

再次应用配置。打开 Grafana OnCall 的 **Schedules** 标签页，你可以在 Web UI 里校验排班，也可以通过 **Export** 拿到 iCal 链接，在 Google Calendar 这类日历里检查。

「创建排班」一节描述的配置可以在[这个 tf 文件](https://github.com/grafana/oncall/blob/dev/examples/terraform/shift_schedule.tf)里看到。

## 在 Grafana OnCall 中设置 route

Grafana OnCall 提供了 route 的概念，允许你按告警附带的元数据路由告警。

我们为 critical 级别的告警新建一条 escalation chain，如下所示：

```hcl
resource "grafana_oncall_escalation_chain" "critical" {
 provider = grafana.oncall
 name     = "critical"
}
```

然后创建一个 route。可以看到，一条元数据里包含 `severity critical` 的告警会被路由到 critical 这条 escalation chain。

```hcl
resource "grafana_oncall_route" "critical_route" {
 provider            = grafana.oncall
 integration_id      = grafana_oncall_integration.prod_alertmanager.id
 escalation_chain_id = grafana_oncall_escalation_chain.critical.id
 routing_regex       = "\"severity\": \"critical\""
 position            = 0
}
```

默认升级与 critical 升级的差别在于：对默认升级，我想等 5 分钟再对事件做出反应（因为它可能已经自动恢复了），这样可以减少对值班工程师的打扰。

对 critical 告警，我想立即响应。来实现一下。

首先，修改默认链上的 escalation：

```hcl
 provider            = grafana.oncall
 escalation_chain_id = grafana_oncall_escalation_chain.default.id
 type                = "wait"
 duration            = 60 * 5
 position            = 0
}

resource "grafana_oncall_escalation" "notify_schedule" {
 provider                     = grafana.oncall
 escalation_chain_id          = grafana_oncall_escalation_chain.default.id
 type                         = "notify_on_call_from_schedule"
 notify_on_call_from_schedule = grafana_oncall_schedule.primary.id
 position                     = 1
}
```

（译注：上面第一段代码块在原文页面中首行的资源声明缺失，它是默认链上 `type = "wait"` 的等待步骤；两个步骤靠 `position` 0 与 1 排序，先把 `notify_schedule` 从 0 挪到 1，等待才有位置。）

然后，为 critical 告警新增一条 escalation：

```hcl
resource "grafana_oncall_escalation" "notify_schedule_critical" {
 provider                     = grafana.oncall
 escalation_chain_id          = grafana_oncall_escalation_chain.critical.id
 type                         = "notify_on_call_from_schedule"
 notify_on_call_from_schedule = grafana_oncall_schedule.primary.id
 position                     = 0
}
```

就这样！应用配置，然后在 UI 中验证一切是否正确。

「创建 route」一节描述的配置可以在[这个 tf 文件](https://github.com/grafana/oncall/blob/dev/examples/terraform/routes.tf)里看到。

## Grafana OnCall 与 Terraform 的下一步

对于已经在用 Grafana OnCall OSS 和 Grafana Cloud 中的 Grafana OnCall、并计划转向 Infrastructure as Code 的团队，我们计划用一个即将发布的 **Terraform exporter** 帮他们迁移！

想进一步了解 Grafana OnCall OSS，可以阅读我们的[文档](https://grafana.com/docs/oncall/latest/open-source/)，或访问 [Grafana OnCall GitHub 仓库](https://github.com/grafana/oncall)。

想进一步了解 Grafana Cloud 中的 Grafana OnCall，请阅读我们的的 [Grafana OnCall 文档](https://grafana.com/docs/grafana-cloud/infrastructure-as-code/terraform/terraform-oncall/)，了解如何用 Terraform 管理 Grafana Cloud 中的 Grafana OnCall，或点播我们的[Grafana Cloud 中 Grafana OnCall 上手指南网络研讨会](https://grafana.com/go/webinar/getting-started-with-grafana-oncall/)。

如果你没看到想要的功能，欢迎参加我们的社区会议，或到 Grafana OnCall 的 [GitHub discussion](https://github.com/grafana/oncall/discussions) 提出来。

*上手 [Grafana OnCall](https://grafana.com/products/oncall/) 最简单的方式是使用 [Grafana Cloud](https://grafana.com/products/cloud/)。它提供慷慨的永久免费额度，以及适配各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/)！*

---

## 总结

- **先分清两个 provider 身份**：`grafana` provider 同时管 Cloud 与 OnCall，用 `alias = "oncall"` 加 `provider = grafana.oncall` 明确走哪套凭据；OSS 还必须补 `oncall_url`，Cloud 补了反而是错。
- **最小可用配置是三个资源**：integration（带空的 `default_route` 块）→ escalation chain → escalation；route 只有在需要分流时才加。
- **`position` 是升级链的排序键，不是优先级**：默认链要「先等 5 分钟再通知」，就得把 `wait` 放 0、通知放 1；改顺序等于改误报过滤行为。
- **排班要两步**：`on_call_shift` 定义「怎么轮」（`rolling_users` + `frequency` + `by_day`），`schedule` 定义「谁在这份排班里」；只有 schedule 能被 escalation 的 `notify_on_call_from_schedule` 引用。
- **`routing_regex` 匹配的是告警 payload 的原始文本**，所以示例里要写成带转义引号的 `"\"severity\": \"critical\""`，而不是只匹配 `critical` 这个词——后者会误伤任何提到该词的告警。
- **迁移路径已经给出**：官方在开发 Terraform exporter，存量 UI 配置可以反向导出；在新项目上直接 as-code，比事后补迁移省事得多。
