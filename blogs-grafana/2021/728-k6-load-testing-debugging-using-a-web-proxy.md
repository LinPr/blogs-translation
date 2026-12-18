# 用 Web 代理调试 k6 负载测试脚本

> 原文标题：k6 load testing debugging using a web proxy
> 原文链接：https://grafana.com/blog/k6-load-testing-debugging-using-a-web-proxy/
> 发布日期：2021-08-20

---

## 核心要点

- 负载测试最难的阶段是脚本能跑通之前：要么收到 4xx-5xx，要么收到 200 但「该创建的对象」根本没出现在数据库或站点上。
- 解法是把 Web Debugging Proxy（WDP）插到 k6 与服务端之间，用 MITM 方式解密并可视化 HTTP/HTTPS 流量。
- k6 基于 Go 的内置 HTTP client，**不读操作系统的代理设置**，只认 `HTTP_PROXY`、`HTTPS_PROXY`、`NO_PROXY` 三个环境变量。
- Fiddler 和 Charlesproxy 默认监听 8888，mitmproxy 默认监听 8080；只有脚本支持上游代理的 k6 才能被这样抓包。
- 压测时务必把 `HTTP_PROXY` / `HTTPS_PROXY` 置空，WDP 不做高吞吐设计，会产生额外延迟并耗尽宿主资源。
- 「返回 200 但业务失败」是必须靠 checks 兜住的坑，典型例子是电商的「商品缺货」——服务端合理地返回 200，但后续下单必然报错。

## 导读

这篇讲的是 k6 脚本调试里最费时的一段：脚本不报错、也不返回错误码，但业务结果就是不对。作者给出的手段是把 k6 的流量导向一个 Web Debugging Proxy，像看浏览器 DevTools 的 Network 面板一样逐条查看请求与响应。文章说清了三件事：WDP 为什么能看见 HTTPS（MITM + 自签 CA）、k6 为什么必须靠环境变量而不是系统代理设置、以及抓到的流量里该盯什么（状态码、headers、POST body、响应体里的错误信息）。读完你能在几分钟内配好代理抓包，也能判断出「200 但失败」这类问题该用 checks 还是代理来定位。

---

负载测试里比较有挑战性的部分，往往发生在很早的阶段：让脚本跑起来。运行脚本时，你可能会看到意外的错误状态码（通常是 4xx-5xx 区间）。另一些时候，脚本收到了预期的响应（一般是 HTTP 200），但脚本本该创建的「东西」在任何地方都找不到——数据库里没有，站点上也没有记录。你开始纳闷：这到底是怎么回事？

HTTP 交互可以相当复杂，在处理网站 HTTP 流量（而不是 API）时尤其如此，特别是当存在一连串带动态标识符的请求时（换句话说，就是 [Correlation](https://grafana.com/docs/k6/latest/examples/correlation-and-dynamic-data/?pg=blog&plcmt=body-txt)）。

调试 HTTP 需要看很多地方才能判断哪里出了错。如果只靠 `console.log` 语句或 `--http-debug=full`，做这件事会很有挑战，所以本文介绍另一种展示 HTTP 流量的方式：使用 Web 调试代理。

## 什么是 Web 调试代理？

下文我简称它为 WDP。;-)

本质上，WDP 把自己插到客户端（比如你的浏览器、k6，或你机器上任何支持代理的应用）与服务端之间的对话中间。用黑客/技术的说法，这就是 man-in-the-middle（MITM）方式。只要流量确实走了代理（稍后会讲怎么做到），HTTP 数据就会呈现在你眼前供你检查，加密的 HTTPS 流量也一样。

除了提供一个专门用来查看 HTTP 请求与响应的 UI，WDP 还因为这种 MITM 方式，能给出一个独立于客户端的对话视角。这在两种场景下很好用：服务端期待某种编码值、但你不知道幕后发生了什么编码时；以及你需要把脚本回放与浏览器录制的流量做对比时（大部分 WDP 支持导入 HAR 文件）。

现在可用的 WDP 很多，下面挑几个：

| WDP | 操作系统 | 许可 |
|-----|----------|------|
| mitmproxy | 跨平台 | 开源 |
| Fiddler | Fiddler Classic：Windows；Fiddler Everywhere：跨平台 | Windows 免费，跨平台版商业授权 |
| Charlesproxy | 跨平台 | 商业 |
| Proxyman | macOS | 商业 |

