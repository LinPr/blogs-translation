# Grafana 告警即代码：用 Terraform 管理 Grafana Alerting 快速上手

> 原文标题：Grafana alerts as code: Get started with Terraform and Grafana Alerting
> 原文链接：https://grafana.com/blog/grafana-alerts-as-code-get-started-with-terraform-and-grafana-alerting/
> 发布日期：2022-09-21

---

## 核心要点

- Grafana Alerting 的 Terraform provider 正式 GA：contact point、message template、notification policy、mute timing、alert rule 全部可以用 HCL 声明，最低要求 **Grafana 9.1+ 与 provider 1.27.0+**（示例里用的版本是 `>= 1.28.2`）。
- 通过 Terraform 创建的告警对象在 UI 里**显示为锁定状态**，避免手工改动把代码里的定义改成"漂移"状态。
- 消息模板走 Go template，可以用 `grafana_message_template` 定义一次、在多个 contact point 里用 `{{ template "..." . }}` 复用。
- 告警规则必须放在 `grafana_rule_group` 里：`interval_seconds` 控制评估频率，`data` 块按 `ref_id` 串成"查询 → Reduce → Math 表达式"的流水线，最后的 `condition` 指向判定阶段（示例里是 `C`）。
- 想要最小权限，可以用 RBAC 专门针对 alert provisioning 的角色，配上 service account 的 token；普通 API key 也照旧可用。

## 导读

告警一直是可观测性栈里最难版本化的一块：数据源和 dashboard 早就能用文件或 Terraform 声明，告警规则却长期只能在 UI 里点。这篇文章把 Terraform provider 对 Grafana Alerting 的支持从零讲到能跑：先配置 provider，再按 contact point、notification policy、mute timing、alert rule 的顺序把整套告警栈拼出来。文中的代码可以直接当模板抄，注意规则里那段 `model` 是数据源相关的 JSON blob，是整篇最容易踩坑的地方。读完你能判断自己的告警体系适合用 Terraform 托管到什么粒度。

---

告警基础设施通常很复杂，流水线里的很多环节往往散落在不同地方。要把它扩展到多个团队、多个组织，尤其困难。

随着组织规模增长，可观测性组件往往跟着一起长。比如你可能有很多组件，每个组件需要一套不同的告警；你可能有好几个团队，每个团队的告警通知要投递到不同的渠道；你可能有多条部署流水线，它们都需要让告警与代码保持同步。更别说全靠手工维护这些内容既费时又容易出错。

as-code 工作流能帮你驯服这种规模化带来的复杂度。借助 Infrastructure as Code（IaC），你可以把可观测性工具的定义作为需要它的那些组件的一部分；可以把整套配置存进版本控制；甚至可以直接和其余基础设施一起部署，全程不需要手工操作。

