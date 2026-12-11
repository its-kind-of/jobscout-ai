
import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const BASE = path.resolve(
    path.dirname(fileURLToPath(import.meta.url)),
    ".."
);

const OUTPUT = path.join(BASE, "data", "search_results.json");

const queries = [
    {
        "category": "remote",
        "query": "site:jobs.ashbyhq.com (\"AI Engineer\" OR \"AI Developer\") (\"India\" OR \"Worldwide\") remote"
    },
    {
        "category": "remote",
        "query": "site:jobs.lever.co (\"LLM\" OR \"Agentic AI\" OR \"LangGraph\") (\"India\" OR \"Worldwide\" OR \"APAC\") remote"
    },
    {
        "category": "remote",
        "query": "site:job-boards.greenhouse.io (\"AI Engineer\" OR \"Generative AI\") remote India"
    },
    {
        "category": "remote",
        "query": "site:jobs.ashbyhq.com (\"AI Engineer\" OR \"LLM Engineer\") (\"Contract\" OR \"Freelance\") remote India"
    },
    {
        "category": "remote",
        "query": "site:jobs.lever.co (\"AI Engineer\" OR \"AI Automation\") (\"Worldwide\" OR \"Work from anywhere\")"
    },
    {
        "category": "remote",
        "query": "site:jobs.ashbyhq.com (\"RAG\" OR \"AI Agents\" OR \"LangGraph\") \"Remote India\""
    },
    {
        "category": "germany",
        "query": "site:jobs.personio.de (\"AI Engineer\" OR \"KI Entwickler\") (\"RAG\" OR \"LLM\" OR \"Agents\") -senior"
    },
    {
        "category": "germany",
        "query": "site:jobs.ashbyhq.com (\"AI Engineer\" OR \"AI Agent\") (\"Germany\" OR \"Munich\" OR \"Berlin\") -senior"
    },
    {
        "category": "germany",
        "query": "site:job-boards.greenhouse.io (\"AI Engineer\" OR \"LLM Engineer\") Germany -senior -staff"
    }
];

await fs.mkdir(path.dirname(OUTPUT), { recursive: true });
await fs.rm(OUTPUT, { force: true });

const task = await taskSpace("JobScout AI Discovery");
const page = task.page("p1");

const results = [];
const seen = new Set();

const excluded =
    /\bsenior\b|\bsr\b|\bprincipal\b|\blead\b|\bstaff\b|\barchitect\b|\bmanager\b|\bfounding\b|\bdirector\b/i;

const restricted =
    /captcha|unusual traffic|verify you are human|access denied/i;

for (const item of queries) {
    console.log("\nSearching:", item.query);

    const url =
        "https://www.google.com/search?q=" +
        encodeURIComponent(item.query);

    try {
        await page.goto(url);
    } catch (error) {
        if (!error.message.includes("navigation committed")) {
            throw error;
        }
    }

    await page.waitForSelector("body");

    const data = await page.evaluate(() => ({
        title: document.title,
        content: document.body.innerText.slice(0, 1500),

        links: [...document.querySelectorAll("a[href]")]
            .filter(a => a.querySelector("h3"))
            .map(a => ({
                title: a.querySelector("h3").innerText,
                url: a.href
            }))
    }));

    if (restricted.test(data.title + " " + data.content)) {
        throw new Error(
            "Browser access restriction detected. Discovery stopped."
        );
    }

    const candidates = data.links
        .filter(job => !excluded.test(job.title))
        .filter(job => {
            if (seen.has(job.url)) return false;

            seen.add(job.url);
            return true;
        })
        .slice(0, 5);

    results.push({
        category: item.category,
        query: item.query,
        candidates
    });

    console.log("Candidates:", candidates.length);
}

const total = results.reduce(
    (sum, group) => sum + group.candidates.length,
    0
);

await fs.writeFile(
    OUTPUT + ".tmp",
    JSON.stringify(results, null, 2),
    "utf8"
);

await fs.rename(OUTPUT + ".tmp", OUTPUT);

console.log("\nDiscovery completed.");
console.log("Searches:", results.length);
console.log("Candidates:", total);
console.log("Saved:", OUTPUT);

await task.finish({ keep: [] });
