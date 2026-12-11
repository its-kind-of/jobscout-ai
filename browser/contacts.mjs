
import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const BASE = path.resolve(
    path.dirname(fileURLToPath(import.meta.url)),
    ".."
);

const OUTPUT = path.join(
    BASE, "data", "contact_candidates.json"
);

async function readJSON(filename) {
    const content = await fs.readFile(
        path.join(BASE, filename),
        "utf8"
    );

    return JSON.parse(content.replace(/^\uFEFF/, ""));
}

await fs.rm(OUTPUT, { force: true });

const selected = await readJSON("data/selected_jobs.json");
const profile = await readJSON("config/profile.json");

const limit =
    profile.daily_limits?.networking_companies ?? 3;

const companies =
    selected.networking_companies.slice(0, limit);

const results = [];

const restrictedPattern =
    /unusual traffic|verify you are human|captcha|access denied/i;

if (companies.length > 0) {
    const task = await taskSpace(
        "JobScout AI Contact Research"
    );

    const page = task.page("p1");

    async function navigate(url) {
        try {
            await page.goto(url);
        } catch (error) {
            if (!error.message.includes("navigation committed")) {
                throw error;
            }
        }

        await page.waitForSelector("body");
    }

    async function search(query) {
        console.log("\nSearching:", query);

        await navigate(
            "https://www.google.com/search?q=" +
            encodeURIComponent(query)
        );

        const data = await page.evaluate(() => ({
            title: document.title,
            content: document.body.innerText.slice(0, 2000),

            candidates: [...document.querySelectorAll("a[href]")]
                .filter(a => a.querySelector("h3"))
                .map(a => ({
                    title: a.querySelector("h3").innerText,
                    url: a.href
                }))
                .filter(a => a.url.startsWith("https://"))
                .slice(0, 5)
        }));

        if (
            restrictedPattern.test(
                data.title + " " + data.content
            )
        ) {
            throw new Error(
                "Browser restriction detected. Contact research stopped."
            );
        }

        return data.candidates;
    }

    for (const job of companies) {
        const company = job.company;

        console.log("\n" + "=".repeat(50));
        console.log("Company:", company);
        console.log("=".repeat(50));

        await navigate(job.url);

        const identity = await page.evaluate(() => ({
            title: document.title,
            excerpt: document.body.innerText.slice(0, 3500),

            links: [...document.querySelectorAll("a[href]")]
                .map(a => ({
                    title: a.innerText.trim(),
                    url: a.href
                }))
                .filter(a => a.url.startsWith("https://"))
                .slice(0, 30)
        }));

        if (
            restrictedPattern.test(
                identity.title + " " + identity.excerpt
            )
        ) {
            throw new Error(
                "Browser restriction detected during vacancy inspection."
            );
        }

        const queries = [
            {
                type: "company_identity",
                query: `"${company}" "${job.role}" official website`
            },
            {
                type: "leadership",
                query: `site:linkedin.com/in "${company}" CTO founder CEO`
            },
            {
                type: "recruitment",
                query: `site:linkedin.com/in "${company}" recruiter talent acquisition`
            }
        ];

        const companyResult = {
            company,
            job_url: job.url,
            technical_match: job.technical_match,
            verification_status: "unverified",
            identity,
            searches: []
        };

        for (const item of queries) {
            const candidates = await search(item.query);

            companyResult.searches.push({
                type: item.type,
                query: item.query,
                candidates
            });

            console.log(
                "Candidates found:",
                candidates.length
            );
        }

        results.push(companyResult);
    }

    await task.finish({ keep: [] });
}

await fs.writeFile(
    OUTPUT + ".tmp",
    JSON.stringify(results, null, 2),
    "utf8"
);

await fs.rename(OUTPUT + ".tmp", OUTPUT);

console.log("\nContact research completed.");
console.log("Companies researched:", results.length);
console.log("Results saved:", OUTPUT);
console.log("Groq API calls: 0");
