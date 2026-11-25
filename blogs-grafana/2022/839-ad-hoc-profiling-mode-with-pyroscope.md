# Pyroscope 的 ad hoc 剖析模式

> 原文标题：Ad hoc profiling mode with Pyroscope
> 原文链接：https://grafana.com/blog/ad-hoc-profiling-mode-with-pyroscope/
> 发布日期：2022-01-23

---

## 核心要点

- Pyroscope 正式发布 **ad hoc 剖析模式**：用 `pyroscope adhoc` 跑一次脚本，就能导出带交互火焰图的独立 HTML 文件。
- 导出产物不依赖 Pyroscope 服务端，双击打开即可查看、下钻并分享给同事；持续剖析火焰图工具栏里的 export 下拉框也能导出同款 HTML。
- 所有 ad hoc 剖析结果都持久化在 `~/.pyroscope/` 目录，运行 `pyroscope server` 后访问 `:4040` 即可回看历史剖面。
- 两次 ad hoc 剖面的火焰图 diff 依赖服务端计算，因此**只对 `~/.pyroscope/` 里的文件可用**；团队计划把这类计算编译到 WASM 以便离线使用。
- 截至 2022-01-26，ad hoc 模式覆盖三类场景：剖析脚本、查看导出的 `json` 剖面、生成可分享的独立 HTML 火焰图。

## 导读

持续剖析擅长「在时间轴上任意跳转」，但有些场景需要的是「就跑这一次」。Pyroscope 因此补上了 ad hoc 模式：命令行跑一次脚本，产出一份自包含的 HTML 交互火焰图，既能本地查看，也能直接发给同事。本文说明了这个模式的用法（`pyroscope adhoc`、`pyroscope server`、`:4040`）、它和持续剖析在能力边界上的差异（尤其是 diff 为什么必须依赖服务端），以及团队接下来要补的功能。读完后你能判断什么时候该用 ad hoc、什么时候该让 agent 常驻。

---

> *本文最初发布于 [pyroscope.io](http://pyroscope.io)。Grafana Labs 于 2023 年收购了 Pyroscope。*

大多数 profiler 是为相对静态或一次性的分析而设计的（比如给一个脚本做剖析），而 Pyroscope 的持续剖析让你可以跳到时间轴上的任意一点。这种流动式的剖析方式对理解应用的性能问题很有帮助。不过，在我们持续改进 Pyroscope 的 UI/UX 时，也识别出了一些更适合静态剖析、而非让 profiler 一直跑着的理想场景，包括给脚本做剖析，以及 attach 到一个正在运行的进程上。

我们的目标是让 Pyroscope 成为满足一切剖析需求的一站式工具。这意味着要支持所有语言、所有火焰图格式，支持对服务器做持续剖析，当然也要能快速地剖析一个一次性的脚本。

## 什么是 ad hoc 剖析？

正因如此，我们非常高兴地正式发布 Pyroscope 的 ad hoc 剖析模式！有了 ad hoc 模式，你既能享受剖析脚本的便利与简单，又能用上 Pyroscope 出色的可视化与 UI 能力。

### 如何从 Pyroscope ad hoc 模式导出可交互的火焰图 HTML

你可以用 `pyroscope adhoc` 命令来剖析一个脚本，并导出 HTML 文件，得到一份可交互的剖析结果——你可以查看它、把玩它，并分享给团队。

例如，要给一个 Golang 脚本做剖析，只需运行：

```bash
pyroscope adhoc go run adhoc-push.go
```

它会生成一个文件夹，里面包含一个 `.html` 文件，每个 pprof 剖面都对应一份可交互的火焰图。

{{< figure src="/images/posts/grafana/839-ad-hoc-profiling-mode-with-pyroscope/01-adhoc-flow.svg"
    caption="ad hoc 模式的两条出口：HTML 导出可以脱离服务端分享，`~/.pyroscope/` 存档则供 `pyroscope server` 回看与做 diff。" >}}

该命令会剖析传入的文件，然后导出一个外观与 Pyroscope UI 类似、但**只是一份简单的独立 HTML 文件**的结果：

> 💡 **译注**：这里的关键设计是「自包含」——火焰图的下钻逻辑被内联进 HTML，所以收件人不需要装 Pyroscope、也不需要连服务端，用一个浏览器打开就能看。这正是 ad hoc 模式与持续剖析（数据在服务端、必须联网查询）最大的区别。

注意：这种 HTML 导出也可以通过持续剖析火焰图工具栏里的「file exported」下拉框完成。

这是使用 Pyroscope adhoc 模式最简单的方式。这个新特性非常适合快速查看和分享剖面，格式比一张截图能提供更多功能。

## 用 Pyroscope 分析 ad hoc 火焰图

导出 HTML 文件让你可以轻松地与他人分享剖面。Pyroscope 还会把你所有的剖面永久保存在 `~/.pyroscope/` 目录中，方便你回看或对比这些剖面。为此，请运行：

```bash
pyroscope server
```

然后访问 `:4040` 端口，就能看到你通过 `pyroscope adhoc` 命令创建的火焰图。

## 查看两次 ad hoc 剖析的火焰图差异

与我们为持续剖析提供的 diff 视图类似，ad hoc 模式也支持计算两张火焰图之间的差异。该功能需要服务端代码，因此只对保存在 `~/.pyroscope/` 目录中的文件可用。我们计划逐步改进这一点，甚至可能把这些函数编译成 [WASM](https://github.com/grafana/pyroscope/pull/571)。

## 即将推出！

截至 2022 年 1 月 26 日，ad hoc 模式覆盖三个主要用例：

- **用 Pyroscope 剖析脚本**：运行 `pyroscope adhoc` 命令，并查看/分享生成的火焰图。
- **查看从 Pyroscope 导出的剖面**：把已导出为 `json` 格式的文件拖进来，然后分析这些火焰图。
- **获得一份可分享的独立 HTML 火焰图**，它的 UI 与分析功能和 Pyroscope Web 界面一致。

我们计划扩展功能，并支持更多语言、格式与用例：

- 支持拖放 pprof 文件
- 增加对已存文件添加注释的能力
- 为火焰图添加描述 / 标注
- 获得火焰图的可分享链接
- UI 改进
- 以及更多！

如果你对如何改进 ad hoc 模式有任何建议，请告诉我们！

在 [Github](https://github.com/grafana/pyroscope) 上关注我们以获取更新！

---

## 总结

- **ad hoc 与持续剖析是互补关系，不是替代关系**：前者回答「这个脚本/这次运行到底花在哪」，后者回答「过去一周性能怎么演变」。
- 最实用的入口是 `pyroscope adhoc <命令>`，产出是自包含 HTML；没有服务端也能看，适合 code review、issue 附件、演示。
- 想回看或对比历史剖面，就要跑 `pyroscope server` 并访问 `:4040`，数据来自 `~/.pyroscope/`——这也解释了 diff 功能为什么依赖服务端。
- 边界要记住：当时的 diff 只对本地 `~/.pyroscope/` 里的文件生效；拖 pprof 文件、加注释、生成分享链接都还在路线图上。
- 如果你在评估 2022 年初的 Pyroscope 版本，可以把它理解为「火焰图工具箱 + 一次性剖析器 + 持续剖析后端」三合一的早期形态。
