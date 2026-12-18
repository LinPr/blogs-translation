# Grafana Tanka 新特性：不改动 Helm chart 也能定制它

> 原文标题：New in Grafana Tanka: Customize Helm charts without modifying them
> 原文链接：https://grafana.com/blog/new-in-grafana-tanka-customize-helm-charts-without-modifying-them/
> 发布日期：2020-10-09

---

## 核心要点

- Tanka v0.12 起原生支持 Helm：可以把 chart 渲染成普通的 JSON 对象，再用 Jsonnet 覆写其中任意字段。
- 关键差别在语言层：Helm 是文本替换式模板引擎，不理解自己改的数据；Jsonnet 是 JSON 的超集，因此能做 deep merging。
- chart 必须先 vendor 到本地：`tk tool charts init` 加 `tk tool charts add stable/mysql@1.6.7`。
- 用 `helm.template("mysql", "./charts/mysql", {...})` 加载 chart，`values` 可以直接从 Jsonnet 传入。
- 覆写用 `+:` 语法（如 `deployment_mysql+: { spec+: { template+: { metadata+: { annotations+: {...} }}}}`），只 patch 目标字段，不动上游 chart。
- 好处是彻底绕开「为一个字段提 PR、等维护者合并」的循环，也不用长期维护 fork。

## 导读

这篇讲的是一个具体的痛点：Helm chart 上手极快，但一旦你需要改的字段不在作者预设的 Values 里，就只剩提 PR、维护 fork 或者放弃三条路。Tanka v0.12 给出的答案是「把 chart 变成 Jsonnet 对象」——先用 `tk tool charts` 把 chart vendor 到本地，再用 `helm.template()` 渲染成 JSON，最后用 Jsonnet 的 deep merge 语法 patch 任意字段。文章按四步走完整演示了一遍 MySQL chart 的例子，从 `tk init` 到给 Deployment 加上 `prometheus.io/scrape: true` 注解。读完你能直接在自己的环境里复现这条流程，也能判断什么情况下该用 values、什么情况下该用覆写。

---

Helm chart 很棒。它们把大量应用的高质量、开箱即用的运行时配置，和一个极其顺滑的上手体验结合在了一起。

在 Kubernetes 上装一套生产可用的 Grafana 或 Loki，真的没有比 `helm install` 更快的办法了。

