import axios from 'axios'
import { useEffect, useMemo, useState } from 'react'

import Alert from '../components/Alert'
import Button from '../components/Button'
import Card from '../components/Card'
import PageHeader from '../components/PageHeader'
import CarrinhoVenda from '../components/vendas/CarrinhoVenda'
import DeleteVendaModal from '../components/vendas/DeleteVendaModal'
import HistoricoVendas from '../components/vendas/HistoricoVendas'
import PagamentosVenda from '../components/vendas/PagamentosVenda'
import SeletorPecas from '../components/vendas/SeletorPecas'
import { listarConsignantes, type Consignante } from '../services/consignantes'
import { listarPecas, type Peca } from '../services/pecas'
import {
  listarVendas,
  realizarVenda,
  type DescontoTipo,
  type NovoItemVendaPayload,
  type Venda,
} from '../services/vendas'
import { getApiErrorMessage } from '../services/apiError'
import { generateId } from '../utils/id'
import { formatarMoeda, reaisParaCentavos } from '../utils/money'
import {
  calcularTotais,
  descontoInicialDaPeca,
  type ItemCarrinho,
  type PagamentoForm,
} from '../utils/vendas'

type Aba = 'pdv' | 'historico'

function novoPagamento(): PagamentoForm {
  return { uid: generateId(), forma: 'Pix', valor: '' }
}

function dataLocalHoje(): string {
  const agora = new Date()
  return new Date(agora.getTime() - agora.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 10)
}

