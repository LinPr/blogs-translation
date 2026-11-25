# 如何用 OPA 强制执行 Kubernetes 网络访问安全策略

> 原文标题：How to enforce Kubernetes network security policies using OPA
> 原文链接：https://www.cncf.io/blog/2020/09/09/how-to-enforce-kubernetes-network-security-policies-using-opa/
> 发布日期：2020-09-09
> 原文作者：Mohammed Ahmed（Magalix，原文首发于 Magalix 博客）

---

## 核心要点

- OPA 集成 Kubernetes 的方式是作为 admission controller：拦截对 API Server 的 create/modify/delete 请求，用内存中的 Rego 策略求值，通过则对象落盘，拒绝则把 `deny[msg]` 里的理由回给用户。
- 用例一解决「网络策略根本没被创建」：Rego 同时读 Pod 的 labels 与集群里 `networkpolicies` 的 `podSelector.matchLabels`，一旦 `app=prop` 的 Pod 找不到对应的 NetworkPolicy 就拒绝创建，实际报错是 `admission webhook "validating-webhook.openpolicyagent.org" denied the request: ...`。
- 前提是 NetworkPolicy 对象要先被复制进 OPA：给 kube-mgmt sidecar 加 `--replicate-cluster=networking.k8s.io/v1/networkpolicies`，参数格式是「API 类型 + `/` + 小写复数对象名」。
- 用例二解决「策略存在但内容不对」：只查存在性挡不住 `tier=test` 这种放行来源，需要第二个策略校验 `spec.ingress` 中只允许 `app=frontend`，并限制 ingress 规则数与 `from` 条目数都不得超过 1。
- Rego 里同名规则的多个定义之间是逻辑 **OR**，所以把三个「发现问题」的 `ensure` 规则并列、再由 `deny` 引用 `ensure`，就实现了「任一条件成立即拒绝」。
- 部署后用 `kubectl get cm <name> -o json | jq '.metadata.annotations'` 检查 `openpolicyagent.org/policy-status` 是否为 `{"status":"ok"}`，能在策略真正生效前发现 Rego 语法错误。

## 导读

这篇文章回答一个很具体的问题：NetworkPolicy 写了但没生效（或者压根没被创建），怎么在 Pod 落地之前就拦住。作者用两个可以照着手敲的实验来演示：第一个用 OPA 拒绝「缺少配套 NetworkPolicy 的 Pod」，第二个用 OPA 拒绝「配了 NetworkPolicy 但放行范围不对的 NetworkPolicy」。中间穿插了 Rego 的写法细节，尤其是「为什么校验数组里元素是否存在必须写辅助函数」这一条，是 Rego 新手最容易踩的坑。读完你能自己写出一个拦截 API 写请求的准入策略，并知道怎么验证它被 OPA 正确加载。

---

