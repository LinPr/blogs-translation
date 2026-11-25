# FAQ - Build

本文档涵盖 Envoy 构建相关的常见问题，包括如何获取预编译二进制文件、为什么使用 BoringSSL 作为 TLS 实现、以及如何优化编译速度。这些主题对于理解 Envoy 的分发策略、安全决策和开发工作流程至关重要。

## 预编译二进制文件与 Docker 镜像

Envoy 提供多种方式获取预编译二进制文件，官方推荐使用 Docker 镜像或从 GitHub releases 页面下载静态二进制文件。

### 平台支持

Envoy 在 Linux 平台上支持 `amd64` 和 `arm64` 两种架构。无论是 Docker 镜像还是预编译二进制文件，都针对这两种架构提供了构建版本。

### 包管理器安装

**macOS (Homebrew):**

```sh
brew update && brew install envoy
```

这是在 macOS 上安装 Envoy 最简单的方式。Homebrew 会自动处理依赖关系并安装最新稳定版本。

**Debian/Ubuntu apt:**

需要注意的是，`https://apt.envoyproxy.io` 的 apt 仓库目前处于未维护状态。官方建议使用 Docker 镜像或从 GitHub releases 页面下载静态二进制文件，而不是通过 apt 安装。

### Docker 镜像

Docker 是获取和运行 Envoy 的推荐方式。可以拉取开发版本并验证：

```sh
docker pull envoyproxy/envoy:dev-4ea798a26b3245a9fac13fb858ba140cabc44a6a
docker run --rm envoyproxy/envoy:dev-<SHA> --version
```

### 镜像变体

`envoyproxy/envoy` 提供多个镜像变体以满足不同的使用场景：

| 镜像变体 | 用途 | 基础镜像 |
|---|---|---|
| `envoy:<version>` | 核心二进制文件 | Ubuntu |
| `distroless-<version>` | 核心二进制文件（最高效和安全） | Distroless nonroot/nossl |
| `contrib-<version>` | 核心 + 所有 contrib 扩展 | Ubuntu |
| `tools-<version>` | CI/配置管道工具 | — |
| `debug-<version>` | 带调试符号的二进制文件 | — |
| `dev` / `dev-<SHA>` | 跟踪 `main` 分支（候选发布质量） | — |

**distroless 变体**是官方描述为"最高效和安全"的选择。它基于 Google 的 Distroless 镜像（nonroot/nossl），去除了所有不必要的操作系统组件，大幅减小了攻击面和镜像体积。对于生产环境部署，这是推荐的选择。

**contrib 变体**包含了所有贡献的扩展模块。如果你需要使用社区贡献的扩展功能，应该选择这个变体。

### 版本标签策略

稳定版本遵循 `v1.73.7` 和 `v1.73-latest` 的模式。当前最新稳定版本是 `v1.39-latest`，开发版本标签为 `envoyproxy/envoy:dev`。

开发版镜像 (`dev` 和 `dev-<SHA>`) 跟踪 `main` 分支，具有候选发布的质量水平。它们适合用于测试最新特性，但不建议用于生产环境。

### Kubernetes 部署 (Envoy Gateway)

通过 Helm 安装 Envoy Gateway：

```sh
helm install eg oci://docker.io/envoyproxy/gateway-helm --version v0.0.0-latest \
  -n envoy-gateway-system --create-namespace
kubectl wait --timeout=5m -n envoy-gateway-system deployment/envoy-gateway \
  --for=condition=Available
kubectl apply -f https://github.com/envoyproxy/gateway/releases/download/latest/quickstart.yaml -n default
```

完整的 Envoy Gateway 文档可在 `gateway.envoyproxy.io/docs/` 查阅。

### 构建镜像

`envoyproxy/envoy-build-ubuntu` 镜像专门用于编译 Envoy，按 commit SHA 进行版本管理以实现可重现构建。这个镜像需要约 4-5 GB 的磁盘空间，但它不包含可运行的 Envoy 服务器——它的唯一目的是提供编译环境。

## BoringSSL vs OpenSSL

Envoy 默认使用 BoringSSL 作为 TLS 实现，这个决策背后有深刻的技术和安全考量。

### 为什么选择 BoringSSL

Envoy 团队选择 BoringSSL 的核心原因用一句话概括："getting TLS right is very, very hard"（正确实现 TLS 非常非常困难）。这个决策的关键因素是能够依赖 Google 世界级的密码学专家团队来维护代码库。

实用主义的逻辑是：如果 BoringSSL 能够满足 Google 的生产标准，那么它就能满足 Envoy 的需求。这种策略让 Envoy 项目能够专注于代理层的功能，而将 TLS 的复杂性和安全性交给专门的团队处理。

