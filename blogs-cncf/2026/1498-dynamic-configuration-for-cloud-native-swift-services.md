# 云原生 Swift 服务的动态配置

> 原文标题：Dynamic configuration for cloud native Swift services
> 原文链接：https://www.cncf.io/blog/2026/06/01/dynamic-configuration-for-cloud-native-swift-services/
> 发布日期：2026-06-01
> 原文作者：Joe Heck（Swift 文档工作组、Apple）

---

## 核心要点

- Swift Configuration 1.0 已可用于生产，补上了 Swift 服务在配置管理上长期缺失的三件事：分层 provider 与显式优先级、文件热重载、不可变配置快照。
- provider 链按书写顺序决定优先级，第一个有值的 provider 生效，无需任何隐式规则；`log.level` 这类点号 key 会自动映射成 `LOG_LEVEL` 环境变量。
- `ReloadingFileProvider` 轮询挂载的 ConfigMap 文件，默认 15 秒间隔；但 Kubernetes 自身把改动传播到卷里通常还要 1–2 分钟，轮询间隔无法缩短这段窗口。
- 快照的原子性是协议级保证，不只是 `ReloadingFileProvider` 的实现细节：整张 key-value map 一次性替换，读者不可能看到半个更新。
- 重载解析失败时保留上一个可用的好快照，服务继续用旧配置运行，失败只写日志，不会变成一次宕机。
- 两阶段装配（先 bootstrap `ConfigReader`，再叠加动态 provider）是为了打破循环依赖：`ReloadingFileProvider` 需要先从静态配置读到文件路径与轮询间隔。

## 导读

Swift 服务早已跑在 ConfigMap、容器、声明式部署这套云原生设施上，但配置管理一直停留在「读环境变量 + 手写解析 YAML」的阶段。这篇文章介绍 Apple 的 Swift Configuration 库如何把这件小事做对：用显式的 provider 优先级链替代隐式约定，用快照原子性消灭热重载时的 torn read，用 watch API 让服务在值变化时立刻反应而不是等下一次请求。文中以一个完整的 Kubernetes 服务为例，从 provider 装配、ConfigMap 挂载、到 Hummingbird 集成逐段给出代码。如果你在写 Linux 上的 Swift 服务，或者只是想理解「配置热重载到底难在哪里」，这篇给的是可直接照抄的实现路径。

---

现代 Swift 服务越来越多地与支撑当今 Kubernetes 生态的那套云原生基础设施共存——包括 ConfigMap、容器化工作负载、声明式部署与服务生命周期管理。Prometheus、OpenTelemetry 这类项目帮助分布式系统在可观测性与运维模式上完成了标准化，但 Swift 服务的配置管理相对来说仍然零散。

Swift 确实被用于在 Linux 上构建生产服务，受益于现代并发模型、内存与数据竞争安全保证，以及出色的性能特征。但在实践中，配置常常是手工拼起来的：用 `ProcessInfo.environment` 读环境变量，用 YAML、JSON 之类格式直接解析文件。

这些做法在简单场景下够用，但它们留下了若干未解决的运维问题：

- 没有标准模型来描述多个配置源如何组合，也没有明确的优先级排序
- 从 ConfigMap 挂载卷重载配置时，在有实时流量的情况下可能产生 torn read
- 如果重载发生在请求处理中途，单个请求可能观察到不一致的配置状态

Swift Configuration 就是为了填补这些缺口而构建的。它提供带显式优先级规则的分层 provider 模型、面向 Kubernetes 风格 ConfigMap 卷设计的文件热重载，以及不可变的配置快照——保证运行时更新期间，读者观察到的配置视图始终一致。

本文用一个完整的 Kubernetes 服务为例，把上述模式走一遍。

## 读取配置：reader、provider 与层级

Swift Configuration 库把「读取配置」和「提供配置」分开。一个 `ConfigReader` 接收一个有序的、遵从 `ConfigProvider` 的类型列表。对某个给定 key，第一个有值的 provider 生效。优先级链由你显式组合。

在生产环境中，常见的做法是把优先级最高的 provider 排在最前面：

```
// Providers are initialized asynchronously: 
EnvironmentVariablesProvider reads
// the process environment and .env file at initialization, so the initialization 
// is asynchronous.
async let staticProviders: [(any ConfigProvider)] = [
   CommandLineArgumentsProvider(),
   EnvironmentVariablesProvider(),
   EnvironmentVariablesProvider(environmentFilePath: ".env", 
allowMissing: true),
   InMemoryProvider(values: [
       "log.level": "info",
       "config.filePath": "/etc/config/appsettings.yaml",
       "config.pollIntervalSeconds": 15,
       "http.serverName": "my-service",
   ]),
]
```

