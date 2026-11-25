# Quick Start - Run Envoy

本文档介绍如何运行 Envoy 代理服务器，包括基本的启动方法、配置验证、日志管理和调试技巧。Envoy 可以作为系统守护进程运行，也可以在 Docker 容器中运行。掌握这些基础知识是使用 Envoy 的第一步。

## 版本和帮助信息

在开始运行 Envoy 之前，你可以通过以下命令查看版本信息和帮助文档：

```bash
envoy --version
envoy --help
```

如果使用 Docker 运行，可以使用以下命令：

```bash
docker run --rm envoyproxy/envoy:dev-<tag> --version
```

这些命令可以帮助你确认 Envoy 的版本信息，以及了解可用的命令行参数。

## 启动 Envoy

### 作为系统守护进程启动

Envoy 作为系统守护进程运行时，需要通过 `-c` 或 `--config-path` 参数指定配置文件：

```bash
envoy -c envoy-demo.yaml
```

这是最基本的启动方式，Envoy 会读取指定的配置文件并根据配置启动代理服务。

### 使用 Docker 启动

Docker 是运行 Envoy 最常见的方式之一。使用默认的演示配置可以快速启动 Envoy（不需要 `-c` 参数）：

```bash
docker run --rm -it -p 9901:9901 -p 10000:10000 envoyproxy/envoy:dev-<tag>
```

这个命令会：
- 映射端口 `9901` 作为管理接口
- 映射端口 `10000` 作为代理监听端口
- 使用默认的演示配置

如果需要使用自定义配置文件，可以通过卷挂载的方式：

```bash
docker run --rm -it \
  -v $(pwd)/envoy-custom.yaml:/envoy-custom.yaml \
  -p 9901:9901 -p 10000:10000 \
  envoyproxy/envoy:dev-<tag> -c /envoy-custom.yaml
```

### 验证代理是否正常运行

启动 Envoy 后，可以通过以下命令验证代理是否正常工作：

```bash
curl -v localhost:10000
```

如果代理正常运行，你应该能够看到响应信息。

## 配置覆盖（Config Override）

Envoy 提供了 `--config-yaml` 参数，允许你在运行时覆盖或合并配置。这个参数的工作机制需要特别注意：它会将覆盖配置**合并**到主配置中，而不是完全替换。

对于 YAML 列表类型的配置项（如 `listeners`、`clusters`），覆盖配置会**追加**到原有列表中，而不是替换整个列表。这是一个重要的设计决策，因为它允许你在不修改主配置文件的情况下动态添加配置。

使用示例：

```bash
envoy -c envoy-demo.yaml --config-yaml "$(cat envoy-override.yaml)"
```

例如，要更改管理接口的端口，可以创建一个覆盖配置：

```yaml
admin:
  address:
    socket_address:
      address: 127.0.0.1
      port_value: 9902
```

**重要警告**：在 Docker 环境中，如果需要从容器外部访问管理接口，应该考虑将地址设置为 `0.0.0.0`。但需要注意，这会将管理接口暴露给更广泛的网络范围，存在安全风险。在生产环境中应该采取适当的安全措施。

## 配置验证模式

Envoy 提供了一个非常实用的配置验证模式，可以在不实际启动服务器或建立网络连接的情况下检查配置文件的有效性。这对于 CI/CD 流程中的配置文件检查非常有用。

```bash
envoy --mode validate -c my-envoy-config.yaml
```

验证结果：
- 配置有效：退出代码为 `0`
- 配置无效：退出代码为 `1`，并输出错误信息

这个模式的设计哲学是"快速失败"（fail-fast），可以在部署前发现配置错误，避免运行时故障。

## 日志管理

Envoy 的日志系统被设计为容器友好型，采用了标准的 stdout/stderr 分离策略。

### 系统日志

默认情况下，系统日志会输出到 `/dev/stderr`。你可以通过 `--log-path` 参数将日志重定向到文件：

```bash
envoy -c envoy-demo.yaml --log-path logs/custom.log
```

### 访问日志

演示配置使用 `envoy.access_loggers.stdout` 将访问日志发送到 `/dev/stdout`。这种 stderr/stdout 的分离设计在容器环境中特别有用，因为：

