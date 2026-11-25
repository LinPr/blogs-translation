# kubectl logs tail：Kubernetes 日志实时跟踪指南

> 原文标题：Kubectl logs tail: a guide to tailing Kubernetes logs
> 原文链接：https://www.cncf.io/blog/2024/11/01/kubectl-logs-tail-a-guide-to-tailing-kubernetes-logs/
> 发布日期：2024-11-01

---

## 核心要点

- `kubectl logs` 只做一件事：把容器运行时写到节点磁盘的 stdout/stderr 读出来；Kubernetes 本身**不负责存储与分析日志**。
- 三个高频参数各有分工：`--tail=N` 取最近 N 行、`--follow`/`-f` 流式输出新日志、`--since=5m` 按时间窗口回溯。
- 三者可以组合，例如 `kubectl logs my-pod --tail=100 -f --since=10m` 是定位「刚发生的问题」的常用组合。
- `-l app=<label>` 可以一次性读取匹配同一标签的**所有 Pod** 的日志，这是大集群里减少逐 Pod 操作的关键。
- `--timestamps` 会在每行前加时间戳，容器自身日志不带时间时应始终加上，否则多副本日志无法按时间对齐。
- 日志的三种来源要分清：应用日志（容器 stdout）、节点日志（`/var/log` 下的 kubelet、runtime）、集群日志（`kube-system` 里的控制面组件）。

## 导读

Kubernetes 把日志存储这件事交给了别人，于是 `kubectl logs` 成了日常排障的第一入口——但它的参数组合远比多数人用到的多。这篇指南从 Kubernetes 日志的来源与架构讲起，用一个可运行的 Node.js 微服务（模拟登录、交易、支付、越权访问）搭出实验环境，然后逐个拆解 `kubectl logs` 的基础用法与 `--tail` 的深水区。后半部分更实用：如何把 `-f`、`--since`、`--timestamps`、`-l` 组合成真实排障场景，以及如何用 `awk` 直接把日志流水变成指标。适合把它当作一份可照着敲的命令速查。

---

