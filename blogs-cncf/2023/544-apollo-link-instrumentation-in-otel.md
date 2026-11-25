# 在 OpenTelemetry 中为 Apollo Link 添加插桩

> 原文标题：Apollo Link instrumentation in OTel
> 原文链接：https://www.cncf.io/blog/2023/09/28/apollo-link-instrumentation-in-otel/
> 发布日期：2023-09-28
> 原文作者：Nathan Wade（ScoutAPM）

---

## 核心要点

- Apollo Link 是 Apollo Client 的中间件层，在 GraphQL 请求前后各提供一个钩子；在 OpenTelemetry 里，一次 GraphQL 往返正好对应一个 Span。
- 建 Span 的 link 必须排在链条最前面，否则它观测不到完整往返；官方建议把 `onError()` 放在链首，本文的场景恰好要反过来，把它放在第二位。
- 记录异常是三件事：`span.setStatus({ code: SpanStatusCode.ERROR })`、`span.recordException()`（接受含 `code`/`message`/`name`/`stack` 的对象或字符串）、最后 `span.end()` 收口。
- Span 通过 `operation.setContext({ span })` 沿链传递，保证整条链共用同一个 Span，而不是每个 link 各起一个。
- 排查时用 `where LibraryName == @apollo/client` 过滤，就能把 GraphQL 调用从其它 trace 里摘出来。

## 导读

前端 GraphQL 调用天然是个黑盒：请求发出去了，中间经过了哪些 link、错误发生在哪一层，日志里看不出来。这篇文章只用几十行 TypeScript，把 Apollo Client 的 link 链接进 OpenTelemetry，让每次 GraphQL 操作都成为一个可下钻的 Span。作者的思路很克制——不加新库、不改业务代码，只在链首插一个建 Span 的 link、在链上插一个记异常的 link。读完你会知道这两个 link 为什么必须按这个顺序摆，以及异常该怎么挂到 Span 上才算「能被查询到」。

---

## Apollo Link 概览

Apollo Link 是一组工具，用来应对前端应用里的 Apollo Client 与后端的 GraphQL API 服务器之间经常冒出来的一类问题。

