# 用 CyberArk Conjur 与 ESO 的集成提升 Kubernetes 的安全性与灵活性

> 原文标题：Enhancing Kubernetes security and flexibility with the CyberArk Conjur and ESO Integration
> 原文链接：https://www.cncf.io/blog/2024/09/12/enhancing-kubernetes-security-and-flexibility-with-the-cyberark-conjur-and-eso-integration/
> 发布日期：2024-09-12

---

## 核心要点

- Conjur 与 External Secrets Operator（ESO）打通后，Conjur 里的密钥可以被自动同步成 Kubernetes Secret，应用不需要感知 Conjur 的存在。
- 集成采用 JWT 认证而非 API Key：ESO 拿 Kubernetes 签发的 ServiceAccount token 向 Conjur 证明身份，省掉了「再存一份长期凭据」的问题。
- 整个示例只需要 3 个 Conjur 策略文件（认证器、应用身份、密钥变量），加上 1 个 SecretStore 和 1 个 ExternalSecret，就能把 4 个数据库密钥注入 Pet Store Demo。
- ESO 工作在集群 / 命名空间层级、产出的是 Kubernetes Secret；而 Secrets Store CSI Driver 走 volume 挂载、不落 Secret——两者定位不同，Conjur 都支持。
- 任何 v0.9.17 及以上的 ESO 版本都支持该集成，默认安装即取最新版；用 Helm 一条命令即可完成 Conjur OSS 与 ESO 的部署。

## 导读

密钥管理最难的部分从来不是「存」，而是「在正确的时间、只让正确的进程拿到」。这篇文章把这个问题落到 Kubernetes 上：Conjur 负责保管密钥，ESO 负责把密钥搬运进集群，两者之间用一种不需要额外保管凭据的方式互相认证。文章是一份可以照着敲的实操记录——从用 Helm 装一个 Conjur OSS 实例、写三份策略、配 JWT 认证器，到装 ESO、建 SecretStore / ExternalSecret，最后用一个 Pet Store Demo 验证数据库凭据确实来自 Conjur。读完你会得到一条完整的链路图，以及每一步为什么必须这么做的解释。

---

## 开场

在当下这个节奏极快的 DevOps 与云原生应用世界里，安全地管理密钥至关重要。作为被广泛信任的密钥管理方案，CyberArk Conjur 迈出了重要一步：它与 External Secrets Operator（ESO）实现了无缝集成。这次合作把两边的长处合到一起——Conjur 强健的密钥管理能力，以及 ESO 跨 Kubernetes 集群处理密钥的灵活性。

在 CyberArk，我们一直努力提供让企业能保护其最敏感信息的工具。同时我们也尽力确保信息在需要的时候可以被访问，并且只被获得授权的个人或进程访问。从某种意义上说，这才是密钥管理中更具挑战性的部分，尤其是当你考虑到进程可能运行在多少种「地方」——公有云、私有云、混合云、SaaS 服务、本地负载，等等。这正是 Conjur 团队提供多种 API 与原生集成的原因：让应用可以在需要的那一刻无缝取到自己需要的密钥。

