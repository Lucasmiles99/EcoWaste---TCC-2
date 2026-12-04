import csv
import os
import re
import shutil
import sqlite3
from datetime import datetime

from database.connection import conectar

RAIZ_PROJETO = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)

PASTA_CSV = os.path.join(
    RAIZ_PROJETO, "dados", "respostas_municipios"
)

ARQUIVO_BANCO = os.path.join(
    RAIZ_PROJETO, "database", "ecowaste.db"
)

PASTA_BACKUP = os.path.join(
    RAIZ_PROJETO, "database", "backups"
)

ARQUIVOS = {
    "imbuia.csv": "Imbuia",
    "witmarsum.csv": "Witmarsum",
    "agrolandia.csv": "Agrolândia",
    "rio_do_campo.csv": "Rio do Campo",
    "aurora.csv": "Aurora",
    "jose_boiteux.csv": "José Boiteux",
    "salete.csv": "Salete",
    "vitor_meireles.csv": "Vitor Meireles",
}

def normalizar(texto):
    return re.sub(r"\s+", " ", str(texto or "")).strip()

def ler_csv(caminho, municipio_esperado):
    with open(caminho, "r", encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo, delimiter=";")

        colunas = [
            "municipio",
            "numero_pergunta",
            "pergunta",
            "resposta",
        ]

        if leitor.fieldnames != colunas:
            raise ValueError(
                f"Colunas inválidas em {os.path.basename(caminho)}. "
                f"Esperadas: {colunas}. "
                f"Encontradas: {leitor.fieldnames}"
            )

        registros = {}

        for linha in leitor:
            if None in linha:
                raise ValueError("Linha CSV com colunas extras.")

            municipio = normalizar(linha["municipio"])

            if municipio != municipio_esperado:
                raise ValueError(
                    f"Município incorreto: {municipio}"
                )

            try:
                numero = int(linha["numero_pergunta"])
            except (ValueError, TypeError):
                raise ValueError("Número de pergunta inválido.")

            if numero in registros:
                raise ValueError(
                    f"Pergunta duplicada: {numero}"
                )

            registros[numero] = {
                "pergunta": normalizar(linha["pergunta"]),
                "resposta": (linha["resposta"] or "").strip(),
            }

    if set(registros) != set(range(1, 41)):
        raise ValueError(
            f"{municipio_esperado}: são necessárias "
            "as perguntas numeradas de 1 a 40."
        )

    return registros

def verificar_perguntas(cursor, registros):
    cursor.execute("""
        SELECT numero, texto
        FROM pergunta_checklist
    """)

    perguntas_banco = {
        linha["numero"]: normalizar(linha["texto"])
        for linha in cursor.fetchall()
    }

    if set(perguntas_banco) != set(range(1, 41)):
        raise ValueError(
            "O banco não contém exatamente as perguntas de 1 a 40."
        )

    for numero, dados in registros.items():
        if dados["pergunta"] != perguntas_banco[numero]:
            raise ValueError(
                f"Texto diferente na pergunta {numero}.\n"
                f"Banco: {perguntas_banco[numero]}\n"
                f"CSV: {dados['pergunta']}"
            )

def verificar_existentes(cursor, municipio):
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM resposta_checklist r
        JOIN municipio m ON m.id = r.municipio_id
        WHERE m.nome = ?
    """, (municipio,))

    return cursor.fetchone()["total"]

def preparar_importacao(cursor):
    preparados = {}

    for nome_arquivo, municipio in ARQUIVOS.items():
        caminho = os.path.join(PASTA_CSV, nome_arquivo)

        if not os.path.isfile(caminho):
            raise FileNotFoundError(
                f"Arquivo não encontrado: {caminho}"
            )

        registros = ler_csv(caminho, municipio)
        verificar_perguntas(cursor, registros)

        existentes = verificar_existentes(cursor, municipio)

        if existentes:
            raise ValueError(
                f"{municipio} já possui {existentes} registros. "
                "Importação interrompida para evitar alterações."
            )

        preenchidas = sum(
            bool(dados["resposta"])
            for dados in registros.values()
        )

        preparados[municipio] = registros

        print(
            f"{municipio}: 40 perguntas, "
            f"{preenchidas} respostas preenchidas."
        )

    return preparados

def criar_backup():
    os.makedirs(PASTA_BACKUP, exist_ok=True)

    data = datetime.now().strftime("%Y%m%d_%H%M%S")

    destino = os.path.join(
        PASTA_BACKUP, f"ecowaste_antes_csv_{data}.db"
    )

    origem = sqlite3.connect(ARQUIVO_BANCO)
    copia = sqlite3.connect(destino)

    try:
        origem.backup(copia)
    finally:
        copia.close()
        origem.close()

    print(f"\nBackup criado: {destino}")

def gravar_respostas(cursor, preparados):
    for municipio, registros in preparados.items():
        cursor.execute("""
            SELECT id FROM municipio WHERE nome = ?
        """, (municipio,))

        registro_municipio = cursor.fetchone()

        if registro_municipio is None:
            raise ValueError(
                f"Município não cadastrado: {municipio}"
            )

        municipio_id = registro_municipio["id"]

        for numero, dados in registros.items():
            cursor.execute("""
                SELECT id
                FROM pergunta_checklist
                WHERE numero = ?
            """, (numero,))

            pergunta_id = cursor.fetchone()["id"]

            cursor.execute("""
                INSERT INTO resposta_checklist (
                    municipio_id,
                    pergunta_id,
                    resposta
                )
                VALUES (?, ?, ?)
            """, (
                municipio_id,
                pergunta_id,
                dados["resposta"]
            ))

        print(f"Importado: {municipio}")

def main():
    print("=== IMPORTAÇÃO DO CHECKLIST AMBIENTAL ===\n")

    conexao = conectar()

    try:
        cursor = conexao.cursor()

        preparados = preparar_importacao(cursor)

        print("\nPrévia concluída. Nenhum dado foi alterado.")

        confirmar = input(
            "\nDigite IMPORTAR para gravar os dados: "
        ).strip()

        if confirmar != "IMPORTAR":
            print("Operação cancelada.")
            return

        criar_backup()

        conexao.execute("BEGIN IMMEDIATE")

        try:
            for municipio in preparados:
                if verificar_existentes(cursor, municipio):
                    raise ValueError(
                        f"Já existem respostas para {municipio}."
                    )

            gravar_respostas(cursor, preparados)

            conexao.commit()
            print("\nImportação concluída com sucesso!")

        except Exception:
            conexao.rollback()
            raise

    except Exception as erro:
        print(f"\nERRO: {erro}")
        print("Nenhuma nova importação foi confirmada.")

    finally:
        conexao.close()

if __name__ == "__main__":
    main()