# 平台工程的可维护性陷阱，以及保持领先的聪明策略

> 原文标题：Platform engineering maintenance pitfalls and smart strategies to stay ahead
> 原文链接：https://www.cncf.io/blog/2026/01/21/platform-engineering-maintenance-pitfalls-and-smart-strategies-to-stay-ahead/
> 发布日期：2026-01-21
> 原文作者：Jehoszafat Zimnowoda、Matthias Erll（Akamai 高级软件工程师）

---

## 核心要点

- Akamai 对 14 个 OSS 项目近三年发布数据的分析结论：平台每年要处理 **2–5 次 major、43–52 次 minor、276–327 个补丁**升级，接近每天一次。
- 维护量最大的部分来自安全补丁，而上游可能随时把旧大版本标为 EOL、只提供通往最新大版本的升级路径，等于强迫你跟；自建镜像缓存 + Chart 单体仓可以把破坏性变更挡在平台之外，换来规划时间。
- Kubernetes 每个 minor 只维护 12 个月，而 Helm chart 依赖的 API 可能已被废弃；用「渲染全部 manifest + 对 OpenAPI schema 静态校验」可以提前发现。
- Helm chart 升级常改动不可变字段（如 Deployment 的 label selector），需要自定义 platform operator 处理；升级前用当前版本与新版本的渲染结果做 diff，或对运行集群做 dry-run。
- 不要把 Helm 依赖里的 SQL 数据库当生产数据库用——没有 operator 就没人懂数据库生命周期；应改用 CloudnativePG 这类 operator。
- 「部署无报错」不等于「行为正确」：必须靠运行中集群上的自动化集成测试与长期 Prometheus 监控（OOMKilled、CPU throttling、磁盘耗尽常在数天到数周后才显现）。

## 导读

平台工程常被描述成「建设」，这篇文章讲的是更长期、更不性感的那一半：维护。作者以 Akamai 内部一个整合了 14 个开源项目、跑在 Kubernetes 之上的平台为样本，统计出每年近 300 个补丁的现实节奏，并逐条拆解六个具体难题——上游变更、供应链、Kubernetes 升级、Helm chart 升级、有状态应用、运行时验证。最有价值的部分不是「要自动化」这种结论，而是每一步该用什么手段挡住什么类别的破坏：静态 schema 校验挡 API 废弃，渲染 diff 挡不可变字段，运行集群上的集成测试挡静默行为漂移。读完你能对照自己的平台，判断哪一环还缺一道关卡。

---

平台工程这门学科的目标，是通过设计、构建和维护内部平台来提升软件工程团队的生产力——这些平台把底层基础设施的复杂性抽象掉，并提供自助服务能力。基于 Kubernetes 的平台往往是多个开源软件（OSS）的复杂集成；因此平台工程不是一个「声明一次就忘掉」的过程。它需要持续的依赖维护，以及应对不可避免的破坏性变更的策略。

本文中，我们将梳理维护一个构建在 Kubernetes 集群之上的平台所涉及的 14 个 OSS 项目的集成。我们探讨以下挑战：

1. 跟上软件上游的变更
2. 控制供应链
3. 跟上 Kubernetes 升级
4. 维护 Helm chart 升级
5. 维护带持久化数据的应用
6. 运行时验证的必要性

## 跟上软件上游的变更

