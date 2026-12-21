# DataSpec — Etiqueta Amarela

Datas em `yyyy-MM-dd HH:mm`, horário de Fortaleza (America/Fortaleza). Preços como número decimal.

## categorias
| campo | tipo | nota |
|---|---|---|
| id | texto | slug, ex. `casa` |
| nome | texto | "Casa" |
| ordem | inteiro | ordem nas listas |

## config/programacao
Programação da semana (aba Semana). Qualquer curador aprovado edita (`firestore.rules`).
| campo | tipo | nota |
|---|---|---|
| ativa | bool | ligada = um grupo só, tema por dia; desligada = um grupo por categoria |
| grupoId | texto | id em `grupos/` que recebe as ofertas |
| dias | mapa | `seg`..`dom` → `{emoji, nome, descricao, categorias: [MLBxxxx], buscas: [texto], todas: bool}` |
| atualizadaEm, atualizadaPor | data, texto | e-mail de quem salvou |

`ofertas.tema` = `{dia, nome, emoji}` do dia em que o bot coletou (vazio com a programação desligada).

## grupos
| campo | tipo | nota |
|---|---|---|
| id | texto | |
| categoria_id | texto | 1 categoria ↔ 1 grupo principal; pode haver grupos sem categoria (ex. Geral) |
| nome | texto | nome no WhatsApp |
| convite | texto | link de convite gerado pelo bot (`https://chat.whatsapp.com/...`) |
| wa_id | texto | ID do grupo no WhatsApp. **Só no servidor, nunca versionado** |
| limite_dia | inteiro | ofertas por dia (padrão 5) |
| membros | inteiro | último total lido da Evolution |

## ofertas
Campos da POC (`produto, vendedor, loja_oficial, estrelas, vendas, preco_pix, preco_anterior,
desconto_pct, parcelamento, preco_cupom, frete, link, imagem, mensagem`) +
| campo | tipo | nota |
|---|---|---|
| id | texto | |
| criado_em | data | |
| origem | texto | `bot` · `grupo` (link mandado no grupo interno) · `painel` (colado no painel) |
| enviado_por | texto | curador, quando a origem é `grupo` ou `painel` |
| categoria_id | texto | |
| status | texto | `pendente` · `sim` · `nao` |
| decidido_em | data | |

## publicacoes
Uma por (oferta, grupo).
| campo | tipo | nota |
|---|---|---|
| id | texto | |
| oferta_id, grupo_id | texto | |
| agendado_para | data | "Enviar agora" grava o horário da decisão |
| publicado_em | data | preenchido pelo publicador; depois disso não muda mais |
| erro | texto | última falha de envio |

## eventos_membros
Vêm do webhook da Evolution (`group-participants.update`).
| campo | tipo | nota |
|---|---|---|
| grupo_id | texto | |
| tipo | texto | `entrou` · `saiu` |
| em | data | |

Não guardar telefone de membro (não precisamos para as métricas).

## Backlog: links curtos
- `links`: `codigo` (único, curto), `publicacao_id`, `destino` (link de afiliado), `criado_em`.
- `cliques`: `codigo`, `em`. Sem IP nem dado pessoal (no máximo um hash diário pra contar cliques únicos).
