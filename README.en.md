<p align="center">
  <img src="docs/assets/banner-header-service-desk.svg" alt="NuvemTech Service Desk — Cloud Call Center on Amazon Connect" width="100%" />
</p>

<h1 align="center">NuvemTech Service Desk — Amazon Connect</h1>

<p align="center">
  <a href="https://amazon-connect-service-desk-case2.vercel.app/"><img src="https://img.shields.io/badge/Demo-Vercel-10B981?style=for-the-badge&logo=vercel&logoColor=white" alt="Vercel Demo" /></a>
  <a href="https://github.com/caiocesarti/amazon-connect-service-desk-case2/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/caiocesarti/amazon-connect-service-desk-case2/ci.yml?branch=main&style=for-the-badge&label=CI" alt="CI Status" /></a>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/Coverage-%E2%89%A590%25-2EA44F?style=for-the-badge" alt="Minimum 90% Coverage" />
  <img src="https://img.shields.io/badge/License-MIT-3B82F6?style=for-the-badge" alt="MIT License" />
</p>

<p align="center">
  <strong>Language:</strong> <strong>English</strong> · <a href="README.md">Português (BR)</a>
</p>

> **Lab Status (Portfolio / Simulation Mode):**
> Hands-on engineering study and portfolio project for an omnichannel IT Service Desk built with **Amazon Connect**, **Amazon Lex V2**, **AWS Lambda (Python 3.12)**, **Connect Cases**, **Contact Lens**, and **Amazon Q in Connect**.
> - **AWS infrastructure decommissioned (FinOps):** validated end-to-end in a sandbox account (`us-east-1`, evidence in Section 6) and torn down after the study.
> - **What runs live today:** the **[Vercel Demo](https://amazon-connect-service-desk-case2.vercel.app/)** and local server (`scripts/servir_local.py`) run in **code-enforced simulation mode**, invoking the real Lambda `handler.py` via `POST /api/lex` and reading queues, targets, and rules directly from versioned configs via `GET /api/config`.
> - **Not production-ready:** uses a static fictional dataset (*NuvemTech Soluções S.A.* in `data/service_desk.json`), with no persistent database or enterprise SSO.

---

## Quick Review (2 minutes)

**Problem:** an internal IT service desk handling chat and voice must resolve recurring requests fast (password, VPN, hardware) and route the rest to the right team, without exposing sensitive data or coupling code to AWS account IDs.
**Solution:** Amazon Connect + Lex V2 (`pt_BR`, `Camila` neural voice) + a zero-deps Python 3.12 Lambda, with logical-key routing, deterministic pre-business guardrails, and idempotent Connect Cases creation.

| I want to evaluate… | Where | Decision / Highlight |
|---|---|---|
| **Architecture & trade-offs** | [5 ADRs](docs/adr/) *(pt-BR)* | Zero-Leak, logical routing, zero-deps Lambda, guardrails, and FinOps |
| **Lambda backend (stdlib + boto3)** | [`handler.py`](lambda/sd_fulfillment/handler.py), [`guardrails.py`](lambda/sd_fulfillment/guardrails.py), [`casos.py`](lambda/sd_fulfillment/casos.py) | ~23 KB ZIP, guardrails before business logic, Zero-PII, SHA-256 idempotency |
| **Security (DevSecOps)** | [`SECURITY.md`](SECURITY.md), [`verificar_segredos.py`](scripts/verificar_segredos.py), [`vercel.json`](vercel.json) | 4-layer Zero-Leak (pre-commit + CI + Gitleaks + sanitizer) and `'self'` CSP |
| **Contracts & validators** | [`service_desk.schema.json`](data/schema/service_desk.schema.json), [`validar_flows.py`](scripts/validar_flows.py) | JSON Schema Draft 2020-12 and structural Contact Flow validator (`2019-10-30`) |
| **Quality & CI/CD** | [`ci.yml`](.github/workflows/ci.yml), [`dependabot.yml`](.github/dependabot.yml), [`tests/`](tests/) | Strict `ruff` + `mypy`, Pytest with ≥ 90% branch coverage enforced in CI |
| **Live demo (Simulation)** | [amazon-connect-service-desk-case2.vercel.app](https://amazon-connect-service-desk-case2.vercel.app/) | Single source of truth (`/api/config` + `/api/lex`), no duplicated JS rules |
| **Limitations & next steps** | [Section 7](#7-simulation-mode-limitations-and-next-steps) · [`CHANGELOG.md`](CHANGELOG.md) | What is needed for production and version history |

> The [`.agent/`](.agent/rules/padroes-projeto.md) folder holds the engineering standards and verification checklists used with AI assistants in this repository.

---

## 1. AWS Architecture Overview

![AWS Architecture — NuvemTech Service Desk](docs/assets/arquitetura-aws-connect.svg)

---

## 2. Conversational Flow & Routing Decision

```mermaid
sequenceDiagram
    autonumber
    actor Emp as Employee
    participant Flow as Connect Flow
    participant Lex as Lex V2 (pt-BR)
    participant Lambda as Python Lambda
    participant Cases as Connect Cases
    participant Queues as SD-* Queues
    participant Lens as Contact Lens

    Emp->>Flow: Starts web chat or WebRTC voice
    Flow->>Lex: Routes turn (Camila neural voice)
    Lex->>Lambda: Invokes fulfillment (intent + slots)
    Lambda->>Lambda: Guardrails (CSIRT P1, Injection, PII)
    alt Missing required slot
        Lambda-->>Lex: ElicitSlot (Employee ID or PIN)
        Lex-->>Emp: Requests missing value
        Emp->>Lex: Provides NTxxxx ID / 4-digit PIN
        Lex->>Lambda: Re-submits validated turn
    end
    Lambda->>Cases: Creates idempotent case (P1–P4)
    Lambda-->>Flow: Returns sd_* attributes (queue, protocol, FCR)
    alt Resolved by Bot (FCR)
        Flow-->>Emp: Delivers protocol and confirmation
    else Handoff to Specialist
        Flow->>Queues: Routes via logical key + Whisper
        Queues-->>Emp: Connects to agent in CCP
    end
    Flow->>Lens: Transcribes (PII redacted), scores sentiment & FCR/AHT
```

### Routing Decision Tree

```mermaid
flowchart LR
    Start["Contact<br/>(Chat / Voice)"] --> Guardrail{"CSIRT P1<br/>or VIP?"}
    Guardrail -- "Yes" --> QueueP1["SD-Fila-Prioritaria-P1<br/>(Priority P1)"]
    Guardrail -- "No" --> Lex{"Lex V2<br/>Intent"}
    Lex -- "PasswordReset" --> QueueSec["SD-Fila-Seguranca<br/>(AD / SSO / MFA)"]
    Lex -- "NetworkIssue" --> QueueNet["SD-Fila-Redes<br/>(VPN / Wi-Fi / MPLS)"]
    Lex -- "HardwareRequest" --> QueueHw["SD-Fila-Hardware<br/>(Equipment)"]
    Lex -- "Agent / Fallback" --> QueueN1["SD-Fila-Geral-N1<br/>(Tier 1 Support)"]
```

---

## 3. Architecture Components & Code Mapping

| # | Capability | Implementation in Repository |
|---|---|---|
| **1** | **Omnichannel conversational support (Amazon Connect + Lex V2)** | Contact Flow [`SD-Entrada-Principal.json`](connect/flows/SD-Entrada-Principal.json) integrated with [`lex/bot-export.json`](lex/bot-export.json) (`pt_BR`, neural voice `Camila`, 6 intents, custom slot types in [`lex/slot-types.json`](lex/slot-types.json)), and bundler [`scripts/gerar_pacote_lex.py`](scripts/gerar_pacote_lex.py). |
| **2** | **Automated routing decoupled via logical keys** | 5 queues in [`connect/recursos.yaml`](connect/recursos.yaml) (`SD-Fila-Seguranca`, `SD-Fila-Redes`, `SD-Fila-Hardware`, `SD-Fila-Geral-N1`, `SD-Fila-Prioritaria-P1`), routing engine in [`lambda/sd_fulfillment/chamados.py`](lambda/sd_fulfillment/chamados.py), and contextual transfer via [`SD-Transbordo-N1.json`](connect/flows/SD-Transbordo-N1.json) + [`SD-Sussurro-Agente.json`](connect/flows/SD-Sussurro-Agente.json). |
| **3** | **Idempotent ticket creation (Connect Cases + ITIL)** | Adapter [`lambda/sd_fulfillment/casos.py`](lambda/sd_fulfillment/casos.py) with ITIL priority matrix (`P1`–`P4`), SHA-256 `clientToken`, and schema [`connect/cases/template-chamado.json`](connect/cases/template-chamado.json). |
| **4** | **Quality, PII redaction, and sentiment analysis (Contact Lens)** | Negative-sentiment rules (EventBridge supervisor alert), real-time P1 detection, PII/PIN redaction, and FCR confirmation rules in [`connect/contact-lens/regras.json`](connect/contact-lens/regras.json). |
| **5** | **Supervisor KPIs (FCR & AHT)** | Targets and bot containment tracking (`sd_resolvido_bot`) in [`connect/recursos.yaml`](connect/recursos.yaml), live visualization in the **Supervisor Dashboard** ([`landing/index.html`](landing/index.html)), and E2E playbook in [`docs/03-testes-e-evidencias.md`](docs/03-testes-e-evidencias.md). |
| **6** | **Supporting engineering (Knowledge Base, IaC & DevSecOps)** | 5 operational runbooks in [`kb/`](kb/) (Amazon Q in Connect), AWS SAM template ([`infra/template.yaml`](infra/template.yaml)), web portal ([`landing/`](landing/)), scanner [`scripts/verificar_segredos.py`](scripts/verificar_segredos.py), AI engineering rules in [`.agent/`](.agent/rules/padroes-projeto.md), and CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)). |

---

## 4. Repository Structure

```text
amazon-connect-service-desk-case2/
├── .agent/                             # AI-assisted engineering rules & workflows
├── .github/                            # CI Pipeline (Ruff, Mypy, Zero-Leak, Pytest >=90%, Gitleaks) & Dependabot
├── CHANGELOG.md                        # Version history (SemVer)
├── CONTRIBUTING.md                     # Contribution guide & repository standards
├── README.md / README.en.md            # Project documentation (pt-BR and English)
├── SECURITY.md                         # DevSecOps Zero-Leak security policy
├── api/index.py                        # Vercel serverless HTTP entrypoint (static UI + /api/config + /api/lex)
├── connect/
│   ├── cases/template-chamado.json     # Amazon Connect Cases custom field schema
│   ├── contact-lens/regras.json        # Transcription, PII redaction, and sentiment alerting rules
│   ├── flows/                          # 4 Contact Flows (schema 2019-10-30 with visual coordinates)
│   └── recursos.yaml                   # Queues, business hours, routing profile, and FCR/AHT targets
├── data/
│   ├── schema/service_desk.schema.json # JSON Schema Draft 2020-12 contract
│   └── service_desk.json               # Simulated dataset (30 employees, 8 branches, 12 HW items, incidents)
├── docs/
│   ├── assets/                         # Header SVG banner and AWS architecture diagram
│   ├── img/                            # Sanitized screenshots from AWS Console, CCP, and Web Portal
│   ├── adr/                            # Architecture Decision Records (ADR-001 to ADR-005)
│   ├── 01-arquitetura.md               # Detailed architecture, sd_* contract, and guardrails (pt-BR)
│   ├── 02-passo-a-passo.md             # Historical AWS + Vercel provisioning & FinOps teardown guide (pt-BR)
│   └── 03-testes-e-evidencias.md       # E2E test scenarios (CT-01 to CT-14) and evidence gallery (pt-BR)
├── infra/template.yaml                 # AWS SAM template (Python 3.12 arm64 Lambda, least-privilege IAM, 7d logs)
├── kb/                                 # 5 operational articles (KB-001 to KB-005) for Amazon Q in Connect
├── lambda/sd_fulfillment/              # Python 3.12 backend (stdlib + boto3, zero external dependencies)
├── landing/                            # Web Portal (Employee Portal + Supervisor Dashboard)
├── lex/                                # Lex V2 pt_BR bot definition and slot types
├── scripts/                            # DevSecOps automation, packaging, and local lab server
├── tests/                              # Pytest suite with 90% minimum coverage enforced in CI
└── vercel.json                         # Security headers, strict 'self' CSP, and static build
```

---

## 5. Running and Testing Locally

### Prerequisites
- Python 3.12+

### Step-by-Step

```bash
# 1. Create virtual environment and install dev dependencies
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
pre-commit install

# 2. Run linter, static typing, Zero-Leak audit, validators, and unit tests
ruff check .
mypy lambda/sd_fulfillment scripts api
python scripts/verificar_segredos.py
python scripts/validar_dataset.py
python scripts/validar_flows.py
pytest

# 3. Start the Local Lab (Web Portal + Python Lambda backend in simulation mode)
python scripts/servir_local.py --porta 8080
```

Open **[http://localhost:8080](http://localhost:8080)** to explore the implemented flows (UI in Portuguese):
1. In the **Portal do Colaborador** (*Employee Portal*), test **`Esqueci minha senha`** (`PasswordReset` — ID `NT1001`, PIN `4821`), **`Sem internet / VPN`** (`NetworkIssue` — ID `NT1011`), and **`Solicitar equipamento`** (`HardwareRequest` — ID `NT1001`).
2. Watch sample tickets appear under **Minhas Solicitações** (*My Requests*) with protocol, category, priority, and target queue.
3. Switch to **Painel do Supervisor** (*Supervisor Dashboard*) in the top navigation bar to monitor simulated **FCR (%)**, **AHT (TMA)**, **Team Routing**, and **Transcription & Sentiment** — or click **`Simular fila de atendimentos`** to run all 6 scenarios sequentially.

---

## 6. Lab Evidence (AWS Sandbox + Portal)

> Screenshots captured during testing in an AWS sandbox account (`us-east-1`), integrating the web portal, Amazon Lex V2, Python Lambda, WebRTC voice calls, and live agent handoff to the Contact Control Panel (CCP):

| Employee Portal (`Atendimento Online`) | Supervisor Dashboard (`FCR` & `AHT`) |
|---|---|
| ![Employee Portal Online](docs/img/01-portal-colaborador-online.png) | ![Supervisor Dashboard](docs/img/02-painel-supervisor-fcr-tma.png) |

| Live Lab Handoff (Widget → CCP) | WebRTC Voice Call (`Web Calling`) |
|---|---|
| ![Live CCP Chat](docs/img/06-ccp-transbordo-ao-vivo.png) | ![Active WebRTC Voice Call](docs/img/07-widget-chamada-voz-webrtc.png) |

| Amazon Lex V2 Intents | Segmented Queues in Connect |
|---|---|
| ![Lex V2 Intents](docs/img/03-lex-v2-intents.png) | ![Amazon Connect Queues](docs/img/04-connect-filas-roteamento.png) |

> **Note on screenshots:** the *"Serviço Indisponível"* badge in captures 05-08 is expected. In that session the static portal was isolated to test only the real Amazon Connect Communications Widget, without the local backend. In the current simulation mode the built-in assistant answers through `/api/lex`.

See all 9 lab screenshots and validated flows in **[docs/03-testes-e-evidencias.md](docs/03-testes-e-evidencias.md#5-galeria-de-evidências-do-laboratório-aws-sandbox-ccp-e-portal)**.

---

## 7. Simulation Mode, Limitations and Next Steps

**Simulation mode (enforced in code):** the AWS lab was decommissioned. The build (`scripts/injetar_widget.py`) always uses the placeholder snippet unless `SD_MODO_AWS=true` is set explicitly (historical use only). The local simulator forces `CASES_DRY_RUN=true`, and the CSP in [`vercel.json`](vercel.json) only allows `'self'`. Automated tests cover all three.

**What I would do for production:**
- **Full IaC:** only the Lambda is in SAM today; Connect, Lex, queues and flows were created in the console. Next step is CDK or Terraform, including packaging the dataset in `sam build`.
- **Persistence and identity:** replace the static dataset with DynamoDB or Aurora, and secure the widget with JWT and SSO (IAM Identity Center).
- **Observability:** custom metrics, X-Ray, Lambda error/latency alarms, and FCR/AHT dashboards on real data.
- **Load and cost testing:** estimate cost per contact (Connect, Lex, Lambda) and validate concurrency before go-live.
- **Governance:** edge WAF and rate limiting instead of a browser-side FinOps quota.

---

## 8. Additional Documentation

- **[docs/01-arquitetura.md](docs/01-arquitetura.md)** — `sd_*` session attribute contract, ITIL matrix, and guardrails *(pt-BR)*.
- **[docs/02-passo-a-passo.md](docs/02-passo-a-passo.md)** — Historical AWS + Vercel provisioning and FinOps teardown guide *(pt-BR)*.
- **[docs/03-testes-e-evidencias.md](docs/03-testes-e-evidencias.md)** — End-to-end test scenarios (`CT-01` to `CT-14`) and evidence gallery *(pt-BR)*.
- **[SECURITY.md](SECURITY.md)** — DevSecOps Zero-Leak policy *(pt-BR)*.
- **[CONTRIBUTING.md](CONTRIBUTING.md)** · **[CHANGELOG.md](CHANGELOG.md)** — Contribution standards and release history *(pt-BR)*.
- **ADRs (Architecture Decision Records, *pt-BR*):** [ADR-001 Zero-Leak](docs/adr/ADR-001-politica-zero-leak.md) · [ADR-002 Naming & Routing](docs/adr/ADR-002-nomenclatura-e-roteamento.md) · [ADR-003 Zero-Deps Lambda & Idempotency](docs/adr/ADR-003-lambda-zero-deps-e-idempotencia.md) · [ADR-004 Deterministic Guardrails & Zero-PII](docs/adr/ADR-004-guardrails-deterministicos-e-zero-pii.md) · [ADR-005 Widget FinOps & Single Source of Truth](docs/adr/ADR-005-finops-widget-e-fonte-unica-de-verdade.md).

---

## 9. License

Distributed under the [MIT](LICENSE) License.
