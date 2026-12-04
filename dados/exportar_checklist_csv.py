import csv
import os
import sys
import shutil
from datetime import datetime

RAIZ_PROJETO = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)

if RAIZ_PROJETO not in sys.path:
    sys.path.insert(0, RAIZ_PROJETO)

from database.connection import conectar

PASTA_DADOS = os.path.join(RAIZ_PROJETO, "dados")
PASTA_EXPORTS = os.path.join(RAIZ_PROJETO, "exports")
PASTA_BACKUPS = os.path.join(PASTA_EXPORTS, "backups")

ARQUIVO_ORIGINAL = os.path.join(
    PASTA_DADOS, "checklist_ambiental.csv"
)

ARQUIVO_TESTE = os.path.join(
    PASTA_EXPORTS, "checklist_ambiental_teste.csv"
)

TOTAL_MUNICIPIOS = 28
TOTAL_PERGUNTAS = 40
TOTAL_REGISTROS = TOTAL_MUNICIPIOS * TOTAL_PERGUNTAS

COLUNAS = [
    "municipio",
    "numero_pergunta",
    "pergunta",
    "resposta"
]

def consultar_dados():
    conexao = conectar()

    try:
        cursor = conexao.cursor()

        cursor.execute("""
            SELECT
                m.nome AS municipio,
                p.numero AS numero_pergunta,
                p.texto AS pergunta,
                COALESCE(r.resposta, '') AS resposta
            FROM municipio AS m
            CROSS JOIN pergunta_checklist AS p
            LEFT JOIN resposta_checklist AS r
                ON r.municipio_id = m.id
                AND r.pergunta_id = p.id
            ORDER BY
                m.nome COLLATE NOCASE,
                p.numero
        """)

        return [
            dict(registro)
            for registro in cursor.fetchall()
        ]

    finally:
        conexao.close()

def validar_dados(registros):
    if len(registros) != TOTAL_REGISTROS:
        raise ValueError(
            f"Esperados {TOTAL_REGISTROS} registros, "
            f"encontrados {len(registros)}."
        )

    municipios = {}

    for registro in registros:
        municipio = registro["municipio"]
        numero = registro["numero_pergunta"]

        if not municipio or not registro["pergunta"]:
            raise ValueError(
                "Municipio ou pergunta sem preenchimento."
            )

        if municipio not in municipios:
            municipios[municipio] = set()

        if numero in municipios[municipio]:
            raise ValueError(
                f"Pergunta duplicada: {municipio}, {numero}"
            )

        municipios[municipio].add(numero)

    if len(municipios) != TOTAL_MUNICIPIOS:
        raise ValueError(
            "Quantidade de municipios diferente de 28."
        )

    perguntas_esperadas = set(
        range(1, TOTAL_PERGUNTAS + 1)
    )

    for municipio, perguntas in municipios.items():
        if perguntas != perguntas_esperadas:
            raise ValueError(
                f"Perguntas incompletas: {municipio}"
            )

    print("Validacao estrutural concluida.")
    print(f"Municipios: {len(municipios)}")
    print(f"Perguntas por municipio: {TOTAL_PERGUNTAS}")
    print(f"Total de linhas: {len(registros)}")

def mostrar_resumo(registros):
    resumo = {}

    for registro in registros:
        municipio = registro["municipio"]
        resposta = registro["resposta"]

        if municipio not in resumo:
            resumo[municipio] = 0

        if resposta and str(resposta).strip():
            resumo[municipio] += 1

    print("\n=== MUNICIPIOS COM RESPOSTAS ===")

    total = 0

    for municipio, quantidade in resumo.items():
        if quantidade > 0:
            print(
                f"{municipio}: "
                f"{quantidade}/{TOTAL_PERGUNTAS}"
            )
            total += quantidade

    print(f"\nTotal de respostas preenchidas: {total}")

def escrever_csv(registros, caminho):
    os.makedirs(
        os.path.dirname(caminho),
        exist_ok=True
    )

    with open(
        caminho,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as arquivo:

        escritor = csv.DictWriter(
            arquivo,
            fieldnames=COLUNAS,
            delimiter=";",
            quoting=csv.QUOTE_MINIMAL
        )

        escritor.writeheader()
        escritor.writerows(registros)

def conferir_csv(caminho, quantidade_esperada):
    with open(
        caminho,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as arquivo:

        leitor = csv.DictReader(
            arquivo,
            delimiter=";"
        )

        if leitor.fieldnames != COLUNAS:
            raise ValueError(
                "Cabecalho do CSV esta incorreto."
            )

        registros = list(leitor)

    if len(registros) != quantidade_esperada:
        raise ValueError(
            "Quantidade de linhas incorreta no CSV."
        )

    return registros

def criar_backup():
    if not os.path.exists(ARQUIVO_ORIGINAL):
        print(
            "\nCSV original ainda nao existe. "
            "Nenhum backup anterior necessario."
        )
        return None

    os.makedirs(
        PASTA_BACKUPS,
        exist_ok=True
    )

    data_hora = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    caminho_backup = os.path.join(
        PASTA_BACKUPS,
        f"checklist_ambiental_{data_hora}.csv"
    )

    shutil.copy2(
        ARQUIVO_ORIGINAL,
        caminho_backup
    )

    print("\nBackup criado:")
    print(caminho_backup)

    return caminho_backup

def main():
    print("=== EXPORTACAO DO CHECKLIST AMBIENTAL ===\n")

    try:
        registros = consultar_dados()

        validar_dados(registros)
        mostrar_resumo(registros)

        escrever_csv(
            registros,
            ARQUIVO_TESTE
        )

        registros_teste = conferir_csv(
            ARQUIVO_TESTE,
            TOTAL_REGISTROS
        )

        print("\nCSV de teste validado:")
        print(ARQUIVO_TESTE)

        print(
            f"Linhas conferidas: "
            f"{len(registros_teste)}"
        )

        print(
            "\nDigite EXPORTAR para atualizar "
            "o CSV utilizado pelo Power BI."
        )

        confirmacao = input(
            "Confirmacao: "
        ).strip()

        if confirmacao != "EXPORTAR":
            print("\nOperacao cancelada.")
            print("CSV original preservado.")
            return

        criar_backup()

        arquivo_temporario = (
            ARQUIVO_ORIGINAL + ".tmp"
        )

        try:
            escrever_csv(
                registros,
                arquivo_temporario
            )

            registros_finais = conferir_csv(
                arquivo_temporario,
                TOTAL_REGISTROS
            )

            if registros_finais != registros_teste:
                raise ValueError(
                    "Divergencia entre CSV de teste "
                    "e CSV definitivo."
                )

            os.replace(
                arquivo_temporario,
                ARQUIVO_ORIGINAL
            )

        finally:
            if os.path.exists(arquivo_temporario):
                os.remove(arquivo_temporario)

        print("\nEXPORTACAO CONCLUIDA COM SUCESSO!")
        print("CSV atualizado:")
        print(ARQUIVO_ORIGINAL)

        print(
            "\nO banco SQLite e os CSVs "
            "municipais nao foram alterados."
        )

    except Exception as erro:
        print(f"\nERRO: {erro}")
        sys.exit(1)

if __name__ == "__main__":
    main()