1. 可以独立收集和处理系统日志和访问日志
2. 不需要额外的卷挂载
3. 符合云原生应用的 12-Factor 日志原则

这种设计决策体现了 Envoy 对容器化部署的深度优化。

## 网络配置

### IPv4 和 IPv6 支持

Envoy 默认同时使用 IPv4 和 IPv6。但在某些环境中（特别是非 Linux 主机上的 Docker 环境），IPv6 可能不被支持。

如果需要禁用 IPv6，可以在 cluster 配置中设置 `dns_lookup_family: V4_ONLY`：

```yaml
clusters:
- name: service_envoyproxy_io
  type: LOGICAL_DNS
  dns_lookup_family: V4_ONLY
```

这个配置特别适用于：
- Docker Desktop for Mac/Windows 环境
- 网络基础设施不支持 IPv6 的环境
- 需要避免 IPv6 DNS 查询超时的场景

设置 `V4_ONLY` 可以避免不必要的 DNS 查询尝试和超时等待，提高性能。

## 调试和日志级别

Envoy 提供了灵活的日志级别控制机制，支持全局级别和组件级别的配置。

### 全局日志级别

使用 `-l` 或 `--log-level` 参数设置全局日志级别：

可用的日志级别包括：
- `trace`: 最详细的跟踪信息
- `debug`: 调试信息
- `info`: 一般信息（默认级别）
- `warning` / `warn`: 警告信息
- `error`: 错误信息
- `critical`: 严重错误
- `off`: 关闭日志

### 按组件设置日志级别

更精细的控制可以通过 `--component-log-level` 参数实现，允许你为不同的组件设置不同的日志级别：

```bash
envoy -c envoy-demo.yaml -l off --component-log-level upstream:debug,connection:trace
```

这个示例中：
- 全局日志级别设置为 `off`（关闭）
- `upstream` 组件的日志级别设置为 `debug`
- `connection` 组件的日志级别设置为 `trace`

这种设计允许你在排查问题时只关注相关组件的日志，避免被大量无关日志淹没。例如，当排查上游连接问题时，可以只开启 `upstream` 和 `connection` 的详细日志。

**可用组件列表**：完整的组件列表可以在 Envoy 源码仓库的 `source/common/common/logger.h` 文件中的 `ALL_LOGGER_IDS` 找到。常用的组件包括：
- `upstream`: 上游连接和集群管理
- `connection`: TCP 连接管理
- `router`: HTTP 路由
- `http`: HTTP 处理
- `filter`: 过滤器链
- `admin`: 管理接口

### 为什么需要组件级别的日志控制

这个设计决策的背后原因是：
1. **性能考虑**：trace 级别的日志会显著影响性能，只在需要时开启特定组件
2. **可读性**：在高流量场景下，全局 debug 日志会产生海量信息，难以分析
3. **问题定位**：大多数问题只涉及特定组件，精确控制可以快速定位根因

## 最佳实践总结

1. **配置验证**：在部署前始终使用 `--mode validate` 验证配置文件
2. **日志分离**：利用 stdout/stderr 分离，在容器环境中实现日志分类收集
3. **渐进式调试**：从 `info` 级别开始，逐步提高特定组件的日志级别
4. **网络配置**：根据环境特点选择合适的 DNS 查询策略（V4_ONLY vs V4_V6）
5. **安全意识**：在 Docker 中暴露管理接口时要特别小心，避免使用 `0.0.0.0` 或采取额外的安全措施
6. **配置覆盖**：理解 `--config-yaml` 的合并机制，避免意外的配置追加行为

## 相关主题

- **Envoy 配置文件结构**：了解完整的配置文件语法和各个配置块的含义
- **管理接口（Admin Interface）**：深入了解管理接口提供的运维功能和 API
- **监听器（Listeners）配置**：配置 Envoy 监听的端口和协议
- **集群（Clusters）配置**：定义上游服务和负载均衡策略
- **过滤器（Filters）链**：理解 Envoy 的请求处理流水线
- **动态配置（xDS APIs）**：实现配置的动态更新，无需重启 Envoy
- **可观测性**：日志、指标、追踪的完整配置方案
- **生产部署最佳实践**：性能调优、安全加固、高可用配置