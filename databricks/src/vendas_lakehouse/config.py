"""Caminhos do Data Lake. Nenhuma credencial passa por aqui."""
from dataclasses import dataclass

CAMADAS = ("landing", "bronze", "silver", "gold", "controle")


@dataclass(frozen=True)
class Lake:
    """Monta o caminho das tabelas a partir de um modelo com o marcador ``{camada}``.

    Exemplo na Azure: ``abfss://{camada}@<conta>.dfs.core.windows.net``.
    """

    modelo: str

    def __post_init__(self) -> None:
        if "{camada}" not in self.modelo:
            raise ValueError("base_path precisa conter o marcador {camada}")

    def caminho(self, camada: str, tabela: str) -> str:
        if camada not in CAMADAS:
            raise ValueError(f"Camada desconhecida: {camada}")
        return f"{self.modelo.format(camada=camada).rstrip('/')}/{tabela}"