本文是 [Open Policy Agent（OPA）](https://www.magalix.com/blog/introducing-policy-as-code-the-open-policy-agent-opa)系列文章的一篇，假定你已经熟悉 Kubernetes 和 OPA。如果还没有，或者需要复习，请先看本系列已发布的文章。

今天我们准备用 OPA 来校验 [Kubernetes Network Policies](https://www.magalix.com/blog/kubernetes-network-policies-101)。简而言之，Kubernetes 里的 network policy 让你可以对 Pod 之间的互通施加限制。比如你可以要求：一个 Pod 要想连上数据库 Pod，它必须带有 `app=web` 标签。这类做法有助于缩小集群的攻击面。然而，策略的价值取决于它是否真的被执行。如果你的 YAML 文件里躺着一份写得很漂亮、但从未 apply 到集群的网络策略，那它毫无用处。同理，如果创建策略时漏掉了关键要素，也一样是风险。OPA 能帮你缓解这些风险。本文给出两个动手实验来说明整个过程。

## 用例 1：在创建 Pod 之前确保网络策略已经存在

在这个场景里，你的应用 Pod 承载着需要额外保护的专有代码。作为安全方案的一部分，你需要确保除了前端 Pod 之外，任何 Pod 都不允许访问你的应用。

## 创建网络策略

你创建一条施加该限制的网络策略，大致如下：

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
 name: app-inbound-policy
 namespace: default
spec:
 podSelector:
  matchLabels:
   app: prop
 ingress:
  - from:
   - podSelector:
     matchLabels:
      app: frontend
   ports:
    - protocol: TCP
     port: 80
```

## 验证网络策略按预期生效

我们来搭一个快速实验，确认策略确实在位。先创建一个 Deployment 来产生受保护的 Pod。为简单起见，假定受保护应用用的镜像是 nginx。Deployment 文件大致如下：

```yaml
---
apiVersion: apps/v1
kind: Deployment
metadata:
 name: prop-deployment
 namespace: default
spec:
 selector:
  matchLabels:
   app: prop
 replicas: 2
 template:
  metadata:
   labels:
    app: prop
  spec:
   containers:
   - name: nginx
    image: nginx:1.14.2
    ports:
    - containerPort: 80
---
apiVersion: v1
kind: Service
metadata:
 name: prop-svc
 namespace: default
spec:
 selector:
  app: prop
 ports:
  - protocol: TCP
   port: 8080
   targetPort: 80
```

应用上面的定义，确认有两个 Pod 在运行。现在用一个被允许的 Pod 去连受保护的 Pod。下面的定义创建了一个带允许标签、使用 alpine 镜像的 Pod：

```yaml
---
apiVersion: apps/v1
kind: Deployment
metadata:
 name: client-deployment
 namespace: default
spec:
 selector:
  matchLabels:
   app: frontend
 replicas: 1
 template:
  metadata:
   labels:
    app: frontend
  spec:
   containers:
   - name: alpine
    image: alpine
    command:
     - sh
     - -c
     - sleep 100000
```

为了证明这个 Deployment 创建的 Pod 能访问受保护的 Pod，我们进入容器开一个 shell，建立到该 Pod 的 HTTP 连接：

```bash
$ kubectl exec -it client-deployment-7666b46645-27psl -- sh
/ # apk add curl
/ # curl prop-svc:8080
<!DOCTYPE html>
<html>
<head>
<title>Welcome to nginx!</title>
<style>
  body {
    width: 35em;
```

我们拿到了 HTML 输出，说明连接成功。现在再创建一个使用不同标签的客户端 Deployment（你也可以直接改现有 Pod 的标签）。这个本不该被允许访问受保护 Pod 的客户端，其 Deployment 文件应该像这样：

```yaml
---
apiVersion: apps/v1
kind: Deployment
metadata:
 name: illegal-client-deployment
 namespace: default
spec:
 selector:
  matchLabels:
   app: backend
 replicas: 1
 template:
  metadata:
   labels:
    app: backend
  spec:
   containers:
   - name: alpine
    image: alpine
    command:
     - sh
     - -c
     - sleep 100000
```

进入容器开 shell，尝试连接目标 Pod：

```bash
kubectl exec -it illegal-client-deployment-55b694c9df-2rznp -- sh
/ # apk add curl
/ # curl --connect-timeout 10 prop-svc:8080
curl: (28) Connection timed out after 10001 milliseconds
```

我们用了 curl 的 `--connect-timeout` 选项，来表明即使过了十秒连接也没建立。网络策略在做它该做的事。

## 用 OPA 强制「网络访问策略必须存在」

到目前为止，我们用网络访问策略限制了连接来源，从而保护了 Pod。那么，如果这条策略被误删了呢？或者这个集群的另一个副本（也许在另一个区域？）被部署时，部署流程漏掉了创建网络策略呢？为规避这些风险，我们可以部署一条 OPA 策略：如果对应的网络访问策略不在位，就拒绝创建带 `app=prop` 标签的 Pod。和往常一样，先从用 Rego 写策略开始。它应该像这样：

```rego
package kubernetes.admission
import data.kubernetes.networkpolicies
# Deny with a message
deny[msg]{
	input.request.kind.kind == "Pod"
	pod_label_value := {v["app"] | v := input.request.object.metadata.labels} # true
  contains_label(pod_label_value,"prop")
  np_label_value := {v["app"] | v := networkpolicies[_].spec.podSelector.matchLabels}
  not contains_label(np_label_value,"prop")
	msg:= sprintf("The Pod: %v could not be created because it is missing an associated Network Security Policy.",[input.request.object.metadata.name])
}
contains_label(arr,val){
	arr[_] == val
}
```

下图是这条策略在请求路径上的位置：

{{< figure src="/images/posts/cncf/084-how-to-enforce-kubernetes-network-security-policies-using-opa/01-flow.svg" caption="OPA 注册为 validating webhook，API Server 在对象落盘之前把 AdmissionReview 发给它；Rego 里所有语句按逻辑 AND 求值，只要整条 deny 规则为真，请求就会被拒并带上 msg 里的理由。" >}}

- 和往常一样，我们用 `kubernetes.admission` 包开始这个[虚拟文档](https://www.openpolicyagent.org/docs/latest/policy-language/)。对于使用 kube-mgmt 方式的 OPA 集成，这个包名是强制要求的。
- 我们的规则总是叫 `deny`，它有一个 `msg` 变量，用来填充违反策略的原因。
- 真正的策略实现从第 5 行开始。记住，Rego 默认把*策略体*里的所有语句按逻辑 AND 组合。换句话说，只要有一条语句为 FALSE，整条策略就求值为 FALSE，不会被触发。
- 第 5 行断言我们关心的请求类型是 Pod。否则 OPA 会拦截每一个到达 API Server 的请求，并试图对它执行这条策略。
- 第 6 行提取目标 Pod 的 `app` 标签值。要更好地理解这一行，可以想象一下创建 Pod 的请求。labels 部分可能长这样：

```json
"object": {
      "kind": "Pod",
      "apiVersion": "v1",
      "metadata": {
        "uid": "17e42367-d738-410c-af6b-f02d9a8766eb",
        "creationTimestamp": "2020-05-08T21:33:57Z",
        "labels": {
          "app": "prop",
          "pod-template-hash": "9c9cf7d47"
        },
```

我们关心的是承载专有应用的那些 Pod，它们被标记为 `app=prop`。所以我们用了和 [Python 列表推导式](https://www.programiz.com/python-programming/list-comprehension)非常相似的 Rego 语法。它可以这样读：

- 对 labels 对象里的每一个键值对，取出键 `app` 对应的值。这确保我们只拦截带正确标签的 Pod 创建请求。注意结果是数组。
- 第 7 行，因为需要确保标签 `app` 的值是 `prop`，我们用一个辅助函数 `contains_label`（第 12 到 14 行）。注意：当你要检查某个元素在数组里「存在/不存在」时，必须用辅助函数。原因是 [Rego 处理否定的方式](https://www.openpolicyagent.org/docs/latest/policy-language/#negation)。
- 现在可以确定我们处理的是正确的 Pod 了，接着进入策略的第二部分：确保存在一条能覆盖该 Pod 的网络访问策略。
- 为此，我们首先需要拿到集群中当前定义的所有网络访问策略对象。这由第 2 行完成，我们用 Rego 的 `import` 关键字引入外部数据。
- 接着在第 8 行遍历已有的网络访问策略对象，在对象定义的 `podSelector` 部分寻找 `app=prop` 标签。注意这里用的机制和前面处理 Pod 时略有相同。
- 第 9 行检查是否**没有**找到带上述标签的网络策略对象。它用同一个辅助函数，但这次带 `not` 关键字做否定。记住，OPA 策略在求值为 True 时触发，所以如果对象不存在，就会违反策略。
- 最后，我们准备用户尝试创建没有对应网络策略的 `app=prop` Pod 时应该看到的消息。

> 💡 **译注**：为什么「判断数组里有没有某个值」非要写辅助函数？Rego 里的否定是**不安全（unsafe）**的——`not contains_label(...)` 要求 `contains_label` 的所有变量在否定发生之前都已经绑定好。如果你写成 `not arr[_] == val`，其中的 `_` 在否定上下文里无法枚举，Rego 编译器会直接报 unsafe variable；即使能过编译，语义也变成「不存在任何一个元素等于 val」，跟你想表达的「val 不在数组里」在空数组等边界上并不等价。写成独立的 `contains_label(arr, val)` 后，函数体内的枚举发生在**肯定**位置，`not` 只否定「函数有解」这个结论，语义就干净了。这也是 Rego 里一条通用的经验：否定只能作用在一个已经完整求值的表达式上。

### 2. 修改 kube-mgmt 以获取额外数据

在部署这条 OPA 策略之前，我们需要让 kube-mgmt sidecar 容器去获取集群中已定义的网络策略对象列表，这样策略里才能 import 它。做法很简单：修改 OPA 的 Deployment（如何用 kube-mgmt 把 Kubernetes 和 OPA 集成起来，请参考本系列前面的文章），让 kubemgmt 容器的定义变成：

```yaml
- name: kube-mgmt
     image: openpolicyagent/kube-mgmt:0.8
     args:
      - "--replicate-cluster=networking.k8s.io/v1/networkpolicies"
```

你想复制的对象，语法很简单：

就是「API 类型 + `/` + 小写且复数的对象名」。更多信息可以参考 [kube-mgmt 的文档](https://github.com/open-policy-agent/kube-mgmt)。修改 Deployment 之后，要等 Pod 被终止并重建完成再继续。

### 3. 部署 OPA 策略

在 Kubernetes 中部署 OPA 策略和在 `opa` 命名空间里创建 ConfigMap 一样简单。就这么做：

```bash
kubectl create configmap ensure-nap-existence --from-file=ensure-nap-exists.rego
```

始终建议检查策略是否被 OPA 加载且没有语法错误。你可以通过查看 ConfigMap 的状态来做这件事。我偏好用 JSON 输出再配合 [jq](https://stedolan.github.io/jq/) 解析，你用自己喜欢的方式就行：

```bash
kubectl get cm ensure-nap-existence -o json | jq '.metadata.annotations'
{
 "openpolicyagent.org/policy-status": "{\"status\":\"ok\"}"
```

状态是 OK。现在来演练一下策略。

### 4. 验证 OPA 策略确实生效

为了测试策略执行，我们删掉已经定义好的网络策略和那个 Deployment，然后在**不重建**网络策略的情况下重建 Deployment：

```bash
$ kubectl delete deployments prop-deployment -n default
$ kubectl delete networkpolicies app-inbound-policy -n default
$ kubectl apply -f prop-deployment.yaml
deployment.apps/prop-deployment created
service/prop-svc unchanged
$ kubectl get pod -n default
NAME                     READY  STATUS  RESTARTS  AGE
client-deployment-7666b46645-27psl      1/1   Running  0     18h
illegal-client-deployment-55b694c9df-2rznp  1/1   Running  0     18h
```

从输出可以看到，一个 `prop` Pod 都没有。我们查一下 Deployment 的状态消息，看 Pod 为什么没被创建：

```bash
$ kubectl get deployments prop-deployment -n default -o json | jq '.status.conditions[].message'
"Created new replica set \"prop-deployment-9c9cf7d47\""
"Deployment does not have minimum availability."
"admission webhook \"validating-webhook.openpolicyagent.org\" denied the request: The Pod: prop-deployment-9c9cf7d47-qd74j could not be created because it is missing an associated Network Security Policy."
```

最后一条消息说明了原因：我们没有保护这些 Pod 的网络策略，除非创建一条，否则它们不会被部署。

再做一次测试：这次确实创建了网络策略，但它不覆盖带 `app=prop` 标签的 Pod。这个对象的定义文件可能如下：

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
 name: app-inbound-policy2
 namespace: default
spec:
 podSelector:
  matchLabels:
   app: backend
 ingress:
  - from:
   - podSelector:
     matchLabels:
      app: frontend
   ports:
    - protocol: TCP
     port: 80
```

这条策略关心的是把 `app=backend` Pod 的访问限制为只来自 `app=frontend` 标签。显然它和我们的 `app=prop` Pod 毫无关系。看看应用这条策略、删掉再重建 Deployment 后会发生什么。

```bash
$ kubectl apply -f nap2.yaml
networkpolicy.networking.k8s.io/app-inbound-policy2 created
$ kubectl delete deployments prop-deployment -n default
deployment.apps "prop-deployment" deleted
$ kubectl apply -f prop-deployment.yaml
deployment.apps/prop-deployment created
service/prop-svc unchanged
$ kubectl get pods -n default
NAME                     READY  STATUS  RESTARTS  AGE
client-deployment-7666b46645-27psl      1/1   Running  0     18h
illegal-client-deployment-55b694c9df-2rznp  1/1   Running  0     18h
$ kubectl get deployments prop-deployment -n default -o json | jq '.status.conditions[].message'
"Created new replica set \"prop-deployment-9c9cf7d47\""
"Deployment does not have minimum availability."
"admission webhook \"validating-webhook.openpolicyagent.org\" denied the request: The Pod: prop-deployment-9c9cf7d47-jkv6v could not be created because it is missing an associated Network Security Policy."
```

结果一样。最后，创建真正控制 `app=prop` Pod 的那条网络策略（文章前面定义过的版本），删掉再重建 Deployment，观察结果：

```bash
$ kubectl apply -f network-policy.yaml
networkpolicy.networking.k8s.io/app-inbound-policy created
$ kubectl delete deployments prop-deployment -n default
deployment.apps "prop-deployment" deleted
$ kubectl apply -f prop-deployment.yaml
deployment.apps/prop-deployment created
service/prop-svc unchanged
$ kubectl get pods -n default
NAME                     READY  STATUS  RESTARTS  AGE
client-deployment-7666b46645-27psl      1/1   Running  0     18h
illegal-client-deployment-55b694c9df-2rznp  1/1   Running  0     18h
prop-deployment-9c9cf7d47-2dt96       1/1   Running  0     4s
prop-deployment-9c9cf7d47-lvlmr       1/1   Running  0     4s
```

Deployment 创建成功，两个 `prop` Pod 在运行。OPA 放行了这次操作，因为存在一条覆盖这些 Pod 的网络策略。

## 用例 2：校验并强制网络策略的规则内容

上一个例子解决了「承载安全敏感应用的 Pod 在没有网络策略的情况下被部署」的风险。但如果你细看我们演示的 OPA 策略，会发现它只确保**存在**一条作用域覆盖 `app=prop` 标签 Pod 的网络策略。而看看下面这条网络访问策略：

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
 name: risky-policy
 namespace: default
spec:
 podSelector:
  matchLabels:
   app: prop
 ingress:
  - from:
   - podSelector:
     matchLabels:
      tier: test
   ports:
    - protocol: TCP
     port: 80
```

这个对象因为匹配 `app: prop` 标签，确实能满足我们那条 OPA 策略的限制，但它并不符合我们的目的——我们的目的是只允许带 `app=frontend` 标签的 Pod 连接到专有应用 Pod。而它允许的是带 `tier=test` 标签的 Pod。为解决这个风险，我们再写一条 OPA 策略，确保网络策略对象满足我们的最终要求。

### 1. 用 Rego 写 OPA 策略

策略文件应该像这样：

```rego
package kubernetes.admission
# Deny with a message
deny[msg]{
  ensure
  count(input.request.object.spec.ingress)
  msg:= sprintf("The Network Policy: %v could not be created because it violates the proprietary app security policy.",[input.request.object.metadata.name])
}

ensure {
  # When the requested object is a NetworkPolicy
  input.request.kind.kind == "NetworkPolicy"
  # and it is controlling our protected pods (those labelled app=prop)
  input.request.object.spec.podSelector.matchLabels["app"] == "prop"
  # get the pod label values when they key is "app" from the list of labels that this policy controlls ingress connections to
  values := {v["app"] | v:= input.request.object.spec.ingress[_].from[_].podSelector.matchLabels}
  # if we do not have "app=frontend" as the allowed value, this policy is violated
  not exists(values,"frontend") # false because we have frontend
}

# A hepler function to test the eixstence of the label value
exists(arr,elem) {
  arr[_] == elem
}

ensure {
  # Ensure that we only have one policy in the ingress
   1 != count(input.request.object.spec.ingress) # false because we have just one ingress
 }

ensure {
  # Ensure that we only have one policy in the ingress
  1 != count([from | from := input.request.object.spec.ingress[_].from]) # should be false because we have more than one from
}
```

我们在能加注释的地方都加了注释，让代码自解释。但仍有几点需要澄清：

第 9 行调用了另一条策略（注意不是函数）`ensure`。之所以用另一条策略来写条件、而不是把所有东西都塞进 `deny`，是因为我们需要把多个条件按逻辑 **OR** 组合，而不是 AND。更具体地说，考虑下面这些我们要求**全部**生效的限制：

- 我们关注的是 `NetworkPolicy` 类型的对象（第 11 行），且它的作用域是 `app=prop` 标签的 Pod（第 13 到 17 行）。
- 我们不允许超过一条 ingress 规则，避免把访问权额外授予其他 Pod（第 25–28 行）。
- 同理，我们也不允许多余的 `from` 段落。

如你所见，我们需要的是「以上任一条成立就触发策略」，而不是「全部成立才触发」。要在 Rego 里做到这点，我们创建多条同名策略，并在主策略（`deny`）里调用它。

> 💡 **译注**：这里正是 Rego 与普通编程语言差别最大的地方，也是这段代码看着别扭的原因。Rego 里同名规则的多个定义之间是 **OR**：只要任意一个 `ensure` 定义整体求值为真，`ensure` 这个布尔命题就成立。而每个 `ensure` 定义**内部**的各行是 AND（全部成立才为真），所以每个 `ensure` 块表达的是「这一种违规情形出现了」。第三个 `ensure` 块尤其需要留意：`1 != count(...)` 为真代表数量**不是** 1，也就是有 0 条或多条 ingress，即违规；数量恰好为 1 时该块求值为假，不做拦截。第四个块里 `count([from | ...])` 会把所有 ingress 的 `from` 汇总成一个数组再计数，所以它是跨规则统计总数，而不是逐条规则分别检查——想逐条检查就得在推导式里再加语义。读这类策略时，先把每个 `ensure` 块翻译成一句「哪种情况算违规」，再把它们之间的关系读成「或」，就不会被字面上的 `!=` 绕晕。

### 2. 部署 OPA 策略

同样，部署 OPA 策略就是在 `opa` 命名空间里创建 ConfigMap：

```bash
$ kubectl create configmap enforce-correct-nap --from-file=enforce-correct-nap.rego
configmap/enforce-correct-nap created
```

为节省篇幅我们不再重复策略校验这一步，但强烈建议你始终按前面描述的方式校验策略。

### 3. 验证 OPA 策略确实生效

为了确认 OPA 策略有效，我们来试着部署前面演示过的那条有风险的网络策略：

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
 name: risky-policy
 namespace: default
spec:
 podSelector:
  matchLabels:
   app: prop
 ingress:
  - from:
   - podSelector:
     matchLabels:
      tier: test
   ports:
    - protocol: TCP
     port: 80
```

```bash
kubectl apply -f nap2.yaml
Error from server (The Network Policy: risky-policy could not be created because it violates the proprietary app security policy.): error when creating "nap2.yaml": admission webhook "validating-webhook.openpolicyagent.org" denied the request: The Network Policy: risky-policy could not be created because it violates the proprietary app security policy.
```

所以我们不能创建一条作用域覆盖 `prop` Pod、却接受除 `app=frontend` 之外任何来源连接的网络策略。

最后，删掉再重建我们最初的那条网络策略，确认它是被允许部署的。为了便于回顾，它长这样：

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
 name: app-inbound-policy
 namespace: default
spec:
 podSelector:
  matchLabels:
   app: prop
 ingress:
  - from:
   - podSelector:
     matchLabels:
      app: frontend
   ports:
    - protocol: TCP
     port: 80
```

```bash
$ kubectl apply -f network-policy.yaml
networkpolicy.networking.k8s.io/app-inbound-policy created
```

有了这两条策略，除非保护 `app=prop` Pod 的网络策略也在位，否则我们无法创建这类 Pod；同时，除非那条网络策略包含必需的防护规则，否则我们也无法创建它。

## TL;DR

- OPA 是一个通用、与平台无关的策略执行工具。
- 这意味着 OPA 不只和 Kubernetes 配合，也能用于许多其他技术和产品。
- OPA 的工作方式很简单：拦截 API 调用，并用内存中的规则校验它。
- 与 Kubernetes 集成时，OPA 以 admission controller 的身份部署。它拦截发往 API Server 的创建、修改、删除资源的调用，然后根据已有的策略校验请求。视结果而定，API 调用可能继续把对象持久化，也可能被拒绝，并向用户发送一条（可选的）描述性消息说明拒绝原因。
- OPA 策略用 Rego 编写，这门语言就是为此目的设计的。
- Rego 与其他编程语言有本质区别。比如你可以定义多个同名同签名但函数体不同的「函数」。此外，Rego 遍历数组的方式也不常见。
- 尽管如此，Rego 也借鉴了其他语言的一些强大特性，比如来自 Python 的列表推导式。
- 用 Rego，你可以校验 API 请求 JSON 对象的任何部分，也可以从 Kubernetes 导入外部数据并在校验过程中使用。
- 我们强烈建议你在应用策略之前，先用 [Rego Playground](https://play.openpolicyagent.org/) 测试和校验自己的策略。

## 总结

- 这条流水线的关键前提是**数据可达性**：OPA 的准入策略只能看到它内存里有的东西。NetworkPolicy 之所以能参与判断，是因为 kube-mgmt 用 `--replicate-cluster` 把这类对象同步进了 OPA；如果你要校验的资源没有被复制进来，策略会永远认为「不存在」，从而全部拒绝或全部放行。
- 复制是异步的，因此存在一个短暂的窗口：刚创建的 NetworkPolicy 可能还没进 OPA。在批量部署少量资源时通常无感，但如果用脚本连续创建「策略 + 工作负载」，顺序和等待策略状态就变得重要。
- 「只校验存在性」是这类策略最常见的失效模式：用例二里的 `risky-policy` 完全通过了用例一的检查。判断策略是否够用，标准应该是「它能否区分一条正确策略和一条看起来像正确的策略」。
- Rego 的 `deny[msg]` + `sprintf` 模式值得复制到自己的项目里：拒绝信息直接写清对象名和原因，比笼统的 `denied` 有用得多，从 Deployment 的 `.status.conditions[].message` 里就能定位问题。
- 策略也是有运维成本的资产：每条都要校验加载状态（`openpolicyagent.org/policy-status`）、要有人懂 Rego 的 OR/AND 语义、要在集群升级前回归。写之前先确认这条限制是否用原生 NetworkPolicy 就能挡住，能用原生解决的就不要加一层 webhook。
