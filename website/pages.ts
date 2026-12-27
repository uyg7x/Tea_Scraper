/** The three pages, written as TypeScript and turned into HTML by build.ts. */
import { EMAIL, SAMPLES, UPDATED, type Sample } from "./content.js";

const esc = (text: string): string =>
  text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

function layout(title: string, nav: string, body: string): string {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${title}</title>
<meta name="description" content="Shopping prices, jobs, school and business contacts and news, sent to you as a PDF datasheet.">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Outfit:wght@700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap">
<link rel="stylesheet" href="style.css">
<script type="module" src="app.js"></script>
</head>
<body>
<div class="wrap">
<header class="glass bar"><a class="brand" href="index.html"><span class="grad">PJY Org</span></a><nav>${nav}</nav></header>
<main>
${body}
</main>
<footer><p><a href="terms.html">Terms and Conditions</a> · <a href="privacy.html">Privacy Policy</a></p><p>Built by PJY Team</p></footer>
</div>
</body>
</html>
`;
}

function sheet(s: Sample): string {
  const row = (cells: string[]) => `<tr>${cells.map(c => `<td>${esc(c)}</td>`).join("")}</tr>`;
  const hidden = `<tr class="hide" aria-hidden="true">${"<td><i></i></td>".repeat(3)}</tr>`.repeat(3);
  return `<figure class="sheet ${s.tab.toLowerCase()}">
<figcaption>${s.icon} ${s.tab}</figcaption>
<h3>PJY Org: ${esc(s.search)}</h3>
<p class="meta">${s.date}, ${s.count}</p>
<table><thead><tr>${s.heads.map(h => `<th>${h}</th>`).join("")}</tr></thead><tbody>${s.rows.map(row).join("")}${hidden}</tbody></table>
<p class="more">Preview only. The full PDF has all rows and a link for each.</p>
</figure>`;
}

const home = `<section class="glass hero">
<h1><span class="grad">Drink your tea.<br>We will find it out.</span></h1>
<p>Tell us what you need. We collect it from public web pages and send it as a PDF with a <mark>source link for each result</mark>.</p>
<div class="chips">${SAMPLES.map(s => `<span>${s.icon} ${s.tab}</span>`).join("")}</div>
</section>
<section class="glass film" id="video">
<h2>Watch how it works</h2>
<video controls playsinline preload="metadata" poster="video-poster.jpg" src="video.mp4"></video>
</section>
<section class="glass reveal" id="samples">
<h2>What you get</h2>
<p class="lead">Parts of real datasheets. Prices, jobs and news change, so <mark>each one shows its date</mark>.</p>
<div class="sheets">${SAMPLES.map(sheet).join("\n")}</div>
</section>
<section class="glass quote reveal">"One cup of tea. One clear answer."<small>You relax, we do the searching.</small></section>
<section class="glass reveal">
<h2>How it works</h2>
<ol class="steps">
<li><mark>Email us</mark> what you want to find.</li>
<li>We agree on the details with you.</li>
<li>We send your <mark>datasheet as a PDF</mark>.</li>
</ol>
</section>
<section class="glass quote reveal">"Good decisions start with good information."<small>Start yours with a cup of tea.</small></section>
<section class="glass contact reveal" id="contact">
<h2>Contact us</h2>
<p>Tell us your search, for example "teacher jobs in Kolkata".</p>
<p><a href="mailto:${EMAIL}">${EMAIL}</a></p>
<a class="btn" href="mailto:${EMAIL}?subject=${encodeURIComponent("PJY Org: new search")}&amp;body=${encodeURIComponent("What I want to find:\nMy name:\n")}">Email your search</a>
</section>`;

const terms = `<section class="glass legal">
<h1><span class="grad">Terms and Conditions</span></h1>
<p class="meta">Last updated: ${UPDATED}</p>
<h3>The service</h3>
<p>PJY Org searches public web pages for what you ask and sends the results as a PDF datasheet. One datasheet is one search.</p>
<h3>Payment</h3>
<p>The price, payment method, and any refund or cancellation are agreed by email before you pay.</p>
<h3>Accuracy</h3>
<ul>
<li>Results come from public pages. They can be <mark>incomplete, old or wrong</mark>, so open the source link and check.</li>
<li>"Checked" means our basic rules passed. It is not a guarantee.</li>
<li>The number of results differs from search to search. Some shops and sites do not allow automatic visits.</li>
</ul>
<h3>Use of the data</h3>
<ul>
<li>Use contact details for <mark>real enquiries, not bulk messages</mark>.</li>
<li>Follow the law and the terms of the source websites when you use the results.</li>
<li>We are not connected to the shops, companies, schools or news outlets named here or in datasheets.</li>
</ul>
</section>`;

const privacy = `<section class="glass legal">
<h1><span class="grad">Privacy Policy</span></h1>
<p class="meta">Last updated: ${UPDATED}</p>
<h3>What we receive</h3>
<p>When you email us: your name, email address, search request, and what you write to us.</p>
<h3>How we use it</h3>
<p>To make and send your datasheet, reply to you and handle payment. <mark>We do not sell your details.</mark></p>
<h3>Who else processes it</h3>
<p>Your search words may be sent to an AI provider (Groq or Google) and to the websites we search. Email goes through our email provider. The company hosting this website may keep basic visit logs, and fonts load from Google Fonts, which receives your IP address. This website sets no cookies and has no trackers.</p>
<h3>Your choices</h3>
<p>Email us to see, correct or delete your details. An organisation listed in a datasheet can also ask us to leave its details out.</p>
</section>`;

const homeNav = `<a href="#video">Video</a><a href="#samples">Samples</a><a href="#contact">Contact</a>`;
const backNav = `<a href="index.html">Home</a><a href="index.html#contact">Contact</a>`;

export const PAGES: Record<string, string> = {
  "index.html": layout("PJY Org: datasheets by email", homeNav, home),
  "terms.html": layout("PJY Org: Terms and Conditions", backNav, terms),
  "privacy.html": layout("PJY Org: Privacy Policy", backNav, privacy),
};
