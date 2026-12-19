import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { upstreamCall, upstreamList, type Secrets } from "../src/gateway.js";
import { fail, ok } from "./repo-tools.js";
import { UPSTREAMS } from "./upstreams.js";

export function registerGatewayTools(server: McpServer, env: object): void {
  const secrets = env as Secrets;
  const io = { fetch: (input: any, init?: any) => fetch(input, init) };

  server.registerTool("upstream_list", {
    description: "Other MCP servers. No args: names. server: its tools. server+tool: input schema.",
    inputSchema: { server: z.string().max(50).optional(), tool: z.string().max(100).optional() },
  }, async (a) => {
    try { return ok(await upstreamList(UPSTREAMS, secrets, a, io)); } catch (e) { return fail(e); }
  });

  server.registerTool("upstream_call", {
    description: "Call a tool on an allowlisted MCP server (see upstream_list). Reply is trimmed text.",
    inputSchema: { server: z.string().max(50), tool: z.string().max(100), args: z.record(z.string(), z.any()).optional() },
  }, async (a) => {
    try { return ok(await upstreamCall(UPSTREAMS, secrets, a, io)); } catch (e) { return fail(e); }
  });
}
