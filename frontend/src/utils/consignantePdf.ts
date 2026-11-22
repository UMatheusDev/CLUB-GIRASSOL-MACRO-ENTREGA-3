import type { RelatorioConsignacao, RelatorioPecas } from '../services/consignanteRelatorios'
import { formatarMoeda } from './money'
import { rotuloDesconto } from './vendas'
import {
  PDF_CORES,
  carregarLogoDataUrl,
  dataBr,
  desenharCabecalho,
  desenharRodape,
  finalYDoDoc,
} from './pdfTheme'

function nomeArquivo(nome: string): string {
  const semAcento = nome
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-zA-Z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '')
  return semAcento || 'Consignante'
}

function dataHoje(): string {
  const hoje = new Date()
  const local = new Date(hoje.getTime() - hoje.getTimezoneOffset() * 60000)
  return local.toISOString().slice(0, 10)
}

function detalhes(item: {
  categoria: string | null
  marca: string | null
  tamanho: string | null
  cor: string | null
}): string {
  return (
    [item.categoria, item.marca, item.tamanho, item.cor]
      .filter(Boolean)
      .join(' · ') || '—'
  )
}

function estiloCabecalhoTabela() {
  return {
    fillColor: PDF_CORES.gold,
    textColor: PDF_CORES.seed,
    fontStyle: 'bold' as const,
  }
}

const ESTILOS_TABELA = {
  font: 'helvetica' as const,
  fontSize: 8,
  textColor: PDF_CORES.ink,
  cellPadding: 2,
}

const ESTILOS_ALTERNADOS = { fillColor: [250, 246, 238] as [number, number, number] }

export async function exportarConsignacaoPdf(
  dados: RelatorioConsignacao,
): Promise<void> {
  const { jsPDF } = await import('jspdf')
  const { default: autoTable } = await import('jspdf-autotable')
  const doc = new jsPDF({ unit: 'mm', format: 'a4' })
  const logo = await carregarLogoDataUrl()
  const { consignante, periodo, resumo } = dados

  desenharCabecalho(doc, {
    logo,
    subtitulo: 'Relatório de consignação',
    periodo: `Período: ${dataBr(periodo.data_inicio)} a ${dataBr(periodo.data_fim)}`,
  })

  doc.setTextColor(...PDF_CORES.seed)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(13)
  doc.text(consignante.nome, 14, 49)

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(8.5)
  doc.setTextColor(...PDF_CORES.ink)
  const contatos = [
    consignante.cpf ? `CPF: ${consignante.cpf}` : null,
    consignante.telefone ? `Tel.: ${consignante.telefone}` : null,
    consignante.email ? `E-mail: ${consignante.email}` : null,
  ]
    .filter(Boolean)
    .join(' · ')
  doc.text(contatos || 'Sem dados de contato', 14, 55)
  doc.text(`Repasse: ${consignante.resumo_comissao}`, 14, 60)

  autoTable(doc, {
    startY: 64,
    theme: 'grid',
    head: [['Resumo financeiro', 'Valor']],
    body: [
      ['Peças cadastradas', String(resumo.pecas_cadastradas)],
      ['Peças vendidas no período', String(resumo.pecas_vendidas)],
      ['Peças disponíveis', String(resumo.pecas_disponiveis)],
      ['Total vendido', formatarMoeda(resumo.total_vendido_centavos)],
      [
        'Descontos concedidos',
        formatarMoeda(resumo.total_descontos_centavos),
      ],
      ['Comissão da loja', formatarMoeda(resumo.total_loja_centavos)],
      ['A receber (repasse)', formatarMoeda(resumo.total_repasse_centavos)],
    ],
    styles: ESTILOS_TABELA,
    headStyles: estiloCabecalhoTabela(),
    columnStyles: { 1: { halign: 'right', cellWidth: 45 } },
    alternateRowStyles: ESTILOS_ALTERNADOS,
  })

  const inicioTabela = finalYDoDoc(doc) + 9
  doc.setTextColor(...PDF_CORES.seed)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(11)
  doc.text('Vendas no período', 14, inicioTabela)

  autoTable(doc, {
    startY: inicioTabela + 4,
    theme: 'grid',
    head: [['Data', 'Peça', 'Valor', 'Loja', 'Repasse', 'Acumulado']],
    body:
      dados.itens.length > 0
        ? dados.itens.map((item) => [
            item.data_venda_formatada,
            `${item.codigo} · ${item.descricao || 'Sem descrição'}\n` +
              `(${item.percentual_consignante}% repasse` +
              (item.desconto_centavos > 0
                ? ` · Promo ${rotuloDesconto(item)}`
                : '') +
              ')',
            `${formatarMoeda(item.valor_centavos)}` +
              (item.desconto_centavos > 0
                ? `\n(de ${formatarMoeda(item.valor_original_centavos)})`
                : ''),
            formatarMoeda(item.loja_centavos),
            formatarMoeda(item.repasse_centavos),
            formatarMoeda(item.acumulado_repasse_centavos),
          ])
        : [['—', 'Nenhuma venda no período', '', '', '', '']],
    styles: ESTILOS_TABELA,
    headStyles: estiloCabecalhoTabela(),
    columnStyles: {
      0: { cellWidth: 20 },
      1: { cellWidth: 66 },
      2: { cellWidth: 27, halign: 'right' },
      3: { cellWidth: 22, halign: 'right' },
      4: { cellWidth: 22, halign: 'right' },
      5: { cellWidth: 25, halign: 'right' },
    },
    alternateRowStyles: ESTILOS_ALTERNADOS,
  })

  desenharRodape(doc)
  doc.save(
    `Consignacao_${nomeArquivo(consignante.nome)}_${periodo.data_inicio}_a_${periodo.data_fim}.pdf`,
  )
}

