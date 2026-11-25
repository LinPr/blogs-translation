# 用 Python 上手 Kubernetes

> 原文标题：Get started with Kubernetes (using Python)
> 原文链接：https://kubernetes.io/blog/2019/07/23/get-started-with-kubernetes-using-python/
> 发布日期：2019-07-23
> 原文作者：Jason Haley (independent consultant)

---

## 核心要点

- 最短路径只有三步：`git clone` 示例 Flask 应用 → `docker build` 出镜像 → `kubectl apply` 一份 Service + Deployment 的 YAML。
- 镜像要能被 Kubernetes 用上，关键不在 Dockerfile，而在 Deployment 里那句 `imagePullPolicy: Never`——它告诉 kubelet 只用节点本地已有的镜像。
- Service 用 `type: LoadBalancer` 把集群内的 5000 端口暴露为 `6000`，在 Docker Desktop 上可以直接用 `http://localhost:6000` 访问。
- Deployment 声明 `replicas: 4`，一次起四个 hello-python 容器，副本与负载均衡由 Kubernetes 负责。
- Dockerfile 只有 7 条指令：`FROM python:3.7`、拷代码、`pip install -r requirements.txt`、`EXPOSE 5000`、`CMD` 启动。
- 前置条件只有三样：一个可用的 Kubernetes（文中用 Docker Desktop）、Python 3.7、Git。

## 导读

这是一篇给「知道要上 Kubernetes、但不知道从哪动手」的开发者写的动手教程：同一个 Flask 小应用，先在本地跑起来，再装进 Docker 镜像，最后用一份 YAML 部署到 Kubernetes。文章刻意只保留最小路径，所以每个环节都短，但正因如此，几个容易出错的地方（镜像从哪来、端口怎么对、副本谁管）反而看得更清楚。跟着走一遍之后，你会得到一个能用浏览器访问的四个副本的服务，以及一套可以照搬到自己应用上的 Dockerfile 与 YAML 骨架。

---

你大概已经知道想把自己的应用跑在 Kubernetes 上，但不知道从哪里开始。或者你刚开始上手，但还不清楚自己「不知道什么」。这篇文章会带你走一遍：如何把一个应用容器化，并让它在 Kubernetes 里跑起来。

这篇教程假定你是一名开发者，或者至少对命令行比较熟悉（最好是 bash shell）。

## 我们要做什么

1. 拿到代码并在本地运行应用
2. 创建镜像，并在 Docker 里运行应用
3. 创建 Deployment，并在 Kubernetes 里运行应用

## 前置条件

