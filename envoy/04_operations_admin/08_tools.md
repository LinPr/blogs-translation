# Operations Tools

Envoy 提供了一套配套的命令行工具，用于辅助配置生成、路由表验证和 schema 合规检查。这些工具可在开发、测试和 CI/CD 流水线中使用，帮助运维人员在将配置推送到生产环境之前发现问题，从而降低错误配置带来的风险。本文详细介绍三个核心工具：**配置生成器（Config Generator）**、**路由表检查工具（Route Table Check Tool）** 和 **Schema 验证检查工具（Schema Validator Check Tool）**。

---

## Config Generator（配置生成器）

### 工具简介

Config Generator 是一个基于 Jinja 模板引擎的配置生成脚本，位于 Envoy 源码仓库的 `configs/configgen.py`。其设计目标是将复杂的 Envoy 配置拆分为可复用的模板和变量，从而降低配置维护成本，避免重复代码，并使不同部署场景的配置保持一致性。

### 工作原理

Config Generator 利用 Jinja 模板引擎将模板文件与变量定义相结合，最终输出完整可用的 Envoy 配置文件。变量定义和展开逻辑均在 `configgen.py` 脚本中注释说明。Jinja 模板的引入使得运维团队可以维护少量模板，通过参数化来支持多种部署拓扑，而不必为每个环境单独维护一份完整配置。

### 模板文件

Config Generator 内置了三种典型部署场景的模板：

| 模板文件 | 适用场景 |
|---|---|
| `configs/envoy_service_to_service.template.yaml` | 服务间（Service to Service）代理 |
| `configs/envoy_front_proxy.template.yaml` | 前端代理（Front Proxy） |
| `configs/envoy_double_proxy.template.yaml` | 双代理（Double Proxy） |

### 使用方法

在 Envoy 源码仓库根目录执行以下命令，即可生成三种场景的示例配置：

```bash
mkdir -p generated/configs
bazel build //configs:example_configs
tar xvf $PWD/bazel-out/k8-fastbuild/bin/configs/example_configs.tar -C generated/configs
```

生成的配置文件将使用 `configgen.py` 中定义的变量完全展开，可直接参考或作为实际部署的基础。

### 配置假设与前提条件

示例配置基于以下环境假设，使用前需根据实际情况修改：

- **Endpoint Discovery Service (EDS)**：运行于 `discovery.yourcompany.net`
- **DNS**：已为 `yourcompany.net` 域名正确配置
- **Tracing**：默认配置为 Jaeger（可切换为 Zipkin、Datadog，或完全禁用）
- **Rate Limiting**：已配置全局限流服务（可按需移除）
- **Route Discovery Service (RDS)**：服务间通信场景配置于 `rds.yourcompany.net`
- **Cluster Discovery Service (CDS)**：服务间通信场景配置于 `cds.yourcompany.net`

### 设计价值

通过模板化管理配置，团队可以将"配置即代码"的理念落地：模板存入版本控制系统，变量值可按环境差异化注入。这一机制在大规模服务网格中尤为重要，可以显著减少配置漂移（configuration drift）问题。

---

## Route Table Check Tool（路由表检查工具）

### 工具简介

Route Table Check Tool（`router_check_tool`）用于验证路由配置中的路由参数是否符合预期，支持检验路径重定向（path redirect）、路径重写（path rewrite）和 host 重写（host rewrite）等行为。该工具在 CI/CD 流水线中可作为路由配置变更的守门人，防止错误路由规则流入生产。

### 命令行语法

```
router_check_tool [-t <string>] [-c <string>] [-d] [-p] [--] [--version] [-h] <unlabelledConfigStrings>
```

**主要参数说明：**

