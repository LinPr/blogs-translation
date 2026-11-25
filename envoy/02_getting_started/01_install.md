# Installing Envoy

Envoy 是一个高性能的开源边缘和服务代理，专为云原生应用设计。本文介绍在不同平台上安装 Envoy 的各种方法，包括 Docker 容器、macOS、Linux 以及 Kubernetes 环境。官方推荐使用 Docker 镜像进行安装，因为它能提供最一致的运行环境，并且支持多种镜像变体以适配不同的使用场景。

---

## 安装方式概览

Envoy 提供以下主要安装方式：

1. **Docker 镜像**（官方推荐）
2. **macOS via Homebrew**
3. **Kubernetes with Envoy Gateway**
4. Linux 静态二进制文件（通过 GitHub Releases 下载）

> **重要提示：** 原先托管于 `https://apt.envoyproxy.io` 的 Debian/Ubuntu apt 仓库已停止维护（见 issue #44405）。不再建议通过 apt 包管理器安装 Envoy，请改用 Docker 镜像或从 GitHub Releases 下载静态二进制文件。

---

## 使用 Docker 安装（推荐）

Docker 是安装和运行 Envoy 的推荐方式，官方为 `amd64` 和 `arm64` 两种架构提供预构建镜像。

### 拉取并验证版本

```bash
docker pull envoyproxy/envoy:dev-4ea798a26b3245a9fac13fb858ba140cabc44a6a
docker run --rm envoyproxy/envoy:dev-4ea798a26b3245a9fac13fb858ba140cabc44a6a --version
```

### 使用 Distroless 变体

Distroless 镜像不包含操作系统的 shell 和其他不必要工具，体积更小、攻击面更小，是生产环境中最推荐的选项：

```bash
docker pull envoyproxy/envoy:distroless-dev-4ea798a26b3245a9fac13fb858ba140cabc44a6a
docker run --rm envoyproxy/envoy:distroless-dev-4ea798a26b3245a9fac13fb858ba140cabc44a6a --version
```

---

## Docker 镜像变体详解

Envoy 提供多种 Docker 镜像变体，以满足不同场景的需求：

### 核心变体

| 镜像名称 | 基础镜像 | 用途 |
|---------|---------|------|
| `envoyproxy/envoy:<version>` | Ubuntu | 标准生产用途，包含核心二进制文件 |
| `envoyproxy/envoy:distroless-<version>` | Distroless | 最高效、最安全的生产变体 |
| `envoyproxy/envoy:contrib-<version>` | Ubuntu | 包含 contrib 扩展（扩展功能，但要求较低） |
| `envoyproxy/envoy:tools-<version>` | — | 用于 CI 和配置的辅助工具 |

### 调试变体

当需要调试 Envoy 内部行为时，可使用包含调试符号的镜像变体：

- `envoyproxy/envoy:debug-<version>` — 所有类型均有对应的 debug 变体

### 开发分支标签

- `envoyproxy/envoy:dev` — 主分支最新构建（生产可用质量）
- `envoyproxy/envoy:dev-<SHA>` — 指定 commit SHA 的主分支构建

> **设计理由：** Envoy 的主分支被视为 release candidate 级别的质量。官方鼓励生产环境跟踪主分支，以便更早发现问题并推动快速修复。

### 版本标签规则

每个稳定版本发布时会创建两个 tag：
- 精确版本标签：如 `v1.73.7`
- 次要版本最新标签：如 `v1.73-latest`

这使得用户可以选择固定到特定 patch 版本，或者自动跟踪某个次要版本线的最新补丁。

---

## 最新稳定版本镜像（v1.39）

以下为当前最新稳定版本（v1.39）的所有官方镜像 tag：

| 变体 | Tag |
|------|-----|
| 默认（Ubuntu 基础） | `envoyproxy/envoy:v1.39-latest` |
| Contrib 扩展版 | `envoyproxy/envoy:contrib-v1.39-latest` |
| Distroless（推荐生产） | `envoyproxy/envoy:distroless-v1.39-latest` |
| Debug 调试版 | `envoyproxy/envoy:debug-v1.39-latest` |
| Contrib + Debug | `envoyproxy/envoy:contrib-debug-v1.39-latest` |
| 工具镜像 | `envoyproxy/envoy:tools-v1.39-latest` |

---

## 在 macOS 上安装

