const form = document.getElementById("recoverEmailForm");
const message = document.getElementById("message");

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const identifier = document.getElementById("identifier").value.trim();
  const altEmail = document.getElementById("altEmail").value.trim();
  const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  const hasIdentifier = identifier.length >= 1;
  const hasValidAltEmail =
    altEmail.length > 0 ? emailPattern.test(altEmail) : false;

  if (!hasIdentifier && !hasValidAltEmail) {
    message.textContent =
      "Informe um nome de usuário ou um e-mail alternativo válido.";
    message.className = "message error";
    return;
  }

  if (altEmail && !emailPattern.test(altEmail)) {
    message.textContent = "O e-mail alternativo informado não é válido.";
    message.className = "message error";
    return;
  }

  try {
    const response = await fetch("http://localhost:8000/users/forgot-email", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ identifier, altEmail }),
    });

    const data = await response.json();

    if (!response.ok) {
      message.textContent = data.error || "Não foi possível localizar a conta.";
      message.className = "message error";
      return;
    }

    message.textContent =
      data.message ||
      "Se os dados estiverem corretos, enviaremos instruções para o e-mail cadastrado.";
    message.className = "message success";
    form.reset();
  } catch (error) {
    message.textContent = "Erro ao conectar com o servidor.";
    message.className = "message error";
  }
});
