# OpenTelemetry 博客中文翻译集

本目录收录了 https://opentelemetry.io/blog/ 上从 2019 年到 2026 年的全部博客文章的简体中文翻译，共计 **287 篇**。

## 翻译规范

- 每篇文章为一个独立的 `.md` 文件，按年份存放于 `YYYY/` 目录下，文件名为原文 slug。

- 文件头部包含中文标题、原文标题、原文链接、发布日期的引用块（blockquote），随后以 `---` 分隔正文。

- 对难点概念（OTLP、Span、Context Propagation、Sampler、Collector 组件、SemConv、Cardinality、OTTL、Profiling、GenAI 可观测性、eBPF 等）补充了 `💡 译注` 备注。

- 在描述架构、数据流、协议分层、采样决策等处，补充了 ASCII 字符示意图帮助理解。

- 代码块、配置（YAML/JSON/TOML）、URL、包名/类名/方法名、专有名词保留原文不译。


## 目录结构


```
blogs-otel/
├── 2019/   (1 篇)
├── 2021/   (9 篇)
├── 2022/   (36 篇)
├── 2023/   (61 篇)
├── 2024/   (43 篇)
├── 2025/   (62 篇)
└── 2026/   (75 篇)
```


> 注：OpenTelemetry 博客站点 2020 年无文章，故无该年目录。


## 各年篇目索引


### 2019 年（1 篇）

| # | 中文标题 | 原文 slug |
|---|---------|----------|
| 1 | OpenTelemetry 治理委员会详解 | [`opentelemetry-governance-committee-explained`](./2019/opentelemetry-governance-committee-explained.md) |

### 2021 年（9 篇）

| # | 中文标题 | 原文 slug |
|---|---------|----------|
| 1 | 在 Kubernetes 中使用 OpenTelemetry 自动插桩 / Agent | [`auto-instrumentation-k8s`](./2021/auto-instrumentation-k8s.md) |
| 2 | 欢迎新一届 2021 OpenTelemetry 治理委员会 | [`otel-gc`](./2021/otel-gc.md) |
| 3 | OpenTelemetry C++ v1.0——现状与展望 | [`cpp`](./2021/cpp.md) |
| 4 | 用 OpenTelemetry 做基于追踪的测试：认识开源工具 Malabi | [`malabi`](./2021/malabi.md) |
| 5 | 宣布 2021 OpenTelemetry 治理委员会选举 | [`gc-election`](./2021/gc-election.md) |
| 6 | OpenTelemetry Collector 达成追踪稳定性里程碑 | [`collector`](./2021/collector.md) |
| 7 | OpenTelemetry Swift 1.0 Beta | [`swift`](./2021/swift.md) |
| 8 | 宣布 OpenTelemetry Python 1.0 | [`python`](./2021/python.md) |
| 9 | OpenTelemetry 纪念 2021 国际妇女节 | [`womens-day`](./2021/womens-day.md) |

### 2022 年（36 篇）

| # | 中文标题 | 原文 slug |
|---|---------|----------|
| 1 | eBay 为何以及如何转向 OpenTelemetry | [`why-and-how-ebay-pivoted-to-opentelemetry`](./2022/why-and-how-ebay-pivoted-to-opentelemetry.md) |
| 2 | 在 HashiCorp Nomad 上运行 OpenTelemetry Demo 应用 | [`otel-demo-app-nomad`](./2022/otel-demo-app-nomad.md) |
| 3 | 终端用户讨论组：新增 APAC 场次公告！ | [`end-user-discussion-group-apac`](./2022/end-user-discussion-group-apac.md) |
| 4 | OpenTelemetry Demo 前端大改造（从 Go 到 Next.js） | [`frontend-overhaul`](./2022/frontend-overhaul.md) |
| 5 | 用原生 OTLP 支持 Jaeger | [`jaeger-native-otlp`](./2022/jaeger-native-otlp.md) |
| 6 | 来自 KubeCon 的 OpenTelemetry 项目与路线图更新 | [`kubecon-na-project-update`](./2022/kubecon-na-project-update.md) |
| 7 | OpenTelemetry Demo 正式 GA！ | [`announcing-opentelemetry-demo-release`](./2022/announcing-opentelemetry-demo-release.md) |
| 8 | 宣布 2022 治理委员会选举结果 | [`gc-election-results`](./2022/gc-election-results.md) |
| 9 | 用 OpenTelemetry OpAMP 动态修改服务遥测 | [`opamp`](./2022/opamp.md) |
| 10 | 在 GCP 上使用 Collector Builder 与示例配置 | [`collector-builder-sample`](./2022/collector-builder-sample.md) |
| 11 | 2022 年 OpenTelemetry 治理委员会最终候选人名单 | [`gc-candidates`](./2022/gc-candidates.md) |
| 12 | 来 KubeCon NA 2022 参加 OpenTelemetry 演讲与活动吧 | [`kubecon-na`](./2022/kubecon-na.md) |
| 13 | KubeCon NA 2022 上的 OTel Unplugged！ | [`otel-unplugged-kubecon-na`](./2022/otel-unplugged-kubecon-na.md) |
| 14 | OpenTelemetry 社区经理（Community Manager）亮相 | [`announcing-community-manager`](./2022/announcing-community-manager.md) |
| 15 | 用 OpenTelemetry 实现 Tail Sampling：为什么有用、怎么做、以及需要考虑什么 | [`tail-sampling`](./2022/tail-sampling.md) |
| 16 | 我们如何用 OpenTelemetry 修复 OpenTelemetry 中的一个 bug | [`debug-otel-with-otel`](./2022/debug-otel-with-otel.md) |
| 17 | 2022 年 OpenTelemetry 治理委员会选举启动 | [`gc-elections`](./2022/gc-elections.md) |
| 18 | 暴露 Collector 以实现跨集群通信 | [`k8s-otel-expose`](./2022/k8s-otel-expose.md) |
| 19 | 使用 OpenTelemetry 为 Apache Kafka 客户端做插桩 | [`instrument-kafka-clients`](./2022/instrument-kafka-clients.md) |
| 20 | 指数直方图：更好的数据，零配置 | [`exponential-histograms`](./2022/exponential-histograms.md) |
| 21 | Go Web 应用插桩 | [`go-web-app-instrumentation`](./2022/go-web-app-instrumentation.md) |
| 22 | 学习如何用 OpenTelemetry 为 NGINX 做插桩 | [`instrument-nginx`](./2022/instrument-nginx.md) |
| 23 | OpenTelemetry 实践：Kubernetes 与 Collector | [`otel-in-practice`](./2022/otel-in-practice.md) |
| 24 | OpenTelemetry .NET 自动插桩的指标信号支持 | [`dotnet-instrumentation-metrics`](./2022/dotnet-instrumentation-metrics.md) |
| 25 | 面向 OpenTelemetry 终端用户的新资源：连接与发现最佳实践 | [`new-end-user-resources`](./2022/new-end-user-resources.md) |
| 26 | 利用 Kubernetes 元数据改进故障排查 | [`k8s-metadata`](./2022/k8s-metadata.md) |
| 27 | 公布 OpenTelemetry 社区演示应用 | [`demo-announcement`](./2022/demo-announcement.md) |
| 28 | 学习如何用 OpenTelemetry 为 Apache HTTP Server 做插桩 | [`instrument-apache-httpd-server`](./2022/instrument-apache-httpd-server.md) |
| 29 | OpenTelemetry 指标发布候选版 | [`metrics-announcement`](./2022/metrics-announcement.md) |
| 30 | OpenTelemetry .NET 自动插桩发布首个 Beta 版 | [`dotnet-instrumentation-first-beta`](./2022/dotnet-instrumentation-first-beta.md) |
| 31 | Knative 中的分布式追踪 | [`knative`](./2022/knative.md) |
| 32 | Apache APISIX 集成 OpenTelemetry 采集追踪数据 | [`apisix`](./2022/apisix.md) |
| 33 | OpenTelemetry Tuesdays，告别！ | [`otel-tuesday-v1-sunset`](./2022/otel-tuesday-v1-sunset.md) |
| 34 | OpenTelemetry Node.js 追踪问题排查清单 | [`troubleshooting-nodejs`](./2022/troubleshooting-nodejs.md) |
| 35 | 欢迎来到 OpenTelemetry 博客 | [`welcome`](./2022/welcome.md) |
| 36 | OpenTelemetry Erlang/Elixir、JavaScript 和 Ruby v1.0（Medium） | [`v1.0-trio`](./2022/v1.0-trio.md) |

### 2023 年（61 篇）

