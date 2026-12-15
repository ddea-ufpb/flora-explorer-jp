---
phase: 03-catalogo-mapa-pwa
plan: 03
completed: 2026-12-15
type: Summary
about: "Flora Explorer JP"
---

# 03-03 SUMMARY: PWA parte 1

**A pessoa fotografa, confirma o local, e a foto chega à identificação mesmo que a rede falte no meio.** PR #22. O app ainda não foi aberto num celular de verdade.

## Critérios de aceitação

| AC | Resultado |
|---|---|
| AC-1 Um endereço só | Pass (`fluxo.py`: foto pelo nginx, caminhos proibidos recusados) |
| AC-2 Aviso antes da câmera | Pass |
| AC-3 Da câmera à fila em 3 toques | Pass |
| AC-4 Fila offline | Pass no Chromium; o despertar do Chrome Android com o app fechado não foi testado |
| AC-5 Resultado | Pass |
| AC-6 Acessibilidade e contraste | Pass (axe-core em todos os estados percorridos) |
| AC-7 CI e prova de vermelho | Pass (vermelho em 54ee833, desfeito em 6bbca35) |
| AC-8 Celular pelo túnel | **Não feito.** O usuário aprovou o visual pelas imagens e mandou seguir em 15/12 |

## AC-8: o que aconteceu
- Em 15/12 o túnel conectou, mas a Cloudflare não publicou no DNS nenhum dos endereços verificados (erro 1016), com as versões 2026.11.1 e 2026.12.0 do `cloudflared`.
- Continuam sem prova em aparelho: câmera e GPS reais, modo avião, Background Sync disparado pelo Android e acesso por HTTPS.
- Alternativa sem internet: celular por USB, `adb reverse tcp:8080 tcp:8080` e `http://127.0.0.1:8080` no Chrome. Para testar sem rede, tirar também o cabo.

## Desvios do plano
- **Token no IndexedDB**, não no `localStorage` (resposta 4.4): o service worker precisa dele.
- **Confirmação sem mapa** nem ajuste do pino.
- **Playwright e axe-core** destas telas vieram do 03-04.
- **Ordem da fila:** quem já falhou vai depois das outras, para uma foto problemática não prender a fila.

## Revisões
- /security-review: nenhum achado alto ou médio. A sugestão de testar `..` no caminho da foto entrou no `fluxo.py`.
- /code-review: 10 achados, todos corrigidos em 6491c4a. Os principais:
  - a leitura antiga de GPS podia gravar a foto em outro lugar;
  - a espera depois de uma falha só valia para uma foto, e a volta da rede a ignorava;
  - sessão vencida apagava o resultado guardado;
  - fechar a janela do terminal deixava o túnel aberto;
  - o teste do Background Sync passava sem o recurso. Agora falha sem ele, mas o evento é disparado pelo DevTools.

## Verificação
- Vitest 55, Playwright 9 (18/18 com repetição dupla), `fluxo.py` ok.

## Pendências
- Teste em Android antes da defesa (AC-8). Safari no iPhone também não foi testado.
- A sessão vale 30 dias, sem renovação: depois disso o aparelho não lê nem apaga os registros antigos.
- npm audit: 4 avisos moderados, só em dependências de build.

## Próximo
- 03-04: Meu catálogo, detalhe da espécie e mapa.
