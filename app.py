"""
Kit PDFábio 3.0: ferramentas de PDF que não usam internet.

Tela inicial com as ferramentas, tema claro/escuro e menu lateral.
Ferramentas: Juntar e reduzir, Imagem → PDF e PDF → Imagem.
"""
import rede

rede.bloquear_rede()  # antes de qualquer outro import

import json
import os
import pathlib
import queue
import subprocess
import sys
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox

import customtkinter as ctk
import pymupdf

import core
import tema as T
from icones import icone, interruptor
from tema import fonte

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD

    _TEM_DND = True
except Exception:
    _TEM_DND = False

NOME_APP = "Kit PDFábio"
VERSAO = "3.0"
AUTOR = "Fábio Medina"
SITE = "https://fabiomedina.com.br"
SITE_TEXTO = "fabiomedina.com.br"

TAMANHOS = ["2 MB", "5 MB", "10 MB", "Outro"]
PAGINA_OPCOES = ["A4", "Tamanho da imagem"]
FORMATOS = ["PNG", "JPG"]
QUALIDADES = ["Tela · 150 dpi", "Impressão · 300 dpi"]
MAX_MINIATURAS = 60

# (id, nome no menu, disponível)
FERRAMENTAS = [
    ("inicio", "Início", True),
    ("juntar", "Juntar e reduzir", True),
    ("img_pdf", "Imagem → PDF", True),
    ("pdf_img", "PDF → Imagem", True),
    ("separar", "Separar páginas", False),
    ("girar", "Girar páginas", False),
]
ROTULO = {"juntar": "JUNTAR E REDUZIR", "img_pdf": "IMAGEM → PDF", "pdf_img": "PDF → IMAGEM"}


# ---------------------------------------------------------------- utilidades

def recurso(*partes: str) -> pathlib.Path:
    """Caminho de um arquivo da pasta assets (funciona também dentro do .exe)."""
    base = getattr(sys, "_MEIPASS", pathlib.Path(__file__).parent)
    return pathlib.Path(base, "assets", *partes)


def carregar_fontes():
    for arq in sorted(recurso("fonts").glob("*.otf")):
        try:
            ctk.FontManager.load_font(str(arq))
        except Exception:
            pass


def _pasta_config(nome: str) -> pathlib.Path:
    base = os.environ.get("APPDATA") or str(pathlib.Path.home() / ".config")
    return pathlib.Path(base) / nome / "config.json"


def ler_config() -> dict:
    for nome in ("KitPDFabio", "JuntarPDFs"):  # JuntarPDFs: versões 2.x
        try:
            return json.loads(_pasta_config(nome).read_text(encoding="utf-8"))
        except Exception:
            continue
    return {}


def salvar_config(dados: dict):
    try:
        arq = _pasta_config("KitPDFabio")
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text(json.dumps(dados), encoding="utf-8")
    except Exception:
        pass


def abrir_no_sistema(caminho: pathlib.Path, selecionar: bool = False):
    try:
        if sys.platform == "win32":
            if selecionar:
                subprocess.run(["explorer", "/select,", str(caminho)])
            else:
                os.startfile(str(caminho))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.run(["open", "-R", str(caminho)] if selecionar else ["open", str(caminho)])
        else:
            subprocess.run(["xdg-open", str(caminho.parent if selecionar else caminho)])
    except Exception as e:
        messagebox.showerror(NOME_APP, f"Não foi possível abrir:\n{e}")


def _plural(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular if n == 1 else plural}"


def _cursor(widget, nome: str):
    try:
        widget.configure(cursor=nome)
    except Exception:
        pass


def _clicavel(widgets, comando, cursor="hand2"):
    for w in widgets:
        w.bind("<Button-1>", lambda _e: comando())
        _cursor(w, cursor)


# ------------------------------------------------------- componentes visuais

class AreaSoltar(ctk.CTkFrame):
    """Área com borda tracejada para soltar arquivos (ou clicar e procurar)."""

    def __init__(self, master, comando, texto: str, altura: int = 64):
        super().__init__(master, fg_color=T.FUNDO, height=altura, corner_radius=0)
        self.pack_propagate(False)
        self.canvas = tk.Canvas(self, highlightthickness=0, bd=0, height=altura)
        self.canvas.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.canvas.bind("<Configure>", lambda _e: self._desenhar())

        miolo = ctk.CTkFrame(self, fg_color=T.SOLTAR_FUNDO, corner_radius=0)
        miolo.place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(miolo, text="", image=icone("upload", T.OK_ICONE, 20), fg_color=T.SOLTAR_FUNDO).pack(side="left", padx=(0, 10))
        ctk.CTkLabel(miolo, text=texto, font=fonte(14), text_color=T.OK_TEXTO, fg_color=T.SOLTAR_FUNDO).pack(side="left")
        ctk.CTkLabel(
            miolo, text="procure no computador", font=ctk.CTkFont(family=T.SEMI, size=14, underline=True),
            text_color=T.DESTAQUE_TEXTO, fg_color=T.SOLTAR_FUNDO,
        ).pack(side="left")
        _clicavel([self.canvas, miolo, *miolo.winfo_children()], comando)

    def _set_appearance_mode(self, mode_string):
        super()._set_appearance_mode(mode_string)
        self._desenhar()

    def _desenhar(self):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 20:
            return
        cor = self._apply_appearance_mode
        c.configure(bg=cor(T.FUNDO))
        preenchimento, borda = cor(T.SOLTAR_FUNDO), cor(T.SOLTAR_BORDA)
        r, x0, y0, x1, y1 = 12, 1, 1, w - 2, h - 2
        for (ax, ay, start) in ((x0, y0, 90), (x1 - 2 * r, y0, 0), (x0, y1 - 2 * r, 180), (x1 - 2 * r, y1 - 2 * r, 270)):
            c.create_arc(ax, ay, ax + 2 * r, ay + 2 * r, start=start, extent=90, fill=preenchimento, outline=preenchimento)
        c.create_rectangle(x0 + r, y0, x1 - r, y1, fill=preenchimento, outline=preenchimento)
        c.create_rectangle(x0, y0 + r, x1, y1 - r, fill=preenchimento, outline=preenchimento)
        traco = dict(fill=borda, width=1.5, dash=(6, 4))
        c.create_line(x0 + r, y0, x1 - r, y0, **traco)
        c.create_line(x0 + r, y1, x1 - r, y1, **traco)
        c.create_line(x0, y0 + r, x0, y1 - r, **traco)
        c.create_line(x1, y0 + r, x1, y1 - r, **traco)
        arco = dict(style="arc", outline=borda, width=1.5, extent=90)
        c.create_arc(x0, y0, x0 + 2 * r, y0 + 2 * r, start=90, **arco)
        c.create_arc(x1 - 2 * r, y0, x1, y0 + 2 * r, start=0, **arco)
        c.create_arc(x0, y1 - 2 * r, x0 + 2 * r, y1, start=180, **arco)
        c.create_arc(x1 - 2 * r, y1 - 2 * r, x1, y1, start=270, **arco)


class Interruptor(ctk.CTkLabel):
    """Chave liga/desliga desenhada como no mockup (bolinha dentro do trilho)."""

    def __init__(self, master, variavel: ctk.BooleanVar, ao_mudar=None):
        super().__init__(master, text="", width=40, height=22, cursor="hand2")
        self._var = variavel
        self._ao_mudar = ao_mudar
        self.bind("<Button-1>", self._alternar)
        self._trace = variavel.trace_add("write", lambda *_: self._pintar())
        self._pintar()

    def _alternar(self, _e=None):
        self._var.set(not self._var.get())
        if self._ao_mudar:
            self._ao_mudar()

    def _pintar(self):
        if self.winfo_exists():
            ligado = bool(self._var.get())
            self.configure(image=interruptor(ligado, T.DESTAQUE if ligado else T.ETAPA_PENDENTE))

    def destroy(self):
        try:
            self._var.trace_remove("write", self._trace)
        except Exception:
            pass
        super().destroy()


