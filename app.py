from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "segredo_simples"

def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

# ---------------- LOGIN & CADASTRO ----------------
@app.route('/register', methods=('GET','POST'))
def register():
    if request.method == 'POST':
        nome = request.form['nome']
        email = request.form['email']
        senha = generate_password_hash(request.form['senha'])
        tipo = request.form['tipo']

        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO usuarios (nome,email,senha,tipo) VALUES (?,?,?,?)',
                         (nome,email,senha,tipo))
            conn.commit()
        except sqlite3.IntegrityError:
            return "Email já cadastrado!"
        conn.close()
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=('GET','POST'))
def login():
    if request.method == 'POST':
        email = request.form['email']
        senha = request.form['senha']

        conn = get_db_connection()
        usuario = conn.execute('SELECT * FROM usuarios WHERE email=?',(email,)).fetchone()
        conn.close()

        if usuario and check_password_hash(usuario['senha'], senha):
            session['usuario_id'] = usuario['id']
            session['usuario_tipo'] = usuario['tipo']
            session['usuario_nome'] = usuario['nome']
            return redirect(url_for('index'))
        else:
            return "Login inválido!"
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# ---------------- PERFIL ----------------
@app.route('/perfil')
def perfil():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    usuario = conn.execute('SELECT * FROM usuarios WHERE id=?', (session['usuario_id'],)).fetchone()

    pedidos, produtos = [], []
    if usuario['tipo'] == 'cliente':
        pedidos = conn.execute('SELECT * FROM pedidos WHERE cliente_nome=?', (usuario['nome'],)).fetchall()
    elif usuario['tipo'] == 'restaurante':
        produtos = conn.execute('SELECT * FROM produtos').fetchall()

    conn.close()
    return render_template('perfil.html', usuario=usuario, pedidos=pedidos, produtos=produtos)

# ---------------- ROTAS PRINCIPAIS ----------------
@app.route('/')
def index():
    conn = get_db_connection()
    restaurantes = conn.execute('SELECT * FROM restaurantes').fetchall()
    conn.close()
    return render_template('index.html', restaurantes=restaurantes)

@app.route('/restaurante/<int:id>')
def restaurante(id):
    conn = get_db_connection()
    restaurante = conn.execute('SELECT * FROM restaurantes WHERE id = ?', (id,)).fetchone()
    produtos = conn.execute('SELECT * FROM produtos WHERE restaurante_id = ?', (id,)).fetchall()
    conn.close()
    return render_template('restaurante.html', restaurante=restaurante, produtos=produtos)

# ---------------- CADASTRO DE PRODUTOS ----------------
@app.route('/add_produto/<int:restaurante_id>', methods=('GET','POST'))
def add_produto(restaurante_id):
    if 'usuario_tipo' not in session or session['usuario_tipo'] != 'restaurante':
        return "Apenas restaurantes podem cadastrar produtos!"
    if request.method == 'POST':
        nome = request.form['nome']
        preco = request.form['preco']
        conn = get_db_connection()
        conn.execute('INSERT INTO produtos (nome, preco, restaurante_id) VALUES (?,?,?)',
                     (nome, preco, restaurante_id))
        conn.commit()
        conn.close()
        return redirect(url_for('restaurante', id=restaurante_id))
    return render_template('add_produto.html', restaurante_id=restaurante_id)

# ---------------- CARRINHO & PEDIDOS ----------------
@app.route('/add_carrinho/<int:produto_id>')
def add_carrinho(produto_id):
    carrinho = session.get('carrinho', {})
    carrinho[str(produto_id)] = carrinho.get(str(produto_id), 0) + 1
    session['carrinho'] = carrinho
    return redirect(url_for('carrinho'))

@app.route('/carrinho')
def carrinho():
    conn = get_db_connection()
    carrinho = session.get('carrinho', {})
    itens, total = [], 0
    for produto_id, qtd in carrinho.items():
        produto = conn.execute('SELECT * FROM produtos WHERE id = ?', (produto_id,)).fetchone()
        itens.append({'produto': produto, 'quantidade': qtd})
        total += produto['preco'] * qtd
    conn.close()
    return render_template('carrinho.html', itens=itens, total=total)

@app.route('/finalizar', methods=('GET', 'POST'))
def finalizar():
    if request.method == 'POST':
        cliente_nome = request.form['cliente_nome']
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('INSERT INTO pedidos (cliente_nome, status) VALUES (?, ?)', (cliente_nome, 'pendente'))
        pedido_id = cursor.lastrowid
        carrinho = session.get('carrinho', {})
        for produto_id, qtd in carrinho.items():
            cursor.execute('INSERT INTO itens_pedido (pedido_id, produto_id, quantidade) VALUES (?, ?, ?)',
                           (pedido_id, produto_id, qtd))
        conn.commit()
        conn.close()
        session['carrinho'] = {}
        return redirect(url_for('meus_pedidos'))
    return render_template('finalizar.html')

@app.route('/meus_pedidos')
def meus_pedidos():
    conn = get_db_connection()
    pedidos = conn.execute('SELECT * FROM pedidos').fetchall()
    conn.close()
    return render_template('pedidos.html', pedidos=pedidos)

@app.route('/atualizar_status/<int:pedido_id>/<string:novo_status>')
def atualizar_status(pedido_id, novo_status):
    conn = get_db_connection()
    conn.execute('UPDATE pedidos SET status = ? WHERE id = ?', (novo_status, pedido_id))
    conn.commit()
    conn.close()
    return redirect(url_for('meus_pedidos'))

if __name__ == '__main__':
    app.run(debug=True)