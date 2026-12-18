# 比一杯拿铁还快

> 原文标题：Faster than a speeding Latte
> 原文链接：https://kubernetes.io/blog/2015/04/faster-than-speeding-latte/
> 发布日期：2015-04-00

---

## 核心要点

- 这是一篇极短的推广帖，指向 Brendan Burns 录制的一段 Kubernetes 演示视频。
- 帖子没有正文技术内容，唯一的行动号召是去看演示。
- 标题 “Faster than a speeding Latte” 是在玩“启动速度比做一杯咖啡还快”的梗。

## 导读

这是一篇极短的推广帖，指向 Brendan Burns 录制的一段 Kubernetes 演示视频；帖子没有正文技术内容，唯一的行动号召是去看演示；标题 “Faster than a speeding Latte” 是在玩“启动速度比做一杯咖啡还快”的梗。

---

# 比一杯拿铁还快

2015 年 4 月 6 日，星期一

来看看 Brendan Burns 飙 Kubernetes。

> 💡 **译注**：Brendan Burns 是 Kubernetes 的三位原始作者之一（另两位是 Joe Beda 和 Craig McLuckie），当时在 Google 负责 Kubernetes 的产品与工程。这类“演示帖”是 2015 年博客很常见的形态：正文只有一句话，真正的信息在嵌入的视频里。

下图示意这类演示视频想传达的对比关系：

```
  传统部署方式                        Kubernetes
  ┌────────────────────┐          ┌────────────────────┐
  │ 申请机器            │          │ 写一份 YAML         │
  │   ▼                │          │   ▼                │
  │ 装 OS / 运行时      │          │ kubectl apply -f   │
  │   ▼                │          │   ▼                │
  │ 传包 / 改配置       │          │ 容器直接启动        │
  │   ▼                │          │   ▼                │
  │ 手动起进程          │          │ 服务即刻可访问      │
  │  ≈ 数小时到数天     │          │  ≈ 数十秒           │
  └────────────────────┘          └────────────────────┘
            慢                              快
```

图中左右两侧的耗时对比，就是标题里“比拿铁还快”想表达的直观感受——从提交清单到服务可用，时间缩短到和做一杯咖啡相近的量级。

- [←上一篇](https://kubernetes.io/blog/2015/04/Weekly-Kubernetes-Community-Hangout/)
- [下一篇→](https://kubernetes.io/blog/2015/04/weekly-kubernetes-community-hangout_11/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

**关键结论**

- 这是一篇极短的推广帖，指向 Brendan Burns 录制的一段 Kubernetes 演示视频
- 帖子没有正文技术内容，唯一的行动号召是去看演示
- 标题 “Faster than a speeding Latte” 是在玩“启动速度比做一杯咖啡还快”的梗

*（本段由正文结构与核心要点自动整理。）*
