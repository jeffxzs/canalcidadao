(() => {
    const tabela = document.querySelector('#result_list');
    const caixa = tabela?.closest('.results');
    const barra = document.querySelector('.colunas-fila');
    if (!caixa || !barra) return;

    caixa.tabIndex = 0;
    caixa.setAttribute('role', 'region');
    caixa.setAttribute('aria-label', 'Fila de denúncias com rolagem horizontal');
    const [inicio, fim] = barra.querySelectorAll('button');
    inicio.onclick = () => { caixa.scrollLeft = 0; };
    fim.onclick = () => { caixa.scrollLeft = caixa.scrollWidth; };

    const ajustar = new ResizeObserver(() => {
        barra.hidden = caixa.scrollWidth <= caixa.clientWidth;
    });
    ajustar.observe(caixa);
    ajustar.observe(tabela);
})();