| 参数 | 说明 |
|---|---|
| `-t` / `--test-path` | 指定工具配置 JSON 文件路径（包含 URL 列表和期望的路由参数） |
| `-c` / `--config-path` | 指定路由配置文件路径（支持 YAML 或 JSON，扩展名须与格式匹配） |
| `-o` / `--output-path` | 将二进制 proto 格式的验证结果写入指定文件 |
| `-d` / `--details` | 开启详细输出模式，打印每个测试用例的执行结果 |
| `--only-show-failures` | 仅显示失败的测试用例，隐藏通过的用例 |
| `-f` / `--fail-under` | 当路由覆盖率低于指定百分比时，以失败退出 |
| `--covall` | 综合覆盖模式，遍历所有可能的断言，并报告缺少测试的路由 |
| `--detailed-coverage` | 在非综合覆盖模式下，列出未被测试覆盖的路由 |
| `--disable-deprecation-check` | 跳过对 `RouteConfiguration` proto 中已废弃字段的检查 |

### Schema 说明

- **测试配置 schema**：proto3 格式，定义在 router check tool 的配置参考文档中
- **路由配置 schema**：遵循 `envoy.config.route.v3` route proto 规范

### 示例运行

```bash
bazel-bin/test/tools/router_check/router_check_tool \
  -c router_config.(yaml|json) \
  -t tool_config.json \
  --details
```

### 输出格式

工具按测试用例顺序输出结果。若启用 `--details`，失败的用例会额外打印三个字段：**期望值（expected value）**、**实际值（actual value）** 和 **比较参数（compared parameter）**。

```
Test_1
Test_2
default other virtual_host_name
Test_3
Test_4
Test_5
locations ats cluster_name
Test_6
```

上例中，`Test_2` 和 `Test_5` 失败：
- `Test_2` 失败原因：`virtual_host_name` 期望为 `default`，实际为 `other`
- `Test_5` 失败原因：`cluster_name` 期望为 `locations`，实际为 `ats`

若任意测试用例不匹配，进程以 `EXIT_FAILURE` 退出；若指定了 `--output-path`，则将 `ValidationResult` proto 写入磁盘（启用 `--only-show-failures` 时只写入失败用例）。

### 构建与测试

```bash
# 构建工具
bazel build //test/tools/router_check:router_check_tool

# 运行集成测试
bazel test //test/tools/router_check/...
```

测试配置文件位于 `test/tools/router_check/test/config/` 目录下，可作为编写自定义测试用例的参考。

### 最佳实践

- **覆盖率阈值**：在 CI 中配合 `--fail-under` 设置路由覆盖率门槛（如 `--fail-under 80`），确保新增路由都有对应测试用例。
- **综合覆盖模式**：使用 `--covall` 可发现配置中存在但没有测试覆盖的路由，有助于识别"死路由"或遗漏的测试。
- **只看失败**：在大型路由表场景下，配合 `--only-show-failures` 可减少输出噪音，快速定位问题。
- **废弃字段检查**：默认开启废弃字段检查，升级 Envoy 版本前建议保留此检查，以便提前发现需要迁移的配置字段。

---

## Schema Validator Check Tool（Schema 验证检查工具）

### 工具简介

Schema Validator Check Tool（`schema_validator_tool`）用于验证 JSON 或 YAML 格式的配置文件是否符合指定 Envoy schema 类型的规范。与路由表检查工具关注路由行为的正确性不同，Schema Validator 关注的是配置文件的**结构合法性**，即字段名、字段类型、必填字段等是否符合 proto 定义。

### 支持的 Schema 类型

| Schema 类型 | 验证对象 |
|---|---|
| `route` | 路由配置（Route Configuration proto） |
| `discovery_response` | 服务发现响应（Discovery Response proto） |
| `bootstrap` | 引导配置（Bootstrap Configuration proto） |

### 命令行语法

```bash
bazel-bin/test/tools/schema_validator/schema_validator_tool \
  --schema-type SCHEMA_TYPE \
  --config-path PATH
```

**构建命令：**

```bash
bazel build //test/tools/schema_validator:schema_validator_tool
```

### 参数说明

