(() => {
    'use strict';
    const bloco = document.querySelector('.geo');
    if (!bloco || !window.L) return;

    const campo = nome => bloco.querySelector('[data-' + nome + ']');
    const malha = JSON.parse(document.getElementById('malha-mapa').textContent);
    const pontos = JSON.parse(document.getElementById('pontos-mapa')?.textContent || '[]');
    const editar = bloco.hasAttribute('data-editar');
    const painel = document.getElementById('mapa-painel');
    const bairro = document.getElementById('id_bairro');
    const lat = document.getElementById('id_latitude');
    const lng = document.getElementById('id_longitude');
    const cidadeBairro = () => bairro?.selectedOptions[0]?.text.split(' · ')[1] || '';
    const avisar = texto => { campo('aviso').textContent = texto; };
    const regioes = new Map();
    let mapa, marcado, pedido = 0;

    // Sugestão local para a interface. A validação definitiva é do Django.
    function contem(anel, x, y) {
        let dentro = false;
        for (let i = 0, j = anel.length - 1; i < anel.length; j = i++) {
            const [a, b] = anel[i], [c, d] = anel[j];
            if ((b > y) !== (d > y) && x < (c - a) * (y - b) / (d - b) + a) dentro = !dentro;
        }
        return dentro;
    }

    function municipio(ponto) {
        const area = malha.features.find(({ geometry }) => {
            const poligonos = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates;
            return poligonos.some(([borda, ...ilhas]) => contem(borda, ponto.lng, ponto.lat)
                && !ilhas.some(anel => contem(anel, ponto.lng, ponto.lat)));
        });
        return area?.properties.nome;
    }

    function enquadrar(nome) {
        const limites = regioes.get(nome)?.getBounds() || L.featureGroup([...regioes.values()]).getBounds();
        mapa.fitBounds(limites, { padding: [12, 12], maxZoom: 14 });
    }

    function exibirMarcacao() {
        if (marcado) marcado.remove();
        marcado = null;
        campo('confirmado').hidden = !lat.value || !lng.value;
        if (campo('confirmado').hidden) return;
        campo('resumo').textContent = 'Ponto selecionado: ' + lat.value + ', ' + lng.value;
        if (mapa && Number.isFinite(+lat.value) && Number.isFinite(+lng.value)) {
            marcado = L.circleMarker([+lat.value, +lng.value], {
                radius: 7, color: 'white', fillColor: '#075750', fillOpacity: 1,
            }).addTo(mapa);
        }
    }

    function sugerir(ponto, texto) {
        const cidade = municipio(ponto);
        if (!cidade) {
            avisar('Posição fora da área atendida. Marque um local em Goianinha, Canguaretama ou Natal.');
            return;
        }
        campo('cidade').value = cidade;
        mapa.setView(ponto, 16);
        avisar(texto + ' Confira o local e confirme o ponto.');
    }

    function localizar() {
        if (!navigator.geolocation || !window.isSecureContext) {
            avisar('Localização indisponível. Use o mapa ou informe o endereço manualmente.');
            return;
        }
        const atual = ++pedido;
        avisar('Aguardando autorização de localização…');
        navigator.geolocation.getCurrentPosition(({ coords }) => {
            if (atual !== pedido) return;
            sugerir(L.latLng(coords.latitude, coords.longitude),
                'Precisão estimada: ' + Math.round(coords.accuracy) + ' m.');
        }, () => {
            if (atual === pedido) avisar('Localização não obtida. Você pode marcar o ponto manualmente.');
        }, { timeout: 12000, maximumAge: 0, enableHighAccuracy: true });
    }

    async function buscar() {
        const cep = document.getElementById('mapa-cep').value.trim().replace('-', '');
        const atual = ++pedido;
        if (!/^[0-9]{8}$/.test(cep)) return avisar('Informe um CEP de oito dígitos.');
        avisar('Buscando CEP…');
        const controle = new AbortController();
        const tempo = setTimeout(() => controle.abort(), 8000);
        try {
            const resposta = await fetch('https://brasilapi.com.br/api/cep/v2/' + cep, {
                signal: controle.signal, credentials: 'omit', referrerPolicy: 'no-referrer',
            });
            if (!resposta.ok) throw new Error();
            const dados = await resposta.json();
            if (atual !== pedido) return;
            if (dados.state !== 'RN' || !regioes.has(dados.city)) {
                return avisar('CEP fora da área atendida.');
            }
            const endereco = document.getElementById('id_endereco');
            if (!endereco.value && dados.street) endereco.value = dados.street;
            const opcao = [...bairro.options].find(o =>
                o.text === dados.neighborhood + ' · ' + dados.city);
            if (!bairro.value && opcao) bairro.value = opcao.value;
            const resumo = [dados.street, dados.neighborhood, dados.city].filter(Boolean).join(' · ');
            campo('cidade').value = dados.city;
            const pos = dados.location?.coordinates;
            if (pos && Number.isFinite(+pos.latitude) && Number.isFinite(+pos.longitude)) {
                const ponto = L.latLng(+pos.latitude, +pos.longitude);
                if (municipio(ponto) === dados.city) return sugerir(ponto, resumo + ' (aproximado).');
            }
            enquadrar(dados.city);
            avisar(resumo + '. CEP sem ponto confiável. Ajuste o mapa manualmente.');
        } catch {
            if (atual === pedido) avisar('CEP não localizado. Confira o número ou indique o endereço manualmente.');
        } finally {
            clearTimeout(tempo);
        }
    }

    function iniciarEdicao() {
        campo('cidade').value = cidadeBairro();
        exibirMarcacao();
        if (marcado) mapa.setView(marcado.getLatLng(), 16);
        else enquadrar(cidadeBairro());
        mapa.on('click', evento => {
            ++pedido;
            mapa.panTo(evento.latlng, { animate: false });
            avisar('Confira a mira e confirme o ponto.');
        });
        mapa.on('dragstart', () => { ++pedido; });
        campo('cidade').onchange = () => {
            ++pedido;
            enquadrar(campo('cidade').value);
            avisar('Aproxime o mapa para marcar a ocorrência.');
        };
        campo('buscar').onclick = buscar;
        document.getElementById('mapa-cep').onkeydown = evento => {
            if (evento.key === 'Enter') {
                evento.preventDefault();
                buscar();
            }
        };
        campo('gps').onclick = localizar;
        campo('confirmar').onclick = () => {
            ++pedido;
            const ponto = mapa.getCenter();
            const cidade = municipio(ponto);
            if (!cidade) return avisar('Escolha um ponto dentro de um dos três municípios destacados.');
            if (mapa.getZoom() < 15) return avisar('Aproxime mais o mapa antes de confirmar.');
            if (cidade !== cidadeBairro()) {
                return avisar('O ponto fica em ' + cidade + '. Escolha um bairro desse município no formulário.');
            }
            lat.value = ponto.lat.toFixed(6);
            lng.value = ponto.lng.toFixed(6);
            exibirMarcacao();
            avisar('Ponto confirmado em ' + cidade + '.');
        };
    }

    function exibirPontos() {
        const marcas = L.layerGroup().addTo(mapa);
        const agrupar = campo('agrupar');
        function desenhar() {
            marcas.clearLayers();
            const grupos = new Map();
            for (const p of pontos) {
                const { x, y } = mapa.project(p);
                const chave = agrupar?.ariaPressed === 'true'
                    ? Math.floor(x / 42) + ':' + Math.floor(y / 42) : p.lat + ':' + p.lng;
                if (!grupos.has(chave)) grupos.set(chave, []);
                grupos.get(chave).push(p);
            }
            for (const grupo of grupos.values()) {
                const primeiro = grupo[0];
                const rotulo = grupo.length > 1 ? grupo.length + ' ocorrências' : 'Local da ocorrência';
                const icone = L.divIcon({ className: 'geo-ponto', iconSize: [32, 32],
                    html: grupo.length > 1 ? String(grupo.length) : '●' });
                const marca = L.marker(primeiro, { icon: icone, title: rotulo, keyboard: !!primeiro.url }).addTo(marcas);
                if (!primeiro.url) continue;
                const lista = document.createElement('div');
                lista.className = 'geo-links';
                for (const p of grupo) {
                    const link = document.createElement('a');
                    link.href = p.url;
                    link.textContent = '#' + p.id + ' · ' + p.status;
                    lista.append(link);
                }
                marca.bindPopup(lista);
            }
        }
        mapa.fitBounds(L.latLngBounds(pontos), { maxZoom: 16, padding: [32, 32] });
        desenhar();
        mapa.on('zoomend', desenhar);
        if (agrupar) agrupar.onclick = () => {
            agrupar.ariaPressed = String(agrupar.ariaPressed !== 'true');
            desenhar();
        };
    }

    function iniciar() {
        mapa = L.map('mapa', { scrollWheelZoom: false, zoomControl: false, zoomAnimation: false,
            fadeAnimation: false, markerZoomAnimation: false, minZoom: 7, maxZoom: 19 });
        L.control.zoom({ zoomInTitle: 'Aproximar', zoomOutTitle: 'Afastar' }).addTo(mapa);
        L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
            maxZoom: 19, referrerPolicy: 'origin',
        }).on('tileerror', () => { campo('falha').hidden = false; }).addTo(mapa);
        for (const area of malha.features) {
            const camada = L.geoJSON(area, { interactive: false, color: '#086760', weight: 2, fillOpacity: 0.06 });
            regioes.set(area.properties.nome, camada.addTo(mapa));
        }
        if (editar) iniciarEdicao();
        else exibirPontos();
    }

    if (editar) {
        exibirMarcacao();
        campo('remover').onclick = () => {
            ++pedido;
            lat.value = lng.value = '';
            exibirMarcacao();
            avisar('Marcação removida.');
        };
        bairro.addEventListener('change', () => {
            if (lat.value) campo('remover').click();
            if (mapa) {
                campo('cidade').value = cidadeBairro();
                if (municipio(mapa.getCenter()) !== cidadeBairro()) enquadrar(cidadeBairro());
            }
        });
    }
    bloco.hidden = false;
    campo('abrir').onclick = () => {
        painel.hidden = !painel.hidden;
        campo('abrir').setAttribute('aria-expanded', String(!painel.hidden));
        campo('abrir').textContent = painel.hidden ? 'Abrir mapa' : 'Fechar mapa';
        if (painel.hidden) { ++pedido; return; }
        if (!mapa) iniciar();
        else mapa.invalidateSize();
    };
})();
