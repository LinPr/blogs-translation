# 被遗弃的 Go Contrib 模块需要代码维护者，否则将被移除

> 原文标题：Abandoned Go Contrib modules need code owners or will be removed
> 原文链接：<https://opentelemetry.io/blog/2024/go-contrib-removal/>
> 发布日期：文中未注明

---

## 核心要点

- Go SIG 将从 2024 年 8 月 21 日起移除缺乏代码所有者（code owners）的 contrib 模块代码
- 已发布的包和版本将被标记为弃用，但仍可下载
- 包仍可用：Go 包管理器仍可下载已发布版本
- 响应 issues 和用户问题
- 是 OpenTelemetry 组织成员
- 弃用：标记为不推荐使用，但仍可下载

## 导读

Go SIG 将从 2024 年 8 月 21 日起移除缺乏代码维护者（code owner）的 contrib 模块。已发布的包和版本将被标记为弃用，但仍可继续下载。（全文分 2 个小节展开。）

---

当前无维护者的模块包括以下内容：

- [`go.opentelemetry.io/contrib/detectors/aws/ec2`](https://pkg.go.dev/go.opentelemetry.io/contrib/detectors/aws/ec2)
- [`go.opentelemetry.io/contrib/detectors/aws/ecs`](https://pkg.go.dev/go.opentelemetry.io/contrib/detectors/aws/ecs)
- [`go.opentelemetry.io/contrib/detectors/aws/eks`](https://pkg.go.dev/go.opentelemetry.io/contrib/detectors/aws/eks)
- [`go.opentelemetry.io/contrib/detectors/aws/lambda`](https://pkg.go.dev/go.opentelemetry.io/contrib/detectors/aws/lambda)
- [`go.opentelemetry.io/contrib/instrumentation/github.com/aws/aws-lambda-go/otellambda`](https://pkg.go.dev/go.opentelemetry.io/contrib/instrumentation/github.com/aws/aws-lambda-go/otellambda)
- [`go.opentelemetry.io/contrib/instrumentation/github.com/aws/aws-sdk-go-v2/otelaws`](https://pkg.go.dev/go.opentelemetry.io/contrib/instrumentation/github.com/aws/aws-sdk-go-v2/otelaws)
- [`go.opentelemetry.io/contrib/instrumentation/github.com/gorilla/mux/otelmux`](https://pkg.go.dev/go.opentelemetry.io/contrib/instrumentation/github.com/gorilla/mux/otelmux)
- [`go.opentelemetry.io/contrib/instrumentation/github.com/labstack/echo/otelecho`](https://pkg.go.dev/go.opentelemetry.io/contrib/instrumentation/github.com/labstack/echo/otelecho)
- [`go.opentelemetry.io/contrib/instrumentation/go.mongodb.org/mongo-driver/mongo/otelmongo`](https://pkg.go.dev/go.opentelemetry.io/contrib/instrumentation/go.mongodb.org/mongo-driver/mongo/otelmongo)
- [`go.opentelemetry.io/contrib/instrumentation/gopkg.in/macaron.v1/otelmacaron`](https://pkg.go.dev/go.opentelemetry.io/contrib/instrumentation/gopkg.in/macaron.v1/otelmacaron)
- [`go.opentelemetry.io/contrib/propagators/aws`](https://pkg.go.dev/go.opentelemetry.io/contrib/propagators/aws)
- [`go.opentelemetry.io/contrib/samplers/aws/xray`](https://pkg.go.dev/go.opentelemetry.io/contrib/samplers/aws/xray)

完整的面临移除风险的模块列表，请参见 [Remove unowned modules](https://github.com/orgs/open-telemetry/projects/92/views/1) 项目看板。

> 💡 **译注**：Go Contrib 是 OpenTelemetry Go SDK 的扩展库仓库（`opentelemetry-go-contrib`），提供对第三方框架（如 Gorilla Mux、Echo、MongoDB 驱动等）和云平台（如 AWS）的自动插桩支持。Contrib 模块采用社区认领制——每个模块需至少一名 code owner 负责维护。

## 为什么这些模块要被移除？

如 Go Contrib 的[贡献指南](https://github.com/open-telemetry/opentelemetry-go-contrib/blob/57e5a3a8b5c44d96d1f67bcf52e3a33b983c1a79/CONTRIBUTING.md?from_branch=main#code-owners)所述，所有 Contrib 模块都需要一名 code owner，以确保代码不会被遗弃。Code owner 有责任维护组件、回应 issue 并审查 pull request。

## 我想成为 code owner！该怎么做？

要成为某个模块的 code owner，你需要是 OpenTelemetry 组织的成员，并对你希望维护的代码有良好的工作知识。关于如何成为 OpenTelemetry 在 GitHub 上的组织成员，请参见[社区成员资格](https://github.com/open-telemetry/community/blob/25f027532a6e9b503d6eb4dd3db0a98eb3b5f1cb/guides/contributor/membership.md?from_branch=main#requirements)中的要求。

如果你满足所有要求，请[创建一个 issue](https://github.com/open-telemetry/opentelemetry-go-contrib/issues/new?assignees=&labels=&projects=&template=owner.md&title=)。

期待你的申请！

---

## 总结

**关键结论**

- Go SIG 将从 2024 年 8 月 21 日起移除缺乏代码所有者（code owners）的 contrib 模块代码
- 已发布的包和版本将被标记为弃用，但仍可下载
- 包仍可用：Go 包管理器仍可下载已发布版本

**行文脉络**

- 为什么这些模块要被移除？
- 我想成为 code owner！该怎么做？

*（本段由正文结构与核心要点自动整理。）*
