# 用 Tanka 在规模化场景下保持一致配置管理的最佳实践

> 原文标题：Best practices for consistent configuration management at scale with Tanka
> 原文链接：https://grafana.com/blog/best-practices-for-consistent-configuration-management-at-scale-with-tanka/
> 发布日期：2021-07-13

---

## 核心要点

- Grafana Labs 用 Jsonnet + Tanka 向 Kubernetes 集群部署工作负载，规模化后问题收敛为三类：同一应用跨集群的配置漂移、新集群里 bootstrap 新 Tanka 环境、bootstrap 新集群本身（例如创建 namespace）。
- 解法底座是 Tanka 的 inline environment：用 Jsonnet 动态生成带 `data:` 字段的 `spec.json`，让「环境」本身成为代码而不是磁盘上一份手抄文件。
- 把集群清单收敛到 `lib/meta/meta.libsonnet` 之后，新增一个集群只需在清单里加几行，Grafana 的应用配置和 Tanka 环境都不需要改。
- namespace 不由各个 Tanka 环境各自创建，而是用 `tk env list --json` 反推出 namespace/集群映射关系，再由一个专门的 inline environment 统一渲染 namespace manifest，避免删环境误删整个 namespace。
- 最后用 CI 校验 `tk env list --json` 与 `lib/meta/raw/environments.json` 一致，防止这份「配置数据库」本身漂移。

## 导读

这篇文章回答的是：当一个组织从「几个集群、几个 Tanka 环境」长到「几十个集群、成百个环境」时，如何避免同一套应用在各集群间越漂越远、以及如何不再手工 bootstrap 每一个新环境。作者给出的答案是把集群和 namespace 这些「元信息」沉到一个 Jsonnet 数据源里，再由 inline environment 按数据批量生成环境。读完之后你能拿走一套可落地的目录结构与代码骨架，包括环境生成、集群差异覆盖、namespace 生命周期管理和对应的 CI 校验。

---

Grafana Labs 用 [Tanka](/oss/tanka/?pg=best-practices-for-consistent-configuration-management-at-scale-with-tanka&plcmt=in-text) 把工作负载部署到我们的 Kubernetes 集群。随着组织长大，我们开始问自己：在规模化场景下，应该怎样以一致的方式管理工作负载配置？

## 一点背景

最初，工程师是在本地机器上手动调用 Tanka 来应用配置的。由于 Tanka 的设计初衷是把一个 Tanka 环境与单个 Kubernetes 集群紧密绑定，并给它设一个默认 namespace，他们经常发现本地 Kube context 跟想应用的目标集群对不上。

此后，我们的工程团队快速扩张，Kubernetes 集群数量在增加，Tanka 环境的数量更是爆炸式增长。这给工程师带来沉重负担：集群有多少个，就得往多少个 Tanka 环境里 apply；还得人工找出 drift（漂移）——因为人会犯错，经常漏掉这个或那个环境。为了对抗这个问题，我们很自然地上了持续部署（Continuous Deployment）。它解决了现有集群和环境上的许多问题。

随着 Grafana Labs 持续增长，工程师使用的平台也必须跟着长大。这意味着更多 Kubernetes 集群，以及更多的 Tanka 环境。你看到问题了吗？这是一场没有终点的循环：管理所有这些 Tanka 环境变成一件真正的苦差事。不同集群的应用环境开始互相漂移，因为有些集群需要跟别人略微不同的配置。而集群又在频繁新增或迁移，工程师得手动 bootstrap 一个新环境、手动把它接到新的 API server、创建 namespace，还要重新考虑那些集群特有的例外。

## 让 Tanka 环境对齐

上面这些问题都会对业务产生潜在影响。举例来说，集群之间的漂移会让故障期间的排查更困难，缺失的 namespace 会阻塞 CD 流程，而 bootstrap 本身会推高工程成本。

把它们归纳成三个问题：

