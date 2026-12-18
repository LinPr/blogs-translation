# 一步步配置 Prometheus Alertmanager：接入 Slack、PagerDuty 与 Gmail

> 原文标题：Step-by-step guide to setting up Prometheus Alertmanager with Slack, PagerDuty, and Gmail
> 原文链接：https://grafana.com/blog/step-by-step-guide-to-setting-up-prometheus-alertmanager-with-slack-pagerduty-and-gmail/
> 发布日期：2020-02-26

---

## 核心要点

- 告警是两段式：先在 Prometheus 里用 `rules.yml` 定义「什么条件算告警」，再让 Alertmanager 负责「怎么发、发给谁」。
- 全文的示例告警只有一条：`expr: up == 0` 且 `for: 1m`，即任何目标掉线超过 1 分钟就触发 `InstanceDown`。
- Alertmanager 的四项核心能力是分组、静默、抑制（inhibition）、按路由选择 receiver，本篇文章靠 `route.receiver` 串起三种通知渠道。
- 三个渠道共用同一个 `alertmanager.yml` 骨架，切换只需换 `receivers`：Slack 用 `slack_api_url` + webhook，PagerDuty 用 `service_key` 打 `https://events.pagerduty.com/v2/enqueue`，Gmail 用 `smtp.gmail.com:587` + 应用专用密码。
- Slack 的 `send_resolved: true` 和 PagerDuty 的 `send_resolved: true` 决定了「恢复通知」会不会也发出来，默认关闭时只有告警没有恢复。

## 导读

这篇回答的是一个非常具体的工程问题：Prometheus 已经跑起来了、指标也能查了，怎么让它在出事时主动找上人。作者用自己练习用的四个子目录起步，先写一条最简单的 `up == 0` 规则，再分别把 Alertmanager 接到 Slack、PagerDuty 和 Gmail。读完你能拿到三份可直接改的 `alertmanager.yml`，也会清楚每次改完配置后 `curl -X POST .../-/reload` 这一步为什么不能省，以及消息模板里那些 `{{ .CommonLabels }}` 到底在拼什么。

---