不幸的是，Helm chart 也可能[极其不灵活](https://grafana.com/blog/2020/01/09/introducing-tanka-our-way-of-deploying-to-kubernetes/#templates-to-the-rescue--wait-what)。

## 定制意味着改动

在 Helm 里，定制 chart 的产出是通过 [Values](https://helm.sh/docs/chart_template_guide/values_files/) 完成的。

然而，chart 作者天然无法预测用户可能想设置的每一个属性。这给双方都带来挫败感和额外工作：用户要花时间提 PR，维护者要花时间评审。

而如果你遇到的边缘场景只对你自己组织有好处，你的 PR 可能根本不会被合并。维护 fork 并让它紧跟上游，就更费时间了。

## 关键在语言

2020 年初，我们[发布了 Grafana Tanka](https://grafana.com/blog/2020/01/09/introducing-tanka-our-way-of-deploying-to-kubernetes/)，想给 Kubernetes 配置管理吹进一点新风。我们与众不同的地方在于采用了一门截然不同的语言——[Jsonnet](https://jsonnet.org)。

Helm 的核心是一个模板引擎，它做的事情字面上就是在文本文件里替换字符。代价是，这个引擎并不完整理解它所修改的数据的语义。

相比之下，Jsonnet 是 JSON 的超集，所以它做的恰好就是理解数据本身。对实际数据及其表示有清晰的认知，才能支撑起高级特性，最典型的就是[深度合并（deep merging）](https://tanka.dev/jsonnet/overview#merging)。于是，你不再需要在上游定义里埋下无数个注入点，而是可以直接把自己那份覆写混进去。

> 💡 **译注**：这段是整篇文章的技术支点。「文本替换」和「理解结构」的差别，在你想改的字段是列表或嵌套 map 时会立刻暴露：Helm 的 Values 只能整体替换一个列表（`values.yaml` 里写什么就是什么），而 Jsonnet 的 `+:` 可以只 patch 到 `spec.template.metadata.annotations` 这一层，其余字段原样保留。更关键的是，一旦上游 chart 升级、结构调整，文本替换式的覆写会静默失效或错位，而 deep merge 会在合并时就暴露冲突——这是可维护性的差别，不只是写法上的优雅。

## 两全其美

如果两者能一起用，岂不是很好？把 Helm 极其丰富的生态与 Tanka 的强大能力结合起来？

事实证明，现在可以了！刚发布的 Tanka 包含了 [Helm 支持](https://tanka.dev/helm)，让你把 Helm chart 加载进 Jsonnet，并把它们当作普通的 JSON 对象来处理。

### 1. 初始化项目

> 请先按 <https://tanka.dev/install> 的步骤安装 `tk`、`jb` 和 `helm`。要用上 Helm 支持，至少需要 Tanka v0.12。

要用 Tanka，先得初始化一个项目。这部分在[教程](https://tanka.dev/tutorial/overview)里有更详细的说明。

```
$ tk init # 新建项目
$ jb install github.com/grafana/jsonnet-libs/helm-util # 安装我们的 Helm 库
$ cd ./environments/default # 进入默认环境
```

### 2. 准备 Helm chart

我们准备用 [MySQL chart](https://github.com/helm/charts/tree/master/stable/mysql)。Tanka [要求 chart 先 vendor 到本地](https://tanka.dev/helm#vendoring-helm-charts)：

```
$ tk tool charts init
$ tk tool charts add stable/mysql@1.6.7
```

### 3. 在 Jsonnet 里使用

接下来，编辑 `environments/default` 下的 `main.jsonnet`，加入以下内容：

```
local helm = (import "github.com/grafana/jsonnet-libs/helm-util/helm.libsonnet").new(std.thisFile);

{
  mysql: helm.template("mysql", "./charts/mysql", {
    namespace: "databases",
    values: {
      persistence: { size: "4Gi" }
    }
  })
}
```

现在运行 `tk show .` 就会输出构成 `mysql` chart 的全部 YAML 资源。

如你所见，`values` 可以直接从 Jsonnet 传进去。

### 4. 覆写字段

我们之所以走到这一步，是为了改那些 values 覆盖不到的字段。这很直接。

假设我们想给名为 `mysql` 的 `Deployment` 加上 `prometheus.io/scrape: true` 注解：

```
local helm = (import "github.com/grafana/jsonnet-libs/helm-util/helm.libsonnet").new(std.thisFile);

{
  mysql: helm.template("mysql", "./charts/mysql", {
    namespace: "databases",
    values: {
      persistence: { size: "4Gi" }
    }
  }) + {
    deployment_mysql+: {
      spec+: { template+: { metadata+: {
        annotations+: {
          "prometheus.io/scrape": "true"
        }
      }}}
    }
  }
}
```

就这么简单，而且对任何字段都有效！

![Tanka 的 Helm 支持：chart 先 vendor 到本地，由 helm.template() 渲染成 JSON 对象，再由 Jsonnet 的 +: 深合并把自定义字段叠加上去，全程不修改上游 chart。](/images/posts/grafana/519-new-in-grafana-tanka-customize-helm-charts-without-modifying-them/01-helm-jsonnet.svg)

## 收尾

[Grafana Tanka](https://grafana.com/oss/tanka) 在 [GitHub](https://github.com/grafana/tanka) 上开源。今天就跟着[教程](https://tanka.dev/tutorial/overview)上手，把你的 Kubernetes 配置提升一个档次！

---

## 总结

- **先判断该用 values 还是覆写**：chart 作者已经暴露的字段，用 `values` 传最稳妥；只有 values 覆盖不到的字段才值得动用 `+: deep merge`，否则你会把上游的演进空间锁死。
- **vendor 是硬前提**：`tk tool charts add` 把 chart 落到本地 `charts/` 目录，渲染时不再访问网络，也让 chart 版本在 git 里可审计——但意味着升级 chart 是一次显式的版本号变更。
- **deep merge 的边界**：`+:` 只做合并，不做删除。想去掉上游的某个字段，Jsonnet 需要显式的 `field: null` 或覆盖为空值，这跟 Helm 模板里的条件判断是两套思路。
- **不必再维护 fork**：所有自定义都留在你自己的 Jsonnet 仓库里，上游 chart 可以跟着版本走，这是这套方案最实际的价值。
- **版本门槛**：Helm 支持从 Tanka v0.12 起才有，`tk`、`jb`、`helm` 三件套都要装好。
- 一句话：Tanka 让 Helm chart 从「只能按作者预留的口子定制」变成「可以把渲染结果当数据结构随便改」。