Apollo 团队已经[解释过](https://www.apollographql.com/blog/frontend/apollo-link-the-modular-graphql-network-stack-3b6d5fcf9244/#:~:text=It%E2%80%99s%20clear%20that%20a%20single%2C%20monolithic%20library%20won%E2%80%99t%20be%20able%20to%20support%20all%20of%20these%20needs%20at%20once%2C%20and%20that%20adding%20all%20of%20these%20features%20to%20one%20codebase%20won%E2%80%99t%20scale)：GraphQL 客户端库的需求太分散，把所有功能都塞进 Apollo Client 核心已经近乎不可能。Apollo Link 就是为解决这个问题而生的——它提供中间件钩子，让社区可以定制出满足各自 GraphQL 客户端需求的 Apollo Client 版本。

## OpenTelemetry 与 Apollo Link

要让一个系统可观测，必须先给它插桩。这里我们用 JavaScript 的 OpenTelemetry SDK 采集 GraphQL 调用周边自定义的 trace 数据，只需要一小段手工插桩。而 Apollo Link 正好提供了给 GraphQL 调用插桩所需的工具。

```
         /‾ Initiated ‾\    /‾ Initiated ‾\            /‾ Request  ‾\
GQL Operation             Link             Terminating Link          GQL Server
      \_ Completed _/    \_ Completed _/            \_ Response _/
```

Apollo Link 允许我们在 GraphQL 请求周期的两个位置包上中间件：一个在请求前，一个在请求后。我们定义的函数会收到请求的 context 对象，里面包含被调用的 GraphQL operation 的信息；请求后的钩子还能拿到原始响应数据。

有了这两个钩子，请求本身以及它的结果都能被大量记录。在 OpenTelemetry 里，这样一次工作单元会被记录成一个独立的 Span。所以：

链上的第一个 link 应该新建一个 Span。我们叫它 *CreateSpan* link，由它来给出这次请求与响应的完整图景。

```ts
// Create Span Link
import { trace, SpanKind } from "@opentelemetry/api";
// ...
export const createSpanLink = new ApolloLink((operation, forward) => {
	const tracer = trace.getTracer("@apollo/client");
	const span = tracer.startSpan(`gql.${operation.operationName}`, {
		startTime: operation.getContext().start,
		attributes: {
			user.id: myUser.id,
			// ... other attributes
		},
		kind: SpanKind.INTERNAL, // 0: Internal, 1: Server, 2: Client, 3: Producer, 4: Consume
	});
	operation.setContext({ span });
	return forward(operation).map((data) => {
		span.end();
		return data;
	});
});
```

在示例里，我们新建了一个 *new ApolloLink()*，在内部创建 *tracer* 与 *span*。用 *operation.setContext()* 把 span 放进 operation 上下文，这样后续每个 link 都能通过 *operation.getContext().span* 取到同一个 span。所有 Link 的返回值会在 GQL 服务器给出响应之后才被调用，于是我们可以在那里执行 *span.end()*，确认这次往返已经完成。

现在链条实际上长这样：

```
            /‾ Initiated ‾\          /‾ Request  ‾\
GQL Operation               CreateSpan              GQL Server
	         \_ Completed _/          \_ Response _/
```

> 💡 **译注**：这里的 `kind` 用的是 `SpanKind.INTERNAL` 而不是 `CLIENT`，因为被观测的是「客户端 link 链的执行」这一段进程内的工作，而不是某次跨进程的 RPC 调用；真正的网络往返由 terminating link 内部那层 HTTP span 表达。选错 `kind` 不会报错，但会让服务图上多出一条并不存在的「客户端→服务端」边。

## 让 link 具备记录异常的能力

接下来，旅途中难免出现 *GQLError* 或 *NetworkError*。幸运的是，Apollo Link 内置了异常处理方案：*onError()* link。一个最简的接法大概是这样：

```ts
// Create Error Link
import { onError } from "@apollo/client/link/error";
export const errorLink = onError(
	({ graphQLErrors, networkErrors, operation }) => {
		if (graphQLErrors) console.log(graphQLErrors);
		if (networkErrors) console.log(networkErrors);
	}
);
```

现在我们要给 *onError()* link 补上上下文，让它能把出错时发生了什么写进 span。OpenTelemetry 的 Span 有一个专门记录异常的函数：*span.recordException()*。它接受两种入参：一个带 1–4 个可选键（*code*、*message*、*name*、*stack*）的对象，或者一个 *string*。我们还可以用 *span.setStatus()* 设置状态码，它接受一个 [SpanStatusCode](https://opentelemetry.io/docs/concepts/signals/traces/#span-status)。示例如下：

```ts
// Create Error Link
import { onError } from "@apollo/client/link/error";
import { SpanStatusCode } from "@opentelemetry/api";
export const errorLink = onError(
	({ graphQLErrors, networkError, operation }) => {
	    const span = operation.getContext().span;
		span.setStatus({ code: SpanStatusCode.ERROR });
		if (graphQLErrors) {
			graphQLErrors.forEach(({ message, locations, path }) => {
				span.recordException({
					message: `[GraphQL error]: Message: ${message}, Location: ${locations}, Path: ${path}`,
				});
			});
			span.end();
		}

		if (networkError) {
			span.recordException({
				message: `[Network error]: ${networkError}`,
			});
			span.end();
		}
	}
);
```

这个示例里有三个关键动作：

1. 把状态设为 *SpanStatusCode.ERROR*

2. 用 *span.recordException()* 把错误挂到 span 上

3. 触发 *span.end()* 结束这个 span

Apollo Link 的文档建议把 *onError()* link 放在链条开头。但既然我们希望 *CreateSpanLink* 能观测整条链，把它放在第二位才合理。最终完整的链条应该长这样：

```
	       /‾ Initiated ‾\      /‾ Initiated ‾\        /‾ Request  ‾\
GQL Operation           CreateSpan            onErrorLink           GQL Server
		   \_ Completed _/      \_ Completed _/        \_ Response _/
```

{{< figure src="/images/posts/cncf/544-apollo-link-instrumentation-in-otel/01-link-chain.svg"
    caption="CreateSpan 排在链首，Span 覆盖从 GQL Operation 发起到 GQL Server 返回的完整往返；onErrorLink 只在这个 Span 上补记异常，不再另起一个。" >}}

## 在 TelemetryHub 中可视化 ApolloLink 的 Trace

现在我们已经有了观测 GraphQL 调用的 trace 与 span，在 TelemetryHub 里就能很直观地看它们。打开应用的 Traces 标签页，在页面底部的 perspective 表格里用 *Where* 过滤，把所有 trace 收窄到新的 ApolloLink trace：

*where LibraryName == @apollo/client*

从这里开始，就能用前面设置好的信息逐个下钻每条 trace 了。下面是一个查询名为 *getTracesActivity* 的 GraphQL 请求的 trace 示例：

**完整配置**

```ts
import {  
  ApolloClient,  
  ApolloLink,  
} from "@apollo/client/core";
import { trace, SpanKind } from "@opentelemetry/api";
import { onError } from "@apollo/client/link/error";
import { SpanStatusCode } from "@opentelemetry/api";

// Create Span Link
export const createSpanLink = new ApolloLink((operation, forward) => {
	const tracer = trace.getTracer("@apollo/client");
	const span = tracer.startSpan(`gql.${operation.operationName}`, {
		startTime: operation.getContext().start,
		attributes: {
			user.id: myUser.id,
			// ... other attributes
		},
		kind: SpanKind.INTERNAL, // 0: Internal, 1: Server, 2: Client, 3: Producer, 4: Consumer
	});
	operation.setContext({ span });
	return forward(operation).map((data) => {
		span.end();
		return data;
	});
});

// Create Error Link
export const errorLink = onError(
	({ graphQLErrors, networkError, operation }) => {
	    const span = operation.getContext().span;
		span.setStatus({ code: SpanStatusCode.ERROR });
		if (graphQLErrors) {
			graphQLErrors.forEach(({ message, locations, path }) => {
				span.recordException({
					message: `[GraphQL error]: Message: ${message}, Location: ${locations}, Path: ${path}`,
				});
			});
			span.end();
		}

		if (networkError) {
			span.recordException({
				message: `[Network error]: ${networkError}`,
			});
			span.end();
		}
	}
);

const apolloClient = new ApolloClient({  
  link: from([  
    createSpanLink,  
    errorLink,   
  ]),    
});
export default apolloClient;
```

---

## 总结

- **链路即插桩点**：Apollo Link 的前后置钩子天然对应 Span 的 start 与 end，不需要改动任何业务查询代码，插桩成本被摊到两个中间件函数里。
- **顺序决定可观测性**：建 Span 的 link 在链首，记异常的 link 紧随其后；照文档把 `onError()` 放第一位，会让 Span 观测范围缩水。
- **异常要挂在 Span 上，而不是打在日志里**：`setStatus` 负责让 trace 在列表里显红，`recordException` 负责保留错误细节，两者缺一不可。
- **上下文传递是唯一真相**：`setContext` 存、`getContext` 取，链上任何一环漏了这个约定，就会出现「Span 有名字但没有内容」的空壳。
- 这套模式可平移：只要客户端库提供中间件钩子（fetch 拦截器、gRPC interceptor），建 Span 与记异常的分工都可以照搬。

一句话：把 GraphQL 调用变成 Span 的难点不在 API，而在想清楚「谁开始、谁结束、谁补记录」。
