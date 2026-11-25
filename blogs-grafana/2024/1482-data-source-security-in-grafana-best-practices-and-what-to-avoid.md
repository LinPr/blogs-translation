# Grafana 中的数据源安全：最佳实践与应避免的做法

> 原文标题：Data source security in Grafana: Best practices and what to avoid
> 原文链接：https://grafana.com/blog/data-source-security-in-grafana-best-practices-and-what-to-avoid/
> 发布日期：2024-05-07

---


## 核心要点

- 其中始终会发布任何包含安全修复的补丁的摘要、修复措施与缓解细节
- 随着越来越多用户采用 Grafana，我们有时会看到对「Viewer」含义的困惑
- 简单说：一个已认证的 Viewer 可以做到该数据源被配置允许的一切
- 面板与仪表盘只是访问数据的便捷入口，它们并不取代数据源的管控与权限
- 下图示意权限是如何被「数据源凭据」这一层统一定义的

## 导读

最近有一份错误的安全报告被发表，声称 Grafana 中存在 SQL 注入攻击。正如我们已经向该安全研究员沟通的，这份报告是错的。在 Grafana 中，已认证用户拥有的权限，与配置该底层数据源所用用户的权限相同。这不是安全问题，而恰恰是面向已认证用户有意设计并有[文档说明的行为](https://grafana.com/docs/grafana/latest/administration/data-source-management/?pg=data-source-security-in-grafana-best-practices-and-what-to-avoid&plcmt=in-text#data-source-permissions)，也是 Grafana「大帐篷」（big tent）战略与高性能的基础。（全文分 5 个小节展开。）

---

由于这一点一直让用户困惑，我们希望编写一份公开材料，解释 Grafana 中凭据与权限如何相互作用，并分享 Grafana 数据源安全的最佳实践。

## Grafana 数据源如何工作

Grafana 几乎可以可视化任何数据存储中的数据。我们通过「大帐篷」方式实现这一点，主动优先与所有人（甚至直接竞争对手）互操作。为了查询数据，Grafana 的「数据源」被授予访问这些第三方数据存储的权限。正如每次访问数据时都该做的那样，精确地了解其工作机制是个好主意。

Grafana 的部分强大与快速，来自数据源构建了一条数据管道这一事实。Grafana 不要求你把数据复制或存储到别处。原始数据存储始终是最终的真相来源，不存在随时间推移数据分叉的风险。举例来说，这正是我们看到商业智能（Business Intelligence）被大量采用的原因：无需把数据导出到 Excel/Google Sheets，也就没有立刻就过时的副本。

通过 Grafana 访问并进而展示数据有两种基本方式：匿名访问与已认证访问。匿名访问使用一条更受限制、也更慢的数据路径；这条路径不在本文讨论范围内。已认证用户大致分为三类：

- **Viewer：** 可以查看某个数据源能访问的全部数据
- **Editor：** 可以创建、编辑、删除所有人可见的面板、仪表盘与数据源
- **Admin：** 可以更改整个实例的运行方式

更多细节可参阅我们的[数据源权限文档](https://grafana.com/docs/grafana/latest/administration/data-source-management/?pg=data-source-security-in-grafana-best-practices-and-what-to-avoid&plcmt=in-text#data-source-permissions)。

随着越来越多用户采用 Grafana，我们有时会看到对「Viewer」含义的困惑。简单说：一个已认证的 Viewer 可以做到该数据源被配置允许的一切。面板与仪表盘只是访问数据的便捷入口，它们并不取代数据源的管控与权限。例如，如果某个数据源配置的 SQL 用户被允许执行 `SELECT *`、`DELETE` 与 `DROP`，那么整个数据源、进而所有已认证的 Viewer、Editor 与 Admin 都能执行 `SELECT *`、`DELETE` 与 `DROP`。

这是面向已认证用户有意设计并有文档说明的行为，也是「大帐篷」与 Grafana 高性能的基础。

下面的小节中我们会看更多示例与当前的最佳实践。

下图示意权限是如何被「数据源凭据」这一层统一定义的：

```
   ┌──────────────┐
   │  Grafana     │
   │  用户身份    │
   └──────┬───────┘
          │ Viewer / Editor / Admin
          ▼
   ┌────────────────────────────────┐
   │  数据源 (Data source)          │
   │  查询由该数据源的凭据代为执行  │
   └──────────────┬─────────────────┘
                  │ 使用配置的 SQL 用户
                  ▼
   ┌────────────────────────────────────────────┐
   │  底层数据存储                              │
   │  该用户的授权范围 = 所有能发起的操作上限   │
   │  例：有 DROP 权限 → 任意 Viewer 都能 DROP  │
   └────────────────────────────────────────────┘
```

也就是说，Grafana 的用户角色控制「能不能用这个数据源」，而数据源凭据控制「通过它能做多大事」——后者才是真正的权限边界。

## 细看 Grafana 中的凭据与权限

借助浏览器的开发者工具，任何正在看仪表盘的人都能轻易看到发往数据源的原始查询，并构造自己的查询。如果你在 Grafana 中配置数据源，你就有责任确保该数据源所用的凭据只拥有访问你希望浏览者看到的那部分数据的权限。

[默认情况下](https://grafana.com/docs/grafana/latest/administration/data-source-management/?pg=data-source-security-in-grafana-best-practices-and-what-to-avoid&plcmt=in-text)，Grafana 实例中可用的数据源可以被任何能访问该实例的用户查询。要限制数据源访问：

- **Grafana Enterprise** 与 **Grafana Cloud** 客户可以使用[数据源权限](https://grafana.com/docs/grafana/latest/administration/data-source-management/?pg=data-source-security-in-grafana-best-practices-and-what-to-avoid&plcmt=in-text#data-source-permissions)与[基于角色的访问控制（RBAC）](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/?pg=data-source-security-in-grafana-best-practices-and-what-to-avoid&plcmt=in-text#role-based-access-control-rbac)。（Grafana Loki 数据源还可以使用[基于 team label 的访问控制](https://grafana.com/docs/grafana/latest/administration/data-source-management/teamlbac/?pg=data-source-security-in-grafana-best-practices-and-what-to-avoid&plcmt=in-text#team-lbac)。）
- **Grafana Enterprise** 与 **OSS** 用户可以使用[团队管理](https://grafana.com/docs/grafana/latest/administration/team-management/?pg=data-source-security-in-grafana-best-practices-and-what-to-avoid&plcmt=in-text)。

不过请记住，这些特性无法限制某个拥有该数据源 `query` 权限的用户实际能执行什么查询。

### 在数据存储一侧限制凭据的能力

对于查询语言允许修改数据的数据源（例如 SQL），你需要格外小心。为帮助用户避免出错，我们在所有 SQL 数据源的配置页面上都给出了明确警告。

如果你把一个配置不当的数据源与其他被削弱的安全设置（例如允许匿名访问）串联起来，后果可能是灾难性的：任何能访问你 Grafana 实例的人都能执行 `DROP TABLE users` 之类的操作。作为最佳实践，用于数据源的 SQL 凭据绝不应该开启 `INSERT`、`UPDATE` 或 `DROP` 权限。

我们鼓励所有 Grafana 管理员定期复查数据源所配置的凭据，确保它们仍然合适。自建（on-prem）Grafana 的管理员还应查阅[安全文档](https://grafana.com/docs/grafana/latest/setup-grafana/configure-security/?pg=data-source-security-in-grafana-best-practices-and-what-to-avoid&plcmt=in-text)与 Grafana ini 配置文件，确保其配置满足安全要求。

### 使用公开仪表盘限制允许的查询

有一个相关特性：[公开仪表盘（Public dashboards）](https://grafana.com/docs/grafana/latest/dashboards/dashboard-public/?pg=data-source-security-in-grafana-best-practices-and-what-to-avoid&plcmt=in-text)。如果你愿意公开分享仪表盘，查询执行将被限制在仪表盘中确切的那几条查询上。这些查询存储在服务端，用户无法修改它们。

### 在 Grafana Explore 中限制查询探索

Grafana 提供了一个集中编写自定义查询、了解数据存储的场所，称为 Explore。按设计，只要是数据源凭据允许的查询，也都被允许发送。请查阅[文档](https://grafana.com/docs/grafana/latest/explore/?pg=data-source-security-in-grafana-best-practices-and-what-to-avoid&plcmt=in-text)了解如何限制对 Explore 的访问。如果你确定快速迭代查询不属于任何工作流，也可以在 Grafana 的配置文件中彻底禁用 Explore。

## 进一步的问题

对本文主题有任何疑问的 Grafana Labs 客户，请提交支持工单。

社区用户可以在 [Grafana Community Forum](https://community.grafana.com/?pg=data-source-security-in-grafana-best-practices-and-what-to-avoid&plcmt=in-text) 中提问。

## 上报安全问题

如果你认为自己发现了安全漏洞，请前往我们的[上报安全问题页面](https://grafana.com/legal/report-a-security-issue/?pg=blog&plcmt=body-txt)了解如何提交安全报告。

Grafana Labs 会回复你，说明处理该报告接下来的步骤。在对你的报告做出初步答复之后，安全团队会持续让你了解修复进展与完整公告的情况，并可能索取额外信息或指导。

*重要：我们请求你在漏洞被修复并公告之前不要公开披露它，除非你收到了 Grafana Labs 安全团队的回复表示可以这样做。*

## 安全公告

我们在博客上维护一个[安全分类](https://grafana.com/tags/security/?pg=data-source-security-in-grafana-best-practices-and-what-to-avoid&plcmt=in-text)，其中始终会发布任何包含安全修复的补丁的摘要、修复措施与缓解细节。你也可以订阅我们的 [RSS feed](https://grafana.com/tags/security/index.xml?pg=data-source-security-in-grafana-best-practices-and-what-to-avoid&plcmt=in-text)。

> 💡 **译注**：所谓「Grafana 存在 SQL 注入」的误报，根源在于把「用户能改查询」误认为「注入漏洞」。SQL 注入指的是应用层拼接用户输入导致绕过预期语义；而 Grafana 的定位是一个查询前端，Viewer 本来就被告知可以发送数据源凭据允许范围内的任意查询。真正的防线在于给数据源配一个最小权限的数据库账号——这也是为什么 Grafana 把「凭据能力」而非「UI 隐藏」当作安全边界。

---

## 总结

**关键结论**

- 其中始终会发布任何包含安全修复的补丁的摘要、修复措施与缓解细节
- 随着越来越多用户采用 Grafana，我们有时会看到对「Viewer」含义的困惑
- 简单说：一个已认证的 Viewer 可以做到该数据源被配置允许的一切

**行文脉络**

- Grafana 数据源如何工作
- 细看 Grafana 中的凭据与权限
- 进一步的问题
- 上报安全问题
- 安全公告

*（本段由正文结构与核心要点自动整理。）*
