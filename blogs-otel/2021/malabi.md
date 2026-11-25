# 用 OpenTelemetry 做基于 trace 的测试：认识开源工具 Malabi

> 原文标题：Trace-Based Testing with OpenTelemetry: Meet Open Source Malabi (Medium)
> 原文链接：https://opentelemetry.io/blog/2021/malabi/
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 项目博客介绍了一个新的开源工具 Malabi，用于**基于 trace 的测试**。
- 该文原发布于 Medium，opentelemetry.io 只保留这条摘要与跳转链接，正文未在官网镜像。
- Malabi 的定位是把「断言应用发出的 span」当作测试手段，而不是只断言 HTTP 返回值。

## 导读

这是一条简短的发布告知：OpenTelemetry 博客引介了开源工具 Malabi，主题是用 trace 做测试。官网这一页本身只有一句话加一个外链，完整文章在 Medium 上，因此本页不臆造正文，只把可核验的信息交代清楚。

---

本文向你介绍 Malabi —— 一个用于基于 trace 的测试的新开源工具。完整内容请见 [原文][original post]。

> 💡 **译注**：为什么「基于 trace 的测试」值得单独做一个工具？因为传统集成测试只能看到接口的输入输出，而一个请求在服务内部往往会分叉成多条下游调用；这些分支无论成功还是失败，对外都可能返回同样的 200。基于 trace 的测试把断言点下沉到 span 层，于是「走错了哪个依赖」「哪个分支被静默跳过」这类问题才可被自动化检出。

[original post]: <https://medium.com/opentelemetry/trace-based-testing-with-opentelemetry-meet-open-source-malabi-7ca268788aae>

---

## 总结

**关键结论**

- OpenTelemetry 项目博客介绍了一个新的开源工具 Malabi，用于**基于 trace 的测试**。
- 该文原发布于 Medium，opentelemetry.io 只保留这条摘要与跳转链接，正文未在官网镜像。

**阅读提示**

- 官网这一页只有摘要，完整长文托管在 Medium，本页未做补写。
- 若需完整内容，请通过文中的「原文」链接前往 Medium 阅读。

*（本段由正文结构与核心要点整理。）*
