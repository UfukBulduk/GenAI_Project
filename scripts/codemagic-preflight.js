const fs = require("fs");
const path = require("path");

const workflowPath = path.resolve("codemagic.yaml");
const packagePath = path.resolve("package.json");
const capacitorPath = path.resolve("capacitor.config.json");
const infoPlistPath = path.resolve("ios/App/App/Info.plist");
const workspacePath = path.resolve("ios/App/App.xcworkspace");
const projectPath = path.resolve("ios/App/App.xcodeproj/project.pbxproj");
const schemePath = path.resolve("ios/App/App.xcodeproj/xcshareddata/xcschemes/App.xcscheme");
const entitlementsPath = path.resolve("ios/App/App/App.entitlements");
const appIconPath = path.resolve("ios/App/App/Assets.xcassets/AppIcon.appiconset/AppIcon-512@2x.png");
const buildScriptPath = path.resolve("scripts/build-web.js");
const environmentExamplePath = path.resolve(".codemagic.env.example");

const requiredFiles = [
  workflowPath,
  packagePath,
  capacitorPath,
  infoPlistPath,
  workspacePath,
  projectPath,
  schemePath,
  entitlementsPath,
  appIconPath,
  buildScriptPath,
  environmentExamplePath,
];
const missing = requiredFiles.filter((file) => !fs.existsSync(file));
if (missing.length) {
  throw new Error(`Missing Codemagic preflight files:\n${missing.join("\n")}`);
}

const workflow = fs.readFileSync(workflowPath, "utf8");
const capacitor = JSON.parse(fs.readFileSync(capacitorPath, "utf8"));
const infoPlist = fs.readFileSync(infoPlistPath, "utf8");
const project = fs.readFileSync(projectPath, "utf8");
const scheme = fs.readFileSync(schemePath, "utf8");
const buildScript = fs.readFileSync(buildScriptPath, "utf8");
const environmentExample = fs.readFileSync(environmentExamplePath, "utf8");
const appIcon = fs.readFileSync(appIconPath);

const checks = [
  ["App Store Connect integration", workflow.includes("app_store_connect: genai_appstore")],
  ["earthquake_backend group", workflow.includes("- earthquake_backend")],
  ["ios_appstore group", workflow.includes("- ios_appstore")],
  ["Bundle identifier", capacitor.appId === "com.genai.depremgozlem"],
  ["Bundle identifier in signing workflow", workflow.includes("BUNDLE_ID: com.genai.depremgozlem")],
  ["Bundle identifier in Xcode target", project.includes(`PRODUCT_BUNDLE_IDENTIFIER = ${capacitor.appId};`)],
  ["Workspace and shared App scheme", workflow.includes("XCODE_WORKSPACE: ios/App/App.xcworkspace")
    && workflow.includes("XCODE_SCHEME: App")
    && scheme.includes("BlueprintName=\"App\"")
    && scheme.includes("BlueprintIdentifier=\"504EC3031FED79650016851F\"")],
  ["Unique App Store build numbering", workflow.includes("CURRENT_PROJECT_VERSION=$BUILD_NUMBER")
    && workflow.includes("MARKETING_VERSION=$APP_VERSION")
    && environmentExample.includes("APP_VERSION=1.0")],
  ["HTTPS API URL injection", buildScript.includes("IOS_API_URL")
    && buildScript.includes("runtime-config.js")
    && workflow.includes("IOS_API_URL must start with https://")],
  ["Location permission", infoPlist.includes("NSLocationWhenInUseUsageDescription")],
  ["Production APNs entitlement", fs.readFileSync(entitlementsPath, "utf8").includes("<string>production</string>")],
  ["1024px App Store icon", appIcon.readUInt32BE(16) === 1024 && appIcon.readUInt32BE(20) === 1024],
];

const failed = checks.filter(([, passed]) => !passed);
if (failed.length) {
  throw new Error(`Codemagic preflight failed:\n${failed.map(([name]) => `- ${name}`).join("\n")}`);
}

console.log("Codemagic repository preflight passed.");
console.log("Bundle:", capacitor.appId);
console.log("Workflow: ios-app-store");
