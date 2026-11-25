# 用 Next.js 写一个 API，再用 Rancher 部署到 Kubernetes

> 原文标题：Build an API in Next.js and deploy with Rancher
> 原文链接：https://www.cncf.io/blog/2024/08/19/build-an-api-in-next-js-and-deploy-with-rancher/
> 发布日期：2024-08-19
> 原文作者：Joel Hans（ngrok）

---

## 核心要点

- 全篇是一条完整链路：Next.js 13 的 Route Handlers 写 CRUD API → Mongoose 连 MongoDB → Dockerfile 多阶段构建 → Rancher 管集群 → ngrok Ingress Controller 暴露公网。
- 关键技巧是**用 ttl.sh 这种临时镜像仓库**跳过 `docker push` 到私有 registry 的配置成本，镜像 tag 里的 `1h` 表示一小时后自动删除。
- Rancher 的 Local Path Provisioner 解决了本地集群的持久卷问题，`v0.0.24` 一条 `kubectl apply` 就能启用动态本地存储。
- MongoDB 用 Rancher Dashboard 里的 **MongoDB Community Operator** 装，只需在把 Operator 装进 `ngrok-ingress-controller` 命名空间时多勾一下。
- 连接串由 Operator 自动写进 Secret（键名 `connectionString.standardSrv`），Pod 通过 `secretKeyRef` 注入 `MONGODB_URI`，代码里不出现任何凭据。
- 一句提醒：`members: 1` 只是本地 demo 的取值，生产环境应设 3 个以上副本才能形成真正的 ReplicaSet。

## 导读

这是一篇手把手的教程，目标读者是「想跑通一次从代码到集群」的开发者。它把项目拆成两章：第一章纯写代码，用 Next.js 的 Route Handlers 实现 `POST` / `GET` / `PUT` / `DELETE` 四个接口，数据落在 MongoDB；第二章把这份代码打成镜像、部署到 Kubernetes，再用 ngrok Ingress Controller 让本地集群拥有一个公网域名。文章的价值不在于某个前沿概念，而在于它把「本地集群怎么被外网访问」这件麻烦事走通了一遍——这条路上最容易卡住的不是业务代码，而是镜像仓库、持久卷和 Ingress 三件事，文章各给了一个足够用的捷径。

---

每年秋天，当亚利桑那州图森市的天气终于从几乎无法忍受的炎热中走出来时，我妻子就会再一次爱上花园。拔掉那些枯死的番茄和失败的西瓜实验，翻土、改良土壤，挑新的种子，再根据光照和那套挑剔的灌溉系统仔细选定播种位置。到了该播种的那天，我们常常全家一起动手：女儿们在一旁「帮忙」，我和妻子则认真地划出行、按正确的间距点下准确数量的种子。

然后我立刻就把哪种种子种在哪儿忘得一干二净。

这个问题有更简单的非技术解法——比如我可以给每块苗床画个简图，把每种植物和它的位置列出来——但我任何一个女儿都能在几天、甚至几小时之内找到这张关键的纸，并用蜡笔把它涂成一团。

