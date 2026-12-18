# 通过 VictoriaMetrics Cloud 监控 Proxmox VE

> 原文标题：Monitoring Proxmox VE via VictoriaMetrics Cloud
> 原文链接：https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/
> 发布日期：2024-06-19

---


## 核心要点

- 这个演示中我选了 starter 实例、离我最近的区域、13 个月的 retention
- Proxmox VE 版本 7.0+
- Grafana 11.0+
- 按截图设置参数，把 Token 替换为你在第 1 步生成的 token，把 Server 替换为第 1 步提到的 hostname
- 你应该会看到集群中每个 ProxmoxVE 节点各对应 1 条 time series

## 导读

*本文于 2024 年 6 月更新，移除了在每个 Proxmox VE 节点上安装 vmagent 的要求，并更新了截图以反映 VictoriaMetrics Cloud 与 Grafana 的变化。*（全文分 5 个小节展开。）

---

# 通过 VictoriaMetrics Cloud 监控 Proxmox VE

本文将带你一步步了解如何通过 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 监控 Proxmox VE，包括如何设置、配置并可视化这一环境的分步指南。

Proxmox VE 是一个完整的开源服务器管理平台，面向企业虚拟化。它把 [KVM hypervisor](https://www.linux-kvm.org/page/Main_Page)、[Linux Containers（LXC）](https://linuxcontainers.org)、软件定义存储与软件定义网络紧密集成在单一平台中。所有这些都是可以通过 Web GUI、CLI 以及 [Ansible](https://docs.ansible.com/ansible/latest/collections/community/general/proxmox_module.html)、[Terraform](https://registry.terraform.io/providers/bpg/proxmox/latest/docs) 等基础设施即代码工具来管理的。所有这些接口都支持管理虚拟机、容器、集群高可用，以及配置灾难恢复。

VictoriaMetrics Cloud 让用户可以在 [AWS](https://aws.amazon.com) 上运行 VictoriaMetrics，无需执行典型的 DevOps 任务，例如正确的配置、监控、日志采集、访问保护、软件更新、备份等。

**本指南涵盖：**

- 如何在 [VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp) 上创建 deployment
- 如何在 VictoriaMetrics Cloud 中查看数据
- 如何在 Grafana 中把 VictoriaMetrics Cloud 添加为 datasource
- 如何在 Grafana 中可视化 VictoriaMetrics Cloud 的数据

**前提条件：**

- Proxmox VE 版本 7.0+
- Grafana 11.0+
- VictoriaMetrics Cloud 账号
- 已安装 [Grafana](https://grafana.com/)
- [Proxmox VE 的 Grafana dashboard](https://grafana.com/grafana/dashboards/16060)

## 1. 创建 VictoriaMetrics Cloud deployment

如果你还没有 VictoriaMetrics Cloud 账号，只需[在这里注册](https://console.victoriametrics.cloud/signUp)——它是免费的。

想了解更多 VictoriaMetrics Cloud 内容，见[公告博文](https://victoriametrics.com/blog/managed-victoriametrics-announcement/)。

打开 <https://console.victoriametrics.cloud/deployments>，如果你还没有现成的 deployment，点击 `start sending metrics`。

按最适合你情况的参数配置 deployment，然后点击 `Create`。
这个演示中我选了 starter 实例、离我最近的区域、13 个月的 retention。

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/create-instance.webp)创建新的 deployment

deployment 创建并开通后，你会收到邮件通知。点击创建好的 deployment 查看配置详情，状态应显示为 `running`：

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/choose-instance.webp)Deployment 处于 Running 状态

现在我们需要生成一个 token，用于向 VictoriaMetrics Cloud 实例写入数据。
进入「Access」标签页，在名称框中输入 `proxmox`，把 token 类型设为 write，然后点击生成。

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/remote-write-params.webp)生成 Write Token

接下来复制 VictoriaMetrics Cloud 实例的 hostname，以及你刚生成的 token。

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/remote-write-creds.webp)获取 Hostname 与 Token

*请不要把生成的访问 token 分享给不可信的第三方。*

## 2. 配置 Proxmox VE 向 VictoriaMetrics Cloud 发送指标

以 `root@PAM` 或具有 Administrator 权限的 `user@pve` 身份登录 Proxmox VE：

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/proxmox-login.webp)登录 Proxmox Web UI

在 Proxmox UI 中点击 `Datacenter`，然后点击 `Metric Server`，点击 add，再点击 InfluxDB：

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/influxdb-metric-server.webp)在 Proxmox PVE 上添加新的 Metric Server

按截图设置参数，把 `Token` 替换为你在第 1 步生成的 token，把 `Server` 替换为第 1 步提到的 hostname：

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/influxdb-metric-server-parameters.webp)配置 Metric Server 参数

## 3. 确认数据已发送到 VictoriaMetrics Cloud

进入你的 VictoriaMetrics Cloud deployment，点击 explore 并执行如下查询 `system_uptime{object="nodes"}`。

你应该会看到集群中每个 ProxmoxVE 节点各对应 1 条 time series。

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/vmui-test.webp)VictoriaMetrics Cloud 中的 VictoriaMetrics 数据

## 4. 在 Grafana 中查看数据

在把 VictoriaMetrics Cloud 添加到 Grafana 之前，我们需要一个只读访问 token。

进入 VictoriaMetrics Cloud deployment 的 Access 区域，在名称框中输入 `grafana`，把 `Token Type` 设为 read，点击生成。

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/dbaas-grafana-access.webp)生成 Grafana Token

