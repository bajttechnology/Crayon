"""Small runtime localization catalog for Crayon's Slovak and US English UI."""

import re


LANGUAGE_EN = "en"
LANGUAGE_SK = "sk"
_language = LANGUAGE_EN


_SK_EN = {
    "Jazyk": "Language",
    "Nová kresba": "New Drawing",
    "Moja kresba": "My Drawing",
    "Pozadie": "Background",
    "Vyfarbenie": "Coloring",
    "Šablóna": "Template",
    "Bez pozadia": "No Background",
    "Nový štýl": "New Style",
    "Vrstva %d": "Layer %d",
    "%s – kópia": "%s – Copy",
    "Šablóna – %s": "Template – %s",
    "Crayon je jednoduchá kresliaca aplikácia pre Windows na tvorbu jednoduchších kresieb a úpravu existujúcich obrázkov. Obsahuje aj lokálne nástroje umelej inteligencie. Aplikácia je open source. Tvorcom je Bajt Technology; kód napísal Claude AI.": (
        "Crayon is a simple drawing app for Windows for creating straightforward drawings and editing existing images. "
        "It also includes local AI tools. The app is open source. Created by Bajt Technology; code written by Claude AI."
    ),
    "O programe Crayon": "About Crayon",
    "Verzia %s": "Version %s",
    "Zavrieť": "Close",
    "Výber farby": "Choose Color",
    "Nová": "New Color",
    "Aktuálna (klikni pre návrat)": "Current (click to revert)",
    "Naposledy použité": "Recently Used",
    "Zrušiť": "Cancel",
    "OK": "OK",
    "Veľkosť plátna": "Canvas Size",
    "Percentá": "Percent",
    "Pixely": "Pixels",
    "Aktuálna veľkosť": "Current Size",
    "Veľkosť": "Size",
    "Šírka": "Width",
    "Výška": "Height",
    "Zachovať pomer strán": "Keep aspect ratio",
    "Čo s kresbou": "Resize drawing",
    "Roztiahnuť kresbu na novú veľkosť": "Stretch drawing to the new size",
    "Ponechať kresbu v rohu (doplní sa biela alebo sa oreže)": "Keep drawing in the corner (add white space or crop it)",
    "Použiť": "Apply",
    "Nová veľkosť:  %d × %d px  (%.1f Mpx)": "New size:  %d × %d px  (%.1f MP)",
    "Zadaj rozumné číslo (najviac %d px na stranu)": "Enter a valid size (maximum %d px per side)",
    "Šablóny": "Templates",
    "Vyber si obrázok na vyfarbovanie": "Choose a picture to color",
    "Šablóna sa otvorí na plátne ako samostatná vrstva s čiarami. Vyfarbuješ pod ňou, takže čiary nikdy nezmažeš.": (
        "The template opens on the canvas as a separate line-art layer. Color underneath it so you never erase the lines."
    ),
    "O programe Crayon": "About Crayon",
    "Uložiť zmeny v dokumente „%s“?": "Save changes to “%s”?",
    "Ak ich neuložíš, stratia sa.": "If you don't save, your changes will be lost.",
    "Uložiť": "Save",
    "Neukladať": "Don't Save",
    "Tvorcom je Bajt Technology; kód písal Claude AI.": "Created by Bajt Technology; code written by Claude AI.",
    "Odstránenie pozadia: modely RMBG (BRIA AI, licencia CC BY-NC 4.0) a onnxruntime. Zmena štýlu: SANet (Park a Lee 2019; implementácia G. Brykin, licencia MIT) a AdaIN (Huang a Belongie 2017; model naoto0804, ONNX pnltoen). Všetko beží priamo na tvojom počítači. Písmo: Source Sans Pro (Adobe, licencia SIL OFL 1.1).": (
        "Background removal: RMBG models (BRIA AI, CC BY-NC 4.0 license) and onnxruntime. Style transfer: SANet "
        "(Park and Lee, 2019; implementation by G. Brykin, MIT license) and AdaIN (Huang and Belongie, 2017; "
        "naoto0804 model, ONNX by pnltoen). Everything runs on your computer. Font: Source Sans Pro "
        "(Adobe, SIL Open Font License 1.1)."
    ),
    "Súbor": "File",
    "Úpravy": "Edit",
    "Obrázok": "Image",
    "Vrstva": "Layer",
    "AI Funkcie": "AI Tools",
    "Zobraziť": "View",
    "Pomocník": "Help",
    "Vrstvy": "Layers",
    "Farby": "Colors",
    "Výber voľnou rukou": "Freehand Selection",
    "Obdĺžnikový výber": "Rectangular Selection",
    "Ceruzka": "Pencil",
    "Štetec": "Brush",
    "Pastelka": "Crayon",
    "Zvýrazňovač": "Marker",
    "Fixka": "Felt-tip Pen",
    "Korekcie": "Adjust",
    "Korekcie sa použijú na aktívnu vrstvu.": "Adjustments apply to the active layer.",
    "Tón": "Tone",
    "Farba": "Color",
    "Pomer RGB": "RGB Balance",
    "Expozícia": "Exposure",
    "Kontrast": "Contrast",
    "Sýtosť": "Saturation",
    "Odtieň": "Hue",
    "Teplota": "Temperature",
    "Červená": "Red",
    "Zelená": "Green",
    "Modrá": "Blue",
    "Ostrosť": "Sharpness",
    "Rozmazanie (px)": "Blur (px)",
    "Veľkosť mozaiky (px)": "Mosaic Cell Size (px)",
    "Sila rozmazania v pixeloch; úprava sa zobrazuje v živom náhľade.": (
        "Blur strength in pixels; the adjustment is shown in the live preview."
    ),
    "Veľkosť štvorcových buniek mozaiky v pixeloch; úprava sa zobrazuje v živom náhľade.": (
        "Mosaic square-cell size in pixels; the adjustment is shown in the live preview."
    ),
    "Invertovať výber": "Invert Selection",
    "Invertovať výber (Ctrl+Shift+M)": "Invert Selection (Ctrl+Shift+M)",
    "Kopírovať tvar": "Copy Shape",
    "Tvar skopírovaný  (%d × %d px)": "Shape copied  (%d × %d px)",
    "Výber bol invertovaný": "Selection inverted",
    "Obnoviť": "Reset",
    "Rýchle úpravy": "Quick Fixes",
    "Čiernobiele": "Black & White",
    "Negatív": "Invert Colors",
    "Automatický kontrast": "Auto Contrast",
    "Korekcia použitá": "Adjustment applied",
    "Aktívna vrstva je prázdna – nie je čo upravovať.": "The active layer is empty – nothing to adjust.",
    "Kresba má viac vrstiev. Formát %s ich spojí do jedného obrázka, takže ich obsah už nebudeš môcť upravovať.\n\nUložiť aj tak? Ak chceš vrstvy zachovať, ulož kresbu ako projekt Crayon (.crn).": (
        "This drawing has multiple layers. The %s format merges them into a single image, so you will no longer be able to edit their contents.\n\nSave anyway? To keep the layers, save the drawing as a Crayon project (.crn)."
    ),
    "Koniec": "Exit",
    "Sprej": "Spray",
    "Guma": "Eraser",
    "Vedro (vyplnenie)": "Fill Bucket",
    "Pipeta": "Color Picker",
    "Čiara": "Line",
    "Krivka / oblúk": "Curve / Arc",
    "Štvorec": "Rectangle",
    "Trojuholník": "Triangle",
    "Kruh": "Ellipse",
    "Hviezda": "Star",
    "Text": "Text",
    "Obkresli oblasť voľnou rukou. Potom ju môžeš presúvať a meniť jej veľkosť. Enter = potvrdiť, Del = vymazať.": (
        "Trace an area freehand. Then move or resize it. Enter = confirm, Del = delete."
    ),
    "Ťahaním nakresli obdĺžnik. Potom ho môžeš presúvať, meniť mu veľkosť a otáčať ho. Enter = potvrdiť, Del = vymazať.": (
        "Drag to draw a rectangle. Then move, resize, or rotate it. Enter = confirm, Del = delete."
    ),
    "Klikni do oblasti, ktorú chceš vyplniť farbou.": "Click an area to fill it with color.",
    "Klikni na plátno a prevezmeš farbu z daného miesta.": "Click the canvas to pick a color from that spot.",
    "Ťahaj z jedného konca na druhý. Oblúk upravíš tmavým úchytom v strede.": (
        "Drag from one endpoint to the other. Adjust the arc with the dark handle in the middle."
    ),
    "Ťahaním nakresli rámček a píš. Enter = nový riadok · Ctrl+Enter alebo klik mimo = potvrdiť · Esc = zrušiť · rámček posúvaš za jeho okraj.": (
        "Drag to draw a text box and type. Enter = new line · Ctrl+Enter or click outside = confirm · "
        "Esc = cancel · drag the border to move the box."
    ),
    "Farba – klikni pre vlastnú farbu": "Color – click to choose a custom color",
    "Späť (Ctrl+Z)": "Undo (Ctrl+Z)",
    "Znova (Ctrl+Y)": "Redo (Ctrl+Y)",
    "Hrúbka": "Thickness",
    "Výplň": "Fill",
    "Nepriehľadnosť": "Opacity",
    "Vlastná farba…": "Custom Color…",
    "Paleta": "Palette",
    "Automaticky": "Automatic",
    "Nová vrstva": "New Layer",
    "Duplikovať vrstvu (Ctrl+J)": "Duplicate Layer (Ctrl+J)",
    "Duplikovať vrstvu": "Duplicate Layer",
    "Posunúť vrstvu vyššie": "Move Layer Up",
    "Posunúť vrstvu nižšie": "Move Layer Down",
    "Posunúť vyššie": "Move Up",
    "Posunúť nižšie": "Move Down",
    "Spojiť s nižšou vrstvou": "Merge with Layer Below",
    "Spojiť s nižšou": "Merge Down",
    "Zmazať vrstvu": "Delete Layer",
    "Zisťujem zariadenie…": "Detecting device…",
    "Skopírovať príkaz na inštaláciu GPU (DirectML)": "Copy GPU installation command (DirectML)",
    "Odstrániť pozadie": "Remove Background",
    "Odstrániť pozadie…": "Remove Background…",
    "Zmeniť štýl": "Transfer Style",
    "Zmeniť štýl…": "Transfer Style…",
    "Lokálna AI vystrihne predmet z aktívnej vrstvy. Obrázok sa nikam neodosiela.": (
        "Local AI cuts out the subject on the active layer. Your image is never uploaded."
    ),
    "Model": "Model",
    "Zariadenie": "Device",
    "Zjemnenie okraja": "Edge Feather",
    "Výsledok do novej vrstvy\n(pôvodná sa skryje)": "Put result on a new layer\n(hide the original)",
    "Pri prvom použití sa model stiahne z internetu (RMBG-2.0 približne 1 GB), preto musíš byť online. Potom už funguje aj bez internetu.": (
        "The model downloads on first use (RMBG-2.0 is about 1 GB), so an internet connection is required. "
        "After that, it works offline."
    ),
    "Modely RMBG © BRIA AI – licencia CC BY-NC 4.0 (nekomerčné použitie).": (
        "RMBG models © BRIA AI – CC BY-NC 4.0 license (non-commercial use)."
    ),
    "Pripravené.": "Ready.",
    "Začínam…": "Starting…",
    "Ruším…": "Canceling…",
    "Zrušené.": "Canceled.",
    "Pozadie odstránené": "Background Removed",
    "Zvolený procesor (CPU). Grafická karta sa nepoužije.": "CPU selected. The GPU will not be used.",
    "Grafická karta je pripravená (DirectML)%s. Výpočty pobežia na nej.": "GPU is ready (DirectML)%s. Processing will use it.",
    "DirectML nie je nainštalované. Skopíruj príkaz nižšie a vlož ho do príkazového riadka.": (
        "DirectML is not installed. Copy the command below and run it in a terminal."
    ),
    "Podpora grafickej karty (DirectML) nie je nainštalovaná – výpočty pobežia na procesore (CPU), čo je pomalšie. DirectML funguje s kartami NVIDIA, AMD aj Intel.": (
        "GPU support (DirectML) is not installed, so processing will use the slower CPU. DirectML works with NVIDIA, AMD, and Intel GPUs."
    ),
    "Chýba knižnica onnxruntime – AI funkcie nie sú dostupné. Skopíruj príkaz nižšie a vlož ho do príkazového riadka.": (
        "The onnxruntime package is missing, so AI features are unavailable. Copy the command below and run it in a terminal."
    ),
    "AI: nedostupná": "AI: unavailable",
    "AI: DirectML nie je dostupné": "AI: DirectML unavailable",
    "Príkaz je v schránke – vlož ho do príkazového riadka": "Command copied to clipboard – paste it into a terminal",
    "Najprv vyber štýlový obrázok.": "Choose a style image first.",
    "Aktívna vrstva je prázdna – nie je z čoho odstrániť pozadie.": "The active layer is empty – there is no background to remove.",
    "Aktívna vrstva je prázdna – nie je čo štylizovať.": "The active layer is empty – there is nothing to stylize.",
    "Beží zmena štýlu – počkaj, kým skončí.": "Style transfer is running – wait for it to finish.",
    "Beží odstraňovanie pozadia – počkaj, kým skončí.": "Background removal is running – wait for it to finish.",
    "Prenesie štýl z iného obrázka na aktívnu vrstvu. Zariadenie sa berie z nastavenia vyššie. Obrázok sa nikam neodosiela.": (
        "Transfers the style of another image to the active layer. Uses the device selected above. Your image is never uploaded."
    ),
    "Štýlový obrázok": "Style Image",
    "Sila štýlu": "Style Strength",
    "Rozlíšenie (SANet)": "Resolution (SANet)",
    "Vybrať obrázok…": "Choose Image…",
    "Nie je vybraný žiadny obrázok.": "No image selected.",
    "Pri prvom použití sa model stiahne z internetu (SANet približne 100 MB váh, ktoré sa jednorazovo prevedú na ONNX; AdaIN približne 28 MB), preto musíš byť online. Potom už funguje aj bez internetu.": (
        "The model downloads on first use (SANet weights are about 100 MB and are converted to ONNX once; AdaIN is about 28 MB), "
        "so an internet connection is required. After that, it works offline."
    ),
    "Obrázky": "Images",
    "Všetky súbory": "All Files",
    "Zrušiť úpravu": "Cancel Edit",
    "Vybrať všetko": "Select All",
    "Vystrihnúť": "Cut",
    "Kopírovať": "Copy",
    "Vložiť": "Paste",
    "Vložiť ako novú vrstvu": "Paste as New Layer",
    "Potvrdiť tvar / výber / orezanie": "Confirm Shape / Selection / Crop",
    "Potvrdiť výber": "Confirm Selection",
    "Potvrdiť text": "Confirm Text",
    "Veľkosť plátna…": "Canvas Size…",
    "Orezať…": "Crop…",
    "Šablóny…": "Templates…",
    "Automatické ukladanie (každú minútu)": "Auto-Save (every minute)",
    "Priblížiť": "Zoom In",
    "Oddialiť": "Zoom Out",
    "Prispôsobiť oknu": "Fit to Window",
    "Prispôsobiť oknu  (Ctrl 0)": "Fit to Window  (Ctrl+0)",
    "Priblížiť  (Ctrl +, koliesko myši)": "Zoom In  (Ctrl++, mouse wheel)",
    "Oddialiť  (Ctrl −, koliesko myši)": "Zoom Out  (Ctrl+−, mouse wheel)",
    "Skutočná veľkosť (100 %)": "Actual Size (100%)",
    "Mriežka pixelov": "Pixel Grid",
    "Tmavý motív": "Dark Theme",
    "Svetlý motív": "Light Theme",
    "Tmavý": "Dark",
    "Svetlý": "Light",
    "Celé": "Fit",
    "Jazyk: Slovenčina": "Language: Slovak",
    "Orezanie: %d × %d px  ·  Použiť: Enter  ·  Zrušiť: Esc": "Crop: %d × %d px  ·  Apply: Enter  ·  Cancel: Esc",
    "Tvar môžeš presúvať a meniť veľkosť. Potvrdenie: klik mimo tvaru alebo Enter · Zrušenie: Esc.": (
        "Move or resize the shape. Confirm: click outside the shape or press Enter · Cancel: Esc."
    ),
    "Tvar môžeš presúvať, meniť mu veľkosť a otáčať ho (kruhový úchyt hore, Shift = po 15°). Potvrdenie: klik mimo alebo Enter · Zrušenie: Esc.": (
        "Move, resize, or rotate the shape (round handle above it; Shift snaps to 15°). Confirm: click outside or press Enter · Cancel: Esc."
    ),
    "Výber môžeš presúvať, meniť mu veľkosť a otáčať ho (kruhový úchyt hore, Shift = po 15°). Potvrdenie: klik mimo alebo Enter · Vymazať: Del · Zrušiť: Esc.": (
        "Move, resize, or rotate the selection (round handle above it; Shift snaps to 15°). Confirm: click outside or press Enter · Delete: Del · Cancel: Esc."
    ),
    "Celé plátno – nič sa neorezalo": "Full canvas – nothing was cropped",
    "Orezané na %d × %d px": "Cropped to %d × %d px",
    "Najprv vyber oblasť nástrojom Výber": "Select an area with the Selection tool first",
    "Vrstva je prázdna – nie je čo kopírovať": "The layer is empty – nothing to copy",
    "Schránka neobsahuje obrázok": "The clipboard does not contain an image",
    "Vložený obrázok môžeš presúvať a meniť mu veľkosť. Potvrdenie: klik mimo alebo Enter · Zrušiť: Esc.": (
        "Move or resize the pasted image. Confirm: click outside or press Enter · Cancel: Esc."
    ),
    "Vystrihnuté": "Cut out",
    "Skopírované": "Copied",
    "Vložené  (%d × %d px)%s": "Pasted  (%d × %d px)%s",
    "%s  (%d × %d px)": "%s  (%d × %d px)",
    " – zmenšené, aby sa zmestilo": " – resized to fit",
    "Aspoň jedna vrstva musí ostať": "At least one layer must remain",
    "Nižšie už nie je žiadna vrstva": "There is no layer below",
    "Orezané": "Cropped",
    "Vyfarbuj – čiary ti nezmažeš": "Color away – the lines can't be erased",
    "Odstránenie pozadia: modely RMBG (BRIA AI, licencia CC BY-NC 4.0) a onnxruntime. Zmena štýlu: SANet (Park a Lee 2019; implementácia G. Brykin, licencia MIT) a AdaIN (Huang a Belongie 2017; model naoto0804, ONNX pnltoen). Všetko beží priamo na tvojom počítači. Písmo: Source Sans Pro (Adobe, licencia SIL OFL 1.1).": (
        "Background removal: RMBG models (BRIA AI, CC BY-NC 4.0 license) and onnxruntime. Style transfer: SANet "
        "(Park and Lee, 2019; implementation by G. Brykin, MIT license) and AdaIN (Huang and Belongie, 2017; "
        "naoto0804 model, ONNX by pnltoen). Everything runs on your computer. Font: Source Sans Pro "
        "(Adobe, SIL Open Font License 1.1)."
    ),
    "Našla sa automaticky uložená kresba z predchádzajúceho spustenia.\n\nChceš ju obnoviť?": (
        "A drawing from the previous session was autosaved.\n\nWould you like to restore it?"
    ),
    "Zálohu sa nepodarilo otvoriť.\n\n%s": "Could not open the recovery file.\n\n%s",
    "Obnovená kresba": "Recovered Drawing",
    "Automatické ukladanie zapnuté": "Auto-save enabled",
    "Automatické ukladanie vypnuté": "Auto-save disabled",
    "Automaticky uložené": "Saved automatically",
    "Uložené ✓": "Saved ✓",
    "Uložené: %s": "Saved: %s",
    "JPG nepodporuje priehľadnosť – priehľadné miesta sú biele": "JPG does not support transparency – transparent areas will be white",
    "Tento súbor sa nepodarilo otvoriť.\n\n%s": "Could not open this file.\n\n%s",
    "Kresbu sa nepodarilo uložiť.\n\n%s": "Could not save the drawing.\n\n%s",
    "Súbor „%s“ už existuje.\n\nChceš ho nahradiť?": "“%s” already exists.\n\nDo you want to replace it?",
    "Moja kresba": "My Drawing",
    "Nová kresba": "New Drawing",
    "Uložiť ako": "Save As",
    "Otvoriť": "Open",
    "Projekty a obrázky": "Projects and Images",
    "Projekt Crayon (.crn)": "Crayon Project (.crn)",
    "Premenovať vrstvu": "Rename Layer",
    "Premenovať vrstvu (F2)": "Rename Layer (F2)",
    "Použiť automaticky": "Apply automatically",
    "Zapnuté: korekcie sa použijú pri odchode zo záložky alebo pri ďalšej akcii. "
    "Vypnuté: použijú sa iba tlačidlom Použiť.": (
        "On: adjustments are applied when you leave the tab or take another action. "
        "Off: they are applied only with the Apply button."
    ),
    "Svetlá": "Highlights",
    "Tiene": "Shadows",
    "Pri ťahaní rohového úchytu výberu sa zachová pomer strán. Shift to dočasne prepne.": (
        "Keeps the aspect ratio while dragging a corner handle of the selection. Shift temporarily toggles it."
    ),
    "Toto nie je projekt Crayon.": "This is not a Crayon project.",
    "Obrázok PNG": "PNG Image",
    "Obrázok JPG": "JPG Image",
    "Bitmapa": "Bitmap",
    "Lokálna AI vystrihne predmet z aktívnej vrstvy. Obrázok sa nikam neodosiela.": (
        "Local AI cuts out the subject on the active layer. Your image is never uploaded."
    ),
    "Grafická karta pri prvom pokuse zlyhala, preto sa zapol bezpečnejší režim.": (
        "The GPU failed on the first attempt, so a safer mode was enabled."
    ),
    "Grafická karta (DirectML) pri tomto modeli zlyhala – výpočet prebehol na procesore (CPU).": (
        "The GPU (DirectML) failed with this model – processing continued on the CPU."
    ),
    "Model FP16 dal neplatný výsledok, preto sa použil pôvodný FP32.": (
        "The FP16 model returned an invalid result, so the original FP32 model was used."
    ),
    "Model sa nepodarilo stiahnuť. Skontroluj internetové pripojenie – pri prvom použití musíš byť online. Sťahovanie môžeš zopakovať, pokračuje tam, kde skončilo.": (
        "Could not download the model. Check your internet connection – you must be online the first time. "
        "You can retry the download; it will resume where it left off."
    ),
    "Stiahnutý model je poškodený (nesedí kontrolný súčet). Skús to prosím znova.": (
        "The downloaded model is corrupted (checksum mismatch). Please try again."
    ),
    "Prevod modelu na FP16 sa nepodaril (výsledný súbor je prázdny).": "Could not convert the model to FP16 (the output file is empty).",
    "Na prevod modelu na FP16 nestačí pamäť. Zavri iné programy a skús to znova (prevod sa robí iba raz, potrebuje približne 3 GB voľnej pamäte).": (
        "Not enough memory to convert the model to FP16. Close other programs and try again (this one-time conversion needs about 3 GB of free memory)."
    ),
    "DirectML sa nepodarilo spustiť": "Could not start DirectML",
    "DirectML nie je dostupné. Nainštaluj ho príkazom  python -m pip uninstall onnxruntime onnxruntime-gpu -y  a potom  python -m pip install onnxruntime-directml  (alebo prepni zariadenie na „Automaticky“).": (
        "DirectML is unavailable. Run `python -m pip uninstall onnxruntime onnxruntime-gpu -y`, then "
        "`python -m pip install onnxruntime-directml` (or switch the device to “Automatic”)."
    ),
    "Model vrátil neplatný výsledok. Skús iný model alebo zariadenie (CPU).": "The model returned an invalid result. Try another model or device (CPU).",
    "Na prevod modelu SANet nestačí pamäť. Zavri iné programy a skús to znova.": "Not enough memory to convert the SANet model. Close other programs and try again.",
    "DirectML nie je dostupné. Prepni zariadenie na „Automaticky“ alebo „Procesor (CPU)“.": (
        "DirectML is unavailable. Switch the device to “Automatic” or “CPU”."
    ),
    "Tento model vyžaduje prihlásenie na Hugging Face, preto sa nedá stiahnuť. Použi model RMBG-2.0.": (
        "This model requires a Hugging Face login and cannot be downloaded. Use the RMBG-2.0 model."
    ),
    "Model sa nepodarilo stiahnuť (chyba servera %d).": "Could not download the model (server error %d).",
    "Chýba knižnica na prevod modelu na FP16 (balík onnx): %s. Pri zostavení .exe ju pridaj do inštalácie (pip install onnx).": (
        "The ONNX package is required to convert the model to FP16: %s. Include it when building the .exe (pip install onnx)."
    ),
    "Chýba knižnica onnxruntime. Nainštaluj ju príkazom:  python -m pip install onnxruntime-directml": (
        "The onnxruntime package is missing. Install it with:  python -m pip install onnxruntime-directml"
    ),
    "Chýba modul na prevod modelu SANet (sanet_builder.py): %s": "Missing the SANet model conversion module (sanet_builder.py): %s",
    "Na načítanie modelu nestačí pamäť. Skús menší model (ISNet alebo RMBG-1.4).": "Not enough memory to load the model. Try a smaller model (ISNet or RMBG-1.4).",
    "Model sa nepodarilo načítať: %s": "Could not load the model: %s",
    "Na spracovanie nestačí pamäť. Skús menší model (ISNet alebo RMBG-1.4).": "Not enough memory to process the image. Try a smaller model (ISNet or RMBG-1.4).",
    "Na spracovanie nestačí pamäť (RAM/VRAM). Skús menší model (ISNet alebo RMBG-1.4).": "Not enough memory (RAM/VRAM) to process the image. Try a smaller model (ISNet or RMBG-1.4).",
    "Na spracovanie nestačí pamäť. Skús nižšie rozlíšenie alebo model AdaIN.": "Not enough memory to process the image. Try a lower resolution or the AdaIN model.",
    "Model vrátil neplatný výsledok. Skús iný model alebo zariadenie (CPU).": "The model returned an invalid result. Try another model or device (CPU).",
    "Súbor s váhami má neznámy formát.": "The weights file has an unknown format.",
    "Súbor s váhami obsahuje nepodporovaný typ dát (%s).": "The weights file contains an unsupported data type (%s).",
    "Súbor s váhami nie je platný súbor PyTorch (.pth).": "The weights file is not a valid PyTorch file (.pth).",
    "Súbor s váhami sa nepodarilo prečítať: %s": "Could not read the weights file: %s",
    "V súbore s váhami chýba „%s“. Nájdené názvy: %s …": "The weights file is missing “%s”. Found names: %s …",
    "V stiahnutom balíku chýba súbor %s.": "The downloaded archive is missing the file %s.",
    "Chýba knižnica na prevod modelu (balík onnx): %s. Pri zostavení .exe ju pridaj do inštalácie (pip install onnx).": (
        "The ONNX package is required to convert the model: %s. Include it when building the .exe (pip install onnx)."
    ),
    "Prevod modelu SANet sa nepodaril (výsledný súbor je príliš malý).": "Could not convert the SANet model (the output file is too small).",
    "Model sa nepodarilo stiahnuť (chyba servera %d).": "Could not download the model (server error %d).",
    "Neočakávaná chyba: %s": "Unexpected error: %s",
    "Obrázok sa nepodarilo otvoriť: %s": "Could not open the image: %s",
    "Vrstva sa medzitým zmenila, skús to znova.": "The layer changed in the meantime. Please try again.",
    "Hotovo. Pozadie je odstránené (zobrazí sa ako šachovnica).": "Done. The background has been removed (shown as a checkerboard).",
    "Hotovo (%s). Pozadie je odstránené (zobrazí sa ako šachovnica).": "Done (%s). The background has been removed (shown as a checkerboard).",
    "Hotovo (%s).": "Done (%s).",
    "Mením štýl (%s)… to môže chvíľu trvať.": "Transferring style (%s)… this may take a moment.",
    "Odstraňujem pozadie (%s)…": "Removing background (%s)…",
    "Pripravujem model %s… (pri prvom použití)": "Preparing the %s model… (first use)",
    "Načítavam model…": "Loading model…",
    "Overujem stiahnutý model…": "Verifying downloaded model…",
    "Sťahujem model… %d / %d MB": "Downloading model… %d / %d MB",
    "Optimalizujem model (FP16)… robí sa iba raz a môže trvať aj minútu. Zatvor ťažké programy, treba voľnú pamäť.": (
        "Optimizing model (FP16)… this happens only once and may take a minute. Close demanding apps to free memory."
    ),
    "Prevádzam váhy SANet na ONNX… robí sa iba raz a môže trvať chvíľu.": "Converting SANet weights to ONNX… this happens only once and may take a moment.",
    "Pripravujem model %s… (pri prvom použití)": "Preparing the %s model… (first use)",
    "Zisťujem zariadenie…": "Detecting device…",
    "RMBG-2.0 – najpresnejší (≈ 1 GB)": "RMBG-2.0 – Most Accurate (≈ 1 GB)",
    "ISNet – rýchly (≈ 170 MB)": "ISNet – Fast (≈ 170 MB)",
    "RMBG-1.4 – ľahší (≈ 175 MB)": "RMBG-1.4 – Lightweight (≈ 175 MB)",
    "Automaticky (GPU, ak je dostupná)": "Automatic (GPU if available)",
    "Grafická karta (DirectML)": "Graphics Card (DirectML)",
    "Procesor (CPU)": "Processor (CPU)",
    "SANet – najkvalitnejší (≈ 110 MB)": "SANet – Highest Quality (≈ 110 MB)",
    "AdaIN – ľahší (≈ 28 MB)": "AdaIN – Lightweight (≈ 28 MB)",
    "Rýchle (512 px)": "Fast (512 px)",
    "Štandard (768 px)": "Standard (768 px)",
    "Vysoké (1024 px)": "High (1024 px)",
    "Domček": "House",
    "Motýľ": "Butterfly",
    "Kvetinky": "Flowers",
    "Rybka": "Fish",
    "Raketa": "Rocket",
    "Stredoveký hrad": "Medieval Castle",
    "Bager": "Excavator",
    "Vyfarbuj – čiary ti nezmažeš": "Color away – the lines can't be erased",
    "Jazyk: Slovenčina": "Language: Slovak",
    "Tmavý": "Dark",
    "Svetlý": "Light",
    "Hotovo": "Done",
    "Arial": "Arial",
    "nenainštalovaný": "not installed",
    "Potvrdiť ": "Confirm ",
    "Štýl zmenený": "Style Transferred",
    "Vybrať štýlový obrázok": "Choose Style Image",
    "Späť": "Undo",
    "Ctrl −": "Ctrl−",
    "−": "−",
    "\n\nDiagnostika:\nPython: %s\nonnxruntime: %s\nDostupné: %s": (
        "\n\nDiagnostics:\nPython: %s\nonnxruntime: %s\nAvailable: %s"
    ),
    "Nový": "New",
    "Otvoriť…": "Open…",
    "Otvoriť nedávne": "Open Recent",
    "Žiadne nedávne projekty": "No Recent Projects",
    "Vymazať zoznam nedávnych": "Clear Recent List",
    "Uložiť ako…": "Save As…",
    "Vymazať výber": "Delete Selection",
    "Ťahaním nakresli tvar. Potom ho môžeš presúvať a meniť; potvrdíš klikom mimo tvaru.": (
        "Drag to draw a shape. Then move or resize it; click outside the shape to confirm."
    ),
    "výber": "selection",
    "Potvrdiť %s": "Confirm %s",
    "tvar": "shape",
    "orezanie": "crop",
    "Toto je zostavená aplikácia (.exe) – balíky nainštalované cez pip sa do nej nepremietnu. Podpora GPU sa musí pridať pri zostavení .exe (onnxruntime-directml).": (
        "This is a packaged app (.exe) – packages installed with pip are not included. GPU support must be bundled when building the .exe (onnxruntime-directml)."
    ),
    "Jazyk zmenený na angličtinu": "Language changed to English",
    "Grafická karta (DirectML) zlyhala – výpočet prebehol na procesore (CPU).": (
        "The GPU (DirectML) failed – processing continued on the CPU."
    ),
    "Píš text. Ctrl+Enter alebo klik mimo = potvrdiť · Esc = zrušiť · rámček posúvaš za jeho okraj.": (
        "Type your text. Ctrl+Enter or click outside = confirm · Esc = cancel · drag the border to move the box."
    ),
    "Tučné (Ctrl+B)": "Bold (Ctrl+B)",
    "Kurzíva (Ctrl+I)": "Italic (Ctrl+I)",
    "Podčiarknuté (Ctrl+U)": "Underline (Ctrl+U)",
    "Zarovnať vľavo": "Align Left",
    "Zarovnať na stred": "Center",
    "Zarovnať vpravo": "Align Right",
    "Zmenšiť písmo": "Decrease Font Size",
    "Zväčšiť písmo": "Increase Font Size",
    "Predvolené": "Default",
    "Už existuje": "Already Exists",
    "Jazyk: Angličtina": "Language: English",
    "Orezané na %d × %d px": "Cropped to %d × %d px",
    "  •": "  •",
    "%s – %s%s": "%s – %s%s",
    "  •": "  •",
    "%d × %d px": "%d × %d px",
    "* Odstránenie pozadia: modely RMBG (BRIA AI, licencia CC BY-NC 4.0) a onnxruntime. Zmena štýlu: SANet (Park a Lee 2019; implementácia G. Brykin, licencia MIT) a AdaIN (Huang a Belongie 2017; model naoto0804, ONNX pnltoen). Všetko beží priamo na tvojom počítači. Písmo: Source Sans Pro (Adobe, licencia SIL OFL 1.1).": (
        "* Background removal: RMBG models (BRIA AI, CC BY-NC 4.0 license) and onnxruntime. Style transfer: SANet "
        "(Park and Lee, 2019; implementation by G. Brykin, MIT license) and AdaIN (Huang and Belongie, 2017; "
        "naoto0804 model, ONNX by pnltoen). Everything runs on your computer. Font: Source Sans Pro "
        "(Adobe, SIL Open Font License 1.1)."
    ),
    "Písať text": "Type text",
    "Jazyk zmenený na angličtinu": "Language changed to English",
    "Jazyk zmenený na slovenčinu": "Language changed to Slovak",
    "Zmenšiť písmo": "Decrease Font Size",
    "Zväčšiť písmo": "Increase Font Size",
    " (Ctrl+J)": " (Ctrl+J)",
    "Celé plátno – nič sa neorezalo": "Full canvas – nothing was cropped",
    "Nepriehľadná vrstva": "Opaque Layer",
    "Percentá": "Percent",
    "  •": "  •",
    "JPG nepodporuje priehľadnosť – priehľadné miesta sú biele": "JPG does not support transparency – transparent areas will be white",
    "Všetky súbory": "All Files",
    "Uložené: %s": "Saved: %s",
    "Nová kresba": "New Drawing",
    "Výber": "Selection",
    "Orezanie": "Crop",
    "Odstrániť pozadie": "Remove Background",
    "Zmeniť štýl": "Transfer Style",
    "AI: CPU": "AI: CPU",
    "AI: GPU (DirectML)": "AI: GPU (DirectML)",
    "Nová veľkosť:  %d × %d px  (%.1f Mpx)": "New size:  %d × %d px  (%.1f MP)",
    "Rámček": "Text box",
    "Vlastná farba": "Custom Color",
    "Uložiť zmeny": "Save Changes",
    "Potvrdiť tvar": "Confirm Shape",
    "Potvrdiť orezanie": "Confirm Crop",
    "Potvrdiť výber": "Confirm Selection",
    "Nastavenia": "Settings",
    "Znova": "Redo",
    "Prispôsobiť oknu  (Ctrl 0)": "Fit to Window  (Ctrl+0)",
    "Pracovná plocha": "Desktop",
    "Orezané na %d × %d px": "Cropped to %d × %d px",
    "Vložený obrázok": "Pasted Image",
    "Procesor (CPU)": "Processor (CPU)",
    "Zrušiť úpravu": "Cancel Edit",
    "Šablóna": "Template",
    "Farby": "Colors",
    "Zmeň jazyk aplikácie": "Change the app language",
    "Rýchle (512 px)": "Fast (512 px)",
    "Svetlý motív": "Light Theme",
    "Tmavý motív": "Dark Theme",
}

