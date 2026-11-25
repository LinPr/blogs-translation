# 如何把 Okta 日志接入 Grafana Loki，增强 SIEM 能力

> 原文标题：How to integrate Okta logs with Grafana Loki for enhanced SIEM capabilities
> 原文链接：https://grafana.com/blog/how-to-integrate-okta-logs-with-grafana-loki-for-enhanced-siem-capabilities/
> 发布日期：2024-08-08

---


## 核心要点

- 该组件会为它取到的所有日志打上一个标签，并且每 10 秒从容器采集一次日志（默认是 60s）
- Okta 事件类型的完整列表（目前超过 930 种）可以在这里找到
- 在下面的示例中，我们使用与组件 1 相同的 docker.sock 作为 host
- 1. 过滤日志，只保留来自 okta-logs-collector job 的日志
- 2. 从 JSON 格式的日志行中提取字段（eventType、level、timestamp）

## 导读

像 Okta 这样的身份提供方（IdP）在企业环境中扮演着关键角色，为用户访问组织资源提供顺畅的认证与授权体验。这些交互会产生大量事件日志，其中包含用户详情、地理位置、IP 地址等有价值的信息。（全文分 6 个小节展开。）

---

这些日志对安全团队（尤其是运营团队）至关重要，因为他们依靠这些日志来有效检测并响应安全事件。不过，把这些日志集成到日志与 SIEM 平台中可能颇具挑战。

本篇博文将展示如何有效搭建并运行我们的 Okta 日志采集器，把日志发送到本地或云端的 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 实例。通过配置环境变量、运行 Okta 日志采集器 Docker 容器，并使用最新版本的 Loki 与 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt)，你就能监控、分析 Okta 日志并设置告警，以获得更深入的洞察、提升系统安全性与运营能力。

## 我们为什么开发 Okta 日志采集器

