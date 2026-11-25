# Lima v2.0：面向安全 AI 工作流的新特性

> 原文标题：Lima v2.0: New features for secure AI workflows
> 原文链接：https://www.cncf.io/blog/2025/12/11/lima-v2-0-new-features-for-secure-ai-workflows/
> 发布日期：2025-12-11

---

## 核心要点

- Lima v2.0 于 11 月 6 日发布，是该项目第二个大版本，范围从「在笔记本上跑容器」扩展到「安全地跑 AI 工作负载」。
- 引入插件基础设施，分三类：VM driver 插件（新增 hypervisor）、CLI 插件（新增 `limactl` 子命令）、URL scheme 插件（`limactl create SCHEME:SPEC` 支持新协议）。
- 新增 krunkit VM driver，在 macOS 宿主上为 Linux VM 提供 GPU 加速，llama.cpp 可识别 Apple M4 Max 为虚拟化 GPU。
- 提供 6 个 MCP 工具（`glob`、`list_directory`、`read_file`、`run_shell_command`、`search_file_content`、`write_file`），让 VM 外部的 AI agent 通过沙箱访问文件与命令。
- v2.0 的核心安全论点：AI agent 即使被网上的恶意指令（如伪造的包安装提示）欺骗，破坏范围也被限制在 VM 内，或仅限于显式挂载的宿主目录。
- 插件接口在 v2.0 仍属实验性，会在后续版本稳定；同时 v2.0 还带来 `--mount-only`、`--preserve-env`、`--progress` 等实用标志与 UDP 端口转发。

## 导读

Lima 过去四年的定位很清晰：让 Mac 用户用上 containerd 和 nerdctl。v2.0 把这条主线拐了个弯——同一个「本地 Linux VM」的机制，正好是隔离 AI coding agent 的现成沙箱。文章先交代新版本的三块能力（插件、GPU 加速、MCP 工具），再解释为什么「把 agent 关进 VM」是当前最有价值的新用例，并给出两种部署形态（AI 在 Lima 内、AI 在 Lima 外）与一段可直接照做的上手指引。

---

