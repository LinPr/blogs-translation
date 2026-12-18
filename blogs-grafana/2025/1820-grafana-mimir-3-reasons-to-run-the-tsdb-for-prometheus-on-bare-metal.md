# Grafana Mimir：在裸金属上运行这个 Prometheus TSDB 的三个理由

> 原文标题：Grafana Mimir: 3 reasons to run the TSDB for Prometheus on bare metal
> 原文链接：https://grafana.com/blog/grafana-mimir-3-reasons-to-run-the-tsdb-for-prometheus-on-bare-metal/
> 发布日期：2025-08-22

---


## 核心要点

- Kubernetes cluster-A 托管 Mimir cluster-1
- Mimir cluster-1 存放 Kubernetes cluster-B 的 metrics
- 无论是为了高效分配资源、灵活性、高可用还是可扩展性，在 Kubernetes 上运行 Grafana Mimir 都非常合理——但这并不是部署 Mimir 的唯一方式
- 取决于你的信息系统与组织架构，你可能处于这样一种位置：你是许多团队的服务提供方，你为 Kubernetes/平台团队提供内部的 metrics 服务
- 在这种场景下，你很可能至少有一个关键的循环依赖——运行 Kubernetes 集群的运维团队依赖他们的 metrics，而那些 metrics 存在你提供的服务里

## 导读

*Wilfried Roset 是一位带领 SRE 团队的工程经理，也是 Grafana Champion。Wilfried 目前在 OVHcloud 工作，专注于可持续性、韧性与工业化，以保证客户满意度。*（全文分 4 个小节展开。）

---

无论是为了高效分配资源、灵活性、高可用还是可扩展性，在 Kubernetes 上运行 Grafana Mimir 都非常合理——但这并不是部署 Mimir 的唯一方式。

