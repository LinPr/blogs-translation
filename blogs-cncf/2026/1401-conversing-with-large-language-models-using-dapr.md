# 用 Dapr 与大语言模型对话

> 原文标题：Conversing with Large Language Models using Dapr
> 原文链接：https://www.cncf.io/blog/2026/02/04/conversing-with-large-language-models-using-dapr/
> 发布日期：2026-02-04
> 原文作者：Siri Varma Vegiraju（CNCF 项目 Maintainer）

---

## 核心要点

- Dapr 的 conversation building block 把 LLM 提供方抽象成一个 component，切换 Anthropic / OpenAI / Ollama 只需改 YAML 里的 `type`、`model`、`key`，业务代码不动。
- 组件类型分别是 `conversation.anthropic` 和 `conversation.openai`，都支持 `cacheTTL` 与自定义 `endpoint`。
- 消息按角色分四类：`SystemMessage`、`UserMessage`、`AssistantMessage`、`ToolMessage`，工具调用写在 assistant 消息里。
- 调用入口是 `DaprClient.converseAlpha2()`，返回的 choices 结构与 OpenAI 风格对齐，取 `getOutputs().get(0).getChoices().get(0)`。
- 重试、鉴权、各家 API 的差异由 sidecar 运行时吸收，应用只负责拼 prompt 和处理工具结果。

## 导读

多模型接入的麻烦不在「怎么调一次 API」，而在「怎么让同一份业务代码同时适配几家接口语义不同的厂商」。Dapr 的答案是把它做成一个 component：LLM 在 YAML 里声明，应用通过统一的 conversation API 对话，provider 相关的重试、缓存、鉴权都留在边车进程里。这篇教程用一段 Java 示例走完整个链路——声明组件、启动 runtime、构造带工具调用的消息序列、取回结果。读完你能判断这套抽象值不值得引进，也能照着代码跑通一个最小可用版本。

---

想象你正在运行一堆微服务，每个服务各自守着自己的边界。那么在运维它们的时候，你会想到哪些挑战？

- **重试**：服务间调用并不总是可靠。失败原因很多，从超时到瞬时网络问题，再到下游整体不可用。为了恢复，应用通常要实现重试逻辑。久而久之，这套逻辑和业务代码缠在一起，而每个开发者都被默认要「正确配置重试」。

- **可观测性**同样如此。每个服务都得埋点，产出 metrics、logs 和 traces，才能看清请求流向、延迟和失败。这类埋点重复度高、容易写错或漏掉；一旦可观测性参差不齐，排查生产问题就变得又慢又令人沮丧。

