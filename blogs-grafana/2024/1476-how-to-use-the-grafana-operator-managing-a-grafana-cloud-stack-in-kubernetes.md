# 如何使用 Grafana Operator：在 Kubernetes 中管理 Grafana Cloud stack

> 原文标题：How to use the Grafana Operator: Managing a Grafana Cloud stack in Kubernetes
> 原文链接：https://grafana.com/blog/how-to-use-the-grafana-operator-managing-a-grafana-cloud-stack-in-kubernetes/
> 发布日期：2024-04-25

---


## 核心要点

- 把一项云服务引入这样的环境，往往意味着引入额外的配置方式，而考虑到现代应用所依赖的云服务数量不断上升，这会变得相当繁琐
- 你的 Grafana Cloud 实例 URL
- 一个用于认证的 service account token
- 在 Kubernetes 上部署应用时，你会习惯于这样一种方式：所有资源都可以通过对 Kubernetes API 的描述来管理
- 无论是 Deployment、Secret、Config，还是整台机器，一切都在某处以代码形式存在

## 导读

在 Kubernetes 上部署应用时，你会习惯于这样一种方式：所有资源都可以通过对 Kubernetes API 的描述来管理。无论是 Deployment、Secret、Config，还是整台机器，一切都在某处以代码形式存在。把一项云服务引入这样的环境，往往意味着引入额外的配置方式，而考虑到现代应用所依赖的云服务数量不断上升，这会变得相当繁琐。（全文分 3 个小节展开。）

---

