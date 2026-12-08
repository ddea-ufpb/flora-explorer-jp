# ADR-0009 · Importar o recorte de espécies do Flora e Funga do Brasil para o banco e não consultar a fonte em tempo de execução

- **Status:** aceita (2026-10-27)
- **Origem:** FI-01 §9.1 (catálogo fixo mantido pelo sistema), §10.3 (recorte reduzido das espécies mais comuns de JP) e §10.4 (Reflora/JBRJ; "se cair, o projeto ainda existe")

## Contexto

- O catálogo é a referência oficial do jogo; jogadores não podem alterá-lo (FI-01 §9.1).
- A fonte externa pode ficar indisponível, mudar formato ou limitar acesso.
- O MVP usa um recorte pequeno (as espécies mais comuns de praças e parques de JP) para caber nas 60 h.

## Opções consideradas

1. Consultar a fonte a cada exibição de espécie.
2. **Job de importação idempotente que grava `especie_catalogo`; a aplicação só lê do banco** (escolhida).
3. Catálogo digitado à mão.

## Decisão

Um script (no repositório do worker, Python) lê uma lista curada de nomes científicos (`catalogo/recorte-jp.csv`, versionada), busca os dados na fonte, normaliza e faz *upsert* por `nome_cientifico` (REQ-85). `origem` (nativa/exótica/invasora) e `cuidado` são revisados manualmente no CSV. O papel de banco da API não tem permissão de escrita na tabela (REQ-86).

## Consequências

- **+** O sistema funciona com a fonte fora do ar; o catálogo é reprodutível a partir do CSV.
- **+** Restrição de escrita testável no banco, não só na aplicação.
- **−** Atualizações da fonte só entram quando o job roda de novo.
- **−** O tamanho do recorte ainda não está fixado; ele limita o que o modelo real conseguirá identificar (lacuna conectada à Semana 4).
- **−** A licença de uso das imagens de referência precisa ser verificada espécie a espécie; sem licença clara, `imagem_referencia_chave` fica nula e a tela usa ilustração genérica.
