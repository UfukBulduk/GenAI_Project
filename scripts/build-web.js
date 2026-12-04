const fs = require("fs");
const path = require("path");

const source = path.resolve("public");
const destination = path.resolve("dist");

fs.rmSync(destination, { recursive: true, force: true });
fs.cpSync(source, destination, { recursive: true });

const apiUrl = process.env.IOS_API_URL?.trim();
if (apiUrl) {
  if (!/^https:\/\//i.test(apiUrl)) {
    throw new Error("IOS_API_URL must use HTTPS for App Store builds.");
  }
  const configPath = path.join(destination, "runtime-config.js");
  fs.writeFileSync(
    configPath,
    `window.__EARTHQUAKE_API_BASE_URL__=${JSON.stringify(apiUrl.replace(/\/$/, ""))};\n`,
  );
  const indexPath = path.join(destination, "index.html");
  let index = fs.readFileSync(indexPath, "utf8");
  index = index.replace(
    "</head>",
    '    <script src="/runtime-config.js"></script>\n  </head>',
  );
  fs.writeFileSync(indexPath, index);
}
