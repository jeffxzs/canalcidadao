(() => {
    'use strict';
    const botao = document.getElementById('abrir-calor');
    const camada = document.getElementById('camada');
    const aviso = document.getElementById('aviso-mapa');
    const pontos = JSON.parse(document.getElementById('calor').textContent);
    const limites = JSON.parse(document.getElementById('limites').textContent);
    let mapa;
    botao.disabled = false;
    botao.addEventListener('click', () => {
        if (!window.L?.heatLayer) {
            aviso.textContent = 'Mapa indisponível. Consulte os indicadores por município.';
            return;
        }
        camada.hidden = !camada.hidden;
        botao.setAttribute('aria-expanded', String(!camada.hidden));
        botao.textContent = camada.hidden ? 'Abrir mapa de calor' : 'Fechar mapa de calor';
        if (camada.hidden) return;
        if (mapa) return mapa.invalidateSize();
        mapa = L.map('territorio-mapa', {
            scrollWheelZoom: false, zoomControl: false, minZoom: 7, maxZoom: 14,
            zoomAnimation: false, fadeAnimation: false,
        });
        L.control.zoom({ zoomInTitle: 'Aproximar', zoomOutTitle: 'Afastar' }).addTo(mapa);
        L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
            referrerPolicy: 'origin',
        }).on('tileerror', () => {
            aviso.textContent = 'Cartografia indisponível ou incompleta. A concentração continua visível.';
        }).addTo(mapa);
        L.geoJSON(limites, { color: '#09655e', weight: 2, fillOpacity: 0.04, interactive: false }).addTo(mapa);
        mapa.fitBounds(pontos.map(([lat, lng]) => [lat, lng]), { maxZoom: 12, padding: [42, 42] });
        L.heatLayer(pontos, {
            radius: 24, blur: 18, maxZoom: 7, minOpacity: 0.34,
            max: pontos.reduce((maior, p) => Math.max(maior, p[2]), 1),
            gradient: { 0.2: '#2065ca', 0.45: '#06aa9c', 0.7: '#ffce42', 1: '#ce3526' },
        }).addTo(mapa);
    });
})();
