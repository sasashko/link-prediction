// Допоміжна бібліотека побудови DOCX (docx-js): абзаци з розміткою, формули, таблиці, рисунки, посилання.
const fs = require('fs');
const d = require('docx');
const {
  Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle, AlignmentType,
  ImageRun, TabStopType, HeadingLevel, Math: DMath, MathRun, MathFraction, MathSum, MathSubScript,
  MathSuperScript, MathRoundBrackets, MathSquareBrackets, MathCurlyBrackets, PageBreak, VerticalAlign,
} = d;

const FONT = 'Times New Roman';
const BODY = 28;        // 14 pt
const SMALL = 24;       // 12 pt (підписи)
const TBL = 21;         // 10,5 pt (таблиці)
const TEXT_W = 9638;    // ширина тексту, twips (A4, поля 30/10 мм)

const S = { an: 0, ln: 0, pdf: false, pass: 1, labels: {}, prev: {}, cites: new Map(), chap: '', tn: 0, fn: 0, bib: {}, headings: [], tocPages: {} };

function reset(pass) {
  S.pass = pass; S.prev = S.labels; S.labels = {}; S.cites = new Map(); S.chap = ''; S.tn = 0; S.fn = 0; S.an = 0; S.ln = 0; S.headings = [];
}
function setBib(b) { S.bib = b; }

// ---------- inline-розмітка ----------
function citeText(keys) {
  const nums = keys.map(k => {
    if (!S.bib[k]) throw new Error('Невідоме джерело: ' + k);
    if (!S.cites.has(k)) S.cites.set(k, S.cites.size + 1);
    return S.cites.get(k);
  }).sort((a, b) => a - b);
  // згортання послідовних номерів: 3-5
  const out = []; let i = 0;
  while (i < nums.length) {
    let j = i; while (j + 1 < nums.length && nums[j + 1] === nums[j] + 1) j++;
    out.push(j - i >= 2 ? `${nums[i]}–${nums[j]}` : nums.slice(i, j + 1).join(', '));
    i = j + 1;
  }
  return '[' + out.join(', ') + ']';
}
function refText(kind, key) {
  const l = S.prev[kind + ':' + key];
  return l ? l : '??';
}
function runs(text, base = {}, size = BODY) {
  const out = []; let buf = ''; let i = 0;
  const push = (t, extra = {}) => out.push(new TextRun({ text: t, font: FONT, size, ...base, ...extra }));
  const flush = () => { if (buf) { push(buf); buf = ''; } };
  while (i < text.length) {
    if (text.startsWith('**', i) && text.indexOf('**', i + 2) < 0) { buf += text[i]; i++; }
    else if (text[i] === '*' && !text.startsWith('**', i) && text.indexOf('*', i + 1) < 0) { buf += text[i]; i++; }
    else if (text.startsWith('**', i)) {
      const e = text.indexOf('**', i + 2); flush();
      out.push(...runs(text.slice(i + 2, e), { ...base, bold: true }, size)); i = e + 2;
    } else if (text[i] === '*') {
      const e = text.indexOf('*', i + 1); flush();
      out.push(...runs(text.slice(i + 1, e), { ...base, italics: true }, size)); i = e + 1;
    } else if (text.startsWith('_{', i)) {
      const e = text.indexOf('}', i); flush();
      out.push(...runs(text.slice(i + 2, e), { ...base, subScript: true }, size)); i = e + 1;
    } else if (text.startsWith('^{', i)) {
      const e = text.indexOf('}', i); flush();
      out.push(...runs(text.slice(i + 2, e), { ...base, superScript: true }, size)); i = e + 1;
    } else if (text.startsWith('[@', i)) {
      const e = text.indexOf(']', i); flush();
      push(citeText(text.slice(i + 2, e).split(',').map(s => s.trim()))); i = e + 1;
    } else if (text.startsWith('{T:', i) || text.startsWith('{F:', i) || text.startsWith('{A:', i) || text.startsWith('{L:', i)) {
      const e = text.indexOf('}', i); flush();
      const kind = text[i + 1]; const key = text.slice(i + 3, e);
      push(({ T: 'табл. ', F: 'рис. ', A: 'алгоритм ', L: 'лістинг ' })[kind] + refText(kind, key)); i = e + 1;
    } else { buf += text[i]; i++; }
  }
  flush();
  return out;
}

