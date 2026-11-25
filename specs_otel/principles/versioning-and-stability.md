# 版本管理与稳定性

> 原文: https://opentelemetry.io/docs/specs/otel/versioning-and-stability/

## 文档概述

本规范定义了 OpenTelemetry 客户端的稳定性保证和版本管理程序。每个语言实现 MUST 在其仓库根目录创建 `VERSIONING` 或 `VERSIONING.md` 文档，详细说明合规性。

## 核心设计目标

### 保持用户更新

"MUST always be possible to upgrade to the latest minor version...without creating compilation or runtime errors"（必须始终能够升级到最新的次版本而不会产生编译或运行时错误）

### 避免依赖冲突

"Backwards compatibility is a strict requirement."（向后兼容性是严格要求）。API 不能创建版本冲突，因为它们嵌入在共享库中。

### 多级稳定性

同一版本中的不同包可能具有不同的稳定性级别（Development 与 Stable 信号）。

## 信号生命周期

### 1. Development 状态

信号从 Development 状态开始（以前称为 Experimental）。在此阶段：

- 可能会发生破坏性更改和性能问题
- 不应期望组件功能完整
- 不应建立长期依赖
- "MUST NOT be designed in a manner that breaks existing users when a signal transitions from Development to Stable"（当信号从 Development 过渡到 Stable 时，设计方式不得破坏现有用户）

稳定性术语不得出现在目录/导入名称中，尽管允许使用版本后缀如 `-alpha` 或 `-development`。

### 2. Stable 状态

经过严格测试后，信号可能过渡到 Stable。组件可以独立稳定，但"The API MUST become stable before the other components."（API 必须在其他组件之前变得稳定）

#### API 稳定性规则

- "Backward-incompatible changes...MUST NOT be made unless the major version number is incremented"（除非主版本号递增，否则不得进行向后不兼容的更改）
- 所有现有 API 调用必须能够针对未来的次版本进行编译和运行
- 二进制工件应提供 ABI 兼容性

#### SDK 稳定性规则

- 公共部分必须保持向后兼容
- 两个类别：插件接口（SpanProcessor、Exporter、Sampler）和构造函数
- 二进制工件应提供 ABI 兼容性

#### 扩展 API/SDK

- 如果向后兼容，现有调用可以在不增加主版本的情况下进行扩展
- 如果语言支持兼容方式，可以向接口添加方法
- Stable API 中的新 Development 级别方法应该需要选择加入

#### Contrib 稳定性

- 包应与最新的 API/SDK/Semantic Conventions 保持兼容
- 公共部分应保持向后兼容
- 例外："MAY break stability when a required downstream dependency breaks stability"（当所需的下游依赖项破坏稳定性时，可能会破坏稳定性）

#### Semantic Conventions 稳定性

**注意：** "There is a moratorium on relying on schema transformations for telemetry stability"（暂停依赖 schema 转换来实现遥测稳定性）

Semantic conventions 定义了仪表信号和分析工具之间的契约。更改必须通过 Telemetry Schemas 避免破坏仪表板和警报。

**稳定字段包括：**

- **Resource:** attribute keys、entity references（type、identifier）
- **InstrumentationScope:** attribute keys 和 well-known values
- **Trace:** span name、kind、attribute keys/values、event names 和 attributes
- **Metrics:** metric name、kind、unit、DataPoints 上的 attribute keys/values
- **Log Records:** attribute keys 和 well-known values、event name

**允许的更改（必须在 schema 文件中描述）：**

- 重命名 span、metric、log 和 resource attributes
- 重命名 metrics
- 重命名 span events

**始终允许的更改（无需 schema 文件）：**

- 向现有约定添加新 attributes
- 向 metrics 添加不破坏时间序列的新 attributes
- 为新类型添加 semantic conventions

**例外：** "resource attributes...MUST NOT be ever changed"（resource attributes 绝不能更改），例如 `service.*` attributes

### 3. Deprecated 状态

当信号被替换时可能会被弃用。要求：

