# TraceState 概率采样规范

> 原文: https://opentelemetry.io/docs/specs/otel/trace/tracestate-probability-sampling/

## 概述

一致性概率采样（Consistent Probability Sampling）是 OpenTelemetry 分布式追踪系统中的核心采样机制。该规范定义了如何在分布式系统中实现一致的、可预测的采样决策。

## 核心机制

一致性采样基于两个基本构建块：

### 1. 随机值 `R` (Randomness Value)

- **类型**: 56 位整数值
- **来源**:
  - **显式来源**: 通过 TraceState 的 `rv` 子键传播
  - **隐式来源**: TraceID 的尾部 7 字节（56 位）

**要求**: 使用隐式来源时，MUST 确保 TraceID 满足 W3C Trace Context Level 2 的随机性标志（random flag）。

### 2. 拒绝阈值 `T` (Rejection Threshold)

- **类型**: 56 位整数值
- **编码**: 通过 TraceState 的 `th` 子键传播
- **计算公式**:

```
T = (1 - Sampling_Probability) × 2^56
```

### 采样决策规则

```python
if R >= T:
    # 保留 span
else:
    # 丢弃 span
```

**示例**:
- 100% 采样率 → `T = 0`
- 1% 采样率 → `T ≈ 0xfd70a400000000` (去除尾部零后为 `fd70a4`)

## 定义

### 采样概率（Sampling Probability）

- **范围**: `2^-56` 到 `1`（包含边界）
- **约束**: 不定义零值；"永不采样"不属于概率采样的范畴
- **语义**: ~25% 的概率意味着约 25% 的 span 被保留

### 一致性采样决策（Consistent Sampling Decision）

**定义**: 如果在概率 `p1` 下做出了正向决策（保留），那么对于同一 trace 中的 span，在任何 `p2 >= p1` 的概率下 MUST 同样做出正向决策。

**重要性**: 这是实现分布式系统中采样一致性的核心保证。

### 拒绝阈值 `T` (56位)

**数学定义**:
```
T = (1 - Sampling_Probability) × 2^56
```

**特性**:
- 阈值越高，采样率越低
- 阈值为 0 表示 100% 采样
- 阈值接近 `2^56` 表示接近 0% 采样

### 随机值 `R` (56位)

**两种来源**:

1. **显式随机值**: 通过 TraceState `rv` 子键传播
   - 可以在 trace 的整个生命周期中保持一致
   - 由 root span 生成并传播

2. **隐式随机值**: TraceID 的最低有效 56 位
   - **前提条件**: MUST 设置 W3C Trace Context Level 2 的 random flag
   - 从 TraceID 派生，无需额外传播

## 采样阶段

OpenTelemetry 定义了两种采样阶段：

| 阶段 | 描述 | 时机 | 上下文 |
|---|---|---|---|
| **Parent/Child** | 父子采样 | span 生命周期内同步执行 | 基于活跃的 Context |
| **Downstream** | 下游采样 | span 完成后在收集管道中执行 | 基于历史 Context |

### 采样次数规则

- 一个完成的 span 被 Parent/Child sampler 采样 **恰好一次**
- 一个完成的 span 被 Downstream sampler 采样 **零次或多次**
- "前一个采样器"（previous sampler）指时间上在当前采样器之前执行的阶段

### 管道拓扑示例

```
root span → child span → child span
     ↓              ↓         ↓
frontend agent  backend agent
     ↓                 ↓
frontend gateway  backend gateway
     ↓                 ↓
         destination service
```

## 基础采样器（Parent/Child 阶段）

### 1. Root Sampler

**特性**:
- 在两个维度上做出第一个决策
- **唯一允许**修改显式 trace 随机值的采样器
- MUST 生成或使用随机值 `R`
- MUST 设置阈值 `T`

**实现要求**:
- MUST 在 TraceState 中编码 `rv` 和 `th` 值
- SHOULD 生成高质量的随机值

### 2. Parent-based Sampler

**行为**:
- 子 span 的阈值 MUST 与父 span 的阈值完全匹配
- MUST 传播父 span 的随机值
- MUST 传播父 span 的阈值

**异常处理**:
- 如果父 span 的阈值缺失或不一致，MUST 擦除输出的阈值值

### 3. Consistent Probability Sampler (例如 TraceIDRatio)

**特性**:
- 做出独立的采样决策
- 忽略父 span 的阈值
- 涵盖 always-on 和 always-off 场景

**配置**:
- 接受固定的采样概率参数
- 根据配置的概率计算阈值

## 下游采样器类型

### 1. Equalizing Downstream Sampler (均衡下游采样器)

