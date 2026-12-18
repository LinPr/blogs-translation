# 用 Tanka 和 prometheus-ksonnet 库简化监控搭建

> 原文标题：Monitoring Setup Made Simple with Tanka and the Prometheus-Ksonnet Library
> 原文链接：https://grafana.com/blog/monitoring-setup-made-simple-with-tanka-and-the-prometheus-ksonnet-library/
> 发布日期：2020-02-11

---

## 核心要点

- 开源库 `prometheus-ksonnet` 一次装齐 Prometheus、Grafana、node-exporter，并顺带装上 kubernetes-mixin 提供的 Kubernetes 最佳实践看板与告警。
- 整套栈用 Jsonnet 描述，只改 `main.jsonnet` 里的 `namespace` 与 `cluster_name` 两个字段就能落地，不需要手写任何 YAML。
- 依赖由 jsonnet-bundler 以 Git 仓库为单位拉取（`jb install https://github.com/grafana/jsonnet-libs/prometheus-ksonnet`），库可以锁定在某个 commit 上复现。
- `tk env set --server-from-context` 把环境绑定到某个 KubeConfig context，`tk apply` 一条命令下发全部资源。
- 没有现成集群时可用 k3d 在 Docker 里起一个精简（但完整）的 Kubernetes 试跑，不必先准备真实集群。
- 装完后 `kubectl port-forward deploy/nginx 8080:80` 打开 `http://localhost:8080`，首页汇总了本地 Grafana 与 Prometheus 的入口。

## 导读

这篇是 Tanka 系列的第二篇，回答的是「Jsonnet 到底能帮我省多少事」——上一篇讲原理，这一篇直接给可复制的命令序列。结论是：监控栈这种高度模板化的东西，最适合用「共享库 + 少量参数」的方式安装，而不是把 Helm chart 的 values 改到面目全非。读完你会拿到一条从装 Tanka、拉库、写一小段 jsonnet 到 `tk apply` 的完整路径，也能理解为什么 prometheus-ksonnet 能顺手把告警规则和看板一起塞进集群。

---

