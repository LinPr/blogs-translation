# Grafana Cloud 更新后的 Docker 集成现已支持日志与指标

> 原文标题：The updated Docker integration in Grafana Cloud now supports logs and metrics
> 原文链接：https://grafana.com/blog/the-updated-docker-integration-in-grafana-cloud-now-supports-logs-and-metrics/
> 发布日期：2022-08-11

---

## 核心要点

- Docker 集成全面升级，面向所有 Grafana Cloud 用户开放，包括永久免费层，不再只限于付费套餐。
- 升级后同时覆盖日志与指标两条信号，数据统一由 Grafana Agent 采集。
- 随集成附带两块预置 dashboard（Docker overview 与 Docker logs），开箱即用，也可按环境自行修改。
- 指标来自 Grafana Agent 内嵌的 cAdvisor，用来暴露容器资源利用率。
- 日志走基于 Promtail 的 docker service discovery，自动发现容器并读取其日志文件。
- 两块 dashboard 右上角有互跳捷径，跳转时筛选条件自动带过去，便于用日志加指标联合排障。

## 导读

这篇是产品更新公告，值得留意的其实是它把「采集路径」讲清楚了：同一个集成里，指标走 Agent 内嵌的 cAdvisor，日志走基于 Promtail 的 docker service discovery，两条路径各管一件事，但对外的入口是同一个集成模板。配置只有三步——有账号、装集成、按提示部署 Agent。对已经用 Grafana Cloud 的团队来说，这意味着不用自建 cAdvisor 加 Promtail 再拼 dashboard，配额内直接能用；对还没用的人，这块也解释了为什么「装个 Agent」就能同时拿到日志和指标。

---