> 更新：如果你想要开箱即用的 on-call 管理方案，我们现在提供 [Grafana Cloud IRM](https://grafana.com/blog/2025/03/11/oncall-management-incident-response-grafana-cloud-irm/)，把 on-call 与事件响应管理放进同一个应用里。你可以现在就试用 [Grafana Cloud 免费版](https://grafana.com/auth/sign-up/create-user?pg=blog&redirectPath=irm&plcmt=in-text)。

在上一篇博客[《用简单的 Hello World 项目来探索 Prometheus》](https://grafana.com/blog/2019/12/04/how-to-explore-prometheus-with-easy-hello-world-projects/)里，我介绍了三个用来感受 Prometheus 能做什么的项目。这一篇我想分享自己是怎么进一步熟悉 [Prometheus Alertmanager](https://grafana.com/docs/grafana/latest/datasources/alertmanager/)、以及如何为 Slack、PagerDuty 和 Gmail 配置告警通知的。

（下文会多次引用上一篇博客，建议先读完它再继续。）

## 基础概念

你可以用 [Grafana Cloud](https://grafana.com/products/cloud/) 在几分钟内上手 [Prometheus](https://grafana.com/oss/prometheus/)。我们有免费和付费的 Grafana Cloud 方案，覆盖各种使用场景——现在就可以免费注册。

用 Prometheus 配告警是两步流程：

第一步，你需要在 Prometheus 里创建告警规则，指明在什么条件下希望收到告警（比如某个实例挂了）。

第二步，你需要部署 [Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager/)，它接收 Prometheus 里定义好的告警。之后 Alertmanager 可以做这些事：

- 把性质相近的告警分组到一条通知里
- 在指定时间段内静默告警
- 如果指定的其他告警已经在触发，就压制某些告警的通知
- 决定某个告警由哪个 receiver 接收

### 第 1 步：在 Prometheus 里创建告警规则

我们从之前为每个项目准备好的四个子目录开始：**server、node_exporter、github_exporter 和 prom_middleware**。具体过程在[这篇](https://grafana.com/blog/2019/12/04/how-to-explore-prometheus-with-easy-hello-world-projects/)博客里讲过。

我们进入 **server** 子目录，用代码编辑器打开其中的内容，然后新建一个规则文件。在 **rules.yml** 里，你要写明希望被通知的条件。

```bash
cd Prometheus/server
touch rules.yml
```

我相信所有人都同意：知道自己的实例什么时候挂了是*非常*重要的。所以我就用 **up** 这个指标作为条件。在 Prometheus 的 Web 界面（<http://localhost:9090>）里查询这个指标你会发现，所有正在运行的实例取值都是 1，所有当前未运行的实例取值都是 0（我们目前只跑了 Prometheus 这一个实例）。

确定告警条件之后，把它写进 **rules.yml**。内容如下：

```yaml
groups:
- name: AllInstances
  rules:
  - alert: InstanceDown
    # Condition for alerting
    expr: up == 0
    for: 1m
    # Annotation - additional informational labels to store more information
    annotations:
      title: 'Instance {{ $labels.instance }} down'
      description: '{{ $labels.instance }} of job {{ $labels.job }} has been down for more than 1 minute.'
    # Labels - additional labels to be attached to the alert
    labels:
      severity: 'critical'
```

概括一下：任何实例只要掉线（`up == 0`）持续一分钟，告警就会触发。我还加了 annotations 和 labels，用来存告警的附加信息。其中可以使用[模板变量](https://golang.org/pkg/text/template/)，比如 *`{{ $labels.instance }}`*，它们会在求值时被替换成具体实例（例如 `localhost:9100`）。

（Prometheus 告警规则的更多细节看[这里](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/)。）

**rules.yml** 准备好之后，需要把这个文件挂到 **prometheus.yml** 里，并加上 alerting 配置。你的 **prometheus.yml** 大致如下：

```yaml
global:
  # How frequently to scrape targets
  scrape_interval:     10s
  # How frequently to evaluate rules
  evaluation_interval: 10s

# Rules and alerts are read from the specified file(s)
rule_files:
  - rules.yml

# Alerting specifies settings related to the Alertmanager
alerting:
  alertmanagers:
    - static_configs:
      - targets:
        # Alertmanager's default port is 9093
        - localhost:9093

# A list of scrape configurations that specifies a set of
# targets and parameters describing how to scrape them.
scrape_configs:
  - job_name: 'prometheus'
    scrape_interval: 5s
    static_configs:
      - targets:
        - localhost:9090
  - job_name: 'node_exporter'
    scrape_interval: 5s
    static_configs:
      - targets:
        - localhost:9100
  - job_name: 'prom_middleware'
    scrape_interval: 5s
    static_configs:
      - targets:
        - localhost:9091
```

如果你启动 Prometheus 时带了 `--web.enable-lifecycle` 参数，就可以通过向 `/-/reload` 端点发 POST 请求来重载配置：`curl -X POST http://localhost:9090/-/reload`。之后启动 prom_middleware 应用（在 prom_middleware 目录里执行 `node index.js`）和 node_exporter（在 node_exporter 目录里执行 `./node_exporter`）。

做完这些，之后你任何时候想造一个告警，只要停掉 node_exporter 或 prom_middleware 应用就行。

> 💡 **译注**：`--web.enable-lifecycle` 不是可有可无的开关，它决定了 Prometheus 上 `/-/reload` 这个端点存不存在。不带这个参数时 Prometheus 会忽略该 POST 请求、继续用旧配置跑，而响应本身不会明确告诉你「没生效」——于是很容易误以为热加载成功，实际规则还是旧的。对比之下，Alertmanager 的 `/-/reload` 从 0.2.0 起默认就可用（同样需要 POST），这也是本文在 Prometheus 侧强调启动参数、在 Alertmanager 侧只让你 `curl` 一次的原因。

### 第 2 步：部署 Alertmanager

在 Prometheus 目录下新建 **alert_manager** 子目录：`mkdir alert_manager`。然后从这个目录里到 [Prometheus 官网](https://prometheus.io/download/#alertmanager)下载并解压 Alertmanager，不动 **alertmanager.yml** 的任何内容，直接执行 `./alertmanager --config.file=alertmanager.yml`，再打开 `localhost:9093`。

根据你当前有没有活跃告警，Alertmanager 应该已经正常跑起来了，界面大致如下图所示。想看你在上一步添加的 annotations，点击 **+Info** 按钮即可。

到这里，我们就可以看看使用 Alertmanager 发送告警通知的几种方式了。

## 如何配置 Slack 告警

如果你想通过 Slack 收通知，得先属于某个 Slack workspace。如果你目前不在任何 workspace 里，或者想单独开一个来测试，可以在[这里](https://slack.com/create)快速建一个。

要在 Slack workspace 里配置告警，你需要一个 **Slack API URL**。进入 **Slack -> Administration -> Manage apps**。

在 Manage apps 目录里搜索 **Incoming WebHooks**，把它添加到你的 Slack workspace。

接着指定你希望从 Alertmanager 接收通知的 channel（我建的是 `#monitoring-infrastructure`）。确认并添加 Incoming WebHooks 集成之后，会显示 webhook URL（也就是你的 Slack API URL）。把它复制下来。

然后需要修改 **alertmanager.yml**。先在代码编辑器里打开 **alert_manager** 子目录，按下边的模板填写 **alertmanager.yml**，把刚复制的 URL 填到 **slack_api_url**。

```yaml
global:
  resolve_timeout: 1m
  slack_api_url: '<your-slack-webhook-url>'

route:
  receiver: 'slack-notifications'

receivers:
- name: 'slack-notifications'
  slack_configs:
  - channel: '#monitoring-instances'
    send_resolved: true
```

通过向 `/-/reload` 端点发 POST 请求重载配置：`curl -X POST http://localhost:9093/-/reload`。等几分钟（至少停掉一个实例之后），你应该就能通过 Slack 收到告警通知了。

> 💡 **译注**：`send_resolved: true` 这一行值得单独说。Alertmanager 的默认行为是只在告警**触发**时发通知，恢复时不发——于是值班的人只看到「down」，永远等不到「up」，也就无从判断问题是否已经自愈。打开它之后，恢复消息会带上 `[RESOLVED]` 状态前缀打到同一个 channel，一次故障才形成完整的闭环。代价是通知量翻倍，所以生产环境通常只在真正需要人盯的 receiver 上打开。

如果你想让通知更好看，可以用下面的模板，或者用[这个工具](https://juliusv.com/promslack/)自己做一个。

```yaml
global:
  resolve_timeout: 1m
  slack_api_url: '<your-slack-webhook-url>'

route:
  receiver: 'slack-notifications'

receivers:
- name: 'slack-notifications'
  slack_configs:
  - channel: '#monitoring-instances'
    send_resolved: true
    icon_url: https://avatars3.githubusercontent.com/u/3380462
    title: |-
     [{{ .Status | toUpper }}{{ if eq .Status "firing" }}:{{ .Alerts.Firing | len }}{{ end }}] {{ .CommonLabels.alertname }} for {{ .CommonLabels.job }}
     {{- if gt (len .CommonLabels) (len .GroupLabels) -}}
       {{" "}}(
       {{- with .CommonLabels.Remove .GroupLabels.Names }}
         {{- range $index, $label := .SortedPairs -}}
           {{ if $index }}, {{ end }}
           {{- $label.Name }}="{{ $label.Value -}}"
         {{- end }}
       {{- end -}}
       )
     {{- end }}
    text: >-
     {{ range .Alerts -}}
     *Alert:* {{ .Annotations.title }}{{ if .Labels.severity }} - `{{ .Labels.severity }}`{{ end }}

     *Description:* {{ .Annotations.description }}

     *Details:*
       {{ range .Labels.SortedPairs }} • *{{ .Name }}:* `{{ .Value }}`
       {{ end }}
     {{ end }}
```

最终效果如下。

> 💡 **译注**：模板里反复出现的 `.CommonLabels`、`.GroupLabels`、`.Alerts` 是 Alertmanager 通知数据的三个层次：`.Alerts` 是这一批里的每条告警，`.GroupLabels` 是 `group_by` 之后被「提」到外层的公共标签，`.CommonLabels` 则包含所有告警共有的全部标签。标题之所以要写 `.CommonLabels.Remove .GroupLabels.Names`，是为了把已经被 group 收走的标签从括号里剔掉，避免标题里出现重复的键值对——这也解释了为什么分组策略一变，标题的观感就跟着变。

## 如何配置 PagerDuty 告警

PagerDuty 是 IT 部门最知名的事件响应平台之一。要通过 PagerDuty 配告警，你需要在上面注册账号（PagerDuty 是付费服务，但可以随时开 14 天免费试用）。登录之后，进入 **Configuration -> Services -> + New Service**。

在 Integration types 列表里选择 Prometheus，然后给服务起个名字。我把它叫作 Prometheus Alertmanager。（你也可以自定义 incident 设置，不过我用了默认配置。）然后点击保存。

Integration Key 会显示出来，复制它。

接下来要更新 **alertmanager.yml** 的内容。它应该像下面这个例子，但 `service_key` 要用你自己的（也就是 PagerDuty 的 integration key）。**pagerduty_url** 保持不变，设为 <https://events.pagerduty.com/v2/enqueue>。保存并重启 Alertmanager。

```yaml
global:
  resolve_timeout: 1m
  pagerduty_url: 'https://events.pagerduty.com/v2/enqueue'

route:
  receiver: 'pagerduty-notifications'

receivers:
- name: 'pagerduty-notifications'
  pagerduty_configs:
  - service_key: '<your-integration-key>'
    send_resolved: true
```

停掉你的一台实例。几分钟之后，告警通知应该会出现在 PagerDuty 里。

在 PagerDuty 的用户设置里，你可以决定自己希望以什么方式被通知：邮件和/或电话。我两个都开了，都工作正常。

## 如何配置 Gmail 告警

如果你更希望通知直接走邮件，配置甚至更简单。Alertmanager 只需要把消息交给你的邮件服务商——这里我用的是 Gmail——由它代你发出。

这里不建议使用你的个人密码，而应该创建一个[应用专用密码](https://support.google.com/accounts/answer/185833?hl=en)。做法是进入 **Account Settings -> Security -> Signing in to Google -> App password**（如果看不到 App password 这个选项，多半是你还没开两步验证，得先去开）。复制新生成的密码。

你需要再次更新 **alertmanager.yml** 的内容，大致如下。别忘了把邮箱地址换成你自己的，密码换成刚生成的应用专用密码。

```yaml
global:
  resolve_timeout: 1m

route:
  receiver: 'gmail-notifications'

receivers:
- name: 'gmail-notifications'
  email_configs:
  - to: monitoringinstances@gmail.com
    from: monitoringinstances@gmail.com
    smarthost: smtp.gmail.com:587
    auth_username: monitoringinstances@gmail.com
    auth_identity: monitoringinstances@gmail.com
    auth_password: '<your-app-password>'
    send_resolved: true
```

同样，等几分钟（至少停掉一个实例之后），告警通知应该就会发到你的 Gmail。

就这些了！

![告警链路：Prometheus 按 evaluation_interval 求值 rules.yml，把触发的告警推给 Alertmanager 的 9093 端口，再由 route 选中 receiver，分别投递到 Slack、PagerDuty 与 Gmail。](/images/posts/grafana/355-step-by-step-guide-to-setting-up-prometheus-alertmanager-with-slack-pagerduty-and-gmail/01-alert-flow.svg)

## 总结

- **两段式分工是理解整套机制的关键**：Prometheus 只负责「条件成立」，Alertmanager 负责「去重、分组、静默、抑制、投递」。规则写在 `rules.yml`，通知写在 `alertmanager.yml`，两者改完都要各自 reload。
- **`up == 0` + `for: 1m` 是最小可用告警**：`for` 的作用是过滤瞬时抖动，没有它，一次正常的进程重启就会把值班的人叫起来；生产环境里这个窗口通常按故障恢复时间来定，而不是随手填 1m。
- **三个渠道的差异只在 receiver 段落**：`global` 与 `route` 骨架完全一致，这意味着多渠道并行（同一个告警同时发 Slack 和 PagerDuty）只需要在 `route` 下加子路由，不必复制整套配置。
- **凭证管理是这类教程最容易留下的坑**：Slack webhook、PagerDuty integration key、Gmail 应用专用密码都等价于密码，本文示例里的值必须替换，且不应提交进版本库——Gmail 尤其不要用账号主密码。
- **`send_resolved` 决定了故障是否有闭环**：默认不发恢复通知，值班视角里只有「坏了」没有「好了」；要闭环就得显式打开，并接受通知量翻倍。
- 一句话：Alertmanager 的价值不在「能发出去」，而在「发得对、发得少、发完还能收回来」。
