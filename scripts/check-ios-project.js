const fs = require("fs");
const path = require("path");

const infoPath = path.resolve("ios/App/App/Info.plist");
if (!fs.existsSync(infoPath)) {
  throw new Error("iOS project not found. Run npm run sync:ios on macOS or through macOS CI.");
}

console.log(`iOS project ready: ${infoPath}`);
