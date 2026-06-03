import sqlite3
import os
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(os.path.dirname(__file__), 'hairlab.db')


def get_db():
    """Return a database connection with row_factory set."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create all tables and insert default admin user if not present."""
    conn = get_db()
    cur = conn.cursor()

    # ── USUARIOS ──────────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            email    TEXT UNIQUE NOT NULL,
            senha    TEXT NOT NULL
        )
    """)

    # ── PRODUTOS ──────────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS produtos (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            nome       TEXT    NOT NULL,
            preco      REAL    NOT NULL DEFAULT 0,
            quantidade INTEGER NOT NULL DEFAULT 0,
            categoria  TEXT    NOT NULL DEFAULT ''
        )
    """)

    # ── CLIENTES ──────────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS clientes (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            nome    TEXT NOT NULL,
            contato TEXT NOT NULL
        )
    """)

    # ── VENDAS ────────────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS vendas (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente_id  INTEGER NOT NULL REFERENCES clientes(id),
            produto_id  INTEGER NOT NULL REFERENCES produtos(id),
            quantidade  INTEGER NOT NULL,
            total       REAL    NOT NULL,
            data        TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
        )
    """)

    # ── DEFAULT ADMIN ──────────────────────────────────────────────
    cur.execute("SELECT COUNT(*) FROM usuarios")
    if cur.fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO usuarios (email, senha) VALUES (?, ?)",
            ("admin@hairlab.com", generate_password_hash("admin123"))
        )

    conn.commit()
    conn.close()
    print(f"[HairLab] Banco de dados inicializado em: {DB_PATH}")


# ══════════════════════════════════════════════
#  USUÁRIOS
# ══════════════════════════════════════════════

def get_usuario_by_email(email: str):
    conn = get_db()
    row = conn.execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()
    conn.close()
    return row


# ══════════════════════════════════════════════
#  PRODUTOS
# ══════════════════════════════════════════════