| # | 中文标题 | 原文 slug |
|---|---------|----------|
| 1 | OpenTelemetry 背后的人们 | [`humans-of-otel`](./2023/humans-of-otel.md) |
| 2 | 用 OpenTelemetry 观测你的 Spring Native Image 应用 | [`spring-native`](./2023/spring-native.md) |
| 3 | OpenTelemetry in Focus：为成功的 2023 年收官 | [`otel-in-focus-break`](./2023/otel-in-focus-break.md) |
| 4 | 用 OpenTelemetry Collector 接收任意自定义指标 | [`any-metric-receiver`](./2023/any-metric-receiver.md) |
| 5 | OTel 组件性能基准测试 | [`perf-testing`](./2023/perf-testing.md) |
| 6 | 使用 OpenTelemetry Python 收集日志 | [`logs-collection`](./2023/logs-collection.md) |
| 7 | 为 Otterize network mapper 添加 OpenTelemetry 支持 | [`otterize-otel`](./2023/otterize-otel.md) |
| 8 | 使用 OpenTelemetry Protocol with Apache Arrow 实现遥测流量 10 倍压缩 | [`otel-arrow`](./2023/otel-arrow.md) |
| 9 | OpenTelemetry 在 KubeCon North America 2023 的 Contribfest | [`contribfest-na`](./2023/contribfest-na.md) |
| 10 | 经验报告：在 Cloud Foundry 中采用 OpenTelemetry 指标 | [`cloud-foundry`](./2023/cloud-foundry.md) |
| 11 | OpenTelemetry Demo 1.6 发布 | [`otel-demo-16`](./2023/otel-demo-16.md) |
| 12 | Tyk API Gateway 的原生 OpenTelemetry 集成 | [`tyk-api-gateway`](./2023/tyk-api-gateway.md) |
| 13 | HTTP 语义约定宣布稳定 | [`http-conventions-declared-stable`](./2023/http-conventions-declared-stable.md) |
| 14 | 欢迎使用 OpenTelemetry 集成徽章！ | [`integrations`](./2023/integrations.md) |
| 15 | OpenTelemetry in Focus：2023 年 10 月 | [`otel-in-focus-10`](./2023/otel-in-focus-10.md) |
| 16 | 公布 2023 年治理委员会选举结果 | [`gc-election-results`](./2023/gc-election-results.md) |
| 17 | Open Agent Management Protocol（OpAMP）2023 年现状 | [`opamp-status`](./2023/opamp-status.md) |
| 18 | OTel 终端用户工作组呈现：可观测性未来圆桌讨论 | [`euwg-future-of-observability-panel`](./2023/euwg-future-of-observability-panel.md) |
| 19 | 2023 年 OpenTelemetry 治理委员会最终候选人名单 | [`gc-candidates`](./2023/gc-candidates.md) |
| 20 | 使用 OpenTelemetry 实现可移植的合成式 HTTP 测试 | [`synthetic-testing`](./2023/synthetic-testing.md) |
| 21 | OTel Go metric SDK 首个稳定版发布 | [`otel-go-metrics-sdk-stable`](./2023/otel-go-metrics-sdk-stable.md) |
| 22 | 来 KubeCon NA 2023 参加 OpenTelemetry 演讲与活动 | [`kubecon-na`](./2023/kubecon-na.md) |
| 23 | OpenTelemetry in Focus：2023 年 9 月 | [`otel-in-focus-09`](./2023/otel-in-focus-09.md) |
| 24 | 宣布 2023 年 OpenTelemetry 治理委员会选举 | [`gc-elections`](./2023/gc-elections.md) |
| 25 | 想为 OpenTelemetry 贡献代码？我是这样做的 | [`contributing-to-otel`](./2023/contributing-to-otel.md) |
| 26 | OpenTelemetry .NET 自动插桩达到 1.0.0 版本 | [`otel-dotnet-auto-instrumentation`](./2023/otel-dotnet-auto-instrumentation.md) |
| 27 | 在 Collector 中迁移 away from Jaeger exporter | [`jaeger-exporter-collector-migration`](./2023/jaeger-exporter-collector-migration.md) |
| 28 | OpenTelemetry PHP 发布候选版本 | [`php-rc-release`](./2023/php-rc-release.md) |
| 29 | OpenTelemetry in Focus：2023 年 8 月 | [`otel-in-focus-08`](./2023/otel-in-focus-08.md) |
| 30 | OpenTelemetry in Focus：2023 年 7 月 | [`otel-in-focus-07`](./2023/otel-in-focus-07.md) |
| 31 | 对 OpenTelemetry Demo 进行基于 Trace 的测试 | [`testing-otel-demo`](./2023/testing-otel-demo.md) |
| 32 | 终端用户问答系列：在 Lightstep 迁移到 OTel | [`end-user-q-and-a-04`](./2023/end-user-q-and-a-04.md) |
| 33 | OpenTelemetry in Focus：2023 年 6 月 | [`otel-in-focus-06`](./2023/otel-in-focus-06.md) |
| 34 | 终端用户问答系列：在 Farfetch 使用 OTel | [`end-user-q-and-a-03`](./2023/end-user-q-and-a-03.md) |
| 35 | 创建具备运行时可观测性的 Kubernetes 集群 | [`k8s-runtime-observability`](./2023/k8s-runtime-observability.md) |
| 36 | OpenTelemetry 焦点：2023 年 5 月 | [`otel-in-focus-05`](./2023/otel-in-focus-05.md) |
| 37 | OpenTelemetry 更新 Lambda 支持 | [`lambda-release`](./2023/lambda-release.md) |
| 38 | 指数直方图（Exponential Histograms） | [`exponential-histograms`](./2023/exponential-histograms.md) |
| 39 | 直方图 vs 摘要（Histograms vs Summaries） | [`histograms-vs-summaries`](./2023/histograms-vs-summaries.md) |
| 40 | OpenTelemetry 终端用户讨论纪要：2023 年 4 月 | [`end-user-discussions-04`](./2023/end-user-discussions-04.md) |
| 41 | 为什么需要直方图？（Why Histograms?） | [`why-histograms`](./2023/why-histograms.md) |
| 42 | OpenTelemetry 焦点：2023 年 4 月 | [`otel-in-focus-04`](./2023/otel-in-focus-04.md) |
| 43 | OpenCensus 退场（Sunsetting OpenCensus） | [`sunsetting-opencensus`](./2023/sunsetting-opencensus.md) |
| 44 | OpenTelemetry Demo 一周年（1.4） | [`demo-birthday`](./2023/demo-birthday.md) |
| 45 | 公告：Elastic Common Schema（ECS）与 OpenTelemetry 语义约定的融合 | [`ecs-otel-semconv-convergence`](./2023/ecs-otel-semconv-convergence.md) |
| 46 | 邀请你参加 KubeCon EU 2023 上的 OpenTelemetry 演讲与活动 | [`kubecon-eu`](./2023/kubecon-eu.md) |
| 47 | OpenTelemetry 焦点：2023 年 3 月 | [`otel-in-focus-03`](./2023/otel-in-focus-03.md) |
| 48 | OpenTelemetry 终端用户讨论纪要：2023 年 3 月 | [`end-user-discussions-03`](./2023/end-user-discussions-03.md) |
| 49 | OpenTelemetry PHP 自动插桩 | [`php-auto-instrumentation`](./2023/php-auto-instrumentation.md) |
| 50 | 终端用户问答系列：在 Uplight 使用 OTel | [`end-user-q-and-a-02`](./2023/end-user-q-and-a-02.md) |
| 51 | OpenTelemetry 终端用户讨论纪要：2023 年 2 月 | [`end-user-discussions-02`](./2023/end-user-discussions-02.md) |
| 52 | OpenTelemetry 焦点：2023 年 2 月 | [`otel-in-focus-02`](./2023/otel-in-focus-02.md) |
| 53 | 新增 APAC 友好的 Collector-SIG 会议 | [`new-apac-meetings`](./2023/new-apac-meetings.md) |
| 54 | 终端用户问答系列：在 GraphQL 中使用 OTel | [`end-user-q-and-a-01`](./2023/end-user-q-and-a-01.md) |
| 55 | 提交你的第一场大会演讲 | [`submitting-your-first-conference-talk`](./2023/submitting-your-first-conference-talk.md) |
| 56 | 参与呼吁 - Outreachy 2023 年 5 月 cohort | [`outreachy-may-cohort`](./2023/outreachy-may-cohort.md) |
| 57 | OpenTelemetry in Focus，2023 年 1 月 | [`otel-in-focus-01`](./2023/otel-in-focus-01.md) |
| 58 | 冲刺 HTTP 语义约定稳定化 | [`http-conventions-stability`](./2023/http-conventions-stability.md) |
| 59 | OpenTelemetry PHP Beta 发布 | [`php-beta-release`](./2023/php-beta-release.md) |
| 60 | OpenTelemetry 终端用户讨论纪要（2023 年 1 月） | [`end-user-discussions-01`](./2023/end-user-discussions-01.md) |
| 61 | 用 OpenTelemetry Java Agent 获取 JMX 指标洞察 | [`jmx-metric-insight`](./2023/jmx-metric-insight.md) |

### 2024 年（43 篇）

| # | 中文标题 | 原文 slug |
|---|---------|----------|
| 1 | OpenTelemetry Collector 完成 Fuzzing 审计 | [`fuzzing-audit-results`](./2024/fuzzing-audit-results.md) |
| 2 | The Humans of OpenTelemetry - KubeCon NA 2024 | [`humans-of-otel-na-2024`](./2024/humans-of-otel-na-2024.md) |
| 3 | OpenTelemetry 文档可用性调查洞察 | [`otel-docs-survey`](./2024/otel-docs-survey.md) |
| 4 | OpenTelemetry.io 2024 年度回顾 | [`year-in-review`](./2024/year-in-review.md) |
| 5 | 从文件采集符合 OpenTelemetry 规范的 Java 日志 | [`collecting-otel-compliant-java-logs-from-files`](./2024/collecting-otel-compliant-java-logs-from-files.md) |
| 6 | 面向生成式 AI 的 OpenTelemetry | [`otel-generative-ai`](./2024/otel-generative-ai.md) |
| 7 | 公布 2024 OpenTelemetry 社区奖获奖者 | [`community-awards-winners`](./2024/community-awards-winners.md) |
| 8 | 来 KubeCon NA 2024 参加 OpenTelemetry 演讲与活动 | [`kubecon-na`](./2024/kubecon-na.md) |
| 9 | 2024 OpenTelemetry 社区奖 | [`community-awards`](./2024/community-awards.md) |
| 10 | Profiling 现状 | [`state-profiling`](./2024/state-profiling.md) |
| 11 | 公布 2024 治理委员会选举结果 | [`gc-election-results`](./2024/gc-election-results.md) |
| 12 | 公布 2024 OpenTelemetry 治理委员会选举候选人 | [`gc-candidates`](./2024/gc-candidates.md) |
| 13 | OpenTelemetry Spring Boot starter 现已稳定 | [`spring-starter-stable`](./2024/spring-starter-stable.md) |
| 14 | OpenTelemetry Protocol with Apache Arrow 的生产实践 | [`otel-arrow-production`](./2024/otel-arrow-production.md) |
| 15 | Prometheus 与 OpenTelemetry —— 更好地协同 | [`prom-and-otel`](./2024/prom-and-otel.md) |
| 16 | 2024 年 OpenTelemetry 治理委员会选举公告 | [`gc-elections`](./2024/gc-elections.md) |
| 17 | go.opentelemetry.io 的计划内迁移 | [`go-opentelemetry-io`](./2024/go-opentelemetry-io.md) |
| 18 | OpenTelemetry 官网支持多语言 | [`docs-localized`](./2024/docs-localized.md) |
| 19 | OpenTelemetry 治理委员会幕后 | [`otel-governance`](./2024/otel-governance.md) |
| 20 | Prometheus 兼容性调查洞察 | [`prometheus-compatibility-survey`](./2024/prometheus-compatibility-survey.md) |
| 21 | OpenTelemetry 安全审计报告发布 | [`security-audit-results`](./2024/security-audit-results.md) |
| 22 | KubeCon China 2024 上的 OpenTelemetry 议题 | [`kubecon-china`](./2024/kubecon-china.md) |
| 23 | 加固 Collector 第一集：新的默认绑定地址 | [`hardening-the-collector-one`](./2024/hardening-the-collector-one.md) |
| 24 | OpenTelemetry 入门调查洞察 | [`otel-get-started-survey`](./2024/otel-get-started-survey.md) |
| 25 | OpenTelemetry 的创造者 —— KubeCon EU 2024 | [`humans-of-otel-eu-2024`](./2024/humans-of-otel-eu-2024.md) |
| 26 | Elastic 将其持续性能分析 Agent 捐赠给 OpenTelemetry | [`elastic-contributes-continuous-profiling-agent`](./2024/elastic-contributes-continuous-profiling-agent.md) |
| 27 | 边缘可观测性：Envoy 与 Istio 中的 OpenTelemetry 新特性 | [`new-otel-features-envoy-istio`](./2024/new-otel-features-envoy-istio.md) |
| 28 | OTel Collector confighttp 与 configgrpc 中的安全漏洞（CVE-2024-36129） | [`cve-2024-36129`](./2024/cve-2024-36129.md) |
| 29 | 基于 OpenTelemetry 的 LLM 应用可观测性入门 | [`llm-observability`](./2024/llm-observability.md) |
| 30 | 被遗弃的 Go Contrib 模块需要代码维护者，否则将被移除 | [`go-contrib-removal`](./2024/go-contrib-removal.md) |
| 31 | OpenTelemetry Java Metrics 性能对比 | [`java-metric-systems-compared`](./2024/java-metric-systems-compared.md) |
| 32 | OpenTelemetry Collector 全新容器日志解析器介绍 | [`otel-collector-container-log-parser`](./2024/otel-collector-container-log-parser.md) |
| 33 | 你可能不知道的 OpenTelemetry Operator —— OTel Operator 问答 | [`otel-operator-q-and-a`](./2024/otel-operator-q-and-a.md) |
| 34 | OpenTelemetry Collector 调查洞察 | [`otel-collector-survey`](./2024/otel-collector-survey.md) |
| 35 | OpenTelemetry Collector 迈向 v1 的路线图 | [`collector-roadmap`](./2024/collector-roadmap.md) |
| 36 | 伙计，我的错误去哪了？OpenTelemetry 如何记录错误 | [`otel-errors`](./2024/otel-errors.md) |
| 37 | 使用 Ansible 大规模管理 OpenTelemetry Collector | [`scaling-collectors`](./2024/scaling-collectors.md) |
| 38 | OpenTelemetry 宣布支持 Profiling | [`profiling`](./2024/profiling.md) |
| 39 | otelsql 入门：Go SQL 的 OpenTelemetry 插桩 | [`getting-started-with-otelsql`](./2024/getting-started-with-otelsql.md) |
| 40 | OpenTelemetry Collector 反模式 | [`otel-collector-anti-patterns`](./2024/otel-collector-anti-patterns.md) |
| 41 | 欢迎参加 KubeCon + CloudNativeCon Europe 2024 的 OpenTelemetry 演讲与活动 | [`kubecon-eu`](./2024/kubecon-eu.md) |
| 42 | 让可观测性有趣起来：我们如何通过一场游戏提升工程师的事件管理信心 | [`demo-skyscanner`](./2024/demo-skyscanner.md) |
| 43 | Outreachy：如何、何时以及为何？ | [`outreachy-how-why-sakshi`](./2024/outreachy-how-why-sakshi.md) |

### 2025 年（62 篇）

