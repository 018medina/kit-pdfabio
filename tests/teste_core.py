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

    print(f"OK juntar: {core.formatar_tamanho(r.tamanho_original)} -> {core.formatar_tamanho(r.tamanho_final)}")
    testar_imagens_para_pdf()
    testar_pdf_para_imagens()
    testar_intervalos()


def testar_imagens_para_pdf():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        # foto "deitada" com marcação EXIF de rotação (como as de celular)
        foto = Image.effect_noise((1200, 800), 50).convert("RGB")
        exif = Image.Exif()
        exif[0x0112] = 6  # girar 90°
        foto.save(tmp / "foto.jpg", "JPEG", quality=90, exif=exif)
        # print com transparência
        Image.new("RGBA", (800, 600), (0, 128, 0, 120)).save(tmp / "print.png")
        r = core.imagens_para_pdf([tmp / "foto.jpg", tmp / "print.png"], tmp / "imgs.pdf", pagina="a4", limite_mb=1)
        assert r.paginas == 2 and r.atingiu_limite, r
        with pymupdf.open(tmp / "imgs.pdf") as doc:
            p1, p2 = doc[0].rect, doc[1].rect
            assert p1.height > p1.width, "a foto com EXIF deveria virar página em pé"
            assert p2.width > p2.height, "o print deitado deveria virar página deitada"
        r2 = core.imagens_para_pdf([tmp / "print.png"], tmp / "img2.pdf", pagina="imagem")
        with pymupdf.open(tmp / "img2.pdf") as doc:
            assert abs(doc[0].rect.width / doc[0].rect.height - 800 / 600) < 0.01
    print("OK imagens -> PDF")


def testar_pdf_para_imagens():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        criar_pdf(tmp / "doc.pdf", 3)
        saida = tmp / "saida"
        saida.mkdir()
        r = core.pdf_para_imagens(tmp / "doc.pdf", saida, [0, 2], formato="png", dpi=72)
        nomes = sorted(p.name for p in r.arquivos)
        assert nomes == ["doc_p01.png", "doc_p03.png"], nomes
        r = core.pdf_para_imagens(tmp / "doc.pdf", saida, [0], formato="jpg", dpi=72)
        assert r.arquivos[0].name == "doc_p01.jpg"
        r = core.pdf_para_imagens(tmp / "doc.pdf", saida, [0], formato="png", dpi=72)
        assert r.arquivos[0].name == "doc_p01 (2).png", "não pode sobrescrever"
        with core.abrir_pdf(tmp / "doc.pdf") as doc:
            assert core.miniatura(doc, 0, 100).width == 100
    print("OK PDF -> imagens")


def testar_intervalos():
    assert core.ler_intervalo("1-3, 5", 6) == [0, 1, 2, 4]
    assert core.ler_intervalo("5-3", 6) == [2, 3, 4]
    assert core.escrever_intervalo([0, 1, 2, 4]) == "1-3, 5"
    for ruim in ("0", "7", "a", ""):
        try:
            core.ler_intervalo(ruim, 6)
        except core.ErroPDF:
            pass
        else:
            raise AssertionError(f"deveria recusar {ruim!r}")
    print("OK intervalos")


if __name__ == "__main__":
    main()
