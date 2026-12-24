# Contribuindo

Este é um laboratório de estudo e portfólio. Sugestões e correções são bem-vindas via issue ou pull request.

## Ambiente

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
pre-commit install
```

## Antes de abrir um PR

Rode o mesmo checklist do CI:

```bash
ruff check .
mypy lambda/sd_fulfillment scripts api
python scripts/verificar_segredos.py
python scripts/validar_dataset.py
python scripts/validar_flows.py
pytest
```

## Regras do projeto

- Código, documentação e commits em **português (BR)**; mensagens no formato `tipo(escopo): descrição` (ex.: `fix(api): ...`).
- A Lambda (`lambda/sd_fulfillment/`) usa só a stdlib e o `boto3` do runtime. Não adicione dependências externas.
- Toda alteração de fila exige mudar em conjunto a Lambda, `connect/recursos.yaml` e `connect/flows/SD-Transbordo-N1.json` (ver [ADR-002](docs/adr/ADR-002-nomenclatura-e-roteamento.md)).
- **Zero-Leak:** nunca versione Account ID, ARNs, credenciais, aliases ou IDs de widget reais. Use os placeholders de [SECURITY.md](SECURITY.md).
- Mantenha a cobertura de testes em 90% ou mais e mantenha `README.md` e `README.en.md` sincronizados.
- O repositório roda em modo simulação; não reative o widget real nem desative `CASES_DRY_RUN` na demo pública.