| # | 中文标题 | 原文 slug |
|---|---------|----------|
| 1 | 新配置 Schema 发布候选 | [`declarative-config-rc3`](./2025/declarative-config-rc3.md) |
| 2 | 召唤新贡献者——帮助我们改善 OpenTelemetry 的上手体验 | [`calling-new-contributors`](./2025/calling-new-contributors.md) |
| 3 | 弃用 Zipkin Exporter | [`deprecating-zipkin-exporters`](./2025/deprecating-zipkin-exporters.md) |
| 4 | OTCA 考试适合你吗？面向新手和高级用户的洞察 | [`otca-for-newcomers-and-advanced-users`](./2025/otca-for-newcomers-and-advanced-users.md) |
| 5 | 公布 2025 年 OpenTelemetry 社区奖获奖者 | [`community-awards-winners`](./2025/community-awards-winners.md) |
| 6 | 演进 OpenTelemetry 的稳定化与发布实践 | [`stability-proposal-announcement`](./2025/stability-proposal-announcement.md) |
| 7 | 向 OpenTelemetry Collector Contrib 贡献 Unroll Processor | [`contrib-unroll-processor`](./2025/contrib-unroll-processor.md) |
| 8 | OTel 宣布支持复杂属性类型 | [`complex-attribute-types`](./2025/complex-attribute-types.md) |
| 9 | OpenTelemetry eBPF 插桩标记首个发布 | [`obi-announcing-first-release`](./2025/obi-announcing-first-release.md) |
| 10 | 公布 2025 年治理委员会选举结果 | [`gc-elections-results`](./2025/gc-elections-results.md) |
| 11 | 2025 年 OpenTelemetry 治理委员会选举候选人公告 | [`gc-candidates`](./2025/gc-candidates.md) |
| 12 | 声明式配置之旅：为什么在 tracing 中忽略健康检查端点花了 5 年 | [`declarative-config`](./2025/declarative-config.md) |
| 13 | OpenTelemetry 采样更新 | [`sampling-milestones`](./2025/sampling-milestones.md) |
| 14 | 探索大型机（Mainframe）的 OpenTelemetry 优先级——来自问卷回复的洞察 | [`mainframe-survey`](./2025/mainframe-survey.md) |
| 15 | OTel Unplugged EU 在 FOSDEM 2026 | [`otel-unplugged-fosdem`](./2025/otel-unplugged-fosdem.md) |
| 16 | 揭秘自动插桩：魔法实际上是如何工作的 | [`demystifying-auto-instrumentation`](./2025/demystifying-auto-instrumentation.md) |
| 17 | 一个 OpenTelemetry 维护者的一天 | [`day-opentelemetry-maintainer`](./2025/day-opentelemetry-maintainer.md) |
| 18 | 2025 OpenTelemetry 社区奖 | [`community-awards`](./2025/community-awards.md) |
| 19 | 欢迎参加 KubeCon NA 2025 的 OpenTelemetry 演讲和活动 | [`kubecon-na`](./2025/kubecon-na.md) |
| 20 | OpenTelemetry Android：迈向 Stable 之路 | [`android-road-to-stable`](./2025/android-road-to-stable.md) |
| 21 | 公布 OpenTelemetry 技术委员会选举结果 | [`tc-election-results`](./2025/tc-election-results.md) |
| 22 | 号召贡献者：OpenTelemetry for Kotlin | [`kotlin-multiplatform-opentelemetry`](./2025/kotlin-multiplatform-opentelemetry.md) |
| 23 | 公布 2025 年 OpenTelemetry 治理委员会选举 | [`gc-elections`](./2025/gc-elections.md) |
| 24 | 9 月 25 日 go.opentelemetry.io 事件回顾 | [`go-opentelemetry-io-expired-certificate`](./2025/go-opentelemetry-io-expired-certificate.md) |
| 25 | 如何为 OpenTelemetry 做贡献 | [`contribute-to-otel`](./2025/contribute-to-otel.md) |
| 26 | 如何为你的指标命名 | [`how-to-name-your-metrics`](./2025/how-to-name-your-metrics.md) |
| 27 | 你的关键遗留应用是个黑盒？5 分钟内改变它！ | [`opentelemetry-for-legacy-app`](./2025/opentelemetry-for-legacy-app.md) |
| 28 | 如何为你的 Span 属性命名 | [`how-to-name-your-span-attributes`](./2025/how-to-name-your-span-attributes.md) |
| 29 | 更多信号，更少噪音：GitHub Issue 反应如何帮助优先级排序 | [`issue-participation`](./2025/issue-participation.md) |
| 30 | 如何为你的 Span 命名 | [`how-to-name-your-spans`](./2025/how-to-name-your-spans.md) |
| 31 | OTel 实践：阿里巴巴的 OpenTelemetry 之旅 | [`otip-alibaba`](./2025/otip-alibaba.md) |
| 32 | Prometheus 应当如何处理 OpenTelemetry 资源属性？——一份 UX 研究报告 | [`ux-research-prometheus-otel`](./2025/ux-research-prometheus-otel.md) |
| 33 | 设计驱动可观测性：用 OpenTelemetry Weaver 解锁一致性 | [`otel-weaver`](./2025/otel-weaver.md) |
| 34 | 用 OpenTelemetry Injector 轻松为你的应用添加自动插桩 | [`otel-injector`](./2025/otel-injector.md) |
| 35 | 需要采取行动——Slack 工作区变更将于 6 月 20 日（周五）到来 | [`slack-workspace-changes`](./2025/slack-workspace-changes.md) |
| 36 | OpenTelemetry 庆祝骄傲月 | [`recognizing-pride-month`](./2025/recognizing-pride-month.md) |
| 37 | OTel Community Day + Open Observability Summit：开源可观测性的同一场盛会 | [`otel-day`](./2025/otel-day.md) |
| 38 | 来自 OpenTelemetry 贡献者体验调查的洞察 | [`contribex-survey-results`](./2025/contribex-survey-results.md) |
| 39 | 用 Gateway API 与 mTLS 在 Kubernetes 中暴露 OTel Collector | [`expose-otel-collector-gateway-api`](./2025/expose-otel-collector-gateway-api.md) |
| 40 | 宣布 RPC 语义约定稳定化项目 | [`stabilizing-rpc-conventions`](./2025/stabilizing-rpc-conventions.md) |
| 41 | kubeletstats Receiver 中的 Kubernetes CPU 指标：从 .cpu.utilization 到 .cpu.usage 的迁移 | [`kubeletstats-receiver-metrics-deprecation`](./2025/kubeletstats-receiver-metrics-deprecation.md) |
| 42 | 加入我们在 KubeCon + CloudNativeCon Japan 2025 的 OpenTelemetry 演讲与活动 | [`kubecon-japan`](./2025/kubecon-japan.md) |
| 43 | 加入我们在 KubeCon + CloudNativeCon China 2025 的 OpenTelemetry 演讲与活动 | [`kubecon-china`](./2025/kubecon-china.md) |
| 44 | OpenTelemetry Protocol with Apache Arrow —— 第二阶段公告 | [`otel-arrow-phase-2`](./2025/otel-arrow-phase-2.md) |
| 45 | OpenTelemetry 中的人——KubeCon EU 2025 | [`humans-of-otel-eu`](./2025/humans-of-otel-eu.md) |
| 46 | OpenTelemetry 日志与你 | [`opentelemetry-logging-and-you`](./2025/opentelemetry-logging-and-you.md) |
| 47 | OTel 糟透了（但也很棒！） | [`otel-rocks`](./2025/otel-rocks.md) |
| 48 | 来自 OpenTelemetry 开发者体验调查的洞察 | [`devex-survey`](./2025/devex-survey.md) |
| 49 | 宣布 OpenTelemetry JavaScript SDK 2.0 | [`otel-js-sdk-2-0`](./2025/otel-js-sdk-2-0.md) |
| 50 | 回顾我的 Outreachy 之旅 | [`outreachy-internship`](./2025/outreachy-internship.md) |
| 51 | AI Agent 可观测性 —— 标准演进与最佳实践 | [`ai-agent-observability`](./2025/ai-agent-observability.md) |
| 52 | 在 KubeCon + CloudNativeCon Europe 2025 参加 OpenTelemetry 议论与活动 | [`kubecon-eu`](./2025/kubecon-eu.md) |
| 53 | OpenTelemetry 正向 CI/CD 可观测性扩展 | [`otel-cicd-sig`](./2025/otel-cicd-sig.md) |
| 54 | OpenTelemetry Demo 2.0 发布 | [`otel-demo-2`](./2025/otel-demo-2.md) |
| 55 | OTTL 上下文推理让上下文处理更简单 | [`ottl-contexts-just-got-easier`](./2025/ottl-contexts-just-got-easier.md) |
| 56 | OpenTelemetry 贡献者体验调查开启！ | [`contribex-survey`](./2025/contribex-survey.md) |
| 57 | 用 OpenTelemetry Collector Extension Layer 观察 Lambda | [`observing-lambdas`](./2025/observing-lambdas.md) |
| 58 | OpenTelemetry on Mainframe 优先级调查 | [`otel-mainframe-priorities-survey`](./2025/otel-mainframe-priorities-survey.md) |
| 59 | OpenTelemetry Go 基于 eBPF 的自动插桩 Beta 版发布 | [`go-auto-instrumentation-beta`](./2025/go-auto-instrumentation-beta.md) |
| 60 | OpenTelemetry Collector 基于 Kubernetes 注解的服务发现 | [`otel-collector-k8s-discovery`](./2025/otel-collector-k8s-discovery.md) |
| 61 | Alibaba、Datadog 与 Quesma 携手推进 Go 编译期插桩 | [`go-compile-time-instrumentation`](./2025/go-compile-time-instrumentation.md) |
| 62 | OpenTelemetry Go 2025 年目标 | [`go-goals`](./2025/go-goals.md) |

### 2026 年（75 篇）

