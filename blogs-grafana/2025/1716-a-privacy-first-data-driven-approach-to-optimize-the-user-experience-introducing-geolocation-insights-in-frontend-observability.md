# 以隐私优先、数据驱动的方式优化用户体验：Frontend Observability 推出地理位置洞察

> 原文标题：A privacy-first, data-driven approach to optimize the user experience: Introducing Geolocation Insights in Frontend Observability
> 原文链接：https://grafana.com/blog/a-privacy-first-data-driven-approach-to-optimize-the-user-experience-introducing-geolocation-insights-in-frontend-observability/
> 发布日期：2025-04-08

---


## 核心要点

- 严格的保留策略：默认情况下，地理位置元数据遵循日志与 Trace 的标准 30 天保留策略
- 1. 在 Frontend Observability 中导航到你的应用并选中它
- 2. 点击 Settings 标签页
- 3. 打开 Enable Geolocation 开关，并按需选择想要的粒度
- 4. 通过把特定国家加入 Denylist 来排除其跟踪

## 导读

Grafana Cloud Frontend Observability 是一个真实用户监控（RUM）方案，能立即、清晰、可执行地洞察 Web 应用的终端用户体验。了解这些终端用户位于何处，可以为前端性能、错误模式与整体用户体验带来有价值的洞察。（全文分 4 个小节展开。）

---

