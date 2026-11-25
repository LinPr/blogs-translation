# OpenTelemetry JS 关于 Node.js DOS 缓解的声明

> 原文标题：OpenTelemetry JS Statement on Node.js DOS Mitigation
> 原文链接：https://opentelemetry.io/blog/2026/oteljs-nodejs-dos-mitigation/
> 发布日期：文中未注明

---

## 核心要点

- 问题根源在于应用和框架依赖未指定的堆栈空间耗尽行为来保证可用性
- 在 Node.js 24.x 之前，AsyncLocalStorage 基于 async_hooks 实现，与这种不安全假设结合时更容易触发边缘情况
- Node.js 团队已在 Node.js 20.20.0 及更新版本 修复此行为，使边缘情况更难重现
- 此修复不会回溯到 Node.js 18，因此推荐缓解措施是升级到 Node.js 20+ 版本
- 此问题在安全发布中包含是为了提高可见性，但 V8 并未将其归类为安全问题
- OpenTelemetry 用户无需做任何 OTel 特定的变更，遵循 Node.js 升级指南即可

## 导读

你可能已看到最近的 Node.js 安全公告及相关报道，讨论了涉及 `async_hooks` 的潜在拒绝服务问题。OpenTelemetry（以及其他 APM 工具）被提及，因为我们依赖 `AsyncLocalStorage` 进行上下文传播。

---

需要明确：**这不是 OpenTelemetry 中的 bug 或漏洞**。问题最终出在依赖未指定的栈空间耗尽行为来保证可用性的应用和框架上。在 24.x 之前的 Node.js 版本中，`AsyncLocalStorage` 基于 `async_hooks` 实现，当与这种不安全假设结合时，使该边缘情况更容易复现。

Node.js 团队已在 **Node.js 20.20.0 及更新版本**中修复了此行为，使该边缘情况更难复现。此修复**不会回移到 Node.js 18**，因此推荐的缓解措施是升级到 Node.js 20+（如果尚未升级）。请查看[此表格](https://nodejs.org/en/blog/vulnerability/january-2026-dos-mitigation-async-hooks#affected-versions)了解具体受影响版本和补丁。

你无需更改任何 OpenTelemetry 特定的内容——遵循 Node.js 升级指导即可。一如既往，我们建议运行受支持且已打补丁的 Node.js 版本。

> 💡 **译注**：`AsyncLocalStorage` 是 Node.js 提供的用于在异步调用链中保持上下文的 API，OpenTelemetry JS SDK 依赖它实现 Context Propagation（上下文传播），即让 trace context 在异步操作间传递。`async_hooks` 是 Node.js 的底层模块，`AsyncLocalStorage` 在旧版本中基于它实现。APM（Application Performance Monitoring，应用性能监控）工具广泛使用此类机制进行分布式追踪。

感谢 Node.js 安全团队的修复，以及社区帮助传播准确信息。这包含在安全发布中以提升可见性，但 V8 并未将其归类为安全问题。

更多详情请参见 [Node.js 安全公告](https://nodejs.org/en/blog/vulnerability/january-2026-dos-mitigation-async-hooks)。

---

## 总结

**关键结论**

- 问题根源在于应用和框架依赖未指定的堆栈空间耗尽行为来保证可用性
- 在 Node.js 24.x 之前，AsyncLocalStorage 基于 async_hooks 实现，与这种不安全假设结合时更容易触发边缘情况
- Node.js 团队已在 Node.js 20.20.0 及更新版本 修复此行为，使边缘情况更难重现

*（本段由正文结构与核心要点自动整理。）*
