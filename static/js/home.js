let slideIndex = 0;
const slides = document.querySelectorAll(".slide");

// Função para mostrar os slides automaticamente
function showSlides() {
  // Remove a classe "active" de todos os slides
  slides.forEach(slide => slide.classList.remove("active"));

  // Incrementa o índice do slide
  slideIndex++;

  // Volta ao primeiro slide se passar do último
  if (slideIndex > slides.length) slideIndex = 1;

  // Adiciona a classe "active" ao slide atual
  slides[slideIndex - 1].classList.add("active");

  // Chama a função novamente após 3 segundos
  setTimeout(showSlides, 6000);
}

// Inicializa o slideshow
showSlides();

// Função para ajustar a altura do slideshow de acordo com os cards da direita
function ajustarAlturaSlideshow() {
  const mainRight = document.querySelector('.main-right');
  const slideshow = document.querySelector('.slideshow-container');

  if (!mainRight || !slideshow) return; // Segurança caso os elementos não existam

  let alturaTotal = 0;

  // Somar altura de todas as imagens dentro do main-right
  mainRight.querySelectorAll('img').forEach(img => {
    alturaTotal += img.offsetHeight + 10; // 10px de gap
  });

  slideshow.style.height = alturaTotal + 'px';
}

// Ajusta a altura quando a página carrega e ao redimensionar a janela
window.addEventListener('load', ajustarAlturaSlideshow);
window.addEventListener('resize', ajustarAlturaSlideshow);


document.addEventListener("DOMContentLoaded", function () {
  const userIcon = document.getElementById("userMenu");
  const dropdown = document.getElementById("dropdownMenu");

  userIcon.addEventListener("click", () => {
    dropdown.classList.toggle("show");
  });

  // Fechar se clicar fora
  document.addEventListener("click", (event) => {
    if (!userIcon.contains(event.target) && !dropdown.contains(event.target)) {
      dropdown.classList.remove("show");
    }
  });
});