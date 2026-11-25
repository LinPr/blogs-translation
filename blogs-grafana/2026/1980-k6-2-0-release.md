# AI 辅助测试、扩展更新以及更多：k6 2.0 来了

> 原文标题：AI-assisted testing, extensions updates, and more: k6 2.0 is here
> 原文链接：https://grafana.com/blog/k6-2-0-release/
> 发布日期：2026-05-12

---


## 核心要点

- 2.0 版本在多个方面扩展了扩展体系：它提供了官方与社区扩展的统一目录、让测试更多系统与协议变得更容易，并引入了扩展 k6 CLI 本身的方式
- 在 k6 中，官方扩展是由 Grafana Labs 拥有并维护的，具有明确的兼容性预期，并在一定范围的 k6 版本上提供支持
- 扩展帮助你用新功能扩展 k6 核心能力，以支持你特定的可靠性测试需求
- 对支持自动解析的已收录扩展，你可以在脚本中引用该扩展，剩下的交给 k6
- 对自定义扩展或不支持自动解析的扩展，xk6 依然可用

## 导读

2.0 版本在多个方面扩展了扩展体系：它提供了官方与社区扩展的统一目录、让测试更多系统与协议变得更容易，并引入了扩展 k6 CLI 本身的方式；在 k6 中，官方扩展是由 Grafana Labs 拥有并维护的，具有明确的兼容性预期，并在一定范围的 k6 版本上提供支持；扩展帮助你用新功能扩展 k6 核心能力，以支持你特定的可靠性测试需求。全文分 2 个小节展开。

---