def botao_principal(master, texto, comando, icone_nome="seta"):
    return ctk.CTkButton(
        master, text=texto, command=comando, height=46, corner_radius=10, font=fonte(15, "negrito"),
        fg_color=T.DESTAQUE, hover_color=T.DESTAQUE_HOVER, text_color=T.SOBRE_DESTAQUE, text_color_disabled=T.TEXTO_3,
        image=icone(icone_nome, T.SOBRE_DESTAQUE, 18, 2.4) if icone_nome else None, compound="right",
    )


def botao_secundario(master, texto, comando, icone_nome=None):
    return ctk.CTkButton(
        master, text=texto, command=comando, height=46, corner_radius=10, font=fonte(15, "semi"),
        fg_color=T.BOTAO_2, hover_color=T.BOTAO_2_HOVER, border_width=1, border_color=T.LINHA_ARQ_BORDA,
        text_color=T.TEXTO, image=icone(icone_nome, T.TEXTO, 17) if icone_nome else None, compound="left",
    )


def botao_fantasma(master, texto, comando, icone_nome=None):
    return ctk.CTkButton(
        master, text=texto, command=comando, height=46, corner_radius=10, font=fonte(15, "semi"),
        fg_color="transparent", hover_color=T.HOVER_SUAVE, text_color=T.TEXTO_2,
        image=icone(icone_nome, T.TEXTO_2, 17) if icone_nome else None, compound="left",
    )


def segmentado(master, valores, variavel, comando=None):
    return ctk.CTkSegmentedButton(
        master, values=valores, variable=variavel, height=34, corner_radius=9, font=fonte(13, "semi"),
        fg_color=T.TEMA_FUNDO, unselected_color=T.TEMA_FUNDO, unselected_hover_color=T.HOVER_SUAVE,
        selected_color=T.TEMA_SELECIONADO, selected_hover_color=T.TEMA_SELECIONADO, text_color=T.TEXTO,
        command=(lambda _v: comando()) if comando else None,
    )


# --------------------------------------------------------------- aplicação

if _TEM_DND:

    class _Base(ctk.CTk, TkinterDnD.DnDWrapper):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            try:
                self.TkdndVersion = TkinterDnD._require(self)
                self.dnd_ok = True
            except Exception:
                self.dnd_ok = False

else:

    class _Base(ctk.CTk):
        dnd_ok = False


class Arquivo:
    def __init__(self, caminho: pathlib.Path, info: str, paginas: int = 0):
        self.caminho = caminho
        self.info = info
        self.paginas = paginas
        self.tamanho = caminho.stat().st_size


