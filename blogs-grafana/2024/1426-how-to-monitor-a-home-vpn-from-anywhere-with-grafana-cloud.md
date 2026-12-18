# 如何用 Grafana Cloud 随时随地监控家庭 VPN

> 原文标题：How to monitor a home VPN from anywhere with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-a-home-vpn-from-anywhere-with-grafana-cloud/
> 发布日期：2024-02-24

---


## 核心要点

- 像 1Password 这样的密码管理器使用零知识平台，代表了一种更安全的方案
- %3Aquality(90)%2F&w=3840&q=75)
- 查询 C 以查询 B 为输入，应用 IS ABOVE 0 阈值
- pending period 是 1m，意味着告警可以处于越界状态一分钟之后才触发
- 当然，我这么做时必须确保网络安全，于是决定部署一个简单又安全的 VPN

## 导读

我是 Grafana Labs 的一名资深解决方案工程师，但最近我发现自己是在家里的 homelab 里解决一个真实世界的问题。（全文分 4 个小节展开。）

---

问题是这样：我在家里跑了一些服务，希望出门在外时也能访问家庭网络。当然，我这么做时必须确保网络安全，于是决定部署一个简单又安全的 VPN。

我采用的实现方式是用 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=in-text) 采集 VPN 访问日志，并把它们发送到 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt)。Grafana Cloud Logs 与 [Grafana Incident Response Management](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 集成，可以在任何用户登录 VPN 时发送 [Slack 通知](https://grafana.com/docs/grafana-cloud/alerting-and-irm/oncall/manage/notify/slack/?pg=blog&plcmt=body-txt)。这确保我能知道任何对我网络的未授权访问，也带来了我在这套实现中想要的安心感。

这是一个非常有趣的项目，它教会我如何把 Grafana Cloud 的许多不同部分集成起来：日志摄取、日志查询、告警，以及接入外部通知系统。它也帮助我了解自家产品套件，从而能在工作中更好地支持客户。

更酷的是：我使用的 VPN 服务是免费的，所以任何具备所需硬件的人都能用 [Grafana Cloud 免费套餐](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)做到同样的事。

本文中，我将说明我是如何把这一切搭起来的。

## 一点背景

开始这一切之前，我在运行一种 VPN 服务器，后来我了解到了 [Wireguard](https://www.wireguard.com/)。Wireguard 是一个部署非常简单的 VPN 方案，性能快、安全性高。然而 Wireguard 的一大缺点是它使用公钥/私钥交换来做认证，完全没有基于用户名和密码的认证。

我尽量用[多因素认证](https://www.cisa.gov/MFA)保护所有重要凭证。关于密钥对的处理是存在争论的。你可以有一把非常安全的锁，但如果你把钥匙放在不安全的地方，你就创造了一个不安全的环境。反过来，如果你的锁足够安全、你又非常小心地保管钥匙，你可能会对它所提供的安全程度感到放心。

如果无法掌握 VPN 服务器上是否存在未授权会话，我是不会安心部署 Wireguard 的，所以我找了一些可能的方案。

**方案 1：用 [Tailscale](https://tailscale.com/) 替代 Wireguard**

Tailscale 是 Wireguard 的一种实现，增加了多因素认证。它保存密钥对，VPN 客户端在解锁密钥之前会先接受 MFA 挑战，从而建立客户端到服务器的 VPN 连接。这是一个优雅的方案，但有一个根本问题：如果 Tailscale 的密钥库被攻破，所有用户的密钥就都落到了恶意行为者手里。（你可以辩称这本身就是他们的商业模式，因此他们会保护用户信息。曾经有一个最大的密码库 —— 这里我不点名 —— 也被这样辩护过，而它在前几年被攻破了，把所有用户都暴露在威胁之下。）我不想让自己陷入这样的处境：因为一个不好的模型而置身风险，还得迁移到新方案。像 [1Password](https://1password.com/) 这样的密码管理器使用零知识平台，代表了一种更安全的方案。

**方案 2：用 [Headscale](https://github.com/juanfont/headscale) 替代 Wireguard 或 Tailscale**

Headscale 是 Tailscale 的自托管开源版本。这消除了「信任别人管理密钥库」的问题。但对我来说缺点是，它是又一个需要管理的服务 —— 在决定 homelab 里某件事是自己管还是用云/SaaS 方案时，我会采取整体性的考量。

**方案 3（我选择的方案）：在现有硬件上用 Wireguard，并用 Grafana 监控登录**

我是这个 VPN 的唯一用户，所以我知道：只要收到来自 [Grafana Alerts](https://grafana.com/docs/grafana-cloud/alerting-and-irm/?pg=blog&plcmt=body-txt) 的消息，就意味着有人未授权访问了。这种情况极不可能发生，因为我小心管理密钥对，但它带来了我从一开始就想要的那份额外的安心感。

## 具体搭建

我的家用路由器是 [Unifi Dream Machine SE](https://ui.com/us/en/cloud-gateways/dream-machine)。UDM SE 原生支持 Wireguard，并且能把日志转发到远程 unix syslog 服务器。我有一台 Intel NUC 运行 Debian Linux 和 Grafana Agent，负责接收这些日志。Grafana Agent 再把转发来的日志发送到 Grafana Cloud。

我在 Grafana Cloud 上配置了一条告警，它会读取日志并通过 Grafana IRM 把告警发送到个人 Slack workspace。每次有用户登录 VPN，我就会收到这样一条通知：

%3Aquality(90)%2F&w=3840&q=75)

我还有一个这样的仪表盘，显示创建了多少个会话：

%3Aquality(90)%2F&w=3840&q=75)

[Grafana Cloud 免费套餐](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)对这类简单实现真的很有用。

## 实现细节

按以下步骤搭建你自己的家庭网络 VPN 监控。

### 步骤 1：配置 VPN

配置方法见 [Ubiquiti 网站](https://help.ui.com/hc/en-us/articles/115005445768-UniFi-Gateway-WireGuard-VPN-Server)或[这个第三方站点](https://www.wundertech.net/how-to-set-up-wireguard-on-unifi-devices/)，后者有更多细节。配置完服务器后，你至少需要配置一个客户端。如何安装客户端见 [Wireguard 网站](https://www.wireguard.com/install/)。

我 iPhone 上的 VPN 客户端现在有这样的条目：

我的 UDM SE 配置了如下 VPN 服务器：

%3Aquality(90)%2F&w=3840&q=75)

### 步骤 2：部署远程 syslog 服务器

这套实现需要一个远程 syslog 服务器。你可能已经有一个可以用于此目的。如果没有，最简单的做法是在 Raspberry Pi 上部署一台 Linux 服务器，或者如果你在 homelab 服务器上跑 Docker，可以用容器，也可以用其他虚拟化平台。我会跳过这一步，假设你知道如何部署 Linux 服务器或已有部署好的可用。服务器部署好之后，在 Debian Linux 上部署 syslog 服务器的说明在[这里](https://www.linuxtechi.com/setup-rsyslog-server-on-debian/)。

你可以按[这些说明](https://help.ui.com/hc/en-us/articles/360049956374-UniFi-Getting-Support-Files-and-Logs)在 Unifi 路由器上启用远程日志。我在自己的 UDM 上配置了，截图如下：

%3Aquality(90)%2F&w=3840&q=75)

### 步骤 3：安装 Grafana Agent

你可以在[我们的文档中找到部署 Grafana Agent 的说明](https://grafana.com/docs/agent/latest/static/set-up/install/install-agent-linux/?pg=how-to-monitor-a-home-vpn-from-anywhere-with-grafana-cloud&plcmt=in-text)。如果你熟悉用 apt-get 安装软件包，在 Linux 上安装非常容易。你可以用 systemctl 检查服务状态。执行 `sudo systemctl status grafana-agent` 会显示如下内容：

%3Aquality(90)%2F&w=3840&q=75)

agent 默认不会采集正确的日志，所以你必须往配置文件里添加一个 job，告诉它去采集。你可以在上面的截图中或自己的 systemctl 输出里看到 agent 使用的配置文件位置。在我的例子里是 /etc/grafana-agent.yaml。文档门户中的[这些说明](https://grafana.com/docs/grafana-cloud/send-data/logs/collect-logs-with-agent/?pg=how-to-monitor-a-home-vpn-from-anywhere-with-grafana-cloud&plcmt=in-text)解释了如何把日志发送到 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt)/[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)。

我建议在修改 .yaml 文件之前先做备份。这样万一 yaml 写错了能快速回滚。在 Linux 上编辑文本文件我更偏好用 vi。下面的命令会以 sudo 权限在 vi 中打开文件（编辑 /etc/ 下的文件需要）：`sudo vi /etc/grafana-agent.yaml`。

这个文件里大概已经有一些条目了。我添加的用于采集所需日志文件的 job 如下（我隐去了真实的 console 名称）：


```
    - job_name: unifi_log_scrape
      static_configs:
      - targets: [localhost]
        labels:
          job: unifi_log_scrape
          __path__: /var/log/[my-unifi-console-name-here]/*.log
```

更新 grafana-agent.yaml 文件后，你需要重启服务才能生效。命令是 `sudo systemctl restart grafana-agent`。再检查状态时，你应该能看到它以新配置成功启动。

[用 Grafana Agent 采集日志的说明](https://grafana.com/docs/grafana-cloud/send-data/logs/collect-logs-with-agent/?pg=how-to-monitor-a-home-vpn-from-anywhere-with-grafana-cloud&plcmt=in-text)里也包含如何验证日志被正确摄取的步骤。在下面的 Explorer 视图中，可以看到我是按文件名查询日志来确认日志已被正确摄取。

%3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)

### 步骤 4：用 LogQL 查询 VPN 日志

现在你需要写一个 LogQL 查询，只查询代表新建 VPN 连接的那些日志行。下面这个就够了：


```
{job="unifi_log_scrape"} |= `wireguard` |= ` connected` | pattern `<timestamp> <vpn_server> <_> <_> <msg>`
```

查询的第一部分只查询 job **unifi\_log\_scrape**。第二部分过滤出包含 **wireguard** 这个短语的行。第三部分过滤出包含 **` connected`**（前面有空格）的行。最后一部分是 pattern 命令，用来把非结构化日志行拆成几个有用的字段。你既可以手写 LogQL，也可以用我们的 builder 视图：

%3Aquality(90)%2F&w=3840&q=75)

下面是一条示例日志：

%3Aquality(90)%2F&w=3840&q=75)

我创建了一个仪表盘，其中一个 panel 用 stat 展示给定时段内的会话总数。下面的查询与 panel 配置展示了如何用 count\_over\_time 函数把日志条目转成可以显示在 stat panel 里的数字。

%3Aquality(90)%2F&w=3840&q=75)

我还创建了一个仪表盘 panel 来展示给定时段内的原始日志数据。下面的截图显示了查询与 panel 配置：

%3Aquality(90)%2F&w=3840&q=75)

这是完成后的仪表盘：

%3Aquality(90)%2F&w=3840&q=75)

到这里，你应该已经有了：

- 在 Unifi Dream Machine SE 上配置好的 Wireguard VPN
- 配置好的 VPN 客户端
- 部署好的远程 syslog 服务器
- 在 Unifi Dream Machine SE 上启用的远程日志，且日志正在发往 syslog 服务器
- Grafana Agent 读取 Unifi 日志并发送到 Grafana Cloud

### 步骤 5：配置告警并通过 Grafana IRM 路由到 Slack

[如何创建告警的详细说明见我们的文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/alerting/alerting-rules/create-grafana-managed-rule/?pg=how-to-monitor-a-home-vpn-from-anywhere-with-grafana-cloud&plcmt=in-text)。下面是我针对这个用例整理的简单步骤。

在 Grafana Cloud 中，导航到 Home > Alerts & IRM > Alerting > Alert rules > new alert rule。

%3Aquality(90)%2F&w=3840&q=75)

我把告警命名为 **New VPN Session Alert**。查询与仪表盘里的查询类似，只是我加了 `count_over_time` 聚合函数来统计查询返回的行数（即发生了多少次 VPN 登录），并把时间设为 `$__auto` 以遵循告警所查询的时间范围（最近 1m）。

%3Aquality(90)%2F&w=3840&q=75)

表达式取查询 A 的结果，查询 B 把它归约为最后一个结果。查询 C 以查询 B 为输入，应用 **IS ABOVE 0** 阈值。这意味着只要查询返回超过一行，告警就应触发。这正是你想要的：基于你对日志的查询，只要超过一行就代表有新的 VPN 连接。

%3Aquality(90)%2F&w=3840&q=75)

我创建了一个文件夹来存放这条告警，以及一个 evaluation group。pending period 是 1m，意味着告警可以处于越界状态一分钟之后才触发。不允许设成零分钟或零秒。在我的用例里一分钟是合理的。

%3Aquality(90)%2F&w=3840&q=75)

