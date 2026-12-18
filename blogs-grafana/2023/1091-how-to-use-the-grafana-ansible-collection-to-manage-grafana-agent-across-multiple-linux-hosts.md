# 如何用 Grafana Ansible collection 在多个 Linux 主机上管理 Grafana Agent

> 原文标题：How to use the Grafana Ansible collection to manage Grafana Agent across multiple Linux hosts
> 原文链接：https://grafana.com/blog/how-to-use-the-grafana-ansible-collection-to-manage-grafana-agent-across-multiple-linux-hosts/
> 发布日期：2023-01-06

---

## 核心要点

- Grafana Ansible collection 在 **1.1.0 版本**新增了 `grafana_agent` role，一条 playbook 即可在 8 台 Linux 主机上同时部署并管理 Grafana Agent。
- 安装只需一条命令：`ansible-galaxy collection install grafana.grafana:1.1.0`；扩容时改 `inventory` 再重跑 playbook 即可，无需逐台登录。
- 关键变量只有两个：`agent_config_local_path`（本地 Agent 配置路径）与 `systemd_config`（systemd unit 内容），后者用 `-config.expand-env` 让配置里的 `${HOSTNAME}` 在主机上展开。
- 日志与指标必须共用同一个 `instance` 标签（`${HOSTNAME:-default}`），否则无法从指标图直接跳到对应日志，事故排查会断链。
- 测试环境是 2×Ubuntu + 2×CentOS + 2×Fedora + 2×Debian 共 8 台，验证方式是在 Grafana Explore 里查 `{instance="centos-01"}`。

## 导读

这是一篇纯操作型教程，解决的是「监控主机一多，Agent 就管不过来」这个重复劳动问题。作者用 8 台混合发行版的 Linux 主机做演示，把 Grafana Ansible collection 的 `grafana_agent` role 从安装、写 inventory、写 Agent 配置、写 playbook 到验证数据入库完整走了一遍。真正的信息量集中在两处：一是 role 只暴露两个变量就把「配置下发 + systemd 托管」都包了；二是 `instance` 标签在日志与指标之间必须对齐，否则 Grafana 里那条从图跳到日志的关联链路就是断的。照抄命令能跑通，但理解这两个变量和标签的意义，才决定这套东西扩到几十台时还管不管得住。

---

