'use strict';
/* Crayon (Android/PWA) – texty rozhrania: [slovensky, English] */

const STR = {
  'm.file': ['Súbor', 'File'], 'm.edit': ['Úpravy', 'Edit'], 'm.image': ['Obrázok', 'Image'],
  'm.view': ['Zobraziť', 'View'], 'm.help': ['Pomocník', 'Help'],
  'f.new': ['Nový', 'New'], 'f.open': ['Otvoriť…', 'Open…'], 'f.save': ['Uložiť', 'Save'],
  'f.saveas': ['Uložiť ako…', 'Save As…'], 'f.autosave': ['Automatické ukladanie (každú minútu)', 'Auto-Save (every minute)'],
  'e.undo': ['Späť', 'Undo'], 'e.redo': ['Znova', 'Redo'], 'e.cut': ['Vystrihnúť', 'Cut'], 'e.copy': ['Kopírovať', 'Copy'],
  'e.paste': ['Vložiť', 'Paste'], 'e.pasteLayer': ['Vložiť ako novú vrstvu', 'Paste as New Layer'],
  'e.all': ['Vybrať všetko', 'Select All'], 'e.confirm': ['Potvrdiť', 'Confirm'], 'e.cancel': ['Zrušiť úpravu', 'Cancel Edit'],
  'e.delete': ['Vymazať výber', 'Delete Selection'],
  'i.size': ['Veľkosť plátna…', 'Canvas Size…'], 'i.crop': ['Orezať…', 'Crop…'], 'i.tpl': ['Šablóny…', 'Templates…'],
  'v.in': ['Priblížiť', 'Zoom In'], 'v.out': ['Oddialiť', 'Zoom Out'], 'v.fit': ['Prispôsobiť oknu', 'Fit to Window'],
  'v.actual': ['Skutočná veľkosť (100 %)', 'Actual Size (100%)'], 'v.grid': ['Mriežka pixelov', 'Pixel Grid'],
  'v.dark': ['Tmavý motív', 'Dark Theme'], 'v.light': ['Svetlý motív', 'Light Theme'], 'v.lang': ['Jazyk', 'Language'],
  'h.about': ['O programe Crayon', 'About Crayon'], 'h.install': ['Nainštalovať aplikáciu', 'Install App'],

  'tool.select': ['Výber voľnou rukou', 'Freehand Selection'], 'tool.rectsel': ['Obdĺžnikový výber', 'Rectangular Selection'],
  'tool.pencil': ['Ceruzka', 'Pencil'], 'tool.brush': ['Štetec', 'Brush'], 'tool.crayon': ['Pastelka', 'Crayon'],
  'tool.marker': ['Zvýrazňovač', 'Marker'], 'tool.fixka': ['Fixka', 'Felt-Tip Pen'], 'tool.spray': ['Sprej', 'Spray'],
  'tool.eraser': ['Guma', 'Eraser'], 'tool.fill': ['Vedro (vyplnenie)', 'Fill Bucket'], 'tool.picker': ['Pipeta', 'Color Picker'],
  'tool.line': ['Čiara', 'Line'], 'tool.curve': ['Krivka / oblúk', 'Curve / Arc'], 'tool.rect': ['Štvorec', 'Rectangle'],
  'tool.triangle': ['Trojuholník', 'Triangle'], 'tool.ellipse': ['Kruh', 'Ellipse'], 'tool.star': ['Hviezda', 'Star'],
  'tool.text': ['Text', 'Text'],
  'hint.select': ['Obkresli oblasť voľnou rukou. Potom ju môžeš presúvať, meniť jej veľkosť a otáčať ju.', 'Trace an area freehand. Then move, resize or rotate it.'],
  'hint.rectsel': ['Ťahaním nakresli obdĺžnik. Potom ho môžeš presúvať, meniť mu veľkosť a otáčať ho.', 'Drag to draw a rectangle. Then move, resize or rotate it.'],
  'hint.fill': ['Klepni do oblasti, ktorú chceš vyplniť farbou.', 'Tap an area to fill it with color.'],
  'hint.picker': ['Klepni na plátno a prevezmeš farbu z daného miesta.', 'Tap the canvas to pick a color from that spot.'],
  'hint.curve': ['Ťahaj z jedného konca na druhý. Oblúk upravíš tmavým úchytom v strede.', 'Drag from one end to the other. Adjust the arc with the dark handle in the middle.'],
  'hint.text': ['Ťahaním nakresli rámček a píš. Potvrdenie: ✓ alebo klepnutie mimo.', 'Drag to draw a text box and type. Confirm: ✓ or tap outside.'],
  'hint.shape': ['Ťahaním nakresli tvar. Potom ho môžeš presúvať a meniť; potvrdíš ✓ alebo klepnutím mimo.', 'Drag to draw a shape. Then move or resize it; confirm with ✓ or by tapping outside.'],
  'hint.draw': ['Kresli prstom alebo perom. Dva prsty = priblíženie a posun.', 'Draw with finger or pen. Two fingers = zoom and pan.'],
  'hint.pendShape': ['Tvar môžeš presúvať, meniť mu veľkosť a otáčať ho (kruhový úchyt). Potvrď ✓.', 'Move, resize or rotate the shape (round handle). Confirm with ✓.'],
  'hint.pendSel': ['Výber môžeš presúvať, meniť mu veľkosť a otáčať ho (kruhový úchyt). Potvrď ✓.', 'Move, resize or rotate the selection (round handle). Confirm with ✓.'],
  'hint.paste': ['Vložený obrázok môžeš presúvať a meniť mu veľkosť. Potvrď ✓.', 'Move or resize the pasted image. Confirm with ✓.'],
  'hint.crop': ['Orezanie: %d × %d px · Použiť: ✓ · Zrušiť: ✕', 'Crop: %d × %d px · Apply: ✓ · Cancel: ✕'],

  'o.size': ['Veľkosť', 'Size'], 'o.thick': ['Hrúbka', 'Thickness'], 'o.fill': ['Výplň', 'Fill'],
  'o.smaller': ['Zmenšiť písmo', 'Decrease Font Size'], 'o.bigger': ['Zväčšiť písmo', 'Increase Font Size'],
  'o.bold': ['Tučné', 'Bold'], 'o.italic': ['Kurzíva', 'Italic'], 'o.underline': ['Podčiarknuté', 'Underline'],
  'o.left': ['Zarovnať vľavo', 'Align Left'], 'o.center': ['Zarovnať na stred', 'Center'], 'o.right': ['Zarovnať vpravo', 'Align Right'],
  'o.textPh': ['Píš text…', 'Type text…'],
  'p.layers': ['Vrstvy', 'Layers'], 'p.colors': ['Farby', 'Colors'], 'p.palette': ['Paleta', 'Palette'],
  'p.recent': ['Naposledy použité', 'Recently Used'], 'p.custom': ['Vlastná farba…', 'Custom Color…'],
  'p.opacity': ['Nepriehľadnosť', 'Opacity'], 'p.touchDraw': ['Prst kreslí (klepni pre posun prstom)', 'Finger draws (tap to pan with finger)'],
  'p.touchPan': ['Prst posúva plátno (klepni pre kreslenie prstom)', 'Finger pans (tap to draw with finger)'],
  'p.panel': ['Panel vrstiev a farieb', 'Layers and colors panel'], 'p.menu': ['Ponuka', 'Menu'], 'p.color': ['Farba', 'Color'],
  'l.new': ['Nová vrstva', 'New Layer'], 'l.dup': ['Duplikovať vrstvu', 'Duplicate Layer'], 'l.up': ['Posunúť vrstvu vyššie', 'Move Layer Up'],
  'l.down': ['Posunúť vrstvu nižšie', 'Move Layer Down'], 'l.merge': ['Spojiť s nižšou vrstvou', 'Merge with Layer Below'],
  'l.del': ['Zmazať vrstvu', 'Delete Layer'],
  'a.ok': ['Potvrdiť', 'Confirm'], 'a.cancel': ['Zrušiť', 'Cancel'], 'a.copy': ['Kopírovať', 'Copy'], 'a.cut': ['Vystrihnúť', 'Cut'],
  'a.del': ['Vymazať', 'Delete'],

  'd.cancel': ['Zrušiť', 'Cancel'], 'd.ok': ['OK', 'OK'], 'd.apply': ['Použiť', 'Apply'], 'd.close': ['Zavrieť', 'Close'],
  'd.save': ['Uložiť', 'Save'], 'd.dont': ['Neukladať', "Don't Save"],
  'd.askTitle': ['Uložiť zmeny v dokumente „%s“?', 'Save changes to “%s”?'], 'd.askBody': ['Ak ich neuložíš, stratia sa.', "If you don't save, your changes will be lost."],
  'd.resizeTitle': ['Veľkosť plátna', 'Canvas Size'], 'd.pct': ['Percentá', 'Percent'], 'd.px': ['Pixely', 'Pixels'],
  'd.curSize': ['Aktuálna veľkosť', 'Current Size'], 'd.size': ['Veľkosť', 'Size'], 'd.w': ['Šírka', 'Width'], 'd.h': ['Výška', 'Height'],
  'd.keep': ['Zachovať pomer strán', 'Keep aspect ratio'], 'd.what': ['Čo s kresbou', 'Resize drawing'],
  'd.stretch': ['Roztiahnuť kresbu na novú veľkosť', 'Stretch drawing to the new size'],
  'd.corner': ['Ponechať kresbu v rohu (doplní sa biela alebo sa oreže)', 'Keep drawing in the corner (add white space or crop it)'],
  'd.newSize': ['Nová veľkosť: %d × %d px (%s Mpx)', 'New size: %d × %d px (%s MP)'],
  'd.badSize': ['Zadaj rozumné číslo (najviac %d px na stranu)', 'Enter a valid size (maximum %d px per side)'],
  'd.tplTitle': ['Šablóny', 'Templates'], 'd.tplHead': ['Vyber si obrázok na vyfarbovanie', 'Choose a picture to color'],
  'd.tplText': ['Šablóna sa otvorí na plátne ako samostatná vrstva s čiarami. Vyfarbuješ pod ňou, takže čiary nikdy nezmažeš.', 'The template opens as a separate line-art layer. Color underneath it so you never erase the lines.'],
  'd.aboutTitle': ['O programe Crayon', 'About Crayon'], 'd.version': ['Verzia %s (Android / tablet)', 'Version %s (Android / tablet)'],
  'd.aboutText': ['Crayon je jednoduchá kresliaca aplikácia na tvorbu jednoduchších kresieb a úpravu existujúcich obrázkov. Tvorcom je Bajt Technology; kód napísal Claude AI.', 'Crayon is a simple drawing app for creating straightforward drawings and editing existing images. Created by Bajt Technology; code written by Claude AI.'],
  'd.saveasTitle': ['Uložiť ako', 'Save As'], 'd.fname': ['Názov súboru', 'File name'], 'd.format': ['Formát', 'Format'],
  'd.fmtPng': ['Obrázok PNG', 'PNG Image'], 'd.fmtJpg': ['Obrázok JPG', 'JPG Image'], 'd.fmtCrn': ['Projekt Crayon (.crn)', 'Crayon Project (.crn)'],
  'd.recover': ['Našla sa automaticky uložená kresba z predchádzajúceho spustenia.\n\nChceš ju obnoviť?', 'A drawing from the previous session was autosaved.\n\nWould you like to restore it?'],
  'd.yes': ['Áno', 'Yes'], 'd.no': ['Nie', 'No'],

  't.saved': ['Uložené: %s', 'Saved: %s'], 't.autosaved': ['Automaticky uložené', 'Saved automatically'],
  't.autoOn': ['Automatické ukladanie zapnuté', 'Auto-save enabled'], 't.autoOff': ['Automatické ukladanie vypnuté', 'Auto-save disabled'],
  't.layerEmpty': ['Vrstva je prázdna – nie je čo kopírovať', 'The layer is empty – nothing to copy'],
  't.minLayer': ['Aspoň jedna vrstva musí ostať', 'At least one layer must remain'],
  't.noBelow': ['Nižšie už nie je žiadna vrstva', 'There is no layer below'],
  't.selFirst': ['Najprv vyber oblasť nástrojom Výber', 'Select an area with the Selection tool first'],
  't.noClip': ['Schránka neobsahuje obrázok', 'The clipboard does not contain an image'],
  't.copied': ['Skopírované  (%d × %d px)', 'Copied  (%d × %d px)'], 't.cutDone': ['Vystrihnuté  (%d × %d px)', 'Cut out  (%d × %d px)'],
  't.pasted': ['Vložené  (%d × %d px)%s', 'Pasted  (%d × %d px)%s'], 't.shrunk': [' – zmenšené, aby sa zmestilo', ' – resized to fit'],
  't.cropped': ['Orezané na %d × %d px', 'Cropped to %d × %d px'], 't.cropFull': ['Celé plátno – nič sa neorezalo', 'Full canvas – nothing was cropped'],
  't.tpl': ['Vyfarbuj – čiary ti nezmažeš', "Color away – the lines can't be erased"],
  't.jpg': ['JPG nepodporuje priehľadnosť – priehľadné miesta sú biele', 'JPG does not support transparency – transparent areas will be white'],
  't.openErr': ['Tento súbor sa nepodarilo otvoriť.', 'Could not open this file.'],
  't.saveErr': ['Kresbu sa nepodarilo uložiť.', 'Could not save the drawing.'],
  't.big': ['Obrázok bol zmenšený (príliš veľký).', 'The image was downscaled (too large).'],
  't.lang': ['Jazyk zmenený na slovenčinu', 'Language changed to English'],
  't.restored': ['Obnovená kresba', 'Recovered Drawing'],
  'doc.new': ['Nová kresba', 'New Drawing'], 'doc.mine': ['Moja kresba', 'My Drawing'], 'doc.tpl': ['Šablóna – %s', 'Template – %s'],
  'doc.recovered': ['Obnovená kresba', 'Recovered Drawing'],
};