于是，一个更有意思、更技术化、也更有回报的项目就变得清晰起来：写一个 API，用来保存植物、位置以及它们播种 / 栽种的日期，再配上一次高度可靠的 Kubernetes 部署。你可以跟着这个开发 + 部署的项目走一遍，它分成两个主要「章节」。第一章，用 [Next.js](https://nextjs.org/) 和 [MongoDB](https://www.mongodb.com/) 分别负责接收请求和保存数据，构建这个 API；第二章，把 API 部署到 Kubernetes，集群管理用 [Rancher](https://www.rancher.com/)，再用 [ngrok Ingress Controller for Kubernetes](https://github.com/ngrok/kubernetes-ingress-controller) 快速给你的花园追踪 API 加上公网访问。

你也可以直接从 GitHub 上的 [ngrok-samples/nextjs-rancher-ngrok-api](https://github.com/ngrok-samples/nextjs-rancher-ngrok-api) 仓库克隆 API 代码，跟着做，或者直接跳到部署部分。

## 前置条件

项目的第一章（写 API）只需要本地工作站上装有 Node.js；而通过 Rancher 部署到 Kubernetes 的前置条件更复杂，除了本地工作站之外，还需要**一台或多台虚拟 Linux 主机**，用来充当 Kubernetes 节点。

要配置并准备好这些前置条件，请按照我们的[《在 Kubernetes 中把 Ingress 接向 Rancher 管理的应用》](https://ngrok.com/docs/integrations/rancher/k8s/)指南操作——它会带你装好本地的 Rancher、创建一个 RKE2 集群，并部署 ngrok Kubernetes Ingress Controller。

## 第一章：构建一个用于花园追踪的 REST API

这个项目用 Next.js 来做——它在「简单」和「灵活」之间平衡得不错：既能轻松写 API 路由，也能让你以后把前端 web 应用放在同一个项目里，实现代码同址（co-located）。

运行下面这条命令来初始化项目目录。第一个提示会让你给项目起名（`garden-tracker` 是个不错的选择！），后面的问题一路按 `Enter` 选择默认值即可。

```
npx create-next-app@latest
```

### 创建一个 MongoDB 连接器

你会用到 Mongoose 这个库，它提供了一些辅助函数，让操作 MongoDB 轻松很多，所以先把库装进项目：`npm install mongoose`。

新建 `src/lib/` 目录，并在其中添加一个名为 `connect-db.ts` 的文件。这个函数选择复用缓存连接而不是每次新建连接，连接串来自 `MONGODB_URI` 环境变量。现在不用操心这个变量——等你最终准备好部署到 Kubernetes 集群时，它会重新登场。

```
import Mongoose from 'mongoose'

const { MONGODB_URI } = process.env
if (!MONGODB_URI) throw new Error('MONGODB_URI is not defined in environment.')

let cached = global.mongoose
if (!cached) cached = global.mongoose = { conn: null }

const connectMongo = async () => {
  if (cached.conn) return cached.conn

  cached.conn = await Mongoose.connect(MONGODB_URI)
 
  return cached.conn
}

export default connectMongo
```

在项目根目录下添加一个 `types.d.ts` 文件（如果还没有的话），以避免这段数据库连接代码引发 TypeScript 报错。

```
import { Mongoose } from 'mongoose'

/* eslint-disable no-var */

declare global {
  var mongoose: {
    conn: Mongoose | null;
  };
}
```

> 💡 **译注**：这里为什么要缓存连接，而不是每次请求都 `Mongoose.connect()`？因为 Next.js 的开发服务器会热重载模块，而 Serverless / Pod 里每个进程可能被复用上百次；每来一个请求就新建一个 TCP 连接池，MongoDB 侧很快会被连接数打满（这也是 `MONGODB_URI` 里常见 `maxPoolSize` 参数的原因）。把连接挂在 `global` 上的做法，本质是在 Node 的模块重载机制之上撬开一个进程级的单例口袋——`global` 在热重载时不会重置，所以连接能活下来。代价是它是隐式状态：如果你在多租户场景下需要不同连接，这里就必须改成显式的 Map。

### 创建一个 Mongoose schema

[Mongoose schema](https://mongoosejs.com/docs/guide.html#definition) 定义了 MongoDB 会如何存储你最终创建的、关于花园里植物的文档。这个思路类似于类型安全——如果你用不符合该 schema 的数据去查询 API，MongoDB 要么直接拒绝整个请求（比如 `species` 缺少值），要么忽略诸如多余键之类的内容。

TypeScript 可以「借用」这个 schema 来做类型安全，防止你无意中把某个变量的类型从 `number` 改成 `string`——这类改动会在代码里埋下难以发现的 bug。在 TypeScript 代码中实例化新变量或对象时，你也必须指明它的类型。

在 `src/models/` 目录下为新的 schema 创建一个名为 `Plants.ts` 的文件，它指定三个键，并要求 `species` 必填——`species` 通常被用来为文档命名。

```
import { models, model, Schema } from 'mongoose'

const PlantSchema: Schema = new Schema({
  species: {
    type: String,
    required: true,
  },
  zone: {
    type: String,
  },
  datePlanted: {
    type: Date,
  }
})

const Plant = models.Plant || model('Plant', PlantSchema)

export default Plant
```

### 用 Next.js Route Handlers 为 CRUD API 添加路由

在 Next.js 13 中，[Route Handlers](https://nextjs.org/docs/app/building-your-application/routing/route-handlers) 允许你为任意路由创建自定义的请求处理函数。Next.js 会把 `app` 目录下任何 `route.js|ts` 文件都读作一个 Route Handler；而由于 Next.js 使用基于目录的路由，你需要创建 `src/app/api/plants/` 这样的目录结构，并在其中新建一个 `routes.ts`。

首先，你需要引入 [NextResponse](https://nextjs.org/docs/pages/api-reference/functions/next-server) 中间件函数、MongoDB 连接库，以及你的 Mongoose 模型。

```
import { NextResponse } from 'next/server'
import connectMongo from '@/lib/connect-db'
import Plant from '@/models/Plants'
```

接下来，你可以用处理函数定义第一条 API 路由：它接收发往 `/api/plants` 的 `POST` 请求，并用请求中的数据在 MongoDB 中创建一条新文档。这个函数通过 Mongoose 打开数据库连接、保存新文档，并返回一条成功消息。

```
export async function POST(request: Request) {
  try {
    const data = await request.json()

    await connectMongo()

    const savedPlant = await new Plant(data).save()

    return Response.json({
      "message": "Plant created successfully",
      "success": true,
      savedPlant
    })
  } catch (err) {
    return Response.json({ error: `Internal Server Error: ${err}` }, { status: 500 })
  }
}
```

下一个处理函数对应 `GET` 请求，它把数据库里已保存的所有文档以 JSON 形式返回。

```
export async function GET() {
  try {
    await connectMongo()

    const res = await Plant.find({})

    return Response.json(res)
  } catch (err) {
    return Response.json({ error: `Internal Server Error: ${err}` }, { status: 500 })
  }
}
```

CRUD API 里的下一个请求是**更新**，它用处理函数响应 `PUT` 请求，把植物的 `_id` 作为路由片段传入，形如 `/api/plants/6539310ebc18ad2f04ed30f9`。Next.js 会把该片段放进请求的 `params`，下面的函数再用 Mongoose 的 `findByIdAndUpdate` 找到文档并更新内容。

这需要一个新的 Next.js [动态路由片段](https://nextjs.org/docs/app/building-your-application/routing/route-handlers#dynamic-route-segments)。在已有的 `api/plants/` 层级下新建一个名为 `[_id]` 的目录，然后为接下来两个函数再创建一个 `route.ts` 文件。

```
export async function PUT(
    request: Request,
    { params }: { params: { _id: string } }
  ) {
  try {
    await connectMongo()
    const data = await request.json()

    const updatedPlant = await Plant.findByIdAndUpdate(params._id, data, { new: true })

    return Response.json({
      "message": `Plant ${params._id} updated successfully`,
      "success": true,
      updatedPlant
    })
  } catch (err) {
    return Response.json({ error: `Internal Server Error: ${err}` }, { status: 500 })
  }
}
```

最后，你大概还想从数据库里删除植物。这个处理函数响应 `DELETE` 请求时，会用 `findByIdAndRemove` 把路由路径里带 `_id` 的那条文档从数据库中删除。

```
export async function DELETE(
  request: Request,
  { params }: { params: { _id: string } }
) {
  try {
    await connectMongo()

    await Plant.findByIdAndRemove(params._id)

    return Response.json({
      "message": `Plant ${params._id} deleted`
    })
  } catch (err) {
    return Response.json({ error: `Internal Server Error: ${err}` }, { status: 500 })
  }
}
```

现在你已经有了一个基于 Next.js 的 API，可以在 MongoDB 里对「花园里种了什么」的文档做创建、读取、更新和删除。你可以开始为这个新 API 写前端，或者用 `npm run dev` 在本地测试 / 部署，不过我们会直接跳到部署到 Kubernetes 集群这一步。

### 把 Next.js API 容器化

因为 Kubernetes 是容器编排器，你必须把 API 代码连同恰当的环境和依赖一起打包。新建一个 `Dockerfile`，内容如下：它用 `npm build` 构建你的花园追踪项目，Docker 随后把生产就绪的产物复制进镜像，镜像暴露 `3000` 端口，并在 Kubernetes 于 Pod 中初始化镜像 + 容器时执行 `npm start` 启动服务器。

```
FROM node:18-alpine AS build

WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:18-alpine AS runtime

WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY --from=build /app/.next ./.next
COPY --from=build /app/public ./public

EXPOSE 3000
USER node
CMD ["npm", "start"]
```

默认情况下，Kubernetes 期望从现有的公共或[私有镜像仓库](https://kubernetes.io/docs/tasks/configure-pod-container/pull-image-private-registry/)拉取容器。你当然可以把容器推到这类仓库并相应配置集群。但为了这次实验，我们把容器上传到 [ttl.sh](https://ttl.sh/)——一个临时性的 Docker 镜像仓库。稍后你会配置 Deployment 去拉取这个临时镜像，集群会把它缓存起来，以备你需要重建运行该镜像的 Pod。

为你的容器生成一个 UUID，并打上 `1h` 标签，告诉 ttl.sh 一小时后删除你的镜像。

```
IMAGE_NAME=$(uuidgen)
docker build -t ttl.sh/${IMAGE_NAME}:1h .                              	 
docker push ttl.sh/${IMAGE_NAME}:1h
```

留意 `docker push` 的输出，尤其是第一行（`The push refers to repository [ttl.sh/IMAGE_NAME]`），后面创建 Kubernetes manifest 时会用到它。

## 第二章：把花园追踪器部署到 Kubernetes

项目的 API 部分完成了，但你还得把它部署出去。假设你已经按我们的[《在 Kubernetes 中把 Ingress 接向 Rancher 管理的应用》](https://ngrok.com/docs/integrations/rancher/k8s/)指南创建好了新集群、并用 Rancher 装好了 ngrok Ingress Controller，那就可以动手了。

### 在集群上启动 MongoDB

在 Kubernetes 里，持久卷（persistent volume）可能很麻烦，尤其是在本地集群上。所以我们要借助一个 Rancher 开发的库——[Local Path Provisioner](https://github.com/rancher/local-path-provisioner)，来启用动态的本地持久存储。

```
kubectl apply -f https://raw.githubusercontent.com/rancher/local-path-provisioner/v0.0.24/deploy/local-path-storage.yaml
```

这个 provisioner 不需要更多配置，所以是时候在集群上安装 MongoDB 了——Rancher 完全可以借它的 Dashboard 搞定。在 Dashboard 里点击 **Apps** → **Charts**，然后搜索 **MongoDB Community Operator**。点开那个方块，再点 **Install**，记得在完成安装前把 Operator 装到已有的 `ngrok-ingress-controller` 命名空间里。

### 为你的部署创建 Kubernetes manifest

终于到了关键时刻：把花园追踪 API 部署到 Kubernetes 集群！最简单的做法是写一个 `deployment.yaml` manifest，内容如下。你需要改三个属性：

- `{YOUR_NGROK_DOMAIN}`：你在[《在 Kubernetes 中把 Ingress 接向 Rancher 管理的应用》](https://ngrok.com/docs/integrations/rancher/k8s/)指南里创建的 ngrok 子域名。
- `{YOUR_IMAGE_UUID}`：你构建容器并推送到 ttl.sh 时生成的那个 UUID。
- `{YOUR_DB_PASSWORD}`：你自己选的新密码，MongoDB operator 会用它来初始化数据库用户的凭据。

```
apiVersion: v1
kind: Service
metadata:
  name: garden-tracker
  namespace: ngrok-ingress-controller
spec:
  ports:
    - name: http
      port: 80
      targetPort: 3000
  selector:
  app: garden-tracker
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: garden-tracker
  namespace: ngrok-ingress-controller
spec:
  replicas: 1
  selector:
    matchLabels:
      app: garden-tracker
  template:
    metadata:
      labels:
        app: garden-tracker
    spec:
      containers:
        - name: api
          image: ttl.sh/{YOUR_IMAGE_UUID}:1h
          ports:
            - name: http
              containerPort: 3000
          env:
            - name: MONGODB_URI
              valueFrom:
                secretKeyRef:
                  name: garden-tracker-mongodb-plants-db-user
                  key: connectionString.standardSrv
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: garden-tracker-ingress
  namespace: ngrok-ingress-controller
spec:
  ingressClassName: ngrok
  rules:
    - host: {YOUR_NGROK_DOMAIN}
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: garden-tracker
                port:
                  number: 80
---
apiVersion: mongodbcommunity.mongodb.com/v1
kind: MongoDBCommunity
metadata:
  name: garden-tracker-mongodb
  namespace: ngrok-ingress-controller
spec:
  members: 1
  type: ReplicaSet
  version: "6.0.5"
  security:
  authentication:
    modes: ["SCRAM"]
  users:
    - name: db-user
      db: admin
      passwordSecretRef:
        name: db-user-password
      roles:
        - name: clusterAdmin
          db: admin
        - name: userAdminAnyDatabase
          db: admin
        - name: readWriteAnyDatabase
          db: admin
      scramCredentialsSecretName: my-scram
    - name: db-user
      db: plants
      passwordSecretRef:
        name: db-user-password
      roles:
        - name: readWrite
      	  db: plants
      scramCredentialsSecretName: my-scram
  additionalMongodConfig:
    storage.wiredTiger.engineConfig.journalCompressor: zlib
---
apiVersion: v1
kind: Secret
metadata:
  name: db-user-password
  namespace: ngrok-ingress-controller
type: Opaque
stringData:
  password: {YOUR_DB_PASSWORD}
```

用 `kubectl apply -f deployment.yaml` 应用上面这份 YAML。然后祈祷一下，让 Kubernetes 的魔法发生吧。

### 等等……刚才发生了什么？

在第一个 Service 定义里，你在告诉 Kubernetes：把抵达 `80` 端口的所有流量重定向到运行 `garden-tracker` 容器、监听 `3000` 端口的 Pod。

接着，`garden-tracker` 应用的 Deployment 会从 ttl.sh 拉取你的镜像，并开放 `3000` 端口以与 Service 对齐。还记得前面那个 `MONGODB_URI` 吗？这里就是它重新派上用场的地方。当你定义了 ReplicaSet——也就是 manifest 靠后的那部分——MongoDB Community Operator 会用一个**连接串**初始化一个 Kubernetes secret，形如 `mongodb+srv://USER:PASSWORD@DB.SERVICE.NAMESPACE.svc.cluster.local:27017/COLLECTION?replicaSet=REPLICA_SET&ssl=false`。随后你把该 secret 作为环境变量传给花园追踪应用，`connect-db.ts` 里的函数就会和 Mongoose 一起使用它。

```
...
env:
- name: MONGODB_URI
valueFrom:
  secretKeyRef:
  name: garden-tracker-mongodb-plants-db-user
  key: connectionString.standardSrv
```

`kind: MongoDBCommunity` 这一节定义了一个 ReplicaSet，用于创建一个或多个运行 MongoDB 数据库的副本 Pod。因为这是本地托管的 demo，`members: 1` 只指定一个副本——如果部署到生产环境，你应该用 3 个或更多副本。`users:` 下的配置会用你之前设置的 `{YOUR_DB_PASSWORD}` 创建一个新的数据库用户，并授予它读写 `plants` 数据库所需的权限。

最后 9 行定义了 `{YOUR_DB_PASSWORD}` 对应的 secret，在你第一次应用这份 manifest 之后就可以删掉，因为它只在初始化时使用。

{{< figure src="/images/posts/cncf/898-build-an-api-in-next-js-and-deploy-with-rancher/01-request-path.svg"
    caption="请求路径上有五个环节：ngrok 边缘负责公网入口与隧道，Ingress Controller 按 host 匹配规则，Service 把 80 端口转到 Pod 的 3000 端口，最后才落到 Route Handler。" >}}

### 通过 ngrok ingress 向你的 API 发送请求

部署已经生效，API 也准备好接收请求了。现在，当你向 `{YOUR_NGROK_DOMAIN}/api/plants` 发送任意请求时，ngrok 的云端边缘会通过一条安全隧道把它路由到 ngrok Ingress Controller，后者再把它路由到运行你 `garden-tracker` 应用的 Pod。你不需要配置任何额外的中间件、服务网格或复杂网络，就能让运行在*本地*集群上的应用对外可用。

> 💡 **译注**：这里的反向隧道是关键。常规 Ingress 的前提是「Ingress Controller 有公网可达的 IP，流量打到它身上」；但本地集群往往躲在 NAT 后面，没有公网 IP，也不该为了演示去开放端口。ngrok 的做法是让集群内的 Controller **主动向 ngrok 边缘发起出站连接**并保持长连，之后公网请求沿这条已建立的连接回推——流量方向反了，防火墙就不需要改动。代价是延迟多了一跳，且可用性依赖于那个隧道端点，所以它适合 demo、webhook 调试与灰度验证，不适合当作生产入口。

发一个 `GET` 请求，你会得到几乎空的 `[]` 响应，因为数据库里还没有任何文档。试着发一个带下面 `body` 的 `POST` 请求：

```
{
  "species": "spinach",
  "zone": "garden bed #1, east",
  "datePlanted": "2023-10-26"
}
```

你会看到类似这样的响应：

```
{
  "message": "Plant created successfully",
  "success": true,
  "savedPlant": {
    "species": "spinach",
    "zone": "garden bed #1, east",
    "datePlanted": "2023-10-26T00:00:00.000Z",
    "_id": "653ad5b4b1f1b02f1643da7e",
    "__v": 0
  }
}
```

再发一次那个 `GET` 请求，就能看到已存储的文档：

```
[
  {
    "_id": "653ad5b4b1f1b02f1643da7e",
    "species": "spinach",
    "zone": "garden bed #1, east",
    "datePlanted": "2023-10-26T00:00:00.000Z",
    "__v": 0
  }
]
```

恭喜！从开发与运维的角度看，你的辛苦工作已经完成了。现在是时候动手——也许是和爱人一起——去创建一些数据库文档了，我的意思是**回忆**。

## 接下来做什么？

显然的下一步是为花园追踪 API 开发一个像样的前端：列出已有文档、允许你创建新文档、编辑已有文档……以及等夏天再次来临、把你辛苦的成果彻底烤干时一键删除所有内容——还是说只有我这个在亚利桑那沙漠里写代码的人这么想？

你可以在同一个 Next.js 项目里构建前端：请求数据库内容，用 `setState` 建立一个初始状态；每次新的请求都修改这个状态，让数据与数据库中的实际情况保持同步。也许我们会在未来的文章里写这个阶段。

现在，你可以先看看[黑胶唱片收藏 CRUD API](https://ngrok.com/blog-post/nodejs-crud-app-tutorial)，从中获取一个类似 React 前端如何工作的灵感。

如果你不希望*任何人*都能公开访问你的花园追踪器，可以[用 OAuth 加上认证](https://ngrok.com/docs/http/oauth/?cty=k8s)：它允许你设置约束，比如只允许特定的邮箱地址访问 API，而你的 API 代码（以及未来的前端代码）一行都不用改。

以下是我们博客里一些可能对你有用的内容：

- [用 Node.js 构建 CRUD 应用](https://ngrok.com/blog-post/nodejs-crud-app-tutorial)
- [用 ngrok 与 HashiCorp Consul 实现 Kubernetes Ingress](https://ngrok.com/blog-post/kubernetes-ingress-hashicorp-consul)
- [Introducing the ngrok Ingress Controller for Kubernetes](https://ngrok.com/blog-post/ngrok-k8s)

我们很想听听你从这个项目中学到了什么，可以在 X（也就是 Twitter）上 [@ngrokhq](https://twitter.com/ngrokHQ) 或通过 [LinkedIn](https://www.linkedin.com/company/ngrok/) 找我们，也可以[加入我们的 Slack 社区](https://ngrok.com/slack)。

## 总结

- **教程真正的难点不在业务代码。** 四个 Route Handler 加起来不到 100 行，卡住初学者的是「镜像怎么进仓库」「持久卷从哪来」「本地集群怎么被外网访问」这三件事；文章给的三条捷径（ttl.sh、Local Path Provisioner、ngrok Ingress）正是针对这三点。
- **ttl.sh 只是实验工具。** 它省掉了 registry 认证与清理的麻烦，但也意味着镜像一小时后消失；任何需要复现的场景（回滚、排查历史版本）都必须换成真实仓库。
- **凭据走 Secret 是这套 YAML 里最值得抄的部分。** `MONGODB_URI` 通过 `secretKeyRef` 注入，镜像里不含密码，`deployment.yaml` 里也没有明文——这条实践比 demo 本身更有生产价值。
- **注意示例里的两个坑。** 一是 `Service` 的 `selector` 缩进在原文中就不正确，直接 `apply` 会因选择器为空而无法关联 Pod；二是 `members: 1` 在生产环境不构成有意义的副本集。照抄之前先核对缩进。
- **验证方式要具体。** 用 `kubectl get svc,pods -n ngrok-ingress-controller` 确认 Service 拿到了 Endpoints，再用 `curl` 打一次 `POST`；如果 `GET` 一直返回 `[]`，八成是 `MONGODB_URI` 注入失败，先看 Pod 的 `env` 而不是怀疑路由。
- **一句话概括：** 这篇文章演示的不是「Next.js 能写 API」，而是「一个本地集群可以在不改动网络的前提下拿到公网入口」——把这一跳搞明白，剩下的都是照抄 YAML。