import { NextResponse } from "next/server";
import { fetchProxies, validateProxies } from "@/lib/proxies";

const BOT_TOKEN = process.env.TELEGRAM_BOT_TOKEN!;
const CHAT_ID = process.env.TELEGRAM_CHAT_ID!;

async function sendTelegram(message: string) {
  const url = `https://api.telegram.org/bot${BOT_TOKEN}/sendMessage`;
  await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      chat_id: CHAT_ID,
      text: message,
      parse_mode: "HTML",
    }),
  });
}

export async function GET(req: Request) {
  // Vercel cron secret check
  const authHeader = req.headers.get("authorization");
  if (authHeader !== `Bearer ${process.env.CRON_SECRET}`) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  try {
    await sendTelegram("🔄 <b>Proxy fetch started...</b>");

    const all = await fetchProxies();
    await sendTelegram(`📦 <b>Fetched:</b> ${all.length} raw proxies\n⏳ Validating...`);

    const working = await validateProxies(all);

    if (working.length === 0) {
      await sendTelegram("❌ <b>No working proxies found this run.</b>");
      return NextResponse.json({ working: 0 });
    }

    // Telegram message limit 4096 chars — chunks mein bhejo
    const lines = working.map((p, i) => `${i + 1}. <code>${p}</code>`);
    const chunkSize = 50;

    for (let i = 0; i < lines.length; i += chunkSize) {
      const chunk = lines.slice(i, i + chunkSize);
      const header = i === 0
        ? `✅ <b>Working Proxies (${working.length} total)</b>\n\n`
        : `📄 <b>Continued (${i + 1}–${Math.min(i + chunkSize, working.length)})</b>\n\n`;
      await sendTelegram(header + chunk.join("\n"));
    }

    return NextResponse.json({ working: working.length });
  } catch (err: any) {
    await sendTelegram(`💥 <b>Error:</b> ${err.message}`);
    return NextResponse.json({ error: err.message }, { status: 500 });
  }
}
