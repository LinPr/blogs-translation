# 用容器做配置管理

> 原文标题：Configuration management with Containers
> 原文链接：https://kubernetes.io/blog/2016/04/configuration-management-with-containers/
> 发布日期：2016-04-04
> 原文作者：Paul Morie（Red Hat）

---

## 核心要点

- Kubernetes 1.2 新增 `ConfigMap` 资源，专门承载**非机密**的普通配置；机密和密钥仍归 Secrets 管。
- ConfigMap 的数据模型就是一组 key-value，但它刻意同时支持**细粒度**（property-like）和**粗粒度**（file-like，整段配置文件）两种形态。
- 下发到 Pod 有三条路径：命令行参数、环境变量、挂载成 Volume 里的文件；一份 ConfigMap 可以同时用多种方式被消费。
- 与 Secret 的关键差异在序列化：Secret 的 value 是 byte array（base64），肉眼不可读；ConfigMap 的 value 是字符串，YAML/JSON 里直接可读。
- `kubectl create configmap` 支持 `--from-literal`、`--from-file`、`--from-file=<dir>` 三种来源，且可在同一条命令里混用、重复。

## 导读

这篇是「Kubernetes 1.2 新特性」系列七篇中的一篇，回答的是 1.2 之前一个很具体的空缺：Secret 能把凭证从应用里剥出去，但普通配置没有归宿，只能塞进镜像或环境变量里硬编码。ConfigMap 就是为了填这个洞而生的。读完你能说清 ConfigMap 的数据模型为什么同时保留两种粒度、三种消费方式各自适合什么场景，以及它和 Secret 在存储与可读性上的取舍。文中还给了一份完整可抄的 YAML：同一份 ConfigMap 既喂环境变量又喂配置文件目录。

---

