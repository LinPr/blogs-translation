# Docker and Building

本文介绍如何使用 Docker 运行 Envoy 代理，包括使用官方镜像、挂载自定义配置、构建自定义镜像、配置只读根文件系统以及处理非 root 用户权限等核心主题。Envoy 的 OCI 镜像由 Docker 构建并经过大规模测试，支持 `x86_64` 和 `arm64` 两种架构。

## 官方镜像与运行时支持

Envoy 的官方容器镜像托管在 Docker Hub 上（`envoyproxy/envoy`），由 Docker 构建并经过大规模测试。其他容器运行时（如 Podman）"可能可以正常运行，但尚未经过广泛测试"。

支持的架构：
- `x86_64`（AMD64）
- `arm64`（AArch64）

镜像标签格式通常为 `dev-<sha>`，例如：

```
envoyproxy/envoy:dev-<sha>
```

在生产环境中，建议固定使用具体的 SHA 标签，而非 `latest`，以确保镜像版本的确定性和可重复性。

## 使用 docker compose 运行

最常见的使用方式是通过 `docker compose` 挂载自定义配置文件。以下是一个最小化的 `docker-compose.yaml` 示例：

```yaml
version: '3'
services:
  envoy:
    image: envoyproxy/envoy:dev-<sha>
    ports:
      - "10000:10000"
    volumes:
      - ./envoy.yaml:/etc/envoy/envoy.yaml
```

**重要注意事项**：挂载的配置文件必须能被容器内的 `envoy` 用户读取。建议将配置文件设置为全局可读权限，或通过 `ENVOY_UID` 环境变量使容器用户 uid 与宿主机文件所有者 uid 一致。

## 构建自定义 Docker 镜像

如果需要将配置文件直接打包进镜像（而非运行时挂载），可以基于官方镜像构建自定义镜像。

**Dockerfile 示例**：

```dockerfile
FROM envoyproxy/envoy:dev-<sha>
COPY envoy.yaml /etc/envoy/envoy.yaml
RUN chmod go+r /etc/envoy/envoy.yaml
```

`chmod go+r` 确保容器内的 `envoy` 用户（非 root）可以读取该配置文件。

**构建与运行**：

```bash
docker build -t envoy:v1 .
docker run -d --name envoy -p 9901:9901 -p 10000:10000 envoy:v1
```

- 端口 `9901` 是 Envoy 的管理接口（Admin API）。
- 端口 `10000` 是默认的监听器端口，可根据 `envoy.yaml` 中的配置调整。

## 只读根文件系统

Envoy 容器支持以只读根文件系统模式运行，这是一种增强容器安全性的最佳实践，能有效防止恶意或意外的文件系统写操作。

不同平台的配置方式：

| 平台 | 配置方式 |
|---|---|
| Docker / Podman | 启动时添加 `--read-only` 标志 |
| Kubernetes | 在 `securityContext` 中设置 `readOnlyFilesystem: true` |
| Nomad | 在 task config block 中设置 `readonly_rootfs = true` |

**示例（Docker）**：

```bash
docker run -d --name envoy --read-only envoyproxy/envoy:dev-<sha>
```

**设计原因**：只读文件系统能将容器的攻击面降至最低，即使攻击者获得了代码执行权限，也无法篡改容器内的文件。

## 非 Root 用户权限管理

### 默认行为

容器默认以 root 用户启动，然后通过 Docker `ENTRYPOINT` 脚本将进程切换到 `envoy` 用户（uid/gid 均为 `101`）。

如果直接在 `docker run` 命令中通过 `--user` 指定用户，则不会发生上述权限降级过程。

**设计原因**：默认的 root 启动 + 降权机制，允许在启动阶段完成需要高权限的操作（例如绑定低于 1024 的端口的内核能力配置），随后以最小权限运行 Envoy 进程，兼顾了灵活性与安全性。

### 运行时修改 uid/gid

使用环境变量 `ENVOY_UID` 和 `ENVOY_GID` 可在运行时指定用户 uid 和 gid：

