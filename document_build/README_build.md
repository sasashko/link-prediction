# Збірка записки (document_build)
Потрібно: Node.js ≥ 18, LibreOffice (команда `soffice`) і `pdftotext` (poppler) для підрахунку сторінок змісту.
```
cd document_build
npm install                       # docx 9.8.1, jszip 3.10.1
python3 data.py                    # (за потреби) перебудувати data.json із CSV
node main2.js                     # створює INDZ_Algorithms_FINAL.docx (формули Word) і pdfmode.docx / pdfmode.pdf (формули зображеннями)
```
`data.py` читає CSV з `../` (шлях задано відносно каталогу проєкту). Збірку виконано в середовищі автора; у цьому каталозі її перевірено запуском `node main2.js` (результат збігається за кількістю сторінок).
