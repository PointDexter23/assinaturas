import csv
import os
import sqlite3
from datetime import datetime, timedelta

DB_FILE = os.path.join(os.path.dirname(__file__), "subscriptions.db")


def get_connection():
    """Retorna conexão com o banco SQLite."""
    return sqlite3.connect(DB_FILE)


def init_db():
    """Cria o banco e as tabelas caso não existam."""
    with get_connection() as conn:
        cursor = conn.cursor()
        # Tabela de assinaturas
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                monthly_value REAL NOT NULL,
                due_date TEXT NOT NULL,
                category TEXT NOT NULL,
                status TEXT NOT NULL
            )
            """
        )
        # Tabela de usuários
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()

# Funções de usuário
import re
def register_user():
    print("\n=== Cadastro de Usuário ===")
    email = input("E-mail: ").strip()
    password = input("Senha (máx. 8 caracteres, letras e números): ").strip()
    if not email or not password:
        print("E-mail e senha são obrigatórios.")
        return False
    if not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email):
        print("E-mail inválido.")
        return False
    if not re.match(r'^[A-Za-z0-9]+$', password):
        print("Senha só pode conter letras e números.")
        return False
    if len(password) > 8:
        print("Senha deve ter no máximo 8 caracteres.")
        return False
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE LOWER(email)=LOWER(?)", (email,))
        if cursor.fetchone():
            print("Este e-mail já está cadastrado.")
            return False
        created_at = datetime.now().isoformat()
        cursor.execute(
            "INSERT INTO users (email, password, created_at) VALUES (?, ?, ?)",
            (email, password, created_at)
        )
        conn.commit()
    print("Usuário cadastrado com sucesso!")
    return True

def login_user():
    print("\n=== Login ===")
    email = input("E-mail: ").strip()
    password = input("Senha: ").strip()
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM users WHERE LOWER(email)=LOWER(?) AND password=?",
            (email, password)
        )
        user = cursor.fetchone()
    if user:
        print("Login realizado com sucesso!\n")
        return True
    else:
        print("E-mail ou senha incorretos.")
        return False


def validate_date(date_text):
    """Valida formato de data DD-MM-YYYY e retorna objeto datetime."""
    try:
        return datetime.strptime(date_text.strip(), "%d-%m-%Y")
    except ValueError:
        raise ValueError("Data inválida. Use o formato DD-MM-YYYY.")


def validate_positive_value(value_text):
    """Valida valor positivo para mensalidade."""
    try:
        value = float(value_text.replace(",", "."))
    except ValueError:
        raise ValueError("Valor inválido. Digite um número.")
    if value < 0:
        raise ValueError("O valor não pode ser negativo.")
    return value


def subscription_exists(name, exclude_id=None):
    """Verifica se já existe assinatura com mesmo nome."""
    with get_connection() as conn:
        cursor = conn.cursor()
        if exclude_id:
            cursor.execute(
                "SELECT id FROM subscriptions WHERE LOWER(name)=LOWER(?) AND id<>?",
                (name.strip(), exclude_id),
            )
        else:
            cursor.execute(
                "SELECT id FROM subscriptions WHERE LOWER(name)=LOWER(?)",
                (name.strip(),),
            )
        return cursor.fetchone() is not None


def add_subscription():
    """Adiciona uma nova assinatura ao banco."""
    try:
        name = input("Nome do serviço: ").strip()
        if not name:
            print("Nome não pode ficar vazio.")
            return

        if subscription_exists(name):
            print("Já existe uma assinatura com esse nome.")
            return

        monthly_value = validate_positive_value(input("Valor mensal (ex: 29.90): "))
        due_date = validate_date(input("Data de vencimento (DD-MM-YYYY): ")).date()
        category = input("Categoria (streaming, software, jogos, etc): ").strip()
        if not category:
            print("Categoria não pode ficar vazia.")
            return

        status = input("Status (ativa/cancelada): ").strip().lower()
        if status not in {"ativa", "cancelada"}:
            print("Status deve ser 'ativa' ou 'cancelada'.")
            return

        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO subscriptions (name, monthly_value, due_date, category, status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, monthly_value, due_date.isoformat(), category, status),
            )
            conn.commit()
        print("Assinatura adicionada com sucesso.")
    except ValueError as error:
        print(error)


def display_subscriptions(rows):
    """Exibe linha a linha as assinaturas no terminal."""
    if not rows:
        print("Nenhuma assinatura encontrada.")
        return

    print("-" * 80)
    print(
        f"{'ID':<4} {'Nome':<20} {'Valor':<10} {'Vencimento':<12} {'Categoria':<15} {'Status':<10}"
    )
    print("-" * 80)
    for row in rows:
        # Converte a data de YYYY-MM-DD para DD-MM-YYYY para exibição
        due_date_display = datetime.strptime(row[3], "%Y-%m-%d").strftime("%d-%m-%Y")
        print(
            f"{row[0]:<4} {row[1]:<20} R$ {row[2]:<8.2f} {due_date_display:<12} {row[4]:<15} {row[5]:<10}"
        )
    print("-" * 80)


def list_subscriptions(order_by="name"):
    """Lista todas as assinaturas, ordenadas opcionalmente."""
    valid_orders = {"name": "name", "value": "monthly_value", "date": "due_date"}
    order_field = valid_orders.get(order_by, "name")
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT id, name, monthly_value, due_date, category, status FROM subscriptions ORDER BY {order_field}"
        )
        rows = cursor.fetchall()
    display_subscriptions(rows)


def select_subscription_by_id():
    """Solicita ID para selecionar assinatura."""
    try:
        list_subscriptions()
        subscription_id = int(input("Digite o ID da assinatura: "))
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, name, monthly_value, due_date, category, status FROM subscriptions WHERE id=?",
                (subscription_id,),
            )
            return cursor.fetchone()
    except ValueError:
        print("ID inválido.")
    return None


def edit_subscription():
    """Edita uma assinatura existente."""
    subscription = select_subscription_by_id()
    if not subscription:
        print("Assinatura não encontrada.")
        return

    id_, current_name, current_value, current_due, current_category, current_status = subscription
    # Converte a data atual para DD-MM-YYYY para exibição
    current_due_display = datetime.strptime(current_due, "%Y-%m-%d").strftime("%d-%m-%Y")
    print(f"Editando assinatura: {current_name}")

    try:
        name = input(f"Novo nome [{current_name}]: ").strip() or current_name
        if subscription_exists(name, exclude_id=id_):
            print("Já existe outra assinatura com esse nome.")
            return

        monthly_value_input = input(f"Novo valor mensal [{current_value}]: ").strip()
        monthly_value = (
            current_value
            if not monthly_value_input
            else validate_positive_value(monthly_value_input)
        )

        due_date_input = input(f"Nova data de vencimento [{current_due_display}]: ").strip()
        due_date = (
            current_due
            if not due_date_input
            else validate_date(due_date_input).date().isoformat()
        )

        category = input(f"Nova categoria [{current_category}]: ").strip() or current_category

        status_input = input(f"Novo status [{current_status}] (ativa/cancelada): ").strip().lower()
        status = current_status if not status_input else status_input
        if status not in {"ativa", "cancelada"}:
            print("Status inválido.")
            return

        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE subscriptions
                SET name=?, monthly_value=?, due_date=?, category=?, status=?
                WHERE id=?
                """,
                (name, monthly_value, due_date, category, status, id_),
            )
            conn.commit()
        print("Assinatura atualizada com sucesso.")
    except ValueError as error:
        print(error)


