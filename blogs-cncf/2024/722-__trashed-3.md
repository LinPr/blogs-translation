# 用 Kyverno 加固 OpenTofu：Nirmata 的 Policy-as-Code 实践

> 原文标题：Securing OpenTofu with Nirmata powered by Kyverno
> 原文链接：https://www.cncf.io/blog/2024/02/21/__trashed-3/
> 发布日期：2024-02-21
> 原文作者：Anusha Hegde

---

## 核心要点

- OpenTofu 发布首个稳定版（GA），成为 Terraform 许可证变更后的替代选项；IaC 的合规缺口要靠 Policy-as-Code（PaC）在流水线里补齐。
- Kyverno 通过 `kyverno-json`（`apiVersion: json.kyverno.io/v1alpha1`）把策略能力从 Kubernetes 扩展到**任意 JSON**，因此可以直接校验 OpenTofu/Terraform 的执行计划。
- 落地路径是四步：`tofu init` → `tofu plan -out tofuplan.binary` → `tofu show -json` 转 JSON → `nctl scan terraform` 加载策略扫描。
- 示例策略检查 `aws_ecs_task_definition` 的 `container_definitions.image`：必须有 tag 或 digest，且不能是可变 tag `latest`，用 JMESPath 表达式 `contains(@, ':')` 与 `contains(@, '@sha256:')` 判定。
- 策略带 `policies.kyverno.io/severity: High` 等注解，可在 CI 中把违规当作构建失败处理，把问题拦在部署之前。

## 导读

Terraform 的许可证变动把一批用户推向 OpenTofu，而 OpenTofu 的首个 GA 版本让这个选择变得现实。但换了工具并不自动带来安全——IaC 的价值在于「先看清要建什么，再决定能不能建」，所以真正的落点是扫描执行计划，而不是扫描源码。这篇文章给出了一条最短的可用链路：用 Kyverno 的低代码 YAML 写策略，用 Nirmata 的 `nctl` 命令行把 `tofu show -json` 的产物跑一遍，违规就让 CI 红掉。它值得读的地方不在概念，而在那份可直接复制的策略——JMESPath 表达式怎么穿过 `planned_values`、`resources`、`json_parse(container_definitions)` 三层嵌套，是这类 PaC 工作里最容易卡住的部分。

---