**配置参数**:
- `T_d`: 配置的目标阈值
- `T_s`: span 的当前阈值

**决策逻辑**:

```python
if T_s > T_d:
    # 输出阈值保持为 T_s (不能降低阈值)
    outbound_threshold = T_s
    keep_span = True
elif R >= T_d:
    # 保留，输出阈值设为 T_d
    outbound_threshold = T_d
    keep_span = True
else:
    # 丢弃
    keep_span = False
```

**约束**: MUST NOT 降低阈值（降低阈值等同于追溯性地提高早期阶段的采样概率，会引入统计误差）。

### 2. Proportional Downstream Sampler (比例下游采样器)

**配置参数**:
- `p`: 配置的采样概率（0 到 1 之间）

**阈值计算**:

```python
T_o = ProbabilityToThreshold(p × ThresholdToProbability(T_s))
```

**决策逻辑**:

```python
if T_o < minimum_probability_threshold:
    # 低于最小概率阈值，丢弃
    keep_span = False
elif R >= T_o:
    # 保留，输出阈值设为 T_o
    outbound_threshold = T_o
    keep_span = True
else:
    # 丢弃
    keep_span = False
```

**语义**: 以指定的比例降低采样率，同时保持一致性。

## TraceState 要求

### 通用要求（所有修改阈值的阶段）

1. **重新编码要求**:
   - MUST 重新编码 OpenTelemetry TraceState 以维护正确的统计解释
   
2. **条件采样器约束**:
   - MUST NOT 基于随机值或依赖的随机源来条件化阈值
   - MAY 基于独立的随机源来条件化阈值

3. **未知采样概率处理**:
   - 采样概率未知的阶段（包括遇到无父阈值 context 的 parent-based sampler）MUST 在输出中擦除 `th` 值

4. **一致性检查**:
   - SHOULD 检查一致性：如果 sampled flag 与 `rv >= th` 不匹配，擦除阈值

5. **随机值传播**:
   - 如果使用了 `rv`，MUST 在输出的 TraceState 中设置相同的 `rv` 值

### Parent/Child 阶段阈值规则

**独立采样器（Root, AlwaysOn, TraceIDRatio）**:
- MUST 根据配置的概率编码固定阈值

**Parent-based 采样器**:
- MUST 传播输入的阈值，但需遵守以下规则：
  - 如果输入阈值明显不一致，擦除该值
  - 如果输入的 sampled threshold 缺失，确保输出中没有阈值

### Downstream 阶段阈值规则

**允许的操作**:
- MAY 提高（增加）阈值 — 等同于降低采样概率

**禁止的操作**:
- MUST NOT 降低阈值 — 降低阈值会"追溯性地提高早期阶段的采样概率"，引入统计误差

**原理**: 下游采样器只能进一步过滤数据，不能"恢复"已丢弃的数据。

## 关键术语

### Adjusted Count (调整计数)

**定义**: 采样概率的数学倒数（reciprocal）。

**公式**:
```
Adjusted Count = 1 / Sampling_Probability
```

**语义**: "一个项目应该被计数的期望次数"，以代表总体。

**应用**: Span-to-metrics 转换中，使用 adjusted count 来从追踪 span 派生指标。

**未定义情况**: 对于通过非概率采样获得的 span（sampled span 但没有 `th` 值），adjusted count 是未定义的。

### Head Sampling (头部采样)

**定义**: SDK 在 span 创建时做出的采样决策。

**扩展含义**: 也用于描述所有基于父 span 的分布式配置。

### Tail Sampling (尾部采样)

**定义**: 涉及下游采样器的场景。

**常见用法**: 通常指在组装完整 trace 的所有 span 后，基于整个 trace 的决策。

### Span-to-Metrics

**定义**: 使用 adjusted count 从追踪 span 派生指标的过程。

**要求**: 仅适用于通过概率采样获得的 span（具有有效的 `th` 值）。

## 算法（Python3 参考实现）

### 1. 概率转阈值字符串（带精度）

```python
def probability_to_threshold_with_precision(probability, precision):
    if probability == 1:
        return "0"
    
    # 使用 frexp 提取指数，调整精度
    _, exp = math.frexp(probability)
    precision = max(1, min(12, precision + exp // -4))
    
    # 计算拒绝概率
    rejection_prob = 2 - probability
    rejection_prob += math.ldexp(0.5, -4 * precision)
    
    if rejection_prob >= 2.0:
        digits = "fffffffffffff"
    else:
        hex_str = rejection_prob.hex()
        digits = hex_str[4:][:-3]
    
    assert len(digits) == 13
    return digits[:precision].rstrip('0')
```

