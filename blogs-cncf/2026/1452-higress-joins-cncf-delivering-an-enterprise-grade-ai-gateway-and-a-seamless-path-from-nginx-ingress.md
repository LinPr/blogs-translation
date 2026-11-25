# Higress 加入 CNCF：企业级 AI 网关，以及一条从 Nginx Ingress 平滑迁移的路径

> 原文标题：Higress Joins CNCF: Delivering an enterprise-grade AI gateway and a seamless path from Nginx Ingress
> 原文链接：https://www.cncf.io/blog/2026/03/25/higress-joins-cncf-delivering-an-enterprise-grade-ai-gateway-and-a-seamless-path-from-nginx-ingress/
> 发布日期：2026-03-25
> 原文作者：epower

---

## 核心要点

- Higress 已通过 CNCF 技术监督委员会（TOC）投票，以 **Sandbox** 项目身份正式加入 CNCF。
- 它是构建在 **Envoy** 与 **Istio** 之上的 AI 原生 API 网关，把流量网关、微服务网关、AI 网关统一到同一个控制面。
- 针对 **Nginx Ingress 计划于 2026 年退役**，Higress 提供 drop-in 替代：兼容主流 Nginx Ingress annotation，同时用 xDS 控制面 + Wasm 沙箱替换掉有安全风险的配置注入模型。
- 生产采用方覆盖阿里、蚂蚁、BOSS 直聘、国泰保险、携程、大疆、快手、Sealos、唯品会等行业，已在高要求场景验证稳定性。
- 路线图分两条主线：长期 Ingress 兼容（含 Gateway API 与 Inference Extension 双栈）与 AI 能力持续扩展（MCP、Higress Agent、token 限流、多模型 fallback）。

## 导读

一个在国内超大规模生产环境里长出来的网关，正式把治理权交给了 CNCF。Higress 的特别之处不在「又一个 Ingress Controller」，而在于它同时想解决两件事：接住 2026 年 Nginx Ingress 退役留下的迁移空档，以及给 LLM / Agent 流量提供一个标准入口。这篇文章是它的加入公告，讲清了定位、客户、动机与路线图。读完你会知道它凭什么被拿来当 Nginx Ingress 的替代品，以及「AI 网关」这个说法具体落在哪些能力上。

---

我们非常高兴地宣布，Higress 已正式通过技术监督委员会（TOC）的投票，以 Sandbox 项目身份加入云原生计算基金会（CNCF），成为 CNCF 生态中自豪的一员。

### Higress 是什么？

Higress 是一个 AI 原生、高性能的 API 网关，构建在 Envoy 与 Istio 之上。它在概念上把流量网关、微服务网关与 AI 网关统一进同一个控制面，从而大幅降低云原生与 AI 两类工作负载的运维复杂度。

Higress 诞生于阿里巴巴大规模内部生产环境，把企业级稳定性与 WebAssembly（Wasm）扩展能力带进 CNCF 生态。今天，它的核心能力建立在两大支柱之上：

- **Ingress controller 与网关能力**：Higress 是一个高度成熟的 Kubernetes Ingress Controller，完整支持 Gateway API 及其 Inference Extension。在 Nginx Ingress 计划于 2026 年退役[1]的背景下，Higress 提供了一个安全、可原地替换（drop-in）的 Nginx Ingress 替代方案。它兼容主流 Nginx Ingress annotation，同时用健壮的 xDS 控制面与 Wasm 沙箱替换掉脆弱的配置注入模型，从而有效消除旧有架构固有的安全风险。无论组织选择维持现有 Ingress 配置，还是彻底迁移到 Gateway API，Higress 都能提供统一且高可扩展的流量治理能力。

- **AI 原生网关能力**：Higress 把 AI 流量当作一等公民。它原生支持大语言模型（LLM）调用、Model Context Protocol（MCP）以及各类 AI 推理场景。通过提供基于 token 的限流、多模型 fallback、检索增强生成（RAG）集成、模型感知路由与智能负载均衡，Higress 把「云原生应用如何消费 LLM」标准化了。这使 Higress 成为 AI Agent 与 LLM 流量的确定性入口。

> 💡 **译注**：这里说的「配置注入模型」，指的是 Nginx Ingress 的工作方式——控制器把 Ingress 对象翻译成一段 `nginx.conf` 文本，再让 nginx 进程重载生效。这条「拼字符串 + reload」的路径把 annotation、路径、正则全部变成配置文件的一部分，一旦某个输入没被正确转义，就会影响整个数据面，配置生成与热更新因此成为攻击面。Higress 改用 xDS 控制面下发路由、Wasm 插件跑在沙箱内，配置不再以可执行文本的形式进入数据面，安全性来自架构而非补丁。

> 💡 **译注**：为什么 LLM 流量需要专门的网关，而不是复用普通 API 网关？因为它的计量单位变了——按 token 计费、按 token 限流，而不是按请求数；它的路由依据变了——要按模型名、按 LoRA adapter、按后端队列水位来分流；它的失败语义也变了——模型过载时要 fallback 到另一个模型，而不是简单返回 503。这些都需要网关理解「模型」这个对象，这也是 AI 网关与普通七层网关的分界线。

