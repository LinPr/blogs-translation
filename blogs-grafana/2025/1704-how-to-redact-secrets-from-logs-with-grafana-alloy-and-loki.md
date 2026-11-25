# 如何用 Grafana Alloy 与 Loki 从日志中脱敏密钥

> 原文标题：How to redact secrets from logs with Grafana Alloy and Loki
> 原文链接：https://grafana.com/blog/how-to-redact-secrets-from-logs-with-grafana-alloy-and-loki/
> 发布日期：2025-03-21

---


## 核心要点

- 要测试该组件，你需要运行 Alloy 1.5.0 或更高版本
- 虽然该组件目前还不支持 Gitleaks 配置文件格式提供的全部功能，但我们有详细文档说明它支持哪些功能
- allowlist：这个正则数组可用于把特定密钥模式加入允许列表。它是对 gitleaks.toml 配置文件中已有允许列表的额外补充
- 逐个配置每个应用以避免记录这些密钥，可能复杂、耗时且容易出错——尤其是考虑到现代基础设施中运行的应用与服务数量之庞大
- 如果你希望看到某些功能被实现，或遇到 bug，请在 Grafana Alloy 仓库创建议题告诉我们

## 导读

在任何可观测性栈中，日志对于发现洞察、排查问题与保障系统健康都是不可或缺的。然而，管理已记录数据的安全性有其自身挑战，尤其是在防止 API key、凭证等敏感信息混进日志这方面。（全文分 3 个小节展开。）

---

密钥可能来自各种来源，而且往往很难预测哪些应用或服务会无意中暴露敏感信息。逐个配置每个应用以避免记录这些密钥，可能复杂、耗时且容易出错——尤其是考虑到现代基础设施中运行的应用与服务数量之庞大。

