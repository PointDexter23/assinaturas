const canvas = document.getElementById("matrix");
const ctx = canvas.getContext("2d");

canvas.width = window.innerWidth;
canvas.height = window.innerHeight;

const letters = "01ABCDEFGHIJKLMNOPQRSTUVWXYZ";
const fontSize = 14;
const columns = canvas.width / fontSize;

const drops = [];

for (let i = 0; i < columns; i++) {
  drops[i] = Math.random() * canvas.height;
}

function draw() {
  ctx.fillStyle = "rgba(0, 0, 0, 0.05)";
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  ctx.fillStyle = "#ff0000";
  ctx.font = fontSize + "px monospace";

  for (let i = 0; i < drops.length; i++) {
    const text = letters.charAt(Math.floor(Math.random() * letters.length));
    ctx.fillText(text, i * fontSize, drops[i] * fontSize);

    if (drops[i] * fontSize > canvas.height && Math.random() > 0.975) {
      drops[i] = 0;
    }

    drops[i]++;
  }
}

setInterval(draw, 33);

window.addEventListener("resize", () => {
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
});

const formCadastro = document.getElementById("formCadastro");
const emailCadastro = document.getElementById("email");
const senhaCadastro = document.getElementById("senha");
const confirmarSenha = document.getElementById("confirmarSenha");
const mensagemCadastro = document.getElementById("mensagem");

// Detecta o IP automaticamente para acesso em rede local
function getApiBase() {
  const hostname = window.location.hostname;
  if (!hostname || hostname === "localhost" || hostname === "127.0.0.1") {
    return "http://localhost:8000";
  }
  return `http://${hostname}:8000`;
}

const API_BASE = getApiBase();

formCadastro.addEventListener("submit", async (e) => {
  e.preventDefault();

  const emailValor = emailCadastro.value.trim();
  const senhaValor = senhaCadastro.value;
  const confirmarValor = confirmarSenha.value;
  const regexEmail = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  const regexSenha = /^[A-Za-z0-9]+$/;

  mensagemCadastro.style.color = "red";

  if (!regexEmail.test(emailValor)) {
    mensagemCadastro.textContent = "Digite um e-mail válido.";
    return;
  }

  if (!regexSenha.test(senhaValor)) {
    mensagemCadastro.textContent = "Senha só pode conter letras e números.";
    return;
  }

  if (senhaValor.length > 8) {
    mensagemCadastro.textContent = "Senha deve ter no máximo 8 caracteres.";
    return;
  }

  if (senhaValor !== confirmarValor) {
    mensagemCadastro.textContent = "As senhas não conferem.";
    return;
  }

  try {
    const response = await fetch(`${API_BASE}/users/register`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        email: emailValor,
        password: senhaValor,
      }),
    });

    const data = await response.json();

    if (response.ok) {
      mensagemCadastro.style.color = "lightgreen";
      mensagemCadastro.textContent =
        "Cadastro realizado com sucesso! Redirecionando para o login...";

      setTimeout(() => {
        window.location.href = "../login/login.html";
      }, 1200);
    } else {
      mensagemCadastro.textContent = data.error || "Erro ao cadastrar usuário.";
    }
  } catch (error) {
    console.error("Erro ao fazer cadastro:", error);
    mensagemCadastro.textContent = "Erro ao conectar com o servidor.";
  }
});