任何尝试为多台机器搭监控的人都知道，在多台主机上管理多个 Grafana Agent 有多麻烦。为了让这件事轻松一些，我们最近在 [Grafana Ansible collection](https://grafana.com/docs/grafana-cloud/infrastructure-as-code/ansible/?pg=blog&plcmt=body-txt) 里加了一个 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) role，帮用户在多个 Linux 主机上管理 Agent。

（想知道如何上手 Grafana Cloud 的 Grafana Ansible collection？可以看我[上一篇博客](https://grafana.com/blog/2022/09/01/how-to-get-started-with-the-new-grafana-ansible-collection-for-grafana-cloud/?pg=how-to-use-the-grafana-ansible-collection-to-manage-grafana-agent-across-multiple-linux-hosts&plcmt=in-text)。）

在这篇教程里，我会带你用 `grafana_agent` 这个 Ansible role，同时在八台 Linux 主机上部署并管理 Grafana Agent，最终用 Grafana Cloud 把它们监控起来。

## 前置条件

- 一个 Grafana Cloud 账号（如果还没有，可以[免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)）
- Linux 主机
- 到这些 Linux 主机的 SSH 访问权限
- 足够在 Linux 主机上安装并使用 Grafana Agent 的账号权限

## 安装 Grafana Ansible collection

[Grafana Agent role](https://github.com/grafana/grafana-ansible-collection/tree/main/roles/grafana_agent) 是随 [1.1.0 版本](https://github.com/grafana/grafana-ansible-collection/releases/tag/1.1.0)进入 Grafana Ansible collection 的。

安装 Grafana Ansible collection，执行：

```
ansible-galaxy collection install grafana.grafana:1.1.0
```

## 测试环境

本教程里我用了八台 Linux 主机：两台 Ubuntu、两台 CentOS、两台 Fedora、两台 Debian。创建主机时我已经把公钥加了进去。

我的 Ansible inventory 放在名为 `inventory` 的文件里，内容如下：

```
146.190.208.216    # hostname = ubuntu-01
146.190.208.190    # hostname = ubuntu-02
137.184.155.128    # hostname = centos-01
146.190.216.129    # hostname = centos-02
198.199.82.174    # hostname = debian-01
198.199.77.93    # hostname = debian-02
143.198.182.156    # hostname = fedora-01
143.244.174.246    # hostname = fedora-02
```

**注意**：如果你要复制上面的文件，请把注释（`#`）去掉。

我还在 `inventory` 同一目录下放了一个 `ansible.cfg`，内容如下：

```
[defaults]
inventory = inventory  # Path to the inventory file
private_key_file = ~/.ssh/id_rsa   # Path to my private SSH Key
remote_user=root
```

## 安装 Grafana Cloud 的 Linux Node integration

我打算用 [Linux Node integration](https://grafana.com/blog/2022/05/17/how-to-correlate-logs-and-metrics-with-the-linux-node-integration-for-grafana-cloud/?pg=how-to-use-the-grafana-ansible-collection-to-manage-grafana-agent-across-multiple-linux-hosts&plcmt=in-text)，并顺带用上它自带的预构建 Grafana dashboard。用不用 integration 完全是可选的。拿到这些 dashboard 的步骤如下：

1. 在你的 Grafana Cloud 实例里点击 **Integrations and Connections**（闪电图标），然后搜索或导航到 **Linux Server** 磁贴。
2. 点击 Linux Server 磁贴，再点 **Install Integration**。
3. 这时你应该能看到预构建的 dashboard 了。

## 配置 Grafana Agent

这个例子里，我会用一份与 Linux integration 提供的配置相近、但做了几处改动的 Agent 配置。

在 `ansible.cfg` 和 `inventory` 所在目录下创建 `agent-config.yml`，写入下面的内容：

```
logs:
    configs:
        - name: default
          clients:
              - basic_auth:
                    password: <Grafana.com API Key>
                    username: <Logs User ID>
                url: https://<Loki URL>/loki/api/v1/push
          positions:
              filename: /tmp/positions.yaml
          target_config:
              sync_period: 10s
          scrape_configs:
              - job_name: varlogs
                static_configs:
                    - targets: [localhost]
                      labels:
                          instance: ${HOSTNAME:-default}
                          job: varlogs
                          __path__: /var/log/*log

metrics:
    configs:
        - name: integrations
          remote_write:
              - basic_auth:
                    password: <Grafana.com API Key>
                    username: <metrics User ID>
                url: https://<Prometheus URL>/api/prom/push
    global:
        scrape_interval: 60s
    wal_directory: /tmp/grafana-agent-wal

integrations:
    node_exporter:
        enabled: true
        instance: ${HOSTNAME:-default}
    prometheus_remote_write:
        - basic_auth:
              password: <Grafana.com API Key>
              username: <metrics User ID>
          url: https://<Prometheus URL>/api/prom/push
```

可以看到 `instance` 标签被设成了 `${HOSTNAME:-default}`，它会在 Linux 主机上被 `HOSTNAME` 环境变量的值替换。想了解变量替换的细节，请参考 [Grafana Agent 文档](https://grafana.com/docs/agent/latest/configuration/?pg=how-to-use-the-grafana-ansible-collection-to-manage-grafana-agent-across-multiple-linux-hosts&plcmt=in-text#variable-substitution)。

请确保日志和指标的 `instance` 标签一致。这样才能在事故发生时，从指标图快速跳到对应的日志，看清究竟发生了什么。

在这个例子里，我们按 [Linux integration 文档](https://grafana.com/docs/grafana-cloud/data-configuration/integrations/integration-reference/integration-linux-node/?pg=how-to-use-the-grafana-ansible-collection-to-manage-grafana-agent-across-multiple-linux-hosts&plcmt=in-text#scrape-systemd-and-os-logs-recommended)的描述，直接抓取 systemd journal 和日志文件。

> 💡 **译注**：为什么 `instance` 标签对齐这么重要？Grafana 的「从指标跳到日志」不是靠魔法，而是靠数据源之间共享的标签做查询拼接——你在某个 panel 上点一条异常的 CPU 曲线，Grafana 会把你点击时携带的 `instance` 值填进 Loki 查询的 label 过滤条件。如果 metrics 侧的 `instance` 是 `${HOSTNAME}`、logs 侧却硬编码了 `localhost`，这条跳转就会去查一个根本不存在的实例，返回空结果。用 `${HOSTNAME:-default}` 这种写法还有个额外好处：`:-` 是「取不到就用默认值」，容器里没设 HOSTNAME 也不会让整份配置渲染失败。同理，`-config.expand-env` 这个启动参数是必须的——Grafana Agent 默认不做环境变量展开，不加它 `${HOSTNAME}` 会被当成字面量原样写进标签。

## 使用 Grafana Agent Ansible role

在 `ansible.cfg` 和 `inventory` 同目录下创建 `deploy-agent.yml`，写入下面的内容：

```
- name: Install Grafana Agent
  hosts: all

  tasks:
      - name: Install Grafana Agent
        ansible.builtin.include_role:
            name: grafana.grafana.grafana_agent
        vars:
            agent_config_local_path: agent-config.yml
            systemd_config: |
                [Unit]
                Description=Grafana Agent
                [Service]
                User=grafana-agent
                Environment=HOSTNAME=%H
                ExecStart={{ agent_binary_location }}/agent-{{ linux_architecture }} -config.expand-env -config.file={{ agent_config_location }}/agent-config.yaml
                Restart=always
                [Install]
                WantedBy=multi-user.target
```

这个 Ansible playbook 调用了 `grafana.grafana` collection 中的 `grafana_agent` role。我们还传了两个变量：一个是 `agent_config_local_path`，指向 Agent 配置在本地的路径；另一个是 `systemd_config`，内容是 Grafana Agent 的 systemd service 配置。

想了解还能给 `grafana_agent` role 传哪些变量，请参考 [Grafana Ansible 文档](https://github.com/grafana/grafana-ansible-collection/tree/main/roles/grafana_agent#role-variables)。

运行这个 playbook：

```
ansible-playbook deploy-agent.yml
```

**注意：** `deploy-agent.yml`、`agent-config`、`ansible.cfg` 和 `inventory` 也可以按你的需要放在不同目录。

下图是这个 playbook 的执行结构：

![一条 playbook 通过 include_role 把 agent-config.yml 与 systemd unit 下发到 8 台主机，各主机的 Agent 再用各自的 HOSTNAME 作为 instance 标签推送日志与指标。](/images/posts/grafana/1091-how-to-use-the-grafana-ansible-collection-to-manage-grafana-agent-across-multiple-linux-hosts/01-playbook-fanout.svg)

## 确认日志与指标已进入 Grafana Cloud

日志和指标应该很快就会出现在 Grafana Cloud 里。验证方式是用 Explore 功能：点击竖向导航栏里的 Explore 图标（看起来像个指南针）。

查日志时，用页面顶部的下拉菜单选中你的 Loki 日志数据源，在 log browser 里执行查询 `{instance="centos-01"}`，其中 `centos-01` 是某台 Linux 主机的主机名。

如果没有任何日志行出现，说明日志没被采集。如果看到了日志行（如下例），就确认日志已经收到了。

查指标时，用页面顶部的下拉菜单选中 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 数据源，执行同样的查询。

如果没有任何指标出现，说明指标没被采集。如果你看到了指标图和表格（如下例），就确认指标已经收到了。

现在日志和指标都在 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 里了，你可以用 dashboard 方便地查看它们。下面是使用 Linux integration 后拿到的其中一个预构建 dashboard 的例子：

用上面 dashboard 里的 **Instance** 下拉菜单，你可以从部署了 Grafana Agent 的那些主机名（例如 `ubuntu-01`、`fedora-02` 等）里选择，然后开始监控它们。

## 结论

`grafana_agent` role 让用户可以非常轻松地在多台机器上同时部署 Grafana Agent，最终也让这些部署更容易管理。我在示例里用了八台，但完全可以更多。扩展也很简单：你只需要更新 inventory 文件并重跑 Ansible playbook（这一步也可以自动化）。

想进一步了解 Grafana Ansible collection，可以看它的 [GitHub 仓库](https://github.com/grafana/grafana-ansible-collection)或[文档](https://grafana.github.io/grafana-ansible-collection/)。你还能在 [Grafana Cloud 文档](https://grafana.com/docs/grafana-cloud/infrastructure-as-code/ansible/ansible-grafana-agent-linux/?pg=blog&plcmt=body-txt)里找到更多使用 Grafana Ansible collection 的教程。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 和 dashboard 最省事的方式。我们提供慷慨的永久免费额度，也有适配各种场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **一条 role 替代逐台手工**：`grafana.grafana.grafana_agent` 从 1.1.0 起可用，一条 `ansible-galaxy` 安装命令 + 一份 playbook，就能把 Agent 铺到 8 台混合发行版主机上；扩容时只改 `inventory` 重跑。
- **两个变量就是全部接口**：`agent_config_local_path` 负责把本地配置推上去，`systemd_config` 负责托管进程与重启策略，包括传 `-config.expand-env` 和注入 `Environment=HOSTNAME=%H`。
- **`instance` 标签是日志与指标的接缝**：两侧必须用同一个 `${HOSTNAME:-default}`，否则「从指标图跳到日志」这条排查路径直接失效。
- **验证要落到数据上**：在 Explore 里查 `{instance="centos-01"}`，能在 Loki 和 Prometheus 两个数据源里都拿到结果，才算部署成功——只看 playbook 返回 ok 不算。
- 适用边界：这套做法适合「主机数量在几十台量级、想用 IaC 管住配置漂移」的场景；如果主机是弹性伸缩、生命周期以分钟计的，容器化部署 Agent（或直接用 Grafana Alloy / Agent 的 Kubernetes 部署形态）会比 Ansible 更合适。