# formáty súborov a okná s upozorneniami (1.7)
_SK_EN.update({
    "Obrázok WEBP": "WEBP Image",
    "Obrázok GIF": "GIF Image",
    "Obrázok TIFF": "TIFF Image",
    "Ikona ICO": "ICO Icon",
    "Obrázok TGA": "TGA Image",
    "Dokument PDF": "PDF Document",
    "Obrázok AVIF": "AVIF Image",
    "Nepodporovaný formát súboru: %s": "Unsupported file format: %s",
    "Tento formát nepodporuje priehľadnosť – priehľadné miesta sú biele": (
        "This format does not support transparency – transparent areas will be white"
    ),
    "Súbor sa nenašiel": "File Not Found",
    "„%s“ sa nenašiel a odstránil sa zo zoznamu nedávnych projektov.": (
        "“%s” was not found and has been removed from the recent projects list."
    ),
    "Našla sa automaticky uložená kresba": "Autosaved Drawing Found",
    "Pochádza z predchádzajúceho spustenia. Chceš ju obnoviť?": (
        "It is from your previous session. Would you like to restore it?"
    ),
    "Obnoviť kresbu": "Restore",
    "Zahodiť": "Discard",
    "Zálohu sa nepodarilo otvoriť.": "Could not open the recovery file.",
    "Spojiť vrstvy pri ukladaní?": "Merge layers when saving?",
    "Formát %s spojí všetky vrstvy do jednej, takže ich už nebudeš môcť samostatne upravovať.\n\nAk ich chceš zachovať, ulož kresbu ako projekt Crayon (.crn).": (
        "The %s format merges all layers into one, so you will no longer be able to edit them separately.\n\nTo keep them, save the drawing as a Crayon project (.crn)."
    ),
    "Uložiť aj tak": "Save Anyway",
    "SVG sa nepodarilo otvoriť.": "Could not open the SVG.",
    "Súbor nie je platné SVG.": "The file is not a valid SVG.",
    "Tento súbor sa nepodarilo otvoriť.": "Could not open this file.",
    "Kresbu sa nepodarilo uložiť.": "Could not save the drawing.",
    "Súbor už existuje": "File Already Exists",
    "„%s“ už existuje. Chceš ho nahradiť?": "“%s” already exists. Do you want to replace it?",
    "Nahradiť": "Replace",
    "Obnovená kresba": "Recovered Drawing",
    "Fotky RAW": "RAW Photos",
    "Na otváranie fotiek RAW chýba knižnica rawpy. Nainštaluj ju príkazom:  python -m pip install rawpy": (
        "The rawpy package is required to open RAW photos. Install it with:  python -m pip install rawpy"
    ),
})