正如[上一篇博文](https://grafana.com/blog/2020/01/09/introducing-tanka-our-way-of-deploying-to-kubernetes/#模板来救场等等什么)里提到的，在 Grafana Labs，我们大量使用 [Tanka](https://tanka.dev/) 和 Jsonnet 语言来管理 Kubernetes 基础设施。

用 Jsonnet 的好处之一是它让跨公司的协作可以很深：你写好的库别人能直接 `import` 复用，而不用对着文档重抄一遍 YAML。

举个例子，开源库 [`prometheus-ksonnet`](https://github.com/grafana/jsonnet-libs/tree/master/prometheus-ksonnet) 可以同时装上 [Prometheus](https://grafana.com/oss/prometheus/) 和 Grafana。装的过程中它还会顺带装上 [kubernetes-mixin](https://github.com/kubernetes-monitoring/kubernetes-mixin)，后者带来一整套监控 Kubernetes 资源的最佳实践看板与告警。同时，要追加应用自己专属的 Prometheus 配置和 Grafana 看板也很容易。

想看如何用它以编程方式生成看板，可以参考[这个例子](https://github.com/kubernetes-monitoring/kubernetes-mixin/blob/master/dashboards/apiserver.libsonnet)。

这篇博文会讲清让 `prometheus-ksonnet` 跑起来需要哪几步。

## 开始之前

我们的前提是：你已经有一个运行中的 Kubernetes 集群，装好了 `kubectl`，并且它已正确连接到集群、完成认证。下面你需要提供一个可以往里装资源的 KubeConfig context 名字。

如果手头没有集群，可以试试 [k3d](https://github.com/rancher/k3d/releases/tag/v1.6.0)，它能在 Docker 里跑一个完整（但做了裁剪）的 Kubernetes 集群。装好 `k3d` 之后，用下面的命令起一个集群：

```
k3d create --name tanka-demo
export KUBECONFIG="$(k3d get-kubeconfig --name tanka-demo)"
```

之后在下面的步骤里，把 `tanka-demo` 当作你的 KubeConfig context。

## 分步操作

第一步，下载并安装 [Tanka](https://github.com/grafana/tanka/releases)。Tanka 是我们跟 Kubernetes 打交道的入口。

接着下载并安装 [Jsonnet Bundler](https://github.com/jsonnet-bundler/jsonnet-bundler/releases)。它负责把通过 Git/GitHub 分享的 jsonnet「包」拉下来。

要安装 `prometheus-ksonnet`，执行下面这些命令，并把 `<my-kubernetes-context>` 换成你上面选定的那个 context：

```
mkdir tanka
cd tanka
tk init
tk env set environments/default --server-from-context
jb install https://github.com/grafana/jsonnet-libs/prometheus-ksonnet
```

> 💡 **译注**：`jb install` 会把库落到 `vendor/` 目录，并把 commit SHA 记进 `jsonnetfile.lock.json`。这正是 Jsonnet 生态相比 Helm 的关键差异：所谓「包管理」就是对 Git 仓库某一次提交的引用，没有仓库服务器、没有 chart 打包格式，升级和回滚都是改一行 lock 里的哈希，所以同一份代码在任何机器上求值出来的结果完全一致。

接下来编辑 `environments/default/main.jsonnet`，把原有内容替换成：

```
local prometheus = import 'prometheus-ksonnet/prometheus-ksonnet.libsonnet';

prometheus {
  _config+:: {
    namespace: "default",
    cluster_name: "grafana",
  },
}
```

然后运行：

```
tk apply environments/default
```

之后就能看着 Grafana / Prometheus / NodeExporter / 看板陆续出现在集群里（例如用 `kubectl get pods` 观察）。

![prometheus-ksonnet 的求值扇出：`main.jsonnet` 里借 `_config+::` 覆盖两个字段，一次 apply 就产出 Prometheus、Grafana、node-exporter 与 kubernetes-mixin 的看板告警。](/images/posts/grafana/345-monitoring-setup-made-simple-with-tanka-and-the-prometheus-ksonnet-library/01-library-fanout.svg)

等 pod 都跑起来，用这条命令把服务暴露出来：

```
kubectl port-forward deploy/nginx 8080:80
```

然后访问 <http://localhost:8080>。你会看到一个简单的页面，上面给出了本地 Grafana 和本地 Prometheus 实例的链接。

## 了解更多

想看 Grafana 以及这套安装生成的看板实际长什么样，可以看 Grafana Labs 与 Oracle 合办的[这期网络研讨会](https://go.oracle.com/LP=86919)。

上手试试，然后告诉我们你的想法。后续还有一篇博文，讲如何用这套安装把指标推送到 Grafana Cloud，敬请期待。

---

## 总结

- **`prometheus-ksonnet` 是「一份 jsonnet = 一套监控栈」**：Prometheus、Grafana、node-exporter 以及 kubernetes-mixin 的看板与告警都由同一次求值产出，版本天然对齐，不会出现 chart 版本错配。
- **参数面极小是设计意图，也是边界**：示例里只覆盖 `namespace` 和 `cluster_name`，想改抓取目标、保留时长、存储大小得继续往 `_config+::` 里加字段；这种「库优先、参数其次」的模型在需要深度定制时会比手写 YAML 更难查。
- **`_config+::` 的 `+:` 不能省**：它表示对父级隐藏字段做深合并，写成 `_config::` 会把库里的默认配置整个覆盖掉。
- **可复现性来自 lock 文件**：`jsonnetfile.lock.json` 钉住每个库的 commit，`jb update` 才是显式升级动作，别在生产环境随手跑。
- 一句话：如果你已经接受 Jsonnet，这条命令序列就能给出一个能看、能告警的 Kubernetes 监控起点。
