# 文档状态说明

> 原文: https://opentelemetry.io/docs/specs/otel/document-status/

## 概述

OpenTelemetry 文档的成熟度级别由 OTEP 0232 管理。需要注意的是，状态仅适用于单个文档，而不是整个规范。

## 成熟度级别

OpenTelemetry 规范定义了以下成熟度级别，用于标识不同组件和文档的稳定性状态：

### 状态级别详细说明

#### (none) - 无状态标记

当文档未明确标注状态时，将被视为 **Alpha** 级别。

#### Development - 开发中

**关键特性：**
- 不适用于生产环境
- **MAY be removed without prior notice** - 可能在没有事先通知的情况下被移除
- 配置接口可能频繁发生破坏性变更
- **SHOULD NOT be used in production** - 不应在生产环境中使用

**适用场景：** 早期实验性功能，API 和行为尚未稳定。

#### Alpha - Alpha 测试版

**关键特性：**
- 允许在有限的非关键生产环境中使用
- 接口可能在没有向后兼容性保证的情况下发生变更
- 功能可能不完整或存在已知限制

**与 Development 的区别：** Alpha 级别的组件相对更稳定，可以在非关键场景中谨慎使用，但仍然可能发生破坏性变更。

#### Beta - Beta 测试版

**关键特性：**
- 与 Alpha 级别类似，但接口稳定性更高
- 接口 **treated as stable whenever possible** - 尽可能保持稳定
- 尽量减少破坏性变更（minimize breaking changes）
- 功能基本完整，但可能仍有小的调整

**向后兼容性：** 虽然不保证完全向后兼容，但会尽量避免不必要的破坏性变更。

#### Release Candidate - 候选发布版

**关键特性：**
- 功能完整（feature-complete）
- 破坏性变更仅在特殊情况下发生（breaking changes only under special circumstances）
- 如果必须进行破坏性变更，首选提前通知（prior notice preferred）
- 接近稳定版本，正在进行最后的验证和测试

**适用场景：** 准备正式发布的组件，已经过充分测试，只有重大问题才会引入破坏性变更。

#### Stable - 稳定版

**关键特性：**
- 已达到正式发布（GA - Generally Available）标准
- 破坏性变更仅在特殊情况下发生（breaking changes only under special circumstances）
- 遵循 `versioning-and-stability.md` 中定义的版本控制和稳定性规则
- 可在生产环境中广泛使用

**兼容性保证：** 提供强有力的向后兼容性保证，任何破坏性变更都需要经过严格的评审和社区讨论。

#### Deprecated - 已弃用

**关键特性：**
- 开发已停止（development halted）
- **MUST remain in distributions** - 必须在发行版中保留至少两个次要版本或六个月，以较晚者为准
- **MUST communicate the version they will be removed** - 必须明确说明将在哪个版本中移除
- 建议用户迁移到替代方案

**移除时间表：**
- 至少保留两个 minor 版本，或
- 至少保留六个月
- 取两者中较晚发生的时间点

**要求：** 废弃组件必须清楚地传达其将被移除的版本号。

#### Unmaintained - 无人维护

**关键特性：**
- 没有活跃的代码负责人（no active code owner）
- 如果相关问题或 PR 在 6 周内无人响应，将被标记为 unmaintained
- 6 个月后 **MAY be deprecated** - 可能被标记为已弃用
- **SHOULD be labeled as such** - 相关的 issues 和 PRs 应被标记为无人维护状态
- 积极寻求贡献者成为代码负责人（actively seeking contributors to become code owners）

**社区行动：** 鼓励社区成员站出来维护这些组件，否则将逐步进入废弃流程。

## 成熟度级别对照表

