import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useState } from 'react'
import { BrowserRouter, Navigate, Outlet, Route, Routes } from 'react-router'

import { RascunhoProvider } from './captura/rascunho'
import { AnuncioProvider } from './componentes/Anuncio'
import { useEnvioAutomatico } from './fila/useFila'
import { Aviso } from './telas/Aviso'
import { Camera } from './telas/Camera'
import { Catalogo } from './telas/Catalogo'
import { Confirmacao } from './telas/Confirmacao'
import { Envios } from './telas/Envios'
import { Especie } from './telas/Especie'
import { Mapa } from './telas/Mapa'
import { Resultado } from './telas/Resultado'

export function Rotas() {
  useEnvioAutomatico()
  return (
    <Routes>
      <Route index element={<Envios />} />
      <Route path="aviso" element={<Aviso />} />
      <Route
        element={
          <RascunhoProvider>
            <Outlet />
          </RascunhoProvider>
        }
      >
        <Route path="camera" element={<Camera />} />
        <Route path="confirmar" element={<Confirmacao />} />
      </Route>
      <Route path="registros/:id" element={<Resultado />} />
      <Route path="catalogo" element={<Catalogo />} />
      <Route path="especies/:id" element={<Especie />} />
      <Route path="mapa" element={<Mapa />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export function App() {
  const [consultas] = useState(() => new QueryClient())
  return (
    <QueryClientProvider client={consultas}>
      <AnuncioProvider>
        <BrowserRouter>
          <Rotas />
        </BrowserRouter>
      </AnuncioProvider>
    </QueryClientProvider>
  )
}
