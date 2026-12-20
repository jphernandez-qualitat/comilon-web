// Comilón · recibe las inscripciones de comilon.cl y las guarda en la planilla.
// Pegar en: planilla "Comilón · Lista de espera restaurantes" > Extensiones > Apps Script.
function doPost(e) {
  var p = e.parameter;
  var hoja = SpreadsheetApp.getActiveSpreadsheet().getSheets()[0];
  var limpiar = function (v) {
    v = String(v || '').slice(0, 300);
    return /^[=+\-@]/.test(v) ? "'" + v : v; // evita fórmulas inyectadas
  };
  hoja.appendRow([
    new Date(),
    limpiar(p.local), limpiar(p.comuna), limpiar(p.instagram), limpiar(p.tipo),
    limpiar(p.ofertas), limpiar(p.nombre), limpiar(p.cargo), limpiar(p.whatsapp),
    limpiar(p.correo), limpiar(p.acepta)
  ]);
  return ContentService.createTextOutput('ok');
}
