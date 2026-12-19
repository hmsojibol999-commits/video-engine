import assert from "node:assert/strict";
import test from "node:test";
import { MEDIA_ID_RE, checkImport, checkStart, driveId, newMediaId, pickMedia, resultFiles } from "../edit-flow.js";

const MID = "media-261213-d2b5ffa6e264";

test("checkStart accepts a probe and a render request", () => {
  assert.deepEqual(checkStart({ mode: "probe", media_id: MID }), { mode: "probe", mediaId: MID, payload: "{}" });
  const render = checkStart({ mode: "render", media_id: MID, payload: JSON.stringify({ plan: { v: 1 }, preview: true }) });
  assert.equal(render.mode, "render");
});

test("checkStart rejects bad requests with a clear message", () => {
  assert.throws(() => checkStart({ mode: "delete", media_id: MID }), /mode must be/);
  assert.throws(() => checkStart({ mode: "probe", media_id: "media-../../x" }), /media_id must look like/);
  assert.throws(() => checkStart({ mode: "probe", media_id: MID, payload: "[1]" }), /JSON object/);
  assert.throws(() => checkStart({ mode: "probe", media_id: MID, payload: "not json" }), /JSON object/);
  assert.throws(() => checkStart({ mode: "render", media_id: MID, payload: "{}" }), /payload\.plan/);
  assert.throws(() => checkStart({ mode: "probe", media_id: MID, payload: JSON.stringify({ x: "a".repeat(61_000) }) }), /max/);
});

test("driveId cuts the id out of Drive links and rejects other links", () => {
  const id = "17-4Naz2kcZxWJFFqhTbCBl4pgZLCifOW";
  assert.equal(driveId(`https://drive.google.com/file/d/${id}/view?usp=drivesdk`), id);
  assert.equal(driveId(`https://drive.google.com/open?id=${id}`), id);
  assert.equal(driveId(`https://drive.google.com/uc?export=download&id=${id}`), id);
  assert.equal(driveId(id), id);
  assert.equal(driveId("https://example.com/file/d/" + id), null);
  assert.equal(driveId("http://drive.google.com/file/d/" + id), null);
  assert.equal(driveId("not a link"), null);
  assert.equal(driveId("https://drive.google.com/file/d/short/view"), null);
});

test("checkImport checks the link and the file name", () => {
  const url = "https://drive.google.com/file/d/17-4Naz2kcZxWJFFqhTbCBl4pgZLCifOW/view";
  assert.deepEqual(checkImport(JSON.stringify({ url })), { drive_id: "17-4Naz2kcZxWJFFqhTbCBl4pgZLCifOW", name: "clip.mp4" });
  assert.equal(checkImport(JSON.stringify({ url, name: "my_clip-2.MOV" })).name, "my_clip-2.MOV");
  assert.throws(() => checkImport(undefined), /needs payload/);
  assert.throws(() => checkImport("[1]"), /needs payload/);
  assert.throws(() => checkImport(JSON.stringify({ url: "https://example.com/a.mp4" })), /Google Drive/);
  assert.throws(() => checkImport(JSON.stringify({ url, name: "../x.mp4" })), /plain file name/);
  assert.throws(() => checkImport(JSON.stringify({ url, name: "clip.exe" })), /plain file name/);
});

test("newMediaId makes an id that passes MEDIA_ID_RE", () => {
  const mid = newMediaId(new Date("2026-12-14T10:00:00Z"), "0123456789abcdef0123");
  assert.equal(mid, "media-261214-0123456789ab");
  assert.ok(MEDIA_ID_RE.test(mid));
});

test("pickMedia finds drafts and published releases and refuses two with one tag", () => {
  const a = { tag_name: MID, draft: true, assets: [{ name: "clip.mp4" }] };
  const b = { tag_name: "media-261214-aaaaaaaaaaaa", draft: false, assets: [] };
  assert.equal(pickMedia([a, b], MID), a);
  assert.equal(pickMedia([a, b], b.tag_name), b);
  assert.throws(() => pickMedia([a, b], "media-261214-bbbbbbbbbbbb"), /No media release/);
  assert.throws(() => pickMedia([a, b], "Media-X"), /media_id must look like/);
  const twin = { tag_name: MID, draft: true, assets: [{ name: "shot.png" }] };
  assert.throws(() => pickMedia([a, twin], MID), /2 releases share the tag.*clip\.mp4.*shot\.png/);
});

test("checkStart share needs one rendered mp4 of the draft", () => {
  const file = "result-0123456789abcdef0123456789abcdef-edit1-final.mp4";
  assert.equal(checkStart({ mode: "share", media_id: MID, payload: JSON.stringify({ file }) }).mode, "share");
  assert.throws(() => checkStart({ mode: "share", media_id: MID, payload: JSON.stringify({ file: "clip.mp4" }) }), /share needs/);
  assert.throws(() => checkStart({ mode: "share", media_id: MID }), /share needs/);
});

test("resultFiles sorts the files of one job and ignores other jobs", () => {
  const id = "0123456789abcdef0123456789abcdef";
  const names = [
    "clip1.mp4", `result-${id}-status.json`, `result-${id}-summary.txt`, `result-${id}-probe.json`, `result-${id}-clip1_frames.jpg`,
    `result-${id}-e2e-final.mp4`, "result-ffffffffffffffffffffffffffffffff-summary.txt",
  ];
  assert.deepEqual(resultFiles(names, id), { status: true, texts: ["summary.txt"], images: ["clip1_frames.jpg"], others: ["e2e-final.mp4"] });
  assert.equal(resultFiles(["clip1.mp4"], id).status, false);
});
