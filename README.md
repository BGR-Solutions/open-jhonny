# Open Jhonny

Open Jhonny is a local AI stack for experimentation, orchestration and agentic tooling. It runs the following services together through Docker Compose:

- Ollama for local LLM inference
- LiteLLM Proxy for an OpenAI-compatible API layer
- Open WebUI as the initial interface
- OpenJarvis as the ReAct orchestrator
- A local MCP Server in `apps/` compiled into a Docker container and used by the agent for tools and skills

## Architecture

- `infra/compose.yaml`: single entrypoint for the local stack
- `infra/litellm/config.yaml`: LiteLLM model routing to Ollama
- `apps/mcp-server`: FastAPI-based MCP service exposing callable tools
- `apps/openjarvis`: ReAct orchestrator that calls LiteLLM and the MCP server

## Quick start

1. Copy the example environment file:

   ```bash
   cp .env.example .env
   ```

2. Edit `.env` to choose the model you want to use, for example:

   ```env
   OLLAMA_MODEL=llama3.2:3b
   OLLAMA_MODELS=llama3.2:3b
   ```

3. Start the complete stack with the `openjhonny` profile:

   ```bash
   docker compose -f infra/compose.yaml -f infra/compose.llm.yaml -f infra/compose.observability.yaml --profile openjhonny up -d --build
   ```

4. Access the apps:

   - Open WebUI: http://127.0.0.1:3000
   - LiteLLM: http://127.0.0.1:4000
   - OpenJarvis API: http://127.0.0.1:8000/docs
   - MCP Server: http://127.0.0.1:8080/docs
   - Ollama: http://127.0.0.1:11434

## Model selection

The stack pulls the model configured in `OLLAMA_MODELS`. You can set multiple values separated by commas if you want to pre-download more than one local model, while the default `OLLAMA_MODEL` value is the one exposed through LiteLLM / OpenJarvis.

## Observability stack

The full environment uses the `openjhonny` profile, which includes both the application services and the observability layer in a single startup command.

The relevant endpoints remain the same:

Available endpoints:

- Prometheus: http://127.0.0.1:9090
- Grafana: http://127.0.0.1:3001
  - username: admin
  - password: admin
- Loki: http://127.0.0.1:3100
- Tempo: http://127.0.0.1:3200
- Alertmanager: http://127.0.0.1:9093
- OTEL Collector: http://127.0.0.1:4318
- cAdvisor: http://127.0.0.1:8081
- Node Exporter: http://127.0.0.1:9100

This monitoring stack includes:

- Prometheus for metrics collection
- Node Exporter and cAdvisor for host/container metrics
- OpenTelemetry Collector for traces/logs/metrics routing
- Tempo for tracing
- Loki for log storage
- Alertmanager for alert routing
- Grafana for unified dashboards

## Access and credentials

A detailed list of endpoints, default users and startup credentials is available in [docs/acesso-e-credenciais.md](docs/acesso-e-credenciais.md).

## Useful commands

```bash
docker compose -f infra/compose.yaml -f infra/compose.llm.yaml -f infra/compose.observability.yaml --profile openjhonny logs -f ollama
docker compose -f infra/compose.yaml -f infra/compose.llm.yaml -f infra/compose.observability.yaml --profile openjhonny logs -f litellm
docker compose -f infra/compose.yaml -f infra/compose.llm.yaml -f infra/compose.observability.yaml --profile openjhonny ps
docker compose -f infra/compose.yaml -f infra/compose.llm.yaml -f infra/compose.observability.yaml --profile openjhonny down -v
```

## Notes

- The local MCP server lives under `apps/` and is built as a container image, as requested.
- OpenJarvis uses a minimal ReAct loop: it reasons with LiteLLM, calls a tool from the MCP server when needed, and then asks the model to produce a final answer using the retrieved tool result.
