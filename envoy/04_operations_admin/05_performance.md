# Performance & Watchdog

Envoy 的性能监控和看门狗（Watchdog）系统提供了关键的运行时健康检查能力，帮助识别性能瓶颈、阻塞操作和调度问题。通过事件循环指标和可配置的看门狗机制，运维人员可以及时发现并诊断 Envoy 无响应或性能下降的情况。

## 架构与线程模型

Envoy 采用了高效的多线程架构来优化可扩展性和资源利用率。其线程模型遵循以下设计原则：

- **主线程（Main Thread）**：负责处理控制平面（control plane）的处理逻辑，包括配置更新、管理接口、统计信息聚合等非数据路径的操作
- **工作线程（Worker Threads）**：每个工作线程运行独立的事件循环（event loop），处理数据平面（data plane）工作的一部分。这种设计避免了锁竞争，每个工作线程独立处理其负责的连接和请求

这种架构的核心优势在于将事件循环运行在少量线程上，避免了传统多线程模型中的上下文切换开销和锁竞争问题。每个线程都运行非阻塞的事件循环，使用 epoll/kqueue 等高效的 I/O 多路复用机制。

## 事件循环性能指标

Envoy 提供了两个关键的事件循环健康度量指标，用于监控每个线程的运行状态：

### Loop Duration（循环持续时间）

`loop_duration_us` 指标测量事件循环每次迭代的处理时间，单位为微秒。这个指标反映了单次事件循环迭代中所有工作的总耗时，包括：

- 处理就绪的 socket 事件（读/写）
- 执行定时器回调
- 运行延迟删除的对象清理
- 执行各种扩展的处理逻辑

**异常信号**：如果该指标出现异常的长尾值（long-tailed values），可能表明：
- 工作负载在工作线程间分布不均
- 某个扩展中存在长时间的阻塞操作，阻碍了事件循环的正常推进

这是性能诊断的关键指标，因为事件循环被阻塞会直接导致请求处理延迟增加。

### Poll Delay（轮询延迟）

`poll_delay_us` 指标测量 I/O 轮询后，线程从预期唤醒时间到实际唤醒时间之间的延迟，单位为微秒。

**正常行为**：小幅延迟是正常的，因为操作系统内核调度器采用时间片（time-slice）调度机制，线程从阻塞状态恢复到运行状态需要等待调度器分配 CPU 时间片。

**异常信号**：如果该指标值显著升高，很可能表明内核调度器出现延迟，常见原因包括：
- CPU 资源严重不足，线程竞争激烈
- 系统负载过高
- CPU 亲和性配置不当
- 内核调度策略问题

### 启用事件循环统计

这两个指标默认不开启，需要在 bootstrap 配置中显式启用：

```yaml
node:
  id: node1
  cluster: cluster1

stats_sinks:
  - name: envoy.metrics_service
    typed_config:
      "@type": type.googleapis.com/envoy.config.metrics.v3.MetricsServiceConfig
      # ... metrics sink config

# 启用事件循环统计
enable_dispatcher_stats: true

admin:
  address:
    socket_address:
      address: 0.0.0.0
      port_value: 9901
```

**重要警告**：如果使用 statsd 作为统计接收器（sink），启用 dispatcher stats 会产生非常大的数据量。这是因为 statsd 协议没有直方图摘要表示方式，每个直方图观测值都会作为单独的消息发送到 statsd 服务器。在高负载场景下，这可能导致网络带宽和 statsd 服务器压力剧增。建议使用支持直方图的现代指标系统，如 Prometheus。

## 事件循环统计树结构

事件循环指标按照线程类型组织在不同的统计树下：

| 指标名称 | 类型 | 统计树路径 |
|---------|------|-----------|
| `loop_duration_us` | Histogram | 主线程：`server.dispatcher.*`<br>工作线程：`listener_manager.worker_<id>.dispatcher.*` |
| `poll_delay_us` | Histogram | 主线程：`server.dispatcher.*`<br>工作线程：`listener_manager.worker_<id>.dispatcher.*` |

其中 `<id>` 是工作线程的编号（从 0 开始）。例如：
- `listener_manager.worker_0.dispatcher.loop_duration_us`
- `listener_manager.worker_1.dispatcher.poll_delay_us`

**注意**：辅助线程（auxiliary threads）不包含在这些统计中，这些线程通常用于后台任务，不参与主要的请求处理路径。

## 看门狗系统

Envoy 的看门狗（Watchdog）系统提供了自动检测和响应无响应状态的能力。当线程的事件循环长时间未能完成迭代时，看门狗会触发相应的动作。

### 工作原理

看门狗系统为每个被监控的线程维护一个定时器。线程在每次事件循环迭代开始时"喂狗"（touch watchdog），如果在配置的超时时间内没有再次喂狗，看门狗就会触发响应动作。

### 配置示例

看门狗为主线程和工作线程提供独立的配置，因为它们承担不同的工作负载，需要不同的超时阈值：

```yaml
node:
  id: node1
  cluster: cluster1

# 看门狗配置
watchdogs:
  # 主线程看门狗
  main_thread_watchdog:
    miss_timeout: 0.2s          # 标准超时：200ms
    megamiss_timeout: 1s        # 严重超时：1秒
    kill_timeout: 0s            # 不终止进程（设为 0 禁用）
    multikill_timeout: 0s       # 多次严重超时后终止（0 = 禁用）
    
  # 工作线程看门狗
  worker_watchdog:
    miss_timeout: 0.2s          # 标准超时：200ms
    megamiss_timeout: 1s        # 严重超时：1秒
    kill_timeout: 0s            # 不终止进程
    multikill_timeout: 0s       # 多次严重超时后终止（0 = 禁用）
    
admin:
  address:
    socket_address:
      address: 0.0.0.0
      port_value: 9901
```

