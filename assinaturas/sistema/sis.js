const currentUserKey = "assinaturasCurrentUser";
const currentUser = localStorage.getItem(currentUserKey);

if (!currentUser) {
  window.location.href = "../login/login.html";
}

const servicoNome = document.getElementById("servicoNome");
const valorMensal = document.getElementById("valorMensal");
const vencimento = document.getElementById("vencimento");
const categoria = document.getElementById("categoria");
const status = document.getElementById("status");
const favoritoCheckbox = document.getElementById("favoritoCheckbox");
const salvarAssinatura = document.getElementById("salvarAssinatura");
const limparForm = document.getElementById("limparForm");
const exportCsvButton = document.getElementById("exportCsvButton");
const categoriaFiltro = document.getElementById("categoriaFiltro");
const statusFiltro = document.getElementById("statusFiltro");
const favoritoFiltro = document.getElementById("favoritoFiltro");
const assinaturasTabela = document.getElementById("assinaturasTabela");
const totalGasto = document.getElementById("totalGasto");
const assinaturasAtivas = document.getElementById("assinaturasAtivas");
const vencem3Dias = document.getElementById("vencem3Dias");
const formMessage = document.getElementById("formMessage");
const logoutButton = document.getElementById("logoutButton");
const perfilButton = document.getElementById("perfilButton");

let editingId = null;

// Detecta o IP automaticamente para acesso em rede local
function getApiBase() {
  const hostname = window.location.hostname;
  if (!hostname || hostname === "localhost" || hostname === "127.0.0.1") {
    return "http://localhost:8000";
  }
  return `http://${hostname}:8000`;
}

const API_BASE = getApiBase();

function formatCurrency(value) {
  return Number(value).toLocaleString("pt-BR", {
    style: "currency",
    currency: "BRL",
  });
}

function showFormMessage(text = "", color = "#111") {
  formMessage.textContent = text;
  formMessage.style.color = color;
}

function clearSubscriptionForm() {
  servicoNome.value = "";
  valorMensal.value = "";
  vencimento.value = "";
  categoria.selectedIndex = 0;
  status.selectedIndex = 0;
  if (favoritoCheckbox) {
    favoritoCheckbox.checked = false;
  }
  editingId = null;
  salvarAssinatura.textContent = "Salvar assinatura";
  showFormMessage("");
}

async function fetchSubscriptions(filters = {}) {
  const params = new URLSearchParams();
  params.append("user", currentUser);
  if (filters.category && filters.category !== "Todas") {
    params.append("category", filters.category);
  }
  if (filters.status && filters.status !== "Todos") {
    params.append("status", filters.status);
  }
  if (filters.favorite && filters.favorite !== "Todos") {
    params.append("favorite", filters.favorite);
  }

  const response = await fetch(`${API_BASE}/subscriptions?${params}`);
  if (!response.ok) {
    throw new Error("Erro ao buscar assinaturas");
  }
  return await response.json();
}

async function fetchStats() {
  const response = await fetch(
    `${API_BASE}/subscriptions/stats?user=${encodeURIComponent(currentUser)}`,
  );
  if (!response.ok) {
    throw new Error("Erro ao buscar estatísticas");
  }
  return await response.json();
}

function renderTable(subscriptions) {
  if (subscriptions.length === 0) {
    assinaturasTabela.innerHTML = `
      <tr>
        <td colspan="8" style="text-align:center; padding: 20px;">Nenhuma assinatura encontrada.</td>
      </tr>
    `;
    return;
  }

  assinaturasTabela.innerHTML = subscriptions
    .map(
      (item, index) => `
        <tr>
          <td>${index + 1}</td>
          <td>${item.servico}</td>
          <td>${formatCurrency(item.valor)}</td>
          <td>${item.vencimento}</td>
          <td>${item.categoria}</td>
          <td>${item.status}</td>
          <td style="font-size: 1.1rem; color: #111; text-align: center;">${item.favorito ? "★" : "☆"}</td>
          <td>
            <button class="btn btn-small" type="button" data-id="${item.id}" data-action="favorite">${item.favorito ? "Desfavoritar" : "Favoritar"}</button>
            <button class="btn btn-small" type="button" data-id="${item.id}" data-action="edit">Editar</button>
            <button class="btn btn-small btn-danger" type="button" data-id="${item.id}" data-action="delete">Excluir</button>
          </td>
        </tr>
      `,
    )
    .join("");
}

