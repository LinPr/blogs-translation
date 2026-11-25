# Grafana k6 新特性：TypeScript 支持、浏览器异步 API 等

> 原文标题：New Grafana k6 features: TypeScript support, async APIs for browser, and more
> 原文链接：https://grafana.com/blog/new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more/
> 发布日期：2024-08-20

---


## 核心要点

- 新增非对称加密算法 ECDH 与 ECDSA，支持 pkcs8 与 spki 格式
- 大约每两个月，Grafana k6 团队就会发布一版这款开源负载测试工具的新版本，带来新特性并进一步提升用户体验
- 除了 TypeScript，k6 v0.52 还引入了对 ECMAScript 6（ES6）及更新版本中此前缺失特性的支持，例如可选链（?.）、对象展开与私有类字段
- 从本月发布的 k6 v0.53 起，这些 ES+ 特性已可在默认兼容模式中使用
- 当我们在 2021 年最初发布浏览器测试时，k6 尚不支持异步操作，也不支持 JavaScript 的 async 与 await 关键字

## 导读

大约每两个月，Grafana k6 团队就会发布一版这款开源负载测试工具的新版本，带来新特性并进一步提升用户体验。（全文分 9 个小节展开。）

---

如果你错过了这些更新，下面是我们对近期 k6 版本及其为用户群带来的部分激动人心的更新回顾。本篇重点介绍的许多特性都涉及社区一直呼声很高、且被 JavaScript 开发者广泛使用的新 Web API。