// ---------- абзаци ----------
const para = (text, o = {}) => new Paragraph({
  alignment: o.align || AlignmentType.JUSTIFIED,
  spacing: { line: o.line || 360, before: o.before || 0, after: o.after || 0 },
  indent: o.noIndent ? undefined : { firstLine: o.firstLine === undefined ? 709 : o.firstLine, left: o.left || 0 },
  keepNext: o.keepNext, keepLines: o.keepLines,
  children: runs(text, o.run || {}, o.size || BODY),
});
const p = (t, o) => para(t, o);
const pc = (t, o) => para(t, { align: AlignmentType.CENTER, noIndent: true, ...o });

function hs(title, { pageBreak = true, toc = true } = {}) {
  S.chap = ''; S.tn = 0; S.fn = 0; S.an = 0; S.ln = 0; resetFormulas();
  if (toc) S.headings.push({ level: 1, text: title.toUpperCase(), key: title.toUpperCase() });
  return new Paragraph({
    heading: HeadingLevel.HEADING_1, alignment: AlignmentType.CENTER, pageBreakBefore: pageBreak, keepNext: true,
    spacing: { before: 0, after: 360, line: 360 },
    children: [new TextRun({ text: title.toUpperCase(), bold: true, font: FONT, size: BODY })],
  });
}
// «РОЗДІЛ N» + назва з нового рядка; label — номер розділу або літера додатка
function hc(word, label, title) {
  S.chap = label; S.tn = 0; S.fn = 0; S.an = 0; S.ln = 0; resetFormulas();
  const head = word + ' ' + label;
  S.headings.push({ level: 1, text: head + '. ' + title.toUpperCase(), key: head });
  return new Paragraph({
    heading: HeadingLevel.HEADING_1, alignment: AlignmentType.CENTER, pageBreakBefore: true, keepNext: true,
    spacing: { before: 0, after: 360, line: 360 },
    children: [new TextRun({ text: head, bold: true, font: FONT, size: BODY }), new TextRun({ text: title.toUpperCase(), bold: true, font: FONT, size: BODY, break: 1 })],
  });
}
const h1 = hs;
function h2(title) {
  S.headings.push({ level: 2, text: title, key: title });
  return new Paragraph({
    heading: HeadingLevel.HEADING_2, alignment: AlignmentType.LEFT, keepNext: true,
    spacing: { before: 280, after: 160, line: 360 }, indent: { firstLine: 709 },
    children: [new TextRun({ text: title, bold: true, font: FONT, size: BODY })],
  });
}
function h3(title) {
  return new Paragraph({
    alignment: AlignmentType.LEFT, keepNext: true, spacing: { before: 200, after: 100, line: 360 }, indent: { firstLine: 709 },
    children: [new TextRun({ text: title, bold: true, italics: true, font: FONT, size: BODY })],
  });
}

