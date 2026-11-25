# 规模化安全性能测试：为 Grafana Cloud k6 推出 secrets 管理

> 原文标题：Secure performance testing at scale: Introducing secrets management for Grafana Cloud k6
> 原文链接：https://grafana.com/blog/introducing-secrets-management-for-grafana-cloud-k6/
> 发布日期：2026-04-28

---


## 核心要点

- 删除 secret：把不再需要的 secret 删掉
- 这能让你的脚本保持干净、避免在版本控制中意外泄露，也更容易在不同环境间复用同一个测试
- 有了 secrets 管理，secret 集中存储在 Grafana Cloud 中，并在运行时注入到你的测试里
- secret 可以直接从 Grafana Cloud Web UI 创建和管理
- 要访问它们，请导航到 Testing & synthetics Performance Settings，然后从菜单中打开 Secrets tab

## 导读

有了 secrets 管理，secret 集中存储在 Grafana Cloud 中，并在运行时注入到你的测试里。这能让你的脚本保持干净、避免在版本控制中意外泄露，也更容易在不同环境间复用同一个测试。（全文分 1 个小节展开。）

---

下面看看如何上手。

## 上手：如何从 Grafana Cloud UI 管理 secret

secret 可以直接从 Grafana Cloud Web UI 创建和管理。要访问它们，请导航到 **Testing & synthetics** > **Performance** > **Settings**，然后从菜单中打开 **Secrets** tab。

在这个界面里，你可以执行所有基本的生命周期操作：

- **创建 secret**：提供名称、描述与值。名称就是测试中引用该 secret 的方式，值是敏感数据本身。保存后，该 secret 立刻对你的测试可用。对每个 secret，你还可以写描述（例如说明这个 secret 的用途），并用 label 帮助组织管理。
- **编辑 secret**：修改它们的值、描述或 label。注意编辑 secret 不会回显它当前的值；而是由你提供一个新值来替换旧值。这确保 secret 在首次设置之后绝不会通过 UI 暴露。如果你需要轮换凭证，直接用新值覆盖已有的 secret 即可。
- **删除 secret**：把不再需要的 secret 删掉。

下图示意 secret 的存储与运行时注入：

```
   ┌──────────────────────────────────────────────────────────┐
   │  Grafana Cloud（集中存储）                               │
   │  Testing & synthetics > Performance > Settings > Secrets │
   │  ┌────────────────────────────────────────────────────┐  │
   │  │ name=API_TOKEN  value=••••（写入后不可回显）       │  │
   │  │ description / labels                               │  │
   │  └────────────────────────────────────────────────────┘  │
   └───────────────────────┬──────────────────────────────────┘
                           │ 运行时注入（每次测试执行）
                           ▼
   ┌──────────────────────────────────────────────────────────┐
   │  k6 测试运行                                             │
   │  script.js 中只出现 __ENV.API_TOKEN 之类的引用           │
   │  → 脚本本身不含明文，可安全提交到 Git                    │
   └──────────────────────────────────────────────────────────┘
```

> 💡 **译注**：这里最核心的设计选择是**"写入后不可回显"**——编辑 secret 时必须提供一个新值来替换，UI 永远不会把旧值显示给你。这条约束看起来很别扭（你自己创建的 secret 自己也读不出来），但它把"UI 是否会泄露 secret"这个攻击面直接切断了：连管理员都无法通过界面读回密文，那么会话被劫持、截图外泄、屏幕共享误露这些场景就都不成立了。代价是**忘了值就只能覆盖重设**，所以命名和描述要写清楚用途。另一个要点是"运行时注入"：secret 不写进脚本文件，脚本里只有引用（如 `__ENV.API_TOKEN`），这样同一个测试脚本可以提交进 Git、可以在不同环境间复用，靠环境上的 secret 区分——这正好解决了性能测试脚本最常见的泄露方式：把 token 硬编码在 `.js` 里然后提交了。轮换凭证也因此变成一次覆盖操作，不需要改脚本、不需要重新提交代码。

---

## 总结

**关键结论**

- 删除 secret：把不再需要的 secret 删掉
- 这能让你的脚本保持干净、避免在版本控制中意外泄露，也更容易在不同环境间复用同一个测试
- 有了 secrets 管理，secret 集中存储在 Grafana Cloud 中，并在运行时注入到你的测试里

**行文脉络**

- 上手：如何从 Grafana Cloud UI 管理 secret

*（本段由正文结构与核心要点自动整理。）*