这就是我们在 Frontend Observability 中推出 **Geolocation Insights** 的原因——它让你可以基于位置数据对前端遥测做过滤、切分与分析。借助这些新能力，你可以进一步优化 Web 性能、本地化内容、为用户量身定制体验，同时贯彻 [Privacy by Design](https://en.wikipedia.org/wiki/Privacy_by_design) 原则。

继续读下去，了解地理位置数据为何重要；我们如何设计 Geolocation Insights 以帮助满足 GDPR、ePrivacy 及其它数据隐私法规；以及如何在 Grafana Cloud 中开始使用该特性。你也可以在下面的视频里观看 Geolocation Insights 的演示。

## 地理位置数据：为什么重要，以及如何在 Frontend Observability 中使用

应用的前端性能往往受到终端用户相对于支撑该应用的基础设施（如 CDN 节点与后端服务）的位置影响。

这意味着，当 SRE 或开发者想评估前端性能时，常常会问：

- 我们的终端用户位于哪里，他们的位置究竟如何影响性能？
- 加载缓慢是否集中在特定区域？
- 我们是否需要针对某些地理区域优化基础设施？
- 我们能否按位置跟踪错误，以识别区域性问题？

现在，借助 Frontend Observability 中的 Geolocation Insights，你的团队可以轻松找到这些（以及更多）问题的答案。

具体而言，你可以用这个新的地理位置特性来：

- 按**大洲**、**国家**、**行政区（subdivision）**、**城市**与**网络**过滤前端遥测。
- 使用内置的拆分视图（breakdown）理解不同区域的性能差异。
- 识别基于位置的错误趋势，以优化调试与支持流程。
- 在 Grafana Cloud dashboard 中可视化实时地理位置数据。

## Privacy by Design：保护终端用户数据

为帮助确保符合 [GDPR](https://gdpr-info.eu/)、[ePrivacy](https://www.edps.europa.eu/data-protection/our-work/subjects/eprivacy-directive_en)、[CCPA](https://oag.ca.gov/privacy/ccpa) 以及其它隐私法规，我们按照 Privacy by Design 原则构建了 Geolocation Insights——这是一种从一开始就把隐私与数据保护嵌入应用设计的工程方法。

与某些传统地理位置跟踪方法不同，我们的隐私优先做法使用部署在我们自己基础设施内的离线地理数据库（[MaxMind](https://www.maxmind.com/en/home)），这意味着没有任何 IP 地址被发送给外部服务。此外，Geolocation Insights 还提供：

- **匿名化与数据最小化**：Geolocation Insights 不存储 IP 地址。IP 只被临时使用，且在终端用户的浏览器内本地处理，在导出位置数据后立即丢弃。
- **双重选择同意与可配置粒度**：地理位置跟踪默认关闭，以便对数据采集拥有完全控制。要启用它，你必须同时在 Grafana Cloud Frontend Observability UI 与 Web SDK 配置中开启该特性。在 Grafana Cloud 中启用时，你可以指定想要的粒度（例如大洲、国家、行政区、城市与网络）。默认按国家级采集。要完全激活地理位置跟踪，还必须配置 Web SDK，使其在面向终端用户的应用中显式包含该设置。
- **严格的保留策略**：默认情况下，地理位置元数据遵循日志与 Trace 的标准 30 天保留策略。
- **基于角色的访问控制（RBAC）**：地理位置数据的访问由 Grafana 的 RBAC 系统管理，确保只有被授权的用户才能查询位置数据。

*注意：在适用的情况下，终端用户层面的选择同意（opt-in）仍需要由你负责实现。我们在赋能 Frontend Observability 的开源 Web SDK [Grafana Faro](https://grafana.com/oss/faro/?pg=a-privacy-first-data-driven-approach-to-optimize-the-user-experience-introducing-geolocation-insights-in-frontend-observability&plcmt=in-text) 中引入了一种机制，可以按用户维度获取信息，从而让选择同意的决定权落在终端用户手上。如果你已在 Grafana Cloud 中禁用该特性，终端用户无法自行启用地理位置。此外，当终端用户关闭或拒绝选择同意流程时，不会采集任何地理位置数据。要让地理位置跟踪在既有应用中生效，需要修改 SDK 配置。*

## 开始使用 Geolocation Insights

无论是对既有应用还是新应用，你都可以按以下步骤在 Frontend Observability 中启用 Geolocation Insights：

**既有应用**：

1. 在 Frontend Observability 中导航到你的应用并选中它。
2. 点击 **Settings** 标签页。
3. 打开 **Enable Geolocation** 开关，并按需选择想要的粒度。
4. 通过把特定国家加入 **Denylist** 来排除其跟踪。
5. 设置会自动保存。
6. 点击 **Configure SDK**，把代码片段复制到你自己的应用中，使改动生效。

**新应用**：

1. 导航到 Frontend Observability 并点击 **Create New**。
2. 在创建新应用时启用地理位置，并在需要时选择粒度级别。
3. 把要排除的国家加入 **Denylist**。
4. SDK 配置会自动调整以反映所选选项。
5. 完成设置后，地理位置遥测数据就会开始被采集。

### 可视化地理位置数据

启用 Geolocation Insights 之后，你就可以在 Grafana Cloud dashboard 中可视化地理位置元数据。具体来说，你可以：

1. 使用**拆分图表（breakdown charts）**分析用户分布。

![](https://grafana.com/media/blog/2025/04/frontend-observability-geolocation/frontend-observability-geolocation-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

2. 应用**过滤器**排查区域性能趋势。

![](https://grafana.com/media/blog/2025/04/frontend-observability-geolocation/frontend-observability-geolocation-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

3. 查看按位置划分的**错误报告**以精确定位问题。

![](https://grafana.com/media/blog/2025/04/frontend-observability-geolocation/frontend-observability-geolocation-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

4. 使用 **Geo Panel** 做交互式地理可视化。

![](https://grafana.com/media/blog/2025/04/frontend-observability-geolocation/frontend-observability-geolocation-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 结语

Geolocation Insights 旨在帮你更好地理解前端性能与终端用户体验。无论你是在排查错误、优化性能，还是做数据驱动的业务决策，该特性都能赋予你所需的可见性，同时对用户隐私与信任保持完全承诺。

你可以在[技术文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/geolocation/?pg=blog&plcmt=body-txt)中了解更多关于 Geolocation Insights 的信息。如果你还没开始，也可以用这份详细的[设置指南](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/quickstart/?pg=blog&plcmt=body-txt)上手 Grafana Cloud 中的 Frontend Observability。我们希望你今天就来试试！

最后，特别感谢 Grafana Labs 高级软件工程师 Kostas Pelelis、高级开发者关系工程师 Bukola Ayodele，以及高级产品设计师 Brie Mignano 的创意协作，帮助本文的配图与演示视频得以实现。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手 Frontend Observability 最简单的方式。我们提供慷慨的永久免费额度，其中包含 5 万次前端 session。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user?pg=plugins&plcmt=grafana-synthetic-monitoring-app)*！*

---

下图示意隐私优先的地理位置处理链路——注意 IP 从不离开浏览器：

```
   浏览器（Faro Web SDK）                                Grafana Cloud
 ┌────────────────────────────────┐              ┌──────────────────────────────┐
 │  1. 采集到终端用户 IP          │              │  Frontend Observability      │
 │  2. 在本地查 MaxMind 离线库    │              │  ┌────────────────────────┐  │
 │     （IP 不出浏览器）          │              │  │ 只接收：continent/     │  │
 │  3. 立即丢弃 IP                │──OTLP/HTTP──▶│  │ country/subdivision/   │  │
 │                                │  仅地理字段   │  │ city/network 字段      │  │
 │  双重开关：                    │              │  └────────────────────────┘  │
 │   · Cloud UI 侧 Enable         │              │   · 默认 30 天保留           │
 │   · SDK 侧显式配置             │              │   · RBAC 控制查询权限        │
 │   · Denylist 可排除特定国家    │              │   · 按国家粒度默认           │
 └────────────────────────────────┘              └──────────────────────────────┘
           ▲                                                  │
           │ 用户拒绝 opt-in ──▶ 不采集任何地理数据            ▼
                                                        Geo Panel / 拆分图表
                                                        错误报告 / 过滤器
```

> 💡 **译注**：这里的关键设计是**把 IP 处理下推到客户端**。传统做法是服务端拿到请求后用 MaxMind 库查 IP 得到国家/城市，但这样 IP 就进入了服务端日志链路，属于个人数据（GDPR 下 IP 被视为个人数据）。Faro 的做法是在浏览器里完成"IP → 地理字段"的转换并立刻丢弃 IP，因此传到 Grafana Cloud 的只有粗粒度的地理标签，数据最小化（data minimization）由此得以满足。

> 💡 **译注**：**subdivision** 是 ISO 3166-2 的行政区划层级（如 `US-CA`、`DE-BY`），比国家细、比城市粗；**network** 一般指 ASN（自治系统号），可用于区分"这个问题只影响某个 ISP 的用户"。粒度越细越有用，但也越接近可识别性，因此文中强调默认按国家级采集、且支持 Denylist 排除特定国家。

---

## 总结

**关键结论**

- 严格的保留策略：默认情况下，地理位置元数据遵循日志与 Trace 的标准 30 天保留策略
- 1. 在 Frontend Observability 中导航到你的应用并选中它
- 2. 点击 Settings 标签页

**行文脉络**

- 地理位置数据：为什么重要，以及如何在 Frontend Observability 中使用
- Privacy by Design：保护终端用户数据
- 开始使用 Geolocation Insights
- 结语

*（本段由正文结构与核心要点自动整理。）*
