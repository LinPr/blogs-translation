# 非 Kubernetes 环境的基础设施和进程插桩

> 原文: https://opentelemetry.io/docs/guidance/blueprints/instrumenting-applications-and-processes-on-nonk8s-environments/

本蓝图针对在传统虚拟机、裸机服务器和非编排容器环境中实施 OpenTelemetry 的平台工程和 SRE 团队。

---

## 目录

- [核心问题](#核心问题)
- [战略指南](#战略指南)
- [实施路线图](#实施路线图)
- [架构模式](#架构模式)
- [配置示例](#配置示例)

---

## 核心问题

在非编排环境中部署可观测性面临三个相互关联的核心挑战：

### 问题概览表

| 问题领域 | 具体表现 | 影响 | 解决优先级 |
|---------|---------|------|-----------|
| **手动遥测部署** | 在每台主机上手动安装和更新 OpenTelemetry 代理 | 重复劳动、易错、部署缓慢 | 🔴 高 |
| **碎片化插桩** | 不同团队采用不一致的代理、SDK 和语义约定 | 数据无法关联、排查困难 | 🔴 高 |
| **孤立的数据管道** | 各应用或团队独立配置导出 | 重复工作、无法统一策略 | 🟡 中 |

### 1. 手动遥测部署

```
传统部署方式的问题：

主机 A          主机 B          主机 C
  │               │               │
  ▼               ▼               ▼
手动SSH登录    手动SSH登录    手动SSH登录
  │               │               │
  ▼               ▼               ▼
下载安装包      下载安装包      下载安装包
  │               │               │
  ▼               ▼               ▼
修改配置        修改配置        修改配置
  │               │               │
  ▼               ▼               ▼
启动服务        启动服务        启动服务

❌ 每台主机重复相同操作
❌ 配置容易漂移
❌ 更新版本困难
❌ 无法快速响应安全漏洞
```

**影响：**
- 部署新版本需要数天甚至数周
- 配置错误导致数据丢失或不一致
- 安全补丁响应缓慢
- 运维团队负担重

---

### 2. 碎片化插桩

不同团队采用不同的方式导致遥测数据无法统一关联：

| 团队 | 使用工具 | 语义约定 | 导出格式 | 结果 |
|-----|---------|---------|---------|------|
| 团队 A | OpenTelemetry Java SDK v1.20 | 自定义属性 | OTLP/gRPC | ✅ 可用 |
| 团队 B | OpenTelemetry Go SDK v1.18 | 部分标准约定 | OTLP/HTTP | ⚠️ 部分可关联 |
| 团队 C | 遗留 APM 代理 | 供应商专属 | 专有协议 | ❌ 孤立 |
| 团队 D | 自研埋点 | 无标准 | 直接写日志 | ❌ 无法关联 |

**问题示例：**

```
分布式追踪断裂：

[Service A]           [Service B]           [Service C]
   (团队 A)               (团队 B)               (团队 C)
     │                     │                     │
     │ W3C TraceContext   │  自定义 Header       │
     ├───────────────────►│                     │
     │                    │                     │
     │                    ├─────────────────────►│
     │                    │                     │
     │                    │                     ❌ 追踪链断裂
     
结果：无法端到端追踪，只能看到孤立片段
```

---

### 3. 孤立的数据管道

每个应用直接配置导出目标，导致：

```
混乱的导出配置：

App 1 ──OTLP──► Backend A
App 2 ──OTLP──► Backend A
App 3 ──OTLP──► Backend B
App 4 ──HTTP──► Backend A
App 5 ──gRPC──► Backend C

❌ 重复配置相同的导出设置
❌ 无法统一应用采样、过滤、转换
❌ 更换后端需要修改所有应用
❌ 缺乏中心故障点监控
```

**影响：**
- 策略变更需要协调所有团队
- 无法集中控制成本（采样、过滤）
- 后端迁移成本高
- 数据质量问题难以追踪

---

## 战略指南

三个核心解决方案：

### 指南 1: 集中式代理生命周期管理

**目标：** 统一管理所有主机上的 OpenTelemetry 代理，实现远程配置和更新。

#### 推荐方案：OpAMP (Open Agent Management Protocol)

OpAMP 是 OpenTelemetry 的代理管理协议（目前处于 Beta 状态），支持：

- ✅ 远程配置管理
- ✅ 代理版本管理和升级
- ✅ 健康状态监控
- ✅ 安全的双向通信

```
OpAMP 架构：

┌─────────────────────────────────────────────────────────┐
│                   OpAMP Server                          │
│         (集中管理平面)                                   │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐   │
│  │  配置管理   │  │  版本控制   │  │  状态监控   │   │
│  └─────────────┘  └─────────────┘  └─────────────┘   │
└──────────────┬───────────────┬────────────────┬────────┘
               │               │                │
               ▼               ▼                ▼
          ┌────────┐      ┌────────┐      ┌────────┐
          │ Agent  │      │ Agent  │      │ Agent  │
          │  主机1  │      │  主机2  │      │  主机N  │
          └────────┘      └────────┘      └────────┘
```

#### OpAMP 部署模式对比

| 模式 | 描述 | 适用场景 | 控制程度 |
|-----|------|---------|---------|
| **Supervisor 模式** | OpAMP 代理控制完整的 Collector 生命周期 | 需要完全自动化管理 | 🔴 完全控制 |
| **Extension 模式** | Collector 内嵌 OpAMP 扩展，仅报告状态 | 保留本地配置，添加可观测性 | 🟡 监控为主 |

**Supervisor 模式示例：**

```yaml
# OpAMP Supervisor 配置
server:
  endpoint: wss://opamp-server.example.com/v1/opamp
  
agent:
  executable: /usr/bin/otelcol-contrib
  
capabilities:
  # 接受远程配置
  accepts_remote_config: true
  # 接受远程包管理（升级）
  accepts_packages: true
  # 报告健康状态
  reports_health: true
  # 报告有效配置
  reports_effective_config: true
```

#### 降级方案：配置管理工具

如果 OpAMP 不可用，使用成熟的配置管理工具：

| 工具 | 优势 | 劣势 |
|-----|------|------|
| **Ansible** | 无代理、简单、广泛采用 | 推送模式、需要SSH访问 |
| **Puppet** | 声明式、成熟稳定 | 需要代理、学习曲线 |
| **Chef** | 强大、灵活 | 复杂、需要服务器 |
| **Salt** | 快速、可扩展 | 需要代理 |

**Ansible 示例：**

```yaml
# ansible playbook: deploy-collector.yml
---
- name: 部署 OpenTelemetry Collector
  hosts: all_servers
  become: yes
  
  vars:
    collector_version: "0.91.0"
    collector_config_template: "collector-config.yaml.j2"
  
  tasks:
    - name: 下载 Collector 二进制文件
      get_url:
        url: "https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v{{ collector_version }}/otelcol-contrib_{{ collector_version }}_linux_amd64.tar.gz"
        dest: "/tmp/otelcol.tar.gz"
    
    - name: 解压安装
      unarchive:
        src: "/tmp/otelcol.tar.gz"
        dest: "/usr/local/bin/"
        remote_src: yes
    
    - name: 部署配置文件
      template:
        src: "{{ collector_config_template }}"
        dest: "/etc/otelcol/config.yaml"
      notify: 重启 collector
    
    - name: 创建 systemd 服务
      copy:
        dest: "/etc/systemd/system/otelcol.service"
        content: |
          [Unit]
          Description=OpenTelemetry Collector
          After=network.target
          
          [Service]
          ExecStart=/usr/local/bin/otelcol-contrib --config=/etc/otelcol/config.yaml
          Restart=always
          
          [Install]
          WantedBy=multi-user.target
    
    - name: 启动服务
      systemd:
        name: otelcol
        state: started
        enabled: yes
  
  handlers:
    - name: 重启 collector
      systemd:
        name: otelcol
        state: restarted
```

#### 配置分层模型

无论使用哪种管理方式，都应采用分层配置：

```
配置分层架构：

┌─────────────────────────────────────────────────────┐
│  第 1 层：平台基线配置 (Platform Baseline)          │
│  ─────────────────────────────────────────────────  │
│  - 组织级语义约定                                   │
│  - 标准导出目标                                     │
│  - 安全和合规设置                                   │
│  - 基础资源检测器                                   │
│  由平台团队完全控制，所有主机继承                   │
└─────────────────────────────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────┐
│  第 2 层：环境覆盖 (Environment Overlay)            │
│  ─────────────────────────────────────────────────  │
│  - 环境特定设置 (dev/staging/prod)                  │
│  - 区域或数据中心特定配置                           │
│  - 环境级采样率                                     │
│  由平台团队管理，按环境应用                         │
└─────────────────────────────────────────────────────┘
                      ▼
┌─────────────────────────────────────────────────────┐
│  第 3 层：工作负载定制 (Workload Customization)     │
│  ─────────────────────────────────────────────────  │
│  - 应用特定插桩配置                                 │
│  - 业务属性添加                                     │
│  - 特定服务的采样覆盖                               │
│  工作负载团队有限控制，经过审批                     │
└─────────────────────────────────────────────────────┘
```

---

### 指南 2: 网关聚合层

**目标：** 部署集中式 Collector Gateway，统一处理、路由和导出遥测数据。

#### 架构对比

**❌ 不推荐：直接导出**

```
App 1 ────OTLP───► Backend
App 2 ────OTLP───► Backend
App 3 ────OTLP───► Backend
App N ────OTLP───► Backend

问题：
- 每个应用独立配置
- 无法集中应用策略
- 后端变更影响所有应用
- N 个连接到后端
```

**✅ 推荐：Gateway 模式**

```
App 1 ─┐
App 2 ─┼──OTLP──► ┌──────────────┐
App 3 ─┤          │   Gateway    │ ──OTLP──► Backend
App N ─┘          │   Collector  │
                  │              │
                  │ - 采样       │
                  │ - 过滤       │
                  │ - 转换       │
                  │ - 路由       │
                  └──────────────┘

优势：
✅ 统一策略应用点
✅ 应用解耦于后端
✅ 减少后端连接数
✅ 集中故障监控
```

#### Gateway 部署拓扑

| 拓扑 | 架构 | 适用场景 | 复杂度 |
|-----|------|---------|--------|
| **专用 VM** | 独立虚拟机运行 Gateway | 小规模，流量可预测 | 低 |
| **负载均衡池** | 多个 Gateway 实例 + LB | 中等规模，需要高可用 | 中 |
| **容器化服务** | Docker/Podman 运行 | 混合环境，已有容器基础设施 | 中 |
| **区域网关** | 每个数据中心独立 Gateway | 多区域，降低跨区流量 | 高 |

**区域网关示例：**

```
多区域架构：

┌──────── 区域 A (us-east-1) ────────┐
│                                     │
│  App1 ─┐                           │
│  App2 ─┼──► Gateway A ──┐          │
│  App3 ─┘                │          │
└─────────────────────────┼──────────┘
                          │
┌──────── 区域 B (eu-west-1) ────────┤
│                         │           │
│  App4 ─┐                │           │
│  App5 ─┼──► Gateway B ──┤           │
│  App6 ─┘                │           │
└─────────────────────────┼───────────┘
                          │
                          ▼
                  ┌───────────────┐
                  │   Backend     │
                  │  (Centralized)│
                  └───────────────┘

优势：
- 降低跨区域带宽成本
- 区域故障隔离
- 符合数据主权要求
```

#### Gateway 高可用配置

```yaml
# Gateway Collector 配置（高可用）
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

processors:
  # 第一个处理器：内存限制器（防止 OOM）
  memory_limiter:
    check_interval: 1s
    limit_mib: 512
    spike_limit_mib: 128
  
  # 批处理器
  batch:
    timeout: 10s
    send_batch_size: 1024
  
  # 资源检测器
  resourcedetection:
    detectors: [env, system]
    timeout: 2s
  
  # 属性处理器：添加 gateway 标识
  attributes:
    actions:
      - key: gateway.id
        value: ${GATEWAY_ID}
        action: insert

exporters:
  otlp:
    endpoint: backend.example.com:4317
    # 重试配置
    retry_on_failure:
      enabled: true
      initial_interval: 5s
      max_interval: 30s
      max_elapsed_time: 300s
    # 发送队列
    sending_queue:
      enabled: true
      num_consumers: 10
      queue_size: 5000
  
  # 持久化队列（可选，需要 file_storage 扩展）
  # 在后端故障时防止数据丢失
  file_storage:
    directory: /var/lib/otelcol/queue
    timeout: 10s

extensions:
  health_check:
    endpoint: 0.0.0.0:13133
  
  pprof:
    endpoint: 0.0.0.0:1777
  
  zpages:
    endpoint: 0.0.0.0:55679

service:
  extensions: [health_check, pprof, zpages]
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, resourcedetection, attributes, batch]
      exporters: [otlp]
    
    metrics:
      receivers: [otlp]
      processors: [memory_limiter, resourcedetection, attributes, batch]
      exporters: [otlp]
    
    logs:
      receivers: [otlp]
      processors: [memory_limiter, resourcedetection, batch]
      exporters: [otlp]
```

**负载均衡配置（HAProxy 示例）：**

```conf
# HAProxy 配置
frontend otelcol_grpc
    bind *:4317
    mode tcp
    default_backend otelcol_gateways

backend otelcol_gateways
    mode tcp
    balance roundrobin
    option tcp-check
    
    # 健康检查
    tcp-check connect port 13133
    
    # Gateway 实例
    server gateway1 10.0.1.10:4317 check
    server gateway2 10.0.1.11:4317 check
    server gateway3 10.0.1.12:4317 check
```

---

### 指南 3: 标准化资源归属

**目标：** 确保所有遥测数据包含一致的资源属性，实现跨服务关联。

#### 核心资源属性

遵循 [OpenTelemetry 语义约定](../../concepts/semantic-conventions.md)：

| 属性类别 | 关键属性 | 检测方式 | 优先级 |
|---------|---------|---------|--------|
| **服务标识** | `service.name`<br>`service.version`<br>`service.namespace` | 环境变量或配置文件 | 🔴 必需 |
| **部署环境** | `deployment.environment`<br>`deployment.environment.name` | 环境变量 | 🔴 必需 |
| **主机信息** | `host.name`<br>`host.id`<br>`host.type` | 自动检测 | 🟡 推荐 |
| **进程信息** | `process.pid`<br>`process.command`<br>`process.executable.name` | 自动检测 | 🟡 推荐 |
| **操作系统** | `os.type`<br>`os.version` | 自动检测 | 🟢 可选 |
| **容器信息** | `container.id`<br>`container.name`<br>`container.image.name` | 自动检测（如适用） | 🟢 可选 |

#### 资源检测配置

```yaml
# Collector 配置 - 自动资源检测
processors:
  resourcedetection:
    detectors:
      # 从环境变量检测
      - env
      # 系统信息检测
      - system
      # Docker 容器检测
      - docker
    
    # 超时设置
    timeout: 5s
    
    # 覆盖策略
    override: false  # 不覆盖已有属性
```

**环境变量设置：**

```bash
# /etc/environment 或服务启动脚本
export OTEL_SERVICE_NAME="payment-service"
export OTEL_SERVICE_VERSION="2.3.1"
export OTEL_SERVICE_NAMESPACE="commerce"
export OTEL_DEPLOYMENT_ENVIRONMENT="production"

# 可选：业务属性
export OTEL_RESOURCE_ATTRIBUTES="team=payments,cost_center=engineering"
```

#### 资源属性验证

创建验证脚本确保必需属性存在：

```python
# validate_telemetry.py
import sys
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource

REQUIRED_ATTRIBUTES = [
    "service.name",
    "service.version",
    "deployment.environment",
]

def validate_resource(resource: Resource) -> bool:
    """验证资源属性完整性"""
    missing = []
    
    for attr in REQUIRED_ATTRIBUTES:
        if attr not in resource.attributes:
            missing.append(attr)
    
    if missing:
        print(f"❌ 缺少必需属性: {', '.join(missing)}", file=sys.stderr)
        return False
    
    print("✅ 资源属性验证通过")
    return True

# 在应用启动时调用
if __name__ == "__main__":
    provider = trace.get_tracer_provider()
    resource = provider.resource
    
    if not validate_resource(resource):
        sys.exit(1)
```

---

## 实施路线图

渐进式实施的六个阶段：

```
实施路线图时间线：

第1步 ──► 第2步 ──► 第3步 ──► 第4步 ──► 第5步 ──► 第6步
 │         │         │         │         │         │
 ▼         ▼         ▼         ▼         ▼         ▼
定义     部署     打包      部署     强制      集中
标准     OpAMP    代理      网关     属性      治理

时间估算：
└─2周─┘ └─4周─┘ └─3周─┘ └─2周─┘ └─2周─┘ └─持续─┘
```

### 第 1 步：定义基线遥测标准

**时间：** 2 周  
**负责：** 平台团队 + 关键应用团队代表

**任务清单：**

- [ ] 确定组织级语义约定
- [ ] 定义必需资源属性清单
- [ ] 制定配置分层模型
- [ ] 明确配置所有权边界
- [ ] 创建标准配置模板
- [ ] 编写部署文档

**输出物：**

```
deliverables/
├── standards.md              # 遥测标准文档
├── required-attributes.yaml  # 必需属性清单
├── config-layers.md          # 配置分层说明
├── collector-template.yaml   # 标准 Collector 配置
└── deployment-guide.md       # 部署指南
```

---

### 第 2 步：部署 OpAMP 管理平面

**时间：** 4 周  
**负责：** 平台团队

**架构决策：**

选择 OpAMP 部署模式：

```
OpAMP 管理平面选项：

┌────────────────────────────────────────────────────┐
│ 选项 A: BindPlane OpAMP (开源)                     │
│ - 完整的 OpAMP 服务器实现                          │
│ - UI 管理界面                                      │
│ - 适合：快速启动，需要 UI                         │
└────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────┐
│ 选项 B: 自建 OpAMP 服务器                          │
│ - 基于 OpAMP 规范自行实现                          │
│ - 与内部系统深度集成                               │
│ - 适合：特殊需求，有开发资源                       │
└────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────┐
│ 选项 C: 暂不使用 OpAMP                             │
│ - 使用配置管理工具（Ansible/Puppet）               │
│ - 适合：OpAMP 不成熟，已有配置管理基础设施         │
└────────────────────────────────────────────────────┘
```

**任务（选择 OpAMP）：**

- [ ] 安装 OpAMP 服务器
- [ ] 配置 TLS 证书
- [ ] 设置认证和授权
- [ ] 集成配置版本控制
- [ ] 部署监控和告警
- [ ] 在测试环境验证

---

### 第 3 步：打包标准化代理和 SDK

**时间：** 3 周  
**负责：** 平台团队

**打包策略：**

| 交付方式 | 内容 | 适用场景 |
|---------|------|---------|
| **预烘焙镜像** | 包含 Collector 的 VM 镜像 | 云环境，自动扩缩容 |
| **安装包** | RPM/DEB 包 | 传统服务器 |
| **容器镜像** | Docker 镜像 | 容器化工作负载 |
| **SDK 库** | 各语言的标准配置库 | 应用插桩 |
| **启动脚本** | 自动配置脚本 | 遗留应用 |

**示例：创建 RPM 包**

```spec
# otelcol.spec
Name:           otelcol-company
Version:        0.91.0
Release:        1%{?dist}
Summary:        Company OpenTelemetry Collector

License:        Apache-2.0
URL:            https://github.com/open-telemetry/opentelemetry-collector
Source0:        otelcol-contrib-%{version}.tar.gz
Source1:        otelcol.service
Source2:        config.yaml

%description
Company-standard OpenTelemetry Collector with pre-configured defaults

%install
mkdir -p %{buildroot}/usr/bin
mkdir -p %{buildroot}/etc/otelcol
mkdir -p %{buildroot}/usr/lib/systemd/system

install -m 755 otelcol-contrib %{buildroot}/usr/bin/
install -m 644 %{SOURCE1} %{buildroot}/usr/lib/systemd/system/
install -m 644 %{SOURCE2} %{buildroot}/etc/otelcol/

%files
/usr/bin/otelcol-contrib
/etc/otelcol/config.yaml
/usr/lib/systemd/system/otelcol.service

%changelog
* Mon Jan 15 2024 Platform Team <platform@company.com> - 0.91.0-1
- Initial release with company standards
```

---

### 第 4 步：部署网关层

**时间：** 2 周  
**负责：** 平台团队

**部署清单：**

- [ ] 选择网关拓扑（单区域/多区域）
- [ ] 部署网关实例
- [ ] 配置负载均衡器
- [ ] 设置健康检查
- [ ] 配置自动扩缩容（如需要）
- [ ] 部署监控 Dashboard
- [ ] 配置告警规则
- [ ] 更新 DNS 记录

**网关监控指标：**

```yaml
# Prometheus 告警规则示例
groups:
  - name: otelcol-gateway
    rules:
      - alert: GatewayHighMemoryUsage
        expr: process_memory_rss{job="otelcol-gateway"} > 500MB
        for: 5m
        annotations:
          summary: "Gateway 内存使用率过高"
      
      - alert: GatewayQueueFull
        expr: otelcol_exporter_queue_size / otelcol_exporter_queue_capacity > 0.8
        for: 2m
        annotations:
          summary: "Gateway 导出队列接近满"
      
      - alert: GatewayExportFailures
        expr: rate(otelcol_exporter_send_failed_spans[5m]) > 100
        annotations:
          summary: "Gateway 导出失败率高"
```

---

### 第 5 步：强制资源归属

**时间：** 2 周（实施） + 持续（验证）  
**负责：** 平台团队 + 应用团队

**实施方式：**

1. **在 Gateway 验证**

```yaml
# Gateway Collector 配置 - 强制属性验证
processors:
  filter/missing_attributes:
    error_mode: ignore
    traces:
      span:
        # 拒绝缺少必需属性的 span
        - 'resource.attributes["service.name"] == nil'
        - 'resource.attributes["deployment.environment"] == nil'
  
  # 添加告警标签
  attributes/validation_failed:
    actions:
      - key: validation.failed
        value: "missing_required_attributes"
        action: insert
```

2. **提供验证工具**

```bash
#!/bin/bash
# validate-telemetry.sh

echo "验证遥测配置..."

REQUIRED_VARS=(
    "OTEL_SERVICE_NAME"
    "OTEL_SERVICE_VERSION"
    "OTEL_DEPLOYMENT_ENVIRONMENT"
)

MISSING=()

for var in "${REQUIRED_VARS[@]}"; do
    if [ -z "${!var}" ]; then
        MISSING+=("$var")
    fi
done

if [ ${#MISSING[@]} -ne 0 ]; then
    echo "❌ 错误：缺少必需的环境变量："
    printf '  - %s\n' "${MISSING[@]}"
    exit 1
fi

echo "✅ 验证通过"
```

---

### 第 6 步：集中治理

**时间：** 持续  
**负责：** 平台团队

**治理策略：**

```yaml
# Gateway 治理配置
processors:
  # 1. 数据脱敏
  redaction:
    allow_all_keys: false
    blocked_values:
      - "password=*"
      - "token=*"
      - "api_key=*"
    summary: "redacted"
  
  # 2. 成本控制 - 采样
  probabilistic_sampler:
    hash_seed: 22
    sampling_percentage: 10.0
  
  # 3. 数据转换
  transform:
    metric_statements:
      - context: datapoint
        statements:
          # 移除高基数属性
          - delete_key(attributes, "user.id")
          - delete_key(attributes, "request.id")
  
  # 4. 路由控制
  routing:
    from_attribute: "deployment.environment"
    table:
      - value: "production"
        exporters: ["otlp/prod"]
      - value: "staging"
        exporters: ["otlp/staging"]
      - value: "dev"
        exporters: ["otlp/dev"]
```

**治理监控：**

创建 Dashboard 跟踪：
- 各环境的数据量
- 各服务的遥测成本
- 数据质量指标（缺失属性率）
- 采样率效果

---

## 架构模式

### 完整架构图

```
┌─────────────────────────────────────────────────────────────┐
│                     非 K8s 环境架构                          │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌────────────────────────────────────────────────────┐    │
│  │            OpAMP 管理平面 (可选)                   │    │
│  │  ┌──────────────┐  ┌──────────────┐              │    │
│  │  │ 配置管理     │  │ 版本控制     │              │    │
│  │  └──────────────┘  └──────────────┘              │    │
│  └────────────┬───────────────────┬───────────────────┘    │
│               │                   │                         │
│               │ 远程配置           │ 远程配置                │
│               ▼                   ▼                         │
│  ┌──────────────────┐   ┌──────────────────┐             │
│  │   主机 1         │   │   主机 2         │             │
│  │                  │   │                  │             │
│  │  ┌───────────┐   │   │  ┌───────────┐   │             │
│  │  │ App A     │   │   │  │ App C     │   │             │
│  │  │ (SDK)     │   │   │  │ (SDK)     │   │             │
│  │  └─────┬─────┘   │   │  └─────┬─────┘   │             │
│  │        │         │   │        │         │             │
│  │        │ OTLP    │   │        │ OTLP    │             │
│  │        ▼         │   │        ▼         │             │
│  │  ┌───────────┐   │   │  ┌───────────┐   │             │
│  │  │ Collector │   │   │  │ Collector │   │             │
│  │  │  (Agent)  │   │   │  │  (Agent)  │   │             │
│  │  └─────┬─────┘   │   │  └─────┬─────┘   │             │
│  └────────┼─────────┘   └────────┼─────────┘             │
│           │                      │                         │
│           │ OTLP                 │ OTLP                    │
│           └──────────┬───────────┘                         │
│                      │                                     │
│                      ▼                                     │
│           ┌────────────────────┐                          │
│           │   Load Balancer    │                          │
│           └──────────┬─────────┘                          │
│                      │                                     │
│         ┌────────────┼────────────┐                       │
│         │            │            │                       │
│         ▼            ▼            ▼                       │
│    ┌─────────┐ ┌─────────┐ ┌─────────┐                  │
│    │Gateway 1│ │Gateway 2│ │Gateway 3│                  │
│    │         │ │         │ │         │                  │
│    │ - 采样  │ │ - 采样  │ │ - 采样  │                  │
│    │ - 过滤  │ │ - 过滤  │ │ - 过滤  │                  │
│    │ - 转换  │ │ - 转换  │ │ - 转换  │                  │
│    │ - 路由  │ │ - 路由  │ │ - 路由  │                  │
│    └────┬────┘ └────┬────┘ └────┬────┘                  │
│         │           │           │                        │
│         └───────────┼───────────┘                        │
│                     │                                     │
│                     ▼                                     │
│           ┌──────────────────┐                           │
│           │ Observability    │                           │
│           │    Backend       │                           │
│           └──────────────────┘                           │
└─────────────────────────────────────────────────────────────┘
```

### 数据流

```
1. 应用插桩
   │
   ├─ SDK 自动检测资源属性
   │  (service.name, host.name, etc.)
   │
   ├─ 应用添加业务属性
   │  (user.tier, transaction.type, etc.)
   │
   └─ 生成遥测数据
      (traces, metrics, logs)
      │
      ▼
2. 本地 Collector (Agent)
   │
   ├─ 基础处理
   │  - 批处理
   │  - 初步采样
   │  - 添加主机级属性
   │
   └─ 导出到 Gateway
      │
      ▼
3. Gateway Collector
   │
   ├─ 集中治理
   │  - 数据验证
   │  - 数据脱敏
   │  - 高级采样
   │  - 转换和路由
   │
   └─ 导出到后端
      │
      ▼
4. Observability Backend
   │
   └─ 存储、查询、告警
```

---

## 配置示例

### 主机 Agent 配置

```yaml
# /etc/otelcol/config.yaml
# 主机级 Collector Agent 配置

receivers:
  # OTLP 接收器 - 接收应用数据
  otlp:
    protocols:
      grpc:
        endpoint: localhost:4317
      http:
        endpoint: localhost:4318
  
  # 主机指标接收器
  hostmetrics:
    collection_interval: 30s
    scrapers:
      cpu:
      memory:
      disk:
      filesystem:
      network:
      load:

processors:
  # 内存限制器
  memory_limiter:
    check_interval: 1s
    limit_mib: 256
    spike_limit_mib: 64
  
  # 资源检测器
  resourcedetection:
    detectors: [env, system]
    timeout: 5s
    override: false
  
  # 批处理器
  batch:
    timeout: 10s
    send_batch_size: 512

exporters:
  # 导出到 Gateway
  otlp:
    endpoint: gateway.company.internal:4317
    tls:
      insecure: false
      ca_file: /etc/otelcol/certs/ca.crt
      cert_file: /etc/otelcol/certs/client.crt
      key_file: /etc/otelcol/certs/client.key
    
    retry_on_failure:
      enabled: true
      initial_interval: 5s
      max_interval: 30s
      max_elapsed_time: 300s
    
    sending_queue:
      enabled: true
      num_consumers: 4
      queue_size: 1000

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, resourcedetection, batch]
      exporters: [otlp]
    
    metrics:
      receivers: [otlp, hostmetrics]
      processors: [memory_limiter, resourcedetection, batch]
      exporters: [otlp]
    
    logs:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [otlp]
```

---

## 下一步

1. **评估当前状态**
   - 盘点现有插桩方式
   - 识别配置管理工具
   - 评估团队技能

2. **制定实施计划**
   - 选择 OpAMP 或配置管理工具
   - 规划试点环境
   - 分配资源和时间

3. **查看相关案例**
   - [Skyscanner 案例](../reference-implementations/skyscanner.md) - 多集群管理
   - [Adobe 案例](../reference-implementations/adobe.md) - 平台化方案

4. **深入学习**
   - [Collector 部署模式](../../collector/deploy.md)
   - [Collector 扩缩容](../../collector/scaling.md)
   - [语义约定](../../concepts/semantic-conventions.md)
