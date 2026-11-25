# 新配置 Schema 发布候选

> 原文标题：New Configuration Schema release candidate
> 原文链接：https://opentelemetry.io/blog/2025/declarative-config-rc3/
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry Configuration Schema 发布了 v1.0.0-rc.3，这是历时 3 年努力后接近稳定版的又一重要里程碑
- description 字段的添加显著改善了编辑体验（IDE 自动提示）和代码生成工具的文档输出
- 实验性功能通过 /(development|alpha|beta) 后缀标识，提醒用户这些配置项可能变更

## 导读

OpenTelemetry 配置 Schema 的[最新版本][rc3-release]本周发布。它使配置工作组在三年努力后离完成又近了一步，也使 Schema 离标记为 stable 更近了一步。我们在这里也许有些乐观，但我们认为这可能是稳定版本发布前的最后一个发布候选。（全文分 3 个小节展开。）

---

自上一个版本以来，仓库中的许多变更都是对工具的改进，以使 Schema 更一致，并减少未来引入新的不一致的可能性。还有一些其他变更影响最终用户、配置 Schema 的贡献者以及 Schema 的实现者。

## 最终用户变更

发布说明中包含了所有破坏性变更的信息。其中一个值得注意的变更是把 `tls` 配置分组到各个 OTLP exporter 下，并将其中的选项重命名，以更紧密地对齐 OpenTelemetry Collector 的 [`configtls`][configtls] 包。

```yaml
# 之前
tracer_provider: # 或 meter_provider, logger_provider
  processors:
    - batch:
        exporter:
          otlp_http:
            certificate_file: /app/cert.pem
            client_key_file: /app/key.pem
            client_certificate_file: /app/client_cert.pem
---
# 之后
tracer_provider:
  processors:
    - batch:
        exporter:
          otlp_http:
            tls:
              ca_file: /app/cert.pem
              key_file: /app/key.pem
              cert_file: /app/client_cert.pem
```

`log_level` 过去是一个字符串值，以匹配 `OTEL_LOG_LEVEL` 的现有规范。在此版本中，它已被改为支持日志规范中已[定义][severity-levels]的相同严重级别。本月早些时候，发布了关于弃用 Zipkin exporter 的公告。因此，Schema 的新版本也移除了该 exporter。对各属性的校验也有所改进。

最后，Schema 现在为所有属性填充 `description` 字段，在用户编辑配置文件时提供非常需要的上下文。

<figure><img src="/blog/2025/declarative-config-rc3/schema.gif"
			alt="在编辑器中使用 Schema 的屏幕截图，演示 description 字段的用法"><figcaption>
			<p>在编辑器中使用 Schema 的屏幕截图，演示 description 字段的用法</p>
		</figcaption>
</figure>

description 字段使最终用户更容易理解他们正在编辑的配置的细节，也可以帮助语言实现。许多实现使用代码生成工具自动生成配置 Schema 的代码内表示。在支持此功能的工具中，description 字段会自动为模型的属性生成文档。

## 贡献者

早期版本的 JSON Schema 被拆分到 [schema][otel-config-schema] 目录下的多个文件中。在此发布候选中这已经改变。该目录现在包含用于生成存储在仓库根目录下单个文件的 YAML 源文件。源文件的新格式与仓库中的工具相结合，可以更一致地生成文档、示例和[最终的 JSON Schema][schema]。对于希望做出贡献的人，请在[贡献][contrib-doc]文档中阅读有关工具和流程的更多细节。

## 实验性功能

在浏览 Schema 或某些示例文件时，你可能会问为什么有些配置选项带有 `development` 后缀。与 OpenTelemetry 的许多领域一样，配置 Schema 会随着规范的稳定而继续演进。Schema 中用于标识实验性功能的机制是后缀 `*/(development|alpha|beta)`。这在[版本管理文档][version-docs]中有记录。使用实验性功能的用户应注意，实验性配置部分中的可用选项可能会发生变化。

> 💡 **译注**：把稳定性写进字段名的后缀，而不是另加一个 `experimental: true` 之类的开关，是因为围绕 schema 的所有工具——代码生成器、IDE 校验、文档生成——本质上都在按 YAML 路径匹配节点；路径里带标记，这些工具不必理解新语义就能区分稳定与实验字段。代价是稳定化时必须改名，而这恰好会强制使用者在升级时重新读一遍配置，避免「实验」在无声无息中变成「稳定」。

不确定从哪里开始？前往 Schema 的[文档][schema-docs]页面，了解更多有关所有可用配置选项的信息。我们很想听到你对 Schema 最新版本的反馈！

[rc3-release]:
  https://github.com/open-telemetry/opentelemetry-configuration/releases/tag/v1.0.0-rc.3
[configtls]: https://pkg.go.dev/go.opentelemetry.io/collector/config/configtls
[severity-levels]: /docs/specs/otel/logs/data-model/#field-severitynumber
[otel-config-schema]:
  https://github.com/open-telemetry/opentelemetry-configuration/tree/6b306495d6285dacfa815b24115f69f0743f9ad1/schema?from_branch=main
[schema]:
  https://github.com/open-telemetry/opentelemetry-configuration/blob/v1.0.0-rc.3/opentelemetry_configuration.json
[contrib-doc]:
  https://github.com/open-telemetry/opentelemetry-configuration/blob/1905936912045de1cb6ef04d13afe912f462dbe2/CONTRIBUTING.md?from_branch=main#project-tooling
[version-docs]:
  https://github.com/open-telemetry/opentelemetry-configuration/blob/0a18b0c19ba656c22aa2a8dab65d03380fcc2802/VERSIONING.md?from_branch=main#experimental-features
[schema-docs]:
  https://github.com/open-telemetry/opentelemetry-configuration/blob/28784d4ea2054f95affe3912189ccd51ee6aea3a/schema-docs.md?from_branch=main#opentelemetryconfiguration

---

## 总结

**关键结论**

- OpenTelemetry Configuration Schema 发布了 v1.0.0-rc.3，这是历时 3 年努力后接近稳定版的又一重要里程碑
- description 字段的添加显著改善了编辑体验（IDE 自动提示）和代码生成工具的文档输出
- 实验性功能通过 /(development|alpha|beta) 后缀标识，提醒用户这些配置项可能变更

**行文脉络**

- 最终用户变更
- 贡献者
- 实验性功能

*（本段由正文结构与核心要点自动整理。）*
