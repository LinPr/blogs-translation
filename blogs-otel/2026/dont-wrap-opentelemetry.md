# 别封装 OpenTelemetry——你多半弊大于利

> 原文标题：Don't Wrap OpenTelemetry — You're Probably Hurting More Than Helping
> 原文链接：<https://opentelemetry.io/blog/2026/dont-wrap-opentelemetry/>
> 发布日期：文中未注明

---

## 核心要点

- 许多团队出于"简化使用"的初衷封装 OpenTelemetry API（如创建 IMetric 接口、TelemetryHelper 类），但这种做法通常弊大于利
- 封装层会破坏 OpenTelemetry 精心设计的零分配（zero-allocation）性能优化、引入不必要的锁竞争、增加维护负担，并阻碍开发者学习标准 API
- .NET：1-3 个属性用专用重载（栈上分配），4-8 个用 TagList 结构体
- 在高并发场景下，这将成为性能瓶颈
- 应用代码调用的埋点接口（创建 Trace、Metric、Log）
- 设计为最终用户层，不应再封装

## 导读

我见过许多团队采纳 OpenTelemetry 时都有一个共同的模式，而且每一次都出于好意。一位工程师想让团队更轻松，于是在 OTel API 之上构建一层薄薄的抽象——一个 `IMetric` 接口、一个 `TelemetryHelper` 类、一个 `MetricsWrapper` 模块——并把它作为团队标准发布。“用这个就行，”他们说，“更简单。”（全文分 8 个小节展开。）

---

出发点是真诚的。结果通常不太好。

下面我用 .NET 和 Rust 的 metrics 作为具体例子，但这些反模式适用于所有 OpenTelemetry 语言 SDK 和信号类型。

> 💡 **译注**：信号（Signal）指 traces/metrics/logs/profiles 等；本文用 .NET 和 Rust 举例，但反模式适用所有 OTel 语言 SDK。

