// Flash message desaparece após 5 segundos
setTimeout(() => {
    const flash = document.querySelector('.flash');
    if(flash) flash.style.display = 'none';
}, 5000);

// cadastro.js
document.addEventListener("DOMContentLoaded", () => {
    const form = document.querySelector("form");

    form.addEventListener("submit", (e) => {
        // Espera a resposta do servidor via Flask Flash (padrão)
        setTimeout(() => {
            // Seleciona mensagens de sucesso
            const flash = document.querySelector(".flash.sucesso");
            if (flash) {
                // Limpa os campos do formulário
                form.reset();
            }
        }, 100); // Pequeno delay para garantir que o flash já foi renderizado
    });
});