在云原生应用的世界里，[Kubernetes](https://middleware.io/blog/kubernetes-observability/) 是容器编排的事实标准平台（即在多台主机之间自动管理、伸缩与维护容器化应用的过程）。随着应用规模与复杂度增长，有效的日志记录对监控、排障和保持平稳运行变得至关重要。

本指南探讨 [Kubernetes 日志](https://middleware.io/blog/kubernetes-logging/)的细节、它的重要性，以及监控活动中常见的命令。我们也会深入 Kubernetes 环境内的各类日志来源，并配上代码示例来说明关键概念。

## Kubernetes 日志概览

Kubernetes 日志监控是指收集并分析集群内各类来源的日志数据。日志提供对应用、节点以及集群本身状态的有价值洞察，帮助识别问题、[理解应用行为](https://middleware.io/blog/what-is-application-performance-monitoring/)，并维护整体系统健康。

## Kubernetes 中日志的重要性

- **排障（Troubleshooting）**：日志提供详细的事件记录，帮助诊断并解决问题。
- **监控（Monitoring）**：持续的[日志监控](https://middleware.io/blog/what-is-log-monitoring/)确保应用平稳运行，并帮助发现异常。
- **合规（Compliance）**：日志可用于满足行业标准与法规的合规要求。
- **性能优化（Performance Optimization）**：分析日志可以揭示性能瓶颈与优化机会。

## Kubernetes 环境中常见的日志挑战

- **日志体量（Volume of Logs）**：Kubernetes 动态、可伸缩的特性会生成海量日志数据，管理与分析都很困难。
- **日志保留（Log Retention）**：要决定日志保留多久，并确保它们被高效存储。
- **日志聚合（Log Aggregation）**：从多个来源收集日志，并聚合到一个集中位置。
- **日志关联（Log Correlation）**：把系统不同部分的日志关联起来，才能得到完整的事件全貌。

## 理解 Kubernetes 日志

### 1. 日志架构

**i. Kubernetes 中日志是如何工作的？**

在 Kubernetes 中，日志通常由运行在容器里的应用、运行这些容器的节点，以及集群组件产生。Kubernetes 并不直接负责日志的存储与分析，而是允许你接入各种日志方案。

当容器写入日志时，它们被容器运行时捕获，可以通过 `kubectl logs` 这类命令访问。这些日志之后可以被投递到外部日志系统做进一步分析。

下图示意这条路径：

{{< figure src="/images/posts/cncf/1003-kubectl-logs-tail-a-guide-to-tailing-kubernetes-logs/01-log-path.svg"
    caption="kubectl logs 读取的是容器运行时在节点上落下的 stdout/stderr 文件，Kubernetes 自身不承担日志存储。" >}}

**ii. 日志驱动与选项**

日志驱动（logging driver）是容器化环境中的一个组件，负责管理日志以何种方式、存储在何处、如何处理。它定义了从容器收集日志、格式化日志并发送到特定日志后端或存储系统的机制。通过配置日志驱动，你可以控制[日志数据流](https://middleware.io/blog/what-is-structured-logging/)，从而更容易监控、排障并分析应用的性能与行为。

Kubernetes 支持多种日志驱动与选项以适应不同需求。[Docker](https://middleware.io/blog/understanding-the-docker-ecosystem/) 常被用于 Kubernetes 集群，它提供多种日志驱动，例如 json-file、syslog、journald、fluentd 和 gelf。每种驱动都有自己的特性与配置项。

***你也可以把日志接入 Middleware。只需***[***点击这里***](https://docs.middleware.io/agent-installation/kubernetes)***了解更多。你还可以参考这份指南用***[***Node.js***](https://docs.middleware.io/apm-configuration/node-js)***配置监控。***

### 2. Kubernetes 的日志来源

**i. 应用日志**

应用日志由运行在[容器](https://middleware.io/blog/containerization/)内的应用产生。这类日志对于理解应用特定的事件与行为至关重要。

要访问应用日志，可以使用 `kubectl logs` 命令：

```sh
kubectl logs <pod-name>
```

> 💡 **译注**：`<pod-name>` 这类尖括号占位符在真实 shell 里会被当作输入重定向，照敲进终端会报错 `syntax error near unexpected token 'newline'`。阅读文档形成习惯即可：尖括号表示「换成你的值」，不属于命令本身。同理，正文中出现的 `<service>`、`<label>` 都应视为占位符。

**ii. 节点日志**

节点日志由 Kubernetes 节点产生，包含 kubelet、容器运行时以及其他节点级组件的日志。这类日志有助于监控单个节点的健康与性能。

要访问节点日志，可以通过 SSH 连接到节点，查看 `/var/log` 目录下存储的日志：

```sh
ssh user@node-ip
sudo tail -f /var/log/kubelet.log
```

**iii. 集群日志**

集群日志涵盖整个 Kubernetes 集群的日志，包括 API server、scheduler、controller manager 等控制面组件的日志。这些日志对于理解集群整体健康与性能至关重要。

要访问集群日志，可以使用 `kubectl` 命令配合相应的组件：

```sh
kubectl logs <pod-name> -n kube-system
```

这里的 `kube-system` 是 Kubernetes 中的一个命名空间，用于承载运行与管理集群所必需的核心基础设施组件与系统服务。它是一个预定义命名空间，每次 Kubernetes 安装都会自带。

## 准备舞台

### 用一个演示微服务来解释日志、监控与调试

为了理解 Kubernetes 日志的细节，我们用一个演示[微服务](https://middleware.io/blog/microservices-architecture/)。这个简单项目将帮助我们探索如何设置日志、监控日志，以及如何在一个接近生产环境的 Kubernetes 环境中调试问题。

### 项目基础

这个演示微服务是一个 Node.js 应用，具备用户认证、交易、支付这类基础功能。它包含多个端点，用于模拟不同场景并记录相关事件。

以下是项目的基本结构：

1. **app.js**：主应用文件。
2. **Dockerfile**：用于把应用容器化。
3. **deployment.yaml**：Kubernetes deployment 配置。
4. **service.yaml**：Kubernetes service 配置。
5. **simulate_requests.sh**：用于模拟各种用户交互的脚本。

### 搭建项目

**1. 创建应用文件（`app.js`）**

首先创建项目目录并初始化一个空的 node 项目，然后安装 [ExpressJS](https://expressjs.com/)。

```
mkdir kubernetes-logging-demo
cd kubernetes-logging-demo
npm init -y
npm install express
```

这个应用处理用户认证、交易与支付，并为不同事件记录日志。以下是 `app.js` 的完整代码。

```javascript
const express = require('express');
const app = express();
const port = 3000;

app.use(express.json());

// Simulated database
const users = {
    "john_doe": { password: "12345", balance: 100 },
    "jane_doe": { password: "67890", balance: 200 }
};

// Helper function for logging
const log = (level, message) => {
    const timestamp = new Date().toLocaleString();
    console.log(`${timestamp} - ${level} - ${message}`);
};  

// Middleware to log requests
app.use((req, res, next) => {
    log('info', `Request received: ${req.method} ${req.originalUrl}`);
    next();
});

// Endpoint for user authentication
app.post('/login', (req, res) => {
    const { username, password } = req.body;
    if (users[username] && users[username].password === password) {
        log('info', `User login successful: ${username}`);
        res.status(200).send('Login successful');
    } else {
        log('warn', `User login failed: ${username}`);
        res.status(401).send('Login failed');
    }
});

// Endpoint for logging user transactions
app.post('/transaction', (req, res) => {
    const { username, amount } = req.body;
    if (users[username]) {
        users[username].balance += amount;
        log('info', `Transaction successful: ${username} new balance: ${users[username].balance}`);
        res.status(200).send('Transaction successful');
    } else {
        log('warn', `Transaction failed: User not found - ${username}`);
        res.status(404).send('User not found');
    }
});

// Endpoint for simulating payment processing
app.post('/payment', (req, res) => {
    const { username, amount } = req.body;
    if (users[username]) {
        if (users[username].balance >= amount) {
            users[username].balance -= amount;
            log('info', `Payment successful: ${username} amount: ${amount}`);
            res.status(200).send('Payment successful');
        } else {
            log('warn', `Payment failed: Insufficient funds - ${username}`);
            res.status(400).send('Insufficient funds');
        }
    } else {
        log('warn', `Payment failed: User not found - ${username}`);
        res.status(404).send('User not found');
    }
});

// Endpoint for simulating security incident
app.post('/admin', (req, res) => {
    const { username } = req.body;
    if (username === 'admin') {
        log('error', `Unauthorized access attempt by user: ${username}`);
        res.status(403).send('Unauthorized access');
    } else {
        res.status(200).send('Welcome');
    }
});

app.listen(port, () => {
    log('info', `Dummy microservice listening at http://localhost:${port}`);
});
```

**2. 创建 Dockerfile**

这个文件用于构建应用的 Docker 镜像。

```Dockerfile
FROM node:18

WORKDIR /usr/src/app

COPY package*.json ./
RUN npm install

COPY . .

EXPOSE 3000
CMD ["node", "app.js"]
```

**3. 创建 Kubernetes Deployment 配置（`deployment.yaml`）**

这个文件定义应用将如何部署到 Kubernetes 上。

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: logging-demo
spec:
  replicas: 1
  selector:
    matchLabels:
      app: logging-demo
  template:
    metadata:
      labels:
        app: logging-demo
    spec:
      containers:
      - name: logging-demo
        image: kubernetes-logging-demo:latest
        imagePullPolicy: Never
        ports:
        - containerPort: 3000
```

**4. 创建 Kubernetes Service 配置（`service.yaml`）**

这个文件定义在 Kubernetes 集群内暴露应用的服务。

```yaml
apiVersion: v1
kind: Service
metadata:
  name: logging-demo-service
spec:
  selector:
    app: logging-demo
  ports:
    - protocol: TCP
      port: 80
      targetPort: 3000
      nodePort: 30001
  type: NodePort
```

**5. 模拟用户交互（`simulate_requests.sh`）**

这个脚本向应用发送各种请求，以模拟不同场景并触发日志。注意：这是一个无限循环，直到你终止它。

```bash
#!/bin/bash

# Define the base URL for the application
BASE_URL="http://localhost:30001"

# Define an array of curl commands to simulate different scenarios
curl_commands=(

    # Successful login
    "curl -i -X POST $BASE_URL/login -H 'Content-Type: application/json' -d '{\"username\":\"john_doe\",\"password\":\"12345\"}'"

    # Failed login due to wrong password
    "curl -i -X POST $BASE_URL/login -H 'Content-Type: application/json' -d '{\"username\":\"john_doe\",\"password\":\"wrong_password\"}'"

    # Successful transaction
    "curl -i -X POST $BASE_URL/transaction -H 'Content-Type: application/json' -d '{\"username\":\"john_doe\",\"amount\":50}'"

    # Failed transaction because the user is not found
    "curl -i -X POST $BASE_URL/transaction -H 'Content-Type: application/json' -d '{\"username\":\"unknown_user\",\"amount\":50}'"

    # Successful payment
    "curl -i -X POST $BASE_URL/payment -H 'Content-Type: application/json' -d '{\"username\":\"jane_doe\",\"amount\":50}'"

    # Failed payment due to insufficient funds
    "curl -i -X POST $BASE_URL/payment -H 'Content-Type: application/json' -d '{\"username\":\"john_doe\",\"amount\":200}'"

    # Unauthorized access attempt
    "curl -i -X POST $BASE_URL/admin -H 'Content-Type: application/json' -d '{\"username\":\"admin\"}'"

)

# Infinite loop to continuously execute curl requests
while true; do

    # 1. Select a random curl command from the array
    cmd=${curl_commands[$RANDOM % ${#curl_commands[@]}]}

    # 2. Print the command being executed (for debugging/visibility)
    echo " Executing: $cmd"

    # 3. Execute the selected curl command
    eval $cmd

    # Optional: Add a short sleep to mimic real user behavior
    # This adds a delay of 1 second between requests
    sleep 1

done
```

### 在本地以 Kubernetes Pod 方式运行项目

**1. 构建 Docker 镜像**

```sh
docker build -t kubernetes-logging-demo:latest .
```

**2. 部署到 Kubernetes**

```sh
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
```

**3. 模拟用户交互（这一步会让应用产生日志）**

用一个专门的 bash 终端保持这个模拟一直运行。

```sh
./simulate_requests.sh
```

至此本地环境就绪，你可以实时测试各种 `kubectl` 命令。这套环境帮助我们理解如何收集、监控与分析日志——这对维护应用的健康与性能至关重要。

## 日志至关重要的场景

**1. 追踪用户活动**

监控用户活动对于理解用户行为、识别趋势，以及发现可能暗示安全问题的异常模式至关重要。

**2. 调试支付问题**

支付相关的日志对于解决交易失败、定位支付处理逻辑中的缺陷，以及确保金融操作的安全可靠至关重要。

## kubectl logs 命令基础

`kubectl logs` 命令是访问 Kubernetes 集群中运行容器日志的强大工具。

### 语法与基本用法

```sh
kubectl logs [OPTIONS] POD_NAME [-c CONTAINER_NAME]
```

- `POD_NAME`：你想查看日志的 pod 名称。
- `-c CONTAINER_NAME`：（可选）指定 pod 内的容器，在 pod 含多个容器时很有用。

下面是一个从 pod 获取日志的简单例子：

```sh
kubectl logs my-pod
```

如果 pod 包含多个容器，指定容器名：

```sh
kubectl logs my-pod -c my-container
```

如果你正确搭好了演示项目，应该可以用下面这条命令拿到你的 pod 名称：

```sh
kubectl get pods
```

终端输出可能类似这样：

```sh
NAME                            READY   STATUS    RESTARTS   AGE
logging-demo-6cf76dcb4c-mz7bv   1/1     Running   0          69m
```

现在要访问这个 pod 的日志，只需运行：

```sh
kubectl logs logging-demo-6cf76dcb4c-mz7bv
```

对应输出大致如下：

```sh
6/29/2024, 11:24:52 AM - info - Dummy microservice listening at http://localhost:3000
```

我们用 `simulate_requests` 脚本向 pod 发送请求，并试着监控产生的日志。要做到这一点，只需在一个专门的终端里持续运行该脚本。

### 按 Pod 与容器过滤查看日志

你可以针对特定 pod 与容器过滤查看日志，以缩小排障范围。

**查看特定 Pod 的日志**

要查看特定 pod 的日志：

```sh
kubectl logs my-pod
```

**查看 Pod 内特定容器的日志**

如上所述，如果 pod 有多个容器，指定容器名：

```sh
kubectl logs my-pod -c my-container
```

**使用标签选择器查看日志**

你也可以用标签选择器过滤出匹配特定标签的 pod 的日志：

```sh
kubectl logs -l app=my-app
```

在我们的示例项目中，大概是这样：

```sh
kubectl logs -l app=logging-demo
```

注意 app 名称标签是在 `deployment.yaml` 文件中配置的。

### 分析启动日志与运行时日志

启动日志对于识别容器初始化阶段出现的问题至关重要，而运行时日志有助于监控持续进行的操作。

**查看启动日志**

要分析 pod 启动阶段的日志，可以用 `kubectl logs` 命令的 `--since` 参数指定从 pod 创建起的时长。该参数允许你拉取从过去某个时长起点开始的日志，在排查最近的启动问题时特别有用。

```sh
kubectl logs --since=5m my-pod
```

**查看运行时日志**

要对运行时日志做持续监控，可以使用这条命令：

```sh
kubectl logs my-pod --follow
```

`--follow` 选项会实时流式输出日志，让你在容器活动发生时即时观察。

## 深入 kubectl logs --tail 命令

`kubectl logs --tail` 命令在实时日志监控与调试中特别有用。它能让你查看最近的日志条目，而不必翻遍完整日志历史。

### 它如何工作，与其他日志选项有何不同？

`kubectl logs` 的 `--tail` 选项会拉取 pod 或容器最后若干行日志。

基本语法：

```sh
kubectl logs my-pod --tail=50
```

这条命令从 `my-pod` 取回最后 50 行日志。

**与其他日志选项的区别**

- `--since`：按特定时间段取日志。
- `--follow`：实时流式输出日志。
- `--tail`：取指定行数的最近日志。

下图对比最常用的两个选项：

{{< figure src="/images/posts/cncf/1003-kubectl-logs-tail-a-guide-to-tailing-kubernetes-logs/02-tail-vs-follow.svg"
    caption="--tail 只回看历史末尾若干行、读完即返回；--follow 会挂住连接持续推送新日志，两者组合才既看上下文又跟实时。" >}}

### 实用场景

**如何尾随（tail）日志做实时监控？**

要对 pod 做实时监控式尾随，使用这条命令：

```sh
kubectl logs my-pod --follow --tail=50
```

它会先输出最后 50 行日志，然后继续实时流式输出新的日志条目。

**如何尾随项目中某个特定组件的日志？**

要尾随特定组件的日志，指定容器名：

```sh
kubectl logs my-pod -c my-container --tail=50
```

这条命令从 `my-pod` 内的 `my-container` 容器取回最后 50 行日志。

在我们的演示项目中，要拿到 pod 内的容器详情，可以使用下面这条命令。

```sh
kubectl describe pod logging-demo-6cf76dcb4c-mz7bv -n default
```

## 进阶技巧

### 把 --tail 与其他参数组合

把 `kubectl logs` 的 `--tail` 选项与其他参数组合，可以增强日志能力、提供更细致的洞察。

#### 示例：-f（follow）、--since、--timestamps

**Follow（`-f`）**：把实时流式输出与尾部日志结合起来。

```sh
kubectl logs my-pod --tail=50 -f
```

这条命令先取回最后 50 行，再实时流式输出新日志。

**Since（`--since`）**：按特定时间段拉取日志。

```sh
kubectl logs my-pod --tail=50 --since=1h
```

这条命令取回过去一小时内最后 50 行日志。

**Timestamps（`--timestamps`）**：为每条日志加上时间戳。

```sh
kubectl logs my-pod --tail=50 --timestamps
```

这条命令为最后 50 行日志附上时间戳；如果组件自身的日志不带时间戳，这对按时间顺序分析很有用。

### 这些组合真正有用的实例

**1. 调试一次发布引发的问题：**

```sh
kubectl logs my-pod --tail=100 -f --since=10m
```

这条命令通过流式输出过去 10 分钟内最后 100 行日志，便于排查最近发生的问题。

**2. 性能监控：**

```sh
kubectl logs my-pod --tail=200 --timestamps -f
```

用这条命令以精确时间戳实时监控性能指标。

在我们的演示项目上用一下，可能会看到类似下面的输出。注意这些日志正是我们发送的模拟请求产生的。

```sh
kubectl logs logging-demo-6cf76dcb4c-mz7bv --tail=200 --timestamps -f
2024-06-29T12:45:42.618459492Z 6/29/2024, 12:45:42 PM - info - Request received: POST /payment
2024-06-29T12:45:42.618497775Z 6/29/2024, 12:45:42 PM - warn - Payment failed: Insufficient funds - jane_doe
2024-06-29T12:45:43.695529512Z 6/29/2024, 12:45:43 PM - info - Request received: POST /transaction
2024-06-29T12:45:43.695560010Z 6/29/2024, 12:45:43 PM - info - Transaction successful: john_doe new balance: 200
2024-06-29T12:45:44.766836119Z 6/29/2024, 12:45:44 PM - info - Request received: POST /login
2024-06-29T12:45:44.766874021Z 6/29/2024, 12:45:44 PM - warn - User login failed: john_doe
.
.
.
```

### 使用标签与选择器

用标签和选择器过滤日志，能帮你聚焦应用的特定部分，在大型集群中尤其如此。

**用标签与选择器过滤日志**

要按标签过滤日志：

```sh
kubectl logs -l app=my-app --tail=50
```

这条命令从所有带 `app=my-app` 标签的 pod 取回最后 50 行日志。

### **说明用法的示例**

**1. 过滤 `frontend` 组件的日志：**

```sh
kubectl logs -l component=frontend --tail=100 -f
```

这条命令取回并流式输出所有 frontend 组件的最后 100 行日志。

**2. 过滤运行在特定节点上的 pod 日志：**

```sh
kubectl logs -l node=worker-node1 --tail=50
```

用这条命令取回运行在 `worker-node1` 上的 pod 的日志。

你可以用 `kubectl get nodes` 命令拿到环境中的节点列表。

组件名一般和 app 标签一样，在你的 deployment 或 pod 配置里配置，以便更好地识别。

## 脚本化与自动化

用脚本自动化日志尾随、并接入 CI/CD 流水线，可以增强持续监控并简化排障。

### **用脚本自动化日志尾随**

你可以编写脚本来自动化尾随日志的过程。下面是一个示例脚本：

```sh
#!/bin/bash

# Script to tail logs from all pods with label app=my-app

kubectl logs -l app=logging-demo --tail=100 -f
```

把这个脚本保存为 `tail_logs.sh`，运行即可自动化日志尾随。

### **与 CI/CD 流水线集成实现持续监控**

下面说明如何在 CI/CD 流水线中集成日志尾随，以持续监控发布过程与应用健康。

```yaml
# Example Jenkinsfile

pipeline {
    agent any

    stages {
        stage('Deploy') {
            steps {
                sh 'kubectl apply -f deployment.yaml'
            }
        }
        stage('Monitor Logs') {
            steps {
                sh './tail_logs.sh'
            }
        }
    }
}
```

这个 Jenkins 流水线会先部署你的应用，然后尾随日志。

> 💡 **译注**：这里要留意一个实践上的坑——`--follow` 是**永不返回**的，把它直接放进流水线的 stage 里会让 job 一直挂住直到超时。原文给出的 Jenkinsfile 只是示意结构；真要用，应当给尾随加个超时（如 `timeout 60 kubectl logs ... -f`）或改成「取快照 + 断言关键字」的模式，例如 `kubectl logs -l app=x --tail=200 | grep -q 'listening'`。CI 里需要的是「可判定的结果」，不是「持续的观察」。

## 基于场景的探索

让 `simulate_requests.sh` 运行一段时间后，我们的 pod 里会积累大量日志，其中既有成功的请求也有失败的请求。在生产环境里究竟该怎么分析这些日志？我们用自己的项目探索几种操作。

### 场景 1：监控应用性能

用尾随日志监控关键性能指标，有助于理解[应用的行为](https://middleware.io/blog/why-is-monitoring-your-application-important/)以及负载下的表现。下面说明如何实时有效地监控并计算这些指标。你可以在一个 bash 终端里运行这些命令。

**用尾随日志监控关键性能指标**

你可以编写自定义脚本，把「基于日志度量特定指标」的逻辑存下来。

```sh
kubectl logs -l app=logging-demo --tail=100 | awk '
function parseTime(ts,   date, time, ampm, h, m, s) {
    split(ts, datetime, ", ")
    date = datetime[1]
    time = datetime[2]
    ampm = datetime[3]
    split(date, date_parts, "/")
    split(time, time_parts, ":")
    h = time_parts[1]
    m = time_parts[2]
    s = time_parts[3]
    if (ampm == "PM" && h < 12) h += 12
    if (ampm == "AM" && h == 12) h = 0
    return (h * 3600) + (m * 60) + s
}
/-/ {
    curr_time = parseTime($1 " " $2 " " $3)
    if (prev_time > 0) {
        response_time = curr_time - prev_time
        sum += response_time
        count += 1
        if (response_time > max || count == 1) max = response_time
        if (response_time < min || count == 1) min = response_time
    }
    prev_time = curr_time
}
END {
    if (count > 0) {
        printf "Average Response Time: %.2f seconds\nMax Response Time: %d seconds\nMin Response Time: %d seconds\n", sum/count, max, min
    } else {
        print "No response times calculated."
    }
}'
```

输出：

```sh
Average Response Time: 0.54 seconds
Max Response Time: 2 seconds
Min Response Time: 0 seconds
```

这条命令从所有带 `app=logging-demo` 标签的 pod 实时取回最后 100 行日志，并用 `awk` 计算关键指标：

- 平均响应时间（Average Response Time）
- 最大响应时间（Max Response Time）
- 最小响应时间（Min Response Time）

### 场景 2：调查安全事件

尾随日志对于识别与分析可疑活动至关重要，能让你对安全事件做出快速响应。下面说明如何过滤出这类活动相关日志。

**用尾随日志识别与分析可疑活动**

```sh
kubectl logs -l app=logging-demo --tail=200 | grep -i 'error\|failed\|unauthorized' | awk '{count += 1} END {print "Total Security Incidents Detected:", count}'
```

输出：

```sh
Total Security Incidents Detected: 63
```

这条命令取回最后 200 行日志，并过滤出包含 "error"、"failed"、"unauthorized" 等关键词的行，有助于识别潜在的安全入侵尝试。它用 `awk` 统计检测到的事件数。`awk` 是类 Unix 系统中通用的文本处理工具，擅长模式匹配、字段操作，以及按应用需求用自定义逻辑生成报表。

通过运行这类命令与脚本，你可以直接计算并跟踪关键指标，实现实时监控并对问题快速响应。

## 结论

掌握这些日志技巧，可以显著提升你监控、排障并保障 Kubernetes 应用安全的能力。今天就开始实践这些策略，以维护健壮可靠的云原生应用。

想用 Middleware 做日志监控？看看我们详细的[文档](https://docs.middleware.io/workflow/log-monitoring/overview)。

---

## 总结

- **先分清日志从哪来**：容器 stdout（`kubectl logs`）、节点文件（`/var/log`，需 SSH）、控制面组件（`-n kube-system`），三者取法完全不同，混用会浪费时间。
- **`--tail` 是唯一不阻塞的选项**：它读完就返回，适合「先看一眼现状」；`--follow` 会挂住终端，脚本与流水线里必须加超时。
- **组合出的三个高频形态**：看最近上下文 `--tail=100`；看最近一段时间 `--tail=50 --since=1h`；盯实时 `--tail=100 -f --since=10m`。
- **多副本场景必须用 `-l` 和 `--timestamps`**：前者把同标签的 Pod 一次读全，后者让不同副本的日志能按时间轴对齐——容器自带的本地时间格式无法跨节点比较。
- **`kubectl logs` 只是起点**：它的输出可以直接喂给 `awk`/`grep` 做统计，但这套做法依赖日志格式稳定；一旦需要长期保留与跨 Pod 关联，就得上集中式日志系统。最容易被忽略的两个坑：`<pod-name>` 是占位符不是命令的一部分；`-f` 放进 CI 会让流水线永不结束。
- 一句话概括：把 `--tail`、`--since`、`-f`、`-l`、`--timestamps` 五个参数的自由组合练熟，`kubectl logs` 就够应付大部分现场排障。
