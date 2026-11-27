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
    try:
        destino.write_bytes(melhor)
    except PermissionError:
        raise ErroPDF(
            f'Sem permissão para salvar em "{destino}".\n'
            "Se o arquivo estiver aberto em outro programa, feche-o e tente de novo."
        )
    except OSError as e:
        raise ErroPDF(f"Não foi possível salvar o arquivo:\n{e}")

    progresso(1.0, "Pronto!")
    return Resultado(
        destino=destino,
        paginas=paginas,
        tamanho_original=tamanho_original,
        tamanho_final=len(melhor),
        atingiu_limite=limite_bytes is None or len(melhor) <= limite_bytes,
        reduziu_qualidade=melhor_nivel is not None,
    )