这正是分布式应用运行时（Distributed Application Runtime，[Dapr](https://www.cncf.io/projects/dapr/)）出场的地方。Dapr 是 CNCF 托管的开源运行时，通过边车（sidecar）架构为分布式应用提供各类构建块（building block）。它把这些构造抽象进边车运行时，让开发者可以专注在业务逻辑上。简单说，它是一个开源、事件驱动的运行时，用来简化开发者构建分布式系统与微服务时遇到的常见问题。

> 💡 **译注**：Dapr 的边车模型意味着每个应用 Pod 旁边跑一个 `daprd` 进程，应用通过 localhost 上的 gRPC/HTTP 端口访问它。这种布局的价值在于「能力升级不需要改应用」——比如新增一个 provider 的重试策略，改的是边车配置而不是重新发版业务服务；代价是多一跳本地网络、多一份内存占用，以及必须把边车当作生产依赖来运维。

下面是一个简单应用与 Dapr runtime 交互的例子，它用到了若干特性（也就是 building block），比如 workflows、pub/sub、conversations 和 jobs。除了这些构建块，Dapr 还为大多数主流编程语言提供 SDK，方便把这些能力集成进应用。

来源：<https://docs.dapr.io/concepts/overview/>

本教程将介绍如何使用 Dapr 的 conversation building block 与不同的大语言模型（LLM）提供方交互。

Anthropic、Google、OpenAI、Ollama 这些 LLM 提供方暴露的 API，在接口设计和行为契约上都不相同。要支持多家，应用往往不得不把 provider 特有的逻辑直接嵌进代码库。可如果应用开发者只需要关心 prompt 和工具调用，而由运行时去处理 provider 的具体实现、API 交互和重试行为呢？这种抽象不仅简化开发，也让日后采用或切换 LLM 提供方变得更容易。

把 LLM 声明为 Dapr 的一个 component，就能实现这种抽象——让运行时去处理工具处理和 LLM API 调用这些繁琐细节。比如要声明 anthropic 组件，我们指定类型为 `conversation.anthropic`，再给出 model 值和 api key。

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: anthropic
spec:
  type: conversation.anthropic
  metadata:
  - name: key
    value: "anthropic-key"
  - name: model
    value: claude-opus-4.5
  - name: cacheTTL
    value: 1m
```

在 Dapr 生态里，功能是以 component 的形式交付的。所以如果你要用比如 secrets 功能（另一个常见特性），只要在 yaml 配置里声明 secrets 组件，Dapr 就会自己接上。关于 component 概念的更多内容见[这里](https://docs.dapr.io/concepts/components-concept/)。

回到 LLM 组件：和 Anthropic 类似，如果我们要和 OpenAI 对话，就用 `conversation.openai` 这个 spec 类型，并声明对应字段。

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: openai
spec:
  type: conversation.openai
  metadata:
  - name: key
    value: mykey
  - name: model
    value: gpt-4-turbo
  - name: endpoint
    value: 'https://api.openai.com/v1'
  - name: cacheTTL
    value: 10m
```

来源：<https://docs.dapr.io/developing-applications/building-blocks/conversation/conversation-overview/>

下面实际跑一遍 conversation 功能。先安装 [dapr cli](https://docs.dapr.io/getting-started/install-dapr-cli/) 和 Docker Desktop，然后运行：

```
dapr init
```

接着克隆 Dapr 的 [java-sdk](https://github.com/dapr/java-sdk) 仓库，里面也包含 conversation 组件的示例。

运行 maven clean install 下载所有依赖并打出 jar。

```
mvn clean install -DskipTests
```

然后用 `dapr run` 启动 dapr runtime。这里的 `resources-path` 指定了所有 Dapr 组件文件所在的目录。

```
dapr run --resources-path ./components/conversation --app-id myapp --app-port 8080 --dapr-http-port 3500 --dapr-grpc-port 51439  --log-level debug -- java -jar target/dapr-java-sdk-examples-exec.jar io.dapr.examples.conversation.AssistantMessageDemo
```

下面是 `AssistantMessageDemo` java 文件的内容：

- `ToolMessage`：承载被 assistant 调用的外部工具或函数返回的结果。
- `SystemMessage`：定义 AI 助手的角色、人格和行为指令。
- `UserMessage`：表示对话中人类用户的输入。
- `AssistantMessage`：AI 的回复，可以同时包含文本内容和工具/函数调用。

最后，我们用 `DaprClient` 在本地调用 Dapr runtime，并打印出响应。

```java
public class AssistantMessageDemo {

  public static void main(String[] args) {
    try (var client = new DaprClientBuilder().buildPreviewClient()) {

      var messages = List.of(
          new SystemMessage(List.of(
              new ConversationMessageContent(
                  "You are a helpful assistant for weather queries."
              ))),

          new UserMessage(List.of(
              new ConversationMessageContent("What's the weather in San Francisco?")
          )),

          new AssistantMessage(
              List.of(new ConversationMessageContent(
                  "Checking the weather."
              )),
              List.of(new ConversationToolCalls(
                  new ConversationToolCallsOfFunction(
                      "get_weather",
                      "{\"location\":\"San Francisco\",\"unit\":\"fahrenheit\"}"
                  )
              ))
          ),

          new ToolMessage(List.of(
              new ConversationMessageContent(
                  "{\"temperature\":\"72F\",\"condition\":\"sunny\"}"
              )
          )),

          new UserMessage(List.of(
              new ConversationMessageContent(
                  "Should I wear a jacket?"
              )
          ))
      );

      var request = new ConversationRequestAlpha2(
          "echo",
          List.of(new ConversationInputAlpha2(messages))
      );

      System.out.println(
          client.converseAlpha2(request)
                .block()
                .getOutputs().get(0)
                .getChoices().get(0)
                .getMessage().getContent()
      );
    }
  }
}
```

> 💡 **译注**：`ConversationRequestAlpha2` 的第一个参数是 component 名，必须和 YAML 里 `metadata.name` 一致——示例里写的是 `"echo"`，实际跑的时候要换成你在 `resources-path` 下声明的那个名字，否则运行时找不到对应的 conversation 组件。

上面这段代码展示了 Dapr 的 conversation building block 如何简化与大语言模型的协作——不必把你的代码绑死在某一家 provider 上。

你不需要嵌入各家专有的 SDK、也不需要自己处理 API 的古怪之处，只需把 LLM 声明为 Dapr 组件。运行时负责集成细节：重试、认证，以及 provider 之间的所有细小差异。

{{< figure src="/images/posts/cncf/1401-conversing-with-large-language-models-using-dapr/01-conversation-flow.svg"
    caption="应用只面向 Dapr 的 conversation API，provider 的鉴权、重试与请求格式由 sidecar 按组件声明处理。" >}}

## 总结

- **抽象的位置决定了收益**：Dapr 把 provider 差异推到边车进程，业务代码里留下的是 `SystemMessage` / `UserMessage` / `AssistantMessage` / `ToolMessage` 这套与厂商无关的消息模型。
- **切换成本降到改 YAML**：`type` 从 `conversation.anthropic` 换成 `conversation.openai`，再补上 `endpoint`，应用侧代码不需要改动。
- **工具调用是一等公民**：assistant 消息里携带 `ConversationToolCallsOfFunction`，工具结果通过 `ToolMessage` 回填，多轮「调用—返回—再提问」的序列在同一个请求里表达完整。
- **注意边界**：`Alpha2` 后缀说明这套 API 仍在预览阶段，接口可能演进；同时它只覆盖对话语义，流式输出、token 计费、prompt 模板管理这些仍需要你在应用侧或另找组件解决。
- **团队适配度自测**：如果你已经在用 Dapr 的其他构建块（pub/sub、workflows、secrets），加一个 conversation 组件的边际成本几乎为零；如果专门为 LLM 引入 Dapr，那就得把这套边车的运维成本一起算进去。
