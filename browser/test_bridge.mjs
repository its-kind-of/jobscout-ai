
import path from "node:path";
import { fileURLToPath } from "node:url";

const BASE = path.resolve(
    path.dirname(fileURLToPath(import.meta.url)),
    ".."
);

console.log("Ego Lite bridge working");
console.log("Node version:", process.version);
console.log("Project directory:", BASE);