点击刚创建的 token 上的 `Show Examples`，复制供 Grafana 使用的值。

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/dbaas-grafana-creds.webp)获取 VictoriaMetrics Cloud 的凭据

要在 Grafana 中把 VictoriaMetrics Cloud 添加为 datasource，请以管理员身份登录 Grafana，点击屏幕左上角的汉堡菜单，点击 `Connections`，然后点击 `Data sources`，再点击 `Add new data source`。

在下一个页面选择 `Prometheus` 作为 datasource 类型。

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/add-datasource.webp)在 Grafana 中添加连接

配置 datasource 时修改以下选项：

1. 把 `Name` 设为 `vm-dbaas`
2. 把 `Prometheus server URL` 设为上面示例中显示的 Data Source URL。

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/grafana-datasource-1.webp)在 Grafana 中添加 VictoriaMetrics datasource

3. 展开 HTTP Headers 区域，点击 Add Header，把名称设为 Authorization，值设为上面示例中的 `Header Value`。

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/grafana-datasource-2.webp)在 Grafana Datasource 上设置认证 Header

修改完这些设置后，点击底部的 save and test。
如果你看到绿色的对勾并显示 `Successfully queried the Prometheus API`，说明一切正常。

要导入 [Proxmox dashboard](https://grafana.com/grafana/dashboards/16060)，点击左上角的汉堡菜单，点击 dashboards，点击屏幕右侧蓝色的 `New` 按钮，然后在下拉菜单中按 `Import`：

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/import-proxmox-dahsboard1.webp)在 Grafana 中添加新 dashboard

输入 dashboard 的 **ID 16060**，按右侧的 `Load` 按钮：

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/import-proxmox-dahsboard2.webp)导入 Proxmox dashboard

选择 `vm-dbaas` 作为 datasource，按 `Import` 按钮。

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/import-proxmox-dahsboard3.webp)导入 Proxmox dashboard

预期结果应与下图类似：

[](https://victoriametrics.com/blog/proxmox-monitoring-with-vmcloud/proxmox-grafana-dashboard.webp)完整的 Proxmox dashboard

如果你看到的是这样，说明一切正常，你可以在 dashboard 上观察数据了！

## 5. 最后总结

- 我们创建了一个 [VictoriaMetrics Cloud](https://console.victoriametrics.cloud?utm_source=blog&utm_campaign=proxmox) deployment
- 我们配置了 Proxmox VE 通过 HTTPS 向 VictoriaMetrics Cloud 发送指标
- 我们在 Grafana 中把 VictoriaMetrics Cloud 配置为 datasource
- 我们通过 VictoriaMetrics Cloud 与 Grafana 可视化了 Proxmox VE 的资源使用

下图示意整个数据链路：

```
   ┌───────────────────────┐   InfluxDB line protocol   ┌────────────────────────┐
   │      Proxmox VE       │   （Metric Server 配置）    │  VictoriaMetrics Cloud │
   │  ┌─────────────────┐  │───────────────────────────▶│  ┌──────────────────┐  │
   │  │ PVE node 1      │  │        HTTPS + Token       │  │ vminsert (write) │  │
   │  ├─────────────────┤  │                            │  └────────┬─────────┘  │
   │  │ PVE node 2      │  │                            │           ▼            │
   │  ├─────────────────┤  │                            │  ┌──────────────────┐  │
   │  │ PVE node N      │  │                            │  │  存储 + 查询      │  │
   │  └─────────────────┘  │                            │  └────────┬─────────┘  │
   └───────────────────────┘                            └───────────┼────────────┘
                                                                    │ read token
                                                                    ▼
                                                         ┌────────────────────┐
                                                         │      Grafana       │
                                                         │ datasource=vm-dbaas│
                                                         │ dashboard ID 16060 │
                                                         └────────────────────┘
```

> 💡 **译注**：Proxmox VE 的 `Metric Server` 只支持 InfluxDB 与 Graphite 两种推送协议，并不认识 Prometheus 的 `remote_write`。这里之所以能对接 VictoriaMetrics Cloud，是因为 VictoriaMetrics 兼容 InfluxDB line protocol 的写入接口，且只用一个 write token 就能走 HTTPS 推送——这也是 2024 年 6 月更新后不再需要在每个 PVE 节点上装 vmagent 的原因。

如有问题欢迎在下方评论，或随时[联系我们](https://victoriametrics.com/contact-us/)。

- [time series database](https://victoriametrics.com/blog/tags/time-series-database/)
- [victoriametrics cloud](https://victoriametrics.com/blog/tags/victoriametrics-cloud/)
- [cloud](https://victoriametrics.com/blog/tags/cloud/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [proxmox](https://victoriametrics.com/blog/tags/proxmox/)
- [PVE](https://victoriametrics.com/blog/tags/pve/)

---

## 总结

**关键结论**

- 这个演示中我选了 starter 实例、离我最近的区域、13 个月的 retention
- Proxmox VE 版本 7.0+
- Grafana 11.0+

**行文脉络**

- 1. 创建 VictoriaMetrics Cloud deployment
- 2. 配置 Proxmox VE 向 VictoriaMetrics Cloud 发送指标
- 3. 确认数据已发送到 VictoriaMetrics Cloud
- 4. 在 Grafana 中查看数据
- 5. 最后总结

*（本段由正文结构与核心要点自动整理。）*
