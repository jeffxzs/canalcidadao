(() => {
    const menu = document.querySelector('.menu-equipe details');
    const amplo = window.matchMedia('(min-width: 1100px)');
    const ajustar = () => { menu.open = amplo.matches; };
    ajustar();
    amplo.addEventListener('change', ajustar);
})();
