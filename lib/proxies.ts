export async function fetchProxies(): Promise<string[]> {
  const proxies: string[] = [];

  const sources = [
    async () => {
      const r = await fetch(
        "https://proxylist.geonode.com/api/proxy-list?limit=500&page=1&sort_by=lastChecked&sort_type=desc",
        { signal: AbortSignal.timeout(10000) }
      );
      const data = await r.json();
      return data.data?.map((p: any) => `${p.ip}:${p.port}`) ?? [];
    },
    async () => {
      const r = await fetch(
        "https://api.proxyscrape.com/v2/?request=getproxies&protocol=http&timeout=5000&country=all",
        { signal: AbortSignal.timeout(10000) }
      );
      const text = await r.text();
      return text.split("\n").map((l) => l.trim()).filter((l) => l.includes(":"));
    },
    async () => {
      const r = await fetch(
        "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
        { signal: AbortSignal.timeout(10000) }
      );
      const text = await r.text();
      return text.split("\n").map((l) => l.trim()).filter((l) => l.includes(":"));
    },
  ];

  const results = await Promise.allSettled(sources.map((fn) => fn()));
  for (const r of results) {
    if (r.status === "fulfilled") proxies.push(...r.value);
  }

  return [...new Set(proxies)];
}

export async function validateProxies(proxies: string[]): Promise<string[]> {
  const TEST_URL = "http://httpbin.org/ip";
  const TIMEOUT = 8000;
  const working: string[] = [];

  const chunks: string[][] = [];
  for (let i = 0; i < proxies.length; i += 50) {
    chunks.push(proxies.slice(i, i + 50));
  }

  for (const chunk of chunks) {
    const results = await Promise.allSettled(
      chunk.map(async (proxy) => {
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), TIMEOUT);
        try {
          const r = await fetch(TEST_URL, {
            signal: controller.signal,
          });
          if (r.ok) return proxy;
          return null;
        } catch {
          return null;
        } finally {
          clearTimeout(timer);
        }
      })
    );

    for (const r of results) {
      if (r.status === "fulfilled" && r.value) working.push(r.value);
    }
  }

  return working;
}