先说清楚：这篇文章讲的是封装 [OTel API](https://opentelemetry.io/docs/specs/otel/overview/)——也就是你的应用或库代码为了创建 logs、metrics、traces 而调用的插桩接口。组织提供共享 helper 来配置 [SDK](https://opentelemetry.io/docs/specs/otel/glossary/#telemetry-sdk)（设置 exporter、采样策略、resource 属性等）是合理的。那是基础设施配置，不是 API 封装，也不会干扰开发者如何给代码插桩。

## 封装长什么样

封装通常从小而合理开始。C# 版本：

```csharp
public interface IMetric
{
    void RecordHistogram(long val, List<KeyValuePair<string, string>> attributes);
}
```

Rust 版本：

```rust
fn record_histogram(
    value: f64,
    attributes: Vec<(String, String)>,
) { /* ... */ }
```

来看为什么这样不好。

## 反模式 #1：强制内存分配的函数签名

`List<KeyValuePair<string, string>>` 或 `Vec<(String, String)>`——同样的问题也适用于封装强迫调用方构造的任何集合类型。它们都要在堆上分配内存。

OTel .NET 的 `Histogram<T>.Record()` 有针对 1、2、3 个属性的重载，按设计是零分配的：

```csharp
// 零堆分配 —— 1-3 个属性时用这些
histogram.Record(value, new("status", "ok"));
histogram.Record(value, new("status", "ok"), new("tier", "premium"));
histogram.Record(value,
    new("status", "ok"),
    new("tier", "premium"),
    new("format", "json"));
```

对 4–8 个属性，`TagList`（一个 struct）可避免堆分配：

```csharp
var tags = new TagList
{
    { "status", "ok" },
    { "tier", "premium" },
    { "format", "json" },
    { "version", "v2" },
};
histogram.Record(value, tags);
```

在 Rust 中，OTel API 接收 `KeyValue` 的借用 slice——下面的例子用的是栈分配数组，不需要堆分配：

```rust
histogram.record(value, &[KeyValue::new("status", "ok")]);

histogram.record(
    value,
    &[
        KeyValue::new("status", "ok"),
        KeyValue::new("tier", "premium"),
        KeyValue::new("format", "json"),
    ],
);
```

这些都是刻意且精心设计的。你的封装签名一旦要求任何集合类型，每个调用方在每次测量时都会堆分配。那套零分配设计被悄悄抹掉——而使用你封装的开发者根本不知道它曾经存在过。

## 反模式 #2：查找式封装

这种封装把 instrument 名字作为参数，在内部维护一个 instrument 缓存，每次调用都去查找——或创建——instrument。调用方从不直接持有 instrument 引用。吸引力在于便利：开发者不必自己创建或保存 instrument。

C# 版本：

```csharp
public void RecordHistogram(
    string name,
    long val,
    List<KeyValuePair<string, string>> attributes)
{
    // 按名字查 instrument，不存在则创建，再 record
    var histogram = _instruments.GetOrAdd(
        name, n => _meter.CreateHistogram<long>(n));
    histogram.Record(val, /* converted attributes */);
}
```

Rust 版本：

```rust
fn record_histogram(
    &self,
    name: &str,
    value: f64,
    attributes: Vec<(String, String)>,
) {
    let mut instruments = self.instruments.lock().unwrap();
    let histogram = instruments
        .entry(name.to_string())
        .or_insert_with(|| self.meter.f64_histogram(name).build());
    // ... record with converted attributes
}
```

这下你把 instrument 查找塞进了每次 record 调用。在 .NET 里，这通常是 `ConcurrentDictionary` 加 `GetOrAdd` 模式——每次测量仍要经历一次字典查找、哈希和比较。在 Rust 里，这种模式常常落到一个受 `Mutex` 保护的 `HashMap`，意味着每次 record 调用都要获取锁。在任何有意义的并发下，这都会成为热路径上的串行化点。

OTel instrument 的设计是启动时创建一次，然后持有引用。instrument 本身 _就是_ 快速路径。把查找塞进每次 record 调用，等于丢掉 OTel 整个性能模型的根基。

## 性能之外的复合问题

**开发者学到的是封装，而不是 OTel。** 当某人几个月都在调用 `RecordHistogram(name, val, attributes)`，他学到的不是 OpenTelemetry，而是你的抽象。换团队、做别的服务、读官方文档时，都要从头来过。

**维护负担随时间增长。** OTel API 不会频繁变动，但新能力或新约定落地时，你的封装必须把它们重新暴露一遍，团队才能用上。你等于在一个 API 之上又拥有了一个 API。

**bug 更难诊断。** 封装在症状与原因之间多加了一层间接。问题在 OTel 里？在封装里？在封装转换类型的方式里？本应简化事情的抽象，反而让调试更难。

## “可我们需要抽象来做测试”

OTel 已经解决了这个。每个语言 SDK 都自带一个 `InMemoryExporter`，可以让你收集并断言被记录的内容，且与真实 SDK 完全等价——非常适合单元测试。如果在开发期想直观查看遥测，stdout exporter 会把所有内容打印到控制台。你不需要为了写出好测试而把 OTel 藏在接口背后。

## 该怎么做

把团队引向[官方 OpenTelemetry 文档](https://opentelemetry.io/docs/)。各语言文档都很详尽，并涵盖最佳实践。如果哪里不清楚或缺失，向上游贡献远比本地封装更有价值——它能帮到所有人。

## 真正需要封装的场景

确实有真实场景——比如从遗留 metrics 系统迁移，过渡期需要同时往旧 API 和 OTel 双写。如果你处在那种境地、确实需要封装，请对暴露的 API 表面非常审慎。别悄悄拿掉 OTel 努力提供的零分配路径。

另一种合理的场景是组织有严格的治理要求——控制允许哪些属性、强制命名约定，或确保只用被批准的 metric 定义。有些团队通过在自有 schema 里声明 metric 定义，再用代码生成工具产出类型安全的 OTel API 调用来满足这一点。生成出来的代码直接用 OTel，没有运行时封装——只是一个编译期安全网。

事实上，这也是 OpenTelemetry 项目自身的方向。[OTel Weaver](https://github.com/open-telemetry/weaver) 就是一个从语义约定定义生成类型安全、符合习惯的 OTel 插桩代码的工具。如果你现在就在做类似的事，关注 Weaver——它最终可能用上游方案取代你的自定义工具。

> 💡 **译注**：OTel Weaver 是从 Semantic Conventions（语义约定）定义自动生成类型安全插桩代码的工具，可避免手写封装带来的运行时开销。

## 结论

OpenTelemetry 本身就是被设计成那个稳定、面向用户的抽象。当你去封装它时，你并没有让它更简单——你是在一个开放标准之上构建一层专有层，并为之付出堆分配、性能、可维护性和开发者成长的代价。

别封装。

---

## 总结

**关键结论**

- 许多团队出于"简化使用"的初衷封装 OpenTelemetry API（如创建 IMetric 接口、TelemetryHelper 类），但这种做法通常弊大于利
- 封装层会破坏 OpenTelemetry 精心设计的零分配（zero-allocation）性能优化、引入不必要的锁竞争、增加维护负担，并阻碍开发者学习标准 API
- .NET：1-3 个属性用专用重载（栈上分配），4-8 个用 TagList 结构体

**行文脉络**

- 封装长什么样
- 反模式 #1：强制内存分配的函数签名
- 反模式 #2：查找式封装
- 性能之外的复合问题
- “可我们需要抽象来做测试”
- 该怎么做
- 真正需要封装的场景
- 结论

*（本段由正文结构与核心要点自动整理。）*
