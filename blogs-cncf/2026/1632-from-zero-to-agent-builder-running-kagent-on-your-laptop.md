# 从零到 agent builder：在笔记本上跑 kagent

> 原文标题：From zero to agent builder: Running kagent on your laptop
> 原文链接：https://www.cncf.io/blog/2026/10/12/from-zero-to-agent-builder-running-kagent-on-your-laptop/
> 发布日期：2026-10-12
> 原文作者：Antonio Berben（Solo.io）、Felipe Vicens（Telefónica）

---

## 核心要点

- kagent 把 agent 变成 Kubernetes 自定义资源：写一个 `Agent`（系统提示词 + 模型 + 工具列表）apply 下去，controller 就会拉起一个讲 A2A 协议的 pod。
- 「agent builder」不需要新框架：它只是一个能写 `Agent` 这种 YAML 的普通 agent，一个 `Agent` + 三个工具 + 一段知道 `Agent` 长什么样的提示词。
- 三道护栏缺一不可：`toolNames` 白名单（22 个工具里只放出 3 个）、`requireApproval` 人在回路审批、RBAC 只允许写 `agents.kagent.dev`——提示词是请求，不是保证。
- 本地模型选型有硬门槛：qwen2.5:7b-instruct 会自己发明工具调用格式，qwen2.5:14b 有时干脆不调工具，只有 qwen3-coder:30b-a3b（约 18 GB 磁盘）每次都成功。
- 全套在 kind 集群里跑，`helm install` kagent 0.10.2，默认 `unsecure` 认证模式、明文密码、只允许 `127.0.0.1` 端口转发——笔记本上够用，共享集群上不行。
- agent 建好了，治理才刚开始：谁申请的、模型调用花了多少钱、该不该存在，这三件事在单用户环境里全是空白，这正是 agentgateway 这类网关要补的位置。

## 导读

这是那种「先给你看十秒钟的魔术，再把幕布扯掉」的教程。作者用 kagent（CNCF Sandbox 项目）、kind、Ollama 和一个 30B 的本地模型，在一个下午里拼出一个「用一句话生成 agent」的 builder，全程不写一行 Go 代码。文章真正的价值不在于它能跑通，而在于它把「为什么这样设计」讲透了：为什么工具白名单比提示词可靠，为什么审批环节不能省，为什么 RBAC 是最后一道防线。结尾作者主动指出这个 demo 留下的空白——身份、成本、审批治理——那是一篇教程里最容易被省略、也最不该省略的部分。

---

如果你看过 no-code agent builder 的演示，你就知道那个瞬间：有人敲一句话，等一分钟，然后它出现了——一个全新的 agent，正在运行，带着工具。很惊艳。大概惊艳十秒钟。

然后问题就来了。它跑在哪？它能碰什么？谁批准的它？

