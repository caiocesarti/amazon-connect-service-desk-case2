"""Testes unitários do injetor FinOps do widget e da configuração Vercel CSP (F5)."""

from __future__ import annotations

import base64
import json
import shutil
from pathlib import Path

import pytest

import injetar_widget as iw


def test_build_landing_padrao_usa_fallback_example(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    copia_landing = tmp_path / "landing"
    shutil.copytree(
        iw.PASTA_LANDING_PADRAO,
        copia_landing,
        ignore=shutil.ignore_patterns("dist", "widget-snippet.local.html"),
    )
    dist = tmp_path / "dist"
    assert (
        iw.main(
            [
                "--landing",
                str(copia_landing),
                "--dist",
                str(dist),
                "--max-interacoes",
                "4",
            ]
        )
        == 0
    )
    saida = capsys.readouterr().out
    assert "simulacao:widget-snippet.example.html" in saida

    loader = (dist / "assets" / "js" / "widget-loader.js").read_text(encoding="utf-8")
    assert 'Number("4")' in loader
    assert "__SD_WIDGET_SNIPPET_B64__" not in loader
    assert "navigator.webdriver" in loader
    assert "localStorage" in loader


def test_precedencia_env_e_arquivo_local(tmp_path: Path) -> None:
    copia_landing = tmp_path / "landing"
    shutil.copytree(iw.PASTA_LANDING_PADRAO, copia_landing, ignore=shutil.ignore_patterns("dist"))

    # 1. Arquivo local vence o example.html
    arq_local = copia_landing / "widget-snippet.local.html"
    arq_local.write_text("<script>/* snippet-local-teste */</script>", encoding="utf-8")
    dist_local = tmp_path / "dist_local"
    info_local = iw.gerar_build_landing(copia_landing, dist_local, modo_aws=True)
    assert info_local["origem_snippet"] == "arquivo:widget-snippet.local.html"

    loader_local = (dist_local / "assets" / "js" / "widget-loader.js").read_text(encoding="utf-8")
    b64_local = base64.b64encode(b"<script>/* snippet-local-teste */</script>").decode("ascii")
    assert b64_local in loader_local

    # 2. Variável de ambiente vence o arquivo local
    dist_env = tmp_path / "dist_env"
    info_env = iw.gerar_build_landing(
        copia_landing, dist_env, env_snippet="<script>/* snippet-env */</script>", modo_aws=True
    )
    assert info_env["origem_snippet"] == "env:CONNECT_WIDGET_SNIPPET"


def test_erro_quando_landing_incompleta(tmp_path: Path) -> None:
    vazia = tmp_path / "vazia"
    vazia.mkdir()
    assert iw.main(["--landing", str(vazia), "--dist", str(tmp_path / "out")]) == 2

    with pytest.raises(FileNotFoundError):
        iw.resolver_snippet(vazia)


def test_modo_simulacao_ignora_snippet_real_de_env_e_arquivo_local(tmp_path: Path) -> None:
    copia_landing = tmp_path / "landing"
    shutil.copytree(iw.PASTA_LANDING_PADRAO, copia_landing, ignore=shutil.ignore_patterns("dist"))
    (copia_landing / "widget-snippet.local.html").write_text("<script>REAL-LOCAL</script>")
    dist = tmp_path / "dist"
    info = iw.gerar_build_landing(
        copia_landing, dist, env_snippet="<script>REAL-ENV</script>", modo_aws=False
    )
    assert info["origem_snippet"] == "simulacao:widget-snippet.example.html"
    loader = (dist / "assets" / "js" / "widget-loader.js").read_text(encoding="utf-8")
    for real in (b"REAL-LOCAL", b"REAL-ENV"):
        assert base64.b64encode(real).decode("ascii")[:8] not in loader
    assert "<WIDGET_ID>" in base64.b64decode(
        loader.split('SNIPPET_BASE64 = "')[1].split('"')[0]
    ).decode("utf-8")


def test_modo_aws_so_habilita_com_flag_explicita(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SD_MODO_AWS", raising=False)
    assert iw.modo_aws_habilitado() is False
    monkeypatch.setenv("SD_MODO_AWS", "true")
    assert iw.modo_aws_habilitado() is True
    assert iw.modo_aws_habilitado("0") is False


def test_vercel_json_csp_restrita_a_self_no_modo_simulacao() -> None:
    arq_vercel = iw.RAIZ_PADRAO / "vercel.json"
    dados = json.loads(arq_vercel.read_text(encoding="utf-8"))
    assert dados["outputDirectory"] == "landing/dist"

    headers_map = {h["key"]: h["value"] for h in dados["headers"][0]["headers"]}
    csp = headers_map["Content-Security-Policy"]
    for dominio_proibido in ("amazonaws.com", "my.connect.aws", "chime.aws", "cloudfront.net"):
        assert dominio_proibido not in csp
    assert "connect-src 'self';" in csp
    assert "frame-ancestors 'none'" in csp
    assert headers_map["Permissions-Policy"].startswith("microphone=()")
