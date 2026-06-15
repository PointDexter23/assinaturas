// ================= MATRIX =================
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

const form = document.getElementById("formLogin");
const email = document.getElementById("emailLogin");
const senha = document.getElementById("senhaLogin");
const mensagem = document.getElementById("mensagemLogin");

const regexEmail = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const API_BASE = "http://localhost:8000";

// Verifica se já está logado
const usuarioAtual = localStorage.getItem("assinaturasCurrentUser");
if (usuarioAtual) {
  window.location.href = "../sistema/index.html";
}

form.addEventListener("submit", async function (e) {
  e.preventDefault();

  const emailValor = email.value.trim();
  const senhaValor = senha.value;

  mensagem.style.color = "red";

  if (!regexEmail.test(emailValor)) {
    mensagem.textContent = "Digite um e-mail válido.";
    return;
  }

  try {
    const response = await fetch(`${API_BASE}/users/login`, {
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
      localStorage.setItem("assinaturasCurrentUser", emailValor);
      // Salva o nome do usuário se existir
      if (data.user && data.user.name) {
        localStorage.setItem("assinaturasUserName", data.user.name);
      }
      mensagem.style.color = "lightgreen";
      mensagem.textContent = "Login realizado com sucesso! Redirecionando...";
      setTimeout(() => {
        window.location.href = "../sistema/index.html";
      }, 900);
    } else {
      mensagem.textContent = data.error || "E-mail ou senha incorretos.";
    }
  } catch (error) {
    console.error("Erro ao fazer login:", error);
    mensagem.textContent = "Erro ao conectar com o servidor.";
  }
});
