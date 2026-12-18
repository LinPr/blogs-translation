# 用 Grafana Cloud 新的 SNMP 集成，几分钟搞定网络设备监控

> 原文标题：Set up instant SNMP monitoring with the new SNMP integration in Grafana Cloud
> 原文链接：https://grafana.com/blog/set-up-instant-snmp-monitoring-with-the-new-snmp-integration-in-grafana-cloud/
> 发布日期：2022-10-04

---

## 核心要点

- Grafana Cloud 新增 **SNMP 集成**，对所有用户开放，包括永久免费套餐。
- 实现方式是在 Grafana Agent 里内嵌 **SNMP exporter**，由 Agent 主动轮询配置好的 SNMP target，不需要额外的采集器。
- 接入只需三步：注册 Cloud 账号 → 在 **Integrations and Connections** 里点 SNMP 磁贴 → 在能访问设备的服务器上装好 Grafana Agent。
- Agent 所在主机必须能通过 **UDP/TCP 161、162** 端口访问网络设备，这是最常见的失败点。
- 集成装好后直接得到预置 dashboard 与告警规则，可按 job、instance、SNMP target、interface 四个维度筛选。
- 同一套 dashboard 也能用于装了 `snmpd` 的 Linux 主机，把主机网络指标一起纳入。

## 导读

网络设备（路由器、交换机、打印机）的监控长期是个割裂的活儿：Prometheus 生态里得自己搭 SNMP exporter，再维护一套抓取配置。这篇官方博客介绍 Grafana Cloud 把这套东西做成了开箱可用的集成。三步配置、一个预置 dashboard，门槛低到可以立刻试。文中也点出了那个最容易卡住的细节：Agent 到设备的 161/162 端口必须通。

---

简单网络管理协议（[SNMP](https://en.wikipedia.org/wiki/Simple_Network_Management_Protocol)）是一种互联网协议，用于采集网络设备的信息并对它们进行管理。接入网络的现代设备大多支持 SNMP，例如路由器、交换机、服务器、打印机等等。

SNMP 有三个版本（v1、v2 和 v3），最常运行在 UDP 端口 161 和 162 上，目前使用最广的是 v1 和 v2。数据通过 SNMP 以轮询（polling）的方式从网络设备采集。

我们很高兴宣布 Grafana Cloud 的全新 SNMP 集成，现在对所有 [Grafana Cloud](https://grafana.com/oss/grafana) 用户开放，也包括我们[相当慷慨的永久免费套餐](https://grafana.com/auth/sign-up/create-user)的用户。该集成使用 Grafana Agent 中内嵌的 [SNMP exporter](https://grafana.com/docs/agent/latest/configuration/integrations/snmp-config/) 来自动从配置好的 SNMP target 采集数据。

下面就走一遍流程，看看怎样轻松开通 Grafana Cloud 账号并开始监控你的 SNMP 设备。

设备和云之间的数据通路如下：

![SNMP 集成的工作方式：Grafana Agent 内嵌 SNMP exporter，按配置轮询网络设备的 161/162 端口，再以 remote_write 写入 Grafana Cloud。](/images/posts/grafana/1024-set-up-instant-snmp-monitoring-with-the-new-snmp-integration-in-grafana-cloud/01-snmp-flow.svg)

## 如何在 Grafana Cloud 中配置 SNMP 集成

在 Grafana Cloud 中配置 SNMP 集成只需三个简单步骤：

1. 使用 SNMP 集成需要一个 Grafana Cloud 账号。如果你还没有，可以[今天就注册一个免费账号](https://grafana.com/auth/sign-up/create-user)。
2. 在你的 Grafana 实例中点击 **Integrations and Connections**（闪电图标），然后点击 **SNMP** 磁贴来安装该集成。
3. 按提示在一台服务器上安装并配置 Grafana Agent，开始向你的 Grafana Cloud 实例发送指标。（Grafana Agent 必须能通过 UDP/TCP 端口 161 和 162 访问你的网络设备。）

> 💡 **译注**：第 3 步的括号里那句话是整个配置过程中最容易被忽略、也最容易导致「装完没数据」的地方。SNMP 是**由采集方向设备发起**的协议，因此连通性要求是 Agent 所在主机出站可达设备的 161（查询）/162（trap）；反过来说，如果你把 Agent 装在一台和网络设备不在同一网段、又被防火墙隔离的机器上，dashboard 会一直是空的，而且不会有明显的报错提示。这也是为什么官方建议把 Agent 部署在能直连设备管理网的位置。

## 如何用 Grafana Cloud 监控 SNMP 设备

SNMP 集成安装完成后，你会看到一个预置 dashboard 以及一组针对 SNMP 指标设计的告警规则。

### Grafana SNMP dashboard

Grafana SNMP 总览 dashboard 提供网络设备的整体统计信息。

通过下拉菜单，你可以按以下维度筛选 SNMP 指标：

- **Job**：通常是 `integrations/snmp`
- **Instance**：运行 Grafana Agent 的那台服务器的主机名
- **SNMP target**：实际被监控的目标网络设备
- **Interface**：目标设备的网络接口

该 dashboard 会展示网络设备上报的关键指标，例如：

1. 运行时长（Uptime）
2. 网络流量活动
3. 接口状态
4. 接口规格
5. 进出方向的错误计数

### 用 SNMP 监控 Linux 主机

SNMP 上报 agent 也可以安装在任意 Linux 主机上。在不同 Linux 发行版上配置 [snmpd](https://linux.die.net/man/8/snmpd) 的步骤，可以在这份[如何在 Linux 机器上启用 SNMP 的指南](https://help.domotz.com/user-guide/how-to-enable-snmp-on-linux-machines/)里找到。等 `snmpd` 安装并运行起来之后，你就可以在这台 Linux 主机上安装和配置 Grafana Agent，开始监控网络指标。

## 进一步了解 Grafana Cloud SNMP 集成

Grafana Cloud 的 SNMP 集成提供了一条开始监控网络设备的便捷路径。更多信息请查阅 [SNMP 集成文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-snmp/)。

试试我们的 SNMP 集成，并告诉我们你的想法！你可以通过 [Grafana Labs Community Slack](https://app.slack.com/client/T05675Y01/C05675Y4F) 的 `#integrations` 频道联系团队。

*Grafana Cloud 是上手指标、日志、链路追踪和 dashboard 最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种使用场景的付费方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user)**！*

## 总结

- **集成把 exporter 和 Agent 打包了**：不用自己起一个独立的 SNMP exporter 再维护抓取配置，Agent 内嵌即可，这是「几分钟搞定」的前提。
- **配置主体是 Agent，不是 Cloud**：Cloud 侧只是点一下磁贴，真正的采集发生在你能访问设备的那台机器上，所以部署位置决定成败。
- **161/162 端口连通性要先验证**：这是排障第一顺位；UDP 常被防火墙默认策略拦住，且失败往往静默。
- **开箱即得的可观测资产**：预置 dashboard 覆盖 uptime、流量、接口状态、接口规格与错误计数，按 job/instance/target/interface 四级筛选。
- **不止于网络硬件**：Linux 主机装上 `snmpd` 后同样能被这套集成采集，适合统一管理混杂环境。
