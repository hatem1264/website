// Carrousel de la page d'accueil : défilement automatique, boutons et clavier.
(function () {
    const container = document.querySelector('.slideshow-container');
    if (!container) return;
    const slides = container.querySelectorAll('.slide');
    let index = 0;
    let timer = null;
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    function show(n) {
        index = (n + slides.length) % slides.length;
        slides.forEach((s, i) => s.classList.toggle('active', i === index));
    }
    function start() {
        if (reduceMotion) return;
        stop();
        timer = setInterval(() => show(index + 1), 6000);
    }
    function stop() {
        if (timer) clearInterval(timer);
        timer = null;
    }

    container.querySelector('.prev').addEventListener('click', () => { show(index - 1); start(); });
    container.querySelector('.next').addEventListener('click', () => { show(index + 1); start(); });
    container.addEventListener('mouseenter', stop);
    container.addEventListener('mouseleave', start);
    container.addEventListener('focusin', stop);
    container.addEventListener('focusout', start);
    container.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowLeft') { show(index - 1); }
        if (e.key === 'ArrowRight') { show(index + 1); }
    });

    show(0);
    start();
})();
