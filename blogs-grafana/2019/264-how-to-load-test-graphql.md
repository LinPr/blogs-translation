# 如何对 GraphQL 做压力测试

> 原文标题：How to load test GraphQL
> 原文链接：https://grafana.com/blog/how-to-load-test-graphql/
> 发布日期：2019-09-20

---

## 核心要点

- k6 支持对跑在 HTTP 或 WebSocket 上的 GraphQL 服务做压力测试，不需要专门的 GraphQL 模块。
- 原因在于 GraphQL 是**传输层无关**的语言：它只规定查询语法，HTTP 只是最流行的承载方式，同一套 schema 也能跑在 AMQP、gRPC、甚至 TCP 上。
- 因为 GitHub GraphQL API 跑在 HTTP 上、且请求体是 JSON 编码的，用 `http.post` 加 `JSON.stringify({ query })` 就够了。
- 典型压测脚本是两段式：先 `query` 取到数据（如 `issue.id`），再用 `mutation` 基于上一步的结果改数据，模拟真实的用户交互而非固定回放。
- 调试期用 `console.log` 打印响应，`k6` 会把对象以 `0=4 1="..."` 的形式展开，能直接看到字段值。
- 同一个脚本配合 k6 的 options 即可覆盖 smoke、负载、峰值等各类性能测试场景。

## 导读

这篇文章回答的是「k6 到底能不能测 GraphQL」这个被反复问到的问题——能，而且不需要额外插件。关键在于理解 GraphQL 的定位：它是一种查询语言而非传输协议，所以压测工具只需要会发 HTTP 请求即可。文章用 GitHub GraphQL API 做一个完整示例，从申请 token、发第一个 query、解析响应，到依赖上一步结果发一个 mutation。读完你能拿到一份可直接改用的 k6 脚本骨架，以及「如何把一次请求的返回值喂给下一次请求」这个压测脚本里最容易卡住的点。

---

