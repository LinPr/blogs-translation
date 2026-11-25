# 治理 API 蔓延：API 运维需要标准与一致性

> 原文标题：Managing API sprawl: the case for standards and consistency in API operations
> 原文链接：https://www.cncf.io/blog/2023/03/20/managing-api-sprawl-the-case-for-standards-and-consistency-in-api-operations/
> 发布日期：2023-03-20

---

## 核心要点

- API 蔓延（API sprawl）解法的第一层——API 网关——本身会制造新问题：多厂商网关并存，加上团队私自上线的「影子 API 网关」，安全监管、性能监控、schema 与开发者体验都会失控。
- 正确做法是在 API 基础设施之上再建一个**管理面（management plane）**，但前提是它必须拥抱开放标准，否则只是把蔓延搬到了更高一层。
- 三类标准构成落地方案：契约驱动（OpenAPI、AsyncAPI、JSON Schema）、策略驱动（OPA）、行业驱动（PSD2/Open Banking UK、FHIR）。
- Gartner 的数据显示 98% 的组织目前在建私有 API，比 2019 年的 88% 有明显上升，这说明标准化不是可选项而是规模化的必经阶段。
- 文中强调 *standards*（标准）与 *regulation*（监管）是两回事：红绿灯的「标准」先于各州各市的「监管」出现，API 领域同理。

## 导读

当企业把 API 当成数据面、把一个个 API 网关当成控制面，问题就从「有没有网关」变成了「网关太多、各管一段」。这篇文章把 API 蔓延的应对拆成三层：先承认网关方案会带来多厂商与影子网关的碎片化，再主张建一个跨网关的管理面，最后给出三个可落地的标准抓手——契约、策略、行业规范。作者是 NGINX（F5 旗下）的产品市场负责人，文章中段有明显的产品叙事，但「标准先行、管理面与网关解耦」这条主线是站得住的。读完你会知道：为什么再买一个网关解决不了蔓延，以及 OPA 这类策略引擎为什么是管理面的关键拼图。

---

