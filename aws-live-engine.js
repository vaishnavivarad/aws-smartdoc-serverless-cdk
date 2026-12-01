const http = require("http");
const https = require("https");
const fs = require("fs");
const path = require("path");

const DEFAULT_LAMBDA_URL = "https://jr4awbjwyt7onjjomf3ggh36h40gewsy.lambda-url.us-east-1.on.aws/";

function forwardToLambda(targetUrl, method, bodyBuffer) {
    return new Promise((resolve, reject) => {
        const parsed = new URL(targetUrl || DEFAULT_LAMBDA_URL);
        const options = {
            hostname: parsed.hostname,
            path: parsed.pathname + parsed.search,
            method: method,
            headers: {
                "Content-Type": "application/json",
                ...(bodyBuffer ? { "Content-Length": bodyBuffer.length } : {})
            }
        };

        const req = https.request(options, (res) => {
            const chunks = [];
            res.on("data", c => chunks.push(c));
            res.on("end", () => {
                const text = Buffer.concat(chunks).toString("utf8");
                resolve({ statusCode: res.statusCode || 200, body: text });
            });
        });

        req.on("error", reject);
        if (bodyBuffer) req.write(bodyBuffer);
        req.end();
    });
}

const server = http.createServer(async (req, res) => {
    res.setHeader("Access-Control-Allow-Origin", "*");
    res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
    res.setHeader("Access-Control-Allow-Headers", "Content-Type, X-Lambda-Url");

    if (req.method === "OPTIONS") {
        res.writeHead(200);
        return res.end("OK");
    }

    // Serve Dashboard UI
    if (req.method === "GET" && (req.url === "/" || req.url === "/dashboard.html")) {
        const htmlPath = path.join(__dirname, "dashboard.html");
        const html = fs.readFileSync(htmlPath, "utf8");
        res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
        return res.end(html);
    }

    // Proxy GET & POST directly to the user's real AWS Lambda Function URL (Zero CORS issues!)
    if (req.url.startsWith("/api/aws-proxy")) {
        const chunks = [];
        req.on("data", c => chunks.push(c));
        req.on("end", async () => {
            try {
                const rawBody = Buffer.concat(chunks);
                const targetUrl = req.headers["x-lambda-url"] || DEFAULT_LAMBDA_URL;
                const lambdaRes = await forwardToLambda(
                    targetUrl,
                    req.method,
                    req.method === "POST" ? rawBody : null
                );
                res.writeHead(lambdaRes.statusCode, { "Content-Type": "application/json; charset=utf-8" });
                res.end(lambdaRes.body);
            } catch (err) {
                res.writeHead(500, { "Content-Type": "application/json" });
                res.end(JSON.stringify({ success: false, error: err.message }));
            }
        });
        return;
    }

    res.writeHead(404);
    res.end("Not found");
});

const PORT = 3000;
server.listen(PORT, () => {
    console.log(`\n==================================================================`);
    console.log(`🚀 AWS Serverless Live Website Portal running on:`);
    console.log(`👉 http://localhost:${PORT}`);
    console.log(`🔗 Connected to AWS Lambda: ${DEFAULT_LAMBDA_URL}`);
    console.log(`==================================================================\n`);
});
