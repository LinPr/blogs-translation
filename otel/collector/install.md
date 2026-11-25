# Collector 安装

> 原文: https://opentelemetry.io/docs/collector/install/

本页介绍如何在各种操作系统和架构目标上安装 OpenTelemetry Collector。

在开始安装之前，建议先熟悉以下内容：
- [部署模式](https://opentelemetry.io/docs/collector/deployment/)
- [Collector 组件](https://opentelemetry.io/docs/collector/components/)
- [配置基础](https://opentelemetry.io/docs/collector/configuration/)

---

## 目录

- [Docker 安装](#docker-安装)
- [Kubernetes 安装](#kubernetes-安装)
- [二进制文件安装](#二进制文件安装)
  - [Linux](#linux)
  - [macOS](#macos)
  - [Windows](#windows)
- [从源码构建](#从源码构建)

---

## Docker 安装

### 拉取并运行镜像

可以从 DockerHub 或 ghcr.io 拉取 OpenTelemetry Collector 镜像：

**DockerHub：**

```sh
docker pull otel/opentelemetry-collector:0.157.0
docker run otel/opentelemetry-collector:0.157.0
```

**ghcr.io：**

```sh
docker pull ghcr.io/open-telemetry/opentelemetry-collector-releases/opentelemetry-collector:0.157.0
```

### 使用自定义配置文件

通过挂载卷的方式使用自定义配置文件（挂载到容器内的 `/etc/otelcol/config.yaml`）：

```sh
docker run -v $(pwd)/config.yaml:/etc/otelcol/config.yaml otel/opentelemetry-collector:0.157.0
```

> **注意：** 配置文件是 Collector 启动所必需的，`otel-collector-config.yaml` 文件必须存在，否则 Collector 无法启动。

### Docker Compose

在 `docker-compose.yaml` 中添加一个服务块，将本地配置文件映射到容器内的 `/etc/otelcol/config.yaml`。

**常用端口说明：**

| 端口  | 协议 | 用途                          |
|-------|------|-------------------------------|
| 4317  | TCP  | OTLP gRPC 接收器              |
| 4318  | TCP  | OTLP HTTP 接收器              |
| 8888  | TCP  | Collector 自身的 Prometheus 指标 |
| 8889  | TCP  | Prometheus 导出器指标         |
| 13133 | TCP  | 健康检查 (health check)       |
| 1888  | TCP  | pprof                         |
| 55679 | TCP  | zpages                        |

**最小化配置示例 (`config.yaml`)：**

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

exporters:
  debug:
    verbosity: detailed

service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [debug]
    metrics:
      receivers: [otlp]
      exporters: [debug]
    logs:
      receivers: [otlp]
      exporters: [debug]
```

该配置通过 gRPC（`0.0.0.0:4317`）和 HTTP（`0.0.0.0:4318`）接收 OTLP 数据，并通过设置为 `verbosity: detailed` 的 `debug` 导出器路由 traces、metrics 和 logs。

---

## Kubernetes 安装

### 使用 kubectl 部署

可以使用单条 `kubectl apply` 命令将 Collector 同时部署为 DaemonSet 和 Gateway 模式，指向官方示例配置（v0.157.0）：

```sh
kubectl apply -f https://raw.githubusercontent.com/open-telemetry/opentelemetry-collector/v0.157.0/examples/k8s/otel-config.yaml
```

> **注意：** 上述示例仅作为起点。生产环境部署建议使用 OpenTelemetry Helm Charts 或 OpenTelemetry Operator。

### 推荐：使用 OpenTelemetry Helm Charts

OpenTelemetry 官方提供了 Helm Charts，适合生产级别的 Kubernetes 部署。

### 推荐：使用 OpenTelemetry Operator

[OpenTelemetry Operator](https://github.com/open-telemetry/opentelemetry-operator) 提供了以下额外功能：

- **自动升级处理**：自动管理 Collector 版本升级
- **Service 配置**：根据 OTel 配置自动派生 Kubernetes `Service` 配置
- **自动 Sidecar 注入**：支持向 Deployment 自动注入 Sidecar

更多指导可参考 OpenTelemetry 文档中的 [Kubernetes 入门指南](https://opentelemetry.io/docs/kubernetes/)。

---

## 二进制文件安装

通过下载并运行预构建的二进制文件来安装 OpenTelemetry Collector。请根据操作系统选择对应的安装指南。

所有发布版本均可在 [opentelemetry-collector-releases GitHub 页面](https://github.com/open-telemetry/opentelemetry-collector-releases/releases) 找到。

### Linux

当前版本 **v0.157.0** 支持以下架构：

- amd64
- arm64
- i386
- ppc64le（仅限手动安装）

支持的包格式：APK、DEB、RPM

#### DEB 包安装（Debian/Ubuntu）

```sh
# 更新 apt 并安装 wget
sudo apt-get update
sudo apt-get install wget

# 下载 DEB 包（以 amd64 为例）
wget https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v0.157.0/otelcol_0.157.0_linux_amd64.deb

# 安装
sudo dpkg -i otelcol_0.157.0_linux_amd64.deb
```

#### RPM 包安装（Red Hat/CentOS）

```sh
# 下载 RPM 包（以 amd64 为例）
wget https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v0.157.0/otelcol_0.157.0_linux_amd64.rpm

# 安装
sudo yum install otelcol_0.157.0_linux_amd64.rpm
# 或
sudo rpm -ivh otelcol_0.157.0_linux_amd64.rpm
```

#### 手动安装（Tarball）

```sh
curl --proto '=https' --tlsv1.2 -fOL https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v0.157.0/otelcol_0.157.0_linux_amd64.tar.gz
tar -xvf otelcol_0.157.0_linux_amd64.tar.gz
```

#### Linux 安装后配置

使用包管理器安装后：

- **默认配置文件路径**：`/etc/otelcol/config.yaml`
- **systemd 服务**：Collector 作为 systemd 服务运行（**注意：自动服务配置需要 systemd**）
- **启动选项配置**：编辑 `/etc/otelcol/otelcol.conf` 中的 `OTELCOL_OPTIONS` 变量来调整启动参数

**常用运维命令：**

```sh
# 应用配置变更后重启服务
sudo systemctl restart otelcol

# 查看日志
sudo journalctl -u otelcol

# 查看所有 CLI 参数
/usr/bin/otelcol --help
```

---

### macOS

当前版本 **v0.157.0** 支持以下架构的 gzipped tarball 包：

- **amd64**（Intel）
- **arm64**（Apple Silicon）

#### Intel (amd64) 安装

```sh
curl --proto '=https' --tlsv1.2 -fOL https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v0.157.0/otelcol_0.157.0_darwin_amd64.tar.gz
tar -xvf otelcol_0.157.0_darwin_amd64.tar.gz
```

#### ARM (arm64 / Apple Silicon) 安装

```sh
curl --proto '=https' --tlsv1.2 -fOL https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v0.157.0/otelcol_0.157.0_darwin_arm64.tar.gz
tar -xvf otelcol_0.157.0_darwin_arm64.tar.gz
```

解压后，每个发布版本包含一个可直接运行的可执行文件。

---

### Windows

当前版本 **v0.157.0** 支持两种安装方式：

#### MSI 安装包

MSI 安装方式会将 Collector 安装为 Windows 服务，并以发行版名称注册应用程序事件日志源。

```powershell
msiexec /i https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v0.157.0/otelcol_0.157.0_windows_amd64.msi
```

#### 手动安装（Tarball）

```powershell
# 下载 tar.gz 包
Invoke-WebRequest -Uri https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v0.157.0/otelcol_0.157.0_windows_amd64.tar.gz -OutFile otelcol_0.157.0_windows_amd64.tar.gz

# 解压
tar -xvzf otelcol_0.157.0_windows_amd64.tar.gz
```

> 每个 Collector 发布版本都包含一个可安装并直接运行的可执行文件。

---

## 从源码构建

如果需要从源码编译 Collector，可以按以下步骤操作：

```sh
git clone https://github.com/open-telemetry/opentelemetry-collector.git
cd opentelemetry-collector
make install-tools
make otelcorecol
```

**步骤说明：**

1. `git clone` — 克隆官方仓库
2. `cd opentelemetry-collector` — 进入项目目录
3. `make install-tools` — 安装构建所需的工具链
4. `make otelcorecol` — 编译生成 `otelcorecol` 可执行文件

所有发布版本均可在 [opentelemetry-collector-releases GitHub 页面](https://github.com/open-telemetry/opentelemetry-collector-releases/releases) 找到。