到目前为止，大多数 [Platform Ops](https://www.nginx.com/resources/glossary/what-is-platform-ops/) 团队都熟悉[*API 蔓延*](https://www.nginx.com/resources/glossary/api-sprawl/)这个说法了——它是企业因 API 快速、无管理地增长而面临的复合挑战的简称。为了对抗 API 蔓延，许多团队会部署一个 [API 网关](https://www.nginx.com/learn/api-gateway/)，由它充当管理、监控、治理与保护 API 的中心点。

不幸的是，再好的方案也可能带来自己的问题。企业最后常常要同时管理来自多个厂商的 API 网关（例如来自云服务商，或来自本地部署的 API 管理厂商）。有时我们甚至能看到「影子 API 网关」——个别团队在没有明确治理的情况下自行上线自己的 API 网关。

当 API 是数据面、而 API 网关是多个不同的控制面时，安全监管、性能监控、API schema、结构以及开发者体验上都会冒出无数问题。

{{< figure src="/images/posts/cncf/343-managing-api-sprawl-the-case-for-standards-and-consistency-in-api-operations/01-three-planes.svg"
    caption="API 蔓延下的三层结构：数据面是 API 本身，控制面是一个个各自为政的网关，管理面若要生效就必须用与技术无关的标准把策略统一下发。" >}}

## 你需要一个一致的管理面

为了应对这些新挑战，Platform Ops 团队正在创建一个横跨其 API 基础设施的、额外的[管理面](https://thenewstack.io/why-enterprises-need-a-management-plane/)。这类工具名字各异，但都在做同一件事：在管理整个企业范围内 API 连通性与安全的同时，为所有 API 流量提供单一视角。

理论上这是个好方案。但实践中，许多平台与厂商把管理面的能力与自己的 API 网关紧密绑定。这反而加剧了蔓延的混乱——除非管理面拥抱 API 运维的开放标准。

## 创新催生标准

API 已经存在了几十年，是软件版图中无处不在的一部分。根据 [Gartner 的 Mark O'Neill 分享的统计](https://www.linkedin.com/posts/markwoneill_how-have-api-trends-changed-pre-pandemic-activity-6971460039060373504-u7Xz/)，目前 98% 的组织在建私有 API（相比 2019 年的 88% 有所上升）。

API 蔓延说明我们正在进入标准化的新阶段，以简化 API 的设计、运维、治理与安全。然而，随着创新与采用加速、技术走向规模化，新问题也随之出现：如何保证互操作性？如何降低最终用户的复杂度？

顺带一提，值得注意*标准（standards）*与*监管（regulation）*是两回事。[红绿灯就是一个好例子](https://www.smithsonianmag.com/innovation/brief-history-stoplight-180968734/)。它从铁路道岔借来了红灯与绿灯的信号含义，最早的红绿灯靠人工扳动开关操作。到 1930 年，大多数美国城市至少有一处红绿灯。随着时间推移，各州与地方层面出现了各式各样的红绿灯*监管规定*，但那个*标准*（用红绿灯来指挥交通）早已确立。

就 API 而言，标准在多个层级上发展：从团队到企业再到行业。有远见的管理面方案与 API 网关会把下面三条原则融入产品。

### 1. 契约驱动的 API 运维

典型企业的 API 版图里，参与运作的组件多到 Platform Ops 团队无法指望日常全都盯得住。拥抱并采用一种人类与机器都可读的 API 标准（在这个语境里就是规范），能帮助团队理解、监控并决策当前环境中运行的 API。

这套方法的核心是 *API 契约*：一份用明确的规范与要求描述 API 将如何运作的文档。它体现的是 API 提供方与使用方之间的约定。视 API 类型不同，这份文档通常采用三种常见 API 规范之一：

- [OpenAPI](https://spec.openapis.org/oas/latest.html) —— 用 JSON 或 YAML 描述所有 Web API 与 webhook
- [AsyncAPI](https://www.asyncapi.com/docs) —— 用 JSON 或 YAML 描述事件驱动的 API
- [JSON Schema](https://json-schema.org/) —— 用 JSON 描述 API 所使用的 schema 对象

关键在于，像 OpenAPI Specification（OAS）这样的标准可以[在 API 生命周期的各阶段复用](https://www.nginx.com/blog/benefits-of-api-first-approach-to-building-microservices/)——包括设计、文档、测试、部署与安全。由于不同干系人（API owner、QA、DevOps、SecOps 等）都与同一份 API 打交道，这简化了协作。

尽管许多组织仍处在 [API 优先](https://www.nginx.com/resources/glossary/api-first/)旅程的早期阶段，但尽快转向契约驱动的 API 运维，可以提升 API 的效率、可靠性与安全性。

> 💡 **译注**：为什么契约（contract）值得被单独拎出来当原则？因为它是唯一能同时喂给「人」和「机器」的中间产物：人读它理解接口语义，CI 读它生成 mock、跑契约测试，网关读它做请求校验，门户读它生成文档。没有契约，这四件事就得各维护一份配置——四份配置之间的漂移，正是 API 蔓延在单团队内部的微缩版本。

### 2. 策略驱动的 API 网关

团队在运维多厂商 API 基础设施栈时遇到的最大挑战之一，是安全与治理策略的应用方式不一致。举例来说，你的云服务商可能为其网关提供一套 admin API 与策略，而你的本地 API 管理工具又有自己的一套 admin API 与策略。

幸运的是，现在已有新方案能让 Platform Ops、DevOps 与 SecOps 团队在不管底层基础设施组件是什么的情况下配置并应用策略。例如，[Open Policy Agent](https://www.openpolicyagent.org/)（OPA）是一个策略引擎，允许开发者与平台运维人员应用规则来治理不同基础设施组件之间如何协同工作。它构建了一个统一的策略层，可以与基础设施中的各种工具对接。

OPA 是[云原生计算基金会](https://www.cncf.io/)（CNCF）的毕业项目。虽然 OPA 的支持在 Kubernetes 生态里被采用得最广，但它正越来越多地被用于其他场景，例如 [REST API](https://www.nginx.com/resources/glossary/rest-api/) 与 [GraphQL API](https://www.nginx.com/resources/glossary/graphql/)。此外，它既可以配置在 API 网关层，也可以配置在服务层。

### 3. 行业驱动的 API 标准

过去十年里，新的行业标准开始出现。金融服务与医疗行业是最早制定全行业标准的领域之一，目的是通过 API 促进数据的互操作性。

在金融服务业，欧盟委员会实施了[修订版支付服务指令](https://www.ecb.europa.eu/paym/intro/mip-online/2018/html/1803_revisedpsd.en.html)（PSD2）。它为银行构建和使用 API 时必须遵守的规则提供了依据，目标是建立一个更协调的支付市场。PSD2 由多种技术性 API 标准支撑，其中影响最大的可能是 [Open Banking UK](https://www.openbanking.org.uk/)。虽然它在美国并不是官方标准，但许多美国银行与金融机构正在[采纳开放银行](https://www.insiderintelligence.com/insights/open-banking-api-trends-explained/)标准。

医疗行业同样拥抱了技术标准。[Fast Healthcare Interoperability Resources](https://ecqi.healthit.gov/fhir)（FHIR）的制定始于 2012 年，为的是满足在系统之间更快、更简单、更安全地交换医疗数据的需要。FHIR 是一个以 API 为核心、构建在 REST API 之上的标准。由于 REST 架构并不直接处理认证与授权这类隐私和安全要素，FHIR 标准额外规定了自己的要求。

FHIR 还为医疗行业打开了数据共享与创新的大门，同时让消费者对跨机构的健康记录拥有更多掌控权。每个 API 的标准定义通过强制规定受监管的数据元素，帮助确保被共享的信息对他人可用，而所有这些都由 [OpenID Connect](https://openid.net/connect/) 与 [OAuth 2.0](https://oauth.net/2/) 的身份与访问控制来保护。

行业驱动的标准鼓励互操作性，并提供了一条标准化路径来确保安全与隐私防护到位。但它们也要求开发者与组织投入额外的工作来满足这些标准。举例来说，对于可能包含受保护健康信息（PHI）的 API，你该如何做缓存？在开发者构建集成的过程中，你又该如何通过门户或其他工具安全地把 API 暴露给他们，而不显示健康信息？

云服务商已经在构建与 FHIR 数据配合的服务，但平台无关的 API 网关与管理方案提供商也应提供策略驱动的方式，帮助客户快速把自己的工具配置到符合新兴行业标准的状态。

## 结语：标准是 API 运维的未来

总结一下，采用 API 标准能给 Platform Ops 团队带来好处：降低复杂度，并在不同团队与基础设施之间高效地扩展 API 运维。我们中的许多人宁愿重新发明轮子，也不愿采用已有的标准或实现，但标准能抬高我们工作的基线，让我们有余力去解决更有趣的问题。

通过为 API 协作建立共同标准（例如 OpenAPI Specification）、为策略应用建立与技术无关的标准（例如 Open Policy Agent），企业就能开始构建一个统一的管理面，确保在复杂架构中保持互操作性与一致性。

---

## 总结

- **多加一层网关解决不了蔓延**：蔓延的根因是「控制面被复制了很多份」，再部署一个网关只是又加一份。真正需要的是一个能看到全部流量、且不绑定单一厂商的管理面。
- **管理面必须与网关解耦**：如果管理面只能管自家网关，那它只是把锁定从网关层搬到了管理层。判断标准很简单——把第二家网关接进来，策略还能不能一致下发。
- **三个标准抓手的用途不同**：契约（OpenAPI/AsyncAPI/JSON Schema）统一的是「接口长什么样」，OPA 统一的是「谁能做什么」，行业标准（PSD2、FHIR）统一的是「数据字段的语义与合规要求」。三者不能互相替代。
- **标准与监管要分清**：标准是自下而上形成的共同约定，监管是自上而下的强制要求。FHIR 能推动创新，恰恰因为它是标准；而 PHI 相关的缓存与暴露问题，则要靠监管约束加技术手段一起解决。
- **注意作者的立场**：本文出自 NGINX（F5）的产品市场负责人，中段对自家方案有推广意图。但「契约驱动 + 策略驱动 + 行业标准」这套组合本身有普适性，选型时按自己的网关栈评估即可。
