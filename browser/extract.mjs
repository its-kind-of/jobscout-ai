
import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const BASE = path.resolve(
    path.dirname(fileURLToPath(import.meta.url)),
    ".."
);

const INPUT = path.join(BASE, "data", "search_results.json");
const OUTPUT = path.join(BASE, "data", "job_descriptions.json");
const PROFILE = path.join(BASE, "config", "profile.json");

async function readJSON(filename) {
    const content = await fs.readFile(filename, "utf8");
    return JSON.parse(content.replace(/^\uFEFF/, ""));
}

await fs.rm(OUTPUT, { force: true });

const searchResults = await readJSON(INPUT);
const profile = await readJSON(PROFILE);

const MAX_PER_CATEGORY =
    profile.daily_limits?.max_candidates_per_category ?? 10;

const excluded =
    /\bsenior\b|\bsr\b|\bstaff\b|\bprincipal\b|\blead\b|\barchitect\b|\bintern\b|internship|working student|werkstudent|talent community|co-founder|founding engineer|head of|\bmanager\b|\bdirector\b/i;

const strongMatch =
    /agentic|ai agents?|rag|retrieval|langgraph|langchain|llm|generative ai|genai/i;

const generalMatch =
    /ai engineer|ai developer|applied ai|ai automation|ai integration/i;

const restricted =
    /captcha|verify you are human|access denied|unusual traffic/i;

const unavailable =
    /404 error|this URL does not exist|job posting you're looking for might have closed|job is no longer available|position has been filled|job not found|page not found/i;

function normalizeJobURL(rawURL) {
    try {
        const url = new URL(rawURL);
        const host = url.hostname.toLowerCase();

        if (url.protocol !== "https:") return null;

        const valid =
            (
                host === "jobs.ashbyhq.com" &&
                /^\/[^/]+\/[a-f0-9-]{36}/i.test(url.pathname)
            ) ||
            (
                host === "jobs.lever.co" &&
                /^\/[^/]+\/[a-f0-9-]{36}/i.test(url.pathname)
            ) ||
            (
                host === "job-boards.greenhouse.io" &&
                /^\/[^/]+\/jobs\/\d+/i.test(url.pathname)
            ) ||
            (
                host.endsWith(".jobs.personio.de") &&
                /^\/job\/\d+/i.test(url.pathname)
            );

        if (!valid) return null;

        url.search = "";
        url.hash = "";

        url.pathname = url.pathname
            .replace(/\/apply\/?$/, "")
            .replace(/\/$/, "");

        return url.href;

    } catch {
        return null;
    }
}

const seen = new Set();
const candidates = [];

for (const group of searchResults) {
    for (const job of group.candidates) {
        const url = normalizeJobURL(job.url);

        if (!url) continue;
        if (excluded.test(job.title)) continue;
        if (seen.has(url)) continue;

        let score = 0;

        if (strongMatch.test(job.title)) score += 50;
        if (generalMatch.test(job.title)) score += 30;
        if (/junior|associate/i.test(job.title)) score += 20;

        if (score === 0) continue;

        seen.add(url);

        candidates.push({
            ...job,
            url,
            category: group.category,
            discovery_score: score
        });
    }
}

const selected = ["remote", "germany"].flatMap(category =>
    candidates
        .filter(job => job.category === category)
        .sort((a, b) => b.discovery_score - a.discovery_score)
        .slice(0, MAX_PER_CATEGORY)
);

console.log("Valid candidates:", candidates.length);
console.log("Selected for extraction:", selected.length);

const results = [];

if (selected.length > 0) {
    const task = await taskSpace("JobScout AI Extraction");
    const page = task.page("p1");

    for (const job of selected) {
        console.log("\nInspecting:", job.title);

        try {
            await page.goto(job.url);
        } catch (error) {
            if (!error.message.includes("navigation committed")) {
                throw error;
            }
        }

        await page.waitForSelector("body");

        const data = await page.evaluate(() => ({
            title: document.title,
            url: location.href,
            description: (
                document.querySelector("main")?.innerText ||
                document.body.innerText
            ).trim()
        }));

        if (
            restricted.test(
                data.title + " " + data.description.slice(0, 500)
            )
        ) {
            throw new Error(
                "Browser access restriction detected. Extraction stopped."
            );
        }

        if (unavailable.test(data.title + " " + data.description)) {
            console.log("Vacancy unavailable.");
            continue;
        }

        if (data.description.length < 500) {
            console.log("Insufficient job description.");
            continue;
        }

        results.push({
            ...job,
            final_url: data.url,
            page_title: data.title,
            description: data.description.slice(0, 16000),
            extracted_at: new Date().toISOString()
        });

        console.log(
            "Extracted characters:",
            data.description.length
        );
    }

    await task.finish({ keep: [] });
}

await fs.writeFile(
    OUTPUT + ".tmp",
    JSON.stringify(results, null, 2),
    "utf8"
);

await fs.rename(OUTPUT + ".tmp", OUTPUT);

console.log("\nExtraction completed.");
console.log("Jobs extracted:", results.length);
console.log("Saved:", OUTPUT);
