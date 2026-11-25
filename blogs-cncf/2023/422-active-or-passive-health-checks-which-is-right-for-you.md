# 主动健康检查还是被动健康检查：你该选哪个？

> 原文标题：Active or passive health checks: which is right for you?
> 原文链接：https://www.cncf.io/blog/2023/06/07/active-or-passive-health-checks-which-is-right-for-you/
> 发布日期：2023-06-07
> 原文作者：Robert Haynes

---

## 核心要点

- 被动健康检查（NGINX Open Source 与 NGINX Plus 都有）靠观察真实连接的失败来判定，默认一次错误或超时就把上游标记为不可用，10 秒后再重试。
- 被动健康检查只在 upstream 组有**多个成员**时才有效；只有一个上游服务器时，它永远不会被标记为不可用。
- 主动健康检查是 NGINX Plus 独有能力，主动发探测请求，可以在服务器真正处理请求失败**之前**发现问题。
- 用 `max_fails` 与 `fail_timeout` 可以调节「几次失败算不健康」和「多久后重试」，是 Open Source 侧最主要的调参手段。
- 面向客户的关键业务、需要以用户视角验证可用性时用主动检查；内部服务、可容忍延迟的场景被动检查就够。

## 导读

这是 NGINX 博客的一篇对比文，回答的是一个运维里很实际的选型问题：负载均衡器的健康检查到底该用被动的还是主动的。文章把两者的机制差异拆得很细——被动检查从真实流量里「顺带」发现故障，主动检查则用额外探测「提前」发现故障，两者的代价与覆盖面完全不同。读完之后你会知道在 NGINX Open Source 里能调到什么程度，以及为什么单上游的配置里被动检查形同虚设。

---

正如定期体检是保持健康的重要手段，定期检查应用的运行状况对可靠的表现同样至关重要。在做反向代理和负载均衡时，NGINX 使用*被动健康检查*，把流量自动从无响应的服务器上引开，从而让应用用户免受故障影响。NGINX Plus 增加了*主动健康检查*，发送专门的探测请求，甚至能在服务器真正处理请求失败之前就发现不健康的服务器。哪一种健康检查适合你的应用？本文给出做这个决定所需的信息。

## 什么是健康检查？

从最基本的意义上说，健康检查是一种判断服务器能否处理流量的方法。NGINX 用它来监控自己在做反向代理或负载均衡的那些服务器——它称之为*上游服务器*（upstream servers）。

### 被动健康检查

被动健康检查——NGINX Open Source 和 NGINX Plus 都提供——依赖于观察服务器在处理连接和流量时的行为。它有助于避免用户因服务器超时而遭遇故障：当 NGINX 发现某台服务器不健康时，会立刻把该请求转发到另一台服务器，停止再向这台不健康的服务器发送请求，并在 upstream 组中其余健康的服务器之间分配后续请求。

注意，被动健康检查只有在 upstream 组被定义为**多个成员**时才有效。当只定义了一个上游服务器时，它永远不会被标记为不可用，因此它一旦不健康，用户就会看到故障。

#### 被动健康检查的工作机制

