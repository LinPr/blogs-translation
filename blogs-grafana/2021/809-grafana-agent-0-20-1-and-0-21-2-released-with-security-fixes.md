# Grafana Agent 0.20.1 与 0.21.2 发布，修复安全问题

> 原文标题：Grafana Agent 0.20.1 and 0.21.2 released with security fixes
> 原文链接：https://grafana.com/blog/grafana-agent-0-20-1-and-0-21-2-released-with-security-fixes/
> 发布日期：2021-12-09

---

## 核心要点

- CVE-2021-41090（CVSS 7.2，High）源于 v0.14.0 在 2021-05-24 新增的 `/-/config` 端点，它会把运行时配置原样返回，导致内联密钥明文泄露。
- 泄露路径有两条：`/-/config`（影响所有指标实例配置、integrations、Consul ACL token、ETCD basic auth、OTel Kafka receiver）与 scraping service 的 `/agent/api/v1/configs/{name}`。
- 只有直接写在 YAML 里的内联密钥受影响，`password_file` 这类文件式密钥不受影响。
- 2021-12-08 发布的 0.20.1 与 0.21.2 会遮蔽密钥，并且**默认关闭**这两个读接口；需要时用 `--config.enable-read-api` 重新打开。
- Grafana Agent 默认监听所有网络接口，因此除了升级，还必须轮换已受影响的密钥——先建新密钥再删旧密钥，可避免停机。

## 导读

这是同一批次三篇安全公告中面向 Grafana Agent 的那一篇，与 Grafana 软件本身的 CVE-2021-43798 无关。问题的性质是「自家调试接口把配置吐了出来」，而配置里恰好有明文 API key 和密码。文章给出了完整的升级路径与按环境分类的密钥轮换步骤（Grafana Cloud、Grafana Enterprise Metrics、各个 integrations），并提示 Agent 默认监听全部网卡这一放大因素。读完之后你应该能判断自己的 Agent 是否在暴露面内、以及轮换密钥的正确顺序。

---

**说明：**我们在 24 小时内发布了 CVE-2021-41090 与 CVE-2021-43798 的修复，但在三篇博客中的某一篇里把两者写混了。澄清一下：CVE-2021-41090 对应 Grafana **Agent**，CVE-2021-43798 对应 Grafana **软件本身**。只有 CVE-2021-43798 是 0day 漏洞。