***编者注：**这是[「深入解读 Kubernetes 1.2 新特性」系列](https://kubernetes.io/blog/2016/03/five-days-of-kubernetes-12)的第七篇。*

写应用时把**应用代码**和**配置**分开是一项[良好实践](http://12factor.net/config)。我们希望让应用作者在 Kubernetes 里也能轻松套用这个模式。虽然 Secrets API 已经能把凭证、密钥这类信息从应用中分离出来，但过去并不存在任何对象来承载普通的、非机密的配置。在 [Kubernetes 1.2](https://github.com/kubernetes/kubernetes/blob/master/CHANGELOG.md/#v120) 中，我们新增了一个 API 资源 `ConfigMap`，专门处理这类配置数据。

#### **ConfigMap 基础**

ConfigMap API 在概念上很简单。从数据角度看，ConfigMap 类型就是一组 key-value 对。应用的配置方式各不相同，因此我们必须在「用户如何存储和消费配置数据」上保持灵活。在一个 Pod 里消费 ConfigMap 有三种方式：

- 命令行参数
- 环境变量
- Volume 里的文件

这些方式天然适合对配置数据做不同的建模。为了尽可能灵活，我们让 ConfigMap 同时容纳细粒度（fine-grained）和/或粗粒度（coarse-grained）的数据。进一步说，因为应用读取配置设置的来源既有环境变量也有配置文件，我们让 ConfigMap 支持这两种访问方式。下面看一个同时包含两类配置的 ConfigMap 示例：

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  Name: example-configmap
data:
  # property-like keys
  game-properties-file-name: game.properties
  ui-properties-file-name: ui.properties

  # file-like keys
  game.properties: |
    enemies=aliens
    lives=3
    enemies.cheat=true
    enemies.cheat.level=noGoodRotten
    secret.code.passphrase=UUDDLRLRBABAS
    secret.code.allowed=true
    secret.code.lives=30
  ui.properties: |
    color.good=purple
    color.bad=yellow
    allow.textmode=true
    how.nice.to.look=fairlyNice
```

用过 Secrets 的用户会发现上手 ConfigMap 很容易——两者非常相似。这两个 API 的一个主要差异是：Secret 的 value 以 byte array 形式存储，以便承载 SSH 密钥之类的二进制内容；在 JSON 和 YAML 里，byte array 会被序列化成 base64 编码的字符串，也就是说，光看序列化后的形态并不容易判断 Secret 里到底是什么。而 ConfigMap 只打算承载配置信息、不承载二进制，所以 value 以字符串存储，在序列化形态下就是可读的。

> 💡 **译注**：这个「byte array vs string」的差异不只是美观问题，它决定了两类对象在流水线里的处理方式。Secret 走 base64 是为了能安全承载任意字节（比如 PEM 私钥里不可打印的换行与结构），代价是 `kubectl get secret -o yaml` 出来的内容必须再解码才能读；ConfigMap 放弃二进制能力换取「所见即所得」，因此不要把证书、私钥塞进 ConfigMap——那既不安全，也会因为编码/换行问题在挂载后失效。

我们希望创建 ConfigMap 和往里存数据一样灵活。为此我们新增了 `kubectl create configmap` 命令，它提供三种指定 key-value 的方式：

- 直接指定 key 和 value 字面量
- 指定单个文件
- 指定一个目录，为其中每个文件生成一个 key

这些选项可以在同一条命令里混合、搭配、重复使用：

```bash
$ kubectl create configmap my-config \
  --from-literal=literal-key=literal-value \
  --from-file=ui.properties \
  --from-file=path/to/config/dir
```

消费 ConfigMap 同样简单，对用过 Secrets 的人来说也不陌生。下面这个 Deployment 示例用上面的 ConfigMap 跑一个假想的游戏服务器：

```yaml
apiVersion: extensions/v1beta1
kind: Deployment
metadata:
  name: configmap-example-deployment
  labels:
    name: configmap-example-deployment
spec:
  replicas: 1
  selector:
    matchLabels:
      name: configmap-example
  template:
    metadata:
      labels:
        name: configmap-example
    spec:
      containers:
      - name: game-container
        image: imaginarygame
        command: ["game-server", "--config-dir=/etc/game/cfg"]
        env:
        # consume the property-like keys in environment variables
        - name: GAME_PROPERTIES_NAME
          valueFrom:
            configMapKeyRef:
              name: example-configmap
              key: game-properties-file-name
        - name: UI_PROPERTIES_NAME
          valueFrom:
            configMapKeyRef:
              name: example-configmap
              key: ui-properties-file-name
        volumeMounts:
        - name: config-volume
          mountPath: /etc/game
      volumes:
      # consume the file-like keys of the configmap via volume plugin
      - name: config-volume
        configMap:
          name: example-configmap
          items:
          - key: ui.properties
            path: cfg/ui.properties
          - key: game.properties
            path: cfg/game.properties
      restartPolicy: Never
```

在上面的例子中，这个 Deployment 通过两种不同机制使用了 ConfigMap 的 key：ConfigMap 里 property-like 的 key 被当作环境变量注入 Deployment 模板中唯一那个容器，file-like 的 key 则填充了一个 Volume。更详细的说明见 [ConfigMap 文档](https://kubernetes.io/docs/user-guide/configmap/)。

下图是同一份 ConfigMap 被三条路径同时消费的关系，注意「property-like key 走 env、file-like key 走 volume」这条对应关系是本例的核心：

![ConfigMap 本身只是一组 key-value，consumer 侧的三种注入方式决定了这些 key 最终以环境变量还是文件的形式出现在容器里；最右一列的命令行参数通常只是引用前面注入的变量。](/images/posts/kubernetes/071-configuration-management-with-containers/01-consume.svg)

我们希望这些基础原语用起来足够顺手，也期待看到大家用 ConfigMap 做出什么。感谢为这个特性提供反馈的社区成员，特别感谢 Tamer Tas 在 ConfigMap 提案与实现上做出的出色贡献。

如果你对 Kubernetes 和配置管理感兴趣，欢迎参与：

- 我们的 Configuration [Slack 频道](https://kubernetes.slack.com/messages/sig-configuration/)
- 我们的 [Kubernetes Configuration Special Interest Group](https://groups.google.com/forum/#!forum/kubernetes-sig-config) 邮件列表
- Configuration「Special Interest Group」，每周三太平洋时间上午 10 点（10h00）在 [SIG-Config hangout](https://hangouts.google.com/hangouts/_/google.com/kube-sig-config) 开会

当然，想了解项目整体情况，请访问 [www.kubernetes.io](http://www.kubernetes.io/)，并在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio)。

## 总结

- ConfigMap 的定位很窄但很关键：只管**非机密**配置。凭证、私钥、token 一律留在 Secret，混用会同时牺牲安全性和正确性。
- 一个对象两种粒度是它的设计要点。把「整份 `.properties` / `.conf` 当成一个 value」和「一个开关就是一个 value」放在同一个 ConfigMap 里，是为了让同一份数据既能挂成文件，也能单独取某个 key 注入环境变量。
- 环境变量的注入发生在容器**创建时**，Volume 挂载的文件则会随 ConfigMap 更新而同步（kubelet 侧有延迟）。需要热更新的配置应该走 Volume，而不是 env。
- 踩坑点：`items` 不写时整个 ConfigMap 的 key 都会挂进目录；写了 `items` 就变成了白名单，未列出的 key 不会出现。示例里显式列了两项，正是为了让文件路径从 key 名重排到 `cfg/` 子目录下。
- 这套 API 在 1.2 是首次登场，`extensions/v1beta1` 这类 apiVersion 在后续版本里陆续被替换；读老 YAML 时要留意版本迁移，而不是照抄。
