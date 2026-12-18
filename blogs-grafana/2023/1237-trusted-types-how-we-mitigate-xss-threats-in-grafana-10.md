# Trusted Types：我们如何在 Grafana 10 中缓解 XSS 威胁

> 原文标题：Trusted Types: How we mitigate XSS threats in Grafana 10
> 原文链接：https://grafana.com/blog/trusted-types-how-we-mitigate-xss-threats-in-grafana-10/
> 发布日期：2023-07-12

---


## 核心要点

- 为解决这个问题，我们为自托管的 Grafana 10 实例实现了 Trusted Types，作为一个实验性特性
- 它是一个基于浏览器的特性，我们在 Grafana 10 中加入了支持
- 净化的实现有三种选择：1. 不做
- 1. 验证进入注入汇的原始字符串已被显式处理过
- 2. 未被开发者净化的输入可以被隐式净化

## 导读

Grafana 是一个丰富的数据可视化平台，让你完全掌控数据该怎样被可视化。然而这种灵活与自由从安全角度看也带来了挑战——这些挑战必须被解决，才能保护 Grafana 中的数据。（全文分 7 个小节展开。）

---

多年来，跨站脚本（XSS）一直位居最常见的 Web 应用安全漏洞之列。其中一个主要原因很简单——XSS 是个难解的问题，尤其当应用需要接受用户提供的数据、有时甚至是 HTML 时就更是如此。Grafana 在 [XSS 漏洞方面有一些历史](https://github.com/grafana/bugbounty/security/advisories/GHSA-qrrg-gw7w-vp76)，这在预料之中，因为它[支持太多第三方插件](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)，其中一些插件允许在面板里使用任意 HTML。

过去，我们通过严格的内容安全策略（CSP）以及严格的 HTML 净化（sanitize）来缓解 Grafana 中的 XSS 漏洞，但仍有一类 XSS 能绕过这些防护：DOM XSS。

为解决这个问题，我们为自托管的 [Grafana 10](https://grafana.com/grafana/download/10.0.0?pg=blog&plcmt=body-txt) 实例实现了 [Trusted Types](https://github.com/w3c/trusted-types/blob/main/explainer.md)，作为一个实验性特性。本文会讲清 Trusted Types 是什么、我们为什么决定采用它，以及我们如何在 Grafana 中实现它。我们还会走过一些遇到的挑战，并给出一些建议——万一你也想在自己的安全框架里做类似的事。

## 什么是 DOM XSS？

DOM XSS 漏洞是一种发生在网站 JavaScript 代码里、因而位于 DOM 中而非服务端的漏洞类型。

DOM XSS 发生在 JavaScript 上下文中：脚本从一个可控的「源（source）」取来字符串，喂给一个允许动态代码执行的「汇（sink）」，比如 `eval()`、`innerHTML`、`location.href` 和 `document.write()`。

> 💡 **译注**：理解「源 → 汇（source → sink）」这个模型是理解 XSS 与本文的关键，值得展开：
>
> - **源**是任何可能被外部输入影响的值：URL 查询参数、`location.hash`、`postMessage` 收到的数据、后端返回的字段、甚至某个插件配置里用户填的字符串。
> - **汇**是任何**把字符串当作代码或标记来执行**的端点：`eval()` 会把字符串当 JS 跑；`innerHTML` 会把字符串当 HTML 解析（于是其中的 `<script>`、`<img onerror=...>` 会生效）；`document.write()` 同理；`location.href` 收到 `javascript:` 开头的字符串时也会执行代码。
> - **漏洞 = 源到汇之间存在一条未被净化的路径**。
>
> 传统的防御是「在每一个汇之前手工调用 sanitize」——问题在于这依赖开发者记得做，而且路径数量随代码增长爆炸。Trusted Types 的思路完全不同：它不是在每条路径上检查，而是**在汇这一侧设置类型闸门**——浏览器层面要求传给危险汇的参数必须是 `TrustedHTML` / `TrustedScript` / `TrustedScriptURL` 这三种特殊对象，而这类对象**只能由你注册的 policy 产生**。于是「忘了净化」不再是静默的安全漏洞，而是立即报错的运行时异常。这就是文中说「forces developers to actively sanitize their code」的含义。

## 什么是 Trusted Types 指令？

Trusted Types 指令是一个实验性的 JavaScript API，最初[由 Google 开发](https://docs.google.com/document/d/1m91JZWKAGOR3jQoicMVE9Ydcq79gM2BetcRIBemrex8/view#heading=h.fhhjo1dx2d4b)，旨在对抗 Web 应用中发生的 DOM XSS 漏洞。它是一个基于浏览器的特性，我们在 Grafana 10 中加入了支持。你可以通过在 CSP 里加入指令 `require-trusted-types-for ‘script’` 来启用 Trusted Types。这会指示浏览器：某些 DOM API 需要一个「trusted type」对象，而不是原始字符串。

Trusted Types 定义了一组不安全的 DOM API，它们常常是引入 DOM XSS 漏洞的根本原因。这些不安全 DOM API 的例子包括 `eval`、`innerHTML`、`document.write`，以及 `ScriptElement.src` 等等。

Trusted Types 指令由两个概念组成——*类型（types）*与*策略（policies）*。这两个概念让两件事成为可能：

1. 验证进入注入汇的原始字符串已被显式处理过。
2. 未被开发者净化的输入可以被隐式净化。

policy 是你创建的一个对象，负责净化工作。当一个字符串经过 policy 处理，它会返回一个 Trusted Type。这种类型只能由 policy 创建。当内容安全策略中启用了 trusted types 后，一旦某个注入汇收到 Trusted Type 之外的东西，就会报错。这迫使开发者主动净化自己的代码。

```
const policy = trustedTypes.createPolicy('policy-name', {
  createHTML: (input) => sanitize(input), //Sanitize the string and return a trusted type
});

// Will return <img src=”” </img>
div.innerHTML = policy.createHTML(“<img src= onerror=alert(1) /></img>”);
```

对于那些没有被显式净化的输入，我们可以应用一个*默认（default）* policy。这个 policy 执行显式净化，而不是崩溃或抛错。不过，如果默认 policy 定得过于严厉，风险在于你的应用可能会意外坏掉。

Trusted Types 目前有[三种注入汇可能会用到的接口](https://developer.mozilla.org/en-US/docs/Web/API/Trusted_Types_API#interfaces)：**TrustedHTML**、**TrustedScript** 和 **TrustedScriptUrl**。我们不会深入每个接口如何工作的细节，但概括来说：

- TrustedHTML 接口用于创建可信的 HTML 内容。
- TrustedScript 接口用于创建可信的 JavaScript 代码。
- TrustedScriptURL 接口用于创建可信的 URL，可用来加载 JavaScript 代码。

需要强调的是，Trusted Types 本身不做任何显式净化，也不对如何净化提供任何建议。它不采用「找出所有把未净化字符串传给危险汇的地方」这种传统做法，而是把 policy 当作一个「钩子」，让你决定每次字符串传给汇时该做什么——最好就是净化。

## 我们如何在 Grafana 中实现 Trusted Types

事实证明 Trusted Types 是保护 Grafana 免受 DOM XSS 的合适手段。我们决定部分遵循 [W3C 的建议](https://github.com/w3c/trusted-types/blob/main/explainer.md#adopting-trusted-types)来达到 Trusted Types 合规。我们没有重构自己的代码，而是创建了专门的 policy 来执行恰当的净化，从而不抛出 Trusted Types 违规。我们还为第三方代码（库与插件）创建了一个默认 policy。

对第三方代码来说，有一个明确定义的默认 policy，让我们能净化传给危险汇的字符串，而无需插件维护者修改自己的代码。然而，即便这是最好的做法，净化仍可能干扰插件的功能。更何况测试数百个 Grafana 插件会非常耗时，所以我们需要在 HTML 净化上取得完美平衡：净化太严格，插件就不工作；净化太宽松，我们又拿不到 Trusted Types 的全部潜力。

方便的是，Grafana 中使用的默认 HTML 净化器 [DOMPurify](https://github.com/cure53/DOMPurify) 通过 `RETURN_TRUSTED_TYPE` 配置项支持 Trusted Types。DOMPurify 还处理了特性检测，所以如果浏览器不支持 Trusted Types，它就会返回字符串，也就是正常行为。

总的来说，我们注意到 Trusted Types 的违规信息不够详细，这让我们决定自己处理日志。我们的做法是定义一个默认 policy：当 CSP 以仅上报（report-only）模式使用时，做更详细的日志记录；当 CSP 以阻断（blocking）模式使用时，执行真正的净化。下面一张图和一些伪代码，希望能更好地说明这个实现：

净化的实现有三种选择：1. 不做。2. 做净化，但没有任何机制验证它确实被净化过。3. 做净化，并用 Trusted Types 来验证。

第三种情况对于一个没有显式 Trusted Type 净化的字符串，工作流程如下：

1. 取一个脏字符串，或者一个未经 Trusted Types 净化的字符串。
2. 如果使用的是 Content-Security-Policy-Report-Only：

- 不做净化，原样插入字符串。
- 在控制台记录 Trusted Types 违规，连同源、汇和字符串。

1. 如果使用的是 Content-Security-Policy：

- 应用默认 policy 的净化。
- 插入净化后的字符串。

至于字符串已经被 Trusted Types 显式净化过的情况，它会被直接插入注入汇。

```
                   字符串进入危险汇（innerHTML 等）
                              │
                              ▼
                  ┌───────────────────────┐
                  │ 是 Trusted Type 对象? │
                  └───────┬───────┬───────┘
                       是 │       │ 否（原始字符串）
                          ▼       ▼
                  ┌──────────┐  ┌──────────────────────┐
                  │ 直接插入 │  │ CSP 处于哪种模式?    │
                  └──────────┘  └────┬──────────┬──────┘
                                     │          │
                        report-only  │          │  blocking
                                     ▼          ▼
                    ┌────────────────────┐  ┌────────────────────┐
                    │ 不净化，原样插入   │  │ 应用 default policy│
                    │ + 控制台记录违规   │  │ 净化后插入         │
                    │   （源/汇/字符串） │  └────────────────────┘
                    └────────────────────┘
```

先上报告模式观察、再切阻断模式，是推广这类浏览器安全特性的标准姿势：report-only 阶段能在不影响真实用户的前提下，把所有会被拦掉的位置都摸出来。

## 关于净化的做法

现在你知道了我们如何实现 Trusted Types，还剩一件事：我们在默认 policy 里怎样净化字符串。

#### TrustedHTML

TrustedHTML 是一个能从字符串创建 HTML 的接口。Grafana 支持「严格 CSP」，意味着它在 `script-src` 指令中结合 [nonce](https://csrc.nist.gov/glossary/term/nonce) 使用 `strict-dynamic`，只应允许「非解析器插入」的 script 元素。

正因如此，在默认 policy 里只净化这类 script 元素、让 CSP 去阻断其他类型的脚本执行（例如通过事件处理器）才说得通，也就是说我们这样做：

```
createHTML: (string) => {
        return string.replace(/<script/gi, "&lt;script");
};
```

#### TrustedScriptURL

TrustedScriptURL 是一个能创建脚本资源 URL 的接口，例如 `<script src=URL`。通常，只允许 HTTP/S 才合理，但由于我们已经有一个[净化 URL 的库](https://github.com/braintree/sanitize-url)，我们决定改用那个。这个库会把 `data:`、`javascript:` 和 `vbscript:` 这类 schema 从 URL 中移除。

#### TrustedScript

TrustedScript 是一个接口，当传入注入汇时，它能执行由字符串表示的代码。对于默认 policy，我们目前不做任何净化。我们发现，在不知道一段任意 JavaScript 是否无害的前提下净化它，是件很有挑战的事。

## 度量 Grafana 中 Trusted Types 的有效性

实现 Trusted Types 时，我们想找到一种方式来验证我们的实现是否足够。我们使用的一种方法是禁用所有 [HTML 净化](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/?pg=blog&plcmt=body-txt#disable_sanitize_html)——这基本上让 Grafana 在设计上就易受 XSS 攻击。然后我们启用 CSP 与 Trusted Types，用一个注入了各种 [XSS payload](https://portswigger.net/web-security/cross-site-scripting/cheat-sheet) 的 Text 面板，看 XSS 是否仍然可行。

下面你会看到，事件处理器被标准 CSP 阻断了，但 script 标签仍被执行。

当 Trusted Types 生效时，script 标签会被编码，不会执行 JavaScript。

我们使用的第二种方法是度量这个实现有多有效。我们还针对历史漏洞做了测试，确保我们的实现有效。在应用 CSP 与 Trusted Types 之后，我们没能利用任何[历史 XSS 漏洞](https://grafana.com/security/security-advisories/?pg=blog&plcmt=body-txt)。

*（注：关于 Grafana OnCall 和 Grafana Incident 相关的 JavaScript 链接，你可以分别在[这里](https://github.com/grafana/oncall-private/issues/1656)和[这里](https://github.com/grafana/incident/issues/2775)找到所开的 issue。）*

## 挑战

TypeScript 对 Trusted Types 的支持存在一些局限。尽管有一个可用的包（`@types/trusted-types`），但 TypeScript 在尝试把 Trusted Type 插入注入汇时会抛错。这是因为注入汇的类型被声明为接收字符串。对此一个常见的绕法是：用 `as unknown as string` 把 Trusted Type 强转成字符串。不幸的是，这被认为是坏实践，也违背了 TypeScript 的初衷。

替代方案是，我们在[全局层面](https://github.com/grafana/grafana/blob/main/public/app/types/window.d.ts)重新给一些注入汇定类型，例如让它们接收 `string | TrustedHTML`。那里还有更多注入汇需要定类型，并且有一些[向上游贡献](https://github.com/DefinitelyTyped/DefinitelyTyped/pull/65330) `@types/trusted-types` 的探索正在进行。

另一个挑战是：我们该怎样用默认 policy 净化。既然 Grafana 支持插件，我们就想利用默认 policy 来净化插件里的输入。我们一开始用 DOMPurify 实现 `createHTML`，但由于一些插件用了 AngularJS，很难构建一个既安全又允许自定义元素与属性的 DOMPurify policy。AngularJS 在 Grafana 中已被废弃，预计在可预见的未来会被移除。等它从代码库中移除后，我们可能会考虑尝试更严格的净化，以期缓解更多漏洞。

由于 W3C 并不建议如何净化（这是有意的，因为它超出了项目范围），很难理解如何用 TrustedScript 接口通用地净化字符串，因为默认 policy 会应用到 Grafana 插件上，其中包含太多未知。找到一种沙箱化/隔离 JavaScript 的办法，会是我们处理 TrustedScript 接口中代码的理想方案。

## 最后的思考与未来

事实证明，Trusted Types 是对抗 Grafana 中 DOM XSS 的有效手段。配合严格的 CSP，我们可以大幅缩小攻击面。尽管我们的实现与 Trusted Types 都无法彻底消除 DOM XSS——因为存在[绕过手段](https://github.com/shhnjk/cursed_types)且[浏览器支持不足](https://caniuse.com/trusted-types)——但严格 CSP 加上 Trusted Types 可以成为解决方案的一部分。

展望未来，我们会进一步测试这个实现，并尽可能改进。如果你想在 Grafana 中尝试，欢迎[给我们留下反馈](https://github.com/grafana/grafana/discussions/66823)！

---

## 总结

**关键结论**

- 为解决这个问题，我们为自托管的 Grafana 10 实例实现了 Trusted Types，作为一个实验性特性
- 它是一个基于浏览器的特性，我们在 Grafana 10 中加入了支持
- 净化的实现有三种选择：1. 不做

**行文脉络**

- 什么是 DOM XSS？
- 什么是 Trusted Types 指令？
- 我们如何在 Grafana 中实现 Trusted Types
- 关于净化的做法
- 度量 Grafana 中 Trusted Types 的有效性
- 挑战
- 最后的思考与未来

*（本段由正文结构与核心要点自动整理。）*
