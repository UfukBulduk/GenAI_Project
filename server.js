const http = require("http");
const fs = require("fs");
const path = require("path");

const PORT = process.env.PORT || 3000;
const PUBLIC_DIR = path.join(__dirname, "public");

function sendJson(res, status, value) {
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
  });
  res.end(JSON.stringify(value));
}

async function fetchJson(url) {
  const response = await fetch(url, {
    headers: { "User-Agent": "TurkeyEarthquakeMonitor/1.0" },
    signal: AbortSignal.timeout(10000),
  });
  if (!response.ok) throw new Error(`${response.status} ${url}`);
  return response.json();
}

function withinTurkey(lat, lon) {
  return lat >= 35.7 && lat <= 42.2 && lon >= 25.5 && lon <= 45.2;
}

function normalizeTurkeyItem(item) {
  const coords = item.geojson?.coordinates;
  if (!coords) return null;
  const lon = Number(coords[0]);
  const lat = Number(coords[1]);
  return {
    id: `tr-${item.earthquake_id || item.date_time + "-" + lat + "-" + lon}`,
    mag: Number(item.mag),
    depth: Number(item.depth),
    lat,
    lon,
    place: item.title || item.location || "Türkiye",
    time: item.created_at ? item.created_at * 1000 : new Date(item.date_time).getTime(),
    source: "Kandilli",
    country: "TR",
  };
}

function normalizeUsgsFeature(feature) {
  const coords = feature.geometry?.coordinates;
  if (!coords) return null;
  const lon = Number(coords[0]);
  const lat = Number(coords[1]);
  const mag = Number(feature.properties?.mag);
  if (!Number.isFinite(mag)) return null;
  return {
    id: `world-${feature.id}`,
    mag,
    depth: Number(coords[2] || 0),
    lat,
    lon,
    place: feature.properties?.place || "Konum bilinmiyor",
    time: Number(feature.properties?.time),
    source: "USGS",
    country: withinTurkey(lat, lon) ? "TR" : "WORLD",
  };
}

function deduplicate(items) {
  const sorted = [...items].sort((a, b) => b.time - a.time);
  const unique = [];
  for (const item of sorted) {
    const duplicate = unique.find((other) =>
      Math.abs(other.lat - item.lat) < 0.12 &&
      Math.abs(other.lon - item.lon) < 0.12 &&
      Math.abs(other.time - item.time) < 30 * 60 * 1000
    );
    if (!duplicate) unique.push(item);
  }
  return unique;
}

async function getEarthquakes() {
  const results = await Promise.allSettled([
    fetchJson("https://api.orhanaydogdu.com.tr/deprem/kandilli/live"),
    fetchJson("https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"),
  ]);

  let turkey = [];
  let world = [];

  if (results[0].status === "fulfilled") {
    const payload = results[0].value;
    const rows = payload.result || payload;
    if (Array.isArray(rows)) turkey = rows.map(normalizeTurkeyItem).filter(Boolean);
  }

  if (results[1].status === "fulfilled") {
    world = (results[1].value.features || [])
      .map(normalizeUsgsFeature)
      .filter(Boolean)
      .filter((item) => item.mag >= 2.5);
  }

  turkey = deduplicate(turkey);
  const all = deduplicate([...turkey, ...world]);

  return {
    updatedAt: new Date().toISOString(),
    sources: {
      kandilli: results[0].status === "fulfilled",
      usgs: results[1].status === "fulfilled",
    },
    total: all.length,
    turkeyCount: all.filter((item) => item.country === "TR").length,
    data: all,
  };
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host}`);

  if (url.pathname === "/api/earthquakes") {
    try {
      sendJson(res, 200, await getEarthquakes());
    } catch (error) {
      sendJson(res, 502, { error: "Canlı deprem akışı alınamadı", detail: error.message });
    }
    return;
  }

  let pathname = url.pathname === "/" ? "/index.html" : url.pathname;
  pathname = path.normalize(pathname).replace(/^(\.\.(\/|\\|$))+/, "");
  const filePath = path.join(PUBLIC_DIR, pathname);

  if (!filePath.startsWith(PUBLIC_DIR)) {
    res.writeHead(403);
    res.end("Forbidden");
    return;
  }

  fs.readFile(filePath, (error, content) => {
    if (error) {
      res.writeHead(error.code === "ENOENT" ? 404 : 500);
      res.end(error.code === "ENOENT" ? "Not found" : "Server error");
      return;
    }
    const types = {
      ".html": "text/html; charset=utf-8",
      ".css": "text/css; charset=utf-8",
      ".js": "text/javascript; charset=utf-8",
      ".svg": "image/svg+xml",
    };
    res.writeHead(200, { "Content-Type": types[path.extname(filePath)] || "application/octet-stream" });
    res.end(content);
  });
});

server.listen(PORT, () => {
  console.log(`Deprem izleme ekranı: http://localhost:${PORT}`);
});
