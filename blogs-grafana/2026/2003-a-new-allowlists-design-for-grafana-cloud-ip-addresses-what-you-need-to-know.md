# Grafana Cloud IP 地址的全新 allowlist 设计：你需要知道什么

> 原文标题：A new allowlists design for Grafana Cloud IP addresses: What you need to know
> 原文链接：https://grafana.com/blog/a-new-allowlists-design-for-grafana-cloud-ip-addresses-what-you-need-to-know/
> 发布日期：2026-07-23

---


## 核心要点

- 请在 2027 年 1 月 31 日之前完成向 https://allowlists.grafana.net/ 的迁移
- 某个区域内的单个服务：https://allowlists.<your-region.grafana.net/v1/<service
- 某个区域内的所有服务：https://allowlists.<your-region.grafana.net/v1/
- 所有非 BYOC 区域的所有服务：https://allowlists.grafana.net/v1/
- 3. 为新响应格式更新你的解析器：API 返回结构化 JSON 与 IPv4 CIDR 网段，而不是扁平的 IP 地址列表

## 导读

有效的服务名为 `grafana`、`metrics`、`logs`、`traces`、`profiles`、`otlp`、`alerts` 与 `fleet-management`。（全文分 4 个小节展开。）

---

## 你需要做什么

这**不是一次可以直接替换（drop-in）的 URL 变更**。旧端点返回的是扁平 JSON 数组、纯文本列表或 DNS 记录，而新 API 返回的是包含 CIDR 网段与流量方向元数据的结构化 JSON。你必须在迁移过程中更新并测试你的自动化。

1. **找出每一处旧的 allowlist 引用**：检查 `grafana.com/api/*/source-ips`、它们的 `.txt` 变体，以及 `src-ips.*.grafana.net` DNS 记录，包括 [Grafana Assistant](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/?pg=a-new-allowlists-design-for-grafana-cloud-ip-addresses-what-you-need-to-know&plcmt=in-text) 的记录。

2. **选择合适的新端点**：

- 某个区域内的单个服务：`https://allowlists.<your-region>.grafana.net/v1/<service>`
- 某个区域内的所有服务：`https://allowlists.<your-region>.grafana.net/v1/`
- 所有非 BYOC 区域的所有服务：`https://allowlists.grafana.net/v1/`

