# 如何用 GitHub Actions 校验 Sigma 规则，改进安全监控

> 原文标题：How to validate Sigma rules with GitHub Actions for improved security monitoring
> 原文链接：https://grafana.com/blog/how-to-validate-sigma-rules-with-github-actions-for-improved-security-monitoring/
> 发布日期：2024-03-26

---


## 核心要点

- 项目捐赠给了 SigmaHQ，经过若干修订与缺陷修复后，它被正式发布，现在社区可以在 GitHub Marketplace 上使用
- 监控你的身份提供商（identity provider）日志，对识别潜在安全威胁至关重要
- 一个例子是 pySigma-backend-loki 项目，它把 Sigma 规则翻译成 LogQL 查询，进一步提升你安全监控策略的效率与效果
- 一查之下，我们发现 Rx Schema 格式已经过时，似乎也不再维护了
- 基于我们在 JSON Schema 上的经验，我们决定为 Sigma 项目做点贡献：在 Sigma 规范之上创建一个 Sigma 规则的 JSON Schema

## 导读

监控你的身份提供商（identity provider）日志，对识别潜在安全威胁至关重要。这些日志对安全团队极为重要，他们可能会把它们存进 [Grafana Loki](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt) 这类专用工具，以便更好地访问与分析。（全文分 2 个小节展开。）

---

能在这些日志里精确定位特定模式是关键 —— 而把这些模式写成 Loki 查询，你就能对日志做有针对性的搜索。你可以设置告警来简化这个流程，但长期手工执行检查会变得很繁琐。