想了解 Grafana k6 新特性的*全部*细节，你也可以查看完整的 [k6 发行说明](https://grafana.com/docs/k6/latest/release-notes/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text)。

## TypeScript 支持

这对 k6 社区是件大事：从 6 月的 [Grafana k6 v0.52 发布](https://grafana.com/docs/k6/latest/release-notes/v0.52.0/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text)起，你不再需要 [Rollup](https://github.com/grafana/k6-rollup-example) 或 [Webpack](https://github.com/grafana/k6-template-typescript) 这类 JavaScript 打包器来运行 TypeScript 编写的 k6 测试。现在你可以通过传入 `compatibility-mode` 选项，直接从 k6 CLI 运行它们——就像运行任何其他 k6 测试一样。

```bash
k6 run script.ts --compatibility-mode=experimental_enhanced
```

无论你更喜欢用 TypeScript 开发，还是想在 k6 测试中复用已有的 TypeScript 库，这个新模式都让使用 TypeScript 变得很简单。

## 原生支持所有 ES6+ 特性

除了 TypeScript，k6 v0.52 还引入了对 ECMAScript 6（ES6）及更新版本中此前缺失特性的支持，例如[可选链（?.）](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Operators/Optional_chaining)、[对象展开](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Operators/Spread_syntax)与[私有类字段](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Classes/Private_properties)。

从本月发布的 k6 v0.53 起，这些 ES+ 特性已可在默认兼容模式中使用。这意味着你无需任何额外设置就能开始使用它们，也使 k6 原生符合 ES6+ 规范。

## 浏览器 API 全面异步化

当我们在 2021 年最初[发布浏览器测试](https://github.com/grafana/xk6-browser/releases/tag/v0.1.0)时，k6 尚不支持异步操作，也不支持 JavaScript 的 `async` 与 `await` 关键字。为了与更广的 JavaScript 生态对齐，并确保与 Playwright 的兼容性，我们在 k6 v0.52 中把浏览器 API 全部改为异步。这一变化体现了我们持续努力让浏览器模块更友好、更易用。

不过这次更新的代价是对既有浏览器脚本引入了破坏性变更。为帮助你应对，我们提供了一份把浏览器测试迁移到 k6 v0.52 的指南，其中详细列出了受影响的 API 清单与迁移说明。

例如：

```javascript
import { browser } from 'k6/experimental/browser';

export default async function () {
    const page = browser.newPage();    
    ...
}
```

应更新为：

```javascript
import { browser } from 'k6/browser';

export default async function () {
    const page = await browser.newPage();
    ...
}
```

而且作为这次重大变更的一部分，浏览器模块已正式[毕业（graduate）](https://grafana.com/docs/k6/latest/extensions/explanations/extension-graduation/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text) 🎉🎓。这意味着它现在是稳定的，被视为 k6 核心模块，可通过 `k6/browser` 而非 `k6/experimental/browser` 引入。

## gRPC 流式调用成为 k6 核心模块

说到毕业，支持双向 gRPC 流的 [grpc.Stream](https://grafana.com/docs/k6/latest/javascript-api/k6-net-grpc/stream/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text) 已从 5 月的 [k6 v0.51 发布](https://grafana.com/docs/k6/latest/release-notes/v0.51.0/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text)起完全并入稳定的 `k6/net/grpc` 模块。这意味着不再预期出现破坏性变更，你现在使用 gRPC API 并升级到未来 k6 版本都不会中断。

此外，gRPC 模块现在还通过 [client.asyncInvoke](https://grafana.com/docs/k6/latest/javascript-api/k6-net-grpc/client/client-async-invoke/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text) 支持非阻塞异步操作，它返回一个 [Promise](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Promise)。下面是一个基础示例：

```javascript
export default () => {
  client.connect('localhost:10000', { plaintext: true });
  client.asyncInvoke('main.RouteGuide/GetFeature', data).then((res) => {
    console.log(res.message.name);
    client.close();
  });
};
```

## 新的 Stream 模块：高效消费大数据

如果你曾需要运行读取大文件的负载测试，可能遇到过内存溢出（OOM）错误。[SharedArray](https://grafana.com/docs/k6/latest/javascript-api/k6-data/sharedarray/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text) 对象帮我们改善了内存消耗，但它仍然会把文件全部内容载入内存。

对于需要加载大文件的场景（又不想遇上那些 OOM 问题），从 k6 v0.51 发布起，你可以用 [Stream](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/streams/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text) 与 [fs](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/streams/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text) 模块以小分片方式读取大文件。新的 Stream API 可以部分加载大型数据集，逐块处理，从而显著降低内存占用。

想了解更多，请查看[用 Stream API 逐行读取 CSV 文件的示例](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/streams/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text#example)。

## 定时器方法现在全局可用

`setInterval`、`clearInterval`、`setTimeout` 与 `clearTimeout` 是 JavaScript 中管理异步操作的常用函数。在 k6 中，它们[与 k6 事件循环配合工作](https://grafana.com/docs/k6/latest/javascript-api/k6-timers/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text)，可用于按设定时间或间隔延迟测试代码的执行。

在 Grafana k6 v0.51 发布中，这些定时器方法变为[全局可用](https://developer.mozilla.org/en-US/docs/Glossary/Global_object)，就像它们在其他库中被使用、在其他浏览器与 JavaScript 运行时中被实现那样。这意味着不再需要像以前那样从 `k6/timers` 或 `k6/experimental/timers` 模块导入它们。

```javascript
export default function () {
  setTimeout(...)  
  setInterval(...)
  clearTimeout(...)    
  clearInterval(...)
}
```

## 新的 Web Crypto 方法

在近期的几个 k6 版本中，我们持续增加对更多 [Web Crypto 算法与格式](https://developer.mozilla.org/en-US/docs/Web/API/Web_Crypto_API)的支持，让你更容易编写脚本并测试使用加密操作的安全应用。近期更新包括：

- 新增非对称加密算法 [ECDH](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/webcrypto/ecdhkeyderiveparams/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text) 与 [ECDSA](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/webcrypto/ecdsaparams/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text)，支持 `pkcs8` 与 `spki` 格式。
- 支持导入与导出 [JSON Web Key（JWK）格式](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/webcrypto/jsonwebkey/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text)。

```javascript
const generatedKey = await crypto.subtle.generateKey({name: "AES-CBC", length: "256"}, true, [ "encrypt", "decrypt"]);

const exportedKey = await crypto.subtle.exportKey("jwk", generatedKey);
```

[webcrypto 模块](https://grafana.com/docs/k6/latest/javascript-api/k6-experimental/webcrypto/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text)仍在开发中。请参阅 [xk6-webcrypto 项目了解已支持的 API 列表](https://github.com/grafana/xk6-webcrypto)，并在其中请求 k6 支持新的算法与密钥格式。

## 把 k6 结果存入 OpenTelemetry 后端

从早期开始，k6 就提供了多种选项来[实时发送与存储测试结果](https://grafana.com/docs/k6/next/results-output/real-time/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text)，同时也让你能灵活地自建 k6 输出。

[OpenTelemetry（OTEL）](https://opentelemetry.io/)已成为行业标准，也是增长最快的 CNCF 项目之一。在 k6 v0.53 开源版本中，我们把 OTEL 加为 k6 原生输出之一，让你可以把 k6 结果直接发送到 OpenTelemetry 后端。

```bash
k6 run -o experimental-opentelemetry script.js
```

运行这个命令时，k6 会把测试结果发送到默认的 OpenTelemetry exporter 端点（`localhost:4318`）。它会把 k6 测试指标转换为等价的 OTEL 指标，并把 k6 tags 映射为 OTEL 属性。

完整配置选项列表请参阅 [OpenTelemetry k6 输出文档](https://grafana.com/docs/k6/next/results-output/real-time/opentelemetry/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text)。

## 感谢 Grafana k6 社区！

每个 k6 版本都是社区的共同努力，我们要向用户与贡献者致以最诚挚的感谢。我们期待庆祝更多贡献者的成果！

一如既往，我们很乐意听取你的反馈，一起塑造 Grafana k6 的未来。在 [GitHub 上找到 k6](https://github.com/grafana/k6)，告诉我们你的想法。测试愉快！

*今天就* *[下载最新版本的 Grafana k6](https://grafana.com/docs/k6/latest/?pg=new-grafana-k6-features-typescript-support-async-apis-for-browser-and-more&plcmt=in-text)* *，或在 Grafana Cloud 上开始性能测试——它提供慷慨的永久免费额度，含 500 Virtual User Hours（VUh），并有适配各种用例的套餐。* *[立即免费注册！](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)*

下图示意 k6 近几个版本的模块「毕业」与兼容模式演进：

```
  兼容模式演进（compatibility-mode）
  ┌────────────────────────────────────────────────────────────┐
  │ extended（默认，旧）                                       │
  │   不支持 TS、缺部分 ES6+ 特性                              │
  └───────────────────────────┬────────────────────────────────┘
                              │ v0.52 起可选
                              ▼
  ┌────────────────────────────────────────────────────────────┐
  │ experimental_enhanced                                      │
  │   ✓ TypeScript 直接运行（无需 Rollup / Webpack）           │
  │   ✓ 可选链 / 对象展开 / 私有类字段                         │
  └───────────────────────────┬────────────────────────────────┘
                              │ v0.53 起
                              ▼
  ┌────────────────────────────────────────────────────────────┐
  │ 默认模式已原生支持 ES6+                                    │
  │   无需任何额外设置                                          │
  └────────────────────────────────────────────────────────────┘

  模块「毕业」路径（experimental → core）
  ┌──────────────────────────────┐      ┌──────────────────────┐
  │ k6/experimental/browser      │ ───▶ │ k6/browser           │
  │   newPage() 同步              │ v0.52│   await newPage()    │
  │                              │      │   稳定，破坏性变更结束│
  └──────────────────────────────┘      └──────────────────────┘

  ┌──────────────────────────────┐      ┌──────────────────────┐
  │ xk6-grpc / grpc.Stream       │ ───▶ │ k6/net/grpc          │
  │   （双向流）                  │ v0.51│   + asyncInvoke()    │
  └──────────────────────────────┘      └──────────────────────┘

  ┌──────────────────────────────┐      ┌──────────────────────┐
  │ k6/experimental/timers       │ ───▶ │ 全局 setTimeout 等   │
  │   需显式 import               │ v0.51│   无需 import        │
  └──────────────────────────────┘      └──────────────────────┘

  大文件读取：内存占用对比
  ┌───────────────────────────┐   ┌───────────────────────────┐
  │ SharedArray（旧）         │   │ Stream + fs（v0.51）      │
  │ ████████████████████ 全量 │   │ ██ ██ ██ ██ 逐块读取      │
  │ → 大文件易 OOM            │   │ → 内存显著下降            │
  └───────────────────────────┘   └───────────────────────────┘

  新增原生输出：
  k6 run -o experimental-opentelemetry script.ts
        │
        ▼
  k6 指标  ──映射──▶  OTEL 指标
  k6 tags  ──映射──▶  OTEL 属性
        │
        ▼
  OTLP → localhost:4318 → OTel Collector / 后端
```

> 💡 **译注**：注意 `experimental_enhanced` 这个模式名里的 "experimental" 二字并不代表 TypeScript 支持本身不稳定，而是指 **k6 的 JS 运行时（基于 Sobek/goja）启用了增强兼容层**——这个兼容层在 v0.52 时还是实验性的。另外，「毕业（graduation）」是 k6 扩展生态里一个很具体的流程术语：模块从 `k6/experimental/*` 迁移到核心路径（如 `k6/browser`）意味着**破坏性变更承诺终止**，因此升级前值得先查每个模块的毕业状态。最后 `-o experimental-opentelemetry` 里的前缀说明 OTEL 输出目前仍标记为实验性，生产使用时要留意后续版本可能调整配置字段。

---

## 总结

**关键结论**

- 新增非对称加密算法 ECDH 与 ECDSA，支持 pkcs8 与 spki 格式
- 大约每两个月，Grafana k6 团队就会发布一版这款开源负载测试工具的新版本，带来新特性并进一步提升用户体验
- 除了 TypeScript，k6 v0.52 还引入了对 ECMAScript 6（ES6）及更新版本中此前缺失特性的支持，例如可选链（?.）、对象展开与私有类字段

**行文脉络**

- TypeScript 支持
- 原生支持所有 ES6+ 特性
- 浏览器 API 全面异步化
- gRPC 流式调用成为 k6 核心模块
- 新的 Stream 模块：高效消费大数据
- 定时器方法现在全局可用
- 新的 Web Crypto 方法
- 把 k6 结果存入 OpenTelemetry 后端

*（本段由正文结构与核心要点自动整理。）*
