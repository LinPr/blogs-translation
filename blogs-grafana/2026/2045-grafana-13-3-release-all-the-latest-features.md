# Grafana 13.3 发布：跨 dashboard 管理变量、用 Notebooks 分享发现、UI 焕新，以及更多

> 原文标题：Grafana 13.3 release: manage variables across dashboards, share findings with Notebooks, a UI refresh, and more
> 原文链接：https://grafana.com/blog/grafana-13-3-release-all-the-latest-features/
> 发布日期：2026-10-29

---


## 核心要点

- 立即下载 Grafana 13.3，或注册 Grafana Cloud 体验所有最新功能——它提供一个确实有用的永久免费额度，以及适配各种用例的套餐
- 在 Grafana 13.3 中，你可以在 Grafana Assistant 编辑了你的 dashboard 之后选择 Undo turn，把它恢复到之前的状态
- 除了这些亮点，Grafana 13.3 还包含一系列与数据可视化、告警、Git Sync 等相关的更新
- 级的用户提供分步说明，以确保平稳过渡
- 你们的热情与投入激励着 Grafana Labs 不断创新，并把 Grafana 平台提升到新的高度

## 导读

选择 **Preview** 打开 dashboard 的只读版本，然后继续对话以在此基础上迭代。当预览符合你的需求时，选择 **Build it** 生成 dashboard 并保存。（全文分 4 个小节展开。）

---

### 快速撤销 Assistant 的编辑

*在 Grafana 所有版本中正式可用*

