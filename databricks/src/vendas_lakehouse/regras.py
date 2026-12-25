"""Regras de limpeza, qualidade e deduplicação das vendas. Funções puras, sem leitura ou escrita."""
from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F

COLUNAS_ORIGEM = [
    "produto", "pais", "tipo_cliente", "quantidade", "preco_unitario",
    "valor_total", "data_venda", "mes", "ano",
]
COLUNAS_LINHAGEM = ["_arquivo_origem", "_linha_origem", "_dt_ingestao"]

ESQUEMA_REJEITADAS = (
    "motivos_rejeicao array<string>, id_venda string, "
    + ", ".join(f"{c}_original string" for c in COLUNAS_ORIGEM)
    + ", _arquivo_origem string, _linha_origem bigint, _dt_ingestao timestamp, ano int, mes int"
)

MESES = [
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
]

# Rejeições: a linha vai para vendas_rejeitadas
REJEICOES = {
    "R01": "produto ausente",
    "R02": "país ausente",
    "R03": "tipo de cliente ausente",
    "R04": "data de venda inválida",
    "R05": "preço unitário inválido ou não positivo",
    "R06": "valor total inválido ou não positivo",
    "R07": "quantidade não concilia com valor total e preço",
    "R08": "venda já recebida em outro arquivo",
}

# Alertas: a linha segue para a gold, marcada
ALERTAS = {
    "A01": "quantidade arredondada na origem",
    "A02": "tipo de cliente e país fora do cadastro",
    "A03": "produto e preço fora do cadastro",
    "A04": "mês ou ano diverge da data da venda",
    "A05": "mesma venda aparece em outro produto",
    "A06": "linha idêntica repetida no mesmo arquivo",
}


def limpar_texto(coluna: str) -> Column:
    """Remove espaços das pontas, reduz os internos e troca vazio por nulo."""
    texto = F.trim(F.regexp_replace(F.col(coluna), r"[\s\u00A0]+", " "))
    return F.when(texto != "", texto)


def converter_moeda(coluna: str) -> Column:
    """Converte ``R$ 32.370,00`` em decimal. Formato desconhecido vira nulo, tratado como rejeição."""
    numero = F.regexp_replace(F.col(coluna), r"[R$\s\u00A0]", "")
    valido = numero.rlike(r"^-?(\d{1,3}(\.\d{3})+|\d+),\d{2}$")
    normalizado = F.regexp_replace(F.regexp_replace(numero, r"\.", ""), ",", ".")
    return F.when(valido, normalizado).cast("decimal(18,2)")


def converter_data(coluna: str) -> Column:
    """Converte dd/MM/yyyy. O filtro por formato evita erro com o modo ANSI do Databricks."""
    texto = F.trim(F.col(coluna))
    return F.when(
        texto.rlike(r"^\d{2}/\d{2}/\d{4}$"), F.try_to_timestamp(texto, F.lit("dd/MM/yyyy"))
    ).cast("date")


def tipar_vendas(df: DataFrame) -> DataFrame:
    """Tipa as colunas e guarda os textos originais com o sufixo ``_original``."""
    originais = [F.col(c).alias(f"{c}_original") for c in COLUNAS_ORIGEM]
    quantidade = F.trim(F.col("quantidade"))
    return df.select(
        limpar_texto("produto").alias("produto"),
        limpar_texto("pais").alias("pais"),
        limpar_texto("tipo_cliente").alias("tipo_cliente"),
        F.when(quantidade.rlike(r"^\d{1,12}(\.\d{1,3})?$"), quantidade)
        .cast("decimal(18,3)").alias("_quantidade_lida"),
        converter_moeda("preco_unitario").alias("preco_unitario"),
        converter_moeda("valor_total").alias("valor_total"),
        converter_data("data_venda").alias("data_venda"),
        *originais,
        *COLUNAS_LINHAGEM,
    ).withColumns({
        # Data inválida cai na partição 0/0, para a linha rejeitada continuar localizável
        "ano": F.coalesce(F.year("data_venda"), F.lit(0)),
        "mes": F.coalesce(F.month("data_venda"), F.lit(0)),
    })