class App(_Base):
    def __init__(self, tema_inicial: str):
        super().__init__(fg_color=T.FUNDO)
        self.title(NOME_APP)
        self.geometry("1000x680")
        self.minsize(900, 640)
        try:
            self.iconbitmap(str(recurso("icone.ico")))
        except Exception:
            pass

        self.tema = tema_inicial
        self.ferramenta = "inicio"
        self.tela = "inicio"
        self.pdfs: list[Arquivo] = []
        self.imagens: list[Arquivo] = []
        self.fila: queue.Queue = queue.Queue()
        self.sucesso: dict = {}
        self._arrasto: int | None = None
        self._linhas: list[ctk.CTkFrame] = []

        # PDF → Imagem
        self.pdf_origem: Arquivo | None = None
        self.pdf_total = 0
        self.pdf_sel: set[int] = set()
        self._miniaturas: list = []

        # opções (sobrevivem à troca de telas)
        self.var_limitar = ctk.BooleanVar(value=True)
        self.var_tamanho = ctk.StringVar(value="5 MB")
        self.var_outro = ctk.StringVar(value="5")
        self.var_meta = ctk.BooleanVar(value=True)
        self.var_senha_on = ctk.BooleanVar(value=False)
        self.var_senha = ctk.StringVar()
        self.var_senha2 = ctk.StringVar()
        self.var_pagina = ctk.StringVar(value=PAGINA_OPCOES[0])
        self.var_formato = ctk.StringVar(value="PNG")
        self.var_qualidade = ctk.StringVar(value=QUALIDADES[1])
        self.var_modo_paginas = ctk.StringVar(value="Todas")
        self.var_intervalo = ctk.StringVar()
        self.var_outro.trace_add("write", lambda *_: self._atualizar_previsao())

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._montar_lateral()
        self.area = ctk.CTkFrame(self, fg_color=T.FUNDO, corner_radius=0)
        self.area.grid(row=0, column=1, sticky="nsew")
        self._mostrar("inicio")

    # ------------------------------------------------------------ lateral

    def _montar_lateral(self):
        lado = ctk.CTkFrame(self, width=236, fg_color=T.LATERAL, corner_radius=0)
        lado.grid(row=0, column=0, sticky="ns")
        lado.grid_propagate(False)
        lado.pack_propagate(False)
        ctk.CTkFrame(self, width=1, fg_color=T.LINHA, corner_radius=0).grid(row=0, column=0, sticky="nse")

        topo = ctk.CTkFrame(lado, fg_color="transparent")
        topo.pack(fill="x", padx=(20, 14), pady=(18, 0))
        try:
            from PIL import Image

            logo = ctk.CTkImage(Image.open(recurso("icone.png")), size=(30, 30))
            ctk.CTkLabel(topo, text="", image=logo).pack(side="left")
        except Exception:
            pass
        marca = ctk.CTkFrame(topo, fg_color="transparent")
        marca.pack(side="left", padx=(9, 0))
        nome = ctk.CTkFrame(marca, fg_color="transparent")
        nome.pack(anchor="w")
        ctk.CTkLabel(nome, text="Kit PD", font=fonte(15, "negrito"), height=18).pack(side="left")
        ctk.CTkLabel(nome, text="Fábio", font=fonte(15, "negrito"), text_color=T.DESTAQUE_TEXTO, height=18).pack(side="left")
        ctk.CTkLabel(marca, text="PDF sem internet", font=fonte(11), text_color=T.TEXTO_3, height=14).pack(anchor="w")

        chave = ctk.CTkFrame(topo, fg_color=T.TEMA_FUNDO, corner_radius=9)
        chave.pack(side="right")
        self.btn_claro = ctk.CTkLabel(chave, text="", width=28, height=24, corner_radius=7, cursor="hand2",
                                      image=icone("sol", ("#B7791F", "#8A93A3"), 15))
        self.btn_claro.pack(side="left", padx=(3, 0), pady=3)
        self.btn_claro.bind("<Button-1>", lambda _e: self._trocar_tema("claro"))
        self.btn_escuro = ctk.CTkLabel(chave, text="", width=28, height=24, corner_radius=7, cursor="hand2",
                                       image=icone("lua", ("#737A87", "#E8EBF0"), 14))
        self.btn_escuro.pack(side="left", padx=(0, 3), pady=3)
        self.btn_escuro.bind("<Button-1>", lambda _e: self._trocar_tema("escuro"))
        self._pintar_chave_tema()

        menu = ctk.CTkFrame(lado, fg_color="transparent")
        menu.pack(fill="x", padx=16, pady=(22, 0))
        self.itens_menu = {}
        for ident, nome_item, disponivel in FERRAMENTAS:
            item = ctk.CTkFrame(menu, fg_color="transparent", corner_radius=9, height=38)
            item.pack(fill="x", pady=1)
            item.pack_propagate(False)
            ponto = ctk.CTkFrame(item, width=7, height=7, corner_radius=4, fg_color=T.ETAPA_PENDENTE)
            ponto.pack(side="left", padx=(12, 10))
            if not disponivel:  # empacotado antes do nome para nunca ser cortado
                ctk.CTkLabel(item, text="em breve", font=fonte(11), text_color=T.TEXTO_3).pack(side="right", padx=(4, 10))
                ponto.configure(fg_color="transparent")
            rotulo = ctk.CTkLabel(item, text=nome_item, font=fonte(14, "media"), anchor="w",
                                  text_color=T.TEXTO_2 if disponivel else T.TEXTO_3)
            rotulo.pack(side="left", fill="x", expand=True)
            if disponivel:
                _clicavel([item, ponto, rotulo], lambda i=ident: self._ir(i))
            self.itens_menu[ident] = (item, ponto, rotulo, disponivel)

        autor = ctk.CTkFrame(lado, fg_color=T.CARTAO, border_width=1, border_color=T.CARTAO_BORDA, corner_radius=12)
        autor.pack(side="bottom", fill="x", padx=16, pady=(12, 16))
        try:
            from PIL import Image

            qr = ctk.CTkImage(Image.open(recurso("qr.png")).convert("RGB"), size=(64, 64))
            ctk.CTkLabel(autor, text="", image=qr).pack(side="left", padx=12, pady=12)
        except Exception:
            pass
        info = ctk.CTkFrame(autor, fg_color="transparent")
        info.pack(side="left", pady=12)
        ctk.CTkLabel(info, text="Feito por", font=fonte(12), text_color=T.TEXTO_2, anchor="w", height=17).pack(anchor="w")
        nome_autor = ctk.CTkLabel(info, text=AUTOR, font=fonte(13, "semi"), anchor="w", height=18, cursor="hand2")
        nome_autor.pack(anchor="w")
        nome_autor.bind("<Button-1>", lambda _e: webbrowser.open(SITE))
        ctk.CTkLabel(info, text="Aponte a câmera", font=fonte(12), text_color=T.TEXTO_2, anchor="w", height=17).pack(anchor="w")

        offline = ctk.CTkFrame(lado, fg_color=T.OK_FUNDO, border_width=1, border_color=T.OK_BORDA, corner_radius=12)
        offline.pack(side="bottom", fill="x", padx=16)
        ctk.CTkLabel(offline, text="", image=icone("escudo", T.OK_ICONE, 20)).pack(side="left", anchor="n", padx=(12, 8), pady=12)
        txt = ctk.CTkFrame(offline, fg_color="transparent")
        txt.pack(side="left", fill="x", expand=True, pady=10, padx=(0, 10))
        ctk.CTkLabel(txt, text="Modo offline", font=fonte(12, "semi"), text_color=T.OK_TITULO, anchor="w", height=17).pack(anchor="w")
        ctk.CTkLabel(txt, text="Internet bloqueada. Seus arquivos não saem do computador.", font=fonte(12),
                     text_color=T.OK_TEXTO, anchor="w", justify="left", wraplength=150).pack(anchor="w")

    def _pintar_chave_tema(self):
        escuro = self.tema == "escuro"
        sel, fundo = T.TEMA_SELECIONADO[1 if escuro else 0], T.TEMA_FUNDO[1 if escuro else 0]
        self.btn_claro.configure(fg_color=fundo if escuro else sel)
        self.btn_escuro.configure(fg_color=sel if escuro else fundo)

    def _trocar_tema(self, novo: str):
        if novo == self.tema:
            return
        self.tema = novo
        ctk.set_appearance_mode("dark" if novo == "escuro" else "light")
        self._pintar_chave_tema()
        salvar_config({**ler_config(), "tema": novo})

    def _atualizar_menu(self):
        for ident, (item, ponto, rotulo, disponivel) in self.itens_menu.items():
            if not disponivel:
                continue
            ativo = ident == self.ferramenta
            item.configure(fg_color=T.MENU_ATIVO if ativo else "transparent")
            ponto.configure(fg_color=T.DESTAQUE if ativo else T.ETAPA_PENDENTE)
            rotulo.configure(text_color=T.TEXTO if ativo else T.TEXTO_2, font=fonte(14, "semi" if ativo else "media"))

    def _ir(self, ident: str):
        if self.tela == "processando":
            return
        if ident == "inicio":
            self.ferramenta = "inicio"
            self._mostrar("inicio")
        elif ident in ("juntar", "img_pdf"):
            self.ferramenta = ident
            self._mostrar("arquivos")
        elif ident == "pdf_img":
            self.ferramenta = "pdf_img"
            self._mostrar("pdf_img")

    # ------------------------------------------------------------ telas

    def _mostrar(self, tela: str):
        self.tela = tela
        for w in self.area.winfo_children():
            w.destroy()
        conteudo = ctk.CTkFrame(self.area, fg_color="transparent")
        conteudo.pack(fill="both", expand=True, padx=30, pady=(26, 22))
        {"inicio": self._tela_inicio, "arquivos": self._tela_arquivos, "opcoes": self._tela_opcoes,
         "processando": self._tela_processando, "sucesso": self._tela_sucesso, "pdf_img": self._tela_pdf_img}[tela](conteudo)
        self._atualizar_menu()
        if self.dnd_ok:
            self._registrar_drop(self)

    def _cabecalho(self, master, rotulo: str, titulo: str, sub: str = ""):
        if rotulo:
            ctk.CTkLabel(master, text=rotulo, font=fonte(12, "semi"), text_color=T.DESTAQUE_TEXTO, anchor="w", height=16).pack(anchor="w")
        ctk.CTkLabel(master, text=titulo, font=fonte(24, "negrito"), anchor="w").pack(anchor="w", pady=(4 if rotulo else 0, 0))
        if sub:
            ctk.CTkLabel(master, text=sub, font=fonte(14), text_color=T.TEXTO_2, anchor="w").pack(anchor="w")

    def _rodape(self, master) -> ctk.CTkFrame:
        rodape = ctk.CTkFrame(master, fg_color="transparent")
        rodape.pack(side="bottom", fill="x")
        ctk.CTkFrame(rodape, height=1, fg_color=T.LINHA, corner_radius=0).pack(fill="x", pady=(0, 16))
        barra = ctk.CTkFrame(rodape, fg_color="transparent")
        barra.pack(fill="x")
        return barra

    @property
    def lista_atual(self) -> list:
        return self.imagens if self.ferramenta == "img_pdf" else self.pdfs

    # ---- início

    def _tela_inicio(self, c):
        self._cabecalho(c, "", "O que você quer fazer?")
        ctk.CTkLabel(c, text="Escolha uma ferramenta ou solte um arquivo aqui: o programa abre a ferramenta certa.",
                     font=fonte(14), text_color=T.TEXTO_2, anchor="w").pack(anchor="w")

        AreaSoltar(c, self._escolher_qualquer, "Solte PDFs ou imagens aqui, ou ", altura=58).pack(side="bottom", fill="x")

        grade = ctk.CTkFrame(c, fg_color="transparent")
        grade.pack(fill="x", pady=(18, 0))
        for col in range(3):
            grade.grid_columnconfigure(col, weight=1, uniform="cartoes")
        cartoes = [
            ("arquivos", "Juntar e reduzir", "Une vários PDFs em um só e diminui o tamanho do arquivo.", None, lambda: self._ir("juntar")),
            ("img_pdf", "Imagem → PDF", "Fotos e prints de documentos viram um PDF só.", "Novo", lambda: self._ir("img_pdf")),
            ("pdf_img", "PDF → Imagem", "Cada página vira uma imagem PNG ou JPG.", "Novo", lambda: self._ir("pdf_img")),
            ("tesoura", "Separar páginas", "Extraia ou remova páginas de um PDF.", "Em breve", None),
            ("girar", "Girar páginas", "Endireite páginas escaneadas de lado.", "Em breve", None),
            ("lampada", "Sugira uma ferramenta", f"Sentiu falta de algo? Me conte em {SITE_TEXTO}", None, lambda: webbrowser.open(SITE)),
        ]
        for i, (ic, titulo, desc, selo, cmd) in enumerate(cartoes):
            self._cartao(grade, ic, titulo, desc, selo, cmd, sugestao=(ic == "lampada")).grid(
                row=i // 3, column=i % 3, sticky="nsew", padx=(0 if i % 3 == 0 else 6, 0 if i % 3 == 2 else 6), pady=6)

    def _cartao(self, master, ic, titulo, desc, selo, comando, sugestao=False):
        ativo = comando is not None
        cartao = ctk.CTkFrame(master, corner_radius=14, border_width=1,
                              fg_color="transparent" if sugestao else T.LINHA_ARQ,
                              border_color=T.SOLTAR_BORDA if sugestao else T.LINHA_ARQ_BORDA)
        topo = ctk.CTkFrame(cartao, fg_color="transparent")
        topo.pack(fill="x", padx=16, pady=(16, 0))
        caixa = ctk.CTkFrame(topo, width=40, height=40, corner_radius=11, fg_color=T.OK_FUNDO if ativo else T.TEMA_FUNDO)
        caixa.pack(side="left")
        caixa.pack_propagate(False)
        lbl_ic = ctk.CTkLabel(caixa, text="", image=icone(ic, T.OK_ICONE if ativo else T.TEXTO_3, 20))
        lbl_ic.place(relx=0.5, rely=0.5, anchor="center")
        widgets = [cartao, topo, caixa, lbl_ic]
        if selo:
            novo = selo == "Novo"
            s = ctk.CTkLabel(topo, text=f"  {selo}  ", font=fonte(11, "semi"), height=22, corner_radius=11,
                             fg_color=T.NOVO_FUNDO if novo else T.TEMA_FUNDO, text_color=T.DESTAQUE_TEXTO if novo else T.TEXTO_3)
            s.pack(side="right", anchor="n")
            widgets.append(s)
        t = ctk.CTkLabel(cartao, text=titulo, font=fonte(15, "negrito"), anchor="w",
                         text_color=T.TEXTO if ativo else T.TEXTO_3)
        t.pack(fill="x", padx=16, pady=(10, 0))
        d = ctk.CTkLabel(cartao, text=desc, font=fonte(13), text_color=T.TEXTO_2 if ativo else T.TEXTO_3,
                         anchor="w", justify="left", wraplength=190)
        d.pack(fill="x", padx=16, pady=(4, 16))
        widgets += [t, d]
        if ativo:
            _clicavel(widgets, comando)

            def realce(on):
                if not sugestao:
                    cartao.configure(border_color=T.DESTAQUE if on else T.LINHA_ARQ_BORDA)

            for w in widgets:
                w.bind("<Enter>", lambda _e: realce(True), add="+")
                w.bind("<Leave>", lambda _e: realce(False), add="+")
        return cartao

    # ---- arquivos (Juntar e Imagem → PDF)

    def _tela_arquivos(self, c):
        img = self.ferramenta == "img_pdf"
        self._cabecalho(
            c, f"{ROTULO[self.ferramenta]} · ETAPA 1 DE 3",
            "Quais imagens vão para o PDF?" if img else "Quais PDFs você quer juntar?",
            "Cada imagem vira uma página, nesta ordem. Arraste para reordenar." if img
            else "Eles serão unidos na ordem abaixo. Arraste para reordenar.",
        )
        AreaSoltar(c, self._escolher_arquivos, "Solte arquivos ou pastas aqui, ou ").pack(fill="x", pady=(18, 0))

        barra = self._rodape(c)
        self.lbl_resumo = ctk.CTkLabel(barra, text="", font=fonte(14), text_color=T.TEXTO_2)
        self.lbl_resumo.pack(side="left")
        self.btn_continuar = botao_principal(barra, "Continuar", lambda: self._mostrar("opcoes"))
        self.btn_continuar.pack(side="right")

        self.lista = ctk.CTkScrollableFrame(c, fg_color="transparent", corner_radius=0)
        self.lista.pack(fill="both", expand=True, pady=(14, 14))
        self.lista.grid_columnconfigure(0, weight=1)
        self._desenhar_lista()

    def _desenhar_lista(self):
        for w in self.lista.winfo_children():
            w.destroy()
        self._linhas = []
        itens = self.lista_atual
        img = self.ferramenta == "img_pdf"
        if not itens:
            ctk.CTkLabel(self.lista, text="Nenhuma imagem ainda." if img else "Nenhum arquivo ainda.",
                         font=fonte(14), text_color=T.TEXTO_3).grid(row=0, column=0, pady=40)
        for i, arq in enumerate(itens):
            linha = ctk.CTkFrame(self.lista, height=44, corner_radius=10, fg_color=T.LINHA_ARQ,
                                 border_width=1, border_color=T.LINHA_ARQ_BORDA)
            linha.grid(row=i, column=0, sticky="ew", pady=3, padx=(0, 6))
            linha.grid_propagate(False)
            linha.grid_columnconfigure(2, weight=1)
            linha.grid_rowconfigure(0, weight=1)
            grip = ctk.CTkLabel(linha, text="", image=icone("grip", T.GRIP, 14), width=20)
            grip.grid(row=0, column=0, padx=(10, 6))
            num = ctk.CTkLabel(linha, text=str(i + 1), font=fonte(12), text_color=T.TEXTO_3, width=22, anchor="w")
            num.grid(row=0, column=1)
            nome = arq.caminho.name if len(arq.caminho.name) <= 64 else arq.caminho.name[:61] + "..."
            lbl_nome = ctk.CTkLabel(linha, text=nome, font=fonte(14), anchor="w")
            lbl_nome.grid(row=0, column=2, sticky="ew", padx=(4, 8))
            info = ctk.CTkLabel(linha, text=arq.info, font=fonte(12), text_color=T.TEXTO_3, width=80, anchor="e")
            info.grid(row=0, column=3)
            tam = ctk.CTkLabel(linha, text=core.formatar_tamanho(arq.tamanho), font=fonte(13), text_color=T.TEXTO_2, width=70, anchor="e")
            tam.grid(row=0, column=4, padx=(0, 6))
            ctk.CTkButton(
                linha, text="", width=30, height=30, corner_radius=8, fg_color="transparent", hover_color=T.HOVER_SUAVE,
                image=icone("x", T.TEXTO_3, 13, 2.2), command=lambda i=i: self._remover(i),
            ).grid(row=0, column=5, padx=(0, 8))
            for w in (linha, grip, num, lbl_nome, info, tam):
                w.bind("<ButtonPress-1>", lambda _e, i=i: self._arrasto_inicio(i))
                w.bind("<B1-Motion>", self._arrasto_movendo)
                w.bind("<ButtonRelease-1>", self._arrasto_fim)
                _cursor(w, "fleur")
            self._linhas.append(linha)

        n = len(itens)
        if n:
            total = core.formatar_tamanho(sum(a.tamanho for a in itens))
            if img:
                self.lbl_resumo.configure(text=f"{_plural(n, 'imagem', 'imagens')} · {total}")
            else:
                paginas = sum(a.paginas for a in itens)
                self.lbl_resumo.configure(text=f"{_plural(n, 'arquivo', 'arquivos')} · {total} · {_plural(paginas, 'página', 'páginas')}")
        else:
            self.lbl_resumo.configure(text="Adicione pelo menos uma imagem" if img else "Adicione pelo menos um PDF")
        self.btn_continuar.configure(state="normal" if n else "disabled", fg_color=T.DESTAQUE if n else T.ETAPA_PENDENTE)
        if self.dnd_ok:
            self._registrar_drop(self.lista)

    def _arrasto_inicio(self, i):
        self._arrasto = i

    def _linha_sob(self, y_root):
        if not self._linhas:
            return None
        for i, linha in enumerate(self._linhas):
            if y_root < linha.winfo_rooty() + linha.winfo_height():
                return i
        return len(self._linhas) - 1

    def _arrasto_movendo(self, e):
        if self._arrasto is None:
            return
        alvo = self._linha_sob(e.y_root)
        for i, linha in enumerate(self._linhas):
            linha.configure(fg_color=T.LINHA_ARQ_ARRASTANDO if i in (alvo, self._arrasto) else T.LINHA_ARQ,
                            border_color=T.DESTAQUE if i == alvo and alvo != self._arrasto else T.LINHA_ARQ_BORDA)

    def _arrasto_fim(self, e):
        origem, self._arrasto = self._arrasto, None
        if origem is None:
            return
        alvo = self._linha_sob(e.y_root)
        itens = self.lista_atual
        if alvo is not None and alvo != origem:
            itens.insert(alvo, itens.pop(origem))
        self._desenhar_lista()

    def _remover(self, i):
        del self.lista_atual[i]
        self._desenhar_lista()

    # ---- escolher e soltar arquivos

    def _escolher_arquivos(self):
        if self.ferramenta == "img_pdf":
            tipos = [("Imagens", " ".join(f"*{e}" for e in sorted(core.EXTENSOES_IMAGEM))), ("Todos os arquivos", "*.*")]
            titulo = "Escolha as imagens"
        else:
            tipos = [("Arquivos PDF", "*.pdf"), ("Todos os arquivos", "*.*")]
            titulo = "Escolha os PDFs"
        caminhos = filedialog.askopenfilenames(parent=self, title=titulo, filetypes=tipos)
        if caminhos:
            self._rotear(caminhos)

    def _escolher_qualquer(self):
        exts = " ".join(["*.pdf"] + [f"*{e}" for e in sorted(core.EXTENSOES_IMAGEM)])
        caminhos = filedialog.askopenfilenames(parent=self, title="Escolha PDFs ou imagens",
                                               filetypes=[("PDFs e imagens", exts), ("Todos os arquivos", "*.*")])
        if caminhos:
            self._rotear(caminhos)

    def _escolher_pdf_origem(self):
        caminho = filedialog.askopenfilename(parent=self, title="Escolha o PDF", filetypes=[("Arquivos PDF", "*.pdf")])
        if caminho:
            self._rotear([caminho])

    def _registrar_drop(self, widget):
        try:
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", self._ao_soltar)
        except Exception:
            pass
        for filho in widget.winfo_children():
            self._registrar_drop(filho)

    def _ao_soltar(self, evento):
        if self.tela != "processando":
            self._rotear(self.tk.splitlist(evento.data))
        return evento.action

    def _rotear(self, caminhos):
        """Separa PDFs e imagens e manda para a ferramenta certa."""
        pdfs, imgs, outros = [], [], []

        def separar(p: pathlib.Path):
            if p.is_dir():
                for filho in sorted(p.iterdir(), key=lambda x: x.name.lower()):
                    if filho.is_file():
                        separar(filho)
                return
            ext = p.suffix.lower()
            if ext == ".pdf":
                pdfs.append(p)
            elif ext in core.EXTENSOES_IMAGEM or ext == ".heic":
                imgs.append(p)
            else:
                outros.append(p.name)

        for c in caminhos:
            separar(pathlib.Path(c))

        destino = self.ferramenta
        if destino == "inicio":
            destino = "img_pdf" if imgs and not pdfs else "juntar"
        ignorados = list(outros)
        if destino == "pdf_img":
            ignorados += [p.name for p in imgs] + [p.name for p in pdfs[1:]]
            if pdfs:
                self._carregar_pdf_origem(pdfs[0])
            elif not ignorados:
                return
            self._mostrar("pdf_img")
        elif destino == "img_pdf":
            ignorados += [p.name for p in pdfs]
            self.ferramenta = "img_pdf"
            self._adicionar_imagens(imgs)
        else:
            ignorados += [p.name for p in imgs]
            self.ferramenta = "juntar"
            self._adicionar_pdfs(pdfs)
        if ignorados:
            dica = {"juntar": "Para imagens, use a ferramenta Imagem → PDF.",
                    "img_pdf": "Para juntar PDFs, use a ferramenta Juntar e reduzir.",
                    "pdf_img": "Esta ferramenta converte um PDF por vez."}[destino]
            messagebox.showwarning(NOME_APP, "Estes arquivos não entram aqui e foram ignorados:\n\n"
                                   + "\n".join(ignorados[:10]) + f"\n\n{dica}")

    def _adicionar_pdfs(self, caminhos):
        problemas = []
        for p in caminhos:
            if any(a.caminho == p for a in self.pdfs):
                continue
            try:
                with pymupdf.open(p) as doc:
                    if doc.needs_pass:
                        problemas.append(f"{p.name} (tem senha)")
                        continue
                    paginas = doc.page_count
            except Exception:
                problemas.append(f"{p.name} (danificado)")
                continue
            self.pdfs.append(Arquivo(p, f"{paginas} pág.", paginas))
        self._depois_de_adicionar(problemas, "Tire a senha dos arquivos protegidos e tente de novo.")

    def _adicionar_imagens(self, caminhos):
        problemas = []
        for p in caminhos:
            if any(a.caminho == p for a in self.imagens):
                continue
            try:
                img = core.ler_imagem(p)
            except core.ErroPDF as e:
                problemas.append(str(e).split("\n")[0])
                continue
            self.imagens.append(Arquivo(p, f"{img.width}×{img.height}"))
        self._depois_de_adicionar(problemas, "")

    def _depois_de_adicionar(self, problemas, dica):
        if self.tela == "arquivos":
            self._desenhar_lista()
        else:
            self._mostrar("arquivos")
        if problemas:
            messagebox.showwarning(NOME_APP, "Não foi possível usar:\n\n" + "\n".join(problemas[:10]) + (f"\n\n{dica}" if dica else ""))

    # ---- opções (Juntar e Imagem → PDF)

    def _cartao_opcao(self, master, titulo, descricao, variavel=None, ao_mudar=None):
        cartao = ctk.CTkFrame(master, fg_color=T.LINHA_ARQ, border_width=1, border_color=T.LINHA_ARQ_BORDA, corner_radius=12)
        cartao.pack(fill="x", pady=(0, 10))
        cartao.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(cartao, text=titulo, font=fonte(15, "semi"), anchor="w").grid(row=0, column=0, sticky="w", padx=18, pady=(14, 0))
        ctk.CTkLabel(cartao, text=descricao, font=fonte(13), text_color=T.TEXTO_2, anchor="w", justify="left").grid(
            row=1, column=0, sticky="w", padx=18, pady=(0, 14))
        if variavel is not None:
            Interruptor(cartao, variavel, ao_mudar).grid(row=0, column=1, rowspan=2, padx=(10, 18))
        return cartao

    def _entrada(self, master, variavel, largura, **kw):
        return ctk.CTkEntry(master, textvariable=variavel, width=largura, height=38, corner_radius=8, font=fonte(14),
                            fg_color=T.ENTRADA, border_color=T.ENTRADA_BORDA, text_color=T.TEXTO, **kw)

    def _tela_opcoes(self, c):
        img = self.ferramenta == "img_pdf"
        self._cabecalho(c, f"{ROTULO[self.ferramenta]} · ETAPA 2 DE 3", "Como o PDF deve ficar?",
                        "Ajuste as opções e depois escolha onde salvar.")

        barra = self._rodape(c)
        botao_fantasma(barra, "Voltar", lambda: self._mostrar("arquivos"), "voltar").pack(side="left")
        if img:
            texto = "Criar PDF e salvar"
        else:
            texto = "Juntar e salvar" if len(self.pdfs) > 1 else "Reduzir e salvar"
        botao_principal(barra, texto, self._iniciar).pack(side="right")
        self.lbl_previsao = ctk.CTkLabel(barra, text="", font=fonte(14), text_color=T.TEXTO_2)
        self.lbl_previsao.pack(side="right", padx=16)

        corpo = ctk.CTkFrame(c, fg_color="transparent", corner_radius=0)
        corpo.pack(fill="both", expand=True, pady=(18, 14))

        if img:
            cartao = self._cartao_opcao(corpo, "Tamanho da página",
                                        "A4: cada imagem numa folha A4, com margem. Tamanho da imagem: a folha acompanha a foto.")
            linha = ctk.CTkFrame(cartao, fg_color="transparent")
            linha.grid(row=2, column=0, columnspan=2, sticky="w", padx=18, pady=(0, 16))
            segmentado(linha, PAGINA_OPCOES, self.var_pagina).pack(side="left")

        cartao = self._cartao_opcao(corpo, "Tamanho máximo", "Reduz a qualidade das imagens só o necessário para caber.",
                                    self.var_limitar, self._sincronizar_opcoes)
        self.linha_tamanho = ctk.CTkFrame(cartao, fg_color="transparent")
        self.linha_tamanho.grid(row=2, column=0, columnspan=2, sticky="w", padx=18, pady=(0, 16))
        segmentado(self.linha_tamanho, TAMANHOS, self.var_tamanho, self._sincronizar_opcoes).pack(side="left")
        self.ent_outro = self._entrada(self.linha_tamanho, self.var_outro, 64, justify="center")
        self.lbl_mb = ctk.CTkLabel(self.linha_tamanho, text="MB", font=fonte(14), text_color=T.TEXTO_2)

        if not img:
            self._cartao_opcao(corpo, "Apagar informações ocultas", "Remove autor, programa usado e datas escondidos no arquivo.",
                               self.var_meta)

        cartao = self._cartao_opcao(corpo, "Proteger com senha", "O PDF só abre com a senha. Guarde-a bem: sem ela não há como abrir.",
                                    self.var_senha_on, self._sincronizar_opcoes)
        self.linha_senha = ctk.CTkFrame(cartao, fg_color="transparent")
        self.linha_senha.grid(row=2, column=0, columnspan=2, sticky="w", padx=18, pady=(0, 16))
        for i, (rotulo, var) in enumerate((("Senha", self.var_senha), ("Repita a senha", self.var_senha2))):
            ctk.CTkLabel(self.linha_senha, text=rotulo, font=fonte(12, "media"), text_color=T.TEXTO_2, anchor="w", height=18).grid(
                row=0, column=i, sticky="w", padx=(0, 10))
            self._entrada(self.linha_senha, var, 200, show="•").grid(row=1, column=i, padx=(0, 10), pady=(2, 0))

        self._sincronizar_opcoes()

    def _limite_mb(self):
        """Retorna o limite em MB, None se desligado, ou False se inválido."""
        if not self.var_limitar.get():
            return None
        escolha = self.var_tamanho.get()
        if escolha != "Outro":
            return float(escolha.split()[0])
        try:
            v = float(self.var_outro.get().replace(",", ".").strip())
            return v if v > 0 else False
        except ValueError:
            return False

    def _sincronizar_opcoes(self):
        if self.var_limitar.get():
            self.linha_tamanho.grid()
            if self.var_tamanho.get() == "Outro":
                self.ent_outro.pack(side="left", padx=(10, 6))
                self.lbl_mb.pack(side="left")
            else:
                self.ent_outro.pack_forget()
                self.lbl_mb.pack_forget()
        else:
            self.linha_tamanho.grid_remove()
        if self.var_senha_on.get():
            self.linha_senha.grid()
        else:
            self.linha_senha.grid_remove()
        self._atualizar_previsao()

    def _atualizar_previsao(self):
        if self.tela != "opcoes" or not hasattr(self, "lbl_previsao") or not self.lbl_previsao.winfo_exists():
            return
        itens = self.lista_atual
        total = core.formatar_tamanho(sum(a.tamanho for a in itens))
        limite = self._limite_mb()
        if limite:
            texto = f"{total}  →  até {limite:g} MB".replace(".", ",")
        else:
            texto = f"{_plural(len(itens), 'página', 'páginas')}" if self.ferramenta == "img_pdf" else total
        self.lbl_previsao.configure(text=texto)

    # ---- salvar (Juntar e Imagem → PDF)

    def _iniciar(self):
        limite = self._limite_mb()
        if limite is False:
            messagebox.showerror(NOME_APP, "Digite um tamanho máximo válido em MB (por exemplo: 5).")
            return
        senha = None
        if self.var_senha_on.get():
            senha = self.var_senha.get()
            if not senha:
                messagebox.showerror(NOME_APP, "Digite a senha que vai proteger o PDF.")
                return
            if senha != self.var_senha2.get():
                messagebox.showerror(NOME_APP, "As duas senhas não são iguais. Digite de novo.")
                return

        itens = self.lista_atual
        primeiro = itens[0].caminho
        if self.ferramenta == "img_pdf":
            sugestao = f"{primeiro.stem}.pdf" if len(itens) == 1 else "Imagens.pdf"
        else:
            sugestao = f"{primeiro.stem}_reduzido.pdf" if len(itens) == 1 else "PDFs_unidos.pdf"
        destino = filedialog.asksaveasfilename(
            parent=self, title="Onde salvar o PDF?", initialdir=str(primeiro.parent), initialfile=sugestao,
            defaultextension=".pdf", filetypes=[("Arquivo PDF", "*.pdf")],
        )
        if not destino:
            return
        caminhos = [a.caminho for a in itens]
        if self.ferramenta == "img_pdf":
            pagina = "a4" if self.var_pagina.get() == PAGINA_OPCOES[0] else "imagem"
            tarefa = lambda prog: core.imagens_para_pdf(caminhos, destino, pagina, limite, True, senha, prog)  # noqa: E731
        else:
            meta = self.var_meta.get()
            tarefa = lambda prog: core.processar(caminhos, destino, limite, meta, senha, prog)  # noqa: E731
        self._executar(tarefa, str(destino))

    def _executar(self, tarefa, descricao: str):
        self._descricao_trabalho = descricao
        self._ferramenta_trabalho = self.ferramenta
        self._mostrar("processando")

        def trabalho():
            try:
                r = tarefa(lambda f, m: self.fila.put(("progresso", f, m)))
                self.fila.put(("fim", r))
            except core.ErroPDF as e:
                self.fila.put(("erro", str(e)))
            except Exception as e:
                self.fila.put(("erro", f"Erro inesperado:\n{e}"))

        threading.Thread(target=trabalho, daemon=True).start()
        self.after(100, self._ler_fila)

    def _tela_processando(self, c):
        pdf_img = self._ferramenta_trabalho == "pdf_img"
        self._cabecalho(c, f"{ROTULO[self._ferramenta_trabalho]}" + ("" if pdf_img else " · ETAPA 3 DE 3"),
                        "Convertendo páginas..." if pdf_img else "Preparando seu PDF...")
        meio = ctk.CTkFrame(c, fg_color="transparent")
        meio.pack(fill="both", expand=True)
        bloco = ctk.CTkFrame(meio, fg_color="transparent")
        bloco.place(relx=0.5, rely=0.45, anchor="center", relwidth=0.8)
        ctk.CTkLabel(bloco, text=self._descricao_trabalho, font=fonte(13), text_color=T.TEXTO_3).pack()
        self.barra = ctk.CTkProgressBar(bloco, height=10, corner_radius=5, progress_color=T.DESTAQUE, fg_color=T.TEMA_FUNDO)
        self.barra.set(0)
        self.barra.pack(fill="x", pady=(16, 10))
        self.lbl_status = ctk.CTkLabel(bloco, text="Começando...", font=fonte(14), text_color=T.TEXTO_2)
        self.lbl_status.pack()

    def _ler_fila(self):
        try:
            while True:
                msg = self.fila.get_nowait()
                if msg[0] == "progresso":
                    self.barra.set(msg[1])
                    self.lbl_status.configure(text=msg[2])
                elif msg[0] == "fim":
                    self._concluir(msg[1])
                    return
                elif msg[0] == "erro":
                    self._mostrar("pdf_img" if self.ferramenta == "pdf_img" else "opcoes")
                    messagebox.showerror(NOME_APP, msg[1])
                    return
        except queue.Empty:
            pass
        self.after(100, self._ler_fila)

    def _concluir(self, r):
        if isinstance(r, core.ResultadoImagens):
            n = len(r.arquivos)
            self.sucesso = {
                "titulo": "Suas imagens estão prontas!" if n > 1 else "Sua imagem está pronta!",
                "destaque": _plural(n, "imagem", "imagens"),
                "detalhe": f"{r.formato} · {r.dpi} dpi · {core.formatar_tamanho(r.tamanho_total)}",
                "riscado": None,
                "caminho": r.pasta,
                "abrir": None,
                "pasta": r.arquivos[0] if r.arquivos else r.pasta,
                "nota": None,
                "outro": "Converter outro",
            }
        else:
            nota = None
            if not r.atingiu_limite:
                nota = ("aviso", "Não coube no limite escolhido: há muitas páginas escaneadas. "
                                 "Tente um limite maior ou divida em dois PDFs.")
            elif r.reduziu_qualidade:
                nota = ("info", "Para caber no limite, a qualidade das imagens foi reduzida. "
                                "Abra o PDF e confira se está tudo legível.")
            self.sucesso = {
                "titulo": "Seu PDF está pronto!",
                "destaque": core.formatar_tamanho(r.tamanho_final),
                "detalhe": _plural(r.paginas, "página", "páginas"),
                "riscado": core.formatar_tamanho(r.tamanho_original),
                "caminho": r.destino,
                "abrir": r.destino,
                "pasta": r.destino,
                "nota": nota,
                "outro": "Criar outro" if self.ferramenta == "img_pdf" else "Juntar outros",
            }
        self._mostrar("sucesso")

    def _tela_sucesso(self, c):
        s = self.sucesso
        ctk.CTkLabel(c, text="CONCLUÍDO", font=fonte(12, "semi"), text_color=T.DESTAQUE_TEXTO, anchor="w", height=16).pack(anchor="w")

        faixa = ctk.CTkFrame(c, fg_color=T.CARTAO, border_width=1, border_color=T.CARTAO_BORDA, corner_radius=12)
        faixa.pack(side="bottom", fill="x")
        ctk.CTkLabel(faixa, text="", image=icone("coracao", T.DESTAQUE_TEXTO, 22)).pack(side="left", padx=(16, 12), pady=14)
        ctk.CTkButton(
            faixa, text=SITE_TEXTO, command=lambda: webbrowser.open(SITE), height=34, corner_radius=8, font=fonte(13, "semi"),
            fg_color="transparent", hover_color=T.HOVER_SUAVE, text_color=T.DESTAQUE_TEXTO, width=10,
        ).pack(side="right", padx=12)
        txt = ctk.CTkFrame(faixa, fg_color="transparent")
        txt.pack(side="left", fill="x", expand=True, pady=12)
        ctk.CTkLabel(txt, text="Te ajudou? Este programa é gratuito.", font=fonte(13, "semi"), anchor="w", height=18).pack(anchor="w")
        ctk.CTkLabel(txt, text=f"Conheça outros projetos do {AUTOR}: aponte a câmera para o QR ao lado.",
                     font=fonte(13), text_color=T.TEXTO_2, anchor="w", justify="left", wraplength=440).pack(anchor="w")

        meio = ctk.CTkFrame(c, fg_color="transparent")
        meio.pack(fill="both", expand=True)
        bloco = ctk.CTkFrame(meio, fg_color="transparent")
        bloco.place(relx=0.5, rely=0.5, anchor="center")

        circ = ctk.CTkFrame(bloco, width=72, height=72, corner_radius=36, fg_color=T.OK_FUNDO, border_width=1, border_color=T.OK_BORDA)
        circ.pack()
        circ.pack_propagate(False)
        ctk.CTkLabel(circ, text="", image=icone("check", T.OK_ICONE, 34, 2.6)).place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(bloco, text=s["titulo"], font=fonte(26, "negrito")).pack(pady=(16, 0))

        linha = ctk.CTkFrame(bloco, fg_color="transparent")
        linha.pack(pady=(6, 0))
        if s["riscado"]:
            ctk.CTkLabel(linha, text=s["riscado"], font=ctk.CTkFont(family=T.REGULAR, size=15, overstrike=True),
                         text_color=T.TEXTO_2).pack(side="left")
            ctk.CTkLabel(linha, text="", image=icone("seta", T.TEXTO_3, 18)).pack(side="left", padx=10)
        ctk.CTkLabel(linha, text=s["destaque"], font=fonte(20, "negrito"), text_color=T.DESTAQUE_TEXTO).pack(side="left")
        ctk.CTkLabel(linha, text=f"  ·  {s['detalhe']}", font=fonte(15), text_color=T.TEXTO_2).pack(side="left")

        caminho = str(s["caminho"])
        if len(caminho) > 70:
            caminho = "..." + caminho[-67:]
        ctk.CTkLabel(bloco, text=caminho, font=fonte(13), text_color=T.TEXTO_2, fg_color=T.LINHA_ARQ, corner_radius=10,
                     height=38).pack(pady=(14, 0), ipadx=14)

        if s["nota"]:
            self._nota(bloco, s["nota"][1], aviso=s["nota"][0] == "aviso")

        botoes = ctk.CTkFrame(bloco, fg_color="transparent")
        botoes.pack(pady=(18, 0))
        if s["abrir"]:
            botao_principal(botoes, "Abrir PDF", lambda: abrir_no_sistema(s["abrir"]), icone_nome=None).pack(side="left")
            botao_secundario(botoes, "Abrir pasta", lambda: abrir_no_sistema(s["pasta"], selecionar=True), "pasta").pack(side="left", padx=10)
        else:
            botao_principal(botoes, "Abrir pasta", lambda: abrir_no_sistema(s["pasta"], selecionar=True), icone_nome=None).pack(
                side="left", padx=(0, 10))
        botao_fantasma(botoes, s["outro"], self._recomecar).pack(side="left")

    def _nota(self, master, texto, aviso=False):
        nota = ctk.CTkFrame(master, fg_color=T.AVISO_FUNDO if aviso else "transparent",
                            border_width=1 if aviso else 0, border_color=T.AVISO_BORDA, corner_radius=10)
        nota.pack(pady=(12, 0))
        cor = T.AVISO_TEXTO if aviso else T.TEXTO_2
        ctk.CTkLabel(nota, text="", image=icone("alerta", cor, 16)).pack(side="left", padx=(12, 8), pady=8)
        ctk.CTkLabel(nota, text=texto, font=fonte(13), text_color=cor, wraplength=460, justify="left").pack(side="left", padx=(0, 12), pady=8)

    def _recomecar(self):
        self.var_senha.set("")
        self.var_senha2.set("")
        if self.ferramenta == "pdf_img":
            self.pdf_origem = None
            self._mostrar("pdf_img")
        else:
            self.lista_atual.clear()
            self._mostrar("arquivos")

    # ---- PDF → Imagem

    def _carregar_pdf_origem(self, caminho: pathlib.Path):
        try:
            with core.abrir_pdf(caminho) as doc:
                total = doc.page_count
                miniaturas = [core.miniatura(doc, i, 120) for i in range(min(total, MAX_MINIATURAS))]
        except core.ErroPDF as e:
            messagebox.showerror(NOME_APP, str(e))
            return
        self.ferramenta = "pdf_img"
        self.pdf_origem = Arquivo(caminho, _plural(total, "página", "páginas"), total)
        self.pdf_total = total
        self._miniaturas = miniaturas
        self.pdf_sel = set(range(total))
        self.var_modo_paginas.set("Todas")
        self.var_intervalo.set(core.escrever_intervalo(self.pdf_sel))

    def _tela_pdf_img(self, c):
        self._cabecalho(c, ROTULO["pdf_img"], "Converter PDF em imagens")
        if not self.pdf_origem:
            ctk.CTkLabel(c, text="Cada página escolhida vira uma imagem PNG ou JPG, salva na pasta que você escolher.",
                         font=fonte(14), text_color=T.TEXTO_2, anchor="w").pack(anchor="w")
            AreaSoltar(c, self._escolher_pdf_origem, "Solte um PDF aqui, ou ", altura=140).pack(fill="x", pady=(24, 0))
            return

        arq = self.pdf_origem
        linha = ctk.CTkFrame(c, fg_color=T.LINHA_ARQ, border_width=1, border_color=T.LINHA_ARQ_BORDA, corner_radius=12, height=48)
        linha.pack(fill="x", pady=(16, 0))
        linha.pack_propagate(False)
        ctk.CTkLabel(linha, text="PDF", width=30, height=22, corner_radius=4, font=fonte(9, "negrito"),
                     fg_color=T.PDF_SELO_FUNDO, text_color=T.PDF_SELO_TEXTO).pack(side="left", padx=(14, 12))
        ctk.CTkLabel(linha, text=arq.caminho.name, font=fonte(14, "semi"), anchor="w").pack(side="left", fill="x", expand=True)
        ctk.CTkButton(linha, text="Trocar arquivo", command=self._escolher_pdf_origem, width=10, height=30, corner_radius=8,
                      fg_color="transparent", hover_color=T.HOVER_SUAVE, text_color=T.DESTAQUE_TEXTO,
                      font=ctk.CTkFont(family=T.SEMI, size=13, underline=True)).pack(side="right", padx=8)
        ctk.CTkLabel(linha, text=f"{arq.info} · {core.formatar_tamanho(arq.tamanho)}", font=fonte(13),
                     text_color=T.TEXTO_2).pack(side="right", padx=6)

        barra = self._rodape(c)
        self.lbl_resumo_img = ctk.CTkLabel(barra, text="", font=fonte(14), text_color=T.TEXTO_2)
        self.lbl_resumo_img.pack(side="left")
        self.btn_converter = botao_principal(barra, "Converter e salvar", self._converter_imagens)
        self.btn_converter.pack(side="right")

        self.faixa_miniaturas = ctk.CTkScrollableFrame(c, orientation="horizontal", height=150, fg_color="transparent", corner_radius=0)
        self.faixa_miniaturas.pack(fill="x", pady=(12, 0))
        self._cartoes_pagina = []
        for i, pil in enumerate(self._miniaturas):
            col = ctk.CTkFrame(self.faixa_miniaturas, fg_color="transparent")
            col.pack(side="left", padx=(0, 12), pady=(4, 0))
            alt = round(pil.height * 84 / pil.width)
            moldura = ctk.CTkFrame(col, width=92, height=min(alt, 118) + 8, corner_radius=8, border_width=2,
                                   fg_color="#FFFFFF", border_color=T.LINHA_ARQ_BORDA)
            moldura.pack()
            moldura.pack_propagate(False)
            imagem = ctk.CTkImage(light_image=pil, dark_image=pil, size=(84, min(alt, 118)))
            lbl = ctk.CTkLabel(moldura, text="", image=imagem, fg_color="#FFFFFF")
            lbl.place(relx=0.5, rely=0.5, anchor="center")
            leg = ctk.CTkLabel(col, text=f"Página {i + 1}", font=fonte(12), text_color=T.TEXTO_2, height=20)
            leg.pack(pady=(4, 0))
            _clicavel([moldura, lbl, leg], lambda i=i: self._alternar_pagina(i))
            self._cartoes_pagina.append((moldura, leg))
        if self.pdf_total > MAX_MINIATURAS:
            ctk.CTkLabel(self.faixa_miniaturas, text=f"+ {self.pdf_total - MAX_MINIATURAS} páginas\n(use o campo Páginas)",
                         font=fonte(12), text_color=T.TEXTO_3, justify="left").pack(side="left", padx=8)

        opcoes = ctk.CTkFrame(c, fg_color="transparent")
        opcoes.pack(fill="x", pady=(10, 0))
        opcoes.grid_columnconfigure(2, weight=1)
        for r, (rotulo, valores, var, dica) in enumerate((
            ("Formato", FORMATOS, self.var_formato, "PNG: melhor para texto · JPG: arquivos menores"),
            ("Qualidade", QUALIDADES, self.var_qualidade, ""),
            ("Páginas", ["Todas", "Escolher"], self.var_modo_paginas, ""),
        )):
            ctk.CTkLabel(opcoes, text=rotulo, font=fonte(14, "semi"), width=92, anchor="w").grid(row=r, column=0, sticky="w", pady=5)
            segmentado(opcoes, valores, var, self._mudou_opcao_imagem).grid(row=r, column=1, sticky="w", padx=(8, 12), pady=5)
            if dica:
                ctk.CTkLabel(opcoes, text=dica, font=fonte(12), text_color=T.TEXTO_3, anchor="w").grid(row=r, column=2, sticky="w")
        self.ent_intervalo = self._entrada(opcoes, self.var_intervalo, 140)
        self.ent_intervalo.grid(row=2, column=2, sticky="w")
        self.ent_intervalo.bind("<Return>", lambda _e: self._aplicar_intervalo())
        self.ent_intervalo.bind("<FocusOut>", lambda _e: self._aplicar_intervalo(silencioso=True))
        self._pintar_paginas()

    def _mudou_opcao_imagem(self):
        if self.var_modo_paginas.get() == "Todas":
            self.pdf_sel = set(range(self.pdf_total))
            self.var_intervalo.set(core.escrever_intervalo(self.pdf_sel))
        self._pintar_paginas()

    def _alternar_pagina(self, i):
        if self.var_modo_paginas.get() == "Todas":
            self.var_modo_paginas.set("Escolher")
        if i in self.pdf_sel:
            self.pdf_sel.discard(i)
        else:
            self.pdf_sel.add(i)
        self.var_intervalo.set(core.escrever_intervalo(self.pdf_sel) if self.pdf_sel else "")
        self._pintar_paginas()

    def _aplicar_intervalo(self, silencioso=False):
        if self.tela != "pdf_img" or self.var_modo_paginas.get() != "Escolher":
            return True
        try:
            self.pdf_sel = set(core.ler_intervalo(self.var_intervalo.get(), self.pdf_total))
        except core.ErroPDF as e:
            if not silencioso:
                messagebox.showerror(NOME_APP, str(e))
            return False
        self._pintar_paginas()
        return True

    def _pintar_paginas(self):
        escolher = self.var_modo_paginas.get() == "Escolher"
        if escolher:
            self.ent_intervalo.grid()
        else:
            self.ent_intervalo.grid_remove()
        for i, (moldura, leg) in enumerate(self._cartoes_pagina):
            sel = i in self.pdf_sel
            moldura.configure(border_color=T.DESTAQUE if sel else T.LINHA_ARQ_BORDA)
            leg.configure(text_color=T.DESTAQUE_TEXTO if sel else T.TEXTO_3,
                          text=f"✓ Página {i + 1}" if sel and escolher else f"Página {i + 1}")
        n = len(self.pdf_sel)
        dpi = 150 if self.var_qualidade.get() == QUALIDADES[0] else 300
        self.lbl_resumo_img.configure(text=f"{_plural(n, 'imagem', 'imagens')} · {self.var_formato.get()} · {dpi} dpi")
        self.btn_converter.configure(state="normal" if n else "disabled", fg_color=T.DESTAQUE if n else T.ETAPA_PENDENTE)

    def _converter_imagens(self):
        if not self._aplicar_intervalo():
            return
        paginas = sorted(self.pdf_sel)
        if not paginas:
            return
        pasta = filedialog.askdirectory(parent=self, title="Em qual pasta salvar as imagens?",
                                        initialdir=str(self.pdf_origem.caminho.parent))
        if not pasta:
            return
        origem = self.pdf_origem.caminho
        formato = self.var_formato.get().lower()
        dpi = 150 if self.var_qualidade.get() == QUALIDADES[0] else 300
        self._executar(lambda prog: core.pdf_para_imagens(origem, pasta, paginas, formato, dpi, prog), str(pasta))


def main():
    if sys.platform == "win32":
        try:  # ícone próprio na barra de tarefas
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("FabioMedina.KitPDFabio")
        except Exception:
            pass
    carregar_fontes()
    tema_inicial = ler_config().get("tema", "claro")
    if tema_inicial not in ("claro", "escuro"):
        tema_inicial = "claro"
    ctk.set_appearance_mode("dark" if tema_inicial == "escuro" else "light")
    App(tema_inicial).mainloop()


if __name__ == "__main__":
    main()
