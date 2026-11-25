# 应用交付中的 PromptOps：用 ChatGPT 强化你的工作流

> 原文标题：PromptOps in application delivery: empowering your workflow with ChatGPT
> 原文链接：https://www.cncf.io/blog/2023/04/25/promptops-in-application-delivery-empowering-your-workflow-with-chatgpt/
> 发布日期：2023-04-25
> 原文作者：Fog Dong（阿里云工程师、KubeVela Maintainer）

---

## 核心要点

- 把 ChatGPT 接进 DevOps 不一定要自建服务：KubeVela Workflow 里写一个新的 step type，5 分钟就能用上。
- step type 用 CUE 编写，`op.#HTTPDo` 发起请求、`op.#Fail` 标记失败、`op.#Log` 输出答案，无需 Pod 和复杂 shell。
- 三个可直接落地的场景：apply 失败时诊断资源、apply 成功时做安全审计、按质量评分决定能否上生产。
- 质量门禁场景下，传给 ChatGPT 的应该是 metrics 而不是原始资源，评分才更有说服力。
- 诊断与审计靠 `if: status.apply.failed` / `succeeded` 分流，同一个 Workflow 里可并存。
- 评分结果用 `strconv.Atoi` 转成整数，再用 `if: inputs["chat-result"] > 60` 控制是否部署到 prod 集群。

## 导读

这是一篇实操型文章，回答的是「ChatGPT 到底能不能落进交付流水线，以及怎么落」。作者没有停留在概念层面，而是用 KubeVela Workflow 的 step type 机制给出了一条极短的集成路径：CUE 里声明参数、`op.#HTTPDo` 打 OpenAI API、把模型返回写进 step log。在此之上，文章递进演示了三种用法——失败的 apply 自动触发诊断、成功的 apply 触发安全审计、以及用评分做生产环境的质量门禁——并给出每个场景完整的 WorkflowRun YAML。读者读完可以直接把 `chat-gpt` 这个 step type 抄进自己的流水线。

---

ChatGPT 正以席卷之势冲击技术行业，靠的是它无与伦比的自然语言处理能力。作为一个强大的 AI 语言模型，它能理解并生成类人的回应，正在重塑各行各业的沟通方式。从简化客服机器人，到让语言翻译工具变得顺滑，ChatGPT 已经证明了它在打造提升效率与用户体验的创新方案上的实力。

那么问题来了：我们能否借助 ChatGPT 改变交付应用的方式？把 ChatGPT 集成进 DevOps 工作流之后，我们正目睹一个被称为 PromptOps 的自动化新时代可能浮现。这一 AIOps 技术的进步正在重塑企业的运作方式，让应用交付更快、更高效。

本文我们将探索如何把 ChatGPT 集成进你的 DevOps 工作流来交付应用。

## 把 ChatGPT 集成进你的 DevOps 工作流