| # | 标题 | 文件名 |
|---|------|--------|
| 1 | 一万条 Slack 消息揭示的 OpenTelemetry 采用挑战 | [`slack-community-insights`](./2026/slack-community-insights.md) |
| 2 | OpenTelemetry.io 2025 年度回顾 | [`2025-year-in-review`](./2026/2025-year-in-review.md) |
| 3 | 揭开 OpenTelemetry 的神秘面纱：为何不必害怕传统环境中的可观测性 | [`demystifying-opentelemetry`](./2026/demystifying-opentelemetry.md) |
| 4 | OpenTelemetry JS 关于 Node.js DOS 缓解的声明 | [`oteljs-nodejs-dos-mitigation`](./2026/oteljs-nodejs-dos-mitigation.md) |
| 5 | 用 OpenTelemetry 日志去重处理器减少日志量 | [`log-deduplication-processor`](./2026/log-deduplication-processor.md) |
| 6 | 提升 Dapr 中的异步工作流可观测性 | [`dapr-workflow-observability`](./2026/dapr-workflow-observability.md) |
| 7 | OpenTelemetry eBPF Instrumentation 2026 年目标 | [`obi-goals`](./2026/obi-goals.md) |
| 8 | OpenTelemetry Collector 后续调研 | [`otel-collector-follow-up-survey-analysis`](./2026/otel-collector-follow-up-survey-analysis.md) |
| 9 | KubeCon + CloudNativeCon Europe 2026 | [`kubecon-eu`](./2026/kubecon-eu.md) |
| 10 | 欢迎 OpenTelemetry 新任社区管理员 | [`new-community-managers`](./2026/new-community-managers.md) |
| 11 | OTel 社区管理员亮相！ | [`hello-from-community-managers`](./2026/hello-from-community-managers.md) |
| 12 | OTTL 上下文推断来到 Filter Processor | [`ottl-context-inference-come-to-filterprocessor`](./2026/ottl-context-inference-come-to-filterprocessor.md) |
| 13 | 声明式配置正式稳定！ | [`stable-declarative-config`](./2026/stable-declarative-config.md) |
| 14 | Kubernetes 属性在 OTel 语义约定中升级为发布候选 | [`k8s-semconv-rc`](./2026/k8s-semconv-rc.md) |
| 15 | 弃用 Span Events API | [`deprecating-span-events`](./2026/deprecating-span-events.md) |
| 16 | Mastodon 如何在生产环境运行 OpenTelemetry Collector | [`devex-mastodon`](./2026/devex-mastodon.md) |
| 17 | 超越“入门级 issue”——如何让你的贡献可持续 | [`alternative-approaches-to-contributing`](./2026/alternative-approaches-to-contributing.md) |
| 18 | 全新的 OpenTelemetry Kotlin SDK | [`kotlin-multiplatform-opentelemetry`](./2026/kotlin-multiplatform-opentelemetry.md) |
| 19 | OpenTelemetry Profiles 进入公开 Alpha 阶段 | [`profiles-alpha`](./2026/profiles-alpha.md) |
| 20 | Adobe 的 OpenTelemetry 管道内部：规模化下的简洁之道 | [`devex-adobe`](./2026/devex-adobe.md) |
| 21 | OBI 为事件响应提供所需的请求上下文 | [`obi-http-header-enrichment`](./2026/obi-http-header-enrichment.md) |
| 22 | OpenTelemetry 接受 Elastic 捐赠的 PHP Distro 项目 | [`otel-php-distro-donation-update`](./2026/otel-php-distro-donation-update.md) |
| 23 | Skyscanner 如何规模化使用 OpenTelemetry：跨 24 个生产集群管理 Collector | [`devex-skyscanner`](./2026/devex-skyscanner.md) |
| 24 | 废弃 OpenTracing 兼容性要求 | [`deprecating-opentracing-compatibility`](./2026/deprecating-opentracing-compatibility.md) |
| 25 | OpenTelemetry 日本社区调查 | [`japanese-survey`](./2026/japanese-survey.md) |
| 26 | 介绍 Ecosystem Explorer 项目 | [`introducing-the-ecosystem-explorer`](./2026/introducing-the-ecosystem-explorer.md) |
| 27 | 介绍 OTel Blueprints 与参考实现 | [`blueprints-intro`](./2026/blueprints-intro.md) |
| 28 | LLM 调用内部：用 OpenTelemetry 做 GenAI 可观测性 | [`genai-observability`](./2026/genai-observability.md) |
| 29 | 在遗留环境中应用 OpenTelemetry 安全实践 | [`security-legacy-environments`](./2026/security-legacy-environments.md) |
| 30 | OpenTelemetry 成为 CNCF 毕业项目 | [`otel-graduates`](./2026/otel-graduates.md) |
| 31 | OTel-Arrow 第二阶段：从高效传输到高效遥测管道 | [`otel-arrow-phase-2`](./2026/otel-arrow-phase-2.md) |
| 32 | 弃用 OpenCensus 兼容性要求 | [`deprecating-opencensus-compatibility`](./2026/deprecating-opencensus-compatibility.md) |
| 33 | 别封装 OpenTelemetry——你多半弊大于利 | [`dont-wrap-opentelemetry`](./2026/dont-wrap-opentelemetry.md) |
| 34 | 招募贡献者：面向 Dart 与 Flutter 的 OpenTelemetry | [`dart-flutter-opentelemetry`](./2026/dart-flutter-opentelemetry.md) |
| 35 | 一个小小环境变量的旅程 | [`spring-boot-declarative-config`](./2026/spring-boot-declarative-config.md) |
| 36 | OpenTelemetry 毕业了……然后呢？ | [`otel-grad-now-what`](./2026/otel-grad-now-what.md) |
| 37 | OpenTelemetry Go 编译期插桩 v1 发布 | [`go-compile-time-instrumentation-v1`](./2026/go-compile-time-instrumentation-v1.md) |
| 38 | OpenTelemetry Swift 的 CocoaPods 弃用通知 | [`otel-swift-cocoapods-deprecation`](./2026/otel-swift-cocoapods-deprecation.md) |
| 39 | 支持 Lambda 的函数进入 OTTL | [`lambda-powered-function-land-in-ottl`](./2026/lambda-powered-function-land-in-ottl.md) |
| 40 | OpenTelemetry @ KubeCon + CloudNativeCon Japan 2026 | [`kubecon-japan`](./2026/kubecon-japan.md) |
| 41 | 在 Linux 主机上一条命令完成 OpenTelemetry 接入 | [`packaging-first-repo`](./2026/packaging-first-repo.md) |
| 42 | 我们搞坏了 OTel Demo | [`we-broke-the-demo`](./2026/we-broke-the-demo.md) |
| 43 | OpenTelemetry 中的指标基数限制：实用指南 | [`cardinality-limits-in-opentelemetry`](./2026/cardinality-limits-in-opentelemetry.md) |
| 44 | 用 OpenTelemetry entity events 能做什么？ | [`consuming-opentelemetry-entity-events`](./2026/consuming-opentelemetry-entity-events.md) |
| 45 | OpenTelemetry Go Logs API 和 SDK 达到 release candidate 状态 | [`go-logs-api-sdk-rc`](./2026/go-logs-api-sdk-rc.md) |
| 46 | 帮助我们稳定环境变量上下文传播 | [`environment-variable-context-propagation`](./2026/environment-variable-context-propagation.md) |
| 47 | Kubernetes attributes processor 达到 v1.0.0 里程碑 | [`k8s-attributes-processor-v1`](./2026/k8s-attributes-processor-v1.md) |
| 48 | 用 OTLP 和 Prometheus 双导出 .NET 指标 | [`dual-dotnet-metrics-export-with-otlp-and-prometheus`](./2026/dual-dotnet-metrics-export-with-otlp-and-prometheus.md) |
| 49 | 宣布 2026 年 OpenTelemetry 治理委员会选举 | [`gc-elections`](./2026/gc-elections.md) |
| 50 | 2026 年 Prometheus 与 OpenTelemetry 的互操作性：调研结果 | [`otel-prometheus-interoperability`](./2026/otel-prometheus-interoperability.md) |
| 51 | 探索 OpenTelemetry 插桩生态 | [`exploring-instrumentation-ecosystem`](./2026/exploring-instrumentation-ecosystem.md) |
| 52 | OpenTelemetry Java agent 3.0 即将到来 —— 今天就可以预览 | [`java-agent-3.0-preview`](./2026/java-agent-3.0-preview.md) |
| 53 | 用 OBI 实现零代码的 trace-log 关联 | [`obi-trace-log-correlation`](./2026/obi-trace-log-correlation.md) |
| 54 | OpenTelemetry 社区奖 2026 | [`community-awards`](./2026/community-awards.md) |
| 55 | 生而 OTel-Native：构建可导出到任意可观测性栈的产品 | [`otel-native-by-design`](./2026/otel-native-by-design.md) |
| 56 | 版本化指标：hostmetrics 首发 Release Candidate 指标 | [`hostmetrics-process-scraper-rc`](./2026/hostmetrics-process-scraper-rc.md) |
| 57 | 公布 2026 年 OpenTelemetry 治理委员会选举候选人 | [`gc-candidates`](./2026/gc-candidates.md) |
| 58 | OpenTelemetry 人物志 —— KubeCon Japan 2026 | [`humans-of-otel-japan`](./2026/humans-of-otel-japan.md) |
| 59 | 在保持 API 稳定性的同时加强 OpenTelemetry 的安全性 | [`security-versioning-policy`](./2026/security-versioning-policy.md) |
| 60 | 帮我们了解你如何使用 OpenTelemetry 的生态列表 | [`ecosystem-lists-user-feedback`](./2026/ecosystem-lists-user-feedback.md) |
| 61 | 为什么值得成为 OpenTelemetry 维护者 | [`case-for-opentelemetry-maintainership`](./2026/case-for-opentelemetry-maintainership.md) |
| 62 | OpenTelemetry Transformation Language 达到 v1 | [`ottl-v1`](./2026/ottl-v1.md) |
| 63 | 更快、更小的 checkpoint：File Log receiver 现在使用 protobuf | [`filelog-protobuf-checkpoints`](./2026/filelog-protobuf-checkpoints.md) |
| 64 | 只为需要的 resource detector 构建自己的 Collector | [`collector-with-less-dependencies`](./2026/collector-with-less-dependencies.md) |
| 65 | 公布 2026 年治理委员会选举结果 | [`gc-elections-results`](./2026/gc-elections-results.md) |
| 66 | OpenTelemetry eBPF Instrumentation 达到 v1.0.0 | [`obi-v1-release`](./2026/obi-v1-release.md) |
| 67 | Keycloak 的可观测性之旅：写给项目维护者的指南 | [`devex-keycloak`](./2026/devex-keycloak.md) |
| 68 | 宣布 OpenTelemetry JavaScript SDK 3.0 | [`otel-js-sdk-3-0`](./2026/otel-js-sdk-3-0.md) |
| 69 | 当遥测缺失本身就是信号 | [`when-missing-telemetry-is-the-signal`](./2026/when-missing-telemetry-is-the-signal.md) |
| 70 | 弃用 Collector 的 Batch Processor | [`collector-batching-migration`](./2026/collector-batching-migration.md) |
| 71 | 用 GenAI 语义约定与 Weaver 构建 OTel 插桩的 Agent Harness | [`agent-harness-genai-instrumentation`](./2026/agent-harness-genai-instrumentation.md) |
| 72 | OTel Unplugged EU 将于 FOSDEM 2027 回归 | [`otel-unplugged-fosdem-2027`](./2026/otel-unplugged-fosdem-2027.md) |
| 73 | 公布 2026 年 OpenTelemetry 社区奖获奖者 | [`otel-community-awards`](./2026/otel-community-awards.md) |
| 74 | 欢迎参加 KubeCon NA 2026 的 OpenTelemetry 演讲与活动 | [`kubecon-na`](./2026/kubecon-na.md) |
| 75 | 关于博客政策的更新 | [`blog-policy-update`](./2026/blog-policy-update.md) |

---

**合计：287 篇**

<!-- ARTICLES:BEGIN -->

## 篇目表

