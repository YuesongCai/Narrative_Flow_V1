// Platform-agnostic HTTP layer.
//
// Web/Next.js uses global `fetch`. To port to WeChat 小程序, swap in an
// adapter that calls `wx.request`. To port to React Native, the global
// `fetch` already works. Implement `HttpAdapter` per platform — every
// piece of business logic in `api.ts` flows through this.

export interface HttpRequest {
  method?: "GET" | "POST" | "DELETE" | "PUT" | "PATCH";
  path: string;
  query?: Record<string, string | number | undefined>;
  body?: unknown;
  headers?: Record<string, string>;
}

export interface HttpAdapter {
  request<T>(req: HttpRequest): Promise<T>;
}

function buildUrl(base: string, path: string, query?: HttpRequest["query"]): string {
  const url = new URL(path.startsWith("/") ? path : `/${path}`, base);
  if (query) {
    for (const [k, v] of Object.entries(query)) {
      if (v === undefined || v === null) continue;
      url.searchParams.set(k, String(v));
    }
  }
  return url.toString();
}

export class FetchHttpAdapter implements HttpAdapter {
  constructor(private baseUrl: string) {}

  async request<T>(req: HttpRequest): Promise<T> {
    const url = buildUrl(this.baseUrl, req.path, req.query);
    const init: RequestInit = {
      method: req.method ?? "GET",
      headers: {
        "Content-Type": "application/json",
        ...(req.headers ?? {}),
      },
      cache: "no-store",
    };
    if (req.body !== undefined) {
      init.body = JSON.stringify(req.body);
    }
    const res = await fetch(url, init);
    if (!res.ok) {
      const text = await res.text().catch(() => "");
      throw new Error(`HTTP ${res.status} ${res.statusText}: ${text.slice(0, 240)}`);
    }
    if (res.status === 204) return undefined as T;
    return (await res.json()) as T;
  }
}