[Mimir](https://grafana.com/oss/mimir/?pg=grafana-mimir-3-reasons-to-run-the-tsdb-for-prometheus-on-bare-metal&plcmt=in-text) 是 Grafana Labs 的水平可扩展、高可用、多租户 TSDB，用于 Prometheus metrics 的长期存储。本文中我将讲三个你可能想改用虚拟机（VM）和/或裸金属来运行它的理由。

## 你没有 Kubernetes

最明显的一条理由就是：你手上没有 Kubernetes 集群，所以无法把 Mimir——或任何其他东西——部署在上面。如果你处于这种情况，你可能会想用 [Puppet](https://grafana.com/docs/mimir/latest/set-up/puppet/?pg=grafana-mimir-3-reasons-to-run-the-tsdb-for-prometheus-on-bare-metal&plcmt=in-text) 或 Ansible 来部署你的 TSDB。与 Grafana 官方[文档](https://grafana.com/docs/grafana/latest/setup-grafana/installation/debian/?pg=grafana-mimir-3-reasons-to-run-the-tsdb-for-prometheus-on-bare-metal&plcmt=in-text)中的指引类似，在 Debian 系系统上只需几条命令：

```bash
sudo apt-get update
sudo apt-get install -y apt-transport-https software-properties-common wget
sudo mkdir -p /etc/apt/keyrings/
wget -q -O - https://apt.grafana.com/gpg.key | gpg --dearmor | sudo tee /etc/apt/keyrings/grafana.gpg > /dev/null
echo "deb [signed-by=/etc/apt/keyrings/grafana.gpg] https://apt.grafana.com stable main" | sudo tee -a /etc/apt/sources.list.d/grafana.list
sudo apt-get update
sudo apt-get install mimir
```

对于基于 RHEL 的系统，运行下面的命令（完整说明见[对应文档](https://grafana.com/docs/grafana/latest/setup-grafana/installation/redhat-rhel-fedora/?pg=grafana-mimir-3-reasons-to-run-the-tsdb-for-prometheus-on-bare-metal&plcmt=in-text)）：

```bash
sudo dnf install wget
wget -q -O gpg.key https://rpm.grafana.com/gpg.key
sudo rpm --import gpg.key
sudo bash -c 'cat << EOF > /etc/yum.repos.d/grafana.repo
[grafana]
name=grafana
baseurl=https://rpm.grafana.com
repo_gpgcheck=1
enabled=1
gpgcheck=1
gpgkey=https://rpm.grafana.com/gpg.key
sslverify=1
sslcacert=/etc/pki/tls/certs/ca-bundle.crt
EOF'
sudo dnf install mimir
```

## 你想打破循环依赖

取决于你的信息系统与组织架构，你可能处于这样一种位置：你是许多团队的服务提供方，你为 Kubernetes/平台团队提供内部的 metrics 服务。

在这种场景下，你很可能至少有一个关键的循环依赖——运行 Kubernetes 集群的运维团队依赖他们的 metrics，而那些 metrics 存在你提供的服务里。Kubernetes 集群上一次故障，哪怕很小，也可能对你的部署造成严重影响，进而影响对 metrics 的访问。

打破这个循环依赖的一种方式是：至少运行两个 Kubernetes 集群和两个 Mimir 集群：

- Kubernetes cluster-A 托管 Mimir cluster-1。
- Kubernetes cluster-B 托管 Mimir cluster-2。
- Mimir cluster-1 存放 Kubernetes cluster-B 的 metrics。
- Mimir cluster-2 存放 Kubernetes cluster-A 的 metrics。

用这种部署方式，你打破了循环依赖，代价是运维团队要运行的 Kubernetes 集群变多了。要注意跨 Kubernetes 的故障确实存在，设计信息系统时应把这一点考虑进去。

打破这类循环依赖的另一种方式是：根本不在 Kubernetes 上运行 Mimir。那样的话，我建议按上面「你没有 Kubernetes」一节所述的流程来做。

## 你想用硬核的方式学习

最后，你可能就是想抛开 Kubernetes，在它外面运行 Mimir，用硬核的方式弄懂它是怎么工作的。

Kubernetes 提供了如此多的特性、集成与自动化，有时会被误当成魔法。但只要有空闲时间，你就能在没有 *Kubernetes 魔法* 的情况下学到很多软件知识；Mimir 也不例外。

如果你在寻找下一个 metrics TSDB，我建议花些时间把你要用的软件的各个方面都看一看。你可以先从[入门指南](https://grafana.com/docs/mimir/latest/get-started/play-with-grafana-mimir/?pg=grafana-mimir-3-reasons-to-run-the-tsdb-for-prometheus-on-bare-metal&plcmt=in-text)开始，然后评估你的关键依赖。准备好之后，你可以选择[在 Kubernetes 上部署 Mimir](https://grafana.com/docs/mimir/latest/set-up/helm-chart/?pg=grafana-mimir-3-reasons-to-run-the-tsdb-for-prometheus-on-bare-metal&plcmt=in-text)，也可以选择裸金属。如果你选择裸金属部署 Mimir，并且像我前面提到的那样用 Puppet 管理配置，我们已经为你准备好[对应的模块](https://grafana.com/docs/mimir/latest/set-up/puppet/?pg=grafana-mimir-3-reasons-to-run-the-tsdb-for-prometheus-on-bare-metal&plcmt=in-text)。

## 在 Kubernetes 上运行 Mimir 与裸金属运行对比

虽然在 Kubernetes 上运行 Mimir 能带来许多好处，但也有一些潜在缺陷与注意事项需要了解。归根结底，决策取决于你具体的需求、资源与专业能力。

请权衡收益与潜在缺陷，并考虑做一次概念验证部署，以确定最适合你用例的做法。更具体地说，务必仔细看看裸金属部署的优缺点：

优点：

- 不需要 Kubernetes 集群就能部署
- 可以打破循环依赖
- 有机会不依赖 Kubernetes 的特性与自动化来了解这个软件本身

缺点：

- 可能需要更多手工配置与管理
- 可能增加部署与维护的复杂性

想与社区分享你的 Grafana 故事和 dashboard 吗？发邮件到 [stories@grafana.com](mailto:stories@grafana.com) 告诉我们！

---

下图示意「打破循环依赖」的交叉托管方案：

```
         ┌──────────────────────────┐      ┌──────────────────────────┐
         │  Kubernetes cluster-A     │      │  Kubernetes cluster-B     │
         │  ┌────────────────────┐  │      │  ┌────────────────────┐  │
         │  │  Mimir cluster-1   │  │      │  │  Mimir cluster-2   │  │
         │  │  存放 B 的 metrics  │  │      │  │  存放 A 的 metrics  │  │
         │  └─────────▲──────────┘  │      │  └─────────▲──────────┘  │
         └────────────┼─────────────┘      └────────────┼─────────────┘
                      │                                 │
                      │  remote_write                    │  remote_write
                      │                                 │
         ┌────────────┴─────────────┐      ┌────────────┴─────────────┐
         │  Kubernetes cluster-B     │      │  Kubernetes cluster-A     │
         │  (业务 + Prometheus)      │      │  (业务 + Prometheus)      │
         └──────────────────────────┘      └──────────────────────────┘

  A 挂了 → 查 metrics 的路径仍在 B 上（可用） → 能诊断 A 为什么挂
```

关键在于「存储 B 的监控数据的 Mimir 跑在 A 上，反之亦然」，这样任一集群故障时，另一侧仍能提供诊断数据。

> 💡 **译注**：**"循环依赖"这一段是全文最有价值的部分，因为它描述的是监控系统自身的可用性盲区**。先说清楚这个循环长什么样：Kubernetes 集群出问题 → 你想看 metrics 定位问题 → metrics 存在跑在这个集群上的 Mimir 里 → 拿不到 metrics → 无法定位。这不是理论问题，它是**"监控系统与被监控系统同生共死"**这个经典反模式的典型表现。文中给的解法（交叉托管）本质上就是把**故障域**拆开：A 的监控数据放在 B，B 的监控数据放在 A。**但要注意它引入的新风险**：两个集群之间的网络成为关键路径——这也是作者提醒"跨 Kubernetes 故障确实存在"的原因。所以交叉托管**适用于两个集群在地理/网络/供电上彼此独立的情况**；如果你的 A、B 其实在同一个机房、同一路电，那交叉托管只是换了个失效姿势。

> 💡 **译注**：**第二个替代方案（干脆不在 Kubernetes 上跑 Mimir）其实比交叉托管更彻底，也更值得认真考虑**。逻辑很简单：**监控系统的基础设施应该比被监控系统"更底层、更稳定"**。Kubernetes 是个高频变化的东西——升级、扩缩容、CNI 变更、节点回收，每一次都可能短暂影响上面跑的一切。而 TSDB 恰恰是那种"希望它别动"的组件：它有本地数据（WAL、TSDB block 缓存）、有状态的长期运行的进程。**把这个组合放到一台独立 VM 或裸金属上，你就同时获得了两件事**：监控平面不受业务集群变动的干扰，以及故障时"业务挂了但监控还在"的可用性保证。代价是运维方式要换一套（Puppet/Ansible/包管理器，而不是 Helm），这正是文中给出 apt/dnf 命令的原因。

> 💡 **译注**：**文中的 apt / dnf 安装命令值得细看，因为它揭示了 Mimir 的交付形态**：在这些命令里，`mimir` 是一个**系统包**（systemd 服务），装在 `/usr/bin/mimir`，配置在 `/etc/mimir`，数据和 WAL 在 `/var/lib/mimir`。**这意味着单机模式下 Mimir 的"单体模式（monolithic mode）"是官方支持并可生产使用的**——一个进程里同时跑 distributor、ingester、querier、store-gateway。这个认知很重要：很多人以为 Mimir 必须分布式部署（几十个微服务），其实对小规模场景，**单进程 + 本地磁盘**完全够用，运维复杂度骤降。等你数据量上来了，再切到微服务模式或 Helm chart，架构和 API 都不用变。

> 💡 **译注**：**"用硬核的方式学习"这一条听起来像情怀，但它背后有一个非常实际的技术判断：Kubernetes 会隐藏你对依赖关系的认知**。举个文中没展开的例子——在 Kubernetes 上，你从不关心 Mimir 的 ingester 需要多少本地磁盘、它和 store-gateway 之间怎么通信、membership ring 存在哪、Pod 重启后 WAL 还在不在。K8s 帮你搞定了这些，但也让你**在出故障时无法回答"到底哪一环坏了"**。作者的建议（先在裸金属上跑一遍再上 K8s）在 SRE 圈里是常见做法，理由就是：**先建立心理模型，再用抽象**。反过来做（先上 K8s 再回头学）会在第一次线上故障时付出代价。

> 💡 **译注**：**最后那个「优点/缺点」清单看起来平淡，但它漏掉了一个决策时最该考虑的因素：谁维护它**。文中两条缺点——"更多手工配置"和"更高的部署维护复杂度"——翻译成人力语言是：**你需要有人会 Puppet/Ansible、会调 systemd、会管磁盘和证书**。在 Kubernetes 上，这些能力被平台团队集中提供；裸金属上，它们落到了你的 metrics 团队头上。所以真正的决策问题往往不是"Mimir 在哪种部署方式下性能更好"，而是**"你的团队有没有运维非容器化有状态服务的肌肉"**。如果有（比如你们本来就在跑裸金属数据库），裸金属部署会非常顺手；如果没有，那些"手工配置"会在半年后变成技术债。作者的措辞很克制——"考虑做一次概念验证部署"——这其实是最负责任的建议：**别在架构评审会上争论，跑两周再决定**。

---

## 总结

**关键结论**

- Kubernetes cluster-A 托管 Mimir cluster-1
- Mimir cluster-1 存放 Kubernetes cluster-B 的 metrics
- 无论是为了高效分配资源、灵活性、高可用还是可扩展性，在 Kubernetes 上运行 Grafana Mimir 都非常合理——但这并不是部署 Mimir 的唯一方式

**行文脉络**

- 你没有 Kubernetes
- 你想打破循环依赖
- 你想用硬核的方式学习
- 在 Kubernetes 上运行 Mimir 与裸金属运行对比

*（本段由正文结构与核心要点自动整理。）*
