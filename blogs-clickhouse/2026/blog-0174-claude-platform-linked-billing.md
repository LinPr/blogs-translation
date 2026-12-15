# 把 Claude Platform 组织接进 ClickHouse Cloud：用关联计费

> 原文标题：Bring your Claude Platform organization to ClickHouse Cloud with linked billing
> 原文链接：https://clickhouse.com/blog/claude-platform-linked-billing
> 发布日期：2026-11-19
> 原文作者：Ryadh Dahimene, Alice Dalby and Andrew Wilkins

---

## 核心要点

- 关联计费（linked billing）让你把 Claude Platform 组织连到 ClickHouse Cloud，**全程不需要交出 API key**；Anthropic 把 ClickHouse Agents 与 AI Functions 里的 Claude API 用量直接记到你的 Claude 组织账单上，沿用你已有的合同条款。
- ClickHouse Agents 自 6 月公测起就跑在 Claude 上，且对所有 ClickHouse Cloud 客户预配置好；AI Functions 目前是 ClickHouse Cloud 的私有预览，让你在 SQL 里直接调用模型。
- 请求直连 Anthropic，但**运行在 ClickHouse 的 Claude Platform 组织下**——数据保留、速率限制、已启用功能都按 ClickHouse 的组织设置走；你组织的 ZDR、IP allowlist、加密密钥**不会**带过来。
- 绑定时可设月度消费上限，之后随时在 Claude Console 里改，组织级的总额度同样生效。
- 开通需要 ClickHouse Cloud 的 Admin 角色，加上 Claude 组织的 Owner、Admin 或 Billing 角色；关联期间 ClickHouse Cloud 只提供 Claude 模型。

## 导读

这是一篇产品功能公告：ClickHouse Cloud 支持把 Claude Platform 组织用「关联计费」的方式接进来，效果是 Claude 用量走你自己的 Anthropic 合同，而不是让 ClickHouse 转售或让你贴一个 API key 到平台上。它回答了两个具体问题——怎么接、接上之后哪些设置归谁管——并明确指出了一个容易误判的边界：请求跑在 ClickHouse 的组织下，所以你自己的 ZDR、IP allowlist、加密密钥并不生效。读完你会知道开通需要什么角色、六步操作流程，以及为什么很多企业客户宁可按组织统一结算而不是按 API key 计费。

---

## 关联计费：把 Claude 用量记到你自己的账上

关联计费让你把 Claude Platform 组织连接到 ClickHouse Cloud，**不需要共享任何 API key**。Anthropic 会把 ClickHouse Agents 与 AI Functions 中的 Claude API 用量直接计入你的 Claude 组织，并沿用你现有的条款。