在上面的例子里，CLI 参数覆盖环境变量，环境变量覆盖 `.env` 文件，内存中的默认值作为兜底。优先级顺序就是 provider 的排列顺序。没有任何隐式行为，新增或重排一个源都只是一行改动。

下图是这条 provider 链的查找顺序：

{{< figure src="/images/posts/cncf/1498-dynamic-configuration-for-cloud-native-swift-services/01-provider-chain.svg"
    caption="provider 链：自上而下查找，第一个有值的 provider 生效后即停止；把 InMemoryProvider 放在最底层作为兜底，意味着任何 key 都有一个确定值，不会出现「未配置」导致的运行时崩溃。" >}}

把一个或多个 provider 收集起来传给 `ConfigReader`，之后就用它读取值：

```
let initConfig = ConfigReader(providers: staticProviders)
```

从配置 provider 读取值：

```
let logLevel = initConfig.string(
    forKey: "log.level",
    as: Logger.Level.self,
    default: .info
)
```

Swift Configuration 中的 key 用点号表示层级。作用域 reader 让某个组件可以只从配置的某个子树读取，不必写完整 key 路径：

```
let httpConfig = initConfig.scoped(to: "http")
// reads "http.port", "http.host" as just "port", "host"
```

对原生不支持点号语法的 provider（比如环境变量和 `.env` 文件），点号 key 会被自动转换。例如 `log.level` 这个 key 会映射到环境变量 `LOG_LEVEL`。同一个 key 名在所有 provider 类型上都能用，不需要任何手工映射。

## 从 ConfigMap 热重载

静态 provider 处理那些运行时不会变化的引导配置值，但有些值需要在服务运行期间改变。对那些必须不重启就生效的值——功能开关、限流阈值、连接池大小——使用动态 provider。

`ReloadingFileProvider` 是一个内建 provider，它监视文件变化，并在每次文件更新时提供一致的快照。在 Kubernetes 里，把 `ConfigMap` 挂载为卷，把 provider 指向挂载路径即可。Kubernetes 负责文件更新，`ReloadingFileProvider` 负责重载。