严格来说 [Wireshark](https://www.wireshark.org/) 不算 WDP，但作为另一款有时很有用的调试工具值得提一句——只不过解密 HTTPS 流量的过程要麻烦一些。由于 Wireshark 抓的是所有网络流量而不只是 HTTP/S，如果不设过滤器，很难找到你要的包。

表里列出的所有 WDP 工作方式都一样，多数还提供不同的代理方式（比如反向代理）。为了处理加密的 HTTPS，它们都要求安装一个证书，让代理能充当证书颁发机构（mitmproxy 的文档对这套机制有[很好的解释](https://docs.mitmproxy.org/stable/concepts-howmitmproxyworks/)）。

作为一个长期的 Windows 用户（别惊讶！），我的最爱一直是 [Fiddler Classic](https://www.telerik.com/download/fiddler)，本文后面你会看到几张它的截图。代理的安装与配置超出本文范围，我们只关注代理跑起来之后，怎么配置 k6 让它的 HTTP/S 流量走代理。

![WDP 的插位：k6 通过环境变量把请求发给本地代理，代理用自签 CA 解密 HTTPS 后转发给服务端，于是同一段对话在代理里可读。](/images/posts/grafana/728-k6-load-testing-debugging-using-a-web-proxy/01-mitm-path.svg)

## 让 k6 的流量走代理

要让 k6 的流量走 Web 代理，需要告诉它代理正在监听哪个 TCP 端口。

幕后运行 k6 的是 Go，通信用的是 Go 内置的 HTTP client。有些应用会读取操作系统的代理设置，Go 程序则不同：它依赖[特定的环境变量](https://pkg.go.dev/net/http#ProxyFromEnvironment)来判断是否使用代理、以及代理在哪里监听。这些神奇的环境变量是：

- `HTTP_PROXY:` 代理地址，可以是完整 URL 或 `host:port`，用于 HTTP 请求，除非被 `NO_PROXY` 覆盖。
- `HTTPS_PROXY`：代理地址，可以是完整 URL 或 host:port，用于 HTTPS 请求，除非被 `NO_PROXY` 覆盖。
- `NO_PROXY`：应绕过代理的主机。这是一个由 IP 地址和/或主机名组成的逗号分隔字符串。详见 [httpproxy 文档](https://pkg.go.dev/golang.org/x/net/http/httpproxy#Config)。例如：`"1.2.3.4, 2.3.4.5:80, myhost.com"`。

> ### 同时抓取 HTTP 与 HTTPS
>
> 务必同时设置 `HTTP_PROXY` 和 `HTTPS_PROXY`，确保不安全的与安全的 HTTP 流量都被抓到。

环境变量通常在终端里设置，只对从同一个终端启动的程序生效。所以做法很简单：把相关变量（或者要同时测 HTTP 和 HTTPS，就两个都设）设成正确的 host:port，然后执行 `k6 run` 命令。

由于 Web 代理跑在本机，变量的 host 部分就是 `localhost`。端口取决于你用哪个 WDP。例如 [Fiddler](https://www.telerik.com/fiddler) 和 [Charlesproxy](https://www.charlesproxy.com/) 用 8888 端口，而 [mitmproxy](https://mitmproxy.org/) 用 `8080`。

要启用代理，设置 `HTTP_PROXY` 和/或 `HTTPS_PROXY`，然后运行 k6 命令：

```
$ HTTP_PROXY=http://localhost:8888 k6 run script.js
$ HTTPS_PROXY=http://localhost:8888 k6 run script.js

C:\>set "HTTP_PROXY=localhost:8888" && k6 run script.js
C:\>set "HTTPS_PROXY=localhost:8888" && k6 run script.js

PS C:\> $env:HTTP_PROXY="localhost:8888"; k6 run script.js
PS C:\> $env:HTTPS_PROXY="localhost:8888"; k6 run script.js
```

> ### 警告：正式压测前记得切出代理！
>
> 这些 Web 代理不是为高吞吐设计的。你会看到响应时间变长，而且宿主操作系统在尝试记录 WDP UI 里发生的一切时可能把资源耗尽。
>
> 在「走代理」与「不走代理」之间切换，只需把相关环境变量设为空，即 `HTTP_PROXY=""` 和/或 `HTTPS_PROXY=""`。

## 该看到什么

脚本一开始发 HTTP 请求，你就应该在 WDP 里看到它们被列出来。如果什么都没看到、但脚本看起来运行正常，说明流量绕过了代理。这可能是根证书没装好（在受限的系统上会发生），也可能是环境变量配错了。

看到的内容会让你想起浏览器 Developer Tools → Network 标签页的输出。下面是运行 [example-woocommerce](https://github.com/grafana/k6-example-woocommerce) 系列脚本时的输出：

每条记录都能让你看到 HTTP 请求参数以及对应响应的参数。其中最有意思的是 headers、POST 数据和响应体，而且通常会有按 Content-Type 格式化数据的办法。能把 JSON 以「美化后」的形式展示，真的非常有助于理解，尤其是在你不了解目标系统[内部运作](https://en.wikipedia.org/wiki/Black_box)的时候！

甚至 WebSocket 帧也能看到——选中那个返回 HTTP 101 Switching Protocols 的请求即可。

## 该盯什么

k6 的默认输出会告诉你是否收到了 4xx-5xx 区间的 HTTP 响应，因为大多数情况下这本身就意味着有问题。除非另行指定，k6 会把该区间的返回状态码标记为失败。WDP 一般也这么做，便于你快速缩小问题请求范围。比如，如果我在 POST 结账时没能正确关联几个关键 token，就会收到几个 `HTTP 403 Forbidden`，其中被选中的那个返回 `-1`，而我本来期待看到成功消息：

当然，你看到的内容完全取决于被测应用。

由于 Web 开发者完全控制返回给客户端的状态码，你可能会发现错误信息藏在一个看起来「OK」的响应里，也就是那些通常返回 `HTTP 200 OK` 的响应。一个经典例子是电商站点的「商品缺货」提示：这是一个合理场景，所以返回错误状态码未必合适。但如果你脚本找不到有库存的商品去结账，后面给空购物车结账时就会收到真实错误！在脚本里加 [checks](https://grafana.com/docs/k6/latest/using-k6/checks/?pg=blog&plcmt=body-txt) 来验证你拿到的是预期的页面，通常靠检查响应体里的文字，是个好主意；不过在调试阶段，WDP 也能帮你抓到这些问题。

> 💡 **译注**：`console.log` 与 WDP 的分工值得说清：前者看到的是**脚本认为自己收到的东西**，后者看到的是**线路上实际传输的字节**。当两者不一致，比如脚本里 `res.body` 解析失败但 WDP 里响应体明显是合法 JSON、或者脚本拿到的 token 与 WDP 里看到的上一个响应不同，问题通常出在重定向、gzip/编码、或者请求根本没走你以为的那条链路。所以先用 WDP 确认「线上真实发生了什么」，再回头改脚本，比在脚本里加十行日志更快。

## 结语

调试性能测试时，Web Debugging Proxy 可能是无价之宝。虽然很多调试可以用散布在脚本里的 `console.log` 完成，但有时候，在一个专门用来展示这类内容的 UI 里看 HTTP 请求与响应，就是更简单、更快速。看到「线路上」实际传输了什么，往往能揭示那些不逐条翻大量响应就察觉不到的问题。把脚本回放与等价的浏览器录制（或者 Postman 这类工具——没错，它也能被代理）做对比，能带来有价值的洞察，帮你要快得多地拼出一个能跑的脚本。

---

## 总结

- **k6 不走系统代理**：这是最容易卡住的一步。macOS/Windows 里配好的全局代理对 k6 无效，必须在启动它的终端里设 `HTTP_PROXY` / `HTTPS_PROXY`；Windows 上 PowerShell 用 `$env:` 语法，CMD 用 `set`。
- **抓不到流量先查两件事**：根证书是否安装并被信任（服务端证书无法验证时代理会直接失败），以及变量拼写与端口是否和 WDP 实际的监听端口一致。
- **适用边界**：WDP 只适合调试单条或少量的 VU 脚本执行，绝不要带着代理跑正式压测——代理是单点、有日志开销，测出来的响应时间不再代表被测系统。
- **容易踩的坑**：「200 但业务失败」不会被状态码检查抓到，必须靠 `check()` 断言响应体内容；反过来，如果只依赖 checks 而不用 WDP，你会花很多时间猜服务端到底返回了什么。
- 一句话概括：k6 的调试分两层——脚本逻辑用 `console.log` 与 checks 验证，链路真相用 WDP 验证。
