# Grafana 变量新特性：更少杂乱、跨仪表盘复用，还有更多

> 原文标题：What’s new with Grafana variables: less clutter, easier reuse across dashboards, and more
> 原文链接：https://grafana.com/blog/whats-new-with-grafana-variables-less-clutter-easier-reuse-across-dashboards-and-more/
> 发布日期：2026-11-05
> 原文作者：Haris Rozajac

---

## 核心要点

- 变量作用域从「仪表盘顶部一个扁平列表」扩展成四级：Section（行/标签页）、Dashboard、Folder、Global，规则是**就近定义胜出**。
- Section-level variables 已 GA：变量可以定义在某个 row 或 tab 上，只影响该 section 内的面板；row/tab 解除分组时，变量上移一级而不是消失。
- Cross-dashboard variables 处于 public preview：定义（类型、查询、选项）在一处共享管理，选中值仍在各仪表盘上各自选择。
- 跨仪表盘变量在 API 里是一个独立资源 `Variable`（`dashboard.grafana.app/v2beta1`），不存放在任何仪表盘内，只有仪表盘主动 opt-in 后才起作用。
- 因为它是标准 API 资源，可以用 Terraform 的 `grafana_apps_generic_resource` 管理，也可以用 `kubectl` / `curl` 直接打 `/apis` 端点。

## 导读

模板变量是 Grafana 里被用得最多的功能之一，但它的模型十几年没变过：一块仪表盘顶部一个扁平列表，所有面板共享。仪表盘变大变多之后，这套模型的代价就暴露了——顶部塞满只对个别面板生效的下拉框，通用控制被复制到许多仪表盘里各自维护。本文介绍 Grafana 为此做的两件事：把变量下沉到 section 级别（已 GA），以及把变量上提到跨仪表盘级别（public preview）。后半段是工程读者最关心的部分：这个新变量在 API 里到底是个什么东西，怎么用 Terraform 声明式地管起来。

---

模板变量是 Grafana 里最常用的功能之一，它给用户一个下拉框，把一块仪表盘变成几百块：换一个 `cluster`、`region` 或 `service`，所有面板随之更新。