许多 IdP 都提供用于获取事件日志的 REST API，[Okta 的 System Log API](https://developer.okta.com/docs/reference/api/system-log/) 以 JSON 格式提供日志，如下所示。不过，把这些日志集成到现有系统通常是个复杂且耗时的过程，往往需要用 Go 这类语言通过 HTTP 客户端库编写自定义代码来访问日志。

为了简化并理顺这个过程，我们开发了 [Okta 日志采集器](https://github.com/grafana/okta-logs-collector)。该工具自动从 Okta System Log API 获取日志、对数据做富化，并输出到 STDOUT，从而便于用 Alloy 或 Promtail 这类 agent 抓取并转发日志到 Loki 等可观测性平台。

为了进一步说明我们为什么构建 Okta 日志采集器，我们先简要看看开发者在获取事件日志时面临的挑战，以及我们如何应对这些挑战。

### JSON 日志事件示例

下面是 Okta System Log API 生成的一个 JSON 格式日志事件示例：

```json
{
  "version": "0",
  "severity": "INFO",
  "client": {
    "zone": "OFF_NETWORK",
    "device": "Unknown",
    "userAgent": {
      "os": "Unknown",
      "browser": "UNKNOWN",
      "rawUserAgent": "UNKNOWN-DOWNLOAD"
    },
    "ipAddress": "12.97.85.90"
  },
  "device": {
    "id": "guob5wtu7rBggkg9G1d7",
    "name": "MacBookPro16,1",
    "os_platform": "OSX",
    "os_version": "14.3.0",
    "managed": false,
    "registered": true,
    "device_integrator": null,
    "disk_encryption_type": "ALL_INTERNAL_VOLUMES",
    "screen_lock_type": "BIOMETRIC",
    "jailbreak": null,
    "secure_hardware_present": true
  },
  "actor": {
    "id": "00u1qw1mqitPHM8AJ0g7",
    "type": "User",
    "alternateId": "admin@example.com",
    "displayName": "John Doe"
  },
  "outcome": {
    "result": "SUCCESS"
  },
  "uuid": "f790999f-fe87-467a-9880-6982a583986c",
  "published": "2017-09-31T22:23:07.777Z",
  "eventType": "user.session.start",
  "displayMessage": "User login to Okta",
  "transaction": {
    "type": "WEB",
    "id": "V04Oy4ubUOc5UuG6s9DyNQAABtc"
  },
  "debugContext": {
    "debugData": {
      "requestUri": "/login/do-login"
    }
  },
  "legacyEventType": "core.user_auth.login_success",
  "authenticationContext": {
    "authenticationStep": 0,
    "externalSessionId": "1013FfF-DKQSvCI4RVXChzX-w"
  }
}
```

### 日志获取的挑战

要获取这些日志，你需要一个 [API token](https://help.okta.com/en-us/content/topics/security/api.htm?cshid=ext-create-api-token#create-okta-api-token)。你可以用 `curl` 或类似的 HTTP 客户端测试该 API：

```bash
curl -v -X GET \
-H "Accept: application/json" \
-H "Content-Type: application/json" \
-H "Authorization: SSWS ${api_token}" \
"https://${yourOktaDomain}/api/v1/logs
```

尽管 Okta 提供了 Go SDK 以简化集成，开发者仍需编写代码来获取并处理日志，这既繁琐又容易出错。这正是 Okta 日志采集器发挥价值之处——它把整个流程自动化了。

### Okta 日志采集器的解决方案

我们的 `okta-logs-collector` 应用会定期从 Okta 的 System Logs API 获取日志，并输出到 STDOUT。该方案在容器化环境中工作：Alloy 可以发现 Docker Engine、接收容器日志并转发到 Loki。另一种做法是把应用日志写入磁盘文件，再由 Alloy 使用 `loki.source.file` [组件](https://grafana.com/docs/alloy/latest/reference/components/loki.source.file/?pg=how-to-integrate-okta-logs-with-grafana-loki-for-enhanced-siem-capabilities&plcmt=in-text)监控并读取该文件，再发送到 Loki。容器化方案如下图所示：

## 如何把 Okta 日志采集器与 Alloy 一起使用

要想有效搭建并运行该应用，理解 [Alloy 的示例配置文件](https://github.com/grafana/okta-logs-collector/blob/main/examples/cloud-config.alloy)很重要。组件是 Alloy 的构建块，每个组件处理一项特定任务，比如获取日志或把它们发送到 Loki。每个组件的参考文档可以在[这里](https://grafana.com/docs/alloy/latest/reference/components/?pg=blog&plcmt=body-txt)找到。该示例配置文件使用了若干组件，下面逐一说明。

### 组件 1：`discovery.docker`

`discovery.docker` [组件](https://grafana.com/docs/alloy/latest/reference/components/discovery.docker/?pg=blog&plcmt=body-txt)发现 [Docker Engine](https://docs.docker.com/engine/) 容器并把它们暴露为 target。这假定你在本地运行 Docker Engine，并且能访问 `docker.sock` 这个 Unix domain socket——也就是说，你在 Linux 上是 `docker` 组成员，或者以 root 身份运行。

```alloy
discovery.docker "containers" {
  host = "unix:///var/run/docker.sock"
}
```

### 组件 2：`loki.source.docker`

`loki.source.docker` [组件](https://grafana.com/docs/alloy/latest/reference/components/loki.source.docker/?pg=blog&plcmt=body-txt)从 Docker 容器读取日志条目，并转发给其他 `loki.*` 组件。每个组件只能从单个 Docker daemon 读取。在下面的示例中，我们使用与组件 1 相同的 `docker.sock` 作为 host。`target` 被设置为发现并采集 Docker 容器的日志，它们会被转发到链中的下一个组件（通过 `forward_to` 参数）：`loki.process.grafanacloud.receiver`。该组件会为它取到的所有日志打上一个标签，并且每 10 秒从容器采集一次日志（默认是 `60s`）。

```alloy
loki.source.docker "default" {
  host      = "unix:///var/run/docker.sock"
  targets   = discovery.docker.containers.targets
  forward_to = [loki.process.grafanacloud.receiver]
  labels     = {
    job = "okta-logs-collector",
  }
  refresh_interval = "10s"
}
```

### 组件 3：`loki.process`

`loki.process` [组件](https://grafana.com/docs/alloy/latest/reference/components/loki.process/?pg=blog&plcmt=body-txt)从其他 Loki 组件接收日志条目。然后它通过各个「阶段（stage）」处理这些日志，并把处理后的日志转发到指定的接收端。`loki.process` 块内的每个阶段都可以解析、转换与过滤日志条目。该管道中的各阶段执行以下动作：

1. **过滤日志**，只保留来自 `okta-logs-collector` job 的日志。
2. 从 JSON 格式的日志行中**提取字段**（`eventType`、`level`、`timestamp`）。
3. 用提取出的 `timestamp` 字段**设置日志时间戳**，格式为 [RFC3339](https://www.rfc-editor.org/rfc/rfc3339.html)。
4. 把提取出的字段（`eventType` 与 `level`）**指定为 Loki 标签**，用于索引与查询。`level` 实际上替代了 Loki 的日志级别。

```alloy
loki.process "grafanacloud" {
  forward_to = [loki.write.grafanacloud.receiver]
}
```

### 组件 4：`loki.write`

`loki.write` [组件](https://grafana.com/docs/alloy/latest/reference/components/loki.write/?pg=blog&plcmt=body-txt)从其他 loki 组件（确切地说，就是我们刚讨论的上面三个）接收日志条目，并使用 `logproto` [格式](https://github.com/grafana/loki/blob/main/pkg/logproto/logproto.proto)把它们发送到 Loki。该示例使用带基础认证的 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/?pg=blog&plcmt=body-txt) 端点。

```alloy
loki.write "grafanacloud" {
    endpoint {
     url = "https://<subdomain>.grafana.net/loki/api/v1/push"

     basic_auth {
         username = "<Your Grafana.com User ID>"
         password = "<Your Grafana.com API Token>"
     }
    }
}
```

也可以用环境变量来设置用户名与密码（甚至 URL）：

```alloy
basic_auth {
    username = env("GRAFANA_CLOUD_USER_ID")
    password = env("GRAFANA_CLOUD_API_KEY")
}
```

这套配置完整搭起了一条管道：发现 Docker 容器、采集并处理其日志，再把处理后的日志发送到由 Loki 驱动的 Grafana Cloud Logs。

## 搭建并运行 Okta 日志采集器

理解了 Alloy 配置后，你就可以搭建并运行 Okta 日志采集器了。

1. **登录 Okta**。以管理员身份登录你的 Okta 账号。
2. **创建 API Token**。创建一个新的 [API token](https://help.okta.com/en-us/content/topics/security/api.htm?cshid=ext-create-api-token#create-okta-api-token)，用于访问 [System Logs API](https://developer.okta.com/docs/reference/api/system-log/)。
3. **设置环境变量。** 在 shell 中配置所需的环境变量：

   ```bash
   export OKTA_URL="https://<subdomain>.okta.com"
   export OKTA_API_TOKEN="your-api-token"
   ```

4. **运行 Okta 日志采集器**。用 Docker 运行 Okta 日志采集器容器。你也可以在 Kubernetes 中运行它。

   ```bash
   docker run --name okta-logs-collector \
     -e OKTA_URL=${OKTA_URL} \
     -e API_KEY=${OKTA_API_TOKEN} \
     -e LOOKBACK_INTERVAL=24h \   # Defaults to 1h
     -e POLL_INTERVAL=10s \
     -e LOG_LEVEL=info \
     grafana/okta-logs-collector:latest poll
   ```

5. **下载配置文件。** 获取[示例配置文件](https://github.com/grafana/okta-logs-collector/tree/main/examples)并放到方便的位置。注意该 Alloy 配置会把所有 Docker 日志都发送到 Loki，因此你应考虑按容器名[过滤日志](https://grafana.com/docs/alloy/latest/reference/components/discovery.docker/?pg=blog&plcmt=body-txt#filter-block)。
6. **在 Grafana Cloud 上使用 Loki，或在本地运行 Loki。** 找到你的 Grafana Cloud stack，并[查出你的 Loki 实例端点](https://grafana.com/docs/grafana-cloud/account-management/cloud-stacks/?pg=blog&plcmt=body-txt#find-instance-endpoints)。（如果你还没用 Grafana Cloud，可以今天就注册一个[永久免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。）另外，如果你想在本地运行 Loki，也提供了[一份示例配置文件](https://github.com/grafana/okta-logs-collector/blob/main/examples/loki.yaml)。
7. **配置 Alloy**。如果你使用 Grafana Cloud Logs，请按以下步骤操作。

   - 使用[提供的示例配置](https://github.com/grafana/okta-logs-collector/blob/main/examples/cloud-config.alloy)，并把其中的占位符替换为实际值：`<subdomain>`、`<Your Grafana.com User ID>` 与 `<Your Grafana.com API Token>`。
   - 生成一个 [API token](https://grafana.com/?pg=how-to-integrate-okta-logs-with-grafana-loki-for-enhanced-siem-capabilities&plcmt=in-text)，用于访问你的 Loki 实例并推送日志。
8. **运行 Alloy**。下载、解包并运行[最新版本的 Alloy](https://github.com/grafana/alloy/releases/latest)。

   如果你使用 Grafana Cloud Logs，请改用 `cloud-config.alloy`。示例配置文件的结构细节在上一节已说明。

   ```bash
   ./alloy-linux-amd64 run /absolute/path/to/config.alloy
   ```

## 如何在 Loki 与 Grafana 中观察日志

稍等片刻，你就应该能看到日志出现在 Loki 中了。使用 Loki LogCLI 或 Grafana 中的 Loki 数据源来查看并分析日志。如果你使用 Grafana Cloud，进入 Grafana Cloud 门户并启动 Grafana。从右侧菜单进入 **Connections** > **Data Sources**，你会看到 Loki 已被添加为数据源。进入 **Explore** 页面，用 `{job="okta-logs-collector"}` 流选择器开始查询你的 Okta 日志。`eventType` 字段已被索引，因此你可以过滤特定事件类型。Okta 事件类型的完整列表（目前超过 930 种）可以在[这里](https://developer.okta.com/docs/reference/api/event-types/)找到。

## 如何用 Sigma 规则检测关键日志行

把日志摄入 Loki 只是等式的一半；另一半是检测关键日志行。这些日志行提供了重要证据，例如判断企业账号是否已被攻破。你当然可以自己写 LogQL 查询来检测特定问题，但还有更高效的方法。其中一种就是借助 Sigma 生态，它提供了大量声明式规则来发现这些证据。

幸运的是，安全运营团队为 [Sigma](https://sigmahq.io/) 开发了一个后端，可以把 Sigma 规则转换成 Loki 查询（LogQL 查询）。你可以利用[现有的 Okta Sigma 规则](https://github.com/SigmaHQ/sigma/tree/master/rules/cloud/okta)来检测关键日志行，并设置告警监控这些事件。按照[这篇博文](https://grafana.com/blog/2022/12/15/a-guide-to-cyber-threat-hunting-with-promtail-grafana-loki-sigma-and-grafana-cloud/?pg=how-to-integrate-okta-logs-with-grafana-loki-for-enhanced-siem-capabilities&plcmt=in-text)中的说明安装 Sigma CLI 及其插件，并把 Sigma 规则转换为 LogQL 查询。

此外，你还可以借助 [sigma-rules-validator](https://github.com/SigmaHQ/sigma-rules-validator) GitHub Action，持续依据 [Sigma JSON Schema](https://github.com/SigmaHQ/sigma-specification/blob/main/sigma-schema.json) 校验你的 Sigma 规则。阅读[这篇博文](https://grafana.com/blog/2024/03/25/how-to-validate-sigma-rules-with-github-actions-for-improved-security-monitoring/?pg=how-to-integrate-okta-logs-with-grafana-loki-for-enhanced-siem-capabilities&plcmt=in-text)了解更多关于该 Action 及如何使用它的内容。

## 下一步

我们希望这个项目能帮你更轻松地监控 Okta 日志，但我们还没有完工。请期待 Okta 日志采集器的 2.0 版本——我们正把它开发为一个 Alloy 组件。新版本将提供更强的能力，并与 Alloy 组件无缝集成，更好地满足你的日志需求。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、追踪、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

下图示意 Okta 日志从产生到可查询的完整链路：

```
  ┌──────────────────────────────────────────────────────────────┐
  │ Okta（IdP）                                                  │
  │  System Log API  →  JSON 事件（actor/client/outcome/...）    │
  └───────────────────────────┬──────────────────────────────────┘
                              │  GET /api/v1/logs
                              │  Authorization: SSWS <api_token>
                              ▼
  ┌──────────────────────────────────────────────────────────────┐
  │ okta-logs-collector（Docker 容器）                           │
  │   POLL_INTERVAL / LOOKBACK_INTERVAL / LOG_LEVEL              │
  │   富化后 → STDOUT                                            │
  └───────────────────────────┬──────────────────────────────────┘
                              │  stdout / json-file 日志驱动
                              ▼
  ┌──────────────────────────────────────────────────────────────┐
  │ Grafana Alloy                                                │
  │                                                              │
  │  discovery.docker ──▶ loki.source.docker ──▶ loki.process    │
  │   (发现容器)           (采集 + 打 job 标签)   ├ 过滤 job     │
  │                                              ├ 提取 eventType│
  │                                              │   /level/ts   │
  │                                              ├ 设时间戳     │
  │                                              └ 标签化       │
  │                                                    │         │
  │                                    loki.write ◀────┘         │
  │                                  (logproto, basic_auth)      │
  └───────────────────────────┬──────────────────────────────────┘
                              │  HTTPS push
                              ▼
  ┌──────────────────────────────────────────────────────────────┐
  │ Loki（Grafana Cloud Logs 或本地）                            │
  │  索引：job / eventType / level                               │
  └───────────────────────────┬──────────────────────────────────┘
                              │
              ┌───────────────┴────────────────┐
              ▼                                ▼
  ┌────────────────────────┐      ┌────────────────────────────┐
  │ Grafana Explore        │      │ Sigma 规则 → LogQL         │
  │ {job="okta-logs-...")  │      │ 关键日志行检测 → 告警      │
  └────────────────────────┘      └────────────────────────────┘
```

> 💡 **译注**：这套方案里最值得注意的是「**采集器只输出到 STDOUT，不做推送**」的设计。okta-logs-collector 不做传输，传输交给 Alloy——好处是采集与投递解耦：换后端（Loki / 其他）只需改 Alloy 配置，采集器不用动；坏处是示例配置会把**所有** Docker 容器的日志都发到 Loki，所以原文特意提醒要按容器名过滤。另外，第 3 步把 `eventType` 提升为 Loki 标签很关键：Loki 的索引很轻，标签决定了查询效率——把 `eventType` 标签化后，你可以直接用 `{job="okta-logs-collector", eventType="user.session.start"}` 精确定位，而不用全文扫日志行。

---

## 总结

**关键结论**

- 该组件会为它取到的所有日志打上一个标签，并且每 10 秒从容器采集一次日志（默认是 60s）
- Okta 事件类型的完整列表（目前超过 930 种）可以在这里找到
- 在下面的示例中，我们使用与组件 1 相同的 docker.sock 作为 host

**行文脉络**

- 我们为什么开发 Okta 日志采集器
- 如何把 Okta 日志采集器与 Alloy 一起使用
- 搭建并运行 Okta 日志采集器
- 如何在 Loki 与 Grafana 中观察日志
- 如何用 Sigma 规则检测关键日志行
- 下一步

*（本段由正文结构与核心要点自动整理。）*
