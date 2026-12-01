# Regras de desempate (spec boa) — aplicar na ordem; a primeira que se aplica decide

1. **Mesma espécie com variedade/subespécie.** Se um nome é *Gênero epíteto* e o outro é *Gênero epíteto* var./subsp./f. *x* → `sim`, confiança alta. O mapa conta por espécie.
2. **REFLORA liga os dois.** Se o catálogo dá o mesmo nome aceito para os dois (um aceito e outro sinônimo, ou dois sinônimos do mesmo aceito) → `sim`, confiança alta.
3. **REFLORA separa os dois.** Se os dois estão no catálogo com nomes aceitos diferentes → `nao`, confiança alta, mesmo que o GBIF os junte.
4. **Um nome no catálogo e o outro na lista de sinônimos dele.** Se o nome ausente aparece entre os `sinonimos` do nome presente → `sim`, confiança alta.
5. **Só o GBIF liga.** Se pelo menos um nome está fora do catálogo e o GBIF dá a mesma `especie_aceita_gbif` para os dois → `sim`, confiança media.
6. **Transferência de gênero.** Gêneros diferentes, mesmo epíteto (admitindo troca de terminação -us/-a/-um), mesma família, e o GBIF liga os dois → `sim`, confiança media. Sem o GBIF ligar, não basta o epíteto parecido.
7. **Só o GBIF separa.** Se o GBIF dá espécies aceitas diferentes e o catálogo não liga os nomes → `nao`, confiança media.
8. **Nenhuma fonte decide.** Se nenhuma regra acima se aplica → `indeterminado`, confiança baixa.

Epíteto parecido com gênero diferente e família diferente nunca é evidência de mesma espécie.
