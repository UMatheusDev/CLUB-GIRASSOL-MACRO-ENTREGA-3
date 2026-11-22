import type { jsPDF as JsPDF } from 'jspdf'

import logoClube from '../assets/logo-club-girassol.png'
import type { Relatorio } from '../services/relatorios'
import { formatarMoeda } from './money'

type Cor = [number, number, number]

const COR: Record<string, Cor> = {
  seed: [54, 35, 7],
  gold: [233, 176, 58],
  petal: [247, 198, 75],
  cream: [255, 251, 242],
  ink: [51, 42, 26],
  muted: [122, 106, 74],
}

function desenharMarca(doc: JsPDF, cx: number, cy: number, raio: number) {
  doc.setFillColor(...COR.gold)
  doc.circle(cx, cy, raio, 'F')

  doc.setDrawColor(...COR.cream)
  doc.setLineWidth(0.35)
  doc.circle(cx, cy, raio - 1, 'S')

  doc.setLineWidth(0.22)
  for (let indice = 0; indice < 12; indice += 1) {
    const angulo = (indice * 30 * Math.PI) / 180
    const inicio = raio * 0.32
    const fim = raio * 0.78
    doc.line(
      cx + Math.cos(angulo) * inicio,
      cy + Math.sin(angulo) * inicio,
      cx + Math.cos(angulo) * fim,
      cy + Math.sin(angulo) * fim,
    )
  }

  doc.setFillColor(...COR.cream)
  doc.circle(cx, cy, raio * 0.16, 'F')
}

const FORMAS: Array<{ chave: string; rotulo: string }> = [
  { chave: 'Pix', rotulo: 'Pix' },
  { chave: 'Dinheiro', rotulo: 'Dinheiro' },
  { chave: 'Cartao de Credito', rotulo: 'Cartão de Crédito' },
  { chave: 'Credito Club', rotulo: 'Crédito do Club' },
  { chave: 'Nao Informado', rotulo: 'Não Informado (histórico)' },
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

async function carregarLogoDataUrl(): Promise<string | null> {
  try {
    const resposta = await fetch(logoClube)
    if (!resposta.ok) return null

    const blob = await resposta.blob()
    return await new Promise<string>((resolver, rejeitar) => {
      const leitor = new FileReader()
      leitor.onload = () => resolver(String(leitor.result))
      leitor.onerror = () => rejeitar(leitor.error)
      leitor.readAsDataURL(blob)
    })
  } catch {
    return null
  }
}

export async function exportarRelatorioPdf(relatorio: Relatorio): Promise<void> {
  const { jsPDF } = await import('jspdf')
  const { default: autoTable } = await import('jspdf-autotable')

  const doc = new jsPDF({ unit: 'mm', format: 'a4' })
  const largura = doc.internal.pageSize.getWidth()
  const altura = doc.internal.pageSize.getHeight()
  const logo = await carregarLogoDataUrl()

  doc.setFillColor(...COR.cream)
  doc.rect(0, 0, largura, 36, 'F')

  doc.setDrawColor(...COR.gold)
  doc.setLineWidth(0.7)
  doc.line(0, 36, largura, 36)

  if (logo) {
    doc.addImage(logo, 'PNG', 14, 5, 25, 25)
  } else {
    desenharMarca(doc, 26.5, 17.5, 9)
  }

  doc.setTextColor(...COR.seed)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(17)
  doc.text('Club Girassol', 43, 15)

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(9)
  doc.setTextColor(...COR.ink)
  doc.text('Relatório financeiro · prestação de contas', 43, 21)
  doc.text(
    `Período: ${dataBr(relatorio.periodo.data_inicio)} a ${dataBr(relatorio.periodo.data_fim)}`,
    43,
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
      [
        'Descontos (promoções)',
        formatarMoeda(relatorio.resumo.total_descontos),
      ],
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
  const totalDescontos = relatorio.por_consignante.reduce(
    (total, item) => total + item.desconto_concedido,
    0,
  )

  autoTable(doc, {
    startY: posicaoY + 4,
    theme: 'grid',
    head: [['#', 'Consignante', 'Peças', 'Descontos', 'Valor a receber']],
    body:
      relatorio.por_consignante.length > 0
        ? relatorio.por_consignante.map((item) => [
            String(item.consignante_id),
            item.nome,
            String(item.quantidade_pecas),
            item.desconto_concedido > 0
              ? formatarMoeda(item.desconto_concedido)
              : '—',
            formatarMoeda(item.valor_a_receber),
          ])
        : [
            [
              '—',
              'Nenhuma venda no período',
              '0',
              formatarMoeda(0),
              formatarMoeda(0),
            ],
          ],
    foot: [
      [
        '',
        'Total',
        String(totalPecas),
        formatarMoeda(totalDescontos),
        formatarMoeda(totalReceber),
      ],
    ],
    styles: { font: 'helvetica', fontSize: 9, textColor: COR.ink },
    headStyles: { fillColor: COR.gold, textColor: COR.seed, fontStyle: 'bold' },
    footStyles: { fillColor: [240, 232, 218], textColor: COR.seed, fontStyle: 'bold' },
    columnStyles: {
      0: { cellWidth: 10 },
      2: { halign: 'right', cellWidth: 16 },
      3: { halign: 'right', cellWidth: 32 },
      4: { halign: 'right', cellWidth: 36 },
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