async function updateStats() {
  try {
    const stats = await fetchStats();
    totalGasto.textContent = formatCurrency(stats.totalGasto);
    assinaturasAtivas.textContent = String(stats.assinaturasAtivas);
    vencem3Dias.textContent = String(stats.vencem3Dias);
  } catch (error) {
    console.error("Erro ao atualizar estatísticas:", error);
  }
}

async function loadSubscriptions() {
  try {
    const filters = {
      category: categoriaFiltro.value,
      status: statusFiltro.value,
      favorite: favoritoFiltro ? favoritoFiltro.value : "Todos",
    };
    const subscriptions = await fetchSubscriptions(filters);
    renderTable(subscriptions);
    await updateStats();
  } catch (error) {
    console.error("Erro ao carregar assinaturas:", error);
    showFormMessage("Erro ao carregar assinaturas", "#b91c1c");
  }
}

function handleEditSubscription(id) {
  // Buscar a assinatura específica para editar
  fetch(`${API_BASE}/subscriptions?user=${encodeURIComponent(currentUser)}`)
    .then((response) => response.json())
    .then((subscriptions) => {
      const subscription = subscriptions.find((item) => item.id === id);
      if (!subscription) return;

      editingId = id;
      servicoNome.value = subscription.servico;
      valorMensal.value = subscription.valor;
      vencimento.value = subscription.vencimento;
      categoria.value = subscription.categoria;
      status.value = subscription.status;
      if (favoritoCheckbox) {
        favoritoCheckbox.checked = Boolean(subscription.favorito);
      }
      salvarAssinatura.textContent = "Atualizar assinatura";
      showFormMessage("Editando assinatura selecionada.", "#004085");
    })
    .catch((error) => {
      console.error("Erro ao buscar assinatura para edição:", error);
      showFormMessage("Erro ao carregar assinatura", "#b91c1c");
    });
}

async function toggleFavorite(id) {
  try {
    const response = await fetch(
      `${API_BASE}/subscriptions?user=${encodeURIComponent(currentUser)}`,
    );

    if (!response.ok) {
      throw new Error("Erro ao buscar assinatura para favoritar");
    }

    const subscriptions = await response.json();
    const subscription = subscriptions.find((item) => item.id === id);

    if (!subscription) {
      throw new Error("Assinatura não encontrada");
    }

    const updatedResponse = await fetch(`${API_BASE}/subscriptions/${id}`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        user: currentUser,
        servico: subscription.servico,
        valor: subscription.valor,
        vencimento: subscription.vencimento,
        categoria: subscription.categoria,
        status: subscription.status,
        favorito: !Boolean(subscription.favorito),
      }),
    });

    if (!updatedResponse.ok) {
      const error = await updatedResponse.json();
      throw new Error(error.error || "Erro ao atualizar favorito");
    }

    await loadSubscriptions();
    showFormMessage(
      !subscription.favorito
        ? "Assinatura marcada como favorita."
        : "Favorito removido.",
      "#1f7a1f",
    );
  } catch (error) {
    console.error("Erro ao atualizar favorito:", error);
    showFormMessage(error.message, "#b91c1c");
  }
}

async function handleDeleteSubscription(id) {
  if (!confirm("Tem certeza que deseja excluir esta assinatura?")) {
    return;
  }

  try {
    const response = await fetch(
      `${API_BASE}/subscriptions/${id}?user=${encodeURIComponent(currentUser)}`,
      {
        method: "DELETE",
      },
    );

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error || "Erro ao excluir assinatura");
    }

    await loadSubscriptions();
    showFormMessage("Assinatura excluída com sucesso.", "#1f7a1f");
  } catch (error) {
    console.error("Erro ao excluir assinatura:", error);
    showFormMessage(error.message, "#b91c1c");
  }
}