def delete_subscription():
    """Exclui uma assinatura pelo ID."""
    subscription = select_subscription_by_id()
    if not subscription:
        print("Assinatura não encontrada.")
        return

    id_, name, *_ = subscription
    confirm = input(f"Confirmar exclusão de '{name}'? (s/n): ").strip().lower()
    if confirm != "s":
        print("Exclusão cancelada.")
        return

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM subscriptions WHERE id=?", (id_,))
        conn.commit()
    print("Assinatura excluída.")


def calculate_total_monthly():
    """Calcula o total de gastos mensais com assinaturas ativas."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT SUM(monthly_value) FROM subscriptions WHERE status='ativa'"
        )
        total = cursor.fetchone()[0] or 0.0
    print(f"Total mensal gasto com assinaturas ativas: R$ {total:.2f}")


def due_soon_alerts(days=3):
    """Exibe assinaturas com vencimento em até 'days' dias."""
    today = datetime.today().date()
    max_date = today + timedelta(days=days)

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, name, monthly_value, due_date, category, status
            FROM subscriptions
            WHERE status='ativa'
            """
        )
        rows = cursor.fetchall()

    soon = []
    for row in rows:
        due_date = datetime.strptime(row[3], "%Y-%m-%d").date()
        if today <= due_date <= max_date:
            soon.append(row)

    if soon:
        print(f"Assinaturas com vencimento nos próximos {days} dias:")
        display_subscriptions(soon)
    else:
        print(f"Nenhuma assinatura vence nos próximos {days} dias.")


