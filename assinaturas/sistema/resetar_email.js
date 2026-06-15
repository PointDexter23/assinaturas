const form = document.getElementById("resetEmailForm");
const message = document.getElementById("message");

const params = new URLSearchParams(window.location.search);
const email = params.get("email") || "";
const token = params.get("token") || "";

if (email) document.getElementById("email").value = email;
if (token) document.getElementById("token").value = token;

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const payload = {
    email: document.getElementById("email").value.trim(),
    token: document.getElementById("token").value.trim(),
    newEmail: document.getElementById("newEmail").value.trim(),
  };

  if (!payload.email || !payload.token || !payload.newEmail) {
    message.textContent = "Preencha todos os campos.";
    message.className = "message error";
    return;
  }

  const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!emailPattern.test(payload.newEmail)) {
    message.textContent = "Informe um novo e-mail válido.";
    message.className = "message error";
    return;
  }

  try {
    const response = await fetch("http://localhost:8000/users/reset-email", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const data = await response.json();

    if (!response.ok) {
      message.textContent = data.error || "Não foi possível alterar o e-mail.";
      message.className = "message error";
      return;
    }

    message.textContent = data.message || "E-mail alterado com sucesso.";
    message.className = "message success";
    form.reset();
  } catch (error) {
    message.textContent = "Erro ao conectar com o servidor.";
    message.className = "message error";
  }
});
