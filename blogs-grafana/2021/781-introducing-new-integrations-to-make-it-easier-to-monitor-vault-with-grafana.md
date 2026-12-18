# 新集成上线：用 Grafana 监控 Vault 变得更容易了

> 原文标题：Introducing new integrations to make it easier to monitor Vault with Grafana
> 原文链接：https://grafana.com/blog/introducing-new-integrations-to-make-it-easier-to-monitor-vault-with-grafana/
> 发布日期：2021-11-03

---

## 核心要点

- HCP Vault Cloud 新增把 metrics 与 audit logs 直接流式推送到 Grafana Cloud 的原生集成，配置方式是在 Vault 控制台里选 provider 并粘贴端点、用户名、密码三步。
- 在此之前，接 Vault 到 Grafana Cloud 基本是手工活：自己搭采集、自己转发，host 级指标拿不到，还要在上百个 Vault 指标里自己挑有用的。
- 新的 metrics 集成自带一份示例仪表盘，选型原则是「最佳实践 + 用户可行动」，而不是把 Vault 暴露的所有指标堆上去。
- 自建 Vault OSS 有第二条路径：Grafana Cloud 的 Vault 集成打包了 Grafana Agent、定制仪表盘与合理的默认告警规则，只要求你打开 Vault 的 Prometheus telemetry 端点。
- 第三条路径面向已有 Prometheus 的用户：Vault 自带丰富的 telemetry 指标，HashiCorp 教育团队提供了在 Grafana + Prometheus 中可视化与告警的教程。
- Grafana Cloud 的免费档包含 10k Prometheus metrics、50GB Loki logs、50GB Tempo traces 和 3 个用户。

## 导读

Vault 是那种「你不敢不监控、但监控起来又很烦」的组件：指标多、语义绕、部署形态还分托管云和自建。这篇文章针对的正是这层麻烦——HashiCorp 在 HCP Vault Cloud 侧做了原生推送，Grafana Labs 在自建侧做了打包好 Agent、仪表盘与告警的集成，两条路都把「从装完到看见图」的步骤压到了个位数。文中给出的是可照做的控制台操作步骤，读完可以直接照着点。

---

HashiCorp Vault 是一款越来越流行的多云安全工具，它让用户能够认证并访问不同的云、系统和端点，并集中地存储、访问和部署密钥。在 Grafana Labs，我们一直在寻找各种方式，让社区能轻松开始监控系统中的重要部分。所以我们很高兴分享一些新的集成，帮助用户把 Grafana + Vault 用出最大价值。

下图是这次新增的两条主路径：

![Vault Cloud 把 metrics 与审计日志直接推到 Grafana Cloud：metrics 走 Prometheus remote write 端点，审计日志走 Loki 端点，一处配置两个凭证即可。](/images/posts/grafana/781-introducing-new-integrations-to-make-it-easier-to-monitor-vault-with-grafana/01-vault-cloud-stream.svg)

## 从 Vault Cloud 把指标与日志流式送到 Grafana Cloud

