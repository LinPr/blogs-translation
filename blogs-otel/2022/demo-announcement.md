# 公布 OpenTelemetry 社区演示应用

> 原文标题：Announcing a Community Demo for OpenTelemetry
> 原文链接：<https://opentelemetry.io/blog/2022/demo-announcement/>
> 发布日期：文中未注明

---

## 核心要点

- 10 个应用微服务，支持 6 种语言（C、Go、Java、Node.js、Python 和 Ruby）
- 始终采样（100% 遥测数据被提交）和合成负载生成
- Ruby 支持是在发布日期前 2 周内添加的
- 镜像构建完成后，你可以通过以下地址访问网店：<http://localhost:8080
- 以及 Jaeger UI：<http://localhost:8080/jaeger/ui

## 导读

10 个应用微服务，支持 6 种语言（C、Go、Java、Node.js、Python 和 Ruby）；始终采样（100% 遥测数据被提交）和合成负载生成；Ruby 支持是在发布日期前 2 周内添加的。全文分 5 个小节展开。

---

## TL;DR

OpenTelemetry 社区采用了一个已有的优质演示应用（感谢 [Google](https://github.com/GoogleCloudPlatform/microservices-demo)！），并正在将其做得更好。每个 GA 的 SDK（除 Swift 外）都将被纳入，演示将扩展到指标（Metrics）和日志（Logs），并为每种信号记录典型场景，加入故障注入等等！

如果你想跳过细节，直接克隆我们的[仓库](https://github.com/open-telemetry/opentelemetry-demo)，然后在命令行运行 `docker compose up`[^1]。有几个[技术要求](https://github.com/open-telemetry/opentelemetry-demo-webstore#local-quickstart)，请务必查看。

首次构建演示需要 15-20 分钟，我们鼓励你趁此时间做做拉伸、喝口水。

你的命令行输出应该如下所示：

![Console output](<https://opentelemetry.io/blog/2022/demo-announcement/otel-webstore-app-output.png)

- 镜像构建完成后，你可以通过以下地址访问网店：<http://localhost:8080>

- 以及 Jaeger UI：<http://localhost:8080/jaeger/ui>

恭喜！你现在可以尽情享受购物疗法并提交遥测数据了。真正的胜利。

## 共同体的成功

有几个普遍存在的问题是我们联合开发演示应用的推动力。

随着 OpenTelemetry 日趋成熟，用户和企业越来越多地寻找最佳实践指南，以了解如何将服务接入新范式，或寻找演示应用以便自己试用新工具。然而，社区工作组和供应商缺乏一个统一的、成熟的平台来展示其技术。光靠"Hello World"只能走这么远。

多个供应商编写了自己的演示应用，但完全由自己负责开发和持续支持。现有演示应用各有不足：缺少语言支持、后端选择受限，且过度依赖插桩库。

### 项目目标

- 为开发者提供一个强大的示例应用，用于学习 OpenTelemetry 插桩。
- 为可观测性供应商提供一个单一的、支持良好的演示平台，供其进一步定制或开箱即用。
- 为 OpenTelemetry 社区提供一个"活的"制品，展示 OTel API、SDK 和工具的功能与能力。
- 为 OpenTelemetry 维护者和工作组提供一个平台，在接近现实的场景中展示新功能/概念。

## 当前状态

作为起点，我们选择了流行的 GCP 微服务演示的一个 fork。我们的首个功能改进是将项目整合到单个 docker compose 文件中以简化本地部署，更新文档，并用一个 Ruby 示例替换了原有服务。除此之外，GCP 演示的现有功能集保持不变：

- 10 个应用微服务，支持 6 种语言（C#、Go、Java、Node.js、Python 和 Ruby）
  - Ruby 支持是在发布日期前 2 周内添加的
- 设计为在本地通过 docker 运行
- 使用 Redis 缓存
- 使用插桩库做自动插桩，支持 gRPC、Redis 和 HTTP 库的 Tracing
- Jaeger 可视化分布式 trace，由 OpenTelemetry collector 转发
- 始终采样（100% 遥测数据被提交）和合成负载生成

> 💡 **译注**：演示应用刻意选择 100% 采样，而不是像生产环境那样按比例抽样：它的流量来自合成负载生成器，一次 `docker compose up` 产生的数据量本就不大，只有保留全部 span 才能保证读者随手点开任意一次请求都能看到完整调用链。真实生产里照搬同样的策略，成本会随流量线性上涨——采样决策更适合放在 Collector 的 sampling processor 里，而不是写死在应用代码中。

### 当前架构

![Current architecture](<https://opentelemetry.io/blog/2022/demo-announcement/current-demo-architecture.png)

### BYOB（自带后端）

Jaeger 很棒（真的），但如果你想用自己选择的 APM 供应商试试呢？你可以通过简单地修改 [Collector 配置文件](https://github.com/open-telemetry/opentelemetry-demo#bring-your-own-backend) 来使用供应商的 Collector exporter，或使用供应商对我们演示的 fork，将数据发送到你偏好的后端。

Lightstep 刚刚发布了一篇[精彩博文](https://lightstep.com/blog/observability-mythbusters-how-hard-is-it-to-get-started-with-opentelemetry)，介绍如何从他们的 fork 版本开始发送数据以驱动其体验。

## 未来状态

### 即将推出的新功能

我们有很多正在计划或进行中的激动人心的改进，旨在将这个应用变成展示 OpenTelemetry 全部威力的典范。以下是即将推出的功能的不完全列表，但我们不限于这些：

- 以下语言的示例：[C++](https://github.com/open-telemetry/opentelemetry-demo/issues/36)、Erlang/Elixir、[PHP](https://github.com/open-telemetry/opentelemetry-demo/issues/34) 和 [Rust](https://github.com/open-telemetry/opentelemetry-demo/issues/35)
- 为所有 GA SDK 扩展对 [Metrics](https://github.com/open-telemetry/opentelemetry-demo/issues/43) 和 [Logs](https://github.com/open-telemetry/opentelemetry-demo/issues/44) 的支持
- 用于消费 Metrics 的可视化组件
- 多种插桩技术的实现
- 使用 sidecar 中 agent 的自动插桩
- 所有信号的手动插桩
- [服务级别目标](https://github.com/OpenSLO/OpenSLO#slo)（SLO）定义与跟踪
- 在需要时引入更多插桩库
- 展示添加 [Baggage](https://github.com/open-telemetry/opentelemetry-demo/issues/100) 和其他自定义标签的能力
- 继续构建在其他云原生技术之上，例如：
  - Kubernetes
  - gRPC
  - [OpenFeature](https://github.com/open-feature)
  - [OpenSLO](https://github.com/OpenSLO/OpenSLO)
  - 等等
- 增强的 OpenTelemetry Collector 网关能力，用于接入、转换和导出
- 基于概率的采样
- 功能标志（feature flag）服务，演示故障注入等各种场景，以及如何从依赖功能标志的服务中发出遥测数据

### 未来架构

![Future architecture](<https://opentelemetry.io/blog/2022/demo-announcement/future-demo-architecture.png)

## 展望

我们仍处于旅程的起点，但这个项目背后有强劲的势头。如果你有兴趣贡献，我们非常欢迎你的支持。GitHub 仓库中有关于如何参与的链接，你可以在那里[跟踪我们的整体进度](https://github.com/open-telemetry/opentelemetry-demo/issues)。

### 相关链接

- [演示要求](https://opentelemetry.io/docs/demo/requirements/)
- [参与贡献](https://github.com/open-telemetry/opentelemetry-demo#contributing)

[^1]: `docker-compose` 已弃用。详见 [Migrate to Compose V2](https://docs.docker.com/compose/)。

---

## 总结

**关键结论**

- 10 个应用微服务，支持 6 种语言（C、Go、Java、Node.js、Python 和 Ruby）
- 始终采样（100% 遥测数据被提交）和合成负载生成
- Ruby 支持是在发布日期前 2 周内添加的

**行文脉络**

- TL;DR
- 共同体的成功
- 当前状态
- 未来状态
- 展望

*（本段由正文结构与核心要点自动整理。）*
