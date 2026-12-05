/**
 * API do Painel de Ofertas (POC) — Google Apps Script vinculado à planilha.
 *
 * GET  ?action=list                      → { ok, ofertas: [...] }
 * POST { token, id, status, agendado_para? } → { ok, oferta }   (status: sim | nao | pendente)
 *      status "sim" exige agendado_para "yyyy-MM-dd HH:mm" (horário de Fortaleza) ou "agora".
 *
 * O POST é enviado como text/plain pelo site para evitar preflight CORS.
 * Chave de acesso: Propriedades do projeto → TOKEN (se vazia, não exige chave).
 */
var ABA = 'ofertas';
var STATUS_VALIDOS = ['pendente', 'sim', 'nao'];

function doGet(e) {
  try {
    var action = (e && e.parameter && e.parameter.action) || 'list';
    if (action !== 'list') return json_({ ok: false, erro: 'acao_invalida' });
    return json_({ ok: true, ofertas: lerOfertas_() });
  } catch (err) {
    return json_({ ok: false, erro: String(err) });
  }
}

function doPost(e) {
  var lock = LockService.getScriptLock();
  try {
    lock.waitLock(10000);
    var body = JSON.parse((e && e.postData && e.postData.contents) || '{}');

    var token = PropertiesService.getScriptProperties().getProperty('TOKEN');
    if (token && body.token !== token) return json_({ ok: false, erro: 'chave_invalida' });

    if (STATUS_VALIDOS.indexOf(body.status) < 0) return json_({ ok: false, erro: 'status_invalido' });

    var agora = Utilities.formatDate(new Date(), 'America/Fortaleza', 'yyyy-MM-dd HH:mm');
    var agendado = '';
    if (body.status === 'sim') {
      agendado = body.agendado_para === 'agora' ? agora : String(body.agendado_para || '');
      if (!/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/.test(agendado)) return json_({ ok: false, erro: 'agendamento_invalido' });
      if (agendado < agora) return json_({ ok: false, erro: 'agendamento_no_passado' });
    }

    var sh = SpreadsheetApp.getActive().getSheetByName(ABA);
    var dados = sh.getDataRange().getDisplayValues();
    var cab = dados[0];
    var col = function (nome) { return cab.indexOf(nome); };

    for (var i = 1; i < dados.length; i++) {
      if (dados[i][col('id')] === String(body.id)) {
        if (dados[i][col('publicado_em')]) return json_({ ok: false, erro: 'oferta_ja_publicada' });
        var mudancas = {
          status: body.status,
          decidido_em: body.status === 'pendente' ? '' : agora,
          agendado_para: agendado
        };
        for (var nome in mudancas) {
          sh.getRange(i + 1, col(nome) + 1).setValue(mudancas[nome]);
          dados[i][col(nome)] = mudancas[nome];
        }
        return json_({ ok: true, oferta: linhaParaObjeto_(cab, dados[i]) });
      }
    }
    return json_({ ok: false, erro: 'oferta_nao_encontrada' });
  } catch (err) {
    return json_({ ok: false, erro: String(err) });
  } finally {
    lock.releaseLock();
  }
}

function lerOfertas_() {
  var dados = SpreadsheetApp.getActive().getSheetByName(ABA).getDataRange().getDisplayValues();
  var cab = dados[0];
  var out = [];
  for (var i = 1; i < dados.length; i++) {
    if (dados[i][0]) out.push(linhaParaObjeto_(cab, dados[i]));
  }
  return out;
}

function linhaParaObjeto_(cab, linha) {
  var o = {};
  for (var j = 0; j < cab.length; j++) o[cab[j]] = linha[j];
  return o;
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
