# 用 Helm 在 Kubernetes 上部署一个微服务应用

> 原文标题：Deploying a microservices application using Helm on Kubernetes
> 原文链接：https://www.cncf.io/blog/2024/08/09/deploying-a-microservices-application-using-helm-on-kubernetes/
> 发布日期：2024-08-09
> 原文作者：Syed Asad Raza

---

## 核心要点

- `helm create <name>` 一次性生成 chart 目录骨架（`Chart.yaml`、`values.yaml`、`templates/` 全套 Deployment/Service/Ingress 模板），改造 `templates/` 里的模板比从零写 YAML 快得多。
- 模板里统一用 `{{ .Release.Name }}` 拼资源名，同一个 chart 就能 `helm install backend` / `helm install frontend` 各装一份，互不冲撞。
- `helm install` 的本质是把模板渲染成普通 YAML 清单再交给 API Server，所以 `helm list` / `helm get manifest` 能反查集群里到底提交了什么。
- 镜像名写成 `backend-service`（不带 tag、不带仓库前缀）意味着默认 `latest` + `imagePullPolicy: IfNotPresent`，在 minikube 里靠本机 Docker 守护进程直接命中，换到真实集群会踩坑。
- 外部访问需要两步：`minikube addons enable ingress` 打开 Ingress Controller，再写一条按 `host` 匹配的 Ingress 规则，最后把 `<minikube ip> frontend.local` 写进 `/etc/hosts`。
- 示例里前后端各 2 副本，服务间用 ClusterIP Service 的 80 端口通信，`targetPort` 分别指向 3000（Node.js）与 80（nginx）。

## 导读

这是一篇偏实操的入门教程：用两个极简服务（一个 nginx 静态页 + 一个返回 JSON 的 Node.js 接口）演示如何从 `docker build` 走到浏览器里能看到页面。文章的价值不在代码本身——代码只有几十行——而在于它把 Helm 在部署链路里扮演的角色摆清楚了：Docker 负责产出镜像，Helm 负责把镜像、副本数、端口、路由这些东西组织成可参数化、可重复安装的模板。读完你会知道 `helm create` 生成的骨架里哪几个文件需要动、`{{ .Release.Name }}` 为什么要出现在每个 `metadata.name` 里，以及 Ingress 在这一串里补的是哪一环。

---

Helm 常被称作「Kubernetes 的包管理器」，它简化了应用在 Kubernetes 集群中的部署与管理。本指南会带你用 Helm 部署一个微服务应用，并演示几个关键概念：创建 Helm chart、管理依赖、部署多服务应用。

下图是从源码到服务可被访问的三个阶段，注意 Docker 与 Helm 各管一段、互不重叠：

{{< figure src="/images/posts/cncf/892-deploying-a-microservices-application-using-helm-on-kubernetes/01-flow.svg"
    caption="docker build 产出镜像，helm create 生成模板骨架，helm install 把模板渲染成 YAML 提交给 API Server；三步之间没有隐式耦合，Helm 不构建镜像。" >}}

## 前置条件

开工前确认以下工具已装好：

- **kubectl**：Kubernetes 命令行工具。
- **minikube**：用于开发与测试的本地 Kubernetes 集群。
- **Docker**：用于构建容器镜像。
- **Helm**：Kubernetes 包管理器。

## 概览

我们要部署一个由两个微服务组成的示例应用：

- **Frontend Service**：一个简单的 Web 应用，负责与后端服务通信。
- **Backend Service**：一个返回消息的 API。

我们会用 Helm 把这些服务打包成 chart，管理它们的依赖，并把它们部署到 Kubernetes 集群。

继续阅读

