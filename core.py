"""
Núcleo do programa: juntar, reduzir, limpar e proteger PDFs.

Tudo acontece em memória. Nenhum arquivo temporário é gravado em disco:
o único arquivo criado é o PDF final, no local escolhido pelo usuário.
"""
from __future__ import annotations

import pathlib
from dataclasses import dataclass
from typing import Callable, Optional, Sequence

import pymupdf

# Níveis de redução, do mais leve ao mais forte: (dpi das imagens, qualidade JPEG).
# O nível "None" só reorganiza o arquivo, sem mexer na qualidade das imagens.
NIVEIS: list[Optional[tuple[int, int]]] = [
    None,
    (200, 80),
    (150, 75),
    (120, 65),
    (100, 55),
    (85, 50),
    (72, 45),
    (60, 40),
]

Progresso = Callable[[float, str], None]


class ErroPDF(Exception):
    """Erro com mensagem pronta para mostrar ao usuário."""


@dataclass
class Resultado:
    destino: pathlib.Path
    paginas: int
    tamanho_original: int  # soma dos arquivos de entrada, em bytes
    tamanho_final: int
    atingiu_limite: bool
    reduziu_qualidade: bool


def formatar_tamanho(n_bytes: int) -> str:
    mb = n_bytes / (1024 * 1024)
    if mb >= 1:
        return f"{mb:.1f} MB".replace(".", ",")
    return f"{max(1, round(n_bytes / 1024))} KB"


def _abrir(caminho: pathlib.Path) -> pymupdf.Document:
    try:
        doc = pymupdf.open(caminho)
    except Exception:
        raise ErroPDF(
            f'Não foi possível abrir "{caminho.name}".\n'
            "O arquivo pode estar corrompido ou não ser um PDF."
        )
    if doc.needs_pass:
        doc.close()
        raise ErroPDF(
            f'"{caminho.name}" está protegido por senha.\n'
            "Abra-o, remova a senha e tente de novo."
        )
    if not doc.is_pdf:
        doc.close()
        raise ErroPDF(f'"{caminho.name}" não é um arquivo PDF.')
    return doc


def _juntar(caminhos: Sequence[pathlib.Path], progresso: Progresso) -> tuple[bytes, int]:
    unido = pymupdf.open()
    total = len(caminhos)
    for i, caminho in enumerate(caminhos, start=1):
        progresso(0.30 * (i - 1) / total, f"Lendo arquivo {i} de {total}: {caminho.name}")
        with _abrir(caminho) as origem:
            unido.insert_pdf(origem)
    paginas = unido.page_count
    dados = unido.tobytes(garbage=3, deflate=True)
    unido.close()
    return dados, paginas


def _gerar_versao(
    dados: bytes,
    nivel: Optional[tuple[int, int]],
    remover_metadados: bool,
    senha: Optional[str],
) -> bytes:
    doc = pymupdf.open(stream=dados, filetype="pdf")
    try:
        if nivel is not None:
            dpi, qualidade = nivel
            doc.rewrite_images(dpi_threshold=dpi + 10, dpi_target=dpi, quality=qualidade)
        if remover_metadados:
            doc.set_metadata({})
            doc.del_xml_metadata()
        opcoes = dict(garbage=4, deflate=True, clean=True)
        if remover_metadados:
            opcoes["preserve_metadata"] = 0
        if senha:
            opcoes.update(
                encryption=pymupdf.PDF_ENCRYPT_AES_256,
                user_pw=senha,
                owner_pw=senha,
                permissions=-1,  # quem tem a senha pode fazer tudo
            )
        return doc.tobytes(**opcoes)
    finally:
        doc.close()


def processar(
    caminhos: Sequence[str | pathlib.Path],
    destino: str | pathlib.Path,
    limite_mb: Optional[float] = 5.0,
    remover_metadados: bool = True,
    senha: Optional[str] = None,
    progresso: Progresso = lambda _f, _m: None,
) -> Resultado:
    """
    Junta os PDFs na ordem recebida e salva em `destino`.

    Se `limite_mb` for informado, vai reduzindo a qualidade das imagens aos
    poucos e para no primeiro nível que ficar dentro do limite, para não
    perder mais qualidade do que o necessário.
    """
    caminhos = [pathlib.Path(c) for c in caminhos]
    destino = pathlib.Path(destino)

    if not caminhos:
        raise ErroPDF("Adicione pelo menos um arquivo PDF.")
    for c in caminhos:
        if not c.is_file():
            raise ErroPDF(f'O arquivo "{c.name}" não foi encontrado.\nEle pode ter sido movido ou apagado.')
    destino_resolvido = destino.resolve()
    if any(c.resolve() == destino_resolvido for c in caminhos):
        raise ErroPDF(
            "O arquivo final não pode ter o mesmo nome de um dos arquivos da lista.\n"
            "Escolha outro nome para não apagar o original."
        )

    tamanho_original = sum(c.stat().st_size for c in caminhos)
    dados, paginas = _juntar(caminhos, progresso)
    return _finalizar(dados, paginas, tamanho_original, destino, limite_mb, remover_metadados, senha, progresso)


