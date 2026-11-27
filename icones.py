"""
Ícones de traço desenhados em tempo de execução (sem arquivos de imagem).

Cada ícone é definido numa grade de 24x24, como os ícones SVG do mockup,
e desenhado com supersampling para ficar suave em qualquer tamanho.
"""
from __future__ import annotations

import math

import customtkinter as ctk
from PIL import Image, ImageDraw

_ESCALA = 6  # desenha 6x maior e reduz: bordas suaves


def _desenhar(nome: str, cor: str, tamanho: int, traco: float) -> Image.Image:
    lado = tamanho * _ESCALA
    img = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = lado / 24
    w = max(1, round(traco * k))

    def p(x, y):
        return (x * k, y * k)

    def ponto(x, y, r=None):
        r = (r if r is not None else traco / 2) * k
        cx, cy = p(x, y)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=cor)

    def linha(*pts):
        d.line([p(*pt) for pt in pts], fill=cor, width=w, joint="curve")
        for pt in pts:
            ponto(*pt)

    def circulo(cx, cy, r, preencher=False):
        caixa = (*p(cx - r, cy - r), *p(cx + r, cy + r))
        if preencher:
            d.ellipse(caixa, fill=cor)
        else:
            d.ellipse(caixa, outline=cor, width=w)

    if nome == "check":
        linha((5, 12.5), (9.5, 17), (19, 7.5))
    elif nome == "x":
        linha((6, 6), (18, 18))
        linha((18, 6), (6, 18))
    elif nome == "seta":
        linha((5, 12), (19, 12))
        linha((13, 6), (19, 12), (13, 18))
    elif nome == "voltar":
        linha((19, 12), (5, 12))
        linha((11, 6), (5, 12), (11, 18))
    elif nome == "upload":
        linha((12, 15), (12, 4))
        linha((7, 9), (12, 4), (17, 9))
        linha((4, 15), (4, 20), (20, 20), (20, 15))
    elif nome == "escudo":
        linha((12, 3), (20, 6), (20, 12), (17.5, 17), (12, 21), (6.5, 17), (4, 12), (4, 6), (12, 3))
        linha((8.5, 12), (11, 14.5), (15.5, 9.5))
    elif nome == "sol":
        circulo(12, 12, 4)
        for i in range(8):
            a = i * math.pi / 4
            linha((12 + 7.5 * math.cos(a), 12 + 7.5 * math.sin(a)), (12 + 9.5 * math.cos(a), 12 + 9.5 * math.sin(a)))
    elif nome == "lua":
        circulo(12, 12, 8.5, preencher=True)
        cx, cy, r = 17.5, 6.5, 7
        d.ellipse((*p(cx - r, cy - r), *p(cx + r, cy + r)), fill=(0, 0, 0, 0))
    elif nome == "coracao":
        pts = []
        for i in range(0, 361, 6):
            t = math.radians(i)
            x = 16 * math.sin(t) ** 3
            y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            pts.append((12 + x * 0.52, 11.5 - y * 0.52))
        linha(*pts)
    elif nome == "grip":
        for x in (9, 15):
            for y in (6, 12, 18):
                ponto(x, y, 1.6)
    elif nome == "mais":
        linha((12, 5), (12, 19))
        linha((5, 12), (19, 12))
    elif nome == "cadeado":
        d.rounded_rectangle((*p(4, 11), *p(20, 21)), radius=2 * k, outline=cor, width=w)
        d.arc((*p(8, 3), *p(16, 11)), 180, 360, fill=cor, width=w)
        linha((8, 7), (8, 11))
        linha((16, 7), (16, 11))
    elif nome == "pasta":
        linha((3, 7), (3, 19), (21, 19), (21, 9), (12, 9), (10, 6), (3, 6), (3, 7))
    elif nome == "arquivo":
        linha((6, 3), (14, 3), (19, 8), (19, 21), (6, 21), (6, 3))
        linha((14, 3), (14, 8), (19, 8))
    elif nome == "arquivos":
        linha((8, 3), (14, 3), (18, 7), (18, 15), (8, 15), (8, 3))
        linha((4, 7), (4, 21), (15, 21))
    elif nome == "img_pdf":
        d.rounded_rectangle((*p(3, 4), *p(16, 15)), radius=2 * k, outline=cor, width=w)
        circulo(7.5, 8.5, 1.3, preencher=True)
        linha((3.5, 13.5), (7, 10.5), (11, 13.5))
        linha((19, 9), (19, 21), (8, 21))
    elif nome == "pdf_img":
        linha((6, 13), (6, 3), (13, 3), (17, 7), (17, 10))
        d.rounded_rectangle((*p(8, 12), *p(21, 21)), radius=2 * k, outline=cor, width=w)
        circulo(12, 15.5, 1.2, preencher=True)
        linha((8.5, 20), (12, 17.5), (15, 19.5), (17, 18), (20.5, 20))
    elif nome == "tesoura":
        circulo(6, 6, 3)
        circulo(6, 18, 3)
        linha((20, 4), (8.2, 15.8))
        linha((14.5, 14.5), (20, 20))
        linha((8.2, 8.2), (12, 12))
    elif nome == "girar":
        d.arc((*p(4, 4), *p(20, 20)), 0, 300, fill=cor, width=w)
        linha((20, 4), (20, 11), (13, 11))
    elif nome == "lampada":
        linha((9, 18), (15, 18))
        linha((10, 21), (14, 21))
        d.arc((*p(6, 3), *p(18, 15)), 140, 400, fill=cor, width=w)
        linha((8, 13.5), (9.5, 16), (9.5, 18))
        linha((16, 13.5), (14.5, 16), (14.5, 18))
    elif nome == "casa":
        linha((3, 11), (12, 3.5), (21, 11))
        linha((5.5, 9.5), (5.5, 20), (18.5, 20), (18.5, 9.5))
    elif nome == "alerta":
        linha((12, 3), (22, 20), (2, 20), (12, 3))
        linha((12, 9.5), (12, 14))
        ponto(12, 17, 1.3)
    else:
        raise ValueError(nome)

    return img.resize((tamanho * 2, tamanho * 2), Image.LANCZOS)


