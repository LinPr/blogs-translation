# 公告：Elastic Common Schema（ECS）与 OpenTelemetry 语义约定的融合

> 原文标题：Announcing the Elastic Common Schema (ECS) and OpenTelemetry Semantic Convention Convergence
> 原文链接：https://opentelemetry.io/blog/2023/ecs-otel-semconv-convergence/
> 发布日期：2023-04-05

---

## 核心要点

- 目标是将两者合并为由 OpenTelemetry 维护的单一开放模式，使 OpenTelemetry 语义约定成为 ECS 的真正继任者
- 双方将成立专门的工作组，由 Elastic 和 OpenTelemetry 的领域专家共同推进，欢迎对数据模式和语义约定充满热情的专家加入
- 资源属性：描述产生遥测数据的实体（容器、主机、K8s pod 等）
- 向后兼容：需确保现有用户平滑迁移
- 通用属性：如 service.name、service.version
- Span 属性：描述 trace span 的属性（http.method、db.system）

## 导读

今天，我们非常高兴地与 [Elastic](https://www.elastic.co/) 共同宣布 [Elastic Common Schema](https://www.elastic.co/guide/en/ecs/current/ecs-reference.html)（ECS）与 [OpenTelemetry 语义约定][OpenTelemetry Semantic Conventions] 的未来规划。（全文分 1 个小节展开。）

---

目标是把 ECS 和 OTel 语义约定融合为一个由 OpenTelemetry 维护的开放 schema，使 OpenTelemetry 语义约定真正成为 Elastic Common Schema 的继任者。OpenTelemetry 同样希望促进可观测性与安全领域的融合。我们相信这次 schema 合并会为开源社区带来巨大价值，因为：

- ECS 在日志、指标、traces 和安全事件 schema 方面有多年成功经验，对常见问题域有出色覆盖。
- ECS 为安全领域字段提供了 schema，这是遥测的一个重要方面。
- 把两个独立标准融合为一个统一标准，有助于推动生态（如插桩库、工具和消费体验）发展，使遥测数据的生产者和消费者都受益。
- 这项联合工作能汇聚来自日志、分布式追踪、指标和安全事件领域的专家。由此，我们期望在可观测性的不同支柱（pillar）与安全事件之间拥有更一致的信号（signal）。

> 💡 **译注**：信号（Signal）指 traces、metrics、logs、profiles 等遥测数据的类别；OpenTelemetry 语义约定（Semantic Conventions / SemConv）则规定了这些信号中属性（attribute）的命名与取值规范。

Elastic 和 OpenTelemetry 社区都明白，把两个被广泛使用的标准融合为一个统一 schema 并实现平滑过渡，对用户至关重要。为此将成立一个专门的 OpenTelemetry 语义约定工作组，由 Elastic 和 OpenTelemetry 双方的领域专家共同参与。我们也欢迎对数据 schema 和语义约定有热情的领域专家加入。如果你有兴趣贡献，请加入我们的 [OTel 语义约定工作组](https://github.com/open-telemetry/community#specification-sigs)，并在我们的 [Slack 频道](https://cloud-native.slack.com/archives/C041APFBYQP)参与讨论。

## 参考资料

- [Elastic 的公告][Announcement from Elastic]
- [OpenTelemetry 语义约定][OpenTelemetry Semantic Conventions]
- [OTEP 199：将 Elastic Common Schema 与 OpenTelemetry 语义约定合并][]
- [OTEP Issue 197：提案：在 OpenTelemetry 中支持 Elastic Common Schema (ECS)][]
- [OTEP Pull Request 199：在 OpenTelemetry 中支持 Elastic Common Schema][]
- [OTEP Pull Request 222：在 OpenTelemetry 中支持 Elastic Common Schema (ECS)][]

[Announcement from Elastic]:
  https://elastic.co/blog/ecs-elastic-common-schema-otel-opentelemetry-announcement
[OpenTelemetry Semantic Conventions]: /docs/concepts/semantic-conventions/
[OTEP 199: Merge Elastic Common Schema with OpenTelemetry Semantic Conventions]:
  https://github.com/open-telemetry/oteps/blob/d02a3e2e75dc934fb38c5db88eb41fbe85730af4/text/0199-support-elastic-common-schema-in-opentelemetry.md
[OTEP Issue 197: Proposal: Add support for Elastic Common Schema (ECS) in OpenTelemetry]:
  https://github.com/open-telemetry/oteps/issues/197
[OTEP Pull Request 199: Support Elastic Common Schema in OpenTelemetry]:
  https://github.com/open-telemetry/oteps/pull/199
[OTEP Pull Request 222: Support Elastic Common Schema (ECS) in OpenTelemetry]:
  https://github.com/open-telemetry/oteps/pull/222

---

## 总结

**关键结论**

- 目标是将两者合并为由 OpenTelemetry 维护的单一开放模式，使 OpenTelemetry 语义约定成为 ECS 的真正继任者
- 双方将成立专门的工作组，由 Elastic 和 OpenTelemetry 的领域专家共同推进，欢迎对数据模式和语义约定充满热情的专家加入
- 资源属性：描述产生遥测数据的实体（容器、主机、K8s pod 等）

**行文脉络**

- 参考资料

*（本段由正文结构与核心要点自动整理。）*
