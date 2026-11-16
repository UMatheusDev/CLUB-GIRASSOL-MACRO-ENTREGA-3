import type { Relatorio } from '../services/relatorios'
import { formatarMoeda } from './money'

type Cor = [number, number, number]

const COR: Record<string, Cor> = {
  seed: [61, 40, 25],
  gold: [224, 162, 51],
  petal: [238, 189, 92],
  cream: [253, 250, 244],
  ink: [58, 50, 43],
  muted: [120, 110, 100],
}

const FORMAS: Array<{ chave: string; rotulo: string }> = [
  { chave: 'Pix', rotulo: 'Pix' },
  { chave: 'Dinheiro', rotulo: 'Dinheiro' },
  { chave: 'Cartao de Credito', rotulo: 'Cartão de Crédito' },
  { chave: 'Credito Club', rotulo: 'Crédito Club' },
]

function dataBr(iso: string): string {
  const [ano, mes, dia] = iso.split('-')
  return `${dia}/${mes}/${ano}`
}

function finalYDoDoc(doc: unknown): number {
  return (
    (doc as { lastAutoTable?: { finalY?: number } }).lastAutoTable?.finalY ?? 0
  )
}

export async function exportarRelatorioPdf(relatorio: Relatorio): Promise<void> {
  const { jsPDF } = await import('jspdf')
  const { default: autoTable } = await import('jspdf-autotable')

  const doc = new jsPDF({ unit: 'mm', format: 'a4' })
  const largura = doc.internal.pageSize.getWidth()
  const altura = doc.internal.pageSize.getHeight()

  doc.setFillColor(...COR.seed)
  doc.rect(0, 0, largura, 36, 'F')

  doc.setFillColor(...COR.gold)
  doc.circle(18, 18, 6.2, 'F')
  doc.setFillColor(...COR.seed)
  doc.circle(18, 18, 3.1, 'F')

  doc.setTextColor(...COR.cream)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(17)
  doc.text('Club Girassol', 28, 15)

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(9)
  doc.text('Relatório financeiro · prestação de contas', 28, 21)
  doc.text(
    `Período: ${dataBr(relatorio.periodo.data_inicio)} a ${dataBr(relatorio.periodo.data_fim)}`,
    28,
    27,
  )

  doc.setDrawColor(...COR.gold)
  doc.setLineWidth(0.6)
  doc.line(14, 41, largura - 14, 41)

  doc.setTextColor(...COR.seed)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(12)
  doc.text('Resumo financeiro', 14, 49)

  autoTable(doc, {
    startY: 53,
    theme: 'grid',
    head: [['Indicador', 'Valor']],
    body: [
      ['Total de vendas', String(relatorio.resumo.total_vendas)],
      ['Total bruto', formatarMoeda(relatorio.resumo.total_bruto)],
      ['Comissão da loja', formatarMoeda(relatorio.resumo.comissao_loja)],
      [
        'Repasse às consignantes',
        formatarMoeda(relatorio.resumo.valor_consignantes),
      ],
      ['Ticket médio', formatarMoeda(relatorio.resumo.ticket_medio)],
    ],
    styles: { font: 'helvetica', fontSize: 9, textColor: COR.ink },
    headStyles: { fillColor: COR.gold, textColor: COR.seed, fontStyle: 'bold' },
    columnStyles: { 1: { halign: 'right', cellWidth: 40 } },
    alternateRowStyles: { fillColor: [250, 246, 238] },
  })

  let posicaoY = finalYDoDoc(doc) + 10

  doc.setTextColor(...COR.seed)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(12)
  doc.text('Formas de pagamento', 14, posicaoY)

  autoTable(doc, {
    startY: posicaoY + 4,
    theme: 'grid',
    head: [['Forma', 'Total arrecadado']],
    body: FORMAS.map((forma) => [
      forma.rotulo,
      formatarMoeda(relatorio.por_forma_pagamento[forma.chave] ?? 0),
    ]),
    styles: { font: 'helvetica', fontSize: 9, textColor: COR.ink },
    headStyles: { fillColor: COR.gold, textColor: COR.seed, fontStyle: 'bold' },
    columnStyles: { 1: { halign: 'right', cellWidth: 40 } },
    alternateRowStyles: { fillColor: [250, 246, 238] },
  })

  posicaoY = finalYDoDoc(doc) + 10

  doc.setTextColor(...COR.seed)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(12)
  doc.text('Resumo por consignante', 14, posicaoY)

  const totalPecas = relatorio.por_consignante.reduce(
    (total, item) => total + item.quantidade_pecas,
    0,
  )
  const totalReceber = relatorio.por_consignante.reduce(
    (total, item) => total + item.valor_a_receber,
    0,
  )

  autoTable(doc, {
    startY: posicaoY + 4,
    theme: 'grid',
    head: [['#', 'Consignante', 'Peças', 'Valor a receber']],
    body:
      relatorio.por_consignante.length > 0
        ? relatorio.por_consignante.map((item) => [
            String(item.consignante_id),
            item.nome,
            String(item.quantidade_pecas),
            formatarMoeda(item.valor_a_receber),
          ])
        : [['—', 'Nenhuma venda no período', '0', formatarMoeda(0)]],
    foot: [
      ['', 'Total', String(totalPecas), formatarMoeda(totalReceber)],
    ],
    styles: { font: 'helvetica', fontSize: 9, textColor: COR.ink },
    headStyles: { fillColor: COR.gold, textColor: COR.seed, fontStyle: 'bold' },
    footStyles: { fillColor: [240, 232, 218], textColor: COR.seed, fontStyle: 'bold' },
    columnStyles: {
      0: { cellWidth: 10 },
      2: { halign: 'right', cellWidth: 18 },
      3: { halign: 'right', cellWidth: 38 },
    },
    alternateRowStyles: { fillColor: [250, 246, 238] },
  })

  const totalPaginas = doc.getNumberOfPages()
  const geradoEm = new Date().toLocaleString('pt-BR')

  for (let pagina = 1; pagina <= totalPaginas; pagina += 1) {
    doc.setPage(pagina)
    doc.setDrawColor(...COR.gold)
    doc.setLineWidth(0.3)
    doc.line(14, altura - 14, largura - 14, altura - 14)
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(7.5)
    doc.setTextColor(...COR.muted)
    doc.text(`Club Girassol · gerado em ${geradoEm}`, 14, altura - 9)
    doc.text(`Página ${pagina} de ${totalPaginas}`, largura - 14, altura - 9, {
      align: 'right',
    })
  }

  doc.save(
    `relatorio-club-girassol-${relatorio.periodo.data_inicio}-a-${relatorio.periodo.data_fim}.pdf`,
  )
}
