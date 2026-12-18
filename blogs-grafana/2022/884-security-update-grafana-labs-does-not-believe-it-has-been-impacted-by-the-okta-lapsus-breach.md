# 安全更新：Grafana Labs 认为自身未受 Okta Lapsus$ 事件影响

> 原文标题：Security update: Grafana Labs does not believe it has been impacted by the Okta Lapsus$ breach
> 原文链接：https://grafana.com/blog/security-update-grafana-labs-does-not-believe-it-has-been-impacted-by-the-okta-lapsus-breach/
> 发布日期：2022-03-24

---

## 核心要点

- 2022-03-25 18:39:55 UTC 的状态更新：Grafana Labs 没有理由认为自身受到 Okta Lapsus$ 泄露事件影响，本文已据此更新。
- Okta 在 Grafana 内部仅作为主要的 Directory 与 Identity Provider 使用；除非客户主动配置，Okta 不用于客户身份认证，Grafana 也不在 Okta 中存放任何客户数据。
- 事后排查把 Okta 的用户活动与外部系统的 event log 做了关联分析，未发现可疑活动。
- 采取的措施包括使或轮换可能处于风险中的会话、凭证与认证 token，并开始评估 IdP 方案的健壮性与对第三方服务商的依赖度。

## 导读

这是一份事件进行中的安全通报，而不是技术复盘。2022 年 3 月 22 日 Lapsus$ 声称攻破 Okta 后，Grafana Labs 用一份简短的公开说明回答客户最关心的三个问题：我们的客户数据在不在 Okta 里、有没有异常登录、接下来做什么。答案分别是「不在」「没发现」「加保险并重新评估 IdP」。文中还特意区分了「Okta 作为内部 IdP」和「Okta 作为客户认证方式」这两件容易被混为一谈的事，这个区分是理解整篇通报的关键。

---

> *2022-03-25 18:39:55 UTC 状态更新：目前，Grafana Labs 没有理由认为自身受到了 Okta Lapsus$ 泄露事件的影响。本文已更新。*

3 月 22 日上午（UTC），有关 Lapsus$ 组织可能攻破 Okta 的消息开始在互联网上流传。Okta 随后确认泄露确实发生，且部分客户受到影响。除非客户专门做了配置，Okta 并不用于我们系统上的客户身份认证。我们不在 Okta 中存储任何客户数据。不过，Okta 确实被用作 Grafana 内部的 Directory 与 Identity Provider 主力。

Okta 已提供确认，证实 Grafana 未受此次泄露影响。任何相关更新我们都会继续发布在这里。

> 💡 **译注**：这里「Okta 是我们的内部 IdP」与「Okta 是否参与客户登录」是两条独立的信任边界，作者把它们分开说，不是文字游戏。前者意味着一旦 Okta 被攻破，攻击者可能拿到的是员工身份与内部系统的入口；后者才关系到客户的账号与数据。安全通告里最容易被读者自动合并成一句「你们是不是被黑了」，而这种合并会让读者对风险的判断失焦。所以读这类通报时，先找「哪些资产在受影响的系统里」这一句话，比看结论更有用。

我们一直在审查内部服务日志以寻找可疑活动，但到目前为止没有发现任何异常。这次审查包括把 Okta 的用户活动与来自外部系统和服务的 event log 做关联分析，以识别可能未被 Okta 自身日志捕获的活动。我们也借此机会投入了额外精力，进一步加强这一领域的日志能力与取证能力。

考虑到该事件仍存在一些不确定性，我们正在采取额外的预防措施，例如让可能处于风险中的会话、凭证和认证 token 过期或对其进行轮换等。我们也已开始对 IdP 系统进行审查，并正在评估各种选项，以提升内部认证系统的健壮性、降低对第三方服务商的暴露面，并确保我们的安全需求得到充分满足。

如果你有任何疑问或顾虑，请通过你的 [grafana.com](https://grafana.com/?pg=blog&plcmt=body-txt) 门户页面提交工单，联系我们的支持团队。

## 报告安全问题

如果你认为自己发现了安全漏洞，请前往我们的[报告安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=security-update-grafana-labs-does-not-believe-it-has-been-impacted-by-the-okta-lapsus-breach&plcmt=in-text)，了解如何提交安全报告。

## 安全公告

我们在博客上维护了一个[安全分类](https://grafana.com/tags/security/?pg=security-update-grafana-labs-does-not-believe-it-has-been-impacted-by-the-okta-lapsus-breach&plcmt=in-text)，任何包含安全修复的补丁，我们都会在这里发布摘要、修复方案与缓解细节。

你也可以订阅我们的 [RSS feed](https://grafana.com/tags/security/index.xml?pg=security-update-grafana-labs-does-not-believe-it-has-been-impacted-by-the-okta-lapsus-breach&plcmt=in-text)。

---

## 总结

- **这是一份状态通报，不是事故复盘。** 它给出的是「当前结论 + 已做动作 + 后续渠道」，没有根因分析，也不该被当作复盘来读。
- **信任边界要拆开看：** Okta 是 Grafana 的内部 IdP，但非经客户配置不参与客户认证，且 Okta 中不存客户数据——这两点决定了事件对客户的实际暴露面。
- **「未发现」不等于「不可能」。** 作者的措辞是 "have found nothing so far"，同时仍在做日志关联与取证，说明结论是进行时的。
- **处置动作是可复用的模板：** 轮换可能暴露的会话/凭证/token，再评估 IdP 依赖，比单纯发公告更能降低二次风险。
- **对读者的实际意义：** 若你的组织同样把 Okta 当内部 IdP，应当自问两个问题——内部系统日志能否与 Okta 活动关联、以及是否有一套不依赖单一 IdP 的应急预案。
