from flask import (Flask, render_template, request, redirect,url_for, session, flash)
from werkzeug.security import check_password_hash
from functools import wraps
import database as db

app = Flask(__name__)
app.secret_key = "hairlab-secret-2024"  # Troque por uma chave segura em produção

# ── Inicializar banco ──────────────────────────────────────────────────────────
db.init_db()


# ── Decorator de autenticação ─────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "usuario_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ══════════════════════════════════════════════
#  AUTH
# ══════════════════════════════════════════════

@app.route("/", methods=["GET"])
def index():
    if "usuario_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "usuario_id" in session:
        return redirect(url_for("dashboard"))

    erro = None
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        senha = request.form.get("senha", "")

        usuario = db.get_usuario_by_email(email)
        if not usuario:
            erro = "E-mail não encontrado."
        elif not check_password_hash(usuario["senha"], senha):
            erro = "Senha incorreta."
        else:
            session["usuario_id"] = usuario["id"]
            session["email"] = usuario["email"]
            return redirect(url_for("dashboard"))

    return render_template("login.html", erro=erro)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ══════════════════════════════════════════════
#  DASHBOARD
# ══════════════════════════════════════════════

@app.route("/dashboard")
@login_required
def dashboard():
    data = db.get_dashboard_data()

    # Adaptar ultimas_vendas para o template existente
    ultimas = []
    for v in data["ultimas_vendas"]:
        ultimas.append({
            "produto": type("P", (), {"nome": v["produto_nome"]})(),
            "cliente": type("C", (), {"nome": v["cliente_nome"]})(),
            "quantidade": v["quantidade"],
            "total": v["total"],
        })

    return render_template("dashboard.html",
        total_produtos=data["total_produtos"],
        total_vendas=data["total_vendas"],
        total_clientes=data["total_clientes"],
        receita_total=data["receita_total"],
        estoque_baixo=data["estoque_baixo"],
        mais_vendido=data["mais_vendido"],
        ultimas_vendas=ultimas,
        categorias=data["categorias"],
    )


# ══════════════════════════════════════════════
#  PRODUTOS
# ══════════════════════════════════════════════

@app.route("/produtos", methods=["GET", "POST"])
@login_required
def produtos():
    q = request.args.get("q", "").strip()
    edit_id = request.args.get("edit", type=int)
    produto_edit = db.get_produto(edit_id) if edit_id else None

    if request.method == "POST":
        nome       = request.form.get("nome", "").strip()
        preco      = request.form.get("preco", 0)
        quantidade = request.form.get("quantidade", 0)
        categoria  = request.form.get("categoria", "").strip()

        if not nome or not categoria:
            flash("Preencha todos os campos.", "danger")
        else:
            db.insert_produto(nome, preco, quantidade, categoria)
            flash(f"Produto '{nome}' cadastrado com sucesso!", "success")
        return redirect(url_for("produtos"))

    return render_template("produtos.html",
        produtos=db.get_produtos(q),
        produto_edit=produto_edit,
        categorias=db.get_categorias(),
        q=q,
    )


@app.route("/editar_produto/<int:produto_id>", methods=["POST"])
@login_required
def editar_produto(produto_id):
    nome       = request.form.get("nome", "").strip()
    preco      = request.form.get("preco", 0)
    quantidade = request.form.get("quantidade", 0)
    categoria  = request.form.get("categoria", "").strip()

    if not nome or not categoria:
        flash("Preencha todos os campos.", "danger")
    else:
        db.update_produto(produto_id, nome, preco, quantidade, categoria)
        flash(f"Produto atualizado com sucesso!", "success")
    return redirect(url_for("produtos"))


@app.route("/excluir_produto/<int:produto_id>")
@login_required
def excluir_produto(produto_id):
    p = db.get_produto(produto_id)
    if p:
        db.delete_produto(produto_id)
        flash(f"Produto '{p['nome']}' excluído.", "success")
    return redirect(url_for("produtos"))


# ══════════════════════════════════════════════
#  CLIENTES
# ══════════════════════════════════════════════

@app.route("/clientes", methods=["GET", "POST"])
@login_required
def clientes():
    q = request.args.get("q", "").strip()
    edit_id = request.args.get("edit", type=int)
    cliente_edit = db.get_cliente(edit_id) if edit_id else None

    if request.method == "POST":
        nome    = request.form.get("nome", "").strip()
        contato = request.form.get("contato", "").strip()

        if not nome or not contato:
            flash("Preencha todos os campos.", "danger")
        else:
            db.insert_cliente(nome, contato)
            flash(f"Cliente '{nome}' cadastrado com sucesso!", "success")
        return redirect(url_for("clientes"))

    return render_template("clientes.html",
        clientes=db.get_clientes(q),
        cliente_edit=cliente_edit,
        q=q,
    )