- 一个 Kubernetes 服务 —— 本文用的是 [Docker Desktop with Kubernetes](https://www.docker.com/products/kubernetes)，你也可以用其中任意一种。完整列表见[入门文档](https://kubernetes.io/docs/setup/)。
- 已安装 [Python 3.7](https://www.python.org/)
- 已安装 [Git](https://git-scm.com/downloads)

## 把应用容器化

这一节你会拿到一些源码、验证它能在本地运行，然后为这个应用创建一个 Docker 镜像。文中所用的示例应用是一个极简的 Flask Web 应用；如果你想在本地测试它，需要装好 Python。否则可以直接跳到「创建 Dockerfile」一节。

### 拿到应用代码

用 git 把仓库克隆到本机：

```
git clone https://github.com/JasonHaley/hello-python.git
```

切换到应用目录：

```
cd hello-python/app
```

这个目录里只有两个文件。如果你看一下 main.py，会看到这个应用只是打印一条 hello 消息。想了解更多 Flask 的内容可以看 [Flask 官网](http://flask.pocoo.org/)。

```
from flask import Flask
app = Flask(__name__)

@app.route("/")
def hello():
    return "Hello from Python!"

if __name__ == "__main__":
    app.run(host='0.0.0.0')
```

requirements.txt 文件里列出了 main.py 所需的包，[pip](https://pip.pypa.io/en/stable/) 会用它来安装 Flask 库。

#### 说明：

当你开始写更复杂的 Python 时，会发现并不总是推荐直接用 `pip install`，你可能更想用 `virtualenv`（或 `pyenv`）把依赖装进一个虚拟环境里。

### 在本地运行

用下面两条命令手工运行安装程序与应用：

```
pip install -r requirements.txt
python main.py
```

这会启动一个托管你的应用的开发用 Web 服务器，打开 http://localhost:5000 就能看到它。因为 5000 是开发服务器的默认端口，我们不需要额外指定。

### 创建 Dockerfile

源码已验证可以工作，容器化的第一步是创建一个 Dockerfile。

在 hello-python/app 目录下，创建名为 Dockerfile 的文件并写入以下内容后保存：

```
FROM python:3.7

RUN mkdir /app
WORKDIR /app
ADD . /app/
RUN pip install -r requirements.txt

EXPOSE 5000
CMD ["python", "/app/main.py"]
```

这个文件是一组 Docker 用来构建镜像的指令。对这个简单的应用来说，Docker 会做这些事：

1. 从 Docker Hub 获取 3.7 版本的官方 [Python 基础镜像](https://hub.docker.com/_/python/)。
2. 在镜像中创建一个名为 app 的目录。
3. 把工作目录设置为这个新建的 app 目录。
4. 把本地目录的内容复制进镜像里的这个新目录。
5. 运行 pip 安装程序（和前面一样），把依赖装进镜像。
6. 告诉 Docker 这个容器监听 5000 端口。
7. 配置容器启动时要执行的命令。

### 创建镜像

在命令行（或 shell）里，于 hello-python/app 目录下用以下命令构建镜像：

```
docker build -f Dockerfile -t hello-python:latest .
```

#### 说明：

这个例子里我用的是 `:latest` 标签，如果你不熟悉它是什么，可以读一下 [Docker: The latest Confusion](https://container-solutions.com/docker-latest-confusion/)。

这会执行上面列出的那七个步骤并生成镜像。要验证镜像已创建，运行：

```
docker image ls
```

应用现在容器化了，这意味着它既能在 Docker 里跑，也能在 Kubernetes 里跑！

## 在 Docker 中运行

在跳进 Kubernetes 之前，先验证它在 Docker 里能工作。运行下面的命令，让 Docker 在容器里跑这个应用，并把它映射到 5001 端口：

```
docker run -p 5001:5000 hello-python
```

现在打开 http://localhost:5001，你应该能看到 “Hello from Python!” 这条消息。

### 更多信息

- [Docker 入门](https://docs.docker.com/get-started/)
- [编写 Dockerfile 的最佳实践](https://docs.docker.com/develop/develop-images/dockerfile_best-practices/)
- [Docker 速查表](https://www.docker.com/sites/default/files/Docker_CheatSheet_08.09.2016_0.pdf)（pdf）

## 在 Kubernetes 中运行

终于可以把应用跑在 Kubernetes 里了。因为这是一个 Web 应用，你要创建一个 service 和一个 deployment。

先确认你的 kubectl 已经配置好。在命令行里输入：

```
kubectl version
```

如果你没看到带 Client 和 Server 版本的回复，就需要[安装](https://kubernetes.io/docs/tasks/tools/install-kubectl/)并配置它。

如果你在 Windows 或 Mac 上运行，确认它使用的是 Docker for Desktop 的 context，运行：

```
kubectl config use-context docker-for-desktop
```

现在你就在和 Kubernetes 打交道了！输入下面的命令可以看到节点：

```
kubectl get nodes
```

接下来让它运行这个应用。创建一个名为 deployment.yaml 的文件，写入以下内容然后保存：

```
apiVersion: v1
kind: Service
metadata:
  name: hello-python-service
spec:
  selector:
    app: hello-python
  ports:
  - protocol: "TCP"
    port: 6000
    targetPort: 5000
  type: LoadBalancer

---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: hello-python
spec:
  selector:
    matchLabels:
      app: hello-python
  replicas: 4
  template:
    metadata:
      labels:
        app: hello-python
    spec:
      containers:
      - name: hello-python
        image: hello-python:latest
        imagePullPolicy: Never
        ports:
        - containerPort: 5000
```

这个 YAML 文件就是给 Kubernetes 的说明书，说明你想让什么跑起来。它在告诉 Kubernetes 以下几件事：

- 你想要一个负载均衡的 service，暴露 6000 端口
- 你想要四个 hello-python 容器实例在运行

用 kubectl 把这个 YAML 文件发给 Kubernetes，运行：

```
kubectl apply -f deployment.yaml
```

执行下面的命令就能看到 Pod 在运行：

```
kubectl get pods
```

现在打开 http://localhost:6000，你应该能看到 “Hello from Python!” 这条消息。

就这样！应用现在跑在 Kubernetes 里了！

下图把这条链路串起来：镜像只在本地构建过一次，Kubernetes 那边靠 `imagePullPolicy: Never` 直接复用，Service 再把四个副本暴露成一个端口。

{{< figure src="/images/posts/kubernetes/294-get-started-with-kubernetes-using-python/01-build-and-run.svg"
    caption="从源码到可访问服务的链路：`docker build` 产出本地镜像，Deployment 起四个副本并复用本地镜像，Service 把集群内 5000 端口映射为外部可见的 6000。" >}}

### 更多信息

- [Kubernetes 基础](https://azure.microsoft.com/en-us/topic/kubernetes/)
- [kubectl 速查表](https://kubernetes.io/docs/reference/kubectl/cheatsheet/)
- [写给 Docker 用户的 kubectl](https://kubernetes.io/docs/reference/kubectl/docker-cli-to-kubectl/)

> 💡 **译注**：`imagePullPolicy: Never` 是这份 YAML 里最容易被忽略、但也最容易失败的一行。镜像 `hello-python:latest` 只在你这台机器的 Docker daemon 里构建过，没有推到任何 registry；而 Kubernetes 对 `:latest` 标签的默认拉取策略是 `Always`，于是 kubelet 会真的去 Docker Hub 找一个叫 `hello-python` 的镜像，结果是 `ErrImagePull` / `ImagePullBackOff`。写成 `Never` 等于告诉 kubelet「别去远端找，本地就有」——这也说明了本地单机集群（Docker Desktop、kind、minikube）与生产集群的根本差异：前者的节点与你的构建环境是同一台机器，后者不是，所以生产上必须有一个可达的 registry。

## 小结

在这次走查里，我们把一个应用容器化，并让它在 Docker 与 Kubernetes 里跑了起来。这个简单的应用只是触及了可能性（以及你需要学习的东西）的表面。

### 下一步

如果你刚刚入门，而且这次走查对你有帮助，那么下面这些资源可以作为进一步扩展 Kubernetes 知识的下一步：

- [微服务、Docker 与 Kubernetes 入门](https://www.youtube.com/watch?v=1xo-0gCVhTU) —— James Quigley 的 55 分钟视频
  - 这是个很好的起点，因为它提供的信息比我能在这里写的更多。
- [用 Docker 和 Kubernetes 容器化你的应用](https://github.com/PacktPublishing/Containerize-your-Apps-with-Docker-and-Kubernetes) —— Dr Gabriel N Schenker 的免费电子书
  - 这是我最喜欢的 Docker 与 Kubernetes 书。
- [Kubernetes 学习路径：50 天从零到精通](https://aka.ms/LearnKubernetes) —— 在微软的站点上
  - 这是一份 10 页的 pdf，里面有大量视频（Brendan Burns 出镜）、文档站点链接，以及一个非常好的 Azure Kubernetes Service 工作坊。

## 如何在 Docker Desktop 中启用 Kubernetes

装好 Docker Desktop 之后，打开 Settings：

在左侧选择 **Kubernetes** 菜单项，确认 **Enable Kubernetes** 已被勾选。如果没有，**勾上它**，然后点击右下角的 **Apply** 按钮。

## 总结

- **最短路径只有三步**：`git clone` → `docker build` → `kubectl apply`，其余都是解释这三步为什么这么写。
- **镜像是本地构建、本地使用**：`imagePullPolicy: Never` 让 kubelet 复用节点上已有镜像，所以这套流程在 Docker Desktop 上开箱可用，但换成远程集群就必须推 registry。
- **Service 与 Deployment 各管一件事**：Service 负责「怎么被访问」（`port: 6000` → `targetPort: 5000`，`type: LoadBalancer`），Deployment 负责「跑几个、怎么调度」（`replicas: 4` 加 label selector）。
- **`targetPort` 和 `containerPort` 必须对得上**：容器里 Flask 监听 5000，Service 的 `targetPort` 也必须是 5000；改错这一处，页面就只是打不开，不会有明显的报错。
- **selector 是 Service 与 Pod 之间唯一的连接**：`Service.spec.selector.app` 与 Pod 模板的 `labels.app` 必须一致；而 Deployment 的 `spec.selector.matchLabels` 在 `apps/v1` 里既必填、创建后又不可改，所以这几处要在第一次 apply 之前就对好。
- **一句话**：把应用搬上 Kubernetes 的难点不在 YAML 写多少行，而在「镜像从哪来、端口怎么对、谁来保证副本数」这三件事各自归谁管。
