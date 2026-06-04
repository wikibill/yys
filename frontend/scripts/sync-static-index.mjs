import { copyFileSync, existsSync } from "node:fs";
import { resolve } from "node:path";

const appIndex = resolve("../cbg_reader/static/app/index.html");
const fallbackIndex = resolve("../cbg_reader/static/index.html");

if (!existsSync(appIndex)) {
  throw new Error(`Built app index not found: ${appIndex}`);
}

copyFileSync(appIndex, fallbackIndex);
console.log(`Synced ${fallbackIndex}`);
