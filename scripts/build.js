import { build } from "esbuild";
import { mkdirSync, copyFileSync } from "node:fs";
mkdirSync("dist", { recursive: true });
for (const f of ["index.html", "style.css", "icon.svg"])
  copyFileSync("src/" + f, "dist/" + f);
copyFileSync(
  "node_modules/@fontsource-variable/manrope/files/manrope-latin-wght-normal.woff2",
  "dist/sans.woff2",
);
copyFileSync(
  "node_modules/@fontsource/ibm-plex-mono/files/ibm-plex-mono-latin-500-normal.woff2",
  "dist/mono.woff2",
);
await build({
  entryPoints: ["src/app.js"],
  bundle: true,
  minify: true,
  outfile: "dist/app.js",
  format: "esm",
  target: "es2022",
});