**精度要求**:
- SDK SHOULD 默认使用 4 位十六进制精度
- 精度调整使用 `math.frexp` 在接近零时应用有效数字

### 2. 整数阈值转 TraceState `th` 编码

```python
if tvalue == 0:
    add_otel_trace_state('th:0')
else:
    h = hex(tvalue).rstrip('0')
    add_otel_trace_state('th:' + h[2:])
```

**编码规则**:
- 阈值为 0 时，直接编码为 `th:0`
- 非零阈值转为十六进制，去除尾部零和 `0x` 前缀

### 3. 采样决策（64位整数）

```python
shouldSample = (randomness >= threshold)
```

**简单而高效**: 单次比较即可做出采样决策。

### 4. 阈值转概率

```python
maxth = 0x100_0000_0000_0000  # 2^56
prob = float(maxth - threshold) / maxth
```

**用途**: 从 TraceState 中的阈值恢复原始采样概率。

### 5. 阈值转 Adjusted Count

```python
maxth = 0x100_0000_0000_0000  # 2^56
adjCount = maxth / float(maxth - threshold)
```

**用途**: 计算用于 span-to-metrics 的权重。

## 精度表（precision=4）

| 1-in-N | Threshold (p=4) | 实际概率 | Adjusted Count |
|---|---|---|---|
| 1 | `0` | 1.0 | 1 |
| 2 | `8` | 0.5 | 2 |
| 10 | `e666` | ≈0.100006 | ≈9.9994 |
| 100 | `fd70a` | ≈0.010000 | ≈99.998 |
| 1000 | `ffbe77` | ≈0.000999987 | ≈1000.01 |
| 10000 | `fff9724` | ≈0.000100002 | ≈9999.83 |

**观察**:
- 精度为 4 时，adjusted count 的误差在合理范围内
- 更高的采样率（1-in-N 中的 N 较小）具有更高的相对精度

## 数值约束总结

| 参数 | 值 |
|---|---|
| 随机值位数 | 56 bits |
| 阈值位数 | 56 bits |
| 最小采样概率 | 2^-56 |
| 最大阈值整数 | 2^56 - 1 |
| SDK 默认精度 | 4 位十六进制 |
| 最大精度（IEEE 754 double） | 13 位十六进制 |

## 迁移指南

### 背景

原始的 `TraceIdRatioBased` sampler 行为未被明确规定，现在正在被修正以符合本规范。

### 迁移建议

1. **过渡期使用**:
   - 用户 SHOULD 继续仅对 root span 使用 TraceIdRatioBased（配合 ParentBased）
   - 持续使用直到系统中的所有 SDK 都支持 W3C Trace Context Level 2

2. **升级验证**:
   - 验证方法：检查系统中的所有 span 在 Span flags 中是否设置了 Trace random flag
   - MUST 确保所有 SDK 都已更新到支持的版本

3. **兼容性警告**:
   - 更新后的 TraceIdRatioBased sampler SHOULD 在第一次对未设置 Trace random flag 的 Context 假定 TraceID 随机性时发出警告
   - 警告内容应明确指出 TraceID 随机性假设和潜在的不一致性风险

### 升级路径

```
阶段 1: 评估
├─ 审计当前系统中的所有 SDK 版本
├─ 检查是否支持 W3C Trace Context Level 2
└─ 评估迁移影响范围

阶段 2: 渐进式升级
├─ 优先升级 root span 生成者
├─ 逐步升级下游服务
└─ 监控 random flag 设置情况

阶段 3: 验证
├─ 确认所有 span 都设置了 random flag
├─ 检查采样一致性
└─ 验证统计准确性
```

## 实现注意事项

### 随机值生成

**Root Sampler 要求**:
- MUST 使用密码学安全的随机数生成器（CSRNG）或等效的高质量随机源
- SHOULD 使用操作系统提供的随机源（如 `/dev/urandom`, `getrandom()`, `CryptGenRandom()`）

### TraceState 操作

**编码最佳实践**:
```python
# 示例：正确的 TraceState 更新
def update_tracestate(original_tracestate, rv, th):
    # 1. 解析现有 TraceState
    entries = parse_tracestate(original_tracestate)
    
    # 2. 更新 otel 条目
    otel_entry = entries.get('otel', {})
    otel_entry['rv'] = rv
    otel_entry['th'] = th
    entries['otel'] = otel_entry
    
    # 3. 重新编码
    return encode_tracestate(entries)
```

### 性能考虑

**优化建议**:
1. **预计算阈值**: 对于固定采样率，预先计算阈值并缓存
2. **快速路径**: 100% 采样（`th=0`）和 0% 采样（无阈值）应该有快速路径
3. **避免浮点运算**: 在采样决策中使用整数比较

