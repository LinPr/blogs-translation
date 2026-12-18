# 我们为 Grafana Agent 加上了真正的 Windows 支持

> 原文标题：We’ve added first-class Windows support to Grafana Agent
> 原文链接：https://grafana.com/blog/weve-added-first-class-windows-support-to-grafana-agent/
> 发布日期：2021-04-23

---

## 核心要点

- Grafana Agent 0.14.0-rc2 首次把自己变成「合格的 Windows 公民」，改动集中在三件事：能当 Windows Service 跑、内建 windows_exporter、日志写进 Windows Event Log。
- 此前想在 Windows 上当服务运行，必须借助 NSSM 之类的 shim，这类第三方包装器在高度受控的环境里要额外走一轮软件审查，也拉长了排障链路。
- windows_exporter 被内联进 Agent（Grafana 维护了一个可当库调用的 fork），装 Agent 时勾选该 integration 即可，不必再单独装一个采集服务。
- 安装包成为正式的发布产物：自动生成默认配置、把自己注册成 Windows Service、附带卸载钩子，支持静默安装，且重复安装不覆盖已有配置。
- 0.14.0-rc2 是候选版本，官方同时提供了 rc2 与 rc3 的安装器链接，属于尝鲜通道而非稳定版。

## 导读

这篇公告回答的是「Grafana Agent 在 Windows 上到底能不能正经用」。在 0.14.0 之前，答案是「能跑，但不像 Windows 软件」：没有服务托管、没有事件日志、还得自己再搭一个 windows_exporter。这个候选版把这三件事一次补齐，并顺手交付了带静默安装与就地升级的 exe 安装包。读完你会清楚升级到 Windows 原生形态后，一台 Windows 机器上需要装的组件从三个变成一个，以及为什么这件事对受控环境特别重要。

---

[Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/) 团队很高兴地宣布，Grafana Agent [0.14.0-rc2](https://github.com/grafana/agent/releases/tag/v0.14.0-rc.2) 带来了改进后的 Windows 支持。

## 从这里开始

- 在[这里下载](https://github.com/grafana/agent/releases/download/v0.14.0-rc.2/grafana-agent-installer.exe)候选版本
- 在你的 Windows 实例上[安装 Grafana Agent](https://github.com/grafana/agent/releases/download/0.14.0-rc.3/grafana-agent-installer.exe)
- 启用 windows\_exporter
- 访问 Windows 实例上的[本地 metrics 端点](http://localhost:12345/integrations/windows_exporter/metrics)

## 通往 Windows 的路

在此之前，在 Windows 上运行 Grafana Agent——我们这个负责采集 metrics、logs 和 traces 的工具——既不轻松，也不太符合 Windows 的最佳实践。简单说，它不是一个合格的 Windows 公民。在这个新的[候选版本](https://github.com/grafana/agent/releases/tag/v0.14.0-rc.2)里，我们根据 GitHub issue、客户沟通以及自身经验中的反馈做了改进。把这份清单汇总之后，Grafana Agent 团队把最迫切的需求收敛成了几个简单的概念。

## 「做合格的 Windows 公民」意味着什么？

在这个候选版之前，Grafana Agent 只是一个能在 Windows 上运行的 exe，采用起来有几处明显的短板：

- 不支持以 Windows Service 方式运行
- 未与 windows\_exporter 集成
- 未把 Grafana Agent 日志写成 Windows Event Log

### Windows Service 支持

此前要把 Grafana Agent 作为 Windows Service 运行，得借助 [NSSM](https://nssm.cc/) 之类的 shim 软件。这类 shim 会引入额外的外部依赖，而在管控极严的环境里，多引入一个软件就要多走一轮审查。这个依赖同时也让排查问题多出了更多工序和更多路径。

Grafana Agent 现在原生支持以 Windows Service 方式运行。Service 支持意味着 Grafana Agent 会响应启动和停止命令。

### windows\_exporter 集成

一个被长期要求的功能，是把 [windows\_exporter](https://github.com/prometheus-community/windows_exporter) 打包进 Grafana Agent，以减少依赖数量和已安装服务的数量。在安装 Grafana Agent 的过程中，你可以启用 windows\_exporter integration，之后由 windows\_exporter 采集 Windows metrics。Grafana Agent 使用的是 windows\_exporter 的一个 [fork](https://github.com/grafana/windows_exporter)，让它能以库的形式被调用。Grafana 团队目前正在和 Prometheus 社区合作，把这些改动贡献回上游。

> 💡 **译注**：这里的关键词是「作为库调用」。windows_exporter 原本是一个独立进程，通过 `--collectors.enabled` 暴露一个 `/metrics` 端点，让 Prometheus 去抓。把它编译进 Agent，意味着采集发生在同一个进程内：Agent 内部直接调用 collector 拿到指标，再走自己的 remote_write 或 scrape 逻辑送出去。好处是少一个进程、少一个端口、少一份配置漂移；代价是 Agent 必须跟着 windows_exporter 的 collector 变更同步升级——这也是为什么要维护 fork 并推动上游合并，长期靠分叉维护成本太高。

### 安装器与卸载器

Windows 世界的预期是软件带安装程序和卸载程序。这个安装器现在已经是 Grafana Agent 构建的正式发布产物。安装器会创建一份默认配置、把自己注册为 Windows Service，并挂上卸载自身所需的钩子。安装器还支持[静默安装](https://github.com/grafana/windows_exporter)，并且在重复安装时不会覆盖你已有的配置，因此可以原地升级软件。

### 把日志写入事件日志

在 Grafana Labs，日志是我们可观测性主张的核心一环。而当 Grafana Agent 作为 Windows Service 运行时，这些日志此前是丢失的。现在 Grafana Agent 的日志可以被方便地读取，也能复用现有的 Windows 日志工作流。之后这些日志还可以通过 Grafana Agent 的 Loki integration 推送出去。

## 试一试，然后告诉我们反馈

你可以影响 Grafana Agent 未来在 Windows 上的形态。Grafana Agent 团队非常欢迎任何建议或反馈，最好的渠道是 [GitHub Issues](https://github.com/grafana/agent/issues)。目标是把 Grafana Agent 做成 Windows 平台上采集 metrics、logs 和 traces 最好的工具。

---

## 总结

- **核心变化是「融入 Windows 的运维约定」**：服务托管、事件日志、安装器这三样都不涉及采集能力本身，但决定了一个 exe 能不能被企业环境接受。
- **组件数量从三个降到一个**：Agent + 外挂 windows_exporter + NSSM shim 变成单个 Agent（内含 exporter、自带服务注册），受控环境的软件审查面和排障路径同时收窄。
- **安装器的「不覆盖配置」是有意的设计**：它让就地升级成为可能，否则每次升级都要重新拼一遍配置，这在批量运维里几乎不可接受。
- **注意版本状态**：文中给出的是 0.14.0-rc2 候选版，且下载链接里还混着 rc3 的安装器，生产环境应当等 GA 并核对 tag。
- 一句话：这次发布把 Grafana Agent 从「能在 Windows 跑」推进到了「按 Windows 的规矩运行」。
