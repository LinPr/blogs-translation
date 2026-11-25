# Draft：让 Kubernetes 上的容器开发变简单

> 原文标题：Draft: Kubernetes container development made easy
> 原文链接：https://kubernetes.io/blog/2017/05/draft-kubernetes-container-development/
> 发布日期：2017-05-31
> 原文作者：Brendan Burns（Microsoft Azure）

---

## 核心要点

- Draft 是 Microsoft 收购 Deis 后推出的开源项目：一条 `draft create` 从源码自动生成 Dockerfile、Helm Chart 和 draft.toml，把「第一次容器化」的脚手架补齐。
- 它的重点不是脚手架而是内循环：笔记本上的 draft 守护进程持续同步代码，集群内的 draftd 自动构建镜像并触发 `helm upgrade`，改完文件无需任何手动命令。
- `draft up` 一条命令串起五步——读 draft.toml、把 chart/ 与应用目录打成两个 tarball、上传给 draftd、构建并推送镜像、让 Helm 安装 chart。
- `watch = true` 时本地变更即自动重新部署；Helm release 已存在时自动从 `helm install` 切换为 `helm upgrade`，不会因重复安装失败。
- Draft 当时仍处早期：默认模板只覆盖 `python:onbuild` 这类基础配置，但团队可以自带模板定制脚手架，因此它天生是可扩展的。

## 导读

这篇是 Draft 的发布公告，作者是 Kubernetes 联合创始人之一 Brendan Burns，背景是 Microsoft 一个月前收购 Deis。文章要回答的问题是：Kubernetes 已经解决了「大规模部署和管理应用」，为什么「开发一个新应用」还是这么难。Draft 的答案是两段式——先用 `draft create` 生成 Dockerfile、Helm chart 和 draft.toml，再用 `draft up` 把改动一路推到集群里，并把反复构建部署的「内循环」自动化。文中给出了一个从 `cd examples/python` 到修改代码自动升级的完整走查，读完你能看清 2017 年「云原生开发体验」的原型长什么样，也能理解它为什么最终没有成为主流工作流。

---

大约一个月前，Microsoft 宣布收购 Deis，以扩充我们在容器与 Kubernetes 方面的专业能力。今天，我很高兴宣布一个源自这支刚刚扩充的 Azure 团队的新开源项目：Draft。

如今，Kubernetes 在规模化部署和管理应用方面的优势已经广为人知。但为一个新应用搭建 Kubernetes 开发流程仍然太难了；如果你刚接触容器、Kubernetes 或云应用开发，那就更难。

Draft 正是为此而生。顾名思义，它是一款帮助你迈出「初稿」的工具——让一个容器化应用跑在 Kubernetes 上。第一次运行 draft 工具时，它会自动发现你正在开发的代码，并生成支撑应用容器化所需的脚手架。借助启发式规则和一系列预定义的项目模板，draft 会为你生成一个初始的 Dockerfile 把应用容器化，同时生成一个 Helm Chart，让应用能够被部署到 Kubernetes 集群并持续维护。团队甚至可以自带 draft 项目模板，定制工具生成的脚手架。

但 draft 的价值不止于生成几个脚手架文件。draft 还会在你的既有 Kubernetes 集群里部署一个服务端，它与笔记本上的代码自动保持同步。每当你修改应用，笔记本上的 draft 守护进程就会把代码同步给 Kubernetes 里的 draft 服务端，随后自动构建并部署新容器，全程无需用户操作。Draft 为云端开发带来了「内循环」（inner loop）体验。

当然，按如今所有基础设施软件的惯例，Draft 以开源项目形式提供，而且它自身也还处于「draft」（草稿）状态 :) 我们热切邀请社区今天就来把玩 draft，我们认为它相当酷，即使还只是早期形态。但我们更期待看到围绕 draft 生长出一个社区，让它对所有在 Kubernetes 上开发容器化应用的开发者都更强大。