于是 [Sigma](https://github.com/SigmaHQ/sigma) 登场了 —— 一个用于定义模式检测规则的开放标准。通过使用 YAML 格式的规则，Sigma 让你能精确指定要搜索的日志模式，从而优化安全运营。Sigma 规则之所以格外强大，在于它们的通用性：它们是通用的，可以转换成适用于各种后端的查询。一个例子是 [pySigma-backend-loki](https://github.com/grafana/pySigma-backend-loki) 项目，它把 Sigma 规则翻译成 LogQL 查询，进一步提升你安全监控策略的效率与效果。

本文介绍一个由 Grafana Labs 安全运营（SecOps）团队开发的新 GitHub Action，它能把 Sigma 规则的校验自动化 —— 校验依据是我们此前开发的 JSON Schema。我们会深入讲这个工具的来龙去脉，然后带你走一遍如何把它集成进你的 GitHub Actions 工作流。

## 一点点历史（不止一点点）

2023 年夏天，Grafana SecOps 团队在做一个内部项目，集成了 [pySigma](https://github.com/SigmaHQ/pySigma) 与 [pySigma-backend-loki](https://github.com/grafana/pySigma-backend-loki)，建立在 Sigma 贡献者的基础工作之上。

在项目推进过程中，我们发现 [Sigma 仓库](https://github.com/SigmaHQ/sigma)（所有 Sigma 规则存放与维护的地方）需要更好的校验机制。现有的 schema 是从 [Sigma 规范仓库](https://github.com/SigmaHQ/sigma-specification)整理出来的，需要更新。而且它用的是 [Rx Schema](https://rjbs.manxome.org/rx/) 格式 —— 这个标准我当时相当陌生。一查之下，我们发现 Rx Schema 格式已经过时，似乎也不再维护了。

基于我们在 JSON Schema 上的经验，我们决定为 Sigma 项目做点贡献：在 Sigma 规范之上创建一个 [Sigma 规则的 JSON Schema](https://github.com/SigmaHQ/sigma/blob/master/tests/validate-sigma-schema/sigma-schema.json)。Sigma 规则用 YAML 编写，因此 JSON Schema 能帮助校验它们的内容。这项工作涉及与 Sigma 维护者的大量协作与迭代，最终我们的贡献成功合并。

这个 schema 也发布在 [Schema Store](https://github.com/SchemaStore/schemastore) 上 —— 那是一批独立 JSON Schema 的集合，可用在你的 IDE 或 JSON 工具里。想了解更多，请访问 [Schema Store 网站](https://www.schemastore.org/json/)。

在我们的贡献里还包含一个小 Bash 脚本，配合 [check-jsonschema](https://github.com/python-jsonschema/check-jsonschema) 项目，让我们能按新引入的 JSON Schema 校验所有规则。这个过程暴露了两条 Sigma 规则存在无效的关联 UUID，我们很快处理了。现在，每一个修改规则的提交都会经过这个 JSON Schema 的校验。

几个月前，在一次团队讨论中，大家提出了一个想法：开发一个 GitHub Action，用于在工作流里校验 Sigma 规则，包括私有仓库中的规则。我们此前都没这方面经验，于是开始了一段学习之旅，最终做出了一个 GitHub Action。起初我们扩展了那个 Bash 脚本用于 GitHub Actions，但在功能与可维护性上遇到了一些挑战。最终我们用 Python 重写了脚本，用上 [pathlib](https://docs.python.org/3/library/pathlib.html) 模块与其他特性，提升了脚本的效力。

我们的努力得到了 Sigma 维护者的[正面反馈](https://github.com/SigmaHQ/sigma/discussions/4723)，尤其是 [Nasreddine Bencherchali](https://github.com/nasbench)，他支持把脚本保留在 Sigma 规则仓库里，并从 Sigma 规范仓库直接拉取 schema。这项协作花了不少时间打磨，但最终成功了。

我们把 [sigma-rules-validator](https://github.com/marketplace/actions/sigma-rules-validator) 项目捐赠给了 [SigmaHQ](https://sigmahq.io/)，经过若干修订与缺陷修复后，它被正式发布，现在社区可以在 [GitHub Marketplace](https://github.com/marketplace/actions/sigma-rules-validator) 上使用。

## 如何校验 Sigma 规则

现在我们来走一遍用 sigma-rules-validator 项目校验 Sigma 规则的例子。项目的 [README](https://github.com/SigmaHQ/sigma-rules-validator) 提供了完整说明，而 Sigma 仓库本身就是一个很好的[使用示例](https://github.com/SigmaHQ/sigma/blob/master/.github/workflows/sigma-validation.yml)。


```
steps:
    - uses: SigmaHQ/sigma-rules-validator@v1
```

这个过程会枚举仓库根目录下的 `.yml` 文件，按 JSON Schema 文件校验它们，然后输出校验结果。如果想更有针对性，可以把 Sigma 文件放进特定目录（例如 `rules`），并指定该目录用于校验 —— 这样能精简流程，也有助于避免把非 Sigma 规则也枚举进来。


```
steps:
    - uses: SigmaHQ/sigma-rules-validator@v1
      with:
          paths: "./rules"
```

如果你把不同规则放在不同目录里，也可以传多个目录。


```
steps:
    - uses: SigmaHQ/sigma-rules-validator@v1
      with:
          paths: |-
              ./rules
              ./custom-rules
```

对于那些 Sigma 规则仓库里自带 JSON Schema、或打算按自定义 JSON Schema 校验的人，这个 action 也提供了灵活性来满足这些场景。下面的示例展示了怎么做。


```
steps:
    - uses: SigmaHQ/sigma-rules-validator@v1
      with:
          paths: "./"
          schemaFile: "./sigma-schema.json"
```


```
steps:
    - uses: SigmaHQ/sigma-rules-validator@v1
      with:
          paths: "./"
          schemaURL: "https://raw.githubusercontent.com/SigmaHQ/sigma-specification/main/sigma-schema.json"
```

下图展示了从「日志」到「可执行规则」再到「CI 校验」的完整链路：

```
   身份提供商日志（IdP logs）
        │
        │ 存入
        ▼
   ┌──────────────┐
   │ Grafana Loki │
   └──────┬───────┘
          │  LogQL 查询 / 告警
          │
          │  人工写规则 ← 容易写错、容易漂移
          ▼
   ┌─────────────────────────┐        pySigma-backend-loki
   │ Sigma 规则（YAML）       │ ──────────────────────────▶ LogQL
   │ 通用格式，与后端无关      │
   └──────────┬──────────────┘
              │ 提交 / PR
              ▼
   ┌─────────────────────────────────────────┐
   │ GitHub Actions                          │
   │  uses: SigmaHQ/sigma-rules-validator@v1 │
   │    ↓ 枚举 .yml                           │
   │    ↓ 对照 JSON Schema（内置 / 本地 / URL）│
   │    ↓ 通过 ✓  /  失败 ✗（阻断合并）        │
   └─────────────────────────────────────────┘
```

关键点是：校验发生在**规则进入主干之前**，而不是等到规则被转成 LogQL、在线上悄悄匹配不到东西时才发现。

> 💡 **译注**：几个术语。**Sigma** 是厂商中立的检测规则描述格式，一条规则描述「什么样的日志算可疑」，但本身不可执行 —— 必须由 backend（如 pySigma-backend-loki）翻译成目标平台的查询语言，所以同一套规则可以复用到 Loki、Splunk、Elastic 等不同后端。**JSON Schema** 在这里的作用是校验 YAML 的**结构**（字段名、类型、必填项、枚举值），它不校验规则的**语义**是否合理 —— 也就是说能通过 schema 的规则仍然可能是条无效检测。**Rx Schema** 是早期的一种 schema 描述格式，已基本被 JSON Schema 取代。另外注意 `paths` 用 `|-` 块标量传多行值时，每一行是一个目录，缩进要对齐，YAML 里这一点很容易出错。

我们希望这项举措能帮助大家编写有效的 Sigma 规则，也欢迎通过 issue 或 pull request 提出反馈、功能请求或贡献。你也可以在我们 [Grafana Community Slack](https://slack.grafana.com/?pg=how-to-validate-sigma-rules-with-github-actions-for-improved-security-monitoring&plcmt=in-text) 的 #security 频道联系我们。

---

## 总结

**关键结论**

- 项目捐赠给了 SigmaHQ，经过若干修订与缺陷修复后，它被正式发布，现在社区可以在 GitHub Marketplace 上使用
- 监控你的身份提供商（identity provider）日志，对识别潜在安全威胁至关重要
- 一个例子是 pySigma-backend-loki 项目，它把 Sigma 规则翻译成 LogQL 查询，进一步提升你安全监控策略的效率与效果

**行文脉络**

- 一点点历史（不止一点点）
- 如何校验 Sigma 规则

*（本段由正文结构与核心要点自动整理。）*