当你能够快速[撤销不想要的改动](https://grafana.com/whats-new/2026-09-21-try-dashboard-changes-confidently-with-grafana-assistant-undo/?pg=grafana-13-3-release-all-the-latest-features&plcmt=in-text)时，尝试不同布局与可视化会更容易。在 Grafana 13.3 中，你可以在 Grafana Assistant 编辑了你的 dashboard 之后选择 **Undo turn**，把它恢复到之前的状态。如果 Assistant 在一次请求中改动了多个 panel，你可以一次性撤销所有这些改动。

想进一步了解，请参阅 [Grafana Assistant dashboarding 指南](https://grafana.com/docs/grafana-cloud/platform/grafana-assistant/guides/dashboarding/?pg=grafana-13-3-release-all-the-latest-features&plcmt=in-text)。

## Grafana 13.3 中可探索的更多内容

除了这些亮点，Grafana 13.3 还包含一系列与[数据可视化](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v13/whats-new-in-v13-3/?pg=grafana-13-3-release-all-the-latest-features&plcmt=in-text#dashboards-and-visualizations)、[告警](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v13/whats-new-in-v13-3/?pg=grafana-13-3-release-all-the-latest-features&plcmt=in-text#alerting)、[Git Sync](https://grafana.com/whats-new/2026-10-23-git-sync-folder-docs-gain-tabs-and-mermaid-diagrams/?pg=grafana-13-3-release-all-the-latest-features&plcmt=in-text) 等相关的更新。

要查看所有新功能的详尽列表，请看我们的 [Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=grafana-13-3-release-all-the-latest-features&plcmt=in-text)、[Grafana changelog](https://github.com/grafana/grafana/blob/main/CHANGELOG.md)，或我们的 [What's New 文档](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v13/whats-new-in-v13-3/?pg=grafana-13-3-release-all-the-latest-features&plcmt=in-text)。

## 加入 Grafana Labs 社区

我们邀请你参与 [Grafana Labs 社区论坛](https://community.grafana.com/?pg=grafana-13-3-release-all-the-latest-features&plcmt=in-text)。分享你对新功能的使用体验、讨论最佳实践、探索把这些更新整合进你工作流的创意方式。你的见解与用例对丰富 Grafana 生态极为宝贵。

## 升级到 Grafana 13.3

[立即下载 Grafana 13.3](https://grafana.com/grafana/download/13.3.0?pg=grafana-13-3-release-all-the-latest-features&plcmt=in-text)，或注册 Grafana Cloud 体验所有最新功能——它提供一个确实有用的永久免费额度，以及适配各种用例的套餐。[今天就注册一个免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user?pg=grafana-13-3-release-all-the-latest-features&plcmt=in-text)。

我们的 [Grafana 升级指南](https://grafana.com/docs/grafana/latest/upgrade-guide/?pg=grafana-13-3-release-all-the-latest-features&plcmt=in-text)也为希望从更早版本升级的用户提供分步说明，以确保平稳过渡。

## 特别感谢我们的社区

我们向 Grafana 社区致以衷心的感谢！

你们的贡献，从 pull request 到宝贵的反馈，对持续增强 Grafana 至关重要。你们的热情与投入激励着 Grafana Labs 不断创新，并把 Grafana 平台提升到新的高度。

下图示意 Grafana Assistant 的 dashboard 生成与撤销回路：

```
   用户在 Grafana Assistant 中描述需求
              │
              ▼
   ┌──────────────────────────────┐
   │ Assistant 生成 dashboard 草稿│
   └──────────────┬───────────────┘
                  ▼
   ┌──────────────────────────────┐
   │ Preview：只读版本            │
   │ 继续对话 → 迭代调整          │
   └──────────────┬───────────────┘
                  │
        ┌─────────┴──────────┐
        ▼                    ▼
   还需要改           符合预期
        │                    │
        │                    ▼
        │          ┌──────────────────────────┐
        │          │ Build it：生成并保存     │
        │          └────────────┬─────────────┘
        │                       ▼
        │          ┌──────────────────────────┐
        │          │ 已保存的 dashboard       │
        │          └────────────┬─────────────┘
        │                       │ Assistant 又改了 panel
        │                       ▼
        │          ┌──────────────────────────┐
        │          │ Undo turn：一次撤销本轮  │
        │          │ 全部改动，回到上一状态   │
        │          └────────────┬─────────────┘
        │                       │
        └───────────────────────┘
                  继续迭代
```

> 💡 **译注**：这段是 Grafana 13.3 发布博客的后半部分（抓取到的原文从 "Select **Preview**" 开始，属于文章中部，前半部分的跨 dashboard 变量管理、Notebooks、UI 焕新等章节未包含在抓取内容中）。就已有的内容看，**"Undo turn" 这个功能虽然看起来只是个撤销按钮，但它解决的是 AI 辅助工具最核心的信任问题**。① 传统软件的撤销粒度是**单次操作**（改了一个 panel 就撤一个 panel）。而 AI 的一次响应往往同时改动多个对象——文中明确说"如果 Assistant 在一次请求中改动了多个 panel，你可以一次性撤销所有这些改动"。这个设计把撤销的粒度**对齐到 AI 的思考单元（turn）**，而不是底层操作。理由很实际：用户的心智模型是"我刚才让它做的这件事"，不是"它内部执行了 7 个 panel 编辑。如果只能逐个 panel 撤，撤销本身就成了负担，用户干脆不敢让它改。② 更深的层面：**AI 辅助工具的价值取决于用户敢不敢试**。如果一个工具改坏了难以复原，用户会变得保守——只用它做确定的小改动，不敢让它重构整个 dashboard。而"随便试，不满意一键回退"这个保障，直接把可尝试的空间放大了。这跟版本控制里"分支便宜所以敢重构"是同一个道理。③ **"Preview（只读）→ 迭代 → Build it（落盘）"这个流程**也值得注意，它把"看"和"写"分开：预览阶段不产生实际状态，所以可以随意试，连撤销都不需要；只有确认后才落到持久状态。这是**成本最低的试错设计**——把不确定性限制在无副作用的阶段。④ 这篇里还有一条容易被忽略的信息：**"Generally available in all editions of Grafana"**（所有 Grafana 版本正式可用）。Grafana 的功能常分为 OSS / Cloud / Enterprise 三层，Assistant 相关能力大多只在 Cloud 提供，而这次 Undo turn 覆盖了所有版本——说明这个能力被判断为基础体验的一部分，不是商业化的差异点。

---

## 总结

**关键结论**

- 立即下载 Grafana 13.3，或注册 Grafana Cloud 体验所有最新功能——它提供一个确实有用的永久免费额度，以及适配各种用例的套餐
- 在 Grafana 13.3 中，你可以在 Grafana Assistant 编辑了你的 dashboard 之后选择 Undo turn，把它恢复到之前的状态
- 除了这些亮点，Grafana 13.3 还包含一系列与数据可视化、告警、Git Sync 等相关的更新

**行文脉络**

- Grafana 13.3 中可探索的更多内容
- 加入 Grafana Labs 社区
- 升级到 Grafana 13.3
- 特别感谢我们的社区

*（本段由正文结构与核心要点自动整理。）*
