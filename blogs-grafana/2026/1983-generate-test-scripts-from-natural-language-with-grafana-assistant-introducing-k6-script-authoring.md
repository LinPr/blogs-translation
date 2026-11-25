# 用 Grafana Assistant 从自然语言生成测试脚本：推出 k6 Script Authoring

> 原文标题：Generate test scripts from natural language with Grafana Assistant: introducing k6 Script Authoring
> 原文链接：https://grafana.com/blog/generate-test-scripts-from-natural-language-with-grafana-assistant-introducing-k6-script-authoring/
> 发布日期：2026-05-21

---


## 核心要点

- k6 Script Authoring 需要你的 Grafana Cloud 实例中已启用 Grafana Assistant
- 想了解更多关于设置与要求的信息，请查阅 k6 Script Authoring 文档
- 它还提供了对预期请求体与响应体的精确定义
- 而用上一节展示的纯 prompt 时，我们需要手动提供这些细节
- 当测试应当与应用的实际实现一致而非仅与描述一致时，这很有帮助

## 导读

k6 Script Authoring 需要你的 Grafana Cloud 实例中已启用 Grafana Assistant。关于 Assistant 的设置，可参阅[我们的文档](https://grafana.com/docs/grafana-cloud/machine-learning/assistant/get-started/grafana-cloud/?pg=generate-test-scripts-from-natural-language-with-grafana-assistant-introducing-k6-script-authoring&plcmt=in-text)。（全文分 2 个小节展开。）

---

## 创建脚本的几种方式

k6 Script Authoring 支持多种起步方式。

### **从纯语言 prompt 开始**

你可以用自然语言描述想要测试的场景。例如：

*为 https://api.example.com 生成一个负载测试。用 20 个虚拟用户测试 GET /products 与 POST /orders 两个 endpoint，持续 5 分钟。*

这种方式适用于：你知道想验证的行为，但不想手工拼出脚本的第一版。

### **从 OpenAPI 规范开始**

如果你的服务有 [OpenAPI](https://spec.openapis.org/oas/latest.html) 规范，你可以把它作为输入。

这适用于：你想从已定义的 API surface 快速生成请求结构，再把生成的脚本细化为真实的性能场景。它还提供了对预期请求体与响应体的精确定义。而用上一节展示的纯 prompt 时，我们需要手动提供这些细节。

### **从服务上下文开始**

当相关的遥测数据（metrics、logs 与 traces）在同一个 Grafana Cloud stack 中可用时，k6 Script Authoring 可以利用服务上下文来帮助塑造测试。当你希望生成的脚本更贴近真实 endpoint 或观测到的行为、而不是只依赖手工描述时，这很有用。

### **从仓库上下文开始**

当仓库上下文可用时，它能帮助 assistant 生成更贴合你已有服务或客户端代码的脚本。当测试应当与应用的**实际实现**一致而非仅与描述一致时，这很有帮助。这需要在 Grafana Assistant 中启用 GitHub MCP server。

## 开始使用 k6 Script Authoring

k6 Script Authoring 把测试目标转化为可直接用于生产的脚本，从而降低创建性能测试的摩擦。无论你从自然语言 prompt、OpenAPI 规范、遥测数据还是仓库上下文开始，它都能帮你更快地从想法走向有意义的测试。

想了解更多关于设置与要求的信息，请查阅 [k6 Script Authoring 文档](https://grafana.com/docs/grafana-cloud/testing/k6/author-run/k6-script-authoring-mode/?pg=generate-test-scripts-from-natural-language-with-grafana-assistant-introducing-k6-script-authoring&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 k6 与性能测试最简便的方式。我们有慷慨的永久免费套餐以及适配各种用例的方案。* *[现在免费注册！](https://grafana.com/auth/sign-up/create-user/?src=k6io&redirectPath=k6&pg=blog&plcmt=body-txt)*

下图示意四种输入来源及其信息密度差异：

```
   输入来源                       生成脚本的"真实度"
   ┌──────────────────────┐
   │ ① 自然语言 prompt    │  低 ← 只有你写下来的约束
   │                      │      （endpoint、VU、时长）
   └──────────┬───────────┘
              │
   ┌──────────▼───────────┐
   │ ② OpenAPI 规范       │  中 ← 精确的请求/响应体结构
   │                      │      但仍不知道真实流量形态
   └──────────┬───────────┘
              │ 叠加
   ┌──────────▼───────────┐
   │ ③ 服务遥测上下文     │  较高 ← 真实 endpoint 名、
   │  (metrics/logs/traces)│      观测到的调用路径与行为
   └──────────┬───────────┘
              │ 叠加（需 GitHub MCP server）
   ┌──────────▼───────────┐
   │ ④ 仓库上下文         │  最高 ← 与代码的实际实现对齐
   └──────────┬───────────┘
              ▼
        k6 测试脚本（可直接跑）
```

> 💡 **译注**：这个功能的四种输入方式其实是一条**信息密度递增的阶梯**，值得按这个角度理解而不是当成四个并列选项。最浅的纯 prompt 只能传达你"写下来"的约束——endpoint、VU 数、时长，但模型不知道你的 `POST /orders` 需要哪些字段、token 放在哪个 header。OpenAPI 补上了**结构**（请求体、响应体的精确定义），但补不上**流量形态**（真实用户是按什么比例调这些接口的、带什么参数）。遥测上下文补的是"真实观测"，让生成脚本里的 endpoint 与调用路径不是编的。仓库上下文补的是"实现真相"——代码里的接口契约与描述文档不一致时，以代码为准。实践上最优的做法是**能叠几层就叠几层**：OpenAPI + 遥测 + 仓库三者结合，生成出来的才是"能直接压测的脚本"而不是"看起来像压测脚本的示例代码"。另外要注意两个前置条件：整个功能依赖 Grafana Assistant 已启用，仓库上下文还额外需要 GitHub MCP server——这也暗示了 AI 功能和数据接入之间的耦合关系，能力边界取决于你能给它多少上下文。

---

## 总结

**关键结论**

- k6 Script Authoring 需要你的 Grafana Cloud 实例中已启用 Grafana Assistant
- 想了解更多关于设置与要求的信息，请查阅 k6 Script Authoring 文档
- 它还提供了对预期请求体与响应体的精确定义

**行文脉络**

- 创建脚本的几种方式
- 开始使用 k6 Script Authoring

*（本段由正文结构与核心要点自动整理。）*
