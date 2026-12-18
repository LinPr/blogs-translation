# Grafana 的商业智能插件：下一步是什么

> 原文标题：Business intelligence plugins for Grafana: what's next
> 原文链接：https://grafana.com/blog/business-intelligence-plugins-for-grafana-whats-next/
> 发布日期：2026-01-27

---


## 核心要点

- 9 月 26 日，这家总部位于佛罗里达、不久前为 Grafana 打造了一套商业智能（BI）插件的公司宣布自己被收购
- 在此期间我们将确保 BI 插件与 4 月到来的下一个 Grafana 主版本兼容
- （一个例外：对于 Business Input，我们只维护其与 Grafana 12.x 的兼容性
- gin ID 发布了插件的新版本，它们仍然属于社区插件
- 这意味着如果你是现有用户，只需升级插件就能开始使用 Grafana Labs 发布的版本，服务不会中断

## 导读

*更新：我们**把对 BI 插件的维护承诺延长到 2026 年底**。了解更多请阅读[这篇博客](https://grafana.com/blog/business-intelligence-plugins-for-grafana-a-support-update/?pg=business-intelligence-plugins-for-grafana-whats-next&plcmt=in-text)*。

---

Volkov Labs 长期以来是 Grafana Labs 的合作伙伴，其联合创始人 Mikhail Volkov 在[开源项目的早期阶段](https://youtu.be/lbBQk_QPnEs?si=7OUlQEoDjr6FGOZ1)就对 Grafana 有过贡献。9 月 26 日，这家总部位于佛罗里达、不久前为 Grafana 打造了一套商业智能（BI）插件的公司[宣布](https://volkovlabs.io/blog/closed-for-business/)自己被收购。鉴于此消息，Grafana Labs 承诺接手他们广受欢迎的 BI 插件套件的维护与开发。

到 11 月，我们已经 fork 了这些 BI 插件，使其归属 Grafana 的 GitHub 组织，并在所有仓库中启用了 GitHub issues，让用户可以提交 bug 报告与增强想法。我们已在 [Grafana 插件目录](https://grafana.com/grafana/plugins/?pg=business-intelligence-plugins-for-grafana-whats-next&plcmt=in-text)下以相同的 plugin ID 发布了插件的新版本，它们仍然属于[社区插件](https://grafana.com/legal/plugins/?pg=business-intelligence-plugins-for-grafana-whats-next&plcmt=in-text)。这意味着如果你是现有用户，只需升级插件就能开始使用 Grafana Labs 发布的版本，服务不会中断。

我们的目标是保障 Grafana 社区的连续性，同时及时开发兼容性更新。**我们目前承诺的维护期为 2026 年 7 月之前**，在此期间我们将确保 BI 插件与 4 月到来的下一个 Grafana 主版本兼容。（一个例外：对于 Business Input，我们只维护其与 Grafana 12.x 的兼容性。）

虽然目前没有为这些插件开发新功能的计划，但我们会尽力处理 bug 修复和社区 PR 评审。在维护期内，我们也会酌情响应第一方和第三方 CVE。

下图示意这次插件交接的归属变化：

```
  ┌──────────────────────┐          ┌──────────────────────┐
  │ Volkov Labs          │   fork   │ Grafana GitHub 组织  │
  │ 插件原维护方         │─────────▶│ 仓库 + Issues 启用   │
  │ （已被收购）         │          │ 维护至 2026 年 7 月  │
  └──────────────────────┘          └──────────┬───────────┘
                                               │ 同 plugin ID 发布
                                               ▼
                                    ┌──────────────────────┐
                                    │ Grafana 插件目录     │
                                    │ 仍为社区插件         │
                                    │ 用户直接升级即可     │
                                    └──────────────────────┘
```

> 💡 **译注**：关键信息是"plugin ID 不变"。Grafana 插件升级链路是靠 plugin ID 匹配的，保留原 ID 意味着不需要卸载重装、配置和面板引用都能延续——这是插件交接时最重要的一点。同时注意维护期的含义：只保证与 Grafana 下一个主版本兼容、尽力修 bug 与评审 PR，但不再开发新功能，且仅对第一方/第三方 CVE 酌情响应。

---

## 总结

**关键结论**

- 9 月 26 日，这家总部位于佛罗里达、不久前为 Grafana 打造了一套商业智能（BI）插件的公司宣布自己被收购
- 在此期间我们将确保 BI 插件与 4 月到来的下一个 Grafana 主版本兼容
- （一个例外：对于 Business Input，我们只维护其与 Grafana 12.x 的兼容性

*（本段由正文结构与核心要点自动整理。）*
