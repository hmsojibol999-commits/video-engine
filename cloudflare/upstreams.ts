// Allowlist for the MCP gateway (upstream_list / upstream_call). The caller passes only a name, never a URL.
// Entry: name, url (https only), keyEnv = Worker secret holding an API key (optional), header = header name for that key
// (default: Authorization: Bearer). Add a server only after it is tested (task 21).
import type { Upstream } from "../src/gateway.js";

export const UPSTREAMS: Upstream[] = [
  // Tested 2026-12-16 from a GitHub runner: no key needed; a search returns 20 results (~30k chars), 4 fit in the trim.
  // Not tested from the deployed Worker yet.
  { name: "cf-docs", url: "https://docs.mcp.cloudflare.com/mcp" },
];
