# 使用 Ansible 大规模管理 OpenTelemetry Collector

> 原文标题：Manage OpenTelemetry Collectors at scale with Ansible
> 原文链接：https://opentelemetry.io/blog/2024/scaling-collectors/
> 发布日期：文中未注明

---

## 核心要点

- 整个方案基于基础设施即代码（IaC）理念，适用于需要统一管理数十甚至数百个 Collector 实例的场景
- 这种声明式配置可版本化管理，一次编写即可批量部署到整个集群
- 从 v4.0 开始提供 opentelemetry_collector role
- 适用场景：多租户、中心化控制、减少出站连接
- 无 Agent 架构：仅需 SSH 访问，无需在目标主机预装软件
- 幂等性：重复执行产生相同结果，安全可靠

## 导读

你可以通过 [Ansible](https://www.ansible.com/) 在多台 Linux 主机上扩展部署 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/deploy/)，使其在你的可观测性架构中既作为 [gateway](https://opentelemetry.io/docs/collector/deploy/gateway/) 又作为 [agent](https://opentelemetry.io/docs/collector/deploy/agent/) 运行。以这种双重角色使用 OpenTelemetry Collector，可以稳健地采集并转发 metrics、traces 和 logs 到分析与可视化平台。（全文分 6 个小节展开。）

---

你可以通过 [Ansible](https://www.ansible.com/) 在多台 Linux 主机上扩展部署
[OpenTelemetry Collector](https://opentelemetry.io/docs/collector/deploy/)，使其在你的可观测性架构中既作为
[gateway](https://opentelemetry.io/docs/collector/deploy/gateway/) 又作为
[agent](https://opentelemetry.io/docs/collector/deploy/agent/) 运行。以这种双重角色使用 OpenTelemetry Collector，可以稳健地采集并转发 metrics、traces 和 logs 到分析与可视化平台。

我们将介绍一种使用 Ansible 在整个基础设施中部署和管理 OpenTelemetry Collector 可扩展实例的策略。在以下示例中，我们使用 [Grafana](https://grafana.com/) 作为 metrics 的目标后端。

> 💡 **译注**：在 OTel Collector 的部署中，agent 模式通常贴近应用或主机采集数据，gateway 模式则作为聚合层把数据转发到后端，两者常组合使用。

## 前置条件

开始之前，请确保你满足以下要求：

- 基础系统上已安装 Ansible
- 对两台或更多 Linux 主机有 SSH 访问权限
- 已配置 Prometheus 采集你的 metrics

## 安装 Grafana Ansible collection

[OpenTelemetry Collector role](https://github.com/grafana/grafana-ansible-collection/tree/0e0e9a57a64d4ffce8dfbfd84cf8f5454f9114ba/roles/opentelemetry_collector?from_branch=main)
从 4.0 版本起通过
[Grafana Ansible collection](https://docs.ansible.com/ansible/latest/collections/grafana/grafana/) 提供。

要安装 Grafana Ansible collection，请运行此命令：

```sh
ansible-galaxy collection install grafana.grafana
```

## 创建 Ansible inventory 文件

接下来，收集与你的 Linux 主机关联的 IP 地址和 URL，并创建一个 inventory 文件。

1. 创建一个 Ansible inventory 文件。

   Ansible inventory 位于名为 `inventory` 的文件中，每行列出一个主机 IP，如下所示（展示 8 台主机）：

   ```properties
   10.0.0.1    # hostname = ubuntu-01
   10.0.0.2    # hostname = ubuntu-02
   10.0.0.3    # hostname = centos-01
   10.0.0.4    # hostname = centos-02
   10.0.0.5    # hostname = debian-01
   10.0.0.6    # hostname = debian-02
   10.0.0.7    # hostname = fedora-01
   10.0.0.8    # hostname = fedora-02
   ```

2. 在与 `inventory` 同目录下创建 `ansible.cfg` 文件，内容如下：

   ```toml
   [defaults]
   inventory = inventory  # Path to the inventory file
   private_key_file = ~/.ssh/id_rsa   # Path to private SSH Key
   remote_user=root
   ```

## 使用 OpenTelemetry Collector Ansible role

接下来，定义一个 Ansible playbook，在你所有主机上应用你选定或创建的 OpenTelemetry Collector role。

在与 `ansible.cfg` 和 `inventory` 同目录下创建名为 `deploy-opentelemetry.yml` 的文件：

```yaml
- name: Install OpenTelemetry Collector
  hosts: all
  become: true

  tasks:
    - name: Install OpenTelemetry Collector
      ansible.builtin.include_role:
        name: grafana.grafana.opentelemetry_collector
      vars:
        otel_collector_receivers:
          hostmetrics:
            collection_interval: 60s
            scrapers:
              cpu: {}
              disk: {}
              load: {}
              filesystem: {}
              memory: {}
              network: {}
              paging: {}
              process:
                mute_process_name_error: true
                mute_process_exe_error: true
                mute_process_io_error: true
              processes: {}

        otel_collector_processors:
          batch:
          resourcedetection:
            detectors: [env, system]
            timeout: 2s
            system:
              hostname_sources: [os]
          transform/add_resource_attributes_as_metric_attributes:
            error_mode: ignore
            metric_statements:
              - context: datapoint
                statements:
                  - set(attributes["deployment.environment"],
                    resource.attributes["deployment.environment"])
                  - set(attributes["service.version"],
                    resource.attributes["service.version"])

        otel_collector_exporters:
          prometheusremotewrite:
            endpoint: https://<prometheus-url>/api/prom/push
            headers:
              Authorization: 'Basic <base64-encoded-username:password>'

        otel_collector_service:
          pipelines:
            metrics:
              receivers: [hostmetrics]
              processors:
                [
                  resourcedetection,
                  transform/add_resource_attributes_as_metric_attributes,
                  batch,
                ]
              exporters: [prometheusremotewrite]
```

> [!NOTE]
>
> 请根据你打算采集的具体遥测数据以及转发目的地调整配置。此配置片段是一个基础示例，用于采集主机 metrics 并转发到 Prometheus。

上述配置将配置 OpenTelemetry Collector 从 Linux 主机采集 metrics。

## 运行 Ansible playbook

运行以下命令，在你的所有主机上部署 OpenTelemetry Collector：

```sh
ansible-playbook deploy-opentelemetry.yml
```

## 在后端查看你的 metrics

OpenTelemetry Collector 开始向 Prometheus 发送 metrics 后，按以下步骤在 Grafana 中可视化它们：

### 设置 Grafana

1. **安装 Docker**：确保你的系统上已安装 Docker。

2. **运行 Grafana Docker 容器**：用以下命令启动 Grafana 服务器，该命令会拉取最新的 Grafana 镜像：

   ```sh
   docker run -d -p 3000:3000 --name=grafana grafana/grafana
   ```

3. **访问 Grafana**：在浏览器中打开 <http://localhost:3000>。默认登录用户名和密码均为 `admin`。

4. 首次登录时按提示**修改密码**——选一个安全的密码！

其他安装方法和更详细的说明，请参阅
[官方 Grafana 文档](https://grafana.com/docs/grafana/latest/#installing-grafana)。

### 添加 Prometheus 作为数据源

1. 在 Grafana 中，导航到 **Connections** > **Data Sources**。
2. 点击 **Add data source** 并选择 **Prometheus**。
3. 在设置中输入你的 Prometheus URL，例如
   `http://<your_prometheus_host>`，以及其他必要的细节。
4. 选择 **Save & Test**。

### 探索你的 metrics

1. 进入 **Explore** 页面
2. 在 Query 编辑器中，选择你的数据源并输入以下查询

   ```PromQL
   100 - (avg by (cpu) (irate(system_cpu_time{state="idle"}[5m])) * 100)
   ```

   此查询计算过去 5 分钟内每个 CPU 核心上非 "idle" 状态的 CPU 时间平均百分比。

3. 探索其他 metrics 并创建仪表盘以洞察系统性能。

这篇博客文章演示了如何借助 Ansible 在多台 Linux 主机上配置和部署多个 OpenTelemetry Collector，以及在 Grafana 中可视化采集到的遥测数据。如果你觉得这有用，可以查看
[OpenTelemetry Collector role](https://github.com/grafana/grafana-ansible-collection/tree/0e0e9a57a64d4ffce8dfbfd84cf8f5454f9114ba/roles/opentelemetry_collector?from_branch=main)
的 GitHub 仓库以了解详细配置选项。如有问题，你可以通过我的 GitHub 资料
[@ishanjainn](https://github.com/ishanjainn) 上的联系方式与我联系。

---

## 总结

**关键结论**

- 整个方案基于基础设施即代码（IaC）理念，适用于需要统一管理数十甚至数百个 Collector 实例的场景
- 这种声明式配置可版本化管理，一次编写即可批量部署到整个集群
- 从 v4.0 开始提供 opentelemetry_collector role

**行文脉络**

- 前置条件
- 安装 Grafana Ansible collection
- 创建 Ansible inventory 文件
- 使用 OpenTelemetry Collector Ansible role
- 运行 Ansible playbook
- 在后端查看你的 metrics

*（本段由正文结构与核心要点自动整理。）*