1. 同一应用在不同集群之间的配置漂移。
2. 在新集群里 bootstrap 新的 Tanka 环境。
3. bootstrap 新集群（例如创建 namespace）。

我们在底层用 Tanka 的 [inline environment](https://tanka.dev/inline-environments) 配合 Jsonnet 解决了这些问题。inline environment 让我们利用 Jsonnet 提供的全部函数与构造，动态地创建环境。一个 inline environment 本质上就是一份 `spec.json`，其中 `data:` 字段装着 Kubernetes 资源。借助 [`tanka-util`](https://github.com/grafana/jsonnet-libs/tree/master/tanka-util) 库，我们可以很快地配置出一个新的 Tanka 环境：

```
// environments/grafana/main.jsonnet
local grafana = import 'github.com/grafana/jsonnet-libs/grafana/grafana.libsonnet';
local tanka = import 'github.com/grafana/jsonnet-libs/tanka-util/main.libsonnet';

{
  local this = self,

  data:: {
    grafana:
      grafana
      + grafana.withAnonymous(),
  },

  env:
    tanka.environment.new(
      name='grafana/' + cluster.name,
      namespace='grafana',
      apiserver='https://127.0.1.1:6443',
    )
    + tanka.environment.withLabels({ cluster: cluster.name })
    + tanka.environment.withData(this.data),
}
```

> 💡 **译注**：理解 inline environment 的关键在「为什么」而不是「是什么」。传统 Tanka 环境是磁盘上每环境一份 `spec.json`，集群一多就退化成复制粘贴加手工改；而 inline environment 让「环境」变成 Jsonnet 表达式的求值结果，所以你能写一个 `for` 循环一次生成 N 个环境。这也是后面所有做法的前提——环境既然能生成，就能按数据源批量生成。

要把它加到新集群上，我们可以复制一份 `env:` 并保持相同的 data 块，这样已经获得了一些一致性。但这仍然是手工劳动。让我们再往前走一步，把集群也一并描述在 Jsonnet 里：

```
// lib/meta/meta.libsonnet
{
  clusters: {
    'dev-01': {
      name: 'dev-01',
      status: 'dev',
      apiserver: 'https://127.0.1.1:6443',
    },
    'prod-01': {
      name: 'prod-01',
      status: 'prod',
      apiserver: 'https://127.0.2.1:6443',
    },
  },
}
```

这样只需多写几行代码，我们就能在开发集群和生产集群里一致地部署 Grafana：

```
 // environments/grafana/main.jsonnet
 local grafana = import 'github.com/grafana/jsonnet-libs/grafana/grafana.libsonnet';
 local tanka = import 'github.com/grafana/jsonnet-libs/tanka-util/main.libsonnet';
+local meta = import 'meta/meta.libsonnet';

 {
   local this = self,

   data:: {
     grafana:
       grafana
       + grafana.withAnonymous(),
   },

-   env:
+   env(cluster)::
      tanka.environment.new(
        name='grafana/' + cluster.name,
        namespace='grafana',
-      apiserver='https://127.0.1.1:6443',
+      apiserver=cluster.apiserver,
      )
      + tanka.environment.withLabels({ cluster: cluster.name })
      + tanka.environment.withData(this.data),

+  envs: {
+    [name]: this.env(meta.clusters[name])
+    for name in std.objectFields(meta.clusters)
+  },
 }
```

这就消除了问题 1，即集群之间的配置漂移。

把 Grafana 加到另一个集群也很简单：

```
 // lib/meta/meta.libsonnet
 {
   clusters: {
     'dev-01': {
       name: 'dev-01',
       status: 'dev',
       apiserver: 'https://127.0.1.1:6443',
     },
+    'dev-02': {
+      name: 'dev-02',
+      status: 'dev',
+      apiserver: 'https://127.0.1.2:6443',
+    },
     'prod-01': {
       name: 'prod-01',
       status: 'prod',
       apiserver: 'https://127.0.2.1:6443',
     },
   },
 }
```

就这样！Grafana 的应用配置和 Tanka 环境都不需要再做任何改动。这缓解了问题 2，即 bootstrap 新的 Tanka 环境。

> 说明：在 Grafana Labs，我们用 [Terraform](https://www.terraform.io/) 创建 Kubernetes 集群。因此 `lib/meta` 里的集群清单是从 Terraform 生成的，进一步减少了手工负担。

下图示意这套「单一数据源扇出到各环境」的结构：

{{< figure src="/images/posts/grafana/698-best-practices-for-consistent-configuration-management-at-scale-with-tanka/01-meta-fanout.svg"
    caption="lib/meta 里的集群与 namespace 是唯一事实来源，inline environment 按它循环展开成每个集群一套环境，新增集群只需改数据源。" >}}

我知道你要说：「但是但是但是……我有一个集群跟别的不一样，那个『漂移』是我故意的！」集群特有的覆盖，直接扩展 `envs` 对象就行：

```
 // environments/grafana/main.jsonnet
 local grafana = import 'github.com/grafana/jsonnet-libs/grafana/grafana.libsonnet';
 local tanka = import 'github.com/grafana/jsonnet-libs/tanka-util/main.libsonnet';
 local meta = import 'meta/meta.libsonnet';

 {
   local this = self,

   data:: {
     grafana:
       grafana
       + grafana.withAnonymous(),
   },

   env(cluster)::
     tanka.environment.new(
       name='grafana/' + cluster.name,
       namespace='grafana',
       apiserver=cluster.apiserver,
     )
     + tanka.environment.withLabels({ cluster: cluster.name })
     + tanka.environment.withData(this.data),

   envs: {
     [name]: this.env(meta.clusters[name])
     for name in std.objectFields(meta.clusters)
+  } + {
+    'prod-01'+: {
+      data+: { grafana+: grafana.withTheme('dark') },
+    },
   },
 }
```

> 💡 **译注**：`'prod-01'+:` 里的 `+:` 是 Jsonnet 的「叠加上写」语法糖，含义是「把右侧对象与原值相加后写回这个字段」，而不是直接覆盖。这就是为什么集群例外不用复制整段配置：你只声明差异，其余仍继承数据源生成的那一份，漂移被限制在你显式写出的键上。

## 给 namespace 留个位置

传统上，namespace 要么手工创建，要么在 Tanka 环境里创建。如果 namespace 是在某个 Tanka 环境里创建的，就有风险：这个 Tanka 环境未必是唯一往该 namespace 里放资源的环境。删掉这个 namespace，可能会连带销毁该 namespace 里的所有资源。

幸运的是，通过 `tk env list` 我们可以拿到所有 Tanka 环境，于是完全可以基于 Tanka 的环境规格来生成 namespace manifest。先生成一个 JSON 数据文件，好在 `lib/meta` 里使用它：

```
tk env list --json environments/ | jq . > lib/meta/raw/environments.json
```

看一下 `lib/meta/raw/environments.json`（已裁剪），注意 `spec.namespace` 的值：

```json
[
  {
    "apiVersion": "tanka.dev/v1alpha1",
    "kind": "Environment",
    "metadata": {
      "name": "grafana",
      "namespace": "environments/grafana/main.jsonnet",
      "labels": { "cluster": "dev-01" }
    },
    "spec": {
      "apiServer": "https://127.0.1.1:6443",
      "namespace": "grafana"
    }
  },
  {
    "apiVersion": "tanka.dev/v1alpha1",
    "kind": "Environment",
    "metadata": {
      "name": "grafana",
      "namespace": "environments/grafana/main.jsonnet",
      "labels": { "cluster": "dev-02" }
    },
    "spec": {
      "apiServer": "https://127.0.1.2:6443",
      "namespace": "grafana"
    }
  },
  {
    "apiVersion": "tanka.dev/v1alpha1",
    "kind": "Environment",
    "metadata": {
      "name": "grafana",
      "namespace": "environments/grafana/main.jsonnet",
      "labels": { "cluster": "prod-01" }
    },
    "spec": {
      "apiServer": "https://127.0.2.1:6443",
      "namespace": "grafana"
    }
  }
]
```

由此可以生成一个 namespace/集群 对的列表：

```
// lib/meta/meta.libsonnet
local envs = import './raw/environments.json';
{
  clusters: {/* ... */ },

  namespaces:
    std.foldr(
      function(env, k) k + (
        {
          [env.spec.namespace]+: {
            clusters+: [env.metadata.labels.cluster],
          },
        }
      ),
      envs,
      {}
    ),
}
```

最终我们可以在一个 Tanka inline environment 里生成 namespace manifest，写法与 Grafana 环境类似：

```
//environments/cluster-resources/main.jsonnet
local k = import 'github.com/grafana/jsonnet-libs/ksonnet-util/kausal.libsonnet';
local tanka = import 'github.com/grafana/jsonnet-libs/tanka-util/main.libsonnet';
local meta = import 'meta/meta.libsonnet';

{
  local this = self,

  data(cluster):: {
    namespaces: {
      [ns]: k.core.v1.namespace.new(ns)
      for ns in std.objectFields(meta.namespaces)
      if std.length(std.find(cluster.name, meta.namespaces[ns].clusters)) > 0
    },
  },

  env(cluster)::
    tanka.environment.new(
      name='cluster-resources/' + cluster.name,
      namespace='namespace',
      apiserver=cluster.apiserver,
    )
    + tanka.environment.withLabels({ cluster: cluster.name })
    + tanka.environment.withData(this.data(cluster)),

  envs: {
    [name]: this.env(meta.clusters[name])
    for name in std.objectFields(meta.clusters)
  },
}
```

下图示意 namespace 这条链路的推导过程：

{{< figure src="/images/posts/grafana/698-best-practices-for-consistent-configuration-management-at-scale-with-tanka/02-namespace-chain.svg"
    caption="tk env list 把环境现状导出成 JSON，经 meta 库反转成 namespace→集群映射，再由 cluster-resources 环境在各集群里创建 namespace。" >}}

现在，如果我们创建了一个带新 namespace 的 Tanka 环境，就更新 `lib/meta/raw/environments.json`，随后那个新 namespace 会被创建出来。只要该集群里还存在使用 `grafana` 这个 namespace 的 Tanka 环境，对应的 namespace manifest 就会一直在。最后，一条 CI 检查会验证 `tk env list --json` 的输出与 raw 文件一致。

## 个人感想

对我来说最大的思维转变，是把我们的 Jsonnet 代码库当成一个「数据库」来看，而不只是 infrastructure-as-code。这个「数据库」里放着非常有价值的信息，让我们能在不同场景（「视图」）中反复复用这些数据，从而避免重复堆数据。

## 总结

- **先把问题分类再动手**：配置漂移、环境 bootstrap、集群 bootstrap 是三件不同的事，需要三种不同粒度的自动化，混在一起做往往只能解决一半。
- **单一数据源是核心**：集群清单收敛到 `lib/meta`（再由 Terraform 生成）之后，新增集群的边际成本从「复制一整套环境」降到「加几行对象字面量」。
- **差异要显式声明**：集群特有的配置用 `+:` 叠加上写，而不是复制整段再改，否则漂移会以「有意为之」的名义重新长回来。
- **namespace 的所有权必须唯一**：让所有环境都不创建 namespace，改由一个专门的 cluster-resources 环境统一渲染，否则删掉任意一个环境都可能连带清空整个 namespace。
- **数据源要能被校验**：`tk env list --json` 与 raw 文件的 CI 比对，是这套方案里最容易被省略、也最容易被省略后反噬的一环。
- **代价**：这套结构要求团队接受「配置是数据，环境是求值结果」的建模方式，Jsonnet 的调试成本会前移到写库阶段。
