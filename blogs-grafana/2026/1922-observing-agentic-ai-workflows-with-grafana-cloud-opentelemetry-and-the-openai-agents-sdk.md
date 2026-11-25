# 用 Grafana Cloud、OpenTelemetry 与 OpenAI Agents SDK 观测 agentic AI 工作流

> 原文标题：Observing agentic AI workflows with Grafana Cloud, OpenTelemetry, and the OpenAI Agents SDK
> 原文链接：https://grafana.com/blog/observing-agentic-ai-workflows-with-grafana-cloud-opentelemetry-and-the-openai-agents-sdk/
> 发布日期：2026-02-04

---


## 核心要点

- 否则所有 trace 都会使用默认的 "Agent workflow" 这个名字
- ai-tutor-workflow 的自定义 trace
- 这样做也让我们能把两次 agent 运行归到同一个 trace 之下
- 这段代码里的 agent 结构可以用下图概括

## 导读

我们还借助 `trace` 函数创建了一个名为 `openai-tutor-workflow` 的自定义 trace。否则所有 trace 都会使用默认的 "Agent workflow" 这个名字。这样做也让我们能把两次 agent 运行归到同一个 trace 之下。

---

```
from agents import Agent, InputGuardrail, GuardrailFunctionOutput, Runner, trace
from agents.exceptions import InputGuardrailTripwireTriggered
from pydantic import BaseModel
import asyncio

from openinference.instrumentation.openai_agents import OpenAIAgentsInstrumentor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

tracer_provider = TracerProvider()
tracer_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
OpenAIAgentsInstrumentor().instrument(tracer_provider=tracer_provider)

class HomeworkOutput(BaseModel):
   is_homework: bool
   reasoning: str

guardrail_agent = Agent(
   name="Guardrail check",
   instructions="Check if the user is asking about homework.",
   output_type=HomeworkOutput,
)

math_tutor_agent = Agent(
   name="Math Tutor",
   handoff_description="Specialist agent for math questions",
   instructions="You provide help with math problems. Explain your reasoning at each step and include examples",
)

history_tutor_agent = Agent(
   name="History Tutor",
   handoff_description="Specialist agent for historical questions",
   instructions="You provide assistance with historical queries. Explain important events and context clearly.",
)

async def homework_guardrail(ctx, agent, input_data):
   result = await Runner.run(guardrail_agent, input_data, context=ctx.context)
   final_output = result.final_output_as(HomeworkOutput)
   return GuardrailFunctionOutput(
       output_info=final_output,
       tripwire_triggered=not final_output.is_homework,
   )

triage_agent = Agent(
   name="Triage Agent",
   instructions="You determine which agent to use based on the user's homework question",
   handoffs=[history_tutor_agent, math_tutor_agent],
   input_guardrails=[
       InputGuardrail(guardrail_function=homework_guardrail),
   ],
)

async def main():
   with trace("openai-tutor-workflow"):
       # Example 1: History question
       try:
           result = await Runner.run(triage_agent, "who was the first president of the united states?")
           print(result.final_output)
       except InputGuardrailTripwireTriggered as e:
           print("Guardrail blocked this input:", e)

       # Example 2: General/philosophical question
       try:
           result = await Runner.run(triage_agent, "What is the meaning of life?")
           print(result.final_output)
       except InputGuardrailTripwireTriggered as e:
           print("Guardrail blocked this input:", e)

if __name__ == "__main__":
   asyncio.run(main())
```

这段代码里的 agent 结构可以用下图概括：

```
  Runner.run("who was the first president...?")
      │
      ▼
  ┌──────────────┐   input_guardrail   ┌─────────────────┐
  │ Triage Agent │────────────────────▶│ Guardrail check │
  │ 判定题目类型 │◀────────────────────│ is_homework?    │
  └──────┬───────┘  tripwire_triggered └─────────────────┘
         │ handoff（按题目分流）
         ├──────────────────▶ History Tutor Agent
         └──────────────────▶ Math Tutor Agent
                    │
                    ▼
             OTLP → Grafana Cloud Tempo
             （trace: openai-tutor-workflow）
```

> 💡 **译注**：`OpenAIAgentsInstrumentor` 来自 OpenInference 项目，作用是对 OpenAI Agents SDK 做自动插桩（auto-instrumentation），把每次 `Runner.run`、每次 handoff、每次 guardrail 调用都变成 span，再通过 OTLP exporter 发到 Grafana Cloud。代码里用 `with trace("openai-tutor-workflow")` 显式包一层，是因为默认 trace 名对所有运行都相同——这两次示例运行分属不同问题，如果都用默认名，在 Tempo 里就无法区分、也无法把同一次用户会话里的多个 agent 运行串成一条链路。此外 `tripwire_triggered=not final_output.is_homework` 让 guardrail 在非作业问题时中断流程，这类中断在 trace 里会表现为错误 span，正好是可观测性的观察重点。

---

## 总结

**关键结论**

- 否则所有 trace 都会使用默认的 "Agent workflow" 这个名字
- ai-tutor-workflow 的自定义 trace
- 这样做也让我们能把两次 agent 运行归到同一个 trace 之下

*（本段由正文结构与核心要点自动整理。）*