def _desenhar_interruptor(ligado: bool, trilho: str, bolinha: str) -> Image.Image:
    w, h, m = 40 * _ESCALA, 22 * _ESCALA, 2 * _ESCALA
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=trilho)
    x = w - h + m if ligado else m
    d.ellipse((x, m, x + h - 2 * m, h - m), fill=bolinha)
    return img.resize((80, 44), Image.LANCZOS)


def interruptor(ligado: bool, trilho: tuple[str, str], bolinha: str = "#FFFFFF") -> ctk.CTkImage:
    chave = ("interruptor", ligado, trilho, bolinha)
    if chave not in _cache:
        _cache[chave] = ctk.CTkImage(
            light_image=_desenhar_interruptor(ligado, trilho[0], bolinha),
            dark_image=_desenhar_interruptor(ligado, trilho[1], bolinha),
            size=(40, 22),
        )
    return _cache[chave]


def _desenhar_etapa(estado: str, numero: int, cor_destaque: str, cor_sobre: str, cor_pendente: str,
                    cor_texto_pendente: str, fonte_path: str | None) -> Image.Image:
    from PIL import ImageFont

    lado = 26 * _ESCALA
    img = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if estado == "pendente":
        w = round(1.6 * _ESCALA)
        d.ellipse((w / 2, w / 2, lado - w / 2, lado - w / 2), outline=cor_pendente, width=w)
        cor_num = cor_texto_pendente
    else:
        d.ellipse((0, 0, lado - 1, lado - 1), fill=cor_destaque)
        cor_num = cor_sobre
    if estado == "feita":
        k = lado / 24
        pts = [(7.2 * k, 12.5 * k), (10.5 * k, 15.8 * k), (16.8 * k, 9.2 * k)]
        largura = round(2.6 * k)
        d.line(pts, fill=cor_num, width=largura, joint="curve")
        for x, y in (pts[0], pts[-1]):
            r = largura / 2
            d.ellipse((x - r, y - r, x + r, y + r), fill=cor_num)
    else:
        try:
            fonte = ImageFont.truetype(fonte_path, 13 * _ESCALA) if fonte_path else ImageFont.load_default(13 * _ESCALA)
        except Exception:
            fonte = ImageFont.load_default(13 * _ESCALA)
        d.text((lado / 2, lado / 2), str(numero), fill=cor_num, font=fonte, anchor="mm")
    return img.resize((52, 52), Image.LANCZOS)


def circulo_etapa(estado: str, numero: int, destaque, sobre, pendente, texto_pendente, fonte_path=None) -> ctk.CTkImage:
    chave = ("etapa", estado, numero, destaque, sobre, pendente, texto_pendente)
    if chave not in _cache:
        imgs = [_desenhar_etapa(estado, numero, destaque[i], sobre[i], pendente[i], texto_pendente[i], fonte_path) for i in (0, 1)]
        _cache[chave] = ctk.CTkImage(light_image=imgs[0], dark_image=imgs[1], size=(26, 26))
    return _cache[chave]


_cache: dict = {}


def icone(nome: str, cor: str | tuple[str, str], tamanho: int = 18, traco: float = 2.0) -> ctk.CTkImage:
    """Ícone para claro/escuro. `cor` pode ser uma cor só ou (cor_claro, cor_escuro)."""
    claro, escuro = (cor, cor) if isinstance(cor, str) else cor
    chave = (nome, claro, escuro, tamanho, traco)
    if chave not in _cache:
        _cache[chave] = ctk.CTkImage(
            light_image=_desenhar(nome, claro, tamanho, traco),
            dark_image=_desenhar(nome, escuro, tamanho, traco),
            size=(tamanho, tamanho),
        )
    return _cache[chave]