正因如此，我们很高兴地宣布 Terraform provider 对 [Grafana Alerting](https://grafana.com/products/alerting/?pg=blog&plcmt=body-txt) 的支持正式 GA。这个 provider 让你可以轻松地把整套 Grafana 告警栈当作代码来创建、管理和维护。

下面就跟着我们走一遍新功能，今天就开始用代码管理你的 Grafana Alerting 基础设施。

> **注意：** 想获取 Grafana 告警 Terraform 流程的最新信息，请看[告警文档](https://grafana.com/docs/grafana/latest/alerting/set-up/provision-alerting-resources/terraform-provisioning/?pg=grafana-alerts-as-code-get-started-with-terraform-and-grafana-alerting&plcmt=in-text)。

下图是这套 as-code 体系的主干链路，也是本文的讲解顺序——从数据源到最终把通知发出去：

![从数据源到通知的四段链路：rule group 按 interval 周期执行 query → reduce → math 三阶段，命中的告警实例经 notification policy 分组与路由，最终由 contact point 投递；mute timing 挂在 policy 上，message template 被 contact point 引用。](/images/posts/grafana/1013-grafana-alerts-as-code-get-started-with-terraform-and-grafana-alerting/01-alerting-pipeline.svg)

## 把 Terraform 连到 Grafana

要在 Grafana 里 provisioning 告警，你需要 Grafana 9.1 或更高版本，以及 Terraform provider 1.27.0 或更高版本。

### 为 provisioning 创建一个 API key

你可以[创建一个普通的 Grafana API key](https://grafana.com/docs/grafana/latest/administration/api-keys/?pg=blog&plcmt=body-txt) 用来让 Terraform 通过认证访问 Grafana。大多现有基于 API key 的工具应该能直接兼容新的 Grafana Alerting 支持。

我们也为告警 provisioning 提供了专用的 RBAC 角色。这让你可以方便地以 [service account](https://grafana.com/docs/grafana/latest/administration/service-accounts/?pg=blog&plcmt=body-txt) 身份认证，并只授予 provisioning 告警基础设施所需的最小权限。如果你更偏好 [basic auth](https://registry.terraform.io/providers/grafana/grafana/latest/docs#authentication)，那也可以。

> 💡 **译注**：为什么这里值得单独提 RBAC 角色？Terraform 通常跑在 CI 里，它的凭据会以明文形式存在流水线变量中，一旦泄露就是"谁能改告警谁就能让所有人收不到告警"这种级别的风险。给 provisioning 单开一个最小权限的 service account，把"改告警"和"改用户/改数据源"的权限拆开，是唯一能把爆炸半径控制住的实用做法。换成 Admin 的 API key 能跑通，但等于把整个 Grafana 实例的钥匙放进了 CI。

### 配置 Terraform provider

Grafana Alerting 支持已经包含在 [Grafana Terraform provider](https://registry.terraform.io/providers/grafana/grafana/latest/docs) 里。下面是一个配置示例。

```
terraform {
    required_providers {
        grafana = {
            source = "grafana/grafana"
            version = ">= 1.28.2"
        }
    }
}

provider "grafana" {
    url = <YOUR_GRAFANA_URL>
    auth = <YOUR_GRAFANA_API_KEY>
}
```

## Provisioning 你的 Grafana 告警栈

现在开始用 Terraform 搭建我们的 Grafana 告警栈。

### Contact point 与模板

[Contact point](https://grafana.com/docs/grafana/latest/alerting/contact-points/?pg=blog&plcmt=body-txt) 是把告警栈与外部世界连接起来的东西。它告诉 Grafana 如何连接你的外部系统、把通知投递到哪里。我们提供了 15 种以上的集成可选。

下面看一个创建 contact point、把告警通知发到 Slack 的例子。

```
resource "grafana_contact_point" "my_slack_contact_point" {
    name = "Send to My Slack Channel"

    slack {
        url = <YOUR_SLACK_WEBHOOK_URL>
        text = <<EOT
{{ len .Alerts.Firing }} alerts are firing!

Alert summaries:
{{ range .Alerts.Firing }}
{{ template "Alert Instance Template" . }}
{{ end }}
EOT
    }
}
```

执行 `terraform apply` 之后，你可以去 Grafana UI 里查看这个 contact point 的详情。由于该资源是通过 Terraform provisioning 的，它在 UI 中会显示为锁定状态。这帮助确保你的告警栈始终与代码保持同步。

我们也可以用 **Test** 按钮验证 contact point 是否工作正常。

`text` 字段表示要发送的消息内容，它支持 [Go 风格的模板](https://pkg.go.dev/text/template)。这让你可以直接在 Terraform 里管理 Grafana 告警的消息模板。

你还可以在多个 contact point 之间复用同一套模板。上面的例子里，我们用 `{{ template "Alert Instance Template" . }}` 这条语句嵌入了一个共享模板。这个片段可以在 Terraform 里单独管理：

```
resource "grafana_message_template" "my_alert_template" {
    name = "Alert Instance Template"

    template = <<EOT
{{ define "Alert Instance Template" }}
Firing: {{ .Labels.alertname }}
Silence: {{ .SilenceURL }}
{{ end }}
EOT
}
```

### Notification policy 与路由

[Notification policy](https://grafana.com/docs/grafana/latest/alerting/notifications/?pg=blog&plcmt=body-txt) 告诉 Grafana 如何把告警实例路由到 contact point。

下面看一条 notification policy，它把所有告警都路由到我们刚创建的 contact point。我们还会按 `alertname` 对告警分组，这意味着名称相同的告警产生的通知会被合并进同一条 Slack 消息。

```
resource "grafana_notification_policy" "my_policy" {
    group_by = ["alertname"]
    contact_point = grafana_contact_point.my_slack_contact_point.name
}
```

### Mute timing

[Mute timing](https://grafana.com/docs/grafana/latest/alerting/notifications/mute-timings/?pg=blog&plcmt=body-txt) 提供了在指定时间段内静音告警通知的能力。

下面看一个在周末静音告警通知的例子。

```
resource "grafana_mute_timing" "my_mute_timing" {
    name = "My Mute Timing"

    intervals {
        weekdays = ["saturday", "sunday"]
    }
}
```

你可以在 notification policy 里引用 mute timing，把它应用到特定的通知上。下面看一个例子：如何对标签为 `a=b` 的所有通知在周末静音。

```
resource "grafana_notification_policy" "my_policy" {
    group_by = ["alertname"]
    contact_point = grafana_contact_point.my_slack_contact_point.name

    policy {
        matcher {
            label = "a"
            match = "="
            value = "b"
        }
        group_by = ["alertname"]
        contact_point = grafana_contact_point.my_slack_contact_point.name
        mute_timings = [grafana_mute_timing.my_mute_timing.name]
    }
}
```

### 告警规则

最后，[告警规则](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/?pg=blog&plcmt=body-txt) 让你可以针对任意 Grafana 数据源告警。它可以是你已经配置好的数据源，你甚至可以[在 Terraform 里定义数据源](https://registry.terraform.io/providers/grafana/grafana/latest/docs/resources/data_source)，就放在告警规则旁边。

首先，创建一个用于查询的数据源，以及一个用来存放规则的文件夹。这里我们先用内置的 [TestData](https://grafana.com/docs/grafana/latest/datasources/testdata/?pg=blog&plcmt=body-txt) 数据源。

```
resource "grafana_data_source" "testdata_datasource" {
    name = "TestData"
    type = "testdata"
}

resource "grafana_folder" "rule_folder" {
    title = "My Rule Folder"
}
```

接着定义一条告警规则。想更多了解告警规则能做什么，可以看我们这篇[如何创建 Grafana 托管告警](https://grafana.com/blog/2022/08/01/grafana-alerting-video-how-to-create-alerts-in-grafana-9/?pg=blog&plcmt=body-txt)的指南。

规则总是被组织在 group 里，所以我们用 `grafana_rule_group` 资源把规则包起来。

```
resource "grafana_rule_group" "my_rule_group" {
    name = "My Alert Rules"
    folder_uid = grafana_folder.rule_folder.uid
    interval_seconds = 60
    org_id = 1

    rule {
        name = "My Random Walk Alert"
        condition = "C"
        for = "0s"

        // Query the datasource.
        data {
            ref_id = "A"
            relative_time_range {
                from = 600
                to = 0
            }
            datasource_uid = grafana_data_source.testdata_datasource.uid
            // `model` is a JSON blob that sends datasource-specific data.
            // It's different for every datasource. The alert's query is defined here.
            model = jsonencode({
                intervalMs = 1000
                maxDataPoints = 43200
                refId = "A"
            })
        }

        // The query was configured to obtain data from the last 60 seconds. Let's alert on the average value of that series using a Reduce stage.
        data {
            datasource_uid = "-100"
            // You can also create a rule in the UI, then GET that rule to obtain the JSON.
            // This can be helpful when using more complex reduce expressions.
            model = <<EOT
{"conditions":[{"evaluator":{"params":[0,0],"type":"gt"},"operator":{"type":"and"},"query":{"params":["A"]},"reducer":{"params":[],"type":"last"},"type":"avg"}],"datasource":{"name":"Expression","type":"__expr__","uid":"__expr__"},"expression":"A","hide":false,"intervalMs":1000,"maxDataPoints":43200,"reducer":"last","refId":"B","type":"reduce"}
EOT
            ref_id = "B"
            relative_time_range {
                from = 0
                to = 0
            }
        }

        // Now, let's use a math expression as our threshold.
        // We want to alert when the value of stage "B" above exceeds 70.
        data {
            datasource_uid = "-100"
            ref_id = "C"
            relative_time_range {
                from = 0
                to = 0
            }
            model = jsonencode({
                expression = "$B > 70"
                type = "math"
                refId = "C"
            })
        }
    }
}
```

这条告警随后会出现在告警规则面板里。在这里你可以看到规则是否在触发，也能看到规则每个查询阶段的可视化结果。

当告警触发时，Grafana 会按我们前面定义的 policy 路由通知。

由于我们把那条 policy 配置为把告警通知发到 Slack contact point，Grafana 内嵌的 [Alertmanager](https://github.com/prometheus/alertmanager) 会自动往我们的 Slack 频道发一条消息。

> 💡 **译注**：为什么告警规则里的 `data` 要分成 A、B、C 三段，而不是直接写一句阈值？因为 Grafana 托管的告警把"取数"和"判定"彻底解耦了：A 段只负责按数据源自己的查询语法取原始序列，B 段（`reduce`）把一条时间序列压成单个数值（`last`/`avg`/`max`），C 段（`math`）再用 `$B > 70` 这种方式在标量之间做布尔运算。这样一条规则能同时比较多个查询（`$B > $D`），而阈值和判定逻辑不必落在 PromQL 里；代价就是 `model` 这种数据源专属的 JSON blob 只能手写或从 UI 里导出，provider 的 schema 无法替你校验——这也是为什么作者建议先手动建一条规则再 GET 出来的原因。

## 进一步了解 Grafana Alerting

自从在 Grafana 9.0 里推出[全新的 Grafana Alerting 体验](https://grafana.com/blog/2022/06/14/grafana-alerting-explore-our-latest-updates-in-grafana-9/?pg=blog&plcmt=body-txt)以来，我们加了很多新功能和改进。想了解更多，可以看我们的 [Grafana Alerting 深入讲解](https://grafana.com/go/grafanaconline/2022/grafana-cloud-creating-prometheus-style-alerts/?pg=blog&plcmt=body-txt)，或者读 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/?pg=grafana-alerts-as-code-get-started-with-terraform-and-grafana-alerting&plcmt=in-text)。

如果你在找 provisioning 告警栈的其他方式，可以看我们这篇关于[文件 provisioning](https://grafana.com/blog/2022/08/25/new-in-grafana-alerting-file-provisioning/?pg=blog&plcmt=body-txt) 的文章。

最后，如果你想要的功能还没有，或者对新的 Terraform 支持、乃至 Grafana Alerting 整体有任何反馈，都请告诉我们！可以在 [provider GitHub 仓库](https://github.com/grafana/terraform-provider-grafana)或 [Grafana GitHub 仓库](https://github.com/grafana/grafana)里开 issue，也可以到 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-alerts-as-code-get-started-with-terraform-and-grafana-alerting&plcmt=in-text) 的 [#alerting 频道](https://grafana.slack.com/archives/C043CEX9MBK)提问。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 和看板最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **用 Terraform 管告警的门槛很低但版本要对齐**：Grafana 9.1+ 配 provider 1.27.0+ 就能用，示例里锁的是 `>= 1.28.2`；低于这个版本 `grafana_contact_point`、`grafana_notification_policy` 这些资源根本不存在。
- **对象之间有隐式顺序**：contact point / message template → notification policy → alert rule，policy 引用 contact point 的名字、规则 group 引用 folder 的 uid，Terraform 会靠引用关系自动推导依赖，但你必须先把上游对象写出来。
- **UI 锁是特性不是缺陷**：所有 provisioning 出来的对象在界面上不可编辑，这是把"代码是唯一事实来源"显式落到产品行为上，避免下次 `apply` 时出现无法解释的漂移。
- **规则三阶段（查询 → reduce → math）是理解成本最高的一段**：`condition` 指向哪个 `ref_id`，告警就按哪个阶段的结果判定；`model` 是数据源专属 JSON，复杂表达式建议先在 UI 里建好再导出。
- **和文件 provisioning 是互补而非替代**：Terraform 适合跨环境、跨团队的统一编排，文件 provisioning 适合随容器镜像/ConfigMap 一起下发的场景，两者可以按团队分工使用。

一句话概括：Terraform 把 Grafana 告警从"点出来的配置"变成了"能 review、能回滚的代码"，代价是要先想清楚对象之间的引用顺序，以及那条只能手写的 `model` JSON。