下面详细看被动健康检查的工作方式；如果不感兴趣，可以直接跳到[主动健康检查](https://www.nginx.com/blog/active-or-passive-health-checks-which-is-right-for-you/#active-checks)。

默认情况下，如果在与某个 [TCP/UDP（stream）服务器](https://nginx.org/en/docs/stream/ngx_stream_upstream_module.html)建立连接时出现一次错误或超时，NGINX 就认为它不健康。

如果在与某个 [HTTP 服务器](https://nginx.org/en/docs/http/ngx_http_upstream_module.html#server)建立连接、向其传递请求、或读取响应头的过程中出现一次错误或超时（完全收不到响应也算作这类错误），NGINX 就认为它不健康。你可以用 `proxy_next_upstream` 指令为 [HTTP](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_next_upstream) 代理自定义这些条件；对 [FastCGI](https://nginx.org/en/docs/http/ngx_http_fastcgi_module.html#fastcgi_next_upstream)、[gRPC](https://nginx.org/en/docs/http/ngx_http_grpc_module.html#grpc_next_upstream)、[memcached](https://nginx.org/en/docs/http/ngx_http_memcached_module.html#memcached_next_upstream)、[SCGI](https://nginx.org/en/docs/http/ngx_http_scgi_module.html#scgi_next_upstream)、[TCP/UDP](https://nginx.org/en/docs/stream/ngx_stream_proxy_module.html#proxy_next_upstream) 与 [uwsgi](https://nginx.org/en/docs/http/ngx_http_uwsgi_module.html#uwsgi_next_upstream) 协议也有对应的指令。

对 HTTP 和 TCP/UDP 而言，NGINX 默认会等待十秒，然后再次尝试连接不健康的服务器并发送请求。你可以用 `server`[[HTTP](https://nginx.org/en/docs/http/ngx_http_upstream_module.html#server)][[Stream](https://nginx.org/en/docs/stream/ngx_stream_upstream_module.html#server)] 指令的 `fail_timeout` 参数来改变这段时间。

你可以用 `server` 指令的 `max_fails` 参数来提高「必须出现多少次错误或超时」NGINX 才认为服务器不健康；在这种情况下，`fail_timeout` 参数既设定这些错误或超时必须发生在哪个时间窗口内，也设定 NGINX 在标记其为不健康之后等待多久再尝试该服务器。

### 主动健康检查

主动健康检查——NGINX Plus 独有——是定期发送到应用端点的特殊请求，用来确认端点能正确响应。它们独立于被动健康检查，并且是在其之上的附加机制。例如，NGINX Plus 可能定期向应用的 Web 服务器发送一个 HTTP 请求，确认它以有效的响应码和正确的内容作答。主动健康检查可以持续监控特定应用组件与进程的健康状况。它构成了对应用可用性的直接测量——不过这取决于所指定的健康检查对整体应用健康的代表性有多强。

主动健康检查的许多方面都可以自定义，参见[主动健康检查的适用场景](https://www.nginx.com/blog/active-or-passive-health-checks-which-is-right-for-you/#Use-Cases-for-Active-Health-Checks)。

## 被动健康检查的适用场景

被动健康检查是最低要求。对每个应用开发、DevOps、DevSecOps 和平台运维团队来说，把被动健康检查作为生产基础设施监控计划的一部分，都是最佳实践。NGINX 默认对负载均衡的流量运行被动健康检查，包括 HTTP、TCP 和 UDP 配置。

被动健康检查的优势包括：

- NGINX Open Source 中即可用
- 对 `upstream{}` 配置块中列出的服务器默认启用
- 不会给上游服务器带来额外负载
- 可以按「时间窗口内的最少失败次数」来配置，详见[被动健康检查的工作机制](https://www.nginx.com/blog/active-or-passive-health-checks-which-is-right-for-you/#passive-checks-work)
- 可配置[慢启动（slow start）](https://docs.nginx.com/nginx/admin-guide/load-balancer/http-health-check/#server-slow-start)（NGINX Plus 独有）——当服务器恢复健康时，NGINX Plus 逐步提升转发给它的流量，给它时间「热身」

NGINX Open Source 的优势是成本（显然，免费）、可配置性，以及庞大的第三方模块库。因为源代码可得，开发者可以修改并扩展功能以满足自己特定的需求。

对许多应用（以及它们的开发者）来说，被动健康检查已经够用。例如，对不直接面向客户、只执行较小任务的微服务而言，主动健康检查可能过于奢侈。同样，对那些能靠缓存降低延迟问题概率、或能由内容分发网络（CDN）接管部分应用任务的应用而言，主动检查也可能没必要。总结一下，只靠被动健康检查最适合：

- 监控 HTTP 流量
- 把基础设施与应用分开监控
- 监控可容忍延迟的应用
- 监控内部应用，性能不是关键

## 主动健康检查的适用场景

对关键业务应用来说，主动健康检查往往至关重要，因为客户和关键流程会直接受到问题影响。对这类应用，最重要的是「以客户或应用消费者的方式」去测试应用，而这需要主动健康检查。主动健康检查类似于 New Relic、AppDynamics 这类应用性能监控工具，它们用带外（out-of-band）检查来测量应用的延迟与响应。就主动健康检查而言，NGINX Plus 包含了一些 NGINX Open Source 没有的特性与能力：

- 针对应用可用性的带外健康检查
- 测试已配置的端点，并检查特定的响应
- 在与真实应用流量不同的端口上测试
- 为健康检查保持 HTTP keepalive 连接，无需为每次检查新建连接
- 对失败与通过条件有更强的控制
- 可选择在接收真实应用流量之前，先测试任何新加入的服务器

借助主动健康检查，开发者可以让 NGINX Plus 自动检测某台后端服务器宕机或出现问题时，把流量路由到健康的服务器，直到问题被修复。主动健康检查更强的可配置性允许执行更精细的检查，可能在实际应用用户受影响之前就发现应用问题。这可以缩短停机时间，避免用户访问应用被中断。

## 如何配置健康检查

被动健康检查默认启用，但你可以自定义其频率、以及在服务被标记为不健康之前发生多少次失败，详见[被动健康检查的工作机制](https://www.nginx.com/blog/active-or-passive-health-checks-which-is-right-for-you/#passive-checks-work)。被动与主动健康检查的完整配置说明见我们的文档：

- [HTTP 健康检查](https://docs.nginx.com/nginx/admin-guide/load-balancer/http-health-check/)
- [TCP 健康检查](https://docs.nginx.com/nginx/admin-guide/load-balancer/tcp-health-check/)
- [UDP 健康检查](https://docs.nginx.com/nginx/admin-guide/load-balancer/udp-health-check/)
- [gRPC 健康检查](https://docs.nginx.com/nginx/admin-guide/load-balancer/grpc-health-check/)

下图对比两种检查在「何时发现故障」上的位置差异：

{{< figure src="/images/posts/cncf/422-active-or-passive-health-checks-which-is-right-for-you/01-active-vs-passive.svg"
    caption="被动检查从真实请求的失败中顺带发现故障（故障已发生），主动检查用独立探测在故障处理请求之前发现（故障可能尚未发生）。" >}}

> 💡 **译注**：为什么被动检查在只有一台上游时会失效？因为它的判定依据是「这次真实请求失败了」——单上游配置下没有第二台服务器可以接管，NGINX 无处可转发，也就没有「标记为不可用」的意义，用户直接看到故障。同理，`max_fails` 调高会让判定更宽容，但代价是更多真实用户请求先失败一次；`fail_timeout` 调高则让恢复更慢。这两个参数本质是在「误判为坏」和「发现太晚」之间做取舍。

## 结论：按应用需求选择健康检查

健康检查是让任何生产应用平稳、及时响应的关键部分。它们是在问题影响到最终用户之前，发现问题和识别持续增长的延迟来源的最佳方式。对许多应用来说，被动健康检查已经足够。

对更关键的应用，需要直接洞察用户层面的应用行为时，主动检查更好。NGINX Open Source 免费使用，提供可配置的被动健康检查。NGINX Plus 提供高级的主动健康检查能力，以及商业支持。

想在 NGINX Plus 上试用主动健康检查？现在就开始[30 天免费试用](https://www.nginx.com/free-trial-request)，或者[联系我们讨论你的使用场景](https://www.nginx.com/contact-sales/)。

## 总结

- **被动 = 事后发现，主动 = 事前发现**。被动检查不产生额外负载，但代价是必须有真实请求先撞上故障；主动检查提前发探测，代价是探测流量和「探测结果是否代表真实健康」的代表性问题。
- **单上游的 upstream 组里，被动检查是空转**。要享受故障转移，至少要有两个成员——这条约束比参数调优更值得先检查。
- **Open Source 侧的调参空间就在 `max_fails` / `fail_timeout`**：前者放宽误判，后者控制重试间隔与恢复速度；`slow start` 属于 Plus 独有。
- **主动检查的独特价值是「以用户视角验证」**，包括在真实流量进入前预热新服务器、在非业务端口上验证，这是被动检查结构上做不到的。
- **选型按「关键性 × 可容忍延迟」定**：内部微服务、可容忍延迟、有 CDN 兜底的场景，被动检查足够；直接面向客户、要求可用性直接测量的场景，才值得上 Plus。
