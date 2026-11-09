# Acesso e credenciais do Open Jhonny

## Núcleo

| Serviço | URL | Login |
|---|---|---|
| Jhonny (chat) | http://127.0.0.1:8000 | sem login |
| Jhonny (API docs) | http://127.0.0.1:8000/docs | sem login |
| Ollama | http://127.0.0.1:11434 | sem login |

## Observabilidade (`--profile obs`)

| Serviço | URL | Login |
|---|---|---|
| Grafana | http://127.0.0.1:3001 | `GRAFANA_ADMIN_USER` / `GRAFANA_ADMIN_PASSWORD` (padrão `admin` / `admin`) |
| Prometheus | http://127.0.0.1:9090 | sem login |

## Segurança

Todas as portas escutam apenas em `127.0.0.1` (`HOST_IP`). O Jhonny não tem autenticação, então **não** mude `HOST_IP` para `0.0.0.0` sem colocar um proxy com login na frente. Troque a senha do Grafana no `.env` antes de usar fora da sua máquina.
