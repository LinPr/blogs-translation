# 函数即服务（FaaS）中的 OTel

> 原文: https://opentelemetry.io/docs/platforms/faas/

与 Kubernetes 或基于虚拟机的部署相比，无服务器平台具有"略有不同的监控指导和要求"。OpenTelemetry 社区为主要云厂商（AWS、GCP、Azure）提供了 FaaS 监控支持。

---

## 概述

OpenTelemetry 为以下主要 FaaS 平台提供支持：

- **AWS Lambda**（主要支持）
- **Google Cloud Platform (GCP)**
- **Microsoft Azure**

社区为 AWS Lambda 提供了预构建的自动插桩 Lambda 层，以及一个独立的 Collector Lambda 层，可用于手动和自动插桩场景。发布状态在 [opentelemetry-lambda](https://github.com/open-telemetry/opentelemetry-lambda) GitHub 仓库中跟踪。

本文档涵盖以下三个主要部分：

1. Lambda 自动插桩
2. Collector Lambda 层配置
3. Lambda 手动插桩

---

## Lambda 自动插桩

> 原文: https://opentelemetry.io/docs/platforms/faas/lambda-auto-instrument/

OTel 社区为 Java、JavaScript、Python 和 Ruby 提供了自动插桩 Lambda 层。这些层**不包含** Collector —— 你必须单独添加 Collector 层，或指向外部 Collector。

### 支持的运行时

| 语言 | 支持的运行时版本 |
|------|----------------|
| Java | 8, 11, 17 (Corretto) |
| JavaScript | Node.js v18+ |
| Python | 3.9+ |
| Ruby | 3.2 和 3.3 |

### 设置步骤

1. **首先添加 OTel Collector Lambda 层**（参见 Collector 层指南）
2. **添加适用于你的语言和区域的插桩层 ARN**
3. **设置环境变量**以包装 Lambda 入口点：

```sh
AWS_LAMBDA_EXEC_WRAPPER=/opt/otel-handler
```

4. **发布新的 Lambda 版本**以部署更改

> Lambda 层是区域范围的 —— 使用与函数相同区域的层。当前 ARN 可在 opentelemetry-lambda GitHub 发布页面中找到。

### 各语言导出器默认值

| 语言 | 协议 | 默认端点 |
|------|------|---------|
| Java | grpc（同时支持 http/protobuf、http/json） | `localhost:4317` |
| JavaScript | http/protobuf（硬编码，不支持环境变量配置） | `localhost:4318` |
| Python | http/protobuf（同时支持 http/json） | `localhost:4318` |
| Ruby | 仅 http/protobuf | `localhost:4318` |

### Java 冷启动注意事项

Java Agent 对启动时间有**显著影响**，通常需要预置并发（Provisioned Concurrency）。为减轻此影响，可默认禁用所有插桩，仅按需启用：

```sh
OTEL_INSTRUMENTATION_COMMON_DEFAULT_ENABLED=false
OTEL_INSTRUMENTATION_AWS_LAMBDA_ENABLED=true
OTEL_INSTRUMENTATION_AWS_SDK_ENABLED=true
```

---

## Collector Lambda 层配置

> 原文: https://opentelemetry.io/docs/platforms/faas/lambda-collector/

OTel Collector Lambda 层与插桩层分离，提供了更大的灵活性 —— 这与将两者捆绑在一起的 ADOT 方式不同。

### 设置步骤

1. **获取最新 Collector 层 ARN**

   在 GitHub 的 opentelemetry-lambda 发布页面找到最新的 Collector 层 ARN，并将其附加到你的 Lambda，将 `<region>` 替换为你的实际区域。层是区域范围的。

2. **配置 Collector**

   通过 `config.yaml` 配置 Collector。默认设置**仅支持 debug 导出器**：

   > "若未为导出器设置环境变量，默认配置仅支持使用 debug 导出器输出数据。"

   默认配置结构使用 `otlp` 接收器，监听 gRPC（4317）和 HTTP（4318），并将 debug 导出器连接到 traces 和 metrics 管道。遥测指标监听 `localhost:8888`。

3. **使用自定义配置（可选）**

   在项目根目录创建 `collector.yaml`，并设置环境变量指向该文件：

   ```sh
   OPENTELEMETRY_COLLECTOR_CONFIG_URI=/var/task/collector.yaml
   ```

   也支持 S3 URI（需要 Lambda IAM 角色对相关 Bucket 具有读取权限）：

   ```sh
   OPENTELEMETRY_COLLECTOR_CONFIG_URI=s3://my-bucket/collector.yaml
   ```

   该环境变量可通过以下方式设置：
   - Lambda 控制台
   - AWS CLI
   - CloudFormation 模板

4. **发布新的 Lambda 版本**以应用更改

### 支持的 confmap 提供者

| 提供者 | 说明 |
|--------|------|
| `file` | 本地文件 |
| `env` | 环境变量 |
| `yaml` | 内联 YAML |
| `http` | HTTP 远程配置 |
| `https` | HTTPS 远程配置 |
| `s3` | S3 远程配置（需 IAM 读取权限） |

### 添加自定义导出器

对于 debug 以外的导出器（例如 `awsxray`），需将其添加到 `exporters` 块并连接到相应的管道。

> **注意：** 在 Collector v0.86.0 之前，使用 `logging` 替代 `debug` 作为导出器名称。

---

## Lambda 手动插桩

> 原文: https://opentelemetry.io/docs/platforms/faas/lambda-manual-instrument/

对于没有自动插桩层的语言，需要手动进行 OpenTelemetry 插桩。

### 适用场景

当你所使用的语言没有独立的自动插桩层时，必须自行处理插桩，并依靠 Collector 层转发遥测数据。

### 设置步骤

1. **添加 Collector 层**

   首先按照"Collector Lambda 层指南"附加 OTel Collector Lambda 层 ARN 并进行配置。

2. **手动插桩代码**

   按照你所选运行时的"语言插桩指南"手动为应用程序添加插桩。

3. **部署**

   发布新版本的 Lambda 以部署新的更改和插桩。

---

## 参考资源

- [opentelemetry-lambda GitHub 仓库](https://github.com/open-telemetry/opentelemetry-lambda) — 发布跟踪与 ARN 查找
- [OTel Collector Lambda 层指南](https://opentelemetry.io/docs/platforms/faas/lambda-collector/)
- [Lambda 自动插桩指南](https://opentelemetry.io/docs/platforms/faas/lambda-auto-instrument/)
- [Lambda 手动插桩指南](https://opentelemetry.io/docs/platforms/faas/lambda-manual-instrument/)
