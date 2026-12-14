import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.copia_sqlite import copiar


class CopiaTests(TestCase):
    def test_restauracao_isolada(self):
        with TemporaryDirectory() as pasta:
            origem, copia, destino = [Path(pasta, nome) for nome in ('base', 'copia', 'teste')]
            with sqlite3.connect(origem) as db:
                db.execute('CREATE TABLE denuncia (id INTEGER PRIMARY KEY)')
                db.execute('INSERT INTO denuncia VALUES (42)')
                db.commit()
                copiar(origem, copia)
            db.close()
            self.assertEqual(copia.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(FileExistsError):
                copiar(copia, origem)
            copiar(copia, destino)
            with sqlite3.connect(destino) as db:
                self.assertEqual(db.execute('SELECT * FROM denuncia').fetchall(), [(42,)])
            db.close()

    def test_nao_cria_origem_ausente(self):
        with TemporaryDirectory() as pasta:
            origem = Path(pasta, 'inexistente')
            with self.assertRaises(sqlite3.OperationalError):
                copiar(origem, Path(pasta, 'copia'))
            self.assertFalse(origem.exists())

    def test_nao_publica_copia_com_referencia_quebrada(self):
        with TemporaryDirectory() as pasta:
            origem, destino = Path(pasta, 'origem'), Path(pasta, 'copia')
            with sqlite3.connect(origem) as db:
                db.execute('PRAGMA foreign_keys = OFF')
                db.execute('CREATE TABLE denuncia (id INTEGER PRIMARY KEY)')
                db.execute('CREATE TABLE anexo (registro INTEGER REFERENCES denuncia(id))')
                db.execute('INSERT INTO anexo VALUES (99)')
            db.close()
            with self.assertRaisesRegex(ValueError, 'Referências inválidas'):
                copiar(origem, destino)
            self.assertFalse(destino.exists())