### 超时级别说明

- **miss_timeout（标准超时）**：线程在此时间内未完成事件循环迭代，计数器会递增，但不会采取激进动作。用于监控和告警。
- **megamiss_timeout（严重超时）**：更长的超时阈值，表示线程严重无响应。触发时会增加 mega_miss 计数器。
- **kill_timeout（终止超时）**：如果设置为非零值，线程在此时间内无响应会导致整个 Envoy 进程被终止。这是最激进的自愈机制，适用于希望容器编排系统（如 Kubernetes）自动重启无响应实例的场景。
- **multikill_timeout（多次严重超时终止）**：如果在此时间窗口内发生多次 megamiss，则终止进程。

### 看门狗统计指标

看门狗系统会发布以下统计指标：

| 指标名称 | 类型 | 描述 |
|---------|------|------|
| `watchdog_miss` | Counter | 标准超时次数 |
| `watchdog_mega_miss` | Counter | 严重超时次数 |

这些指标在多个统计树下发布：

1. **聚合视图**：
   - `main_thread.watchdog_miss` - 主线程的标准超时总数
   - `main_thread.watchdog_mega_miss` - 主线程的严重超时总数
   - `workers.watchdog_miss` - 所有工作线程的标准超时总数
   - `workers.watchdog_mega_miss` - 所有工作线程的严重超时总数

2. **单线程视图**：
   - `server.main_thread.watchdog_miss` - 主线程详细统计
   - `server.worker_0.watchdog_miss` - 工作线程 0 详细统计
   - `server.worker_1.watchdog_miss` - 工作线程 1 详细统计
   - 以此类推

### 诊断价值

看门狗统计指标对诊断无响应问题的根本原因至关重要：

- **频繁的 miss**：可能表明工作负载过重，事件循环处理时间接近或超过预期
- **偶发的 megamiss**：可能是某个特定请求触发了昂贵的操作（如大量内存分配、复杂的正则表达式匹配、阻塞的扩展调用）
- **集中在特定线程的 miss**：表明工作负载分布不均，可能需要调整连接均衡策略
- **高 poll_delay + 低 miss**：表明问题出在内核调度层面，而非 Envoy 自身
- **高 loop_duration + 高 miss**：表明事件循环中存在真正的性能瓶颈

### 扩展点

Envoy 看门狗系统支持通过扩展点注册自定义动作。这允许在检测到无响应时执行自定义逻辑，例如：
- 生成详细的线程堆栈转储
- 触发自定义告警
- 记录额外的诊断信息
- 执行业务特定的降级逻辑

## 设计决策：为什么选择事件循环模型

Envoy 选择事件循环模型而非传统的每连接一线程（thread-per-connection）或每请求一线程（thread-per-request）模型，是基于以下考虑：

1. **可扩展性**：事件循环模型可以在少量线程上处理大量并发连接，避免了线程创建和销毁的开销，以及大量线程带来的内存消耗。

2. **可预测性**：固定数量的线程使得性能调优和容量规划更加可预测。线程数量通常设置为 CPU 核心数，充分利用硬件资源。

3. **缓存友好**：工作线程独立处理其连接，减少了跨线程的数据共享，提高了 CPU 缓存命中率。

4. **避免锁竞争**：每个线程有独立的数据结构，大部分操作无需加锁，减少了锁竞争导致的性能下降。

5. **故障隔离**：一个线程的性能问题不会直接阻塞其他线程，提供了一定程度的故障隔离。

然而，这种模型要求所有操作必须是非阻塞的。任何阻塞操作（如同步文件 I/O、阻塞的网络调用、长时间的 CPU 密集计算）都会阻塞整个事件循环，影响该线程处理的所有连接。这就是为什么看门狗系统如此重要——它能及时发现这类问题。

## 性能调优最佳实践

1. **线程数配置**：将 `--concurrency` 设置为 CPU 核心数（或略少），避免过度订阅导致上下文切换开销。

2. **监控事件循环指标**：持续监控 `loop_duration_us` 和 `poll_delay_us`，设置合理的告警阈值。

3. **避免阻塞操作**：确保所有扩展和过滤器都是非阻塞的。如果必须执行阻塞操作，考虑使用线程池或异步 API。

4. **看门狗配置**：
   - 开发/测试环境：设置较短的超时（100-200ms）以快速发现问题
   - 生产环境：设置合理的超时（200-500ms），避免误报
   - 高负载场景：可适当放宽超时，但不应过于宽松
   - 根据监控数据动态调整

5. **使用合适的指标后端**：避免将 dispatcher stats 发送到 statsd，优先使用 Prometheus 等支持高效直方图的系统。

6. **CPU 亲和性**：在裸机或专用虚拟机上，考虑使用 CPU 亲和性将工作线程绑定到特定核心，减少缓存失效。

7. **分析长尾**：关注指标的 P99、P99.9 而非平均值，长尾延迟往往揭示真正的问题。

## 相关主题

- **Statistics Overview** - Envoy 统计系统的整体架构和配置
- **Runtime Configuration** - 运行时配置和特性开关
- **Admin Interface** - 管理接口，可用于实时查看统计数据和线程状态
- **Hot Restart** - 热重启机制，最小化停机时间
- **Overload Manager** - 过载管理器，在压力下自动降级保护系统
- **Threading Model** - Envoy 线程模型的深入讨论
- **Extensions** - 扩展开发指南，如何编写非阻塞的扩展
- **Debugging** - 调试技巧，包括 CPU profiling 和内存分析
- **Performance Best Practices** - 更全面的性能调优指南
