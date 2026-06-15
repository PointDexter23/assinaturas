import sqlite3

# Conectar ao banco
conn = sqlite3.connect('subscriptions.db')
cursor = conn.cursor()

# Ver tabelas
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print("Tabelas no banco:")
for table in tables:
    print(f"- {table[0]}")

# Contar registros
cursor.execute("SELECT COUNT(*) FROM subscriptions")
count = cursor.fetchone()[0]
print(f"Total de assinaturas: {count}")

# Mostrar algumas assinaturas
if count > 0:
    cursor.execute("SELECT id, user_id, name, monthly_value, due_date, category, status FROM subscriptions LIMIT 5")
    rows = cursor.fetchall()
    print("\nPrimeiras assinaturas:")
    for row in rows:
        print(f"ID: {row[0]}, UserID: {row[1]}, Nome: {row[2]}, Valor: R$ {row[3]}, Vencimento: {row[4]}, Categoria: {row[5]}, Status: {row[6]}")

# Ver usuários
cursor.execute("SELECT id, email, name FROM users")
users = cursor.fetchall()
print("\nUsuários cadastrados:")
for user in users:
    print(f"ID: {user[0]}, Email: {user[1]}, Nome: {user[2]}")

conn.close()