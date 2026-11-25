# 从 Ingress NGINX 迁移到 Higress：用 AI 在 30 分钟内迁完 60+ 资源

> 原文标题：From Ingress NGINX to Higress: migrating 60+ resources in 30 minutes with AI
> 原文链接：https://www.cncf.io/blog/2026/04/23/from-ingress-nginx-to-higress-migrating-60-resources-in-30-minutes-with-ai/
> 发布日期：2026-04-23
> 原文作者：Tianyi Zhang（Alibaba）

---

## 核心要点

- Ingress NGINX 已于 **2026 年 3 月**正式退役（原文指向 Kubernetes 官方声明），继续留在退役控制器上等于把关键基础设施暴露在无补丁的安全风险里。
- 一位基础设施工程师用 AI agent + Higress（基于 Envoy 与 Istio 构建、已进入 CNCF Sandbox），把 60+ 个复杂 Ingress 资源的完整迁移验证压缩到 **30 分钟**。
- 审计阶段全量扫描 60+ Ingress 并标记需要转换的 NGINX 专有 annotation，**不到 1 分钟**完成差距分析。
- 仿真阶段用 **Kind（Kubernetes in Docker）** 搭数字孪生，并设 `global.enableStatus=false` 让 Higress 不回写 Ingress status，从而能与 NGINX 并存双跑。
- 复杂 NGINX snippet 通过 `higress-wasm-go-plugin` skill 生成 **WASM 插件**，自定义 Lua / NGINX 逻辑在 **2 分钟内**完成翻译。
- Higress 的差异化能力集中在 AI 场景：**按 Token 限流**、prompt 缓存、统一 LLM 协议入口、托管 MCP server，以及基于 xDS 的毫秒级配置更新（没有 NGINX reload 问题）。

## 导读

这是一篇立场明确的迁移实战记录：退役不是危言耸听，而是有具体截止时间的合规要求，所以问题不是「要不要迁」，而是「怎么在不动生产的前提下尽量快地迁完」。作者的答案是把工作拆成四段——AI 审计现状、Kind 里做无风险仿真、用 WASM 补齐自定义逻辑、最后生成 runbook 由人执行。真正值得借鉴的不是「30 分钟」这个数字，而是那个让双跑成为可能的开关：关闭 Higress 的状态回写，让它和 NGINX 在同一个集群里和平共处。如果你手上还有一堆 Ingress NGINX 资源在等迁移，这篇给的是一个可复制的路线。

---