let LANG = 'en';
function T(key, ...args) {
  const e = STR[key];
  let s = e ? e[LANG === 'sk' ? 0 : 1] : key;
  for (const a of args) s = s.replace(/%[sd]/, a);
  return s;
}

/* názvy vrstiev a šablón sa ukladajú po slovensky; v angličtine sa zobrazia preložené */
const NAME_EN = { 'Pozadie': 'Background', 'Vyfarbenie': 'Coloring', 'Šablóna': 'Template', 'Bez pozadia': 'No Background',
  'Domček': 'House', 'Motýľ': 'Butterfly', 'Kvetinky': 'Flowers', 'Rybka': 'Fish', 'Raketa': 'Rocket',
  'Stredoveký hrad': 'Medieval Castle', 'Bager': 'Excavator', 'Nová kresba': 'New Drawing', 'Moja kresba': 'My Drawing' };
function dispName(n) {
  if (LANG === 'sk' || !n) return n;
  if (NAME_EN[n]) return NAME_EN[n];
  let m = /^Vrstva (\d+)$/.exec(n); if (m) return 'Layer ' + m[1];
  m = /^(.*) – kópia$/.exec(n); if (m) return dispName(m[1]) + ' – Copy';
  m = /^Šablóna – (.*)$/.exec(n); if (m) return 'Template – ' + dispName(m[1]);
  return n;
}