[ClickHouse Agents](https://clickhouse.com/docs/products/cloud/features/ai-ml/agents) 自 6 月公测以来就一直跑在 Claude 上，并且为每个 ClickHouse Cloud 客户预配置好。[AI Functions](https://clickhouse.com/docs/reference/functions/regular-functions/ai-functions) 目前处于 ClickHouse Cloud 的私有预览阶段，它让你直接在 SQL 里调用模型。已经有 Claude 组织的客户一直在问：这部分用量能不能直接记到我们自己的组织上？有了关联计费，答案是可以。

## 不用管理 API key {#no_api_key_to_manage}

把自带模型供应商接到某个平台上，通常意味着贴一个 API key，然后限定它的权限范围、定期轮换、再追踪它被存到了哪里。关联计费省掉了这一步：管理员批准关联之后，ClickHouse Agents 和 AI Functions 里的 Claude API 用量就记到你的 Claude 组织账上。你随时可以在 Claude Console 的 **Linked platforms** 里查看或解除关联，也可以在 ClickHouse Cloud 的 Organization settings 里解除。

> 💡 **译注**：为什么「不用 API key」值得单独成节？因为 API key 这东西一旦落到第三方平台，风险不是「它会不会泄露」，而是「它泄露之后你能不能立刻知道、能不能只吊销这一处」。贴过 key 的团队都经历过同一件事：审计时要回答「这个 key 是谁的、什么时候贴的、现在还有谁在用」，而多数平台答不上来。关联计费把凭证问题换成了 OAuth 式的组织级授权——授权对象是组织、不是密钥，撤销也只需要在一次点击里完成，所以它本质上是一次**凭证生命周期的收敛**，而不只是省了几步操作。
>
> 但要注意下面「What ships」里那条边界：省掉 key 并不等于你的安全策略也跟着生效。请求跑在 ClickHouse 的组织下，你自己的 ZDR、IP allowlist 和加密密钥不会继承过来。需要这些约束的团队，仍应把关联计费当作「计费通道」而不是「合规通道」。

## 这次发布了什么 {#what_ships}

* Anthropic 把 ClickHouse Agents 和 AI Functions 中的 Claude API 用量直接计入你的 Claude 组织，沿用你现有的条款。
* 请求直连 Anthropic，并运行在 ClickHouse 在 Claude Platform 上的组织下。此时适用的是 ClickHouse 的组织设置，包括数据保留、速率限制和已启用的功能。你所属 Claude 组织的设置——例如零数据保留（ZDR）、IP allowlist、加密密钥——**不会**随之生效。
* 你可以在绑定时设置月度消费上限，之后随时在 Claude Console 里修改。你组织范围的总额度同样生效。
* Claude Console 会显示本月经由 ClickHouse Cloud 产生的消费，以及完整的关联历史。

ClickHouse 正在构建面向 AI 的开放平台。模型、agent 和 MCP 客户端由你来选，而它们运行在你的数据本来所在的地方。关联计费把这份灵活性延伸到了「怎么付钱」上。如果你的组织已经有 Claude 组织，可以直接把它关联到 ClickHouse Cloud，不必再开第二个账号、也不必管理新的 API key。

## 谁能用 {#who_can_use_it}

请联系你的 ClickHouse 客户团队开通关联计费。你需要在 ClickHouse Cloud 里具备 Admin 角色，并在 Claude 组织里具备 Owner、Admin 或 Billing 角色。关联计费启用期间，ClickHouse Cloud 只提供 Claude 模型。完整要求见[关联计费文档](https://clickhouse.com/docs/products/cloud/features/ai-ml/linked-billing-claude-platform)。

## 如何关联 {#how_to_link}

1. 在 ClickHouse Cloud 中打开 Organization settings，在 Claude organization 区域点击 **Link your Claude organization**。
2. 选择要关联的 Claude 组织。
3. 阅读计费方式说明，点击 **Continue**。
4. 设置月度消费上限，或者不设上限直接点击 **Continue**。
5. 点击 **Link and authorize**。
6. 回到 ClickHouse Cloud，该区域会显示 **Linked**。

要解除关联，在 Organization settings 里点击 Unlink。

## 相关资源 {#resources}

* [关联计费文档](https://clickhouse.com/docs/products/cloud/features/ai-ml/linked-billing-claude-platform)
* [ClickHouse Agents 文档](https://clickhouse.com/docs/agents)
* [AI Functions 文档](https://clickhouse.com/docs/reference/functions/regular-functions/ai-functions) 与 [私有预览申请](https://clickhouse.com/cloud/ai-functions-and-inference-services-waitlist)

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-3091-get-started-today-sign-up&utm_blogctaid=3091)

---

## 总结

- **关联计费解决的是结算归属，不是安全继承**：Claude 用量记到你的 Anthropic 合同上，但请求仍在 ClickHouse 的组织下执行，你自己的 ZDR、IP allowlist、加密密钥都不生效。要合规隔离的团队不能只看这一条。
- **凭证形态变了**：从「贴一个可长期复用的 API key」变成「一次组织级授权 + 随时可撤销的关联」，审计面从密钥追踪收敛成一条关联记录。
- **成本可控**：绑定时可设月度上限，之后在 Claude Console 调整，组织级总额度同时生效——两层限制叠加，不必担心某个实验把账单顶穿。
- **开通有门槛**：ClickHouse Cloud 需 Admin，Claude 组织需 Owner / Admin / Billing，且需客户团队启用；关联期间 ClickHouse Cloud 只提供 Claude 模型，这是选型时要提前确认的限制。
- **AI Functions 仍是私有预览**：如果你想在 SQL 里直接调模型，得走 [waitlist](https://clickhouse.com/cloud/ai-functions-and-inference-services-waitlist)，别按已 GA 来规划上线时间。
