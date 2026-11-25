# 升级路径规范

> 原文: https://opentelemetry.io/docs/specs/otel/upgrading/

## 组件定义

| 组件 | 定义 |
|------|------|
| **API** | 包含用于编写 instrumentation 的接口和常量的软件包；如果没有其他实现存在，默认注册一个 no-op 实现 |
| **SDK** | 实现 API 的官方框架 |
| **Plugin Interfaces** | SDK 的扩展点，用于 sampling、exporting 和生命周期钩子（不属于 API 的一部分） |
| **Instrumentation** | 任何调用 API 的代码 |
| **Plugins** | 实现 SDK Plugin Interfaces 的软件包 |

> 关键区别：Plugins 实现 Plugin Interfaces；Instrumentation 调用 API。

---

## 核心设计保证

本规范围绕两项核心保证构建：

1. **"Callers of the API are never broken."**（API 的调用方永远不会被破坏。）
2. **"Users of the SDK can easily upgrade to the latest version."**（SDK 的用户可以轻松升级到最新版本。）

### 设计理由

- 数百万行 instrumentation 代码必须能够组合进应用程序，而不产生依赖冲突。
- 简便的 SDK 升级消除了在许多旧版本之间反向移植 bug 修复/安全补丁的需求。
- 主要的升级阻碍是过时的 Plugins；deprecation 机制为 Plugin 生态系统创建了**一年的升级窗口期**。
- 在该窗口期内可识别并替换已废弃的 Plugins。

---

## 版本管理方案

| 组件 | 变更类型 | 版本号递增 |
|------|----------|-----------|
| API | 新增功能 | Minor（次版本） |
| SDK | Bug 修复、安全修复、性能优化 | Patch（补丁版本） |
| SDK | 支持新 API 功能 | Minor（次版本） |
| SDK | 新增 Plugin Interfaces | Minor（次版本） |
| SDK | 移除已废弃的 Plugin Interface（经过 deprecation 后） | Major（主版本） |

---

## 依赖管理规则

### 应用开发者（Application Developers）

- SHOULD 接受 SDK 的所有 minor 版本升级。
- SHOULD 依赖当前主版本 API 的所有未来版本，以避免版本冲突。

### 库维护者（Library Maintainers）

- 鼓励通过 API 添加原生 instrumentation。
- MUST 依赖当前主版本 API 的"**所有未来版本**"（all future versions of the current major version）。
- 依赖特定 minor 版本"**可能导致版本冲突**"（can lead to version conflicts）。

### SDK 实现者（SDK Implementors）

- MUST 保持实现与最新 API 版本的兼容性。
- MUST 以"及时的方式"（in a timely manner）发布实现新 API 功能的新版本。
- 强烈不鼓励在无法保证持续维护的情况下构建替代 SDK。

---

## 升级路径机制

### API 兼容性

- API 变更始终是**附加的（additive）**且向后兼容的。
- 针对任意先前 minor 版本编写的 Instrumentation 继续正常工作。
- 不同 minor 版本的 Instrumentation 可以组合在一起，不会产生依赖冲突。

### SDK 与 API 的协调发布

- 当新 API 版本发布时，配套的 SDK 版本同步发布。
- 旧版本的 SDK **不支持**更新的 API 版本。

### Plugin Interface 的废弃流程（Deprecation Process）

当 Plugin Interface 发生破坏性变更时，流程如下：

1. 创建新的 Plugin Interface。
2. 将旧的 Plugin Interface 标记为 deprecated（已废弃）。
3. SDK 为缺失的功能提供默认实现。
4. 废弃的 Plugin Interfaces MAY 在一年后的 major SDK 版本中被移除。

> 这一年的窗口期使 Plugin 生态系统有足够时间完成升级。

---

## 规范要求汇总

| 主体 | 要求级别 | 要求内容 |
|------|----------|----------|
| Library Maintainers | MUST | 依赖当前主版本 API 的所有未来版本 |
| SDK Implementors | MUST | 保持与最新 API 版本的兼容性 |
| SDK Implementors | MUST | 及时发布支持新 API 功能的版本 |
| 废弃的 Plugin Interfaces | MAY | 在废弃一年后于 major 版本中移除 |