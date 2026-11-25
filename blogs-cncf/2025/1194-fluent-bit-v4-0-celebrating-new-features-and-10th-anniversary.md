# Fluent Bit v4.0：新特性发布，兼庆十周年

> 原文标题：Fluent Bit v4.0: Celebrating new features and 10th anniversary
> 原文链接：https://www.cncf.io/blog/2025/04/25/fluent-bit-v4-0-celebrating-new-features-and-10th-anniversary/
> 发布日期：2025-04-25

---

## 核心要点

- Fluent Bit v4 在项目十周年之际发布，官方口径的累计下载量已超过 150 亿次，并被各大云厂商集成为默认遥测代理。
- v4 的四个主打特性是：processor 的条件逻辑、traces 的 head/tail 采样、用 Zig 语言扩展 Fluent Bit，以及认证与 TLS 改进。
- 条件逻辑让 processor 在执行转换前先判断字段取值，示例是按用户角色删除敏感字段：非 admin/superuser 且非 system 用户时，`secret` 被移除，其余情况数据不动。
- trace 采样 processor 采用可插拔架构，默认提供 probabilistic 策略，示例配置 `sampling_percentage: 40` 即从 100 条 trace 中保留约 40 条。
- Zig 支持与已有的 C、Golang、Lua、WASM 扩展方式并存，目标是让不想深究 C 的开发者也能写高性能插件，同时减少内存安全类缺陷。
- 认证侧新增从文件系统直接加载 Bearer token，TLS 侧开放了加密套件的选择。

## 导读

这是一篇项目里程碑兼 v4 发布说明。Fluent Bit 从 2014 年的嵌入式日志处理器，长成了覆盖 logs/metrics/traces 三种信号的遥测管道，v4 的四个新特性恰好对应它现在的三个身份：数据加工者（processor 条件逻辑）、trace 处理者（head/tail 采样）、可扩展的宿主（Zig 插件）。对运维侧而言，最实际的两点是采样能直接省钱、Bearer token 可以不再写死在配置里。文章节奏偏宣传，但给出的两段 YAML 配置足够你判断这些能力是否合用。

---

Fluent Bit 的维护者们有好消息要分享！Fluent Bit v4 正式发布，正好赶上项目十周年。

历程：从嵌入式日志到多信号可观测性

凭借超过 150 亿次下载、与所有主流云厂商的集成，以及数千家企业的采用，Fluent Bit 已经成为云原生环境中生产级的遥测管道。

Fluent Bit 起步于 2014 年，使命很明确：做一个轻量、高性能的日志处理器，能在资源受限的环境中高效运行。从一开始，让 Fluent Bit 与众不同的就是它对性能和最小资源占用的坚持——这些原则至今仍在指导开发。

这个项目的发展历程呈现出持续的增长与演进：