```bash
docker run -d --name envoy \
  -e ENVOY_UID=777 \
  -e ENVOY_GID=777 \
  envoyproxy/envoy:dev-<sha>
```

> **警告**：将 `ENVOY_UID` 设置为 `0` 会以 root 用户运行 Envoy 进程，这"有可能削弱运行容器的安全性"，生产环境中应避免此配置。

### 日志文件权限

Envoy 默认将日志输出到 `/dev/stdout` 和 `/dev/stderr`，无需额外权限配置。

如果需要将日志写入文件，`envoy` 用户必须对目标目录有写权限：

```bash
mkdir logs
chown 777 logs
docker run -d --name envoy \
  -v $(pwd)/logs:/var/log \
  -e ENVOY_UID=777 \
  envoyproxy/envoy:dev-<sha>
```

### 配置文件与二进制文件权限

挂载的配置文件必须对 `envoy` 用户可读，配置中引用的任何外部二进制文件也必须对 `envoy` 用户可执行。

推荐做法：将容器 uid 与宿主机当前用户 uid 保持一致，从而无需修改文件权限：

```bash
docker run -d --name envoy \
  -v $(pwd)/envoy.yaml:/etc/envoy/envoy.yaml \
  -e ENVOY_UID=$(id -u) \
  envoyproxy/envoy:dev-<sha>
```

`$(id -u)` 会自动获取当前宿主机用户的 uid，确保容器内外用户权限对齐。

## 绑定低于 1024 的端口

Unix/Linux 系统中，绑定 1024 以下的端口（如 HTTP 的 80 端口或 HTTPS 的 443 端口）通常需要 root 权限。由于 Envoy 以非 root 用户运行，直接绑定这些端口会失败。

**推荐解决方案**：使用 Docker 的端口映射功能，将宿主机的低编号端口映射到容器内的高编号端口：

```bash
docker run -d --name envoy -p 80:8000 envoyproxy/envoy:dev-<sha>
```

上述命令将宿主机的 `80` 端口映射到容器内的 `8000` 端口。Envoy 在容器内监听 `8000`（无需 root），外部流量仍通过宿主机的 `80` 端口进入。

**设计原因**：这种方式遵循了"最小权限原则"，Envoy 进程无需 root 权限即可提供标准 HTTP/HTTPS 服务，容器的整体安全性得到保障。

## 最佳实践汇总

- **固定镜像标签**：使用 `dev-<sha>` 或具体版本标签，避免使用 `latest`，确保部署的可重复性。
- **使用只读根文件系统**：结合 `--read-only` 标志减小攻击面。
- **避免以 root 运行 Envoy 进程**：不要将 `ENVOY_UID=0`，默认的降权机制已经提供了良好的安全基线。
- **使用 uid 对齐代替 chmod**：通过 `ENVOY_UID=$(id -u)` 匹配宿主机用户，比修改文件权限更安全、更整洁。
- **利用端口映射处理特权端口**：通过 Docker `-p` 参数将低编号宿主机端口映射到容器内高编号端口，避免容器内需要 root 权限。
- **日志默认走标准输出**：Envoy 默认输出到 stdout/stderr，与容器日志体系（如 Docker logs、Kubernetes 日志收集）天然兼容。

## 相关主题

- [Envoy 快速开始](https://www.envoyproxy.io/docs/envoy/latest/start/quick-start/index)
- [Envoy 配置参考（envoy.yaml）](https://www.envoyproxy.io/docs/envoy/latest/configuration/configuration)
- [Envoy 管理接口（Admin API）](https://www.envoyproxy.io/docs/envoy/latest/operations/admin)
- [Kubernetes 中运行 Envoy](https://www.envoyproxy.io/docs/envoy/latest/start/docker)
- [Envoy 沙箱示例](https://www.envoyproxy.io/docs/envoy/latest/start/sandboxes/index)
- [容器安全最佳实践（Docker 官方文档）](https://docs.docker.com/develop/security-best-practices/)