export async function exportarPecasConsignantePdf(
  dados: RelatorioPecas,
): Promise<void> {
  const { jsPDF } = await import('jspdf')
  const { default: autoTable } = await import('jspdf-autotable')
  const doc = new jsPDF({
    unit: 'mm',
    format: 'a4',
    orientation: 'landscape',
  })
  const logo = await carregarLogoDataUrl()
  const { consignante, resumo, grupos } = dados

  desenharCabecalho(doc, {
    logo,
    subtitulo: 'Relatório de peças cadastradas',
    periodo: 'Inventário / acervo da consignante',
  })

  doc.setTextColor(...PDF_CORES.seed)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(13)
  doc.text(consignante.nome, 14, 49)

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(8.5)
  doc.setTextColor(...PDF_CORES.ink)
  const contatos = [
    consignante.cpf ? `CPF: ${consignante.cpf}` : null,
    consignante.telefone ? `Tel.: ${consignante.telefone}` : null,
    consignante.email ? `E-mail: ${consignante.email}` : null,
  ]
    .filter(Boolean)
    .join(' · ')
  doc.text(contatos || 'Sem dados de contato', 14, 55)

  autoTable(doc, {
    startY: 60,
    theme: 'grid',
    head: [['Resumo', 'Valor']],
    body: [
      ['Peças', String(resumo.total_pecas)],
      ['Valor total', formatarMoeda(resumo.valor_total_centavos)],
      ['Loja', formatarMoeda(resumo.loja_total_centavos)],
      ['Repasse', formatarMoeda(resumo.repasse_total_centavos)],
    ],
    styles: ESTILOS_TABELA,
    headStyles: estiloCabecalhoTabela(),
    columnStyles: { 1: { halign: 'right', cellWidth: 50 } },
    alternateRowStyles: ESTILOS_ALTERNADOS,
    margin: { left: 14, right: 200 },
  })

  let y = finalYDoDoc(doc) + 8
  const secoes = [
    {
      chave: 'fixa',
      titulo: 'Comissão Fixa (65% / 35%)',
      grupo: grupos.fixa,
    },
    {
      chave: 'variavel',
      titulo: 'Comissão Variável',
      grupo: grupos.variavel,
    },
  ].filter((secao) => secao.grupo && secao.grupo.total_pecas > 0)

  if (secoes.length === 0) {
    doc.setTextColor(...PDF_CORES.muted)
    doc.setFontSize(10)
    doc.text('Nenhuma peça encontrada para os filtros informados.', 14, y + 4)
  }

  for (const secao of secoes) {
    const grupo = secao.grupo!
    if (y > 165) {
      doc.addPage('a4', 'landscape')
      y = 18
    }

    doc.setTextColor(...PDF_CORES.seed)
    doc.setFont('helvetica', 'bold')
    doc.setFontSize(11)
    doc.text(secao.titulo, 14, y)

    doc.setFont('helvetica', 'normal')
    doc.setFontSize(8)
    doc.setTextColor(...PDF_CORES.ink)
    doc.text(
      `Peças: ${grupo.total_pecas} · Valor: ${formatarMoeda(grupo.valor_total_centavos)} · ` +
        `Loja: ${formatarMoeda(grupo.loja_total_centavos)} · ` +
        `Repasse: ${formatarMoeda(grupo.repasse_total_centavos)}`,
      14,
      y + 4,
    )

    autoTable(doc, {
      startY: y + 7,
      theme: 'grid',
      head: [[
        'Código',
        'Descrição',
        'Detalhes',
        'Comissão',
        'Valor',
        'Loja',
        'Repasse',
        'Status',
        'Data',
      ]],
      body: grupo.itens.map((item) => [
        item.codigo,
        `${item.descricao || 'Sem descrição'}` +
          (item.em_promocao ? `\nPromo ${rotuloDesconto(item)}` : ''),
        detalhes(item),
        `${item.percentual_loja}/${item.percentual_consignante}`,
        `${formatarMoeda(item.valor_centavos)}` +
          (item.em_promocao
            ? `\n(de ${formatarMoeda(item.valor_original_centavos)})`
            : ''),
        formatarMoeda(item.loja_centavos),
        formatarMoeda(item.repasse_centavos),
        item.status === 'Disponivel' ? 'Disponível' : 'Vendida',
        item.data_cadastro_formatada,
      ]),
      styles: ESTILOS_TABELA,
      headStyles: estiloCabecalhoTabela(),
      columnStyles: {
        0: { cellWidth: 18 },
        1: { cellWidth: 68 },
        2: { cellWidth: 58 },
        3: { cellWidth: 22, halign: 'center' },
        4: { cellWidth: 26, halign: 'right' },
        5: { cellWidth: 22, halign: 'right' },
        6: { cellWidth: 22, halign: 'right' },
        7: { cellWidth: 18 },
        8: { cellWidth: 15 },
      },
      alternateRowStyles: ESTILOS_ALTERNADOS,
      margin: { left: 14, right: 14 },
    })

    y = finalYDoDoc(doc) + 9
  }

  desenharRodape(doc)
  doc.save(`Pecas_${nomeArquivo(consignante.nome)}_${dataHoje()}.pdf`)
}