- 用 [一个 bash 小工具](https://www.cncf.io/blog/2024/08/06/installing-multiple-helm-charts-in-one-go-approach-3-using-simple-bash-utility/)一次性安装多个 Helm chart
- werf 中[部署方式的演进](https://www.cncf.io/online-programs/cncf-on-demand-webinar-from-improving-helm-to-developing-nelm-the-evolution-of-deployments-in-werf/)
- 你的 operator [大概率应该做成 Helm chart](https://www.cncf.io/online-programs/cncf-on-demand-webinar-your-operator-should-probably-be-a-helm-chart/)
- 现在注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

## 第 1 步：构建 Docker 镜像

首先，为前端和后端服务分别创建 Docker 镜像。

**Backend Service**
先写一个简单的 `Node.js` 后端服务：

```
// backend/server.js
const express = require('express');
const app = express();

app.get('/api/message', (req, res) => {
    res.json({ message: 'Hello from the backend!' });
});

const port = 3000;
app.listen(port, () => {
    console.log(`Backend service running on port ${port}`);
});
```

为后端创建 `Dockerfile`：

```
# backend/Dockerfile
FROM node:14
WORKDIR /app
COPY server.js .
RUN npm install express
EXPOSE 3000
CMD ["node", "server.js"]
```

**Frontend Service**
为前端服务创建一个简单的 HTML 文件：

```
<!-- frontend/index.html -->
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Frontend Service</title>
</head>
<body>
    <h1>Frontend Service</h1>
    <div id="message"></div>
    <script>
        fetch('/api/message')
            .then(response => response.json())
            .then(data => {
                document.getElementById('message').innerText = data.message;
            });
    </script>
</body>
</html>
```

为前端创建 Dockerfile：

```
# frontend/Dockerfile
FROM nginx:alpine
COPY index.html /usr/share/nginx/html
```

**构建 Docker 镜像**
进入各个服务目录，构建 `Docker images`：
*在 backend 目录下*
`docker build -t backend-service`
*在 frontend 目录下*
`docker build -t frontend-service`

## 第 2 步：创建 Helm Chart

**为 Backend Service 创建 Helm Chart**
进入工作目录，创建一个新的 Helm chart：

```
helm create backend
```

这条命令会生成一个基础的 Helm chart 结构。修改 `backend/templates/deployment.yaml`，让它适配我们的后端服务：

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ .Release.Name }}-backend
spec:
  replicas: 2
  selector:
    matchLabels:
      app: {{ .Release.Name }}-backend
  template:
    metadata:
      labels:
        app: {{ .Release.Name }}-backend
    spec:
      containers:
      - name: backend
        image: backend-service
        ports:
        - containerPort: 3000
```

修改 `backend/templates/service.yaml`：

```
apiVersion: v1
kind: Service
metadata:
  name: {{ .Release.Name }}-backend
spec:
  selector:
    app: {{ .Release.Name }}-backend
  ports:
    - protocol: TCP
      port: 80
      targetPort: 3000
```

> 💡 **译注**：`{{ .Release.Name }}` 是 Helm 的内置对象，值来自 `helm install` 的第一个参数。把它拼进 `metadata.name` 和 `selector.matchLabels`，同一个 chart 才能在集群里装出多份互不干扰的实例——这也是「包管理器」和「一堆 YAML 文件」最本质的差别：前者有 release 这个身份维度，后者没有。同理，`helm uninstall backend` 能精确删掉这一份，靠的也是 release 名而不是文件名。

## 为 Frontend Service 创建 Helm Chart

同样地，为前端服务创建 chart：

```
helm create frontend
```

修改 `frontend/templates/deployment.yaml`：

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ .Release.Name }}-frontend
spec:
  replicas: 2
  selector:
    matchLabels:
      app: {{ .Release.Name }}-frontend
  template:
    metadata:
      labels:
        app: {{ .Release.Name }}-frontend
    spec:
      containers:
      - name: frontend
        image: frontend-service
        ports:
        - containerPort: 80
```

修改 `frontend/templates/service.yaml`：

```
apiVersion: v1
kind: Service
metadata:
  name: {{ .Release.Name }}-frontend
spec:
  selector:
    app: {{ .Release.Name }}-frontend
  ports:
    - protocol: TCP
      port: 80
      targetPort: 80
```

## 第 3 步：用 Helm 部署

启动 Minikube 集群：
`minikube start`

**部署 Backend Service**
进入 backend 目录，安装 chart：

```
helm install backend ./backend
```

**部署 Frontend Service**
进入 frontend 目录，安装 chart：

```
helm install frontend ./frontend
```

## 第 4 步：配置 Ingress

要把前端服务暴露到外部，我们需要配置一条 Ingress。

**在 Minikube 中启用 Ingress**
启用 ingress addon：

```
minikube addons enable ingress
```

**创建 Ingress 资源**
创建一个 `ingress` 资源，把流量路由到前端服务：

```
# ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: frontend-ingress
spec:
  rules:
  - host: frontend.local
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: frontend
            port:
              number: 80
```

应用这份 Ingress 配置：

```
kubectl apply -f ingress.yaml
```

在 `/etc/hosts` 里加一条记录，把 `frontend.local` 映射到 Minikube 的 IP：

```
echo "$(minikube ip) frontend.local" | sudo tee -a /etc/hosts
```

## 第 5 步：验证部署

在浏览器里访问 `http://frontend.local`，就能打开前端服务。你应该能看到前端页面展示出从后端服务取到的消息。

下图是一次请求在集群内的实际走向：Ingress 按 host 把请求交给前端 Pod，前端页面里的 `fetch('/api/message')` 再由 Service 名解析到后端 Pod——注意浏览器只认识 `frontend.local` 这一个地址，后面的两跳都是集群内部完成的：

{{< figure src="/images/posts/cncf/892-deploying-a-microservices-application-using-helm-on-kubernetes/02-request-path.svg"
    caption="请求路径：浏览器 → Ingress（按 host 匹配）→ frontend Pod（nginx:80）→ fetch /api/message → backend Service → backend Pod（express:3000）。" >}}

## 结语

在本指南中，我们用 Helm 在 Kubernetes 上部署了一个微服务应用，演示了创建 Helm chart、管理依赖、配置 Ingress 等中级概念。Helm 简化了 Kubernetes 应用的部署与管理，是云原生开发中一件强大的工具。

> 分享这类教程，就是在为 CNCF 社区提供有价值的技术内容，帮助他人理解并善用 Helm 完成自己的 Kubernetes 部署。

## 总结

- **职责边界要分清**：Docker 只产出镜像，Helm 只负责模板渲染与 release 管理，Ingress Controller 只负责七层入口。教程里任何一步出问题，先判断自己卡在哪一段，比盲目 `helm upgrade` 有效得多。
- **`helm create` 是起点不是终点**：生成的骨架里带 `_helpers.tpl`、`hpa.yaml`、`serviceaccount.yaml` 等一堆用不上的模板，实际项目里通常要删掉大半，只留 `deployment.yaml` + `service.yaml`，否则会产出意料之外的空资源。
- **镜像 tag 是最容易翻车的地方**：文中 `image: backend-service` 依赖 minikube 与宿主 Docker 共享镜像，换到真实集群必须写成 `<registry>/backend-service:<tag>`，并显式指定 `imagePullPolicy`，否则 `latest` 缓存会导致「明明改了代码但行为没变」。
- **Ingress 的 host 只是 Host 头匹配**：`frontend.local` 能否解析完全依赖你本机 `/etc/hosts`，这不是集群配置，所以同事电脑上访问失败往往与服务本身无关。
- **下一步可以做依赖管理**：真正多服务部署时，把 frontend / backend 拆成两个 chart 再由一个父 chart（或 `Chart.yaml` 里的 `dependencies`）拉起，能少记两条 `helm install` 命令——这正是这个系列另外几篇在讲的事。
