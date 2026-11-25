# Collector 快速入门

> 原文: https://opentelemetry.io/docs/collector/quick-start/

本快速入门将引导你完成一个本地演示，了解 Collector 如何接收、处理和转发遥测数据。

> **注意：** 本快速入门演示创建的是一个基础的本地配置。其目标是向你展示 Collector 的工作原理，而非搭建生产就绪的环境。

---

## 概述

OpenTelemetry Collector 是一个与厂商无关的代理，可以接收、处理追踪（traces）、指标（metrics）和日志（logs），并将数据通过管道（pipeline）转发到可观测性后端。

本指南将帮助你：

- 在本地运行一个 Collector 实例
- 生成追踪测试数据
- 确认 Collector 成功接收到数据

---

## 前置条件

在开始之前，请确保已安装以下工具：

- **Docker**（或兼容的容器运行时）
- **Go**（最新两个次要版本之一）
- 已在环境中设置 `GOBIN` 环境变量

如果 `GOBIN` 尚未设置，请执行以下命令：

```sh
export GOBIN=${GOBIN:-$(go env GOPATH)/bin}
```

---

## 设置环境

### 第一步：拉取 Collector 镜像

```sh
docker pull otel/opentelemetry-collector:0.157.0
```

### 第二步：安装追踪数据生成器

使用 Go 安装 `telemetrygen` 工具，该工具用于生成测试用的遥测数据：

```sh
go install github.com/open-telemetry/opentelemetry-collector-contrib/cmd/telemetrygen@latest
```

### 第三步：运行 Collector

在终端中运行以下命令启动 Collector 容器，并暴露三个端口：

```sh
docker run \
  -p 127.0.0.1:4317:4317 \
  -p 127.0.0.1:4318:4318 \
  -p 127.0.0.1:55679:55679 \
  otel/opentelemetry-collector:0.157.0 \
  2>&1 | tee collector-output.txt
```

#### 端口说明

| 端口  | 协议        | 用途                        |
|-------|-------------|-----------------------------|
| 4317  | OTLP/gRPC   | 通过 gRPC 接收 OTLP 数据    |
| 4318  | OTLP/HTTP   | 通过 HTTP 接收 OTLP 数据    |
| 55679 | ZPages      | 内置调试 UI（Web 界面）      |

- `2>&1 | tee collector-output.txt` 将 Collector 的标准输出和标准错误同时输出到终端并保存到 `collector-output.txt` 文件中，便于后续查看日志。
- 本快速入门使用镜像的默认配置，无需提供自定义的 YAML 配置文件。

---

## 生成并收集遥测数据

### 第四步：发送测试追踪数据

**另开一个新终端**，执行以下命令，通过 `telemetrygen` 发送 3 条测试追踪数据：

```sh
$GOBIN/telemetrygen traces --otlp-insecure --traces 3
```

- `--otlp-insecure`：使用不加密的连接（适用于本地开发和测试）
- `--traces 3`：生成并发送 3 条追踪数据

### 第五步：验证 Collector 已接收数据

回到运行 Collector 的终端窗口，检查输出内容。你应该能看到 Collector 已成功摄取 span 的相关输出，包括：

- Trace ID（追踪 ID）
- Name（span 名称）
- Kind（span 类型）
- 时间戳（开始时间和结束时间）
- Status（状态）

你也可以在日志文件中搜索相关信息：

```sh
grep -i span collector-output.txt
```

### 第六步：通过 ZPages 可视化查看追踪

在浏览器中访问以下地址，通过 ZPages 内置调试 UI 以可视化方式检查追踪数据：

```
http://localhost:55679/debug/tracez
```

ZPages 是 OpenTelemetry Collector 内置的轻量级调试接口，无需额外的后端即可查看已采集的追踪信息。

### 第七步：停止 Collector

查看完毕后，在 Collector 终端窗口中按 `Ctrl-C` 停止 Collector 容器。

---

## 后续步骤

完成本快速入门后，建议继续探索以下内容：

| 主题         | 说明                                                                 | 链接                                              |
|--------------|----------------------------------------------------------------------|---------------------------------------------------|
| 配置         | 将 Collector 连接到真实后端，例如 Jaeger 或 Prometheus               | [配置文档](https://opentelemetry.io/docs/collector/configuration) |
| 部署模式     | 了解 Agent 模式与 Gateway 模式的区别及适用场景                       | [部署文档](https://opentelemetry.io/docs/collector/deploy/)       |
| 安装选项     | 通过二进制文件或 Kubernetes 等非 Docker 方式安装 Collector           | [安装文档](https://opentelemetry.io/docs/collector/install/)      |
| 组件注册表   | 浏览可用的 receivers（接收器）、processors（处理器）和 exporters（导出器） | [组件注册表](https://opentelemetry.io/ecosystem/registry/?language=collector) |
| Collector 概览 | 深入了解 Collector 的整体架构与功能                                 | [Collector 文档](https://opentelemetry.io/docs/collector)         |

---

## 相关资源

- [OpenTelemetry Collector GitHub 仓库](https://github.com/open-telemetry/opentelemetry-collector)
- [opentelemetry-collector-contrib — telemetrygen](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/cmd/telemetrygen)
- [Go GOBIN 环境变量说明](https://pkg.go.dev/cmd/go#hdr-Environment_variables)
