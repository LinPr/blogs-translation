# 用 Grafana Cloud 的 Linux 集成轻松监控你的 Rocky Linux 服务器

> 原文标题：Easily monitor your Rocky Linux server using the Linux integration for Grafana Cloud
> 原文链接：https://grafana.com/blog/easily-monitor-your-rocky-linux-server-using-the-linux-integration-for-grafana-cloud/
> 发布日期：2024-02-23

---


## 核心要点

- 1. 使用 Linux 集成需要一个 Grafana Cloud 账号
- 4. 按 UI 中的指引配置 Grafana Agent 采集日志与指标
- %3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)
- CIQ 的支持意味着 Rocky Linux 成为资深 IT 专业人士与技术爱好者共同的首选之一，为生产环境提供稳健、可靠的平台
- Rocky Linux 是一个社区驱动的开源操作系统，由 CIQ（主要赞助方与支持提供方）提供后盾

## 导读

[Rocky Linux](https://rockylinux.org/) 是一个社区驱动的开源操作系统，由 CIQ（主要赞助方与支持提供方）提供后盾。对那些在寻找 Red Hat Enterprise Linux（RHEL）下游二进制兼容方案的人来说，这是一个强有力的替代选择。（全文分 4 个小节展开。）

---

CIQ 支持 Rocky Linux，是对 CentOS 项目变化的回应 —— CentOS 不再作为 RHEL 的稳定下游克隆继续维护。Gregory Kurtzer 创建 Rocky Linux 来填补社区中的这一空白，维持稳定性与长期支持。CIQ 的支持意味着 Rocky Linux 成为资深 IT 专业人士与技术爱好者共同的首选之一，为生产环境提供稳健、可靠的平台。

本文中，我们将带你了解如何用 Grafana Cloud 中的 [Linux 集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-linux-node/?pg=blog&plcmt=body-txt)监控 Rocky Linux。

## 如何配置 Rocky Linux 与 Grafana Cloud 的集成

Grafana Cloud 有一个 Linux 集成，可以运行在大多数 Linux 发行版上，包括 Rocky Linux。该 Linux 集成使用嵌入在 Grafana Agent 内的 [node\_exporter](https://grafana.com/docs/agent/latest/static/configuration/integrations/node-exporter-config/?pg=blog&plcmt=body-txt)，因此使用与配置更简单。该集成还支持使用 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt) 监控日志。

Grafana Cloud 的 Linux 集成支持 Rocky Linux 所有已发布的[版本](https://wiki.rockylinux.org/rocky/version/#current-supported-releases)。你可以按以下简单步骤开始用 Grafana Cloud 监控 Rocky Linux 服务器：

1. 使用 Linux 集成需要一个 Grafana Cloud 账号。如果你还没有，可以今天就[注册一个永久免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
2. 在 Grafana Cloud 上的 Grafana 实例中，用左侧导航进入 Connections Console（**Home** > **Connections** > **Add new connection**）。
3. 安装 **Linux Infrastructure Integration** 并点击 **Run Grafana Agent**，然后为 Rocky Linux 选择「RedHat-based」作为操作系统，并选择对应的架构。
4. 按 UI 中的指引配置 Grafana Agent 采集日志与指标。更多信息请参考我们[关于如何安装与管理集成的文档](https://grafana.com/docs/grafana-cloud/integrations/install-and-manage-integrations/?pg=blog&plcmt=body-txt)。关于为该集成配置 Grafana Agent 的细节，请参考 [Linux Server 集成文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-linux-node/?pg=blog&plcmt=body-txt)。

## 开始监控你的 Rocky Linux 实例

### Rocky Linux 仪表盘

集成安装完成后，你会看到七个不同的 Linux 预置仪表盘，以及一组与 Linux 相关的告警被自动安装到你的 Grafana Cloud 账号中。

### Node overview

这个仪表盘提供单台服务器的全面概览。它给出各类资源（即 CPU、内存、磁盘与网络）的高层概览。

%3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)

### Node logs

Rocky Linux 集成还会借助[嵌入在 Grafana Agent 中的 Promtail](https://grafana.com/docs/loki/latest/send-data/promtail/?pg=blog&plcmt=body-txt)采集 Linux 日志。日志仪表盘可用于监控日志以及调试问题。

%3Aquality(90)%2F&w=3840&q=75)

### Node fleet overview 仪表盘

在有多个服务器运行的环境中，这个仪表盘对一眼掌握所有实例的状态非常有用。你也可以点击某个实例，打开该服务器对应的 node overview 仪表盘。

%3Aquality(90)%2F&w=3840&q=75)

### 其他 node 仪表盘

Linux Server 集成会在你的 Grafana Cloud 实例中安装以下仪表盘，帮助监控系统。

- Linux node / CPU and system
- Linux node / filesystem and disks
- Linux node / fleet overview
- Linux node / logs
- Linux node / memory
- Linux node / network
- Linux node / overview

所有这些仪表盘都可以通过仪表盘右上角的 **Other Node Dashboards** 快捷链接轻松访问。

### Rocky Linux 告警

该集成包含多种实用告警。

这里举一个例子说明它们的用处：我们预置了告警，在资源使用率过高或节点资源被完全占用时通知你。例如 NodeSystemSaturation 告警旨在当系统有耗尽可用资源的风险时向你发出警示，让你能相应采取行动。

关于这些以及其他预配置告警的更多细节，可在集成[文档](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-linux-node/?pg=blog&plcmt=body-txt#alerts)中找到。所有告警阈值都是默认示例，可以按你环境的需要进行配置。

## Rocky Linux 企业级支持

Rocky Linux 的创始赞助方 CIQ 提供企业级支持、安全、补丁与自动化工具，以简化你的环境。想了解更多，请访问 [www.ciq.com](https://ciq.com/products/rocky-linux/) 或[在此](https://ciq.com/company/contact-us/)索取更多信息！

## 今天就借助 Grafana Cloud 开始监控 Rocky Linux

这些仪表盘与告警能帮你轻松把 Rocky Linux 监控跑起来。试一试，然后告诉我们你的想法！你可以在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations channel 找到我们。

如果你还想监控其他环境，请浏览我们的[解决方案页面](https://grafana.com/solutions/?pg=blog&plcmt=body-txt)，查看我们能用 Grafana Cloud 帮你可视化和监控的其他工具与平台。在 Grafana Labs，我们秉持「大帐篷」理念，尽可能在众多数据源与环境上提供一致的体验，并持续扩展解决方案以满足社区需求。

下图展示这条接入链路，以及「集成」到底替你装了什么：

```
 ┌──────────────────────────────────────────┐
 │ Rocky Linux 服务器                        │
 │   systemd / journald / /proc / /sys      │
 └────────────────┬─────────────────────────┘
                  │ 安装
                  ▼
 ┌──────────────────────────────────────────┐
 │ Grafana Agent（单进程，嵌入两个组件）      │
 │   ├── node_exporter  → 指标               │
 │   └── Promtail       → 日志               │
 └────────────────┬─────────────────────────┘
                  │ remote_write / push
                  ▼
 ┌──────────────────────────────────────────┐
 │ Grafana Cloud                            │
 │   Metrics（Mimir）  Logs（Loki）          │
 │        │                 │               │
 │        └────────┬────────┘               │
 │                 ▼                        │
 │  自动安装：7 个仪表盘 + 一组告警规则        │
 │   · node overview / node logs            │
 │   · fleet overview（多机总览）             │
 │   · CPU、filesystem、memory、network…     │
 └──────────────────────────────────────────┘
```

「安装集成」这件事的实际含义是：装上 agent、配好采集、再把仪表盘与告警规则灌进你的 Grafana 实例 —— 三步都在 UI 里点完。

> 💡 **译注**：`node_exporter` 是 Prometheus 生态中采集主机指标的标准 exporter，暴露的是 `/metrics` 端点；Grafana Agent 把它「嵌入」进来，意味着你不用单独跑一个 exporter 进程、也不用在 Prometheus 里额外配 scrape target，agent 内部直接采集并 remote_write 到 Grafana Cloud。同理 Promtail 被嵌入负责日志。另一个容易忽略的点是文中的部署形态差异：本指南用 Grafana Agent（较老的一体化 agent），而 Grafana 后续主推的替代品是 Grafana Alloy —— 两者的集成清单基本相同，但配置文件格式不同（Alloy 用 River 配置语言）。

*Grafana Cloud 是上手指标、日志、链路与仪表盘最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 1. 使用 Linux 集成需要一个 Grafana Cloud 账号
- 4. 按 UI 中的指引配置 Grafana Agent 采集日志与指标
- %3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)

**行文脉络**

- 如何配置 Rocky Linux 与 Grafana Cloud 的集成
- 开始监控你的 Rocky Linux 实例
- Rocky Linux 企业级支持
- 今天就借助 Grafana Cloud 开始监控 Rocky Linux

*（本段由正文结构与核心要点自动整理。）*
