// Rapor HTML dosyasının (model-sinavi-vX.Y.Z.html) betiğini sahte bir DOM'da çalıştırır: bütün sekme × modül kümesi × dil birleşimleri, her modül/dilin
// madde matrisi, verimlilik eksenleri, her modelin ve hücrenin ayrıntı çekmecesi. Hata olursa çıkış kodu 1.
// Çıktı (JSON): başlıktaki sürüm, her çizimin uzunluğu, kritik/ortak/tam sıralama (spec, genel oran), özet ve ısı haritası HTML'i.
// Kullanım: node testler/rapor_html_duman.js sonuclar/model-sinavi-v1.0.0.html
"use strict";
const fs = require("fs"), vm = require("vm");
const html = fs.readFileSync(process.argv[2], "utf8");
const js = html.match(/<script>([\s\S]*)<\/script>/)[1];
const els = {};
const sinif = {add() {}, remove() {}, contains() { return false; }};
function el(id) {
  return els[id] || (els[id] = {id, innerHTML: "", textContent: "", hidden: false, dataset: {}, clientWidth: 900, scrollTop: 0,
    setAttribute() {}, scrollIntoView() {}, focus() {}, closest() { return null; }, classList: sinif});
}
const olay = {};  // document olay dinleyicileri: Escape ve tıklama davranışı denenir
const document = {documentElement: {dataset: {}}, body: {classList: sinif}, querySelector: s => el(s), querySelectorAll: () => [],
  addEventListener(tur, f) { olay[tur] = f; }};
const ctx = {document, window: {addEventListener() {}, matchMedia: () => ({matches: false}), scrollTo() {}},
  history: {replaceState() {}}, location: {hash: ""}, localStorage: {getItem: () => null, setItem() {}},
  matchMedia: () => ({matches: false}), setTimeout, clearTimeout, console, __olay: olay};
vm.createContext(ctx);
vm.runInContext(js + `
;globalThis.__sonuc = (function () {
  const uzunluk = {}, htmlx = {};
  for (const [sek] of SEKMELER) for (const [k] of KUMELER) for (const d of ["ort", "en", "tr"]) {
    durum.sekme = sek; durum.kume = k; durum.dil = d; ciz();
    uzunluk[sek + "/" + k + "/" + d] = $("#icerik").innerHTML.length;
    if (d === "ort" && ["ozet", "isi", "sorun", "yontem"].includes(sek)) htmlx[sek + "/" + k] = $("#icerik").innerHTML;
  }
  for (const m of V.moduller) for (const d of DILLER) { durum.sekme = "madde"; durum.maddeModul = m.id; durum.maddeDil = d; ciz(); }
  for (const x of ["ur", "t", "go"]) { durum.sekme = "verim"; durum.verimX = x; ciz(); }
  durum.secili = []; durum.sekme = "kiyas"; ciz();
  for (const m of V.modeller) { modelDetay(m.spec); for (const md of V.moduller) hucreDetay(m.spec, md.id); }
  const cekmece = {};  // açılınca görünür; Escape ve arka plana tıklama kapatır; sekme düğmesi sekme değiştirir
  hucreDetay(V.modeller[0].spec, V.moduller[0].id); cekmece.acildi = $("#cekmece").hidden === false;
  __olay.keydown({key: "Escape"}); cekmece.escape_kapatti = $("#cekmece").hidden === true;
  modelDetay(V.modeller[0].spec); __olay.click({target: $("#cekmece")}); cekmece.disari_kapatti = $("#cekmece").hidden === true;
  __olay.click({target: {closest: () => ({dataset: {sekme: "m7"}, classList: {contains: () => false}, id: ""})}}); cekmece.sekme = durum.sekme;
  const sira = {};
  for (const [k] of KUMELER) sira[k] = sirali(kume(k), "ort").map(x => [x.m.spec, x.g.o, x.g.eksik]);
  const ust = {surum: $("#surum").textContent, baslik: document.title || "", altbilgi: $("#altbilgi").innerHTML};
  return JSON.stringify({ust, cekmece, uzunluk, sira, html: htmlx, kume: Object.fromEntries(KUMELER.map(([k]) => [k, kume(k)]))});
})();`, ctx);
process.stdout.write(ctx.__sonuc);