[BYOC](https://grafana.com/products/bring-your-own-cloud-byoc/?pg=a-new-allowlists-design-for-grafana-cloud-ip-addresses-what-you-need-to-know&plcmt=in-text) 客户必须使用自己的区域端点，因为 BYOC 区域被排除在全局端点之外。

3. **为新响应格式更新你的解析器**：API 返回结构化 JSON 与 IPv4 CIDR 网段，而不是扁平的 IP 地址列表。把 `hosted-metrics` 这类旧服务名更新为 `metrics`；`hosted-grafana` 与 `grafana-assistant` 都映射到 `grafana`。

4. **在移除旧配置前先测试**：尽可能临时把旧系统与新系统返回的地址合并在一起。在完成切换之前，验证遥测投递、查询、告警通知以及其它相关连接是否正常。

5. **动态拉取 API**：IP 地址会变化，所以应按固定计划定期获取当前响应，而不是把单个地址复制进长期存活的防火墙配置里。

6. **尽可能使用私有连接**：使用 AWS PrivateLink、GCP Private Service Connect 或 Azure Private Link 这样的私有连接，可以完全免除 IP allowlist 的需求。对于继续走公网的流量（例如从 Grafana Cloud 到外部数据源或通知端点的连接），你可能仍然需要 allowlist。请对每一条流量路径分别评估。

你可以在 Grafana Cloud stack 的实例详情页找到 stack 所在的区域。

## 时间线

**新的 Allowlist API 现在已可用**。所有按产品划分的旧格式——JSON 列表、对应的 `.txt` 版本，以及 `src-ips.<product>.grafana.net` DNS 记录——会继续可用并保持更新**直到 2027 年 1 月 31 日**，之后将被移除。

如果你的任何防火墙自动化会解析旧的 `src-ips.*.grafana.net` DNS 名称，请确保把这些也迁移掉。请在 2027 年 1 月 31 日之前完成向 `https://allowlists.grafana.net/` 的迁移。

## 我们为什么要做这个变更

我们重做了 Grafana Cloud 发布 IP allowlist 的方式，从多种格式混杂加全局列表，转变为单一的、区域感知的 JSON schema。结果是对它做自动化更容易、推理更清晰——无论你用的是哪个产品、哪个区域、哪种部署模式。下面是你会遇到的变化：

- **一种格式替代多种**：跨所有产品与所有区域的单一 JSON schema，取代了此前 JSON、文本与 DNS 列表混杂的局面。
- **这套单一 JSON schema 更易**解析、自动化与校验。
- **更好的粒度**：精确查询你需要的范围，无论是所有 Grafana Cloud 区域、单个区域，还是某个区域内的单个服务。不再需要从一份全局列表里过滤出真正适用于你 stack 的地址。
- **明确的流量方向**：每份 allowlist 都清楚说明它覆盖的是 **ingress** 流量（列出你的系统在向 Grafana Cloud 服务发送数据或查询时连接的公网目的 IP 地址），还是 **egress** 流量（列出 Grafana Cloud 在连接你的系统时所使用的公网源 IP 地址，包括数据源查询与告警通知）。不用再猜哪份列表该配在防火墙的哪一侧。
- **跨部署模式的支持**：区域化设计既适用于 Grafana Cloud 托管区域，也适用于 BYOC，同时保留 BYOC 的区域隔离性。

## 在哪里了解更多

完整细节、响应 schema 与示例见[需要加入 allowlist 的源 IP 地址列表](https://grafana.com/docs/grafana-cloud/security-and-account-management/allow-list/?pg=a-new-allowlists-design-for-grafana-cloud-ip-addresses-what-you-need-to-know&plcmt=in-text#list-of-source-ips-to-add-to-your-allowlist)。如需进一步指导，请联系 Grafana Labs 支持团队。

下图对比旧的多格式发布方式与新的统一 API：

```
   旧方式（2027-01-31 前仍可用）                新方式
   ┌──────────────────────────────┐        ┌────────────────────────────────┐
   │ grafana.com/api/*/source-ips │        │ allowlists.<region>.grafana.net│
   │   → 扁平 JSON 数组           │        │   /v1/<service>  单服务单区域  │
   │   → .txt 变体                │        │   /v1/           单区域全服务  │
   │ src-ips.<product>.              │     │                                │
   │   grafana.net（DNS TXT/A）    │        │ allowlists.grafana.net/v1/     │
   │   → 按产品/全局混杂          │        │   → 非 BYOC 全区域全服务       │
   └──────────────┬───────────────┘        │   → 结构化 JSON + IPv4 CIDR    │
                  │                        │   → ingress / egress 方向标注  │
                  │  必须改解析器          └───────────────┬────────────────┘
                  └───────────── 迁移 ────────────────────▶ │
                                                           ▼
                                    服务名：grafana / metrics / logs / traces
                                            profiles / otlp / alerts
                                            fleet-management
                                    旧名映射：hosted-metrics → metrics
                                              hosted-grafana / grafana-assistant
                                                → grafana
```

> 💡 **译注**：这个变更最容易被低估的点是第 1 条需求——**"这不是可以直接替换的 URL 变更"**。很多团队把 allowlist 自动化写成了 `curl` 取回一个 IP 列表然后直接灌进防火墙，旧端点返回的是扁平数组或纯文本，这种写法能跑；新端点返回的是带 `direction`、`cidr` 等字段的结构化 JSON，同一段脚本会静默解析出空集合，或者把 JSON 字段名当成 IP 塞进去。所以迁移的关键不是换 URL，而是**换解析器 + 换测试方式**。三个操作层面的提醒：① **先合并再切换**——文章明确建议临时把新旧两套地址并集起来跑一段时间，因为 allowlist 一旦漏了某个 egress IP，坏掉的往往是告警通知（最容易延迟暴露的路径），而不是数据写入。② **区分 ingress / egress 两个方向**——ingress 是"你要连 Grafana Cloud 的目的地址"，egress 是"Grafana Cloud 要连你的源地址"，这两份列表必须配在防火墙的不同侧，旧设计里这一点是隐含的，很容易配反。③ **BYOC 必须用区域端点**，因为全局端点排除了 BYOC 区域，如果你的 stack 是 BYOC 却用了 `allowlists.grafana.net/v1/`，会拿到一份完全不含自己区域的列表——这是一个不会报错、只会让连接莫名失败的错误。最后，第 6 条其实是最值得先做的：能用 PrivateLink / Private Service Connect / Azure Private Link 的路径，直接用掉 allowlist 这个负担。

---

## 总结

**关键结论**

- 请在 2027 年 1 月 31 日之前完成向 https://allowlists.grafana.net/ 的迁移
- 某个区域内的单个服务：https://allowlists.<your-region.grafana.net/v1/<service
- 某个区域内的所有服务：https://allowlists.<your-region.grafana.net/v1/

**行文脉络**

- 你需要做什么
- 时间线
- 我们为什么要做这个变更
- 在哪里了解更多

*（本段由正文结构与核心要点自动整理。）*
