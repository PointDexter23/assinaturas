const form = document.getElementById("recoverPasswordForm");
const message = document.getElementById("message");

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const email = document.getElementById("email").value.trim();
  const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  if (!emailPattern.test(email)) {
    message.textContent = "Informe um e-mail válido para continuar.";
    message.className = "message error";
    return;
  }

  try {
    const response = await fetch(
      "http://localhost:8000/users/forgot-password",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      },
    );

    const data = await response.json();

    if (!response.ok) {
      message.textContent = data.error || "Não foi possível enviar o e-mail.";
      message.className = "message error";
      return;
    }

    message.textContent =
      data.message ||
      "Se o e-mail estiver cadastrado, enviamos instruções para ele.";
    message.className = "message success";
    form.reset();
  } catch (error) {
    message.textContent = "Erro ao conectar com o servidor.";
    message.className = "message error";
  }
});
