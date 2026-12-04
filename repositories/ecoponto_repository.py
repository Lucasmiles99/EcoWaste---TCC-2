from database.connection import conectar
from models.ecoponto import Ecoponto

class EcopontoRepository:

    def salvar(self, ecoponto):
        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute("""
            INSERT INTO ecoponto (
                nome,
                endereco,
                cidade,
                localizacao_maps,
                latitude,
                longitude,
                imagem,
                descricao,
                status_validacao
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            ecoponto.nome,
            ecoponto.endereco,
            ecoponto.cidade,
            ecoponto.localizacao_maps,
            ecoponto.latitude,
            ecoponto.longitude,
            ecoponto.imagem,
            ecoponto.descricao,
            ecoponto.status_validacao
        ))

        conexao.commit()

        ecoponto.id = cursor.lastrowid

        conexao.close()

        return ecoponto

    def listar(self):
        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute("""
            SELECT
                id,
                nome,
                endereco,
                cidade,
                localizacao_maps,
                latitude,
                longitude,
                imagem,
                descricao,
                status_validacao
            FROM ecoponto
            ORDER BY id DESC
        """)

        registros = cursor.fetchall()

        ecopontos = []

        for registro in registros:
            ecoponto = Ecoponto(
                id=registro["id"],
                nome=registro["nome"],
                endereco=registro["endereco"],
                cidade=registro["cidade"],
                localizacao_maps=registro["localizacao_maps"],
                latitude=registro["latitude"],
                longitude=registro["longitude"],
                imagem=registro["imagem"],
                descricao=registro["descricao"],
                status_validacao=registro["status_validacao"]
            )

            ecopontos.append(ecoponto)

        conexao.close()

        return ecopontos

    def buscar_por_id(self, id):
        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute("""
            SELECT
                id,
                nome,
                endereco,
                cidade,
                localizacao_maps,
                latitude,
                longitude,
                imagem,
                descricao,
                status_validacao
            FROM ecoponto
            WHERE id = ?
        """, (id,))

        registro = cursor.fetchone()

        conexao.close()

        if registro is None:
            return None

        return Ecoponto(
            id=registro["id"],
            nome=registro["nome"],
            endereco=registro["endereco"],
            cidade=registro["cidade"],
            localizacao_maps=registro["localizacao_maps"],
            latitude=registro["latitude"],
            longitude=registro["longitude"],
            imagem=registro["imagem"],
            descricao=registro["descricao"],
            status_validacao=registro["status_validacao"]
        )

    def atualizar(self, ecoponto):
        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute("""
            UPDATE ecoponto
            SET
                nome = ?,
                endereco = ?,
                cidade = ?,
                localizacao_maps = ?,
                latitude = ?,
                longitude = ?,
                imagem = ?,
                descricao = ?,
                status_validacao = ?
            WHERE id = ?
        """, (
            ecoponto.nome,
            ecoponto.endereco,
            ecoponto.cidade,
            ecoponto.localizacao_maps,
            ecoponto.latitude,
            ecoponto.longitude,
            ecoponto.imagem,
            ecoponto.descricao,
            ecoponto.status_validacao,
            ecoponto.id
        ))

        conexao.commit()
        conexao.close()

        return ecoponto

    def atualizar_status_validacao(
        self,
        id,
        status_validacao
    ):
        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute("""
            UPDATE ecoponto
            SET status_validacao = ?
            WHERE id = ?
        """, (
            status_validacao,
            id
        ))

        conexao.commit()

        quantidade_atualizada = cursor.rowcount

        conexao.close()

        return quantidade_atualizada > 0

    def excluir(self, id):
        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute("""
            DELETE FROM ecoponto
            WHERE id = ?
        """, (id,))

        conexao.commit()

        quantidade_excluida = cursor.rowcount

        conexao.close()

        return quantidade_excluida > 0