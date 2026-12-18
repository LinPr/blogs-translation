# 一个小小环境变量的旅程

> 原文标题：The Voyage of a Small Environment Variable
> 原文链接：<https://opentelemetry.io/blog/2026/spring-boot-declarative-config/>
> 发布日期：文中未注明

---

## 核心要点

- Spring 的属性解析器自动处理 profile、占位符替换、命令行覆盖等，使得 OpenTelemetry 配置与 Spring 生态无缝集成
- 与环境变量（扁平键值对）相比，声明式配置是树状结构，支持嵌套、多实例、任意组合
- 在 Agent 的独立 YAML 中，环境变量不会自动映射到 YAML 路径，必须显式用 ${VAR} 引用
- 只能配置固定的内置选项（如 OTEL_TRACES_SAMPLER、OTEL_EXPORTER_OTLP_）
- 需要编写 @Bean（Starter）或扩展 JAR（Agent）来突破限制

## 导读

OpenTelemetry [Spring Boot starter](https://opentelemetry.io/docs/zero-code/java/spring-boot-starter/) 从 2.26.0 版本起支持声明式配置——也就是 [Java agent 在 2025 年底引入](https://opentelemetry.io/blog/2025/declarative-config/)的那套 YAML schema，如今内嵌进 `application.yaml`。这篇文章追踪 `OTEL_SERVICE_NAME=petclinic` 这个环境变量在新世界里做了什么，以及接缝在哪里。（全文分 9 个小节展开。）

---

> [!TIP] 时间紧？
>
> 直接跳到 [Spring Boot starter 声明式配置文档](https://opentelemetry.io/docs/zero-code/java/spring-boot-starter/declarative-configuration/)，把你的 `application.properties` 粘到[交互式转换器](https://opentelemetry.io/docs/zero-code/java/spring-boot-starter/declarative-configuration/#convert-your-existing-configuration)里，或在 [Ecosystem Explorer](https://explorer.opentelemetry.io/java-agent/configuration/builder) 里选好 SDK 配置并把目标设为 Spring Boot starter。等有空喝杯咖啡再回来看故事。

多年来，环境变量（以及它们的 JVM `-D` 表亲）是配置 OpenTelemetry SDK 的唯一方式：每个 exporter、每个 sampler、每个要采集的 header，都以一长串 `OTEL_*` 变量的扁平列表来表达。

自 OpenTelemetry Spring Boot starter 2.26.0 起，这份列表有了一个新伙伴。SDK 的[声明式配置 schema](https://opentelemetry.io/docs/languages/sdk-configuration/declarative-configuration/) 是一棵 YAML 树，能按 SDK 实际运行的形状描述整条遥测管道（每个 processor、每个 exporter、每个嵌套选项）。

过去环境变量说不出口的事，Spring starter 用户得写一个 `@Bean`。Java agent 用户则得写一整个[扩展](https://opentelemetry.io/docs/zero-code/java/agent/extensions/)，单独打包成 jar 与 agent 一起发布——这门槛相当高。

有了这些新变更，schema 搬进了你的 `application.yaml`，统一收在一个 `otel:` key 下。环境变量仍可用，但作用范围变窄了：`OTEL_SERVICE_NAME` 会落地为一条 resource 属性，因为有一个 service-name detector 在启动时读取它；而你在 YAML 里写的任何 `${VAR:default}` 占位符，都会按名字把对应环境变量拉进来。除此之外，YAML 是唯一的真相来源。

> 💡 **译注**：声明式配置用一棵 YAML 树统一描述 Collector/SDK 的 pipeline（receiver → processor → exporter）；Resource（资源）是描述被观测实体（服务名、版本等）的属性集合；Detector 是在启动时自动探测 resource 属性的组件。

## 你 YAML 文件里的 YAML 文件

```yaml
otel:
  file_format: '1.0'

  resource:
    attributes:
      - name: service.name
        value: petclinic

  tracer_provider:
    processors:
      - batch:
          exporter:
            otlp_http:
              endpoint: ${OTEL_EXPORTER_OTLP_TRACES_ENDPOINT:http://localhost:4318/v1/traces}
```

`otel:` 下的这块内容是 OpenTelemetry SDK schema（processor 列表，每个 processor 持有一个 exporter，每个 exporter 持有自己的配置），它内嵌在 Spring 的 `application.yaml` 里。`otel.file_format` 的存在就是开关：它之下的所有内容都按 SDK schema 解析，Spring 无需知道其中任何字段的含义。

## 单靠环境变量翻不过的墙

环境变量覆盖的是一份固定的内置选项清单：通过 `OTEL_TRACES_SAMPLER` 选[一组固定的 sampler](https://opentelemetry.io/docs/languages/sdk-configuration/general/#otel_traces_sampler)，通过 `OTEL_EXPORTER_OTLP_*` 配置标准 OTLP exporter，以及常见的信号开关 flag。这份目录之外的一切（自定义 rule-based sampler、调试管道上的第二个 OTLP exporter、baggage processor、SDK 暴露的任何嵌套选项）都落在环境变量模型之外。声明式配置解锁了树结构的其余部分。

starter 文档页里有一个大多数团队第一天就需要的小例子：[把 actuator endpoint 排除出 tracing](https://opentelemetry.io/docs/zero-code/java/spring-boot-starter/programmatic-configuration/#exclude-actuator-endpoints-from-tracing)。以前这要通过一个 `@Configuration` 类完成：

```java
@Configuration
public class FilterPaths {
  @Bean
  public AutoConfigurationCustomizerProvider otelCustomizer() {
    return p ->
        p.addSamplerCustomizer(
            (fallback, config) ->
                RuleBasedRoutingSampler.builder(SpanKind.SERVER, fallback)
                    .drop(UrlAttributes.URL_PATH, "^/actuator")
                    .build());
  }
}
```

今天它只是 `application.yaml` 里的一段 YAML：

```yaml
otel:
  tracer_provider:
    sampler:
      parent_based:
        root:
          rule_based_routing:
            fallback_sampler:
              always_on:
            span_kind: SERVER
            rules:
              - action: DROP
                attribute: url.path
                pattern: /actuator.*
```

两种写法跑的是同一段 Java 代码——agent 和 starter 早就打包了 `opentelemetry-samplers` contrib jar。改变的是谁来写这些接线。

> [!NOTE] 一种替代方案：可组合的 rule-based sampler
>
> schema 也有可组合的 rule-based sampler（在[配置类型参考](https://opentelemetry.io/docs/specs/otel-config/types/)里位于 `composite/development.rule_based`），用更丰富的规则语法达到同样目的：带 includes/excludes 的属性模式、多条件匹配、span-kind 过滤、父状态、任意嵌套组合。上面的例子继续用 `rule_based_routing`，是因为 OTel Java 长期推荐用这个 sampler 处理该问题，而 `composite/development` 路径仍带 `*/development` 后缀，直到可组合 schema 稳定。SDK 配置仓库里有一个可运行的[示例](https://github.com/open-telemetry/opentelemetry-configuration/blob/v1.0.0/snippets/Sampler_rule_based_kitchen_sink.yaml#L10-L53)。

本文余下部分跟随 `OTEL_SERVICE_NAME` 走过它进入 SDK 的三个阶段。

## 第一阶段：抵达 Spring 的 property 栈

Spring 的 property loader 会把应用看到的所有来源——`application.yaml`、每个激活 profile 的 overlay、JVM `-D` flag、`--key=value` 命令行参数、环境变量——堆叠成一个可统一寻址的 property 空间。`OTEL_SERVICE_NAME` 与 `SERVER_PORT`、`SPRING_PROFILES_ACTIVE` 一起住在这个栈里。Spring 并不知道哪些属于 OpenTelemetry，那是 starter 在最后一站要做的事。

> [!NOTE] Spring 如何悄悄把环境变量与 YAML key 对齐
>
> Spring 把每个 property 暴露在一个规范、小写、以点分隔的名字下。同一个 property 可以来自多种来源，每种来源写法都不同：
>
> | 来源               | 写法                            |
> | ------------------ | ------------------------------- |
> | 环境变量           | `OTEL_SERVICE_NAME=petclinic`   |
> | 系统属性           | `-Dotel.service.name=petclinic` |
> | 命令行             | `--otel.service.name=petclinic` |
> | `application.yaml` | `otel.service.name: petclinic`  |
>
> Spring 在它们之间用“小写、`_` 变 `.`”之类的规则翻译。starter 完全不需要知道你用的是哪一种。
>
> 这是 Spring 独有的超能力。OpenTelemetry SDK 自身不会把环境变量自动映射到 YAML 路径；这在 schema 设计期间讨论过，因过于复杂而被否决。所以在 agent 的独立 YAML 里，你无法通过设置 `OTEL_SERVICE_NAME` 让它落到树中的 `service.name`。starter 能免费得到这一点，是因为做映射的是 Spring，而不是 SDK。

```mermaid
flowchart LR
  S["Spring resolves<br/>all properties"] --> W["starter walks otel.* keys"]
  W --> SEAM{"key sits under<br/>a list index?"}
  SEAM -- no --> OUT["un-flatten the whole map<br/>→ Jackson (once)<br/>→ SDK model"]
  SEAM -- yes --> RE["recompute env-var name<br/>re-read environment"]
  RE --> OUT
```

_starter 遍历 Spring 暴露的每个 property，挑出 `otel.*` 开头的 key，把组装好的 map 一次性交给 Jackson——对整棵树只做一次，而不是每个元素一次。图中的菱形就是本文要讲的接缝：对位于列表索引之下的 key，要多走一步，下一阶段会解释。_

## 第二阶段：差点被 Spring 丢掉的环境变量

大多数 `otel.*` 环境变量都很轻巧。但下面这条不是：

```bash
OTEL_TRACER_PROVIDER_PROCESSORS_0_BATCH_EXPORTER_OTLP_HTTP_ENDPOINT=http://collector:4318/v1/traces
```

它能通过，仅仅是因为 starter 内部十六行代码会按名字去找它。上面图里那个菱形就是它所在的地方。

> [!NOTE] 为什么 starter 要遍历每个 property 来源
>
> 按名字向 Spring 索要这个 property 会正常返回这个值。Spring 的 relaxed binding 早就知道 `OTEL_..._ENDPOINT` 是 `otel....endpoint` 的另一种写法，包括方括号也照办。
>
> “我有一棵配置树”这种场景，Spring 的常见做法是用 [`@ConfigurationProperties`](https://docs.spring.io/spring-boot/reference/features/external-config.html#features.external-config.typesafe-configuration-properties) 类：声明一个形状与配置树一致的 Java POJO，标注属性前缀，Spring 会把所有来源绑定上去。OTel SDK schema 是横跨众多多态层级的数百个属性（每种 exporter、每种 sampler、每种 processor 类型），从一个仍在演进的 YAML schema[生成](https://opentelemetry.io/docs/languages/sdk-configuration/declarative-configuration/)而来。手写 POJO 树去镜像它，会成为第二个真相来源，永远落后于第一个。最优解是从 schema _生成_ POJO（SDK 的 DC schema 加上尚不存在的 `distribution.*` 和 `instrumentation/development.*` 子树 schema）；同一份生成的描述也能驱动 Spring 用于 IDE 补全的 JSON metadata。Java 插桩团队在 [opentelemetry-java-instrumentation#14083](https://github.com/open-telemetry/opentelemetry-java-instrumentation/issues/14083) 把它列为未来改进。
>
> 于是 starter 做了一件 Spring 罕见的事：直接遍历每个 `PropertySource`，收集以 `otel.` 开头的 key。这次遍历会看到 YAML 来源里带方括号的名字（`otel.tracer_provider.processors[0]...`），也会看到环境变量来源里带下划线的名字（`OTEL_TRACER_..._ENDPOINT`）；Spring 的重命名只发生在你 _解析_ property 时，而不是你 _列举_ property 时。随后 Jackson 把收集到的 key 绑定到 _生成的_ 配置模型上，它始终与线上 schema 一致。
>
> [`EmbeddedConfigFile`](https://github.com/open-telemetry/opentelemetry-java-instrumentation/blob/v2.29.0/instrumentation/spring/spring-boot-autoconfigure/src/main/java/io/opentelemetry/instrumentation/spring/autoconfigure/EmbeddedConfigFile.java#L66-L82) 里的十六行代码，弥合了两种命名约定之间的缝隙。对每个含 `[N]` 方括号的 `otel.*` key，starter 会从 property 名重建环境变量名，再直接问 Spring。

## 第三阶段：两个 substituter，一种语法

`application.yaml` 和 SDK 的独立 YAML 都用 `${...}` 占位符。它们意思几乎一样，但不完全相同。Spring 能顺畅解析链式 fallback，例如 `${OTEL_EXPORTER_OTLP_TRACES_ENDPOINT:${OTEL_EXPORTER_OTLP_ENDPOINT:http://localhost:4318}}/v1/traces`：它会把外层占位符追到内层，让你优先用信号特定的覆盖，回退到通用覆盖，最后落到一个字面值。SDK 的 substituter 是单次非递归的正则替换；同样的表达式在 `otel-config.yaml` 里无法解析。

```mermaid
flowchart LR
  subgraph STARTER["application.yaml — starter"]
    direction TB
    S1["&dollar;{VAR:default}<br/>&dollar;{VAR}"] --> S2[Spring resolver]
    S2 --> S3["reads:<br/>env, sys props, args,<br/>profiles, all yaml"]
  end
  subgraph AGENT["otel-config.yaml — agent"]
    direction TB
    A1["&dollar;{VAR:-default}<br/>&dollar;{VAR}<br/>&dollar;{env:VAR:-default}<br/>&dollar;{sys:property:-default}"] --> A2[SDK resolver]
    A2 --> A3["reads:<br/>env vars + system properties"]
  end
  STARTER --> MODEL[same SDK model]
  AGENT --> MODEL
```

> [!NOTE] 同一种 dollar-brace，两个 substituter
>
> 在 `application.yaml` 内，Spring 从它知道的所有 property 来源解析 `${VAR:default}`（单冒号）：环境变量、系统属性、profile、命令行参数、外部配置服务器。SDK 的独立 YAML 用 `${VAR:-default}`（双冒号带横线），且仅从进程环境变量和 JVM 系统属性解析。在 starter 里，SDK substituter 永远不会运行；当 starter 读取值时，Spring 早已完成解析。

这也解释了为什么所有 Spring 原生的配置技巧（profile、命令行 `--key=value`、`@Value` 式外部化，甚至外部配置服务器）对 OTel 配置都能透明地工作。starter 自己没有实现其中任何一个。Spring 的 resolver 实现了，starter 只是读取 property。

最大的实际后果是：在 starter 里，任何与 YAML 叶子节点处于同一规范 key 路径的环境变量，都会自动覆盖该叶子节点——无需额外接线。agent 的独立 YAML 做不到。在 agent 那边，环境变量覆盖必须事先以 `${VAR}` 占位符写进 YAML，否则什么也不会发生。

> [!NOTE] 示例：用环境变量覆盖 YAML 叶子
>
> 在 starter 里，启动时这样设置即可，YAML 里无需改动任何其他：
>
> ```bash
> OTEL_TRACER_PROVIDER_PROCESSORS_0_BATCH_EXPORTER_OTLP_HTTP_ENDPOINT=\
>   http://prod-collector:4318/v1/traces
> ```
>
> `application.yaml` 里为这个 endpoint 写的任何值，都会被替换。
>
> 在 agent 里，你得先在 YAML 里写 `${MY_ENDPOINT:-http://...}`，再在启动时设置 `MY_ENDPOINT`。生产环境里的容器，在 starter 这边落地更柔和。

## 到达：SDK 真正启动时看到的解析后树

到 SDK 启动时，每个 `otel.*` 值都已被解析、relaxed、归一化，并与其他值合并成一张扁平 map。starter 把这张 map 重新 un-flatten 成 SDK 期望的树，交给 Jackson，Jackson 产出 SDK 启动所用的 `OpenTelemetryConfigurationModel`。无论哪个值是谁写的——yaml、环境变量、profile overlay、命令行参数——SDK 看到的都只是解析后的结果。

```mermaid
flowchart TD
  A[application.yaml] --> S
  B[application-prod.yaml] --> S
  C[env vars] --> S
  D[JVM system properties] --> S
  E[command-line args] --> S
  S["Spring property loader<br/>+ &dollar;{VAR} resolution"] --> F["flat property map<br/>otel.foo.bar[0].baz = ..."]
  F --> X["starter: EmbeddedConfigFile<br/>walks otel.* keys, un-flattens"]
  X --> J[Jackson → OpenTelemetryConfigurationModel]
  J --> SDK[SDK runtime]
```

_Spring 守住前门。SDK 永远看不到原始 `${VAR}`、profile 名或 property 文件，只看到一棵在启动时一次性交付的、已完全解析的树。_

## 为什么“experimental”恰恰是现在就试声明式配置的最好理由

声明式配置是 OpenTelemetry 在各语言间正收敛到的 schema。它尚未完成。Spring Boot starter 对它的支持被标记为 experimental，正是因为它还没在足够多的真实应用里跑过，不知道该收紧哪些边角。

这不是警告，这是邀请。在 schema 冻结之前，把声明式配置塞进真实的 `application.yaml` 看看哪里会断掉，正是杠杆最高的时刻。你踩到的摩擦，会塑造最终落地的 schema。

## 60 秒上手

两个起点，都已就绪：

- **你已经有 `application.properties`？** 把它粘到文档页的[交互式转换器](https://opentelemetry.io/docs/zero-code/java/spring-boot-starter/declarative-configuration/#convert-your-existing-configuration)里。出来的 YAML 可直接丢进 `application.yaml`。
- **全新项目？** [OpenTelemetry Ecosystem Explorer](https://explorer.opentelemetry.io/java-agent/configuration/builder) 可交互式生成声明式配置 YAML：选好 exporter、sampler、插桩，复制结果。新的 Spring Boot starter 目标模式会把输出包到 `otel:` 下，并使用正确的 `distribution.spring_starter.*` key。

## 注意事项

- **Spring Boot 3.5+ 上必须做依赖管理。** Spring Boot 3.5 自带一份 OpenTelemetry 版本钉，与 starter 所需的版本冲突。请在 `dependencyManagement` 里导入 OTel 插桩 BOM（见[文档](https://opentelemetry.io/docs/zero-code/java/spring-boot-starter/getting-started/#dependency-management)）。否则启动时会看到 `NoClassDefFoundError: io/opentelemetry/common/ComponentLoader`。
- **时长以毫秒为单位，写成数字。** 用 `5000`，不要用 `5s`。
- **编程式自定义的形状变了。** `AutoConfigurationCustomizerProvider` 被 `DeclarativeConfigurationCustomizerProvider` 取代；SDK 组件通过 `ComponentProvider` API 接入。[agent 扩展 API 文档](https://opentelemetry.io/docs/zero-code/java/agent/declarative-configuration/#extension-api)同样适用于 starter。

如果你在把真实应用迁移到这套方案时遇到问题，请提 issue：代码问题到 [opentelemetry-java-instrumentation](https://github.com/open-telemetry/opentelemetry-java-instrumentation/issues)，文档问题到 [opentelemetry.io](https://github.com/open-telemetry/opentelemetry.io/issues)。

---

## 总结

**关键结论**

- Spring 的属性解析器自动处理 profile、占位符替换、命令行覆盖等，使得 OpenTelemetry 配置与 Spring 生态无缝集成
- 与环境变量（扁平键值对）相比，声明式配置是树状结构，支持嵌套、多实例、任意组合
- 在 Agent 的独立 YAML 中，环境变量不会自动映射到 YAML 路径，必须显式用 ${VAR} 引用

**行文脉络**

- 你 YAML 文件里的 YAML 文件
- 单靠环境变量翻不过的墙
- 第一阶段：抵达 Spring 的 property 栈
- 第二阶段：差点被 Spring 丢掉的环境变量
- 第三阶段：两个 substituter，一种语法
- 到达：SDK 真正启动时看到的解析后树
- 为什么“experimental”恰恰是现在就试声明式配置的最好理由
- 60 秒上手

*（本段由正文结构与核心要点自动整理。）*