随着云原生生态的爆发式增长，特别是 Kubernetes 及其各种发行版（如 OpenShift、Tanzu）的普及，有一个开源项目在处理这一挑战上成了主要玩家——External Secrets Operator（ESO）。ESO 是[云原生计算基金会（CNCF）](https://www.cncf.io/)旗下的开源项目，与 Kubernetes 的开发同属一个基金会。ESO 之所以流行，是因为它是一个开箱即用的系统：把它加进 Kubernetes 集群，它就能负责从众多密钥管理系统中取回密钥，并无缝提供给集群里运行的工作负载。

> （旁注：用 [Kubernetes Secrets Store CSI Driver](https://secrets-store-csi-driver.sigs.k8s.io/) 也能达到类似效果，[Conjur](https://github.com/cyberark/conjur-k8s-csi-provider) 同样支持它。两者的优劣不在本文讨论范围内，但主要差别在于：CSI driver 把密钥挂载进 Pod，需要卷，并且不使用 Kubernetes Secret；而 ESO 工作在集群 / 命名空间层级，使用的是 Kubernetes Secret。）

我们很高兴地宣布，最近我们与 ESO 维护者团队合作，增强了对「通过 ESO 从 Conjur 取密钥」的支持。本文会带你搭建一套 Kubernetes 环境，其中有一个应用使用存放在 Conjur 里、由 ESO 提供的密钥。

我们直接开始吧！

## 场景准备

> **注意**：本实操篇技术性较强、代码量不小，面向已经熟悉 Kubernetes 和 shell 脚本的读者。

*一个脚本化的 demo 位于* [https://github.com/conjurdemos/Accelerator-K8s-External-Secrets/](https://github.com/conjurdemos/Accelerator-K8s-External-Secrets/)，*它简化了搭建概念验证的过程，无须深入所有细节。本文则把每一步都讲透，适合想搞清楚每一步到底发生了什么的人。*

在本次 demo 中，我们使用 Docker Desktop 内置的 Kubernetes 发行版。你可以在 Settings 界面里启用它。为了演示 Conjur 与 ESO 在 Kubernetes 环境中的用法，我们会部署一个依赖数据库连接信息才能启动的应用。然后让 ESO 从 Conjur 取回这些信息，注入 Kubernetes Secret，应用再从那里读取。

应用选用我们的 Pet Store Demo。代码在 <https://github.com/conjurdemos/pet-store-demo>，镜像在 DockerHub 上是 [cyberark/demo-app](https://hub.docker.com/r/cyberark/demo-app)。这个应用需要 4 个密钥作为环境变量：DB_URL、DB_USERNAME、DB_PASSWORD 和 DB_PLATFORM。我们希望把这些值存在一个安全的地方，所以先从搭建 Conjur 作为密钥存储开始。

## 搭建 Conjur 实例

我们可以用 Conjur OSS 的 [Helm chart](https://github.com/cyberark/conjur-oss-helm-chart/tree/main/conjur-oss) 把 Conjur OSS 实例直接装进 Kubernetes 集群。如果你已经有 Conjur 实例，可以跳到下一节（*配置 Conjur*）。

```
$ CONJUR_NAMESPACE=conjur
$ kubectl create namespace "$CONJUR_NAMESPACE"
$ DATA_KEY="$(docker run --rm cyberark/conjur data-key generate)"
$ helm repo add cyberark https://cyberark.github.io/helm-charts
$ helm install -n "$CONJUR_NAMESPACE" --set dataKey="$DATA_KEY" --set authenticators="authn\,authn-jwt/eso" conjur cyberark/conjur-oss
$ CONJUR_ACCOUNT=demo
$ POD_NAME=$(kubectl get pods --namespace "$CONJUR_NAMESPACE" \
            -l "app=conjur-oss,release=conjur" \
            -o jsonpath="{.items[0].metadata.name}")
# This will create an account and print the API key. Store this in a safe place.
$ kubectl exec --namespace $CONJUR_NAMESPACE \
              $POD_NAME \
              --container=conjur-oss \
              -- conjurctl account create $CONJUR_ACCOUNT | tail -1
```

现在你的本地 Kubernetes 集群里已经跑着一个 Conjur 实例了。要用 Pet Store Demo 需要的密钥来配置 Conjur，我们必须通过 Conjur CLI 连上它。既然 Conjur 装在 Kubernetes 里，那我们就在同一个命名空间里建一个 Pod，在里面跑 CLI。

把下面内容保存为 cli.yml：

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: conjur-cli
  labels:
    app: conjur-cli
spec:
  replicas: 1
  selector:
    matchLabels:
      app: conjur-cli
  template:
    metadata:
      name: conjur-cli
      labels:
        app: conjur-cli
    spec:
      containers:
      - name: conjur-cli
        image: cyberark/conjur-cli:8
        command: ["sleep"]
        args: ["infinity"]
```

然后执行下面的命令，创建文件里定义的 Conjur CLI deployment：

```
$ kubectl apply -f cli.yml -n $CONJUR_NAMESPACE
```

接下来，取到新建 CLI Pod 的名字，并登录 Conjur 实例。

```
$ CLI_POD_NAME=$(kubectl get pods --namespace "$CONJUR_NAMESPACE" -l "app=conjur-cli" -o jsonpath="{.items[0].metadata.name}")
$ CONJUR_URL=https://conjur-conjur-oss.$CONJUR_NAMESPACE.svc.cluster.local
$ kubectl exec -n $CONJUR_NAMESPACE $CLI_POD_NAME -ti -- conjur init -a $CONJUR_ACCOUNT -u $CONJUR_URL --self-signed
# Now login. When prompted for a password, paste in the API key returned from when you created the account above
$ kubectl exec -n $CONJUR_NAMESPACE $CLI_POD_NAME -ti -- conjur login -i admin
```

现在我们有一个跑着 CLI 的 Pod，并且已经以管理员身份登录 Conjur 实例。可以开始创建策略和变量了！

## 配置 Conjur

我们需要让 Conjur 做到三件事：

1. 存放 demo 应用需要的密钥。
2. 允许 External Secrets Operator 向 Conjur 认证。
3. 允许 External Secrets Operator 取回 demo 应用的密钥。

为了避免再存一个用于访问 Conjur 的 API Key（那又是一个需要管理的密钥），我们改用 Kubernetes 原生的 Service Account Token 让 ESO 向 Conjur 认证。先创建一个 Conjur 策略文件，定义一个供 ESO 使用的 JWT 认证器。创建下面的文件并保存为 authn-jwt.yml：

```
- !policy
  id: conjur/authn-jwt/eso
  annotations:
    description: Configuration for AuthnJWT service
  body:
    - !webservice

    # - !variable jwks-uri
    - !variable public-keys
    - !variable issuer
    - !variable token-app-property
    - !variable identity-path
    - !variable audience

    # Group of applications that can authenticate using this JWT Authenticator
    - !group users
  
    - !permit
      role: !group users
      privilege: [ read, authenticate ]
      resource: !webservice

    - !webservice status
   
    # Group of users who can check the status of the JWT Authenticator
    - !group operators
   
    - !permit
      role: !group operators
      privilege: [ read ]
      resource: !webservice status
```

接着创建另一个文件 authn-jwt-apps.yml。我们这里把命名空间叫 “demo-app”，把 ServiceAccount 叫 “demo-app-sa”：

```
- !policy
  id: conjur/authn-jwt/eso/apps
  annotations:
    description: Identities permitted to authenticate with the AuthnJWT service
  body:
    - !group

    - &hosts
      - !host
        id: system:serviceaccount:demo-app:demo-app-sa
        annotations:
          authn-jwt/eso/sub: system:serviceaccount:demo-app:demo-app-sa

    - !grant
        role: !group
        members: *hosts

- !grant
    role: !group conjur/authn-jwt/eso/users
    member: !group conjur/authn-jwt/eso/apps
```

现在创建第三个、也是最后一个策略文件，用来定义应用需要的密钥，并授予 ESO 访问权限。保存为 secrets.yml：

```
- !policy
  id: secrets
  body:
    - &variables
      - !variable db/url
      - !variable db/username
      - !variable db/password
      - !variable db/platform

    - !group users

    - !permit
      resources: *variables
      role: !group users
      privileges: [ read, execute ]

- !grant
  role: !group secrets/users
  members:
    - !host conjur/authn-jwt/eso/apps/system:serviceaccount:demo-app:demo-app-sa
```

现在我们要把这些文件复制到 CLI Pod 里并加载进 Conjur。假设你用的是上一步创建的 Conjur 实例，命令如下：

```
$ kubectl cp -n $CONJUR_NAMESPACE authn-jwt.yml $CLI_POD_NAME:/
$ kubectl cp -n $CONJUR_NAMESPACE authn-jwt-apps.yml $CLI_POD_NAME:/
$ kubectl cp -n $CONJUR_NAMESPACE secrets.yml $CLI_POD_NAME:/

$ kubectl exec -n $CONJUR_NAMESPACE $CLI_POD_NAME -- conjur policy load -b root -f authn-jwt.yml
$ kubectl exec -n $CONJUR_NAMESPACE $CLI_POD_NAME -- conjur policy load -b root -f authn-jwt-apps.yml
$ kubectl exec -n $CONJUR_NAMESPACE $CLI_POD_NAME -- conjur policy load -b root -f secrets.yml
```

接下来，把刚创建的那些变量填上值。先填 JWT 认证器需要的几个——它们让 Conjur 能够验证「这个 JWT 确实是 Kubernetes 签发的」。

```
# Get the necessary JWT info from the Kubernetes API
$ ISSUER="$(kubectl get --raw /.well-known/openid-configuration | jq -r '.issuer')"
$ JWKS_URI="$(kubectl get --raw /.well-known/openid-configuration | jq -r '.jwks_uri')"
$ kubectl get --raw "$JWKS_URI" > jwks.json
$ kubectl cp -n $CONJUR_NAMESPACE jwks.json $CLI_POD_NAME:/
$ kubectl exec -n $CONJUR_NAMESPACE $CLI_POD_NAME -- conjur variable set -i "conjur/authn-jwt/eso/token-app-property" -v "sub"
$ kubectl exec -n $CONJUR_NAMESPACE $CLI_POD_NAME -- conjur variable set -i "conjur/authn-jwt/eso/issuer" -v "$ISSUER"
$ kubectl exec -n $CONJUR_NAMESPACE $CLI_POD_NAME -- conjur variable set -i "conjur/authn-jwt/eso/public-keys" -v "{\"type\":\"jwks\", \"value\":$(cat jwks.json)}"
$ kubectl exec -n $CONJUR_NAMESPACE $CLI_POD_NAME -- conjur variable set -i "conjur/authn-jwt/eso/identity-path" -v "conjur/authn-jwt/eso/apps"
$ kubectl exec -n $CONJUR_NAMESPACE $CLI_POD_NAME -- conjur variable set -i "conjur/authn-jwt/eso/audience" -v "https://conjur-conjur-oss.$CONJUR_NAMESPACE.svc.cluster.local"
```

> 💡 **译注**：这套流程的关键在 `sub` 这个 claim。Kubernetes 为每个 ServiceAccount 签发的 JWT 里，`sub` 就是 `system:serviceaccount:<namespace>:<name>`；Conjur 用集群的 JWKS 公钥验签、核对 issuer 与 audience，再拿这个 `sub` 去匹配策略里声明的 host 身份。也就是说，认证凭据是**短时效、可自动轮换、不需要人工保管**的——这比在 ESO 里塞一个长期 API Key 要安全得多，也省掉了「密钥管理器的凭据自己也要被管理」的递归难题。

*注意：我们需要确保 JWT 认证器在 Conjur 配置里是启用的。（在「配置 Conjur」一节里，我们是通过 `helm install` 命令的 `authenticators` 属性做到的。如果你用的是另一个 Conjur 实例，请按[文档](https://docs.cyberark.com/conjur-open-source/Latest/en/Content/Operations/Services/authentication-types.htm)里「**Step 2:** Allowlist the **authenticators**」一节的步骤启用它。简而言之：把 “authn-jwt/eso” 加到 Conjur 容器的 “CONJUR_AUTHENTICATORS” 环境变量里。）*

现在可以给 demo 应用的密钥填值了。稍后我们还会用同样的值去配置数据库服务。

```
$ kubectl exec -n $CONJUR_NAMESPACE $CLI_POD_NAME -- conjur variable set -i "secrets/db/url" -v "postgresql://db.demo-app.svc.cluster.local:5432/demo-app"
$ kubectl exec -n $CONJUR_NAMESPACE $CLI_POD_NAME -- conjur variable set -i "secrets/db/username" -v "db-user"
$ kubectl exec -n $CONJUR_NAMESPACE $CLI_POD_NAME -- conjur variable set -i "secrets/db/password" -v "P0stgre5P@ss%"
$ kubectl exec -n $CONJUR_NAMESPACE $CLI_POD_NAME -- conjur variable set -i "secrets/db/platform" -v "postgres"
```

## 安装 ESO

现在在集群里装上 ESO，让它充当从 Conjur 拉取密钥的中间人。v0.9.17 之后的任何版本都可以，默认会安装最新版本。

```
$ helm repo add external-secrets https://charts.external-secrets.io
$ helm install external-secrets external-secrets/external-secrets -n external-secrets --create-namespace
```

我们还需要一个 Kubernetes 命名空间来放 demo 应用相关的所有对象。现在就建一个。这样做的好处是：如果以后要给另一个命名空间里的应用提供密钥，可以各自使用独立的 ESO store。记住，访问密钥的进程数永远是越少越好——在这个例子里，只有 demo 应用的命名空间需要这些密钥。

```
$ kubectl create namespace demo-app
```

接着加载一些配置，让 ESO 知道如何用 Kubernetes ServiceAccount token 连接 Conjur。把下面内容粘进编辑器，保存为 service-account.yml：

```
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: demo-app-sa
  namespace: demo-app
---
apiVersion: v1
kind: Secret
type: kubernetes.io/service-account-token
metadata:
  name: demo-app-sa-secret
  namespace: demo-app
  annotations:
    kubernetes.io/service-account.name: "demo-app-sa"
```

现在需要创建一个 SecretStore，告诉 ESO 如何用我们刚创建、并且已被授予 demo 应用密钥访问权限的 Service Account Token “demo-app-sa” 去连 Conjur。但在这之前，你得先把它里面的 CA bundle 值换成 Conjur 使用的 CA 证书——因为我们用的是自签名证书，ESO 不会默认信任它。可以这样取值：

```
kubectl get secret -n conjur conjur-conjur-ssl-ca-cert -o jsonpath="{.data['tls\.crt']}"
```

然后把下面的内容保存为 “eso-jwt-provider.yml”。注意，如果你用的是不同设置，需要替换其中的 URL 和其他连接信息。

```
---
apiVersion: external-secrets.io/v1beta1
kind: SecretStore
metadata:
  name: conjur-jwt
  namespace: demo-app
spec:
  provider:
    conjur:
      url: https://conjur-conjur-oss.conjur.svc.cluster.local
      caBundle: # Paste output of the previous command here
      auth:
        jwt:
          account: demo
          serviceID: eso
          serviceAccountRef:
            name: demo-app-sa
            audiences:
              - https://conjur-conjur-oss.conjur.svc.cluster.local
```

把这些 manifest 加载进 Kubernetes：

```
$ kubectl apply -f service-account.yml
$ kubectl apply -f eso-jwt-provider.yml
```

到这里 ESO 的基础配置就绪了，接下来安装 demo 应用。

## Demo 应用

在创建 demo 应用之前，先建好它要连的数据库服务。这里用的凭据与前面写进 Conjur 变量的完全一致。

```
$ helm repo add bitnami https://charts.bitnami.com/bitnami
$ helm install postgresql bitnami/postgresql -n demo-app --set "auth.username=db-user" --set "auth.password=P0stgre5P@ss%" --set "auth.database=demo-app" --set "fullnameOverride=db" --set "tls.enabled=true" --set "tls.autoGenerated=true"
```

把下面的 manifest 保存为 “demo-app.yml”：

```
---
apiVersion: v1
kind: Service
metadata:
  name: demo-app
  namespace: demo-app
  labels:
    app: demo-app
spec:
  ports:
  - protocol: TCP
    port: 8080
    targetPort: 8080
  selector:
    app: demo-app
  type: NodePort
---
apiVersion: apps/v1
kind: Deployment
metadata:
  labels:
    app: demo-app
  name: demo-app
  namespace: demo-app
spec:
  replicas: 1
  selector:
    matchLabels:
      app: demo-app
  template:
    metadata:
      labels:
        app: demo-app
    spec:
      serviceAccountName: demo-app-sa
      containers:
      - name: demo-app
        image: cyberark/demo-app:latest
        imagePullPolicy: IfNotPresent
        ports:
        - name: http
          containerPort: 8080
        readinessProbe:
          httpGet:
            path: /pets
            port: http
          initialDelaySeconds: 15
          timeoutSeconds: 5
        env:
          - name: DB_URL
            valueFrom:
              secretKeyRef:
                name: db-credentials
                key: url
          - name: DB_USERNAME
            valueFrom:
              secretKeyRef:
                name: db-credentials
                key: username
          - name: DB_PASSWORD
            valueFrom:
              secretKeyRef:
                name: db-credentials
                key: password
          - name: DB_PLATFORM
            valueFrom:
              secretKeyRef:
                name: db-credentials
                key: platform
```

可以看到，这个应用从 Kubernetes Secret 里取环境变量。但我们还没创建任何 Secret！现在给 ESO 加配置，指示它把这些 Secret 从 Conjur 同步进 Kubernetes，好让应用能读到。

把下面的内容保存为 “external-secret.yml”：

```
---
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: external-secret
  namespace: demo-app
spec:
  # Optional: refresh the secret at an interval
  # refreshInterval: 10s
  secretStoreRef:
    name: conjur-jwt
    kind: SecretStore
  target:
    # The Kubernetes secret that will be created
    name: db-credentials
    creationPolicy: Owner
  data:
  # The keys in the Kubernetes secret that will be populated,
  # along with the path of the Conjur secret that will be used
  - secretKey: url
    remoteRef:
      key: secrets/db/url
  - secretKey: username
    remoteRef:
      key: secrets/db/username
  - secretKey: password
    remoteRef:
      key: secrets/db/password
  - secretKey: platform
    remoteRef:
      key: secrets/db/platform
```

接下来是见证奇迹的时刻：把这些文件加载进 Kubernetes。

```
$ kubectl apply -f external-secret.yml
$ kubectl apply -f demo-app.yml
```

如果一切顺利，你应该能在 demo 应用的日志里看到启动成功的消息：

```
$ DEMO_POD_NAME=$(kubectl get pods --namespace demo-app -l "app=demo-app" -o jsonpath="{.items[0].metadata.name}")
$ kubectl logs $DEMO_POD_NAME -n demo-app
```

这说明应用已经能用 Conjur 里存的凭据成功连上数据库。你甚至可以部署一个带 `curl` 的 Pod，对应用发一次测试请求来验证它是否工作：

```
---
apiVersion: v1
kind: Pod
metadata:
  name: curl
  labels:
    name: curl
spec:
  containers:
  - name: curl
    image: curlimages/curl:latest
    imagePullPolicy: Always
    command: ["sh", "-c", "tail -f /dev/null"]
```

应用这个文件之后，执行：

```
$ kubectl exec curl -- curl -X POST -H 'Content-Type: application/json' --data '{"name":"Accelerator Alice"}' http://demo-app.demo-app.svc.cluster.local:8080/pet
$ kubectl exec curl -- curl http://demo-app.demo-app.svc.cluster.local:8080/pets
```

第一条请求应该能成功创建一个新的 “pet”，第二条请求再把它读出来。这说明应用确实是用「存在 Conjur 里、从 Conjur 取回」的凭据在操作数据库。

链路拉直后大概是这样：

{{< figure src="/images/posts/cncf/928-enhancing-kubernetes-security-and-flexibility-with-the-cyberark-conjur-and-eso-integration/01-eso-conjur-flow.svg"
    caption="Conjur 与 ESO 的取密钥链路：ESO 用 ServiceAccount token 通过 authn-jwt 认证后读取 Conjur 变量，再按 ExternalSecret 的映射写成 Kubernetes Secret，供 Pod 以 secretKeyRef 消费。" >}}

就这些了！还有大量选项没用上——比如你可以调整 external-secret.yml 的 spec，用正则搜索或按 annotation 匹配，一次性拉取多个 Conjur 密钥；不过这需要去翻文档。希望本文能成为一个有用的起点，让你对 Conjur 与 ESO 的集成如何运作有一个深入的理解。

如果你读到了最后，谢谢你！你很棒 💪
现在，去把你的软件搞安全吧！

[Shlomo Heigh](https://developer.cyberark.com/blog/author/sheigh/)

Shlomo 是 CyberArk 的资深软件工程师，从事 Conjur Secrets Manager 相关的工作。他是开源与 AppSec 的爱好者，CNCF TAG Security 成员，也是多个 OWASP 项目的贡献者。业余时间他陪伴妻子和女儿、玩 3D 打印、做木工或者去徒步。

---

## 总结

- **分工清晰**：Conjur 只负责「保管 + 授权」，ESO 负责「搬运 + 落地成 Kubernetes Secret」，应用代码完全不需要改动，继续用 `secretKeyRef` 消费即可。
- **认证方式是这套集成的核心**：用 ServiceAccount token 走 JWT 认证，等于把「谁来取密钥」绑定到 Kubernetes 自身的身份体系上，避免引入需要人工轮换的长期凭据。
- **策略要写三层**：认证器定义（谁能认证、怎么验签）、应用身份（哪个 ServiceAccount 对应哪个 Conjur host）、密钥变量与授权（哪些 host 能读哪些变量），缺一层链路就断。
- **容易踩的坑**：Conjur 自签证书时 SecretStore 里必须填 `caBundle`，否则 ESO 连不上；JWT 认证器必须在 Conjur 启动时通过 `CONJUR_AUTHENTICATORS` 或 Helm 的 `authenticators` 显式启用，否则认证会直接失败。
- **边界**：这套方案要求 ESO 与 Conjur 网络可达且 Conjur 版本支持 JWT 认证器；如果需要「密钥不落 Kubernetes Secret」，那就该换 CSI Driver 那条路线，而不是硬改 ESO。
