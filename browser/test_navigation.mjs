
const task = await taskSpace("JobScout Navigation Test");
const page = task.page("p1");

console.log("Testing browser navigation...");

await page.goto("https://example.com");
await page.waitForSelector("body");

const result = await page.evaluate(() => ({
    title: document.title,
    url: location.href,
    content: document.body.innerText.slice(0, 300)
}));

console.log(JSON.stringify(result, null, 2));

await task.finish({ keep: [] });

console.log("Navigation test successful.");
