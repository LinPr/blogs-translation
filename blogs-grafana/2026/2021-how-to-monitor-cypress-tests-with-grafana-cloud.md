# 如何用 Grafana Cloud 监控 Cypress 测试

> 原文标题：How to monitor Cypress tests with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-cypress-tests-with-grafana-cloud/
> 发布日期：2026-09-09

---

## 核心要点

- 把 Cypress 的 JSON 结果转成 Prometheus 文本暴露格式，用 `remote_write` 直接推到 Grafana Cloud，无需额外 exporter。
- 指标分两层：`spec` 级看聚合趋势（成功率、耗时），`test` 级下钻定位具体失败用例，兼顾图表性能与排障精度。
- 布尔状态一律编码为 1/0（如 `cypress_spec_success`），才能在 PromQL 里做 `avg()` 聚合与「成功率跌破 95%」这类告警。
- `run_id` 与 `github_run_id` 两个标签并存，因为一次 GitHub workflow 可能触发多次 Cypress 运行，保留两者才能从指标反查 CI 日志。
- `test="..."` 标签有高基数风险（用例数 × 每次不同 run_id），大规模测试建议把 run_id 移到日志或 exemplar 里，否则 series 数量失控。

## 导读

把 Cypress 的 JSON 结果转成 Prometheus 文本暴露格式，用 `remote_write` 直接推到 Grafana Cloud，无需额外 exporter；指标分两层：`spec` 级看聚合趋势（成功率、耗时），`test` 级下钻定位具体失败用例，兼顾图表性能与排障精度；布尔状态一律编码为 1/0（如 `cypress_spec_success`），才能在 PromQL 里做 `avg()` 聚合与「成功率跌破 95%」这类告警。

---

```
function metricLinesForSpec(specName, runId, githubRunId, results) {
  const stats = results.stats || {};
  const passed = stats.passes ?? 0;
  const failed = stats.failures ?? 0;
  const pending = stats.pending ?? 0;
  const skipped = stats.skipped ?? 0;
  const total = stats.tests ?? passed + failed + pending + skipped;
  const durationSec = (stats.duration ?? 0) / 1000;
  const labels = [
    `spec="${escapeLabelValue(specName)}"`,
    `run_id="${escapeLabelValue(runId)}"`,
    `github_run_id="${escapeLabelValue(githubRunId)}"`,
  ].join(",");

  const lines = [
    `cypress_tests_total{${labels},result="passed"} ${passed}`,
    `cypress_tests_total{${labels},result="failed"} ${failed}`,
    `cypress_tests_total{${labels},result="pending"} ${pending}`,
    `cypress_tests_total{${labels},result="skipped"} ${skipped}`,
    `cypress_tests_run_total{${labels}} ${total}`,
    `cypress_spec_duration_seconds{${labels}} ${durationSec}`,
    `cypress_spec_success{${labels}} ${failed === 0 ? 1 : 0}`,
  ];

  for (const test of results.tests || []) {
    const testName = (test.title || []).join(" -- ") || "unknown";
    const testLabels = `${labels},test="${escapeLabelValue(testName)}"`;
    const state = test.state || "unknown";
    const testDurationSec = (test.duration ?? 0) / 1000;

    lines.push(
      `cypress_test_success{${testLabels}} ${state === "passed" ? 1 : 0}`,
      `cypress_test_duration_seconds{${testLabels},result="${escapeLabelValue(state)}"} ${testDurationSec}`
    );
  }

  return lines.join("\n");
}
```

下图示意这段代码如何把 Cypress 的运行结果转换成 Prometheus 可摄入的指标：

```
   Cypress 运行结果（JSON）
   ┌──────────────────────────────────────────────────────────────┐
   │ results.stats   → passes / failures / pending / skipped      │
   │                   tests（总数）/ duration（毫秒）            │
   │ results.tests[] → title[]（嵌套标题）/ state / duration      │
   └───────────────────────────┬──────────────────────────────────┘
                               │ metricLinesForSpec()
                               ▼
   文本行（Prometheus 文本暴露格式）
   ┌──────────────────────────────────────────────────────────────┐
   │ spec 级（7 条）                                              │
   │   cypress_tests_total{...,result="passed|failed|..."}        │
   │   cypress_tests_run_total{...}                               │
   │   cypress_spec_duration_seconds{...}                         │
   │   cypress_spec_success{...}          ← failed===0 ? 1 : 0    │
   ├──────────────────────────────────────────────────────────────┤
   │ 单测级（每个 test 2 条）                                     │
   │   cypress_test_success{...,test="..."}                       │
   │   cypress_test_duration_seconds{...,test="...",result="..."} │
   └───────────────────────────┬──────────────────────────────────┘
                               ▼
                    remote_write → Grafana Cloud
                               │
                               ▼
              dashboard / alert（成功率、耗时趋势、失败用例）
```

> 💡 **译注**：本文的 staging 抓取只包含这一个代码块，正文散文部分未包含在内，因此这里只翻译与解读代码本身。这段代码做的事情是**把测试结果"指标化"**，其中有几个设计决策值得注意：① **`spec` 级与 `test` 级双层指标**。spec 级是聚合视角（这个测试文件是否通过、耗时多久），test 级是明细视角（具体哪个用例失败、耗时多久）。两者都保留的好处是：dashboard 上层用 spec 级看趋势（基数低、图表轻），下钻时用 test 级定位具体失败用例。② **`cypress_spec_success` 用 1/0 而非 true/false**。这是 Prometheus 生态的惯例——布尔状态必须编码为数值才能做 `avg()`、`sum()` 这类聚合。比如 `avg(cypress_spec_success) < 0.95` 就是这个 spec 成功率跌破 95% 的告警。③ **`run_id` 与 `github_run_id` 两个标签并存**是刻意的：前者标识 Cypress 这次运行，后者标识 GitHub Actions 那次 workflow 运行，两者不一定一一对应（一次 workflow 可能跑多个 Cypress 调用），保留两个才能从指标反查回 CI 日志。④ 注意 `escapeLabelValue()` 这个未定义函数——label value 里如果出现引号、反斜杠或换行，会直接破坏文本暴露格式，所以必须转义。⑤ 一个实践提醒：`test="..."` 这个标签会带来**高基数**风险（几百个用例 × 每次 run_id 不同 = 基数爆炸）。如果测试量很大，通常需要把 `run_id` 从指标里去掉（改用 exemplar 或日志关联），否则 series 数量会失控——这也是为什么很多团队把"每次运行的唯一 ID"放在日志的 trace/log 里而不是 metric 标签里。

---

## 总结

**关键结论**

- 把 Cypress 的 JSON 结果转成 Prometheus 文本暴露格式，用 `remote_write` 直接推到 Grafana Cloud，无需额外 exporter
- 指标分两层：`spec` 级看聚合趋势（成功率、耗时），`test` 级下钻定位具体失败用例，兼顾图表性能与排障精度
- 布尔状态一律编码为 1/0（如 `cypress_spec_success`），才能在 PromQL 里做 `avg()` 聚合与「成功率跌破 95%」这类告警

*（本段由正文结构与核心要点自动整理。）*
