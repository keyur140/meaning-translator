// The Meaning Translator
// Author: KEYUR SHAILESHKUMAR PATEL
// ORCID: https://orcid.org/0009-0008-5261-043X
// Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
//   Science, Brunel University London, UK; (2) Independent researcher
// Conducted independently; not an official Brunel University London project.
// SPDX-License-Identifier: MIT
// Print an HTML file to A4 PDF with the pre-installed Playwright Chromium:
//   node scripts/print_pdf.js /abs/path/in.html out.pdf "footer text"
const { chromium } = require('playwright');
(async () => {
  const [,, inp, out, footer] = process.argv;
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://' + inp, { waitUntil: 'networkidle' });
  await p.pdf({ path: out, format: 'A4', printBackground: true, displayHeaderFooter: true,
    headerTemplate: '<span></span>',
    footerTemplate: `<div style="font-size:7pt;color:#777;width:100%;text-align:center">${footer} · page <span class="pageNumber"></span>/<span class="totalPages"></span></div>`,
    margin: { top: '14mm', bottom: '16mm', left: '13mm', right: '13mm' } });
  await b.close();
})();