为撰写本文，我们分析了以下 OSS 项目近三年的发布情况：[argo-cd](https://github.com/argoproj/argo-cd)、[knative-serving](https://github.com/knative/serving)、[istio](https://github.com/istio/istio)、[harbor](https://github.com/goharbor/harbor)、[keycloak](http://github.com/keycloak/keycloak)、[cloudnative-pg](https://github.com/cloudnative-pg/cloudnative-pg)、[gitea](https://github.com/go-gitea/gitea)、[ingress-nginx](https://github.com/kubernetes/ingress-nginx)、[grafana](https://github.com/grafana/grafana)、[sealed-secrets](https://github.com/bitnami-labs/sealed-secrets)、[kyverno](https://github.com/kyverno/kyverno)、[prometheus](https://github.com/prometheus/prometheus)、[external-dns](https://github.com/kubernetes-sigs/external-dns) 和 [cert-manager](https://github.com/cert-manager/cert-manager)。

基于我们的经验与分析，你可以预期每年有 **2–5 次大版本升级、43–52 次小版本升级和 276–327 个软件补丁**。这几乎是每天一次更新！

一个显著挑战来自维持稳健安全态势的责任。每天都有若干安全漏洞被发现。它们在上游项目中被修复，而你的平台需要把这些修复作为安全补丁应用进来。这显著推高了前面图表中的补丁数量。这类变更必须被监控，并快速吸收进你的平台。

与此相关，某个项目或其 chart 维护者可能选择停止维护旧版本，只提供通往最新大版本的升级路径——这实际上宣告了某个旧大版本的生命周期结束（EOL）。即使你只打算采纳一次安全升级，实际上也被迫跟上被维护的版本。

大量维护工作可以自动化，尤其是在识别新版本这件事上。Helm chart 发布组织在仓库和 registry 中，而二进制软件发布可以通过 API 在 GitHub 上找到。这使得下载与升级这类必要任务很适合交给脚本来做——脚本按结果开一个 pull request。自动化可以解决短期 EOL 的问题。

> 💡 **译注**：这里的因果关系值得点透——「自动化」被安排来解决 EOL，不是因为省人力，而是因为 EOL 的时间窗太短。上游给的通知期常常只有几周，人工排期根本来不及；只有把「发现新版本 → 开 PR → 跑 CI」压到接近零延迟，才可能在旧版本被踢出维护前完成切换。换句话说，自动化的真正产出不是效率，而是**可选项**：让你在想升的时候升，而不是被迫升。

## 控制供应链

近几年的经验告诉我们，供应链的关键环节——比如容器 registry 或 Helm chart 仓库——可能被 OSS 社区或软件厂商限流，或者遭遇短时间内通知的破坏性变更（如弃用）。在如此短的时间窗内完成适配、并确保各平台实例都切到新版本，往往是不可能的。

维护平台专用的容器镜像缓存，以及一个存 Helm chart 的单体仓库（mono repository），可以让破坏性代码变更对用户透明，并为平台工程师争取到适配时间。同样，这也让平台管理员有时间规划升级。

## 跟上 Kubernetes 升级

虽然每个 Kubernetes minor 版本只维护 12 个月，云平台提供商往往推动更快的采用节奏，并且默认用户会跟上最新版本。新的 Kubernetes 版本可能废弃你 Helm chart 所依赖的 API，于是升级 Helm chart 变成不可避免的事。

一个 Kubernetes 一致性冒烟测试能帮你发现潜在的破坏性变更：把平台将要部署的所有 manifest 渲染出来，对整个输出做针对 Kubernetes OpenAPI schema 的静态测试，其中要包含所有新增的 custom resource definition（CRD）。

## 维护 Helm chart 升级

以*平台即产品*的心态来看，你要为所部署的一切承担完整后果。社区 Helm chart 可以减少你需要定义的 manifest 数量，但不会免除「准确理解到底往 Kubernetes 集群里放了什么」的责任。

实践中，仅靠阅读 Go template 代码，很少足以评估某个新 chart 版本对你平台的影响，所以还需要其他策略。有些 Helm chart 升级会带来对 Kubernetes 不可变属性的修改——例如 Deployment 的 label selector——这让维护和升级进一步复杂化。

通过实现一个能够处理 Kubernetes 不可变属性变更的自定义 platform operator，你可以让升级变得平滑。在破坏性变更影响生产环境之前就先发现它：分析渲染后的 Helm chart manifest，比较当前版本与新版本。diff 也可以针对运行中的集群执行，在应用变更前先做 dry-run。

## 维护带持久化数据的应用

许多 Helm chart 交付时带有依赖项，通过捆绑 SQL 数据库、键值存储等必要组件来简化部署。这些依赖会为其上层应用维护状态，并且经常需要持久卷。

例如，Helm 依赖会声明部署一个 PostgreSQL 数据库服务的 manifest，但并不附带任何了解数据库生命周期管理（升级、迁移、复制）的 operator。这种「batteries-included（开箱即全套）」的做法简化了初始部署，但会成为平台运维的技术债。

要应对这些挑战，你必须审查所引入的依赖 chart，确认它们是否维护对应用至关重要的数据。避免使用作为 Helm chart 依赖提供的 SQL 数据库。改用数据库 operator 来部署数据库服务，例如 CloudnativePG——它既了解 Kubernetes 的存储限制（例如卷挂载），也了解数据库生命周期要求，比如大版本升级时的迁移流程。

下图对比这两种路线的长期成本：

{{< figure src="/images/posts/cncf/1391-platform-engineering-maintenance-pitfalls-and-smart-strategies-to-stay-ahead/02-stateful-choice.svg"
    caption="有状态依赖的两条路线：Helm 依赖自带的数据库省下部署时间但欠下运维债，operator 托管则把升级与复制语义显式化。" >}}

## 运行时验证的必要性

一次部署无报错的 Helm chart 升级，并不必然意味着应用的行为仍然符合预期。无论它只依赖核心 manifest 还是额外的自定义资源，这一点都成立。破坏性代码变更（无论是 chart 里的还是应用本身的）往往不会通过简单的 manifest 校验暴露出来。资源可能看起来健康，却在悄悄偏离先前的配置，甚至连日志都可能无法暴露集成问题。

这使得稳健的质量保证成为必需，尤其是在可能的情况下通过自动化集成测试来实现。自动化测试应当运行在真实的集群上，以确保所有服务都能连通其依赖，并且端点按预期暴露。

长期集群监控同样必不可少。像应用被 OOMKilled、CPU 被限流（throttling）、磁盘空间耗尽这类问题，往往要过几天甚至几周才出现，取决于工作负载模式。尽早发现这些问题高度依赖设计良好的 Prometheus 规则。Kube-Prometheus-Stack 提供了扎实的基础，但补充应用专属的规则和告警条件能带来更多洞察。

把前面六个环节串起来看，一次组件升级要依次通过这些关卡，越往后拦截成本越高：

{{< figure src="/images/posts/cncf/1391-platform-engineering-maintenance-pitfalls-and-smart-strategies-to-stay-ahead/01-upgrade-pipeline.svg"
    caption="升级管线：从上游变更到运行时验证，越靠后的关卡拦截成本越高，因此静态校验与前两关必须自动化。" >}}

## 最后的想法

一旦你承诺交付一个平台，你就要为组件的生命周期负责。开发这些关键应用的开源社区通常能快速响应兼容性与安全问题；然而这些变更仍然需要被集成进你的平台。你需要为运维成本、为升级各个部件、为替换不再维护的组件做好准备。在你的平台里集中协调这些工作，好处是让开发团队不必各自同时重复同样的劳动。高度自动化，以及开发专门的平台管理组件和工具，能够保证长期的可持续维护性。

此外，反馈和向上游贡献是使用开源软件不可或缺的一部分，它既保证处于类似场景的其他用户能从经验中受益，也保证上游项目保持健康。

---

## 总结

- **维护是有节律的，可以度量**：14 个项目的三年数据显示每年 2–5 次 major、43–52 次 minor、276–327 个补丁。这个数量级下，「等人有空再升」必然失败，必须把发现与开 PR 自动化。
- **上游弃用比漏洞更致命**：漏洞可以按需修复，而 EOL 会把你从维护分支上踢下来。自建镜像缓存与 Chart 单体仓的核心价值，是让你在被迫升级之前先拿到缓冲时间。
- **Helm 升级要在应用之前挡两道**：一是 API 废弃——把全部 manifest 连同 CRD 渲染出来跑 OpenAPI schema 校验；二是不可变字段——对当前版本与新版本的渲染结果做 diff，Deployment 的 label selector 这类字段一旦变动，升级会直接失败，可能需要自定义 platform operator 承担迁移。
- **状态不要交给 chart 依赖**：Helm 依赖里的 PostgreSQL 没有生命周期管理能力，升级、迁移、复制全要人工。改用 CloudnativePG 这类 operator，是把「数据库语义」显式建模，而不是隐藏它。
- **部署成功 ≠ 行为正确**：静默漂移、OOMKilled、CPU throttling 常常几天后才显现，必须靠运行中集群的集成测试加应用级 Prometheus 规则兜住。
- 一句话概括：平台的成本不在建设，而在你承诺为这些组件的整个生命周期负责之后——自动化不是为了省人力，而是为了在上游把版本踢出维护之前还留有选择。
