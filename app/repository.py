import sqlite3
from models import ProdutoSchema, VendaCarrinhoSchema, OrdemServicoSchema

class EstoqueRepository:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        c = sqlite3.connect(self.db_path)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON;")
        return c

    def _init_db(self):
        with self._conn() as c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS categorias (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL UNIQUE);
                CREATE TABLE IF NOT EXISTS produtos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, modelo TEXT NOT NULL, marca TEXT NOT NULL,
                    preco_custo REAL NOT NULL DEFAULT 0.0, preco REAL NOT NULL, qtd INTEGER NOT NULL,
                    minimo INTEGER NOT NULL DEFAULT 3, categoria_id INTEGER NOT NULL,
                    FOREIGN KEY (categoria_id) REFERENCES categorias(id)
                );
                CREATE TABLE IF NOT EXISTS vendas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, produto_id INTEGER NOT NULL, modelo_vendido TEXT NOT NULL,
                    quantidade INTEGER NOT NULL, valor_unitario REAL NOT NULL, valor_total REAL NOT NULL,
                    lucro_total REAL NOT NULL DEFAULT 0.0, forma_pagamento TEXT DEFAULT 'PIX',
                    data_hora TEXT DEFAULT (datetime('now', '-4 hours'))
                );
                CREATE TABLE IF NOT EXISTS ordens_servico (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, cliente_nome TEXT NOT NULL, cliente_telefone TEXT,
                    aparelho TEXT NOT NULL, senha_aparelho TEXT, defeito TEXT NOT NULL,
                    valor_servico REAL NOT NULL DEFAULT 0.0, status TEXT NOT NULL DEFAULT 'Em Análise',
                    data_entrada TEXT DEFAULT (datetime('now', '-4 hours'))
                );
                INSERT OR IGNORE INTO categorias (id, nome) VALUES
                    (1,'Smartphones'),(2,'Capinhas'),(3,'Carregadores e Cabos'),(4,'Peças de Reparo'),(5,'Películas');
                UPDATE categorias SET nome = 'Capinhas' WHERE id = 2;
            """)
            for q in [
                "ALTER TABLE produtos ADD COLUMN preco_custo REAL NOT NULL DEFAULT 0.0",
                "ALTER TABLE vendas ADD COLUMN lucro_total REAL NOT NULL DEFAULT 0.0",
                "ALTER TABLE vendas ADD COLUMN forma_pagamento TEXT DEFAULT 'PIX'"
            ]:
                try: c.execute(q)
                except Exception: pass
    def cadastrar(self, item: ProdutoSchema) -> int:
        with self._conn() as c:
            cur = c.execute("INSERT INTO produtos (modelo, marca, preco_custo, preco, qtd, minimo, categoria_id) VALUES (?,?,?,?,?,?,?)",
                            (item.modelo, item.marca, item.preco_custo, item.preco, item.qtd, item.minimo, item.categoria_id))
            return cur.lastrowid

    def listar_todos(self) -> list[dict]:
        with self._conn() as c:
            rows = c.execute("""SELECT p.id, p.modelo, p.marca, COALESCE(p.preco_custo,0.0) AS preco_custo,
                                p.preco, p.qtd, p.minimo, p.categoria_id, c.nome AS categoria
                                FROM produtos p INNER JOIN categorias c ON p.categoria_id = c.id ORDER BY p.id DESC""").fetchall()
            return [dict(r) for r in rows]

    def editar(self, pid: int, item: ProdutoSchema) -> bool:
        with self._conn() as c:
            cur = c.execute("UPDATE produtos SET modelo=?, marca=?, preco_custo=?, preco=?, qtd=?, minimo=?, categoria_id=? WHERE id=?",
                            (item.modelo, item.marca, item.preco_custo, item.preco, item.qtd, item.minimo, item.categoria_id, pid))
            return cur.rowcount > 0

    def excluir(self, pid: int) -> bool:
        with self._conn() as c:
            return c.execute("DELETE FROM produtos WHERE id=?", (pid,)).rowcount > 0

    def repor_estoque(self, pid: int, qtd: int) -> bool:
        with self._conn() as c:
            return c.execute("UPDATE produtos SET qtd = qtd + ? WHERE id=?", (qtd, pid)).rowcount > 0

    def registrar_venda_carrinho(self, v: VendaCarrinhoSchema) -> dict:
        c = self._conn()
        try:
            c.execute("BEGIN")
            itens_ok, sub_geral = [], 0.0
            for it in v.itens:
                p = c.execute("SELECT id, modelo, marca, COALESCE(preco_custo,0.0) AS custo, preco, qtd FROM produtos WHERE id=?", (it.produto_id,)).fetchone()
                if not p: raise ValueError(f"Produto #{it.produto_id} não encontrado")
                if p["qtd"] < it.quantidade: raise PermissionError(f"Sem estoque para {p['modelo']} (Disp: {p['qtd']})")
                sub = p["preco"] * it.quantidade
                sub_geral += sub
                itens_ok.append((p, it.quantidade, sub))
            if v.desconto > sub_geral: raise PermissionError("Desconto maior que o subtotal")
            total = sub_geral - v.desconto
            fator = (total / sub_geral) if sub_geral > 0 else 1.0
            recibo = []
            for p, qtd, sub in itens_ok:
                pago = sub * fator
                lucro = pago - (p["custo"] * qtd)
                nome = f"{p['marca']} {p['modelo']}"
                c.execute("UPDATE produtos SET qtd = ? WHERE id = ?", (p["qtd"] - qtd, p["id"]))
                c.execute("INSERT INTO vendas (produto_id, modelo_vendido, quantidade, valor_unitario, valor_total, lucro_total, forma_pagamento) VALUES (?,?,?,?,?,?,?)",
                          (p["id"], nome, qtd, p["preco"], pago, lucro, v.forma_pagamento))
                recibo.append({"nome": nome, "qtd": qtd, "subtotal": sub})
            c.commit()
            return {"itens": recibo, "subtotal": sub_geral, "desconto": v.desconto, "valor_total": total, "forma_pagamento": v.forma_pagamento}
        except Exception as e:
            c.rollback()
            raise e
        finally:
            c.close()

    def listar_vendas(self) -> list[dict]:
        with self._conn() as c:
            rows = c.execute("SELECT id, modelo_vendido, quantidade, valor_total, COALESCE(lucro_total,0.0) AS lucro_total, COALESCE(forma_pagamento,'PIX') AS forma_pagamento FROM vendas ORDER BY id DESC LIMIT 40").fetchall()
            return [dict(r) for r in rows]

    def criar_os(self, o: OrdemServicoSchema) -> int:
        with self._conn() as c:
            cur = c.execute("INSERT INTO ordens_servico (cliente_nome, cliente_telefone, aparelho, senha_aparelho, defeito, valor_servico, status) VALUES (?,?,?,?,?,?,?)",
                            (o.cliente_nome, o.cliente_telefone, o.aparelho, o.senha_aparelho, o.defeito, o.valor_servico, o.status))
            return cur.lastrowid

    def listar_os(self) -> list[dict]:
        with self._conn() as c:
            return [dict(r) for r in c.execute("SELECT * FROM ordens_servico ORDER BY id DESC").fetchall()]

    def atualizar_status_os(self, oid: int, st: str) -> bool:
        with self._conn() as c:
            return c.execute("UPDATE ordens_servico SET status=? WHERE id=?", (st, oid)).rowcount > 0

    def excluir_os(self, oid: int) -> bool:
        with self._conn() as c:
            return c.execute("DELETE FROM ordens_servico WHERE id=?", (oid,)).rowcount > 0

    def gerar_relatorio(self) -> dict:
        with self._conn() as c:
            cats = c.execute("SELECT c.nome AS categoria, COUNT(p.id) AS modelos_cadastrados, COALESCE(SUM(p.qtd),0) AS pecas_em_estoque, COALESCE(SUM(p.preco*p.qtd),0.0) AS valor_total_estoque FROM categorias c LEFT JOIN produtos p ON p.categoria_id=c.id GROUP BY c.id, c.nome").fetchall()
            v_agg = c.execute("SELECT COALESCE(SUM(valor_total),0.0) AS fat, COALESCE(SUM(lucro_total),0.0) AS luc FROM vendas").fetchone()
            os_fat = c.execute("SELECT COALESCE(SUM(valor_servico),0.0) AS tot FROM ordens_servico WHERE status='Entregue'").fetchone()["tot"]
            os_ab = c.execute("SELECT COUNT(*) AS qtd FROM ordens_servico WHERE status!='Entregue'").fetchone()["qtd"]
            crit = c.execute("SELECT id FROM produtos WHERE qtd < minimo").fetchall()
            return {"faturamento_total": v_agg["fat"] + os_fat, "lucro_vendas": v_agg["luc"], "os_abertas": os_ab, "por_categoria": [dict(r) for r in cats], "qtd_criticos": len(crit)}
