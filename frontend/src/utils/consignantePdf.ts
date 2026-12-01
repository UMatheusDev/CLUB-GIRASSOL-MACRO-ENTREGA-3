import type { jsPDF as JsPDF } from 'jspdf'

import girassolMarcaDagua from '../assets/girassol-marca-dagua.jpg'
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

function moedaSemQuebra(centavos: number): string {
  return formatarMoeda(centavos).replace(' ', '\u00a0')
}

async function carregarMarcaDaguaDataUrl(): Promise<string | null> {
  try {
    const resposta = await fetch(girassolMarcaDagua)
    if (!resposta.ok) return null

    const bitmap = await createImageBitmap(await resposta.blob())
    const canvas = document.createElement('canvas')
    canvas.width = bitmap.width
    canvas.height = bitmap.height

    const contexto = canvas.getContext('2d')
    if (!contexto) return null

    contexto.globalAlpha = 0.06
    contexto.drawImage(bitmap, 0, 0)
    return canvas.toDataURL('image/png')
  } catch {
    return null
  }
}

function desenharMarcaDagua(doc: JsPDF, imagem: string | null): void {
  if (!imagem) return

  const largura = doc.internal.pageSize.getWidth()
  const altura = doc.internal.pageSize.getHeight()
  const dimensoes = doc.getImageProperties(imagem)
  const escala = Math.max(largura / dimensoes.width, altura / dimensoes.height)
  const larguraImagem = dimensoes.width * escala
  const alturaImagem = dimensoes.height * escala

  doc.addImage(
    imagem,
    'PNG',
    (largura - larguraImagem) / 2,
    (altura - alturaImagem) / 2,
    larguraImagem,
    alturaImagem,
    undefined,
    'FAST',
  )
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
  const marcaDagua = await carregarMarcaDaguaDataUrl()
  const { consignante, periodo, resumo } = dados

  desenharMarcaDagua(doc, marcaDagua)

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
      ['Total vendido', moedaSemQuebra(resumo.total_vendido_centavos)],
      [
        'Descontos concedidos',
        moedaSemQuebra(resumo.total_descontos_centavos),
      ],
      ['Comissão da loja', moedaSemQuebra(resumo.total_loja_centavos)],
      [
        'A receber pela cliente (repasse)',
        moedaSemQuebra(resumo.total_repasse_centavos),
      ],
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

  const totalValor = dados.itens.reduce(
    (total, item) => total + item.valor_centavos,
    0,
  )
  const totalLoja = dados.itens.reduce(
    (total, item) => total + item.loja_centavos,
    0,
  )
  const totalRepasse = dados.itens.reduce(
    (total, item) => total + item.repasse_centavos,
    0,
  )

  autoTable(doc, {
    startY: inicioTabela + 4,
    theme: 'grid',
    head: [['Data', 'Peça', 'Valor', 'Loja', 'Repasse']],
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
            `${moedaSemQuebra(item.valor_centavos)}` +
              (item.desconto_centavos > 0
                ? `\n(de ${moedaSemQuebra(item.valor_original_centavos)})`
                : ''),
            moedaSemQuebra(item.loja_centavos),
            moedaSemQuebra(item.repasse_centavos),
          ])
        : [['—', 'Nenhuma venda no período', '', '', '']],
    foot: [
      [
        {
          content: 'TOTAL · Repasse a receber pela cliente',
          colSpan: 2,
          styles: { halign: 'left', textColor: PDF_CORES.gold },
        },
        {
          content: moedaSemQuebra(totalValor),
          styles: { halign: 'right' },
        },
        {
          content: moedaSemQuebra(totalLoja),
          styles: { halign: 'right' },
        },
        {
          content: moedaSemQuebra(totalRepasse),
          styles: {
            halign: 'right',
            fillColor: PDF_CORES.gold,
            textColor: PDF_CORES.seed,
          },
        },
      ],
    ],
    showFoot: 'lastPage',
    willDrawPage: (dadosPagina) => {
      if (dadosPagina.pageNumber > 1) {
        desenharMarcaDagua(doc, marcaDagua)
      }
    },
    styles: ESTILOS_TABELA,
    headStyles: estiloCabecalhoTabela(),
    footStyles: {
      fillColor: PDF_CORES.seed,
      textColor: PDF_CORES.cream,
      fontStyle: 'bold',
      fontSize: 8.5,
    },
    columnStyles: {
      0: { cellWidth: 20 },
      1: { cellWidth: 88 },
      2: { cellWidth: 26, halign: 'right' },
      3: { cellWidth: 23, halign: 'right' },
      4: { cellWidth: 25, halign: 'right' },
    },
    alternateRowStyles: ESTILOS_ALTERNADOS,
  })

  const larguraPagina = doc.internal.pageSize.getWidth()
  const alturaPagina = doc.internal.pageSize.getHeight()
  let yMensagem = finalYDoDoc(doc) + 7
  if (yMensagem > alturaPagina - 24) {
    doc.addPage('a4')
    desenharMarcaDagua(doc, marcaDagua)
    yMensagem = 22
  }

  const prefixo = 'Caro cliente, seu repasse será '
  const valorRepasse = `${moedaSemQuebra(totalRepasse)}.`

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(9.5)
  const larguraPrefixo = doc.getTextWidth(prefixo)

  doc.setFont('helvetica', 'bold')
  doc.setFontSize(11)
  const larguraValor = doc.getTextWidth(valorRepasse)
  const larguraTexto = larguraPrefixo + larguraValor
  const larguraQuadro = Math.min(larguraTexto + 12, larguraPagina - 28)
  const alturaQuadro = 9
  const inicioX = (larguraPagina - larguraTexto) / 2
  const inicioQuadro = (larguraPagina - larguraQuadro) / 2

  doc.setFillColor(...PDF_CORES.seed)
  doc.setDrawColor(...PDF_CORES.gold)
  doc.setLineWidth(0.5)
  doc.roundedRect(
    inicioQuadro,
    yMensagem - 3.7,
    larguraQuadro,
    alturaQuadro,
    2,
    2,
    'FD',
  )

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(9.5)
  doc.setTextColor(...PDF_CORES.cream)
  doc.text(prefixo, inicioX, yMensagem + 2)

  doc.setFont('helvetica', 'bold')
  doc.setFontSize(11)
  doc.setTextColor(...PDF_CORES.gold)
  doc.text(valorRepasse, inicioX + larguraPrefixo, yMensagem + 2)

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
