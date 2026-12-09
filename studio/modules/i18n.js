/* Localization for in-game system text (praise, loss messages, combo, etc.). Key = the English text itself (shown if no translation exists).
   Language: cfg.language (en | tr | es | de). {n} placeholder for numbers. Titles/hooks/win/CTA are separate: they come from config.texts. */
var I18n = (function(){
  var cfg = JSON.parse(document.getElementById('ad-config').textContent), lang = cfg.language || 'en';
  var T = {
    tr: {
      'Nice!': 'Güzel!', 'Great!': 'Harika!', 'Awesome!': 'Muhteşem!', 'Amazing!': 'İnanılmaz!', 'Unstoppable!': 'Durdurulamaz!',
      'Almost there!': 'Neredeyse bitti!', 'Try again': 'Tekrar dene', 'So close! {n} more to go': 'Çok yakın! {n} kaldı',
      'No merges left!': 'Birleştirecek eşya kalmadı!', 'Out of moves!': 'Hamlen bitti!', "Time's up!": 'Süre doldu!', 'Out of lives!': 'Canların bitti!', 'Boom! Out of lives!': 'Bum! Canların bitti!',
      'No moves left!': 'Hamle kalmadı!', 'Sorted!': 'Ayrıldı!', 'Combo x{n}!': 'Kombo x{n}!', 'Clear!': 'Temiz!', 'Lv {n}': 'Sv {n}',
      'Oops! Try another pin': 'Hay aksi! Başka pimi dene', 'The hero got burned!': 'Kahraman yandı!', 'Put out!': 'Söndü!', 'Shield!': 'Kalkan!',
      'No way out!': 'Çıkış yok!', 'No room left!': 'Yer kalmadı!', 'Out of pieces!': 'Parça bitti!', 'moves': 'hamle', 'ice': 'buz', 'Wiped out!': 'Yok oldun!', 'Too weak!': 'Çok zayıf!', 'Hero got hit!': 'Kahraman vuruldu!', 'Halfway!': 'Yarı yoldasın!',
      'ROYAL!': 'KRALİYET!', 'MEGA!': 'MEGA!', '1 bottle left — So close!': '1 şişe kaldı — Çok yakın!', '1 merge away — So close!': '1 birleştirme kaldı — Çok yakın!', '1 line left — So close!': '1 satır kaldı — Çok yakın!'
    },
    es: {
      'Nice!': '¡Bien!', 'Great!': '¡Genial!', 'Awesome!': '¡Increíble!', 'Amazing!': '¡Asombroso!', 'Unstoppable!': '¡Imparable!',
      'Almost there!': '¡Casi lo logras!', 'Try again': 'Inténtalo de nuevo', 'So close! {n} more to go': '¡Muy cerca! Faltan {n}',
      'No merges left!': '¡No quedan fusiones!', 'Out of moves!': '¡Sin movimientos!', "Time's up!": '¡Se acabó el tiempo!', 'Out of lives!': '¡Sin vidas!', 'Boom! Out of lives!': '¡Boom! ¡Sin vidas!',
      'No moves left!': '¡No quedan movimientos!', 'Sorted!': '¡Ordenado!', 'Combo x{n}!': '¡Combo x{n}!', 'Clear!': '¡Limpio!', 'Lv {n}': 'Nv {n}',
      'Oops! Try another pin': '¡Ups! Prueba otro pasador', 'The hero got burned!': '¡El héroe se quemó!', 'Put out!': '¡Apagado!', 'Shield!': '¡Escudo!',
      'No way out!': '¡Sin salida!', 'No room left!': '¡No queda espacio!', 'Out of pieces!': '¡Sin piezas!', 'moves': 'movimientos', 'ice': 'hielo', 'Wiped out!': '¡Aniquilados!', 'Too weak!': '¡Demasiado débil!', 'Hero got hit!': '¡El héroe fue golpeado!', 'Halfway!': '¡A mitad de camino!',
      'ROYAL!': '¡REAL!', 'MEGA!': '¡MEGA!', '1 bottle left — So close!': '¡Falta 1 botella — Muy cerca!', '1 merge away — So close!': '¡A 1 fusión — Muy cerca!', '1 line left — So close!': '¡Falta 1 línea — Muy cerca!'
    },
    de: {
      'Nice!': 'Nett!', 'Great!': 'Super!', 'Awesome!': 'Mega!', 'Amazing!': 'Wahnsinn!', 'Unstoppable!': 'Unaufhaltsam!',
      'Almost there!': 'Fast geschafft!', 'Try again': 'Nochmal versuchen', 'So close! {n} more to go': 'So nah! Noch {n}',
      'No merges left!': 'Keine Fusion mehr möglich!', 'Out of moves!': 'Keine Züge mehr!', "Time's up!": 'Zeit abgelaufen!', 'Out of lives!': 'Keine Leben mehr!', 'Boom! Out of lives!': 'Bumm! Keine Leben mehr!',
      'No moves left!': 'Keine Züge mehr!', 'Sorted!': 'Sortiert!', 'Combo x{n}!': 'Kombo x{n}!', 'Clear!': 'Geschafft!', 'Lv {n}': 'St. {n}',
      'Oops! Try another pin': 'Hoppla! Versuch einen anderen Stift', 'The hero got burned!': 'Der Held ist verbrannt!', 'Put out!': 'Gelöscht!', 'Shield!': 'Schild!',
      'No way out!': 'Kein Ausweg!', 'No room left!': 'Kein Platz mehr!', 'Out of pieces!': 'Keine Teile mehr!', 'moves': 'Züge', 'ice': 'Eis', 'Wiped out!': 'Ausgelöscht!', 'Too weak!': 'Zu schwach!', 'Hero got hit!': 'Der Held wurde getroffen!', 'Halfway!': 'Halbzeit!',
      'ROYAL!': 'KÖNIGLICH!', 'MEGA!': 'MEGA!', '1 bottle left — So close!': 'Noch 1 Flasche — So nah!', '1 merge away — So close!': 'Noch 1 Fusion — So nah!', '1 line left — So close!': 'Noch 1 Reihe — So nah!'
    }
  };
  function t(key, n){
    var s = (T[lang] && T[lang][key]) || key;
    return n == null ? s : s.replace('{n}', n);
  }
  return { t: t, lang: lang, table: T };
})();