### 客户采用

Higress 已经在大量高要求环境中证明了其生产可用性。当前的企业采用方包括阿里巴巴集团、蚂蚁集团、BOSS 直聘、国泰保险、携程、大疆、快手、Sealos 与唯品会。这些组织横跨互联网服务、金融、出行、硬件与娱乐等主要行业。它们使用 Higress 不仅是为了其健壮的云原生流量路由能力，也是为了把 AI 网关特性直接落到企业级 AI Agent 应用与 MCP 服务上。此外，包括 HiMarket 与 HiClaw 在内的创新 AI 开源项目生态正在持续壮大，它们已经构建在 Higress 之上。

### 为什么是 CNCF？

Higress 加入 CNCF，是它演进历程中的一个关键里程碑，背后有三个核心目标：

1. **深度融入生态**：CNCF 是 Kubernetes、Envoy 等基础级开源项目的家园。Higress 构建在 Envoy 与 Istio 之上，其技术血统天然属于这个环境。加入 CNCF 让 Higress 能与这些顶级项目紧密协作、共同制定技术标准，并巩固其在现代云原生架构中的领先地位。
2. **中立、社区驱动的发展**：任何开源项目的长期活力都依赖于多元、活跃的贡献者群体。借助 CNCF 的中立治理框架，Higress 可以吸引来自全球的开发者、用户与企业贡献者，而不受单一厂商影响。这种开放模式将加速创新，并确保项目在满足全球用户需求时保持敏捷。
3. **标准化 AI 基础设施**：随着 AI 应用爆发式增长，市场亟需明确为 AI 工作负载优化的基础设施。凭借在多模型统一管理与 AI Agent 集成上的先进能力，Higress 有条件在 CNCF 平台上推动建立通用的 AI 网关标准。

### 路线图：长期兼容与生态演进

展望未来，项目将把开发重点放在两条主线上：

1. **长期 Ingress 兼容、完整支持 Gateway API 与 Inference Extension、以及完整的 Nginx Ingress 迁移方案：**

   - 在支持与 Gateway API 双栈共存的同时，保持与标准 Ingress 及 Nginx Ingress annotation 的深度兼容。
   - 加强 Gateway API 与 Inference Extension 能力的交付，为云原生网络与 AI 应用提供可持续的开源基础设施。
   - 提供完整的 Nginx Ingress 迁移路径，确保用户无论选择 Gateway API 还是继续使用传统 Ingress，都能平滑过渡。

2. **持续扩展 AI 能力：**

   - 深化对 Model Context Protocol（MCP）的支持，让 Higress 成为 AI Agent 与 LLM 流量的标准入口；
   - 推出「Higress Agent」，实现自主的、智能化的流量治理。
   - 增强对 AI 流式场景至关重要的实时通信协议的支持。
   - 为 AI 技能构建健壮的安全管理与渐进式披露（progressive disclosure）框架。
   - 继续推进核心 AI 原生流量特性，包括基于 token 的限流、多模型 fallback 与智能负载均衡。

### Sandbox 只是起点

加入 CNCF Sandbox 是起点，而非终点。Higress 社区将继续致力于在透明治理、高质量文档与全球社区增长上的持续投入。

我们感谢 CNCF 技术监督委员会、更广泛的云原生社区，以及每一位支持过 Higress 的贡献者与采用者。我们期待与 CNCF 生态一起，构建更安全、更可扩展、更友好的 AI 基础设施。

**了解更多：** [higress.ai](https://higress.ai/) | [GitHub](https://github.com/higress-group/higress) | [文档](https://higress.cn/en/docs/latest/overview/what-is-higress/)

[1] <https://kubernetes.io/blog/2026/01/29/ingress-nginx-statement/>

---

## 总结

- **这次公告解决的是两个时间窗的叠加**：Nginx Ingress 在 2026 年退役留下迁移需求，AI 流量爆发又需要一个懂 token 的入口，Higress 试图用一套控制面同时接住这两件事。
- **「drop-in 替代」的可信度来自兼容性而非功能数量**：保留主流 Nginx Ingress annotation、同时支持 Ingress 与 Gateway API 双栈，意味着迁移不必一次性重写配置，可以分阶段推进。
- **安全模型的差别比性能数字更值得关注**：从「拼 nginx.conf + reload」到「xDS 下发 + Wasm 沙箱」，改变的是配置是否还能作为可执行文本进入数据面，这是架构层面的收敛。
- **Sandbox 级别意味着生态认可，不意味着成熟度背书**：路线图上的 Ingress 兼容、MCP 深化、Higress Agent 等仍在推进中，选型时应按自己的迁移窗口核对进度。
- **采用方名单只能证明「有人在大规模用」**：真正的评估要落到你自己的流量形态——是纯南北向 Ingress，还是需要模型感知路由与 token 限流，两者的验收标准完全不同。
