# Envoy Proxy 文档学习指南

本指南基于 Envoy 官方文档 v1.40 整理而成，旨在帮助读者系统地学习和理解 Envoy 代理的核心概念、配置方法及运维实践。无论是初次接触 Envoy 的新手，还是希望深入了解其内部机制的工程师，都可以按照本指南提供的学习路径逐步掌握 Envoy 的各个方面。

## 目录

### 01 Introduction（入门介绍）

- [01_what_is_envoy.md](01_introduction/01_what_is_envoy.md) - Envoy 简介：设计目标、核心特性与应用场景
- [02_arch_overview.md](01_introduction/02_arch_overview.md) - 高层架构概览：主要组件与数据流
- [03_arch_listeners.md](01_introduction/03_arch_listeners.md) - Listener 子系统架构：网络监听与连接处理
- [04_arch_http.md](01_introduction/04_arch_http.md) - HTTP 子系统架构：HTTP/1.1、HTTP/2、HTTP/3 处理
- [05_arch_upstream.md](01_introduction/05_arch_upstream.md) - Upstream 集群架构：服务发现、负载均衡与健康检查
- [06_arch_observability.md](01_introduction/06_arch_observability.md) - 可观测性架构：统计、日志与分布式追踪
- [07_arch_security.md](01_introduction/07_arch_security.md) - 安全架构：TLS、认证与授权
- [08_arch_other.md](01_introduction/08_arch_other.md) - 其他特性与协议：gRPC、WebSocket、TCP 代理等
- [09_life_of_a_request.md](01_introduction/09_life_of_a_request.md) - 请求生命周期：从接收到响应的完整流程
- [10_deployment_types.md](01_introduction/10_deployment_types.md) - 部署模式：边缘代理、服务网格、API 网关等

### 02 Getting Started（快速上手）

- [01_install.md](02_getting_started/01_install.md) - 安装指南：各平台安装方法与依赖
- [02_quick_start_run.md](02_getting_started/02_quick_start_run.md) - 运行 Envoy：启动参数与基础配置
- [03_quick_start_static_config.md](02_getting_started/03_quick_start_static_config.md) - 静态配置：YAML 配置文件结构与示例
- [04_quick_start_dynamic_config.md](02_getting_started/04_quick_start_dynamic_config.md) - 动态配置：xDS API 与控制平面集成
- [05_quick_start_admin_securing.md](02_getting_started/05_quick_start_admin_securing.md) - 管理接口与 TLS 配置：安全最佳实践
- [06_docker_and_building.md](02_getting_started/06_docker_and_building.md) - Docker 使用与源码构建：容器化部署与自定义编译

### 03 Configuration Reference（配置参考）

- [01_overview.md](03_configuration/01_overview.md) - 配置结构总览：Bootstrap 文件格式与整体架构
- [02_xds_api.md](03_configuration/02_xds_api.md) - xDS API：LDS、RDS、CDS、EDS、ADS、SDS 协议详解
- [03_listeners.md](03_configuration/03_listeners.md) - Listener 配置：地址绑定、过滤器链与连接选项
- [04_listener_filters.md](03_configuration/04_listener_filters.md) - Listener 过滤器链：TLS Inspector、HTTP Inspector、原始缓冲等
- [05_network_filters.md](03_configuration/05_network_filters.md) - 网络（L4）过滤器：TCP 代理、Redis、MongoDB 等协议过滤器
- [06_http_conn_manager.md](03_configuration/06_http_conn_manager.md) - HTTP 连接管理器：路由、头部处理、编解码配置
- [07_http_filters.md](03_configuration/07_http_filters.md) - HTTP（L7）过滤器：路由、限流、认证、故障注入等
- [08_upstream_clusters.md](03_configuration/08_upstream_clusters.md) - Cluster 管理器：服务发现类型、负载均衡策略与健康检查
- [09_observability.md](03_configuration/09_observability.md) - 可观测性配置：Stats Sinks、访问日志、Tracing 集成
- [10_security.md](03_configuration/10_security.md) - SDS 与证书管理：动态证书下发与轮转
- [11_operations.md](03_configuration/11_operations.md) - 运行时与过载管理器：特性标志与资源保护
- [12_other_features.md](03_configuration/12_other_features.md) - 其他特性：全局限流、Wasm 扩展、内部 Listener
- [13_advanced.md](03_configuration/13_advanced.md) - 高级配置：动态元数据、Substitution Formatter 与自定义扩展
- [14_best_practices.md](03_configuration/14_best_practices.md) - 最佳实践：边缘代理与二级代理的配置建议

### 04 Operations & Administration（运维管理）

