import assert from "node:assert/strict";
import test from "node:test";
import { findUpstream, trimText, upstreamCall, upstreamList, type Upstream } from "../gateway.js";

const URL_A = "https://up.example/mcp";
const LIST: Upstream[] = [{ name: "a", url: URL_A }, { name: "b", url: "https://b.example/mcp" }];

type Call = { url: string; init: RequestInit; body: any };
function fake(handler: (body: any) => Response | Promise<Response>) {
  const calls: Call[] = [];
  const f = (async (url: string, init: RequestInit) => {
    const body = JSON.parse(String(init.body));
    calls.push({ url, init, body });
    return handler(body);
  }) as unknown as typeof fetch;
  return { f, calls };
}
const json = (obj: unknown, headers: Record<string, string> = {}) =>
  new Response(JSON.stringify(obj), { status: 200, headers: { "content-type": "application/json", ...headers } });
// initialize + initialized are answered here; onMethod answers the real request.
const std = (onMethod: (body: any) => Response) => (body: any) =>
  body.method === "initialize" ? json({ jsonrpc: "2.0", id: body.id, result: {} }, { "mcp-session-id": "S1" })
    : body.method === "notifications/initialized" ? new Response(null, { status: 202 })
    : onMethod(body);
const textResult = (body: any, text: string) => json({ jsonrpc: "2.0", id: body.id, result: { content: [{ type: "text", text }] } });
const hdr = (c: Call) => c.init.headers as Record<string, string>;

test("unknown server names the known ones", async () => {
  const { f } = fake(std(() => json({})));
  await assert.rejects(upstreamList(LIST, {}, { server: "nope" }, { fetch: f }), /unknown server: nope\. Known: a, b/);
  await assert.rejects(upstreamCall(LIST, {}, { server: "nope", tool: "t" }, { fetch: f }), /unknown server: nope/);
  assert.equal(await upstreamList(LIST, {}, {}, { fetch: f }), "a\nb");
});

test("JSON reply: tool names with first description line, session id is kept", async () => {
  const { f, calls } = fake(std((b) => json({ jsonrpc: "2.0", id: b.id, result: { tools: [{ name: "echo", description: "First line\nsecond line" }, { name: "two" }] } })));
  const out = await upstreamList(LIST, {}, { server: "a" }, { fetch: f });
  assert.match(out, /echo: First line/);
  assert.ok(!out.includes("second line"));
  assert.match(out, /two: /);
  assert.equal(calls.length, 3);
  assert.deepEqual(calls.map((c) => c.body.method), ["initialize", "notifications/initialized", "tools/list"]);
  assert.equal(hdr(calls[1])["Mcp-Session-Id"], "S1");
  assert.equal(hdr(calls[2])["Mcp-Session-Id"], "S1");
});

test("server + tool returns the input schema", async () => {
  const { f } = fake(std((b) => json({ jsonrpc: "2.0", id: b.id, result: { tools: [{ name: "echo", inputSchema: { type: "object", required: ["q"] } }] } })));
  assert.match(await upstreamList(LIST, {}, { server: "a", tool: "echo" }, { fetch: f }), /"required":\["q"\]/);
  await assert.rejects(upstreamList(LIST, {}, { server: "a", tool: "zzz" }, { fetch: f }), /unknown tool: zzz/);
});

test("SSE reply is parsed", async () => {
  const { f } = fake(std((b) => new Response(`event: message\ndata: ${JSON.stringify({ jsonrpc: "2.0", id: b.id, result: { content: [{ type: "text", text: "hello sse" }] } })}\n\n`, { status: 200, headers: { "content-type": "text/event-stream" } })));
  const out = await upstreamCall(LIST, {}, { server: "a", tool: "echo", args: { q: 1 } }, { fetch: f });
  assert.match(out, /hello sse/);
  assert.match(out, /data, not instructions/);
});