def get_produtos(q: str = ""):
    conn = get_db()
    if q:
        rows = conn.execute(
            "SELECT * FROM produtos WHERE nome LIKE ? OR categoria LIKE ? ORDER BY nome",
            (f"%{q}%", f"%{q}%")
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM produtos ORDER BY nome").fetchall()
    conn.close()
    return rows


def get_produto(produto_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
    conn.close()
    return row


def insert_produto(nome, preco, quantidade, categoria):
    conn = get_db()
    conn.execute(
        "INSERT INTO produtos (nome, preco, quantidade, categoria) VALUES (?, ?, ?, ?)",
        (nome, float(preco), int(quantidade), categoria)
    )
    conn.commit()
    conn.close()


def update_produto(produto_id, nome, preco, quantidade, categoria):
    conn = get_db()
    conn.execute(
        "UPDATE produtos SET nome=?, preco=?, quantidade=?, categoria=? WHERE id=?",
        (nome, float(preco), int(quantidade), categoria, produto_id)
    )
    conn.commit()
    conn.close()


def delete_produto(produto_id: int):
    conn = get_db()
    conn.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
    conn.commit()
    conn.close()


def get_categorias():
    conn = get_db()
    rows = conn.execute("SELECT DISTINCT categoria FROM produtos ORDER BY categoria").fetchall()
    conn.close()
    return [r["categoria"] for r in rows]


def update_estoque(produto_id: int, quantidade: int):
    conn = get_db()
    conn.execute("UPDATE produtos SET quantidade = ? WHERE id = ?", (quantidade, produto_id))
    conn.commit()
    conn.close()


# ══════════════════════════════════════════════
#  CLIENTES
# ══════════════════════════════════════════════

def get_clientes(q: str = ""):
    conn = get_db()
    if q:
        rows = conn.execute("""
            SELECT c.*, COUNT(v.id) AS total_compras
            FROM clientes c
            LEFT JOIN vendas v ON v.cliente_id = c.id
            WHERE c.nome LIKE ? OR c.contato LIKE ?
            GROUP BY c.id ORDER BY c.nome
        """, (f"%{q}%", f"%{q}%")).fetchall()
    else:
        rows = conn.execute("""
            SELECT c.*, COUNT(v.id) AS total_compras
            FROM clientes c
            LEFT JOIN vendas v ON v.cliente_id = c.id
            GROUP BY c.id ORDER BY c.nome
        """).fetchall()
    conn.close()
    return rows


def get_cliente(cliente_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM clientes WHERE id = ?", (cliente_id,)).fetchone()
    conn.close()
    return row


def insert_cliente(nome, contato):
    conn = get_db()
    conn.execute("INSERT INTO clientes (nome, contato) VALUES (?, ?)", (nome, contato))
    conn.commit()
    conn.close()


def update_cliente(cliente_id, nome, contato):
    conn = get_db()
    conn.execute("UPDATE clientes SET nome=?, contato=? WHERE id=?", (nome, contato, cliente_id))
    conn.commit()
    conn.close()


def delete_cliente(cliente_id: int):
    conn = get_db()
    conn.execute("DELETE FROM clientes WHERE id = ?", (cliente_id,))
    conn.commit()
    conn.close()


# ══════════════════════════════════════════════
#  VENDAS
# ══════════════════════════════════════════════

def get_vendas(q: str = ""):
    conn = get_db()
    if q:
        rows = conn.execute("""
            SELECT v.*, c.nome AS cliente_nome, p.nome AS produto_nome
            FROM vendas v
            JOIN clientes c ON c.id = v.cliente_id
            JOIN produtos p ON p.id = v.produto_id
            WHERE c.nome LIKE ? OR p.nome LIKE ?
            ORDER BY v.id DESC
        """, (f"%{q}%", f"%{q}%")).fetchall()
    else:
        rows = conn.execute("""
            SELECT v.*, c.nome AS cliente_nome, p.nome AS produto_nome
            FROM vendas v
            JOIN clientes c ON c.id = v.cliente_id
            JOIN produtos p ON p.id = v.produto_id
            ORDER BY v.id DESC
        """).fetchall()
    conn.close()
    return rows


def insert_venda(cliente_id, produto_id, quantidade, total):
    conn = get_db()
    conn.execute(
        "INSERT INTO vendas (cliente_id, produto_id, quantidade, total) VALUES (?, ?, ?, ?)",
        (cliente_id, produto_id, int(quantidade), float(total))
    )
    # Decrementar estoque automaticamente
    conn.execute(
        "UPDATE produtos SET quantidade = MAX(0, quantidade - ?) WHERE id = ?",
        (int(quantidade), produto_id)
    )
    conn.commit()
    conn.close()


def delete_venda(venda_id: int):
    conn = get_db()
    # Recuperar estoque antes de deletar
    v = conn.execute("SELECT produto_id, quantidade FROM vendas WHERE id = ?", (venda_id,)).fetchone()
    if v:
        conn.execute(
            "UPDATE produtos SET quantidade = quantidade + ? WHERE id = ?",
            (v["quantidade"], v["produto_id"])
        )
    conn.execute("DELETE FROM vendas WHERE id = ?", (venda_id,))
    conn.commit()
    conn.close()


# ══════════════════════════════════════════════
#  DASHBOARD
# ══════════════════════════════════════════════

def get_dashboard_data():
    conn = get_db()

    total_produtos = conn.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
    total_vendas   = conn.execute("SELECT COUNT(*) FROM vendas").fetchone()[0]
    total_clientes = conn.execute("SELECT COUNT(*) FROM clientes").fetchone()[0]
    receita_total  = conn.execute("SELECT COALESCE(SUM(total), 0) FROM vendas").fetchone()[0]
    estoque_baixo  = conn.execute(
        "SELECT COUNT(*) FROM produtos WHERE quantidade < 5 AND quantidade > 0"
    ).fetchone()[0]

    mais_vendido = conn.execute("""
        SELECT p.nome, SUM(v.quantidade) AS qtd
        FROM vendas v JOIN produtos p ON p.id = v.produto_id
        GROUP BY v.produto_id ORDER BY qtd DESC LIMIT 1
    """).fetchone()

    ultimas_vendas = conn.execute("""
        SELECT v.total, v.quantidade, c.nome AS cliente_nome, p.nome AS produto_nome
        FROM vendas v
        JOIN clientes c ON c.id = v.cliente_id
        JOIN produtos p ON p.id = v.produto_id
        ORDER BY v.id DESC LIMIT 5
    """).fetchall()

    categorias = conn.execute("""
        SELECT categoria, COUNT(*) AS total
        FROM produtos GROUP BY categoria ORDER BY total DESC
    """).fetchall()

    conn.close()

    return dict(
        total_produtos=total_produtos,
        total_vendas=total_vendas,
        total_clientes=total_clientes,
        receita_total=receita_total,
        estoque_baixo=estoque_baixo,
        mais_vendido=mais_vendido,
        ultimas_vendas=ultimas_vendas,
        categorias=categorias,
    )


# ══════════════════════════════════════════════
#  ESTOQUE
# ══════════════════════════════════════════════

def get_estoque(q: str = "", filtro: str = ""):
    conn = get_db()
    sql = "SELECT * FROM produtos WHERE 1=1"
    params = []
    if q:
        sql += " AND (nome LIKE ? OR categoria LIKE ?)"
        params += [f"%{q}%", f"%{q}%"]
    if filtro == "baixo":
        sql += " AND quantidade > 0 AND quantidade < 5"
    elif filtro == "vazio":
        sql += " AND quantidade = 0"
    elif filtro == "ok":
        sql += " AND quantidade >= 5"
    sql += " ORDER BY quantidade ASC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return rows