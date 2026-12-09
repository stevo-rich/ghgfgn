// GET /api/whoami — reports how your exit connection "reads" to us:
// public IP, geolocation (from Vercel's edge), and whether it matches
// the target: Boise, Idaho, USA. Used to verify a Boise proxy exit.
export default function handler(req, res) {
  const h = req.headers || {};
  const fwd = String(h["x-forwarded-for"] || "");
  const ip =
    fwd.split(",")[0].trim() ||
    (req.socket && req.socket.remoteAddress) ||
    "unknown";

  const city = h["x-vercel-ip-city"]
    ? decodeURIComponent(String(h["x-vercel-ip-city"]))
    : null;
  const region = h["x-vercel-ip-region"] || null;
  const country = h["x-vercel-ip-country"] || null;
  const latitude = h["x-vercel-ip-latitude"] || null;
  const longitude = h["x-vercel-ip-longitude"] || null;
  const timezone = h["x-vercel-ip-timezone"] || null;

  const target = {
    label: "Boise, Idaho, USA",
    city: "Boise",
    region: "ID",
    country: "US",
  };
  const reads_as_target =
    country === "US" &&
    region === "ID" &&
    !!city &&
    city.toLowerCase().includes("boise");

  res.setHeader("Cache-Control", "no-store");
  res.status(200).json({
    ip,
    city,
    region,
    country,
    latitude,
    longitude,
    timezone,
    target,
    reads_as_target,
    checked_at: new Date().toISOString(),
  });
}