@app.route("/editar_cliente/<int:cliente_id>", methods=["POST"])
@login_required
def editar_cliente(cliente_id):
    nome    = request.form.get("nome", "").strip()
    contato = request.form.get("contato", "").strip()

    if not nome or not contato:
        flash("Preencha todos os campos.", "danger")
    else:
        db.update_cliente(cliente_id, nome, contato)
        flash("Cliente atualizado com sucesso!", "success")
    return redirect(url_for("clientes"))


@app.route("/excluir_cliente/<int:cliente_id>")
@login_required
def excluir_cliente(cliente_id):
    c = db.get_cliente(cliente_id)
    if c:
        db.delete_cliente(cliente_id)
        flash(f"Cliente '{c['nome']}' excluído.", "success")
    return redirect(url_for("clientes"))


# ══════════════════════════════════════════════
#  VENDAS
# ══════════════════════════════════════════════

@app.route("/vendas", methods=["GET", "POST"])
@login_required
def vendas():
    q = request.args.get("q", "").strip()
    venda_confirmada = None

    if request.method == "POST":
        cliente_id = request.form.get("cliente_id", type=int)
        produto_id = request.form.get("produto_id", type=int)
        quantidade = request.form.get("quantidade", 1, type=int)

        if not cliente_id or not produto_id or quantidade < 1:
            flash("Preencha todos os campos corretamente.", "danger")
        else:
            produto = db.get_produto(produto_id)
            if not produto:
                flash("Produto não encontrado.", "danger")
            elif produto["quantidade"] < quantidade:
                flash(f"Estoque insuficiente. Disponível: {produto['quantidade']} un.", "danger")
            else:
                total = produto["preco"] * quantidade
                db.insert_venda(cliente_id, produto_id, quantidade, total)
                venda_confirmada = {
                    "produto": produto["nome"],
                    "quantidade": quantidade,
                    "total": total,
                }
                flash(f"Venda de '{produto['nome']}' registrada com sucesso!", "success")

    todas_vendas = db.get_vendas(q)
    receita_total = sum(v["total"] for v in todas_vendas) if not q else \
                    db.get_vendas("")[0]["total"] if db.get_vendas("") else 0

    # Receita total sempre do banco completo
    import sqlite3
    conn = db.get_db()
    receita_total = conn.execute("SELECT COALESCE(SUM(total),0) FROM vendas").fetchone()[0]
    total_vendas_count = conn.execute("SELECT COUNT(*) FROM vendas").fetchone()[0]
    conn.close()

    return render_template("vendas.html",
        vendas=db.get_vendas(q),
        clientes=db.get_clientes(),
        produtos=db.get_produtos(),
        venda_confirmada=venda_confirmada,
        receita_total=receita_total,
        total_vendas=total_vendas_count,
        q=q,
    )


@app.route("/excluir_venda/<int:venda_id>")
@login_required
def excluir_venda(venda_id):
    db.delete_venda(venda_id)
    flash("Venda excluída e estoque restaurado.", "success")
    return redirect(url_for("vendas"))


# ══════════════════════════════════════════════
#  ESTOQUE
# ══════════════════════════════════════════════

@app.route("/estoque")
@login_required
def estoque():
    q      = request.args.get("q", "").strip()
    filtro = request.args.get("filtro", "").strip()

    produtos = db.get_estoque(q, filtro)

    conn = db.get_db()
    total_produtos  = conn.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
    estoque_baixo   = conn.execute("SELECT COUNT(*) FROM produtos WHERE quantidade > 0 AND quantidade < 5").fetchone()[0]
    sem_estoque     = conn.execute("SELECT COUNT(*) FROM produtos WHERE quantidade = 0").fetchone()[0]
    total_unidades  = conn.execute("SELECT COALESCE(SUM(quantidade),0) FROM produtos").fetchone()[0]
    conn.close()

    return render_template("estoque.html",
        produtos=produtos,
        total_produtos=total_produtos,
        estoque_baixo=estoque_baixo,
        sem_estoque=sem_estoque,
        total_unidades=total_unidades,
        q=q,
        filtro=filtro,
    )


@app.route("/atualizar_estoque/<int:produto_id>", methods=["POST"])
@login_required
def atualizar_estoque(produto_id):
    quantidade = request.form.get("quantidade", 0, type=int)
    db.update_estoque(produto_id, max(0, quantidade))
    flash("Estoque atualizado com sucesso!", "success")
    return redirect(url_for("estoque"))


# ══════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════

if __name__ == "__main__":
    app.run(debug=True)