# Runtime Configuration

Envoy 的运行时配置系统（Runtime Configuration）提供了一种无需重启 Envoy 进程即可修改服务器行为的机制。该系统通过"虚拟文件系统树"来管理可重新加载的配置元素，这些元素可以通过本地文件系统、静态 bootstrap 配置、RTDS（Runtime Discovery Service）以及管理控制台覆盖层来实现。运行时配置也被称为"功能开关"（feature flags），是生产环境中管理新功能发布和快速响应问题的关键工具。

## 核心概念

运行时配置系统的主要用途有两个：

1. **运行时调整服务器设置** - 允许在不重启的情况下动态修改各种服务器配置参数
2. **安全保护机制** - 作为安全网，用于禁用新行为或未被配置保护的危险更改

当代码变更引入潜在风险时，Envoy 会添加临时的运行时保护（runtime guard），使运维人员能够在不回滚版本或重新部署的情况下禁用新行为或代码路径。这些保护开关的名称会出现在发行说明中，并附带解释变更背景的上下文信息。

## 分层架构

运行时系统采用**分层架构**，后面的层会覆盖前面层的配置。这种设计提供了灵活的配置优先级管理机制。

配置示例：

```yaml
layers:
- name: static_layer_0
  static_layer:
    health_check:
      min_interval: 5
- name: disk_layer_0
  disk_layer: { symlink_root: /srv/runtime/current, subdirectory: envoy }
- name: disk_layer_1
  disk_layer: { symlink_root: /srv/runtime/current, subdirectory: envoy_override, append_service_cluster: true }
- name: admin_layer_0
  admin_layer: {}
```

已弃用的固定分层顺序为：静态 bootstrap → 本地磁盘 → 覆盖子目录 → 管理控制台。

## 配置来源

### Static Bootstrap（静态引导配置）

通过 bootstrap 配置中的 protobuf JSON 格式指定。这是最基础的配置层，在 Envoy 启动时加载。

### Local Disk（本地磁盘）

基于 `symlink_root + subdirectory` 的路径结构。特定集群的覆盖配置可以使用 `append_service_cluster` 选项，或使用已弃用的 `override_subdirectory` 配合 `--service-cluster` CLI 标志。

### RTDS（Runtime Discovery Service）

通过 xDS 协议动态交付的配置层，订阅 Runtime 消息资源。这是实现动态配置的推荐方式之一。

### Admin Console（管理控制台）

- **查看**：通过 `/runtime` 端点查看当前运行时配置
- **修改**：通过 `/runtime_modify` 端点修改配置（需要适当的安全控制）
- 如果运行时未配置，空提供程序会使用代码默认值
- 如果管理层不在分层配置中，管理修改会返回 503 错误

**⚠️ 警告**：通过管理控制台的修改会**立即生效**。

## 文件系统布局

运行时配置的文件系统布局遵循以下规则：

- 运行时键中的每个 `.` 表示目录层次结构
- 路径的终端部分是包含值的文件
- 示例：`health_check.min_interval` 映射到 `/srv/runtime/current/envoy/health_check/min_interval`
- 读取数值时，**空格和换行符会被忽略**
- `numerator` 和 `denominator` 是保留关键字

## 原子更新机制

运行时配置支持原子更新，通过符号链接交换实现：

```bash
ln -s /srv/runtime/v2 new && mv -Tf new current
```

这种方式确保配置更新的原子性，避免部分更新导致的不一致状态。

快照会在以下情况下重新生成：

- 检测到符号链接根目录下有文件移动
- 符号链接根目录发生变化
- 添加或修改管理覆盖配置

**重要**：包含错误的层会被忽略并从有效层中排除。

## Protobuf/JSON 表示

运行时配置使用 `google.protobuf.Struct` 结构：

- 点号映射到树状边缘
- 标量值使用相应的 JSON 类型
- FractionalPercent 使用规范的 JSON 编码

```yaml
health_check:
  min_interval: 5
```

**注意**：从 double 类型解析的整数值会向下取整。

## 注释支持

以 `#` 开头的行被视为注释，可用于添加上下文说明或占位符。

## 运行时保护（Runtime Guards）

运行时保护是 Envoy 风险管理的重要机制。当引入可能影响稳定性的代码变更时，Envoy 团队会添加运行时保护开关，使运维团队能够快速禁用新行为而无需回滚版本。

**设计理念**：运行时保护作为安全网，让团队能够"快速禁用新行为，而无需恢复到旧版本的 Envoy 或使用新的静态运行时标志重新部署"。

**文档规范**：

- 计划永久保留的运行时保护会在相关配置指南章节中记录
- 与特定变更相关的临时保护会在发行说明中列出
- 更详细的信息可在运行时配置参考和上游贡献指南中找到

## 废弃功能管理

Envoy 采用三阶段过程管理废弃功能：默认警告 → 默认失败 → 移除。

**覆盖默认失败行为**：将 `envoy.deprecated_features:full_fieldname` 设置为 `true`，或使用 `envoy.features.enable_all_deprecated_feature: true`（强烈不建议）。

启用 `envoy.features.fail_on_any_deprecated_feature` 可以提前捕获废弃功能的使用。

**⚠️ 重要**：1.14.1 之前的版本需要显式的 "true"/"false" 字符串，而不是整数。

## 统计指标（runtime.* 命名空间）

运行时系统提供以下统计指标：

- `admin_overrides_active`：Gauge 类型（活跃时为 1，否则为 0）
- `deprecated_feature_use`：已废弃功能使用次数的计数器
- `load_error` / `load_success`：加载尝试的结果
- `num_keys`：当前加载的键数量
- `num_layers`：无错误的活跃层数量
- `override_dir_exists` / `override_dir_not_exists`：覆盖目录的使用情况

## 操作建议

**强烈建议**在生产环境中设置动态运行时配置（文件系统或 RTDS），作为预防措施。这使团队能够在不重启 Envoy 或修改静态配置的情况下快速响应问题。

运行时配置的可用设置取决于服务器的具体配置方式，因此在设计系统时应充分考虑需要动态调整的参数，并提前规划好运行时配置的层次结构。

## 相关主题

- **Architecture Overview** - 运行时系统的架构设计概览
- **Runtime Discovery Service (RTDS)** - 基于 xDS 的动态运行时配置服务
- **Bootstrap Configuration** - Envoy 启动配置中的运行时相关选项
- **Admin Interface** - 管理接口的运行时端点使用方法
- **Health Checking** - 运行时配置在健康检查中的应用
- **Deprecated Features** - 废弃功能的管理和迁移策略
- **Statistics** - Envoy 统计系统与运行时指标集成