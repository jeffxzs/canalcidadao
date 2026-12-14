"""Exportações sem registros individuais, conteúdo de denúncias ou coordenadas."""
import csv
from io import BytesIO
from xml.sax.saxutils import escape

from django.http import HttpResponse
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _decimal(valor):
    return '—' if valor is None else str(valor).replace('.', ',')


def _periodo(filtros):
    def data(chave, padrao):
        return filtros[chave].strftime('%d/%m/%Y') if filtros[chave] else padrao

    return [
        ('Município', {'legado': 'Sem município', '': 'Todos'}.get(filtros['municipio'], filtros['municipio'])),
        ('Categoria', str(filtros['categoria'] or 'Todas')),
        ('Cadastro', data('inicio', 'Início do histórico') + ' até ' + data('fim', 'hoje')),
        ('Emissão', timezone.localtime().strftime('%d/%m/%Y %H:%M %Z')),
    ]


def _secoes(dados):
    r = dados['resumo']
    yield 'Indicadores gerais', ['Indicador', 'Valor'], [
        ('Denúncias', r['total']), ('Em aberto', r['abertas']), ('Resolvidas', r['resolvidas']),
        ('Arquivadas', r['arquivadas']), ('Com localização', r['localizadas']),
        ('Abertas sem encaminhamento', r['sem_destino']),
        ('Taxa de resolução (%)', _decimal(r['taxa'])),
        ('Tempo médio até a última resolução (horas)', _decimal(r['horas'])),
        ('Resolvidas com histórico de conclusão', r['amostra']),
    ]
    yield 'Municípios', ['Município', 'Total', 'Abertas', 'Resolvidas', 'Arquivadas', 'Com ponto', 'Taxa (%)'], [
        (c['nome'], c['total'], c['abertas'], c['resolvidas'], c['arquivadas'], c['localizadas'],
         _decimal(c['taxa'])) for c in dados['cidades']
    ]
    yield 'Prazos por secretaria', [
        'Secretaria', 'Abertas', 'Vencidas', 'Até 24 h', 'Avaliadas', 'No prazo', 'Cumprimento (%)',
    ], [
        (s['nome'], s['abertas'], s['vencidas'], s['breve'], s['avaliadas'], s['pontuais'], _decimal(s['taxa']))
        for s in dados['secretarias']
    ]
    for chave, titulo in [('situacoes', 'Status atual'), ('categorias', 'Categorias'),
                          ('bairros', 'Localidades mais frequentes (até 10)'), ('meses', 'Evolução mensal (até 12 meses)')]:
        yield titulo, ['Grupo', 'Denúncias'], [(i['nome'], i['total']) for i in dados[chave]]


def _celula(valor):
    if isinstance(valor, str) and valor.lstrip().startswith(('=', '+', '-', '@')):
        return "'" + valor
    return valor


def _csv(dados, filtros):
    resposta = HttpResponse(content_type='text/csv; charset=utf-8')
    resposta.write('\ufeff')
    escritor = csv.writer(resposta, delimiter=';')
    extras = ['Vencidas', 'Vencem em até 24 h', 'Avaliadas', 'No prazo', 'Cumprimento (%)']
    escritor.writerow(['Seção', 'Grupo', 'Valor ou total', 'Abertas', 'Resolvidas', 'Arquivadas', 'Com ponto', 'Taxa (%)', *extras])
    for titulo, _, linhas in [('Filtros', [], _periodo(filtros)), *_secoes(dados)]:
        for linha in linhas:
            if titulo == 'Prazos por secretaria':
                nome, abertas, *prazos = linha
                escritor.writerow([titulo, _celula(nome), '', abertas, '', '', '', '', *prazos])
            else:
                escritor.writerow([titulo, *map(_celula, linha), *([''] * (7 + len(extras) - len(linha)))])
    return resposta


def _pdf(dados, filtros):
    arquivo = BytesIO()
    doc = SimpleDocTemplate(arquivo, pagesize=A4, title='CidadaOn | Inteligência territorial',
                            leftMargin=36, rightMargin=36, topMargin=44, bottomMargin=42)
    verde = colors.HexColor('#0F6B66')
    tinta = colors.HexColor('#12201F')
    estilo = ParagraphStyle('texto', fontName='Helvetica', fontSize=9, leading=12, textColor=tinta)
    rotulo = ParagraphStyle('rotulo', parent=estilo, fontName='Helvetica-Bold', textColor=colors.white)
    titulo = ParagraphStyle('titulo', parent=estilo, fontName='Helvetica-Bold', textColor=verde,
                            fontSize=13, leading=17, spaceBefore=12, spaceAfter=5, keepWithNext=True)
    blocos = [
        Paragraph('Inteligência territorial', ParagraphStyle('principal', parent=titulo, fontSize=22, leading=26)),
        Paragraph(' &nbsp; | &nbsp; '.join(f'<b>{k}</b> {escape(v)}' for k, v in _periodo(filtros)), estilo),
        Spacer(1, 4),
    ]
    for secao, colunas, linhas in _secoes(dados):
        if not linhas:
            continue
        blocos.append(Paragraph(escape(secao), titulo))
        matriz = [[Paragraph(escape(c), rotulo) for c in colunas]]
        matriz.extend([[Paragraph(escape(str(c)), estilo) for c in linha] for linha in linhas])
        larguras = [doc.width - 102, 102] if len(colunas) == 2 else [doc.width - 390] + [65] * 6
        if secao == 'Prazos por secretaria':
            larguras = [doc.width - 383, 53, 58, 52, 62, 60, 98]
        tabela = Table(matriz, colWidths=larguras, repeatRows=1)
        tabela.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), verde),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#EAF3F2'), colors.white]),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        blocos.append(tabela)
    blocos.append(Paragraph('Taxa = resolvidas / total, incluindo arquivadas. O traço indica ausência de base para cálculo. '
                            'Cumprimento = resolvidas no prazo / resolvidas com prazo e histórico válido, '
                            'segundo a última resolução e a secretaria atual. '
                            'O período filtra a data de cadastro, com o status atual das denúncias.', estilo))

    def rodape(canvas, documento):
        canvas.setFillColor(tinta)
        canvas.setFont('Helvetica', 9)
        canvas.drawString(36, 22, 'CidadaOn   /   Uso interno')
        canvas.drawRightString(A4[0] - 36, 22, f'Página {documento.page}')

    doc.build(blocos, onFirstPage=rodape, onLaterPages=rodape)
    return HttpResponse(arquivo.getvalue(), content_type='application/pdf')


def exportar(formato, dados, filtros):
    resposta = _csv(dados, filtros) if formato == 'csv' else _pdf(dados, filtros)
    resposta['Content-Disposition'] = f'attachment; filename="cidadaon-territorio-{timezone.localdate()}.{formato}"'
    return resposta
