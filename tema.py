"""
Cores e fontes do programa.

Cada cor é um par (tema claro, tema escuro). O CustomTkinter troca sozinho
entre os dois quando o tema muda.
"""
import customtkinter as ctk

FUNDO = ("#F6F7F9", "#0E1116")
LATERAL = ("#FFFFFF", "#12161C")
LINHA = ("#E4E7EC", "#1E232C")

TEXTO = ("#1A1D24", "#E8EBF0")
TEXTO_2 = ("#545B68", "#A3ACBA")
TEXTO_3 = ("#737A87", "#8A93A3")

DESTAQUE = ("#0E8C63", "#3DD6A3")
DESTAQUE_HOVER = ("#0B7653", "#34C394")
DESTAQUE_TEXTO = ("#0B7A56", "#3DD6A3")  # destaque usado como cor de texto
SOBRE_DESTAQUE = ("#FFFFFF", "#06130E")  # texto em cima do botão principal

OK_FUNDO = ("#EAF7F1", "#0F1F19")
OK_BORDA = ("#C9E9DA", "#1F3B31")
OK_ICONE = ("#0E8C63", "#5EE0B5")
OK_TEXTO = ("#2F5C49", "#B9F2DC")
OK_TITULO = ("#12422F", "#E6FBF2")

SOLTAR_FUNDO = ("#F2FAF6", "#0F1A16")
SOLTAR_BORDA = ("#8FD0B5", "#2F5E4D")
SOLTAR_BORDA_ATIVA = ("#0E8C63", "#3DD6A3")

LINHA_ARQ = ("#FFFFFF", "#151A21")
LINHA_ARQ_BORDA = ("#E4E7EC", "#1E232C")
LINHA_ARQ_ARRASTANDO = ("#EEF6F2", "#1A2A24")
GRIP = ("#B5BBC5", "#4A5262")

CARTAO = ("#F6F7F9", "#171C24")
CARTAO_BORDA = ("#E4E7EC", "#1E232C")
ETAPA_ATIVA = ("#EEF6F2", "#1A2029")
ETAPA_PENDENTE = ("#C9CED6", "#3A4250")

BOTAO_2 = ("#FFFFFF", "#151A21")
BOTAO_2_HOVER = ("#F0F2F5", "#1C222B")
HOVER_SUAVE = ("#EEF0F3", "#1C222B")

AVISO_FUNDO = ("#FFF6E5", "#2A2210")
AVISO_BORDA = ("#F3D79B", "#4A3B17")
AVISO_TEXTO = ("#7A5410", "#F5D58A")

TEMA_FUNDO = ("#EEF0F3", "#1E242E")
TEMA_SELECIONADO = ("#FFFFFF", "#2E3644")

ENTRADA = ("#FFFFFF", "#151A21")
ENTRADA_BORDA = ("#D5D9E0", "#2A313C")

# Fontes: a Inter vai embutida no programa (assets/fonts). Se não carregar,
# o Tk usa a fonte padrão do sistema.
REGULAR = "Inter"
MEDIA = "Inter Medium"
SEMI = "Inter SemiBold"


def fonte(tamanho: int, peso: str = "regular") -> ctk.CTkFont:
    familia = {"regular": REGULAR, "media": MEDIA, "semi": SEMI, "negrito": REGULAR}[peso]
    return ctk.CTkFont(family=familia, size=tamanho, weight="bold" if peso == "negrito" else "normal")

NOVO_FUNDO = ("#E3F4EC", "#123227")
MENU_ATIVO = ("#EEF6F2", "#1A2029")
PDF_SELO_FUNDO = "#FDECEC"
PDF_SELO_TEXTO = "#C0392B"
