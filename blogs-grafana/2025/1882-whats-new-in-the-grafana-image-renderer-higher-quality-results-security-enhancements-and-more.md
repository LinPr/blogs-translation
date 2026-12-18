# Grafana Image Renderer 新变化：更高质量的输出、安全增强，以及更多

> 原文标题：What's new in the Grafana Image Renderer: higher-quality results, security enhancements, and more
> 原文链接：https://grafana.com/blog/whats-new-in-the-grafana-image-renderer-higher-quality-results-security-enhancements-and-more/
> 发布日期：2025-12-03

---


## 核心要点

- 截至本文写作时，Chromium 已报告 23 个 CVE，但我们的团队无需急着发布修复；由于现在的构建方式，我们的实现并未受到影响
- 在 v5.0 版本中，我们借机拆掉了旧实现，并重建为更快、更坚固的版本
- 服务已迁移到 Go，意味着空闲时内存占用更低，也使我们能实现更低层的安全改进
- 服务会根据你的可用内存调整其限流，也就是在处理不了负载时不再接受新请求
- 如果你把 Grafana Image Renderer 当作插件使用，需要迁移到服务部署方式。我们的安装指南有详细说明

## 导读

截至本文写作时，Chromium 已报告 23 个 CVE，但我们的团队无需急着发布修复；由于现在的构建方式，我们的实现并未受到影响；在 v5.0 版本中，我们借机拆掉了旧实现，并重建为更快、更坚固的版本；服务已迁移到 Go，意味着空闲时内存占用更低，也使我们能实现更低层的安全改进。全文分 2 个小节展开。

---

### Grafana Cloud 中的安全改进

在 v5.0 版本中，我们借机拆掉了旧实现，并重建为更快、更坚固的版本。

Grafana Image Renderer 依赖 Chromium，也就是 Chrome、Brave 和 Edge 背后的上游开源项目。今年早些时候，我们审查了 Image Renderer 中出现过的漏洞，发现它们都来自同一个源头：Chromium。每隔几个月 Chromium 修掉一个新的内存 bug，我们就得赶紧在自己的服务里跟上修复。这种做法总体有效，但我们清楚需要一个更好、更稳定的方案。

为了打破"不断打补丁"的循环，我们换了思路，为 Chromium 实现了一个大幅强化的沙箱。虽然 Chromium 自带沙箱，但它提供的隔离程度不满足 Grafana Cloud 的要求，所以我们自己造了一个。它的做法是把 Chromium 浏览器放进一个自建、高度受限的沙箱中，底层用的是 [Linux 的 namespace 特性](https://man7.org/linux/man-pages/man7/namespaces.7.html)。

这个新的沙箱环境通过提供与其他服务的完全隔离、消除持久化文件的可能性、以及进程完成后终止所有进程，强化了运营安全。如果你想进一步了解，我们推荐阅读 [nsjail](https://github.com/google/nsjail) 和 [bubblewrap](https://github.com/containers/bubblewrap)，它们是解决类似问题的方案。

截至本文写作时，Chromium 已报告 23 个 CVE，但我们的团队无需急着发布修复；由于现在的构建方式，我们的实现并未受到影响。

下图示意渲染服务与 Chromium 沙箱的隔离关系：

```
  ┌──────────────────────────────────────────────┐
  │ Grafana Image Renderer（Go 实现）            │
  │  ┌────────────────────────────────────────┐  │
  │  │ nsjail sandbox                         │  │
  │  │  ┌──────────────────────────────────┐  │  │
  │  │  │ Chromium（headless）             │  │  │
  │  │  └──────────────────────────────────┘  │  │
  │  │  · namespace 隔离  · 无持久化文件     │  │
  │  └────────────────────────────────────────┘  │
  └──────────────────────────────────────────────┘
         与主机 / 其他服务完全隔离，进程结束即销毁
```

把浏览器关进一个受限 namespace 后，Chromium 的漏洞很难再突破到渲染服务之外。

### 其他值得注意的更新

除了上面与启发式（heuristics）和安全相关的改动，我们还对 Grafana Image Renderer 做了以下更新：

- 服务已迁移到 Go，意味着空闲时内存占用更低，也使我们能实现更低层的安全改进。
- 服务会根据你的可用内存调整其限流，也就是在处理不了负载时不再接受新请求。
- 服务现在有重要的验收测试：如果改动破坏了服务或它与 Grafana 的交互，就无法合入。
- 服务现在有*大量*配置项。你可以调整每个 timeout 与等待时长、关闭启发式、设置 mTLS for tracing 等各种安全特性，以及更多。如果你找不到某个自己场景需要的选项，请在我们的[问题追踪器](https://github.com/grafana/grafana-image-renderer/issues/new/choose)上开一个 issue。

## 自管理环境

一如既往，如果你是 Grafana Cloud 用户，你已经获得了所有这些更新，完全不需要做任何事。

如果你在本地运行 Grafana Image Renderer，需要做几件事才能用上这些更新：

- 如果你把 Grafana Image Renderer 当作插件使用，需要迁移到服务部署方式。[我们的安装指南](https://grafana.com/docs/grafana/latest/setup-grafana/image-rendering/?pg=blog&plcmt=body-txt/#installation)有详细说明。
- 整个配置方案都变了，所以如果你用的是 `:latest` 标签，请换成固定标签。我们保留了 `AUTH_TOKEN` 环境变量，以便在配置切换到新选项之前，`:latest` 用户仍能正常工作。

## 收尾

> 💡 **译注**：Image Renderer 的作用是把面板渲染成 PNG/PDF，用于告警截图、报表导出和邮件通知。它必须跑一个真实浏览器，因此历史上大量 CVE 都来自 Chromium；v5.0 改用"服务 + 自建沙箱"就是为了把这类风险从"必须快速跟进补丁"变成"默认不被穿透"。

---

## 总结

**关键结论**

- 截至本文写作时，Chromium 已报告 23 个 CVE，但我们的团队无需急着发布修复；由于现在的构建方式，我们的实现并未受到影响
- 在 v5.0 版本中，我们借机拆掉了旧实现，并重建为更快、更坚固的版本
- 服务已迁移到 Go，意味着空闲时内存占用更低，也使我们能实现更低层的安全改进

**行文脉络**

- 自管理环境
- 收尾

*（本段由正文结构与核心要点自动整理。）*