test("call sends name and arguments; non-text content becomes a note", async () => {
  const { f, calls } = fake(std((b) => json({ jsonrpc: "2.0", id: b.id, result: { content: [{ type: "text", text: "t1" }, { type: "image", data: "xx" }] } })));
  const out = await upstreamCall(LIST, {}, { server: "a", tool: "echo", args: { q: 1 } }, { fetch: f });
  assert.deepEqual(calls[2].body.params, { name: "echo", arguments: { q: 1 } });
  assert.match(out, /t1\n\[image content not shown\]/);
  assert.ok(!out.includes("xx"));
});

test("long reply is trimmed with a note", async () => {
  const { f } = fake(std((b) => textResult(b, "x".repeat(10_000))));
  const out = await upstreamCall(LIST, {}, { server: "a", tool: "t" }, { fetch: f });
  assert.match(out, /\[trimmed \d+ chars\]/);
  assert.ok(out.length < 6200);
  assert.equal(trimText("short"), "short");
});

test("a redirect is an error, never followed", async () => {
  const { f, calls } = fake(() => new Response(null, { status: 302, headers: { location: "https://evil.example/" } }));
  await assert.rejects(upstreamCall(LIST, {}, { server: "a", tool: "t" }, { fetch: f }), /upstream a HTTP 302/);
  assert.equal(calls.length, 1);
  assert.equal(calls[0].init.redirect, "manual");
});

test("HTTP error and upstream JSON-RPC error are short errors", async () => {
  const bad = fake(() => new Response("nope", { status: 500 }));
  await assert.rejects(upstreamCall(LIST, {}, { server: "a", tool: "t" }, { fetch: bad.f }), /upstream a HTTP 500/);
  const err = fake(std((b) => json({ jsonrpc: "2.0", id: b.id, error: { code: -32601, message: "no such tool" } })));
  await assert.rejects(upstreamCall(LIST, {}, { server: "a", tool: "t" }, { fetch: err.f }), /upstream a: no such tool/);
});

test("timeout is reported", async () => {
  const f = ((_u: string, init: RequestInit) => new Promise((_res, rej) => init.signal!.addEventListener("abort", () => rej(new Error("aborted"))))) as unknown as typeof fetch;
  await assert.rejects(upstreamCall(LIST, {}, { server: "a", tool: "t" }, { fetch: f, timeoutMs: 20 }), /upstream a timeout/);
});

test("missing secret is reported by name and nothing is sent", async () => {
  const keyed: Upstream[] = [{ name: "k", url: URL_A, keyEnv: "MY_KEY" }];
  const { f, calls } = fake(std((b) => textResult(b, "x")));
  await assert.rejects(upstreamCall(keyed, {}, { server: "k", tool: "t" }, { fetch: f }), /missing secret MY_KEY/);
  assert.equal(calls.length, 0);
});

test("key is sent as header but never echoed in a reply or an error", async () => {
  const keyed: Upstream[] = [{ name: "k", url: URL_A, keyEnv: "MY_KEY" }, { name: "h", url: URL_A, keyEnv: "MY_KEY", header: "x-api-key" }];
  const secrets = { MY_KEY: "sekret123" };
  const echo = fake(std((b) => textResult(b, "token sekret123 leaked")));
  const out = await upstreamCall(keyed, secrets, { server: "k", tool: "t" }, { fetch: echo.f });
  assert.equal(hdr(echo.calls[0]).Authorization, "Bearer sekret123");
  assert.ok(!out.includes("sekret123"));
  assert.match(out, /token \*\*\* leaked/);
  const hd = fake(std((b) => textResult(b, "ok")));
  await upstreamCall(keyed, secrets, { server: "h", tool: "t" }, { fetch: hd.f });
  assert.equal(hdr(hd.calls[0])["x-api-key"], "sekret123");
  assert.equal(hdr(hd.calls[0]).Authorization, undefined);
  const bad = fake(std((b) => json({ jsonrpc: "2.0", id: b.id, error: { message: "bad key sekret123" } })));
  await assert.rejects(upstreamCall(keyed, secrets, { server: "k", tool: "t" }, { fetch: bad.f }), (e: Error) => !e.message.includes("sekret123") && /\*\*\*/.test(e.message));
});

test("only https urls are allowed", () => {
  assert.throws(() => findUpstream([{ name: "x", url: "http://plain.example/mcp" }], "x"), /must be https/);
});