我设置了一些基础 annotation，它们会出现在 Slack 消息里。

Grafana 告警使用 notification policy 与 contact point 来决定把告警路由到哪里。在我的场景里，告警目的地是 [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=blog&plcmt=body-txt)。

%3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)

你需要配置 [OnCall](https://grafana.com/docs/oncall/latest/?pg=how-to-monitor-a-home-vpn-from-anywhere-with-grafana-cloud&plcmt=in-text) 才能让它向 Slack 发布消息。（我们的文档里有[如何建立连接的详细说明](https://grafana.com/docs/oncall/latest/notify/slack/?pg=how-to-monitor-a-home-vpn-from-anywhere-with-grafana-cloud&plcmt=in-text)。）

%3Aquality(90)%2F&w=3840&q=75)

我可以按值班轮换把告警路由给特定用户组，并在无人响应告警时定义升级链。不过我的用例只有一个用户（我），所以最简单的做法是把这些告警发布到一个专用的 VPN 告警 Slack channel，不创建升级链。为此，我修改了 Grafana OnCall 中为 Grafana Alerts 预创建的 integration，加入一条匹配标题为「New VPN Session Alert」的 payload 的路由。它会把这类告警发布到名为 oncall-vpn-notifications 的 channel。

下面是我按文档完成步骤后的配置截图。

