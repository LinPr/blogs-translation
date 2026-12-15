# SET allow_preview_features = 1：ClickHouse Cloud 的自助式预览功能

> 原文标题：SET allow_preview_features = 1: Self-service previews in ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/self-service-previews-in-clickhouse-cloud
> 发布日期：2026-11-13

---

## 核心要点

- ClickHouse Cloud 上线 **Self-Service Previews**：控制台新增一个页面，所有人（不再需要「认识人」）都能看到有哪些预览功能、哪些可自助开启、哪些需排队申请；入口在 **Organization Settings → Previews**，2026 年 **11 月 3 日**起分批推送到各组织。
- 预览功能分两种：**Self-Enablement**（自己看文档、自己打开、就地反馈）和 **Self-signups**（需要额外支持，填表排队等联系）。
- 首批可自助开启的有三项：**Health Checks**、**Table Views**（新增 Tables 与 Query Performance 两个监控面板）、**Approved Domains**（不支持 SAML SSO / SCIM）；排队申请的有 **On-Demand Compute** 和 **Schema Advisor**。
- 治理细节到位：组织级预览只有 **Org Admin** 能切换，普通成员只读可见；每次开关都会写进 **audit log**；不可用的区域或套餐下，功能根本不会显示。
- 全部操作都有 **ClickHouse Cloud OpenAPI** 对应端点：`GET /v1/organizations/{organizationId}/previews` 与 `PATCH .../previews/{previewId}`，请求体是 `{ "enabled": boolean }`。
- 预览不受默认 SLA 覆盖，毕业（GA）后会从该页面消失、直接并进 ClickHouse 本体。

## 导读

这是一篇产品发布公告，解决的是一个很具体的摩擦：ClickHouse Cloud 的预览功能过去藏在「天鹅绒围栏」后面——要么客户团队在电话里提过，要么你得在工单里说出通关密语。对产品经理来说这是典型的反馈流失：想用的人找不到入口，能提供反馈的人拿不到功能。Self-Service Previews 把这件事变成一个页面：列出全部预览、标明自助开启还是排队申请、开关一键、反馈一键。文章还交代了权限模型、审计日志和 OpenAPI 端点，适合给要做合规审批的团队转发。

---

如果你在 ClickHouse 社区待过一段时间，就知道我们发布得很快。但速度是有副作用的：容易漏掉东西，而且最新的东西往往最容易漏掉。过去，我们 Cloud 的预览功能都放在一道天鹅绒围栏后面，想进去得认识人——也许是你的客户团队在电话里提过，也许是你在工单里说出了那句通关密语。不管是什么方式，它都造成了不必要的摩擦。而作为产品经理，用户反馈是无价的，所以能拿到越多越好。

我们也知道，作为 ClickHouse 用户，你既想用最前沿的东西，又想拿到所有的「玩具」。所以今天，我们把访问权民主化。

我们正在 ClickHouse Cloud 推出 **Self-Service Previews**：控制台里的一个页面，*所有人*都能看到预览里有什么。这里会是你查看哪些预览已经可用、是自助开启还是需要排队申请的地方。不需要认识人。

## 预览功能 {#previews}

长期使用 ClickHouse 的用户知道我们有一批以 `allow_experimental_*` 开头的魔法设置，它们让你访问那些已经可用、但可能还需要些打磨的新功能。

预览对 ClickHouse Cloud 来说是一个道理：功能已经做出来、准备好接收反馈，但还没到可以默认开启的程度。

在 Previews 页面上，每个预览属于两种之一：

* Self-Enablement：这些功能你可以自行开启。在同一个页面上读文档、打开开关、给我们反馈。
* Self-signups：这些功能可能需要额外支持。通过弹窗表单加入等待名单，我们会联系你并授予访问权限。

我们仍然建议你保持谨慎，并注意你打算在哪个环境里开启（生产还是开发）。由于实验性质，预览不在默认 SLA 的覆盖范围内。一旦某个预览毕业到下一个产品阶段，它就会从页面上消失，直接成为 ClickHouse 的一部分。

## 如何访问 {#how_to_access_it}

进入 **Organization Settings → Previews**。所有你有资格使用的预览都会显示出来。

