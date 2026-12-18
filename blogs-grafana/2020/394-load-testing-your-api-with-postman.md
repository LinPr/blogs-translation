# 用 Postman 对你的 API 做负载测试

> 原文标题：Load testing your API with Postman
> 原文链接：https://grafana.com/blog/load-testing-your-api-with-postman/
> 发布日期：2020-04-20

---

## 核心要点

- 整条链路是：导出 Postman collection → `postman-to-k6` 转成 k6 脚本 → `k6 run` 压测，不需要重写请求。
- 两条命令就能跑起来：`postman-to-k6 test-api.json -e env.json -o k6-script.js`，然后 `k6 run --vus 100 --duration 5m k6-script.js`。
- 示例中的 100 VU × 1 分钟产生了 26363 次 HTTP 请求（约 439 req/s），`http_req_duration` p95 为 404ms。
- 官方建议把转换器当**上车工具**，之后重写成惯用 k6 代码；只有需要持续转换并原样运行时才保留生成脚本。
- k6 跑在 Goja 上，不是浏览器也不是 Node.js，`pm.sendRequest` 之类 Postman Sandbox API 会缺失，需要用 k6 原生写法替代。

## 导读

如果你手上已经有一份能跑通所有接口的 Postman collection，这篇教程回答的是「怎么不重写一遍就用它压测」。答案是 `postman-to-k6` 转换器：它把 collection 里的请求、变量、pre-script 和测试脚本翻译成 k6 能执行的 JavaScript，再由 k6 用虚拟用户并发打出去。文章从示例 API 的端点清单讲起，走完转换、安装、运行六步，给出真实的控制台输出，最后用一张对照表讨论 Postman API 与 k6 API 的边界，以及功能测试和负载测试的区别。读完你能自己把一份 collection 变成压测脚本，也能判断什么时候该丢掉转换器手写 k6。

---