%3Aquality(90)%2F&w=3840&q=75)

## 安全上的成功

经过这番努力，现在只要有新的 VPN 会话建立，我就会收到 Slack 通知。我是这个 VPN 的唯一用户，所以告警内容很容易预期，但我同时也获得了安心感：一旦有未授权使用，我一定会知道。

希望你也能亲自试一下！

下图把这条「日志 → 告警 → Slack」的链路完整画出来：

```
 ① 产生日志
 ┌───────────────────────────┐
 │ Unifi Dream Machine SE    │
 │  Wireguard VPN 服务器      │
 │  远程日志 → syslog        │
 └─────────────┬─────────────┘
               │ syslog (remote)
               ▼
 ② 落盘并采集
 ┌───────────────────────────┐
 │ Intel NUC / Debian        │
 │  rsyslog → /var/log/xxx/*.log
 │                           │
 │ Grafana Agent             │
 │  logs job: unifi_log_scrape
 └─────────────┬─────────────┘
               │ push
               ▼
 ③ 存储与查询
 ┌───────────────────────────┐
 │ Grafana Cloud Logs (Loki) │
 │  LogQL: {job="unifi_log_scrape"}
 │         |= `wireguard`
 │         |= ` connected`
 │         | pattern <...>   │
 └─────────────┬─────────────┘
               │ count_over_time(...) > 0
               ▼
 ④ 告警与通知
 ┌───────────────────────────┐
 │ Grafana Alerting          │
 │  rule → 1m pending → fire │
 │        │                  │
 │  contact point = OnCall   │
 └─────────────┬─────────────┘
               │ integration 路由匹配标题
               ▼
        Slack #oncall-vpn-notifications
```

整条链路里没有一行 VPN 侧的自研代码 —— 全部是「把日志导出来，然后用查询和告警规则表达意图」。

> 💡 **译注**：这个用例的关键手法是**用「唯一用户」把告警语义反转**。正常告警是「出问题就响」，这里变成「一响就说明出问题」 —— 因为正当登录只有我一个人，任何额外会话都是异常。这类思路在安全监控里很常见（allowlist 而非 blocklist）。另外注意 `|=` 与 `` ` connected` `` 的组合：LogQL 的行过滤是字面量匹配，前面那个空格是必要的，否则会误匹配到其他包含 `connected` 的行，比如 `disconnected`。

*想把你的 Grafana 故事和仪表盘分享给社区？给我们留个信：* *[stories@grafana.com](mailto:stories@grafana.com)**。*

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 像 1Password 这样的密码管理器使用零知识平台，代表了一种更安全的方案
- %3Aquality(90)%2F&w=3840&q=75)
- 查询 C 以查询 B 为输入，应用 IS ABOVE 0 阈值

**行文脉络**

- 一点背景
- 具体搭建
- 实现细节
- 安全上的成功

*（本段由正文结构与核心要点自动整理。）*
