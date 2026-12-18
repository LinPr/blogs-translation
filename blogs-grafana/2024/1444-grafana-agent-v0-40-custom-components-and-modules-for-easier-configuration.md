# Grafana Agent v0.40：用自定义组件与模块简化配置

> 原文标题：Grafana Agent v0.40: custom components and modules for easier configuration
> 原文链接：https://grafana.com/blog/grafana-agent-v0-40-custom-components-and-modules-for-easier-configuration/
> 发布日期：2024-03-20

---


## 核心要点

- Grafana Agent v0.40 现已发布
- 随着 Grafana Agent 0.40 的发布，我们带来了全新的模块配置方式！
- 现在，如果你需要添加更多 Kubernetes 服务发现组件，就可以复用 k8s_helpers. 里的组件来做 relabel
- 你可以查看 changelog 了解完整的变更列表，以及我们的升级指南了解破坏性变更，不过我们在下面汇总了本次 Agent 发布的一些亮点
- 为了让 Flow —— Grafana Agent 基于组件的那个版本 —— 更加可定制，我们引入了声明自定义组件的能力

## 导读

[Grafana Agent v0.40](https://github.com/grafana/agent/releases/tag/v0.40.3) 现已发布。（全文分 2 个小节展开。）

---

你可以查看 [changelog](https://github.com/grafana/agent/blob/v0.40.0/CHANGELOG.md) 了解完整的变更列表，以及我们的[升级指南](https://grafana.com/docs/agent/v0.40/flow/release-notes/?pg=blog&plcmt=body-txt)了解破坏性变更，不过我们在下面汇总了本次 Agent 发布的一些亮点。

## 自定义组件（Custom components）

为了让 [Flow](https://grafana.com/blog/2022/09/29/introducing-programmable-pipelines-with-grafana-agent-flow/?pg=grafana-agent-v0-40-custom-components-and-modules-for-easier-configuration&plcmt=in-text) —— Grafana Agent 基于组件的那个版本 —— 更加*可定制*，我们引入了声明[自定义组件](https://grafana.com/docs/agent/latest/flow/concepts/custom_components/?pg=blog&plcmt=body-txt)的能力。自定义组件可以使用已有的组件与标准库，从而让你创建自己的可复用组件。

举个例子，假设你的某个 JSON 文件里有一个 URL，需要在整条 pipeline 里以不同方式复用，你可以这样写：


```
// This component takes a json blob, looks up the "url"
// key, and concatenates "/api/v1/write"
declare "prom_url" {
    argument "json" { }

    export "output" {
        value = format("%s%s", json_path(argument.json.value, ".url")[0], "/api/v1/write")
    }
}

local.file "blob" {
    filename = "/tmp/blob.json"
}

prom_url "example" {
    json = local.file.blob.content
}

// Your pipeline here

prometheus.remote_write "demo" {
    endpoint {
        url = prom_url.example.output
    }
}
```

现在你可以直接引用 `prom_url.example.output`，而不用每次都复制粘贴 `concat(json_path(local.file.blob.content, ".url"), "/api/v1/write")`。

## Modules 2.0

随着 Grafana Agent 0.40 的发布，我们带来了全新的模块配置方式！

自定义组件可以用来减少单个配置文件内部的重复，但如果你想在**多条 pipeline 之间**复用配置，那就该用[模块（modules）](https://grafana.com/docs/agent/latest/flow/concepts/modules/?pg=blog&plcmt=body-txt)了。

设想你在 [Kubernetes 环境](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)里跑一组应用。如果你想统一所有被监控应用与基础设施发送的 label 集合，可以创建一个模块，让这件事变得很简单！

`kubernetes_helper.river`


```
// This component will add the "node" and "example_custom_label"
// labels to all passed-in targets
declare "k8s_node_relabel" {
    argument "write_to" {
        optional = false
    }

    argument "targets" {
        optional = false
    }

    discovery.relabel "add_labels" {
        rule {
            source_labels = ["__meta_kubernetes_node_name"]
            target_label  = "node"
        }

        rule {
            source_labels = ["__meta_kubernetes_node_label_example"]
            target_label  = "example_custom_label"
        }
    }

    export "output" {
        value = discovery.relabel.add_labels.output
    }
}

// This component will add the "namespace", "pod", and "ready" labels
// to all passed-in targets
declare "k8s_pod_relabel" {
    argument "write_to" {
        optional = false
    }

    argument "targets" {
        optional = false
    }

    discovery.relabel "add_labels" {
        rule {
            source_labels = ["__meta_kubernetes_namespace"]
            target_label  = "namespace"
        }

        rule {
            source_labels = ["__meta_kubernetes_pod_name"]
            target_label  = "pod"
        }

        rule {
            source_labels = ["__meta_kubernetes_pod_ready"]
            target_label  = "ready"
        }
    }

    export "output" {
        value = discovery.relabel.add_labels.output
    }
}
```

然后在主配置里，你就可以使用这些预定义好的组件：


```
// Import the helper module under the 'k8s_helpers' namespace
import.file "k8s_helpers" {
    filename = "kubernetes_helper.river"
}

// Set up discovery for pods in our cluster
discovery.kubernetes "pods" {
    role = "pod"

    // Connection config goes here
}

// Apply the standardized relabeling from the k8s_helpers module
k8s_helpers.k8s_pod_relabel "demo" {
    targets = discovery.kubernetes.pods.targets
}

// Scrape the relabeled targets
prometheus.scrape "k8s" {
    targets    = k8s_helpers.k8s_pod_relabel.demo.output
    forward_to = [prometheus.remote_write.cloud.receiver]
}

// Remote write to our Prometheus endpoint
prometheus.remote_write "cloud" {
    endpoint {
        url = "https://prometheus:9090/api/v1/write"
    }
}
```

现在，如果你需要添加更多 Kubernetes 服务发现组件，就可以复用 `k8s_helpers.*` 里的组件来做 relabel。如果你希望远程更新这些配置，可以用 `import.http` 或 `import.git`，Grafana Agent 会轮询模块的变更并自动加载！

下图示意自定义组件与模块在配置复用层级中的位置：

```
        单个 .river 文件                           多个 pipeline / 多个文件
   ┌──────────────────────────────┐        ┌───────────────────────────────────┐
   │  declare "prom_url" { ... }  │        │  kubernetes_helper.river          │
   │  在文件内复用一段逻辑          │        │   declare "k8s_pod_relabel" {...} │
   │  ↓                           │        │   declare "k8s_node_relabel"{...} │
   │  prom_url "example" { ... }  │        │  ↓ import.file / import.http /    │
   └──────────────────────────────┘        │    import.git  → 命名空间 k8s_helpers│
            自定义组件（custom component）   │  ↓                                │
                                           │  k8s_helpers.k8s_pod_relabel "demo"│
                                           └───────────────────────────────────┘
                                                    模块（Modules 2.0）

   复用范围：  文件内  ─────────────────────────────▶  跨文件 / 跨 pipeline
   加载方式：  写死在配置里 ────────────────────────▶  可远程拉取并自动重载
```

一句话区分：`declare` 负责「抽出一个可复用的组件」，`import` 负责「把别人写好的组件装进来」。

> 💡 **译注**：几个要点。第一，Flow 的配置语言叫 **River**，v0.40 这套自定义组件/模块机制后来被完整继承到了 **Grafana Alloy**（Agent 的后继者）中，所以这里学到的写法在 Alloy 里基本通用 —— 只是文件扩展名与部分组件名会有变化。第二，`argument` 声明组件的入参、`export` 声明出参，这是 River 里组件与外界交互的唯一方式；`optional = false` 表示调用方必须传这个参数。第三，模块里那两个 `argument "write_to"` 其实没有在组件体内被使用（示例为了对齐结构保留了它），实际使用时按需声明即可。第四，`import.git` / `import.http` 让配置可以像代码依赖一样被集中管理，但也意味着 Agent 的可信边界扩大到了那个远端仓库 —— 生产环境要控制好该来源的写权限。

和往常一样，我们很想听到你的反馈，欢迎来 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-agent-v0-40-custom-components-and-modules-for-easier-configuration&plcmt=in-text)，或直接看 [Agent 仓库](https://github.com/grafana/agent)。期待你的评论与建议！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- Grafana Agent v0.40 现已发布
- 随着 Grafana Agent 0.40 的发布，我们带来了全新的模块配置方式！
- 现在，如果你需要添加更多 Kubernetes 服务发现组件，就可以复用 k8s_helpers. 里的组件来做 relabel

**行文脉络**

- 自定义组件（Custom components）
- Modules 2.0

*（本段由正文结构与核心要点自动整理。）*
