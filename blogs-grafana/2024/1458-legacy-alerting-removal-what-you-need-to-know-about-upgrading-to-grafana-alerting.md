# 移除 legacy alerting：升级到 Grafana Alerting 你需要知道什么

> 原文标题：Legacy alerting removal: What you need to know about upgrading to Grafana Alerting
> 原文链接：https://grafana.com/blog/legacy-alerting-removal-what-you-need-to-know-about-upgrading-to-grafana-alerting/
> 发布日期：2024-04-05

---


## 核心要点

- 它最初以 beta 形式随 Grafana 8 引入，目的是在 Grafana OSS、Grafana Cloud 与 Grafana Enterprise 之间统一告警体验
- 它解决了 Grafana 社区里一些得票最高的问题单，并在 Grafana 9 里正式成为默认
- Grafana 9 与 10 的全新安装默认使用 Grafana Alerting 引擎，除非你显式 opt out，否则不需要做任何操作
- 那一天很快就要到了：随着即将发布的 Grafana 11（将于 5 月 14 日正式可用），我们将正式把 legacy alerting 从 Grafana 代码库中完全移除
- 在升级旧告警之前就升级到 Grafana 11，会导致你所有的告警丢失，你会带着一张空白的告警白纸开始用 Grafana 11

## 导读

