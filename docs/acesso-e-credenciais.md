# Acesso e credenciais do ambiente Open Jhonny

Este documento reúne os endereços, usuários e senhas/defaults usados pelos serviços do ambiente local Docker.

## Visão geral dos ambientes

### Stack principal (aplicação)
- Open WebUI: http://127.0.0.1:3000
- LiteLLM Proxy: http://127.0.0.1:4000
- OpenJarvis: http://127.0.0.1:8000
- MCP Server: http://127.0.0.1:8080
- Ollama: http://127.0.0.1:11434

### Observabilidade
- Grafana: http://127.0.0.1:3001
- Prometheus: http://127.0.0.1:9090
- Alertmanager: http://127.0.0.1:9093
- Loki: http://127.0.0.1:3100
- Tempo: http://127.0.0.1:3200
- cAdvisor: http://127.0.0.1:8081
- Node Exporter: http://127.0.0.1:9100

## Usuários criados por padrão

### Aplicação principal
Nenhum usuário foi criado por padrão nesta stack principal.

- Open WebUI está configurado com `WEBUI_AUTH: "False"`, então a interface não exige login.
- LiteLLM não expõe uma UI de login padrão no ambiente local configurado.
- OpenJarvis e Ollama também não criam usuários na instalação local padrão.
- O MCP server usa autenticação via chave de API/segredo no ambiente, mas não cria conta de usuário.

### Observabilidade
A única interface com autenticação configurada por padrão é o Grafana.

- Usuário: `admin`
- Senha: `admin`
- URL: http://127.0.0.1:3001

## Defaults iniciais dos segredos

Os valores abaixo são os defaults do arquivo `.env` usado no projeto local. Em ambientes de desenvolvimento, eles funcionam como credenciais iniciais, mas devem ser trocados antes de qualquer uso além do ambiente local.

```env
LITELLM_MASTER_KEY=sk-a46ba76dfc414993c67cb5b570570756bb31818ca90b4df79cf821f6d1d1981a
OPENJARVIS_API_KEY=sk-a46ba76dfc414993c67cb5b570570756bb31818ca90b4df79cf821f6d1d1981a
```

Observações:
- `LITELLM_MASTER_KEY` é usada pelo proxy LiteLLM e também pode ser reutilizada como chave de acesso de integrações do Open WebUI.
- `OPENJARVIS_API_KEY` é usado pelo OpenJarvis para autenticação de integrações locais.
- Essas chaves são exemplos de desenvolvimento e devem ser trocadas em um ambiente real ou compartilhado.

## Recomendação de segurança

Para um ambiente local, estes valores são aceitáveis para testes. Porém, antes de expor o stack para outra rede ou usá-lo em produção:

1. alterar as chaves secretas em `.env`
2. habilitar autenticação no Open WebUI
3. validar as portas expostas no host
4. remover ou ajustar os valores padrões do Grafana

## Comandos úteis

```bash
docker compose -f infra/compose.yaml -f infra/compose.llm.yaml -f infra/compose.observability.yaml --profile openjhonny ps
```

Se quiser, também posso criar um arquivo extra com um resumo em formato de checklist de acesso para impressão ou compartilhamento.