function handleTableClick(event) {
  const button = event.target.closest("button");
  if (!button) return;

  const action = button.dataset.action;
  const id = Number(button.dataset.id);

  if (action === "edit") {
    handleEditSubscription(id);
  }

  if (action === "favorite") {
    toggleFavorite(id);
  }

  if (action === "delete") {
    handleDeleteSubscription(id);
  }
}

async function handleSaveSubscription() {
  const servico = servicoNome.value.trim();
  const valor = parseNumericValue(valorMensal.value.trim());
  const dataVencimento = vencimento.value;
  const categoriaValor = categoria.value;
  const statusValor = status.value;
  const favorito = favoritoCheckbox ? favoritoCheckbox.checked : false;

  if (!servico) {
    showFormMessage("Informe o nome do serviço.", "#b91c1c");
    return;
  }

  if (!valor || isNaN(valor)) {
    showFormMessage("Informe um valor mensal válido.", "#b91c1c");
    return;
  }

  if (!dataVencimento) {
    showFormMessage("Informe a data de vencimento.", "#b91c1c");
    return;
  }

  const subscriptionData = {
    user: currentUser,
    servico,
    valor: valor.toFixed(2),
    vencimento: dataVencimento,
    categoria: categoriaValor,
    status: statusValor,
    favorito,
  };

  try {
    let response;
    if (editingId) {
      response = await fetch(`${API_BASE}/subscriptions/${editingId}`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(subscriptionData),
      });
    } else {
      response = await fetch(`${API_BASE}/subscriptions`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(subscriptionData),
      });
    }

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error || "Erro ao salvar assinatura");
    }

    clearSubscriptionForm();
    await loadSubscriptions();
    showFormMessage(
      editingId
        ? "Assinatura atualizada com sucesso."
        : "Assinatura salva com sucesso.",
      "#1f7a1f",
    );
  } catch (error) {
    console.error("Erro ao salvar assinatura:", error);
    showFormMessage(error.message, "#b91c1c");
  }
}

async function exportCsv() {
  try {
    const response = await fetch(
      `${API_BASE}/subscriptions/export?user=${encodeURIComponent(currentUser)}`,
    );
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error || "Erro ao exportar CSV");
    }

    const result = await response.json();
    showFormMessage(result.message, "#1f7a1f");
  } catch (error) {
    console.error("Erro ao exportar CSV:", error);
    showFormMessage(error.message, "#b91c1c");
  }
}

function logout() {
  localStorage.removeItem(currentUserKey);
  window.location.href = "../login/login.html";
}

function parseNumericValue(value) {
  const cleaned = value.replace(",", ".").replace(/[^0-9.]/g, "");
  return cleaned ? Number(cleaned) : NaN;
}

async function loadUserName() {
  try {
    const response = await fetch(
      `${API_BASE}/users/profile?email=${encodeURIComponent(currentUser)}`,
    );
    if (response.ok) {
      const data = await response.json();
      const userNameElement = document.getElementById("userName");
      if (userNameElement && data.name) {
        userNameElement.textContent = data.name;
      }
    }
  } catch (error) {
    console.error("Erro ao carregar nome do usuário:", error);
  }
}

function initialize() {
  assinaturasTabela.addEventListener("click", handleTableClick);
  salvarAssinatura.addEventListener("click", handleSaveSubscription);
  limparForm.addEventListener("click", clearSubscriptionForm);
  exportCsvButton.addEventListener("click", exportCsv);
  categoriaFiltro.addEventListener("change", loadSubscriptions);
  statusFiltro.addEventListener("change", loadSubscriptions);
  favoritoFiltro.addEventListener("change", loadSubscriptions);
  logoutButton.addEventListener("click", logout);
  perfilButton.addEventListener("click", () => {
    window.location.href = "../perfil/profil.html";
  });

  loadUserName();
  loadSubscriptions();
}

initialize();
