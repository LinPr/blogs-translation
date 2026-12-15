# 用 OpenTelemetry 给我的意式咖啡机做埋点

> 原文标题：Instrumenting my espresso machine with OpenTelemetry
> 原文链接：https://clickhouse.com/blog/espresso-machine-observability-with-otel
> 发布日期：2026-07-29

---

## 核心要点

- 把 ESP32 咖啡机当成一个分布式服务来观测：一杯 shots 是一条 trace，萃取阶段是 child span，温度/压力/流速作为 metrics，全部通过 OTLP 发到 ClickHouse Cloud，用 ClickStack 做查询与界面。
- 完整的 OTLP protobuf schema 塞不进 ESP32（编译期直接 `#error` 报消息超过 64kB），解决办法是把它拍平成**一个自包含的 `otlp.proto`**，但**字段编号必须与上游一致**，否则 collector 会静默丢数据。
- 网络 I/O 绝不能阻塞萃取：控制环跑在 core 0 上每 50ms 一次，导出任务用 `xTaskCreatePinnedToCore` 固定在 core 1，共享状态只做「加锁复制快照」，mutex 绝不跨 I/O 持有；队列满时**丢 span 而不是阻塞萃取线程**。
- 在单个 40,960 字节缓冲区里编码最坏情况的批量（实测 30,339 字节），靠的是 protobuf 的一个性质：**同类型消息的序列化结果拼接起来仍是合法消息**，repeated 字段会自然追加。
- 高基数在这里是特性而非缺陷：每杯 shot 的 `coffee.shot.id` 就是它的 trace ID 写进 `Attributes`（一个 `Map(String, String)` 列），所以基数和「新增几行」同义，不会像 TSDB 那样炸成新时间序列。
- 最后由一个只读访问 ClickHouse（经 ClickHouse MCP server）的分析 agent 把遥测变成「下一杯该怎么改」的具体建议，形成闭环。

## 导读

这篇文章讲的是一次「把玩具问题当真做」的实验：作者嫌自己的意式咖啡机出杯不稳定，于是把它当成一台需要排障的生产服务——埋 OTel、发 OTLP、存进 ClickHouse、上面盖一层 ClickStack。它的价值不在咖啡，而在于把嵌入式场景下的可观测性约束推到了极限：只有几百 KB 可用内存、有一个 50ms 周期的实时控制环不能被打断、时钟上电时是 1970 年。文中给出的每个解法（拍平 proto、双核分工、快照式加锁、丢 span 不阻塞、等 NTP 校准），换个场景就是你自己写 Collector exporter 时会遇到的同一批问题。读完你既能看到一条端到端的可观测性链路是怎么搭起来的，也能拿到几条在资源受限设备上做埋点的硬性纪律。

---

大多数可观测性的故事都从一次生产事故开始。这个故事从一杯难喝的 espresso 开始。

如果你从没追过一杯好 espresso，那问题可以用一段话概括。刚开始看着很简单：磨豆、压平、让热水在压力下穿过粉饼。但一旦咖啡不再只是功能性的提神工具、而变成你想做到极致的东西，你就会发现整个宇宙都在跟你作对。湿度决定你的豆子过一夜会磨出什么状态；研磨度决定水穿过粉饼的速度；压力塑造你萃取出哪些风味；萃取时间决定你落在甜感上、还是落在又苦又焦的东西上。豆子本身也是个移动的靶子，一周一周地老去。这些变量每一个都影响其他变量，而你唯一的反馈是一口味道，加上对昨天那次尝试的模糊记忆。

我在这里想做的事，和你会对任何行为异常的系统做的事一样：尽可能多地测量这些变量，把它们存在一个能查询的地方，然后一次只控制一个。

