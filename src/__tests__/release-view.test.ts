import assert from "node:assert/strict";
import test from "node:test";
import { formatReleases, TEXT_ASSET } from "../release-view.js";

test("lists tag, flags and files; marks a file that is not fully uploaded", () => {
  const text = formatReleases([
    { tag_name: "analyze-abc", draft: false, prerelease: true, created_at: "2026-12-17T10:00:00Z", assets: [
      { name: "report.json", size: 120, state: "uploaded" },
      { name: "second.json", size: 0, state: "open" },
    ] },
  ]);
  assert.match(text, /^analyze-abc \[prerelease\] 2026-12-17T10:00:00Z 2 file\(s\)/);
  assert.match(text, /- report\.json 120 B\n/);
  assert.match(text, /- second\.json 0 B STATE=open/);
});

test("body only when asked, and cut", () => {
  const rel = { tag_name: "t", draft: false, prerelease: false, created_at: "x", body: "hello world", assets: [] };
  assert.ok(!formatReleases([rel]).includes("body:"));
  assert.match(formatReleases([rel], 5), /body: hello$/);
});

test("empty list and text file check", () => {
  assert.equal(formatReleases([]), "no releases match");
  assert.ok(TEXT_ASSET.test("report.json"));
  assert.ok(!TEXT_ASSET.test("clip.mp4"));
});
