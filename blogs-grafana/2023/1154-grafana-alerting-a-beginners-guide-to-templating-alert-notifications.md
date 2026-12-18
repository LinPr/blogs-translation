# Grafana Alerting：告警通知模板入门指南

> 原文标题：Grafana Alerting: A beginner’s guide to templating alert notifications
> 原文链接：https://grafana.com/blog/grafana-alerting-a-beginners-guide-to-templating-alert-notifications/
> 发布日期：2023-04-06

---

## 核心要点

- 需要区分两类模板：在 alert generator 里模板化 label / annotation，在 alert receiver 里模板化通知内容（notification template），二者用途完全不同。
- Label 是告警的唯一标识（`{alertname, instance}` 不同即为不同告警），annotation 只附加信息（summary、description、`runbook_url`），不参与身份判定。
- Grafana Alerting 自建 alert generator（不直接用 Prometheus），但复用 Alertmanager 作为 alert receiver，所以界面上是一套、实际是两个子系统。
- 不要在 label 里放查询值：每次求值都可能产生新值，一个告警会裂变成几十甚至几百个。
- 默认通知模板信息很多，是为了让用户看到全部可用字段，实际使用应按需裁剪。
- 文中给出 4 个可直接套用的模板：仅 summary、summary + description + runbook、labels + values、labels + summary + 静默与回看链接（示例基于 Grafana 9.4）。

## 导读

很多人把「给告警加标签」和「改通知长什么样」混为一谈，因为它们都叫「模板」。这篇文章先把基于 Prometheus 的告警体系拆成生成侧与接收侧，说明 label、annotation、notification template 各自在哪一侧生效、什么时候该用哪个，再给出四个从简到繁的模板实例。读完你能判断自己该写 annotation 还是写 notification template，也能直接抄走一套通知排版。

---

Grafana Alerting 在通知模板方面做了重大改进。因此，本文指南中的部分信息可能已经过时。想了解 Grafana Alerting 通知模板及其用法的更多内容，请参阅[文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/alerting/configure-notifications/template-notifications/?pg=grafana-alerting-a-beginners-guide-to-templating-alert-notifications&plcmt=in-text)。

