# 如何用 Ansible 部署 Grafana Mimir

> 原文标题：How to set up Grafana Mimir using Ansible
> 原文链接：https://grafana.com/blog/how-to-set-up-grafana-mimir-using-ansible/
> 发布日期：2024-07-24

---


## 核心要点

- 3 台可通过 SSH 访问且权限足够的 Linux 主机
- Ansible inventory 存放在名为 inventory 的文件中，每行一个主机 IP，如下所示（展示了 3 台主机）
- 请确认你的 Ansible 配置与版本支持 collection，因为该特性自 Ansible 2.9 起引入
- 自 2022 年起，Grafana Labs 通过其 Grafana Ansible collection支持 Ansible 用户
- 自 5.0.0 版本起，Mimir role已包含在 Grafana Ansible collection 中

## 导读

*Gerard van Engelen 是一位经验丰富的 DevOps 工程师，他通过把复杂问题类比成更简单的日常场景来保障产品质量。这种方式有助于交付价值，确保产品不仅被正确地构建出来，也提供正确的功能。*（全文分 6 个小节展开。）

---

[Ansible](https://www.ansible.com/) 在系统管理员与 DevOps 从业者中很受欢迎，他们用它来自动化配置管理、应用部署与编排等 IT 任务。

自 2022 年起，Grafana Labs 通过其 [Grafana Ansible collection](https://grafana.com/docs/grafana-cloud/infrastructure-as-code/ansible/?pg=how-to-set-up-grafana-mimir-using-ansible&plcmt=in-text)支持 Ansible 用户。这个 Ansible collection 包含 Grafana、OpenTelemetry Collector、Grafana Alloy，以及用于供给 Grafana 资源的模块，旨在帮助 Grafana 管理员。现在我们又加入了 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=how-to-set-up-grafana-mimir-using-ansible&plcmt=in-text) 部署能力，因此也能支持 Mimir 配置了。

本指南将带你了解如何用 [Grafana Ansible collection](https://github.com/grafana/grafana-ansible-collection)中的 `mimir` role，在多台 Linux 主机上部署并管理 Mimir。随后我们会展示如何在 Grafana 中探索你的数据。

## 开始之前

开始之前，你应当具备：

- 3 台可通过 SSH 访问且权限足够的 Linux 主机
- 基础系统中已安装 Ansible

## 安装 Grafana Ansible collection

自 5.0.0 版本起，[Mimir role](https://github.com/grafana/grafana-ansible-collection/tree/main/roles/mimir)已包含在 Grafana Ansible collection 中。

要安装 Grafana Ansible collection，运行这条命令：

```bash
ansible-galaxy collection install grafana.grafana:4.0.0
```

## 创建 Ansible inventory 文件

接下来，配置主机并创建 inventory 文件。

1. 创建一个 Ansible inventory 文件。

Ansible inventory 存放在名为 `inventory` 的文件中，每行一个主机 IP，如下所示（展示了 3 台主机）：

```text
146.190.208.216    # hostname = mimir-01
146.190.208.190    # hostname = mimir-02
146.190.208.190    # hostname = mimir-03
```

> **注意：** 如果你要复制上面的文件，请删掉注释（#）。

1. 在与 `inventory` 同一目录下创建一个 `ansible.cfg` 文件，填入以下内容：

   [defaults] inventory = inventory # Path to the inventory file private\_key\_file = ~/.ssh/id\_rsa # Path to my private SSH Key remote\_user=root

## 使用 Mimir Ansible role

接下来你将创建一个 Ansible playbook，调用 `grafana.grafana` Ansible collection 中的 `mimir` role。

使用 Mimir Ansible role 的步骤：

首先，在与 `ansible.cfg`、inventory 相同的目录下创建名为 `deploy-mimir.yml` 的文件，并加入下面的配置。

和其他 role 一样，Mimir 现在已可通过 [Ansible Galaxy](https://galaxy.ansible.com/ui/) 获取。你可以用下面的命令安装该 collection：

```bash
ansible-galaxy collection install grafana.grafana
```

collection 安装好之后，就可以在 playbook 里这样使用 `mimir` role：

```yaml
- hosts: all
  roles:
   - role: grafana.grafana.mimir
```

这样 Ansible 就知道要在 `grafana.grafana` collection 中查找 `mimir` role。请确认你的 Ansible 配置与版本支持 collection，因为该特性自 Ansible 2.9 起引入。

## 用 Ansible collection 配置 Mimir

得益于配置模板化，Mimir role 的可配置性很高。如果你想以 HA 方式运行 Mimir，只需在 playbook 中加入以下变量：

```yaml
- name: Install Mimir
 hosts: all
 become: true

tasks:
  - name: Install Mimir
    ansible.builtin.include_role:
      name: grafana.grafana.mimir
    vars:
      mimir_storage:
   # You can use different object store backends, use Minio for local development
        storage:
          backend: s3
          s3:
            endpoint: {{ endpoint }}
            access_key_id: {{ acces_key_id }}
            secret_access_key: {{ secret_acces_key }}
            insecure: true # False when using https
            bucket_name: mimir

          # Blocks storage requires a prefix when using a common object storage bucket.
          mimir_blocks_storage:
          storage_prefix: blocks
          tsdb:
              dir: "{{ mimir_working_path}}/ingester"

          # Use memberlist, a gossip-based protocol, to enable the 3 Mimir replicas   to communicate
          mimir_memberlist:
            join_members:
            - mimir-01:7946
            - mimir-02:7946
            - mimir-03::7946
```

这个 playbook 调用了 `grafana.grafana` Ansible collection 中的 `mimir` role。其中的 Mimir 配置会在三台主机上安装 Mimir、确保这些主机能互相通信，并启用对象存储后端。

要了解还能给 `mimir` role 传入哪些其他变量，请参考 [Grafana Ansible 文档](https://github.com/grafana/grafana-ansible-collection/tree/main/roles/mimir#role-variables)。

要运行该 playbook，执行这条命令：

```bash
ansible-playbook deploy-mimir.yml
```

> 注意：你可以按需把 `deploy-mimir.yml`、`ansible.cfg` 与 `inventory` 放在不同目录中。

## 检查指标在 Mimir 中是否可用

由于我们以复制方式做 HA 运行 Mimir，你需要自行配置负载均衡，才能充分发挥 Mimir 的能力。如果配好了负载均衡，你就能用选定的主机名在 Grafana 中添加数据源。

**检查指标：**

1. **找到 Explore 区域。** 在 Grafana 左侧垂直导航栏中找到 Explore 图标（看起来像一个指南针）并点击它。
2. **选择你的 Prometheus 数据源。** 页面顶部有一个下拉菜单，用它选择你已添加的 Prometheus 数据源。
3. **运行一次测试查询。** 输入查询 `{name="mimir-01"}`。
4. **查看指标。** 运行查询后，如果你看到一张图和一张含数据的表（类似下图示例），说明指标已被正确抓取并展示。
5. **探索更多指标。** 探索其他指标——例如 CPU 负载、内存使用、磁盘 I/O、网络带宽——并创建仪表盘以洞察系统性能。

如果你没看到任何数据，可能意味着指标没有被按预期采集。排障时，运行这条命令检查 Mimir 服务的状态：

```bash
sudo systemctl status mimir.service
```

如果 Mimir 服务没有运行，可能是配置语法有问题，或者你需要进一步调试。需要帮助的话，看看关于[正确配置 Mimir](https://grafana.com/docs/mimir/latest/configure/?pg=how-to-set-up-grafana-mimir-using-ansible&plcmt=in-text)的文档。

下图示意这套 Ansible 部署的结构：

```
  ┌──────────────────────────┐
  │ 控制机（base system）    │
  │  ansible-playbook        │
  │   deploy-mimir.yml       │
  │   ansible.cfg            │
  │   inventory              │
  └────────────┬─────────────┘
               │ SSH 分发 role：grafana.grafana.mimir
               ├──────────────────┬──────────────────┐
               ▼                  ▼                  ▼
  ┌────────────────────┐ ┌────────────────────┐ ┌────────────────────┐
  │ mimir-01           │ │ mimir-02           │ │ mimir-03           │
  │  mimir.service     │ │  mimir.service     │ │  mimir.service     │
  └─────────┬──────────┘ └─────────┬──────────┘ └─────────┬──────────┘
            │  memberlist（gossip，7946 端口互相注册）      │
            └──────────────────┼──────────────────────────┘
                               ▼
                    ┌────────────────────────┐
                    │ 对象存储（S3 / Minio） │
                    │  块存储，prefix=blocks │
                    └────────────┬───────────┘
                                 │ 需自行加负载均衡
                                 ▼
                    ┌────────────────────────┐
                    │ Grafana                │
                    │  Prometheus 数据源     │
                    │  Explore / 仪表盘      │
                    └────────────────────────┘
```

> 💡 **译注**：这份 playbook 里有三处是理解 Mimir 架构的关键。`mimir_memberlist.join_members` 里的 `7946` 是 **memberlist** 的 gossip 端口：Mimir 各组件通过它互相发现，而不是依赖外部注册中心，所以三台机器必须能互通这个端口。`mimir_blocks_storage.storage_prefix` 指向共享对象存储里的一个前缀——**多个 Mimir 集群共用一个 bucket 时必须靠 prefix 隔离**，否则会互相踩数据。最后，以复制方式跑的 Mimir 各副本都能接收写入与查询，但 Ingester 的 series 分散在不同副本上，所以作者强调「必须自己加负载均衡」——但这只是最基本的要求，真正的查询完整性要靠 Mimir 内建的 shuffle sharding 与查询时的副本合并来保证。

---

## 总结

**关键结论**

- 3 台可通过 SSH 访问且权限足够的 Linux 主机
- Ansible inventory 存放在名为 inventory 的文件中，每行一个主机 IP，如下所示（展示了 3 台主机）
- 请确认你的 Ansible 配置与版本支持 collection，因为该特性自 Ansible 2.9 起引入

**行文脉络**

- 开始之前
- 安装 Grafana Ansible collection
- 创建 Ansible inventory 文件
- 使用 Mimir Ansible role
- 用 Ansible collection 配置 Mimir
- 检查指标在 Mimir 中是否可用

*（本段由正文结构与核心要点自动整理。）*