// ---------- формули ----------
const mr = (s, o = {}) => new MathRun(s);
const msub = (b, s) => new MathSubScript({ children: [mr(b)], subScript: Array.isArray(s) ? s : [mr(s)] });
const msup = (b, s) => new MathSuperScript({ children: Array.isArray(b) ? b : [mr(b)], superScript: Array.isArray(s) ? s : [mr(s)] });
const mfrac = (n, dn) => new MathFraction({ numerator: n, denominator: dn });
const msum = (lo, hi, body) => new MathSum({ children: body, subScript: lo, superScript: hi });
const mpar = c => new MathRoundBrackets({ children: c });
const msq = c => new MathSquareBrackets({ children: c });
const mcur = c => new MathCurlyBrackets({ children: c });
let formulaN = 0;
function texImage(tex) {
  const cp = require('child_process'); const crypto = require('crypto');
  const h = crypto.createHash('md5').update(tex).digest('hex').slice(0, 10); const f = '/tmp/tex_' + h + '.png';
  if (!fs.existsSync(f)) {
    fs.writeFileSync('/tmp/tex_' + h + '.txt', tex);
    cp.execSync(`python3 -c "import matplotlib;matplotlib.use('Agg');matplotlib.rcParams['mathtext.fontset']='stix';import matplotlib.pyplot as plt;t=open('/tmp/tex_${h}.txt',encoding='utf8').read();fig=plt.figure(figsize=(0.1,0.1));fig.text(0,0,'$'+t+'$',fontsize=15,family='STIXGeneral');fig.savefig('${f}',dpi=300,bbox_inches='tight',pad_inches=0.04,transparent=False,facecolor='white')"`);
  }
  const [w, h2] = pngSize(f); const scale = 0.0715; // px (300dpi) -> px@96dpi
  return new ImageRun({ type: 'png', data: fs.readFileSync(f), transformation: { width: Math.round(w * 96 / 300), height: Math.round(h2 * 96 / 300) }, altText: { title: 'формула', description: tex, name: 'f' + h } });
}
function formula(children, key, tex) {
  const num = `${S.chap}.${++formulaN}`;
  S.labels['E:' + key] = num;
  return new Paragraph({
    alignment: AlignmentType.LEFT, spacing: { line: 360, lineRule: 'auto', before: 120, after: 120 },
    tabStops: [{ type: TabStopType.CENTER, position: TEXT_W / 2 }, { type: TabStopType.RIGHT, position: TEXT_W }],
    keepLines: true,
    children: [new TextRun({ text: '\t', font: FONT, size: BODY }), S.pdf && tex ? texImage(tex) : new DMath({ children }), new TextRun({ text: `\t(${num})`, font: FONT, size: BODY })],
  });
}
function resetFormulas() { formulaN = 0; }
const eq = key => '(' + (S.prev['E:' + key] || '??') + ')';

