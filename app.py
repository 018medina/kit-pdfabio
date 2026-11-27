"""
Juntar PDFs 2.0: interface gráfica.

Fluxo em 3 etapas (Arquivos → Opções → Salvar), tema claro/escuro e
tela de sucesso. Funciona 100% offline.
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
from icones import circulo_etapa, icone, interruptor
from tema import fonte

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD

    _TEM_DND = True
except Exception:
    _TEM_DND = False

NOME_APP = "Juntar PDFs"
VERSAO = "2.0"
AUTOR = "Fábio Medina"
SITE = "https://fabiomedina.com.br"
SITE_TEXTO = "fabiomedina.com.br"

TAMANHOS = ["2 MB", "5 MB", "10 MB", "Outro"]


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


def _arquivo_config() -> pathlib.Path:
    base = os.environ.get("APPDATA") or str(pathlib.Path.home() / ".config")
    return pathlib.Path(base) / "JuntarPDFs" / "config.json"


def ler_config() -> dict:
    try:
        return json.loads(_arquivo_config().read_text(encoding="utf-8"))
    except Exception:
        return {}


def salvar_config(dados: dict):
    try:
        arq = _arquivo_config()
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


# ------------------------------------------------------- componentes visuais

class AreaSoltar(ctk.CTkFrame):
    """Área com borda tracejada para soltar arquivos (ou clicar e procurar)."""

    def __init__(self, master, comando, dnd_ok: bool):
        super().__init__(master, fg_color=T.FUNDO, height=64, corner_radius=0)
        self.pack_propagate(False)
        self._comando = comando
        self.canvas = tk.Canvas(self, highlightthickness=0, bd=0, height=64, cursor="hand2")
        self.canvas.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.canvas.bind("<Configure>", lambda _e: self._desenhar())

        miolo = ctk.CTkFrame(self, fg_color=T.SOLTAR_FUNDO, corner_radius=0)
        miolo.place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(miolo, text="", image=icone("upload", T.OK_ICONE, 20), fg_color=T.SOLTAR_FUNDO).pack(side="left", padx=(0, 10))
        texto = "Solte arquivos ou pastas aqui, ou " if dnd_ok else "Clique para "
        ctk.CTkLabel(miolo, text=texto, font=fonte(14), text_color=T.OK_TEXTO, fg_color=T.SOLTAR_FUNDO).pack(side="left")
        ctk.CTkLabel(
            miolo,
            text="procure no computador",
            font=ctk.CTkFont(family=T.SEMI, size=14, underline=True),
            text_color=T.DESTAQUE_TEXTO,
            fg_color=T.SOLTAR_FUNDO,
        ).pack(side="left")
        for w in [self.canvas, miolo, *miolo.winfo_children()]:
            w.bind("<Button-1>", lambda _e: self._comando())
            try:
                w.configure(cursor="hand2")
            except Exception:
                pass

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
        # fundo arredondado
        for (ax, ay, start) in ((x0, y0, 90), (x1 - 2 * r, y0, 0), (x0, y1 - 2 * r, 180), (x1 - 2 * r, y1 - 2 * r, 270)):
            c.create_arc(ax, ay, ax + 2 * r, ay + 2 * r, start=start, extent=90, fill=preenchimento, outline=preenchimento)
        c.create_rectangle(x0 + r, y0, x1 - r, y1, fill=preenchimento, outline=preenchimento)
        c.create_rectangle(x0, y0 + r, x1, y1 - r, fill=preenchimento, outline=preenchimento)
        # borda tracejada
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


class Etapa(ctk.CTkFrame):
    """Item da barra lateral: círculo numerado + título + subtítulo."""

    def __init__(self, master, numero: int, titulo: str, sub: str, ao_clicar):
        super().__init__(master, fg_color="transparent", corner_radius=10)
        self.numero = numero
        self.circulo = ctk.CTkLabel(self, text="", width=26, height=26)
        self.circulo.grid(row=0, column=0, rowspan=2, padx=(10, 12), pady=10)
        self.lbl_titulo = ctk.CTkLabel(self, text=titulo, font=fonte(14, "semi"), anchor="w", height=18)
        self.lbl_titulo.grid(row=0, column=1, sticky="sw", pady=(9, 0))
        ctk.CTkLabel(self, text=sub, font=fonte(12), text_color=T.TEXTO_3, anchor="w", height=16).grid(
            row=1, column=1, sticky="nw", pady=(0, 9)
        )
        for w in (self, self.circulo, self.lbl_titulo):
            w.bind("<Button-1>", lambda _e: ao_clicar(self.numero))

    def definir(self, estado: str):
        """estado: 'ativa', 'feita' ou 'pendente'."""
        destaque = estado in ("ativa", "feita")
        self.configure(fg_color=T.ETAPA_ATIVA if estado == "ativa" else "transparent")
        self.circulo.configure(image=circulo_etapa(
            estado, self.numero, T.DESTAQUE, T.SOBRE_DESTAQUE, T.ETAPA_PENDENTE, T.TEXTO_3,
            str(recurso("fonts", "Inter-Bold.otf")),
        ))
        self.lbl_titulo.configure(text_color=T.TEXTO if destaque else T.TEXTO_2)
        cursor = "hand2" if estado == "feita" else ""
        for w in (self, self.lbl_titulo, self.circulo):
            try:
                w.configure(cursor=cursor)
            except Exception:
                pass


def botao_principal(master, texto, comando, icone_nome="seta"):
    return ctk.CTkButton(
        master,
        text=texto,
        command=comando,
        height=46,
        corner_radius=10,
        font=fonte(15, "negrito"),
        fg_color=T.DESTAQUE,
        hover_color=T.DESTAQUE_HOVER,
        text_color=T.SOBRE_DESTAQUE,
        text_color_disabled=T.TEXTO_3,
        image=icone(icone_nome, T.SOBRE_DESTAQUE, 18, 2.4) if icone_nome else None,
        compound="right",
    )


def botao_secundario(master, texto, comando, icone_nome=None, compound="left"):
    return ctk.CTkButton(
        master,
        text=texto,
        command=comando,
        height=46,
        corner_radius=10,
        font=fonte(15, "semi"),
        fg_color=T.BOTAO_2,
        hover_color=T.BOTAO_2_HOVER,
        border_width=1,
        border_color=T.LINHA_ARQ_BORDA,
        text_color=T.TEXTO,
        image=icone(icone_nome, T.TEXTO, 17) if icone_nome else None,
        compound=compound,
    )


def botao_fantasma(master, texto, comando, icone_nome=None):
    return ctk.CTkButton(
        master,
        text=texto,
        command=comando,
        height=46,
        corner_radius=10,
        font=fonte(15, "semi"),
        fg_color="transparent",
        hover_color=T.HOVER_SUAVE,
        text_color=T.TEXTO_2,
        image=icone(icone_nome, T.TEXTO_2, 17) if icone_nome else None,
        compound="left",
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
    def __init__(self, caminho: pathlib.Path, paginas: int):
        self.caminho = caminho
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
        self.arquivos: list[Arquivo] = []
        self.tela = "arquivos"
        self.fila: queue.Queue = queue.Queue()
        self.resultado: core.Resultado | None = None
        self.destino: pathlib.Path | None = None
        self._arrasto: int | None = None
        self._linhas: list[ctk.CTkFrame] = []

        # opções (sobrevivem à troca de telas)
        self.var_limitar = ctk.BooleanVar(value=True)
        self.var_tamanho = ctk.StringVar(value="5 MB")
        self.var_outro = ctk.StringVar(value="5")
        self.var_meta = ctk.BooleanVar(value=True)
        self.var_senha_on = ctk.BooleanVar(value=False)
        self.var_senha = ctk.StringVar()
        self.var_senha2 = ctk.StringVar()
        self.var_outro.trace_add("write", lambda *_: self._atualizar_previsao())

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._montar_lateral()
        self.area = ctk.CTkFrame(self, fg_color=T.FUNDO, corner_radius=0)
        self.area.grid(row=0, column=1, sticky="nsew")
        self._mostrar("arquivos")

    # ------------------------------------------------------------ lateral

    def _montar_lateral(self):
        lado = ctk.CTkFrame(self, width=236, fg_color=T.LATERAL, corner_radius=0)
        lado.grid(row=0, column=0, sticky="ns")
        lado.grid_propagate(False)
        lado.pack_propagate(False)
        ctk.CTkFrame(self, width=1, fg_color=T.LINHA, corner_radius=0).grid(row=0, column=0, sticky="nse")

        topo = ctk.CTkFrame(lado, fg_color="transparent")
        topo.pack(fill="x", padx=(20, 14), pady=(20, 0))
        try:
            from PIL import Image

            logo = ctk.CTkImage(Image.open(recurso("icone.png")), size=(28, 28))
            ctk.CTkLabel(topo, text="", image=logo).pack(side="left")
        except Exception:
            pass
        ctk.CTkLabel(topo, text=NOME_APP, font=fonte(15, "negrito")).pack(side="left", padx=(9, 0))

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

        etapas = ctk.CTkFrame(lado, fg_color="transparent")
        etapas.pack(fill="x", padx=16, pady=(26, 0))
        self.etapas = []
        for i, (titulo, sub) in enumerate(
            [("Arquivos", "Escolha e ordene"), ("Opções", "Tamanho, senha"), ("Salvar", "Onde guardar")], start=1
        ):
            e = Etapa(etapas, i, titulo, sub, self._clicar_etapa)
            e.pack(fill="x", pady=2)
            self.etapas.append(e)

        # base da lateral (de baixo para cima)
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
        nome = ctk.CTkLabel(info, text=AUTOR, font=fonte(13, "semi"), anchor="w", height=18, cursor="hand2")
        nome.pack(anchor="w")
        nome.bind("<Button-1>", lambda _e: webbrowser.open(SITE))
        ctk.CTkLabel(info, text="Aponte a câmera", font=fonte(12), text_color=T.TEXTO_2, anchor="w", height=17).pack(anchor="w")

        offline = ctk.CTkFrame(lado, fg_color=T.OK_FUNDO, border_width=1, border_color=T.OK_BORDA, corner_radius=12)
        offline.pack(side="bottom", fill="x", padx=16)
        ctk.CTkLabel(offline, text="", image=icone("escudo", T.OK_ICONE, 20)).pack(side="left", anchor="n", padx=(12, 8), pady=12)
        txt = ctk.CTkFrame(offline, fg_color="transparent")
        txt.pack(side="left", fill="x", expand=True, pady=10, padx=(0, 10))
        ctk.CTkLabel(txt, text="Modo offline", font=fonte(12, "semi"), text_color=T.OK_TITULO, anchor="w", height=17).pack(anchor="w")
        ctk.CTkLabel(
            txt,
            text="Internet bloqueada. Seus arquivos não saem do computador.",
            font=fonte(12),
            text_color=T.OK_TEXTO,
            anchor="w",
            justify="left",
            wraplength=150,
        ).pack(anchor="w")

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

    def _atualizar_etapas(self):
        atual = {"arquivos": 1, "opcoes": 2, "processando": 3, "sucesso": 4}[self.tela]
        for e in self.etapas:
            if self.tela == "sucesso" or e.numero < atual:
                e.definir("feita")
            elif e.numero == atual:
                e.definir("ativa")
            else:
                e.definir("pendente")

    def _clicar_etapa(self, numero: int):
        if self.tela in ("processando",):
            return
        if numero == 1 and self.tela in ("opcoes", "sucesso"):
            self._mostrar("arquivos")
        elif numero == 2 and self.tela == "sucesso" and self.arquivos:
            self._mostrar("opcoes")

    # ------------------------------------------------------------ telas

    def _mostrar(self, tela: str):
        self.tela = tela
        for w in self.area.winfo_children():
            w.destroy()
        conteudo = ctk.CTkFrame(self.area, fg_color="transparent")
        conteudo.pack(fill="both", expand=True, padx=30, pady=(26, 22))
        {"arquivos": self._tela_arquivos, "opcoes": self._tela_opcoes,
         "processando": self._tela_processando, "sucesso": self._tela_sucesso}[tela](conteudo)
        self._atualizar_etapas()
        if self.dnd_ok:
            self._registrar_drop(self)

    def _cabecalho(self, master, rotulo: str, titulo: str, sub: str = ""):
        ctk.CTkLabel(master, text=rotulo, font=fonte(12, "semi"), text_color=T.DESTAQUE_TEXTO, anchor="w", height=16).pack(anchor="w")
        ctk.CTkLabel(master, text=titulo, font=fonte(24, "negrito"), anchor="w").pack(anchor="w", pady=(4, 0))
        if sub:
            ctk.CTkLabel(master, text=sub, font=fonte(14), text_color=T.TEXTO_2, anchor="w").pack(anchor="w")

    def _rodape(self, master) -> ctk.CTkFrame:
        rodape = ctk.CTkFrame(master, fg_color="transparent")
        rodape.pack(side="bottom", fill="x")
        ctk.CTkFrame(rodape, height=1, fg_color=T.LINHA, corner_radius=0).pack(fill="x", pady=(0, 16))
        barra = ctk.CTkFrame(rodape, fg_color="transparent")
        barra.pack(fill="x")
        return barra

    def _resumo(self) -> str:
        total = sum(a.tamanho for a in self.arquivos)
        paginas = sum(a.paginas for a in self.arquivos)
        return f"{core.formatar_tamanho(total)} · {_plural(paginas, 'página', 'páginas')}"

    # ---- etapa 1

    def _tela_arquivos(self, c):
        self._cabecalho(c, "ETAPA 1 DE 3", "Quais PDFs você quer juntar?",
                        "Eles serão unidos na ordem abaixo. Arraste para reordenar.")
        AreaSoltar(c, self._escolher_arquivos, self.dnd_ok).pack(fill="x", pady=(18, 0))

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
        if not self.arquivos:
            ctk.CTkLabel(self.lista, text="Nenhum arquivo ainda.", font=fonte(14), text_color=T.TEXTO_3).grid(
                row=0, column=0, pady=40
            )
        for i, arq in enumerate(self.arquivos):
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
            pag = ctk.CTkLabel(linha, text=f"{arq.paginas} pág.", font=fonte(12), text_color=T.TEXTO_3, width=56, anchor="e")
            pag.grid(row=0, column=3)
            tam = ctk.CTkLabel(linha, text=core.formatar_tamanho(arq.tamanho), font=fonte(13), text_color=T.TEXTO_2, width=70, anchor="e")
            tam.grid(row=0, column=4, padx=(0, 6))
            ctk.CTkButton(
                linha, text="", width=30, height=30, corner_radius=8, fg_color="transparent", hover_color=T.HOVER_SUAVE,
                image=icone("x", T.TEXTO_3, 13, 2.2), command=lambda i=i: self._remover(i),
            ).grid(row=0, column=5, padx=(0, 8))
            for w in (linha, grip, num, lbl_nome, pag, tam):
                w.bind("<ButtonPress-1>", lambda _e, i=i: self._arrasto_inicio(i))
                w.bind("<B1-Motion>", self._arrasto_movendo)
                w.bind("<ButtonRelease-1>", self._arrasto_fim)
                try:
                    w.configure(cursor="fleur")
                except Exception:
                    pass
            self._linhas.append(linha)

        n = len(self.arquivos)
        if n:
            self.lbl_resumo.configure(text=f"{_plural(n, 'arquivo', 'arquivos')} · {self._resumo()}")
            self.lbl_resumo.configure(font=fonte(14))
        else:
            self.lbl_resumo.configure(text="Adicione pelo menos um PDF")
        self.btn_continuar.configure(state="normal" if n else "disabled",
                                     fg_color=T.DESTAQUE if n else T.ETAPA_PENDENTE)
        if self.dnd_ok:
            self._registrar_drop(self.lista)

    # arrastar para reordenar
    def _arrasto_inicio(self, i):
        self._arrasto = i

    def _linha_sob(self, y_root):
        if not self._linhas:
            return None
        for i, linha in enumerate(self._linhas):
            topo = linha.winfo_rooty()
            if y_root < topo + linha.winfo_height():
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
        if alvo is not None and alvo != origem:
            self.arquivos.insert(alvo, self.arquivos.pop(origem))
        self._desenhar_lista()

    def _remover(self, i):
        del self.arquivos[i]
        self._desenhar_lista()

    def _escolher_arquivos(self):
        caminhos = filedialog.askopenfilenames(
            parent=self, title="Escolha os PDFs", filetypes=[("Arquivos PDF", "*.pdf"), ("Todos os arquivos", "*.*")]
        )
        if caminhos:
            self._adicionar(caminhos)

    def _adicionar(self, caminhos):
        ignorados, protegidos = [], []

        def incluir(p: pathlib.Path):
            if p.is_dir():
                for filho in sorted(p.glob("*.pdf"), key=lambda x: x.name.lower()):
                    incluir(filho)
                return
            if p.suffix.lower() != ".pdf" or not p.is_file():
                ignorados.append(p.name)
                return
            if any(a.caminho == p for a in self.arquivos):
                return
            try:
                with pymupdf.open(p) as doc:
                    if doc.needs_pass:
                        protegidos.append(p.name)
                        return
                    paginas = doc.page_count
            except Exception:
                ignorados.append(p.name)
                return
            self.arquivos.append(Arquivo(p, paginas))

        for c in caminhos:
            incluir(pathlib.Path(c))
        if self.tela != "arquivos":
            self._mostrar("arquivos")
        else:
            self._desenhar_lista()
        if protegidos:
            messagebox.showwarning(NOME_APP, "Estes PDFs têm senha e não podem ser usados. "
                                   "Tire a senha deles e tente de novo:\n\n" + "\n".join(protegidos[:10]))
        if ignorados:
            messagebox.showwarning(NOME_APP, "Estes arquivos não são PDF (ou estão danificados) e foram ignorados:\n\n"
                                   + "\n".join(ignorados[:10]))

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
            self._adicionar(self.tk.splitlist(evento.data))
        return evento.action

    # ---- etapa 2

    def _cartao_opcao(self, master, titulo, descricao, variavel, ao_mudar=None):
        cartao = ctk.CTkFrame(master, fg_color=T.LINHA_ARQ, border_width=1, border_color=T.LINHA_ARQ_BORDA, corner_radius=12)
        cartao.pack(fill="x", pady=(0, 10))
        cartao.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(cartao, text=titulo, font=fonte(15, "semi"), anchor="w").grid(row=0, column=0, sticky="w", padx=18, pady=(14, 0))
        ctk.CTkLabel(cartao, text=descricao, font=fonte(13), text_color=T.TEXTO_2, anchor="w", justify="left").grid(
            row=1, column=0, sticky="w", padx=18, pady=(0, 14))
        Interruptor(cartao, variavel, ao_mudar).grid(row=0, column=1, rowspan=2, padx=(10, 18))
        return cartao

    def _entrada(self, master, variavel, largura, **kw):
        return ctk.CTkEntry(master, textvariable=variavel, width=largura, height=38, corner_radius=8, font=fonte(14),
                            fg_color=T.ENTRADA, border_color=T.ENTRADA_BORDA, text_color=T.TEXTO, **kw)

    def _tela_opcoes(self, c):
        self._cabecalho(c, "ETAPA 2 DE 3", "Como o PDF deve ficar?", "Ajuste as opções e depois escolha onde salvar.")

        barra = self._rodape(c)
        botao_fantasma(barra, "Voltar", lambda: self._mostrar("arquivos"), "voltar").pack(side="left")
        botao_principal(barra, "Juntar e salvar" if len(self.arquivos) > 1 else "Reduzir e salvar", self._iniciar).pack(side="right")
        self.lbl_previsao = ctk.CTkLabel(barra, text="", font=fonte(14), text_color=T.TEXTO_2)
        self.lbl_previsao.pack(side="right", padx=16)

        corpo = ctk.CTkFrame(c, fg_color="transparent", corner_radius=0)
        corpo.pack(fill="both", expand=True, pady=(18, 14))

        # tamanho
        cartao = self._cartao_opcao(corpo, "Tamanho máximo", "Reduz a qualidade das imagens só o necessário para caber.",
                                    self.var_limitar, self._sincronizar_opcoes)
        self.linha_tamanho = ctk.CTkFrame(cartao, fg_color="transparent")
        self.linha_tamanho.grid(row=2, column=0, columnspan=2, sticky="w", padx=18, pady=(0, 16))
        ctk.CTkSegmentedButton(
            self.linha_tamanho, values=TAMANHOS, variable=self.var_tamanho, height=34, corner_radius=9, font=fonte(13, "semi"),
            fg_color=T.TEMA_FUNDO, unselected_color=T.TEMA_FUNDO, unselected_hover_color=T.HOVER_SUAVE,
            selected_color=T.TEMA_SELECIONADO, selected_hover_color=T.TEMA_SELECIONADO, text_color=T.TEXTO,
            command=lambda _v: self._sincronizar_opcoes(),
        ).pack(side="left")
        self.ent_outro = self._entrada(self.linha_tamanho, self.var_outro, 64, justify="center")
        self.lbl_mb = ctk.CTkLabel(self.linha_tamanho, text="MB", font=fonte(14), text_color=T.TEXTO_2)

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
        total = core.formatar_tamanho(sum(a.tamanho for a in self.arquivos))
        limite = self._limite_mb()
        if limite:
            texto = f"{total}  →  até {limite:g} MB".replace(".", ",")
        else:
            texto = f"{_plural(len(self.arquivos), 'arquivo', 'arquivos')} · {total}"
        self.lbl_previsao.configure(text=texto)

    # ---- etapa 3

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

        primeiro = self.arquivos[0].caminho
        sugestao = f"{primeiro.stem}_reduzido.pdf" if len(self.arquivos) == 1 else "PDFs_unidos.pdf"
        destino = filedialog.asksaveasfilename(
            parent=self, title="Onde salvar o PDF?", initialdir=str(primeiro.parent), initialfile=sugestao,
            defaultextension=".pdf", filetypes=[("Arquivo PDF", "*.pdf")],
        )
        if not destino:
            return
        self.destino = pathlib.Path(destino)
        self._mostrar("processando")
        threading.Thread(
            target=self._trabalho,
            args=([a.caminho for a in self.arquivos], self.destino, limite, self.var_meta.get(), senha),
            daemon=True,
        ).start()
        self.after(100, self._ler_fila)

    def _tela_processando(self, c):
        self._cabecalho(c, "ETAPA 3 DE 3", "Preparando seu PDF...")
        meio = ctk.CTkFrame(c, fg_color="transparent")
        meio.pack(fill="both", expand=True)
        bloco = ctk.CTkFrame(meio, fg_color="transparent")
        bloco.place(relx=0.5, rely=0.45, anchor="center", relwidth=0.8)
        ctk.CTkLabel(bloco, text=str(self.destino), font=fonte(13), text_color=T.TEXTO_3).pack()
        self.barra = ctk.CTkProgressBar(bloco, height=10, corner_radius=5, progress_color=T.DESTAQUE, fg_color=T.TEMA_FUNDO)
        self.barra.set(0)
        self.barra.pack(fill="x", pady=(16, 10))
        self.lbl_status = ctk.CTkLabel(bloco, text="Começando...", font=fonte(14), text_color=T.TEXTO_2)
        self.lbl_status.pack()

    def _trabalho(self, arquivos, destino, limite, remover_meta, senha):
        try:
            r = core.processar(arquivos, destino, limite, remover_meta, senha,
                               progresso=lambda f, m: self.fila.put(("progresso", f, m)))
            self.fila.put(("fim", r))
        except core.ErroPDF as e:
            self.fila.put(("erro", str(e)))
        except Exception as e:
            self.fila.put(("erro", f"Erro inesperado:\n{e}"))

    def _ler_fila(self):
        try:
            while True:
                msg = self.fila.get_nowait()
                if msg[0] == "progresso":
                    self.barra.set(msg[1])
                    self.lbl_status.configure(text=msg[2])
                elif msg[0] == "fim":
                    self.resultado = msg[1]
                    self._mostrar("sucesso")
                    return
                elif msg[0] == "erro":
                    self._mostrar("opcoes")
                    messagebox.showerror(NOME_APP, msg[1])
                    return
        except queue.Empty:
            pass
        self.after(100, self._ler_fila)

    # ---- sucesso

    def _tela_sucesso(self, c):
        r = self.resultado
        ctk.CTkLabel(c, text="CONCLUÍDO", font=fonte(12, "semi"), text_color=T.DESTAQUE_TEXTO, anchor="w", height=16).pack(anchor="w")

        # assinatura (embaixo)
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
        ctk.CTkLabel(bloco, text="Seu PDF está pronto!", font=fonte(26, "negrito")).pack(pady=(16, 0))

        linha = ctk.CTkFrame(bloco, fg_color="transparent")
        linha.pack(pady=(6, 0))
        ctk.CTkLabel(linha, text=core.formatar_tamanho(r.tamanho_original), font=ctk.CTkFont(family=T.REGULAR, size=15, overstrike=True),
                     text_color=T.TEXTO_2).pack(side="left")
        ctk.CTkLabel(linha, text="", image=icone("seta", T.TEXTO_3, 18)).pack(side="left", padx=10)
        ctk.CTkLabel(linha, text=core.formatar_tamanho(r.tamanho_final), font=fonte(20, "negrito"),
                     text_color=T.DESTAQUE_TEXTO).pack(side="left")
        ctk.CTkLabel(linha, text=f"  ·  {_plural(r.paginas, 'página', 'páginas')}", font=fonte(15), text_color=T.TEXTO_2).pack(side="left")

        caminho = str(r.destino)
        if len(caminho) > 70:
            caminho = "..." + caminho[-67:]
        ctk.CTkLabel(bloco, text=caminho, font=fonte(13), text_color=T.TEXTO_2, fg_color=T.LINHA_ARQ, corner_radius=10,
                     height=38).pack(pady=(14, 0), ipadx=14)

        if not r.atingiu_limite:
            self._nota(bloco, "alerta", "Não coube no limite escolhido: há muitas páginas escaneadas. "
                       "Tente um limite maior ou divida em dois PDFs.", aviso=True)
        elif r.reduziu_qualidade:
            self._nota(bloco, "alerta", "Para caber no limite, a qualidade das imagens foi reduzida. "
                       "Abra o PDF e confira se está tudo legível.")

        botoes = ctk.CTkFrame(bloco, fg_color="transparent")
        botoes.pack(pady=(18, 0))
        botao_principal(botoes, "Abrir PDF", lambda: abrir_no_sistema(r.destino), icone_nome=None).pack(side="left")
        botao_secundario(botoes, "Abrir pasta", lambda: abrir_no_sistema(r.destino, selecionar=True), "pasta").pack(side="left", padx=10)
        botao_fantasma(botoes, "Juntar outros", self._recomecar).pack(side="left")

    def _nota(self, master, nome_icone, texto, aviso=False):
        nota = ctk.CTkFrame(master, fg_color=T.AVISO_FUNDO if aviso else "transparent",
                            border_width=1 if aviso else 0, border_color=T.AVISO_BORDA, corner_radius=10)
        nota.pack(pady=(12, 0))
        cor = T.AVISO_TEXTO if aviso else T.TEXTO_2
        ctk.CTkLabel(nota, text="", image=icone(nome_icone, cor, 16)).pack(side="left", padx=(12, 8), pady=8)
        ctk.CTkLabel(nota, text=texto, font=fonte(13), text_color=cor, wraplength=460, justify="left").pack(side="left", padx=(0, 12), pady=8)

    def _recomecar(self):
        self.arquivos.clear()
        self.resultado = None
        self.var_senha.set("")
        self.var_senha2.set("")
        self._mostrar("arquivos")


def main():
    if sys.platform == "win32":
        try:  # ícone próprio na barra de tarefas
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("FabioMedina.JuntarPDFs")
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
