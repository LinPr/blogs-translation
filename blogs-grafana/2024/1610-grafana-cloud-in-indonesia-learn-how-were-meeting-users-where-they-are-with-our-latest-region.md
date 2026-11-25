# Grafana Cloud 落地印度尼西亚：我们如何用最新区域更贴近用户

> 原文标题：Grafana Cloud in Indonesia: Learn how we’re meeting users where they are with our latest region
> 原文链接：https://grafana.com/blog/grafana-cloud-in-indonesia-learn-how-were-meeting-users-where-they-are-with-our-latest-region/
> 发布日期：2024-11-02

---


## 核心要点

- 为庆祝这个激动人心的里程碑，请于 11 月 12 日参加 Grafana Cloud Launch Day Jakarta
- 为了持续满足全球 Grafana 用户的需求，我们很高兴地宣布在印度尼西亚新增一个 Grafana Cloud 区域
- 与当地用户更紧密地连接，使 Grafana Cloud 成为第一个专门托管在该 AWS 区域的可观测性平台
- 把我们的开放、可组合的可观测性平台带到东南亚用户身边，我们正让更快、更可靠的服务成为可能，以契合在这个活跃市场中经营的企业的独特需求
- 这也是在最近于日本的扩张之后做出的——今年早些时候我们在那里开设了新区域，以支持日益壮大的、拥抱 Grafana 的开发者与工程师社区

## 导读

为庆祝这个激动人心的里程碑，请于 11 月 12 日参加 Grafana Cloud Launch Day Jakarta；为了持续满足全球 Grafana 用户的需求，我们很高兴地宣布在印度尼西亚新增一个 Grafana Cloud 区域；与当地用户更紧密地连接，使 Grafana Cloud 成为第一个专门托管在该 AWS 区域的可观测性平台。全文分 1 个小节展开。

---

> **注意：** Grafana Cloud 印度尼西亚区域已于 2024 年 11 月 6 日（星期三）上线。

为了持续满足全球 Grafana 用户的需求，我们很高兴地宣布在印度尼西亚新增一个 Grafana Cloud 区域。

这个新的 Grafana Cloud 区域将于本月上线，它得益于我们与 AWS 的合作。我们将利用他们的亚太（雅加达）区域，与当地用户更紧密地连接，使 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 成为第一个专门托管在该 AWS 区域的可观测性平台。

为助力这个新区域的上线，我们正与我们信赖的本地伙伴 iZeno 合作。iZeno 带来了云解决方案方面的专业能力，以及对印尼市场的深刻理解。「良好的关系建立在信任、协作与共同愿景之上，」iZeno 国家销售总监 Andri Firtiyan 说。「当我们携手合作，我们创造推动创新与成功的机会，证明我们共同能达成的远超过独自所能。」

随着数据主权对组织变得日益关键，这个新的印尼区域旨在满足当地对数据本地控制、更好性能以及符合印尼数据法规的日益增长的需求。把我们的开放、可组合的可观测性平台带到东南亚用户身边，我们正让更快、更可靠的服务成为可能，以契合在这个活跃市场中经营的企业的独特需求。

## Grafana Cloud，离你更近

这次扩张再次确认了我们的承诺：帮助印度尼西亚以及更广阔的亚太地区的组织充分释放 Grafana Cloud 的潜力，同时遵守当地法规。

这也是在[最近于日本的扩张](https://grafana.com/blog/2024/07/26/grafana-labs-expands-its-open-source-observability-community-in-japan/?pg=grafana-cloud-in-indonesia-learn-how-were-meeting-users-where-they-are-with-our-latest-region&plcmt=in-text)之后做出的——今年早些时候我们在那里开设了新区域，以支持日益壮大的、拥抱 Grafana 的开发者与工程师社区。此外还有澳大利亚、印度和新加坡的[现有区域](https://grafana.com/docs/grafana-cloud/account-management/regional-availability/?pg=grafana-cloud-in-indonesia-learn-how-were-meeting-users-where-they-are-with-our-latest-region&plcmt=in-text)。

### 展望未来

Grafana Cloud 印尼区域的发布只是开始。我们始终致力于扩大在东南亚的存在，并与 AWS 和 iZeno 这样的行业领导者合作，让组织能够采用可观测性——从运营仪表盘到完全集中化的系统，以及介于两者之间的一切——而不必承担自建和维护整套体系的额外负担。

为庆祝这个激动人心的里程碑，请于 11 月 12 日参加 **[Grafana Cloud Launch Day Jakarta](https://events.grafana.com/grafana-aws-izeno-jakarta2024/?pg=blog&plcmt=body-txt)**。不要错过这个聆听 Grafana Labs、AWS 和 iZeno 行业领袖与专家分享并与之交流的机会。我们会谈论可观测性的趋势与最佳实践，你也能直接从该领域的专家那里学习。

下图示意 Grafana Cloud 印尼区域与周边区域的拓扑关系：

```
                      ┌─────────────────────────────┐
                      │   Grafana Cloud 控制面        │
                      │  （账号 / 计费 / 全局路由）    │
                      └───────┬──────────┬──────────┘
                              │          │
        ┌─────────────────────┘          └──────────────────────┐
        ▼                                                       ▼
  ┌───────────────────────────┐                    ┌────────────────────────┐
  │ AWS ap-southeast-3        │                    │ 其他亚太区域            │
  │ 雅加达（本次新增）         │                    │ 悉尼 / 孟买 / 新加坡     │
  │                           │                    │                        │
  │  Metrics ──▶ Mimir        │                    │  数据留在本地           │
  │  Logs    ──▶ Loki         │                    │  就近接入降低延迟        │
  │  Traces  ──▶ Tempo        │                    └────────────────────────┘
  │  Profiles ─▶ Pyroscope    │
  │                           │
  │  数据不出境，满足本地法规   │
  └─────────────┬─────────────┘
                │
                ▼
  ┌───────────────────────────────────────────────────┐
  │ 印尼本地客户：更低的采集延迟、更短的故障域          │
  │ 本地伙伴 iZeno 提供落地与支持                      │
  └───────────────────────────────────────────────────┘
```

> 💡 **译注**：Grafana Cloud 的「区域（region）」是可观测性的一个实际约束条件，不只是合规问题。遥测数据从采集点发到区域端点（如 `otlp-gateway-<region>.grafana.net`），跨区传输意味着更高的出口流量费用与更高的延迟。选择就近区域，既能满足数据主权要求（例如印尼 PDP Law），也能显著降低跨区出网开销。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等的最简单方式。我们有一个慷慨的永久免费层，以及适配各种用例的套餐。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 为庆祝这个激动人心的里程碑，请于 11 月 12 日参加 Grafana Cloud Launch Day Jakarta
- 为了持续满足全球 Grafana 用户的需求，我们很高兴地宣布在印度尼西亚新增一个 Grafana Cloud 区域
- 与当地用户更紧密地连接，使 Grafana Cloud 成为第一个专门托管在该 AWS 区域的可观测性平台

**行文脉络**

- Grafana Cloud，离你更近

*（本段由正文结构与核心要点自动整理。）*
