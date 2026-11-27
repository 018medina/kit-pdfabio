# Juntar PDFs

Junte vários PDFs em um só e reduza o tamanho do arquivo **sem enviar nada para a internet**.

Feito para documentos sigilosos: contratos, documentos pessoais, extratos, laudos. Tudo acontece no seu computador.

<p align="center">
  <img src="docs/claro-arquivos.webp" alt="Tela inicial do Juntar PDFs, com a lista de arquivos" width="720">
</p>

**[⬇ Baixar para Windows](https://github.com/018medina/juntar-pdfs/releases/latest/download/JuntarPDFs.exe)** · Gratuito · Windows 10 e 11 · Não precisa instalar

Página do projeto: [fabiomedina.com.br/juntar-pdfs.html](https://www.fabiomedina.com.br/juntar-pdfs.html)

## Por que offline?

Os sites de "juntar PDF" recebem os seus arquivos nos servidores deles. Para um documento sigiloso, esse é justamente o problema.

O Juntar PDFs não envia nada para lugar nenhum, e você não precisa acreditar só na palavra do autor:

- **O código é aberto.** Está todo aqui, para quem quiser conferir.
- **A rede é bloqueada dentro do próprio programa.** Ao abrir, ele desativa as funções de conexão do Python ([`rede.py`](rede.py)). Mesmo que alguma biblioteca tentasse se conectar, não conseguiria.
- **Não ficam rastros.** O processamento é todo em memória. O único arquivo criado é o PDF final, no lugar que você escolher. Os originais nunca são alterados.
- **O .exe é gerado pelo GitHub Actions** a partir deste código ([`release.yml`](.github/workflows/release.yml)), e cada versão traz o SHA-256 do arquivo.

## O que ele faz

- Junta quantos PDFs você quiser, na ordem que você definir (é só arrastar).
- Reduz o arquivo até caber no limite escolhido (2, 5, 10 MB ou outro valor), diminuindo a qualidade das imagens **só o necessário**.
- Apaga informações ocultas (autor, programa usado, datas).
- Protege o PDF final com senha (criptografia AES-256).
- Com um arquivo só, funciona como compressor de PDF.
- Tema claro e escuro.

<p align="center">
  <img src="docs/claro-opcoes.webp" alt="Tela de opções: tamanho máximo, apagar informações ocultas e senha" width="49%">
  <img src="docs/escuro-sucesso.webp" alt="Tela de sucesso no tema escuro, mostrando 26,1 MB reduzidos para 4,4 MB" width="49%">
</p>

## Como usar

1. Baixe o `JuntarPDFs.exe` e abra (não precisa instalar).
2. Arraste os PDFs para a janela e arrume a ordem.
3. Escolha o tamanho máximo e as opções.
4. Clique em **Juntar e salvar** e escolha onde guardar.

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
| `app.py` | Interface (CustomTkinter) |
| `core.py` | Juntar, reduzir, apagar metadados e colocar senha (PyMuPDF) |
| `rede.py` | Bloqueio de rede |
| `tema.py` / `icones.py` | Cores, fontes e ícones |
| `tests/teste_core.py` | Teste do núcleo, roda antes de cada versão |

## Licença

[GNU AGPL v3](LICENSE). O programa usa a biblioteca [PyMuPDF](https://github.com/pymupdf/PyMuPDF), que também é AGPL. A fonte [Inter](https://github.com/rsms/inter) é distribuída sob a SIL Open Font License ([`assets/fonts/OFL.txt`](assets/fonts/OFL.txt)).

---

Feito por **Fábio Medina** · [fabiomedina.com.br](https://www.fabiomedina.com.br) · [LinkedIn](https://www.linkedin.com/in/fabiomedina018/)