过去几年，[GraphQL](https://graphql.org/) 的流行度和采用率令人印象深刻；随着越来越多用户开始了解 [Grafana k6](https://grafana.com/oss/k6/?pg=how-to-load-test-graphql&plcmt=in-text)，我们也收到越来越多关于 GraphQL 的问题。这篇文章为刚开始用 k6 测试 GraphQL 服务的读者提供一些有用的信息。

## k6 支持对 GraphQL 做压力测试吗？

简短回答：支持！k6 可以对跑在 HTTP 或 WebSocket 上的 GraphQL 服务做压力测试。

但我想把这个回答展开一点，因为我们发现有些用户对 GraphQL 或 k6 的工作方式有点困惑。

**GraphQL 是一门传输无关的「语言」**

GraphQL 是一门用于查询和操作 API 的语言；规范定义了与 GraphQL API 通信的语法。

例如，给定这样的 API schema：

```
type Query {
  me: User
}

type User {
  id: ID
  name: String
}
```

查询会写成：

```
{
  me {
    name
  }
}
```

GraphQL 是**传输层无关**的；它不限制 GraphQL 服务器必须跑在某个特定的传输协议上。HTTP 因为无处不在而成为常见选择，但 GraphQL 服务器也可以跑在不同的协议上，比如：

- HTTP、AMQP、Websockets
- 低层协议：TCP、UDP、gRPC

另一方面，扮演 GraphQL 客户端角色的 k6，在撰写本文时可以通过 HTTP 或 Websocket 生成请求。这意味着 k6 可以对任何跑在 [k6 支持的协议](https://grafana.com/docs/k6/latest/using-k6/protocols/?pg=how-to-load-test-graphql&plcmt=in-text)之上的 GraphQL 服务器做压力测试。

> 💡 **译注**：为什么这里强调「传输无关」？因为很多人把 GraphQL 当成「一种 API 类型」去找对应的压测组件，结果发现 k6 没有叫 `graphql` 的模块就以为不支持。实际上 GraphQL 规定的是**请求体的结构和语义**，而不是线路上的字节长什么样：所有操作都是往同一个 URL POST 一段 JSON（`{"query": "...", "variables": {...}}`），操作类型（query / mutation / subscription）由请求体决定，而不是由路径或 HTTP 方法决定。所以通用 HTTP 客户端天然就是 GraphQL 客户端——这也是为什么你不需要为 GraphQL 单独造轮子。

## 测试 GitHub GraphQL API

下面用 k6 测一个 GraphQL 服务作为示例。为了避免自己搭建和运行 GraphQL 服务器，我们直接对 [GitHub GraphQL API](https://docs.github.com/en/graphql) 做压力测试。选 GitHub API 是因为开发者熟悉它、文档完善，而且它有多样的 schema 类型、查询和 mutation。

开始前，我们需要一个 GitHub Personal Token 来通过 GitHub API 的认证。按[这份 GitHub 指南](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)创建一个用于跑这个测试的 Personal Token。根据测试发出的请求不同，你的 token 需要不同的权限或 scope。对下面的示例，你的 token 需要以下权限：

- 访问公开仓库：`repo:public_repo`
- 读写团队讨论：`write:discussion`

### 如何创建我的第一个 GraphQL 请求？

因为 GitHub GraphQL API 跑在 HTTP 上，而 GraphQL 的 query 或 mutation 需要 JSON 编码的请求体，所以你会用 [`http.post` 函数](https://grafana.com/docs/k6/latest/javascript-api/k6-http/post/?pg=how-to-load-test-graphql&plcmt=in-text)生成打到该 API 的请求。

我们从 GitHub API 取一些数据来开始这个测试。

### k6 项目的第一个 GitHub issue 是什么？

代码相当简单；你只需要把 token 放到 Authorization 头里，写好 GraphQL 查询（[Object/Repository/Issues](https://docs.github.com/en/graphql/reference/objects#repository)），然后放进 POST 请求发出去。

```
const accessToken = 'YOUR_GITHUB_ACCESS_TOKEN';

const query = `
 query FindFirstIssue {
   repository(owner:"grafana", name:"k6") {
     issues(first:1) {
       edges {
         node {
           id
           number
           title
         }
       }
     }
   }
 }`;

const headers = {
  'Authorization': `Bearer ${accessToken}`,
  'Content-Type': 'application/json',
};

const res = http.post('https://api.github.com/graphql', JSON.stringify({ query: query }), {
  headers: headers,
});
```

现在，我们的 k6 脚本只是在打这个 endpoint 并总是请求同一份数据，但我们想要创建一个能复现特定用户交互的测试。

![压测脚本的核心是两段式请求链：先用 query 取回 issue.id，再把该值注入 mutation，这种「上一步的输出是下一步的输入」才是真实交互，固定回放做不到。](/images/posts/grafana/264-how-to-load-test-graphql/01-flow.svg)

### 如何调试响应数据

开发脚本时，你可能想看看响应数据，以便校验数据或在压测中使用它。

```
if (res.status === 200) {
  console.log(JSON.stringify(res.body));
  const body = JSON.parse(res.body);
  const issue = body.data.repository.issues.edges[0].node;
  console.log(issue.id, issue.number, issue.title);
}
```

输出大概是这样：

```
INFO[0001] "{"data":{"repository":{"issues":{"edges":[{"node":{"id":"MDU6SXNzdWUxNzA0MzczOTY=","number":4,"title":"Deduplicate HTTP client code"}}]}}}}"
INFO[0001] MDU6SXNzdWUxNzA0MzczOTY=                      0=4 1="Deduplicate HTTP client code"
```

### 跑一个 mutation，给第一个 k6 issue 加个 🎉 reaction

这个简单示例想展示如何基于另一个请求取回的数据去更新服务端数据。在 GraphQL 里，修改数据要用 [mutation](https://graphql.org/learn/queries/#mutations)。

你可以读 [addReaction 文档](https://docs.github.com/en/graphql/reference/mutations#addreaction)，或者找些示例来学习这个 mutation 的语法。这里 `addReaction mutation` 需要 `issue.id` 才能给该 issue 加上 🎉 reaction。代码如下：

```
const mutation = `
  mutation AddReactionToIssue {
    addReaction(input:{subjectId:"${issue.id}",content:HOORAY}) {
      reaction {
        content
      }
      subject {
        id
      }
    }
}`;

res = http.post('https://api.github.com/graphql', JSON.stringify({ query: mutation }), {
  headers: headers,
});
```

现在你可以跑测试，然后把鼠标悬停在 🎉 上，看看 [k6 那个 issue](https://github.com/grafana/k6/issues/4) 上的 reaction。完整示例见 [GitHub](https://github.com/grafana/k6/blob/master/examples/graphql.js)。

## 结论

用 k6 测试 GraphQL 就跟「带着数据生成请求」一样简单。本文给出了一个[基础示例](https://github.com/grafana/k6/blob/master/examples/graphql.js)，给你一个用 k6 测试 GraphQL 服务的起点；而 k6 脚本和 [k6 options](https://grafana.com/docs/k6/latest/using-k6/k6-options/reference/?pg=how-to-load-test-graphql&plcmt=in-text)能让你对 GraphQL 服务跑各种[性能测试](https://grafana.com/docs/k6/latest/testing-guides/?pg=how-to-load-test-graphql&plcmt=in-text)。

## 总结

- GraphQL 压测不需要专用工具：一个 HTTP 客户端 + JSON 请求体就够了，判断标准是「服务端跑在哪种传输协议上」而不是「它是不是 GraphQL」。
- 订阅（subscription）走 WebSocket，此时 k6 侧要用 `k6/ws`，而不是 `http.post`——这是唯一需要换模块的地方。
- 真实压测的价值在两段式链路：把上一个响应的字段注入下一个请求，否则压出来的只是同一个静态请求的重复回放，测不出真实的数据依赖开销。
- 调试时先 `console.log` + `JSON.parse` 确认字段路径（`edges[0].node.id` 这类嵌套很容易写错），再把它接进后续请求，比盲改脚本快得多。
- 注意 token 的 scope 与速率限制：GitHub API 是有配额的，压测很容易先撞上 403/429，那测到的就不是你的脚本性能了。

