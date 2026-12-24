# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e versionamento [SemVer](https://semver.org/lang/pt-BR/).

## [1.1.0] - 2026-12-23

### Adicionado
- Modo simulação travado em código: o build da landing usa sempre o snippet com placeholders, salvo `SD_MODO_AWS=true`.
- Validação estrutural do evento Lex em `POST /api/lex` e resposta `500` genérica para falhas internas.
- Dependabot, `CONTRIBUTING.md`, este `CHANGELOG.md` e a seção "Avaliação Rápida" nos READMEs.
- Seção "Modo Simulação, Limitações e Próximos Passos" e banner de guia histórico em `docs/02`.

### Alterado
- CSP restrita a `'self'` e microfone desativado em `vercel.json`.
- `servir_local.py` força `CASES_DRY_RUN=true`.
- O botão "Abrir widget" do portal virou link para as evidências da AWS.
- O CI não injeta mais `CONNECT_WIDGET_SNIPPET` nos artifacts públicos.

## [1.0.0] - 2026-12-23

### Adicionado
- Laboratório de Service Desk omnichannel validado na AWS (Amazon Connect, Lex V2, Lambda Python 3.12, Connect Cases e Contact Lens), 4 Contact Flows, 5 filas, 5 runbooks e 5 ADRs.
- Scanner Zero-Leak, CI com Gitleaks e suíte de testes com cobertura mínima de 90%.
- Demo na Vercel com backend Lambda real via `/api/lex`.

> A infraestrutura AWS da versão 1.0.0 foi descomissionada após a validação.