然而，把 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/?pg=blog&plcmt=body-txt) 与 [Grafana Operator](https://grafana.com/docs/grafana-cloud/developer-resources/infrastructure-as-code/grafana-operator/?pg=blog&plcmt=body-txt) 结合起来，你就能兼得两者之长：既不必自己托管遥测数据而心安，又能把全部配置集中在一处。

Grafana Operator 是一个 Kubernetes operator，帮助你在 Kubernetes 内部管理 Grafana 实例及其资源。本文会展示如何把 Grafana Operator 连接到你的 Grafana Cloud stack，以及如何把 folder、dashboard 与 alert 都配置成 Kubernetes 对象。

## Grafana Operator 入门

要开始在 Grafana Cloud 或自建 Grafana 实例上使用 Grafana Operator，请按以下步骤操作：

### 快速安装

在集群里安装 Grafana Operator 最快的方式是用 Helm。在终端运行以下命令：

```
helm upgrade -i grafana-operator oci://ghcr.io/grafana/helm-charts/grafana-operator --version v5.7.0
```

这条命令用 Helm 从指定仓库拉取最新的 Grafana Operator chart 并安装到集群中。你也可以用上面命令里的 `--version` 属性指定特定版本。如果你想改动某些特定配置，请查看 [Helm chart](https://github.com/grafana-operator/grafana-operator/tree/master/deploy/helm/grafana-operator) 的 `values.yaml`，那里有可定制项。

其他安装方式请参阅我们的 [Grafana Operator 安装文档](https://grafana-operator.github.io/grafana-operator/docs/installation/)。

### 连接到 Grafana Cloud

Grafana Operator 通过 external instance 支持 Grafana Cloud 实例。所谓 external instance，是指并非由该 operator 部署的 Grafana 实例——也就是说，它们不在你的 Kubernetes 环境中运行——但仍应由它来配置。要创建 external instance，你需要：

- 你的 Grafana Cloud 实例 URL
- 一个用于认证的 service account token

#### 创建 service account

要创建 service account，请进入 Grafana 实例 **Administration** 下的 **Service accounts** 页面。

点击右上角的 **Add service account** 按钮，并给 service account 起一个描述性的名字，例如「Grafana Operator in cluster XYZ」。

你分配给该 service account 的 role 会限制 operator 能做什么。如果你不确定选哪个，editor 是个不错的起点，但如果你想配置 data source，还需要追加额外权限。

创建好 service account 后，为它创建一个 token。把这个 token 保存到你选定 namespace 下的一个 Kubernetes Secret 中。

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: grafana-cloud
  namespace: default
type: Opaque
stringData:
  SERVICE_ACCOUNT_TOKEN: glsa_.....
```

#### 创建 external instance

现在我们已经有一个包含认证信息的 Secret，下一步是创建 external instance。它的 YAML 长这样：

```yaml
apiVersion: grafana.integreatly.org/v1beta1
kind: Grafana
metadata:
  name: my-grafana-cloud-stack
  labels:
    instance: "my-grafana-cloud-stack"
spec:
  external:
    url: https://.grafana.net
    apiKey:
      name: grafana-cloud
      key: SERVICE_ACCOUNT_TOKEN
```

在这个资源上设置一个有意义的 label 很重要，因为 label 是用来把资源匹配到实例上的。

把它应用到集群后，你可以通过运行 `kubectl get grafanas` 来验证一切正常：

```
NAME                    STAGE       STAGE STATUS   AGE
my-grafana-cloud-stack  complete    success     4d22h
```

下图示意 operator 如何把 Kubernetes 里的自定义资源同步到云端 Grafana：

```
   Kubernetes cluster                        Grafana Cloud
  ┌───────────────────────────────┐        ┌──────────────────────────┐
  │  ┌─────────────────────────┐  │        │                          │
  │  │ Grafana (external)      │──┼──┐     │  ┌────────────────────┐  │
  │  │  label: instance=...    │  │  │     │  │ folder             │  │
  │  └─────────────────────────┘  │  │     │  ├────────────────────┤  │
  │  ┌─────────────────────────┐  │  │     │  │ dashboard          │  │
  │  │ Secret grafana-cloud    │  │  │ API │  ├────────────────────┤  │
  │  │  SERVICE_ACCOUNT_TOKEN  │──┼──┼────▶│  │ alert rule group   │  │
  │  └─────────────────────────┘  │  │     │  └────────────────────┘  │
  │  ┌─────────────────────────┐  │  │     │                          │
  │  │ GrafanaFolder           │──┼──┤     │  由 operator 持续 reconcile│
  │  │ GrafanaDashboard        │──┼──┘     │                          │
  │  │ GrafanaAlertRuleGroup   │──┘        └──────────────────────────┘
  │  └─────────────────────────┘
  └───────────────────────────────┘
```

所有资源都通过 `instanceSelector` 上的 label 找到目标实例，operator 负责把期望状态持续推送到云端的 Grafana。

## 创建资源

现在 operator 已经知道你的实例了，你可以开始添加资源，包括 folder、dashboard 与 alert rule。

### Folder

Folder 是最容易配置的资源。最简单的形式下，它只需要设置一个名字。

```yaml
apiVersion: grafana.integreatly.org/v1beta1
kind: GrafanaFolder
metadata:
  name: test-folder
spec:
  instanceSelector:
    matchLabels:
      instance: "my-grafana-cloud-stack"
  # If title is not defined, the value will be taken from metadata.name
  title: custom title
```

这会在你的 cloud stack 中创建一个名为「custom title」的顶级 folder。如果你想同时配置多个实例，可以创建更多实例并相应地设置 `instanceSelector`。

### Dashboard

`GrafanaDashboard` 资源看起来与 folder 资源相似。

```yaml
apiVersion: grafana.integreatly.org/v1beta1
kind: GrafanaDashboard
metadata:
  name: grafanadashboard-sample
spec:
  instanceSelector:
    matchLabels:
      instance: "my-grafana-cloud-stack"
  json: >
    {
    "id": null,
    "title": "Simple Dashboard",
    "tags": [],
    "style": "dark",
    "timezone": "browser",
    "editable": true,
    "hideControls": false,
    "graphTooltip": 1,
    "panels": [],
    "time": {
        "from": "now-6h",
        "to": "now"
    },
    "timepicker": {
        "time_options": [],
        "refresh_intervals": []
    },
    "templating": {
        "list": []
    },
    "annotations": {
        "list": []
    },
    "refresh": "5s",
    "schemaVersion": 17,
    "version": 0,
    "links": []
    }
```

在标准场景下，operator 会用自定义资源名来部署并管理 Grafana 中的 folder。`spec.folder` 字段可用于设置自定义的 folder 名。

### Alert rule

Grafana 中的 [alert rule](https://grafana.com/docs/grafana/latest/alerting/fundamentals/alert-rules/?pg=blog&plcmt=body-txt) 深受 [Prometheus rule](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/) 启发。它们被分组到 *alert rule group* 中，每个组有一个名字与评估间隔。alert rule group 和 dashboard 一样存放在 folder 里。由于 alert rule 可能相当复杂，推荐的做法是先在 UI 中构建 alert rule，然后使用 [Modify export](https://grafana.com/docs/grafana/latest/alerting/set-up/provision-alerting-resources/export-alerting-resources/?pg=how-to-use-the-grafana-operator-managing-a-grafana-cloud-stack-in-kubernetes&plcmt=in-text#modify-and-export-alert-rules-without-saving-changes) 功能导出。

如果你想试验这个功能但实例里还没有数据，可以用我们的[演示数据源](https://grafana.com/docs/grafana-cloud/get-started/?pg=how-to-use-the-grafana-operator-managing-a-grafana-cloud-stack-in-kubernetes&plcmt=in-text#install-demo-data-sources-and-dashboards)。

从生成的 YAML 中复制 `rules` 部分，用它来填写 `GrafanaAlertRuleGroup`，如下所示：

```yaml
apiVersion: grafana.integreatly.org/v1beta1
kind: GrafanaAlertRuleGroup
metadata:
  name: temperature-alerts
spec:
  folderRef: 'test-folder'
  instanceSelector:
    matchLabels:
      instance: "my-grafana-cloud-stack"
  interval: "5m"
  rules:
    - uid: cde8n0peq8rnkd
      title: "Something is happening"
      #...
```

你会在 Grafana 实例的 alerting 部分看到自己创建的 alert rule。

## 下一步

在 Kubernetes 内部用 Grafana Operator 做资源管理，可以让 Grafana Cloud 更顺滑地融入你由 Kubernetes 驱动的环境。这种方法还能确保配置管理一致而有效，符合 infrastructure-as-code 原则，从而简化工作流、提升效率。

> 💡 **译注**：Kubernetes operator 的核心是 reconcile 循环：它持续把「集群中声明的期望状态」与「外部系统的实际状态」做对比并修正。所谓 external instance，就是把这个对比的另一端指向集群外的 Grafana——所以 operator 虽然不托管那个实例，却仍然是它配置的唯一来源。

---

## 总结

**关键结论**

- 把一项云服务引入这样的环境，往往意味着引入额外的配置方式，而考虑到现代应用所依赖的云服务数量不断上升，这会变得相当繁琐
- 你的 Grafana Cloud 实例 URL
- 一个用于认证的 service account token

**行文脉络**

- Grafana Operator 入门
- 创建资源
- 下一步

*（本段由正文结构与核心要点自动整理。）*