因此，在日志被接收与处理时做脱敏，可能是一个既方便又强大的解决方案，同时也是额外的一层防护。正因如此，Grafana Labs 的安全运营团队很高兴为 [Grafana Alloy](https://github.com/grafana/alloy)——我们的 OpenTelemetry Collector 发行版，内置 Prometheus 流水线——开发一个新的实验性组件（`loki.secretfilter`）。

> 💡 **译注**："脱敏"（redact）在这里是指在数据落盘前就把敏感片段替换成占位符。它与"加密"不同：加密可逆，脱敏不可逆。放在采集侧做的好处是敏感数据从一开始就不会离开你的主机，坏处是采集侧 CPU 开销与误杀风险需要评估。

## 密钥过滤组件如何工作

虽然该组件目前被标记为实验性（关于实验性特性及其目标用户与风险的更多信息，可以查阅我们的[发布生命周期文档](https://grafana.com/docs/release-life-cycle/?pg=blog&plcmt=body-txt)），且处于早期开发阶段，但它已经能增强 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)——我们的开源日志聚合系统——中的日志安全性。它的工作方式是扫描日志中通常指示敏感信息的预定义模式（例如 API key、密码或 token），并在数据到达 Loki 之前将其脱敏。

作为 Alloy 组件，`loki.secretfilter` 在设计上允许灵活地集成进你的基础设施。Alloy 通常从各种来源采集日志、处理它们，然后发送到日志管理系统。与 Loki 配合时，该组件可以无缝加入这条链路来过滤日志行，无论日志来自何处、内容是什么。

为实现这一点，它借助了广受欢迎的开源项目 [Gitleaks](https://github.com/gitleaks/gitleaks) 的 `gitleaks.toml` 配置文件。该文件包含大量预定义模式，用于在各种格式与框架中检测密钥。

![](https://grafana.com/media/blog/2025/03/alloy-loki-secretfilter/alloy-loki-secretfilter-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

这种做法提供了很大的灵活性。组件内嵌了一份默认的 Gitleaks 配置文件，让用户可以立刻开始检测日志中的密钥；它也可以配合已经按某个生态与所用产品的特定需求定制好的配置文件使用。虽然该组件目前还不支持 Gitleaks 配置文件格式提供的全部功能，但我们有[详细文档](https://grafana.com/docs/alloy/latest/reference/components/loki/loki.secretfilter/?pg=blog&plcmt=body-txt)说明它支持哪些功能。

组件会扫描每一行日志，使用配置文件中定义的正则查找潜在密钥。一旦检测到密钥，除非它被显式加入允许列表（allowlist），否则就会被替换成一个可定制的字符串。这个字符串可以包含密钥类型（由识别它的正则规则决定），如需要也可以包含密钥的哈希值。

脱敏后的日志随后可以转发进 Loki，你可以在那里查询这个脱敏字符串。这样一来，你就能发现启用组件前本会泄露的密钥，并有可能从源头解决问题（例如关闭某个工具的 debug 模式）。

在脱敏字符串中包含密钥的哈希值，有助于识别是哪个密钥在泄露，而不必在日志中暴露真实值。能访问密钥库的工程师可以把日志中的哈希与存储在库里的哈希做比对，从而精确定位受影响的密钥。

> **注意：** 默认的 Gitleaks 配置文件包含大量正则（接近两百条）。出于性能考虑，我们建议聚焦于已知属于该生态的密钥类型。这可以通过配置 Alloy 组件本身（指定它应查找的密钥类型）来实现，也可以用一份只包含适用于该生态的正则的自定义 Gitleaks 配置文件。
>
> 也可以先全量启用组件，以捕获潜在的意外密钥类型，然后再微调配置以改善性能。之后你可以定期审查配置文件，把起初没考虑到的密钥类型或产品补进去。

组件可能会产生误报，但通常可以通过允许列表或调整适用于你用例的正则来控制。虽然个人可识别信息（PII）目前不在范围内，但也可以编写自定义正则来识别某些 PII 格式，例如电话号码。

## 如何试用

要测试该组件，你需要运行 Alloy 1.5.0 或更高版本。由于它仍是实验性的，Alloy 必须带特定参数启动。你可以在 [Alloy 关于稳定性级别的文档](https://grafana.com/docs/alloy/latest/reference/cli/run/?pg=how-to-redact-secrets-from-logs-with-grafana-alloy-and-loki&plcmt=in-text#permitted-stability-levels/?pg=blog&plcmt=body-txt)中找到关于该参数及其对其它项潜在副作用的更多信息。要用的参数是：

```
--stability.level experimental
```

在你的测试环境中，可以这样把该组件加入 Alloy 配置：

```
loki.secretfilter "" {
    forward_to = <RECEIVER_LIST>
}
```

[组件文档](https://grafana.com/docs/alloy/latest/reference/components/loki/loki.secretfilter/?pg=blog&plcmt=body-txt)描述了所有可用的配置项，这里列出一些常用的：

- `gitleaks_config`：这是 `gitleaks.toml` 配置文件的路径。如果你不指定配置文件，就会使用[内嵌的那份](https://github.com/grafana/alloy/blob/main/internal/component/loki/secretfilter/gitleaks.toml)。我们鼓励使用包含该生态相关特定正则的自定义配置文件。这也能让你更好地掌控该文件未来的更新。如前所述，Gitleaks 配置文件的功能目前并非全部可用，因此请参考[组件文档](https://grafana.com/docs/alloy/latest/reference/components/loki/loki.secretfilter/?pg=blog&plcmt=body-txt)获取更多信息。
- `types`：这是要查找的密钥类型列表。密钥类型对应配置文件中的各条规则，数组中的值会被用作前缀来匹配相应规则。例如，类型 `grafana` 会匹配规则 `grafana-api-key`、`grafana-cloud-api-token` 与 `grafana-service-account-token`。如果不指定类型，就会使用配置文件中的所有规则，这可能非常消耗资源，尤其是使用默认配置文件时。
- `redact_with`：这是用于替换已识别密钥的字符串。字符串中可以使用两个变量：`$SECRET_NAME`，会被替换为识别该密钥所用规则的 id；`$SECRET_HASH`，会被替换为该密钥的哈希值。
- `include_generic`：这个布尔值表示是否应使用 `generic-api-key` 规则（如果配置文件中存在）。它默认关闭，因为会产生大量误报——密钥过滤组件目前还不支持熵（entropy）检测。
- `allowlist`：这个正则数组可用于把特定密钥模式加入允许列表。它是对 `gitleaks.toml` 配置文件中已有允许列表的额外补充。

下面是一个可用于脱敏部分密钥的 Alloy 配置文件示例（含占位符）：

```
local.file_match "local_logs" {
    path_targets = <PATH_TARGETS>
}

loki.source.file "local_logs" {
    targets    = local.file_match.local_logs.targets
    forward_to = [loki.secretfilter.secret_filter.receiver]
}

loki.secretfilter "secret_filter" {
    forward_to  = [loki.write.local_loki.receiver]
    redact_with = "<ALLOY-REDACTED-SECRET:$SECRET_NAME>"
    types = ["grafana", "slack", "github"]
}
```

就是这样！有了这份 Alloy 配置，与所定义正则匹配的 Grafana、Slack 与 GitHub 密钥就会从日志行中被脱敏，替换成一个已知字符串，你随后可以在 Grafana 中查询它。甚至可以[创建一个告警](https://grafana.com/tutorials/create-alerts-with-logs/?pg=blog&plcmt=body-txt)来查找这个脱敏字符串，从而在检测到并脱敏了泄露密钥时得到通知。这对于发现此前未被脱敏就泄露的密钥很有用，以便及时轮换它们。

![](https://grafana.com/media/blog/2025/03/alloy-loki-secretfilter/alloy-loki-secretfilter-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 接下来

我们将继续推进密钥过滤组件，加入更多激动人心的特性，让你能实时洞察与密钥相关的事件与趋势。我们的目标是帮团队更早发现问题、更快响应，并确保敏感数据始终受到保护。剧透一下：我们路线图上的一项特性是采集与密钥相关的指标，这样就可以用 Dashboard 总览日志中正在发生什么，一眼看到潜在问题。

你的反馈对我们也非常重要！如果你希望看到某些功能被实现，或遇到 bug，请在 [Grafana Alloy 仓库](https://github.com/grafana/alloy/issues)创建议题告诉我们。

我们希望"日志密钥脱敏"这件事能让你和我们一样兴奋，敬请关注 Alloy 密钥过滤的更多消息！

下图示意脱敏组件在日志链路中的位置：

```
        主机 / 容器                      Alloy（单进程）                    后端
 ┌────────────────────┐        ┌──────────────────────────────┐      ┌──────────┐
 │ app.log            │        │ loki.source.file             │      │          │
 │  INFO token=ghp_xx │───────▶│   └─▶ loki.secretfilter      │─────▶│  Loki    │
 │  ...               │        │        └─▶ loki.write         │      │          │
 └────────────────────┘        └──────────────────────────────┘      └──────────┘
                                   匹配 gitleaks.toml 正则
                                   命中 ──▶ <ALLOY-REDACTED-SECRET:github-pat>
                                   未命中 ──▶ 原样透传

   查询侧：{job="app"} |= "ALLOY-REDACTED-SECRET"
           ──▶ 命中即说明"曾经有密钥泄露过"，可据此追到源头并轮换
```

关键点：脱敏字符串本身成了一个可观测信号。它把"密钥泄露"这件隐形的事，变成了一个可以查询、可以告警的日志标记。

> 💡 **译注**：为什么"熵"（entropy）这么关键？Gitleaks 的 `generic-api-key` 规则原本靠"高熵字符串"（即看起来随机、缺乏自然语言规律）来判断是否像密钥。Alloy 组件目前不支持熵计算，只靠正则匹配，所以这条规则会产生大量误报（比如任何长哈希、base64 内容）。这就是它默认关闭 `include_generic` 的原因。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、Dashboard 等等最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！***

---

## 总结

**关键结论**

- 要测试该组件，你需要运行 Alloy 1.5.0 或更高版本
- 虽然该组件目前还不支持 Gitleaks 配置文件格式提供的全部功能，但我们有详细文档说明它支持哪些功能
- allowlist：这个正则数组可用于把特定密钥模式加入允许列表。它是对 gitleaks.toml 配置文件中已有允许列表的额外补充

**行文脉络**

- 密钥过滤组件如何工作
- 如何试用
- 接下来

*（本段由正文结构与核心要点自动整理。）*
