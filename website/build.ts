/** Writes the finished website into ../docs (what GitHub Pages serves). */
import { writeFileSync } from "node:fs";
import { PAGES } from "./pages.js";
import { css } from "./styles.js";

const out = new URL("../../docs/", import.meta.url);
for (const [name, html] of Object.entries(PAGES)) writeFileSync(new URL(name, out), html, "utf-8");
writeFileSync(new URL("style.css", out), css.trimStart(), "utf-8");
console.log("Website written to docs/");
