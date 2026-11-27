"""
Teste rápido do núcleo (roda no GitHub Actions antes de gerar o .exe).

Cria PDFs de exemplo com imagens, junta com limite de tamanho, senha e
remoção de metadados, e confere o resultado.

    python tests/teste_core.py
"""
import io
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import rede  # noqa: E402

rede.bloquear_rede()
assert rede.rede_bloqueada(), "o bloqueio de rede não funcionou"

import pymupdf  # noqa: E402
from PIL import Image  # noqa: E402

import core  # noqa: E402


def criar_pdf(caminho: pathlib.Path, paginas: int):
    doc = pymupdf.open()
    for i in range(paginas):
        pagina = doc.new_page()
        pagina.insert_text((72, 72), f"Página {i + 1}", fontsize=14)
        img = Image.effect_noise((1600, 2200), 60).convert("RGB")
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=92)
        pagina.insert_image(pymupdf.Rect(36, 100, 576, 800), stream=buf.getvalue())
    doc.set_metadata({"author": "Autor Secreto"})
    doc.save(caminho)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        arquivos = []
        for n in range(1, 5):
            p = tmp / f"{n:02d}.pdf"
            criar_pdf(p, 2)
            arquivos.append(p)
        destino = tmp / "saida.pdf"
        limite = 2.0
        r = core.processar(arquivos, destino, limite, remover_metadados=True, senha="teste")

        assert r.paginas == 8, r
        assert r.atingiu_limite and r.tamanho_final <= limite * 1024 * 1024, r
        with pymupdf.open(destino) as doc:
            assert doc.needs_pass, "o PDF deveria pedir senha"
            assert doc.authenticate("teste"), "a senha não abriu o PDF"
            assert doc.page_count == 8
            assert not doc.metadata.get("author"), "metadados não foram apagados"

        try:
            core.processar(arquivos, arquivos[0])
        except core.ErroPDF:
            pass
        else:
            raise AssertionError("deveria impedir sobrescrever um arquivo da lista")

    print(f"OK: {core.formatar_tamanho(r.tamanho_original)} -> {core.formatar_tamanho(r.tamanho_final)}")


if __name__ == "__main__":
    main()
