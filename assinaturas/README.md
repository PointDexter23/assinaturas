# Controle de Assinaturas

Sistema web completo para gerenciamento de assinaturas pessoais com autenticação, CRUD completo e integração com SQLite.

## 🚀 Como Usar

### 1. Instalar dependências

```bash
cd sistema
pip install flask flask-cors
```

### 2. Executar a API

```bash
# Opção 1: Script automático
iniciar_api.bat

# Opção 2: Manual
cd sistema
python api.py
```

### 3. Abrir o site

Abra `login/login.html` no navegador.

## ✨ Funcionalidades

- **🔐 Autenticação**: Login e cadastro de usuários
- **📝 CRUD Completo**: Criar, editar, excluir assinaturas
- **🔍 Filtros**: Por categoria e status
- **📊 Estatísticas**: Total gasto, ativas, vencimentos próximos
- **📄 Export**: Dados para CSV
- **🎨 Interface**: Design moderno com efeito Matrix

## 🛠️ Tecnologias

- **Frontend**: HTML5, CSS3, JavaScript (ES6+)
- **Backend**: Python Flask + SQLite
- **API**: RESTful com CORS
- **Armazenamento**: localStorage (client) + SQLite (server)

## 📁 Estrutura

```
assinaturas/
├── cadastro/          # Página de cadastro
├── login/            # Página de login
├── sistema/          # Dashboard + API
│   ├── api.py        # Backend Flask
│   ├── index.html    # Dashboard
│   └── subscriptions.db  # Banco SQLite
├── iniciar_api.bat   # Script de inicialização
└── README.md
```

## 🔗 API Endpoints

| Método | Endpoint                | Descrição            |
| ------ | ----------------------- | -------------------- |
| GET    | `/subscriptions`        | Listar assinaturas   |
| POST   | `/subscriptions`        | Criar assinatura     |
| PUT    | `/subscriptions/<id>`   | Atualizar assinatura |
| DELETE | `/subscriptions/<id>`   | Excluir assinatura   |
| GET    | `/subscriptions/stats`  | Estatísticas         |
| GET    | `/subscriptions/export` | Exportar CSV         |

## 👤 Usuários de Teste

- **teste@gmail.com** / 12345678
- **admin@gmail.com** / admin123

Ou cadastre novos usuários!

## 🎯 Próximos Passos

- [ ] Deploy em produção
- [ ] Autenticação JWT
- [ ] Notificações por email
- [ ] Relatórios avançados
- [ ] Interface mobile