BoringSSL 被描述为"Google 维护的精简 TLS 实现"——它优先考虑正确性和可审计性，而不是功能的广度。这种设计哲学与 Envoy 的安全优先理念高度一致。

### OpenSSL 替代方案

尽管 BoringSSL 是默认选择，Envoy 仍然通过 `--config=openssl` Bazel 标志支持 OpenSSL 作为可选的 TLS 后端。使用 OpenSSL 的典型场景包括：

- 环境强制要求通过 OpenSSL 实现 FIPS 合规性
- 组织政策要求使用特定的密码学库
- 特定平台的约束条件

**重要警告：** OpenSSL 构建不在 Envoy 官方安全策略的覆盖范围内。这意味着漏洞响应和安全保证不会延伸到该配置。对于生产环境，这是一个需要仔细权衡的重要考量因素。

### 权衡对比

| | BoringSSL | OpenSSL |
|---|---|---|
| 默认选项 | 是 | 否 |
| 安全策略覆盖 | 是 | 否 |
| FIPS 合规路径 | 否 | 是 |
| 构建标志 | 默认 | `--config=openssl` |

对于需要 Envoy 安全策略覆盖的生产部署，BoringSSL 仍然是默认和推荐的选择。只有在有明确的 FIPS 合规要求或其他强制性约束时，才应考虑使用 OpenSSL 构建。

## 编译速度优化

Envoy 的编译速度是一个众所周知的挑战，理解其原因和优化策略对于提升开发效率至关重要。

### 为什么编译缓慢

Envoy 编译速度慢的主要原因包括：

1. **C++ 模板的滥用**：C++ 模板会显著降低编译时间。模板在编译时进行实例化，每个不同的模板参数组合都会生成新的代码，导致编译单元膨胀。

2. **gmock 的重度模板化**：测试框架 gmock "高度模板化，因此编译速度非常差"。由于 Envoy 有大量的单元测试，这个问题被放大了。

3. **代码库和扩展的持续增长**：随着功能不断增加，代码库规模不断扩大，扩展数量也在增加，这使得编译时间问题愈发严重。

这些因素叠加在一起，使得完整构建 Envoy 成为一个耗时的过程。

### 推荐的构建硬件

官方建议使用以下规格的硬件来处理完整构建：

- **CPU**：36+ 核心的云虚拟机
- **内存**：每个核心约 2 GiB RAM

这样的配置可以在合理的时间内完成完整构建。对于本地开发，可以使用 VS Code Remote Development 等工具与云虚拟机配对，既能享受云端的强大算力，又能保持本地的开发体验。

### 存储的关键作用

**存储类型对构建速度有决定性影响**。官方强烈建议：

- **使用本地临时 SSD**：将构建目录放在本地 SSD 上
- **避免网络块存储**：如 AWS EBS 等网络块存储设备

原因在于 Envoy 的构建是磁盘密集型的。在慢速存储上，构建会变成 I/O 受限，即使有强大的 CPU 也无法充分利用。本地 SSD 的低延迟和高 IOPS 能够显著提升构建速度。

### 未来的改进方向

文档提到了两个长期可能的优化方向：

1. **将某些扩展移出主仓库**：这可以减少单次构建需要编译的代码量，让开发者只编译他们实际需要的部分。

2. **预编译头文件 (Precompiled Headers)**：通过预编译常用的头文件，可以减少重复的模板实例化工作。

需要注意的是，这些是长期考虑的方向，文档中并未涉及缓存策略、依赖管理技术或 Bazel 构建系统的具体调优技巧。对于这些高级主题，需要参考更广泛的 Envoy 构建文档或贡献者指南。

## 最佳实践总结

1. **生产部署**：优先使用 `distroless` 镜像变体以获得最佳的安全性和效率
2. **开发环境**：考虑使用云虚拟机（36+ 核心，每核心 2 GiB RAM）配合本地 SSD 进行构建
3. **TLS 实现**：除非有明确的 FIPS 或政策要求，否则保持使用默认的 BoringSSL
4. **持续集成**：使用 `tools` 镜像变体来运行配置验证和管道工具
5. **调试场景**：需要调试符号时使用 `debug` 镜像变体

## 相关主题

- Envoy 安装指南 (`/docs/envoy/latest/start/install`)
- Envoy Gateway 文档 (`gateway.envoyproxy.io/docs/`)
- Bazel 构建系统配置
- Envoy 贡献者指南
- Envoy 安全策略
- FIPS 合规性配置
- Docker 镜像安全最佳实践
- 分布式构建系统（用于加速大规模编译）