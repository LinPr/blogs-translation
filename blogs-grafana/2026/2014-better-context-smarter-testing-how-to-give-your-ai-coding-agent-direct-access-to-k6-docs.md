# 更好的上下文，更聪明的测试：如何让你的 AI coding agent 直接访问 k6 文档

> 原文标题：Better context, smarter testing: How to give your AI coding agent direct access to k6 docs
> 原文链接：https://grafana.com/blog/better-context-smarter-testing-how-to-give-your-ai-coding-agent-direct-access-to-k6-docs/
> 发布日期：2026-08-14

---


## 核心要点

- k6 x docs 支持 zsh、bash、fish 与 PowerShell 的 shell 补全，所以你能边输入边用 Tab 补全主题名
- 不带参数运行 k6 x docs skill 可以查看受支持的 agent 及其 skill 目录
- 如果你在围绕 k6 构建工具，docs package 提供了与 k6 x docs 相同的文档访问能力——带缓存、版本感知、随时可服务
- 想进一步了解 k6 2.0 中全套 AI 辅助测试特性，包括 k6 x agent、k6 x mcp 与 k6 x explore，请看 k6 2.0 发布博客
- 第一次查询之后，k6 x docs 会把文档包缓存到本地

## 导读

k6 x docs 支持 zsh、bash、fish 与 PowerShell 的 shell 补全，所以你能边输入边用 Tab 补全主题名；不带参数运行 k6 x docs skill 可以查看受支持的 agent 及其 skill 目录；如果你在围绕 k6 构建工具，docs package 提供了与 k6 x docs 相同的文档访问能力——带缓存、版本感知、随时可服务。全文分 3 个小节展开。

---

### 离线且版本感知

第一次查询之后，`k6 x docs` 会把文档包缓存到本地。之后每次查询都完全离线工作，不需要网络。更重要的是，文档始终与你的 k6 版本匹配。如果你跑的是 k6 2.0，你拿到的就是 k6 2.0 的文档。如果你在另一个项目里跑 v1.5.x，文档就匹配那个版本。再也不用落到"latest"文档页上、还怀疑某个特性在你实际用的版本里到底存不存在。

### 为终端而构建

`k6 x docs` 支持 zsh、bash、fish 与 PowerShell 的 shell 补全，所以你能边输入边用 Tab 补全主题名。它在你的终端里原生渲染 Markdown，带语法高亮与格式。对较长的页面，可用 `--pager` 标志（或 `-p`）在你偏好的分页器里滚动内容；默认用 `less -r`，或遵循 `$PAGER`。如果你的终端比你想让文档显示的宽度更宽，还可以用 `--width`（或 `-w`）控制行宽。

### 为 AI agent 而构建

`k6 x docs` 超越了典型的 `man` 页或 `--help` 标志。`docs` 命令内置了一个 **agent skill**，它告诉你的 agent 如何查询 k6 文档、该运行哪些命令、以及如何解释结果。不必猜路径、不必幻觉出 API、也不必把 token 浪费在网页搜索上——agent 直接调用 `k6 x docs` 拿到权威答案。

直接从你的 k6 二进制安装这个 skill：


```
k6 x docs skill ~/.claude/skills    # Claude Code
k6 x docs skill ~/.agents/skills    # Cursor, Codex, Gemini CLI, etc.
```

不带参数运行 `k6 x docs skill` 可以查看受支持的 agent 及其 skill 目录。多数 agent 会从共享的 `~/.agents/skills` 目录读取 skill，所以一次安装就覆盖了 Cursor、Codex、Gemini CLI、GitHub Copilot 等等。

安装之后，你的 agent 就能在其正常工作流中查询任何 k6 API、查找示例、检查最佳实践。当它在生成一个负载测试、需要知道设置 threshold 的正确方式时，它可以去查文档而不是猜。

这一点之所以重要，是因为 AI 辅助测试正在成为团队编写与维护性能测试的真实组成部分。`k6 x docs` 是 k6 2.0 中四个新的 `k6 x` 命令之一（另外三个是 `k6 x agent`、`k6 x mcp` 与 `k6 x explore`），它们让 k6 能与 AI 工作流更深度集成，帮助团队以编程方式使用 k6。

## 给其它工具用的 Go package

