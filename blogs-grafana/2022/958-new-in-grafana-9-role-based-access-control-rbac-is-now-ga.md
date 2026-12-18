# Grafana 9 新特性：基于角色的访问控制（RBAC）正式 GA

> 原文标题：New in Grafana 9: Role-based access control (RBAC) is now GA
> 原文链接：https://grafana.com/blog/new-in-grafana-9-role-based-access-control-rbac-is-now-ga/
> 发布日期：2022-06-28

---

## 核心要点

- RBAC（此前叫 fine-grained access control，FGAC）在 Grafana 8.0 以 beta 形式引入，随 **Grafana 9.0**（2022 年 6 月）正式 GA，并对**所有实例默认开启**。
- Grafana OSS 用户从旧访问模型迁到 RBAC 是无感的：viewer/editor/admin、dashboard 与 folder 权限、service accounts、teams 照旧可用。
- Grafana Enterprise 与 Grafana Cloud Advanced 额外获得**自定义角色**能力：把 action 与 scope 自由组合，例如 `teams:create` 只作用于 `users:id:10`、`users:id:11` 这些 scope。
- 新增覆盖范围包括 dashboard、folder、user、team、data source，并配套提供了 reader/writer 角色；角色可直接分配给用户、团队和 service account。
- Grafana 9.0 有几处**破坏性变更**：内置角色改称 basic roles 且不再支持权限继承；Terraform 的 `builtin_role_assignment` 资源将被移除；provisioning 用了新 schema；部分 RBAC action 被重命名。
- action 重命名意味着**降级有风险**：从 9.0 回退到更低版本时，部分 RBAC 权限无法被正确解析。

## 导读

如果你的 Grafana 同时服务很多团队，你大概早就想要「只让某个团队管告警、不给 API key 全量管理员权限」这种细粒度控制。这篇是 Grafana 9.0 里 RBAC 转 GA 的发布说明：讲清了迁移对 OSS 用户为什么是无感的、Enterprise/Cloud Advanced 拿到了哪些额外能力（自定义角色、provisioning、API、角色选择器），以及升级时必须提前处理的那几条破坏性变更。要动手升 9.0 的团队，重点看「破坏性变更」那一节。

---