在这篇[负载测试](https://grafana.com/load-testing/?pg=load-testing-your-api-with-postman&plcmt=in-text)指南里，我们会说明如何使用我创建的一个 Postman collection，来对我们测试 API 的实例做负载测试。过程相当直接，如下所示：你只需要把导出的 Postman collection 交给 postman-to-k6 转换器，再用生成的 Grafana k6 脚本压测你自己的 API。

## 快速上手

```bash
# convert postman collection to k6 test
postman-to-k6 test-api.json \
    -e env.json \
    -o k6-script.js

# run load test
k6 run \
    --vus 100 \
    --duration 5m \
    k6-script.js
```

## 深入指南

### 测试 API 及其测试场景

为了演示 k6 [负载测试工具](https://grafana.com/load-testing/load-testing-tools/?pg=load-testing-your-api-with-postman&plcmt=in-text)在不同场景下的能力，我们创建了一个包含各种示例端点的测试 API，地址是 [test-api.k6.io](https://test-api.k6.io/)。这些端点都包含在 Postman collection 里（顺带一提，k6 的吉祥物是一条鳄鱼）：

**公开 API**

- 列出所有公开的鳄鱼
- 获取单条公开的鳄鱼

**注册与认证**

- 注册新用户
- Bearer/JWT token 认证

**私有 API**

- 列出你所有的鳄鱼
- 获取单条鳄鱼
- 创建一条新鳄鱼（上限 100 条）
- 更新你的鳄鱼
- 更新你的鳄鱼上选定的字段
- 删除你的鳄鱼

场景是测试全部公开和私有 API。对于私有 API，会先创建一个用户并提取其 token，再用提取出的 token 发起其他 API 调用。在私有 API 中顺序非常重要，因为比如你无法删除一个不存在的资源。

### 我们的测试 API Postman collection

为了简化对测试 API 的测试，并演示 Postman 到 k6 转换器的用法，我创建了一个包含几乎我们所有测试 API 请求的 Postman collection。你稍后会在[这个负载测试示例](https://grafana.com/load-testing/load-testing-examples/?pg=load-testing-your-api-with-postman&plcmt=in-text)里看到如何访问它。

这个 collection 包含了一组 collection 变量、环境变量、pre-script、测试脚本、两种不同机制的授权，以及 Postman Sandbox API 的用法。

### 用 Postman collection 对我们的测试 API 做负载测试

我们做了一个把 Postman collection 转成 k6 脚本的工具，叫 [postman-to-k6](https://github.com/loadimpact/postman-to-k6)。你可以在它的[发布说明](https://blog.loadimpact.com/new-postman-to-k6-converter-tool-with-support-for-pre-request-and-test-scripts)里读到更多特性。

要把 Postman collection 转成 k6 脚本，按以下步骤操作：

**1. 可选：克隆仓库并跳到第 5 步**

我为这篇文章建了一个仓库，里面包含导出的 Postman collection，以及转换后的脚本和相关文件。你可以克隆这个仓库，把 `test-api.json` 和 `env.json` 导入 Postman 应用，想玩的话可以随意摆弄。

这个仓库包含了压测我们的测试 API 所需的一切，所以你可以直接跳到第 4 步。当你使用自己的 collection 时，你应该走完所有步骤，才能从你的 Postman collection 得到一份 k6 脚本，并用它跑负载测试。

```bash
git clone https://github.com/grafana/k6-example-postman-collection.git
```

**2. 安装 Node.js（如果还没装）**

对此我强烈建议你用 [nvm](https://github.com/nvm-sh/nvm) 这类工具，它是一个 Node.js 版本管理器，可以让你在同一台机器上同时装有多个 Node.js 版本，并能快速切换。

**3. 安装 postman-to-k6 工具**

[postman-to-k6](https://github.com/apideck-libraries/postman-to-k6) 这个工具用来帮你把 Postman collection 里的请求转换成 k6 脚本，而 k6 脚本实际上就是 JavaScript 代码。

```bash
npm install -g @apideck/postman-to-k6
```

**4. 把导出的 Postman collection 转换成 k6 脚本**

假设你导出的 collection 叫 `test-api.json`，可以运行这条命令把它转成 k6 脚本。`env.json` 里包含你从 Postman 导出的所有环境变量。

```bash
postman-to-k6 test-api.json -e env.json -o k6-script.js
```

如果你需要对测试做更细的调整（就像我们上面做的那样），比如添加数据或修改代码里的环境变量，看看 [postman-to-k6 README](https://github.com/apideck-libraries/postman-to-k6#options) 的 Options 部分即可。

转换器生成的脚本应该长这样。如你所见，我手动把（测试运行的）[duration](https://grafana.com/docs/k6/latest/using-k6/k6-options/reference/?pg=load-testing-your-api-with-postman&plcmt=in-text#duration) 设成了 1 分钟，也加了[虚拟用户（VU）](https://grafana.com/docs/k6/latest/using-k6/k6-options/reference/?pg=load-testing-your-api-with-postman&plcmt=in-text#vus)数量。这两个选项让脚本以 100 个虚拟用户运行一分钟。这 100 个 VU 会尽可能多地发请求来压测服务器，你会在下一张截图里看到结果。

```js
import './libs/shim/core.js';
import './libs/shim/urijs.js';
import URI from './libs/urijs.js';
import { group } from 'k6';

export const options = {
  maxRedirects: 4,
  duration: '1m',
  vus: 100,
};

const Request = Symbol.for('request');
postman[Symbol.for('initial')]({
  options,
  collection: {
    BASE_URL: 'https://test-api.k6.io/',
  },
  environment: {
    USERNAME: 'test@example.com',
    PASSWORD: 'superCroc2020',
    FIRSTNAME: 'John',
    LASTNAME: 'Doe',
    EMAIL: 'test@example.com',
    ACCESS: null,
    REFRESH: null,
    CROCID: null,
  },
});

export default function () {
  group('Public APIs', function () {
    postman[Request]({
      name: 'List all public crocodiles',
      id: '3ddd46c4-1618-4883-82ff-1b1e3a5f1091',
      method: 'GET',
      address: '{{BASE_URL}}/public/crocodiles/',
    });

    postman[Request]({
      name: 'Get a single public crocodile',
      id: '9625f17a-b739-4f91-af99-fba1d898953b',
      method: 'GET',
      address: '{{BASE_URL}}/public/crocodiles/1/',
    });
  });

  // NOTE: The rest of the requests can be accessed
  // from the repository in step 1
}
```

> 💡 **译注**：生成脚本里那些 `postman[Symbol.for('request')]` 和 `libs/shim/*` 不是故弄玄虚——k6 的 JS 运行时（Goja）没有 Postman Sandbox 里的 `pm.*` 对象，转换器只能自己实现一套兼容层，把这些调用翻译成 k6 的 HTTP API。这也解释了两条限制：第一，`pm.sendRequest` 这类依赖异步回调的 API 支持不全（下文作者就是手工删掉的）；第二，脚本旁边必须带着 `libs/` 目录一起跑，否则 import 直接失败。

生成的脚本与常规 k6 脚本略有不同，因为它包含了各种抽象层来支持不同的 Postman 功能，但你可以把它们与 k6 里常规的 [http 请求](https://grafana.com/docs/k6/latest/using-k6/http-requests/?pg=load-testing-your-api-with-postman&plcmt=in-text)混用。另外，脚本旁边有一个 libs 目录，里面包含 Postman 脚本正常工作所需的 shim 和库。

**5. 安装 k6**

k6 支持多种平台，包括 Windows、Linux、macOS 和 docker。安装时按你系统的[说明](https://grafana.com/docs/k6/latest/get-started/installation/?pg=load-testing-your-api-with-postman&plcmt=in-text)操作即可。

注意：关于 Windows 上的安装，你也可以用 [choco 的 k6 包](https://chocolatey.org/packages/k6)。

**6. 用生成的脚本运行 k6**

现在你已经把 collection 转成了 k6 脚本，可以这样调用 k6：

```bash
k6 run k6-script.js
```

运行脚本的结果如下面的控制台输出所示：

```
          /\      |‾‾|  /‾‾/  /‾/
     /\  /  \     |  |_/  /  / /
    /  \/    \    |      |  /  ‾‾\
   /          \   |  |‾\  \ | (_) |
  / __________ \  |__|  \__\ \___/ .io

  execution: local
     output: -
     script: k6-script.js

    duration: 1m0s, iterations: -
         vus: 100,  max: 100

    done [==========================================================] 1m0s / 1m0s

    █ Public APIs

    █ Registration and authentication

    █ Private APIs

    data_received..............: 8.8 MB 146 kB/s
    data_sent..................: 4.8 MB 80 kB/s
    group_duration.............: avg=753.07ms min=239.15ms med=495ms    max=4.06s    p(90)=1.37s    p(95)=1.73s
    http_req_blocked...........: avg=12.31ms  min=362ns    med=1.52µs   max=3.47s    p(90)=1.83µs   p(95)=1.96µs
    http_req_connecting........: avg=1.95ms   min=0s       med=0s       max=779.59ms p(90)=0s       p(95)=0s
    http_req_duration..........: avg=211.11ms min=104.42ms med=183.12ms max=924.43ms p(90)=304.25ms p(95)=404.24ms
    http_req_receiving.........: avg=1ms      min=41.14µs  med=169.38µs max=130.94ms p(90)=328.31µs p(95)=2.22ms
    http_req_sending...........: avg=205.91µs min=38.06µs  med=163.76µs max=113.06ms p(90)=258.45µs p(95)=302.86µs
    http_req_tls_handshaking...: avg=8.69ms   min=0s       med=0s       max=2.43s    p(90)=0s       p(95)=0s
    http_req_waiting...........: avg=209.9ms  min=104.05ms med=182.22ms max=891.77ms p(90)=301.29ms p(95)=402.41ms
    http_reqs..................: 26363  439.382653/s
    iteration_duration.........: avg=2.28s    min=1.43s    med=2.01s    max=6.55s    p(90)=2.86s    p(95)=3.64s
    iterations.................: 2588   43.133267/s
    vus........................: 100    min=100 max=100
    vus_max....................: 100    min=100 max=100
```

![从 Postman 到压测：collection 与 env 经 postman-to-k6 编译成带 libs shim 的 JS，k6 用 N 个 VU 循环执行同一份请求序列打向目标 API。](/images/posts/grafana/394-load-testing-your-api-with-postman/01-convert-and-run.svg)

### 关于使用 postman-to-k6 转换器的几点说明

**1. 我们该不该把负载测试建立在 Postman 转换器和 Postman collection 之上？**

如果你只是把转换器当作上手方式，那不该。如果你期望持续转换 collection、并且之后不做大量手工修改，那应该。

我们建议你把转换器当作一个轻松的上手方式，然后把这些脚本重写成惯用的 k6 代码，我们认为那样更易维护、也更不容易随时间退化。不过，如果你确实在持续地从 Postman collection 转换，并且原样运行输出的脚本，那保持现状也说得通。

**2. 转换后的脚本里一切都开箱可用吗？**

不是。因为 k6 使用 Goja 来运行 JavaScript，它与浏览器和 Node.js 的 API 不兼容，所以有一些功能是缺失的。这可以通过[导入打包好的 JavaScript 模块](https://grafana.com/docs/k6/latest/using-k6/modules/?pg=load-testing-your-api-with-postman&plcmt=in-text)来补救。兼容库的清单见 [jslib.k6.io](https://jslib.k6.io/)。

**3. 为了让脚本跑起来，你做了哪些调整？**

首先，我删掉了包含 `pm.sendRequest` 的 pre-script，因为转换器不支持它。然后，我把 `jsonData.hasOwnProperty` 的写法换成了 k6 里等价的[提取 JSON 响应信息](https://grafana.com/docs/k6/latest/javascript-api/k6-http/response/?pg=load-testing-your-api-with-postman&plcmt=in-text)的语法：`response.json("selector")`。

## Postman API vs. k6 API

下面快速对比一下 [Postman API](https://learning.postman.com/docs/postman/scripts/postman-sandbox-api-reference/) 与 [k6 API](https://grafana.com/docs/k6/latest/javascript-api/?pg=load-testing-your-api-with-postman&plcmt=in-text)。公平起见，我把 Postman GUI 应用的功能也算进来了。由于 k6 从一开始就是脚本化的，你可以用 JavaScript 写逻辑。Postman 也支持用 JavaScript 做各种事，但它的重点是通过更丰富的 GUI 元素来暴露功能。

| FEATURE | POSTMAN API | K6 API |
| --- | --- | --- |
| Importing external libraries | 选定的库 | 选定的库，外加内置的库（非浏览器、非 Node.js API） |
| Making requests | ✅ | ✅ |
| Processing response | ✅ | ✅ |
| Parametrization | ✅ | ✅ |
| REST | ✅ | ✅ |
| GraphQL | ✅ | ✅ |
| Cookies | ✅ | ✅ |
| Proxy | ✅ | ✅ |
| SSL | ✅ | ✅ |
| OpenAPI/Swagger | ✅（可直接导入） | ✅（通过 openapi-generator 里的 k6 生成器） |
| Checks | ✅（断言） | ✅（Check API） |
| Groups | ✅（Collections） | ✅（Group API） |
| HTML parsing | ✅（需要库） | ✅（内置 HTML API） |
| File upload | ✅ | ✅ |
| Test Lifecycle | ✅（仅通过脚本） | ✅（内置） |

如你在上面所见，两个 API 都支持很多功能，只是程度各有不同。有些功能需要外部库，有些是内置的。两个 API 都可以用 JavaScript 脚本化，但由于库中用到了各种浏览器和 Node.js 的 API，并非所有东西在两边都受支持。

不过，有一些功能只在 k6 上可用，部分原因是 Postman 面向的是 API 测试或 API 功能测试，而 k6 更专注于 [API 负载测试](https://grafana.com/blog/2024/01/30/api-load-testing/?pg=load-testing-your-api-with-postman&plcmt=in-text)。

### 功能测试 vs. 负载测试

功能测试关心的是通过 API 向系统（当作黑盒）给定输入并检验结果，而负载测试做的事情基本上与功能测试相同，只是给系统的输入额外加上了**负载**。

功能测试针对每个端点提供输入，并按照一组规格验证返回结果是否正确。相应地，负载测试针对每个端点施加海量负载，并且更多是去聚合所有响应返回的元数据。

### 用于衡量性能的负载测试指标

就度量而言，元数据会包含请求完成与响应返回所耗费的时间，这些时间由各种[指标](https://grafana.com/docs/k6/latest/using-k6/metrics/?pg=load-testing-your-api-with-postman&plcmt=in-text)测量。例如，你可以测量所有请求的 HTTP 请求耗时，并得到它们的最小值、最大值、平均值、中位数以及第 90、95 百分位。

### 用 thresholds 判定测试通过/失败

你还可以选择在测试达到（或没达到）某些[阈值](https://grafana.com/docs/k6/latest/using-k6/thresholds/?pg=load-testing-your-api-with-postman&plcmt=in-text)时判定通过/失败。例如，你可以规定希望平均响应时间小于 500ms。如果平均值低于该值，测试就会失败——很像软件测试里的断言。

### 用 tags 过滤结果

既然你要处理来自不同端点的海量不同结果，如果能把结果过滤一下，日子会好过得多。k6 支持 [Tags](https://grafana.com/docs/k6/latest/using-k6/tags-and-groups/?pg=load-testing-your-api-with-postman&plcmt=in-text#tags) 来满足这一需求。

### 对 WebSocket 服务器做负载测试

在协议实现方面，[WebSocket](https://grafana.com/docs/k6/latest/using-k6/protocols/websockets/?pg=load-testing-your-api-with-postman&plcmt=in-text) 是与 Postman 相比只有 k6 才有的功能之一，你可以用它对你的 WebSocket 服务器做负载测试。

## 结论

在本文中，我试图对 Postman、postman-to-k6 转换器和 k6 负载测试工具做一个快速介绍。把这些工具组合起来，可以帮你把 Postman 里的 API 请求变成 k6 脚本，从而对你的 API 做负载测试。Postman 的许多功能都被 postman-to-k6 工具支持。

我们的最终目标是简化你上手 k6 负载测试工具的过程。为此我们做了一批[集成](https://grafana.com/docs/k6/latest/misc/integrations/?pg=load-testing-your-api-with-postman&plcmt=in-text)，帮你在自己的基础设施里开始负载测试。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 Grafana k6 与性能测试最简便的方式。我们提供慷慨的永久免费额度，以及适配各种用例的付费方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**!*

---

## 总结

- **转换器解决的是冷启动问题，不是长期维护**：先转换跑通，再按 k6 惯用写法重写；只有「持续转换、原样运行」的流水线才值得长期保留生成脚本。
- **生成的脚本必须带着 `libs/` 一起跑**：那些 shim 才是 Postman 语义（变量替换、`pm.*`）能工作的原因，单独拷一个 `.js` 会 import 失败。
- **不是所有 Postman Sandbox API 都有等价物**：`pm.sendRequest` 直接不被支持，`hasOwnProperty` 这类写法要换成 `response.json("selector")`。
- **一个 VU 是一个完整用户流程**：文中 100 VU 跑 1 分钟得到 26363 个请求、2588 次迭代，`iterations` 与 `http_reqs` 的比值就是每个迭代包含的请求数。
- **功能测试和负载测试的产出不同**：前者判对错（断言/Checks），后者看聚合分布（p90/p95 与 thresholds）；用功能测试的思维读负载测试报告是最常见的误判。
- **WebSocket、HTML 解析这类能力是 k6 侧的加分项**，Postman 侧要么没有、要么得外挂库。