- "MUST NOT be marked as deprecated unless the replacement is stable"（除非替换版本是稳定的，否则不得标记为已弃用）
- "Deprecated code MUST abide by the same support guarantees as stable code"（已弃用的代码必须遵守与稳定代码相同的支持保证）

### 4. Removed 状态

通过从发布中删除信号来结束支持。"The release MUST make a major version bump when this happens."（发生这种情况时，发布必须增加主版本号）

#### 关于替换信号的说明

没有 v2.0 的计划。新信号与现有信号共存（例如：同时支持 OpenTelemetry 和 OpenTracing）。新的不兼容信号将是次版本增加；v2.0 仅标志着现有信号支持的结束。

## 版本号要求

必须遵循 Semantic Versioning 2.0.0，并附有说明：

### 组件结构

- 四个组件：API、SDK、Semantic Conventions、Contrib
- 所有稳定的 API 包在所有信号中一起版本化
- SDK 包在所有信号中一起版本化
- Semantic Conventions：单个包，单个版本
- 每个 contrib 包可以有独立的版本
- 组件之间有独立的版本号
- 语言实现有独立的版本

**例外：** "in some languages...signals in Development MAY version independently...to retain a 0.X version number"（在某些语言中...Development 中的信号可以独立版本化...以保留 0.X 版本号）

### 主版本号增加 (Major Version Bump)

"MUST occur when there is a breaking change to a stable interface or a deprecated signal is removed"（当稳定接口发生破坏性更改或删除已弃用的信号时必须发生）

对于没有停止支持的更改，不应发生主版本增加。

### 次版本号增加 (Minor Version Bump)

发生在以下情况：

- 新的向后兼容功能
- 对内部 SDK 组件的破坏性更改
- 对开发中信号的破坏性更改
- 添加新的 Development 信号
- 信号从 Development 过渡到 Stable
- Stable 信号被弃用

### 补丁版本号增加 (Patch Version Bump)

"make no changes which would require recompilation or potentially break application code"（不进行需要重新编译或可能破坏应用程序代码的更改）

示例：bug 修复、安全修复、文档

**注意：** "the OpenTelemetry project does NOT have plans to backport bug and security fixes to prior minor versions"（OpenTelemetry 项目不计划将 bug 和安全修复向后移植到先前的次版本）

## 长期支持 (Long Term Support)

### API 支持（最少 3 年）

- 维护 API 稳定性
- 支持上一个主版本 API 的最新次版本的 SDK 版本继续维护
- 向后移植 bug 和安全修复
- Contrib 包继续维护

### SDK 支持

在下一个主版本 SDK 发布后至少维护 1 年的稳定性

### Contrib 支持

在下一个主版本发布后至少维护 1 年的稳定性

## OpenTelemetry GA 要求

"OpenTelemetry GA" 标志着 OpenTracing 和 OpenCensus 完全弃用的时间。

**最低要求：**

- 至少四种语言发布了稳定的 tracing 和 metrics
- 为这些语言实现了 CI/CD、性能和集成测试

## 规范说明

### 要求级别关键词

本规范使用以下关键词来表示要求级别：

- **MUST** / **MUST NOT**: 绝对要求或绝对禁止
- **SHOULD** / **SHOULD NOT**: 强烈建议或强烈不建议，但在特定情况下可能有正当理由忽略
- **MAY**: 完全可选的项目

### 稳定性保证范围

稳定性保证适用于：

1. **公共 API**: 所有供最终用户直接调用的接口
2. **插件接口**: SpanProcessor、Exporter、Sampler 等扩展点
3. **Semantic Conventions**: 遥测数据的字段名称和值
4. **配置选项**: 环境变量和配置文件格式

稳定性保证不适用于：

1. **内部实现细节**: 非公共类、方法、函数
2. **性能特性**: 执行速度、内存使用等（尽管会努力改进）
3. **Development 状态的功能**: 明确标记为实验性的 API

## 版本兼容性矩阵

### API 与 SDK 兼容性

