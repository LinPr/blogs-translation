# Canary tokens：了解 Grafana Labs 安全体系里那些无名英雄

> 原文标题：Canary tokens: Learn all about the unsung heroes of security at Grafana Labs
> 原文链接：https://grafana.com/blog/canary-tokens-learn-all-about-the-unsung-heroes-of-security-at-grafana-labs/
> 发布日期：2025-08-25

---


## 核心要点

- 即时渠道：Slack（配 webhook）或 Grafana Cloud IRM 移动 app，用于 7×24 呼叫
- 2. 自动化平台：像 Thinkst 或 TraceBit 这类方案提供开箱即用的 token 创建、监控与通知，覆盖主流云厂商与应用
- 1. 创建（Create）：生成一个唯一 token，比如一个 AWS API key、一个 PDF 链接，或一个在被访问时就会「回连」的 DNS 子域
- 先快速回顾一下这起安全事件：4 月 26 日，一个存在漏洞的 GitHub Action workflow 让未授权用户获得了一批数量有限的 token 的访问权限
- 1. 自建（DIY）方案：自己生成 token（API key、假文件、自定义 URL），并搭建或接入你现有的监控系统来捕获任何 token 使用行为

## 导读

我们此前已经详细写过一次与某个 GitHub action 相关的近期安全事件，但还有一件事我们没公开讲过：我们是怎么发现攻击者留下的踪迹的——靠的是 canary tokens。（全文分 5 个小节展开。）

---

