# 通过 Ansible 在多台主机上扩展 OpenTelemetry Collector 指南

> 原文标题：A guide to scaling OpenTelemetry Collectors across multiple hosts via Ansible
> 原文链接：https://grafana.com/blog/a-guide-to-scaling-opentelemetry-collectors-across-multiple-hosts-via-ansible/
> 发布日期：2024-04-19

---


## 核心要点

- Ansible inventory 位于名为 inventory 的文件中，每行一个主机 IP，如下所示（共展示 8 台主机）
- 执行查询以确认已收到指标，例如用 {instance="ubuntu-01"} 查看某台主机的指标
- 1. 创建一个 Ansible inventory 文件
- 1. 在 inventory 所在目录下创建 ansible.cfg 文件，填入以下内容
- 2. 用 Ansible 扩展 Grafana Alloy： 对扩展 Alloy 感兴趣？

## 导读

[OpenTelemetry](https://grafana.com/opentelemetry-report/?pg=a-guide-to-scaling-opentelemetry-collectors-across-multiple-hosts-via-ansible&plcmt=in-text) 已成为可观测性领域一项[关键的开源工具](https://grafana.com/observability-survey/?pg=blog&plcmt=body-txt#oss-is-the-de-facto-approach-to-observability)。随着各组织用它管理越来越多的遥测数据，他们也需要弄清楚如何让它在各种环境中运转起来。（全文分 2 个小节展开。）

---

本指南聚焦于把 OpenTelemetry Collector 部署扩展到多台 Linux 主机上，使其在你的可观测性架构中同时充当 gateway 与 agent。以这种双重身份使用 OpenTelemetry Collector，可以把 metrics、traces 与 logs 稳健地采集并转发到分析与可视化平台，例如 [Grafana Cloud](https://grafana.com/products/cloud?pg=blog&plcmt=body-txt)。

为加速这一过程，我们还会用到 Ansible——它因易用、在软件部署与管理上灵活而深受开发者欢迎。部署 OpenTelemetry Collector 时它是一个极佳选择，因为它简化了安装、配置与管理任务的自动化。

在梳理完用 Ansible 在整个基础设施中部署与管理 OpenTelemetry Collector 可扩展实例的策略后，我们还会讨论如何在 Grafana 中有效地可视化这些数据。让我们开始吧！

## 如何在多台主机上扩展 OTel Collector

### 开始之前

开始之前，你需要具备：

- 可通过 SSH 访问、且有足够权限的 Linux 主机
- 在基础系统上安装好 Ansible

### 安装 Grafana Ansible collection

Grafana Ansible collection 提供了用于管理 Grafana Cloud 上各类资源的模块与 roles，也提供了用于管理与部署 Grafana 的 roles。[OpenTelemetry Collector role](https://github.com/grafana/grafana-ansible-collection/tree/main/roles/opentelemetry_collector) 从 3.1.0 版本起已在 Grafana Ansible collection 中提供。

要安装 Grafana Ansible collection，运行这条命令：

```
ansible-galaxy collection install grafana.grafana
```

### 创建 Ansible inventory 文件

接下来，你需要配置好主机并创建 inventory 文件。

1. 创建一个 Ansible inventory 文件。

Ansible inventory 位于名为 `inventory` 的文件中，每行一个主机 IP，如下所示（共展示 8 台主机）：

```
146.190.208.216    # hostname = ubuntu-01
146.190.208.190    # hostname = ubuntu-02
137.184.155.128    # hostname = centos-01
146.190.216.129    # hostname = centos-02
198.199.82.174    # hostname = debian-01
198.199.77.93       # hostname = debian-02
143.198.182.156    # hostname = fedora-01
143.244.174.246    # hostname = fedora-02
```

> **注意**：如果你要复制上面的文件，请删除注释（`#`）。

1. 在 `inventory` 所在目录下创建 `ansible.cfg` 文件，填入以下内容：

   ```
   [defaults]
   inventory = inventory          # Path to the inventory file
   private_key_file = ~/.ssh/id_rsa   # Path to my private SSH Key
   remote_user=root
   ```

### 使用 OpenTelemetry Collector Ansible role

接下来，你会创建一个 Ansible playbook，调用 `grafana.grafana` collection 中的 `opentelemetry_collector` role。配置 OpenTelemetry Collector 向 Grafana Cloud 发送遥测数据所需的凭据，请参考[这份文档](https://grafana.com/docs/grafana-cloud/send-data/otlp/send-data-otlp/?pg=blog&plcmt=body-txt#send-data-using-opentelemetry-protocol-otlp)。

在与 `ansible.cfg`、`inventory` 相同的目录下创建名为 `deploy-otelcol.yml` 的文件。

```yaml
- name: Install OpenTelemetry Collector
  hosts: all
  become: true

  tasks:
    - name: Install OpenTelemetry Collector
      ansible.builtin.include_role:
        name: grafana.grafana.opentelemetry_collector
      vars:
        otel_collector_extensions:
          basicauth/otlp:
              client_auth:
                username:
                password:

        otel_collector_receivers:
              otlp:
                # https://github.com/open-telemetry/opentelemetry-collector/tree/main/receiver/otlpreceiver
                protocols:
                  grpc:
                  http:
              hostmetrics:
                # Optional. Host Metrics Receiver added as an example of Infra Monitoring capabilities of the OpenTelemetry Collector
                # https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/hostmetricsreceiver
                scrapers:
                  load:
                  memory:

        otel_collector_processors:
          batch:
            # https://github.com/open-telemetry/opentelemetry-collector/tree/main/processor/batchprocessor
          resourcedetection:
            # Enriches telemetry data with resource information from the host
            # https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/resourcedetectionprocessor
            detectors: ["env", "system"]
            override: false
          transform/add_resource_attributes_as_metric_attributes:
            # https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/transformprocessor
            error_mode: ignore
            metric_statements:
              - context: datapoint
                statements:
                  - set(attributes["deployment.environment"], resource.attributes["deployment.environment"])
                  - set(attributes["service.version"], resource.attributes["service.version"])

        otel_collector_exporters:
          otlphttp:
            auth:
              authenticator: basicauth/otlp
            endpoint:

        otel_collector_service:
          extensions: [basicauth/otlp]
          pipelines:
            traces:
              receivers: [otlp]
              processors: [resourcedetection, batch]
              exporters: [otlphttp]
            metrics:
              receivers: [otlp, hostmetrics]
              processors: [resourcedetection, transform/add_resource_attributes_as_metric_attributes, batch]
              exporters: [otlphttp]
            logs:
              receivers: [otlp]
              processors: [resourcedetection, batch]
              exporters: [otlphttp]
```

> **注意：** 你需要调整配置，使其匹配你要采集的具体遥测数据以及计划转发到的目标。上面的配置片段是一个基础示例，用于采集主机指标（通过 OpenTelemetry Collector）并转发到 Grafana Cloud。

下图示意这份 playbook 落在一台主机上时展开的 Collector pipeline：

```
                         ┌───────────────────────────────────────────┐
                         │       OpenTelemetry Collector             │
   app/SDK               │                                           │
  ┌────────┐   OTLP      │  ┌──────────┐   ┌────────────────────┐    │
  │ traces │─────────────▶│  │ receiver │   │ processor          │    │
  │ metrics│              │  │  otlp    │──▶│ resourcedetection  │    │
  │ logs   │              │  │hostmetric│   │ transform/add_...  │    │
  └────────┘              │  └──────────┘   │ batch              │    │
                          │                 └────────────────────┘    │
                          │                          │                │
                          │                          ▼                │
                          │                 ┌────────────────────┐    │
                          │                 │ exporter otlphttp  │    │
                          │                 │ + basicauth/otlp   │    │
                          │                 └────────────────────┘    │
                          └──────────────────────────┬────────────────┘
                                                     │ HTTPS
                                                     ▼
                                            ┌─────────────────┐
                                            │  Grafana Cloud  │
                                            └─────────────────┘
```

`hostmetrics` 只接在 metrics pipeline 上，用于提供基础设施侧的主机指标；`traces` 与 `logs` 则只接 OTLP receiver。

### 运行 Ansible playbook

执行以下命令，把 OpenTelemetry Collector 部署到你的各台主机：

```
ansible-playbook deploy-opentelemetry.yml
```

### 验证数据已摄入 Grafana Cloud

部署好 OpenTelemetry Collector 并配置它向 Grafana Cloud 转发数据后，你可以这样验证摄入情况：

- 登录你的 Grafana Cloud 实例。
- 进入 **Explore** 页面。
- 从下拉菜单中选择你的 Grafana Cloud Prometheus 数据源。
- 执行查询以确认已收到指标，例如用 `{instance="ubuntu-01"}` 查看某台主机的指标。

### 在 Grafana 中可视化指标与日志

数据成功摄入 Grafana Cloud 后，你就可以创建自定义 Dashboard，可视化来自 OTel Collector 的 metrics、logs 与 traces。随后可以用 Grafana 强大的 query builder 与可视化工具，有效地从数据中提炼洞察。

开始之前，有几个提示值得留意：

- 考虑创建能全面概览基础设施健康度与性能的 Dashboard。
- 利用 Grafana 的[告警功能](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)，主动管理并响应通过 OpenTelemetry 数据发现的问题。
- 按你的具体监控与可观测性需求，定制 Ansible roles、OpenTelemetry Collector 配置与 Grafana Dashboard。

## 下一步

我们在此概述的策略可以提升你的监控与数据可视化能力。如果你觉得有用，下面还有一些资源，可以在你使用 OpenTelemetry 与 Grafana 时帮上忙：

1. **把遥测数据发送到 Prometheus 并在 Grafana OSS 中查看：** 想了解如何把遥测数据直接发送到 Prometheus 实例、并在 Grafana OSS 中分析指标，[OpenTelemetry Blog](https://opentelemetry.io/blog/2024/scaling-collectors/) 上有一份很有帮助的指南。
2. **用 Ansible 扩展 Grafana Alloy：** 对扩展 [Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt) 感兴趣？有一篇详细介绍[扩展 Alloy](https://grafana.com/blog/2024/04/15/a-guide-to-scaling-grafana-alloy-deployments-across-multiple-hosts/?pg=a-guide-to-scaling-opentelemetry-collectors-across-multiple-hosts-via-ansible&plcmt=in-text) 的博客文章，带你了解如何高效地用 Ansible 做扩展。如果你想提升 Alloy 部署的性能与可扩展性，这是一份很好的资料。
3. **扩展 OpenTelemetry Collector：** 想进一步扩展 OpenTelemetry Collector 的能力，官方 OpenTelemetry 文档对[扩展 Collector](https://opentelemetry.io/docs/collector/scaling/) 有全面介绍。
4. **在 Grafana Cloud 中可视化 OpenTelemetry 数据：** 最后，如果你的目标是更精细、更便捷地在 Grafana Cloud 中可视化应用的遥测数据，那就去看看 Grafana Cloud 的 [Application Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces、Dashboard 等能力最便捷的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：Collector 的「gateway 模式」与「agent 模式」是两种典型部署形态：agent 模式把 Collector 部署在每个节点/主机上就地采集，gateway 模式则集中部署、接收所有 agent 转发来的数据再统一出口。所谓「扩展 Collector」的实际做法就是用 Ansible 这类配置管理工具，把同一套 pipeline 配置批量铺到多台主机上，并用 inventory 统一维护清单。

---

## 总结

**关键结论**

- Ansible inventory 位于名为 inventory 的文件中，每行一个主机 IP，如下所示（共展示 8 台主机）
- 执行查询以确认已收到指标，例如用 {instance="ubuntu-01"} 查看某台主机的指标
- 1. 创建一个 Ansible inventory 文件

**行文脉络**

- 如何在多台主机上扩展 OTel Collector
- 下一步

*（本段由正文结构与核心要点自动整理。）*
