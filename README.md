# Kit PDFábio

Ferramentas de PDF que **não usam internet**: juntar e reduzir PDFs, transformar imagens em PDF e PDF em imagens.

Feito para documentos sigilosos: contratos, documentos pessoais, extratos, laudos. Tudo acontece no seu computador.

<p align="center">
  <img src="docs/inicio-claro.webp" alt="Tela inicial do Kit PDFábio com as ferramentas" width="720">
</p>

**[⬇ Baixar para Windows](https://github.com/018medina/kit-pdfabio/releases/latest/download/KitPDFabio.exe)** · Gratuito · Windows 10 e 11 · Não precisa instalar

Página do projeto: [fabiomedina.com.br/kit-pdfabio.html](https://www.fabiomedina.com.br/kit-pdfabio.html)

## Ferramentas

| | |
|---|---|
| **Juntar e reduzir** | Une vários PDFs em um só, na ordem que você definir, e reduz o arquivo até caber no limite (2, 5, 10 MB ou outro valor). Com um arquivo só, funciona como compressor. |
| **Imagem → PDF** | Fotos e prints de documentos viram um PDF, uma imagem por página. Corrige sozinho fotos de celular que viriam "deitadas". Página em A4 ou no formato da própria imagem. |
| **PDF → Imagem** | Cada página escolhida vira uma imagem PNG ou JPG, em 150 dpi (tela) ou 300 dpi (impressão). Dá para escolher as páginas clicando nas miniaturas ou digitando, por exemplo, `1-3, 5`. |
| *Em breve* | Separar páginas e girar páginas. |

Nas ferramentas que geram PDF também dá para colocar **senha** (criptografia AES-256) e **apagar informações ocultas** (autor, programa usado, datas).

<p align="center">
  <img src="docs/pdf-imagem-claro.webp" alt="PDF → Imagem: miniaturas das páginas e opções de formato e qualidade" width="49%">
  <img src="docs/imagem-pdf-escuro.webp" alt="Imagem → PDF no tema escuro: tamanho da página, tamanho máximo e senha" width="49%">
</p>

## Por que offline?

Os sites de "juntar PDF" e "converter PDF" recebem os seus arquivos nos servidores deles. Para um documento sigiloso, esse é justamente o problema.

O Kit PDFábio não envia nada para lugar nenhum, e você não precisa acreditar só na palavra do autor:

- **O código é aberto.** Está todo aqui, para quem quiser conferir.
- **A rede é bloqueada dentro do próprio programa.** Ao abrir, ele desativa as funções de conexão do Python ([`rede.py`](rede.py)). Mesmo que alguma biblioteca tentasse se conectar, não conseguiria.
- **Não ficam rastros.** O processamento é em memória. Só são criados os arquivos finais, onde você escolher. Os originais nunca são alterados, e nenhuma imagem é sobrescrita.
- **O .exe é gerado pelo GitHub Actions** a partir deste código ([`release.yml`](.github/workflows/release.yml)), e cada versão traz o SHA-256 do arquivo.

## Como usar

1. Baixe o `KitPDFabio.exe` e abra (não precisa instalar).
2. Escolha a ferramenta na tela inicial, ou simplesmente solte os arquivos na janela: PDFs abrem o Juntar, imagens abrem o Imagem → PDF.
3. Siga as etapas e escolha onde salvar.

Na primeira vez, o Windows pode mostrar **"O Windows protegeu o computador"**. Isso acontece com programas que não têm uma assinatura digital paga e não significa que tenha vírus. Clique em **Mais informações → Executar assim mesmo**.

## Como a redução funciona

Primeiro o programa só reorganiza o arquivo por dentro, sem perder qualidade. Se ainda passar do limite, ele reduz a resolução e a qualidade das imagens em degraus (de 200 dpi até 60 dpi) e para no **primeiro** degrau que cabe. O texto do PDF não é afetado: continua nítido. Se nem o degrau mais forte couber, ele salva a menor versão possível e avisa.

## Rodar ou gerar a partir do código

Precisa de Python 3.10 ou mais novo.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Para gerar o `.exe` na sua máquina, rode o `build.bat`. Mais detalhes em [COMO_GERAR_O_EXE.md](COMO_GERAR_O_EXE.md).

| Arquivo | O que é |
|---|---|
| `app.py` | Interface (CustomTkinter): tela inicial, menu e as ferramentas |
| `core.py` | Juntar, reduzir, converter imagens e páginas, senha e metadados (PyMuPDF + Pillow) |
| `rede.py` | Bloqueio de rede |
| `tema.py` / `icones.py` | Cores, fontes e ícones |
| `tests/teste_core.py` | Testes do núcleo, rodam antes de cada versão |

## Licença

[GNU AGPL v3](LICENSE). O programa usa a biblioteca [PyMuPDF](https://github.com/pymupdf/PyMuPDF), que também é AGPL. A fonte [Inter](https://github.com/rsms/inter) é distribuída sob a SIL Open Font License ([`assets/fonts/OFL.txt`](assets/fonts/OFL.txt)).

> Até a versão 2.0 este programa se chamava **Juntar PDFs**.

---

Feito por **Fábio Medina** · [fabiomedina.com.br](https://www.fabiomedina.com.br) · [LinkedIn](https://www.linkedin.com/in/fabiomedina018/)