随着基础设施即代码（IaC）因其效率与可扩展性在 DevOps 从业者中持续走红，近期 Terraform 的许可证模糊性促使替代方案涌现。[OpenTofu](https://opentofu.org/) 在宣布[首个稳定版本](https://opentofu.org/blog/opentofu-is-going-ga/)之后登场，作为一个健壮的 IaC 工具，为用户提供了管理并开通云基础设施的可靠选择。无论你是刚刚开始 OpenTofu 之旅，还是正在考虑从其他工具迁移，提升基础设施的安全与合规水位都是必要的。一项关键建议是：如果你的 OpenTofu 工作流里还没有 Policy-as-Code（PaC），就把它无缝集成进去。

## 为什么要扫描你的 OpenTofu 工作流？

与任何 IaC 一样，扫描 OpenTofu 文件对于确保云基础设施部署的安全、可靠与合规至关重要。通过定期扫描这些文件，组织可以在安全漏洞、错误配置与合规违规真正出现在已部署环境中**之前**，主动识别并修正它们。

## Kyverno 能帮上什么？

[Kyverno](https://kyverno.io/) 是最流行的云原生策略引擎。如果你关注云原生安全趋势，Kyverno 的名字大概已经从你眼前划过，你也知道它如何用低代码的 YAML 语法简化 Kubernetes 集群的策略实施。现在，随着[「Kyverno for any JSON」](https://kyverno.github.io/kyverno-json/latest/intro/)的发布，你可以借助 Kyverno 的简洁性，为扫描任何 OpenTofu 文件编写策略。

这篇文章演示 Kyverno 的强大能力：使用 NCTL（Nirmata 开发的命令行工具）扫描 OpenTofu 文件。该 CLI 可以用在 CI 流水线中主动检测错误配置，从而及时缓解问题，在潜在安全风险升级之前就把它挡住。

## NCTL 与 OpenTofu

### 前置条件

开始之前，你需要安装以下工具：

- [nctl](https://docs.nirmata.io/nctl/gettingstarted/)
- [opentofu](https://opentofu.org/docs/intro/install/)

### 用于创建 ECS task 的 OpenTofu 文件

下面是一段用于创建 ECS task 的 Terraform 文件片段。这里使用的镜像是 `nginx:latest`。

```
resource "aws_ecs_task_definition" "service" {
  family = "service"
  container_definitions = jsonencode([
    {
      name      = "foo-service"
      image     = "nginx:latest"
      cpu       = 10
      memory    = 512
      essential = true
      portMappings = [
        {
          containerPort = 80
          hostPort      = 80
        }
      ]
    }
  ])
}
```

### Kyverno 策略

下面这条 Kyverno 策略校验 `container_definitions` 中指定的 `image` 字段，要求必须存在 tag，且该 tag 不能是可变 tag，也就是 `latest`。

```
apiVersion: json.kyverno.io/v1alpha1
kind: ValidatingPolicy
metadata:
  name: check-ecs-image-tag
  annotations:
    policies.kyverno.io/title: Check ECS Image Tag 
    policies.kyverno.io/category: OpenTofu ECS Best Practices
    policies.kyverno.io/severity: High
    policies.kyverno.io/description: >-
      The ':latest' tag is mutable and can lead to unexpected errors if the
      image changes. A best practice is to use an immutable tag that maps to
      a specific version of an application. This policy validates that the image
      specifies a tag and that it is not called `latest`.
spec:
  rules:
    - name: check-ecs-image-tag-latest
      match:
        all:
        - type: (planned_values.root_module.resources[?type=='aws_ecs_task_definition'])
      assert:
        all:
        - message: An image tag or digest should be specified
          check:
             ~.(planned_values.root_module.resources[?type=='aws_ecs_task_definition'].values):
                  ~.(json_parse(container_definitions)):
                    image:
                      (contains(@, ':') || contains(@, '@sha256:')): true
        - message: Image tag `latest` should not be used
          check:
            ~.(planned_values.root_module.resources[?type=='aws_ecs_task_definition'].values):
                  ~.(json_parse(container_definitions)):
                    image:
                      (contains(@, ':latest')): false
```

> 💡 **译注**：为什么策略要对着 `planned_values` 写、而不是直接读 `.tf` 里的字符串？因为 `container_definitions` 是用 `jsonencode()` 生成的一个**字符串**，在源码里没法用结构化查询检查；而 `tofu show -json` 给出的计划里它是「计划值」，配合 `json_parse()` 先解析再断言，才能问到 `image` 这一层。换句话说，扫描计划而不是扫描源码，是让策略得以简洁的前提——同时它也顺带覆盖了变量、模块和默认值生效后的真实结果。

### 用 NCTL 扫描 OpenTofu

首先，把 Terraform 文件转成 JSON 格式。执行以下步骤：

```
tofu init
tofu plan -out tofuplan.binary
tofu show -json tofuplan.binary | jq > tofuplan.json
```

然后使用 NCTL 配合上面定义的策略扫描 `tofuplan.json`。

```
nctl scan terraform -r tofuplan.json -p check-ecs-image-tag.yaml
```

如果 `image` 不含任何 tag、也没有 digest，或者含有 `latest` tag，则会被报告为失败。如果存在其他任何 tag，策略判定为通过。

下图是这条链路的数据流：

{{< figure src="/images/posts/cncf/722-__trashed-3/01-scan-flow.svg"
    caption="OpenTofu 生成计划并转成 JSON，nctl 加载 Kyverno 策略读取该 JSON，逐条 assert 后输出 pass 或 fail，可直接作为 CI 的门禁。" >}}

## 结论

通过这个简单却有力的例子，我们看到了如何利用 Kyverno 编写低代码策略来保护 OpenTofu 文件。NCTL 可用于构建能与你现有 CI 流水线集成的工作流，尽可能早地检测错误配置。Nirmata 提供了开箱即用的[策略集](https://github.com/nirmata/kyverno-policies)，你可以用它们在组织中实施安全最佳实践。请关注这个领域，后续还会有关于云基础设施策略与治理的更多更新！

想了解更多 Nirmata 及其产品，请访问我们的[网站](https://nirmata.com/)或[联系我们](https://nirmata.com/contact-us/)！我们很乐意在你的策略与治理之旅上提供帮助。

## 参考资料

- [OpenTofu is going GA](https://opentofu.org/blog/opentofu-is-going-ga/)
- [Kyverno expands beyond Kubernetes](https://www.cncf.io/blog/2023/11/06/kyverno-expands-beyond-kubernetes/)
- [Kyverno for any JSON](https://kyverno.github.io/kyverno-json/latest/quick-start/)
- [NCTL to enforce security in CI/CD pipelines](https://nirmata.com/2024/01/16/nirmata-empowering-secure-platform-engineering/)

## 总结

- **扫描对象选「计划」而不是「源码」**：`tofu show -json` 输出的是变量、模块、默认值全部生效后的计划态，策略只需面对一个结构化的 JSON，不必解析 HCL，也不必自己实现求值。
- **Kyverno 的复用价值在于语法**：同一套 YAML + JMESPath 的表达习惯，从 Kubernetes 资源延伸到任意 JSON，团队不必为 IaC 另学一门策略语言（例如 Rego）。
- **这条策略拦的是可变 tag**：`latest` 会让「同一份 Git 声明」在不同时刻部署出不同镜像，从而破坏 IaC 的可复现性——所以它属于正确性问题，而不只是安全建议。
- **CI 门禁的时机很重要**：`nctl scan` 在 `plan` 之后、`apply` 之前运行，此时还没有任何真实资源被创建，失败的成本最低。
- **注意边界**：`nctl` 由 Nirmata 维护、策略以 `json.kyverno.io/v1alpha1` 为 API 版本，属于厂商工具链 + 较新的 API 组合；上生产前应把策略文件纳入版本管理并固定 CLI 版本。
- 一句话：OpenTofu 解决的是「用什么工具描述基础设施」，Kyverno 解决的是「描述出来的东西允不允许落地」，两者在 `plan` 这个节点上汇合。
