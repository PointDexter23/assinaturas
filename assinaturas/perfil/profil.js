const currentUserKey = "assinaturasCurrentUser";
const currentUser = localStorage.getItem(currentUserKey);

// Detecta o IP automaticamente para acesso em rede local
function getApiBase() {
  const hostname = window.location.hostname;
  if (!hostname || hostname === "localhost" || hostname === "127.0.0.1") {
    return "http://localhost:8000";
  }
  return `http://${hostname}:8000`;
}

const API_BASE = getApiBase();

const form = document.getElementById("perfilForm");
const nome = document.getElementById("nome");
const email = document.getElementById("email");
const senha = document.getElementById("senha");
const confirmarSenha = document.getElementById("confirmarSenha");
const mensagem = document.getElementById("mensagemPerfil");

// Verifica se está logado
if (!currentUser) {
  window.location.href = "../login/login.html";
}

// Carrega dados do usuário ao abrir a página
window.onload = async () => {
  try {
    const response = await fetch(
      `${API_BASE}/users/profile?email=${encodeURIComponent(currentUser)}`,
    );
    if (response.ok) {
      const data = await response.json();
      nome.value = data.name || "";
      email.value = data.email || currentUser;
    }
  } catch (error) {
    console.error("Erro ao carregar perfil:", error);
  }
};

form.addEventListener("submit", async function (e) {
  e.preventDefault();
  mensagem.textContent = "";
  mensagem.style.color = "red";

  const novoEmail = email.value.trim();
  const nomeUsuario = nome.value.trim();
  const novaSenha = senha.value.trim();
  const confirmarNovaSenha = confirmarSenha.value.trim();

  if (!novoEmail || !nomeUsuario) {
    mensagem.textContent = "Preencha todos os campos obrigatórios.";
    return;
  }

  if (novaSenha !== confirmarNovaSenha) {
    mensagem.textContent = "As senhas não coincidem.";
    return;
  }

  const dataToSend = {
    email: currentUser, // Email original para identificar o usuário
    newEmail: novoEmail, // Novo email (se alterado)
    name: nomeUsuario,
  };

  if (novaSenha !== "") {
    dataToSend.password = novaSenha;
  }

  try {
    const response = await fetch(`${API_BASE}/users/profile`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(dataToSend),
    });

    const data = await response.json();

    if (response.ok) {
      mensagem.style.color = "green";
      mensagem.textContent = "Perfil atualizado com sucesso!";
      senha.value = "";
      confirmarSenha.value = "";

      // Se o email foi alterado, atualiza o localStorage e faz login novamente
      if (data.newEmail && data.newEmail !== currentUser) {
        localStorage.setItem(currentUserKey, data.newEmail);
        mensagem.textContent =
          "Perfil atualizado com sucesso! Faça login novamente com o novo e-mail.";
        setTimeout(() => {
          window.location.href = "../login/login.html";
        }, 2000);
      } else {
        // Retorna para a página principal do sistema
        setTimeout(() => {
          window.location.href = "../sistema/index.html";
        }, 1000);
      }
    } else {
      mensagem.textContent = data.error || "Erro ao atualizar perfil.";
    }
  } catch (error) {
    console.error("Erro ao atualizar perfil:", error);
    mensagem.textContent = "Erro ao conectar com o servidor.";
  }
});