| 状态 | 生产环境使用 | 接口稳定性 | 破坏性变更风险 | 功能完整度 |
|------|-------------|-----------|---------------|-----------|
| (none) | 不推荐 | 不稳定 | 高 | 不完整 |
| Development | 禁止 | 极不稳定 | 极高 | 早期开发 |
| Alpha | 有限的非关键场景 | 不稳定 | 高 | 基本功能 |
| Beta | 非关键场景 | 相对稳定 | 中等 | 接近完整 |
| Release Candidate | 可用 | 稳定 | 低 | 完整 |
| Stable | 推荐 | 稳定 | 极低 | 完整 |
| Deprecated | 计划移除 | 冻结 | N/A | 完整但不再更新 |
| Unmaintained | 谨慎使用 | 不确定 | 不确定 | 取决于具体情况 |

## Mixed Status - 混合状态

### 概念说明

当一个文档包含处于不同成熟度级别的多个部分时，该文档在顶层会被标记为 `Mixed` 状态，以提高清晰度和透明度。

### 使用场景

**示例：** 一个规范文档可能包含：
- Stable 级别的核心 API 定义
- Beta 级别的扩展功能
- Alpha 级别的实验性特性

在这种情况下，文档顶部会明确标注 `Mixed` 状态，并在各个部分分别标注其具体的成熟度级别。

### 最佳实践

对于 Mixed 状态的文档，用户应该：
1. 仔细检查所使用功能的具体成熟度级别
2. 根据各部分的状态评估其适用性
3. 特别关注非 Stable 部分的变更说明

## 规范要求总结

### MUST 级别要求（强制性）

1. **废弃组件的保留期限：** Deprecated 组件 **MUST remain in distributions** 至少两个次要版本或六个月，以较晚者为准
2. **移除版本通知：** Deprecated 组件 **MUST communicate the version they will be removed** - 必须明确告知将在哪个版本移除

### SHOULD 级别要求（强烈建议）

1. **开发中组件的使用限制：** Development 组件 **SHOULD NOT be used in production** - 不应在生产环境中使用
2. **无人维护组件的标记：** 无人维护组件的 issues 和 PRs **SHOULD be labeled as such** - 应被明确标记

### MAY 级别选项（可选）

1. **开发中组件的移除：** Development 组件 **MAY be removed without prior notice** - 可以在没有事先通知的情况下移除
2. **无人维护组件的废弃：** Unmaintained 组件在 6 个月后 **MAY be deprecated** - 可以被标记为废弃

## 版本演进路径

典型的组件成熟度演进路径：

```
Development → Alpha → Beta → Release Candidate → Stable
                                                    ↓
                                              Deprecated → (Removed)
```

或在缺乏维护的情况下：

```
Any Status → Unmaintained → Deprecated → (Removed)
```

## 实施指南

### 对于规范作者

1. 为每个文档和组件明确标注成熟度级别
2. 在引入破坏性变更前评估当前状态级别的限制
3. 及时更新状态标记，反映组件的实际成熟度
4. 对于 Mixed 状态文档，清楚标注每个部分的状态

### 对于实现者

1. 根据组件的成熟度级别决定是否在生产环境中使用
2. 密切关注 Alpha 和 Beta 级别组件的变更日志
3. 及时迁移 Deprecated 组件
4. 考虑参与维护 Unmaintained 组件

### 对于用户

1. 生产环境应优先使用 Stable 级别的组件
2. 对于 Beta 和 Release Candidate 组件，评估破坏性变更的风险
3. 避免依赖 Development 和 Alpha 级别的组件用于关键业务
4. 制定迁移计划应对 Deprecated 组件

## 参考文档

- **OTEP 0232**: OpenTelemetry Enhancement Proposal，定义了成熟度级别的治理规则
- **versioning-and-stability.md**: 详细说明 Stable 级别组件的版本控制和稳定性保证

## 术语表

| 英文术语 | 中文说明 |
|---------|---------|
| Development | 开发中 |
| Alpha | Alpha 测试版 |
| Beta | Beta 测试版 |
| Release Candidate | 候选发布版 |
| Stable | 稳定版 |
| Deprecated | 已弃用 |
| Unmaintained | 无人维护 |
| Mixed | 混合状态 |
| Breaking changes | 破坏性变更 |
| Backward compatibility | 向后兼容性 |
| Feature-complete | 功能完整 |
| Prior notice | 事先通知 |
| Code owner | 代码负责人 |
