import type { jsPDF as JsPDF } from 'jspdf'

import logoClube from '../assets/logo-club-girassol.png'

export type Cor = [number, number, number]

export const PDF_CORES: Record<string, Cor> = {
  seed: [54, 35, 7],
  gold: [233, 176, 58],
  petal: [247, 198, 75],
  cream: [255, 251, 242],
  ink: [51, 42, 26],
  muted: [122, 106, 74],
}

export function dataBr(iso: string): string {
  const [ano, mes, dia] = iso.split('-')
  return `${dia}/${mes}/${ano}`
}

export function finalYDoDoc(doc: unknown): number {
  return (
    (doc as { lastAutoTable?: { finalY?: number } }).lastAutoTable?.finalY ?? 0
  )
}

export async function carregarLogoDataUrl(): Promise<string | null> {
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

function desenharMarca(doc: JsPDF, cx: number, cy: number, raio: number) {
  doc.setFillColor(...PDF_CORES.gold)
  doc.circle(cx, cy, raio, 'F')

  doc.setDrawColor(...PDF_CORES.cream)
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

  doc.setFillColor(...PDF_CORES.cream)
  doc.circle(cx, cy, raio * 0.16, 'F')
}

interface CabecalhoOpcoes {
  logo: string | null
  subtitulo: string
  periodo: string
}

export function desenharCabecalho(
  doc: JsPDF,
  { logo, subtitulo, periodo }: CabecalhoOpcoes,
) {
  const largura = doc.internal.pageSize.getWidth()

  doc.setFillColor(...PDF_CORES.cream)
  doc.rect(0, 0, largura, 36, 'F')

  doc.setDrawColor(...PDF_CORES.gold)
  doc.setLineWidth(0.7)
  doc.line(0, 36, largura, 36)

  if (logo) {
    doc.addImage(logo, 'PNG', 14, 5, 25, 25)
  } else {
    desenharMarca(doc, 26.5, 17.5, 9)
  }

  doc.setTextColor(...PDF_CORES.seed)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(17)
  doc.text('Club Girassol', 43, 15)

  doc.setFont('helvetica', 'normal')
  doc.setFontSize(9)
  doc.setTextColor(...PDF_CORES.ink)
  doc.text(subtitulo, 43, 21)
  doc.text(periodo, 43, 27)

  doc.setDrawColor(...PDF_CORES.gold)
  doc.setLineWidth(0.6)
  doc.line(14, 41, largura - 14, 41)
}

export function desenharRodape(doc: JsPDF) {
  const largura = doc.internal.pageSize.getWidth()
  const altura = doc.internal.pageSize.getHeight()
  const totalPaginas = doc.getNumberOfPages()
  const geradoEm = new Date().toLocaleString('pt-BR')

  for (let pagina = 1; pagina <= totalPaginas; pagina += 1) {
    doc.setPage(pagina)
    doc.setDrawColor(...PDF_CORES.gold)
    doc.setLineWidth(0.3)
    doc.line(14, altura - 14, largura - 14, altura - 14)
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(7.5)
    doc.setTextColor(...PDF_CORES.muted)
    doc.text(`Club Girassol · gerado em ${geradoEm}`, 14, altura - 9)
    doc.text(
      `Página ${pagina} de ${totalPaginas}`,
      largura - 14,
      altura - 9,
      { align: 'right' },
    )
  }
}
