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


// ======================================
// 📢 LÓGICA DE COMUNICADOS (CRUD)
// ======================================

const API_URL = '/api/comunicados';

// --- Funções do Modal de Adicionar/Editar ---

function openModal(mode, id = null) {
    const modal = document.getElementById('comunicadoModal');
    const modalTitle = document.getElementById('modalTitle');
    const submitBtn = document.getElementById('submitBtn');
    const comunicadoId = document.getElementById('comunicadoId');
    const form = document.getElementById('comunicadoForm');
   
    form.reset(); // Limpa o formulário

    if (mode === 'add') {
        modalTitle.textContent = 'Adicionar Novo Comunicado';
        submitBtn.textContent = 'Publicar Comunicado';
        comunicadoId.value = '';
        modal.style.display = 'block';
    } else if (mode === 'edit' && id) {
        modalTitle.textContent = 'Editar Comunicado';
        submitBtn.textContent = 'Salvar Alterações';
        comunicadoId.value = id;
       
        // 1. Buscar dados do comunicado
        fetch(`${API_URL}/${id}`)
            .then(response => {
                if (!response.ok) {
                    throw new Error('Erro ao buscar comunicado');
                }
                return response.json();
            })
            .then(data => {
                // 2. Preencher o formulário
                document.getElementById('titulo').value = data.titulo;
                document.getElementById('data').value = data.data;
                document.getElementById('prioridade').value = data.prioridade;
                document.getElementById('descricao').value = data.descricao;
               
                modal.style.display = 'block';
            })
            .catch(error => {
                console.error('Erro:', error);
                alert('Não foi possível carregar os dados do comunicado para edição.');
            });
    }
}

function closeModal() {
    document.getElementById('comunicadoModal').style.display = 'none';
}

// --- Função de Submissão do Formulário ---

document.getElementById('comunicadoForm').addEventListener('submit', function(event) {
    event.preventDefault();
   
    const comunicadoId = document.getElementById('comunicadoId').value;
    const method = comunicadoId ? 'PUT' : 'POST'; // Usaremos POST no Flask, mas o JS pode ser mais semântico
    const url = API_URL;
   
    const data = {
        id: comunicadoId || null,
        titulo: document.getElementById('titulo').value,
        data: document.getElementById('data').value,
        prioridade: document.getElementById('prioridade').value,
        descricao: document.getElementById('descricao').value
    };
   
    // O Flask usa POST para criar e atualizar na rota /api/comunicados
    fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(data),
    })
    .then(response => {
        if (!response.ok) {
            throw new Error('Erro ao salvar o comunicado.');
        }
        return response.json();
    })
    .then(result => {
        alert(result.message);
        closeModal();
        // Recarrega a página para ver a alteração
        window.location.reload();
    })
    .catch(error => {
        console.error('Erro:', error);
        alert('Ocorreu um erro ao salvar o comunicado.');
    });
});

// --- Função de Exclusão ---

function deleteComunicado(id) {
    if (confirm('Tem certeza que deseja excluir este comunicado?')) {
        fetch(`${API_URL}/${id}`, {
            method: 'DELETE',
        })
        .then(response => {
            if (!response.ok) {
                throw new Error('Erro ao excluir o comunicado.');
            }
            return response.json();
        })
        .then(result => {
            alert(result.message);
            // Remove o card da tela ou recarrega
            window.location.reload();
        })
        .catch(error => {
            console.error('Erro:', error);
            alert('Ocorreu um erro ao excluir o comunicado.');
        });
    }
}

// --- Funções do Modal de Visualização ---

function openViewModal(id) {
    const modal = document.getElementById('viewModal');
   
    // 1. Buscar dados do comunicado
    fetch(`${API_URL}/${id}`)
        .then(response => {
            if (!response.ok) {
                throw new Error('Erro ao buscar comunicado');
            }
            return response.json();
        })
        .then(data => {
            // 2. Preencher o modal de visualização
            document.getElementById('viewTitle').textContent = data.titulo;
            document.getElementById('viewDate').textContent = data.data;
            document.getElementById('viewDescription').textContent = data.descricao;
           
            const viewPrioridade = document.getElementById('viewPrioridade');
            viewPrioridade.textContent = data.prioridade.toUpperCase();
           
            // Limpa classes de prioridade antigas
            viewPrioridade.className = 'prioridade-badge';
            viewPrioridade.classList.add(`prioridade-${data.prioridade.toLowerCase()}`);
           
            modal.style.display = 'block';
        })
        .catch(error => {
            console.error('Erro:', error);
            alert('Não foi possível carregar os detalhes do comunicado.');
        });
}

function closeViewModal() {
    document.getElementById('viewModal').style.display = 'none';
}

// --- Lógica de Filtro (A ser implementada se necessário) ---
// O filtro pode ser implementado no frontend ou backend.
// Por enquanto, apenas a lógica de CRUD está sendo focada.

// Fechar modais ao clicar fora
window.onclick = function(event) {
    const modalAddEdit = document.getElementById('comunicadoModal');
    const modalView = document.getElementById('viewModal');
   
    if (event.target == modalAddEdit) {
        closeModal();
    }
    if (event.target == modalView) {
        closeViewModal();
    }
}


// ======================================
// 📢 LÓGICA DE FILTRO DE COMUNICADOS
// ======================================

document.addEventListener('DOMContentLoaded', function() {
    const filtroSelect = document.getElementById('filtro');
   
    // Verifica se o elemento de filtro existe na página
    if (filtroSelect) {
        filtroSelect.addEventListener('change', function() {
            const prioridadeSelecionada = this.value; // "Todas", "Alta", "Média" ou "Baixa"
            const comunicadosGrid = document.querySelector('.comunicados-grid');
            const todosOsCards = comunicadosGrid.querySelectorAll('.comunicado-card');
           
            let cardsVisiveis = 0;

            todosOsCards.forEach(card => {
                const prioridadeDoCard = card.dataset.prioridade; // Pega o valor de data-prioridade="Proridade"

                // Compara a prioridade selecionada com a do card (ignorando maiúsculas/minúsculas)
                const deveMostrar = (prioridadeSelecionada === 'Todas') || (prioridadeSelecionada.toLowerCase() === prioridadeDoCard.toLowerCase());

                if (deveMostrar) {
                    card.style.display = 'flex'; // Mostra o card
                    cardsVisiveis++;
                } else {
                    card.style.display = 'none'; // Esconde o card
                }
            });

            // --- Opcional: Mostrar uma mensagem se nenhum card corresponder ao filtro ---
            const mensagemSemComunicados = document.querySelector('.no-comunicados-filtro');
           
            if (cardsVisiveis === 0 && todosOsCards.length > 0) {
                // Se já existe a mensagem, não faz nada
                if (!mensagemSemComunicados) {
                    const novaMensagem = document.createElement('div');
                    novaMensagem.className = 'no-comunicados no-comunicados-filtro'; // Reutiliza o estilo
                    novaMensagem.innerHTML = `
                        <i class="bx bx-info-circle"></i>
                        <p>Nenhum comunicado encontrado para a prioridade selecionada.</p>
                    `;
                    comunicadosGrid.appendChild(novaMensagem);
                }
            } else {
                // Se há cards visíveis, remove a mensagem de filtro (se existir)
                if (mensagemSemComunicados) {
                    mensagemSemComunicados.remove();
                }
            }
        });
    }
});