先快速回顾一下这起[安全事件](https://grafana.com/blog/2025/05/15/grafana-security-update-post-incident-review-for-github-workflow-vulnerability-and-whats-next/?pg=canary-tokens-learn-all-about-the-unsung-heroes-of-security-at-grafana-labs&plcmt=in-text)：4 月 26 日，一个存在漏洞的 GitHub Action workflow 让未授权用户获得了一批数量有限的 token 的访问权限。

我们对这起事件的[调查](https://grafana.com/blog/2025/05/15/grafana-security-update-post-incident-review-for-github-workflow-vulnerability-and-whats-next/?pg=canary-tokens-learn-all-about-the-unsung-heroes-of-security-at-grafana-labs&plcmt=in-text)已于 5 月 12 日结束，我们确认没有代码被修改、没有对生产系统的未授权访问、没有客户数据泄露、也没有个人信息被访问。

在事件最初被触发之后（但在我方调查结束之前），攻击者删除了他们的 fork、PR 与 workflow 运行记录，试图掩盖踪迹。这导致五个公开仓库中的 secret 被未授权访问，不过这也同样没有影响生产系统或客户数据。我们禁用了受影响的工作流、轮换了所有已泄露的凭证，并用 TruffleHog、[Zizmor](https://grafana.com/blog/2025/06/26/how-to-detect-vulnerable-github-actions-at-scale-with-zizmor/?pg=canary-tokens-learn-all-about-the-unsung-heroes-of-security-at-grafana-labs&plcmt=in-text) 和 Gato-X 审计了我们的仓库。我们还在 Grafana Loki 以及其他数据源中做了完整的访问日志复核。你可以在这里读到[最初的公告](https://grafana.com/blog/2025/04/27/grafana-security-update-no-customer-impact-from-github-workflow-vulnerability/?pg=canary-tokens-learn-all-about-the-unsung-heroes-of-security-at-grafana-labs&plcmt=in-text)，以及[事后复盘（PIR）](https://grafana.com/blog/2025/05/15/grafana-security-update-post-incident-review-for-github-workflow-vulnerability-and-whats-next/?pg=canary-tokens-learn-all-about-the-unsung-heroes-of-security-at-grafana-labs&plcmt=in-text)。

如果没有 canary tokens 和我们保持警觉的团队，发现这次攻击会花更长时间。本文中，我们会解释 canary tokens 是什么、它们如何帮到了我们，也会告诉你怎么用它们在被侵入演变成严重安全事件之前就检测到入侵。

## canary tokens 是什么？我们如何在 Grafana Labs 使用它们？

canary tokens 是数字绊线或诱饵，它们侵入者眼里看起来很有价值，但实际上没有任何正当用途。如果有人找到了并使用了你部署的 token，你就会立刻收到告警。

它们的名字来自煤矿里的金丝雀（对有毒气体的早期预警）。这些 token 比 honeypot（蜜罐）轻量得多。它们可以有多种简单形态，比如 API key、文件、URL 或 DNS 记录，因此可以快速、轻松地部署到你的整个环境中。

在我们这里，canary tokens 不只是一次实验，它们就是告诉我们「攻击者已经进来了」的**首要信号**：一个 AWS API key 被攻击者验证了；我们实时收到告警；各团队迅速集结；入侵在几分钟内被控制。

以下是这次检测带来的可操作经验，也说明了为什么部署位置与部署方式比 token 本身更重要：

- **速度制胜**：canary tokens 把数小时的分诊压缩成数分钟的遏制。
- **位置决定一切**：选对 token 类型，并把它们放在攻击者真正会查看的地方。
- **精准定位**：用组织级 token 做广泛的失陷检测，用仓库级 token 找出具体入口。
- **元数据是黄金**：完整的 reminder 文本、token 名称与位置，对高效分诊至关重要。
- **集成是关键**：canary tokens 只有配上清晰的命名、自动化的告警与整合好的响应流程才能发挥威力。
- **迭代扩展**：先在高风险区域小范围部署，然后通过打磨响应策略，再扩大 canary tokens 的使用范围。

### 我们如何搭建 canary token 基础设施

部署 canary tokens 有两种选择：

1. **自建（DIY）方案**：自己生成 token（API key、假文件、自定义 URL），并搭建或接入你现有的监控系统来捕获任何 token 使用行为。这让你对 token 的行为与告警处理拥有完全控制权，适合自定义平台。
2. **自动化平台**：像 [Thinkst](https://canary.tools/) 或 [TraceBit](https://tracebit.com/) 这类方案提供开箱即用的 token 创建、监控与通知，覆盖主流云厂商与应用。但对于任何定制 token 或边缘场景，你仍需要自己处理监控，以确保覆盖完整。

DIY 方案对一个相对较小的环境可能够用，但我们需要能自动扩展、无需人工介入的东西。所以，在试过 Thinkst 的[开源版](https://github.com/thinkst/canarytokens)与[免费版](https://canarytokens.org/nest/)之后，我们换到了他们的[云版本](https://canary.tools/)，以获取开源版缺失的功能，比如不可检测的 token、健壮的 API、审计轨迹日志，以及完整的认证/授权系统。

为了充分利用这套设置，我们把 Thinkst 平台的通知接到了 Grafana Cloud IRM 的 [webhook](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/configure/integrations/webhooks/incoming-webhooks/oncall-webhooks/?pg=canary-tokens-learn-all-about-the-unsung-heroes-of-security-at-grafana-labs&plcmt=in-text)上，如下图所示：

![一个网页截图，显示 Global Webhooks Feed 区域，包含管理 flocks 与已安装 webhook 的选项](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1159x439%2F562ee4a70e%2Fwebhook-feed.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

随后这个 webhook 由 Grafana Cloud IRM 集成来监听：

![Canary Tokens 配置页截图，显示用于安全告警的 HTTP Endpoint、labels、schema、templates 与 routes 选项](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1693x1009%2Fae9bb0e4c2%2Fcanary-tokens-integration.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

这套设置让我们能把 canary tokens 的通知路由到 Slack（如上图 Routes 区域所示），并自动化升级链路（如下图所示）。如果你想做类似的事，关于 Grafana Cloud IRM 集成的更多细节在[这里](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/configure/integrations/?pg=canary-tokens-learn-all-about-the-unsung-heroes-of-security-at-grafana-labs&plcmt=in-text)。

![一个排班界面，显示五个步骤，包含 start、wait、import 动作，用于通知 "Security Oncall" 和 "Security Managers"](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1999x424%2F6cb322bee6%2Fsecurity-oncall.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=768&q=75)

### canary token 的生命周期

我们用一个简单的四步生命周期，把 canary tokens 运营化，让它们变成真正可执行的检测与响应能力：

1. **创建（Create）**：生成一个唯一 token，比如一个 AWS API key、一个 PDF 链接，或一个在被访问时就会「回连」的 DNS 子域。
2. **放置（Place）**：把 token 嵌进攻击者会查看的位置，比如代码仓库、配置目录、vault、云控制台、数据库或共享盘。
3. **监控（Monitor）**：由后台服务守候任何 token 使用行为，并发出带元数据（时间戳、IP、主机名）的告警。注意：如果你不用平台，就必须自建监控。
4. **响应（Respond）**：调查告警、隔离受影响资产，在真实数据被触碰之前完成处置。保留被触发的 token 用于取证，并立即替换它。

## canary tokens 联手 TruffleHog，成功拦截！

我们在组织级与仓库级的 secret 里都埋了 AWS API key canary tokens（还埋了其他几种）。当攻击者把 secret 偷走并运行 [TruffleHog](https://github.com/trufflesecurity/trufflehog) 去验证它们时，TruffleHog 对我们的 token 发起的 `sts:GetCallerIdentity` [调用](https://docs.aws.amazon.com/STS/latest/APIReference/API_GetCallerIdentity.html)触发了 canary——这一点和免费 canary token 不同：那些免费 token 会被 TruffleHog [在不调用 AWS API 的情况下](https://trufflesecurity.com/blog/canaries)直接识别出来。

因为 Thinkst 在监视那些 AWS 账户，我们立刻收到了 Slack 告警。由于我们的 token 放置策略，这一条通知就揭示了确切的入口点。检测与响应（Detection & Response）团队接到通知后立刻拉起事件。研发与安全各部门迅速行动，控制并处置了这起事件——再次强调，结果是没有任何代码被修改、没有对生产系统的未授权访问、没有客户数据泄露、也没有个人信息被访问。

### 我们的 canary token 放置策略

考虑到 GitHub 是我们主要的事实来源，其核心地位决定了用 canary tokens 保护它至关重要。具体而言，我们把 AWS API key canary tokens 战略性地部署在 GitHub Secrets 里：在**组织级**放置（用于标记任何仓库的失陷），同时也在**每个仓库**放置（用于在仓库层面精确定位入侵点）。其他平台各有各的形态。举例来说，[Google Docs](https://help.canary.tools/hc/en-gb/articles/360021010497-How-do-I-create-a-Google-Docs-Sheets-Token) token 放在共享的 Google Drive 文件里，基于邮件的 token 放在假收件箱里，DNS token 放在未使用的子域里。

关键在于把每一项资产（仓库、CI/CD pipeline、云控制台、vault、Pod、容器等等）都梳理出来，然后在攻击者可能窥探的任何地方撒上多样化的 token 组合。我们已经部署了数万个（说「无限个」也行），所以走路小心点，因为每一次点击背后都可能有一条绊线。

## 你如何在自己的安全体系中运用 canary tokens

现在我们已经讲完了我们怎么部署 canary tokens，接下来想分享一些你可以如何运用它们的建议。为了本文的目的，我们的建议会聚焦在我们内部使用的同一批工具上（因为我们相信它们是久经验证的技术），但大多数通用指导对其他类似工具同样适用。

### 通过团队讨论来塑造你的放置策略

在决定 canary 的放置与告警策略之前，你应该考虑以下几个关键问题：

#### 哪些 token 类型最能抓住攻击者？

从 Thinkst 的[目录](https://help.canary.tools/hc/en-gb/articles/4701687447325-What-are-Canarytokens)（超过二十多种类型）中挑选，以匹配你的环境与威胁。把云/API key（AWS、Azure、Slack）与文件或链接类 token（PDF、DNS、URL）混合起来，这样就能覆盖代码仓库、文档与网络。用多样性来扩大检测面。

#### 如何让告警不可能被错过？

调整告警阈值与渠道，在紧迫性与噪音之间取得恰当平衡。考虑以下做法：

- **尽早确认告警**：在 Thinkst 平台上及时确认告警，避免后续告警被合并分组，从而漏掉来自不同 IP 的重复 canary token 触发通知。
- **元数据很重要**：为了更快调查，确保每条通知都带 canary token 的元数据（名称、位置、reminder 文本）。如果 reminder 文本配置正确，Thinkst 平台会自动完成这件事。

#### 告警应该落在哪里？

选择你团队真正会看的渠道：

- **即时渠道**：Slack（配 webhook）或 Grafana Cloud IRM 移动 app，用于 7×24 呼叫
- **次级渠道**：安全邮件列表、SIEM 或工单系统（比如 Splunk），用于结构化的incident 跟踪

把每个严重级别映射到正确的渠道，确保没有东西被漏掉。

#### token 应该放在哪里？

把 token 撒在高风险、高价值的位置：

- **CI/CD pipeline**：作为假的环境变量、测试 job 或次级 workflow
- **私有 GitHub/GitLab 仓库**：放在配置文件、注释或分支专属的 `.env` 文件里
- **开发者工作站与构建服务器**：放在 `~/.aws/credentials`、隐藏目录或注册表项里
- **云账户与控制台**：嵌在 IAM policy 或 metadata 文档里
- **共享网络盘与文档**：放在看起来普通的目录或 PDF 里
- **公开 GitHub/GitLab 仓库**：这里要小心！告警疲劳是真实存在的问题。限制在公开仓库里使用 canary tokens，以避免自动化 secret 扫描器带来的误报——它们会因为 Git 分支里出现的意外暴露的敏感信息（也就是那些显而易见的位置）而触发。

#### 如何防止意外触发？

- **教育团队**：解释 canary tokens 的「是什么」与「在哪里」。
- **演示告警**：展示 token 如何工作、通知长什么样。
- **公告上线**：在团队频道里分享推广计划。
- **记录「禁区」**：把常见 token 的名称与位置写进你的 wiki。
- **使用 runbook**：引导响应者完成调查，避免混乱。

关于 canary tokens，你有两种沟通策略：

- **静默**：不做内部通知，这更利于抓住内鬼，但误报更多。
- **公开**：团队知道 token 的存在，误报更少，但存在提醒攻击者的风险。

#### 你想抓住谁？

识别 canary tokens 的目标对手。要理解高水平攻击者会使用独特手法，所以单靠 token 不足以完全阻止访问。

- **外部攻击者**：探测仓库或云资产
- **自动化扫描器**：搜寻暴露的 secret
- **内部威胁**：窥探布满 token 的区域
- **供应链攻击者**：瞄准 CI/CD
- **钓鱼或社会工程**：通过文档或邮件 token

回答完这些问题，你就能让 token 类型、告警与放置位置对齐你组织的风险与工具，从而把每个 token 都变成可靠的绊线。

## 最佳实践、局限与坑

canary tokens 提供了有价值、高置信度的失陷告警，但触发一个 token 意味着攻击者**已经在你的系统内部了**。虽然有效，它们并不是万无一失的方案，也有局限。

- **厂商支持程度不一**：并非每种 token 类型在每个平台上都有。如果你自建定制的 API 或 secret 生成服务，就得自己实现监控。一种做法是把 token ID（绝不是 secret 本身！）写进 [Grafana Loki](https://grafana.com/docs/loki/latest/?pg=canary-tokens-learn-all-about-the-unsung-heroes-of-security-at-grafana-labs&plcmt=in-text)，针对这些 ID 配置 [Grafana Alerting 告警](https://grafana.com/docs/grafana/latest/alerting/?pg=canary-tokens-learn-all-about-the-unsung-heroes-of-security-at-grafana-labs&plcmt=in-text)，再把 incident 送进 [Grafana Cloud IRM](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/?pg=canary-tokens-learn-all-about-the-unsung-heroes-of-security-at-grafana-labs&plcmt=in-text)。
- **监控的可用性**：如果监视 token 的基础设施挂了，或者更糟——被攻陷了，你就完全失去可见性了。所以，请保护好你的基础设施！
- **内部人造成的误报**：在我们正式宣布 token 上线之前，就有几位同事只是到处点点，不小心触发了 token。问清他们为什么访问那些凭证之后，我们很快把这些告警标为良性并继续。
- **被混淆的攻击者来源**：VPN 会隐藏真实 IP，所以位置数据可能有误导性。有些基于浏览器的 token 可以加入指纹识别，但那只对通过 Web 触发的 token 有效。
- **API 速率限制**：即使厂商宣传「无限」API 调用，他们的基础设施通常仍会施加限制。一次性灌入太多 token 创建或更新请求，你会撞上限流，甚至把 API 弄坏。

以下是我们长期积累的关键最佳实践：

1. **使用描述性的 reminder**：利用 Thinkst 的「reminder」文本字段，为每个 token 打上所有者、环境与位置的标签。你也可以在该字段里存 JSON，之后通过 UI 或 API 取回。这些元数据让你能精确定位到底是什么被碰了。
2. **一个位置一个 token**：token 触发后，把它归档用于取证（因为攻击者可能复用它或把它卖掉），然后替换它——最好换成一个能混入环境的新名字（比如用 `AWS_API_CREDS` 而不是 `CANARY_TOKEN_AWS`）。
3. **分组为 flocks**：按环境、团队或平台把 token 组织成 [flocks](https://help.canary.tools/hc/en-gb/articles/360012874638-How-do-I-create-a-new-flock)，以简化批量管理。
4. **把告警集成进事件响应**：把通知路由到你的消息系统、SIEM 和/或工单系统，确保没有任何东西被漏掉。
5. **混合 token 类型**：不要只依赖 AWS API key。部署文件、URL/DNS、邮件与命令类 token，以覆盖攻击者的每一种手法。
6. **自动化放置**：使用 Thinkst 的[脚本或 IaC 示例](https://github.com/thinkst/canary-utils)（Terraform、Ansible、Puppet 与 AWS CloudFormation）来保证一致性。我们还与 Thinkst 的支持团队紧密合作，掌握了他们的 UI、API 与工具链，并学到了一些最佳实践。
7. **测试你的 token 并记录动作**：部署后在安全的环境里触发几个 token，验证告警投递与下游自动化是否正常。这也会强化你的事件响应计划。这个练习让你可以模拟真实场景、打磨响应流程。把这些模拟事件以及采取的相应步骤记录下来，形成完整的 runbook。这些 runbook 在未来 canary tokens 真正被触发时，会成为有价值的指南，确保响应更高效有效、混乱更少。
8. **广泛而明智地沟通**：让团队（甚至更广的社区）知道 canary tokens 的存在。这种透明能减少意外触发，也能建立安全意识。

理解了这些局限并遵循这些实践，你就能让 canary token 的部署保持精简、可靠，并在真实攻击发生的那一刻就准备好抓住它。

## 结论

canary tokens 对我们来说是战斗力的倍增器，它把我们基础设施的每一个角落都变成了潜在的绊线，并给了我们宝贵的几分钟，在入侵升级之前把它挡住。

用正确的 token 类型为你的环境布下种子，把告警接入自动化，并且永远不要低估「在对手触碰你的真实资产之前就知道他已经在里面了」这个优势。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是开始使用 metrics、logs、traces、dashboard 等的最简单方式。我们有一个慷慨的永久免费套餐，以及适配各种用例的方案。**[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图示意一次 canary token 命中后，从「布点」到「控制」的完整链路：

```
 ① 布点（平时，静默）                              ② 攻击者进入
 ┌──────────────────────────────┐                ┌──────────────────────┐
 │ GitHub org 级 Secrets         │                │ 拉取仓库 / 导出 secret │
 │   └ AWS_API_KEY (canary)     │                │ 运行 TruffleHog 验证 │
 │ GitHub repo 级 Secrets        │                └──────────┬───────────┘
 │   └ AWS_API_KEY (canary)     │                           │
 │ CI/CD 假环境变量              │                   sts:GetCallerIdentity
 │ ~/.aws/credentials           │                           │
 │ DNS 子域 / PDF / 假收件箱      │                           ▼
 └──────────────────────────────┘                ┌──────────────────────┐
                                                 │  AWS 侧检测到该 key   │
                                                 │  被「使用」→ 回连     │
                                                 └──────────┬───────────┘
                                                            │
 ③ 告警（秒级）                                               ▼
 ┌───────────────────────────────────────────────────────────────────┐
 │ Thinkst 平台 ──webhook──▶ Grafana Cloud IRM ──▶ Slack + 值班升级链  │
 │ 携带元数据：token 名 / 位置 / 时间戳 / IP / 主机名                  │
 └───────────────────────────────┬───────────────────────────────────┘
                                 ▼
 ④ 响应
 ┌───────────────────────────────────────────────────────────────────┐
 │ 判断入口 → 隔离资产 → 轮换全部暴露凭证 → 归档已触发 token 供取证    │
 │ （结果是：没有代码被改、没有生产被访问、没有客户数据泄露）           │
 └───────────────────────────────────────────────────────────────────┘
```

关键在时间差：真实凭证被盗往往要几周才发现，而 canary 一旦被**使用**就在几秒内告警。

> 💡 **译注**：**"canary token" 这个名字容易和两个同样带 canary 的概念混淆，先分清**。一是 **canary deployment（金丝雀发布）**——把新版本先放给 1% 用户观察，是**渐进发布策略**。二是 **honeypot（蜜罐）**——一个完整的假系统，诱导攻击者投入时间去攻击它，通常较重、要额外维护一台机器。canary token 是**最轻量的一档**：它就是一段字符串或一个 URL，埋在你**真实的**配置里，没有独立系统，成本几乎为零。**这个区别有实际后果**：蜜罐靠"吸引"起作用，所以需要足够逼真；canary token 靠"不该有人碰"起作用，所以它只需要看起来像正常的凭证。正因为轻，你才能布几千上万个——文中"数万个"不是夸张，是这套机制的经济学。

> 💡 **译注**：**"TruffleHog 的 `sts:GetCallerIdentity` 触发 canary，而免费 canary token 会被 TruffleHog 直接识别出来"——这句话是全文技术上最精妙的一处，值得展开**。逻辑是这样：TruffleHog 是攻击者常用的"验证 secret 是否还有效"的工具。如果你用的是**免费/公开的** canary token，TruffleHog 的作者已经把它们的特征写进了检测规则里——因为 canary token 的格式是公开的，它一看就知道"这是个诱饵"，于是跳过、不发请求，你的绊线永远不会响。所以要骗过它，必须用**看起来完全像真凭证、但格式不带公开特征**的 token（这就是文中说的"不可检测的 token"，属于商业版功能）。然后攻击者拿它去调 AWS——`sts:GetCallerIdentity` 是最便宜的验证调用，几乎每个扫描器都会先调它——这一调，AWS 侧就知道这个 key 被用了。**这说明 canary token 的有效性本质上是一场"格式不被识别"的军备竞赛**，而不是一次性的部署。

> 💡 **译注**：**"组织级 + 仓库级双层放置"这个设计，是安全检测里"广度 vs 精度"权衡的教科书式解法**。只放组织级：任何仓库被偷你都会响，但你不知道是哪一个，调查要从几十上百个仓库里捞。只放仓库级：你知道是哪个仓库，但如果攻击者碰的是你没放 token 的那个仓库，你完全不会响。**两层一起放，就同时拿到了两个性质**：组织级 token 是"总闸"，保证**不漏报**（覆盖面）；仓库级 token 是"定位器"，保证**能快速锁定**（响应速度）。文中"那一条通知就揭示了确切入口点"之所以能做到，正是因为仓库级 token 存在。**这个模式可以推广**：任何时候你在设计检测机制，都该问一句"我的广度和精度分别由什么保证"。

> 💡 **译注**：**局限清单里"把 token ID 写进 Loki，但**绝不是 secret**"这句话，藏着一个值得单独强调的实操点**。为什么只能记 ID？因为**日志系统本身就是攻击者的目标之一**。如果你为了监控 canary 的使用情况，把 token 的完整值打到日志里，那你就等于**把诱饵变成了真凭证**——攻击者只要拿到日志访问权（而这通常比拿到 secret 管理权限容易得多），就能直接抄走所有 token。用 Loki 存 ID、用 Grafana Alerting 针对 ID 告警、把事件送进 IRM——这条链路完全不需要知道 secret 的值。**这也顺带说明了一个更普遍的原则**：任何"为了可观测性而记录敏感数据"的设计，都要先问"这条日志的访问权限，比这份数据原本的访问权限更严吗？"如果答案是否，那就别记。

> 💡 **译注**：**"静默 vs 公开"这个沟通策略的取舍，是本文最诚实的部分，因为它承认了没有正确答案**。公开的好处是减少误报（同事知道哪些目录是"禁区"，不会乱点）、建立安全意识；坏处是**内部攻击者也知道了**，他会绕开那些位置。静默的好处是能抓住内鬼；坏处是误报高——文中就承认，在公司正式宣布之前，好几位同事"只是到处点点"就触发了 token。**实践中大多数公司选的是"对内公开、对外静默"**：员工知道，外部不知道。但这仍留了一个缺口——离职员工、承包商、被钓鱼的账号都知道。所以更稳的做法是**分层**：通用位置（`~/.aws/credentials`、共享盘）公开告知；少数"高价值定向"位置保持静默，只有 Detection & Response 团队知道。文中"记录禁区"与"使用 runbook"两条实践，正是在为这种分层打基础。

---

## 总结

**关键结论**

- 即时渠道：Slack（配 webhook）或 Grafana Cloud IRM 移动 app，用于 7×24 呼叫
- 2. 自动化平台：像 Thinkst 或 TraceBit 这类方案提供开箱即用的 token 创建、监控与通知，覆盖主流云厂商与应用
- 1. 创建（Create）：生成一个唯一 token，比如一个 AWS API key、一个 PDF 链接，或一个在被访问时就会「回连」的 DNS 子域

**行文脉络**

- canary tokens 是什么？我们如何在 Grafana Labs 使用它们？
- canary tokens 联手 TruffleHog，成功拦截！
- 你如何在自己的安全体系中运用 canary tokens
- 最佳实践、局限与坑
- 结论

*（本段由正文结构与核心要点自动整理。）*
