# 可靠、可预测、可扩展的性能测试：Grafana k6 1.0 正式发布

> 原文标题：Reliable, predictable, and scalable performance testing: Grafana k6 1.0 is here
> 原文链接：https://grafana.com/blog/grafana-k6-1-0-release/
> 发布日期：2025-05-08

---


## 核心要点

- 借 k6 1.0，我们加倍兑现承诺：让性能与可靠性测试更可预测、更可扩展、更开发者友好——无论你是在模拟 10 个用户还是 100000 个用户
- 近十年来，Grafana k6 让团队能够主动提升应用可靠性——通过在测试中"点燃"可控的火情，避免在生产环境真正失火
- 今天在 GrafanaCON 2025 上，我们庆祝 k6 开源项目的首个大版本发布
- k6 1.0 通过对 k6 构建、发布与支持方式的三个具体改动，确立了这一基础
- 2. 支持保证：每个大版本至少获得两年的关键修复

## 导读

近十年来，[Grafana k6](https://grafana.com/oss/k6/?pg=blog&plcmt=body-txt) 让团队能够主动提升应用可靠性——通过在测试中"点燃"可控的火情，避免在生产环境真正失火。这款开源性能测试工具于 2021 年被 Grafana Labs 收购，如今已演变为现代性能与可靠性测试的基石。（全文分 3 个小节展开。）

---

今天在 [GrafanaCON 2025](https://grafana.com/blog/2025/05/07/grafanacon-2025-announcements/?pg=grafana-k6-1-0-release&plcmt=in-text) 上，我们庆祝 k6 开源项目的首个大版本发布。

Grafana k6 1.0 现已正式可用，带来一系列特性，例如 **TypeScript 支持**、**扩展（extension）支持**、**重构后的测试洞察**，以及**明确的支持与版本管理保证**，为下一个十年的可靠性测试赋能。

但这次发布不只是版本号或最新特性。它关乎**可信赖**。借 k6 1.0，我们加倍兑现承诺：让性能与可靠性测试更可预测、更可扩展、更开发者友好——无论你是在模拟 10 个用户还是 100000 个用户。

下面我们逐项拆解。

## 可托付的生产级稳定性

早期 k6 版本虽然通过细致维护实现了向后兼容，但我们从未**正式**保证软件及其 API 在版本间保持稳定。k6 1.0 通过对 k6 构建、发布与支持方式的三个具体改动，确立了这一基础：

1. **终于遵循 SemVer**：k6 现在遵循[语义化版本（Semantic Versioning）](https://semver.org/)，这意味着破坏性变更只会在经过明确的弃用警告之后，出现在大版本（如 2.0）中。
2. **支持保证**：每个大版本至少获得两年的关键修复。打算留在上一个版本？有保障。想跳到最新版？我们会引导你。
3. **公开 API 面**：[k6 扩展](https://grafana.com/docs/k6/latest/extensions/?pg=blog&plcmt=body-txt)现在可以可靠地构建在 k6 的公开 Go module 之上——我们保证这些 module 在每个大版本周期内保持稳定并符合 SemVer。

想进一步了解这些开发、支持与版本管理实践，请参阅我们的[技术文档](https://grafana.com/docs/k6/latest/reference/versioning-and-stability-guarantees/?pg=grafana-k6-1-0-release&plcmt=in-text)。

## 测试套件的新超能力

除了上述与稳定性和可预测性相关的增强，k6 1.0 还用以下特性提升了你的可靠性测试套件。

### 原生 TypeScript 支持

随 k6 1.0 发布，我们回应了社区最频繁的请求之一：一等公民级的 TypeScript 支持。

无需转译，无需繁琐流程。借助类型安全与 IDE 自动补全，编写更健壮、更可预测、更易维护的测试，并可在 k6 测试中直接复用你现有的 TypeScript 代码与类型。

```javascript
import http from 'k6/http';
import { expect } from 'https://jslib.k6.io/k6-testing/0.3.0/index.js';

interface PizzaRequest {
    maxCaloriesPerSlice: number;
    mustBeVegetarian: boolean;
    excludedIngredients: string[];
}

export default function () {
  const res = http.post('https://quickpizza.grafana.com/api/pizza', JSON.stringify({
    maxCaloriesPerSlice: Math.floor(Math.random() * 1000),
    mustBeVegetarian: Math.random() < 0.5
  } as PizzaRequest));

  expect(res.status).as("Pizza API response").toEqual(200); // From k6-testing jslib
}
```

### 无需 fork 就能扩展 k6：k6 现已支持扩展

我们很高兴宣布 k6 1.0 分阶段引入[扩展支持](https://grafana.com/docs/grafana-cloud/testing/k6/author-run/use-k6-extensions/?pg=blog&plcmt=body-txt/#use-k6-extensions)：目前在使用 `k6 cloud run` 与 `k6 cloud run –local-execution` 执行模式时，扩展已受支持；对 `k6 run` 的支持预计将在未来版本中提供。

这一更新让[已批准的扩展](https://grafana.com/docs/grafana-cloud/testing/k6/author-run/use-k6-extensions/?pg=blog&plcmt=body-txt/#supported-extensions-in-grafana-cloud)能够无缝集成到 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt)——我们由 k6 OSS 驱动的全托管性能测试平台。在受支持的场景下，扩展现在开箱即用，k6 会自动处理依赖。只要在脚本中导入你选的受支持扩展并运行，剩下的交给 k6。

下面是一个使用 [`k6/x/faker`](https://github.com/grafana/xk6-faker) 扩展生成测试数据的示例：

```javascript
import faker from "k6/x/faker";
```

在脚本中任意使用该扩展提供的功能；例如用 `faker.person` 类生成随机姓名：

```javascript
import faker from "k6/x/faker";

export default function () {
	console.log(faker.person.firstName());
}
```

然后像平常一样用 `k6 cloud run` 命令运行脚本。不再需要专门的工具链；它就是能用：

```bash
k6 cloud run script.js
```

### 从噪音中找出信号：重构后的测试洞察

k6 1.0 还带来了另一个来自社区的高频需求：现代化的测试结束摘要，包括：

- 按 scenario 区分的指标
- 按 group 区分的指标
- 结果的层级化分组
- 改进的 check 结果
- 所收集与展示信息的不同粒度级别

默认情况下，`k6 run` 现在会展示紧凑、现代化的测试结束结果，聚焦于你与团队最关心的内容。

而使用完整摘要模式，k6 会讲出整个故事，帮你识别瓶颈：

```bash
k6 run --summary-mode=full script.js
```

想了解更多，请访问我们的[测试结束摘要文档](https://grafana.com/docs/k6/latest/results-output/end-of-test/?pg=blog&plcmt=body-txt)。

### 更多体验改进

为 1.0 发布，k6 维护者还采取了若干其它步骤来改善用户体验，包括：

- **模块毕业（graduated modules）**：[`k6/browser`](https://grafana.com/docs/k6/latest/using-k6-browser/?pg=blog&plcmt=body-txt)、[`k6/net/grpc`](https://grafana.com/docs/k6/latest/javascript-api/k6-net-grpc/?pg=blog&plcmt=body-txt) 与 [`k6/crypto`](https://grafana.com/docs/k6/latest/javascript-api/k6-crypto/?pg=blog&plcmt=body-txt) 模块现在已稳定。
- **增强的 Grafana Cloud 集成**：用 `k6 cloud run –local-execution` 模式把本地测试结果流式发送到 Grafana Cloud k6。
- **重构并充实的 k6 cloud 命令**：该命令经过重构与增强，成为你从命令行与 Grafana Cloud k6 交互的中心入口。

……以及许多其它更新，欢迎到 GitHub 上的[官方 k6 1.0 release notes](https://github.com/grafana/k6/releases/tag/v1.0.0)中探索。

## 感谢 Grafana k6 社区！

感谢每一位贡献特性、提交或修复 bug、编写扩展，或在自家组织里为 k6 做可靠性测试布道的人。27k+ GitHub stars、200+ 贡献者，以及各种规模的测试运行、覆盖每个时区——是你们造就了今天的 k6。多年来看着 k6 不断演进，实在令人惊叹：它从一个早期负载测试工具，成长为健壮的性能测试工具，如今又成为被全世界团队使用的端到端可靠性测试工具。

你可以在我们的[技术文档](https://grafana.com/docs/k6/latest/?pg=grafana-k6-1-0-release&plcmt=in-text)中进一步了解 k6（包括如何上手）。一如既往，我们很想听到你的反馈（可以在 [GitHub 上找到我们](https://github.com/grafana/k6)），以便一起继续塑造 Grafana k6 的未来。

祝测试愉快！

---

下图示意 k6 1.0 在版本管理与扩展支持上的变化：

```
 版本策略                           扩展的使用方式
 ┌──────────────────────────┐      ┌──────────────────────────────┐
 │ 1.x  每 2 年关键修复保障  │      │ 脚本 import "k6/x/faker"      │
 │      │                   │      │        │                     │
 │      ▼ 破坏性变更         │      │        ▼                     │
 │ 2.0  仅在大版本引入       │      │ k6 cloud run（自动装依赖）    │
 │      （先给弃用警告）     │      │        │                     │
 └──────────────────────────┘      │        ▼                     │
                                   │ 已批准扩展清单内 → 开箱可用   │
 公开 Go module 稳定                │ 清单外 → 仍需自行编译 xk6     │
 ──▶ 扩展可长期依赖                 └──────────────────────────────┘
```

> 💡 **译注**：k6 的"扩展"历来是个门槛——因为扩展是 Go 代码，用 `xk6` 把扩展编译进自定义二进制，就需要自己的构建流水线（CI 镜像、版本矩阵）。k6 1.0 的扩展支持本质上是把这一步搬到了云端：脚本里 `import "k6/x/faker"`，`k6 cloud run` 在执行时自动装好对应扩展。限制是只能用[已批准的扩展清单](https://grafana.com/docs/grafana-cloud/testing/k6/author-run/use-k6-extensions/?pg=blog&plcmt=body-txt/#supported-extensions-in-grafana-cloud)，自研扩展仍要走 xk6 路线。

> 💡 **译注**：`SemVer` 对测试工具的意义比一般库更大。压测脚本往往要在 CI 里长期跑，如果次版本升级就改 API，团队每升一次 k6 就得改一遍脚本。k6 1.0 承诺"破坏性变更只出现在大版本且先有弃用警告"，加上"每个大版本至少两年关键修复"，才使得"把 k6 固定在某个 1.x 上"成为一个可长期依赖的决策。

> 💡 **译注**：`--summary-mode=full` 与默认的紧凑摘要之间的差别不只是"显示多少"，而是**聚合粒度**。默认视图按指标类型汇总（http_req_duration 的 p95 等）；full 模式按 scenario 与 group 分层展开，并按层级组织结果——排查"是哪个场景、哪个接口慢"时，full 模式才是有效工具。

---

## 总结

**关键结论**

- 借 k6 1.0，我们加倍兑现承诺：让性能与可靠性测试更可预测、更可扩展、更开发者友好——无论你是在模拟 10 个用户还是 100000 个用户
- 近十年来，Grafana k6 让团队能够主动提升应用可靠性——通过在测试中"点燃"可控的火情，避免在生产环境真正失火
- 今天在 GrafanaCON 2025 上，我们庆祝 k6 开源项目的首个大版本发布

**行文脉络**

- 可托付的生产级稳定性
- 测试套件的新超能力
- 感谢 Grafana k6 社区！

*（本段由正文结构与核心要点自动整理。）*
