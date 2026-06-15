import csv
import os
import re
import secrets
import smtplib
import sqlite3
import ssl
from datetime import datetime, timedelta
from urllib.parse import quote

from flask import Flask, request, jsonify, send_from_directory, abort
from flask_cors import CORS

# Define o diretório base como a pasta raiz do projeto
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

app = Flask(__name__, static_folder=BASE_DIR)
CORS(app)  # Permite a requisições do frontend

DB_FILE = os.path.join(os.path.dirname(__file__), "subscriptions.db")
SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT", "587") or "587")
SMTP_USER = os.getenv("SMTP_USER", "").strip()
SMTP_PASS = os.getenv("SMTP_PASS", "").strip()
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER).strip()
RESET_BASE_URL = os.getenv("RESET_BASE_URL", "http://localhost:8000/sistema/resetar_senha.html")
RESET_EMAIL_BASE_URL = os.getenv("RESET_EMAIL_BASE_URL", "http://localhost:8000/sistema/resetar_email.html")


def get_connection():
    """Retorna conexão com o banco SQLite."""
    return sqlite3.connect(DB_FILE)


def to_bool(value):
    """Converte valores variados para booleano."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "sim", "on")
    return bool(value)


def init_db():
    """Cria o banco e as tabelas caso não existam."""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Tabela de assinaturas
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                monthly_value REAL NOT NULL,
                due_date TEXT NOT NULL,
                category TEXT NOT NULL,
                status TEXT NOT NULL,
                favorite INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """
        )
        
        # Adiciona colunas necessárias em bancos antigos
        try:
            cursor.execute("ALTER TABLE subscriptions ADD COLUMN user_id INTEGER")
        except:
            pass

        try:
            cursor.execute("ALTER TABLE subscriptions ADD COLUMN favorite INTEGER NOT NULL DEFAULT 0")
        except:
            pass
        
        # Adiciona índice para melhorar performance de consultas por usuário
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_subscriptions_user ON subscriptions(user_id)")
        
        # Tabela de usuários
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                name TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        
        # Adiciona coluna name se não existir (para bancos antigos)
        try:
            cursor.execute("ALTER TABLE users ADD COLUMN name TEXT")
        except:
            pass  # Coluna já existe

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS password_reset_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS email_reset_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """
        )

        conn.commit()


def send_password_reset_email(to_email, reset_link):
    """Envia um e-mail de recuperação de senha, se as variáveis SMTP estiverem configuradas."""
    if not SMTP_HOST or not SMTP_USER or not SMTP_PASS:
        print(f"[RECUPERACAO] E-mail não enviado. Link de reset: {reset_link}")
        return False, "SMTP não configurado; link gerado para teste local."

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls(context=context)
            server.login(SMTP_USER, SMTP_PASS)
            message = (
                "Subject: Redefinição de senha\r\n"
                "From: " + SMTP_FROM + "\r\n"
                "To: " + to_email + "\r\n"
                "MIME-Version: 1.0\r\n"
                "Content-Type: text/plain; charset=utf-8\r\n\r\n"
                "Olá!\r\n\r\n"
                "Recebemos uma solicitação para redefinir sua senha.\r\n"
                "Clique no link abaixo para criar uma nova senha:\r\n"
                + reset_link + "\r\n\r\n"
                "Se você não fez essa solicitação, ignore este e-mail."
            )
            server.sendmail(SMTP_FROM, to_email, message)
        return True, None
    except Exception as exc:
        print(f"[RECUPERACAO] Falha no envio do e-mail: {exc}")
        return False, str(exc)


def send_email_recovery_email(to_email, reset_link):
    """Envia um e-mail para recuperação do endereço de e-mail cadastrado."""
    if not SMTP_HOST or not SMTP_USER or not SMTP_PASS:
        print(f"[RECUPERACAO_EMAIL] E-mail não enviado. Link de reset: {reset_link}")
        return False, "SMTP não configurado; link gerado para teste local."

    try:
        context = ssl.create_default_context()
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls(context=context)
            server.login(SMTP_USER, SMTP_PASS)
            message = (
                "Subject: Recuperação do e-mail da conta\r\n"
                "From: " + SMTP_FROM + "\r\n"
                "To: " + to_email + "\r\n"
                "MIME-Version: 1.0\r\n"
                "Content-Type: text/plain; charset=utf-8\r\n\r\n"
                "Olá!\r\n\r\n"
                "Recebemos uma solicitação para alterar o e-mail da sua conta.\r\n"
                "Use o link abaixo para definir um novo endereço de e-mail:\r\n"
                + reset_link + "\r\n\r\n"
                "Se você não fez essa solicitação, ignore este e-mail."
            )
            server.sendmail(SMTP_FROM, to_email, message)
        return True, None
    except Exception as exc:
        print(f"[RECUPERACAO_EMAIL] Falha no envio do e-mail: {exc}")
        return False, str(exc)


def subscription_exists(name, user_id, exclude_id=None):
    """Verifica se já existe assinatura com mesmo nome para o usuário."""
    with get_connection() as conn:
        cursor = conn.cursor()
        if exclude_id:
            cursor.execute(
                "SELECT id FROM subscriptions WHERE LOWER(name)=LOWER(?) AND user_id=? AND id<>?",
                (name.strip(), user_id, exclude_id),
            )
        else:
            cursor.execute(
                "SELECT id FROM subscriptions WHERE LOWER(name)=LOWER(?) AND user_id=?",
                (name.strip(), user_id),
            )
        return cursor.fetchone() is not None


@app.route('/subscriptions', methods=['GET'])
def get_subscriptions():
    """Lista todas as assinaturas do usuário logado."""
    email = request.args.get('user')
    category = request.args.get('category')
    status = request.args.get('status')
    favorite_filter = request.args.get('favorite', '').strip().lower()

    if not email:
        return jsonify({'error': 'Usuário não identificado'}), 400
    
    # Busca o ID do usuário
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE LOWER(email)=LOWER(?)", (email,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'error': 'Usuário não encontrado'}), 404
        
        user_id = user[0]

    query = "SELECT id, name, monthly_value, due_date, category, status, favorite FROM subscriptions WHERE user_id = ?"
    params = [user_id]

    if category and category != 'Todas':
        query += " AND category = ?"
        params.append(category)

    if status and status != 'Todos':
        query += " AND status = ?"
        params.append(status)

    if favorite_filter in ('favoritas', 'true', '1', 'sim', 'yes'):
        query += " AND favorite = 1"
    elif favorite_filter in ('naofavoritas', 'nao_favoritas', 'false', '0', 'nao', 'no'):
        query += " AND favorite = 0"

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()

    subscriptions = []
    for row in rows:
        subscriptions.append({
            'id': row[0],
            'servico': row[1],
            'valor': str(row[2]),
            'vencimento': row[3],
            'categoria': row[4],
            'status': row[5],
            'favorito': bool(row[6])
        })

    return jsonify(subscriptions)


@app.route('/subscriptions', methods=['POST'])
def create_subscription():
    """Cria uma nova assinatura."""
    data = request.get_json()

    user_email = data.get('user')
    name = data.get('servico', '').strip()
    monthly_value = data.get('valor', '').strip()
    due_date = data.get('vencimento', '').strip()
    category = data.get('categoria', '').strip()
    status = data.get('status', '').strip()
    favorite = to_bool(data.get('favorito', data.get('favorite', False)))

    if not user_email:
        return jsonify({'error': 'Usuário não identificado'}), 400

    if not all([name, monthly_value, due_date, category, status]):
        return jsonify({'error': 'Todos os campos são obrigatórios'}), 400

    try:
        monthly_value = float(monthly_value.replace(',', '.'))
        if monthly_value < 0:
            raise ValueError
    except ValueError:
        return jsonify({'error': 'Valor mensal inválido'}), 400

    try:
        datetime.strptime(due_date, '%Y-%m-%d')
    except ValueError:
        return jsonify({'error': 'Data de vencimento inválida (formato: YYYY-MM-DD)'}), 400

    # Busca o ID do usuário
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE LOWER(email)=LOWER(?)", (user_email,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'error': 'Usuário não encontrado'}), 404
        
        user_id = user[0]

    if subscription_exists(name, user_id):
        return jsonify({'error': 'Já existe uma assinatura com esse nome'}), 400

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO subscriptions (user_id, name, monthly_value, due_date, category, status, favorite)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, name, monthly_value, due_date, category, status, int(favorite)),
        )
        conn.commit()
        new_id = cursor.lastrowid

    return jsonify({'message': 'Assinatura criada com sucesso', 'id': new_id}), 201


@app.route('/subscriptions/<int:id>', methods=['PUT'])
def update_subscription(id):
    """Atualiza uma assinatura existente."""
    data = request.get_json()

    user_email = data.get('user')
    name = data.get('servico', '').strip()
    monthly_value = data.get('valor', '').strip()
    due_date = data.get('vencimento', '').strip()
    category = data.get('categoria', '').strip()
    status = data.get('status', '').strip()
    favorite = to_bool(data.get('favorito', data.get('favorite', False)))

    if not user_email:
        return jsonify({'error': 'Usuário não identificado'}), 400

    if not all([name, monthly_value, due_date, category, status]):
        return jsonify({'error': 'Todos os campos são obrigatórios'}), 400

    try:
        monthly_value = float(monthly_value.replace(',', '.'))
        if monthly_value < 0:
            raise ValueError
    except ValueError:
        return jsonify({'error': 'Valor mensal inválido'}), 400

    try:
        datetime.strptime(due_date, '%Y-%m-%d')
    except ValueError:
        return jsonify({'error': 'Data de vencimento inválida (formato: YYYY-MM-DD)'}), 400

    # Busca o ID do usuário
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE LOWER(email)=LOWER(?)", (user_email,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'error': 'Usuário não encontrado'}), 404
        
        user_id = user[0]

    if subscription_exists(name, user_id, exclude_id=id):
        return jsonify({'error': 'Já existe outra assinatura com esse nome'}), 400

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM subscriptions WHERE id = ? AND user_id = ?",
            (id, user_id)
        )
        if not cursor.fetchone():
            return jsonify({'error': 'Assinatura não encontrada ou acesso negado'}), 404

        cursor.execute(
            """
            UPDATE subscriptions
            SET name=?, monthly_value=?, due_date=?, category=?, status=?, favorite=?
            WHERE id=? AND user_id=?
            """,
            (name, monthly_value, due_date, category, status, int(favorite), id, user_id),
        )
        conn.commit()

    return jsonify({'message': 'Assinatura atualizada com sucesso'})


@app.route('/subscriptions/<int:id>', methods=['DELETE'])
def delete_subscription(id):
    """Exclui uma assinatura."""
    user_email = request.args.get('user')
    
    if not user_email:
        return jsonify({'error': 'Usuário não identificado'}), 400
    
    # Busca o ID do usuário
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE LOWER(email)=LOWER(?)", (user_email,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'error': 'Usuário não encontrado'}), 404
        
        user_id = user[0]
        
        cursor.execute("SELECT id FROM subscriptions WHERE id = ? AND user_id = ?", (id, user_id))
        if not cursor.fetchone():
            return jsonify({'error': 'Assinatura não encontrada ou acesso negado'}), 404

        cursor.execute("DELETE FROM subscriptions WHERE id=? AND user_id=?", (id, user_id))
        conn.commit()

    return jsonify({'message': 'Assinatura excluída com sucesso'})


@app.route('/subscriptions/stats', methods=['GET'])
def get_stats():
    """Retorna estatísticas das assinaturas do usuário."""
    email = request.args.get('user')
    
    if not email:
        return jsonify({'error': 'Usuário não identificado'}), 400
    
    # Busca o ID do usuário
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE LOWER(email)=LOWER(?)", (email,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'error': 'Usuário não encontrado'}), 404
        
        user_id = user[0]

    with get_connection() as conn:
        cursor = conn.cursor()

        # Total gasto
        cursor.execute(
            "SELECT SUM(monthly_value) FROM subscriptions WHERE user_id=? AND status='Ativa'",
            (user_id,)
        )
        total_gasto = cursor.fetchone()[0] or 0.0

        # Assinaturas ativas
        cursor.execute(
            "SELECT COUNT(*) FROM subscriptions WHERE user_id=? AND status='Ativa'",
            (user_id,)
        )
        assinaturas_ativas = cursor.fetchone()[0]

        # Vencem em 3 dias
        today = datetime.today().date()
        max_date = today + timedelta(days=3)
        cursor.execute(
            """
            SELECT COUNT(*) FROM subscriptions
            WHERE user_id=? AND status='Ativa' AND due_date BETWEEN ? AND ?
            """,
            (user_id, today.isoformat(), max_date.isoformat())
        )
        vencem_3_dias = cursor.fetchone()[0]

    return jsonify({
        'totalGasto': round(total_gasto, 2),
        'assinaturasAtivas': assinaturas_ativas,
        'vencem3Dias': vencem_3_dias
    })


@app.route('/subscriptions/export', methods=['GET'])
def export_csv():
    """Exporta assinaturas do usuário para CSV."""
    email = request.args.get('user')
    
    if not email:
        return jsonify({'error': 'Usuário não identificado'}), 400
    
    # Busca o ID do usuário
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE LOWER(email)=LOWER(?)", (email,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'error': 'Usuário não encontrado'}), 404
        
        user_id = user[0]

    filename = os.path.join(os.path.dirname(__file__), "subscriptions_export.csv")

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, name, monthly_value, due_date, category, status FROM subscriptions WHERE user_id = ?",
            (user_id,)
        )
        rows = cursor.fetchall()

    if not rows:
        return jsonify({'error': 'Nenhuma assinatura para exportar'}), 400

    with open(filename, mode="w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(
            ["ID", "Nome", "Valor Mensal", "Data de Vencimento", "Categoria", "Status"]
        )
        for row in rows:
            writer.writerow([row[0], row[1], row[2], row[3], row[4], row[5]])

    return jsonify({'message': f'Dados exportados para {filename}'})

# ================= ENDPOINTS DE USUÁRIOS =================

@app.route('/users/register', methods=['POST'])
def register_user():
    """Cria um novo usuário."""
    data = request.get_json()
    
    email = data.get('email', '').strip()
    password = data.get('password', '').strip()
    
    if not email or not password:
        return jsonify({'error': 'E-mail e senha são obrigatórios'}), 400
    
    # Validações
    import re
    if not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email):
        return jsonify({'error': 'E-mail inválido'}), 400
    
    if not re.match(r'^[A-Za-z0-9]+$', password):
        return jsonify({'error': 'Senha só pode conter letras e números'}), 400
    
    if len(password) > 8:
        return jsonify({'error': 'Senha deve ter no máximo 8 caracteres'}), 400
    
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Verifica se usuário já existe
        cursor.execute("SELECT id FROM users WHERE LOWER(email)=LOWER(?)", (email,))
        if cursor.fetchone():
            return jsonify({'error': 'Este e-mail já está cadastrado'}), 400
        
        # Insere novo usuário
        created_at = datetime.now().isoformat()
        cursor.execute(
            "INSERT INTO users (email, password, created_at) VALUES (?, ?, ?)",
            (email, password, created_at)
        )
        conn.commit()
        new_id = cursor.lastrowid
    
    return jsonify({'message': 'Usuário criado com sucesso', 'id': new_id}), 201


@app.route('/users/forgot-password', methods=['POST'])
def forgot_password():
    """Gera um link de recuperação e tenta enviar um e-mail de redefinição."""
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').strip().lower()

    if not email or not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email):
        return jsonify({'error': 'E-mail inválido'}), 400

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE LOWER(email)=LOWER(?)", (email,))
        user = cursor.fetchone()

        if not user:
            return jsonify({'message': 'Se este e-mail estiver cadastrado, enviaremos instruções para ele.'}), 200

        user_id = user[0]
        token = secrets.token_urlsafe(32)
        expires_at = (datetime.now() + timedelta(hours=1)).isoformat()

        cursor.execute("DELETE FROM password_reset_tokens WHERE user_id=?", (user_id,))
        cursor.execute(
            "INSERT INTO password_reset_tokens (user_id, token, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (user_id, token, datetime.now().isoformat(), expires_at)
        )
        conn.commit()

    encoded_email = quote(email, safe='')
    reset_link = f"{RESET_BASE_URL}?email={encoded_email}&token={token}"
    sent, smtp_error = send_password_reset_email(email, reset_link)

    return jsonify({
        'message': 'Se este e-mail estiver cadastrado, enviaremos instruções para ele.',
        'resetLink': reset_link,
        'emailSent': sent,
        'smtpError': smtp_error,
    }), 200


@app.route('/users/forgot-email', methods=['POST'])
def forgot_email():
    """Gera um link para recuperar e alterar o e-mail cadastrado."""
    data = request.get_json(silent=True) or {}
    identifier = (data.get('identifier') or '').strip().lower()
    alt_email = (data.get('altEmail') or '').strip().lower()

    if not identifier and not alt_email:
        return jsonify({'error': 'Informe um nome de usuário ou um e-mail alternativo.'}), 400

    if alt_email and not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', alt_email):
        return jsonify({'error': 'E-mail alternativo inválido'}), 400

    user = None

    with get_connection() as conn:
        cursor = conn.cursor()

        if identifier:
            cursor.execute(
                "SELECT id, email, name FROM users WHERE LOWER(email)=LOWER(?) OR LOWER(name)=LOWER(?)",
                (identifier, identifier),
            )
            user = cursor.fetchone()

        if not user and alt_email:
            cursor.execute(
                "SELECT id, email, name FROM users WHERE LOWER(email)=LOWER(?) OR LOWER(name)=LOWER(?)",
                (alt_email, alt_email),
            )
            user = cursor.fetchone()

    if not user:
        return jsonify({'message': 'Se os dados estiverem corretos, enviaremos instruções para o e-mail cadastrado.'}), 200

    user_id, user_email, _ = user
    token = secrets.token_urlsafe(32)
    expires_at = (datetime.now() + timedelta(hours=1)).isoformat()

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM email_reset_tokens WHERE user_id=?", (user_id,))
        cursor.execute(
            "INSERT INTO email_reset_tokens (user_id, token, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (user_id, token, datetime.now().isoformat(), expires_at),
        )
        conn.commit()

    encoded_email = quote(user_email, safe='')
    reset_link = f"{RESET_EMAIL_BASE_URL}?email={encoded_email}&token={token}"
    sent, smtp_error = send_email_recovery_email(user_email, reset_link)

    return jsonify({
        'message': 'Se os dados estiverem corretos, enviaremos instruções para o e-mail cadastrado.',
        'resetLink': reset_link,
        'emailSent': sent,
        'smtpError': smtp_error,
    }), 200


@app.route('/users/reset-email', methods=['POST'])
def reset_email():
    """Valida o token e altera o e-mail do usuário."""
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').strip().lower()
    token = (data.get('token') or '').strip()
    new_email = (data.get('newEmail') or '').strip().lower()

    if not email or not token or not new_email:
        return jsonify({'error': 'E-mail atual, token e novo e-mail são obrigatórios'}), 400

    if not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', new_email):
        return jsonify({'error': 'Novo e-mail inválido'}), 400

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE LOWER(email)=LOWER(?)", (email,))
        user = cursor.fetchone()
        if not user:
            return jsonify({'error': 'Usuário não encontrado'}), 404

        cursor.execute(
            "SELECT id, expires_at FROM email_reset_tokens WHERE user_id=? AND token=?",
            (user[0], token),
        )
        record = cursor.fetchone()

        if not record:
            return jsonify({'error': 'Token inválido ou expirado'}), 400

        expires_at = datetime.fromisoformat(record[1])
        if expires_at < datetime.now():
            cursor.execute("DELETE FROM email_reset_tokens WHERE id=?", (record[0],))
            conn.commit()
            return jsonify({'error': 'Token expirado'}), 400

        cursor.execute("SELECT id FROM users WHERE LOWER(email)=LOWER(?) AND id<>?", (new_email, user[0]))
        if cursor.fetchone():
            return jsonify({'error': 'Este e-mail já está em uso por outro usuário'}), 400

        cursor.execute("UPDATE users SET email=? WHERE id=?", (new_email, user[0]))
        cursor.execute("DELETE FROM email_reset_tokens WHERE id=?", (record[0],))
        conn.commit()

    return jsonify({'message': 'E-mail alterado com sucesso'}), 200


@app.route('/users/reset-password', methods=['POST'])
def reset_password():
    """Valida o token e altera a senha do usuário."""
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').strip().lower()
    token = (data.get('token') or '').strip()
    password = (data.get('password') or '').strip()

    if not email or not token or not password:
        return jsonify({'error': 'E-mail, token e nova senha são obrigatórios'}), 400

    if not re.match(r'^[A-Za-z0-9]+$', password):
        return jsonify({'error': 'Senha só pode conter letras e números'}), 400

    if len(password) > 8:
        return jsonify({'error': 'Senha deve ter no máximo 8 caracteres'}), 400

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE LOWER(email)=LOWER(?)", (email,))
        user = cursor.fetchone()
        if not user:
            return jsonify({'error': 'Usuário não encontrado'}), 404

        cursor.execute(
            "SELECT id, expires_at FROM password_reset_tokens WHERE user_id=? AND token=?",
            (user[0], token),
        )
        record = cursor.fetchone()

        if not record:
            return jsonify({'error': 'Token inválido ou expirado'}), 400

        expires_at = datetime.fromisoformat(record[1])
        if expires_at < datetime.now():
            cursor.execute("DELETE FROM password_reset_tokens WHERE id=?", (record[0],))
            conn.commit()
            return jsonify({'error': 'Token expirado'}), 400

        cursor.execute("UPDATE users SET password=? WHERE id=?", (password, user[0]))
        cursor.execute("DELETE FROM password_reset_tokens WHERE id=?", (record[0],))
        conn.commit()

    return jsonify({'message': 'Senha alterada com sucesso'}), 200


@app.route('/users/login', methods=['POST'])
def login_user():
    """Autentica um usuário."""
    data = request.get_json()
    
    email = data.get('email', '').strip()
    password = data.get('password', '').strip()
    
    if not email or not password:
        return jsonify({'error': 'E-mail e senha são obrigatórios'}), 400
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, email, name FROM users WHERE LOWER(email)=LOWER(?) AND password=?",
            (email, password)
        )
        user = cursor.fetchone()
    
    if user:
        return jsonify({
            'message': 'Login realizado com sucesso',
            'user': {'id': user[0], 'email': user[1], 'name': user[2] or ''}
        }), 200
    else:
        return jsonify({'error': 'E-mail ou senha incorretos'}), 401


@app.route('/users/profile', methods=['GET'])
def get_user_profile():
    """Retorna os dados do usuário logado."""
    email = request.args.get('email')
    
    if not email:
        return jsonify({'error': 'E-mail é obrigatório'}), 400
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, email, name FROM users WHERE LOWER(email)=LOWER(?)",
            (email,)
        )
        user = cursor.fetchone()
    
    if user:
        return jsonify({
            'id': user[0],
            'email': user[1],
            'name': user[2] or ''
        }), 200
    else:
        return jsonify({'error': 'Usuário não encontrado'}), 404


@app.route('/users/profile', methods=['PUT'])
def update_user_profile():
    """Atualiza os dados do usuário."""
    data = request.get_json()
    
    email = data.get('email', '').strip()  # Email original
    new_email = data.get('newEmail', '').strip()  # Novo email (opcional)
    name = data.get('name', '').strip()
    new_password = data.get('password', '').strip()
    
    if not email:
        return jsonify({'error': 'E-mail é obrigatório'}), 400
    
    # Usa o novo email se fornecido, caso contrário mantém o original
    email_to_update = new_email if new_email else email
    
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Verifica se o novo email já está em uso por outro usuário
        if new_email and new_email.lower() != email.lower():
            cursor.execute("SELECT id FROM users WHERE LOWER(email)=LOWER(?) AND LOWER(email)<>LOWER(?)", (new_email, email))
            if cursor.fetchone():
                return jsonify({'error': 'Este e-mail já está em uso por outro usuário'}), 400
        
        # Verifica se usuário existe
        cursor.execute("SELECT id FROM users WHERE LOWER(email)=LOWER(?)", (email,))
        if not cursor.fetchone():
            return jsonify({'error': 'Usuário não encontrado'}), 404
        
        # Atualiza os dados
        if new_email and new_password:
            if not re.match(r'^[A-Za-z0-9]+$', new_password):
                return jsonify({'error': 'Senha só pode conter letras e números'}), 400
            if len(new_password) > 8:
                return jsonify({'error': 'Senha deve ter no máximo 8 caracteres'}), 400
            cursor.execute(
                "UPDATE users SET email=?, name=?, password=? WHERE LOWER(email)=LOWER(?)",
                (email_to_update, name, new_password, email)
            )
        elif new_email:
            cursor.execute(
                "UPDATE users SET email=?, name=? WHERE LOWER(email)=LOWER(?)",
                (email_to_update, name, email)
            )
        elif new_password:
            if not re.match(r'^[A-Za-z0-9]+$', new_password):
                return jsonify({'error': 'Senha só pode conter letras e números'}), 400
            if len(new_password) > 8:
                return jsonify({'error': 'Senha deve ter no máximo 8 caracteres'}), 400
            cursor.execute(
                "UPDATE users SET name=?, password=? WHERE LOWER(email)=LOWER(?)",
                (name, new_password, email)
            )
        else:
            cursor.execute(
                "UPDATE users SET name=? WHERE LOWER(email)=LOWER(?)",
                (name, email)
            )
        
        conn.commit()
    
    return jsonify({'message': 'Perfil atualizado com sucesso', 'newEmail': email_to_update}), 200


# ================= ROTAS PARA ARQUIVOS ESTÁTICOS =================

@app.route('/')
def index():
    """Redireciona para a página do sistema."""
    return send_from_directory(BASE_DIR, 'index.html')

@app.route('/<path:filename>')
def serve_files(filename):
    """Serve arquivos estáticos (HTML, CSS, JS)."""
    # Mapeia caminhos relativos
    if filename.startswith('sistema/'):
        return send_from_directory(BASE_DIR, filename)
    elif filename.startswith('login/') or filename.startswith('cadastro/') or filename.startswith('perfil/'):
        return send_from_directory(BASE_DIR, filename)
    else:
        return send_from_directory(BASE_DIR, filename)


if __name__ == '__main__':
    init_db()
    # Serve tudo na porta 8000
    app.run(debug=True, host='0.0.0.0', port=8000)