| # | 日期 | 中文标题 | 原文标题 |
|---:|------|---------|---------|
| — | 文中未注明 | [OpenTelemetry 治理委员会详解](2019/opentelemetry-governance-committee-explained.md) | OpenTelemetry Governance Committee Explained |
| — | 文中未注明 | [在 Kubernetes 中使用 OpenTelemetry 自动插桩 / Agent](2021/auto-instrumentation-k8s.md) | Using OpenTelemetry auto-instrumentation/agents in Kubernetes (Medium) |
| — | 文中未注明 | [OpenTelemetry Collector 达成追踪稳定性里程碑](2021/collector.md) | OpenTelemetry Collector achieves Tracing stability milestone (Medium) |
| — | 文中未注明 | [OpenTelemetry C++ v1.0——现状与展望](2021/cpp.md) | OpenTelemetry C++ v1.0 — what's there, and what next (Medium) |
| — | 文中未注明 | [宣布 2021 OpenTelemetry 治理委员会选举](2021/gc-election.md) | Announcing the 2021 OpenTelemetry Governance Committee Election (Medium) |
| — | 文中未注明 | [用 OpenTelemetry 做基于追踪的测试：认识开源工具 Malabi](2021/malabi.md) | Trace-Based Testing with OpenTelemetry: Meet Open Source Malabi (Medium) |
| — | 文中未注明 | [欢迎新一届 2021 OpenTelemetry 治理委员会](2021/otel-gc.md) | Welcome to the incoming 2021 OpenTelemetry Governance Committee (Medium) |
| — | 文中未注明 | [宣布 OpenTelemetry Python 1.0](2021/python.md) | Announcing OpenTelemetry Python 1.0 (Medium) |
| — | 文中未注明 | [OpenTelemetry Swift 1.0 Beta](2021/swift.md) | OpenTelemetry Swift 1.0 Beta (Medium) |
| — | 文中未注明 | [OpenTelemetry 纪念 2021 国际妇女节](2021/womens-day.md) | OpenTelemetry Observes International Women's Day 2021 (Medium) |
| — | 文中未注明 | [OpenTelemetry 社区经理（Community Manager）亮相](2022/announcing-community-manager.md) | Announcing the OpenTelemetry Community Manager |
| — | 文中未注明 | [OpenTelemetry Demo 正式 GA！](2022/announcing-opentelemetry-demo-release.md) | OpenTelemetry Demo now Generally Available! |
| — | 文中未注明 | [Apache APISIX 集成 OpenTelemetry 采集追踪数据](2022/apisix.md) | Apache APISIX Integrates with OpenTelemetry to Collect Tracing Data |
| — | 文中未注明 | [在 GCP 上使用 Collector Builder 与示例配置](2022/collector-builder-sample.md) | Using the Collector Builder with Sample Configs on GCP |
| — | 文中未注明 | [我们如何用 OpenTelemetry 修复 OpenTelemetry 中的一个 bug](2022/debug-otel-with-otel.md) | How we used OpenTelemetry to fix a bug in OpenTelemetry |
| — | 文中未注明 | [公布 OpenTelemetry 社区演示应用](2022/demo-announcement.md) | Announcing a Community Demo for OpenTelemetry |
| — | 文中未注明 | [OpenTelemetry .NET 自动插桩发布首个 Beta 版](2022/dotnet-instrumentation-first-beta.md) | OpenTelemetry .NET Automatic Instrumentation Releases its first Beta |
| — | 文中未注明 | [OpenTelemetry .NET 自动插桩的指标信号支持](2022/dotnet-instrumentation-metrics.md) | OpenTelemetry .NET Automatic Instrumentation metric signal support |
| — | 文中未注明 | [终端用户讨论组：新增 APAC 场次公告！](2022/end-user-discussion-group-apac.md) | End User Discussion Group: New APAC Sessions Announcement! |
| — | 文中未注明 | [指数直方图：更好的数据，零配置](2022/exponential-histograms.md) | Exponential Histograms: Better Data, Zero Configuration |
| — | 文中未注明 | [OpenTelemetry Demo 前端大改造（从 Go 到 Next.js）](2022/frontend-overhaul.md) | Front-end Overhaul of the OpenTelemetry Demo (Go to Next.js) |
| — | 文中未注明 | [2022 年 OpenTelemetry 治理委员会最终候选人名单](2022/gc-candidates.md) | Final list of candidates for the 2022 OpenTelemetry Governance Committee |
| — | 文中未注明 | [宣布 2022 治理委员会选举结果](2022/gc-election-results.md) | Announcing the 2022 Governance Committee Election Results |
| — | 文中未注明 | [2022 年 OpenTelemetry 治理委员会选举启动](2022/gc-elections.md) | Announcing the 2022 OpenTelemetry Governance Committee Election |
| — | 文中未注明 | [Go Web 应用插桩](2022/go-web-app-instrumentation.md) | Go Web-app Instrumentation |
| — | 文中未注明 | [学习如何用 OpenTelemetry 为 Apache HTTP Server 做插桩](2022/instrument-apache-httpd-server.md) | Learn how to instrument Apache Http Server with OpenTelemetry |
| — | 文中未注明 | [使用 OpenTelemetry 为 Apache Kafka 客户端做插桩](2022/instrument-kafka-clients.md) | Instrumenting Apache Kafka clients with OpenTelemetry |
| — | 文中未注明 | [学习如何用 OpenTelemetry 为 NGINX 做插桩](2022/instrument-nginx.md) | Learn how to instrument NGINX with OpenTelemetry |
| — | 文中未注明 | [用原生 OTLP 支持 Jaeger](2022/jaeger-native-otlp.md) | Supporting Jaeger with native OTLP |
| — | 文中未注明 | [利用 Kubernetes 元数据改进故障排查](2022/k8s-metadata.md) | Improved troubleshooting using k8s metadata |
| — | 文中未注明 | [暴露 Collector 以实现跨集群通信](2022/k8s-otel-expose.md) | Exposing a Collector for cross cluster communication |
| — | 文中未注明 | [Knative 中的分布式追踪](2022/knative.md) | Distributed tracing in Knative |
| — | 文中未注明 | [来自 KubeCon 的 OpenTelemetry 项目与路线图更新](2022/kubecon-na-project-update.md) | OpenTelemetry Project and Roadmap Update from Kubecon |
| — | 文中未注明 | [来 KubeCon NA 2022 参加 OpenTelemetry 演讲与活动吧](2022/kubecon-na.md) | Join us for OpenTelemetry Talks and Activities at Kubecon NA 2022 |
| — | 文中未注明 | [OpenTelemetry 指标发布候选版](2022/metrics-announcement.md) | OpenTelemetry Metrics Release Candidates |
| — | 文中未注明 | [面向 OpenTelemetry 终端用户的新资源：连接与发现最佳实践](2022/new-end-user-resources.md) | Introducing new resources for OpenTelemetry end users to connect and discover best practices |
| — | 文中未注明 | [用 OpenTelemetry OpAMP 动态修改服务遥测](2022/opamp.md) | Using OpenTelemetry OpAMP to modify service telemetry on the go |
| — | 文中未注明 | [在 HashiCorp Nomad 上运行 OpenTelemetry Demo 应用](2022/otel-demo-app-nomad.md) | Running the OpenTelemetry Demo App on HashiCorp Nomad |
| — | 文中未注明 | [OpenTelemetry 实践：Kubernetes 与 Collector](2022/otel-in-practice.md) | OpenTelemetry in Practice: Kubernetes & the Collector |
| — | 文中未注明 | [OpenTelemetry Tuesdays，告别！](2022/otel-tuesday-v1-sunset.md) | OpenTelemetry Tuesdays, Signing Off! |
| — | 文中未注明 | [KubeCon NA 2022 上的 OTel Unplugged！](2022/otel-unplugged-kubecon-na.md) | OTel Unplugged at KubeCon NA 2022! |
| — | 文中未注明 | [用 OpenTelemetry 实现 Tail Sampling：为什么有用、怎么做、以及需要考虑什么](2022/tail-sampling.md) | Tail Sampling with OpenTelemetry: Why it's useful, how to do it, and what to consider |
| — | 文中未注明 | [OpenTelemetry Node.js 追踪问题排查清单](2022/troubleshooting-nodejs.md) | Checklist for TroublesShooting OpenTelemetry Node.js Tracing Issues |
| — | 文中未注明 | [OpenTelemetry Erlang/Elixir、JavaScript 和 Ruby v1.0（Medium）](2022/v1.0-trio.md) | OpenTelemetry Erlang/Elixir, JavaScript, and Ruby v1.0 (Medium) |
| — | 2022 年初 | [欢迎来到 OpenTelemetry 博客](2022/welcome.md) | Welcome to the OpenTelemetry blog |
| — | 文中未注明 | [eBay 为何以及如何转向 OpenTelemetry](2022/why-and-how-ebay-pivoted-to-opentelemetry.md) | Why and How eBay Pivoted to OpenTelemetry |
| — | 2023 年 | [用 OpenTelemetry Collector 接收任意自定义指标](2023/any-metric-receiver.md) | Receive any custom metric with the OpenTelemetry Collector |
| — | 2023 年 | [经验报告：在 Cloud Foundry 中采用 OpenTelemetry 指标](2023/cloud-foundry.md) | Experience Report: Adopting OpenTelemetry for Metrics in Cloud Foundry |
| — | 2023 年底 | [OpenTelemetry 在 KubeCon North America 2023 的 Contribfest](2023/contribfest-na.md) | OpenTelemetry Contribfest at KubeCon North America 2023 |
| — | 2023-10 | [想为 OpenTelemetry 贡献代码？我是这样做的](2023/contributing-to-otel.md) | Thinking about contributing to OpenTelemetry? Here's how I did it. |
| — | 2023-04-12 | [OpenTelemetry Demo 一周年（1.4）](2023/demo-birthday.md) | The OpenTelemetry Demo Turns 1(.4) |
| — | 2023-04-05 | [公告：Elastic Common Schema（ECS）与 OpenTelemetry 语义约定的融合](2023/ecs-otel-semconv-convergence.md) | Announcing the Elastic Common Schema (ECS) and OpenTelemetry Semantic Convention Convergence |
| — | 2023-01（文中未明确完整日期） | [OpenTelemetry 终端用户讨论纪要（2023 年 1 月）](2023/end-user-discussions-01.md) | OpenTelemetry End-User Discussions Summary for January 2023 |
| — | 2023-02-16 | [OpenTelemetry 终端用户讨论纪要：2023 年 2 月](2023/end-user-discussions-02.md) | OpenTelemetry End-User Discussions Summary for February 2023 |
| — | 2023-03-16 | [OpenTelemetry 终端用户讨论纪要：2023 年 3 月](2023/end-user-discussions-03.md) | OpenTelemetry End-User Discussions Summary for March 2023 |
| — | 2023-05-18 | [OpenTelemetry 终端用户讨论纪要：2023 年 4 月](2023/end-user-discussions-04.md) | OpenTelemetry End-User Discussions Summary for April 2023 |
| — | 2023-02-09 | [终端用户问答系列：在 GraphQL 中使用 OTel](2023/end-user-q-and-a-01.md) | End-User Q&A Series: Using OTel with GraphQL |
| — | 2023-03-23 | [终端用户问答系列：在 Uplight 使用 OTel](2023/end-user-q-and-a-02.md) | End-User Q&A Series: Using OTel at Uplight |
| — | 2023-06 | [终端用户问答系列：在 Farfetch 使用 OTel](2023/end-user-q-and-a-03.md) | End-User Q&A Series: Using OTel at Farfetch |
| — | 2023-07 | [终端用户问答系列：在 Lightstep 迁移到 OTel](2023/end-user-q-and-a-04.md) | End-User Q&A Series: Migrating to OTel at Lightstep |
| — | 2023-10 | [OTel 终端用户工作组呈现：可观测性未来圆桌讨论](2023/euwg-future-of-observability-panel.md) | OTel End User Working Group Presents: The Future of Observability Panel Discussion |
| — | 2023-05-08 | [指数直方图（Exponential Histograms）](2023/exponential-histograms.md) | Exponential Histograms |
| — | 2023-10 | [2023 年 OpenTelemetry 治理委员会最终候选人名单](2023/gc-candidates.md) | Final list of candidates for the 2023 OpenTelemetry Governance Committee |
| — | 2023-10 | [公布 2023 年治理委员会选举结果](2023/gc-election-results.md) | Announcing the 2023 Governance Committee Election Results |
| — | 2023-09 | [宣布 2023 年 OpenTelemetry 治理委员会选举](2023/gc-elections.md) | Announcing the 2023 OpenTelemetry Governance Committee Election |
| — | 2023-05-05 | [直方图 vs 摘要（Histograms vs Summaries）](2023/histograms-vs-summaries.md) | Histograms vs Summaries |
| — | 2023 年 | [HTTP 语义约定宣布稳定](2023/http-conventions-declared-stable.md) | HTTP semantic conventions declared stable |
| — | 2023-01（文中未明确完整日期，启动日期为 1 月 30 日） | [冲刺 HTTP 语义约定稳定化](2023/http-conventions-stability.md) | Final push to HTTP semantic convention stability |
| — | 2023 年底 | [OpenTelemetry 背后的人们](2023/humans-of-otel.md) | The Humans of OpenTelemetry |
| — | 2023 年 | [欢迎使用 OpenTelemetry 集成徽章！](2023/integrations.md) | OpenTelemetry Integrations Welcome! |
| — | 2023-09 | [在 Collector 中迁移 away from Jaeger exporter](2023/jaeger-exporter-collector-migration.md) | Migrating away from the Jaeger exporter in the Collector |
| — | 文中未注明 | [用 OpenTelemetry Java Agent 获取 JMX 指标洞察](2023/jmx-metric-insight.md) | Gaining JMX Metric Insights with the OpenTelemetry Java Agent |
| — | 2023-05-18 | [创建具备运行时可观测性的 Kubernetes 集群](2023/k8s-runtime-observability.md) | Creating a Kubernetes Cluster with Runtime Observability |
| — | 2023-04-04 | [邀请你参加 KubeCon EU 2023 上的 OpenTelemetry 演讲与活动](2023/kubecon-eu.md) | Join us for OpenTelemetry Talks and Activities at KubeCon EU 2023 |
| — | 2023-10 | [来 KubeCon NA 2023 参加 OpenTelemetry 演讲与活动](2023/kubecon-na.md) | Join us for OpenTelemetry Talks and Activities at KubeCon NA 2023 |
| — | 2023-05-24 | [OpenTelemetry 更新 Lambda 支持](2023/lambda-release.md) | OpenTelemetry Updates Lambda Support |
| — | 2023-08-15 | [使用 OpenTelemetry Python 收集日志](2023/logs-collection.md) | Collecting Logs with OpenTelemetry Python |
| — | 2023-02-16 | [新增 APAC 友好的 Collector-SIG 会议](2023/new-apac-meetings.md) | New APAC Collector-SIG meetings |
| — | 2023-10 | [Open Agent Management Protocol（OpAMP）2023 年现状](2023/opamp-status.md) | Open Agent Management Protocol (OpAMP) State of the Nation 2023 |
| — | 2023 年 | [使用 OpenTelemetry Protocol with Apache Arrow 实现遥测流量 10 倍压缩](2023/otel-arrow.md) | Achieve a 10x Reduction in Telemetry Traffic Using OpenTelemetry Protocol with Apache Arrow |
| — | 2023 年 | [OpenTelemetry Demo 1.6 发布](2023/otel-demo-16.md) | OpenTelemetry Demo 1.6 released |
| — | 2023-10 | [OpenTelemetry .NET 自动插桩达到 1.0.0 版本](2023/otel-dotnet-auto-instrumentation.md) | OpenTelemetry .NET Automatic Instrumentation reaches version 1.0.0 |
| — | 2023-09 | [OTel Go metric SDK 首个稳定版发布](2023/otel-go-metrics-sdk-stable.md) | First stable release of OTel Go metric SDK |
| — | 2023-01（文中未明确完整日期） | [OpenTelemetry in Focus，2023 年 1 月](2023/otel-in-focus-01.md) | OpenTelemetry in Focus, January 2023 |
| — | 2023-02-16 | [OpenTelemetry 焦点：2023 年 2 月](2023/otel-in-focus-02.md) | OpenTelemetry in Focus, February 2023 |
| — | 2023-03-22 | [OpenTelemetry 焦点：2023 年 3 月](2023/otel-in-focus-03.md) | OpenTelemetry in Focus, March 2023 |
| — | 2023-04-21 | [OpenTelemetry 焦点：2023 年 4 月](2023/otel-in-focus-04.md) | OpenTelemetry in Focus, April 2023 |
| — | 2023-05-31 | [OpenTelemetry 焦点：2023 年 5 月](2023/otel-in-focus-05.md) | OpenTelemetry in Focus, May 2023 |
| — | 2023-06 | [OpenTelemetry in Focus：2023 年 6 月](2023/otel-in-focus-06.md) | OpenTelemetry in Focus, June 2023 |
| — | 2023-07 | [OpenTelemetry in Focus：2023 年 7 月](2023/otel-in-focus-07.md) | OpenTelemetry in Focus, July 2023 |
| — | 2023-08 | [OpenTelemetry in Focus：2023 年 8 月](2023/otel-in-focus-08.md) | OpenTelemetry in Focus, August 2023 |
| — | 2023-09 | [OpenTelemetry in Focus：2023 年 9 月](2023/otel-in-focus-09.md) | OpenTelemetry in Focus, September 2023 |
| — | 2023-10 | [OpenTelemetry in Focus：2023 年 10 月](2023/otel-in-focus-10.md) | OpenTelemetry in Focus, October 2023 |
| — | 2023 年底 | [OpenTelemetry in Focus：为成功的 2023 年收官](2023/otel-in-focus-break.md) | OpenTelemetry in Focus: Wrapping Up a Successful 2023 |
| — | 2023 年 | [为 Otterize network mapper 添加 OpenTelemetry 支持](2023/otterize-otel.md) | Adding OpenTelemetry support to the Otterize network mapper |
| — | 文中未注明 | [参与呼吁 - Outreachy 2023 年 5 月 cohort](2023/outreachy-may-cohort.md) | Call for participation - Outreachy May 2023 |
| — | 2023 年 | [OTel 组件性能基准测试](2023/perf-testing.md) | OTel component performance benchmarks |
| — | 2023-02-23 | [OpenTelemetry PHP 自动插桩](2023/php-auto-instrumentation.md) | OpenTelemetry PHP Auto-Instrumentation |
| — | 文中未注明 | [OpenTelemetry PHP Beta 发布](2023/php-beta-release.md) | Opentelemetry PHP Beta Release |
| — | 2023-08 | [OpenTelemetry PHP 发布候选版本](2023/php-rc-release.md) | Opentelemetry PHP Release Candidate |
| — | 2023 年 | [用 OpenTelemetry 观测你的 Spring Native Image 应用](2023/spring-native.md) | Observe your Spring Native Image application with OpenTelemetry |
| — | 2023-02（文中未明确给出完整日期） | [提交你的第一场大会演讲](2023/submitting-your-first-conference-talk.md) | Submitting Your First Conference Talk |
| — | 2023-04-20 | [OpenCensus 退场（Sunsetting OpenCensus）](2023/sunsetting-opencensus.md) | Sunsetting OpenCensus |
| — | 2023-10 | [使用 OpenTelemetry 实现可移植的合成式 HTTP 测试](2023/synthetic-testing.md) | Portable Synthetic HTTP Testing with OpenTelemetry |
| — | 2023-08 | [对 OpenTelemetry Demo 进行基于 Trace 的测试](2023/testing-otel-demo.md) | Trace-based Testing the OpenTelemetry Demo |
| — | 2023 年 | [Tyk API Gateway 的原生 OpenTelemetry 集成](2023/tyk-api-gateway.md) | Tyk API Gateway's Native OpenTelemetry Integration |
| — | 2023-05-02 | [为什么需要直方图？（Why Histograms?）](2023/why-histograms.md) | Why Histograms? |
| — | 2024（文中未明确完整日期） | [从文件采集符合 OpenTelemetry 规范的 Java 日志](2024/collecting-otel-compliant-java-logs-from-files.md) | Collecting OpenTelemetry-compliant Java logs from files |
| — | 文中未注明 | [OpenTelemetry Collector 迈向 v1 的路线图](2024/collector-roadmap.md) | The roadmap to v1 for the OpenTelemetry Collector |
| — | 2024（文中未明确完整日期） | [公布 2024 OpenTelemetry 社区奖获奖者](2024/community-awards-winners.md) | Announcing 2024 OpenTelemetry Community Awards Winners |
| — | 2024（文中未明确完整日期，提名截止 11 月 8 日） | [2024 OpenTelemetry 社区奖](2024/community-awards.md) | 2024 OpenTelemetry Community Awards |
| — | 文中未注明 | [OTel Collector confighttp 与 configgrpc 中的安全漏洞（CVE-2024-36129）](2024/cve-2024-36129.md) | Security vulnerability in OTel Collector confighttp and configgrpc (CVE-2024-36129) |
| — | 文中未注明 | [让可观测性有趣起来：我们如何通过一场游戏提升工程师的事件管理信心](2024/demo-skyscanner.md) | Making observability fun: How we increased engineers' confidence in incident management using a game |
| — | 文中未注明 | [OpenTelemetry 官网支持多语言](2024/docs-localized.md) | OpenTelemetry website goes multilingual! |
| — | 文中未注明 | [Elastic 将其持续性能分析 Agent 捐赠给 OpenTelemetry](2024/elastic-contributes-continuous-profiling-agent.md) | Elastic Contributes its Continuous Profiling Agent to OpenTelemetry |
| — | 2024（文中未明确完整日期） | [OpenTelemetry Collector 完成 Fuzzing 审计](2024/fuzzing-audit-results.md) | OpenTelemetry Collector Completes Fuzzing Audit |
| — | 2024（文中未明确完整日期，投票期为 10 月 21–23 日 UTC） | [公布 2024 OpenTelemetry 治理委员会选举候选人](2024/gc-candidates.md) | Announcing the 2024 OpenTelemetry Governance Committee Election Candidates |
| — | 2024（文中未明确完整日期） | [公布 2024 治理委员会选举结果](2024/gc-election-results.md) | Announcing the 2024 Governance Committee Election Results |
| — | 文中未注明 | [2024 年 OpenTelemetry 治理委员会选举公告](2024/gc-elections.md) | Announcing the 2024 OpenTelemetry Governance Committee Election |
| — | 文中未注明 | [otelsql 入门：Go SQL 的 OpenTelemetry 插桩](2024/getting-started-with-otelsql.md) | Getting started with otelsql, the OpenTelemetry instrumentation for Go SQL |
| — | 文中未注明 | [被遗弃的 Go Contrib 模块需要代码维护者，否则将被移除](2024/go-contrib-removal.md) | Abandoned Go Contrib modules need code owners or will be removed |
| — | 文中未注明 | [go.opentelemetry.io 的计划内迁移](2024/go-opentelemetry-io.md) | Planned Migration for go.opentelemetry.io |
| — | 文中未注明 | [加固 Collector 第一集：新的默认绑定地址](2024/hardening-the-collector-one.md) | Hardening the Collector Episode 1: A new default bind address |
| — | 文中未注明 | [OpenTelemetry 的创造者 —— KubeCon EU 2024](2024/humans-of-otel-eu-2024.md) | The Humans OpenTelemetry - KubeCon EU 2024 |
| — | 2024（文中未明确完整日期） | [The Humans of OpenTelemetry - KubeCon NA 2024](2024/humans-of-otel-na-2024.md) | The Humans of OpenTelemetry - KubeCon NA 2024 |
| — | 文中未注明 | [OpenTelemetry Java Metrics 性能对比](2024/java-metric-systems-compared.md) | OpenTelemetry Java Metrics Performance Comparison |
| — | 文中未注明 | [KubeCon China 2024 上的 OpenTelemetry 议题](2024/kubecon-china.md) | OpenTelemetry Talks at KubeCon China 2024 |
| — | 2024-03-19 至 2024-03-22（文中提及） | [欢迎参加 KubeCon + CloudNativeCon Europe 2024 的 OpenTelemetry 演讲与活动](2024/kubecon-eu.md) | Join us for OpenTelemetry Talks and Activities at KubeCon + CloudNativeCon Europe 2024 |
| — | 2024（文中未明确完整日期，活动为 11 月 12–15 日） | [来 KubeCon NA 2024 参加 OpenTelemetry 演讲与活动](2024/kubecon-na.md) | Join us for OpenTelemetry Talks and Activities at KubeCon NA 2024 |
| — | 文中未注明 | [基于 OpenTelemetry 的 LLM 应用可观测性入门](2024/llm-observability.md) | An Introduction to Observability for LLM-based applications using OpenTelemetry |
| — | 文中未注明 | [边缘可观测性：Envoy 与 Istio 中的 OpenTelemetry 新特性](2024/new-otel-features-envoy-istio.md) | Observability at the Edge: New OTel features in Envoy and Istio |
| — | 文中未注明 | [OpenTelemetry Protocol with Apache Arrow 的生产实践](2024/otel-arrow-production.md) | OpenTelemetry Protocol with Apache Arrow in Production |
| — | 文中未注明 | [OpenTelemetry Collector 反模式](2024/otel-collector-anti-patterns.md) | OpenTelemetry Collector Antipatterns |
| — | 文中未注明 | [OpenTelemetry Collector 全新容器日志解析器介绍](2024/otel-collector-container-log-parser.md) | Introducing the new container log parser for OpenTelemetry Collector |
| — | 文中未注明 | [OpenTelemetry Collector 调查洞察](2024/otel-collector-survey.md) | Insights from the OpenTelemetry Collector Survey |
| — | 2024（文中未明确完整日期） | [OpenTelemetry 文档可用性调查洞察](2024/otel-docs-survey.md) | Insights from the OpenTelemetry Docs Usability Survey |
| — | 文中未注明 | [伙计，我的错误去哪了？OpenTelemetry 如何记录错误](2024/otel-errors.md) | Dude, where's my error? How OpenTelemetry records errors |
| — | 2024（文中未明确完整日期） | [面向生成式 AI 的 OpenTelemetry](2024/otel-generative-ai.md) | OpenTelemetry for Generative AI |
| — | 文中未注明 | [OpenTelemetry 入门调查洞察](2024/otel-get-started-survey.md) | Insights from the OpenTelemetry Getting Started Survey |
| — | 文中未注明 | [OpenTelemetry 治理委员会幕后](2024/otel-governance.md) | Behind the scenes of the OpenTelemetry Governance Committee |
| — | 文中未注明 | [你可能不知道的 OpenTelemetry Operator —— OTel Operator 问答](2024/otel-operator-q-and-a.md) | Things You Might Not Have Known About the OpenTelemetry Operator - An OTel Operator Q&A |
| — | 文中未注明 | [Outreachy：如何、何时以及为何？](2024/outreachy-how-why-sakshi.md) | Outreachy - How, When & Why? |
| — | 文中未注明 | [OpenTelemetry 宣布支持 Profiling](2024/profiling.md) | OpenTelemetry announces support for profiling |
| — | 文中未注明 | [Prometheus 与 OpenTelemetry —— 更好地协同](2024/prom-and-otel.md) | Prometheus and OpenTelemetry - Better Together |
| — | 文中未注明 | [Prometheus 兼容性调查洞察](2024/prometheus-compatibility-survey.md) | Insights from the Prometheus Compatibility Survey |
| — | 文中未注明 | [使用 Ansible 大规模管理 OpenTelemetry Collector](2024/scaling-collectors.md) | Manage OpenTelemetry Collectors at scale with Ansible |
| — | 文中未注明 | [OpenTelemetry 安全审计报告发布](2024/security-audit-results.md) | OpenTelemetry Security Audit Published |
| — | 2024（文中未明确完整日期） | [OpenTelemetry Spring Boot starter 现已稳定](2024/spring-starter-stable.md) | The OpenTelemetry Spring Boot starter is now stable |
| — | 2024（文中未明确完整日期） | [Profiling 现状](2024/state-profiling.md) | The State of Profiling |
| — | 2024-12（文中未明确完整日期） | [OpenTelemetry.io 2024 年度回顾](2024/year-in-review.md) | OpenTelemetry.io 2024 review |
| — | 2025-01-29 | [AI Agent 可观测性 —— 标准演进与最佳实践](2025/ai-agent-observability.md) | AI Agent Observability - Evolving Standards and Best Practices |
| — | 2025 | [OpenTelemetry Android：迈向 Stable 之路](2025/android-road-to-stable.md) | OpenTelemetry Android: Road to Stable |
| — | 文中未注明 | [召唤新贡献者——帮助我们改善 OpenTelemetry 的上手体验](2025/calling-new-contributors.md) | Calling New Contributors - Help Us Improve the OpenTelemetry Onboarding Experience |
| — | 文中未注明 | [公布 2025 年 OpenTelemetry 社区奖获奖者](2025/community-awards-winners.md) | Announcing 2025 OpenTelemetry Community Awards Winners |
| — | 2025 | [2025 OpenTelemetry 社区奖](2025/community-awards.md) | 2025 OpenTelemetry Community Awards |
| — | 文中未注明 | [OTel 宣布支持复杂属性类型](2025/complex-attribute-types.md) | Announcing Support for Complex Attribute Types in OTel |
| — | 文中未注明 | [向 OpenTelemetry Collector Contrib 贡献 Unroll Processor](2025/contrib-unroll-processor.md) | Contributing the Unroll Processor to the OpenTelemetry Collector Contrib |
| — | 文中未注明 | [来自 OpenTelemetry 贡献者体验调查的洞察](2025/contribex-survey-results.md) | Insights from the OpenTelemetry Contributor Experience Survey |
| — | 2025-02-18 | [OpenTelemetry 贡献者体验调查开启！](2025/contribex-survey.md) | The OpenTelemetry Contributor Experience Survey is open! |
| — | 2025 | [如何为 OpenTelemetry 做贡献](2025/contribute-to-otel.md) | How to Contribute to OpenTelemetry |
| — | 2025 | [一个 OpenTelemetry 维护者的一天](2025/day-opentelemetry-maintainer.md) | A day in the life of an OpenTelemetry maintainer |
| — | 文中未注明 | [新配置 Schema 发布候选](2025/declarative-config-rc3.md) | New Configuration Schema release candidate |
| — | 2025 | [声明式配置之旅：为什么在 tracing 中忽略健康检查端点花了 5 年](2025/declarative-config.md) | The Declarative configuration journey: Why it took 5 years to ignore health check endpoints in tracing |
| — | 2025 | [揭秘自动插桩：魔法实际上是如何工作的](2025/demystifying-auto-instrumentation.md) | Demystifying Automatic Instrumentation: How the Magic Actually Works |
| — | 文中未注明 | [弃用 Zipkin Exporter](2025/deprecating-zipkin-exporters.md) | Deprecating Zipkin Exporter |
| — | 文中未注明 | [来自 OpenTelemetry 开发者体验调查的洞察](2025/devex-survey.md) | Insights from the OpenTelemetry Developer Experience Survey |
| — | 文中未注明 | [用 Gateway API 与 mTLS 在 Kubernetes 中暴露 OTel Collector](2025/expose-otel-collector-gateway-api.md) | Exposing OTel Collector in Kubernetes with Gateway API & mTLS |
| — | 2025-10 | [2025 年 OpenTelemetry 治理委员会选举候选人公告](2025/gc-candidates.md) | Announcing the 2025 OpenTelemetry Governance Committee Election Candidates |
| — | 文中未注明 | [公布 2025 年治理委员会选举结果](2025/gc-elections-results.md) | Announcing the 2025 Governance Committee Election Results |
| — | 2025 | [公布 2025 年 OpenTelemetry 治理委员会选举](2025/gc-elections.md) | Announcing the 2025 OpenTelemetry Governance Committee Election |
| — | 2025-02-20 | [OpenTelemetry Go 基于 eBPF 的自动插桩 Beta 版发布](2025/go-auto-instrumentation-beta.md) | Announcing the Beta Release of OpenTelemetry Go Auto-Instrumentation using eBPF |
| — | 2025-03-11 | [Alibaba、Datadog 与 Quesma 携手推进 Go 编译期插桩](2025/go-compile-time-instrumentation.md) | Alibaba, Datadog, and Quesma Join Forces on Go Compile-Time Instrumentation |
| — | 2025-01-14 | [OpenTelemetry Go 2025 年目标](2025/go-goals.md) | OpenTelemetry Go 2025 Goals |
| — | 2025 | [9 月 25 日 go.opentelemetry.io 事件回顾](2025/go-opentelemetry-io-expired-certificate.md) | Retrospective of September 25th go.opentelemetry.io incident |
| — | 2025 | [如何为你的指标命名](2025/how-to-name-your-metrics.md) | How to Name Your Metrics |
| — | 2025 | [如何为你的 Span 属性命名](2025/how-to-name-your-span-attributes.md) | How to Name Your Span Attributes |
| — | 2025 | [如何为你的 Span 命名](2025/how-to-name-your-spans.md) | How to Name Your Spans |
| — | 文中未注明 | [OpenTelemetry 中的人——KubeCon EU 2025](2025/humans-of-otel-eu.md) | The Humans of OpenTelemetry - KubeCon EU 2025 |
| — | 2025 | [更多信号，更少噪音：GitHub Issue 反应如何帮助优先级排序](2025/issue-participation.md) | More Signal, Less Noise: How GitHub Issue Reactions Help Prioritize |
| — | 2025 | [号召贡献者：OpenTelemetry for Kotlin](2025/kotlin-multiplatform-opentelemetry.md) | Call for Contributors: OpenTelemetry for Kotlin |
| — | 文中未注明 | [加入我们在 KubeCon + CloudNativeCon China 2025 的 OpenTelemetry 演讲与活动](2025/kubecon-china.md) | Join us for OpenTelemetry Talks and Activities at KubeCon + CloudNativeCon China 2025 |
| — | 2025-03-18 | [在 KubeCon + CloudNativeCon Europe 2025 参加 OpenTelemetry 议论与活动](2025/kubecon-eu.md) | Join us for OpenTelemetry Talks and Activities at KubeCon + CloudNativeCon Europe 2025 |
| — | 文中未注明 | [加入我们在 KubeCon + CloudNativeCon Japan 2025 的 OpenTelemetry 演讲与活动](2025/kubecon-japan.md) | Join us for OpenTelemetry Talks and Activities at KubeCon + CloudNativeCon Japan 2025 |
| — | 2025 | [欢迎参加 KubeCon NA 2025 的 OpenTelemetry 演讲和活动](2025/kubecon-na.md) | Join us for OpenTelemetry Talks and Activities at KubeCon NA 2025 |
| — | 文中未注明 | [kubeletstats Receiver 中的 Kubernetes CPU 指标：从 .cpu.utilization 到 .cpu.usage 的迁移](2025/kubeletstats-receiver-metrics-deprecation.md) | Kubernetes CPU Metrics in the kubeletstats Receiver: Transition from .cpu.utilization to .cpu.usage |
| — | 2025 | [探索大型机（Mainframe）的 OpenTelemetry 优先级——来自问卷回复的洞察](2025/mainframe-survey.md) | Exploring OpenTelemetry Priorities for Mainframes - Insights from Survey Responses |
| — | 文中未注明 | [OpenTelemetry eBPF 插桩标记首个发布](2025/obi-announcing-first-release.md) | OpenTelemetry eBPF Instrumentation Marks the First Release |
| — | 2025-02-25 | [用 OpenTelemetry Collector Extension Layer 观察 Lambda](2025/observing-lambdas.md) | Observing Lambdas using the OpenTelemetry Collector Extension Layer |
| — | 2025 | [你的关键遗留应用是个黑盒？5 分钟内改变它！](2025/opentelemetry-for-legacy-app.md) | Your Critical Legacy App is a Black Box? Let's Change That in 5 Minutes! |
| — | 文中未注明 | [OpenTelemetry 日志与你](2025/opentelemetry-logging-and-you.md) | OpenTelemetry Logging and You |
| — | 文中未注明 | [OTCA 考试适合你吗？面向新手和高级用户的洞察](2025/otca-for-newcomers-and-advanced-users.md) | Is the OTCA Exam Right for You? Insights for Both Newcomers and Advanced Users |
| — | 文中未注明 | [OpenTelemetry Protocol with Apache Arrow —— 第二阶段公告](2025/otel-arrow-phase-2.md) | OpenTelemetry Protocol with Apache Arrow - Phase 2 Announcement |
| — | 2024-11-04 | [OpenTelemetry 正向 CI/CD 可观测性扩展](2025/otel-cicd-sig.md) | OpenTelemetry Is Expanding Into CI/CD Observability |
| — | 2025-03-04 | [OpenTelemetry Collector 基于 Kubernetes 注解的服务发现](2025/otel-collector-k8s-discovery.md) | Kubernetes annotation-based discovery for the OpenTelemetry Collector |
| — | 2025-05-20（文中未明确，按活动日期推断） | [OTel Community Day + Open Observability Summit：开源可观测性的同一场盛会](2025/otel-day.md) | OTel Community Day + Open Observability Summit: One Big Day for Open Source Observability |
| — | 2025-02-11 | [OpenTelemetry Demo 2.0 发布](2025/otel-demo-2.md) | Announcing the OpenTelemetry Demo 2.0 |
| — | 文中未注明 | [用 OpenTelemetry Injector 轻松为你的应用添加自动插桩](2025/otel-injector.md) | Adding Automatic Instrumentation to Your App, Made Easy with the OpenTelemetry Injector |
| — | 文中未注明 | [宣布 OpenTelemetry JavaScript SDK 2.0](2025/otel-js-sdk-2-0.md) | Announcing the OpenTelemetry JavaScript SDK 2.0 |
| — | 2025-02-04 | [OpenTelemetry on Mainframe 优先级调查](2025/otel-mainframe-priorities-survey.md) | OpenTelemetry on Mainframe Priorities Survey |
| — | 文中未注明 | [OTel 糟透了（但也很棒！）](2025/otel-rocks.md) | OTel Sucks (But Also Rocks!) |
| — | 2025 | [OTel Unplugged EU 在 FOSDEM 2026](2025/otel-unplugged-fosdem.md) | OTel Unplugged EU at FOSDEM 2026 |
| — | 文中未注明 | [设计驱动可观测性：用 OpenTelemetry Weaver 解锁一致性](2025/otel-weaver.md) | Observability by Design: Unlocking Consistency with OpenTelemetry Weaver |
| — | 文中未注明 | [OTel 实践：阿里巴巴的 OpenTelemetry 之旅](2025/otip-alibaba.md) | OTel in Practice: Alibaba's OpenTelemetry Journey |
| — | 2025-03-18 | [OTTL 上下文推理让上下文处理更简单](2025/ottl-contexts-just-got-easier.md) | OTTL contexts just got easier with context inference |
| — | 文中未注明 | [回顾我的 Outreachy 之旅](2025/outreachy-internship.md) | Reflecting on my Outreachy Journey |
| — | 文中未注明 | [OpenTelemetry 庆祝骄傲月](2025/recognizing-pride-month.md) | OpenTelemetry Celebrates Pride |
| — | 2025 | [OpenTelemetry 采样更新](2025/sampling-milestones.md) | OpenTelemetry Sampling update |
| — | 2025-06-17 | [需要采取行动——Slack 工作区变更将于 6 月 20 日（周五）到来](2025/slack-workspace-changes.md) | Action Required - Slack Workspace Changes are Coming Friday, June 20 |
| — | 文中未注明 | [演进 OpenTelemetry 的稳定化与发布实践](2025/stability-proposal-announcement.md) | Evolving OpenTelemetry's Stabilization and Release Practices |
| — | 文中未注明 | [宣布 RPC 语义约定稳定化项目](2025/stabilizing-rpc-conventions.md) | Announcing the RPC Semantic Conventions stabilization project |
| — | 2025 | [公布 OpenTelemetry 技术委员会选举结果](2025/tc-election-results.md) | Announcing OpenTelemetry Technical Committee Election Results |
| — | 2025-05-29 | [Prometheus 应当如何处理 OpenTelemetry 资源属性？——一份 UX 研究报告](2025/ux-research-prometheus-otel.md) | How Should Prometheus Handle OpenTelemetry Resource Attributes? - A UX Research Report |
| 2025 | 文中未注明 | [OpenTelemetry.io 2025 年度回顾](2026/2025-year-in-review.md) | OpenTelemetry.io 2025 review |
| — | 2026-11-12 | [用 GenAI 语义约定与 Weaver 构建 OTel 插桩的 Agent Harness](2026/agent-harness-genai-instrumentation.md) | Building an Agent Harness for OTel Instrumentation with GenAI Semantic Conventions and Weaver |
| — | 文中未注明 | [超越“入门级 issue”——如何让你的贡献可持续](2026/alternative-approaches-to-contributing.md) | Beyond the good first issue - How to make your contributions sustainable |
| — | 2026-11-17 | [关于博客政策的更新](2026/blog-policy-update.md) | Updates to our blog policy |
| — | 文中未注明 | [介绍 OTel Blueprints 与参考实现](2026/blueprints-intro.md) | Introducing OTel Blueprints and Reference Implementations |
| — | 2026-07-28 | [OpenTelemetry 中的指标基数限制：实用指南](2026/cardinality-limits-in-opentelemetry.md) | Metric cardinality limits in OpenTelemetry: a practical guide |
| — | 2026-10-26 | [为什么值得成为 OpenTelemetry 维护者](2026/case-for-opentelemetry-maintainership.md) | The case for OpenTelemetry maintainership |
| — | 2026-11-11 | [弃用 Collector 的 Batch Processor](2026/collector-batching-migration.md) | Deprecating the Collector Batch Processor |
| — | 2026-11-06 | [只为需要的 resource detector 构建自己的 Collector](2026/collector-with-less-dependencies.md) | Only include resource detectors you need by building your own Collector |
| — | 2026-10-07 | [OpenTelemetry 社区奖 2026](2026/community-awards.md) | OpenTelemetry Community Awards 2026 |
| — | 2026-08-11 | [用 OpenTelemetry entity events 能做什么？](2026/consuming-opentelemetry-entity-events.md) | What can you do with OpenTelemetry entity events? |
| — | 文中未注明 | [提升 Dapr 中的异步工作流可观测性](2026/dapr-workflow-observability.md) | Improving Async Workflow Observability in Dapr |
| — | 文中未注明 | [招募贡献者：面向 Dart 与 Flutter 的 OpenTelemetry](2026/dart-flutter-opentelemetry.md) | Call for Contributors: OpenTelemetry for Dart and Flutter |
| — | 文中未注明 | [揭开 OpenTelemetry 的神秘面纱：为何不必害怕传统环境中的可观测性](2026/demystifying-opentelemetry.md) | Demystifying OpenTelemetry: Why You Shouldn't Fear Observability in Traditional Environments |
| — | 文中未注明 | [弃用 OpenCensus 兼容性要求](2026/deprecating-opencensus-compatibility.md) | Deprecating OpenCensus compatibility requirements |
| — | 文中未注明 | [废弃 OpenTracing 兼容性要求](2026/deprecating-opentracing-compatibility.md) | Deprecating OpenTracing compatibility requirements |
| — | 文中未注明 | [弃用 Span Events API](2026/deprecating-span-events.md) | Deprecating Span Events API |
| — | 文中未注明 | [Adobe 的 OpenTelemetry 管道内部：规模化下的简洁之道](2026/devex-adobe.md) | Inside Adobe's OpenTelemetry pipeline: simplicity at scale |
| — | 2026-11-02 | [Keycloak 的可观测性之旅：写给项目维护者的指南](2026/devex-keycloak.md) | Keycloak's observability journey: a guide for project maintainers |
| — | 文中未注明 | [Mastodon 如何在生产环境运行 OpenTelemetry Collector](2026/devex-mastodon.md) | How Mastodon Runs OpenTelemetry Collectors in Production |
| — | 文中未注明 | [Skyscanner 如何规模化使用 OpenTelemetry：跨 24 个生产集群管理 Collector](2026/devex-skyscanner.md) | How Skyscanner scales OpenTelemetry: managing collectors across 24 production clusters |
| — | 文中未注明 | [别封装 OpenTelemetry——你多半弊大于利](2026/dont-wrap-opentelemetry.md) | Don't Wrap OpenTelemetry — You're Probably Hurting More Than Helping |
| — | 2026-01-13 | [用 OTLP 和 Prometheus 双导出 .NET 指标](2026/dual-dotnet-metrics-export-with-otlp-and-prometheus.md) | Dual-exporting .NET metrics with OTLP and Prometheus |
| — | 2026-10-23 | [帮我们了解你如何使用 OpenTelemetry 的生态列表](2026/ecosystem-lists-user-feedback.md) | Help us understand how you use OpenTelemetry's ecosystem lists |
| — | 2026-09-08 | [帮助我们稳定环境变量上下文传播](2026/environment-variable-context-propagation.md) | Help us stabilize environment variable context propagation |
| — | 2026-09-25 | [探索 OpenTelemetry 插桩生态](2026/exploring-instrumentation-ecosystem.md) | Exploring the OpenTelemetry Instrumentation Ecosystem |
| — | 2026-10-28 | [更快、更小的 checkpoint：File Log receiver 现在使用 protobuf](2026/filelog-protobuf-checkpoints.md) | Faster, smaller checkpoints: the File Log receiver now uses protobuf |
| — | 2026-10-19 | [公布 2026 年 OpenTelemetry 治理委员会选举候选人](2026/gc-candidates.md) | Announcing the 2026 OpenTelemetry Governance Committee Election Candidates |
| — | 2026-10-29 | [公布 2026 年治理委员会选举结果](2026/gc-elections-results.md) | Announcing the 2026 Governance Committee Election Results |
| — | 2026-09-21 | [宣布 2026 年 OpenTelemetry 治理委员会选举](2026/gc-elections.md) | Announcing the 2026 OpenTelemetry Governance Committee Election |
| — | 文中未注明 | [LLM 调用内部：用 OpenTelemetry 做 GenAI 可观测性](2026/genai-observability.md) | Inside the LLM Call: GenAI Observability with OpenTelemetry |
| — | 文中未注明 | [OpenTelemetry Go 编译期插桩 v1 发布](2026/go-compile-time-instrumentation-v1.md) | Announcing v1 of OpenTelemetry Go Compile-Time Instrumentation |
| — | 2026-07-15 | [OpenTelemetry Go Logs API 和 SDK 达到 release candidate 状态](2026/go-logs-api-sdk-rc.md) | OpenTelemetry Go Logs API and SDK reach release candidate status |
| — | 文中未注明 | [OTel 社区管理员亮相！](2026/hello-from-community-managers.md) | What's Up, OTel? It's us, your community managers! |
| — | 2026-10-13 | [版本化指标：hostmetrics 首发 Release Candidate 指标](2026/hostmetrics-process-scraper-rc.md) | Versioned metrics: Shipping the first Release Candidate metrics in hostmetrics |
| — | 2026-10-21 | [OpenTelemetry 人物志 —— KubeCon Japan 2026](2026/humans-of-otel-japan.md) | The Humans of OpenTelemetry - KubeCon Japan 2026 |
| — | 文中未注明 | [介绍 Ecosystem Explorer 项目](2026/introducing-the-ecosystem-explorer.md) | Introducing the Ecosystem Explorer Project |
| — | 文中未注明 | [OpenTelemetry 日本社区调查](2026/japanese-survey.md) | OpenTelemetry Japanese Community Survey |
| — | 2026-10-06 | [OpenTelemetry Java agent 3.0 即将到来 —— 今天就可以预览](2026/java-agent-3.0-preview.md) | The OpenTelemetry Java agent 3.0 is almost here — preview it today |
| — | 2026-06-30 | [Kubernetes attributes processor 达到 v1.0.0 里程碑](2026/k8s-attributes-processor-v1.md) | Kubernetes attributes processor reaches v1.0.0 milestone |
| — | 文中未注明 | [Kubernetes 属性在 OTel 语义约定中升级为发布候选](2026/k8s-semconv-rc.md) | Kubernetes attributes promoted to release candidate in OTel Semantic Conventions |
| — | 文中未注明 | [全新的 OpenTelemetry Kotlin SDK](2026/kotlin-multiplatform-opentelemetry.md) | New OpenTelemetry Kotlin SDK |
| — | 文中未注明 | [KubeCon + CloudNativeCon Europe 2026](2026/kubecon-eu.md) | KubeCon + CloudNativeCon Europe 2026 |
| — | 2026-06-23 | [OpenTelemetry @ KubeCon + CloudNativeCon Japan 2026](2026/kubecon-japan.md) | OpenTelemetry @ KubeCon + CloudNativeCon Japan 2026 |
| — | 2026-11-15 | [欢迎参加 KubeCon NA 2026 的 OpenTelemetry 演讲与活动](2026/kubecon-na.md) | Join us for OpenTelemetry Talks and Activities at KubeCon NA 2026 |
| — | 文中未注明 | [支持 Lambda 的函数进入 OTTL](2026/lambda-powered-function-land-in-ottl.md) | Lambda-powered functions land in OTTL |
| — | 文中未注明 | [用 OpenTelemetry 日志去重处理器减少日志量](2026/log-deduplication-processor.md) | Reducing Log Volume with the OpenTelemetry Log Deduplication Processor |
| — | 文中未注明 | [欢迎 OpenTelemetry 新任社区管理员](2026/new-community-managers.md) | Welcoming New Community Managers to OpenTelemetry |
| — | 文中未注明 | [OpenTelemetry eBPF Instrumentation 2026 年目标](2026/obi-goals.md) | OpenTelemetry eBPF Instrumentation 2026 Goals |
| — | 文中未注明 | [OBI 为事件响应提供所需的请求上下文](2026/obi-http-header-enrichment.md) | OBI Gives Incident Response the Request Context It Needs |
| — | 2026-10-06 | [用 OBI 实现零代码的 trace-log 关联](2026/obi-trace-log-correlation.md) | Zero-code trace-log correlation with OBI |
| — | 2026-10-30 | [OpenTelemetry eBPF Instrumentation 达到 v1.0.0](2026/obi-v1-release.md) | OpenTelemetry eBPF Instrumentation reaches v1.0.0 |
| — | 文中未注明 | [OTel-Arrow 第二阶段：从高效传输到高效遥测管道](2026/otel-arrow-phase-2.md) | OTel-Arrow Phase 2: From Efficient Transport to Efficient Telemetry Pipelines |
| — | 文中未注明 | [OpenTelemetry Collector 后续调研](2026/otel-collector-follow-up-survey-analysis.md) | OpenTelemetry Collector Follow-up Survey |
| — | 2026-11-16 | [公布 2026 年 OpenTelemetry 社区奖获奖者](2026/otel-community-awards.md) | Announcing the 2026 OpenTelemetry Community Award Winners |
| — | 文中未注明 | [OpenTelemetry 毕业了……然后呢？](2026/otel-grad-now-what.md) | OpenTelemetry Has Graduated… Now what? |
| — | 文中未注明 | [OpenTelemetry 成为 CNCF 毕业项目](2026/otel-graduates.md) | OpenTelemetry is a CNCF Graduated Project |
| — | 2026-11-05 | [宣布 OpenTelemetry JavaScript SDK 3.0](2026/otel-js-sdk-3-0.md) | Announcing the OpenTelemetry JavaScript SDK 3.0 |
| — | 2026-10-08 | [生而 OTel-Native：构建可导出到任意可观测性栈的产品](2026/otel-native-by-design.md) | OTel-Native by Design - Building Products That Export to Any Observability Stack |
| — | 文中未注明 | [OpenTelemetry 接受 Elastic 捐赠的 PHP Distro 项目](2026/otel-php-distro-donation-update.md) | OpenTelemetry Accepted Elastic's PHP Distro Donation |
| — | 2026-09-22 | [2026 年 Prometheus 与 OpenTelemetry 的互操作性：调研结果](2026/otel-prometheus-interoperability.md) | Prometheus and OpenTelemetry interoperability in 2026: Survey results |
| — | 文中未注明 | [OpenTelemetry Swift 的 CocoaPods 弃用通知](2026/otel-swift-cocoapods-deprecation.md) | CocoaPods Deprecation Notice for OpenTelemetry Swift |
| — | 2026-11-11 | [OTel Unplugged EU 将于 FOSDEM 2027 回归](2026/otel-unplugged-fosdem-2027.md) | OTel Unplugged EU at FOSDEM 2027 |
| — | 文中未注明 | [OpenTelemetry JS 关于 Node.js DOS 缓解的声明](2026/oteljs-nodejs-dos-mitigation.md) | OpenTelemetry JS Statement on Node.js DOS Mitigation |
| — | 文中未注明 | [OTTL 上下文推断来到 Filter Processor](2026/ottl-context-inference-come-to-filterprocessor.md) | OTTL context inference comes to the Filter Processor |
| — | 2026-10-27 | [OpenTelemetry Transformation Language 达到 v1](2026/ottl-v1.md) | OpenTelemetry Transformation Language reaches v1 |
| — | 文中未注明 | [在 Linux 主机上一条命令完成 OpenTelemetry 接入](2026/packaging-first-repo.md) | One-command OpenTelemetry setup on Linux hosts |
| — | 文中未注明 | [OpenTelemetry Profiles 进入公开 Alpha 阶段](2026/profiles-alpha.md) | OpenTelemetry Profiles Enters Public Alpha |
| — | 文中未注明 | [在遗留环境中应用 OpenTelemetry 安全实践](2026/security-legacy-environments.md) | Applying OpenTelemetry Security Practices in Legacy Environments |
| — | 2026-10-22 | [在保持 API 稳定性的同时加强 OpenTelemetry 的安全性](2026/security-versioning-policy.md) | Strengthening OpenTelemetry security while preserving API stability |
| — | 文中未注明 | [一万条 Slack 消息揭示的 OpenTelemetry 采用挑战](2026/slack-community-insights.md) | What 10,000 Slack Messages Reveal About OpenTelemetry Adoption Challenges |
| — | 文中未注明 | [一个小小环境变量的旅程](2026/spring-boot-declarative-config.md) | The Voyage of a Small Environment Variable |
| — | 文中未注明 | [声明式配置正式稳定！](2026/stable-declarative-config.md) | Declarative configuration is stable! |
| — | 2026-09-02 | [我们搞坏了 OTel Demo](2026/we-broke-the-demo.md) | We broke the OTel demo |
| — | 2026-11-10 | [当遥测缺失本身就是信号](2026/when-missing-telemetry-is-the-signal.md) | When Missing Telemetry Is the Signal |

<!-- ARTICLES:END -->

_最后更新：2026-11-24（自动生成，勿手改篇目表）_