有超过 1700 万开发者用 [Docker](https://www.docker.com/) 把应用与基础设施解耦，以便更快、更高效地构建、交付和运行软件。然而随着容器化应用日益普及，观测和监控横跨多个容器运行的应用，正变得越来越复杂和困难。

正因如此，我们很高兴地推出全新升级的 [Docker 集成](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-docker/?pg=blog&plcmt=body-txt)，现在所有 [Grafana Cloud](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 用户都可以使用，包括我们[慷慨的永久免费层](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)用户。升级后的 Docker 集成打包了预置 dashboard，用来监控你的 Docker 日志与指标，这些数据由 [Grafana Agent](https://grafana.com/docs/grafana-cloud/data-configuration/agent/?pg=blog&plcmt=body-txt) 采集。dashboard 已经预配置好，可以立刻投入使用，同时也可以编辑修改，以适配不同环境。

下面我们一起走一遍，看看如何轻松开好 Grafana Cloud 账号并开始监控你的 Docker 实例。

下图是这套集成的采集路径：一个 Agent 分出两条支路，指标走 cAdvisor、日志走 docker service discovery，最后汇到同一套 dashboard。

![Docker 集成的两条采集路径：Grafana Agent 内嵌的 cAdvisor 暴露容器资源指标，基于 Promtail 的 docker service discovery 自动发现容器并抓取日志，两者写入 Grafana Cloud 后由预置 dashboard 呈现。](/images/posts/grafana/986-the-updated-docker-integration-in-grafana-cloud-now-supports-logs-and-metrics/01-collect-path.svg)

## 如何在 Grafana Cloud 中配置 Docker 集成

在 Grafana Cloud 中配置 Docker 集成只需三步：

1. 使用 Docker 集成需要一个 Grafana Cloud 账号。如果你还没有，可以[今天就注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。
2. 在你的 Grafana 实例中点击 **Integrations and Connections**（闪电图标），然后点击 **Docker** 磁贴来安装该集成。
3. 按照步骤设置并安装 Grafana Agent，开始向你的 Grafana Cloud 实例发送指标与日志。

## 开始监控 Docker 容器

Docker 集成安装完成后，你会看到两块预置 dashboard，分别用于监控 Docker 的指标与日志。

### Docker overview dashboard

Docker overview dashboard 提供关于你 Docker 实例的总体统计。该集成利用 Grafana Agent 中[内嵌的 cAdvisor](https://grafana.com/docs/agent/latest/configuration/integrations/cadvisor-config/?pg=blog&plcmt=body-txt) 来暴露容器利用率指标。

通过下拉菜单，你可以按以下维度筛选 Docker 指标：

- Job（通常是 integrations/docker）
- Instance（docker 宿主机的主机名）
- Container（单个容器的名称）

或者，你也可以在 template variable 的下拉菜单中选择全部选项，查看聚合后的统计。

### Docker logs dashboard

在 Grafana Cloud 的 Docker 集成中，日志是借助 Grafana Agent 基于 Promtail 的 [docker service discovery 能力](https://grafana.com/docs/loki/latest/clients/promtail/configuration/?pg=the-updated-docker-integration-in-grafana-cloud-now-supports-logs-and-metrics&plcmt=in-text#docker_sd_config)采集的。

预置的 Docker logs dashboard 会给出 Docker 日志文件的详细视图与相关指标信息，包括错误、警告和日志文件大小的总体概览。在这个 dashboard 里，你还可以在独立的 panel 中下钻查看错误、警告和完整日志文件。

利用两块 dashboard 右上角的快捷键，你可以轻松在两者之间跳转，所有筛选条件会自动带上，因此用日志加指标联合排查容器问题会方便很多。

## 进一步了解 Grafana Cloud Docker 集成

Grafana Cloud Docker 集成提供了一条便捷路径，让你开始监控自己的 Docker 实例。想了解更多信息，请查阅 [Docker 集成文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-docker/?pg=blog&plcmt=body-txt)。

不妨试试我们的 Docker 集成，并告诉我们你的想法！你可以在 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 #Integrations 频道联系团队。

*Grafana Cloud 是上手指标、日志、trace 与 dashboard 最省事的方式。我们提供慷慨的永久免费层，以及适配各种使用场景的套餐。[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：为什么一个「集成」要同时挂 cAdvisor 和 Promtail 两个组件？因为 Docker 的容器指标和容器日志在采集机制上根本不是一回事。指标来自 cgroup 与 Docker API 的周期性采样，适合由 cAdvisor 这类 exporter 拉取；日志则是宿主机上 `/var/lib/docker/containers/*/*.log` 这类文件，必须靠 service discovery 找出「现在有哪些容器、日志文件在哪」再逐行抓取。Grafana Agent 的价值在于把这两套机制收进同一个进程、同一份配置、同一套 remote_write / Loki 写入凭证里——对使用者而言是「装一个 Agent、开一个集成」，对运维而言才能只维护一份采集侧配置。

---

## 总结

- **一个 Agent，两条采集路径**：指标走 cAdvisor（cgroup 与 Docker API 采样），日志走 docker service discovery（发现容器 + 抓日志文件）。理解这个分工，才看得懂为什么同一个集成里有两组配置。
- **配置成本被压到三步**：有账号、在 Integrations and Connections 里装 Docker 集成、按提示部署 Agent。没有自建 Promtail 配置、没有手写 scrape 配置。
- **免费层也能用**：这条限制的解除比功能本身更实际——小规模环境不必为了看一眼容器指标先买套餐。
- **两块 dashboard 是配套设计**：右上角互跳会带上筛选条件，本质上是让「从指标发现异常 → 切到日志看原因」这个动作变成一次点击，而不是重新填一遍 job/instance/container。
- **预置不等于定死**：dashboard 可以编辑，多环境部署时可以按环境改标签或另存副本，避免直接改动官方模板导致后续升级被覆盖。
- **适用边界**：这套集成面向「单机或少量宿主机上的 Docker」；如果跑的是 Kubernetes，容器发现与标签体系完全不同，应改用 Kubernetes 相关集成。
