# 用 Grafana 做容器监控：帮助上手的资源

> 原文标题：Container monitoring with Grafana: Helpful resources to get started
> 原文链接：https://grafana.com/blog/container-monitoring-with-grafana-helpful-resources-to-get-started/
> 发布日期：2024-10-03

---


## 核心要点

- 如何自定义默认配置，例如安装插件、修改默认服务路径，或排查部署问题
- 一节深入内容，讲解如何用传统 Helm 配置文件 values.yaml 自定义 Grafana 默认配置
- 对许多组织而言，这类基于微服务的应用已经取代了传统的单体应用，因为它们带来更高的性能、灵活性与可扩展性
- er、Kubernetes 及 Helm Charts 配合使用，以及我们提供的帮助上手的一些资源
- 这套完整的文档为用户提供了在容器化环境中成功部署、配置与使用 Grafana 所需的全部信息与指引

## 导读

简单来说，容器是一种标准化的软件打包方式，让应用能在不同的计算环境中一致地运行。这些应用往往被拆成更小的、相互独立的服务集合，即微服务。（全文分 3 个小节展开。）

---

对许多组织而言，这类基于微服务的应用已经取代了传统的单体应用，因为它们带来更高的性能、灵活性与可扩展性。而在这样的分布式环境中，可观测性对于保障平稳运行与高性能至关重要。