def filter_subscriptions():
    """Filtra assinaturas por categoria ou status."""
    print("Filtro por:")
    print("1. Categoria")
    print("2. Status")
    choice = input("Escolha uma opção: ").strip()

    if choice == "1":
        category = input("Categoria: ").strip()
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, name, monthly_value, due_date, category, status
                FROM subscriptions
                WHERE LOWER(category)=LOWER(?)
                """,
                (category,),
            )
            rows = cursor.fetchall()
        display_subscriptions(rows)
    elif choice == "2":
        status = input("Status (ativa/cancelada): ").strip().lower()
        if status not in {"ativa", "cancelada"}:
            print("Status inválido.")
            return
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, name, monthly_value, due_date, category, status
                FROM subscriptions
                WHERE status=?
                """,
                (status,),
            )
            rows = cursor.fetchall()
        display_subscriptions(rows)
    else:
        print("Opção inválida.")


def report_monthly_spending():
    """Mostra relatório de gastos mensais por categoria."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT category, COUNT(*), SUM(monthly_value)
            FROM subscriptions
            WHERE status='ativa'
            GROUP BY category
            """
        )
        rows = cursor.fetchall()

    if not rows:
        print("Nenhum gasto registrado.")
        return

    total = 0.0
    print("-" * 60)
    print(f"{'Categoria':<20} {'Quantidade':<10} {'Total':<10}")
    print("-" * 60)
    for category, count, sum_value in rows:
        print(f"{category:<20} {count:<10} R$ {sum_value:<8.2f}")
        total += sum_value
    print("-" * 60)
    print(f"Total geral mensal: R$ {total:.2f}")
    print("-" * 60)


def export_to_csv():
    """Exporta todas as assinaturas para CSV."""
    filename = os.path.join(os.path.dirname(__file__), "subscriptions_export.csv")
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, name, monthly_value, due_date, category, status FROM subscriptions"
        )
        rows = cursor.fetchall()

    if not rows:
        print("Não há assinaturas para exportar.")
        return

    with open(filename, mode="w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(
            ["ID", "Nome", "Valor Mensal", "Data de Vencimento", "Categoria", "Status"]
        )
        # Converte a data para DD-MM-YYYY no CSV
        for row in rows:
            due_date_dd_mm_yyyy = datetime.strptime(row[3], "%Y-%m-%d").strftime("%d-%m-%Y")
            writer.writerow([row[0], row[1], row[2], due_date_dd_mm_yyyy, row[4], row[5]])

    print(f"Dados exportados para '{filename}' com sucesso.")


def order_subscriptions():
    """Ordena assinaturas por valor ou data."""
    print("Ordenar por:")
    print("1. Nome")
    print("2. Valor")
    print("3. Data de vencimento")
    choice = input("Escolha uma opção: ").strip()
    orders = {"1": "name", "2": "value", "3": "date"}
    order = orders.get(choice, "name")
    list_subscriptions(order_by=order)


def main_menu():
    """Exibe o menu principal de navegação."""
    while True:
        print("\nControle de Assinaturas Pessoais")
        print("1. Cadastrar assinatura")
        print("2. Listar assinaturas")
        print("3. Editar assinatura")
        print("4. Excluir assinatura")
        print("5. Calcular total mensal")
        print("6. Alertas de vencimento")
        print("7. Filtrar por categoria ou status")
        print("8. Relatório mensal de gastos")
        print("9. Exportar para CSV")
        print("0. Sair")

        choice = input("Escolha uma opção: ").strip()

        if choice == "1":
            add_subscription()
        elif choice == "2":
            order_subscriptions()
        elif choice == "3":
            edit_subscription()
        elif choice == "4":
            delete_subscription()
        elif choice == "5":
            calculate_total_monthly()
        elif choice == "6":
            due_soon_alerts()
        elif choice == "7":
            filter_subscriptions()
        elif choice == "8":
            report_monthly_spending()
        elif choice == "9":
            export_to_csv()
        elif choice == "0":
            print("Saindo... Até logo!")
            break
        else:
            print("Opção inválida. Tente novamente.")



def main():
    """Ponto de entrada do sistema."""
    init_db()
    print("Banco de dados inicializado.")
    while True:
        print("\n1. Login\n2. Cadastrar novo usuário\n0. Sair")
        op = input("Escolha uma opção: ").strip()
        if op == "1":
            if login_user():
                due_soon_alerts(days=3)
                main_menu()
        elif op == "2":
            register_user()
        elif op == "0":
            print("Saindo...")
            break
        else:
            print("Opção inválida.")


if __name__ == "__main__":
    main()