我有一台 Gaggia 意式咖啡机，跑的是 [GaggiMate](https://gaggimate.eu/)——一个开源的 ESP32 控制器，把原装的主板换成了触摸屏、PID 环和压力曲线。这套东西确实让人印象深刻。但当某一杯出来发酸、或者水直接从粉饼里窜过去时，我完全不知道*为什么*。是磨得太粗？是萃取中途锅炉温度掉了？还是水从粉饼一侧开了通道、没有均匀萃取？

![](https://clickhouse.com/uploads/espresso_jul2026_image1_4f9db4462a.png)

这些问题正好就是可观测性被造出来要回答的——至少对分布式系统是这样。于是我把咖啡机当成任何一台我想在生产里调试的服务：用 OpenTelemetry 给它埋点，把遥测送到 ClickHouse Cloud，再在上面盖一层 [ClickStack](https://clickhouse.com/use-cases/observability)。

结果发现，一台意式咖啡机是个出人意料诚实的分布式系统，而那套给真实基础设施跑可观测性的技术栈，处理一颗微控制器抽 30 秒的 shot 毫不费力。下面是这个故事的技术版：protobuf、FreeRTOS 调度、环形缓冲区、自制 collector，以及把这一切串起来的 agent。

## 为什么给一块 ESP32 上 ClickStack？ {#why_clickstack_for_an_esp32}

[ClickStack](https://clickhouse.com/use-cases/observability) 是 ClickHouse 的可观测性技术栈：摄入用 OpenTelemetry collector，存储与查询用 ClickHouse，日志、指标、trace 和会话回放的界面用 HyperDX。要害在于它对 schema 不敏感、且是 OTel 原生的。它不在乎遥测来自一个 Kubernetes 机群还是一台咖啡机，只要你说 OTLP 就行。

最后这一点正是这个项目可行的原因。我不需要发明一套数据模型。一杯 espresso 可以干净地映射到 ClickStack 已经理解的概念上：

- **Metrics：** 锅炉温度与目标温度、锅炉压力（bar）、泵流速、粉饼阻力、秤重（克），外加若干累计计数器：总杯数、萃取时长、耗水量和连接事件。
- **Traces：** 每杯 shot 是一个父 span，每个萃取阶段（预浸润、升压、萃取）是子 span。每个 shot span 带 20 多个属性：峰值压力、流速、温度稳定性、粉饼阻力方差。

不过并不是所有东西都该塞进 span。一杯萃取过程中温度、压力和流速变得太快，单个事件捕获不准，所以快速变化的状态作为 metrics 发出，而整杯 shot 本身作为 trace 发出。一杯 shot 就是一次请求。各阶段是 child span。质量数字是 span 属性。一旦你这样看，咖啡机就只是一个服务，只不过它的 trace 特别短、特别好喝。

![](https://clickhouse.com/uploads/espresso_jul2026_image2_08f03598f0.png)

*一条 trace，勾画出我在萃取配置里设置的每个阶段。每个阶段是一个 span：预浸润、闷蒸、升压、保持、降压。*

## 把 OTLP 塞进一颗微控制器 {#getting_otlp_onto_a_microcontroller}

实现 OTel 的难点在硬件。一块 ESP32 只有几百 KB 可用 RAM，还有一个它绝不能抛弃的实时控制环。三个问题立刻冒了出来。

### 1. OTLP 的 protobuf schema 对 ESP32 来说太大了

OTLP 定义成 protobuf，这本来是好事：有一个成熟的嵌入式 protobuf 库 [nanopb](https://github.com/nanopb/nanopb)，就是专为微控制器写的。但把完整的上游 OTLP 定义喂给它，编译期就变成这样：

```cpp
#error Enable PB_FIELD_32BIT to support messages exceeding 64kB in size:
       otlp_ScopeMetrics, otlp_ResourceMetrics, otlp_ExportMetricsServiceRequest
```

完整 schema 承载的东西远超一台咖啡机所需，而 nanopb 的字段尺寸设定对此敬谢不敏。与其打开更大的字段支持、然后在所有地方都付内存代价，我把自己真正用到的子集拍平进一个自包含的 `otlp.proto`，同时保留与上游 OTLP 一致的字段编号。

大致是这样。整个 schema 就是一个文件，字段编号是故意乱序的，因为那是上游的编号，不是我的：

```protobuf
// Flattened subset of OTLP. The protobuf wire format only depends on field
// numbers and wire types, not package names or file layout. Keep every field
// number identical to upstream OTLP or collectors will silently drop data.
message NumberDataPoint {
repeated KeyValue attributes = 7;
fixed64 start_time_unix_nano = 2;
fixed64 time_unix_nano = 3;
oneof value {
double as_double = 4;
sfixed64 as_int = 6;
}
repeated Exemplar exemplars = 5;
}
```

字段编号上的纪律就是全部的诀窍。因为编号对得上，ClickStack 的 collector（以及任何标准 OTel collector）反序列化这台设备删减过的字节时，结果与完整 SDK 的输出完全一致。设备说的是方言，而 collector 听到的是 OTLP。

> 💡 **译注**：为什么字段编号是唯一不能动的东西？protobuf 的二进制线格式（wire format）里根本不含字段名，只有「字段编号 + 线类型 + 值」的三元组，字段名是编译期信息、不落盘。所以只要编号对得上，接收端的 .proto 文件里字段叫什么、包名叫什么、消息定义在哪个文件、有没有被拍平，都不影响解析结果。反过来说，如果你为了「整理干净」把编号重排成 1、2、3、4，接收端会把 `time_unix_nano` 的值读进 `attributes` 字段——这类错误不会报错，只会静默产出垃圾或者干脆丢数据，这也是注释里那句 "or collectors will silently drop data" 的由来。

### 2. 网络 I/O 不能阻塞咖啡

这是埋点的第一铁律，而在微控制器上它比在云环境里严苛得多。萃取控制环每 50ms 跑一次；如果一次 TLS 握手把它卡住，PID 在萃取中途就会停止调节锅炉温度：轻则毁掉一杯咖啡，重则是个安全问题。

所以插件按 ESP32 的两个核拆开。控制环和它的传感器事件处理器占据 core 0。导出器自己拿一个 FreeRTOS 任务，钉在 core 1 上，这样一次阻塞的 TLS 握手永远碰不到萃取：

```cpp
// Pin to core 1 so blocking TLS handshakes stay off core 0 (WiFi MAC, LWIP,
// AsyncTCP, and the brew control loop all live there).
xTaskCreatePinnedToCore(exportTaskFn, "OtelExport", 16384, this, 1, &taskHandle, 1);
```

两个任务共享状态（最新的传感器读数、正在累计的 shot 统计），这就意味着需要一个 mutex，而 mutex 正是这个设计最容易搞错的地方。天真的版本是：锁住共享状态、构造 payload、通过网络发出去、解锁。数据是保护住了，但这也意味着在一次 TLS 握手可能花掉的数秒里，core 0 上每一个传感器事件处理器都卡在等同一把 mutex。

能用的版本是快照模式：拿锁、把共享状态复制到局部变量、放锁，然后才去碰编码器或网络。这把锁只被持有几微秒，只够复制几十个字节，绝不跨 I/O：

```cpp
void OpenTelemetryPlugin::exportMetrics() {
uint64_t shots;
double brewSecs;
std::vector<otel::Attribute> resAttrs;

lock();                    // held just long enough to copy
shots    = shotsTotal;
brewSecs = brewSecondsTotal;
resAttrs = resourceAttrs;  // cached identity, more on this below
unlock();                  // released BEFORE any encoding or network I/O

// Build the OTLP payload from the copies and POST it. However long the
// TLS handshake takes, core 0 never waits on us.
...
}
```

由此得出一个不变式：保护共享状态的 mutex，永远不跨阻塞式网络调用持有。生产侧同理。已完成的 shot span 被放进一个固定大小的 FreeRTOS 队列，由导出任务排空；如果队列满了，就丢掉这个 span，而不是让萃取线程等：

```cpp
if (xQueueSend(spanQueue, &span, 0) != pdTRUE) {
delete span; // queue full; drop rather than block the brew thread
}
```

遥测允许降级。espresso 不允许。咖啡珍贵。

> 💡 **译注**：这里「丢 span 而不是阻塞」不是偷懒，而是资源受限设备上唯一自洽的取舍。span 丢了可以事后从 metrics 的累计计数器推断损失（文中的 `shotsTotal`、`brewSecondsTotal` 就是为此存在的），但萃取线程一旦阻塞，损失的是那一杯咖啡本身，且没有任何补偿手段。这与服务端可观测性里「telemetry 不能拖垮业务」是同一条原则，只是这里的「业务」是一杯 25 到 40 秒、不可重来的萃取。

写埋点还有个副作用：它会把潜藏的 bug 暴露出来。一次自查抓到了两个已经在出货的崩溃 bug。

第一个是跨线程的 String 竞争。导出任务原本是按需构造 OTLP resource attributes，直接读 `WiFi.macAddress()` 和控制器的 SystemInfo（固件版本、硬件版本）。这些是堆上分配的 Arduino String，归主线程所有，而一次 BLE 重连就会重写 `SystemInfo`。

如果那次重写正好发生在另一个核上的导出任务读取中途，导出任务就会顺着一个指针走进已释放的内存：LoadProhibited panic，板子重启，而且很可能是在萃取过程中。修法还是同一个快照模式，只是用在元数据上：拥有那些 String 的主线程在它们变化时刷新一份缓存副本，导出任务只在这把锁下复制缓存。

```cpp
void OpenTelemetryPlugin::refreshMetadata() {
// Runs on the main thread, which owns the controller's Strings.
std::vector<otel::Attribute> attrs = buildResourceAttributes();
lock();
resourceAttrs = attrs;  // the export task copies this under the same lock
unlock();
}
```

第二个更安静：导出任务的 12KB 栈偶尔不够一次带完整 CA 包校验的 mbedTLS 握手，那就是栈溢出，又一次重启。现在它跑在 16KB 上；多出来的 4KB 是很便宜的保险，用来防一个只在 TLS 库走最深路径时才出现的崩溃。会把被观测对象搞挂的可观测性，比没有可观测性更糟。

### 3. 时钟在被证明之前都在说谎

一块刚启动的 ESP32 以为自己身处 1970 年。OTLP 时间戳是 Unix 纳秒，而带尼克松时代时间戳的 trace 在任何后端里实际上都找不回来，所以设备拒绝导出任何东西，直到 NTP 确认墙上时钟已经越过 2020 年：

```cpp
// SNTP has set the wall clock (post 2020-09). Until then, unix-nano
// timestamps would be garbage, so we hold off exporting.
static bool clockValid() { return time(nullptr) > 1600000000L; }
```

一个小守卫，但它决定了数据是「可以查询」还是「再也见不到」。

整体链路可以这样看：

{{< figure src="/images/posts/clickhouse/blog-0459-espresso-machine-observability-with-otel/01-flow.svg" caption="双核分工：core 0 上的控制环每 50ms 采样，只在加锁复制快照的瞬间触碰共享状态；span 经固定大小队列跨核交给 core 1 的导出任务，凑够一批再以 OTLP 写入 ClickHouse，由 ClickStack 查询呈现。" >}}

## 在设备上算出有意思的数字 {#computing_the_interesting_numbers_on_device}

这是好玩的部分。机器不只是把原始读数往外推；它实时计算派生指标，而且不会在一块内存不够的设备上缓存完整的时间序列。

最典型的例子：**通道效应检测（channeling detection）**。当水在粉饼里找到一条低阻力的通道，它就会从那条通道窜过去、把其余部分萃取不足——相当于 espresso 世界里的热分片（hot shard）独吞了所有流量。检测办法是观察萃取过程中粉饼阻力的*波动程度*。合适的统计量是阻力读数的[变异系数](https://en.wikipedia.org/wiki/Coefficient_of_variation)，而你可以在常数内存里算出来：维护一个滚动求和与平方和，再从它们反推方差，无需保存完整序列：

```cpp
// Every resistance reading during the shot, in the sensor event handler:
resistanceSum   += v;
resistanceSumSq += static_cast<double>(v) * v;
resistanceCount++;

// At shot end, the variance falls out of the two sums (E[x²] - E[x]²):
const double avg = resistanceSum / resistanceCount;
double var = resistanceSumSq / resistanceCount - avg * avg;
span->attributes.push_back(
otel::Attribute::dbl("coffee.puck.resistance_cv", std::sqrt(var) / avg));
```

这一个数字就搭在 shot span 上。一杯难喝的 shot 上出现高值，是在告诉你它发生了通道效应，而不是你的研磨度有问题。同样的做法也产出温度稳定性和峰值压力那两个数字，全都先在设备上归约为标量，然后才上线。

## 高分辨率的萃取曲线 {#high_resolution_shot_curves}

metrics 导出的第一版有个粒度问题。指标是每 10 秒采样一次。但一杯 shot 只*持续* 25 到 40 秒。三四个数据点根本不足以讲清整个故事。要把一杯 espresso 调好，你需要看到压力和流速在萃取过程中的*形状*：预浸润在哪结束、压力升得多干净、以及流速在末端有没有失控。

![](https://clickhouse.com/uploads/espresso_jul2026_image3_49a44a6553.png)

天真的修法（每条读数立刻导出）会径直撞回 nanopb 的消息大小上限。于是导出任务改成每 500ms 把实时 gauge 读进一个小环形缓冲区，每十秒整批刷出。

二十个带时间戳的读数足够画出真实曲线，但若把好几个指标上的二十个数据点一起序列化，又会爆掉消息大小。这里的修法借力于 protobuf 的一个优雅性质：**两个同类型的已序列化消息拼接起来，得到的仍是该类型的一个合法消息**，repeated 字段会追加。所以我把每个 ResourceMetrics 结构保持得很小（每个 gauge 八个点），再把二十个点的批量作为若干个请求拼进同一个 body 发出去：

```cpp
// Concatenated protobufs of the same type are one valid message: the
// repeated resource_metrics fields append, and the collector sees a single
// request with several ResourceMetrics.
constexpr size_t chunkCap = sizeof(otlp_Gauge::data_points) / sizeof(otlp_NumberDataPoint); // 8 points

size_t total = 0;
bool first = true;
for (size_t offset = 0; first || offset < maxGaugePoints; offset += chunkCap) {
// Cumulative counters are written only in the first chunk, so nothing
// double-counts.
total += encodeChunk(resourceAttrs, scopeName, scopeVersion, metrics,
startTimeNanos, offset, /*includeSums=*/first,
buf + total, bufSize - total);
first = false;
}
```

没有自定义的批量协议，没有超大的 payload：只是一杯 shot 上二十个干脆的点，足够真正看到预浸润升进萃取的样子。

固定缓冲区加手写编码器，正是那种会在凌晨六点崩掉的代码，所以一个主机侧测试用小垫片（shim）搭起编码器，喂给它最坏情况：每个 gauge 都塞满 shot 内数据点、带属性和 exemplar。最坏情况的批次算出来是 40,960 字节缓冲区里的 30,339 字节，余量充裕；同一个测试还会从零开始扫过每一种缓冲区大小，并在末尾之外埋一个金丝雀字节，证明无论缓冲区缩到多小编码器都不会越界写。

## 在这里，高基数是特性 {#high_cardinality_is_a_feature_here}

给所有被训练成「害怕高基数属性」的人一句提醒：每杯 shot 都有一个 `coffee.shot.id`，而它（刻意地）就是这杯 shot 的 trace ID——shot 开始时生成的 16 个随机字节。在 trace 侧，它所在的位置和你预期的一模一样，就在 `otel_traces` 的专用 `TraceId` 列里。有意思的是 metrics 侧。metrics 表里没有按数据点存放 trace-id 的列，所以每一个 shot 内的 gauge 样本都把它打在 `Attributes` 里，而这是一个 `Map(String, String)` 列——正是这一点让你能把一杯 shot 的压力曲线和它的 trace 关联起来。那是每杯 shot 唯一的取值，盖在每个样本上，在传统的基于标签的指标系统里这就是一颗基数炸弹：每个新 ID 都会分叉出一条新的时间序列，把 TSDB 炸掉。

在 ClickHouse 里，一个 map 的 key 只是另一个列值，所以一个新的 shot ID 就是多几行，不会像 TSDB 那样创造一条新序列。这意味着没有基数爆炸、没有被强制的采样、也不会把你正好想检查的那杯 shot 聚合掉。

按 ID 拉出一条 shot trace，按 `coffee.shot.id` 关联它的 gauge 样本，按研磨设置分组，全都出自同两张表 `otel_traces` 和 `otel_metrics_gauge`。这正是 ClickStack 之所以这样存储遥测的全部理由，也正因如此我能在几周之后把某一杯具体的坏 espresso 追溯回它精确的压力曲线。在基于标签的系统里属于鲁莽的行为，在列式系统里是常规操作。

这种关联也朝反方向跑。每一个 shot 内的指标数据点都带一个 OTLP exemplar——当前这杯 shot 的 trace 和 span id——所以压力图上一个异常读数会直接链到导致它的那杯 shot 的 trace。指标到 trace 的跳转，发生在一台咖啡机上，用的正是你的生产服务会用的那套机制。

因为存储便宜，所以值得准确捕获丰富的上下文，而 espresso 里最重要的上下文是机器感知不到的东西：研磨度。磨豆机完全是另一个独立电器。研磨度是影响萃取最大的单一杠杆，但关于它的唯一记录就是磨豆机刻度盘上的数字，而每个厂商给刻度编号的方式都不同：有的 0-100 整步，有的 0-20 步长 0.1，手摇磨按格数（clicks）计。「研磨 12」毫无意义，除非你知道它是在哪台磨豆机上设的。

所以固件内置了一份磨豆机目录。你在设置里选一次自己的磨豆机型号，机器的研磨控件就采用那个刻度盘真实的量程与步长：

```text
Custom / Generic              0–100, step 1
Varia VS3                     0–20,  step 0.1   (stepless dial)
Niche Zero                    0–50,  step 1
Baratza Encore / Encore ESP   1–40,  step 1
Fellow Ode Gen 2              1–11,  step 1
Zpresso (J/JX/K)              0–100, step 1     clicks
Comandante C40                0–50,  step 1     clicks
```

选一台磨豆机不改变机器如何萃取，它改变的是那个被记下的数字意味着什么。萃取前，你把屏上的研磨值微调到磨豆机实际设定的位置，并输入粉量（粉碗里咖啡粉的克数）。

给还没掉进这个特定爱好坑的人补一段：一杯 shot 由它的粉量（dose，干粉进量，双份粉碗通常 16-20g）、出液量（yield，流出的液体 espresso，按克称，因为一旦有 crema 体积就在说谎）以及两者的比例来描述。约定的起点是 1:2，比如 18g 进、36g 出，萃取时间大约 25-35 秒。往 1:1.5 收，shot 更浓、更糖浆感；往 1:3 拉，更轻、萃取更充分。这些都不是定律，但它们构成参照系：当一杯 shot 在 19 秒落在 1:2.6，说明出了问题，而 trace 应该告诉你是哪里。

于是 shot span 会带上以磨豆机自身单位表示的 `coffee.grind.level`、作为 resource attribute 的 `coffee.grinder.model`，以及按出液量除以粉量算出的 `coffee.brew.ratio`。

这是手工录入的上下文而非传感器读数，但正因为录得精确，它才让不同 shot 之间可比：agent 可以拉出在 Niche Zero 上研磨 14 的所有历史 shot，看哪几杯分数好，然后以刻度盘真实具备的单位建议「再细半格」。

## 顺便把整个房子也发出去 {#sending_the_whole_house_too}

一旦咖啡机开始上报，显而易见的问题就是：为什么停在这里？

我在跑 [Home Assistant](https://www.home-assistant.io/)，它已经知道全屋的温度、湿度、功耗和几十个其他传感器。所有这些都是带时间戳的事件，正是 ClickHouse 天生要存的东西。如果全都落进同一个数据库，我就能跑跨域查询：厨房温度和 shot 品质相关吗？磨豆机开动时会有可测的功率尖峰吗？

麻烦在于：Home Assistant 说的是 MQTT，而上游的 OpenTelemetry collector 发行版不带 MQTT receiver。

这里就是 ClickStack 的 collector 血统开始回报的地方。OpenTelemetry Collector 是用 [OCB（OpenTelemetry Collector Builder）](https://opentelemetry.io/docs/collector/custom-collector/)构建的：你给它一份想用的组件清单，它编出一个定制的二进制。所以我做了一个带自定义 MQTT receiver 的 collector，打包成 Home Assistant 插件（`ha-otelcol`）。清单很短：

```yaml
receivers:
  - gomod: go.opentelemetry.io/collector/receiver/otlpreceiver
  - gomod: github.com/local/mqttreceiver v0.0.0 # in-repo, replaced locally
exporters:
  - gomod: .../exporter/clickhouseexporter
  - gomod: go.opentelemetry.io/collector/exporter/otlpexporter
```

MQTT receiver 是一个本地模块，所以 OCB 把它和原装 OTLP receiver 一起直接编进二进制。它把 MQTT 松散的消息体映射到 OTel 的数据模型上：一个 JSON 对象变成每个数值字段一个 gauge（嵌套对象拍平成点分名），一个裸数字变成一个以其 topic 命名的 gauge，布尔值变成 1 或 0，而每条消息同时也会作为一条日志记录落下，带 `mqtt.topic`、`mqtt.qos` 和 `mqtt.retained`。两条管道都经过一个 batch processor 和一个 memory limiter，最后落到同一个地方：

```yaml
exporters:
  - type: clickhouse
    endpoint: "clickhouse:9000"
    database: otel
    ttl: 720h
```

现在咖啡遥测走 OTLP 进来，全屋传感器走 MQTT 进来，两者落进**同一批 ClickHouse 表**。整个物理环境只有一个查询面。

## 闭环：从仪表盘到答案 {#closing_the_loop_from_dashboards_to_answers}

我反复回到的一点是：采集数据是容易的那 80%。一张漂亮的 ClickStack 压力曲线仪表盘让人满意，但我不想每次萃取完都去*研究*我的咖啡机。我想在下一杯之前被告知该改什么。

所以最后一块是一个分析 agent，它通过 [ClickHouse MCP server](https://github.com/ClickHouse/mcp-clickhouse) 以**只读**方式查询 ClickHouse。方法学写在一段装满意式咖啡领域知识的 skill prompt 里：

![](https://clickhouse.com/uploads/espresso_jul2026_image4_66beb05238.png)

skill 的其余部分编码了真正的方法：如何把粉饼阻力的变异系数读作通道效应信号、锅炉温度稳定性应该是什么样子、以及压力跟随目标曲线的贴近程度。针对某一杯 shot，agent 拉出它的 trace 和与之匹配的高分辨率 gauge 样本，把这次萃取的参数与同一研磨设置下的历史 shot 相比，然后给出一个判定。下面是一个真实的：

![](https://clickhouse.com/uploads/espresso_jul2026_image5_2546e168a0.png)

那张评分卡上的每一个数字，都是本文前面出现过的 span 属性或 gauge 样本：萃取那一行是 `coffee.shot.duration_ms`、粉量和萃取比例；通道效应是 `coffee.puck.resistance_cv`；温度稳定性和曲线贴合度是设备端的滚动聚合。让它不止是一张漂亮打印件的，是它背后的历史。agent 知道在这个设置下粉饼 CV 1.85 是我的个人最好成绩，也知道在这台磨豆机的研磨 5.6 上、粉饼阻力 15-16 左右出 51 秒的 shot 是正常的，于是它能完全排除研磨这个因素，把真正出错的那一个变量孤立出来：我在 1:2.6 的目标下、几乎刚到 1:1 就把 shot 截断了。每杯 shot 给一条具体修法，判定结果还会写进 Notion，于是有一份「什么有效」的连续记录。

这就是把遥测变成反馈环的那一部分。同一个模式（一个 LLM，带只读数据库访问和领域上下文，坐在 ClickStack 之上）也正是你希望值班工程师的助手在生产遥测上工作的方式。只不过在这里，它恰好对咖啡有主见。

## 咖啡机和我互相教了对方什么 {#what_we_taught_each_other_the_coffee_machine_and_i}

把 espresso 剥掉，这是一个关于「ClickStack 该怎么用」的干净参考实现：

- OTLP 是通用契约。微控制器上一个拍平的 proto 和服务器上一个完整 collector 能互操作，是因为它们在字段编号上达成了一致。说 OTLP，你就在生态里，后端不需要任何特殊处理。
- 埋点绝不能危及它所观测的系统。分出独立的核、丢弃而不阻塞、一把永不与网络调用重叠的 mutex。在每杯 30 秒的尺度上成立；在生产尺度上更成立。
- ClickHouse 让基数不再是问题。每事件 UUID、全分辨率曲线、属性即列。如实存下真正发生过的事，之后精确地查询它。
- 一个后端装下所有东西。咖啡走 OTLP，房子走 MQTT，都在同一批表里，可以一起查。schema 无关意味着*你自己的* schema。
- 仪表盘是故事的中段，不是结尾。真正的胜利是闭上环，把已存的遥测及时变成一个能据此行动的答案。

而公平地说，这些教训是双向的。可观测性教给我的关于咖啡的事，主要就是我不耐烦。数据集里温度稳定性最差的数字都属于我早上的 shot：我把机器打开，等的时间差不多就是咖啡因渴望允许的那么长，然后就在冲煮头还冷着、锅炉正拼命维持温度的时候开始萃取。上面那张评分卡里 3.79°C 的波动，就是「不耐烦」作为一个指标的样子。数据说要把机器好好预热、先放一杯热水空跑一遍，而且可能确实有理由换一台热质量更大的机器。我并不需要数据库再给我一个在这项爱好上花钱的理由，但事已至此。

咖啡机是个带着真实技术栈的玩具问题。这里的一切——OTLP 建模、自定义 collector、列式存储、上层的 agent——都和给任何要紧的东西做埋点是同一个形状。只是闻起来更香。

如果你想在自己的什么东西上试试 ClickStack（一个生产服务，或者一台意式咖啡机），看看这里：[clickhouse.com/use-cases/observability](https://clickhouse.com/docs/use-cases/observability/clickstack/overview)。

---

## 今天就上手

想看看 ClickHouse 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并领取 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1440-get-started-today-sign-up&utm_blogctaid=1440)

---

## 总结

- **资源受限设备上做 OTLP，核心动作是「裁剪 + 保持不变式」**：裁剪 schema 到自包含子集，但字段编号必须逐一对齐上游；裁剪功能到只发必要信号，但「不能阻塞实时环」这条不变式一点不能让。
- **双核分工是这个设计的物理基础**。`xTaskCreatePinnedToCore` 把 TLS 握手挪到 core 1，控制环留在 core 0，于是最坏情况下的网络抖动只影响遥测的完整性，不影响萃取的正确性。
- **快照式加锁比「锁住整个导出流程」正确得多**，代价是几十字节的复制，换来的是 mutex 持有时间从「数秒」降到「微秒」。文中两个崩溃 bug（String 跨线程竞争、12KB 栈不足）都是这个模式的直接产物或受害者——一个靠同一模式修好，一个靠加栈解决。
- **高分辨率与消息大小限制并不冲突**，只要利用 protobuf 「同类型消息可拼接」的性质分块编码，再把累计计数器只写在第一块以避免重复计数。前提是你得有一个最坏情况的主机侧测试和越界检查，手写编码器不能靠「看起来对」。
- **高基数在列式存储里是特性**。`Map(String, String)` 里放每杯唯一的 shot ID，等价于多几行；在标签式 TSDB 里则等价于新的时间序列。这个差别决定了「能不能保住那杯具体的坏 shot 不被聚合掉」。
- **闭环才是价值所在**：采集数据是容易的 80%，把读写分离的 agent（只读 MCP + 领域 skill）接上去、让它给出「下一杯改什么」的一条具体建议，才是这套栈真正兑现的地方。同样模式平移到生产，就是值班助手的形态。前提是链路下游始终在线——设备侧只负责产生 OTLP，任何「设备自己保证送达」的设想都会在队列满、时钟未校准这两处被打破。
