# ADR-0006 · Guardar fotos em armazenamento de objetos privado, sem EXIF, visíveis só ao autor

- **Status:** aceita (2026-10-27)
- **Origem:** FI-01 §3.2 (frequentadores dos parques como parte afetada) e §9 (`Registro.foto_url`)

## Contexto

- Fotos de praças e parques capturam, por acidente, rostos de frequentadores que nunca consentiram (parte afetada do FI-01).
- O EXIF de uma foto de celular contém coordenadas exatas, modelo do aparelho e horário — vazamento silencioso de localização do menor.
- Guardar imagem em coluna do PostgreSQL incha backups; uma URL pública permanente é irrevogável.

## Opções consideradas

1. Bytes no PostgreSQL (`bytea`).
2. Bucket com URLs públicas.
3. **Bucket privado compatível com S3 (MinIO no Docker; provedor gerenciado em produção), chave no banco, URL pré-assinada curta, EXIF removido no aparelho** (escolhida).
4. Opção 3 + desfoque automático de rostos.

## Decisão

- O app remove EXIF antes de gravar na fila local (REQ-11); a API reconfere e rejeita JPEG com EXIF (`foto-invalida`).
- Objeto em bucket privado, chave aleatória (`registros/{uuid}.jpg`); o banco guarda `foto_chave`.
- Só o autor obtém URL pré-assinada, válida por ≤ 5 min (REQ-23). Professor e pesquisador **não** veem fotos (REQ-61, REQ-70).
- O worker lê o objeto com credencial própria, somente-leitura.

## Consequências

- **+** Como nenhuma foto é mostrada a terceiros, o rosto de um frequentador nunca é exibido a quem não estava lá — mitigação sem precisar de modelo de detecção de rosto no MVP (opção 4 adiada).
- **+** Revogação de consentimento apaga objetos de forma direta (REQ-08).
- **−** O pesquisador perde a evidência visual para validar identificações; aceito no MVP. Se a validação por especialista virar requisito, exigirá desfoque de rostos (opção 4) e novo ADR.
- **−** Um contêiner a mais (MinIO) no ambiente local. **Não estava no FI-01** — decisão a confirmar pela dupla.
