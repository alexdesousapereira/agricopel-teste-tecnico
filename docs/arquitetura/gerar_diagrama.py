"""Gera o arquitetura.excalidraw. Os ícones vêm de icones.json. Abra o resultado em excalidraw.com para editar."""
import json
import random
from pathlib import Path

AQUI = Path(__file__).parent
PRETO, CINZA = "#1e1e1e", "#495057"
random.seed(7)
elementos: list[dict] = []


def _novo(tipo, x, y, w, h, **extra):
    base = {
        "id": f"e{len(elementos)}", "type": tipo, "x": x, "y": y, "width": w, "height": h, "angle": 0,
        "strokeColor": PRETO, "backgroundColor": "transparent", "fillStyle": "solid", "strokeWidth": 2,
        "strokeStyle": "solid", "roughness": 1, "opacity": 100, "groupIds": [], "frameId": None, "roundness": None,
        "seed": random.randint(1, 10**9), "version": 1, "versionNonce": 1, "isDeleted": False,
        "boundElements": [], "updated": 1, "link": None, "locked": False,
    }
    elementos.append({**base, **extra})


def caixa(x, y, w, h, cor="transparent", traco="solid", borda=PRETO, redonda=True, espessura=2):
    _novo("rectangle", x, y, w, h, backgroundColor=cor, strokeStyle=traco, strokeColor=borda,
          strokeWidth=espessura, roundness={"type": 3} if redonda else None)


def texto(cx, y, conteudo, tamanho=16, cor=PRETO, alinhar="center"):
    linhas = conteudo.split("\n")
    w, h = max(map(len, linhas)) * tamanho * 0.56, len(linhas) * tamanho * 1.25
    x = cx - w / 2 if alinhar == "center" else cx
    _novo("text", x, y, w, h, strokeColor=cor, text=conteudo, originalText=conteudo, fontSize=tamanho, fontFamily=1,
          textAlign=alinhar, verticalAlign="top", containerId=None, lineHeight=1.25, baseline=tamanho, autoResize=True)


def linha(x, y, dx, dy, seta=True, cor=PRETO, traco="solid"):
    _novo("arrow" if seta else "line", x, y, abs(dx), abs(dy), points=[[0, 0], [dx, dy]], strokeColor=cor,
          strokeStyle=traco, lastCommittedPoint=None, startBinding=None, endBinding=None, startArrowhead=None,
          endArrowhead="arrow" if seta else None)


def cilindro(cx, y, cor, tampa, nome, formato, w=100, h=100, fonte=22):
    x, e = cx - w / 2, w * 0.3
    _novo("ellipse", x, y + h - e / 2, w, e, backgroundColor=cor)
    _novo("rectangle", x, y + e / 2, w, h - e / 2, backgroundColor=cor, strokeColor="transparent")
    linha(x, y + e / 2, 0, h - e / 2, seta=False)
    linha(x + w, y + e / 2, 0, h - e / 2, seta=False)
    _novo("ellipse", x, y, w, e, backgroundColor=tampa)
    texto(cx, y + h + 24, nome, fonte)
    texto(cx, y + h + 26 + fonte * 1.25, formato, 14, CINZA)


def icone(cx, cy, tamanho, arquivo):
    _novo("image", cx - tamanho / 2, cy - tamanho / 2, tamanho, tamanho, strokeColor="transparent",
          fileId=arquivo, status="saved", scale=[1, 1], crop=None)


