# Grafana Enterprise：更顺畅的认证、更多插件与更好的权限结构

> 原文标题：Streamlined Authentication, More Plugins, and Better Permission Structures with Grafana Enterprise
> 原文链接：https://grafana.com/blog/streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise/
> 发布日期：2019-09-06

---

## 核心要点

- Grafana 6.3 周期里，Enterprise 在三条线上做了实质增强：商业数据源插件、SAML 认证、以及「团队同步 + 数据源权限」这两块权限能力。
- 高级数据源目前覆盖 Splunk、AppDynamics、DataDog、Dynatrace、New Relic、Amazon Timestream 和 Oracle Database 七种。
- 开源版已有 LDAP、OAuth、Auth Proxy，企业版补的是 SAML，以及 LDAP 的**主动同步**：目录里删人，Grafana 在下次同步时就禁用并登出该用户。
- 团队同步把 LDAP 组、GitHub OAuth 组、Auth Proxy 身份直接映射成 Grafana 的 team，省掉手工加人。
- 数据源权限让「谁能查哪个数据源」成为独立一层授权，而不是靠拆实例来隔离敏感数据。
- 6.4 的方向是补齐 GitLab OAuth 下的团队同步，以及从仪表盘生成并发送 PDF 报告。

## 导读

这篇是 Grafana Enterprise 认证与权限能力的功能盘点，回答的是「开源版已经能做认证了，企业版到底多做了什么」。答案是两件具体的事：多一种认证协议（SAML）、多一层持续同步（LDAP active sync），以及把「团队」和「数据源」这两个原本不在权限体系里的对象接进授权模型。要点在于，这些能力解决的不是「能不能登录」，而是「几百上千人时，谁能看什么、离职后多久彻底失去访问权」。读完你能画出从身份源到数据源授权的完整链路，也能判断自己的部署是否需要这几块。

---

随着 [Grafana 6.3](https://grafana.com/blog/2019/08/06/grafana-v6.3-released/?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text) 的发布，[Grafana Enterprise](https://grafana.com/products/enterprise?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text) 在插件、外部认证系统和权限上做了大规模重构与改进。下面来看看其中一些最新的企业版功能。

## 高级数据源

我们努力让你把 [Grafana](https://grafana.com/grafana?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text) 当作单一窗格使用，在一个[仪表盘](https://grafana.com/blog/2019/05/16/worth-a-look-public-grafana-dashboards/?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)里可视化来自许多不同系统的数据——因为我们知道大多数人都不止用一个系统来追踪基础设施里发生的事情。

在 [Enterprise](https://grafana.com/products/enterprise?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text) 里我们更进一步，加上了对 Oracle 数据库以及 Datadog 这类 SaaS 服务商的支持。

当前提供的数据源包括：

- [Splunk](https://grafana.com/grafana/plugins/grafana-splunk-datasource?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)
- [AppDynamics](https://grafana.com/grafana/plugins/dlopes7-appdynamics-datasource?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)
- [DataDog](https://grafana.com/grafana/plugins/grafana-datadog-datasource?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)
- [Dynatrace](https://grafana.com/grafana/plugins/grafana-dynatrace-datasource?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)
- [New Relic](https://grafana.com/grafana/plugins/grafana-newrelic-datasource_?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)
- [Amazon Timestream](https://grafana.com/grafana/plugins/grafana-timestream-datasource?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)
- [Oracle Database](https://grafana.com/grafana/plugins/grafana-oracle-datasource?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)

## 认证

开源版 Grafana 支持 [LDAP](https://grafana.com/docs/auth/ldap/?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)、[OAuth](https://grafana.com/docs/auth/generic-oauth/?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text) 和 [Auth Proxy](https://grafana.com/docs/auth/auth-proxy/?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text) 作为替代认证方案，这已经解决了大多数用户的认证需求。但在大型企业里工作过的人都知道，魔鬼藏在细节里。

为此，Grafana Enterprise 增加了 [SAML](https://grafana.com/docs/auth/saml/?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text) 支持，作为另一种认证用户的方式。

LDAP 集成通过加入主动同步（active synchronization）得到改进：Grafana 可以持续更新那些通过 LDAP 登录的用户角色、权限和信息。这与开源版提供的能力只有细微差别，但对控制力的提升非常大。例如，从 LDAP 中被移除的用户，会在同步发生的第一时间被禁用并登出 Grafana。

## 权限

不少开源版 Grafana 安装只有几个用户，而一家企业可能有上千个。在这种情况下，「谁能访问什么」的控制就变得更重要——不只是为了挡住不该看的人，更细的权限管控也有助于让界面保持清爽。

开源版 Grafana 有一套相当完整的[权限系统](https://grafana.com/docs/permissions/overview/?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)，覆盖仪表盘、文件夹和团队，允许用户自行组织结构化的访问。团队可以用来对用户分组：给指定数量的人某个文件夹下所有仪表盘的编辑权，而其他人只有查看权或完全被挡住。

为了进一步完善权限，Grafana Enterprise 增加了两个功能。

### 1. 团队同步（Team Sync）

借助[团队同步](https://grafana.com/docs/auth/team-sync/?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)，可以把 LDAP 中的组映射到 Grafana 中的团队，用户在登录或被同步时就会自动加入对应的 Grafana 团队。这让上文描述的权限结构容易搭建得多。

> 💡 **译注**：团队同步的意义在于把「谁属于哪个组」的**唯一事实来源**留在目录服务里。没有它，权限结构本身没问题，但每来一个新人都得在 Grafana 里手工加一次团队——人数一多，实际结果就是大家被随手塞进一个大组，精心设计的权限分层形同虚设。Team Sync 让 Grafana 的 team 变成目录组的投影，而不是又一份需要同步维护的名单。

团队同步支持：

- [LDAP](https://grafana.com/docs/auth/ldap/?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)
- [GitHub OAuth](https://grafana.com/docs/auth/github/?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)
- [Auth Proxy](https://grafana.com/docs/auth/auth-proxy/?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)

关于团队同步的更多内容见[这里](https://grafana.com/docs/auth/team-sync/?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)。

### 2. 数据源权限（Datasource Permissions）

拼图的最后一块是数据源权限，它让「哪些用户可以访问哪些数据源」变成可配置的。

关于数据源权限的更多内容见[这里](https://grafana.com/docs/permissions/datasource_permissions/?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)。

## 下一步

我们致力于持续建设 Grafana Enterprise，改进已有功能并增加新功能。

一个目标是让 Grafana Enterprise 6.4 在使用 GitLab OAuth 时也能支持团队同步，同时让你可以从仪表盘创建并发出 PDF 报告。

关于 Grafana Enterprise 的更多内容见[这里](https://grafana.com/products/enterprise?pg=streamlined-authentication-more-plugins-and-better-permission-structures-with-grafana-enterprise&plcmt=in-text)。

## 总结

- 企业版的认证增量是「一种协议 + 一种模式」：SAML 补协议覆盖，LDAP 主动同步把「登录时映射一次」变成「持续对齐」。
- 主动同步真正的价值不在功能列表上，而在安全承诺上：离职用户在下次同步时即被禁用并登出，这个时间窗是可控的。
- 团队同步把组成员关系的事实来源留在目录服务，避免 Grafana 里出现第二份需要人手维护的名单。
- 数据源权限补的是授权模型的最后一环——没有它，隔离敏感数据只能靠部署多个 Grafana 实例，运维成本远高于加一层权限。
- 这套能力的适用边界是「人数」和「身份源是否统一」：几十人、单一认证方式的部署用开源版完全够；上百人、多身份源、有合规要求时才需要它们。