如果你在围绕 k6 构建工具，`docs` package 提供了与 `k6 x docs` 相同的文档访问能力——带缓存、版本感知、随时可服务。底层上，`k6 x docs` 暴露了一个 [docs package](https://pkg.go.dev/github.com/grafana/xk6-docs/docs)，任何 Go 项目都可以导入它来以编程方式获取与服务 k6 文档。目前有两个消费方：`k6 x docs` 自身与 [mcp-k6](https://github.com/grafana/mcp-k6)（k6 MCP server）。两者都从同一个 package 提供文档，无需重复实现逻辑。

## 开始使用

**k6 2.0（或 1.7.0+）：** `k6 x docs` 自动可用。不需要任何额外安装即可运行：


```
k6 x docs
```

**更早的 k6 版本：** 从 [releases 页面](https://github.com/grafana/xk6-docs/releases)下载预编译二进制。它是 `k6` 的直接替代品，内含 `k6 x docs`。或者自己构建：


```
xk6 build --with github.com/grafana/xk6-docs
```

**配置 agent skill：** 如果你使用 AI coding assistant，安装这个 skill 让它能自动引用 k6 文档：


```
k6 x docs skill
```

## 接下来

`k6 x docs` 是开源的且被积极维护。要报 bug、提特性建议或贡献代码，请访问 [GitHub 仓库](https://github.com/grafana/xk6-docs)。

想进一步了解 k6 2.0 中全套 AI 辅助测试特性，包括 `k6 x agent`、`k6 x mcp` 与 `k6 x explore`，请看 [k6 2.0 发布博客](https://grafana.com/blog/k6-2-0-release/?pg=better-context-smarter-testing-how-to-give-your-ai-coding-agent-direct-access-to-k6-docs&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是开始使用 Grafana k6 与性能测试最简单的方式。我们提供慷慨的永久免费层以及面向各种用例的方案。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?src=k6io&redirectPath=k6&pg=blog&plcmt=body-txt)*

下图示意 `k6 x docs` 的三层设计：

```
   ┌─────────────────────────────────────────────────────────────┐
   │ ① 本地缓存 + 版本感知                                       │
   │    首次查询 ──下载──▶ 本地文档包                            │
   │    之后查询 ──▶ 完全离线，无需网络                          │
   │    文档版本 = 你的 k6 版本（2.0 ↔ 2.0，v1.5.x ↔ v1.5.x）   │
   └─────────────────────────────────────────────────────────────┘
                              │
   ┌──────────────────────────▼──────────────────────────────────┐
   │ ② 终端体验                                                  │
   │    shell 补全：zsh / bash / fish / PowerShell（Tab 主题名） │
   │    Markdown 原生渲染 + 语法高亮                             │
   │    --pager / -p  → 默认 less -r 或 $PAGER                   │
   │    --width / -w  → 控制行宽                                 │
   └─────────────────────────────────────────────────────────────┘
                              │
   ┌──────────────────────────▼──────────────────────────────────┐
   │ ③ AI agent 集成                                             │
   │    内置 agent skill → 告诉 agent 怎么查、怎么解释           │
   │    安装：k6 x docs skill ~/.claude/skills   （Claude Code） │
   │          k6 x docs skill ~/.agents/skills   （Cursor 等）   │
   │    → 不再猜路径 / 幻觉 API / 浪费 token 搜索网页            │
   └─────────────────────────────────────────────────────────────┘
                              │
   ┌──────────────────────────▼──────────────────────────────────┐
   │ 底层 Go package：github.com/grafana/xk6-docs/docs           │
   │   消费方：k6 x docs 自身 + mcp-k6（k6 MCP server）          │
   └─────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这篇文章虽然短，但它点出了 AI 辅助开发中一个被普遍忽视的根因问题：**agent 幻觉往往不是模型能力问题，而是上下文供给问题**。当 agent 不知道某个 API 的正确签名时，它只能猜；而"猜"在 k6 这类有版本演进的工具上尤其危险——`thresholds` 的写法、`k6 x` 子命令的可用性在不同版本间都有差异。所以 `k6 x docs` 真正的设计亮点是**版本感知**：文档与二进制版本绑定，agent 查到的必然是"你这个版本"的答案，而不是官网 latest 页的答案。这一点比"能查文档"重要得多，因为**版本错配的正确答案比没有答案更糟**——它会让 agent 自信地写出在你环境里跑不起来的代码。第二个值得注意的设计是**离线缓存**，这让 agent 在 CI 环境、内网、无网场景下也能查文档，否则这个能力在生产流水线里就废了。第三，安装路径要分清：Claude Code 读 `~/.claude/skills`，而 Cursor / Codex / Gemini CLI / GitHub Copilot 等多数工具读共享的 `~/.agents/skills`——装错目录是这类命令最常见的失败原因。最后，`k6 x docs` 只是 k6 2.0 四个新 `k6 x` 命令之一（还有 `agent`、`mcp`、`explore`），它们合起来构成"k6 的 AI 集成面"，单独看某一个会低估整体意图。

---

## 总结

**关键结论**

- k6 x docs 支持 zsh、bash、fish 与 PowerShell 的 shell 补全，所以你能边输入边用 Tab 补全主题名
- 不带参数运行 k6 x docs skill 可以查看受支持的 agent 及其 skill 目录
- 如果你在围绕 k6 构建工具，docs package 提供了与 k6 x docs 相同的文档访问能力——带缓存、版本感知、随时可服务

**行文脉络**

- 给其它工具用的 Go package
- 开始使用
- 接下来

*（本段由正文结构与核心要点自动整理。）*