基于角色的访问控制（RBAC），以前叫细粒度访问控制（fine-grained access control，FGAC），是 Grafana 新的授权系统。它一年前在 [Grafana 8.0 发布](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=blog&plcmt=body-txt)时作为 beta 功能引入，现在我们很高兴地宣布它晋升为正式可用（GA）。随着 [Grafana 9.0](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=blog&plcmt=body-txt) 在 [GrafanaCONline 2022](https://grafana.com/go/grafanaconline/2022/grafana-9-deep-dive/?pg=blog&plcmt=body-txt) 期间发布，RBAC 对所有实例默认启用。（上手 Grafana 9 最省事的方式？今天就去注册一个[免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。）

## 为什么需要 RBAC？

如果你把 Grafana 作为面向大量团队和用户的监控服务来运行，你大概希望过对 Grafana 的访问设置有更多控制权。比如，你可能想允许所有 Organization Editor 创建 report，或者允许某个特定团队的所有成员管理告警。又或者，当你只需要 API key 访问一部分管理员功能时，给它授予 Organization Admin 权限会让你觉得不安。

我们听取了你们的反馈，这一年里一直在努力，为你提供一个更灵活、更安全的访问控制系统，让你能安心：对的人和对的应用可以做它们需要做的一切，而不会多做什么。

## Grafana RBAC 如何让用户受益

如果你用的是 [Grafana 开源版](https://github.com/grafana/grafana)，从旧的访问控制迁移到 RBAC 是无缝的，你不会在访问设置上察觉任何差异。你仍然可以给用户和 [service account](https://grafana.com/docs/grafana/latest/administration/service-accounts/about-service-accounts/?pg=blog&plcmt=body-txt) 分配 viewer、editor、admin 角色，自定义 dashboard 与 folder 权限，继续使用 teams。

作为 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=body-txt) 或 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 用户，你同样会体验到向 RBAC 的无缝迁移，所有遗留权限都会自动迁移过来。

此外，Grafana Enterprise 和 Grafana Cloud Advanced 用户还能使用额外的 RBAC 功能，让你针对 RBAC 当前覆盖的每一项 Grafana 资源，完全自定义每个用户的访问级别。你可以把 [RBAC 角色](https://grafana.com/docs/grafana/next/administration/roles-and-permissions/access-control/assign-rbac-roles/?pg=new-in-grafana-9-role-based-access-control-rbac-is-now-ga&plcmt=in-text#assign-rbac-roles?pg=blog&plcmt=body-txt)（例如 Dashboard Writer、Team Creator 或 Data Source Reader）分配给用户、团队和 service account。你也可以通过在 action 与 scope 之间自由组合来[创建自定义角色](https://grafana.com/docs/grafana/next/administration/roles-and-permissions/access-control/manage-rbac-roles/?pg=new-in-grafana-9-role-based-access-control-rbac-is-now-ga&plcmt=in-text#create-custom-roles)。例如，一个包含 *teams:create* 权限、以及作用于 *users:id:10*、*users:id:11*… 这些 scope 的 *org.users:read* 权限的自定义角色，就能把一组用户归到 team 里。

为了进一步管理 RBAC 设置，Grafana Enterprise 和 Grafana Cloud Advanced 用户还可以通过 [Grafana provisioning](https://grafana.com/docs/grafana/next/administration/roles-and-permissions/access-control/rbac-provisioning/?pg=new-in-grafana-9-role-based-access-control-rbac-is-now-ga&plcmt=in-text#grafana-rbac-provisioning)（见下面示例）或 Terraform 来配置角色与角色分配；使用 Grafana UI 里的 RBAC 角色选择器；以及使用 [RBAC API](https://grafana.com/docs/grafana/next/developers/http_api/access_control/?pg=new-in-grafana-9-role-based-access-control-rbac-is-now-ga&plcmt=in-text#rbac-api)。

想了解更多怎样充分利用 RBAC，可以看看我们关于[规划 RBAC 推广策略](https://grafana.com/docs/grafana/next/administration/roles-and-permissions/access-control/plan-rbac-rollout-strategy/?pg=blog&plcmt=body-txt)的指南。

## Grafana 9.0 中 RBAC 的改进

- **扩展的资源覆盖** —— Grafana 的主要资源现在都已被 RBAC 覆盖，包括 dashboard、folder、user、team 和 data source。我们为这些资源提供了顺手的 reader 和 writer 角色，你也可以定义自己的自定义角色。文档里有完整的 [RBAC 覆盖资源](https://grafana.com/docs/grafana/next/administration/roles-and-permissions/access-control/?pg=new-in-grafana-9-role-based-access-control-rbac-is-now-ga&plcmt=in-text#fixed-roles)和 [RBAC 角色定义](https://grafana.com/docs/grafana/next/administration/roles-and-permissions/access-control/rbac-fixed-basic-role-definitions/?pg=blog&plcmt=body-txt)列表。
- **按用户、团队、service account 分配角色** —— 你现在可以把角色直接分配给用户、团队和 service account。这让你完全掌控每个用户被授权做什么，同时为「给一组用户或给 Terraform 这类集成应用管理权限」提供了简单途径。
- **RBAC 的审计日志** —— 现在任何对 RBAC 端点的调用都会记入审计日志，于是你有了权限变更及其执行者的记录。
- **经过充分测试** —— RBAC 这一年来已在 Grafana 的大规模安装中以生产环境方式使用，以确保这次过渡尽可能安全、顺滑。
- **角色选择器** —— 你现在可以直接在 Grafana UI 里查看和管理用户、团队和 service account 的角色分配，如下图所示。跟着我们的指南学习[如何用角色选择器分配角色](https://grafana.com/docs/grafana/next/administration/roles-and-permissions/access-control/assign-rbac-roles/?pg=new-in-grafana-9-role-based-access-control-rbac-is-now-ga&plcmt=in-text#assign-fixed-roles-in-the-ui-using-the-role-picker)。

## 破坏性变更

[Grafana 9.0](https://grafana.com/grafana/download?pg=new-in-grafana-9-role-based-access-control-rbac-is-now-ga&plcmt=in-text) 版本对 RBAC 带来了若干破坏性变更：

- 内置角色（built-in roles）现在叫基础角色（basic roles），而且它们现在由权限构成，而不是由角色构成。
- Terraform 的 [builtin\_role\_assignment](https://registry.terraform.io/providers/grafana/grafana/latest/docs/resources/builtin_role_assignment) 资源将被移除。
- 基础角色不再支持权限继承。以前当 Viewer 基础角色的权限被修改时，会传播到 Editor 和 Admin 基础角色。现在不再如此。例如，如果你想给 Viewer 和 Editor 授予某个 dashboard 的编辑权限，需要给这两个基础角色都分配该权限，而不是只给 viewer 角色。
- Grafana provisioning 有了新的 schema，详情请参考 [Grafana 文档](https://grafana.com/docs/grafana/next/administration/roles-and-permissions/access-control/rbac-provisioning/?pg=blog&plcmt=body-txt)。
- 若干 RBAC action 被重命名，以提升 action 名称的一致性。我们为所有使用旧 action 名称的数据库条目提供了迁移，但 provisioning 文件和脚本需要用户自己更新。这一变更也意味着，如果 Grafana 从 9.0 降级到更低版本，部分 RBAC 权限将无法被正确解析。

## RBAC 在 Grafana 中的下一步

我们有一份充满 RBAC 改进的激动人心的路线图。下面是即将到来的内容预览：

- **应用插件的 RBAC** —— 我们的下一步是让 [Grafana OnCall](https://grafana.com/products/oncall/?pg=blog&plcmt=body-txt) 和 [Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt) 这类 Grafana Cloud 插件的访问控制也能由 RBAC 管理。
- **简化用户、团队和 service account 的创建流程** —— 当前的资源创建流程是多步的：你得先创建资源，再给它分配角色。我们想通过在创建用户时就展示角色选择器，让这个工作流更顺滑。
- **简化 scoping** —— 我们想让「把权限限定到一组实体（例如 data source、service account、report）」变得更容易。这会涉及到思考如何对实体分组——类似 folder 目前为 dashboard、team 为用户提供的分组方式——然后扩展我们对 scope 的实现。
- **RBAC 角色同步** —— 我们希望让 Grafana Enterprise 和 Grafana Cloud Advanced 用户能把外部认证提供方里的角色映射到 RBAC 角色，类似当前针对 Grafana Viewer、Editor 和 Admin 角色的[角色映射](https://grafana.com/docs/grafana/next/setup-grafana/configure-security/configure-authentication/generic-oauth/?pg=new-in-grafana-9-role-based-access-control-rbac-is-now-ga&plcmt=in-text#role-mapping)。

你可以在我们的 [Grafana 文档](https://grafana.com/docs/grafana/next/administration/roles-and-permissions/access-control/?pg=blog&plcmt=body-txt)里了解更多 Grafana 9 中的 RBAC 内容。希望你喜欢探索 RBAC 并觉得它有用！如果对 RBAC 有任何问题、反馈或 issue，欢迎通过 [Grafana Labs Community Slack](http://grafana.slack.com) 或 [GitHub](https://github.com/grafana/grafana/blob/main/CONTRIBUTING.md#report-bugs) 联系我们。

> 💡 **译注**：RBAC 里最容易搞混的是「action + scope」这两层。action 是「能做什么」（`dashboards:create`、`teams:read`），scope 是「对哪些对象生效」（`dashboards:uid:abc123`、`users:id:10`）。固定角色（fixed roles）本质上是预先打包好的 action/scope 组合，自定义角色只是让你自己拼这个集合。理解这一点，才能看懂为什么 Grafana 9.0 要取消 basic roles 的权限继承——继承会让「Viewer 的改动悄悄放大到 Admin」这种隐式行为发生，与细粒度模型的基本假设直接冲突。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 Grafana 9 最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **GA 的含义是「默认开启」**：9.0 起 RBAC 对所有实例生效，迁移会自动完成，但升级前仍要清点自定义 provisioning 文件与 Terraform 配置。
- **OSS 与付费版的能力边界很清晰**：OSS 拿到的是迁移后的等价体验，自定义角色、provisioning、RBAC API 这些才是 Enterprise 与 Cloud Advanced 的增量。
- **权限继承取消是最容易踩的坑**：以前改 Viewer 会传播到 Editor/Admin，现在必须显式给每个基础角色分配，升级后「突然没权限」多源于此。
- **降级不安全**：action 重命名后，从 9.0 退回旧版本会出现权限解析失败；跨版本回滚要预留回滚前导出的权限清单。
- **一个可落地的顺序**：先确认基础角色映射，再把关键权限收敛为自定义角色，最后把角色分配纳入 provisioning/Git 管理。