有了这个[新集成](https://www.hashicorp.com/blog/hcp-vault-adds-3-new-observability-integrations)，把 Vault Cloud 的指标和日志送进 Grafana Cloud（我们全托管的可观测性平台）比以往任何时候都容易，你可以原生地监控 Vault Cloud。

在此之前，这个过程基本靠手工：用户需要自己搭建指标与日志采集，再自行把数据转发到 Grafana Cloud。host 级指标拿不到，而且你还得从数量众多的 Vault 指标里判断哪些最有用。

现在，开箱即用的指标与审计日志流式传输直达 Grafana Cloud。该集成包含一份示例指标仪表盘，重点是「最佳实践」与「用户可行动的指标」。

### 如何开始

为了把数据从 Vault Cloud 流式送到 Grafana Cloud，你首先需要创建一个 Grafana Cloud 账号。然后你就可以把需要的信息复制粘贴到 Vault Cloud 的流式配置里。

#### 在 Grafana Cloud 一侧

1. 如果还没有账号，先[注册 Grafana Cloud](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。
2. 点击主站右上角菜单里的 **My Account** 或 **Login**，进入 Cloud Portal。
3. 在 Cloud Portal 中，于左侧菜单 **Grafana Cloud** 分区下选择你的 stack 名称。

1. 如果你配置的是指标流式传输，点击 **Prometheus** 卡片上的 **Details** 按钮；如果你配置的是日志流式传输，则点击 **Loki** 卡片下的 **Details** 按钮。

1. 对于指标，从 Prometheus 详情页复制以下信息到 Vault Cloud 的流式配置：

   - 复制 **Remote Write Endpoint** URL，作为 Vault Cloud 的端点。
   - 复制 **Username / Instance ID**，作为 Vault Cloud 的用户名。
   - 生成并复制 **Password / API Key**，作为 Vault Cloud 的密码。
2. 对于日志，从 Loki 详情页复制以下信息到 Vault Cloud 的流式配置：

   - 复制 **URL**，作为 Vault Cloud 的端点。
   - 复制 **User**，作为 Vault Cloud 的用户名。
   - 生成并复制 **Password**，作为 Vault Cloud 的密码。

#### 在 Vault Cloud 一侧配置指标

1. 在 HCP Portal 中进入 Vault 集群的 **Overview**，选择 **Metrics** 视图。

1. 如果你此前没有配置过指标流式传输，点击 **Enable streaming**；否则直接跳到第 3 步。
2. 在 **Stream Vault metrics** 视图中，把 **Grafana Cloud** 选为 provider。
3. 在 **Grafana Cloud Configuration** 下填入你的 **Endpoint** URL、**Grafana Cloud username** 和 **password**。

1. 点击 **Save**。
2. HashiCorp 做了一份[示例 HCP Vault Grafana 仪表盘模板](https://grafana.com/grafana/dashboards/15124?pg=introducing-new-integrations-to-make-it-easier-to-monitor-vault-with-grafana&plcmt=in-text)用于指标可视化。如果你更想直接用这份示例模板，按 Grafana Labs 的[添加仪表盘模板的说明](https://grafana.com/docs/grafana-cloud/fundamentals/find-and-use-dashboards/?pg=introducing-new-integrations-to-make-it-easier-to-monitor-vault-with-grafana&plcmt=in-text)把它导入你的 Grafana Cloud 环境。

#### 在 Vault Cloud 一侧配置日志

1. 在 HCP Vault 集群的 **Overview** 中，选择 **Audit Logs** 视图。

1. 点击 **Enable streaming**。
2. 在 **Enable audit logs streaming** 视图中，把 **Grafana Cloud** 选为 provider。
3. 在 **Grafana Cloud Configuration** 下填入你的 **Endpoint** URL、**Grafana Cloud username** 和 **password**。

1. 点击 **Save**。
2. 日志查询与可视化的操作说明见 Grafana Cloud Logs 文档。

> 💡 **译注**：为什么 metrics 和 logs 要走两个不同的端点？因为它们在 Grafana Cloud 里落到两套完全不同的后端：指标进入 Prometheus（remote write 协议，带 tenant 的 username + API key 鉴权），日志进入 Loki（push 协议，endpoint 形如 `/loki/api/v1/push`）。两套系统的时间序列模型、索引方式和保留策略都不同。所以配置时不要图省事把 Prometheus 的端点填到日志那一栏——协议对不上，数据会直接被拒。同理，审计日志是「事件流」而非「数值序列」，只有落在 Loki 里才能按用户、路径、操作做全文检索。

## 面向 Vault OSS 的 Grafana Cloud 集成

对于使用自管理开源 Vault 的用户，Grafana Labs 团队推出了一个新的 Grafana Cloud 集成，它打包了 Grafana Agent、量身定制的 Grafana 仪表盘以及合理的默认告警规则，让你能在几分钟内拉起一套预配置好的、基于 Prometheus 与 Grafana 的可观测性栈。

[Grafana Cloud 上的 Vault 集成在这里](https://jacobplicque.grafana.net/a/grafana-easystart-app/?page=integrations-management)。它只要求你更新自己的 Prometheus 配置，具体做法[在此](https://www.vaultproject.io/docs/configuration/telemetry#prometheus)有文档说明。Vault 的活动部件很多，所以我们想提供一条尽可能顺滑的路径，让你从安装直接走到指标与仪表盘。

下图对比了三种部署形态各自该走哪条路径：

![Vault 的三种监控入口：托管 Vault Cloud 走原生流式集成，自建 Vault 走打包 Agent 的集成，已有 Prometheus 的用户直接抓 telemetry 端点。](/images/posts/grafana/781-introducing-new-integrations-to-make-it-easier-to-monitor-vault-with-grafana/02-three-paths.svg)

Grafana Cloud 是开始做可观测性最简单的途径，而且有一个真有用的免费档：包含 10k Prometheus 指标、50GB Loki 日志、50GB Tempo traces 和 3 个用户。[现在就可以免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

## 用 Prometheus 与 Grafana 监控自管理 Vault 的遥测

对于运维自管理 Vault 的人来说，一个 Vault 集群的运维与使用洞察极为宝贵：它既能帮助理解性能、业务负载和使用场景，也有助于主动的事件响应。这些信息能让运维团队提前看到生产环境中潜在的性能影响或紧急安全问题。Vault 提供了丰富的运维[遥测指标](https://www.vaultproject.io/docs/internals/telemetry)，而 Vault 教育团队新做了一份[设置 Vault 遥测的教程](https://learn.hashicorp.com/tutorials/vault/monitor-telemetry-grafana-prometheus)，用于 Grafana 可视化与 [Prometheus 监控](https://grafana.com/oss/prometheus/?pg=introducing-new-integrations-to-make-it-easier-to-monitor-vault-with-grafana&plcmt=in-text)。

---

## 总结

- 三条路径对应三种部署形态，选错会导致大量无谓的手工活：云上托管走原生流式集成，自建走打包集成，已有 Prometheus 则只抓 telemetry 端点。
- 原生集成的真正价值不是「能接上」，而是省掉了两件苦差事：host 级指标不用自己补采集，指标选择不用自己从上百个里猜。
- 示例仪表盘的设计取向是「可行动」——只放会驱动动作的指标，这也是评估任何开箱即用仪表盘时该问的第一个问题。
- 配置时最容易踩的坑是把 Prometheus 与 Loki 的端点、凭证混用；两者协议不同，必须各配各的。
- 如果只是想把 Vault 接上先看起来，免费档的 10k 指标 / 50GB 日志额度对单个中等规模集群通常够用。
