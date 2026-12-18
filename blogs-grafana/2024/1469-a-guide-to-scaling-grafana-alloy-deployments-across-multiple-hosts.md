# 跨多主机扩展 Grafana Alloy 部署指南

> 原文标题：A guide to scaling Grafana Alloy deployments across multiple hosts
> 原文链接：https://grafana.com/blog/a-guide-to-scaling-grafana-alloy-deployments-across-multiple-hosts/
> 发布日期：2024-04-16

---


## 核心要点

- Ansible inventory 保存在名为 inventory 的文件里，每行列出主机 IP（示例 8 台主机）
- Alloy role 从 4.0.0 版本起就包含在 Grafana Ansible collection 中
- 1. 创建 Ansible inventory 文件
- 1. 在 inventory 所在目录下创建 ansible.cfg 文件，填入以下内容
- 1. 在 ansible.cfg 与 inventory 所在目录下创建名为 deploy-alloy.yml 的文件，加入下面的配置

## 导读

上周我们[介绍了 Grafana Alloy](https://grafana.com/blog/2024/04/09/grafana-alloy-opentelemetry-collector-with-prometheus-pipelines/?pg=a-guide-to-scaling-grafana-alloy-deployments-across-multiple-hosts&plcmt=in-text) —— 它是我们的 OpenTelemetry Collector 发行版，内置 Prometheus pipeline，支持 metric、log、trace 与 profile。看到社区接纳 Alloy 我们很兴奋，也希望能帮大家尽可能轻松地使用它、扩展它。（全文分 6 个小节展开。）

---

许多需要在多台主机上部署与管理软件的开发者会选用 Ansible，因为它易用且灵活。这也让 Ansible 成为部署 Grafana Alloy 的绝佳选择 —— 它简化了与 Alloy 相关的安装、配置与管理任务的自动化。

本指南将带你用 `alloy` role 搭配 [Grafana Ansible collection](https://github.com/grafana/grafana-ansible-collection)，在多台 Linux 主机上部署与管理 Alloy，然后演示如何在 Grafana 里探索这些数据。

## 开始之前

开始前，你应该准备好：

- 可通过 SSH 访问、权限足够的 Linux 主机
- 基础系统上已安装 Ansible

## 安装 Grafana Ansible collection

[Alloy role](https://github.com/grafana/grafana-ansible-collection/tree/main/roles/alloy) 从 4.0.0 版本起就包含在 Grafana Ansible collection 中。

要安装 Grafana Ansible collection，运行：


```
ansible-galaxy collection install grafana.grafana:4.0.0
```

## 创建 Ansible inventory 文件

接下来，你要配置主机并创建 inventory 文件。

1. 创建 Ansible inventory 文件。

Ansible inventory 保存在名为 `inventory` 的文件里，每行列出主机 IP（示例 8 台主机）：


```
146.190.208.216    # hostname = ubuntu-01
146.190.208.190    # hostname = ubuntu-02
137.184.155.128    # hostname = centos-01
146.190.216.129    # hostname = centos-02
198.199.82.174      # hostname = debian-01
198.199.77.93        # hostname = debian-02
143.198.182.156    # hostname = fedora-01
143.244.174.246    # hostname = fedora-02
```

> **注意**：如果你直接复制上面的文件，请去掉注释（#）。

1. 在 `inventory` 所在目录下创建 `ansible.cfg` 文件，填入以下内容：

   [defaults] inventory = inventory # Path to the inventory file private\_key\_file = ~/.ssh/id\_rsa # Path to my private SSH Key remote\_user=root

## 使用 Alloy Ansible role

接下来，你要创建一个 Ansible playbook，调用 `grafana.grafana` Ansible collection 里的 `alloy` role。

要使用 Alloy Ansible role：

1. 在 `ansible.cfg` 与 `inventory` 所在目录下创建名为 `deploy-alloy.yml` 的文件，加入下面的配置。


```
- name: Install Alloy
  hosts: all
  become: true

  tasks:
      - name: Install Alloy
        ansible.builtin.include_role:
            name: grafana.grafana.alloy
        vars:
            config: |
                prometheus.scrape "default" {
                  targets = [{"__address__" = "localhost:12345"}]
                  forward_to = [prometheus.remote_write.prom.receiver]
                }
                prometheus.remote_write "prom" {
                  endpoint {
                      url = "<YOUR_PROMETHEUS_PUSH_ENDPOINT>"

                      basic_auth {
                      username = "149xxx"
                      password = "glc_xxx"
                    }
                  }
                }
```

这个 playbook 调用 `grafana.grafana` Ansible collection 里的 `alloy` role。playbook 中的 Alloy 配置会把 Linux 主机的指标发送到你的 Prometheus 数据源。

请参考 [Grafana Ansible 文档](https://github.com/grafana/grafana-ansible-collection/tree/main/roles/alloy#role-variables)，了解还能向 `alloy` role 传入哪些其他变量。

1. 要运行这个 playbook，执行：

   ansible-playbook deploy-alloy.yml

> **注意：** 你可以根据需要把 `deploy-alloy.yml`、`ansible.cfg` 与 `inventory` 放在不同目录。

## 检查指标是否正在摄入 Prometheus

如果你已添加 Prometheus 数据源，指标很快就会在 Grafana 里可用。

要验证这一点，使用 **Explore** 功能。在左侧垂直导航栏点击 Explore 图标（指南针图标）。

检查指标的步骤：

1. **找到 Explore 区域**。在 Grafana 左侧垂直导航栏找到 Explore 图标（长得像指南针）并点击。
2. **选择你的 Prometheus 数据源**。页面顶部有一个下拉菜单，用它选中你添加的 Prometheus 数据源。
3. **运行测试查询**。输入查询 `{instance="centos-01"}`，其中 `"centos-01"` 应替换为你某台 Linux 主机的主机名。这只是个让你上手的示例，请按实际主机名修改。
4. **检查指标**。执行查询后，如果你看到图形与带数据的表格（类似下图示例），说明指标正被正确抓取与展示。

%3Aquality(90)%2F&w=3840&q=75)

1. **探索更多指标**。探索其他指标 —— 比如 CPU 负载、内存用量、磁盘 IO、网络带宽 —— 并创建仪表盘，从而洞察系统性能。

如果什么数据都看不到，可能是指标没有被按预期采集。排查时，先运行下面的命令查看 Alloy 服务状态：


```
sudo systemctl status alloy.service
```

如果 Alloy 服务没在运行，可能是配置语法有问题，或者需要进一步调试。需要帮助时，可以看看关于[正确配置 Alloy](https://grafana.com/docs/alloy/latest/concepts/configuration-syntax/?pg=a-guide-to-scaling-grafana-alloy-deployments-across-multiple-hosts&plcmt=in-text) 与[排查常见问题](https://grafana.com/docs/alloy/latest/tasks/debug/?pg=a-guide-to-scaling-grafana-alloy-deployments-across-multiple-hosts&plcmt=in-text)的文档。

## 下一步：配置 clustering

一旦你在多台 Linux 主机上把 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt) 跑起来了，下一步就是把它配置成 clustering，以提升性能与可靠性。这套设置让各个 Alloy 实例协作起来，高效分担工作负载，并确保你的监控系统即便在高负载下依然可用。

关于如何为 Alloy 配置 clustering 的详细指引（包含分步说明与最佳实践），请参考我们的[文档](https://grafana.com/docs/alloy/latest/concepts/clustering/?pg=a-guide-to-scaling-grafana-alloy-deployments-across-multiple-hosts&plcmt=in-text)。

下图把这份指南的部署链路画出来：

```
  ┌─────────────────────── 控制节点（你的机器）───────────────────────┐
  │  inventory          列出每台目标主机 IP                          │
  │  ansible.cfg        指向 inventory + SSH 私钥 + remote_user      │
  │  deploy-alloy.yml   调用 grafana.grafana.alloy role              │
  │                     并内嵌 Alloy 配置：                          │
  │                       prometheus.scrape "default"                │
  │                         └─ forward_to ──┐                        │
  │                       prometheus.remote_write "prom"             │
  │                         └─ url/basic_auth                        │
  └───────────────────────────┬──────────────────────────────────────┘
                              │ ansible-playbook deploy-alloy.yml
                              │ （SSH，become: true）
        ┌─────────┬─────────┬─┴───────┬─────────┬─────────┐
        ▼         ▼         ▼         ▼         ▼         ▼
  ┌─────────┐┌─────────┐┌─────────┐┌─────────┐┌─────────┐┌─────────┐
  │ubuntu-01││ubuntu-02││centos-01││centos-02││debian-01││fedora-01│
  │         ││         ││         ││         ││         ││         │
  │  Alloy  ││  Alloy  ││  Alloy  ││  Alloy  ││  Alloy  ││  Alloy  │
  │ scrape  ││ scrape  ││ scrape  ││ scrape  ││ scrape  ││ scrape  │
  │ 本地目标 ││ 本地目标 ││ 本地目标 ││ 本地目标 ││ 本地目标 ││ 本地目标 │
  └────┬────┘└────┬────┘└────┬────┘└────┬────┘└────┬────┘└────┬────┘
       └──────────┴──────────┴────┬─────┴──────────┴──────────┘
                                  │ remote_write（HTTPS + basic_auth）
                                  ▼
                          ┌───────────────┐
                          │ Prometheus    │
                          │ 数据源         │
                          │ (Grafana Cloud│
                          │  或自建)       │
                          └───────┬───────┘
                                  │
                                  ▼
                          ┌───────────────┐
                          │ Grafana       │
                          │ Explore 查询   │
                          │ {instance=…}  │
                          └───────────────┘
```

注意每一台 Alloy 都是**独立配置的**：playbook 用同一个配置模板往每台机器上推，但每台机器只抓自己本地的目标，写向同一个 Prometheus 端点。

> 💡 **译注**：几个要点。第一，**role 与 playbook 的分工**：`grafana.grafana.alloy` 这个 role 负责「装包、写配置、起服务、设开机自启」这一整串动作，而 playbook 里的 `config:` 变量就是你写给 Alloy 的 `.alloy` 配置正文 —— 所以你在 playbook 里看到的 `prometheus.scrape` / `prometheus.remote_write` 就是 Alloy 组件语法（也就是本文发布时刚从 River 改名过来的那套语法），不是 Prometheus 的 YAML。第二，**`forward_to` 是 Alloy 组件的连线方式**：每个组件声明自己的输出 receiver 列表，接收方是另一个组件的 `.receiver` 字段 —— 这就是 Alloy 里「pipeline」的实现方式，靠引用而非隐式传递。第三，**`become: true` 不能省**：安装系统包、注册 systemd 服务都需要 root，这也是 `ansible.cfg` 里 `remote_user=root` 的原因；生产环境更推荐普通用户 + sudo。第四，**`ansible.cfg` 在原文里是被压成一行的**（因为 staging 里换行丢失），这里保留原样；实际使用时应该按标准 INI 格式分行写，否则 Ansible 解析会报错。第五，**clustering 解决的是「同一目标被多台重复抓取」的问题**：多主机各自 `prometheus.scrape` 本机目标没问题，但如果多台 Alloy 都去抓同一批集中式目标（例如一批 Exporter），就会产生重复样本；开 clustering 后它们按哈希分片，各自只抓一部分，并且互为副本保证高可用 —— 这也是 1463 那篇里说 Alloy「原生 clustering」的实际用途。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- Ansible inventory 保存在名为 inventory 的文件里，每行列出主机 IP（示例 8 台主机）
- Alloy role 从 4.0.0 版本起就包含在 Grafana Ansible collection 中
- 1. 创建 Ansible inventory 文件

**行文脉络**

- 开始之前
- 安装 Grafana Ansible collection
- 创建 Ansible inventory 文件
- 使用 Alloy Ansible role
- 检查指标是否正在摄入 Prometheus
- 下一步：配置 clustering

*（本段由正文结构与核心要点自动整理。）*
