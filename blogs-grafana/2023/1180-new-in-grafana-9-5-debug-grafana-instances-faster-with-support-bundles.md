# Grafana 9.5 新特性：用 support bundle 更快排查 Grafana 实例问题

> 原文标题：New in Grafana 9.5: Debug Grafana instances faster with support bundles
> 原文链接：https://grafana.com/blog/new-in-grafana-9-5-debug-grafana-instances-faster-with-support-bundles/
> 发布日期：2023-05-05

---


## 核心要点

- OAuth2：每个受支持的 OAuth2 提供方的元数据与连接健康检查
- 随着 Grafana 9.5 的到来，我们很高兴推出 Grafana support bundle——一个帮助你更快、更轻松地排查 Grafana 实例问题的工具
- 数据库与迁移：Grafana 实例所用数据库的类型与版本，以及迁移日志
- LDAP：LDAP 认证提供方配置与连接健康检查
- SAML：SAML 认证提供方元数据与连接健康检查

## 导读

随着 [Grafana 9.5 的到来](https://grafana.com/blog/2023/04/26/grafana-9.5-release/?pg=new-in-grafana-9-5-debug-grafana-instances-faster-with-support-bundles&plcmt=in-text)，我们很高兴推出 Grafana support bundle——一个帮助你更快、更轻松地排查 Grafana 实例问题的工具。Support bundle 提供了一种简单方式来收集并分享关于 Grafana 实例的信息，该功能在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 的所有档位，以及 [Grafana OSS](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 与 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 中均可使用。（全文分 4 个小节展开。）

---

## 什么是 support bundle？

Support bundle 是一组文件的集合，每个文件包含关于 Grafana 实例的某些信息。它们可以通过 Grafana 的用户界面创建和下载。随后你可以自行检查这个 support bundle、分享给同事，或发送给 Grafana 贡献者或 Grafana Labs 支持团队。

Support bundle 可以包含关于 Grafana 实例的各种信息，目前覆盖以下方面：

- **基础信息**：Grafana 实例的版本与资源占用
- **数据库与迁移**：Grafana 实例所用数据库的类型与版本，以及迁移日志
- **LDAP**：LDAP 认证提供方配置与连接健康检查
- **OAuth2**：每个受支持的 OAuth2 提供方的元数据与连接健康检查
- **插件**：为该 Grafana 实例安装的插件信息
- **SAML**：SAML 认证提供方元数据与连接健康检查
- **设置**：[Grafana 实例配置](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/?pg=new-in-grafana-9-5-debug-grafana-instances-faster-with-support-bundles&plcmt=in-text#configure-grafana)
- **使用统计**：各项 Grafana 功能的使用情况报告
- **用户**：用户列表与用户元数据

Grafana 实例的基础信息总会被加入 support bundle，除此之外，由 support bundle 的创建者决定要包含哪些信息。

> 💡 **译注**：support bundle 本质是「一键收集诊断材料」的打包机制，类似 Kubernetes 的 `kubectl cluster-info dump` 或各发行版自带的 `sosreport`。它的价值在于把散落在配置文件、数据库、API 端点、日志中的排查线索统一采集，避免支持工程师反复来回索要信息。

Support bundle 还可以加密。如果你想允许用户创建 support bundle，但不想让他们看到与该实例相关的其他 support bundle 的内容，这个功能就很有用。由于 support bundle 可能包含 Grafana 实例的敏感信息，我们建议你加密 support bundle，只把解密方式分享给少数可信方。所有 Grafana Cloud 实例的 support bundle 默认加密，可由 Grafana 团队解密。

更多关于 support bundle 及如何加密的内容，见我们的 [support bundle 文档](https://grafana.com/docs/grafana/latest/troubleshooting/support-bundles?pg=new-in-grafana-9-5-debug-grafana-instances-faster-with-support-bundles&plcmt=in-text)。

## 什么时候该用 support bundle

当你的 Grafana 实例遇到问题时，你很可能需要获取一些信息来帮助调试与诊断。从各种来源（配置文件、数据库与 API 端点，仅举几例）收集信息既费时又容易出错。

Support bundle 简化并加速了信息收集，让你可以专注于解决手头的问题。如果你需要协助，它也能帮助你更轻松地把信息传递给 Grafana 支持团队与工程师。

## 如何在 Grafana 中使用 support bundle

你可以在 [Grafana 配置文件](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/?pg=new-in-grafana-9-5-debug-grafana-instances-faster-with-support-bundles&plcmt=in-text#configure-grafana)中配置 support bundle。它允许你禁用 support bundle、设置用于加密的公钥，以及指定哪个角色有权使用 support bundle。

```ini
[support_bundles]
# Enable support bundle creation (default: true)
enabled = true
# Only server admins can generate and view support bundles. When set to false, organization admins can generate and view support bundles (default: true)
server_admin_only = true
# If set, bundles will be encrypted with the provided public keys separated by whitespace
public_keys = ""
```

配置好 support bundle 之后，你可以在 Grafana 的 **Help** 区找到它。它位于左下角（如果你使用新版导航布局，则在右上角）。

进入 support bundle 页面后，点击 **New support bundle** 即可创建一个。选择你想包含的信息，然后点击 **Create**。

创建完成后，你可以下载并自行检查，或分享给他人。

下图示意 support bundle 的生成与流转：

```
   Grafana 实例                      用户 / 支持流程
  ┌──────────────────────────┐      ┌──────────────────────────┐
  │ 读取配置 (grafana.ini)   │      │ Help → Support bundles   │
  │ 读取 DB 类型/迁移日志    │      │   ↓ New support bundle   │
  │ 探测 LDAP/OAuth2/SAML    │─────▶│ 勾选要收集的信息         │
  │ 枚举已安装插件           │      │   ↓ Create               │
  │ 汇总使用统计与用户列表   │      │ 下载 .tar.gz（可加密）   │
  └──────────────────────────┘      │   ↓                      │
                                    │ 自查 / 分享 / 提交工单    │
                                    └──────────────────────────┘
```

基础信息（版本与资源占用）始终包含，其余由创建者按需勾选。

## Grafana 中 support bundle 的下一步

我们计划持续扩展 support bundle，把其他信息也纳入进来，比如 [Grafana 服务端日志](https://grafana.com/docs/grafana/latest/troubleshooting/?pg=new-in-grafana-9-5-debug-grafana-instances-faster-with-support-bundles&plcmt=in-text)。我们也很想知道你希望通过 support bundle 收集哪些类型的信息。欢迎在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=new-in-grafana-9-5-debug-grafana-instances-faster-with-support-bundles&plcmt=in-text) 提出建议或反馈，或直接通过 Grafana 的 GitHub [仓库](https://github.com/grafana/grafana)联系我们。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 与仪表盘最便捷的方式。我们提供慷慨的永久免费额度，并为各种使用场景准备了方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- OAuth2：每个受支持的 OAuth2 提供方的元数据与连接健康检查
- 随着 Grafana 9.5 的到来，我们很高兴推出 Grafana support bundle——一个帮助你更快、更轻松地排查 Grafana 实例问题的工具
- 数据库与迁移：Grafana 实例所用数据库的类型与版本，以及迁移日志

**行文脉络**

- 什么是 support bundle？
- 什么时候该用 support bundle
- 如何在 Grafana 中使用 support bundle
- Grafana 中 support bundle 的下一步

*（本段由正文结构与核心要点自动整理。）*
