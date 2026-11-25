# OpenTelemetry 接受 Elastic 捐赠的 PHP Distro 项目

> 原文标题：OpenTelemetry Accepted Elastic's PHP Distro Donation
> 原文链接：<https://opentelemetry.io/blog/2026/otel-php-distro-donation-update/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 社区接受了 Elastic 捐赠的 OpenTelemetry PHP Distro 项目
- 该项目解决了 PHP 采用 OpenTelemetry 的关键障碍：在无法安装或编译原生扩展的受限环境中部署可观测性
- 团队可按服务选择安装路径：Distro 路径（包管理、运维驱动）或 Composer 路径（手动控制、应用级打包）

## 导读

OpenTelemetry 社区接受了 OpenTelemetry PHP Distro 项目的捐赠。本文概述该捐赠带来的价值、 它与既有 PHP 插桩路径的关系，以及贡献者接下来可以参与的方向。（全文分 6 个小节展开。）

---

OpenTelemetry 社区接受了 OpenTelemetry PHP Distro 项目的捐赠。本文概述该捐赠带来的价值、
它与既有 PHP 插桩路径的关系，以及贡献者接下来可以参与的方向。

## 为什么这次捐赠很重要

OpenTelemetry 提供了通用的可观测性标准，但在安装或编译原生扩展受限的环境中，OpenTelemetry
PHP 的采纳仍可能困难。常见阻碍包括：

- 受限或加固的系统中，部署期间无法构建原生扩展。
- 运行时镜像不常重新构建。
- 依赖 OS 包管理器的运维工作流。

PHP Distro 通过聚焦于运维优先的安装模型来应对这些约束。

> 💡 **译注**：这里的硬约束是 PHP 的自动插桩依赖 C 写的原生扩展（.so），而扩展必须针对具体的 PHP 版本和 ABI 编译：一旦镜像在部署期不允许编译、或运行时镜像长期不重建，纯 Composer 方案就走不通。Distro 把这些原生构件预先编译好、按 deb/rpm/apk 分发，等于把可观测性变成运维能像装系统包一样交付的东西，而不是要求每个应用团队改 Dockerfile。

## PHP Distro 提供什么

该项目将原生组件与 PHP 运行时组件整合为面向生产环境的单一部署模型。当前能力包括：

- 预构建的原生扩展和 loader 产物。
- 用于自动插桩的运行时/bootstrap 逻辑。
- 对 `deb`、`rpm` 和 `apk` 的打包支持。
- 无需 `ext-protobuf` 的 OTLP protobuf 序列化。
- 推断 span 和 URL 分组功能，提升可见性。
- OpAMP 集成支持。

对于运行 PHP `8.1` 到 `8.4` 的团队，与自定义构建流水线相比，这可以降低采纳开销。

## 与既有 PHP 插桩的关系

该 distro 构建在同一套 OpenTelemetry PHP API 和 SDK 之上，因此不会 fork 或替换核心组件。团队
可以按服务选择任一安装路径：

- Distro 路径：包管理的、运维优先的部署，代码改动最小。
- Composer 路径：在偏好应用级打包时提供手动控制与可移植性。

如何选择取决于你的部署模型、安全约束，以及谁拥有运行时打包。

## 实践部署检查清单

在大规模生产部署前，请验证以下事项：

- 跨 PHP 版本和 SAPI（`php-fpm`、`mod_php`、CLI）的运行时兼容性。
- 你的 Linux 发行版中的包格式与架构支持。
- 遥测质量（span 完整性、命名、exporter 行为）。
- 运维安全（重启与回滚流程、版本锁定）。

在具有代表性的服务上做一份轻量验证矩阵，有助于避免后续返工。

## 当前状态与后续议题

该项目已达成一个重要里程碑，正朝首个 beta 版本推进。活跃的后续议题包括：

- 类与命名空间遮蔽，以减少依赖冲突。
- 声明式配置支持。
- PHP `8.5` 兼容性。
- 与 OpenTelemetry 策略工作对齐的集中式配置能力。
- 上游 OpenTelemetry distro 工作与基于其构建的厂商发行版之间持续对齐。

## 如何贡献

如果你想参与：

- 在真实环境中测试 distro 并分享兼容性发现。
- 在
  [`opentelemetry-php-distro` 仓库](https://github.com/open-telemetry/opentelemetry-php-distro)
  中报告安装与运行时问题。
- 提出关于部署、迁移和故障排查的文档改进建议。
- 加入 OpenTelemetry PHP 及相关 SIG 讨论，对齐路线图与用户指引。

你还可以在
[open-telemetry/community issue #2846](https://github.com/open-telemetry/community/issues/2846)
中查看捐赠背景与讨论。

---

## 总结

**关键结论**

- OpenTelemetry 社区接受了 Elastic 捐赠的 OpenTelemetry PHP Distro 项目
- 该项目解决了 PHP 采用 OpenTelemetry 的关键障碍：在无法安装或编译原生扩展的受限环境中部署可观测性
- 团队可按服务选择安装路径：Distro 路径（包管理、运维驱动）或 Composer 路径（手动控制、应用级打包）

**行文脉络**

- 为什么这次捐赠很重要
- PHP Distro 提供什么
- 与既有 PHP 插桩的关系
- 实践部署检查清单
- 当前状态与后续议题
- 如何贡献

*（本段由正文结构与核心要点自动整理。）*
