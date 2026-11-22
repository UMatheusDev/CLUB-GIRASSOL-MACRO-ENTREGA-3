import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'

import AdminLayout from '../layouts/AdminLayout'
import AuthLayout from '../layouts/AuthLayout'
import ProtectedRoute from './ProtectedRoute'

const LoginPage = lazy(() => import('../pages/LoginPage'))
const DashboardPage = lazy(() => import('../pages/DashboardPage'))
const ConsignantesPage = lazy(() => import('../pages/ConsignantesPage'))
const PecasPage = lazy(() => import('../pages/PecasPage'))
const VendasPage = lazy(() => import('../pages/VendasPage'))
const RelatoriosPage = lazy(() => import('../pages/RelatoriosPage'))
const BackupsPage = lazy(() => import('../pages/BackupsPage'))
const ConsignanteConsignacaoPage = lazy(
  () => import('../pages/ConsignanteConsignacaoPage'),
)
const ConsignantePecasPage = lazy(
  () => import('../pages/ConsignantePecasPage'),
)
const NotFoundPage = lazy(() => import('../pages/NotFoundPage'))

function CarregandoRota() {
  return (
    <div className="flex min-h-[50vh] items-center justify-center text-sm text-ink-600">
      Carregando...
    </div>
  )
}

export default function AppRoutes() {
  return (
    <Suspense fallback={<CarregandoRota />}>
      <Routes>
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<LoginPage />} />
        </Route>

        <Route element={<ProtectedRoute />}>
          <Route element={<AdminLayout />}>
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/consignantes" element={<ConsignantesPage />} />
            <Route
              path="/consignantes/:consignanteId/consignacao"
              element={<ConsignanteConsignacaoPage />}
            />
            <Route
              path="/consignantes/:consignanteId/pecas"
              element={<ConsignantePecasPage />}
            />
            <Route path="/pecas" element={<PecasPage />} />
            <Route path="/vendas" element={<VendasPage />} />
            <Route path="/relatorios" element={<RelatoriosPage />} />
            <Route path="/backups" element={<BackupsPage />} />
          </Route>
        </Route>

        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </Suspense>
  )
}
