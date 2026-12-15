# 宣布 ClickHouse Cloud Audit add-on for Splunk

> 原文标题：Announcing ClickHouse Cloud Audit add-on for Splunk
> 原文链接：https://clickhouse.com/blog/announcing-clickhouse-cloud-audit-add-on-for-splunk
> 发布日期：2025-01-21
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse Cloud Audit add-on for Splunk 已发布，可在 [Splunkbase](https://splunkbase.splunk.com/app/7709)（app 7709）下载。
- 它通过 [ClickHouse Cloud API](https://clickhouse.com/docs/en/cloud/manage/api/api-overview) 安全地拉取组织级的 audit log，并直接写入 Splunk 供检索分析。
- 目前**仅支持 Splunk Enterprise**；Splunk Cloud 的可用性仍在审批中。
- 配置只需三步：安装 add-on、在控制台取 Organization ID 并生成带 admin 权限的 API Key、在 Splunk 的 Data Inputs 里填这两项。
- 完整配置步骤在 [ClickHouse 文档的 audit-splunk 页面](https://clickhouse.com/docs/en/integrations/audit-splunk)。

## 导读

这篇短文宣布 ClickHouse Cloud 的审计日志多了一条出口：Splunk add-on。逻辑很直接——ClickHouse Cloud 自己的 audit log 记的是组织里谁在什么时候做了什么，而很多企业已经把安全事件与合规证据集中在 Splunk 里，与其再养一套查询界面，不如把日志推过去。文章给了三步安装配置流程和两个前置条件（仅 Splunk Enterprise、需要 admin 权限的 API Key），读完就能判断这套 add-on 能不能接进你现有的合规链路。

---

为了持续扩大 ClickHouse 生态、让它能轻松接入任何环境，我们很高兴宣布 **ClickHouse Cloud Audit add-on for Splunk** 正式发布！

这项新的集成让你可以轻松把 ClickHouse Cloud 的 audit log 直接存进 [Splunk](https://www.splunk.com/)——这个数据分析与监控平台——并在其中进行分析。

它使用 [ClickHouse Cloud API](https://clickhouse.com/docs/en/cloud/manage/api/api-overview)，安全地从你的 ClickHouse Cloud 组织拉取 audit log。该 add-on 可在 [Splunkbase](https://splunkbase.splunk.com/app/7709) 上下载。

![ClickHouse Cloud Audit add-on for Splunk](https://clickhouse.com/uploads/splunk_clickhouse_add_on_1_f053ea4218.png)

## 安装与配置

在你的 Splunk 部署上安装这个 add-on 很直接，只需要几步。目前**只支持 Splunk Enterprise** 部署，Splunk Cloud 的可用性仍在等待审批。

1.  下载并安装：

-  从 [Splunkbase](https://splunkbase.splunk.com/app/7709) 下载 ClickHouse Cloud Audit Add-on for Splunk。
-  在 Splunk Enterprise 中进入 Apps > Manage，点击 Install app from file，上传下载好的文件。

2.  收集 ClickHouse Cloud 信息：

-  登录 ClickHouse Cloud 控制台。
-  进入 Organization > Organization Details，复制你的 Organization ID。
-  在 API Keys 下生成一个带 admin 权限的 API Key，并安全保存。

3.  在 Splunk 中配置数据输入：

-  在 Splunk 中进入 Settings > Data Inputs。
-  选择 ClickHouse Cloud Audit Logs，点击 New。
-  填入你的 Organization ID 和 Admin API Key 完成配置。

详细版的操作说明见 [ClickHouse 文档站点](https://clickhouse.com/docs/en/integrations/audit-splunk)。

> 💡 **译注**：为什么这里必须用「带 admin 权限」的 API Key，而不能用普通只读 key？因为这个 add-on 走的是 ClickHouse Cloud 的组织级管理 API，audit log 是横跨整个组织（包括成员变更、权限调整、服务开关）的记录，本身就不属于任何一个数据库用户的可见范围。这也意味着这把 key 的保管要求比数据面的凭据更高：它泄露了，攻击者不仅能看到审计记录，还可能改动组织配置。实践上应当把它单独放在 Splunk 的 credential store 或密钥管理里，而不是写进明文配置。

## 在 Splunk 中审计 ClickHouse Cloud

配置完成后，组织的 audit log 就会开始流入 Splunk，可以通过 Splunk 的搜索与分析工具来探索。

![Audit logs in Splunk](https://clickhouse.com/uploads/splunk_clickhouse_add_on_2_2f18f68739.png)

如果你需要把 audit log 集中到自己的 Splunk 部署里，现在就可以开始用 ClickHouse Cloud Audit Logs for Splunk add-on。

---

## 总结

- **这条链路打通的是合规侧**：ClickHouse Cloud 的 audit log 通过 Cloud API 定时拉取，落到 Splunk 之后可以复用已有的告警、报表与留存策略，不用再单独维护一套审计查询界面。
- **前置条件有两个**：Splunk Enterprise（Splunk Cloud 尚在审批中），以及一把 admin 权限的 API Key。
- **三步即可接上**：装 add-on → 取 Organization ID 与 API Key → 在 Data Inputs 里填这两项。
- **API Key 的保管是风险点**：它握的是组织级管理权限，泄露的后果不止「被看到审计日志」，应当交给密钥管理系统而不是明文配置。
- **审计日志的价值在集中而非单点**：ClickHouse 自己也能查 audit log，但只有和 AD、VPN、云平台日志放在同一个检索面里，跨系统的时间线才拼得起来。