def _finalizar(
    dados: bytes,
    paginas: int,
    tamanho_original: int,
    destino: pathlib.Path,
    limite_mb: Optional[float],
    remover_metadados: bool,
    senha: Optional[str],
    progresso: Progresso,
) -> Resultado:
    """Reduz até caber no limite (se houver), aplica metadados/senha e salva."""
    limite_bytes = int(limite_mb * 1024 * 1024) if limite_mb else None
    niveis = NIVEIS if limite_bytes else NIVEIS[:1]

    melhor: Optional[bytes] = None
    melhor_nivel = None
    for i, nivel in enumerate(niveis):
        if nivel is None:
            msg = "Organizando o arquivo..."
        else:
            msg = f"Reduzindo imagens (tentativa {i} de {len(niveis) - 1})..."
        progresso(0.30 + 0.65 * i / len(niveis), msg)
        try:
            versao = _gerar_versao(dados, nivel, remover_metadados, senha)
        except Exception as e:
            raise ErroPDF(f"Erro ao processar o PDF:\n{e}")
        if melhor is None or len(versao) < len(melhor):
            melhor, melhor_nivel = versao, nivel
        if limite_bytes is None or len(versao) <= limite_bytes:
            break

    progresso(0.97, "Salvando...")
    _gravar(destino, melhor)
    progresso(1.0, "Pronto!")
    return Resultado(
        destino=destino,
        paginas=paginas,
        tamanho_original=tamanho_original,
        tamanho_final=len(melhor),
        atingiu_limite=limite_bytes is None or len(melhor) <= limite_bytes,
        reduziu_qualidade=melhor_nivel is not None,
    )


def _gravar(destino: pathlib.Path, dados: bytes):
    try:
        destino.write_bytes(dados)
    except PermissionError:
        raise ErroPDF(
            f'Sem permissão para salvar em "{destino}".\n'
            "Se o arquivo estiver aberto em outro programa, feche-o e tente de novo."
        )
    except OSError as e:
        raise ErroPDF(f"Não foi possível salvar o arquivo:\n{e}")


# ------------------------------------------------------------ imagem → PDF

EXTENSOES_IMAGEM = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".gif"}
A4 = (595.0, 842.0)  # pontos
MARGEM = 24.0


def ler_imagem(caminho: pathlib.Path):
    """Abre uma imagem já na orientação certa (fotos de celular vêm "deitadas" com marcação EXIF)."""
    from PIL import Image, ImageOps

    if caminho.suffix.lower() == ".heic":
        raise ErroPDF(f'"{caminho.name}" está no formato HEIC (padrão do iPhone).\n'
                      "Converta para JPG antes (no iPhone: Ajustes > Câmera > Formatos > Mais Compatível).")
    try:
        img = Image.open(caminho)
        img = ImageOps.exif_transpose(img)
        img.load()
    except Exception:
        raise ErroPDF(f'Não foi possível abrir a imagem "{caminho.name}".')
    return img


def _imagem_em_bytes(img) -> bytes:
    import io

    from PIL import Image

    if img.mode in ("RGBA", "LA", "P"):
        fundo = Image.new("RGB", img.size, (255, 255, 255))
        rgba = img.convert("RGBA")
        fundo.paste(rgba, mask=rgba.split()[-1])
        img = fundo
    elif img.mode != "RGB":
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=90, optimize=True)
    return buf.getvalue()


def imagens_para_pdf(
    caminhos: Sequence[str | pathlib.Path],
    destino: str | pathlib.Path,
    pagina: str = "a4",
    limite_mb: Optional[float] = None,
    remover_metadados: bool = True,
    senha: Optional[str] = None,
    progresso: Progresso = lambda _f, _m: None,
) -> Resultado:
    """
    Cria um PDF com uma imagem por página, na ordem recebida.

    pagina="a4": cada imagem centralizada numa folha A4 (em pé ou deitada,
    conforme a imagem), com margem. pagina="imagem": a folha tem o formato
    da própria imagem, sem margem.
    """
    caminhos = [pathlib.Path(c) for c in caminhos]
    destino = pathlib.Path(destino)
    if not caminhos:
        raise ErroPDF("Adicione pelo menos uma imagem.")
    for c in caminhos:
        if not c.is_file():
            raise ErroPDF(f'O arquivo "{c.name}" não foi encontrado.\nEle pode ter sido movido ou apagado.')

    doc = pymupdf.open()
    total = len(caminhos)
    for i, caminho in enumerate(caminhos, start=1):
        progresso(0.30 * (i - 1) / total, f"Lendo imagem {i} de {total}: {caminho.name}")
        img = ler_imagem(caminho)
        largura, altura = img.size
        dados = _imagem_em_bytes(img)
        if pagina == "imagem":
            w = A4[0]
            h = w * altura / largura
            folha = doc.new_page(width=w, height=h)
            area = folha.rect
        else:
            w, h = A4 if altura >= largura else (A4[1], A4[0])
            folha = doc.new_page(width=w, height=h)
            area = pymupdf.Rect(MARGEM, MARGEM, w - MARGEM, h - MARGEM)
        folha.insert_image(area, stream=dados, keep_proportion=True)
    pdf = doc.tobytes(garbage=3, deflate=True)
    paginas = doc.page_count
    doc.close()

    tamanho_original = sum(c.stat().st_size for c in caminhos)
    return _finalizar(pdf, paginas, tamanho_original, destino, limite_mb, remover_metadados, senha, progresso)