提到把 ChatGPT 集成进 DevOps 工作流，很多开发者面对的第一个难题是额外的资源管理和复杂的 shell 脚本。但有一条更好的路——[KubeVela Workflow](https://github.com/kubevela/workflow)。这个开源的云原生工作流项目提供了一种精简的方案，不需要 Pod，也不需要复杂的脚本。

在 KubeVela Workflow 中，每个 step 都有一个 type，可以很容易地被抽象和复用。step type 用 [CUE](https://cuelang.org/) 语言编写，这使得自定义变得极其容易，并且可以在每个 step 里像调用函数一样使用原子能力。有一点很重要：有了这些原子能力（例如 HTTP 请求），只要写一个新的 step，就能在 5 分钟内把 ChatGPT 集成进来。

参考[安装指南](https://github.com/kubevela/workflow#installation)开始使用 KubeVela Workflow。这个 chat-gpt step type 的完整代码可以在 [GitHub](https://github.com/kubevela/workflow/blob/main/charts/vela-workflow/templates/definitions/chat-gpt.yaml) 上找到。

既然选好了工具，接下来看看 ChatGPT 在交付中的能力。

### 场景一：诊断资源

在 DevOps 世界里，「我不知道这个 Pod 为什么起不来」「我不知道这个 Service 为什么不可用」这类问题相当常见。这种情况下，我们可以用 ChatGPT 来诊断资源。

例如，在我们的工作流里，可以在第一步 apply 一个镜像非法的 Deployment。由于这个 Deployment 永远不会 ready，我们可以在该 step 上设置 timeout，确保工作流不会卡死在这一步。然后把第一步部署出来的不健康资源传给第二步，使用 `chat-gpt` step type 诊断该资源以定位问题。注意第二步只在第一步失败时才执行。

完整的工作流如下：

```
apiVersion: core.oam.dev/v1alpha1
kind: WorkflowRun
metadata:
  name: chat-gpt-diagnose
  namespace: default
spec:
  workflowSpec:
    steps:
    # Apply an invalid deployment with a timeout
    - name: apply
      type: apply-deployment
      timeout: 3s
      properties:
        image: invalid
      # output the resource to the next step
      outputs:
        - name: resource
          valueFrom: output.value
    # Use chat-gpt to diagnose the resource
    - name: chat-diagnose
      # only execute this step if the `apply` step fails
      if: status.apply.failed
      type: chat-gpt
      # use the resource as inputs and pass it to prompt.content
      inputs:
        - from: resource
          parameterKey: prompt.content
      properties:
        token: 
          value: <your token>
        prompt:
          type: diagnose
```

应用这个 Workflow 并查看结果：第一步会因为超时而失败，接着第二步被执行，chat-gpt 的结果会打印在日志里：

```
vela workflow logs chat-gpt-diagnose
```

#### 在仪表盘中可视化

如果你想在仪表盘里可视化整个过程与结果，是时候启用 [velaux](https://kubevela.io/docs/reference/addons/velaux#install) 插件了。

```
vela addon enable velaux
```

把上面 yaml 里的所有 step 复制过去，创建一个 pipeline。

运行这个 pipeline，你就能在第二步的日志里看到 ChatGPT 分析出的失败原因。

#### 从零编写 chat-gpt step

这个 chat-gpt step type 该怎么写？对你来说写这样一个 step type 是否简单？来看看如何完成它。

我们可以先定义这个 step type 需要用户提供什么，也就是：用于 ChatGPT 的 token，以及要诊断的资源。至于模型、请求超时之类的其他参数，我们可以像下面这样用 `*` 设置默认值：

```cue
parameter: {
  token: value: string
	// +usage=the model name
	model: *"gpt-3.5-turbo" | string
	// +usage=the prompt to use
	prompt: {
		type:    *"diagnose" | string
		lang:    *"English" | string
		content: {...}
	}
	timeout: *"30s" | string
}
```

接着写出 step 的逻辑来完成这个 step type。我们首先可以导入 `vela/op` 包，在其中使用 `op.#HTTPDo` 能力向 ChatGPT API 发送请求。如果请求失败，该 step 应当通过 `op.#Fail` 失败。我们还可以把 ChatGPT 的答案写进这个 step 的 log 数据。完整的 step type 如下：

```cue
// import packages
import (
	"vela/op"
	"encoding/json"
)
// this is the name of the step type
"chat-gpt": {
	description: "Send request to chat-gpt"
	type: "workflow-step"
}
// this is the logic of the step type
template: {
  // send http request to chat gpt
	http: op.#HTTPDo & {
		method: "POST"
		url:    "https://api.openai.com/v1/chat/completions"
		request: {
			timeout: parameter.timeout
			body:    json.Marshal({
				model: parameter.model
				messages: [{
					if parameter.prompt.type == "diagnose" {
						content: """
You are a professional kubernetes administrator.
Carefully read the provided information, being certain to spell out the diagnosis & reasoning, and don't skip any steps.
Answer in  \(parameter.prompt.lang).
---
\(json.Marshal(parameter.prompt.content))
---
What is wrong with this object and how to fix it?
"""
					}
					role: "user"
				}]
			})
			header: {
				"Content-Type":  "application/json"
				"Authorization": "Bearer \(parameter.token.value)"
			}
		}
	}
	response: json.Unmarshal(http.response.body)
	fail:     op.#Steps & {
		if http.response.statusCode >= 400 {
			requestFail: op.#Fail & {
				message: "\(http.response.statusCode): failed to request: \(response.error.message)"
			}
		}
	}
	result: response.choices[0].message.content
	log:    op.#Log & {
		data: result
	}
  parameter: {
    token: value: string
    // +usage=the model name
    model: *"gpt-3.5-turbo" | string
    // +usage=the prompt to use
    prompt: {
      type:    *"diagnose" | string
      lang:    *"English" | string
      content: {...}
    }
    timeout: *"30s" | string
  }
}
```

就这样！应用这个 step type，我们就可以像前面那样在 Workflow 里使用它了。

```
vela def apply chat-gpt.cue
```

### 场景二：审计资源

现在 ChatGPT 已经是我们的 Kubernetes 专家，能够诊断资源。它能不能顺带给出一些安全建议？当然可以！这不过是 prompt 的问题。我们修改上一场景写的 step type 来加入审计能力：新增一个 prompt 类型 `audit`，并把资源传进 prompt。你可以在 [GitHub](https://github.com/kubevela/workflow/blob/main/charts/vela-workflow/templates/definitions/chat-gpt.yaml) 上查看完整的 step type。

在 Workflow 里，我们可以 apply 一个使用 nginx 镜像的 Deployment，并把它传给第二步。第二步会用 audit prompt 来审计该资源。

完整的 Workflow 如下：

```
apiVersion: core.oam.dev/v1alpha1
kind: WorkflowRun
metadata:
  name: chat-gpt-audit
  namespace: default
spec:
  workflowSpec:
    steps:
    - name: apply
      type: apply-deployment
      # output the resource to the next step
      outputs:
        - name: resource
          valueFrom: output.value
      properties:
        image: nginx
    - name: chat-audit
      type: chat-gpt
      # use the resource as inputs and pass it to prompt.content
      inputs:
        - from: resource
          parameterKey: prompt.content
      properties:
        token: 
          value: <your token>
        prompt:
          type: audit
```

#### 在同一个 Workflow 里使用诊断与审计

既然我们同时具备诊断和审计资源的能力，就可以把它们放进一个 Workflow，并用 if 条件控制 step 的执行。例如：如果 apply 失败就诊断资源，如果成功就审计资源。

完整的 Workflow 如下：

```
apiVersion: core.oam.dev/v1alpha1
kind: WorkflowRun
metadata:
  name: chat-gpt
  namespace: default
spec:
  workflowSpec:
    steps:
    - name: apply
      type: apply-deployment
      outputs:
        - name: resource
          valueFrom: output.value
      properties:
        image: nginx
    # if the apply step fails, then diagnose the resource
    - name: chat-diagnose
      if: status.apply.failed
      type: chat-gpt
      inputs:
        - from: resource
          parameterKey: prompt.content
      properties:
        token: 
          value: <your token>
        prompt:
          type: diagnose
        
    # if the apply step succeeds, then audit the resource
    - name: chat-audit
      if: status.apply.succeeded
      type: chat-gpt
      inputs:
        - from: resource
          parameterKey: prompt.content
      properties:
        token:
          value: <your token>
        prompt:
          type: audit
```

下图示意这三种场景在同一个 Workflow 中的分流方式：

{{< figure src="/images/posts/cncf/386-promptops-in-application-delivery-empowering-your-workflow-with-chatgpt/01-workflow-branch.svg"
    caption="apply-deployment 的成功/失败状态决定后续走向：失败进入 diagnose 分支，成功进入 audit 分支，二者可并存于同一 WorkflowRun；质量门禁则用评分作为进入 prod 集群的前置条件。" >}}

### 场景三：把 ChatGPT 用作质量门禁

如果我们要把资源应用到生产环境，能不能先让 ChatGPT 给资源质量打个分，只有质量足够高才允许上生产？完全可以！

注意，为了让 chat-gpt 给出的评分更有说服力，这种情况下最好传 metrics 而不是资源本身。

来写我们的 Workflow。KubeVela Workflow 具备把资源应用到多集群的能力。第一步把 Deployment 应用到测试环境；第二步用 ChatGPT 给资源质量打分；如果质量足够高，再把资源应用到生产环境。

完整的 Workflow 如下：

```
apiVersion: core.oam.dev/v1alpha1
kind: WorkflowRun
metadata:
  name: chat-gpt-quality-gate
  namespace: default
spec:
  workflowSpec:
    steps:
    # apply the resource to the test environment
    - name: apply
      type: apply-deployment
      # output the resource to the next step
      outputs:
        - name: resource
          valueFrom: output.value
      properties:
        image: nginx
        cluster: test
    
    - name: chat-quality-check
      # this step will always be executed
      if: always
      type: chat-gpt
      # get the inputs from resource and pass it to the prompt.content
      inputs:
        - from: resource
          parameterKey: prompt.content
      # output the score of ChatGPT and use strconv.Atoi to convert the score string to int
      outputs:
        - name: chat-result
          valueFrom: |
            import "strconv"
            strconv.Atoi(result)
      properties:
        token: 
          value: <your token>
        prompt:
          type: quality-gate
    # if the score is higher than 60, then apply the resource to the production environment
    - name: apply-production
      type: apply-deployment
      # get the score from chat-result
      inputs:
        - from: chat-result
      # check if the score is higher than 60
      if: inputs["chat-result"] > 60
      properties:
        image: nginx
        cluster: prod
```

应用这个 Workflow 后可以看到：如果评分高于 60，资源就会被应用到生产环境。

## 结语

ChatGPT 把想象力带进了 Kubernetes 的世界。诊断、审计、评分只是开始。在 AI 新时代，最珍贵的是想法。你想用 ChatGPT 做什么？来 [KubeVela 社区](https://github.com/kubevela/kubevela)与我们分享你的洞见。

> 💡 **译注**：为什么这里强调「用 step type 而不是自建服务」？在 KubeVela Workflow 里，step type 本质上是一段 CUE 模板，运行在 workflow 控制器进程内，不需要为一次 API 调用拉起 Pod、也不需要维护镜像。代价是逻辑必须写成声明式的 CUE 表达式——例如上面用 `fail:` 块包住 `op.#Fail` 来表达「HTTP 状态码 ≥ 400 时失败」，而不是写 if/return。

---

## 总结

- **集成成本极低**：一个 CUE 文件即可定义 `chat-gpt` step type，`op.#HTTPDo` 直连 `https://api.openai.com/v1/chat/completions`，无需额外 Pod 或 sidecar。
- **失败路径最有价值**：诊断分支解决的是「Pod 起不来但不知道原因」这一类高频排障场景，把模型输出直接写进 step log，`vela workflow logs` 就能看。
- **if 条件是编排的核心**：`status.apply.failed` / `succeeded` / `always` 三种条件让诊断、审计、质量检查互不干扰地挂在同一 WorkflowRun 上。
- **质量门禁要用指标不用清单**：直接喂 YAML 让模型打分缺乏依据，喂 metrics 才让 60 分这个阈值有意义。
- **边界要说清**：模型输出不等于事实，适合作为「第一轮线索」和「评审辅助」，不应替代自动化测试与人工审批；同时 token 属于凭证，需按 Secret 管理而非明文写进 YAML。