// ---------- таблиці ----------
const cell = (text, w, o = {}) => new TableCell({
  width: { size: w, type: WidthType.DXA },
  verticalAlign: VerticalAlign.CENTER,
  shading: o.fill ? { type: ShadingType.CLEAR, fill: o.fill, color: 'auto' } : undefined,
  margins: { top: 40, bottom: 40, left: 70, right: 70 },
  borders: ['top', 'bottom', 'left', 'right'].reduce((a, s) => ({ ...a, [s]: { style: BorderStyle.SINGLE, size: 4, color: '808080' } }), {}),
  columnSpan: o.span,
  children: [new Paragraph({
    alignment: o.align || AlignmentType.CENTER, spacing: { line: 240 }, keepNext: o.keepNext,
    children: runs(String(text), o.bold ? { bold: true } : {}, o.size || TBL),
  })],
});
function table(key, caption, header, rows, widthsRel, o = {}) {
  S.tn++;
  const label = `${S.chap}.${S.tn}`;
  S.labels['T:' + key] = label;
  const tot = widthsRel.reduce((a, b) => a + b, 0);
  const widths = widthsRel.map(w => Math.round(w / tot * TEXT_W));
  widths[widths.length - 1] += TEXT_W - widths.reduce((a, b) => a + b, 0);
  const left = new Set(o.leftCols || [0]);
  const sz = o.size || 22;
  const mk = (t, w, bold, al, kn) => new TableCell({
    width: { size: w, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
    shading: { type: ShadingType.CLEAR, fill: 'FFFFFF', color: 'auto' }, margins: { top: 30, bottom: 30, left: 70, right: 70 },
    borders: ['top', 'bottom', 'left', 'right'].reduce((a, sd) => ({ ...a, [sd]: { style: BorderStyle.SINGLE, size: 4, color: '808080' } }), {}),
    children: [new Paragraph({ alignment: al, keepNext: kn, spacing: { line: 240 }, children: runs(String(t), { bold, color: '000000' }, sz) })],
  });
  const hdrRows = (Array.isArray(header[0]) ? header : [header]);
  const trs = hdrRows.map(h => new TableRow({ tableHeader: true, cantSplit: true, children: h.map((t, i) => mk(t, widths[i], true, AlignmentType.CENTER, true)) }));
  rows.forEach((r, ri) => trs.push(new TableRow({ cantSplit: true, children: r.map((t, i) => mk(t, widths[i], !!(o.boldFirstCol && i === 0), left.has(i) ? AlignmentType.LEFT : AlignmentType.CENTER, ri < rows.length - 1)) })));
  const cap = new Paragraph({ alignment: AlignmentType.LEFT, keepNext: true, spacing: { before: 160, after: 80, line: 276 }, children: runs(`Таблиця ${label} – ${caption}`, {}, 28) });
  const out = [cap, new Table({ width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: widths, rows: trs })];
  if (o.note) out.push(new Paragraph({ spacing: { before: 60, after: 160, line: 252 }, children: runs(o.note, {}, 22) }));
  else out.push(new Paragraph({ spacing: { after: 120, line: 120 }, children: [] }));
  return out;
}

// ---------- алгоритми (псевдокод) і лістинги
function algo(key, title, lines) {
  S.an++; const label = `${S.chap}.${S.an}`; S.labels['A:' + key] = label;
  const out = [new Paragraph({ alignment: AlignmentType.LEFT, keepNext: true, spacing: { before: 160, after: 60, line: 276 }, children: runs(`**Алгоритм ${label}.** ${title}`, {}, 26) })];
  lines.forEach((ln, i) => {
    const ind = ln[0], text = ln[1]; const left = 520 + ind * 360;
    out.push(new Paragraph({
      spacing: { line: 252, before: 0, after: 0 }, keepNext: i < lines.length - 1, keepLines: true,
      indent: { left, hanging: left }, tabStops: [{ type: TabStopType.LEFT, position: left }],
      border: { top: i === 0 ? { style: BorderStyle.SINGLE, size: 6, color: '000000', space: 2 } : undefined, bottom: i === lines.length - 1 ? { style: BorderStyle.SINGLE, size: 6, color: '000000', space: 2 } : undefined },
      children: [new TextRun({ text: String(i + 1) + '\t', font: FONT, size: 24 }), ...runs(text, {}, 24)],
    }));
  });
  out.push(new Paragraph({ spacing: { after: 120, line: 120 }, children: [] }));
  return out;
}
function listing(key, caption, text) {
  S.ln++; const label = `${S.chap}.${S.ln}`; S.labels['L:' + key] = label;
  const out = [new Paragraph({ alignment: AlignmentType.LEFT, keepNext: true, spacing: { before: 160, after: 60, line: 276 }, children: runs(`Лістинг ${label}. ${caption}`, {}, 26) })];
  text.split('\n').forEach(line => out.push(new Paragraph({ spacing: { line: 240 }, keepLines: true,
    border: {}, children: [new TextRun({ text: line === '' ? ' ' : line, font: 'Courier New', size: 20 })] })));
  out.push(new Paragraph({ spacing: { after: 120, line: 120 }, children: [] }));
  return out;
}

// ---------- рисунки ----------
function pngSize(file) { const b = fs.readFileSync(file); return [b.readUInt32BE(16), b.readUInt32BE(20)]; }
function figure(key, caption, file, widthCm = 16) {
  S.fn++;
  const label = `${S.chap}.${S.fn}`;
  S.labels['F:' + key] = label;
  const [w, h] = pngSize(file);
  const wpx = Math.round(widthCm * 37.795), hpx = Math.round(wpx * h / w);
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 160, after: 60 },
      children: [new ImageRun({ type: 'png', data: fs.readFileSync(file), transformation: { width: wpx, height: hpx },
        altText: { title: `Рис. ${label}`, description: caption, name: `fig${label}` } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 40, after: 200, line: 276 }, children: runs(`Рис. ${label}. ${caption}`, {}, 28) }),
  ];
}

// ---------- код ----------
function code(text) {
  return text.split('\n').map(line => new Paragraph({
    spacing: { line: 240 }, shading: { type: ShadingType.CLEAR, fill: 'F2F2F2', color: 'auto' },
    children: [new TextRun({ text: line === '' ? ' ' : line, font: 'Courier New', size: 18 })],
  }));
}

module.exports = { hs, hc, algo, listing, d, S, reset, setBib, runs, para, p, pc, h1, h2, h3, mr, msub, msup, mfrac, msum, mpar, msq, mcur, formula, resetFormulas, eq,
  table, figure, code, FONT, BODY, SMALL, TEXT_W, citeText };