在 Grafana 历史的大部分时间里，[变量](https://grafana.com/docs/grafana/latest/visualizations/dashboards/variables/?pg=whats-new-with-grafana-variables-less-clutter-easier-reuse-across-dashboards-and-more&plcmt=in-text)只有一个家：仪表盘顶部。每块仪表盘有一个扁平的变量列表，这个列表被盘上的每个面板共享。但随着仪表盘规模与数量增长，这些控制项越来越难以组织和维护。仪表盘顶部可能挤满了只对某些面板生效的下拉框，而共享的控制项被复制到多块仪表盘上，需要逐个更新。

为了解决这些挑战，我们在 Grafana 中推出了两个新特性：

- **[面向 row 与 tab 的 section 级变量](https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/create-dashboard/dashboard-groupings/?pg=whats-new-with-grafana-variables-less-clutter-easier-reuse-across-dashboards-and-more&plcmt=in-text#grouping-level-variables-and-filters)**（已正式可用）：这类变量让你把控制项放在它影响的面板附近，减少仪表盘顶部的杂乱。

- **[跨仪表盘变量](https://grafana.com/docs/grafana/latest/visualizations/dashboards/variables/cross-dashboard-variables/?pg=whats-new-with-grafana-variables-less-clutter-easier-reuse-across-dashboards-and-more&plcmt=in-text)**（public preview）：这类变量定义一次即可在多块仪表盘间复用，让配置保持一致、更易维护。

下面我们逐个细看每种变量类型、它的使用场景，以及如何上手。

## Section 级变量：按 row 或 tab 定义与管理变量

Section 级变量让你为某个特定的 row 或 tab 定义变量与过滤器，使它们只作用于该 section 内的面板。把控制项放在它影响的面板旁边，能让人一眼看出改动会影响什么，同时让仪表盘顶部保持清爽。

假设你想要两个 `$instance` 下拉框，一个给 API gateway 的面板，一个给数据库的面板。传统做法下只有一个扁平命名空间，你最后要么起 `$api_instance` 和 `$db_instance` 这样的名字，要么把仪表盘拆成两块。

现在有了 section 级变量，API gateway 那个 section 和数据库那个 section 可以各自拥有一个 `$instance` 变量，各有自己的查询和选中值。两个 section 仍然共享仪表盘的时间范围，仪表盘上的其他东西都不变。

下面说明 section 级变量的工作方式：

- **解析顺序由近及远。** 当某个面板使用一个变量时，Grafana 先检查该面板所在的 section 有没有同名变量，然后检查各级父 section（row 与 tab 可以嵌套），最后才看仪表盘。

- **过滤器同样生效。** 你可以在 section 级别添加 **Filter and Group by** 控制项，让一个 section 按自己的标签做过滤。

- **查询编辑器知道作用域。** 自动补全只会提示你正在编辑的面板实际能看到的变量。

- **重构是安全的。** 如果你把某个 row 或 tab 解除分组，它的 section 变量会向上移动一级，而不是消失。

要添加 section 级变量，编辑仪表盘，选中一个 row 或 tab，然后在选项面板中打开 **Variables**。

## 跨仪表盘变量：跨多块仪表盘定义与管理变量

Section 变量解决的是仪表盘**内部**的作用域问题。而一直呼声更高的需求，是**跨**仪表盘的作用域。

跨仪表盘变量让你把共享控制项定义一次，然后在多块仪表盘上复用，减少重复劳动并保持配置一致。

它有两种作用域：

- **全局变量**定义在组织级别，可用于任何仪表盘。

- **文件夹变量**定义在某个文件夹上，可用于该文件夹内的仪表盘。

来看跨仪表盘变量在实践中长什么样：假设有好几块团队仪表盘都使用同一个 **environment** 选择器，值为 `dev`、`staging`、`prod`。用跨仪表盘变量，你只需定义一次 `environment`。当你新增一个环境，或者修改它背后的查询时，每块使用该变量的仪表盘都会收到更新，无需逐个编辑。

跨仪表盘变量实现这一点的方式，是把两件事分开：**定义**（变量的类型、查询与选项）是共享的，在一处管理；而某人**选中的值**（例如 `prod`）仍然是在各块仪表盘上按使用场景各自选择的。

### 管理跨仪表盘变量

进入 **Dashboards > Variables** 可以创建、编辑、移动和删除跨仪表盘变量。编辑器与你已经在用的仪表盘变量编辑器相同，支持相同的类型（Query、Custom、Data source、Text 等）。唯一新增的字段是 **Folder**：

- 留在根位置，创建的是**全局**变量。

- 选一个文件夹，创建的是**文件夹**变量。

要改变变量的作用域，把它在文件夹之间移动，或者移回根位置即可。

### 为每块仪表盘选择变量

在你主动选择之前，一块仪表盘不会使用任何跨仪表盘变量。在仪表盘的设置里，挑选它应该使用哪些全局变量和文件夹变量：

- **指定变量：** 只有你挑中的那些会出现在仪表盘上。之后在该作用域里新建的变量不会自动出现，直到你手动添加。

- **某个作用域内的所有变量：** 所有全局变量，或仪表盘所在文件夹内的所有变量，都会出现。新增的会自动显示。

### 优先级：最近的作用域胜出

一个变量可能来自四个地方，规则只有一条：**最近的定义胜出。**

如果某块仪表盘自己定义了 `region`，它会覆盖全局的 `region`。section 则可以把两者都覆盖掉。

在仪表盘上，跨仪表盘变量与仪表盘自有的变量并列显示，用法完全一样：你可以选择值、把它同步到 URL、在查询、标题和链接里使用它。在编辑模式下，它们在仪表盘上是只读的。要修改定义，请到 **Dashboards > Variables**。

下图示意四级作用域与就近覆盖的关系：

{{< figure src="/images/posts/grafana/2049-whats-new-with-grafana-variables-less-clutter-easier-reuse-across-dashboards-and-more/01-scope-precedence.svg"
    caption="四级变量作用域：Global / Folder 由独立的 Variable 资源承载，Dashboard / Section 存在仪表盘 v2 schema 里；解析时由内向外，最近的定义胜出。" >}}

### 以代码方式管理跨仪表盘变量

在产品形态之下，一个跨仪表盘变量就是一个带自己 API 的 `Variable` 资源。它不存在于任何仪表盘内部，但与仪表盘相关联：它位于 `Dashboard` 旁边的 dashboard API 组（`dashboard.grafana.app`）中，并且在某块仪表盘主动 opt-in 之前不产生任何作用。

因为它是独立资源，所以它由与 [v2 仪表盘和文件夹](https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/view-dashboard-json-model/?pg=whats-new-with-grafana-variables-less-clutter-easier-reuse-across-dashboards-and-more&plcmt=in-text#v2-resource-model)相同的 Kubernetes 风格 API 平台提供。你可以像对待任何其他 Grafana 资源一样创建、列出和更新变量，完全不用碰仪表盘。

一个 `Variable` 的形状与仪表盘内的变量相同，所以你已经掌握的仪表盘变量 JSON 知识可以原样迁移：

```json
{
  "apiVersion": "dashboard.grafana.app/v2beta1",
  "kind": "Variable",
  "metadata": {
    "annotations": {
      "grafana.app/folder": "<folder-uid>"
    }
  },
  "spec": {
    "kind": "CustomVariable",
    "spec": {
      "name": "environment",
      "query": "dev,staging,prod",
      "current": { "text": "prod", "value": "prod" },
      "description": "Deployment environment"
    }
  }
}
```

省略 `grafana.app/folder` 这个 annotation，变量就是全局的。

在 public preview 期间，`Variable` 由 `v2beta1` 提供。当跨仪表盘变量正式可用时，它将迁移到 v2。

### 用 Terraform 做 provisioning

因为 `Variable` 是标准 API 资源，你可以用 Grafana Terraform provider 的 `grafana_apps_generic_resource` 来管理它。下面是一个文件夹、一个文件夹变量，以及一块主动 opt-in 该变量的仪表盘，全部写在同一个 Terraform 配置里：

```hcl
resource "grafana_apps_generic_resource" "payments_folder" {
  manifest = {
    apiVersion = "folder.grafana.app/v1"
    kind       = "Folder"
    metadata   = { name = "payments" }
    spec       = { title = "Payments" }
  }
}

resource "grafana_apps_generic_resource" "payments_env" {
  manifest = {
    apiVersion = "dashboard.grafana.app/v2beta1"
    kind       = "Variable"
    metadata = {
      annotations = {
        "grafana.app/folder" = "payments"
      }
    }
    spec = {
      kind = "CustomVariable"
      spec = {
        name    = "environment"
        query   = "dev,staging,prod"
        current = { text = "prod", value = "prod" }
      }
    }
  }

  depends_on = [grafana_apps_generic_resource.payments_folder]
}

resource "grafana_apps_generic_resource" "payments_overview" {
  manifest = {
    apiVersion = "dashboard.grafana.app/v2"
    kind       = "Dashboard"
    metadata = {
      name = "payments-overview"
      annotations = {
        "grafana.app/folder"                     = "payments"
        "grafana.app/useCrossDashboardVariables" = jsonencode({
          global = ["region"]
          folder = ["environment"]
        })
      }
    }
    spec = {
      title = "Payments overview"
      # ... panels and layout
    }
  }

  depends_on = [grafana_apps_generic_resource.payments_env]
}
```

opt-in 配置同样可以自然地写成代码。省略那个 annotation，仪表盘就不使用任何跨仪表盘变量。列出变量名，它就只使用那几个。在 provisioning 出来的仪表盘上，配置里没写的东西就不会出现。

同一套 API 也可以用 `kubectl`、`curl`，或任何能与 Grafana 的 `/apis` 端点通信的工具来操作。

> 💡 **译注**：为什么要把变量做成独立的 API 资源，而不是塞进仪表盘 JSON？关键在于**生命周期不同**。仪表盘的生命周期归人管——有人改布局、加面板、调查询，变更频繁且多为手工；而一个共享的 `environment` 变量属于平台配置，应该由平台团队用 Git 和 Terraform 管，变更要走评审。两者混在同一个对象里，就会出现「平台团队改了变量定义，顺手把别人的面板布局也覆盖掉」的事故。拆成独立资源后，`grafana_apps_generic_resource` 可以只更新变量本身，仪表盘通过 annotation 引用它——这正是 Kubernetes 生态里 ConfigMap 与 Deployment 分离的同一种思路。

## 收尾

这些更新意味着 Grafana 变量有了一套一致的模型，从一块仪表盘的单个 section 一直到整个组织：

|  |  |  |  |
| --- | --- | --- | --- |
| **变量作用域** | **定义在哪** | **存储在哪** | **作用于** |
| Section | 某个 row 或 tab | 仪表盘（v2 schema） | 该 section 内的面板 |
| Dashboard | 仪表盘 | 仪表盘（v2 schema） | 整块仪表盘 |
| Folder | 某个文件夹 | 独立的 `Variable` 资源 | 该文件夹内已 opt-in 的仪表盘 |
| Global | 整个 stack | 独立的 `Variable` 资源 | 任何位置已 opt-in 的仪表盘 |

带来的结果是：搭仪表盘的地方更少杂乱，维护仪表盘的地方更少复制粘贴。

这里有两个快速上手的方式：

1. **让一块仪表盘的两个 section 各自拥有控制项。** 编辑仪表盘，选中一个 row 或 tab，在选项面板里打开 **Variables**。给每个 section 添加一个 `instance` 变量，观察每个变量只影响自己 section 里的面板。

2. **在多块仪表盘之间共享一个变量。** 进入 **Dashboards > Variables** 创建一个诸如 `environment` 的变量。然后打开两三块仪表盘的设置，在跨仪表盘变量里选中它。

想了解更多，请参阅 [section 级变量](https://grafana.com/docs/grafana/latest/visualizations/dashboards/build-dashboards/create-dashboard/dashboard-groupings/?pg=whats-new-with-grafana-variables-less-clutter-easier-reuse-across-dashboards-and-more&plcmt=in-text#grouping-level-variables-and-filters)与[跨仪表盘变量](https://grafana.com/docs/grafana/latest/visualizations/dashboards/variables/cross-dashboard-variables/?pg=whats-new-with-grafana-variables-less-clutter-easier-reuse-across-dashboards-and-more&plcmt=in-text)的文档。我们很想听听你是怎么用它们的，欢迎来我们的 [Community Slack](https://grafana.slack.com/archives/C0Y4TLW74) 找我们。

---

## 总结

- **四级作用域 + 就近胜出**是这次更新的核心心智模型：Section → Dashboard → Folder → Global，越靠近面板的定义优先级越高，section 可以覆盖全局和文件夹的定义。
- **定义与取值分离**是跨仪表盘变量能成立的前提：类型/查询/选项集中管理，但每块仪表盘上的选中值互不影响，也会随 URL 同步。
- **opt-in 默认关闭**：不写 `grafana.app/useCrossDashboardVariables` annotation，仪表盘就不会引入任何跨仪表盘变量；provisioning 出来的仪表盘完全由配置决定，不会「凭空多出」控件。
- **`Variable` 是独立 API 资源**，隶属 `dashboard.grafana.app` API 组，public preview 期间版本为 `v2beta1`，GA 后迁到 v2。用 Terraform 管理时配合 `grafana_apps_generic_resource`，注意 Folder 与 Variable 之间的 `depends_on`。
- **容易踩的坑**：row/tab 解除分组时 section 变量会向上移动一级，可能与上一级同名变量冲突——那时按就近原则，上移后的变量会覆盖父级同名项，需要检查。
- 一句话：Grafana 的变量模型终于从「一块盘一个命名空间」，变成了和 Kubernetes 资源层级同构的作用域体系。
