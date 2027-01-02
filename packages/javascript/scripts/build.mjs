import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { resolve } from "node:path";

const pkg = fileURLToPath(new URL("../", import.meta.url));
const root = resolve(pkg, "../..");
const dir = resolve(pkg, "dist");

// Strict reader for these three reviewed, unquoted snapshots only.
function rows(name, header, digest, count) {
  const data = readFileSync(resolve(root, "src/indodatakit/data", name + ".csv"));
  assert.equal(createHash("sha256").update(data).digest("hex"), digest, name);
  const lines = data.toString("utf8").trimEnd().split(/\r?\n/);
  assert.equal(lines.shift(), header);
  assert.equal(lines.length, count);
  return lines.map((line) => {
    assert.ok(!line.includes('"'));
    const fields = line.split(",");
    assert.equal(fields.length, header.split(",").length);
    return fields;
  });
}

const provinces = rows("provinces", "id,name",
  "44526346cd05cb64a502336ae81a34ebb782f61f603b0ce051c34c94f58e1fbd", 38);
const regencies = rows("regencies", "id,province_id,name",
  "b5d59362e312b490cd96aad0236d20cb10684b0af7cabef94cf5b7589cc0a2a8", 514);
const crosswalk = rows("crosswalk", "kemendagri,bps",
  "b468fd1716e42e116d5e200a6cc7655c475dd3d2bad3aec626598e8ac4c05261", 552);
const pairs = new Map(crosswalk);
const parents = new Map(provinces);
assert.equal(pairs.size, 552);
assert.equal(new Set(pairs.values()).size, 552);
assert.equal(parents.size, 38);
const records = [...provinces.map(([id, name]) => [id, null, name]), ...regencies];
assert.equal(new Set(records.map(([id]) => id)).size, 552);
const mapped = records.map(([kemendagri, parentId, name]) => {
  const bps = pairs.get(kemendagri);
  const pattern = parentId === null ? /^\d{2}$/ : /^\d{4}$/;
  assert.ok(pattern.test(kemendagri) && pattern.test(bps) && name);
  if (parentId !== null) {
    assert.ok(parents.has(parentId) && kemendagri.startsWith(parentId));
    assert.ok(bps.startsWith(pairs.get(parentId)));
  }
  const level = parentId === null ? "province" : "regency";
  return { kemendagri, bps, name, level, parentId };
});

mkdirSync(resolve(dir, "licenses"), { recursive: true });
for (const path of ["LICENSE", "licenses/DATASET-WILAYAH.txt", "licenses/WILAYAH.txt"]) {
  copyFileSync(resolve(root, path), resolve(dir, path));
}
writeFileSync(resolve(dir, "regions.js"), "export default " + JSON.stringify(mapped) + ";\n");