随着 Ingress NGINX 于 2026 年 3 月[正式退役](https://kubernetes.io/blog/2026/01/29/ingress-nginx-statement/)，企业平台团队正面临一项紧迫的安全与合规要求。继续留在已退役的控制器上，意味着关键基础设施暴露在未修补的安全风险之中。对一位管理着 60 多个复杂 Ingress 资源的基础设施工程师来说，挑战很清楚：找到一个现代、面向企业的替代方案，而且不能靠数月的手工重构来完成。

本文介绍如何借助 AI agent 和 **Higress**（由阿里巴巴发起、最近加入 CNCF Sandbox 的云原生与 AI 原生 API 网关），在短短 30 分钟内完成完整的迁移验证。

### 方案：AI 时代为什么选 Higress

Higress 基于业界标准的 **Envoy 与 Istio** 构建，被专门设计为**AI 原生网关**：一方面补上传统控制器的短板，另一方面提供面向大语言模型（LLM）的专门能力。

- **AI 原生架构**：与传统网关不同，Higress 把 LLM 当作一等公民。它内置了**按 Token 限流**（用于管理模型成本）和**缓存能力**（用于降低常见 AI prompt 的延迟）等专门特性。
- **LLM 协议治理**：它提供一个统一协议来对接各类 LLM 供应商，让团队可以在单一、安全的 endpoint 后面切换模型。
- **零停机可靠性**：借助 Envoy 的 [xDS 协议](https://www.envoyproxy.io/docs/envoy/latest/api-docs/xds_protocol)，Higress 的配置更新可以达到毫秒级。这消除了「NGINX reload」问题——对于维持 AI 流式响应和 gRPC 的持久连接至关重要。
- **Model Context Protocol（MCP）**：Higress 支持托管 MCP server，让 AI agent 可以通过网关安全地访问企业工具与数据。

**AI 辅助的迁移工作流**

为了加速这一转换，这位阿里巴巴工程师使用了一个配备了专门「Skills」的 AI agent。这种做法把现状分析和验证这类「脏活」交给了 AI，同时让人类工程师始终掌握生产环境的最终执行权。

下图是这条工作流的四个阶段：

{{< figure src="/images/posts/cncf/1471-from-ingress-nginx-to-higress-migrating-60-resources-in-30-minutes-with-ai/01-migration-workflow.svg"
    caption="AI 负责前三段（审计、仿真、插件生成），人负责最后一段：把 runbook 落到生产。这个分工是 30 分钟能成立的前提——AI 加速的是验证循环，而不是直接改生产。" >}}

#### 1. 理解现状

agent 的第一个任务是审计现有集群。使用 [**nginx-to-higress-migration** skill](https://lobehub.com/skills/alibaba-higress-nginx-to-higress-migration)，agent 自动识别出全部 Ingress 资源，并标记出需要转换的 NGINX 专有 annotation。

#### 2. 无风险仿真

为了确保迁移不会打断生产流量，工程师用 agent 基于 Kind（Kubernetes in Docker）搭建了一个仿真环境。安装 Higress 时关闭了状态更新（`global.enableStatus=false`），阻止 Higress 写回 Ingress 的 status 字段，从而让它能与 NGINX 和平共存。这使工程师得以把新的路由逻辑与旧的 NGINX 控制器并排对比测试。

#### 3. 用 WASM 解决自定义逻辑

对于分析阶段标记出来的复杂 NGINX snippet，工程师使用了 [**higress-wasm-go-plugin**](https://lobehub.com/skills/alibaba-higress-higress-wasm-go-plugin) skill。这个 skill 让 AI 能够生成高性能的 WebAssembly（WASM）插件，在 Higress 沙箱内复刻自定义的 Lua 或 NGINX 逻辑。

> 💡 **译注**：为什么这里必须用 WASM，而不是继续用 `nginx.ingress.kubernetes.io/configuration-snippet` 那类注解？因为 Envoy 不是 NGINX，它没有可任意注入 Lua 的 rewrite 阶段——路由配置是纯数据（xDS 下发的 Route/Cluster 对象），只能在固定的 filter 链上挂行为。WASM 插件正是 Envoy 提供的扩展点：它跑在同一个进程内的沙箱里，生命周期跟着配置走，不需要 reload，也不破坏 Envoy 的热更新语义。代价是这些逻辑从此以编译产物形态管理，可读性不如几行 NGINX 指令，而且调试要靠日志和本地 wasm 运行时。换句话说，迁移的隐性成本往往不是路由规则本身，而是那些藏在小 snippet 里的、没人记得清楚的自定义行为。

### 结果：30 分钟达成合规

借助 Higress 原生的 NGINX 兼容性和 AI 辅助验证，基础设施迁移达到了惊人的速度：

| 阶段 | AI agent 任务 | 结果 |
| --- | --- | --- |
| **分析** | 审计 60+ 个 Ingress 资源 | **不到 1 分钟**完成全量差距分析 |
| **仿真** | 在 Kind 中镜像环境 | 验证出「数字孪生」，手工输入不足 10 分钟 |
| **插件开发** | 生成 WASM 插件 | 自定义 snippet 在 **2 分钟内**完成转换 |
| **执行** | 生成最终 runbook | **30 分钟内达到生产可用** |

Ingress NGINX 的退役不只是一道迁移关卡，更是一个升级到更有韧性、更 AI-ready 架构的机会。迁移到 **Higress** 之后，组织获得的是一个基于 Envoy 与 Istio 构建的企业级网关，为 LLM 集成的未来做好了准备。

---

## 总结

- **退役有硬截止**：Ingress NGINX 在 2026 年 3 月退役，继续使用意味着承担无补丁漏洞的合规与安全风险。
- **迁移的真正难点是验证而非改写**：AI 提速最明显的环节是审计与双跑仿真，最后的执行仍由人把关。
- **`global.enableStatus=false` 是双跑的关键**：不让 Higress 回写 Ingress status，才能在同一个集群里与旧控制器并存对比。
- **自定义 snippet 要落到 WASM**：Envoy 没有 NGINX 式的 Lua 注入点，WASM 插件是官方扩展方式，代价是可读性下降与调试复杂化。
- **选型理由要落到 AI 场景**：按 Token 限流、prompt 缓存、统一 LLM 协议入口、MCP 托管，才是 Higress 相对其他 Ingress 控制器的差异化价值；如果只是做普通七层路由，迁移收益就没那么大。
- **对「30 分钟」要保留判断**：文中只有一位工程师、一套环境的个例，企业规模下的审计、审批与灰度窗口通常另计。