export default function VendasPage() {
  const [aba, setAba] = useState<Aba>('pdv')

  const [busca, setBusca] = useState('')
  const [resultados, setResultados] = useState<Peca[]>([])
  const [buscando, setBuscando] = useState(false)
  const [erroBusca, setErroBusca] = useState<string | null>(null)
  const [versaoPecas, setVersaoPecas] = useState(0)

  const [consignantes, setConsignantes] = useState<Consignante[]>([])
  const [carrinho, setCarrinho] = useState<ItemCarrinho[]>([])
  const [pagamentos, setPagamentos] = useState<PagamentoForm[]>([
    novoPagamento(),
  ])
  const [dataVenda, setDataVenda] = useState(dataLocalHoje)

  const [enviando, setEnviando] = useState(false)
  const [erroVenda, setErroVenda] = useState<string | null>(null)
  const [sucesso, setSucesso] = useState<string | null>(null)

  const [vendas, setVendas] = useState<Venda[]>([])
  const [carregandoVendas, setCarregandoVendas] = useState(true)
  const [erroVendas, setErroVendas] = useState<string | null>(null)
  const [versaoVendas, setVersaoVendas] = useState(0)
  const [vendaParaExcluir, setVendaParaExcluir] = useState<Venda | null>(null)

  const nomesConsignantes = useMemo(() => {
    const mapa = new Map<number, string>()
    consignantes.forEach((consignante) => {
      mapa.set(consignante.id, consignante.nome)
    })
    return mapa
  }, [consignantes])

  const idsNoCarrinho = useMemo(
    () => new Set(carrinho.map((item) => item.peca.id)),
    [carrinho],
  )

  const totais = useMemo(() => calcularTotais(carrinho), [carrinho])

  const somaPagamentos = useMemo(
    () =>
      pagamentos.reduce(
        (total, pagamento) => total + reaisParaCentavos(pagamento.valor),
        0,
      ),
    [pagamentos],
  )

  const podeFinalizar =
    carrinho.length > 0 &&
    totais.total > 0 &&
    somaPagamentos === totais.total &&
    pagamentos.every((pagamento) => reaisParaCentavos(pagamento.valor) > 0) &&
    !enviando

  useEffect(() => {
    let ativo = true
    listarConsignantes()
      .then((dados) => {
        if (ativo) setConsignantes(dados)
      })
      .catch(() => {
        if (ativo) setConsignantes([])
      })
    return () => {
      ativo = false
    }
  }, [])

  useEffect(() => {
    if (!sucesso) return
    const timer = setTimeout(() => setSucesso(null), 8000)
    return () => clearTimeout(timer)
  }, [sucesso])

  useEffect(() => {
    const termo = busca.trim()
    if (!termo) return

    const controller = new AbortController()
    const timer = setTimeout(() => {
      setBuscando(true)
      setErroBusca(null)

      listarPecas({ search: termo, status: 'Disponivel' }, controller.signal)
        .then((dados) => {
          if (!controller.signal.aborted) setResultados(dados)
        })
        .catch((error: unknown) => {
          if (controller.signal.aborted || axios.isCancel(error)) return
          setErroBusca(
            getApiErrorMessage(error, 'Não foi possível buscar as peças.'),
          )
        })
        .finally(() => {
          if (!controller.signal.aborted) setBuscando(false)
        })
    }, 300)

    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [busca, versaoPecas])

  useEffect(() => {
    const controller = new AbortController()

    listarVendas(controller.signal)
      .then((dados) => {
        if (controller.signal.aborted) return
        setVendas(dados)
        setErroVendas(null)
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted || axios.isCancel(error)) return
        setErroVendas(
          getApiErrorMessage(
            error,
            'Não foi possível carregar o histórico de vendas.',
          ),
        )
      })
      .finally(() => {
        if (!controller.signal.aborted) setCarregandoVendas(false)
      })

    return () => controller.abort()
  }, [versaoVendas])

  function adicionarPeca(peca: Peca) {
    const inicial = descontoInicialDaPeca(peca)
    setCarrinho((atual) =>
      atual.some((item) => item.peca.id === peca.id)
        ? atual
        : [
            ...atual,
            {
              peca,
              descontoTipo: inicial.tipo,
              descontoValor: inicial.valor,
            },
          ],
    )
    setBusca('')
    setResultados([])
  }

  function removerPeca(pecaId: number) {
    setCarrinho((atual) =>
      atual.filter((item) => item.peca.id !== pecaId),
    )
  }

  function alterarDesconto(
    pecaId: number,
    tipo: DescontoTipo | null,
    valor: string,
  ) {
    setCarrinho((atual) =>
      atual.map((item) =>
        item.peca.id === pecaId
          ? { ...item, descontoTipo: tipo, descontoValor: valor }
          : item,
      ),
    )
  }

  function adicionarPagamento() {
    setPagamentos((atual) => [...atual, novoPagamento()])
  }

  function removerPagamento(uid: string) {
    setPagamentos((atual) =>
      atual.length === 1
        ? atual
        : atual.filter((pagamento) => pagamento.uid !== uid),
    )
  }

  function alterarPagamento(
    uid: string,
    alteracoes: Partial<Pick<PagamentoForm, 'forma' | 'valor'>>,
  ) {
    setPagamentos((atual) =>
      atual.map((pagamento) =>
        pagamento.uid === uid ? { ...pagamento, ...alteracoes } : pagamento,
      ),
    )
  }

  async function finalizarVenda() {
    if (!podeFinalizar) return

    setEnviando(true)
    setErroVenda(null)
    setSucesso(null)

    try {
      const itens: NovoItemVendaPayload[] = carrinho.map((item) => {
        if (!item.descontoTipo) {
          return item.peca.em_promocao
            ? { peca_id: item.peca.id, desconto_tipo: null }
            : { peca_id: item.peca.id }
        }

        const descontoValor =
          item.descontoTipo === 'valor'
            ? reaisParaCentavos(item.descontoValor)
            : Number(item.descontoValor.replace(',', '.'))

        return {
          peca_id: item.peca.id,
          desconto_tipo: item.descontoTipo,
          desconto_valor: descontoValor,
        }
      })

      const venda = await realizarVenda({
        itens,
        pagamentos: pagamentos.map((pagamento) => ({
          forma_pagamento: pagamento.forma,
          valor: reaisParaCentavos(pagamento.valor),
        })),
        data_venda: dataVenda || undefined,
      })

      setSucesso(
        `Venda ${venda.identificador_grupo.slice(0, 8)} finalizada: ${formatarMoeda(venda.valor_total)}.`,
      )
      setCarrinho([])
      setPagamentos([novoPagamento()])
      setDataVenda(dataLocalHoje())
      setBusca('')
      setResultados([])
      setVersaoVendas((atual) => atual + 1)
      setVersaoPecas((atual) => atual + 1)
    } catch (error) {
      setErroVenda(
        getApiErrorMessage(
          error,
          'Não foi possível finalizar a venda. Verifique as peças e tente novamente.',
        ),
      )
      setCarrinho([])
      setPagamentos([novoPagamento()])
      setVersaoPecas((atual) => atual + 1)
      setVersaoVendas((atual) => atual + 1)
    } finally {
      setEnviando(false)
    }
  }

  function tratarVendaExcluida(mensagem: string) {
    setVendaParaExcluir(null)
    setSucesso(mensagem)
    setVersaoVendas((atual) => atual + 1)
    setVersaoPecas((atual) => atual + 1)
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Frente de caixa"
        title="Vendas"
        description="Selecione peças disponíveis, divida o pagamento e finalize a venda com comissões calculadas em tempo real."
      />

      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => setAba('pdv')}
          className={[
            'rounded-full px-4 py-2 text-sm transition-colors',
            aba === 'pdv'
              ? 'bg-seed-800 text-cream-50'
              : 'border border-cream-300 bg-white text-seed-700 hover:border-petal-400',
          ].join(' ')}
        >
          Nova venda (PDV)
        </button>
        <button
          type="button"
          onClick={() => setAba('historico')}
          className={[
            'rounded-full px-4 py-2 text-sm transition-colors',
            aba === 'historico'
              ? 'bg-seed-800 text-cream-50'
              : 'border border-cream-300 bg-white text-seed-700 hover:border-petal-400',
          ].join(' ')}
        >
          Histórico
          {vendas.length > 0 ? (
            <span className="ml-2 rounded-full bg-petal-300/50 px-2 py-0.5 text-[0.65rem] text-seed-800">
              {vendas.length}
            </span>
          ) : null}
        </button>
      </div>

      {sucesso ? (
        <Alert tone="success" onClose={() => setSucesso(null)}>
          {sucesso}
        </Alert>
      ) : null}

      {erroVenda ? (
        <Alert tone="error" title="Venda não concluída" onClose={() => setErroVenda(null)}>
          {erroVenda} O carrinho foi limpo e as peças foram recarregadas.
        </Alert>
      ) : null}

      {aba === 'pdv' ? (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1.55fr_1fr]">          <div className="space-y-4">
            <Card>
              <h2 className="font-display text-lg text-seed-800">
                Buscar peça
              </h2>
              <p className="mb-3 text-xs text-ink-600">
                Somente peças disponíveis entram no carrinho.
              </p>
              <SeletorPecas
                busca={busca}
                onBuscaChange={setBusca}
                resultados={busca.trim() ? resultados : []}
                carregando={buscando}
                erro={erroBusca}
                idsNoCarrinho={idsNoCarrinho}
                nomesConsignantes={nomesConsignantes}
                onAdicionar={adicionarPeca}
              />
            </Card>

            <CarrinhoVenda
              itens={carrinho}
              nomesConsignantes={nomesConsignantes}
              totais={totais}
              onRemover={removerPeca}
              onAlterarDesconto={alterarDesconto}
            />
          </div>

          <div className="space-y-4 lg:sticky lg:top-24 lg:self-start">
            <PagamentosVenda
              pagamentos={pagamentos}
              total={totais.total}
              soma={somaPagamentos}
              dataVenda={dataVenda}
              dataMaxima={dataLocalHoje()}
              enviando={enviando}
              podeFinalizar={podeFinalizar}
              onDataVendaChange={setDataVenda}
              onAdicionar={adicionarPagamento}
              onRemover={removerPagamento}
              onAlterar={alterarPagamento}
              onFinalizar={finalizarVenda}
            />
            <Button
              variant="secondary"
              fullWidth
              onClick={() => setAba('historico')}
            >
              Ver histórico de vendas
            </Button>
          </div>
        </div>
      ) : (
        <HistoricoVendas
          vendas={vendas}
          carregando={carregandoVendas}
          erro={erroVendas}
          onExcluir={setVendaParaExcluir}
        />
      )}

      {vendaParaExcluir ? (
        <DeleteVendaModal
          venda={vendaParaExcluir}
          onClose={() => setVendaParaExcluir(null)}
          onDeleted={tratarVendaExcluida}
        />
      ) : null}
    </div>
  )
}