_EN_SK = {english: slovak for slovak, english in _SK_EN.items()}
_EN_SK.pop("Crayon", None)          # názov programu je vo všetkých jazykoch rovnaký (nástroj Pastelka ostáva)
_format_token = re.compile(r"%(?:%|(?:\d+)?(?:\.\d+)?[sdif])")


def current_language():
    return _language


def set_language(language):
    global _language
    _language = LANGUAGE_SK if language == LANGUAGE_SK else LANGUAGE_EN
    return _language


def translate(value):
    if not isinstance(value, str):
        return value

    catalog = _SK_EN if _language == LANGUAGE_EN else _EN_SK
    translated = catalog.get(value)
    if translated is not None:
        return translated

    for source, target in catalog.items():
        if "%" not in source:
            continue
        pattern_parts = []
        captures = 0
        pos = 0
        for token in _format_token.finditer(source):
            pattern_parts.append(re.escape(source[pos:token.start()]))
            if token.group() == "%%":
                pattern_parts.append("%")
            else:
                pattern_parts.append("(.*?)")
                captures += 1
            pos = token.end()
        pattern_parts.append(re.escape(source[pos:]))
        match = re.fullmatch("".join(pattern_parts), value, re.DOTALL)
        if not match:
            continue

        values = iter(match.groups())
        out = []
        pos = 0
        for token in _format_token.finditer(target):
            out.append(target[pos:token.start()])
            out.append("%" if token.group() == "%%" else next(values, token.group()))
            pos = token.end()
        out.append(target[pos:])
        if captures == 0:
            return target
        return "".join(out)
    return value