def recuperar_quantidade(df: DataFrame) -> DataFrame:
    """Desfaz a perda do separador de milhar: ``2.47`` vale 2470 e ``888.0`` vale 888.

    O texto sozinho é ambíguo. Por isso, são testadas as duas leituras (valor literal e vezes mil)
    e vale a que concilia com valor_total / preco_unitario, com tolerância de meia unidade.
    """
    lida = F.col("_quantidade_lida")
    exata = F.when(
        F.col("preco_unitario") > 0, F.col("valor_total") / F.col("preco_unitario")
    ).cast("decimal(18,4)")
    df = df.withColumn("quantidade_calculada", exata)

    def concilia(candidata: Column) -> Column:
        return (candidata == F.floor(candidata)) & (
            F.abs(candidata - F.col("quantidade_calculada")) <= F.lit(0.5)
        )

    return df.withColumn(
        "quantidade",
        F.when(concilia(lida), lida).when(concilia(lida * 1000), lida * 1000).cast("bigint"),
    )


def _lista(regras: dict[str, Column]) -> Column:
    """Lista, em ordem, os códigos das regras cuja condição é verdadeira."""
    return F.array_compact(F.array(*[F.when(cond, F.lit(cod)) for cod, cond in regras.items()]))


def aplicar_rejeicoes(df: DataFrame) -> DataFrame:
    """Marca os motivos R01 a R07. A R08 depende das demais e fica em ``identificar_vendas``."""
    preco_ok = F.coalesce(F.col("preco_unitario") > 0, F.lit(False))
    valor_ok = F.coalesce(F.col("valor_total") > 0, F.lit(False))
    return df.withColumn("motivos_rejeicao", _lista({
        "R01": F.col("produto").isNull(),
        "R02": F.col("pais").isNull(),
        "R03": F.col("tipo_cliente").isNull(),
        "R04": F.col("data_venda").isNull(),
        "R05": ~preco_ok,
        "R06": ~valor_ok,
        "R07": preco_ok & valor_ok & F.col("quantidade").isNull(),
    }))


def identificar_vendas(df: DataFrame) -> DataFrame:
    """Cria ``id_venda`` e rejeita (R08) a venda que já chegou em outro arquivo.

    A origem não tem identificador. A chave é o conteúdo da venda mais a ordem da ocorrência
    dentro do arquivo: linhas idênticas no mesmo arquivo são vendas distintas, e a mesma linha
    em arquivos diferentes é um reenvio. Fica a primeira recebida.
    """
    valida = F.size("motivos_rejeicao") == 0
    chave = F.sha2(F.concat_ws(
        "|", "produto", "pais", "tipo_cliente", "quantidade", "preco_unitario", "valor_total", "data_venda"
    ), 256)
    no_arquivo = Window.partitionBy("_valida", "_chave", "_arquivo_origem").orderBy("_linha_origem")
    entre_arquivos = Window.partitionBy("_valida", "id_venda").orderBy(
        "_dt_ingestao", "_arquivo_origem", "_linha_origem"
    )
    return (
        df.withColumns({"_valida": valida, "_chave": chave})
        .withColumn("_ocorrencia", F.row_number().over(no_arquivo))
        .withColumn("id_venda", F.when(
            F.col("_valida"), F.sha2(F.concat_ws("|", "_chave", "_ocorrencia"), 256)))
        .withColumn("_recebimento", F.row_number().over(entre_arquivos))
        .withColumn("motivos_rejeicao", F.when(
            F.col("_valida") & (F.col("_recebimento") > 1), F.array(F.lit("R08"))
        ).otherwise(F.col("motivos_rejeicao")))
        .drop("_valida", "_chave", "_recebimento")
    )


