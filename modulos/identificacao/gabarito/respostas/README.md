# Respostas gravadas do Pl@ntNet

Aqui ficam as respostas reais do Pl@ntNet às 40 fotos do gabarito, uma por arquivo
(`foto-NN.json`, com `{id, status, resposta}`), sem as imagens de referência (QUESTIONARIO 4.4).

**Ainda vazio.** Gravar exige a chave da conta do Pl@ntNet, que só o responsável pela identificação
tem (4.1). Enquanto isso, os testes e o `plantnet-falso` usam respostas sintéticas com a mesma
estrutura (`src/flora_identificacao/respostas_plantnet.py`), e o limiar fica em 0,50.

Com a chave no `.env` (nunca no repositório):

```bash
uv run --package flora-identificacao python modulos/identificacao/gabarito/gravar_respostas.py
uv run python modulos/identificacao/gabarito/calibrar.py
```

O primeiro gasta 40 identificações da cota do dia e não refaz o que já foi gravado. O segundo
imprime precisão e cobertura de 0,30 a 0,90 e o menor limiar com precisão ≥ 90%, que vai para
`LIMIAR`.