![Fluent Bit 十年时间线：2015 年早期 Kubernetes 采用者开始用它做容器日志；2016 年 Fluentd 进入 CNCF 孵化；2017 年 Fluent Bit 成为 Fluentd 伞下的 CNCF 子项目；2019 年 Fluentd 成为第六个 CNCF 毕业项目，同年 Fluent Bit 加入指标采集能力、开启多信号可观测性之路；2022 年引入 tracing，凑齐日志/指标/链路三大支柱；2023 年下载量突破 4000 万，成为主要云厂商的默认遥测代理；2025 年 v4 发布，庆祝十周年](https://www.cncf.io/wp-content/uploads/2025/04/Screenshot-2025-04-24-at-12.53.08%20PM.jpg)

在这段旅程中，[Fluent Bit](https://chronosphere.io/learn/fluent-bit-v3-2/?utm_source=CNCF&utm_medium=sponsored+content) 始终保持着它的核心价值：高性能、轻量、厂商中立。这些原则让它成为那些既想要可靠的可观测性基础、又不愿被厂商锁定或牺牲性能的组织的首选。

### 介绍 Fluent Bit v4：下一代

建立在十年工程积累之上，v4 带来了变革性的能力，扩展了遥测代理能做到的事，同时保持向后兼容和用户期待的性能。以下是 v4 中的四个出色特性：

1. processor 的条件逻辑
2. traces 的头部与尾部采样
3. 用 Zig 语言扩展 Fluent Bit
4. 认证与 TLS 改进

### 为 processor 加入条件逻辑

在 v2.12 发布时，[Fluent Bit](https://chronosphere.io/fluent-bit/?utm_source=CNCF&utm_medium=sponsored+content) 引入了 [Processors](https://chronosphere.io/learn/fluent-bit-processors-vs-filters/?utm_source=CNCF&utm_medium=sponsored+content) 的概念，它可以富化或转换遥测数据。到了 v3，Fluent Bit 在此基础上扩展，引入了三个关键 processor：Content Modifier、Metric Selector，以及延续去年新增的 OpenTelemetry Envelope Enveloper 支持。

通过在 processor 里写规则和配置来转换数据能力很强，但也很复杂——直到现在。在 v4 中，Fluent Bit 提供了直观的条件逻辑，让实现复杂的数据转换变得显著更简单，同时提升管道的性能与效率。

processor 里的条件逻辑大幅减少了高吞吐数据流中的瓶颈，对于重度正则处理或复杂数据转换的用例尤其有用。

下面这个例子演示如何根据用户权限删除敏感信息：

```yaml
service:
  flush: 0.2
pipeline:
  inputs:
    - name: dummy
      dummy: '{"user": "admin", "roles": ["read", "write", "delete"], "secret": "abc123"}'
  outputs:
    - name: stdout
      processors:
        logs:
          - name: calyptia
            actions:
              - type: delete
                opts:
                  key: secret
                condition:
                  operator: AND
                  rules:
                    - field: "$roles"
                      operator: not_in
                      value: ["admin", "superuser"]
                    - field: "$user"
                      operator: neq
                      value: "system"
```

这段配置会产生如下转换：

![条件处理的两个例子。Example 1（条件满足 → 删除字段）：左侧输入 user=admin、roles 为 read/write/delete、secret=abc123，右侧输出已不含 secret，因为 roles 里没有 admin/superuser 且 user 不是 system；Example 2（条件不满足 → 不做修改）：user=system、roles 为 superuser 时输入输出一致，secret 保留](https://www.cncf.io/wp-content/uploads/2025/04/Screenshot-2025-04-24-at-12.56.12%20PM.png)

> 💡 **译注**：这里要说清的是条件求值的语义。`operator: AND` 表示两条 rule 都成立才执行 action，而受保护的动作是 `delete`——被条件拦下的是「删字段」这个动作，而不是记录本身。所以它实现的是脱敏而非采样：记录一条不少，只是不该看到 `secret` 的调用方拿不到这个字段。注意两条 rule 的判定方向容易读反：`$roles not_in ["admin","superuser"]` 成立，指的是这条记录的 roles 数组里**没有** admin 或 superuser（Example 1 的 `roles: ["read","write","delete"]` 正是这种情况，所以 secret 被删）；`$user neq "system"` 则把系统账号排除在外（Example 2 因此保持原样）。另外原文对 Example 1 的标题写作「Condition Met -> Secret Key Deleted」，配图右侧确实已无 `secret` 字段，两部分是对得上的。

### traces 的头部与尾部采样

Fluent Bit v4 提供了新的 trace 采样 processor，采用可插拔架构设计，可以方便地扩展以支持多种采样策略和后端。

traces 采样主要有两种方式：head sampling 与 tail sampling：

- Head sampling 在最开始就决定是否保留一条 trace。这个时机是根 span 创建之后、请求真正完成之前。
- Tail sampling 在做采样决策时会评估整条 trace，可以检查 trace 的 metadata 与状态来辅助决策。

下图对比了这两种决策时机：

{{< figure src="/images/posts/cncf/1194-fluent-bit-v4-0-celebrating-new-features-and-10th-anniversary/01-sampling-compare.svg"
    caption="Head sampling 在根 span 创建时就拍板，开销小但看不到最终结果；tail sampling 收完整条 trace 再决定，能精准保留错误与慢请求，代价是要缓存。" >}}

下面是一个把 head sampling 配置为 40% 的例子，结果是原始 100 条 trace 中大约有 40 条被采样保留：

```yaml
pipeline:
  inputs:
    - name: opentelemetry
      port: 4318

  processors:
    traces:
      - name: sampling
        type: probabilistic
        sampling_settings:
          sampling_percentage: 40

outputs:
  - name: stdout
    match: '*'
```

trace 数据量会迅速变得难以承受，存储成本也很高。智能采样能在控制成本的同时，确保你保留调试与性能分析最有价值的那些 trace。我很高兴看到对 traces 的支持在扩展——这意味着 [Fluent Bit](https://chronosphere.io/fluent-bit-academy/?utm_source=CNCF&utm_medium=sponsored+content) 依然是处理你全部云原生遥测的有力选择。这也是 Fluent Bit 维护者正在积极投入的方向，欢迎你就用 Fluent Bit 管理 traces 这件事提供反馈、friction log 和功能愿望清单。

### 用 Zig 语言扩展 Fluent Bit 与开发插件

如果你一直想给 Fluent Bit 做贡献或做定制，但不太愿意去啃 C 的门道，那么我们对 Zig 语言的支持会让你高兴。Zig 是一门现代系统编程语言，兼具 C 级别的性能、内存安全与富有表现力的语法。它与现有的 C、Lua 插件选项形成互补，让开发者能造出性能更好、缺陷与安全漏洞更少的扩展。

往后，Zig 将与 [Golang](https://docs.fluentbit.io/manual/development/golang-output-plugins)、[Lua](https://docs.fluentbit.io/manual/pipeline/filters/lua) 和 [WASM](https://docs.fluentbit.io/manual/pipeline/filters/wasm) 等既有扩展方式并存，为更广泛的开发者社区打开贡献之门。

![Fluent Bit 的扩展与插件能力全景：上层是 Golang、Lua、WASM 等可插拔的扩展语言，底层是 Zig 与 C；下方是 Input/Source → Processing → Output/Destination 的主管道](https://www.cncf.io/wp-content/uploads/2025/04/Screenshot-2025-04-24-at-12.58.30%20PM.png)

在[这里](https://ziglang.org/)进一步了解 Zig，并浏览它的[学习资源](https://ziglang.org/learn/)清单，今天就可以上手。

### 认证与 TLS 改进

随着可观测性数据越来越多地包含敏感信息、并且跨越多个安全域，健壮的认证与加密变得不可或缺。v4 的这些改进让复杂环境下的遥测采集也能安全进行。

第一项能力是直接从文件系统加载 Bearer token——相比手工配置是一大进步。第二项是 Fluent Bit 维护者回应了社区诉求，为 TLS 通信所用的加密套件提供了更多选择与灵活性。

结论

### 展望：Fluent Bit 的下一个十年

在庆祝这个里程碑时，看到社区如何促成 Fluent Bit 的成功，令人感慨。从个人贡献者与维护者到企业采用者，你们的反馈、贡献与支持塑造了这个项目今天的样子。

Fluent Bit v4 不只是我们第一个十年的总结——它是未来十年创新的基础。随着可观测性实践走向成熟，我们设想 Fluent Bit 会继续演进，对它处理的数据越来越智能，同时忠于效率与厂商中立的核心原则。

我建议你现在就升级到 v4，亲身感受这些变革性能力如何增强你的可观测性实践。

**准备开始了？** 进一步了解 Fluent Bit v4、加入我们不断壮大的社区，并查阅文档了解升级细节。为 Fluent Bit 下一个十年的可观测性卓越干杯！

- [在下一场 webinar 中进一步了解 Fluent Bit v4](https://go.chronosphere.io/fluent-bit-10-year-journey-the-road-ahead-with-v4.html?utm_source=CNCF&utm_medium=sponsored+content)
- [加入我们不断壮大的 Slack 社区！](https://www.launchpass.com/fluent-all)
- [升级到 Fluent Bit v4](https://docs.fluentbit.io/manual/v4)

---

## 总结

- **v4 的重点不是新信号，而是把已有信号处理得更可控**。processor 条件逻辑解决「无差别转换」的问题，trace 采样解决「无差别存储」的问题，两者都是在对高吞吐管道做减法。
- **head 与 tail 的取舍在成本与精度**。head 在根 span 处就决策，不需要缓存整条 trace，适合流量大、只要统计代表性的场景；tail 要等 trace 收完才能判断 status 与耗时，缓存开销换来了「错误与慢请求一定被留下」。
- **40% 的 probabilistic 采样是「无偏但随机」**，它不保证留下你最关心的那 40%——想要保留下错误与慢请求，得用 tail 策略或基于属性的策略。
- **Zig 支持的实际意义在于扩展作者的门槛**。Fluent Bit 的插件生态长期以 C 为主、Golang/Lua/WASM 为辅，Zig 带来的是内存安全与现代语法，同时不牺牲与 C ABI 的互操作。
- **升级前值得确认两点**：现有 pipeline 配置是否依赖 processor 的旧行为（条件逻辑改变了 action 的执行前提），以及你的发行版是否已包含 v4 的认证与 TLS 改动。