我们经常看到关于如何给告警做模板的问题。在 Grafana 中，你可以用自定义 label 和 annotation 来模板化告警的信息，也可以用 notification template 来模板化通知长什么样、包含哪些信息。很多用户把这两者搞混，尽管它们是两个独立的功能、有不同的使用场景。不过，对于那些还不熟悉 Prometheus 告警系统设计模型的人来说，这种混淆是可以理解的——而 [Grafana Alerting](https://grafana.com/products/alerting/?pg=blog&plcmt=body-txt) 正是基于这个模型。

这篇博客中，我们会试着厘清一些混淆。我们会看基于 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 的告警系统如何工作、以及它与「给告警做模板」的关系。我们也会探讨模板化自定义 label 与 annotation、以及 notification template 之间的差异，包括什么时候该用哪个。最后，我们会看四个可以在配置自己的告警时使用的实例。

## 理解基于 Prometheus 的告警系统

在基于 Prometheus 的告警系统中，有一个*告警生成器（alert generator）*负责创建告警，还有一个*告警接收器（alert receiver）*负责接收告警。Prometheus 是告警生成器，负责求值规则；Alertmanager 是告警接收器，负责对触发中（firing）和已恢复（resolved）的告警做分组、抑制、静默以及发送通知。你在*告警生成器*里模板化自定义 label 与 annotation，在*告警接收器*里模板化通知。

要理解「模板化自定义 label 与 annotation」和「notification template」的区别，我们首先需要理解 label 和 annotation 是什么、以及它们为什么在类 Prometheus 的告警系统中如此关键。

两个子系统的分工可以画成这样——左侧决定「这是哪条告警」，右侧决定「通知长什么样」：

![Grafana Alerting 的两侧分工：告警生成器求值规则并用 label / annotation 定型告警，告警接收器（Alertmanager）再用 notification template 渲染出最终通知。](/images/posts/grafana/1154-grafana-alerting-a-beginners-guide-to-templating-alert-notifications/01-generator-vs-receiver.svg)

### label 和 annotation 是什么？

Label 是键值对的集合。每条告警都有自己的一组 label，任意两条告警的 label 集合不能相同。因此 label 是告警的唯一标识——你只要知道某条告警的 label，就能在上千条告警里精确找到它。举例来说，标签为 `{alertname="test",instance="foo"}` 的告警和 `{alertname="test",instance="bar"}` 是两条不同的告警，即便它们可能由同一条规则触发。

和 label 一样，annotation 也是键值对。但它不是告警的唯一标识，而是给告警附加信息。比如你可能有一个 summary annotation 说明这条告警为什么触发，或者一个 runbook annotation 链接到这条告警的处理手册。

### 这和 Grafana 有什么关系？

Grafana Alerting 建立在 Prometheus 的告警系统设计模型之上。它有一个内部告警生成器，负责调度与求值规则；也有一个内部告警接收器，负责分组、抑制、静默和发送通知。Grafana 不用 Prometheus 作为自己的告警生成器，是因为 Grafana Alerting 除了 Prometheus 之外还需要对接许多其他数据源。但它确实用 Alertmanager 作为告警接收器。

Grafana 的用户界面很好地隐藏了这种复杂度，但理解「你用 Grafana Alerting 时其实是在用两个独立子系统」仍然有帮助。

沿这条链路走一遍：规则按调度周期从数据源查询并求值，命中阈值就产出一个**告警实例**；这个实例的身份由 label 集合决定，annotation 只是挂在它身上的说明；告警实例交给 Alertmanager 之后，才由 notification template 决定它在通知里以什么形式出现。所以「加信息」和「改排版」是两件不同的事，发生在链路的两个不同位置。

### 什么时候该模板化 label 和 annotation？

当你想要新增或修改告警的唯一标识时，应该模板化 label。典型场景是查询返回的 label 不完整、或者不够有描述性。但请记住：长句子最好留给 summary 和 description annotation。你还应避免把查询的值放进 label，因为告警每次求值很可能返回不同的值，这会让 Grafana 在你其实只想要一条告警时创建几十甚至几百条。

当你想要给告警加 summary、description 或其他信息、且不改变它的唯一标识时，应该模板化 annotation。如果你认为查询的值能给告警增加含义，就可以把它用在 annotation 里。事实上，这是写 Prometheus 规则时非常常见的做法。关于模板化 label 和 annotation 的更多信息见[这里](https://grafana.com/docs/grafana/v9.4/alerting/fundamentals/annotation-label/variables-label-annotation/?pg=blog&plcmt=body-txt)。

### 什么时候该模板化通知？

当你想要改变告警「长什么样」时，应该模板化通知。在这里你可以选择通知里应该包含哪些 label、annotation 和链接。notification template 不是给单条告警添加信息的地方——那最好在规则里用 label 和 annotation 完成。关于模板化通知的更多信息见[这里](https://grafana.com/docs/grafana/v9.4/alerting/manage-notifications/template-notifications/?pg=blog&plcmt=body-txt)。

### 为什么默认通知包含那么多信息？

我们经常看到这个问题。答案是：默认通知模板试图向你展示尽可能多的信息。我们理解有些 Grafana 用户只想在通知里看到特定信息，另一些则想看到更多。目前的默认模板把所有东西都展示出来，这样你就可以按自己的偏好创建自己的模板。

> 💡 **译注**：为什么默认模板要「全给」？因为 notification template 的可用字段（`.Alerts.Firing`、`.Labels`、`.Values`、`.Annotations`、`.SilenceURL`、`.GeneratorURL` 等）并没有稳定的、面向初学者的清单，全展示等于一份实时自文档。代价是通知冗长，尤其在手机推送场景；所以在把告警接入 PagerDuty 或短信这类有长度限制的渠道前，务必先裁模板，否则会被渠道截断。

## Grafana Alerting 中模板用法的 4 个实例

基础讲完了，我们来看着手解决常见用例的几个实例，以及在模板化时可以采用的几种不同思路。如果你还不熟悉如何模板化 label 和 annotation，请看[对应文档](https://grafana.com/docs/grafana/v9.4/alerting/fundamentals/annotation-label/variables-label-annotation/?pg=grafana-alerting-a-beginners-guide-to-templating-alert-notifications&plcmt=in-text)。你也可以读[新版改进后的文档](https://grafana.com/docs/grafana/v9.4/alerting/manage-notifications/template-notifications/?pg=blog&plcmt=body-txt)，了解如何用 Go 模板语言编写 notification template、以及如何在 Grafana 中使用它们。（注意：以下实例假设你运行的是 Grafana 9.4。）

### 1. 触发与恢复的告警，带 summary annotation

这个实例展示触发中与已恢复告警的数量，通知里只包含每条告警的 summary annotation。这是个相当「有主张」的实例，因为你必须为所有规则写出描述性的 summary annotation。但如果写得好，它能产出简单却高度可执行的告警。

#### annotation 模板

下面是一个规则的 Summary annotation，该规则在数据库服务器的磁盘使用率超过 75% 时触发。它用查询得到的 `instance` label 告诉你哪些数据库服务器磁盘空间不足。

```
The database server {{ index $labels "instance" }} has exceeded 75% of available disk space, please resize the disk within the next 24 hours
```

你也可以用 `$values` 变量展示磁盘使用量。举例来说，如果你的规则有一个名为 A 的查询查所有数据库服务器的磁盘使用率，还有一个名为 B 的 Reduce 表达式对查询 A 的结果求平均，那你就可以用 `$values` 展示每台数据库服务器的平均磁盘使用率。

```
The database server {{ index $labels "instance" }} has exceeded 75% of available disk space. Disk space used is {{ index $values "B" }}%, please resize the disk within the next 24 hours
```

#### notification 模板

这是 notification template。它会打印所有触发中与已恢复告警的 Summary annotation，比如上面例子里的那个。

```go
{{ define "alerts.message" -}}
{{ if .Alerts.Firing -}}
{{ len .Alerts.Firing }} firing alert(s)
{{ template "alerts.summarize" .Alerts.Firing }}
{{- end }}
{{- if .Alerts.Resolved -}}
{{ len .Alerts.Resolved }} resolved alert(s)
{{ template "alerts.summarize" .Alerts.Resolved }}
{{- end }}
{{- end }}

{{ define "alerts.summarize" -}}
{{ range . -}}
- {{ index .Annotations "summary" }}
{{ end }}
{{ end }}
```

这个模板的输出长这样：

```
1 firing alert(s)
- The database server db1 has exceeded 75% of available disk space. Disk space used is 76%, please resize the disk size within the next 24 hours

1 resolved alert(s)
- The web server web1 has been responding to 5% of HTTP requests with 5xx errors for the last 5 minutes
```

### 2. 触发与恢复的告警，带 summary、description 和 runbook URL

这个实例稍复杂一点，但它同样对「告警应该怎么配」持有明确主张。这个模板展示所有触发中与已恢复告警的 summary、description 和 runbook URL。你必须为每条告警规则写 summary，但 description 和 Runbook URL 是可选的。

#### annotation 模板

这与第一个实例相同，展示一条规则的 summary annotation，该规则在数据库服务器磁盘使用率超过 75% 时触发。它用查询得到的 `instance` label 告诉你哪些数据库服务器磁盘空间不足。

```
The database server {{ index $labels "instance" }} has exceeded 75% of available disk space. Disk space used is {{ index $values "B" }}%, please resize the disk within the next 24 hours
```

#### notification 模板

这是 notification template。它会打印所有触发中与已恢复告警的 Summary annotation，比如上面例子里的那个。Description 和 Runbook URL 是可选的，告警里没有就不输出。

```go
{{ define "alerts.message" -}}
{{ if .Alerts.Firing -}}
{{ len .Alerts.Firing }} firing alert(s)
{{ template "alerts.summarize_large" .Alerts.Firing }}
{{- end }}
{{- if .Alerts.Resolved -}}
{{ len .Alerts.Resolved }} resolved alert(s)
{{ template "alerts.summarize_large" .Alerts.Resolved }}
{{- end }}
{{- end }}

{{ define "alerts.summarize_large" -}}
{{ range . }}
Summary: {{ index .Annotations "summary" }}
{{- if index .Annotations "description" }}
Description: {{ index .Annotations "description" }}{{ end }}
{{- if index .Annotations "runbook_url" }}
Runbook: {{ index .Annotations "runbook_url" }}{{ end }}
{{ end }}
{{ end }}
```

这个模板的输出长这样：

```
1 firing alert(s)
Summary: The database server db1 has exceeded 75% of available disk space. Disk space used is 76%, please resize the disk size within the next 24 hours
Description: This alert fires when a database server is at risk of running out of disk space. You should take measures to increase the maximum available disk space as soon as possible to avoid possible corruption.
Runbook: https://example.com/on-call/database_server_high_disk_usage

1 resolved alert(s)
Summary: The web server web1 has been responding to 5% of HTTP requests with 5xx errors for the last 5 minutes
Description: This alert fires when a web server responds with more 5xx errors than is expected. This could be an issue with the web server or a backend service. Please refer to the runbook for more information.
Runbook: https://example.com/on-call/web_server_high_5xx_rate
```

### 3. 带即时查询与表达式值的 label

与前两个实例不同，这个实例不需要为每条告警写 summary annotation。它改为展示 label，以及任何即时查询、Threshold/Reduce/Math 表达式或 Classic Conditions 的值。

#### notification 模板

```go
{{ define "alerts.message" -}}
{{ if .Alerts.Firing -}}
{{ len .Alerts.Firing }} firing alert(s)
{{ template "alerts.summarize_labels_and_values" .Alerts.Firing }}
{{- end }}
{{- if .Alerts.Resolved -}}
{{ len .Alerts.Resolved }} resolved alert(s)
{{ template "alerts.summarize_labels_and_values" .Alerts.Resolved }}
{{- end }}
{{- end }}

{{ define "alerts.summarize_labels_and_values" -}}
{{ range . -}}
- {{ range $k, $v := .Labels }}{{ $k }}={{ $v }} {{ end }}{{ range $k, $v := .Values }}{{ $k }}={{ $v }} {{ end }}
{{ end }}
{{ end }}
```

这个模板的输出长这样：

```
1 firing alert(s):
- alertname=database_high_disk_usage server=db1 B=0.76 C=1

1 resolved alert(s):
- alertname=web_server_high_5xx_rate server=web1 B=0 C=0
```

### 4. 触发与恢复的告警，带 label、summary 与静默入口

最后一个实例结合了第一个和第三个实例：它打印 label、summary annotation，然后给出两个链接——静默该告警，以及在 Grafana 中查看该告警。不过，对于已恢复的告警会省略静默链接，因为静默一条已经不再触发的告警没有意义。

#### notification 模板

```go
{{ define "alerts.message" -}}
{{ if .Alerts.Firing -}}
{{ len .Alerts.Firing }} firing alert(s)
{{ template "alerts.summarize_with_links" .Alerts.Firing }}
{{- end }}
{{- if .Alerts.Resolved -}}
{{ len .Alerts.Resolved }} resolved alert(s)
{{ template "alerts.summarize_with_links" .Alerts.Resolved }}
{{- end }}
{{- end }}

{{ define "alerts.summarize_with_links" -}}
{{ range . -}}
{{ range $k, $v := .Labels }}{{ $k }}={{ $v }} {{ end }}
{{ index .Annotations "summary" }}
{{- if eq .Status "firing" }}
- Silence this alert: {{ .SilenceURL }}{{ end }}
- View on Grafana: {{ .GeneratorURL }}
{{ end }}
{{ end }}
```

这个模板的输出长这样：

```
1 firing alert(s):
alertname=database_high_disk_usage server=db1
The database server db1 has exceeded 75% of available disk space. Disk space used is 76%, please resize the disk size within the next 24 hours
- Silence this alert: https://example.com/grafana/alerting/silence/new
- View on Grafana: https://example.com/grafana/alerting/grafana/view

1 resolved alert(s):
alertname=web_server_high_5xx_rate server=web1
The web server web1 has been responding to 5% of HTTP requests with 5xx errors for the last 5 minutes
- View on Grafana: https://example.com/grafana/alerting/grafana/view
```

这些只是给告警做模板的众多方式中的一部分。如果你想看更多实例，请查看我们新版改进后的文档[这里](https://grafana.com/docs/grafana/v9.4/alerting/manage-notifications/template-notifications/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路和仪表盘最简单的方式。我们有慷慨的永久免费额度，以及适配各种使用场景的套餐。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

- **先分清在哪一侧**：label / annotation 在告警生成器里求值，notification template 在告警接收器（Alertmanager）里渲染；改错了地方，效果不会出现。
- **label 是身份，annotation 是描述**：把会变化的值（尤其是查询值）写进 label，会让一条告警裂变成几十上百条，通知风暴往往就是这么来的。
- **模板只决定排版，不是数据源**：想在通知里出现某个字段，正确做法是先把它写进该规则的 annotation，而不是在模板里硬算。
- **按渠道裁剪默认模板**：默认模板全量输出便于发现可用字段，但接入有长度限制的渠道（短信、PagerDuty）前应裁到只剩 summary 与 runbook 链接。
- **四个实例可当积木**：只输出 summary → 加 description / runbook → 只输出 label 与 values（无需写 annotation）→ 再加静默与回看链接（`firing` 状态才给 `SilenceURL`）。