为了让你感受 draft 能做什么，这里给出一个例子，摘自 [GitHub 仓库](https://github.com/Azure/draft)中的 [Getting Started](https://github.com/Azure/draft/blob/master/docs/getting-started.md) 页面。

[examples 目录](https://github.com/Azure/draft/blob/master/examples)里包含多个示例应用。本次演示我们使用 [python 示例应用](https://github.com/Azure/draft/tree/master/examples/example-python)，它借助 [Flask](http://flask.pocoo.org/) 提供一个极简的 Hello World Web 服务器。

```
$ cd examples/python
```

**Draft Create**

我们需要一些「脚手架」来把应用部署进 [Kubernetes](https://kubernetes.io/) 集群。用 `draft create`，Draft 可以生成 [Helm](https://github.com/kubernetes/helm) chart、Dockerfile 以及 draft.toml：

```
$ draft create

--> Python app detected

--> Ready to sail

$ ls

Dockerfile  app.py  chart/  draft.toml  requirements.txt
```

Draft 生成的 chart/ 与 Dockerfile 资产默认是一份基础 Python 配置。这个 Dockerfile 使用 [python:onbuild 镜像](https://hub.docker.com/_/python/)，它会安装 requirements.txt 里的依赖，并把当前目录复制到 /usr/src/app。为了与 chart/values.yaml 中的 service 配置对齐，这个 Dockerfile 从容器暴露 80 端口。

draft.toml 文件包含应用的基本配置，比如名称、部署到哪个 namespace，以及本地文件变化时是否自动部署。

```
$ cat draft.toml
[environments]
 [environments.development]
   name = "tufted-lamb"
   namespace = "default"
   watch = true
   watch_delay = 2
```

**Draft Up**

现在可以把 app.py 部署到 Kubernetes 集群了。

Draft 用一条 `draft up` 命令完成这些任务：

- 从 draft.toml 读取配置
- 把 chart/ 目录和应用目录压缩成两个独立的 tarball
- 把这两个 tarball 上传给服务端组件 draftd
- draftd 随后构建 docker 镜像，并把镜像推送到 registry
- draftd 指示 helm 安装 Helm chart，引用刚构建出的 Docker registry 镜像

由于 watch 选项设为 true，我们可以让它跑在后台，之后再继续改代码……

```
$ draft up
--> Building Dockerfile
Step 1 : FROM python:onbuild
onbuild: Pulling from library/python
...
Successfully built 38f35b50162c
--> Pushing docker.io/microsoft/tufted-lamb:5a3c633ae76c9bdb81b55f5d4a783398bf00658e
The push refers to a repository [docker.io/microsoft/tufted-lamb]
...
5a3c633ae76c9bdb81b55f5d4a783398bf00658e: digest: sha256:9d9e9fdb8ee3139dd77a110fa2d2b87573c3ff5ec9c045db6009009d1c9ebf5b size: 16384
--> Deploying to Kubernetes
   Release "tufted-lamb" does not exist. Installing it now.
--> Status: DEPLOYED
--> Notes:
    1. Get the application URL by running these commands:
    NOTE: It may take a few minutes for the LoadBalancer IP to be available.
          You can watch the status of by running 'kubectl get svc -w tufted-lamb-tufted-lamb'
 export SERVICE_IP=$(kubectl get svc --namespace default tufted-lamb-tufted-lamb -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
 echo http://$SERVICE_IP:80

Watching local files for changes...
```

下图是这条内循环的链路——左侧是笔记本，右侧是集群：

{{< figure src="/images/posts/kubernetes/155-draft-kubernetes-container-development/01-inner-loop.svg" caption="Draft 的内循环：本地 draft 守护进程监听文件变更并把代码打包上传，集群内的 draftd 负责 docker build、push 与 helm install/upgrade；用户唯一要做的动作是改文件。" >}}

> 💡 **译注**：这里之所以选择 Helm Chart 而不是直接下发裸 YAML，是因为 Draft 的核心动作是「反复重新部署同一个应用」。Helm 用 release 名把一组资源作为一个整体管理，第二次推送时 `helm install` 会因 release 已存在而失败，必须切换到 `helm upgrade`——Draft 正是替用户做了这个判断。如果换成裸 `kubectl apply`，就没有 release 这一层，也就没有「升级」语义，回滚和复用都更难。

**Interact with the Deployed App**

利用部署成功后输出里的那段便捷命令，我们现在可以访问应用了。注意 Kubernetes 配置负载均衡器可能要花几分钟，请耐心等待！

```
$ export SERVICE_IP=$(kubectl get svc --namespace default tufted-lamb-tufted-lamb -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
$ curl http://$SERVICE_IP
```

当我们 curl 这个应用时，就能看到它真的跑起来了！一句漂亮的「Hello World!」迎面而来。

**Update the App**

现在我们把 app.py 里输出的「Hello, World!」改成「Hello, Draft!」：

```
$ cat <<EOF > app.py
from flask import Flask

app = Flask(__name__)

@app.route("/")
def hello():
   return "Hello, Draft!\n"

if __name__ == "__main__":
   app.run(host='0.0.0.0', port=8080)
EOF
```

**Draft Up(grade)**

这时如果去看最初执行 `draft up` 的那个终端，Draft 会注意到本地发生了变更，于是再次调用 `draft up`。Draft 随后判断该 Helm release 已经存在，因此会执行 `helm upgrade`，而不是再尝试一次 `helm install`：

```
--> Building Dockerfile
Step 1 : FROM python:onbuild
...
Successfully built 9c90b0445146
--> Pushing docker.io/microsoft/tufted-lamb:f031eb675112e2c942369a10815850a0b8bf190e
The push refers to a repository [docker.io/microsoft/tufted-lamb]
...
--> Deploying to Kubernetes
--> Status: DEPLOYED
--> Notes:
    1. Get the application URL by running these commands:
    NOTE: It may take a few minutes for the LoadBalancer IP to be available.
          You can watch the status of by running 'kubectl get svc -w tufted-lamb-tufted-lamb'
 export SERVICE_IP=$(kubectl get svc --namespace default tufted-lamb-tufted-lamb -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
 echo http://$SERVICE_IP:80
```

现在再 curl `http://$SERVICE_IP`，我们的第一个应用已经通过 Draft 部署并更新到 Kubernetes 集群了！

希望这能让你感受到 Draft 能为 Kubernetes 开发流程带来哪些简化。祝你 drafting 愉快！

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)
- 关注 Twitter [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目

---

## 总结

- Draft 真正卖的不是「生成 Dockerfile」，而是把「改代码 → 构建 → 部署」这段内循环压到零命令：`draft up` 之后你只需要保存文件。
- 它的分工很清晰：笔记本身侧的 daemon 只负责发现变更与打包上传，所有构建和部署都在集群内的 draftd 完成，因此本地不需要 docker、helm、kubectl 的完整环境。
- Helm Chart 在其中的角色不只是打包，更是「可重复升级」的前提：有 release 才能区分初次安装与后续升级，这也是它没走裸 YAML 路线的原因。
- 代价是每个集群要额外常驻 draftd，且默认模板只覆盖少数语言/框架；自定义模板虽然开放，但要团队自己维护。
- 放到今天看，这条路线的后继者是 Skaffold、Tilt、Telepresence、Garden 一类工具，思路一致——把构建放回集群，把反馈延迟压到秒级；差异在于它们不再同时承担「首次脚手架生成」的职责。
