// Davet kodu alanı yalnızca "Görevli" seçiliyken gösterilir.
// JavaScript kapalıysa alan her zaman görünür kalır; denetim sunucuda yapılır.
(function () {
  const alan = document.getElementById("davetKoduAlani");
  const secenekler = document.querySelectorAll('input[name="rol"]');
  if (!alan || secenekler.length === 0) return;

  function guncelle() {
    const secili = document.querySelector('input[name="rol"]:checked');
    alan.hidden = !secili || secili.value !== "gorevli";
  }

  secenekler.forEach((s) => s.addEventListener("change", guncelle));
  guncelle();
})();