| 参数 | 是否必填 | 说明 |
|---|---|---|
| `--schema-type` | 必填 | 指定 schema 类型，可选值：`route`、`discovery_response`、`bootstrap` |
| `--config-path` | 必填 | 指定待验证的配置文件路径（支持 JSON 或 YAML） |
| `--fail-on-deprecated` | 可选 | 若配置中包含已废弃的字段，则以失败退出 |
| `--fail-on-wip` | 可选 | 若配置中包含 work-in-progress（实验性）字段，则以失败退出 |

### 输出行为

- **验证通过**：退出码为 `EXIT_SUCCESS`，无额外输出
- **验证失败**：打印描述违规内容的错误信息，退出码为 `EXIT_FAILURE`

### 重要说明

> **注意**：如果需要验证**完整的 Envoy 配置文件**（即包含所有顶层字段的 bootstrap 配置），应使用 **config load check tool**（配置加载检查工具），而非 Schema Validator。Schema Validator 更适合用于验证独立的子配置组件（如单独的路由配置片段或 discovery response）。

Schema Validator Check Tool 作为 Envoy tools 镜像的一部分发布，也可通过 Bazel 在本地构建。

### 与其他工具的对比

| 工具 | 关注点 |
|---|---|
| Schema Validator Check Tool | 配置结构合法性（字段类型、必填字段） |
| Route Table Check Tool | 路由行为正确性（路由匹配、重写、重定向） |
| Config Load Check Tool | 完整配置文件的可加载性 |

### 最佳实践

- **CI 集成**：在配置变更的 CI 流水线中加入 schema 验证步骤，作为最基础的"语法检查"，在部署前发现明显的结构错误。
- **废弃字段治理**：在计划 Envoy 版本升级时，使用 `--fail-on-deprecated` 扫描现有配置，生成需要迁移的字段清单。
- **实验性字段管控**：生产环境建议开启 `--fail-on-wip`，防止意外使用不稳定的 API 字段，避免未来版本升级时出现兼容性问题。
- **多阶段验证**：建议将 Schema Validator（结构验证）与 Route Table Check Tool（行为验证）组合使用，形成覆盖"结构 + 行为"的完整验证链。

---

## 工具对比总览

| 特性 | Config Generator | Route Table Check Tool | Schema Validator Check Tool |
|---|---|---|---|
| 主要用途 | 从模板生成配置 | 验证路由行为 | 验证配置结构 |
| 输入格式 | Jinja 模板 + 变量 | 路由配置 + 测试用例 JSON | JSON / YAML 配置文件 |
| 构建目标 | `//configs:example_configs` | `//test/tools/router_check:router_check_tool` | `//test/tools/schema_validator:schema_validator_tool` |
| 适用阶段 | 初始配置生成 | 开发 / CI 路由测试 | CI 配置合规检查 |
| 退出码 | N/A | `EXIT_FAILURE` on mismatch | `EXIT_FAILURE` on violation |

---

## 相关主题

- [Envoy Bootstrap Configuration](https://www.envoyproxy.io/docs/envoy/latest/operations/configuration_overview) — 完整 Envoy 引导配置结构说明
- [Route Configuration (envoy.config.route.v3)](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/route/v3/route.proto) — 路由配置 proto 参考
- [Config Load Check Tool](https://www.envoyproxy.io/docs/envoy/latest/operations/tools/config_load_check_tool) — 完整配置文件加载验证工具
- [Admin Interface](https://www.envoyproxy.io/docs/envoy/latest/operations/admin) — Envoy 管理接口，可通过 `/config_dump` 查看当前生效配置
- [xDS API Overview](https://www.envoyproxy.io/docs/envoy/latest/api-docs/xds_protocol) — EDS、CDS、RDS 等服务发现协议说明（与 Config Generator 的环境假设密切相关）
- [Deployment Types](https://www.envoyproxy.io/docs/envoy/latest/intro/deployment_types/deployment_types) — 服务间代理、前端代理、双代理等部署拓扑介绍（对应 Config Generator 的三种模板）