![](https://clickhouse.com/uploads/preview_features_nov2026_previews_page_2678093b3b.png)

就这样。这就是那个页面。它无聊得恰到好处。

给在座管理员补充几个细节：

* **组织级预览只能由 Org Admin 切换。** 其他人都能看到（用于「发现」），但开关是灰的，并附一句友好的提示，让你去找管理员。
* **每次变更都会写进审计日志。** 当有人开启或关闭某个预览时，你会知道是谁、什么时候。
* **你看到的取决于你的资格。** 有些预览只在特定区域或套餐中可用。如果某个功能对你还不可用，它干脆就不会显示。

## 那今天我能用什么？ {#so_what_can_i_use_today}

这次首轮上线包含组织级功能。

可以直接切换的：

* [**Health Checks**](https://clickhouse.com/docs/products/cloud/features/monitoring/cloud-console)：在你 ClickHouse 服务的监控概览页上启用「health overview」面板，用来暴露问题和优化建议。
* [**Table Views**](https://clickhouse.com/docs/products/cloud/features/monitoring/cloud-console)：启用两个新的 Monitoring 仪表盘 ——「Tables」和「Query Performance」，让你看清表、schema 以及常见的查询模式。
* [**Approved Domains**](https://clickhouse.com/docs/products/cloud/guides/security/cloud-access-management/approved-domains)：验证你公司的邮箱域名，使通过这些域名注册的人可以加入你的组织。不支持 SAML SSO 或 SCIM。

开放排队申请的：

* **On-Demand Compute：** 为你最密集的负载提供即时算力。它不扩整个服务，而是让你在查询中获取额外的 worker。可以在不干扰生产的情况下跑重度的 ad hoc 查询和数据湖读取查询。
* **Schema Advisor：** AI 辅助的 schema 迁移工具，从给出建议、做影响分析到部署全程引导。它会推荐能降低成本、加快查询的 schema 改动。每项改动都可以先在 sandbox 里测试，你批准后再零停机应用。

后续会有更多预览出现，包括用户级的 feature flag。请把这个页面当成你新的常刷页面。🙂

## 给自动化人群 {#for_the_automation_crowd}

如果你不喜欢在 UI 里点来点去，同样的控制能力可以通过 ClickHouse Cloud OpenAPI 获得：

```bash
# What previews can I see?
GET  /v1/organizations/{organizationId}/previews

# Turn one on (or off)
PATCH /v1/organizations/{organizationId}/previews/{previewId}
{ "enabled": boolean } # Request body
```

* [GET 端点](https://clickhouse.com/docs/products/cloud/api-reference/organization/organization-public-previews-get-list)
* [PATCH 端点](https://clickhouse.com/docs/products/cloud/api-reference/organization/organization-public-preview-patch)

别担心，我们没忘了机器人。Agent 支持也快来了。

> 💡 **译注**：公布 OpenAPI 端点对这类「预览开关」功能是关键一步。预览功能一旦进入企业环境，开关就不能只是控制台里的一个按钮——它要和 IaC（Terraform 之类的 provider）、变更审核流程、审计留痕串起来，否则「谁在生产环境打开了实验性功能」这个问题就答不出来。把 `PATCH` 端点与 audit log 一起给出，等于让预览功能可以被纳入正常的变更管理，而不是绕过它。

## 告诉我们你的想法（我们是认真的！） {#tell_us_what_you_think}

预览的全部意义在于：在我们宣布某个东西完成之前，先从你这里学到东西。每个公开预览都有反馈按钮：一个赞、一个踩、一个可选评论，以及一个复选框表示你是否愿意我们后续联系你。

你的反馈会落到一张 ClickHouse 表里。别担心——我们在盯着它，确保捕捉到你所有的想法。盯得很紧。可能太紧了。💀

## 现在去拨几个开关吧 {#now_go_flip_some_toggles}

Self-Service Previews 从 11 月 3 日开始逐步推送。一旦轮到你的组织，就进 **Organization Settings → Previews**，看看有什么可用，打开任何看起来有意思的，并为接下来的功能申请访问权限。告诉我们你的想法！

---

## 立即上手

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 $300 免费额度。

[立即注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-3029-get-started-today-sign-up&utm_blogctaid=3029)

## 总结

- **解决的是一类组织摩擦，不是技术问题**：预览功能本身早就在，缺的是「可发现」和「可自助开启」这两步，于是大量潜在反馈用户被挡在流程外面。
- **两种开启模式对应两种风险等级**：Self-Enablement 适合影响范围可控、开错了也能关掉的功能；需要额外配置或额度支持的功能走 Self-signups 排队，避免用户自助开启后卡在半路。
- **权限与审计是 preview 能进生产的前提**：Org Admin 独占切换权、每次开关进 audit log、按区域/套餐过滤可见性，这三条决定了预览不会被误当成稳定功能来依赖。
- **自动化路径已经打通**：同一套控制通过 OpenAPI 暴露（`GET` 列表、`PATCH` 开关），意味着预览状态可以纳入 IaC 和变更流程，而不是只能靠人去点控制台。
- **边界要记清**：预览不受默认 SLA 覆盖，且功能毕业（GA）后会从页面消失、直接并进 ClickHouse——不要把依赖预览功能的自动化脚本写成「永远在预览页里能找到」。
- **首批可用的都是低成本治理功能**：Health Checks 与 Table Views 只是打开监控面板，Approved Domains 是账号准入，适合先在开发环境试，再决定是否推到生产组织。