# ------------------------------------------------------------ PDF → imagem

def abrir_pdf(caminho: str | pathlib.Path) -> pymupdf.Document:
    return _abrir(pathlib.Path(caminho))


def miniatura(doc: pymupdf.Document, indice: int, largura: int = 160):
    """Imagem pequena de uma página (objeto PIL)."""
    from PIL import Image

    pagina = doc[indice]
    escala = largura / pagina.rect.width
    pix = pagina.get_pixmap(matrix=pymupdf.Matrix(escala, escala), alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def ler_intervalo(texto: str, total: int) -> list[int]:
    """Converte "1-3, 5" em [0, 1, 2, 4] (índices). Erros viram mensagens para o usuário."""
    paginas: list[int] = []
    for parte in texto.replace(";", ",").split(","):
        parte = parte.strip()
        if not parte:
            continue
        try:
            if "-" in parte:
                a, b = (int(x) for x in parte.split("-", 1))
            else:
                a = b = int(parte)
        except ValueError:
            raise ErroPDF(f'Não entendi "{parte}". Use números e intervalos, por exemplo: 1-3, 5')
        if a > b:
            a, b = b, a
        if a < 1 or b > total:
            raise ErroPDF(f'O PDF tem {total} páginas. "{parte}" está fora disso.')
        for n in range(a, b + 1):
            if n - 1 not in paginas:
                paginas.append(n - 1)
    if not paginas:
        raise ErroPDF("Escolha pelo menos uma página.")
    return sorted(paginas)


def escrever_intervalo(indices) -> str:
    """O contrário de ler_intervalo: [0, 1, 2, 4] vira "1-3, 5"."""
    nums = sorted(i + 1 for i in indices)
    partes, inicio = [], None
    for k, n in enumerate(nums):
        if inicio is None:
            inicio = n
        if k == len(nums) - 1 or nums[k + 1] != n + 1:
            partes.append(str(inicio) if inicio == n else f"{inicio}-{n}")
            inicio = None
    return ", ".join(partes)


@dataclass
class ResultadoImagens:
    pasta: pathlib.Path
    arquivos: list
    formato: str
    dpi: int
    tamanho_total: int


def pdf_para_imagens(
    caminho: str | pathlib.Path,
    pasta: str | pathlib.Path,
    paginas: Sequence[int],
    formato: str = "png",
    dpi: int = 150,
    progresso: Progresso = lambda _f, _m: None,
) -> ResultadoImagens:
    """Salva cada página escolhida como imagem em `pasta` (nome_p01.png, nome_p02.png...)."""
    caminho, pasta = pathlib.Path(caminho), pathlib.Path(pasta)
    if not pasta.is_dir():
        raise ErroPDF(f'A pasta "{pasta}" não existe.')
    ext = "jpg" if formato == "jpg" else "png"
    salvos, total_bytes = [], 0
    with _abrir(caminho) as doc:
        digitos = max(2, len(str(doc.page_count)))
        for k, i in enumerate(paginas, start=1):
            progresso((k - 1) / len(paginas), f"Convertendo página {i + 1} ({k} de {len(paginas)})...")
            pix = doc[i].get_pixmap(dpi=dpi, alpha=False)
            dados = pix.tobytes(output="jpg", jpg_quality=90) if ext == "jpg" else pix.tobytes(output="png")
            destino = pasta / f"{caminho.stem}_p{i + 1:0{digitos}d}.{ext}"
            n = 2
            while destino.exists():  # nunca sobrescreve
                destino = pasta / f"{caminho.stem}_p{i + 1:0{digitos}d} ({n}).{ext}"
                n += 1
            _gravar(destino, dados)
            salvos.append(destino)
            total_bytes += len(dados)
    progresso(1.0, "Pronto!")
    return ResultadoImagens(pasta=pasta, arquivos=salvos, formato=ext.upper(), dpi=dpi, tamanho_total=total_bytes)
