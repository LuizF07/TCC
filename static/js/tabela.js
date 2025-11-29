// ==============================
// 📌 MENU DROPDOWN DO USUÁRIO
// ==============================
document.addEventListener("DOMContentLoaded", function () {

    // Ícone do usuário (clicável)
    const userIcon = document.getElementById("userMenu");

    // Menu dropdown
    const dropdown = document.getElementById("dropdownMenu");

    // Abrir / Fechar ao clicar no ícone
    userIcon.addEventListener("click", () => {
        dropdown.classList.toggle("show");
    });

    // Fechar ao clicar fora
    document.addEventListener("click", (event) => {
        if (!userIcon.contains(event.target) && !dropdown.contains(event.target)) {
            dropdown.classList.remove("show");
        }
    });
});


// ==============================
// 📌 SISTEMA DE TABS (ABA 1, ABA 2, etc.)
// ==============================
function showTab(tab) {
    // Remove active de tudo
    document.querySelectorAll('.tab').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));

    // Ativa o botão correto
    document.querySelector(`button[onclick="showTab('${tab}')"]`).classList.add('active');

    // Ativa o conteúdo correto
    document.getElementById(tab).classList.add('active');
}


// ==============================
// 📌 DELETAR USUÁRIO (API)
// ==============================
function deletarUsuario(id, usuario) {
    if (!confirm(`Tem certeza que deseja deletar o usuário "${usuario}"?`)) {
        return; // cancela a ação
    }

    fetch(`/api/usuarios/${id}`, {
        method: 'DELETE',
        headers: {
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert(data.message);
            location.reload(); // recarrega a página após deletar
        } else {
            alert('Erro: ' + (data.error || 'Não foi possível deletar o usuário'));
        }
    })
    .catch(error => {
        alert('Erro ao deletar usuário: ' + error);
    });
}