Grafana Labs 内部发现了 Grafana Agent 中的一个安全漏洞。该漏洞被分配为 CVE-2021-41090，CVSS 评分 7.2（High），详情见 [Github](https://github.com/grafana/agent/security/advisories/GHSA-9c4x-5hgq-q3wh)。

我们尚未发现该漏洞被利用的任何证据，但出于谨慎，我们希望通知所有用户，以便大家采取行动。

## 内联密钥泄露（[CVE-2021-41090](https://cve.mitre.org/cgi-bin/cvename.cgi?name=CVE-2021-41090)）

### 概述

2021 年 5 月 24 日，Grafana Agent v0.14.0 为其 API 新增了 `/-/config` 端点，用于返回自身的运行时配置。这个版本暴露了一个问题：部分用于配置 agent 的内联密钥会以明文形式泄露，既通过 `/-/config` 端点，也（对 scraping service 的用户而言）通过 `/agent/api/v1/configs/{name}` 泄露。

所谓「内联（inline）」密钥，指的是直接写在配置 YAML 里的 API key 或密码。这意味着 `password_file` 之类的文件式密钥不受此漏洞影响。已知会泄露的密钥包括：

- 基础 YAML 文件中 metrics 实例配置的内联密钥，通过 `/-/config` 泄露
- integrations 的内联密钥，通过 `/-/config` 泄露
- 为 scraping service 配置的 Consul ACL token 与 ETCD basic auth 的内联密钥，通过 `/-/config` 泄露
- OpenTelemetry-Collector tracing 的 Kafka receiver 内联密钥，通过 `/-/config` 泄露
- 从 scraping service 加载的 metrics 实例配置的内联密钥，通过 `/agent/api/v1/configs/{name}` 泄露

受影响的密钥不限于 Grafana Cloud 或 Enterprise 的 API key，而是任何被使用的密钥。例如，如果你的某个 integration 用凭据连接数据库，这些凭据同样会被不当暴露。

我们在 2021-12-08 发布了 [Grafana Agent v0.20.1 与 v0.21.2](https://github.com/grafana/agent/releases) 来修复该漏洞，返回 YAML 配置时会正确遮蔽上述密钥。作为预防措施，这些安全补丁还将 `/-/config` 与 `/agent/api/v1/configs/{name}` 端点默认禁用。打上补丁后，用 `--config.enable-read-api` 启动 agent 可重新启用它们。

下图示意密钥是如何从配置文件经只读接口泄出的：

![内联密钥写在 config YAML 里，v0.14.0 起经 /-/config 与 scraping service 的配置接口原样返回；修复后密钥被遮蔽、接口默认关闭。](/images/posts/grafana/809-grafana-agent-0-20-1-and-0-21-2-released-with-security-fixes/01-secret-exposure.svg)

### 解决方案与缓解措施

我们强烈建议所有用户升级，即使当前并未受此漏洞影响。

请注意，Grafana Agent 默认监听所有网络接口。取决于防火墙规则以及 Grafana Agent 所暴露的网络环境，我们还强烈建议更换所有受影响的密钥。

请参考下面的流程图判断你该采取哪些动作：

> 💡 **译注**：原文此处嵌入了一张决策流程图，但它在抓取结果里只留下了图片 CDN 的残余参数，无法还原。这里的「流程图」实际问的是三件事：你是否跑过 v0.14.0–v0.20.0/0.21.1 之间的 Agent？你的 Agent 是否对不受信网络可达？你的配置里是否用了内联而非 `*_file` 形式的密钥？三个都「是」才需要立即轮换密钥；任一为「否」，升级仍然必须做，但密钥轮换的紧迫性可以降级。判断顺序很重要——先定暴露面，再定轮换范围，否则会在无谓的轮换上耗费大量时间。

作为通用安全建议，我们建议只使用满足 Grafana Agent 运行所需最小权限集合的密钥。

如果你希望在轮换密钥时避免停机，应该先创建新的 API key 并更新 Grafana Agent 配置，然后再删除旧的受影响密钥。

#### Grafana Cloud

1. 登录你的 [Grafana.com](https://grafana.com/?pg=grafana-agent-0-20-1-and-0-21-2-released-with-security-fixes&plcmt=in-text) 账号，进入 **[Grafana Cloud Portal](https://grafana.com/auth/sign-in?pg=grafana-agent-0-20-1-and-0-21-2-released-with-security-fixes&plcmt=in-text)** **（[grafana.com/orgs/"yourorgname"](https://grafana.com/orgs/%E2%80%9Cyourorgname%E2%80%9D?pg=grafana-agent-0-20-1-and-0-21-2-released-with-security-fixes&plcmt=in-text)）**。注意这与你的 .grafana.net URL 不是同一个入口。
2. 在 Portal 左侧导航菜单中找到「Security」分区，点击「API Keys」。
3. 在 API Keys 页面上，删除任何因该漏洞被不当暴露的密钥。如果你曾通过 onboarding 向导向 Grafana Cloud 发送指标，其中就包括自动生成的 <"org name">-easystart-prom-publisher 密钥。
4. 重新创建你的 API Keys。

   - 如果你是自己创建的密钥与 agent 配置

     - 在 API Keys 页面点击「+ Add API Key」创建新的 Grafana Cloud API key

       1. 给密钥起个名字（例如 "grafana-agent-key"）
       2. 分配 "MetricsPublisher" 类型的 Role
   - 如果你通过 onboarding 向导使用我们的某个 **[integrations](https://grafana.com/docs/grafana-cloud/integrations/?pg=blog&plcmt=in-text)** 向 Grafana Cloud 发送指标

     - 安装一个新的 integration，或进入已有 integration，获取带有新自动生成密钥的 agent 配置。
5. 更新你的 Grafana Agent 配置，改用新创建的密钥。
6. 对每个受影响的 org 重复上述 API key 创建与删除流程。你可以在 Cloud Portal 页面左上角的下拉菜单中切换所属的 org。

#### Grafana Enterprise Metrics

1. 使用 GEM Grafana Plugin，或通过 Admin API 手工操作，为每个受影响的 API key 创建一份并行的新 API key，挂到同一个本应已具备 metrics:write 权限的 Access Policy 上。
2. 更新你的 Grafana Agent 配置，改用新的 API keys。
3. 删除旧的受影响 API keys。

#### Integrations

请查看你正在使用的各个 integration 的文档，了解所需的最小权限列表：

- [MySQL](https://grafana.com/docs/agent/latest/configuration/integrations/mysqld-exporter-config/?pg=blog&plcmt=in-text)
- [Github](https://grafana.com/docs/agent/latest/configuration/integrations/github-exporter-config/?pg=blog&plcmt=in-text)
- [Kafka](https://grafana.com/docs/agent/latest/configuration/integrations/kafka-exporter-config/?pg=blog&plcmt=in-text)
- [MongoDB](https://grafana.com/docs/agent/latest/configuration/integrations/mongodb_exporter-config/?pg=blog&plcmt=in-text)
- [PostgresQL](https://grafana.com/docs/agent/latest/configuration/integrations/postgres-exporter-config/?pg=blog&plcmt=in-text)
- [Redis](https://grafana.com/docs/agent/latest/configuration/integrations/redis-exporter-config/?pg=blog&plcmt=in-text)

请查阅各个软件的文档，删除受影响的旧凭据。

## 后续

请期待本次事件的复盘，以及我们为防范同类问题所制定的计划。

## 上报安全问题

如果你认为自己发现了一个安全漏洞，请访问我们的[上报安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=grafana-agent-0-20-1-and-0-21-2-released-with-security-fixes&plcmt=in-text)，了解如何提交安全报告。

## 安全公告

我们在博客上维护了一个[安全分类](https://grafana.com/tags/security/?pg=grafana-agent-0-20-1-and-0-21-2-released-with-security-fixes&plcmt=in-text)，任何包含安全修复的补丁，我们都会在此发布摘要、修复与缓解细节。

你也可以订阅我们的 [RSS feed](https://grafana.com/tags/security/index.xml?pg=grafana-agent-0-20-1-and-0-21-2-released-with-security-fixes&plcmt=in-text)。

## 总结

- **升级 + 轮换，缺一不可**：补丁只阻止未来的泄露，已经以明文形式出现在日志、监控响应或抓包里过的密钥必须视为已泄露。
- **轮换顺序决定是否停机**：先建新密钥、更新 Agent 配置、确认指标正常，最后删旧密钥；反过来做会有一段采集中断。
- **接口默认关闭是关键设计**：用 `--config.enable-read-api` 显式打开读接口，把「默认安全」的取舍从使用者的记性转移到了命令行参数上。
- **文件式密钥是更好的长期选择**：`password_file` 这类间接引用在此次漏洞中完全不受影响，值得作为接入规范固化下来。
- **监听地址是放大器**：Agent 默认监听全部网卡，任何只读调试接口在没有网络边界时都等于对公网开放，部署时应绑定到具体管理地址。