- 较新的 SDK 次版本 MUST 与相同主版本的所有 API 次版本兼容
- 较新的 API 次版本 SHOULD 与相同主版本的所有 SDK 次版本兼容
- 不同主版本之间不保证兼容性

### Semantic Conventions 兼容性

- 仪表库 SHOULD 依赖特定的 Semantic Conventions 版本
- 分析工具 MUST 使用 Telemetry Schema 处理不同版本的约定
- Schema 文件定义了版本之间的转换规则

## 实施指南

### 语言实现的职责

每个语言实现必须：

1. 在仓库根目录创建 `VERSIONING.md` 文档
2. 说明如何处理主版本、次版本和补丁版本的增加
3. 列出所有公共 API 和插件接口
4. 说明二进制兼容性保证（如果适用）
5. 定义 Development 和 Stable 组件的边界

### 包管理策略

**选项 1: 单一版本号**
- 所有组件（API、SDK、Semantic Conventions）共享同一版本号
- 优点：简单明了
- 缺点：即使只有 Semantic Conventions 更改也需要升级所有组件

**选项 2: 独立版本号**
- 每个组件有独立的版本号
- 优点：更细粒度的控制
- 缺点：增加用户理解和选择的复杂性

**推荐做法：** API 和 SDK 共享版本号，Semantic Conventions 独立版本化

### 破坏性更改处理

当需要进行破坏性更改时：

1. **评估必要性**: 是否有向后兼容的替代方案？
2. **标记弃用**: 在旧 API 上添加弃用警告，至少保留一个次版本周期
3. **提供迁移路径**: 文档化如何从旧 API 迁移到新 API
4. **增加主版本号**: 仅在删除已弃用功能时
5. **沟通变更**: 在发布说明中突出显示破坏性更改

### 测试策略

为了确保稳定性承诺，实现应包括：

1. **向后兼容性测试**: 针对旧版本 API 运行测试套件
2. **集成测试**: 测试不同版本组件之间的交互
3. **性能回归测试**: 确保更新不会显著降低性能
4. **二进制兼容性测试**: 验证 ABI 稳定性（适用于编译语言）

## 常见问题解答

### 何时可以删除 Development 功能？

Development 功能可以在任何次版本中删除或修改，无需增加主版本号。但是，建议至少提前一个版本宣布弃用。

### 如何处理依赖项的破坏性更改？

如果外部依赖项引入了破坏性更改：

- **核心 API/SDK**: 必须吸收变更或寻找替代方案，以维护稳定性承诺
- **Contrib 包**: 可以传递破坏性更改，但应增加主版本号

### 安全修复是否可以破坏兼容性？

安全修复通常应作为补丁版本发布。如果修复需要破坏性更改：

1. 评估安全风险的严重性
2. 如果风险极高，可以在次版本中进行破坏性修复，并充分记录
3. 考虑提供配置选项以暂时启用旧行为

### Semantic Conventions 的版本控制

Semantic Conventions 遵循自己的版本控制方案：

- **次版本增加**: 添加新约定、新 attributes
- **主版本增加**: 删除约定或进行破坏性更改（应该极少发生）
- **Schema 文件**: 必须记录所有重命名和破坏性更改

### 如何声明对特定版本的依赖？

**仪表库应该：**
- 依赖 API 的主版本号和最低次版本号
- 示例：`opentelemetry-api >= 1.3, < 2.0`

**应用程序应该：**
- 锁定确切的次版本号以确保可重现的构建
- 示例：`opentelemetry-sdk == 1.15.0`

## 总结

OpenTelemetry 的版本管理和稳定性规范旨在：

1. **保护用户投资**: 通过严格的向后兼容性承诺
2. **支持创新**: 通过 Development 状态允许快速迭代
3. **提供清晰度**: 通过明确的稳定性级别和版本语义
4. **促进生态系统**: 通过长期支持承诺和标准化接口

遵循这些原则，OpenTelemetry 能够在保持稳定性的同时持续演进，为用户提供可靠的可观测性解决方案。
