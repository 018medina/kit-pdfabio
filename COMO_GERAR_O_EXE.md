# Juntar PDFs 2.0: como gerar o .exe

## Arquivos

| Arquivo | O que é |
|---|---|
| `app.py` | Interface: barra lateral com etapas, as 4 telas (Arquivos, Opções, Processando, Sucesso), tema claro/escuro |
| `tema.py` | Todas as cores (par claro/escuro) e as fontes. Para mudar o visual, é aqui |
| `icones.py` | Ícones e interruptores desenhados em tempo de execução (sem arquivos de imagem) |
| `core.py` | Juntar, reduzir, apagar metadados e colocar senha. Tudo em memória, sem arquivos temporários |
| `rede.py` | Bloqueia qualquer conexão de rede assim que o programa abre |
| `assets/` | Ícone, QR code do site e a fonte Inter (com a licença OFL) |
| `build.bat` | Gera o .exe |
| `LEIA-ME.txt` | Instruções para quem vai usar (mande junto com o .exe) |

## Gerar o .exe (Windows)

1. Python 3.10 ou mais novo instalado, com **"Add python.exe to PATH"** marcado.
2. Dê dois cliques no `build.bat`.
   - Ele cria um `.venv` (ou reaproveita o que já existe) e instala as bibliotecas. É a única etapa que usa internet.
   - Leva de 1 a 3 minutos.
3. O programa sai em `dist\JuntarPDFs.exe` (cerca de 44 MB). Mande só ele e o `LEIA-ME.txt`.

## Rodar sem gerar o .exe (para testar alterações)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

## Publicar uma versão nova

1. Atualize `VERSAO` no `app.py` e faça o commit na `main`.
2. No GitHub: **Releases → Draft a new release**, crie a tag (ex.: `v2.1.0`) e clique em **Publish release**.
3. O GitHub Actions gera o `JuntarPDFs.exe` e anexa na Release, com o SHA-256 na descrição.

## Ajustes comuns

- **Cores**: `tema.py`. Cada cor é um par `("claro", "escuro")`.
- **Nome, versão e site**: constantes no topo do `app.py` (`VERSAO`, `AUTOR`, `SITE`).
- **QR code**: `assets/qr.png`. Se o site mudar, gere outro (por exemplo, com a biblioteca `segno`).
- **Níveis de redução**: lista `NIVEIS` no início do `core.py`, no formato (dpi, qualidade JPEG).
- **Tema salvo**: fica em `%APPDATA%\JuntarPDFs\config.json`. Apagar esse arquivo volta para o tema claro.

## Observações

- **SmartScreen/antivírus**: .exe do PyInstaller sem assinatura digital pode gerar aviso ou falso positivo. Se algum antivírus bloquear, troque `--onefile` por `--onedir` no `build.bat`.
- **Licenças**: PyMuPDF é AGPL (distribuindo com o código-fonte junto, está atendida). A fonte Inter é OFL, e a licença vai em `assets/fonts/OFL.txt`.
- **Versões fixas** no `requirements.txt` foram as testadas. O PyMuPDF está na 1.28.2 de propósito, porque a linha 2.x traz modelos de IA e deixa o .exe com mais de 100 MB.
