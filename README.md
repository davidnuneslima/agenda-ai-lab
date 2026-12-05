# agenda-ai-lab

GenAI lab for a multi-tenant beauty-studio scheduling SaaS: RAG, custom MCP server, AI agents, evals in CI and LLM observability. Python, synthetic data only.

## Module 1–2: Structured extraction + evals

Turns a client's WhatsApp-style message into a validated booking request:

> "oi, queria fazer as unhas sexta às 15h, sou a Carla"
> → `{"servico": "unha", "data": "2026-12-11", "horario": "15:00", "nome_cliente": "Carla"}`

**Design decisions**
- The LLM only *extracts references* ("friday", "day 18", "tomorrow"); date arithmetic is done in deterministic Python code.
- Two schemas: `ExtracaoLLM` (what the model fills) and `PedidoAgendamento` (the system contract).
- When LLM signals conflict, the most specific one wins (day of month > weekday > relative).

**Experiment log** (local model `qwen2.5:7b` via Ollama, 8-case eval set)

| Version | Change | Cases | Field accuracy |
|---|---|---|---|
| v0 | Baseline: LLM computes dates | 3/8 | 75% |
| v1 | Calendar injected in prompt | 2/8 | 69% ❌ reverted |
| v2 | Dates resolved in code | 1/8 | 59% ❌ model doesn't see schema descriptions |
| v2c | + field guide and few-shot example in prompt | 7/8 | 97% |
| v3 | + conflict resolution in code | **8/8** | **100%** |

## Run it

```bash
ollama pull qwen2.5:7b
uv sync
uv run python -m agenda_ai_lab.extract "quero fazer cílios amanhã de manhã"
uv run python evals/run_extract.py
```

## Roadmap
- [x] Structured output + evals
- [ ] Larger eval set + unit tests
- [ ] Tool use
- [ ] Custom MCP server
- [ ] RAG (pgvector)
- [ ] Agent (from scratch, then LangGraph)
- [ ] FastAPI service
- [ ] Evals in CI (GitHub Actions)
- [ ] LLM observability (Langfuse + OpenTelemetry)
- [ ] AWS deploy with Terraform