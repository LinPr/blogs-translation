# 如何用 Ansible 定制你的 Loki 部署

> 原文标题：How to customize your Loki deployment with Ansible
> 原文链接：https://grafana.com/blog/how-to-customize-your-loki-deployment-with-ansible/
> 发布日期：2024-07-06

---


## 核心要点

- 如果你还没有踏上 Loki 之旅，那么随着 Loki 3.0 的发布，现在正是时候！
- 创建一个简单的默认 playbook，或按需定制它
- 这些安装方式都很好，各自达成了目的并为用户提供了灵活性，让你能以适配自己具体场景的方式部署 Loki
- 但请允许我介绍另一种方式——Ansible Loki Role
- 该 role 支持 Debian、Ubuntu 与 Red Hat

## 导读

*Michal Vaško 是 cloudWerkstatt 的 DevOps 工程师，热爱开源技术，并对可观测性有深厚的兴趣。*（全文分 4 个小节展开。）

---

运维或平台团队长期以来依赖对指标的可见性来快速响应，而用同样的方式处理日志曾经只是一个梦想。幸运的是，[Grafana Loki](https://grafana.com/oss/loki/?pg=how-to-customize-your-loki-deployment-with-ansible&plcmt=in-text) 革新了日志技术栈，让你在日志上也能获得与指标同等级的可见性。

如果你还没有踏上 Loki 之旅，那么随着 Loki 3.0 的发布，现在正是时候！

针对不同的部署模式，有多种部署方式可选：Helm、Tanka、Docker 或 Docker Compose、本地安装，以及从源码构建。关于所有这些方式的更多细节，可以参阅 [Grafana Loki 安装指南](https://grafana.com/docs/loki/latest/setup/install/?pg=how-to-customize-your-loki-deployment-with-ansible&plcmt=in-text)。

这些安装方式都很好，各自达成了目的并为用户提供了灵活性，让你能以适配自己具体场景的方式部署 Loki。但请允许我介绍另一种方式——Ansible Loki Role。该 role 支持 Debian、Ubuntu 与 Red Hat。它最初从 [Voidquark 的 Loki 仓库](https://github.com/voidquark/loki)迁移到 [Grafana Ansible collection](https://github.com/grafana/grafana-ansible-collection)，我很高兴能参与该 role 的持续维护与改进。

出于可扩展性的考虑，Loki 的部署主要聚焦于 Kubernetes。但如果你还没到那个阶段呢？或者你只是想做个实验？又或者你是一个小组织，希望部署 Loki，而你本来就熟悉 Ansible？那么你来对地方了。让我们开始搭建这个 Ansible role。

## 开始前的准备

- 确保你已部署了 Ansible controller。
- 在 Ansible controller 上安装 Ansible Grafana collection。
- 熟悉 Ansible Loki Role 的 [README](https://github.com/grafana/grafana-ansible-collection/blob/main/roles/loki/README.md)。
- 创建一个简单的默认 playbook，或按需定制它。

我假设你已经搭好 Ansible，并读过 Loki role 的 README 以更熟悉它。

现在，开始安装 Ansible Grafana collection：

```bash
ansible-galaxy collection install grafana.grafana
```

## 如何使用默认部署

我们来演示一个开箱即用、使用默认配置的部署。

首先，创建一个名为 `function_loki-default.play` 的 playbook。这个 playbook 很直接，用默认设置部署 Loki。

```yaml
- name: Deploy Loki using the default configuration
  hosts: loki
  become: true
  roles:
    - role: grafana.grafana.loki
```

接着，执行这个 playbook 来部署 Loki：

```bash
ansible-playbook function_loki-default.play
```

Loki 的默认部署现在已经就位，但大多数人会想按自己的需求做些调整。让我们继续看如何定制。

## 如何定制你的部署

如果你想多折腾一点呢？你不受限制！你可以按自己的意愿精确配置每个组件。我们来看一个例子，其中我们会用到：

- 文件系统存储
- 带 Alertmanager 的 ruler
- 一条简单的 SSH 告警规则
- 保留期为四周的 compactor
- 其他自定义参数

我们为这个定制部署创建一个名为 `function_loki-customized.play` 的 playbook：

```yaml
- name: Deploy Loki using the local filesystem
  hosts: loki
  become: true
  roles:
    - role: grafana.grafana.loki
  vars:
    loki_querier:
      max_concurrent: 16
      engine:
        max_look_back_period: 672h
    loki_storage_config:
      tsdb_shipper:
        active_index_directory: "{{ loki_working_path }}/tsdb-index"
        cache_location: "{{ loki_working_path }}/tsdb-cache"
      filesystem:
        directory: "{{ loki_working_path }}/chunks"
    loki_ingester:
      wal:
        enabled: true
        dir: "{{ loki_working_path }}/wal"
      lifecycler:
        address: 127.0.0.1
        ring:
          kvstore:
            store: inmemory
          replication_factor: 1
        final_sleep: 0s
      chunk_idle_period: 1h
      max_chunk_age: 2h
      chunk_target_size: 1048576
      query_store_max_look_back_period: 672h
    loki_limits_config:
      split_queries_by_interval: 0
      reject_old_samples: true
      reject_old_samples_max_age: 168h
      max_query_length: 0
      max_query_series: 50000
      retention_period: 672h
      allow_structured_metadata: false
      max_query_lookback: 672h
    loki_compactor:
      working_directory: "{{ loki_working_path }}/compactor"
      compaction_interval: 10m
      retention_enabled: true
      retention_delete_delay: 2h
      retention_delete_worker_count: 150
      delete_request_store: filesystem
    loki_common:
      path_prefix: "{{ loki_working_path }}"
      storage:
        filesystem:
          rules_directory: "{{ loki_working_path }}/rules"
      replication_factor: 1
      ring:
        instance_addr: 127.0.0.1
        kvstore:
          store: inmemory
    loki_ruler:
      rule_path: "{{ loki_working_path }}/rules_tmp"
      ring:
        kvstore:
          store: inmemory
      enable_api: true
      enable_alertmanager_v2: true
      alertmanager_url: http://localhost:9093
    loki_ruler_alerts:
      - name: Logs.sshd
        rules:
        - alert: SshLoginFailed
          expr: |
            count_over_time({job=~"secure"} |="sshd[" |~": Failed|: Invalid|: Connection closed by authenticating user" | __error__="" [15m]) > 6
          for: 0m
          labels:
            severity: critical
          annotations:
            summary: "{% raw %}SSH authentication failure (instance {{ $labels.instance }}).{% endraw %}"
            description: "{% raw %}Increase of SSH authentication failures in last 15 minutes\n VALUE = {{ $value }}{% endraw %}"
```

现在你的定制化 Loki 实例已部署并可用，下一步是把日志发送到 Loki。有多种方式把日志发送到 Loki，例如使用 Grafana Alloy 或 Promtail。所有方式都在[文档的这一节](https://grafana.com/docs/loki/latest/send-data/?pg=how-to-customize-your-loki-deployment-with-ansible&plcmt=in-text)中有说明。

日志进入 Loki 之后，你可以用 [LogCLI 工具](https://grafana.com/docs/loki/latest/query/logcli/?pg=how-to-customize-your-loki-deployment-with-ansible&plcmt=in-text)或 Grafana 来查询。不过，在 Grafana 里探索日志之前，你必须先在 Grafana 实例中连接「Loki」数据源。如果你是通过 Ansible 部署 Grafana，注意 Grafana Ansible role 也包含在同一个 collection 中。你可以在 inventory 中配置该数据源，然后重新运行 Grafana Ansible role。

如果你不使用 Ansible role，只需按[管理数据源文档](https://grafana.com/docs/grafana/latest/datasources/?pg=how-to-customize-your-loki-deployment-with-ansible&plcmt=in-text#manage-data-sources)中的说明添加数据源即可。

数据源配置好之后，访问你的 Grafana URL 后接「/explore」，选择「Loki」数据源即可开始探索日志。关于如何在 Grafana 中探索日志的更多细节，请查看[文档的这一节](https://grafana.com/docs/grafana/latest/explore/logs-integration/?pg=how-to-customize-your-loki-deployment-with-ansible&plcmt=in-text)。

还有一件事：该 role 是幂等的，设计为按与你的 inventory 一致的配置部署 Loki。如果你想清理并移除整个部署，只需使用 `loki_uninstall` tag。如果未指定 tag，role 会以部署模式运行。

```bash
ansible-playbook function_loki-customized.play -t loki_uninstall
```

## 下一步做什么？

你的 Loki 实例已经跑起来了——恭喜！我假设你的日志正在送达 Loki。

要继续学习 Loki，试着为你的需求打造出色的仪表盘。如果你需要灵感，可以看看 [NGINX 日志仪表盘](https://play.grafana.org/dashboards/f/EVO2J4Hnz/)或[我的仪表盘](https://grafana.com/orgs/voidquark?pg=how-to-customize-your-loki-deployment-with-ansible&plcmt=in-text)，例如 SSH Logs、Promtail Monitoring、SUDO Logs 或 Nextcloud Logs，它们都以 Loki 作为数据源。你也可以进一步研究 [Loki 配置](https://grafana.com/docs/loki/latest/configure/?pg=how-to-customize-your-loki-deployment-with-ansible&plcmt=in-text)与 [Loki role](https://github.com/grafana/grafana-ansible-collection/tree/main/roles/loki)文档。

祝你部署顺利，在 Loki 之旅中收获乐趣！如果管理整套 Loki 技术栈显得吃力，可以考虑 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-to-customize-your-loki-deployment-with-ansible&plcmt=in-text)。使用 Grafana Cloud，你可以享受免运维的日志管理，无需自己管理 Loki。

下图示意这个 Ansible role 的部署与卸载生命周期：

```
  ┌──────────────────┐
  │ Ansible controller│
  │  grafana.grafana  │
  │  collection       │
  └────────┬─────────┘
           │ inventory(hosts: loki)
           ▼
  ┌────────────────────────────────────────────────┐
  │  target host                                   │
  │  ┌──────────────────────────────────────────┐  │
  │  │ Loki                                     │  │
  │  │  · tsdb_shipper + filesystem storage     │  │
  │  │  · ingester(WAL, inmemory ring)          │  │
  │  │  · ruler → Alertmanager :9093            │  │
  │  │  · compactor(retention 672h = 4 周)      │  │
  │  └──────────────────────────────────────────┘  │
  └────────────────────────────────────────────────┘
       ▲ 幂等重跑                   │ -t loki_uninstall
       │ 对齐 inventory             ▼  完整卸载
```

> 💡 **译注**：这篇里最容易忽略的两点是**幂等**与 **tag**。role 每次运行都会把目标机对齐到 inventory 中声明的状态，因此你可以把它当作「声明式配置」反复执行；而 `-t loki_uninstall` 是唯一的反向操作入口，不加 tag 时 role 永远只做部署。另外提醒：示例里的 `replication_factor: 1`、`inmemory` ring 与 `filesystem` 存储都是**单机试用配置**，不适合生产——生产环境 Loki 通常用对象存储 + 分布式 ring，这也是作者说「部署主要聚焦 Kubernetes」的原因。

---

## 总结

**关键结论**

- 如果你还没有踏上 Loki 之旅，那么随着 Loki 3.0 的发布，现在正是时候！
- 创建一个简单的默认 playbook，或按需定制它
- 这些安装方式都很好，各自达成了目的并为用户提供了灵活性，让你能以适配自己具体场景的方式部署 Loki

**行文脉络**

- 开始前的准备
- 如何使用默认部署
- 如何定制你的部署
- 下一步做什么？

*（本段由正文结构与核心要点自动整理。）*
