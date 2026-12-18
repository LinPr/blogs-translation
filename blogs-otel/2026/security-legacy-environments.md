# 在遗留环境中应用 OpenTelemetry 安全实践

> 原文标题：Applying OpenTelemetry Security Practices in Legacy Environments
> 原文链接：<https://opentelemetry.io/blog/2026/security-legacy-environments/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 在制造业和其他遗留环境中日益受到关注，但传统系统引入现代可观测性实践面临独特的安全挑战
- 遗留和工业环境的约束从根本上改变了安全控制的应用位置和方式
- 核心挑战包括：无法修改或埋点的系统、设备生命周期长且补丁窗口有限、网络扁平或分段薄弱、敏感运营数据（非典型 PII）
- 在这些环境中，安全不是在所有地方应用理想控制，而是在遥测管道的正确位置放置控制，平衡可见性与风险

## 导读

随着各组织探索现代可观测性方法，OpenTelemetry 在制造业等遗留环境中的采用正在增加。然而，把这些实践应用到传统系统中会带来一组不同的安全挑战。遗留基础设施的约束从根本上改变了安全控制必须施加的位置与方式。（全文分 9 个小节展开。）

---

遗留与工业环境通常包括：

- 无法修改或无法插桩的系统
- 漫长的设备生命周期与有限的补丁窗口
- 扁平或弱分段网络
- 不属于典型 [PII](https://en.wikipedia.org/wiki/Personal_data) 的敏感运行数据

本文聚焦在这些环境中保障 OpenTelemetry 安全的不同之处，以及如何相应调整你的方法。

## 为什么遗留环境不同

在云原生系统中，安全指导假设：

- 服务可以被插桩
- 加密与认证可以在各处强制实施
- 系统可以定期打补丁

在遗留与工业环境中，这些假设通常不成立。

因此，安全不在于在所有地方施加理想控制，而在于 **在遥测管道的合适位置施加控制**，并在可见性与风险之间取得平衡。

> 💡 **译注**：Collector pipeline 通常由 receiver（接收）→ processor（处理）→ exporter（导出）组成；在遗留环境中，由于源头难以加固，processor 往往成为对敏感数据脱敏、过滤的唯一可用控制点。

## 遗留系统独有的安全挑战

### 系统无法被修改

许多工业系统无法运行 agent、不支持现代库，或根本无法改动。这意味着：

- 源端对现代 TLS 与认证的支持有限或不一致
- 无法用 SDK 直接插桩
- 依赖中介（Collector、bridge、日志管道）

当源系统无法强制现代控制时，更多安全负担转移到 Collector、中介系统与网络边界上。

### 网络分段弱或缺失

遗留环境的网络架构往往并非为现代可观测性设计。有些在扁平或共享网络上几乎不分段运行，另一些则依赖深度嵌套、混合遗留协议的网络。无论哪种，引入遥测采集都可能：

- 把新的摄入端点暴露给非预期的网段
- 允许对 Collector 或 bridge 的非预期横向访问
- 在此前隔离的区域间制造意外路径

在这些环境中，Collector 的放置与 Collector 的配置同等重要。请仔细评估 Collector 相对于网络边界、防火墙和协议网关的位置。

### 补丁受限与生命周期漫长

工业系统可能多年不升级。部署 Collector 的方式决定了你的补丁策略。常见有两种模型：

**Collector 作为外部 bridge（推荐）：**

Collector 运行在遗留系统边界之外（独立主机、VM 或容器），作为工业环境与可观测性后端之间的 bridge。此模型下：

- Collector 可独立于遗留系统打补丁和升级。
- 供应链安全问题可立即处理。
- 遗留系统保持不动且稳定。

**Collector 嵌入遗留环境内：**

Collector 与遗留系统并列或在其内部运行，受同一套变更控制与维护窗口约束。此模型下：

- 可能无法立即打补丁。
- 补偿性控制变得至关重要。
- 要为运行较旧 Collector 版本做打算，并监控 CVE 以评估披露与补丁之间空档的暴露。

如有可能，优先采用 bridge 模型。它提供了清晰的关注点分离，让遥测管道能在现代生命周期上维护，即便源系统不能。

当 bridge 模型不可行时，把焦点从打补丁转向 **遏制与缓解**：

- 把受影响组件从更广网络隔离。
- 限制进出 Collector 的网络访问。
- 禁用不必要的遥测路径与组件。
- 持续监控 CVE 公告并评估风险暴露。

### 这些环境中敏感数据形态不同

在制造业环境中，敏感数据通常包括：

- 生产流程与机器配置
- 资产标识与运行状态
- 厂级性能数据

遥测管道必须设计成避免把这些信息暴露到受控边界之外。

## 在约束下设计安全的遥测管道

当源系统无法被直接保护时，遥测管道就成为控制点。

关键设计原则：

- **约束摄入点**：避免广泛暴露 Collector 端点。绑定到特定接口并限制网络访问。

- **按来源信任级别分类数据**：按摄入方式区分遥测。例如，经未认证通道（如 UDP 多播）收到的数据应与经认证通道（如 mTLS）收到的数据区别对待。用 resource 属性或元数据为遥测打上摄入上下文标签，以便下游系统施加合适的信任与访问策略。

- **隔离桥接组件**：MQTT bridge、日志采集器或协议适配器应在受控网段运行，不应被直接访问。

- **最小化暴露组件**：遗留环境随系统演进可能积累不必要的组件。定期审计 Collector 配置，确保只启用当前可观测目标所需的 receiver 和 exporter，从而在补丁与升级不那么频繁的环境中减小攻击面。

- **优先在内部处理**：在可信环境内采集并转换遥测，再外部导出。在 Collector 层用 processor 过滤、脱敏或重塑数据，尽量减少跨网络边界的数据量与敏感度。

目标是把 OpenTelemetry Collector 视为 **受控边界**，而不只是数据路由器。这种做法与零信任式边界强制一致：访问与数据流被显式约束，而非因网络位置被假定为安全。

## 一种务实的遥测安全决策模型

下面的模型展示如何在遗留与工业环境中依据系统约束选择遥测方式并施加安全控制。

```mermaid
flowchart TD
    A[Legacy System] --> Q0{Is the system safety-critical or change-restricted?}

    Q0 -- Yes --> S1[Use low impact signals and passive monitoring]
    Q0 -- No --> Q1{Can the system be modified?}

    S1 --> Q1

    Q1 -- Yes --> C1[Use OTel SDK or auto instrumentation if supported]
    C1 --> C2[Apply source controls TLS auth and least privilege]

    Q1 -- No --> Q2{Does the system expose data?}

    Q2 -- Yes --> C3[Use OTel Collector receivers if available]

    Q2 -- No --> Q3{Are logs or files available?}

    Q3 -- Yes --> C4[Use the Collector filelog receiver and derive telemetry]

    Q3 -- No --> C5[Use external monitoring if permitted]
    C5 --> C6[Bridge signals into OTel Collector]

    C2 --> P1
    C3 --> P1
    C4 --> P1
    C6 --> P1

    P1[Apply Collector processors] --> P2{Is the data sensitive?}

    P2 -- Yes --> P3[Use redaction, filter, or transform processors]
    P2 -- No --> P4[Allow controlled telemetry]

    P3 --> E1
    P4 --> E1

    E1[Restrict Collector exposure] --> E2{Is network segmentation available?}

    E2 -- Yes --> E3[Place Collector in controlled network segment]
    E2 -- No --> E4[Bind endpoints narrowly and limit receivers]

    E3 --> X1
    E4 --> X1

    X1[Use Collector exporters]
    X1 --> X2[Export to observability backend]
```

## 处理敏感运行数据

OpenTelemetry 工具自身无法判定业务敏感度。这一责任在实施者身上。两条原则至关重要：

### 数据最小化

只采集服务于明确目的的遥测。在约束环境中：

- 除非必要，避免采集完整 payload
- 优先用聚合信号而非原始数据
- 定期审查采集的属性

### 清洗与转换

例如，视 Collector 发行版与版本而定，可使用 transform 或 redaction 等 processor 对标识符做哈希、移除敏感字段或强制允许列表。

```yaml
processors:
  transform/hash_user:
    trace_statements:
      - context: span
        statements:
          - set(attributes["user.hash"], SHA256(attributes["user.id"]))
          - delete_key(attributes, "user.id")
```

或强制严格的允许列表：

```yaml
processors:
  redaction/strict:
    allow_all_keys: false
    allowed_keys:
      - id
      - name
      - status
```

在遗留环境中，**在 Collector 处处理往往是唯一能控制数据的地方**。

## 减小攻击面

每个遥测组件都引入潜在风险。这在系统无法自卫时尤为重要。重点放在：

- 减少活跃的 receiver 与 exporter 数量
- 避免不必要的外部暴露
- 以最小权限运行 Collector
- 把入站流量限制在已知、可信来源

在这些环境中，**最小化遥测基础设施与暴露端点可减小攻击面**。

## 安全作为权衡

在现代系统中，目标常常是完整可观测性。在遗留环境中，这一目标必须与以下因素权衡：

- 系统稳定性
- 安全约束
- 对源系统有限的控制权

这带来不同心态：_安全不在于达到理想可观测性，而在于选择最安全的方式获取有用的可见性。_

## 结论

在运营技术与工业场景中，遥测变更也应对照安全、可靠性与变更控制要求评估，而不仅仅是网络安全目标。

OpenTelemetry 能为遗留与工业环境带来强大可观测性，但它改变了安全控制必须施加的位置与方式。团队不能依赖源端保护，而必须：

- 保护遥测管道本身
- 谨慎管理数据暴露
- 面向约束且不完美的系统做设计

通过这种做法，组织能在尊重传统环境现实的同时获得有意义的可见性。

## 延伸阅读与资源

- [OpenTelemetry 安全文档](https://opentelemetry.io/docs/security/)
- [OpenTelemetry CVE 列表](https://opentelemetry.io/docs/security/cve/)
- [Collector 配置最佳实践](https://opentelemetry.io/docs/security/config-best-practices/)
- [处理敏感数据](https://opentelemetry.io/docs/security/handling-sensitive-data/)
- [社区事件响应指南](https://opentelemetry.io/docs/security/security-response/)

---

## 总结

**关键结论**

- OpenTelemetry 在制造业和其他遗留环境中日益受到关注，但传统系统引入现代可观测性实践面临独特的安全挑战
- 遗留和工业环境的约束从根本上改变了安全控制的应用位置和方式
- 核心挑战包括：无法修改或埋点的系统、设备生命周期长且补丁窗口有限、网络扁平或分段薄弱、敏感运营数据（非典型 PII）

**行文脉络**

- 为什么遗留环境不同
- 遗留系统独有的安全挑战
- 在约束下设计安全的遥测管道
- 一种务实的遥测安全决策模型
- 处理敏感运行数据
- 减小攻击面
- 安全作为权衡
- 结论

*（本段由正文结构与核心要点自动整理。）*
