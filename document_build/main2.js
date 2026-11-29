const fs = require('fs'); const cp = require('child_process');
const L = require('./lib2.js'); const bib = require('./bib2.js');
const D = JSON.parse(fs.readFileSync('data.json', 'utf8'));
const { d, S, FONT, BODY, TEXT_W } = L;
const U = '../fig/', Z = '../fig/';
const FIG = { fig1: Z + 'fig1_degree_distribution.png', fig2: U + 'fig2_S1_random_negatives.png', fig3: U + 'fig3_S1_twohop_negatives.png',
  fig4: U + 'fig4_S2_sweeps_random_negatives.png', fig5: Z + 'fig5_S2_sweeps_twohop_negatives.png', fig6: Z + 'fig6_correlations.png',
  fig7: U + 'fig7_S3_size_random_negatives.png', fig8: Z + 'fig8_S3_size_twohop_negatives.png', fig9: '../fig/fig9_time_and_tradeoff.png',
  fig10: U + 'fig10_S4_real_random_negatives.png', fig11: Z + 'fig11_S4_real_twohop_negatives.png' };
L.setBib(bib);

function build(pass, tocPages, pdf) {
  L.reset(pass); S.tocPages = tocPages || {}; S.pdf = !!pdf;
  const f = require('./n0.js')(L, D);
  const body = [...f.intro, ...require('./n1.js')(L, D, FIG), ...require('./n2.js')(L, D, FIG), ...require('./n3.js')(L, D, FIG), ...require('./n4.js')(L, D)];
  const refs = [L.hs('Список використаних джерел')];
  [...S.cites.entries()].sort((a, b) => a[1] - b[1]).forEach(([k, n]) => refs.push(L.para(`${n}. ${bib[k]}`, { align: d.AlignmentType.LEFT, firstLine: 709, line: 360, after: 60 })));
  const unused = Object.keys(bib).filter(k => !S.cites.has(k)); if (unused.length && pass === 1) console.log('не цитовано (не потрапить у список):', unused.join(', '));
  const apps = require('./napps.js')(L, D, FIG);
  const toc = [new d.Paragraph({ alignment: d.AlignmentType.CENTER, keepNext: true, pageBreakBefore: true, spacing: { after: 240, line: 360 }, children: [new d.TextRun({ text: 'ЗМІСТ', bold: true, font: FONT, size: BODY })] })];
  S.headings.forEach((h, i) => toc.push(new d.Paragraph({
    spacing: { line: 360, after: 0, before: 0 }, indent: { left: h.level === 1 ? 0 : 400, right: 600 },
    tabStops: [{ type: d.TabStopType.RIGHT, position: TEXT_W, leader: d.LeaderType.DOT }],
    children: [new d.TextRun({ text: h.text, font: FONT, size: 28, bold: h.level === 1 }), new d.TextRun({ text: '\t' + (S.tocPages[i] || ''), font: FONT, size: 28 })] })));
  const heads = S.headings.slice();
  const pn = () => new d.Paragraph({ alignment: d.AlignmentType.RIGHT, children: [new d.TextRun({ children: [d.PageNumber.CURRENT], font: FONT, size: 28 })] });
  // анотація та Abstract — окремі сторінки (hs ставить розрив сторінки); титул без номера
  const doc = new d.Document({
    creator: 'ІНДЗ', title: 'Прогнозування появи нових зв’язків у соціальних мережах на основі графових моделей',
    styles: { default: { document: { run: { font: FONT, size: BODY } } }, paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: BODY, bold: true, color: '000000' }, paragraph: { outlineLevel: 0 } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: BODY, bold: true, color: '000000' }, paragraph: { outlineLevel: 1 } } ] },
    sections: [{ properties: { titlePage: true, page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1701, right: 567, header: 567, footer: 567 } } },
      headers: { default: new d.Header({ children: [pn()] }), first: new d.Header({ children: [new d.Paragraph({ children: [] })] }) },
      children: [...f.title, ...f.abs, ...toc, ...f.abbr, ...body, ...refs, ...apps] }],
  });
  return { doc, heads };
}
const norm = s => s.replace(/\s+/g, ' ').trim();
function pagesOf(docx) {
  const dir = fs.mkdtempSync('/tmp/pdf2'); cp.execSync(`cp ${docx} ${dir}/in.docx && cd ${dir} && soffice --headless --convert-to pdf in.docx >/dev/null 2>&1`);
  const txt = cp.execSync(`pdftotext -layout ${dir}/in.pdf -`, { maxBuffer: 1 << 28 }).toString('utf8'); fs.copyFileSync(dir + '/in.pdf', docx.replace('.docx', '.pdf'));
  return txt.split('\f');
}
function findPages(pages, heads) {
  const res = {}; let from = 1;
  heads.forEach((h, i) => {
    const key = norm(h.key);
    for (let pg = from; pg < pages.length; pg++) {
      const hit = pages[pg].split('\n').some(l => { const t = norm(l); if (/\.{4,}/.test(t)) return false; return key.length > 26 ? t.startsWith(key.slice(0, 26)) : t === key; });
      if (hit) { res[i] = pg + 1; from = pg; break; }
    }
  });
  return res;
}
(async () => {
  const JSZip = require('jszip');
  const fixXml = x => x.replace(/<w:spacing ([^>]*?)\/>/g, (m, at) => (/w:line=/.test(at) && !/w:lineRule=/.test(at)) ? `<w:spacing ${at} w:lineRule="auto"/>` : m);
  const write = async (r, f) => { const zip = await JSZip.loadAsync(await d.Packer.toBuffer(r.doc));
    for (const name of Object.keys(zip.files)) if (/^word\/(document|header\d*|footer\d*|styles)\.xml$/.test(name)) zip.file(name, fixXml(await zip.file(name).async('string')));
    fs.writeFileSync(f, await zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' })); };
  build(1); let r = build(2, {}, true); await write(r, 'pdfmode.docx');
  let tp = findPages(pagesOf('pdfmode.docx'), r.heads);
  for (let it = 0; it < 3; it++) {
    r = build(3 + it, tp, true); await write(r, 'pdfmode.docx'); const pages = pagesOf('pdfmode.docx'); const t2 = findPages(pages, r.heads);
    const diff = Object.keys(t2).filter(k => t2[k] !== tp[k]); tp = t2;
    if (!diff.length) { fs.writeFileSync('pages2.txt', pages.join('\n=====PAGE=====\n')); break; }
  }
  // кінцевий DOCX (формули Word) із тими самими номерами сторінок
  r = build(9, tp, false); await write(r, 'INDZ_Algorithms_FINAL.docx');
  const pages = fs.readFileSync('pages2.txt', 'utf8').split('\n=====PAGE=====\n');
  const keyPage = k => { const i = r.heads.findIndex(h => h.key === k); return tp[i]; };
  const v = keyPage('ВСТУП'), j = keyPage('СПИСОК ВИКОРИСТАНИХ ДЖЕРЕЛ');
  console.log('сторінок усього:', pages.length - 1, '| Вступ:', v, '| Список джерел:', j, '| основний текст (Вступ…Висновки):', j - v, 'стор.');
  const miss = r.heads.filter((h, i) => !tp[i]).map(h => h.key); if (miss.length) console.log('не знайдено:', miss);
  console.log('номери розділів:', r.heads.filter(h => /^РОЗДІЛ|ВИСНОВКИ|ВСТУП/.test(h.key)).map(h => h.key + '→' + tp[r.heads.indexOf(h)]).join('; '));
})().catch(e => { console.error(e); process.exit(1); });
