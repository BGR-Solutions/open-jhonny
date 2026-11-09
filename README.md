# Open Jhonny

Jhonny é um mordomo de IA local, no estilo do Jarvis, que roda inteiro na sua máquina com Docker Compose. A ideia é ser **leve**: dois containers no núcleo, sem proxies nem UIs pesadas.

| Container | Função | Imagem |
|---|---|---|
| `ollama` | Roda o modelo de linguagem local | ~4.8 GB (inclui libs de GPU) |
| `jhonny` | Agente ReAct (FastAPI) + chat web + ferramentas | ~200 MB |
| `prometheus`, `grafana` | Observabilidade, **opcional** (`--profile obs`) | ~1 GB |

## Como funciona

O `jhonny` envia a conversa para o Ollama (`/api/chat`) usando *tool calling* nativo. Quando o modelo pede uma ferramenta, o Jhonny a executa localmente e devolve o resultado ao modelo, até chegar numa resposta final (no máximo `JHONNY_MAX_STEPS` passos).

Ferramentas disponíveis (em [apps/jhonny/jhonny/tools.py](apps/jhonny/jhonny/tools.py)):

- `get_time`: data e hora atuais (respeita `TZ`)
- `list_directory`, `read_file`: navegam na pasta `workspace/`, montada somente leitura

Para criar uma ferramenta nova, escreva uma função Python e registre-a em `TOOLS` e `TOOL_SPECS`.

## Início rápido

```bash
cp .env.example .env
```

```bash
docker compose up -d --build
```

Abra http://127.0.0.1:8000. No primeiro start, o Jhonny baixa o modelo definido em `JHONNY_MODEL` (o indicador no topo fica amarelo até terminar).

Com observabilidade:

```bash
docker compose --profile obs up -d --build
```

Grafana em http://127.0.0.1:3001 (dashboard "Open Jhonny"), Prometheus em http://127.0.0.1:9090.

## Deixando ainda mais leve

- **Modelo menor**: `JHONNY_MODEL=qwen2.5:1.5b` usa ~1 GB de RAM em vez de ~2.5 GB.
- **Menos contexto**: `JHONNY_NUM_CTX=2048` reduz o uso de memória do Ollama.
- **Liberar RAM rápido**: `OLLAMA_KEEP_ALIVE=1m` descarrega o modelo após 1 minuto sem uso.
- **Ollama nativo no Windows**: instale o Ollama direto no host, suba só o `jhonny` (`docker compose up -d --no-deps jhonny`) com `OLLAMA_URL=http://host.docker.internal:11434`. Isso elimina o container de 4.8 GB e usa a GPU sem configuração extra.

## API

```bash
curl -s http://127.0.0.1:8000/api/chat -H "Content-Type: application/json" -d '{"messages":[{"role":"user","content":"Que horas são?"}]}'
```

Também há `GET /health`, `GET /metrics` e a documentação em `/docs`.

## Comandos úteis

```bash
docker compose logs -f jhonny
```

```bash
docker compose down
```

Mais detalhes de portas e credenciais em [docs/acesso-e-credenciais.md](docs/acesso-e-credenciais.md).
