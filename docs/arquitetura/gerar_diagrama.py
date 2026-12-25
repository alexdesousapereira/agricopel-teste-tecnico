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
    caixa(20, 20, 1760, 760, espessura=4)
    texto(900, 42, "Lakehouse de Vendas na Azure", 34)

    # Fontes
    caixa(50, 130, 220, 500, traco="dashed")
    texto(160, 144, "Fontes", 24)
    for i, (nome, detalhe, cor) in enumerate([
        ("clientes.json", "25 linhas · cadastro", "#d3f9d8"), ("produtos.csv", "42 linhas · cadastro", "#ffe8cc"),
        ("vendas.csv", "700 linhas · recorrente", "#d0ebff")]):
        y = 210 + i * 100
        caixa(66, y, 188, 76, cor)
        texto(160, y + 14, nome, 17)
        texto(160, y + 46, detalhe, 12, CINZA)

    # Data Factory orquestrando tudo
    caixa(310, 130, 1110, 500, traco="dashed")
    texto(865, 144, "Azure Data Factory", 24)
    texto(865, 178, "orquestra as 4 camadas, lendo as abas da planilha", 15, CINZA)
    caixa(340, 212, 470, 280, traco="dotted", borda="#1971c2")
    texto(575, 222, "Processado pelo Data Factory", 16, "#1971c2")
    caixa(900, 212, 490, 280, traco="dotted", borda="#e8590c")
    texto(1145, 222, "Processado pelo Databricks", 16, "#e8590c")

    y = 290
    linha(258, y + 55, 152, 0)
    texto(376, y + 24, "Copy", 14)
    cilindro(465, y, "#74c0fc", "#d0ebff", "Landing", "formato original")
    linha(522, y + 55, 128, 0)
    texto(586, y + 24, "Data Flow", 14)
    cilindro(706, y, "#ffb000", "#ffd166", "Bronze", "Parquet")
    linha(762, y + 55, 208, 0)
    icone(866, y + 20, 44, "databricks")
    cilindro(1026, y, "#ced4da", "#f1f3f5", "Silver", "Parquet")
    linha(1082, y + 55, 148, 0)
    icone(1156, y + 20, 44, "databricks")
    cilindro(1288, y, "#ffd43b", "#fff3bf", "Gold", "Delta")

    # Planilha, rejeitadas e controle
    caixa(352, 522, 44, 54, "#2f9e44")
    texto(374, 534, "X", 24, "#ffffff")
    texto(410, 526, "Orquestrador.xlsx", 17, alinhar="left")
    texto(410, 552, "uma aba por camada", 13, CINZA, "left")
    cilindro(960, 522, "#ffc9c9", "#ffe3e3", "", "", 44, 48, 10)
    texto(994, 526, "Rejeitadas", 17, alinhar="left")
    texto(994, 552, "com o motivo", 13, CINZA, "left")
    cilindro(1196, 522, "#c5f6fa", "#e3fafc", "", "", 44, 48, 10)
    texto(1230, 526, "Controle", 17, alinhar="left")
    texto(1230, 552, "arquivos, contagens\ne validações", 13, CINZA, "left")

    # Consumo
    caixa(1530, 130, 220, 500, traco="dashed")
    texto(1640, 144, "Consumo", 24)
    linha(1346, y + 55, 240, 0)
    texto(1476, y + 12, "SQL\nWarehouse", 13)
    icone(1640, 214, 50, "sql")
    texto(1640, 244, "Relatórios 01 e 02", 15)
    linha(1548, y + 55, 0, -131, seta=False)
    linha(1548, 214, 58, 0)
    icone(1640, y + 55, 66, "powerbi")
    texto(1640, 388, "Power BI", 20)
    linha(1640, 420, 0, 34)
    icone(1640, 486, 50, "pessoas")
    texto(1640, 520, "Diretoria estratégica\ne analistas", 14, CINZA)

    # Governança
    caixa(50, 660, 1700, 96, "#f8f9fa")
    for cx, nome, detalhe in [
        (250, "ADLS Gen2", "um container por camada"), (590, "Entra ID", "identidade gerenciada, sem senha no código"),
        (985, "Unity Catalog", "acesso por camada e por grupo"), (1310, "Azure Monitor", "alerta de falha e atraso"),
        (1600, "Git", "código e definições do ADF")]:
        texto(cx, 678, nome, 18)
        texto(cx, 710, detalhe, 13, CINZA)


if __name__ == "__main__":
    montar()
    icones = json.loads((AQUI / "icones.json").read_text(encoding="utf-8"))
    (AQUI / "arquitetura.excalidraw").write_text(json.dumps({
        "type": "excalidraw", "version": 2, "source": "https://excalidraw.com", "elements": elementos,
        "appState": {"gridSize": None, "viewBackgroundColor": "#ffffff"}, "files": icones,
    }, ensure_ascii=False), encoding="utf-8")