def _patch_text_widget(widget_class):
    if getattr(widget_class, "_crayon_localized", False):
        return

    original_init = widget_class.__init__
    original_configure = widget_class.configure

    def localized_init(self, *args, **kwargs):
        if isinstance(kwargs.get("text"), str):
            kwargs["text"] = translate(kwargs["text"])
        original_init(self, *args, **kwargs)

    def localized_configure(self, *args, **kwargs):
        if isinstance(kwargs.get("text"), str):
            kwargs["text"] = translate(kwargs["text"])
        return original_configure(self, *args, **kwargs)

    widget_class.__init__ = localized_init
    widget_class.configure = localized_configure
    widget_class.config = localized_configure
    widget_class._crayon_localized = True


def install_localization():
    """Translate widget text at its presentation boundary, including later updates."""
    import tkinter as tk
    from tkinter import filedialog, messagebox

    import customtkinter as ctk

    for widget_class in (tk.Label, ctk.CTkLabel, ctk.CTkButton, ctk.CTkCheckBox,
                         ctk.CTkRadioButton, ctk.CTkSwitch, ctk.CTkSegmentedButton):
        _patch_text_widget(widget_class)

    wm_class = tk.Wm
    if not getattr(wm_class, "_crayon_localized", False):
        original_title = wm_class.title

        def localized_title(self, string=None):
            return original_title(self, translate(string)) if string is not None else original_title(self)

        wm_class.title = localized_title
        wm_class._crayon_localized = True

    if not getattr(messagebox, "_crayon_localized", False):
        original_show = messagebox._show

        def localized_show(title=None, message=None, *args, **kwargs):
            return original_show(translate(title), translate(message), *args, **kwargs)

        messagebox._show = localized_show
        messagebox._crayon_localized = True

    if not getattr(filedialog, "_crayon_localized", False):
        for name in ("askopenfilename", "asksaveasfilename"):
            original_dialog = getattr(filedialog, name)

            def make_dialog(original):
                def localized_dialog(*args, **kwargs):
                    if "title" in kwargs:
                        kwargs["title"] = translate(kwargs["title"])
                    if "filetypes" in kwargs:
                        kwargs["filetypes"] = [
                            (translate(label), pattern, *rest)
                            for label, pattern, *rest in kwargs["filetypes"]
                        ]
                    return original(*args, **kwargs)
                return localized_dialog

            setattr(filedialog, name, make_dialog(original_dialog))
        filedialog._crayon_localized = True


__all__ = ["LANGUAGE_EN", "LANGUAGE_SK", "current_language", "install_localization", "set_language", "translate"]