- `k6 x mcp` 通过内置的 [Model Context Protocol](https://modelcontextprotocol.io/) server 暴露 k6，让兼容的 agent 获得与 k6 高效协作所需的工具与资源。agent 可以验证并运行脚本、检查结果、对它们写的测试快速迭代，并一路上利用 k6 的资源与最佳实践。
- `k6 x docs` 让 agent 与开发者直接从 CLI 访问 [k6 文档](https://grafana.com/docs/k6/latest/?pg=k6-2-0-release&plcmt=in-text)、API 参考与示例，不必离开会话，也不必去网上搜索。
- `k6 x explore` 让 agent 与开发者从 CLI 浏览 k6 扩展仓库，按类型或 tier 过滤，并展示每个扩展提供的 import、子命令与输出。配合[自动扩展解析](https://grafana.com/docs/k6/latest/extensions/run/?pg=k6-2-0-release&plcmt=in-text)，agent 可以发现适合某个测试场景的正确扩展，并在不离开会话的情况下把它拉进脚本。

这些命令也反映了 k6 2.0 如何超越测试脚本本身。它们构建在如今向扩展作者开放的同一套子命令扩展模型之上，我们将在下一节介绍。

## 扩展更新，扩大 k6 的触达范围

[扩展](https://grafana.com/docs/k6/latest/extensions/?pg=k6-2-0-release&plcmt=in-text)帮助你用新功能扩展 k6 核心能力，以支持你特定的可靠性测试需求。2.0 版本在多个方面扩展了扩展体系：它提供了[官方与社区扩展的统一目录](https://grafana.com/docs/k6/latest/extensions/?pg=k6-2-0-release&plcmt=in-text)、让测试更多系统与协议变得更容易，并引入了扩展 k6 CLI 本身的方式。

### 一个精编的扩展目录

在 k6 中，*官方扩展*是由 Grafana Labs 拥有并维护的，具有明确的兼容性预期，并在一定范围的 k6 版本上提供支持。*社区扩展*由 k6 贡献者与 OSS 社区成员构建和维护。

在 k6 2.0 中，这些扩展被整合进[单一目录](https://grafana.com/docs/k6/latest/extensions/explore/?pg=k6-2-0-release&plcmt=in-text)，更便于发现与使用，也更清晰地定义了它们之间的边界。例如，社区扩展会被明确标识为社区维护，并且在被收录前必须遵循仓库要求。

这一区分很重要。扩展可以给 k6 增加新的协议、客户端、输出与 CLI 工作流，因此团队需要弄清哪些由 Grafana Labs 维护、哪些由社区维护，以及在把扩展加入测试工作流之前适用哪些保证。

目录也为扩展作者提供了更清晰的贡献路径。公开的社区扩展[可以提交收录](https://grafana.com/docs/k6/latest/extensions/submit-extension/?pg=k6-2-0-release&plcmt=in-text)，只要满足仓库要求，包括文档、构建说明、使用指南与 k6 版本兼容性。

### 测试更多系统与协议

现代系统远不止 HTTP 服务与浏览器前端。团队还需要测试数据库、消息队列、流式 API、DNS、事件驱动系统，以及其它位于关键路径上的基础设施组件。

由 Grafana Labs 维护的官方扩展，包括 `k6/x/faker`、`k6/x/mqtt`、`k6/x/sql` 与 `k6/x/dns`，与 `k6/x/sse`、`k6/x/kafka` 等社区扩展并列，帮助满足这些需求。

对支持自动解析的已收录扩展，你可以在脚本中引用该扩展，剩下的交给 k6。对自定义扩展或不支持自动解析的扩展，[xk6](https://github.com/grafana/xk6) 依然可用。

### xk6 成为扩展开发工具箱

扩展的好坏取决于围绕它的工具链。在 k6 2.0 中，xk6 从自定义 k6 构建工具成长为完整的扩展开发工具箱。

扩展作者可以用 `xk6 new` 从官方模板脚手架一个新项目，一步完成带开发中扩展的 k6 构建与运行，用 `xk6 lint` 检查项目是否符合仓库的合规要求，用 `xk6 test` 针对该扩展跑一套 k6 脚本，并以 [TAP](https://testanything.org/) 或 [CTRF JSON](https://ctrf.io/docs/intro) 格式为 CI/CD 流水线报告结果。

结果是：从想法到一个已发布、可入目录的扩展，路径更短了；官方与社区扩展也获得了统一的质量基线。

### 子命令扩展

并非每个扩展都必须是你在测试脚本里 import 的东西。k6 2.0 引入了[子命令扩展](https://grafana.com/docs/k6/latest/extensions/create/subcommand-extensions/?pg=k6-2-0-release&plcmt=in-text)，这是在 `k6 x` 命名空间下添加自定义命令的新方式。

这意味着团队可以围绕测试编写、环境准备、文档、结果处理、mock、内部工具，或者任何需要贴近 k6 运行时的东西，构建自己的工作流。

我们在 Grafana Labs 内部已经在用这套模型：`k6 x agent`、`k6 x mcp`、`k6 x docs` 与 `k6 x explore` 都是作为子命令扩展构建的。驱动这些 AI 辅助工作流的同一套机制，现在已向扩展作者开放。

## 编写熟悉的浏览器与断言测试

k6 2.0 显著扩展了 [k6 browser 模块](https://grafana.com/docs/k6/latest/using-k6-browser/?pg=k6-2-0-release&plcmt=in-text)与 [Playwright](https://playwright.dev/) API 之间的兼容性，让团队更容易运用已有的浏览器测试知识，并[把现有的 Playwright 测试迁移到 k6](https://grafana.com/docs/k6/latest/using-k6-browser/migrate-from-playwright-to-k6/?pg=k6-2-0-release&plcmt=in-text)。

这一点很重要，因为浏览器测试往往是功能正确性、用户体验与性能交汇的地方。有了更熟悉的 API surface，团队可以更轻松地从"这个用户流程能用吗？"推进到"这个用户流程在负载下表现如何？"

k6 2.0 还引入了新的 [Assertions API](https://grafana.com/docs/k6/latest/using-k6/assertions/?pg=k6-2-0-release&plcmt=in-text)。`expect()` API 把 Playwright 风格的断言方式带进 k6 脚本，为协议测试与浏览器测试都提供富有表现力的 matcher。

断言有两种形式：

- **[非重试断言](https://grafana.com/docs/k6/latest/javascript-api/jslib/testing/non-retrying-assertions/?pg=k6-2-0-release&plcmt=in-text)**，立即判断条件是否为真。它们适用于静态值，例如 HTTP 状态码、响应头、JSON 载荷与配置。

下图示意 k6 2.0 的四块演进及其相互关系：

```
   ① AI 辅助（子命令扩展 k6 x ...）
      ┌──────────────────────────────────────────────────────────┐
      │ k6 x mcp    → MCP server，agent 可验证/运行/迭代脚本     │
      │ k6 x docs   → 会话内直接查文档、API 参考、示例           │
      │ k6 x explore→ CLI 浏览扩展仓库 + 自动解析拉入脚本        │
      └────────────────────────────┬─────────────────────────────┘
                                   │ 建立在同一套机制上
   ② 扩展体系                     ▼
      ┌──────────────────────────────────────────────────────────┐
      │ 统一 catalog：official（Grafana Labs）vs community       │
      │ 覆盖数据库/消息队列/流式 API/DNS（sql, kafka, mqtt…）    │
      │ 子命令扩展：把工作流挂到 k6 x 命名空间下                 │
      └────────────────────────────┬─────────────────────────────┘
                                   ▼
   ③ 开发工具链 xk6
      ┌──────────────────────────────────────────────────────────┐
      │ xk6 new（脚手架）→ 一步构建运行 → xk6 lint（合规）       │
      │ → xk6 test（TAP / CTRF JSON 输出，接 CI）                │
      └────────────────────────────┬─────────────────────────────┘
                                   ▼
   ④ 编写体验
      ┌──────────────────────────────────────────────────────────┐
      │ browser 模块对齐 Playwright API + 迁移路径               │
      │ 新 Assertions API：expect() 风格 matcher                 │
      └──────────────────────────────────────────────────────────┘
```

> 💡 **译注**：k6 2.0 里最能说明方向的是**"子命令扩展"这个抽象**——`k6 x mcp`、`k6 x docs`、`k6 x explore` 都不是硬编码进 k6 的功能，而是用同一套公开机制实现的扩展，内部工具和外部作者享有同一个 API。这是个很克制的设计选择：不用为每个新需求改核心，而是先证明这套扩展机制够用。另一个值得留意的是官方的"自动扩展解析"配合 `k6 x explore`：agent 可以先浏览仓库找到合适的扩展，直接在脚本里 import，不需要预编译自定义 k6 二进制——这就消除了 xk6 时代最大的摩擦（为了加一个扩展得自己 build 一个 k6）。不过老路没被砍掉：自定义扩展或不在自动解析范围内的仍走 xk6，而且 xk6 本身还从"构建工具"升级成了"开发工具箱"（`new` / `lint` / `test`，输出 TAP 或 CTRF JSON 接 CI），这个升级对扩展生态的质量下限影响很大——以前社区扩展的合规性靠 review，现在有 `xk6 lint` 可以自动化卡。至于 browser 侧对齐 Playwright，本质是把"负载测试"和"功能测试"两拨人的技能栈合并：能写 Playwright 就能写 k6，问完"这个流程能用吗"顺手就能问"它在 1000 并发下怎么样"。

---

## 总结

**关键结论**

- 2.0 版本在多个方面扩展了扩展体系：它提供了官方与社区扩展的统一目录、让测试更多系统与协议变得更容易，并引入了扩展 k6 CLI 本身的方式
- 在 k6 中，官方扩展是由 Grafana Labs 拥有并维护的，具有明确的兼容性预期，并在一定范围的 k6 版本上提供支持
- 扩展帮助你用新功能扩展 k6 核心能力，以支持你特定的可靠性测试需求

**行文脉络**

- 扩展更新，扩大 k6 的触达范围
- 编写熟悉的浏览器与断言测试

*（本段由正文结构与核心要点自动整理。）*