def montar() -> None:
    caixa(20, 20, 1760, 860, espessura=4)
    texto(900, 38, "Lakehouse de Vendas na Azure", 34)

    # Terraform cria tudo o que está abaixo
    caixa(310, 96, 1440, 66, "#f3f0ff", borda="#7048e8")
    icone(352, 129, 40, "terraform")
    texto(388, 104, "Terraform", 22, "#5f3dc4", "left")
    texto(388, 134, "um comando cria o ambiente", 13, CINZA, "left")
    texto(1130, 118, "armazenamento · Data Factory · Databricks · permissões · notebooks · arquivos do case", 16, CINZA)

    # Fontes, na rede local
    caixa(50, 96, 220, 634, traco="dashed")
    texto(160, 112, "Rede local", 24)
    texto(160, 146, "arquivos do case", 14, CINZA)
    for i, (nome, detalhe, cor) in enumerate([
        ("clientes.json", "25 linhas · cadastro", "#d3f9d8"), ("produtos.csv", "42 linhas · cadastro", "#ffe8cc"),
        ("vendas.csv", "700 linhas · recorrente", "#d0ebff")]):
        y = 274 + i * 100
        caixa(66, y, 188, 76, cor)
        texto(160, y + 14, nome, 17)
        texto(160, y + 46, detalhe, 12, CINZA)

    # Data Factory orquestrando tudo
    caixa(310, 200, 1110, 530, traco="dashed")
    linha(865, 164, 0, 32, cor="#7048e8")
    texto(865, 212, "Azure Data Factory", 24)
    texto(865, 246, "orquestra as 4 camadas, lendo as abas da planilha", 15, CINZA)
    caixa(340, 280, 236, 290, traco="dotted", borda="#1971c2")
    texto(458, 290, "Data Factory", 14, "#1971c2")
    caixa(598, 280, 792, 290, traco="dotted", borda="#e8590c")
    texto(994, 290, "Processado pelo Databricks", 14, "#e8590c")

    y = 358
    linha(258, y + 55, 156, 0, traco="dashed", cor="#1971c2")
    texto(374, y + 24, "Copy", 16, "#1971c2")
    texto(380, y + 66, "vem\ndesativado", 12, "#1971c2")
    cilindro(475, y, "#74c0fc", "#d0ebff", "Landing", "formato original")
    linha(532, y + 55, 118, 0)
    icone(620, y + 20, 44, "databricks")
    cilindro(706, y, "#ffb000", "#ffd166", "Bronze", "Parquet")
    linha(762, y + 55, 208, 0)
    icone(866, y + 20, 44, "databricks")
    cilindro(1026, y, "#ced4da", "#f1f3f5", "Silver", "Delta")
    linha(1082, y + 55, 148, 0)
    icone(1156, y + 20, 44, "databricks")
    cilindro(1288, y, "#ffd43b", "#fff3bf", "Gold", "Delta")

    # Planilha, e rejeitadas
    caixa(352, 612, 44, 54, "#2f9e44")
    texto(374, 624, "X", 24, "#ffffff")
    texto(410, 616, "Orquestrador.xlsx", 17, alinhar="left")
    texto(410, 642, "uma aba por camada, com Flag 0 ou 1", 13, CINZA, "left")
    linha(1026, 548, 0, 54)
    cilindro(1026, 612, "#ffc9c9", "#ffe3e3", "", "", 44, 48, 10)
    texto(1060, 616, "Rejeitadas", 17, alinhar="left")
    texto(1060, 642, "com o motivo", 13, CINZA, "left")

    # Consumo: só o agente
    caixa(1530, 200, 220, 530, traco="dashed")
    texto(1640, 212, "Respostas", 24)
    linha(1346, y + 55, 232, 0)
    texto(1476, y + 12, "Unity Catalog", 13)
    icone(1640, y + 50, 96, "agente")
    texto(1640, y + 108, "Analista de Vendas", 18)
    texto(1640, y + 134, "agente Genie\nno Databricks", 14, CINZA)
    linha(1640, y + 218, 0, -40)
    icone(1640, y + 248, 50, "pessoas")
    texto(1640, y + 282, "A diretoria pergunta\nem português", 14, CINZA)

    # Governança
    caixa(50, 760, 1700, 96, "#f8f9fa")
    for cx, nome, detalhe in [
        (210, "ADLS Gen2", "um container por camada"), (530, "Entra ID", "identidade gerenciada"),
        (820, "Key Vault", "senha da rede local"), (1110, "Unity Catalog", "acesso por camada e por grupo"),
        (1400, "Azure Monitor", "alerta de falha e atraso"), (1640, "Git", "código do projeto")]:
        texto(cx, 778, nome, 18)
        texto(cx, 810, detalhe, 13, CINZA)


if __name__ == "__main__":
    montar()
    icones = json.loads((AQUI / "icones.json").read_text(encoding="utf-8"))
    (AQUI / "arquitetura.excalidraw").write_text(json.dumps({
        "type": "excalidraw", "version": 2, "source": "https://excalidraw.com", "elements": elementos,
        "appState": {"gridSize": None, "viewBackgroundColor": "#ffffff"}, "files": icones,
    }, ensure_ascii=False), encoding="utf-8")
