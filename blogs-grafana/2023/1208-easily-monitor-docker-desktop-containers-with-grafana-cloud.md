# 用 Grafana Cloud 轻松监控 Docker Desktop 容器

> 原文标题：Easily monitor Docker Desktop containers with Grafana Cloud
> 原文链接：https://grafana.com/blog/easily-monitor-docker-desktop-containers-with-grafana-cloud/
> 发布日期：2023-06-08

---


## 核心要点

- 1800 万——这是全球使用 Docker 这一流行容器化工具的开发者数量
- 1. 登录你的 Grafana Cloud 账号，使用 Docker Desktop 集成需要它
- 3. 安装 Docker Desktop 集成
- 面向这些用户，我们很高兴地宣布 Grafana Cloud 推出了首个、也是唯一一个面向 Docker Desktop 的监控方案
- 它顶部还提供了跳转到日志仪表盘的快捷入口，方便你把日志与指标关联起来排障

## 导读

1800 万——这是全球使用 Docker 这一流行容器化工具的开发者数量。[Docker Desktop](https://www.docker.com/products/docker-desktop/) 是一款适用于 Mac、Windows 与 Linux 的软件应用，是 Docker 生态中使用最广泛的工具之一，尤其受那些希望在本机容器里构建、测试与部署应用的开发者欢迎。（全文分 4 个小节展开。）

---

面向这些用户，我们很高兴地宣布 Grafana Cloud 推出了**首个、也是唯一一个面向 Docker Desktop 的监控方案**。Grafana Cloud 的[全新 Docker Desktop 方案](https://grafana.com/solutions/docker-desktop/monitor/?pg=blog&plcmt=body-txt)让开发者与用户可以监控运行在 Docker Desktop 内部的容器的指标与日志。用户还可以利用 Docker Desktop 的 Grafana Cloud 扩展内嵌的 Grafana Agent，抓取任何 Prometheus 支持的目标，或启用并使用其他多个 [Grafana Cloud 集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/?pg=blog&plcmt=body-txt)。

你可以在 Docker Desktop 扩展市场中安装 [Grafana Cloud 扩展](https://hub.docker.com/extensions/grafana/docker-desktop-extension/)，轻松开始监控你的 Docker Desktop 实例。下面我们走一遍如何配置 Grafana Cloud 账号并开始监控 Docker Desktop 实例。

> 💡 **译注**：这里的关键架构选择是**内嵌 Agent**。Docker Desktop 扩展本质上是一个运行在 Docker Desktop 内部的容器，Grafana Labs 把 Grafana Agent 直接打进了这个扩展容器里，于是扩展既是「配置 UI」又是「采集器」——你在扩展界面里填配置，Agent 就近在 Docker 网络里抓 cadvisor 暴露的容器指标和容器日志，再推送到 Grafana Cloud。这也解释了后文那个 `docker network connect bridge` 命令的必要性：Agent 容器默认不在 `bridge` 网络上，若不接入，它根本看不见其他容器。

下图示意扩展内部结构与数据流向：

```
   Docker Desktop（macOS / Windows / Linux）
   ┌──────────────────────────────────────────────────────────────┐
   │  Grafana Cloud 扩展容器                                      │
   │  ┌────────────────────────┐   ┌───────────────────────────┐ │
   │  │ 配置 UI                │   │ 内嵌 Grafana Agent        │ │
   │  │ · 连接 Grafana Cloud   │──▶│ · cadvisor receiver       │ │
   │  │ · 粘贴 integration     │   │ · logs 采集（docker）     │ │
   │  │   snippet + Save       │   │ · 任意 Prometheus 目标    │ │
   │  └────────────────────────┘   └────────────┬──────────────┘ │
   │                                            │                │
   │  ┌──────────────┐  ┌──────────────┐        │                │
   │  │ 你的业务容器 │  │ MySQL 等容器 │◀───────┘ 需先接入        │
   │  │ (cadvisor)   │  │ (exporter)   │   bridge 网络            │
   │  └──────────────┘  └──────────────┘                         │
   └────────────────────────────────────┬─────────────────────────┘
                                        │ remote_write / push logs
                                        ▼
   ┌──────────────────────────────────────────────────────────────┐
   │ Grafana Cloud                                                │
   │  · Docker Overview  · Docker Logs  · Node Exporter / Nodes   │
   │  （+ 启用 MySQL 集成后自动安装的 MySQL 仪表盘）              │
   └──────────────────────────────────────────────────────────────┘
```

「扩展即采集器」这个设计把「装一个 agent 到宿主机」的门槛降到了零——装扩展就等于装好了 Agent。

## 如何为 Grafana Cloud 配置 Docker Desktop

Docker Desktop 集成使用开源 [cadvisor](https://github.com/google/cadvisor) exporter 为 Docker 引擎生成的指标。我们已把 cadvisor exporter 内嵌进 [Grafana Agent](https://grafana.com/docs/grafana-cloud/data-configuration/agent/?pg=blog&plcmt=body-txt)，这样你就能更轻松地在自己的环境中运行它，用单个 agent 与单份配置同时采集服务器的指标与日志。

[Docker Desktop 的 Grafana Cloud 扩展](https://hub.docker.com/extensions/grafana/docker-desktop-extension)内嵌了一个 Grafana Agent 实例，以及一个 UI，让你可以轻松配置并连接到 Grafana Cloud，开始发送指标与日志。

> *请注意：要安装 Grafana Cloud 扩展，需安装 Docker Desktop 4.8 或更高版本，并在设置中启用 extensions 功能。更多信息请参阅 [Docker Desktop 扩展文档](https://docs.docker.com/desktop/extensions/)。*

按照以下简单步骤，即可用 Grafana Cloud 开始监控你的 Docker Desktop 部署：

1. 登录你的 Grafana Cloud 账号，使用 Docker Desktop 集成需要它。（如果你没有 Grafana Cloud 账号，可以[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。）
2. 在 Grafana Cloud 上的 Grafana 实例中，使用左侧导航栏找到 **Connections Console**（Home > Connections > Connect data）。
3. 安装 **Docker Desktop 集成**。按步骤在 Docker Desktop 中安装 Grafana Cloud 扩展，并开始从中采集日志与指标。更多信息请参考[如何安装与管理集成](https://grafana.com/docs/grafana-cloud/integrations/install-and-manage-integrations/?pg=blog&plcmt=body-txt)文档。关于为本集成配置扩展的细节，请参考 [Docker Desktop 集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-docker-desktop/?pg=blog&plcmt=body-txt)文档。

## 开始监控你的 Docker Desktop 实例

集成安装完成后，Docker Desktop 扩展就会开始向 Grafana Cloud 发送指标与日志。

你会在 Grafana Cloud 中看到为 Docker Desktop 安装的三张预置仪表盘。

### Docker Overview 仪表盘

这张 Grafana 仪表盘基于 cadvisor Prometheus exporter 暴露的指标，给出 Docker Desktop 实例的总体概览。

监控的关键指标包括：

- 容器数 / 镜像数
- CPU 指标
- 内存指标
- 网络指标

它顶部还提供了跳转到日志仪表盘的快捷入口，方便你把日志与指标关联起来排障。

### Docker Logs 仪表盘

这张 Grafana 仪表盘提供与 Docker Desktop 引擎上运行中的容器日志相关的日志与指标。

日志与指标可以通过仪表盘顶部的模板变量下拉框，按 Docker Desktop 实例以及容器进行过滤。

### Docker Desktop Node Exporter / Nodes 仪表盘

这张 Grafana 仪表盘提供承载 Docker Desktop 所用 Docker 引擎的那台 Linux 虚拟机的指标。

监控的关键指标包括：

- CPU 指标
- 内存指标
- 网络指标
- 存储指标

## 如何用 Grafana Cloud 监控 Docker Desktop 容器中的 MySQL

由于 Grafana Agent 已内嵌在 Docker Desktop 的 Grafana Cloud 扩展中，它可以很容易地被配置去监控运行在 Docker Desktop 上、且受 Grafana Agent 支持的其他系统。

举例来说，你可以用 [Grafana Cloud 的 MySQL 集成](https://grafana.com/solutions/mysql/monitor/?pg=blog&plcmt=body-txt)配合 Docker Desktop 扩展，监控容器里跑的 [MySQL](https://hub.docker.com/_/mysql)。

在 Grafana Cloud 上安装 MySQL 集成：导航到 **Connections Console**（Home > Connections > Connect data），点击 **MySQL** 磁贴。

要开始从 MySQL 服务器采集指标，把对应的 agent 配置片段复制到 Docker Desktop 扩展的 agent 配置中。点击 Docker Desktop 扩展里的 **Configuration**，在 **integrations** 键下加入下面的片段。然后点击 **Save configuration**。

```yaml
mysqld_exporter:
    enabled: true
    instance: mysql-01
    data_source_name: 'root:my-secret-pw@(localhost:3306)/'
    relabel_configs:
      - source_labels: [__address__]
        target_label: job
        replacement: 'integrations/mysql'
```

在默认设置下，Grafana Agent 容器并未连接到 Docker Desktop 的默认 `bridge` 网络。要让 agent 连上这个网络，请运行以下命令：

```bash
docker network connect bridge grafana-docker-desktop-extension-agent
```

这样 agent 就能连接并从运行在其他容器中的应用抓取指标。

现在你就能在 MySQL 集成（Grafana Cloud）安装时附带的仪表盘上看到 MySQL 指标了。

上面的示例只演示了如何为 MySQL 实例启用指标采集。但用这个方法，你同样可以借助扩展内的 Grafana Agent，配置日志采集以及任何其他 [Grafana Cloud 集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/?pg=blog&plcmt=body-txt)。

## 进一步了解 Docker Desktop 与 Grafana Cloud

Docker Desktop 集成中提供的预置 Grafana 仪表盘与告警，能帮你轻松把监控跑起来。

试试我们的 Docker Desktop 集成，并告诉我们你的想法！你可以在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道联系我们。

*Grafana Cloud 是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 1800 万——这是全球使用 Docker 这一流行容器化工具的开发者数量
- 1. 登录你的 Grafana Cloud 账号，使用 Docker Desktop 集成需要它
- 3. 安装 Docker Desktop 集成

**行文脉络**

- 如何为 Grafana Cloud 配置 Docker Desktop
- 开始监控你的 Docker Desktop 实例
- 如何用 Grafana Cloud 监控 Docker Desktop 容器中的 MySQL
- 进一步了解 Docker Desktop 与 Grafana Cloud

*（本段由正文结构与核心要点自动整理。）*