Swift Configuration 自带 YAML 与 JSON provider。任何人都可以实现 `ConfigProvider` 来增加新格式——例如社区已经做好了一个 [TOML reader](https://github.com/mattt/swift-configuration-toml)。下面的例子建立了一个基于 YAML 的重载 provider，它从静态配置里读取文件路径：

```
let reloadingProvider = try await 
ReloadingFileProvider<YAMLSnapshot>(
   config: initConfig.scoped(to: "config")
)
```

由于 provider 被限定在 `config` 这个 key 之下，它会从初始的 `ConfigReader` 读取 `config.filePath` 和 `config.pollIntervalSeconds`。

再装配一个组合配置 reader，把动态 provider 叠在最上层，供整个服务使用：

```
let config = ConfigReader(
   providers: [reloadingProvider] + staticProviders
)
```

在 Kubernetes 一侧，配置存放在 `ConfigMap` 里。其结构与你代码的期望对应——嵌套的 YAML key 对应你传给 `ConfigReader` 的点号 key：

```
---
apiVersion: v1
kind: ConfigMap
metadata:
name: my-service-config
data:
appsettings.yaml: |
   app:
     name: "production"
```

Deployment manifest 把 ConfigMap 卷接入容器，并设置 provider 将要监视的文件路径——完整 manifest 在[仓库示例](https://github.com/apple/swift-configuration/tree/main/Examples/reloading-example)中：

```
containers:
- name: http-server
image: reloading-example:latest
env:
- name: LOG_LEVEL
value: "debug"
# location of the configuration file mounted from ConfigMap
- name: CONFIG_FILE_PATH
value: "/etc/config/appsettings.yaml"
volumeMounts:
- name: config-volume
```

当你用更新后的 `ConfigMap` 执行 `kubectl apply`，Kubernetes 会把改动传播到挂载卷。这通常需要一两分钟，取决于 kubelet 同步周期和集群的 `ConfigMap` 缓存 TTL。轮询间隔控制 provider 多快检测到文件变化，但它并不能缩短 Kubernetes 的传播窗口。默认轮询间隔是 15 秒：足够在文件落地后及时拿到变更，又不会给文件系统带来不必要的负载。

下图是从 ConfigMap 到读者的完整重载路径：

{{< figure src="/images/posts/cncf/1498-dynamic-configuration-for-cloud-native-swift-services/02-reload-snapshot.svg"
    caption="重载路径：Kubernetes 负责让新文件可见（1–2 分钟量级），ReloadingFileProvider 负责在检测到变化后原子地替换整份快照；解析失败时保留上一个好快照，因此坏配置不会导致服务不可用。" >}}

## 监视特定的值

有些场景下，服务需要在某个配置值变化的瞬间就做出反应，而不是等下一次请求时读到新值。`ConfigReader` 暴露了一套由 Swift async/await 支撑的 watch API。

下面的例子是一个简单的长期运行任务，它遵从 [Swift Service Lifecycle](https://github.com/swift-server/swift-service-lifecycle) 库的 `Service` 协议。它使用 `ConfigReader` 的 watch API，在文件变化时记录更新。

```
struct ConfigWatchReporter: Service {
   let config: ConfigReader
   let logger: Logger
   func run() async throws {
       try await self.config.scoped(to: "app")
       .watchString(forKey: "name", default: "unset") { updates 
in
           for try await update in 
updates.cancelOnGracefulShutdown() {
               logger.info("Received a configuration change: 
\(update)")
           }
       }
   }
}
```

watch API 以异步序列的形式提供更新；`cancelOnGracefulShutdown()` 保证服务能干净地关闭。装配应用时，把这个 reporter 和 `ReloadingFileProvider` 一起注册：

```
let configReporter = ConfigWatchReporter(config: config, logger: 
logger)
let app = Application(
   router: router,
   configuration: ApplicationConfiguration(reader: 
config.scoped(to: "http")),
   services: [
       reloadingProvider,
       configReporter,
   ],
   logger: logger
)
```

## 一致的快照与 torn read

热重载——无论是通过 `ReloadingFileProvider` 轮询，还是通过 watch API 观察——都带来一个值得正面处理的微妙问题：如果同一个请求里的两次读取观察到了不同版本的配置，你就遇到了 torn read。想象一个中间件从配置里读取限流上限，而它之后执行的 handler 读同一个 key 却看到不同的值，因为文件在中间重载了。torn read 是不确定的，而且在测试里极难稳定复现。

Swift Configuration 通过快照防止这种情况。配置快照是对某一时点配置状态的不可变捕获。原子性是**协议级**保证：每个 provider 都必须提供它，不只是 `ReloadingFileProvider`。重载触发时，provider 用一次原子赋值替换快照引用——整张 key-value map 一次替换，而不是逐条替换。任何读者都不可能观察到部分更新。

快照还防住了另一个相关风险：畸形的重载。如果一次重载产出了无效或无法解析的结果，`ReloadingFileProvider` 会保留最后一份已知可用的快照，而不是替换掉它。你的服务继续基于上一份有效配置运行，provider 会把这次失败的重载记进日志，这样你可以去排查而不用经历一次宕机。

如果你的操作涉及多次读取，并且需要在这些读取之间保证一致的视图，可以直接从 [provider API](https://swiftpackageindex.com/apple/swift-configuration/1.1.0/documentation/configuration/configreader/snapshot()) 捕获一份快照。

> 💡 **译注**：为什么「快照原子性」要上升成协议级要求，而不是由 `ReloadingFileProvider` 自己做好就行？因为 torn read 的成因不限于文件重载：任何 provider 只要在读取时做惰性求值、分块拼装或者按 key 分别加锁，就同样可能让一次请求内的两次读取落在不同的配置版本上。把它写进 `ConfigProvider` 协议，意味着「你实现的任何配置源都不许违反这条」，调用方因此可以把一致性当成前提，而不必在每个读取点上防御。

## 把各部分组装起来：Hummingbird 集成

各个部件都就位之后，下面看它们如何组装成一个可工作的 Kubernetes 服务，使用 [Hummingbird](https://hummingbird.codes/)。

本文对应的完整可运行示例（含 Kubernetes manifest）在仓库的 [reloading-example](https://github.com/apple/swift-configuration/tree/main/Examples/reloading-example) 目录中。

应用先从一份静态配置装配出来。这份静态配置负责引导一个重载 provider，随后所有 provider 合并成一个配置 reader，交给 [Hummingbird](https://hummingbird.codes/) 应用。

```
func buildApplication(initialConfigProviders: [(any 
ConfigProvider)]) async throws
   -> some ApplicationProtocol
{

// Create an initial configuration reader to bootstrap readers
// that depend on it, such as a ReloadingFileProvider, and
// setting up logging.
let initConfig = ConfigReader(providers: initialConfigProviders)

   let logger = {
       var logger = Logger(label: initConfig.string(
           forKey: "http.serverName",
           default: "default-HB-server"
       ))
       logger.logLevel = initConfig.string(
           forKey: "log.level",
           as: Logger.Level.self,
           default: .info)
       return logger
   }()

// Create a dynamic configuration provider that watches a file
// for changes. When the file changes, it reloads. The file path and
// polling interval are read from the initial configuration reader.
let reloadingProvider = try await 
ReloadingFileProvider<YAMLSnapshot>(
       config: initConfig.scoped(to: "config")
   )
// Assemble a final configuration reader that includes
// the dynamic provider
let config = ConfigReader(
       providers: [reloadingProvider] + initialConfigProviders,
       accessReporter: AccessLogger(logger: logger)
   )

   let configReporter = ConfigWatchReporter(
       config: config,
       logger: logger)

// Assemble the routes for the app.
let router = try buildRouter(config: config)

// Create the hummingbird app and add the services to it.
// This runs a background service that watches for filesystem
// changes for configuration, and another that reports changes
// to a specific configuration value.
let app = Application(
       router: router,
       configuration: ApplicationConfiguration(reader: 
config.scoped(to: "http")),
       services: [
           reloadingProvider,
           configReporter,
       ],
       logger: logger
   )
   return app
}
```

之所以需要「先 bootstrap `ConfigReader`、再得到完整 reader」这种两阶段模式，是因为 `ReloadingFileProvider` 必须先知道文件路径和轮询间隔才能启动。从初始的静态 provider 读到这两个值，再把动态 provider 叠在上面，就避开了循环依赖。

完整的 `ConfigReader` 使用绑定到应用 logger 的 `AccessLogger`。`AccessLogger` 记录每一次配置值访问，并确保密钥不会被明文写进日志。

## 上手

要把 Swift Configuration 加进你自己的 package，在把依赖加到项目 `Package.swift` 时，记得选中你需要的功能对应的 [traits](https://docs.swift.org/swiftpm/documentation/packagemanagerdocs/packagetraits/)。

下面的例子展示了在默认 provider 之外，额外启用 reloading、YAML 和命令行参数三个 trait：

```
.package(
   url: "https://github.com/apple/swift-configuration.git",
   from: "1.0.0",
   traits: [.defaults, "CommandLineArguments", "Reloading", 
"YAML"]
)
```

## 参与进来

Swift Configuration 的文档在 [Swift Package Index](https://swiftpackageindex.com/apple/swift-configuration/documentation/configuration) 上，[YouTube](https://www.youtube.com/watch?v=I3lYW6OEyIs) 上有视频讲解，[Swift Blog](https://www.swift.org/blog/) 上还有一篇[介绍其能力](https://www.swift.org/blog/swift-configuration-1.0-released/)的文章。

Swift Configuration 已经到 1.0，可用于生产。[遇到问题可以开 issue](https://github.com/apple/swift-configuration/issues)，也请查看 [CONTRIBUTING 指南](https://github.com/apple/swift-configuration/blob/main/CONTRIBUTING.md) 来提交 pull request。provider 协议是开放的——如果你的技术栈需要的格式或来源还不存在，你可以自己实现。我们很希望听到它在你的场景里表现如何，以及你在用 Swift 写生产服务时还缺什么。

---

## 总结

- **配置优先级应当显式写在代码里，而不是藏在加载顺序里。** provider 数组的排列就是优先级定义，没有隐式覆盖规则；这比「环境变量总是赢」之类的约定更容易审查，也更容易在事故复盘时讲清楚某个值是从哪来的。
- **点号 key 的统一映射消掉了一整类 bug。** `log.level` 在不同 provider 上映射成 `LOG_LEVEL` 或嵌套 YAML，同一份配置代码因此可以同时跑在 CLI、环境变量与文件三种来源上。
- **热重载有两段延迟，只有一段受你控制。** kubelet 把 ConfigMap 改动传播到卷需要 1–2 分钟，这是 Kubernetes 的窗口；15 秒轮询只决定文件落地后多快被发现。把这两者混为一谈会让人误以为调小轮询间隔就能加快发布。
- **快照是解决 torn read 的正确抽象。** 整张 map 原子替换，读者要么看到旧版本要么看到新版本；协议级要求意味着换成任何 provider 实现都不会破坏这个保证。
- **坏配置应当降级而不是崩溃。** 解析失败时保留上一个好快照，让一次手误的 `kubectl apply` 变成一条日志，而不是一次故障。
- **两阶段装配是依赖顺序的自然结果。** 动态 provider 的启动参数本身来自静态配置，拆成 bootstrap reader 与最终 reader 两步，比引入全局单例或延迟初始化更干净。