### 错误处理

**常见错误场景**:

1. **TraceState 解析失败**:
   ```python
   try:
       th = parse_threshold(tracestate)
   except ParseError:
       # 擦除阈值，继续处理
       th = None
   ```

2. **阈值不一致**:
   ```python
   if sampled and (rv < th):
       # 不一致：sampled flag 为 true 但 rv < th
       # 擦除阈值
       th = None
   ```

3. **缺失 random flag**:
   ```python
   if not trace_flags.random and using_traceid_for_rv:
       log_warning("Assuming TraceID randomness without random flag")
   ```

## 最佳实践

### 1. 选择合适的采样器

**Root Span**:
- 使用 TraceIdRatioBased（配合 ParentBased）作为默认选择
- 对于高吞吐量系统，考虑使用固定采样率

**Child Span**:
- 始终使用 ParentBased sampler 以保持一致性
- 除非有明确的业务需求，否则不要覆盖父 span 的采样决策

**Downstream**:
- 使用 Equalizing sampler 进行统一的采样率控制
- 使用 Proportional sampler 进行成本优化

### 2. 监控和调优

**关键指标**:
- 实际采样率 vs 配置采样率
- Adjusted count 分布
- 采样一致性违规次数

**调优建议**:
```python
# 示例：自适应采样率调整
def adjust_sampling_rate(current_rate, target_throughput, actual_throughput):
    ratio = target_throughput / actual_throughput
    new_rate = current_rate * ratio
    # 限制调整幅度
    new_rate = max(0.0001, min(1.0, new_rate))
    return new_rate
```

### 3. 多阶段采样策略

**典型配置**:
```yaml
# SDK 层（Head Sampling）
sdk:
  sampler: ParentBased(root=TraceIdRatioBased(0.1))
  
# Gateway 层（Downstream Sampling）
gateway:
  sampler: Equalizing(threshold=0.01)
  
# Backend 层（进一步过滤）
backend:
  sampler: Proportional(probability=0.5)
```

**效果**: 初始 10% → Gateway 1% → Backend 0.5%

## 常见问题

### Q1: 为什么不能降低阈值？

**答**: 降低阈值等同于追溯性地提高早期阶段的采样概率，这会破坏统计假设。例如：

```
假设 Root 采样率 10% (T=0xe666...)
如果 Downstream 降低阈值到 20% (T=0xcccc...)
则某些在 Root 阶段被丢弃的 span（R < 0xe666 但 R >= 0xcccc）
会在 Downstream 被"错误地"认为应该保留
但这些 span 根本不存在于管道中
```

### Q2: 何时使用显式 `rv` vs 隐式 TraceID？

**答**:
- **显式 `rv`**: 当 TraceID 不保证随机性时（例如，用户自定义 TraceID 生成）
- **隐式 TraceID**: 当所有系统都支持 W3C Trace Context Level 2 且 TraceID 是随机生成的

### Q3: Adjusted count 如何用于指标？

**答**: 在 span-to-metrics 转换中，每个 span 应该被计数为 adjusted count 次：

```python
# 示例：从 span 生成 latency metric
def span_to_metric(span):
    th = parse_threshold(span.tracestate)
    prob = threshold_to_probability(th)
    adjusted_count = 1 / prob
    
    # 每个 span 贡献 adjusted_count 次
    metric = {
        'latency': span.duration,
        'weight': adjusted_count
    }
    return metric
```

### Q4: 如何处理采样率变化？

**答**: 采样率变化应该：
1. 仅在 Root sampler 配置中修改
2. 逐步推出以避免突然的流量变化
3. 监控实际效果并相应调整

```python
# 示例：渐进式采样率变化
def gradual_rate_change(current_rate, target_rate, step=0.01):
    if abs(target_rate - current_rate) < step:
        return target_rate
    elif target_rate > current_rate:
        return current_rate + step
    else:
        return current_rate - step
```

## 总结

OpenTelemetry TraceState 概率采样规范提供了一个强大而灵活的框架，用于在分布式系统中实现一致的采样决策。关键要点：

1. **一致性保证**: 通过随机值和阈值机制确保分布式系统中的采样决策一致性
2. **可扩展性**: 支持多阶段采样，从 SDK 层到下游处理管道
3. **统计准确性**: 通过 adjusted count 确保从采样数据中派生的指标具有统计代表性
4. **向后兼容**: 提供清晰的迁移路径和兼容性指南

实现者 MUST 严格遵守本规范中的 MUST/SHOULD/MAY 要求，以确保系统间的互操作性和采样结果的正确性。