def enriquecer_vendas(df: DataFrame, clientes: DataFrame, produtos: DataFrame) -> DataFrame:
    """Cruza com os cadastros. São left joins pela chave completa: não descartam nem multiplicam vendas."""
    cli = clientes.select("tipo_cliente", "pais", F.lit(True).alias("_cli")).distinct()
    pro = produtos.select("produto", "preco_unitario", F.lit(True).alias("_pro")).distinct()
    return (
        df.join(F.broadcast(cli), ["tipo_cliente", "pais"], "left")
        .join(F.broadcast(pro), ["produto", "preco_unitario"], "left")
        .withColumn("cliente_cadastrado", F.coalesce("_cli", F.lit(False)))
        .withColumn("preco_cadastrado", F.coalesce("_pro", F.lit(False)))
        .withColumn("trimestre", F.quarter("data_venda"))
        .withColumn("nome_mes", F.element_at(
            F.array(*[F.lit(m) for m in MESES]), F.when(F.col("mes") > 0, F.col("mes"))))
        .drop("_cli", "_pro")
    )


def aplicar_alertas(df: DataFrame) -> DataFrame:
    """Marca A01 a A06. Alertas não tiram a venda do resultado."""
    mesma_venda = Window.partitionBy(
        "data_venda", "pais", "tipo_cliente", "quantidade", "preco_unitario", "valor_total"
    )
    df = df.withColumn(
        "possivel_duplicidade",
        F.col("id_venda").isNotNull() & (F.size(F.collect_set("produto").over(mesma_venda)) > 1),
    )
    return df.withColumn("alertas", _lista({
        "A01": F.col("quantidade") != F.col("quantidade_calculada"),
        "A02": ~F.col("cliente_cadastrado"),
        "A03": ~F.col("preco_cadastrado"),
        "A04": (F.lower(F.trim("mes_original")) != F.lower("nome_mes"))
        | (F.trim("ano_original") != F.col("ano").cast("string")),
        "A05": F.col("possivel_duplicidade"),
        "A06": F.col("_ocorrencia") > 1,
    }))


def tratar_vendas(df_tipado: DataFrame, clientes: DataFrame, produtos: DataFrame) -> DataFrame:
    """Aplica todas as regras. Devolve uma linha para cada linha da entrada."""
    df = identificar_vendas(aplicar_rejeicoes(recuperar_quantidade(df_tipado)))
    return aplicar_alertas(enriquecer_vendas(df, clientes, produtos))


def separar_vendas(df: DataFrame) -> tuple[DataFrame, DataFrame]:
    """Separa as vendas aceitas das rejeitadas, cada uma com as suas colunas."""
    aceita = F.size("motivos_rejeicao") == 0
    aceitas = df.where(aceita).select(
        "id_venda", "produto", "pais", "tipo_cliente", "data_venda", "trimestre", "nome_mes",
        "quantidade", "quantidade_calculada", "preco_unitario", "valor_total",
        "cliente_cadastrado", "preco_cadastrado", "possivel_duplicidade", "alertas",
        "quantidade_original", *COLUNAS_LINHAGEM, "ano", "mes",
    )
    rejeitadas = df.where(~aceita).select(
        "motivos_rejeicao", "id_venda", *[f"{c}_original" for c in COLUNAS_ORIGEM],
        *COLUNAS_LINHAGEM, "ano", "mes",
    )
    return aceitas, rejeitadas


def tratar_clientes(df: DataFrame) -> DataFrame:
    """Cadastro de clientes: combinações únicas e completas de tipo e país."""
    return (
        df.select(limpar_texto("tipo_cliente").alias("tipo_cliente"), limpar_texto("pais").alias("pais"))
        .dropna().distinct()
    )


def tratar_produtos(df: DataFrame) -> DataFrame:
    """Tabela de preços: combinações únicas e completas de produto e preço."""
    return (
        df.select(limpar_texto("produto").alias("produto"),
                  converter_moeda("preco_unitario").alias("preco_unitario"))
        .dropna().distinct()
    )