本文将进一步介绍如何把 Grafana 与 [Docker](https://www.docker.com/)、[Kubernetes](https://kubernetes.io/) 及 [Helm Charts](https://helm.sh/) 配合使用，以及我们提供的帮助上手的一些资源。

## Grafana 用于容器监控的好处

容器化环境是分布式的、也颇为复杂，由多个微服务与其他软件组件构成。这意味着采集与可视化指标对于识别潜在瓶颈、优化运行成本至关重要。

Grafana 让你无论指标、日志、trace 存放在哪里，都能查询、触发告警并探索它们。你可以用可自定义的仪表盘可视化这些指标，轻松洞察容器及其底层基础设施，从而更容易识别与排查问题、优化性能、做出有依据的决策。例如，通过创建磁盘使用率上限告警，你可以在生产环境中的应用崩溃之前提前通知运维团队。同样地，你也可以识别某个数据库集群是否在应对查询时变慢。

## 上手资源

Grafana Labs 的 Developer Advocacy 团队大幅改进了我们关于 Grafana 配合 Docker、Kubernetes 与 Helm Charts 使用的[文档](https://grafana.com/docs/grafana/latest/?pg=oss-graf&plcmt=hero-btn-2)。这套完整的文档为用户提供了在容器化环境中成功部署、配置与使用 Grafana 所需的全部信息与指引。

> ***说明：****虽然还有许多其他开源容器工具可以与 Grafana 搭配使用，但目前我们只有 Docker、Kubernetes 与 Helm Charts 的官方文档。*

我们每一份指南都覆盖了开源社区所识别出的最重要主题。下面我们细看。

### Docker

针对 Docker，我们提供了一份端到端指南，讲解[如何用 Docker 部署 Grafana](https://grafana.com/docs/grafana/latest/setup-grafana/installation/docker/?pg=blog&plcmt=body-txt)，适用于任何操作系统。该指南对 Grafana Enterprise 与 Grafana OSS 用户都适用。它说明了如何用 [`docker run`](https://grafana.com/docs/grafana/latest/setup-grafana/installation/docker/?pg=container-monitoring-with-grafana-helpful-resources-to-get-started&plcmt=in-text#run-grafana-via-docker-cli) 命令快速起步，以及如何用 [`docker compose`](https://grafana.com/docs/grafana/latest/setup-grafana/installation/docker/?pg=container-monitoring-with-grafana-helpful-resources-to-get-started&plcmt=in-text#run-grafana-via-docker-compose) 命令创建专门的 `YAML` 配置文件，用于更大规模的部署。

此外，该指南还涵盖：

- 如何自定义默认配置，例如[安装插件](https://grafana.com/docs/grafana/latest/setup-grafana/installation/docker/?pg=blog&plcmt=body-txt/#install-plugins-in-the-docker-container)、[修改默认服务路径](https://grafana.com/docs/grafana/latest/setup-grafana/installation/docker/?pg=container-monitoring-with-grafana-helpful-resources-to-get-started&plcmt=in-text#use-environment-variables-to-configure-grafana)，或[排查部署问题](https://grafana.com/docs/grafana/latest/setup-grafana/configure-docker/?pg=blog&plcmt=body-txt/#troubleshoot-a-docker-deployment)。
- 如何[创建 Docker volume 以持久化数据](https://grafana.com/docs/grafana/latest/setup-grafana/installation/docker/?pg=blog&plcmt=body-txt/#save-your-grafana-data)，以及基于具体应用用例的其他存储选项（如 bind mount）的指引。
- 如何[构建自定义 Grafana Docker 镜像](https://grafana.com/docs/grafana/latest/setup-grafana/configure-docker/?pg=container-monitoring-with-grafana-helpful-resources-to-get-started&plcmt=in-text)，以在复杂环境中运行容器。

### Kubernetes

Grafana Labs 关于[在 Kubernetes 上部署 Grafana](https://grafana.com/docs/grafana/latest/setup-grafana/installation/kubernetes/?pg=blog&plcmt=body-txt) 的文档适用于使用托管 Kubernetes 服务（如来自 AWS、GCP 或 Microsoft Azure 的服务）的用户，也适用于在本地运行 Kubernetes（包括用 minikube 或 k3s 等工具）的用户。与我们的 Docker 资源一样，该文档同时覆盖 Grafana Enterprise 与 Grafana OSS。

在我们的 Kubernetes 文档中，你会学到：

- 有用的命令行示例，例如用 `kubectl` 通过 [EXTERNAL-IP](https://grafana.com/docs/grafana/latest/setup-grafana/installation/kubernetes/?pg=container-monitoring-with-grafana-helpful-resources-to-get-started&plcmt=in-text#access-grafana-on-managed-k8s-providers) 或 [Port Forwarding](https://grafana.com/docs/grafana/latest/setup-grafana/installation/kubernetes/?pg=container-monitoring-with-grafana-helpful-resources-to-get-started&plcmt=in-text#access-grafana-on-managed-k8s-providers) 访问 Grafana 服务。
- 如何[执行更新与回滚](https://grafana.com/docs/grafana/latest/setup-grafana/installation/kubernetes/?pg=container-monitoring-with-grafana-helpful-resources-to-get-started&plcmt=in-text#update-an-existing-deployment-using-a-rolling-update-strategy)，在集群环境中做维护时把停机时间降到最低。
- provisioning 指引，用于[创建告警规则或集成数据源插件](https://grafana.com/docs/grafana/latest/setup-grafana/installation/kubernetes/?pg=container-monitoring-with-grafana-helpful-resources-to-get-started&plcmt=in-text#provision-grafana-resources-using-configuration-files)。

最后，由于 Kubernetes 是一个复杂的平台，文档中有一整节故障排查内容，提供采集日志、提高日志级别、用 `dry-run` 命令做测试等最佳实践，以便在生产上线前发现潜在问题。

### Helm Charts

[Grafana 的 Helm Charts 文档](https://grafana.com/docs/grafana/latest/setup-grafana/installation/helm/?pg=blog&plcmt=body-txt)目前适用于 Grafana OSS 用户。

它提供详细的安装与配置 Grafana Helm Chart 的说明与命令行示例，既覆盖托管 Kubernetes 服务，也覆盖本地开发环境。

我们的文档还提供：

- 一节深入内容，讲解如何[用传统 Helm 配置文件](https://grafana.com/docs/grafana/latest/setup-grafana/installation/helm/?pg=container-monitoring-with-grafana-helpful-resources-to-get-started&plcmt=in-text#customize-grafana-default-configuration) `values.yaml` 自定义 Grafana 默认配置。
- 常见问题的答案，例如如何启用 Simple Mail Transfer Protocol（SMTP）、[安装插件](https://grafana.com/docs/grafana/latest/setup-grafana/installation/helm/?pg=container-monitoring-with-grafana-helpful-resources-to-get-started&plcmt=in-text#install-plugins-eg-zabbix-app-clock-panel-etc)以及[修改存储类型](https://grafana.com/docs/grafana/latest/setup-grafana/installation/helm/?pg=container-monitoring-with-grafana-helpful-resources-to-get-started&plcmt=in-text#enable-persistent-storage-recommended)——全部附有命令行示例。
- [故障排查最佳实践](https://grafana.com/docs/grafana/latest/setup-grafana/installation/helm/?pg=container-monitoring-with-grafana-helpful-resources-to-get-started&plcmt=in-text#troubleshooting)，包括如何采集日志、（如有需要）把日志级别提到 debug 模式，以及[重置登录凭据](https://grafana.com/docs/grafana/latest/setup-grafana/installation/helm/?pg=container-monitoring-with-grafana-helpful-resources-to-get-started&plcmt=in-text#reset-grafana-admin-secrets-login-credentials)。

下图示意三种部署方式各自对应的文档入口与使用场景：

```
                     Grafana 部署形态
                            │
      ┌─────────────────────┼─────────────────────┐
      ▼                     ▼                     ▼
 ┌──────────┐         ┌──────────────┐      ┌──────────────┐
 │  Docker  │         │  Kubernetes  │      │ Helm Charts  │
 │ run /    │         │  Deployment  │      │ values.yaml  │
 │ compose  │         │  + Service   │      │ + chart      │
 └────┬─────┘         └──────┬───────┘      └──────┬───────┘
      │                      │                     │
      ▼                      ▼                     ▼
 单机/本地快速验证     托管或本地 K8s 集群     需要版本化、可复现
 Enterprise + OSS       Enterprise + OSS       仅 OSS
```

> 💡 **译注**：注意这里讲的是「如何把 Grafana 自身部署到容器里」，而不是「如何监控容器化工作负载」。后者通常走另一条路径：用 Grafana Alloy 采集 cAdvisor / kubelet 指标，或用 Grafana Cloud 的 Kubernetes Monitoring 一键接入。两件事常被混淆，选型时先明确自己要解决哪一个。

## 社区贡献与 Grafana Champion 计划

正如我们对待自己的开源项目一样，我们欢迎社区成员提供反馈并为文档做贡献。

因此，在文档页面的底部，你会看到类似这样的一节：

以下是一些提交反馈与联系我们的指引：

- 想通过 PR 做小修改，使用 **Suggest an edit**。
- 想报告文档中的小问题或错误，使用 **Contribute to docs**。
- 想报告阅读文档时遇到的问题，使用 **Report a problem**。
- 如果读完文档后仍有疑问，可以在我们的开源**社区论坛**提问。
- 任何其他问题或请求，使用 **Support** 选项。

另外，如果你有在容器化环境中使用 Grafana 的经验，并愿意帮助别人上手，我们鼓励你申请 [Grafana Champions 计划！](https://grafana.com/community/champions/?pg=blog&plcmt=body-txt)

我们欢迎来自世界各地的[计划申请](https://go2.grafana.com/grafanachampions.html?pg=container-monitoring-with-grafana-helpful-resources-to-get-started&plcmt=in-text)，也乐于听到来自不同人群与少数群体的贡献者的声音。完成申请后，我们会尽快联系你。

希望能很快收到你的消息！

---

## 总结

**关键结论**

- 如何自定义默认配置，例如安装插件、修改默认服务路径，或排查部署问题
- 一节深入内容，讲解如何用传统 Helm 配置文件 values.yaml 自定义 Grafana 默认配置
- 对许多组织而言，这类基于微服务的应用已经取代了传统的单体应用，因为它们带来更高的性能、灵活性与可扩展性

**行文脉络**

- Grafana 用于容器监控的好处
- 上手资源
- 社区贡献与 Grafana Champion 计划

*（本段由正文结构与核心要点自动整理。）*
