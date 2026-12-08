# ADR-0004 · Expor a localização a terceiros apenas como célula geográfica

- **Status:** aceita
- **Data:** 2026-10-27

## Contexto

O dado mais sensível do sistema é a **coordenada exata com data e hora de um adolescente**: uma sequência de registros revela onde ele mora, estuda e por onde anda. Ao mesmo tempo, o pesquisador precisa de distribuição espacial de espécies (sobretudo invasoras) e o jogador quer ver "o que já foi achado perto daqui". Amputar a localização mataria a feature 5; expô-la colocaria menores em risco (LGPD art. 14, melhor interesse).

## Opções consideradas

1. **Expor coordenada exata** para professor e pesquisador.
2. **Não guardar coordenada exata** (só célula desde a captura) — perde precisão para validar área atendida e para o próprio jogador.
3. **Guardar exata, expor só a célula** — coordenada exata visível apenas ao autor; qualquer outra leitura recebe `celula_id` e contagens agregadas.

## Decisão

Opção 3. Ao gravar, a API calcula `celula_id` a partir de uma grade fixa de 0,005° (≈ 550 m em JP) com `ST_SnapToGrid`. Endpoints de professor, pesquisador e mapa do jogador (`/explorar/celulas`, `/relatorios/ocorrencias`) devolvem **apenas** `celula_id`, o centro da célula e contagens; nunca `latitude`, `longitude`, `capturado_em` exato nem `usuario_id` (REQ-28, REQ-30, REQ-36). Relatórios agregam tempo por mês. Fotos ficam privadas, acessíveis ao autor por URL assinada de 15 min (REQ-29).

## Consequências

- **+** Preserva a função (mapa de invasoras por região) em vez de amputá-la.
- **+** O professor acompanha a turma sem ver onde cada aluno esteve.
- **−** Resolução espacial limitada a ≈ 550 m para o gestor; o tamanho da célula é questão em aberto (README §7).
- **−** Testes de contrato precisam verificar ausência de campos sensíveis em todas as respostas de terceiros (QA-02).