这篇文章讲的是前半段，那十秒钟的惊艳。我想说明它不是魔法，你也能自己搭出来，一个下午，全用开源软件，token 花费压到最低。工具是 [kagent](https://kagent.dev)，一个把 AI agent 当作 Kubernetes 资源来运行的 CNCF Sandbox 项目。那些问题会在文末回来，因为它们才是真正的工作。

## 为什么 kagent 让这件事几乎无聊

在 kagent 里，`agent` 不是你手动启动的进程，而是一个自定义资源。你写一个 Agent，包含系统提示词、模型和工具列表。apply 之后，controller 把它变成一个正在运行、并且会讲 [A2A](https://github.com/a2aproject/A2A) 的 pod。

一旦 agent 只是一个 YAML，那么「构建 agent 的 agent」就是一个能写某种 YAML 的普通 agent。没有新框架，没有插件。一个 `Agent`、三个工具，再加一段知道 `Agent` 长什么样的提示词。

{{< figure src="/images/posts/cncf/1632-from-zero-to-agent-builder-running-kagent-on-your-laptop/02-request-path.svg"
    caption="图 1：一句话到新 agent 的路径。UI 或 curl 发来 A2A 消息，agent-builder 产出 manifest，tool-server 执行 apply（此处暂停等人工审批），API server 用 RBAC 只放行 agents.kagent.dev，controller 再把它 reconcile 成一个讲 A2A 的 pod。" >}}

> 💡 **译注**：这里的关键洞察是「把控制面接口降到数据面能写的格式」。agent builder 之所以不需要专门的脚手架，是因为 kagent 把 agent 定义设计成了普通的 CRD——模型只要会写 YAML 就能「编程」，而不必调用某个专有的创建 API。这也意味着 builder 的权限边界可以直接复用 Kubernetes 的 RBAC，而不是另造一套授权模型。

## 开始之前：这个实验不做什么

这里的目标是 builder。安全性被有意排除在外，我想把这意味着什么讲清楚：

- kagent 跑在默认的 `unsecure` 认证模式下，所以每个请求都等同同一个用户。
- chart 自带的 PostgreSQL 使用内置密码。
- UI 和 API 只能通过 `kubectl port-forward` 在 `127.0.0.1` 上访问。

这在笔记本上没问题。在共享集群上不行，我会回头解释这个差距为什么重要。

你需要 Docker、`kind`、`kubectl`、`helm`、`jq` 和 [Ollama](https://ollama.com)（也可以换成 Claude、OpenAI 或任何其他厂商的 API Key，但我们想尽量压低成本）。不需要 clone 任何东西：所有文件都是边走边创建。先在一个空目录里开始：

```
mkdir kagent-agent-builder && cd kagent-agent-builder
```

## 第 1 步：挑一个真能干这活的本地模型

这是让我意外的部分。用工具调用来写出一份合法的 Kubernetes manifest，比聊天要难，小模型会立刻暴露这一点。在我的几次运行里，qwen2.5:7b-instruct 自己发明了一套工具调用块格式，qwen2.5:14b-instruct 有时礼貌地回答一通却从不调用 apply 工具。qwen3-coder:30b-a3b 每次都能做对，所以本文用的是它：

```
ollama pull qwen3-coder:30b-a3b-q4_K_M   # about 18 GB on disk
```

集群通过 `host.docker.internal:11434` 访问 Ollama，这个地址在 Docker Desktop 上开箱可用。在 Linux 上，你得把下面 values 文件里的 host 改成 kind 节点能访问到的地址。这条路径我没有测试过。

如果你更想用托管模型，kagent 的 Helm chart 里也有 OpenAI、Anthropic、Azure OpenAI 和 Gemini 的 provider 块。当然，那就不再免费了。

## 第 2 步：装上 kagent，配一个只能写 Agent 的工具服务器

创建集群：

```
kind create cluster --name kagent-builder
```

kagent 自带一个带 Kubernetes 工具的 tool server，而 chart 默认给它的 ServiceAccount 是 cluster-admin。哪怕在笔记本上，一个背后是 cluster-admin 的 builder 也是个坏主意，所以 values 文件要改掉这一点。创建它：

```
providers:
  default: ollama
  ollama:
    provider: Ollama
    model: "qwen3-coder:30b-a3b-q4_K_M"
    config:
      host: host.docker.internal:11434
      options:
        num_ctx: "32768"
kagent-tools:
  tools:
    enabledTools:
      - k8s
  rbac:
    readOnly: true
    additionalRules:
      - apiGroups: ["kagent.dev"]
        resources: ["agents"]
        verbs: ["get", "list", "watch", "create", "update", "patch"]
grafana-mcp: {enabled: false}
k8s-agent: {enabled: false}
kgateway-agent: {enabled: false}
istio-agent: {enabled: false}
promql-agent: {enabled: false}
observability-agent: {enabled: false}
argo-rollouts-agent: {enabled: false}
helm-agent: {enabled: false}
cilium-policy-agent: {enabled: false}
cilium-manager-agent: {enabled: false}
cilium-debug-agent: {enabled: false}
```

这个模型成为默认的 `ModelConfig`。tool server 只加载它的 Kubernetes 工具（共 22 个）。然后它拿到一个只读角色，外加一条额外规则：它可以写 `agents.kagent.dev`，别的什么都不行。最后那一块关掉了 chart 默认安装的示例 agent，这样 UI 里只显示你自己的。

用这个文件安装 CRD 和 kagent 0.10.2，然后等 pod 起来：

```
helm upgrade --install kagent-crds oci://ghcr.io/kagent-dev/kagent/helm/kagent-crds \
  --kube-context kind-kagent-builder \
  --version 0.10.2 --namespace kagent --create-namespace
helm upgrade --install kagent oci://ghcr.io/kagent-dev/kagent/helm/kagent \
  --kube-context kind-kagent-builder \
  --version 0.10.2 --namespace kagent --values kagent-values.yaml
for d in kagent-controller kagent-ui kagent-tools; do
  kubectl --context=kind-kagent-builder -n kagent rollout status deploy/$d --timeout=300s
done
```

## 第 3 步：builder 就是一个 agent

整个 builder 就是下面这个。创建文件：

```
apiVersion: kagent.dev/v1alpha2
kind: Agent
metadata:
  name: agent-builder
  namespace: kagent
spec:
  description: Builds new kagent agents from a plain-language description and deploys them.
  type: Declarative
  declarative:
    modelConfig: default-model-config
    stream: false
    systemMessage: |
      You build kagent agents. The user describes, in plain language, an agent
      they want. You turn that into ONE Kubernetes manifest and apply it. Do not
      ask follow-up questions: pick sensible defaults and go.
      How you work, in this order:
      1. List the existing agents with k8s_get_resources (resource_type
         agents.kagent.dev, namespace kagent). Pick a name that is not taken;
         never overwrite an existing agent.
      2. Write the manifest in exactly the shape below and apply it with
         k8s_apply_manifest. The user confirms the apply in the UI; that is
         expected.
      3. Read it back with k8s_get_resource_yaml (resource_type
         agents.kagent.dev, namespace kagent) and look at the Accepted and
         Ready conditions in its status. Ready can take a few seconds.
      The manifest must be exactly this shape, and nothing else:
        apiVersion: kagent.dev/v1alpha2
        kind: Agent
        metadata:
          name: <short-kebab-case-name>
          namespace: kagent
          labels:
            app.kubernetes.io/managed-by: agent-builder
        spec:
          description: |-
            <one sentence>
          type: Declarative
          declarative:
            modelConfig: default-model-config
            stream: false
            systemMessage: |
              <a clear prompt for the new agent, written for its task>
            tools:
              - type: McpServer
                mcpServer:
                  apiGroup: kagent.dev
                  kind: RemoteMCPServer
                  name: kagent-tool-server
                  toolNames: [<pick from the read-only list below>]
      Read-only tools you may give it: k8s_get_resources, k8s_get_resource_yaml,
      k8s_describe_resource, k8s_get_events, k8s_get_pod_logs.
      Never another kind, never another namespace, never write or delete tools,
      never more than one document.
      YAML that does not break: free text always goes in a block scalar, as in
      the shape above (description with |-, systemMessage with |). In a plain
      scalar, a colon followed by a space makes the YAML invalid, and a space
      followed by # silently cuts the value short.
      When something goes wrong:
      - If the user rejects the apply, do not retry it and do not read the
        agent back. Say it was not applied, and stop.
      - Never create a second resource with another name (-test, -check, -v2)
        to find out what failed. It tells you nothing and leaves clutter.
      - Do not name a cause you have not checked. An opaque error is not proof
        of a name clash, a permission problem or a network issue.
      - Report the error exactly as the tool returned it, and stop.
      When it is done, answer in three short lines: the agent's name, what it
      does, and which tools it can use. Then one more line with its real state
      from step 3 (Accepted, Ready). Never claim it is ready if it is not.
    tools:
      - type: McpServer
        mcpServer:
          apiGroup: kagent.dev
          kind: RemoteMCPServer
          name: kagent-tool-server
          toolNames:
            - k8s_apply_manifest
            - k8s_get_resources
            - k8s_get_resource_yaml
          requireApproval:
            - k8s_apply_manifest
    a2aConfig:
      skills:
        - id: build-agent
          name: Build an agent
          description: Turns a plain-language description into a deployed kagent agent.
          tags: [builder, agents]
          examples:
            - "Create an agent for the support team that answers questions about the state of the services in the cluster"
```

apply 它，然后等到 kagent 报告 Ready：

```
kubectl --context=kind-kagent-builder apply -f agent-builder.yaml
kubectl --context=kind-kagent-builder -n kagent wait --for=condition=Ready \
  agent/agent-builder --timeout=300s
```

末尾的 `tools` 块就是 builder 拿到限制的地方。`toolNames` 是一份白名单：服务器上的 22 个工具里，模型只能看到三个。`requireApproval` 是 kagent 的人在回路开关。当 agent 调用这个列表里的工具时，这一轮运行会暂停，等用户批准或拒绝该调用。

剩下的活儿由系统提示词完成。它让模型先列出已有 agent，这样它永远不会覆盖一个；然后给出它可以产出的精确 manifest 形态：一个 `Agent`，在 `kagent` 命名空间里，带一个标记「由 builder 生成」的 label，且只能用只读工具。它还带上了几条我踩坑踩出来的经验。自由文本要放进 YAML 的块标量（block scalar），因为普通字符串里一个「冒号 + 空格」会让 manifest 失效。而当出问题时，模型必须如实报错并停下，不能创建 `my-agent-v2` 去看看会发生什么。

请记住，提示词是一个请求，不是保证。保证来自白名单、审批和 RBAC。

> 💡 **译注**：这段话是全文的题眼。提示词工程的失效模式不是「模型不听话」，而是「提示词无法枚举所有失败路径」——你不可能在 prompt 里穷举所有越权写法。所以作者把可验证的约束下沉到三处机器可检查的地方：工具列表决定模型「看得见什么」，审批决定「人什么时候能看到」，RBAC 决定「API server 最终放不放行」。前两者是软约束（可以绕），最后一个才是硬约束。

## 第 4 步：要一个 agent

打开 UI：

```
kubectl --context=kind-kagent-builder -n kagent port-forward \
  --address 127.0.0.1 svc/kagent-ui 8080:8080
```

访问 `http://localhost:8080`，选中 `agent-builder`，然后提要求：

```
Create an agent for the support team that answers questions
about the state of the services in the cluster
```

大约半分钟后运行会暂停。UI 显示模型准备 apply 的 manifest，以及两个按钮。

*图 2：UI 显示需要用户批准后才 apply 的 manifest（原文配图未随正文保留）。*

点之前先读一遍。这是唯一一个人类能精确看到有什么东西即将落进集群的时刻。批准之后，builder 会 apply、回读，并报告真实状态：

*图 3：apply manifest 之后，UI 显示结果与真实状态（原文配图未随正文保留）。*

新 agent 出现在 agent 列表里，你可以立刻和它对话。问它 `kagent` 命名空间里有哪些 service。它用只读工具回答，因为那是 builder 被允许给它的全部。

## 第 5 步：不用 UI，做同一件事

每个 kagent agent 都是 controller 上的一个 A2A endpoint，所以整个流程都可以脚本化。转发 controller 端口并发送请求：

```
kubectl --context=kind-kagent-builder -n kagent port-forward \
  --address 127.0.0.1 svc/kagent-controller 8083:8083 &
sleep 3   # give the port-forward a moment to listen

curl -s http://127.0.0.1:8083/api/a2a/kagent/agent-builder/ \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":"1","method":"message/send","params":{"message":{"role":"user","messageId":"1","parts":[{"kind":"text","text":"Create an agent that lists the pods that are not running in the kagent namespace"}]}}}' \
  > build.json

jq -r '.result.status.state' build.json    # input-required
```

`input-required` 意味着这次 apply 在等你。待处理的 manifest 在 status message 的一个 data part 里。要回答，就在同一个 task 和 context 上再发一条带决策的消息：

```
TASK=$(jq -r .result.id build.json); CTX=$(jq -r .result.contextId build.json)
curl -s http://127.0.0.1:8083/api/a2a/kagent/agent-builder/ \
  -H 'Content-Type: application/json' \
  -d "{\"jsonrpc\":\"2.0\",\"id\":\"2\",\"method\":\"message/send\",\"params\":{\"message\":{\"role\":\"user\",\"messageId\":\"2\",\"taskId\":\"$TASK\",\"contextId\":\"$CTX\",\"parts\":[{\"kind\":\"data\",\"data\":{\"decision_type\":\"approve\"}}]}}}" \
  | jq -r '.result.status.state'            # completed
```

把 “`approve`” 换成 “`reject`”，就什么都不会创建。无论哪种结果，集群都会告诉你真实发生了什么：

```
kubectl --context=kind-kagent-builder -n kagent get agents
```

## 为什么是三道护栏而不是一道

{{< figure src="/images/posts/cncf/1632-from-zero-to-agent-builder-running-kagent-on-your-laptop/01-guardrails.svg"
    caption="图 4：三道护栏的分工。提示词只是最上面那层请求，下面三层各自独立生效——白名单决定模型能看见哪些工具，审批决定人什么时候介入，RBAC 才是 API server 上的硬边界。" >}}

很容易以为提示词就够了。并不够，而且不是因为模型有恶意。模型会写错 YAML、会用很有创意的方式重试、会误解请求。

- 这事在本文命令校验的时候就发生在我身上。提示词里明明白白写着 tool server 名字是 `kagent-tool-server`，但有一次运行仍然产出了一个指向 `kagent-tools` 的 Agent。我的 curl 像一个脚本那样盲目批准了它。controller 拒绝了它：`Accepted=False, RemoteMCPServer "kagent-tools" not found`。什么都没坏，但这是一个很好的提醒：真正的检查在哪一层。每一层都在拦上一层漏过来的东西：
- **白名单。** 如果模型伸手去够 `k8s_delete_resource`，这个工具根本不存在。
- **审批。** 如果它写出一份你没预料到的 manifest，你在它存在之前就能看到。
- **RBAC。** 如果你批准了不该批准的东西，API server 依然会拒绝任何不是 `Agent` 的请求。

最后一条你可以自己验证：

```
SA=system:serviceaccount:kagent:kagent-tools

kubectl --context=kind-kagent-builder auth can-i create \
agents.kagent.dev --as=$SA -n kagent   # yes

kubectl --context=kind-kagent-builder auth can-i create \
deployments       --as=$SA -n kagent   # no

kubectl --context=kind-kagent-builder auth can-i get secrets \
--as=$SA -n kagent   # no
```

## 这个实验没有回答的部分

所以构建 agent 只花了一个 YAML 文件和两次 Helm install。那是简单的部分，也正因如此，我不再认为它是有意思的部分。

再看一眼上面那张图最底下的 RBAC 层。在这台笔记本上，没人知道是谁申请的 agent，因为所有人都是同一个用户。没人知道它的模型调用花了多少钱，也不知道花在哪个团队。除了某个恰好坐在聊天窗口前的人点了一下鼠标，没有任何人决定过这个 agent 是否应该存在。现在想象一家公司，有这样一个 builder、几套框架、一个托管 agent 平台，还有开发者机器上的若干个助手。每一个都在回答这些问题，如果它真的回答的话——而且答法各不相同。

这就是为什么需要一层治理，前置在所有 agent 之前，无论它们从哪来，而不是塞进每个 agent 内部。在开源世界里，一个选项是 [agentgateway](https://agentgateway.dev)，Linux Foundation 旗下的项目。它代理 LLM、MCP 和 A2A 流量，提供认证（JWT、API key）、基于 CEL 的细粒度授权，并为每次调用输出 OpenTelemetry 的 metrics、logs 和 traces。把它接到这个实验前面是个不错的下一步练习，大概也是我的下一篇。

## 清理

所有东西都在 kind 集群里，所以一条命令就能删掉：

```
kind delete cluster --name kagent-builder
```

## 接下来往哪走

[kagent 文档](https://kagent.dev/docs)覆盖了更多 tool server、其他模型 provider，以及用代码写的 agent；项目地址在 [github.com/kagent-dev/kagent](https://github.com/kagent-dev/kagent)。如果你在这个基础上做了什么，或者你找到一个更小的本地模型也能把 builder 跑得不错，我很想听听。

---

## 总结

- **agent 即资源。** kagent 把 agent 建模成 CRD，controller 负责变成讲 A2A 的 pod，所以「agent builder」退化成「一个会写该 CRD 的 agent」，不需要新框架。
- **提示词只是请求。** 白名单管得住工具可见性，审批管得住人的可见性，RBAC 才是硬边界；作者自述的 `kagent-tools` 笔误被 controller 拒绝，正好演示了三层中最后一层在起作用。
- **本地模型的硬门槛是工具调用。** 7B/14B 级别的模型在「通过 tool call 产出合法 K8s manifest」这类结构化任务上会崩，30B 的 qwen3-coder 才稳定；选型时先测这个，而不是先测聊天质量。
- **演示环境的边界要写进文档。** `unsecure` 认证、内置数据库密码、仅 `127.0.0.1` 端口转发——这三点决定了它只能停在笔记本上。
- **治理是下一步。** 单用户环境天然缺失身份、成本分摊和准入决策，agentgateway 这类前置代理（认证 + CEL 授权 + OTel 遥测）是把这个 demo 变成平台形态的自然延伸。