两年前，在发布 Grafana 9 时，我们[宣布弃用 legacy alerting](https://grafana.com/docs/grafana/latest/alerting/set-up/migrating-alerts/legacy-alerting-deprecation/?pg=blog&plcmt=body-txt)，并引入了 Grafana Alerting —— 所有 Grafana 版本中新的默认告警系统。（全文分 3 个小节展开。）

---

自那时起，我们持续投资 Grafana Alerting，让它更容易[创建与管理告警](https://grafana.com/blog/2023/03/06/grafana-alerting-12-ways-we-made-creating-and-managing-alerts-easier-than-ever/?pg=legacy-alerting-removal-what-you-need-to-know-about-upgrading-to-grafana-alerting&plcmt=in-text)。一路走来，我们也努力让从 legacy alerting 到 Grafana Alerting 的过渡尽可能无感，为最终把 legacy alerting 从 Grafana 中彻底移除的那一天做准备。

那一天很快就要到了：**随着即将发布的 Grafana 11（将于 5 月 14 日正式可用），我们将正式把 legacy alerting 从 Grafana 代码库中完全移除**。所以无论你是一直在拖，还是只是被别的项目占满了时间，现在就是[升级](https://grafana.com/docs/grafana/v10.4/alerting/set-up/migrating-alerts/?pg=blog&plcmt=body-txt)到 Grafana Alerting 的时候，以免你的可观测性系统出现中断。

本文会讲清楚为什么你该做这个切换（如果你还没做），并提供你需要的资源，让你能自信地完成迁移而不中断告警系统。

## 影响谁？

移除 legacy alerting 会影响一部分 Grafana OSS 与 Grafana Enterprise 用户（Grafana Cloud 账号已经被升级到 Grafana Alerting）。你可以根据自己的 Grafana 版本与配置，确认你的安装正在使用哪个告警引擎：

- Grafana 7 及以下一律使用 legacy alerting。
- Grafana 8 有一个可选的管理员 opt-in 来使用 Grafana Alerting。
- Grafana 9 与 10 的全新安装默认使用 Grafana Alerting 引擎，除非你显式 opt out，否则不需要做任何操作。

但真正的问题是：如果我在安装 Grafana 11 之前*不*把 legacy alerting 升级到 Grafana Alerting，会发生什么？

答案是：不会有什么好事。在升级旧告警*之前*就升级到 Grafana 11，会导致你所有的告警丢失，你会带着一张空白的告警白纸开始用 Grafana 11。

## 如何升级到 Grafana Alerting

告警是你可观测性技术栈的眼睛和耳朵，所以我们理解有些用户不愿动它们 —— 尤其在你要处理成千上万条告警、又不确定哪条归谁管的时候。其他潜在障碍包括重新培训团队、重建 CI/CD 流水线、更新 provisioning 流程、适配新的 API —— 这些都要花时间，而对大多数组织来说时间正是稀缺资源。

为解决这些顾虑，我们在 Grafana 10.4 里做了一个[升级预览工具](https://grafana.com/docs/grafana/v10.4/alerting/set-up/migrating-alerts/?pg=blog&plcmt=body-txt#upgrade-with-preview-recommended)，让你能在切换至 Grafana Alerting 之前，在一个安全可控的预览环境里查看、编辑与删除升级后的规则。如果你是从较老版本的 Grafana 升级，我们强烈建议你**先升级到 Grafana 10.4**，利用预览工具更轻松地走完这个过程。

*（注意：* *[Grafana 10.4](https://grafana.com/blog/2024/03/06/grafana-10.4-release-all-the-latest-features/?pg=legacy-alerting-removal-what-you-need-to-know-about-upgrading-to-grafana-alerting&plcmt=in-text)* *是最后一个提供 legacy alerting 的版本，也是最后一个提供自动告警升级的 Grafana 版本。）*

使用预览工具的步骤如下：

1. 在导航面板的 **Alerting (legacy)** 区域进入 **Alerting upgrade** 页面。在那里你可以把已有的告警规则与通知渠道升级到 Grafana Alerting 系统。你也可以查看摘要表，了解改动概览。
2. 检查升级预览，找出并处理任何错误。新规则或通知 —— 以及任何未能自动升级的项 —— 都会被高亮标出。
3. 如果你用 provisioning 方式管理告警规则与通知渠道，你可以导出升级后的版本，生成与 Grafana Alerting 兼容的 provisioning 文件。在完成流程之前，请确保你的 as-code 配置与新系统一致。
4. 一旦你对升级预览的状态有信心，就可以启用 Grafana Alerting。已经完成升级的 Grafana 组织将能继续使用其配置好的设置，而未完成的组织将在重启时走传统的自动升级。

更多信息以及升级旧告警的其他方法见[这里](https://grafana.com/docs/grafana/v10.4/alerting/set-up/migrating-alerts/?pg=blog&plcmt=body-txt)。

## Grafana Alerting 的最新进展

借助 Grafana Alerting，我们把告警与仪表盘解耦，让你的告警系统强大得多、可扩展得多。它最初以 beta 形式随 Grafana 8 引入，目的是在 Grafana OSS、Grafana Cloud 与 Grafana Enterprise 之间[统一告警体验](https://grafana.com/blog/2021/06/14/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/?pg=legacy-alerting-removal-what-you-need-to-know-about-upgrading-to-grafana-alerting&plcmt=in-text)。它解决了 Grafana 社区里[一些](https://github.com/grafana/grafana/issues/7832)[得票](https://github.com/grafana/grafana/issues/6041)[最高](https://github.com/grafana/grafana/issues/6593)[的](https://github.com/grafana/grafana/issues/6983)[问题](https://github.com/grafana/grafana/issues/6557)[单](https://github.com/grafana/grafana/issues/6592)，并在 [Grafana 9](https://grafana.com/blog/2022/06/14/grafana-alerting-explore-our-latest-updates-in-grafana-9/?pg=legacy-alerting-removal-what-you-need-to-know-about-upgrading-to-grafana-alerting&plcmt=in-text) 里正式成为默认。

自那以后，我们倾听社区反馈，用提升体验的改进与创新功能打磨了告警系统。下面简要介绍 Grafana Alerting 的好处，以及这些年我们引入的一些功能：

### 单一窗格（Single pane of glass）

在一个集中的系统里轻松管理所有告警，降低复杂度、简化运营。有了 Grafana Alerting，你可以告别散落各处的配置，享受连贯一致的告警体验。

%3Aquality(90)%2F&w=3840&q=75)

### Prometheus 集成

在已有的 Prometheus 环境中利用外部 Prometheus 支持，实现无缝的监控与告警，最大化互操作性与效率。Grafana 与 Prometheus ruler 及 alertmanager 的深度集成，让你能用上两个平台的全部能力。

%3Aquality(90)%2F&w=3840&q=75)

### 强大的告警规则

你可以用[高级规则与表达式](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-grafana-managed-rule/?pg=blog&plcmt=body-txt)从各种底层数据源创建复杂的告警条件，并用多维规则减少告警规则的分散程度。这意味着要管理、要审视的告警更少，噪声更低，API 与 UI 响应更快 —— 从而让你的团队腾出手来专注于其他项目与职责。

%3Aquality(90)%2F&w=3840&q=75)

### 灵活的通知管理

基于 label [路由并设定优先级](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-notification-policy/?pg=blog&plcmt=body-txt)，简化更复杂的层级化或共享告警的设置与维护。确保关键问题被及时处理，同时让响应者得到基于时间的静默与计划内 mute timing 的支持。

对于更简单的用例，可以在告警上直接用[简化路由](https://grafana.com/blog/2024/04/02/simplified-routing-in-grafana-alerting-easy-secure-and-powerful/?pg=legacy-alerting-removal-what-you-need-to-know-about-upgrading-to-grafana-alerting&plcmt=in-text)配置路由。

%3Aquality(90)%2F&w=3840&q=75)

### 动态模板

用灵活的模板[自定义告警通知](https://grafana.com/docs/grafana/latest/alerting/manage-notifications/template-notifications/?pg=blog&plcmt=body-txt)，实现动态、可适配的告警配置。

### 原生 as-code 支持

以原生支持让开发者可以[把告警当作代码](https://grafana.com/docs/grafana/latest/alerting/set-up/provision-alerting-resources/?pg=blog&plcmt=body-txt)来定义，促进自动化与版本控制。Grafana Alerting 同时支持基于文件的 provisioning 与带专用告警资源的 Terraform。此外，一套完整的 [provisioning API](https://grafana.com/docs/grafana/latest/developers/http_api/alerting_provisioning/?pg=blog&plcmt=body-txt) 让自定义自动化成为可能。

%3Aquality(90)%2F&w=3840&q=75)

### 告警状态历史

理解告警的生命周期对有效的事故管理与事后分析至关重要。Grafana Alerting 对[告警状态历史](https://grafana.com/blog/2023/07/10/how-we-improved-grafanas-alert-state-history-to-provide-better-insights-into-your-alerting-data/?pg=legacy-alerting-removal-what-you-need-to-know-about-upgrading-to-grafana-alerting&plcmt=in-text)提供了有力支持，对告警如何随时间演变提供了宝贵洞察。

%3Aquality(90)%2F&w=3840&q=75)

### 更细粒度的访问控制

如果你使用的是 [Grafana 开源版](https://github.com/grafana/grafana)，Grafana Alerting 与内置的 viewer、editor、admin 角色完全集成，适用于用户、服务账号与团队。你可以自定义文件夹权限，来组织并控制对告警资源的访问。

作为 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 或 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 用户，你还能通过[基于角色的访问控制](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/?pg=legacy-alerting-removal-what-you-need-to-know-about-upgrading-to-grafana-alerting&plcmt=in-text)（RBAC）对告警功能与配置的访问施加精确控制，从而自行定义角色、分配权限。

### 高可用模式

用[高可用模式](https://grafana.com/docs/grafana/latest/alerting/set-up/configure-high-availability/?pg=legacy-alerting-removal-what-you-need-to-know-about-upgrading-to-grafana-alerting&plcmt=in-text)保持告警服务持续运转，最小化停机并确保可靠性。Grafana 提供有力的冗余选项，让你的告警系统在故障面前依然有韧性。

%3Aquality(90)%2F&w=3840&q=75)

legacy alerting 里可能有些东西你会觉得缺失或需要改进，例如告警与仪表盘之间更好的集成。我们正在加强这些集成，但也想听听你希望未来看到哪些其他功能。你可以在 [GitHub](https://github.com/grafana/grafana)、我们的[社区论坛](https://community.grafana.com?pg=legacy-alerting-removal-what-you-need-to-know-about-upgrading-to-grafana-alerting&plcmt=in-text)，以及 [Grafana Labs Community Slack](https://grafana.slack.com/archives/C043CEX9MBK) 的 #alerting 频道找到团队。

下图把升级路径与「不升级的后果」画出来：

```
   你的当前版本
        │
        ├── Grafana 7 及以下 ─────▶ legacy alerting（必须升级）
        ├── Grafana 8 ────────────▶ 取决于是否 opt-in
        ├── Grafana 9 / 10 新装 ───▶ 已是 Grafana Alerting，无需操作
        └── Grafana 9 / 10 显式
            opt out ─────────────▶ 仍在 legacy alerting ⚠

   推荐路径：
   ┌─────────────┐   ① 先升级到 10.4（最后一个带 legacy 的版本）
   │ 旧版 Grafana │ ─────────────────────────────┐
   └─────────────┘                              ▼
                              ┌──────────────────────────────────┐
                              │ Grafana 10.4                     │
                              │  Alerting (legacy) →             │
                              │  Alerting upgrade（预览工具）      │
                              │   ② 预览 / 改正错误               │
                              │   ③ 导出 provisioning 文件        │
                              │   ④ 启用 Grafana Alerting         │
                              └──────────────┬───────────────────┘
                                             │ ⑤ 再升级
                                             ▼
                              ┌──────────────────────────────────┐
                              │ Grafana 11（2024-05-14 GA）       │
                              │  legacy alerting 已从代码库移除    │
                              └──────────────────────────────────┘

   跳过 ②–④ 直接升级到 11：
       旧告警 ──✗──▶ 全部丢失，从空白告警状态开始
```

顺序不能反：**预览升级必须在 10.4 上做**，因为 11 里 legacy 那套代码已经不存在了，届时既没有可迁移的源，也没有预览工具。

> 💡 **译注**：几个要点。第一，**legacy alerting 与 Grafana Alerting 的数据模型完全不同**：legacy 时代告警挂在 dashboard panel 上，规则与面板是一体的；Grafana Alerting 把规则抽出来独立管理，因此才可能跨数据源、跨面板做多维规则。这也是为什么迁移不是简单的「配置搬家」，而是需要预览工具做映射。第二，**「自动升级」只在 10.4 及更早存在**：Grafana 启动时会检测旧告警并自动转换，但这个过程没有回滚、也不容易看清转换结果，所以官方推荐先用预览工具手动确认。第三，**provisioning 用户的坑最深**：如果你的告警是由文件或 Terraform 部署的，直接升级会与 as-code 配置冲突 —— 下次 apply 时可能把新规则覆盖回旧形态，所以第 3 步导出 provisioning 文件是必须的。第四，**RBAC 是 Enterprise/Cloud 才有的能力**，OSS 版只有 viewer/editor/admin 三档加文件夹权限，原文把这一点分开说了。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 它最初以 beta 形式随 Grafana 8 引入，目的是在 Grafana OSS、Grafana Cloud 与 Grafana Enterprise 之间统一告警体验
- 它解决了 Grafana 社区里一些得票最高的问题单，并在 Grafana 9 里正式成为默认
- Grafana 9 与 10 的全新安装默认使用 Grafana Alerting 引擎，除非你显式 opt out，否则不需要做任何操作

**行文脉络**

- 影响谁？
- 如何升级到 Grafana Alerting
- Grafana Alerting 的最新进展

*（本段由正文结构与核心要点自动整理。）*
