# 用全新的 ClickHouse Cloud API 实现部署自动化

> 原文标题：Using the New ClickHouse Cloud API to Automate Deployments
> 原文链接：https://clickhouse.com/blog/using-the-new-clickhouse-cloud-api-to-automate-deployments
> 发布日期：2023-05-30
> 原文作者：Krithika Balagurunathan

---

## 核心要点

- ClickHouse Cloud 正式提供 **REST API**，可以在既有 CI/CD 流水线里用程序管理服务：创建、启停、扩缩容、配置、密钥与 IP 白名单。
- 覆盖面包括四类操作：服务生命周期（launch/start/stop）、高级扩缩容策略（最小/最大规格与 idle 行为）、用户与 API Key 及 IP Access List 管理、备份状态监控与组织信息（含邀请）。
- 限流为**每 10 秒 10 个请求**；密钥只有**后 4 位**入库保存，密钥与 secret 均由加密安全随机数生成、加盐强哈希存储，端点前置 WAF。
- 支持把 Swagger 规范直接导入 Postman 快速起步；也可以用 Ansible、Chef、Puppet 这类工具托管配置。
- 官方后续路线包括：用量与账单、按 unit/service 的成本拆分、存储/内存/查询指标，以及 **Terraform Provider**、数据库对象级 API、HMAC 认证。
- 新用户有 **30 天、300 美元**的试用额度。

## 导读

这是一篇产品发布公告：ClickHouse Cloud 此前只能通过控制台点点点，现在有了公开的 REST API，于是「开一套服务、扩一次容、加一个 IP 白名单」这些动作可以写进 IaC 或 CI/CD。文章很简短，重点在三件事——能做什么（生命周期、扩缩容、访问控制、备份与组织信息）、怎么起步（生成 API Key、导入 Swagger 到 Postman）、以及安全上做了什么（只存密钥后 4 位、加盐哈希、WAF）。最后列出了接下来几个月的路线图，其中 Terraform Provider 是最值得关注的一项。

---

我们非常高兴地宣布 ClickHouse Cloud 支持 API，让你可以用程序管理自己的服务。

现代 DevOps 框架都围绕 API 构建，用 API 来自动化并简化部署。随着新推出的 ClickHouse Cloud API 支持，你可以在现有的 CI/CD 流水线里轻松管理 ClickHouse Cloud 服务，并以编程方式执行服务开通、配置、扩缩容等操作。

ClickHouse Cloud API 的常见使用场景包括：

* **自动化开通与回收** —— ClickHouse Cloud API 可以将多种任务自动化，包括以编程方式开通、配置和管理服务。这种自动化免去了手工流程，节省时间与精力，降低人为错误风险，并保证各环境之间的一致性。
* **定时扩缩容** —— ClickHouse Cloud API 允许你覆盖自动扩缩容的控制，无论是有计划的还是临时性的。通过调整资源分配，你可以同时保证性能最优与成本可控。
* **灵活的配置管理** —— 你可以借助 Ansible、Chef、Puppet 这类工具快速实现部署自动化。

ClickHouse Cloud API 支持的能力包括：

* 对 ClickHouse 服务执行生命周期操作，例如启动（launch）、开始（start）和停止（stop）服务。
* 配置高级扩缩容策略，包括最小与最大规格以及空闲（idling）行为。
* 管理用户访问、API key 和 IP Access List。
* 监控备份的操作状态。
* 列出并更新组织详情，包括邀请。

## 开始使用 ClickHouse Cloud API

创建一个账号或登录 [ClickHouse Cloud](https://clickhouse.cloud/signUp?utm_source=clickhouse&utm_medium=website&utm_campaign=blog-api)。新用户可获得 30 天试用、价值 300 美元的使用额度。进入 API Keys 标签页，按提示生成密钥并设置策略。更多信息见我们的[文档](https://clickhouse.com/docs/en/cloud/manage/openapi)。

![01-create-api-key.png](https://clickhouse.com/uploads/01_create_api_key_4f3856f476.png)

我们采取了多种措施来保护你的 API key、secret 和连接。数据库中只保存密钥的**最后 4 个字符**，开通后也只展示这 4 位，方便你在活动日志里辨认它们。密钥与 secret 都使用加密安全的随机字符生成器生成，并以加盐的强哈希算法存储。API 端点前置了 Web 应用防火墙（WAF）以防止滥用。

支持的操作详见 REST [API 规范](https://clickhouse.com/docs/en/cloud/manage/api/swagger)：

![02-api-spec.png](https://clickhouse.com/uploads/02_api_spec_d1c6931697.png)

如果你是 Postman 用户，直接导入这份规范即可完成配置。API 操作被限制为**每 10 秒 10 个请求**。

![03-postman.png](https://clickhouse.com/uploads/03_postman_372e070398.png)

> 💡 **译注**：每 10 秒 10 个请求的额度看起来很低，但这恰恰说明它面向的是「编排」而非「数据面」——你不会用它传数据或跑查询，只会在服务创建、扩缩容、密钥轮换这类低频动作里调用。反过来说，如果你在脚本里循环创建几百个服务来做压测，就必然撞上 429；正确做法是把批量操作串行化并留出退避，或者干脆用后续将推出的 Terraform Provider 让工具自行处理并发与重试。

## 下一步是什么？

我们很期待继续打磨 ClickHouse Cloud API，让它成为开发者的强大工具。在接下来的数周和数月内，我们正在推进：

* 在规范中增加更多方法，包括：
    * 查看用量与账单信息，包括按 unit 和 service 拆分成本。
    * 查看指标，例如存储、内存分配和查询统计。
* 开发 **Terraform provider**，让开发者可以自动化 ClickHouse Cloud 服务的创建与管理，从而进一步完善工具链。
* 为数据库操作引入 API 支持，例如管理数据库、表和用户。
* 支持更高级的认证方式，包括基于哈希的消息认证码（HMAC）。

## 今天就上手

如果你已经是 ClickHouse Cloud 用户，登录你的服务即可开始使用 API。如果你还不是用户，可以[立即开始 ClickHouse Cloud 试用](https://clickhouse.cloud/signUp?utm_source=clickhouse&utm_medium=website&utm_campaign=blog-api)，领取 300 美元免费额度，用你的实时分析场景起步。

---

## 总结

- **定位清楚了再选工具**：这个 API 是控制面（control plane）的编程接口，管的是服务生命周期、扩缩容、访问控制与组织信息，不承载查询与写入；别拿它当数据通道。
- **限流要设计进去**：每 10 秒 10 个请求，批量场景必须串行 + 退避，否则 429 会让流水线在中途失败并留下半创建的服务。
- **安全模型值得借鉴**：明文密钥只在生成时出现一次，服务端只存后 4 位用于识别，secret 用加盐强哈希保存——这意味着密钥丢了只能重建，不能找回。
- **IaC 是真正的收益点**：把服务定义、扩缩容策略、IP Access List 写进代码，各环境才能保持一致；Ansible/Chef/Puppet 已经可用，Terraform Provider 是官方在路上的一步。
- 边界：公告中列出的用量与账单、指标、数据库对象级 API、HMAC 认证在写作时**尚未提供**，属于路线图而非现有能力。