11 月 6 日，Lima 项目团队发布了 [Lima](https://www.cncf.io/projects/lima/) 的[第二个大版本](https://github.com/lima-vm/lima/releases/tag/v2.0.0)。在这个版本中，团队把项目关注点从容器扩展到 AI。

### Lima 是什么

[Lima](https://lima-vm.io/)（Linux Machines）是一个用于启动本地 Linux 虚拟机的命令行工具，最初的主要目标是让用户在笔记本上运行容器。

项目始于 2021 年 5 月，初衷是向 Mac 用户推广 [containerd](https://www.cncf.io/projects/containerd/) 生态，包括 [nerdctl](https://github.com/containerd/nerdctl)（contaiNERD CTL）。项目于 2022 年 9 月以 Sandbox 级别加入 CNCF，并在 2025 年 10 月晋升为 Incubating 级别。随着项目成长，其范围也扩展到支持非容器工作负载和非 macOS 宿主。

延伸阅读：「[Lima 成为 CNCF 孵化项目](https://www.cncf.io/blog/2025/11/11/lima-becomes-a-cncf-incubating-project/)」。

### v2.0 的更新

#### 插件

Lima 现在提供插件基础设施，允许第三方在不修改 Lima 本身的情况下实现新功能：

- [**VM driver 插件**](https://lima-vm.io/docs/dev/drivers/)：用于接入额外的 hypervisor。
- [**CLI 插件**](https://lima-vm.io/docs/config/plugin/cli/)：用于为 `limactl` 命令增加子命令。
- [**URL scheme 插件**](https://github.com/lima-vm/lima/pull/3937)：用于让 `limactl create SCHEME:SPEC` 接受新的 URL scheme。

插件接口目前仍是实验性的，可能会发生变化。这些接口将在后续版本中稳定下来。

> 💡 **译注**：把 hypervisor 做成插件，意味着 Lima 不必自己在 macOS 的 Virtualization.framework、QEMU、krunkit 之间反复取舍，也不必等上游合并——这与 containerd 把运行时做成插件是同一套思路：核心保持小，能力靠生态补齐。但「接口实验性」的代价是插件作者要跟着版本改，v2.0 阶段还不适合把关键生产路径压在上面。

### GPU 加速

Lima 现在支持 [krunkit](https://lima-vm.io/docs/config/vmtype/krunkit/) 的 VM driver，可为运行在 macOS 宿主上的 Linux VM 提供 GPU 加速。

原始发布说明中的截图显示，在 Lima 中运行的 llama.cpp 会把 Apple M4 Max 处理器识别为一块虚拟化 GPU。

### Model Context Protocol

Lima 现在提供 [Model Context Protocol（MCP）工具](https://lima-vm.io/docs/config/ai/outside/mcp/)，通过 VM 沙箱读写与执行本地文件：

- `glob`
- `list_directory`
- `read_file`
- `run_shell_command`
- `search_file_content`
- `write_file`

Lima 的 MCP 工具受 [Google Gemini CLI 内置工具](https://geminicli.com/docs/tools/)启发，可以作为这些内置工具的安全替代品。配置指南见：<https://lima-vm.io/docs/config/ai/outside/mcp/>

### 其他改进

- `limactl start` 命令现在接受 `--progress` 标志，用于显示 provisioning 脚本的执行进度。
- `limactl (create|edit|start)` 命令现在接受 `--mount-only DIR` 标志，只挂载指定的宿主目录。在 Lima v1.x 中，这必须用非常复杂的语法来表达：`--set ".mounts=[{\"location\":\"$(pwd)\", \"writable\":true}]"`。
- `limactl shell` 命令现在接受 `--preserve-env` 标志，用于把宿主的环境变量传递到 guest 中。
- 除 TCP 端口外，UDP 端口现在默认也会被转发。
- 多个宿主用户现在可以同时运行 Lima。配合「[Alcoholless](https://github.com/AkihiroSuda/alcless)」Homebrew，可以把 Lima 放在单独的用户账户下运行以增强安全性。

另见发布说明：<https://github.com/lima-vm/lima/releases/tag/v2.0.0>。

我们感谢所有让这个版本得以发布的贡献者，尤其是 [Ansuman Sahoo](https://github.com/unsuman)，他通过 [Google Summer of Code（GSoC）2025](https://gist.github.com/unsuman/ff31a323ecef2289bf065882726ed7f0) 贡献了 VM driver 插件子系统与 krunkit VM driver。

### 把关注点扩展到 AI 加固

Lima 最初是为向 Mac 用户推广 containerd 而做的，但人们发现它对许多其他用例同样有用。其中最值得关注的新兴用例，是在 VM 内运行 AI coding agent，从而把 agent 与宿主的文件、命令直接访问隔离开。这一设置保证了：即使 AI agent 被从互联网上检索到的恶意指令（例如伪造的包安装提示）欺骗，任何潜在破坏也被限制在 VM 内，或仅限于指定从宿主挂载进来的文件。

用 Lima 运行 AI agent 有两种场景：AI 在 Lima 内，以及 AI 在 Lima 外。

下图对比这两种形态的信任边界：

{{< figure src="/images/posts/cncf/1370-lima-v2-0-new-features-for-secure-ai-workflows/01-two-scenarios.svg"
    caption="AI inside Lima：agent 与工具链都跑在 VM 里，只能看到显式挂载的宿主目录；AI outside Lima：agent 是宿主进程，所有文件与命令操作经 MCP 工具转发进 VM 沙箱执行。" >}}

### AI 在 Lima 内

这是最常见的场景：直接在 Lima 里运行 AI agent。[文档](https://lima-vm.io/docs/config/ai/inside/)给出了多个在 Lima 中加固 AI agent 的示例：

- [Aider](https://lima-vm.io/docs/examples/ai/#:~:text=Aider)
- [Claude Code](https://lima-vm.io/docs/examples/ai/#:~:text=Claude%20Code)
- [Codex](https://lima-vm.io/docs/examples/ai/#:~:text=Codex)
- [Gemini CLI](https://lima-vm.io/docs/examples/ai/#:~:text=Gemini)
- [GitHub Copilot CLI](https://lima-vm.io/docs/examples/ai/#:~:text=GitHub%20Copilot)
- [Visual Studio Code 中的 GitHub Copilot](https://lima-vm.io/docs/examples/vscode/)

也可以使用本地 LLM，借助 [krunkit](https://lima-vm.io/docs/config/vmtype/krunkit/) VM driver 提供的 GPU 加速能力。

### AI 在 Lima 外

这一场景指把 AI agent 作为 Lima 之外的宿主进程运行。Lima 通过提供 [MCP 工具](https://lima-vm.io/docs/config/ai/outside/)来覆盖该场景，由这些工具拦截文件访问与命令执行。

### 上手：AI 在 Lima 内

本节介绍如何在 Lima 内运行 AI agent（Gemini CLI），以避免 AI 直接访问宿主文件与命令。

如果你使用 Homebrew，可以用下面的命令安装 Lima：

```
brew install lima
```

其他安装方式见 <https://lima-vm.io/docs/installation/>。

执行 `limactl start` 即可创建并启动一个 Lima 虚拟机实例。不过，由于默认配置会挂载宿主的整个 home 目录，强烈建议把挂载范围限制在当前目录（`.`），尤其是在运行 AI agent 时：

```
mkdir -p ~/test
cd ~/test
limactl start --mount-only .
```

若要允许写入挂载目录，在挂载配置后追加 `:w` 后缀：

```
limactl start --mount-only .:w
```

例如，你可以运行 Gemini CLI 这类 AI agent。它可以在 Lima 内通过 `lima` 命令安装并执行：

```
lima sudo snap install node --classic
lima sudo npm install -g @google/gemini-cli
lima gemini
```

Gemini CLI 可以在 VM 内任意读写与执行文件，但除已挂载的文件外，它无法访问宿主文件。

要运行其他 AI agent，见 <https://lima-vm.io/docs/examples/ai/>。

---

## 总结

- **安全边界来自「少挂载」而不是「多限制」**：默认配置会挂载整个 home 目录，这条默认值在 AI 场景下等于把宿主全部暴露；`--mount-only .` 才是 agent 场景的正确起点。
- **两种形态选一个就够**：AI 在 Lima 内是「全隔离 + 最省事」，适合 Claude Code、Codex 这类自主性强的 agent；AI 在 Lima 外靠 MCP 工具拦截，适合必须留在宿主 IDE 里的工作流。
- **GPU 加速补上了本地 LLM 的短板**：krunkit driver 让 llama.cpp 在 macOS 上拿到虚拟化 GPU，本地模型不必再为了性能放弃隔离。
- **插件化是长期架构信号**：VM driver / CLI / URL scheme 三类插件说明 Lima 不想做「什么都自己实现」的工具，但接口仍实验性，v2.0 阶段先观察再依赖。
- **小改进的价值常被低估**：`--mount-only`、`--preserve-env`、UDP 转发、多用户并行，都是把 Lima 从「开发者的玩具」变成「可以放进安全基线」的关键细节。