macOS 用户可以通过 Homebrew 安装 Envoy：

```bash
brew update
brew install envoy
```

安装后可通过以下命令验证：

```bash
envoy --version
```

---

## 在 Debian/Ubuntu Linux 上安装

> **警告：** apt 仓库 `https://apt.envoyproxy.io` 已不再维护，不建议使用。

对于 Debian 系 Linux，推荐改用以下方式之一：
- 使用 **Docker 镜像**运行 Envoy
- 从 [GitHub Releases](https://github.com/envoyproxy/envoy/releases) 下载**静态二进制文件**

---

## 在 Kubernetes 上通过 Envoy Gateway 安装

Envoy Gateway 是 Envoy 的 Kubernetes 原生入口控制器实现，基于 Kubernetes Gateway API 标准构建。

### 使用 Helm 安装 Envoy Gateway

```bash
helm install eg oci://docker.io/envoyproxy/gateway-helm \
  --version v0.0.0-latest \
  -n envoy-gateway-system \
  --create-namespace
```

### 等待部署就绪

```bash
kubectl wait --timeout=5m -n envoy-gateway-system deployment/envoy-gateway \
  --for=condition=Available
```

### 应用快速启动配置

```bash
kubectl apply -f https://github.com/envoyproxy/gateway/releases/download/latest/quickstart.yaml \
  -n default
```

Envoy Gateway 简化了在 Kubernetes 中部署和管理 Envoy 代理的流程，通过 Gateway API 提供声明式的流量管理配置。

---

## Contrib 扩展说明

Contrib 扩展是一类要求较低（lower requirements）的插件或过滤器，它们仅包含在特定的 contrib 镜像变体中（`contrib-<version>`），不包含在标准镜像中。

**使用 contrib 扩展的注意事项：**
- 必须使用 `envoyproxy/envoy:contrib-<version>` 或 `envoyproxy/envoy:contrib-debug-<version>` 镜像
- contrib 扩展的稳定性保证可能低于核心扩展
- 适合需要实验性功能或社区贡献功能的场景

---

## 构建镜像说明

`envoyproxy/envoy-build-ubuntu` 是 Envoy 的编译环境镜像，注意事项如下：

- 该镜像体积约为 **4–5 GB**，占用磁盘空间较大
- 该镜像**不包含**可运行的 Envoy 服务器二进制文件，仅用于从源码编译 Envoy
- 普通用户无需使用此镜像，仅在需要自定义编译 Envoy 时才需要

---

## 最佳实践与建议

1. **生产环境优先使用 Distroless 镜像**：体积最小，攻击面最小，安全性最高。

2. **跟踪主分支（dev tag）以获得最新修复**：Envoy 官方认为主分支质量达到生产可用标准，跟踪主分支有助于尽早发现兼容性问题。

3. **避免使用 apt 仓库**：该仓库已废弃，不再接收更新。

4. **Kubernetes 用户优先考虑 Envoy Gateway**：相比手动管理 Envoy 实例，Envoy Gateway 提供了更标准化的 Kubernetes 原生体验。

5. **需要调试时使用 debug 变体**：debug 镜像包含调试符号，便于通过 gdb 等工具分析崩溃或性能问题。

6. **版本固定策略**：生产环境建议使用精确版本 tag（如 `v1.39.0`）以保证部署可重现性；开发/测试环境可使用 `v1.39-latest` 自动获取补丁更新。

---

## 相关主题

- [Envoy 快速开始](https://www.envoyproxy.io/docs/envoy/latest/start/quick-start/) — 安装后的第一个 Envoy 配置示例
- [Envoy Gateway](https://gateway.envoyproxy.io/) — Kubernetes 原生的 Envoy 入口控制器
- [Docker Hub: envoyproxy/envoy](https://hub.docker.com/r/envoyproxy/envoy) — 所有官方镜像列表
- [GitHub Releases](https://github.com/envoyproxy/envoy/releases) — 静态二进制文件下载
- [Envoy 构建文档](https://www.envoyproxy.io/docs/envoy/latest/start/building) — 从源码编译 Envoy
- [Envoy 配置参考](https://www.envoyproxy.io/docs/envoy/latest/configuration/configuration) — 完整配置文档
- [Kubernetes Gateway API](https://gateway-api.sigs.k8s.io/) — Envoy Gateway 所基于的标准 API
