<p align="center">
  <img src="docs/assets/banner-header-service-desk.svg" alt="NuvemTech Service Desk — Cloud Call Center no Amazon Connect" width="100%" />
</p>

<h1 align="center">NuvemTech Service Desk — Amazon Connect</h1>

<p align="center">
  <a href="https://amazon-connect-service-desk-case2.vercel.app/"><img src="https://img.shields.io/badge/Demo-Vercel-10B981?style=for-the-badge&logo=vercel&logoColor=white" alt="Demo na Vercel" /></a>
  <a href="https://github.com/caiocesarti/amazon-connect-service-desk-case2/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/caiocesarti/amazon-connect-service-desk-case2/ci.yml?branch=main&style=for-the-badge&label=CI" alt="CI Status" /></a>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/Coverage-%E2%89%A590%25-2EA44F?style=for-the-badge" alt="Cobertura mínima 90%" />
  <img src="https://img.shields.io/badge/License-MIT-3B82F6?style=for-the-badge" alt="Licença MIT" />
</p>

<p align="center">
  <strong>Idioma / Language:</strong> <strong>Português (BR)</strong> · <a href="README.en.md">English</a>
</p>

> **Status do Laboratório (Portfólio / Modo Simulação):**
> Projeto de estudo e portfólio de um Service Desk de TI omnichannel com **Amazon Connect**, **Amazon Lex V2**, **AWS Lambda (Python 3.12)**, **Connect Cases**, **Contact Lens** e **Amazon Q in Connect**.
> - **Infraestrutura AWS descomissionada (FinOps):** validada ponta a ponta em conta sandbox (`us-east-1`, evidências na Seção 6) e removida ao fim do estudo.
> - **Demo ativa hoje:** a **[Demo na Vercel](https://amazon-connect-service-desk-case2.vercel.app/)** e o servidor local (`scripts/servir_local.py`) rodam em **modo simulação travado em código**, executando o `handler.py` real da Lambda via `POST /api/lex` e lendo filas, metas e regras diretamente dos arquivos versionados via `GET /api/config`.
> - **Não é pronto para produção:** utiliza dataset estático fictício (*NuvemTech Soluções S.A.* em `data/service_desk.json`), sem banco de dados persistente ou SSO corporativo.

---

## Avaliação Rápida (2 minutos)

**Problema:** um service desk interno com chat e voz precisa resolver rápido solicitações recorrentes (senha, VPN, equipamento) e encaminhar o restante à fila correta, sem expor dados sensíveis nem acoplar o código aos IDs da conta AWS.
**Solução:** Amazon Connect + Lex V2 (`pt_BR`, voz `Camila`) + Lambda Python 3.12 zero-deps, com roteamento por chave lógica, guardrails determinísticos pré-negócio e abertura idempotente de chamados no Connect Cases.

| Quero avaliar… | Onde está | Decisão / Destaque |
|---|---|---|
| **Arquitetura e trade-offs** | [5 ADRs](docs/adr/) | Zero-Leak, roteamento lógico, Lambda zero-deps, guardrails e FinOps |
| **Backend Lambda (stdlib + boto3)** | [`handler.py`](lambda/sd_fulfillment/handler.py), [`guardrails.py`](lambda/sd_fulfillment/guardrails.py), [`casos.py`](lambda/sd_fulfillment/casos.py) | ZIP ~23 KB, guardrails antes da lógica, Zero-PII e idempotência SHA-256 |
| **Segurança (DevSecOps)** | [`SECURITY.md`](SECURITY.md), [`verificar_segredos.py`](scripts/verificar_segredos.py), [`vercel.json`](vercel.json) | 4 camadas Zero-Leak (pre-commit + CI + Gitleaks + sanitizador) e CSP `'self'` |
| **Contratos e validadores** | [`service_desk.schema.json`](data/schema/service_desk.schema.json), [`validar_flows.py`](scripts/validar_flows.py) | JSON Schema Draft 2020-12 e validação estrutural de Contact Flows (`2019-10-30`) |
| **Qualidade e CI/CD** | [`ci.yml`](.github/workflows/ci.yml), [`dependabot.yml`](.github/dependabot.yml), [`tests/`](tests/) | `ruff`, `mypy` estrito, Pytest com cobertura de *branch* ≥ 90% no CI |
| **Demo ao vivo (Simulação)** | [amazon-connect-service-desk-case2.vercel.app](https://amazon-connect-service-desk-case2.vercel.app/) | Fonte única de verdade (`/api/config` + `/api/lex`), sem regras duplicadas em JS |
| **Limitações e próximos passos** | [Seção 7](#7-modo-simulação-limitações-e-próximos-passos) · [`CHANGELOG.md`](CHANGELOG.md) | O que falta para ir a produção e histórico de versões |

> A pasta [`.agent/`](.agent/rules/padroes-projeto.md) documenta as regras de engenharia e checklists usados com assistentes de IA neste repositório.

---

## 1. Arquitetura AWS da Solução

![Arquitetura AWS NuvemTech Service Desk](docs/assets/arquitetura-aws-connect.svg)

---

## 2. Fluxo Conversacional & Decisão de Roteamento

```mermaid
sequenceDiagram
    autonumber
    actor Colab as Colaborador
    participant Flow as Connect Flow
    participant Lex as Lex V2 (pt-BR)
    participant Lambda as Lambda Python
    participant Cases as Connect Cases
    participant Filas as Filas SD-*
    participant Lens as Contact Lens

    Colab->>Flow: Inicia chat ou voz WebRTC
    Flow->>Lex: Encaminha turno (voz Camila)
    Lex->>Lambda: Invoca fulfillment (intenção + slots)
    Lambda->>Lambda: Guardrails (CSIRT P1, Injeção, PII)
    alt Slot obrigatório ausente
        Lambda-->>Lex: ElicitSlot (Matrícula ou PIN)
        Lex-->>Colab: Solicita dado faltante
        Colab->>Lex: Informa matrícula NTxxxx / PIN
        Lex->>Lambda: Reenvia turno validado
    end
    Lambda->>Cases: Cria caso idempotente (P1–P4)
    Lambda-->>Flow: Retorna atributos sd_* (fila, protocolo, FCR)
    alt Resolvido pelo Bot (FCR)
        Flow-->>Colab: Entrega protocolo e confirmação
    else Transbordo para Especialista
        Flow->>Filas: Roteia por chave lógica + Sussurro
        Filas-->>Colab: Conecta ao analista no CCP
    end
    Flow->>Lens: Transcreve (sem PII), pontua sentimento e FCR/TMA
```

### Árvore de Decisão de Roteamento

```mermaid
flowchart LR
    Inicio["Contato<br/>(Chat / Voz)"] --> Guardrail{"CSIRT P1<br/>ou VIP?"}
    Guardrail -- "Sim" --> FilaP1["SD-Fila-Prioritaria-P1<br/>(Prioridade P1)"]
    Guardrail -- "Não" --> Lex{"Intenção<br/>Lex V2"}
    Lex -- "PasswordReset" --> FilaSec["SD-Fila-Seguranca<br/>(AD / SSO / MFA)"]
    Lex -- "NetworkIssue" --> FilaRedes["SD-Fila-Redes<br/>(VPN / Wi-Fi / MPLS)"]
    Lex -- "HardwareRequest" --> FilaHw["SD-Fila-Hardware<br/>(Equipamentos)"]
    Lex -- "Atendente / Fallback" --> FilaN1["SD-Fila-Geral-N1<br/>(Suporte N1)"]
```

---

## 3. Componentes da Arquitetura & Mapeamento no Código

| # | Capacidade | Implementação no Repositório |
|---|---|---|
| **1** | **Atendimento conversacional omnichannel (Amazon Connect + Lex V2)** | Contact Flow [`SD-Entrada-Principal.json`](connect/flows/SD-Entrada-Principal.json) integrado ao bot [`lex/bot-export.json`](lex/bot-export.json) (`pt_BR`, voz neural `Camila`, 6 intenções, slot types em [`lex/slot-types.json`](lex/slot-types.json)) e empacotador [`scripts/gerar_pacote_lex.py`](scripts/gerar_pacote_lex.py). |
| **2** | **Roteamento automático desacoplado por chave lógica** | 5 filas em [`connect/recursos.yaml`](connect/recursos.yaml) (`SD-Fila-Seguranca`, `SD-Fila-Redes`, `SD-Fila-Hardware`, `SD-Fila-Geral-N1`, `SD-Fila-Prioritaria-P1`), motor em [`lambda/sd_fulfillment/chamados.py`](lambda/sd_fulfillment/chamados.py) e transbordo contextual em [`SD-Transbordo-N1.json`](connect/flows/SD-Transbordo-N1.json) + [`SD-Sussurro-Agente.json`](connect/flows/SD-Sussurro-Agente.json). |
| **3** | **Abertura idempotente de chamados (Connect Cases + ITIL)** | Adapter [`lambda/sd_fulfillment/casos.py`](lambda/sd_fulfillment/casos.py) com matriz de prioridade ITIL (`P1`–`P4`), `clientToken` SHA-256 e template [`connect/cases/template-chamado.json`](connect/cases/template-chamado.json). |
| **4** | **Qualidade, redação de PII e análise de sentimento (Contact Lens)** | Regras de sentimento negativo (alerta EventBridge ao supervisor), detecção P1 em tempo real, redação de PII/PIN e confirmação de FCR em [`connect/contact-lens/regras.json`](connect/contact-lens/regras.json). |
| **5** | **Indicadores de supervisão (FCR & TMA)** | Metas e rastreamento (`sd_resolvido_bot`) em [`connect/recursos.yaml`](connect/recursos.yaml), visualização em tempo real no **Painel do Supervisor** em [`landing/index.html`](landing/index.html) e roteiro E2E em [`docs/03-testes-e-evidencias.md`](docs/03-testes-e-evidencias.md). |
| **6** | **Engenharia de apoio (Base de Conhecimento, IaC e DevSecOps)** | 5 runbooks em [`kb/`](kb/) (Amazon Q in Connect), template AWS SAM ([`infra/template.yaml`](infra/template.yaml)), portal web ([`landing/`](landing/)), scanner [`scripts/verificar_segredos.py`](scripts/verificar_segredos.py), governança em [`.agent/`](.agent/rules/padroes-projeto.md) e CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)). |

---

## 4. Estrutura do Repositório

```text
amazon-connect-service-desk-case2/
├── .agent/                             # Regras de engenharia e workflows assistidos por IA
├── .github/                            # Pipeline CI (Ruff, Mypy, Zero-Leak, Pytest >=90%, Gitleaks) e Dependabot
├── CHANGELOG.md                        # Histórico de versões (SemVer)
├── CONTRIBUTING.md                     # Guia de contribuição e padrões do repositório
├── README.md / README.en.md            # Documentação principal (pt-BR e inglês)
├── SECURITY.md                         # Política DevSecOps Zero-Leak
├── api/index.py                        # Entrypoint HTTP serverless da Vercel (estáticos + /api/config + /api/lex)
├── connect/
│   ├── cases/template-chamado.json     # Template de campos do Amazon Connect Cases
│   ├── contact-lens/regras.json        # Regras de transcrição, redação PII e análise de sentimento
│   ├── flows/                          # 4 Contact Flows (schema 2019-10-30 com layout visual)
│   └── recursos.yaml                   # Filas, horário comercial, routing profile e metas FCR/TMA
├── data/
│   ├── schema/service_desk.schema.json # Contrato JSON Schema Draft 2020-12
│   └── service_desk.json               # Dataset simulado (30 colaboradores, 8 filiais, 12 itens HW, incidentes)
├── docs/
│   ├── assets/                         # Banner do header e diagrama SVG da arquitetura AWS
│   ├── img/                            # Capturas sanitizadas do console AWS, CCP e Portal
│   ├── adr/                            # Architecture Decision Records (ADR-001 a ADR-005)
│   ├── 01-arquitetura.md               # Arquitetura detalhada, contrato sd_* e guardrails
│   ├── 02-passo-a-passo.md             # Guia histórico de provisionamento AWS + teardown FinOps
│   └── 03-testes-e-evidencias.md       # Roteiro de testes E2E (CT-01 a CT-14) e evidências
├── infra/template.yaml                 # Template AWS SAM (Lambda Python 3.12 arm64, IAM least privilege, Logs 7d)
├── kb/                                 # 5 artigos operacionais (KB-001 a KB-005) para Amazon Q in Connect
├── lambda/sd_fulfillment/              # Backend Python 3.12 (stdlib + boto3, zero deps externas)
├── landing/                            # Portal Web (Portal do Colaborador + Painel do Supervisor)
├── lex/                                # Definição do bot pt_BR e tipos de slots
├── scripts/                            # Automação DevSecOps, empacotamento e servidor local
├── tests/                              # Suíte Pytest com cobertura mínima de 90% exigida no CI
└── vercel.json                         # Headers de segurança, CSP restrita a 'self' e saída estática
```

---

## 5. Como Executar e Testar no Laboratório Local

### Pré-requisitos
- Python 3.12+

### Passo a passo

```bash
# 1. Criar ambiente virtual e instalar dependências de desenvolvimento
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
pre-commit install

# 2. Executar lint, tipagem estática, auditoria Zero-Leak, validações e testes
ruff check .
mypy lambda/sd_fulfillment scripts api
python scripts/verificar_segredos.py
python scripts/validar_dataset.py
python scripts/validar_flows.py
pytest

# 3. Subir o Laboratório Local (Portal Web + Backend Lambda em modo simulação)
python scripts/servir_local.py --porta 8080
```

Acesse **[http://localhost:8080](http://localhost:8080)** para explorar os fluxos implementados:
1. No **Portal do Colaborador**, teste **`Esqueci minha senha`** (`PasswordReset` — matrícula `NT1001`, PIN `4821`), **`Sem internet / VPN`** (`NetworkIssue` — matrícula `NT1011`) e **`Solicitar equipamento`** (`HardwareRequest` — matrícula `NT1001`).
2. Observe os chamados criados em **Minhas Solicitações** com protocolo, categoria, prioridade e fila de destino.
3. Alterne para o **Painel do Supervisor** no topo da barra de navegação para acompanhar os indicadores simulados de **FCR (%)**, **TMA**, **Roteamento por Equipe** e **Transcrição & Sentimento** — ou clique em **`Simular fila de atendimentos`** para executar os 6 cenários em sequência.

---

## 6. Evidências do Laboratório (AWS Sandbox + Portal)

> Capturas obtidas durante os testes em conta sandbox da AWS (`us-east-1`), integrando o portal web, o Amazon Lex V2, a Lambda Python, chamadas WebRTC e o recebimento no Contact Control Panel (CCP):

| Portal do Colaborador (`Atendimento Online`) | Painel do Supervisor (`FCR` & `TMA`) |
|---|---|
| ![Portal do Colaborador Online](docs/img/01-portal-colaborador-online.png) | ![Painel do Supervisor](docs/img/02-painel-supervisor-fcr-tma.png) |

| Transbordo no Lab (Widget → CCP) | Chamada de Voz WebRTC (`Web Calling`) |
|---|---|
| ![CCP ao vivo](docs/img/06-ccp-transbordo-ao-vivo.png) | ![Chamada WebRTC ativa](docs/img/07-widget-chamada-voz-webrtc.png) |

| Intenções no Amazon Lex V2 | Filas Segmentadas no Connect |
|---|---|
| ![Lex V2 Intents](docs/img/03-lex-v2-intents.png) | ![Filas no Amazon Connect](docs/img/04-connect-filas-roteamento.png) |

> **Nota sobre as capturas:** o aviso *"Serviço Indisponível"* no portal das capturas 05–08 é esperado. Naquela sessão, o portal estático foi isolado para testar somente o Communications Widget real do Amazon Connect, sem o backend local. No modo simulação atual, o assistente integrado responde via `/api/lex`.

Veja todas as 9 capturas do laboratório em **[docs/03-testes-e-evidencias.md](docs/03-testes-e-evidencias.md#5-galeria-de-evidências-do-laboratório-aws-sandbox-ccp-e-portal)**.

---

## 7. Modo Simulação, Limitações e Próximos Passos

**Modo simulação (travado em código):** a AWS foi descomissionada. O build (`scripts/injetar_widget.py`) usa sempre o snippet com placeholders, a menos que `SD_MODO_AWS=true` seja definido de forma explícita (uso histórico). O simulador força `CASES_DRY_RUN=true`, e a CSP em [`vercel.json`](vercel.json) só permite `'self'`. Esses pontos são cobertos por testes automatizados.

**O que eu faria em produção:**
- **IaC completa:** hoje só a Lambda está em SAM; Connect, Lex, filas e flows foram criados no console. O próximo passo é CDK ou Terraform, incluindo o empacotamento do dataset no `sam build`.
- **Persistência e identidade:** trocar o dataset estático por DynamoDB ou Aurora e autenticar o widget com JWT e SSO (IAM Identity Center).
- **Observabilidade:** métricas customizadas, X-Ray, alarmes de erro e latência da Lambda e dashboards de FCR/TMA com dados reais.
- **Testes de carga e custo:** estimar o custo por contato (Connect, Lex, Lambda) e validar a concorrência antes de ir ao ar.
- **Governança:** WAF e rate limit na borda, em vez de uma cota FinOps no navegador.

---

## 8. Documentação Complementar

- **[docs/01-arquitetura.md](docs/01-arquitetura.md)** — Contrato de atributos `sd_*`, matriz ITIL e guardrails.
- **[docs/02-passo-a-passo.md](docs/02-passo-a-passo.md)** — Guia histórico de provisionamento na AWS (`S3` → `Lambda` → `Lex V2` → `Connect` → `Vercel`) e teardown FinOps.
- **[docs/03-testes-e-evidencias.md](docs/03-testes-e-evidencias.md)** — Casos de teste ponta a ponta (`CT-01` a `CT-14`) e galeria de evidências.
- **[SECURITY.md](SECURITY.md)** — Política DevSecOps Zero-Leak.
- **[CONTRIBUTING.md](CONTRIBUTING.md)** · **[CHANGELOG.md](CHANGELOG.md)** — Padrões de contribuição e histórico de releases.
- **ADRs (Decisões Arquiteturais):** [ADR-001 Zero-Leak](docs/adr/ADR-001-politica-zero-leak.md) · [ADR-002 Nomenclatura e Roteamento](docs/adr/ADR-002-nomenclatura-e-roteamento.md) · [ADR-003 Lambda Zero-Deps e Idempotência](docs/adr/ADR-003-lambda-zero-deps-e-idempotencia.md) · [ADR-004 Guardrails e Zero-PII](docs/adr/ADR-004-guardrails-deterministicos-e-zero-pii.md) · [ADR-005 FinOps e Fonte Única](docs/adr/ADR-005-finops-widget-e-fonte-unica-de-verdade.md).

---

## 9. Licença

Distribuído sob a licença [MIT](LICENSE).