- [01_cli.md](04_operations_admin/01_cli.md) - 命令行选项：启动参数、日志级别与热重启
- [02_admin_interface.md](04_operations_admin/02_admin_interface.md) - Admin REST API：端点说明、配置转储与实时诊断
- [03_stats_overview.md](04_operations_admin/03_stats_overview.md) - 统计系统：计数器、仪表、直方图与 Tag 体系
- [04_runtime.md](04_operations_admin/04_runtime.md) - 运行时标志：动态特性开关与文件系统 / RTDS 后端
- [05_performance.md](04_operations_admin/05_performance.md) - 性能调优：线程模型、连接池、Watchdog 与资源限制
- [06_certificates.md](04_operations_admin/06_certificates.md) - 证书生命周期：轮转、OCSP Stapling 与故障排查
- [07_traffic_tapping.md](04_operations_admin/07_traffic_tapping.md) - 流量捕获：Tap Filter 与 gRPC 流量录制
- [08_tools.md](04_operations_admin/08_tools.md) - 运维工具：envoy-tools、配置验证、流量回放

### 05 FAQ（常见问题）

- [01_build.md](05_faq/01_build.md) - 构建问题：编译依赖、Bazel 配置与常见错误
- [02_api_versioning.md](05_faq/02_api_versioning.md) - API 版本：v2 到 v3 迁移、废弃字段处理
- [03_debugging.md](05_faq/03_debugging.md) - 调试常见问题：连接失败、503 排查、日志分析
- [04_performance.md](05_faq/04_performance.md) - 性能问题：高延迟定位、连接数瓶颈与内存优化
- [05_configuration.md](05_faq/05_configuration.md) - 配置问题：静态与动态配置混用、字段优先级
- [06_load_balancing.md](05_faq/06_load_balancing.md) - 负载均衡问题：策略选择、健康检查调优与故障转移

---

## 学习路径建议

根据不同的学习目标，建议按以下路径推进：

### 入门路径（1-2 周）

适合初次接触 Envoy 或服务网格的工程师，目标是建立整体认知并能独立运行一个基础代理实例。

1. `01_introduction/01_what_is_envoy.md` — 理解 Envoy 的定位与设计哲学
2. `01_introduction/02_arch_overview.md` — 建立高层架构全局观
3. `02_getting_started/01_install.md` — 完成本地安装
4. `02_getting_started/02_quick_start_run.md` — 启动第一个 Envoy 实例
5. `02_getting_started/03_quick_start_static_config.md` — 编写静态配置文件
6. `01_introduction/09_life_of_a_request.md` — 结合实例理解请求全流程

### 进阶路径（2-4 周）

适合需要在生产环境中配置和使用 Envoy 的开发者或 SRE，目标是掌握核心配置项与动态管理。

1. `01_introduction/03_arch_listeners.md` 至 `08_arch_other.md` — 深入各子系统架构
2. `02_getting_started/04_quick_start_dynamic_config.md` — 理解 xDS 动态配置
3. `03_configuration/01_overview.md` — 掌握完整配置结构
4. `03_configuration/02_xds_api.md` — 学习 xDS 协议族
5. `03_configuration/06_http_conn_manager.md` + `07_http_filters.md` — HTTP 流量管理核心
6. `03_configuration/08_upstream_clusters.md` — 集群与负载均衡深入
7. `04_operations_admin/02_admin_interface.md` + `03_stats_overview.md` — 运维与可观测性

### 深入路径（持续学习）

适合平台工程师、Envoy 二次开发者或需要精细调优的场景，目标是掌握高级特性与运维全貌。

1. `03_configuration/10_security.md` — SDS 与 mTLS 管理
2. `03_configuration/12_other_features.md` + `13_advanced.md` — Wasm 扩展与高级配置
3. `03_configuration/14_best_practices.md` — 生产最佳实践
4. `04_operations_admin/05_performance.md` — 性能调优
5. `04_operations_admin/07_traffic_tapping.md` — 流量诊断
6. `05_faq/` — 遇到问题时查阅对应 FAQ

### 专项路径

- **安全加固**：`01_introduction/07_arch_security.md` → `03_configuration/10_security.md` → `04_operations_admin/06_certificates.md` → `02_getting_started/05_quick_start_admin_securing.md`
- **可观测性建设**：`01_introduction/06_arch_observability.md` → `03_configuration/09_observability.md` → `04_operations_admin/03_stats_overview.md` → `04_operations_admin/04_runtime.md`
- **负载均衡调优**：`01_introduction/05_arch_upstream.md` → `03_configuration/08_upstream_clusters.md` → `05_faq/06_load_balancing.md` → `04_operations_admin/05_performance.md`
- **部署方案设计**：`01_introduction/10_deployment_types.md` → `03_configuration/14_best_practices.md` → `02_getting_started/06_docker_and_building.md`

---

> 文档版本：基于 Envoy v1.40 官方文档整理。如发现内容与最新版本有出入，请以 [Envoy 官方文档](https://www.envoyproxy.io/docs/envoy/latest/) 为准。
